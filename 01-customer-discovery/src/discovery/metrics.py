"""Indicateurs de référence (baseline) calculés sur un jeu de demandes adhérents.

Ces indicateurs servent de point zéro aux métriques de succès définies dans
docs/05-metriques.md : on ne peut pas promettre « -30 % de délai » sans délai initial.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

from discovery.synth import COLONNES

MINUTES_PAR_ETP_AN = 1_607 * 60  # durée légale annuelle de travail en France (1 607 h)


@dataclass(frozen=True)
class Baseline:
    """Indicateurs globaux de la période observée."""

    nb_demandes: int
    nb_jours: int
    demandes_par_jour_ouvre: float
    delai_median_h: float
    delai_p90_h: float
    part_hors_2j_ouvres: float
    taux_reouverture: float
    taux_escalade: float
    satisfaction_moyenne: float
    taux_reponse_enquete: float
    heures_traitement: float
    etp_annualises: float

    def to_dict(self) -> dict[str, float | int]:
        return asdict(self)


def verifier_colonnes(df: pd.DataFrame) -> None:
    """Lève une erreur explicite si le jeu ne respecte pas le schéma attendu."""
    manquantes = [c for c in COLONNES if c not in df.columns]
    if manquantes:
        raise ValueError(f"Colonnes manquantes : {', '.join(manquantes)}")
    if df.empty:
        raise ValueError("Le jeu de demandes est vide")


def jours_ouvres_ecoules(reception: pd.Series, delai_h: pd.Series) -> np.ndarray:
    """Jours ouvrés (lundi-vendredi) entre la réception et la réponse.

    ``delai_reponse_h`` est en heures calendaires. Lundi 10 h → mercredi 15 h donne 2 jours ;
    une demande reçue le samedi et traitée le lundi donne 0.
    """
    reception = pd.to_datetime(reception)
    reponse = reception + pd.to_timedelta(delai_h, unit="h")
    debut = reception.dt.normalize().to_numpy().astype("datetime64[D]")
    fin = reponse.dt.normalize().to_numpy().astype("datetime64[D]")
    return np.busday_count(debut, fin)


def calculer_baseline(df: pd.DataFrame, sla_jours_ouvres: int = 2) -> Baseline:
    """Calcule les indicateurs globaux. Le téléphone est exclu des délais (réponse en direct).

    Les délais médians sont en heures calendaires ; le délai cible est exprimé en jours ouvrés,
    comme la North Star (docs/04-metriques.md) et la simulation (16 h ouvrées).
    """
    verifier_colonnes(df)
    dates = pd.to_datetime(df["date_reception"])
    nb_jours = int((dates.max().normalize() - dates.min().normalize()).days) + 1
    jours = pd.date_range(dates.min().normalize(), periods=nb_jours, freq="D")
    nb_jours_ouvres = max(int((jours.dayofweek < 5).sum()), 1)

    ecrit = df[df["canal"] != "telephone"]
    if ecrit.empty:
        ecrit = df
    delais = ecrit["delai_reponse_h"]
    jours = jours_ouvres_ecoules(ecrit["date_reception"], delais)

    minutes = float(df["duree_traitement_min"].sum())
    # Annualisation : on ramène le volume observé à 365 jours.
    etp = minutes * (365 / nb_jours) / MINUTES_PAR_ETP_AN

    return Baseline(
        nb_demandes=len(df),
        nb_jours=nb_jours,
        demandes_par_jour_ouvre=round(len(df) / nb_jours_ouvres, 1),
        delai_median_h=round(float(delais.median()), 1),
        delai_p90_h=round(float(delais.quantile(0.9)), 1),
        part_hors_2j_ouvres=round(float((jours > sla_jours_ouvres).mean()), 3),
        taux_reouverture=round(float(df["reouvert"].mean()), 3),
        taux_escalade=round(float(df["escalade"].mean()), 3),
        satisfaction_moyenne=round(float(df["satisfaction"].astype("Float64").mean()), 2),
        taux_reponse_enquete=round(float(df["satisfaction"].notna().mean()), 3),
        heures_traitement=round(minutes / 60, 1),
        etp_annualises=round(etp, 2),
    )


def baseline_par_motif(df: pd.DataFrame) -> pd.DataFrame:
    """Volume, effort et qualité par motif, trié par heures consommées (décroissant)."""
    verifier_colonnes(df)
    g = df.groupby("motif")
    res = pd.DataFrame(
        {
            "volume": g.size(),
            "part_volume": g.size() / len(df),
            "duree_moyenne_min": g["duree_traitement_min"].mean(),
            "heures": g["duree_traitement_min"].sum() / 60,
            "delai_median_h": g["delai_reponse_h"].median(),
            "taux_reouverture": g["reouvert"].mean(),
            "satisfaction": g["satisfaction"].apply(lambda s: s.astype("Float64").mean()),
        }
    )
    res["part_effort"] = res["heures"] / res["heures"].sum()
    res = res.sort_values("heures", ascending=False)
    return res.round(3)
