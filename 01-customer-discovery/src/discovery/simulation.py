"""Simulation de la file d'attente des demandes écrites : quel effet du tri et de la préparation ?

Modèle volontairement simple (file à plusieurs agents, événements discrets) :

- le temps est compté en **heures ouvrées** (5 jours × 8 h) : une demande reçue le soir ou le
  week-end entre dans la file à l'ouverture suivante ;
- ``agents`` gestionnaires traitent les demandes écrites (mail, espace adhérent, courrier) ;
- chaque demande occupe un agent pendant sa ``duree_traitement_min``, divisée par la
  ``disponibilite`` (part du temps réellement passée sur la file : le reste part en téléphone,
  réunions, formation, absences) ;
- une demande marquée ``reouvert`` revient 8 h ouvrées après sa réponse, pour un second
  traitement d'une durée égale à la moitié du premier (relance de l'adhérent).

Les délais simulés ne reproduisent pas la colonne ``delai_reponse_h`` du jeu synthétique, qui est
tirée indépendamment : seule compte la **comparaison entre scénarios** sur un même modèle.
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass

import numpy as np
import pandas as pd

from discovery.metrics import verifier_colonnes
from discovery.sizing import GAIN_ASSISTANCE_CENTRAL

HEURES_PAR_JOUR = 8.0
OUVERTURE_H = 9.0
DELAI_RELANCE_H = 8.0
PART_DUREE_RELANCE = 0.5


@dataclass(frozen=True)
class Scenario:
    """Leviers d'un scénario de simulation."""

    nom: str
    tri_auto: bool = False  # réclamations en tête de file, lecture-qualification supprimée
    minutes_tri_gagnees: float = 1.5  # temps de lecture et qualification économisé par demande
    gain_preparation: float = 0.0  # part du temps de traitement économisée (hors réclamations)
    baisse_reouvertures: float = 0.0  # part des relances évitées (pièces manquantes signalées)

    def __post_init__(self) -> None:
        for nom in ("gain_preparation", "baisse_reouvertures"):
            valeur = getattr(self, nom)
            if not 0.0 <= valeur <= 1.0:
                raise ValueError(f"{nom} doit être dans [0, 1] (reçu {valeur})")
        if self.minutes_tri_gagnees < 0:
            raise ValueError("minutes_tri_gagnees doit être positif")


SCENARIOS_DEFAUT: tuple[Scenario, ...] = (
    Scenario("actuel"),
    Scenario("tri_auto", tri_auto=True),
    Scenario(
        "tri_auto_preparation",
        tri_auto=True,
        gain_preparation=GAIN_ASSISTANCE_CENTRAL,
        baisse_reouvertures=0.30,
    ),
)


def vers_heures_ouvrees(dates: pd.Series) -> np.ndarray:
    """Convertit des horodatages calendaires en heures ouvrées écoulées depuis le premier jour.

    Un horaire avant l'ouverture, après la fermeture ou un week-end est reporté à l'ouverture
    du jour ouvré suivant.
    """
    dates = pd.to_datetime(dates)
    origine = dates.min().normalize()
    jours = (dates.dt.normalize() - origine).dt.days.to_numpy()
    heure = (dates.dt.hour + dates.dt.minute / 60).to_numpy() - OUVERTURE_H
    jour_semaine = dates.dt.dayofweek.to_numpy()

    # Après la fermeture : jour suivant, à l'ouverture.
    apres = heure >= HEURES_PAR_JOUR
    jours = np.where(apres, jours + 1, jours)
    jour_semaine = np.where(apres, (jour_semaine + 1) % 7, jour_semaine)
    heure = np.where(apres, 0.0, np.clip(heure, 0.0, None))
    # Week-end : lundi suivant, à l'ouverture.
    report = np.where(jour_semaine == 5, 2, np.where(jour_semaine == 6, 1, 0))
    jours = jours + report
    heure = np.where(report > 0, 0.0, heure)

    # Nombre de jours ouvrés entre l'origine et chaque jour (np.busday_count).
    debut = np.datetime64(origine.date(), "D")
    cibles = debut + jours.astype("timedelta64[D]")
    jours_ouvres = np.busday_count(debut, cibles)
    return jours_ouvres * HEURES_PAR_JOUR + heure


def simuler(
    df: pd.DataFrame,
    scenario: Scenario,
    agents: int = 8,
    disponibilite: float = 0.78,
    sla_h: float = 16.0,
    graine: int = 0,
) -> dict[str, float | str | int]:
    """Simule la file pour un scénario et renvoie ses indicateurs.

    ``sla_h`` est exprimé en heures ouvrées (16 h = 2 jours ouvrés).
    """
    verifier_colonnes(df)
    if agents <= 0:
        raise ValueError("agents doit être strictement positif")
    if not 0.0 < disponibilite <= 1.0:
        raise ValueError("disponibilite doit être dans ]0, 1]")
    ecrit = df[df["canal"] != "telephone"].reset_index(drop=True)
    if ecrit.empty:
        raise ValueError("Aucune demande écrite à simuler")
    rng = np.random.default_rng(graine)

    arrivees = vers_heures_ouvrees(ecrit["date_reception"])
    reclamation = (ecrit["motif"] == "reclamation").to_numpy()
    duree_h = ecrit["duree_traitement_min"].to_numpy() / 60
    if scenario.tri_auto:
        duree_h = np.maximum(duree_h - scenario.minutes_tri_gagnees / 60, 1 / 60)
    duree_h = np.where(reclamation, duree_h, duree_h * (1 - scenario.gain_preparation))
    duree_h = duree_h / disponibilite
    reouvert = ecrit["reouvert"].to_numpy() & (
        rng.random(len(ecrit)) >= scenario.baisse_reouvertures
    )

    # File d'événements : (heure d'arrivée, identifiant, est_relance).
    evenements: list[tuple[float, int, bool]] = [
        (float(t), i, False) for i, t in enumerate(arrivees)
    ]
    heapq.heapify(evenements)
    attente: list[tuple[tuple, int, bool, float]] = []
    agents_libres = [0.0] * agents
    premiere_reponse = np.full(len(ecrit), np.nan)
    nb_relances = 0
    occupation = 0.0

    def cle(i: int, t: float) -> tuple:
        # Avec tri automatique, les réclamations passent devant ; sinon ordre d'arrivée.
        priorite = 0 if (scenario.tri_auto and reclamation[i]) else 1
        return (priorite, t, i)

    while evenements or attente:
        libre = agents_libres[0]
        while evenements and evenements[0][0] <= libre:
            t, i, relance = heapq.heappop(evenements)
            heapq.heappush(attente, (cle(i, t), i, relance, t))
        if not attente:
            t, i, relance = heapq.heappop(evenements)
            heapq.heappush(attente, (cle(i, t), i, relance, t))
        _, i, relance, t_arrivee = heapq.heappop(attente)
        debut = max(heapq.heappop(agents_libres), t_arrivee)
        duree = duree_h[i] * (PART_DUREE_RELANCE if relance else 1.0)
        fin = debut + duree
        occupation += duree
        heapq.heappush(agents_libres, fin)
        if relance:
            nb_relances += 1
        else:
            premiere_reponse[i] = fin - t_arrivee
            if reouvert[i]:
                heapq.heappush(evenements, (fin + DELAI_RELANCE_H, i, True))

    horizon = max(agents_libres) - float(arrivees.min())
    delais = pd.Series(premiere_reponse)
    return {
        "scenario": scenario.nom,
        "demandes_ecrites": len(ecrit),
        "relances_traitees": nb_relances,
        "delai_median_h": round(float(delais.median()), 1),
        "delai_p90_h": round(float(delais.quantile(0.9)), 1),
        "part_hors_sla": round(float((delais > sla_h).mean()), 3),
        "delai_median_reclamations_h": round(float(delais[reclamation].median()), 1),
        # Part de la capacité disponible réellement utilisée (1 = file saturée).
        "charge_capacite": round(occupation / (agents * horizon), 3),
    }


def comparer(
    df: pd.DataFrame,
    scenarios: tuple[Scenario, ...] = SCENARIOS_DEFAUT,
    agents: int = 8,
    disponibilite: float = 0.78,
    sla_h: float = 16.0,
    graine: int = 0,
) -> pd.DataFrame:
    """Une ligne par scénario, avec la même graine pour que seuls les leviers diffèrent."""
    lignes = [
        simuler(df, s, agents=agents, disponibilite=disponibilite, sla_h=sla_h, graine=graine)
        for s in scenarios
    ]
    return pd.DataFrame(lignes).set_index("scenario")


def sensibilite(
    df: pd.DataFrame,
    disponibilites: tuple[float, ...] = (0.62, 0.66, 0.70, 0.74, 0.78, 0.82),
    scenarios: tuple[Scenario, ...] = SCENARIOS_DEFAUT,
    agents: int = 8,
    sla_h: float = 16.0,
) -> pd.DataFrame:
    """Part hors délai cible selon la disponibilité des agents (lignes) et le scénario (colonnes).

    Une file proche de la saturation réagit de façon très non linéaire : ce tableau montre si
    la conclusion tient quand l'hypothèse de disponibilité varie.
    """
    lignes = {
        d: {
            s.nom: simuler(df, s, agents=agents, disponibilite=d, sla_h=sla_h)["part_hors_sla"]
            for s in scenarios
        }
        for d in disponibilites
    }
    res = pd.DataFrame.from_dict(lignes, orient="index")
    res.index.name = "disponibilite"
    return res
