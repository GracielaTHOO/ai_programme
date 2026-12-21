"""Générateur de demandes adhérents synthétiques pour la Mutuelle Alizé (entreprise fictive).

Aucune donnée réelle : toutes les distributions sont des hypothèses documentées dans
docs/01-probleme.md et calibrées pour être plausibles, pas pour décrire un organisme existant.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Motif:
    """Motif de demande et ses hypothèses de traitement."""

    code: str
    libelle: str
    poids: float  # part du volume
    duree_min: float  # temps de traitement agent moyen (minutes)
    proba_pj: float  # probabilité d'au moins une pièce jointe
    proba_reouverture: float  # taux de réouverture de base


MOTIFS: tuple[Motif, ...] = (
    Motif("question_remboursement", "Question sur un remboursement", 0.28, 6.0, 0.35, 0.08),
    Motif("attestation", "Demande d'attestation (droits, tiers payant)", 0.14, 3.0, 0.05, 0.03),
    Motif("devis", "Devis optique ou dentaire", 0.12, 12.0, 0.95, 0.10),
    Motif(
        "changement_situation", "Changement de situation (RIB, adresse...)", 0.12, 8.0, 0.70, 0.06
    ),
    Motif("prise_en_charge_hospi", "Prise en charge hospitalière", 0.08, 15.0, 0.90, 0.07),
    Motif("reclamation", "Réclamation", 0.10, 20.0, 0.40, 0.22),
    Motif("resiliation", "Résiliation", 0.05, 10.0, 0.60, 0.05),
    Motif("autre", "Autre demande", 0.11, 9.0, 0.30, 0.10),
)

CANAUX: dict[str, float] = {
    "email": 0.45,
    "espace_adherent": 0.25,
    "courrier": 0.15,
    "telephone": 0.15,
}

# Délai médian de première réponse par canal (heures calendaires) : le courrier passe par la
# numérisation, le téléphone est traité en direct pour la majorité des appels.
DELAI_MEDIAN_H: dict[str, float] = {
    "email": 30.0,
    "espace_adherent": 26.0,
    "courrier": 72.0,
    "telephone": 0.2,
}

COLONNES: tuple[str, ...] = (
    "id",
    "date_reception",
    "canal",
    "motif",
    "nb_pieces_jointes",
    "duree_traitement_min",
    "delai_reponse_h",
    "reouvert",
    "escalade",
    "satisfaction",
)


def _verifier_poids() -> None:
    total = sum(m.poids for m in MOTIFS)
    if not np.isclose(total, 1.0):
        raise ValueError(f"Les poids des motifs doivent sommer à 1 (somme = {total:.3f})")
    if not np.isclose(sum(CANAUX.values()), 1.0):
        raise ValueError("Les poids des canaux doivent sommer à 1")


def generer_demandes(
    n: int = 20_000,
    debut: str = "2026-07-01",
    jours: int = 92,
    graine: int = 42,
) -> pd.DataFrame:
    """Génère ``n`` demandes adhérents réparties sur ``jours`` jours à partir de ``debut``.

    Le résultat est déterministe pour une graine donnée.
    """
    if n <= 0:
        raise ValueError("n doit être strictement positif")
    if jours <= 0:
        raise ValueError("jours doit être strictement positif")
    _verifier_poids()
    rng = np.random.default_rng(graine)

    # Dates : jours ouvrés plus chargés, pic le lundi, heures de bureau surreprésentées.
    calendrier = pd.date_range(debut, periods=jours, freq="D")
    poids_jour = np.where(calendrier.dayofweek < 5, 1.0, 0.25)
    poids_jour = np.where(calendrier.dayofweek == 0, 1.4, poids_jour)
    poids_jour = poids_jour / poids_jour.sum()
    jours_tires = rng.choice(len(calendrier), size=n, p=poids_jour)
    heures = np.clip(rng.normal(13.0, 3.5, size=n), 0, 23.99)
    dates = calendrier[jours_tires] + pd.to_timedelta(heures, unit="h")

    canaux = rng.choice(list(CANAUX), size=n, p=list(CANAUX.values()))
    idx_motifs = rng.choice(len(MOTIFS), size=n, p=[m.poids for m in MOTIFS])
    motifs = np.array([MOTIFS[i].code for i in idx_motifs])

    proba_pj = np.array([MOTIFS[i].proba_pj for i in idx_motifs])
    a_pj = rng.random(n) < proba_pj
    nb_pj = np.where(a_pj, 1 + rng.poisson(0.6, size=n), 0)
    nb_pj = np.where(canaux == "telephone", 0, nb_pj)

    duree_moy = np.array([MOTIFS[i].duree_min for i in idx_motifs])
    # Les courriers coûtent plus cher (ouverture, numérisation, indexation).
    duree_moy = duree_moy * np.where(canaux == "courrier", 1.5, 1.0) + 1.5 * nb_pj
    duree = rng.gamma(shape=4.0, scale=duree_moy / 4.0)

    delai_median = np.array([DELAI_MEDIAN_H[c] for c in canaux])
    delai = rng.lognormal(mean=np.log(delai_median), sigma=0.7)

    reouv_base = np.array([MOTIFS[i].proba_reouverture for i in idx_motifs])
    # Une réponse lente ou incomplète déclenche des relances.
    proba_reouv = np.clip(reouv_base * (1 + delai / 96.0), 0, 0.9)
    reouvert = rng.random(n) < proba_reouv

    proba_escalade = np.where(motifs == "reclamation", 0.30, 0.04) + 0.10 * reouvert
    escalade = rng.random(n) < proba_escalade

    # Satisfaction 1-5, seulement pour ~30 % des demandes (taux de réponse à l'enquête).
    score = 4.3 - 0.012 * delai - 1.0 * reouvert - 0.5 * escalade + rng.normal(0, 0.6, n)
    satisfaction = np.clip(np.rint(score), 1, 5).astype("float")
    satisfaction[rng.random(n) > 0.30] = np.nan

    df = pd.DataFrame(
        {
            "id": [f"DEM-{i:06d}" for i in range(1, n + 1)],
            "date_reception": dates,
            "canal": canaux,
            "motif": motifs,
            "nb_pieces_jointes": nb_pj.astype(int),
            "duree_traitement_min": np.round(duree, 1),
            "delai_reponse_h": np.maximum(np.round(delai, 1), 0.1),
            "reouvert": reouvert,
            "escalade": escalade,
            "satisfaction": pd.array(satisfaction, dtype="Int64"),
        }
    )
    return df.sort_values("date_reception", ignore_index=True)[list(COLONNES)]
