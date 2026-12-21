"""Dimensionnement de l'opportunité : heures, ETP et euros en jeu selon trois scénarios.

Les taux d'automatisation sont des hypothèses issues des entretiens (synthétiques) et
doivent être revus après le pilote. Le but est d'ordonner les cas d'usage et de savoir
si le projet vaut la peine d'être testé, pas de produire un business plan.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from discovery.metrics import MINUTES_PAR_ETP_AN, verifier_colonnes

# Part des demandes d'un motif qu'un assistant IA pourrait traiter sans agent
# (réponse générée puis validée par échantillonnage), scénario central.
AUTOMATISATION_CENTRALE: dict[str, float] = {
    "attestation": 0.70,
    "question_remboursement": 0.45,
    "changement_situation": 0.35,
    "devis": 0.25,
    "prise_en_charge_hospi": 0.20,
    "resiliation": 0.15,
    "autre": 0.05,
    "reclamation": 0.00,  # traitement humain obligatoire (politique réclamations)
}

# Gain de temps sur les demandes restantes grâce au tri, au résumé et au brouillon de réponse.
GAIN_ASSISTANCE_CENTRAL = 0.20

SCENARIOS: dict[str, float] = {"prudent": 0.5, "central": 1.0, "ambitieux": 1.3}


@dataclass(frozen=True)
class Hypotheses:
    """Hypothèses économiques du dimensionnement."""

    cout_horaire_charge_eur: float = 38.0
    cout_build_eur: float = 120_000.0
    cout_run_par_demande_eur: float = 0.04
    cout_run_fixe_annuel_eur: float = 30_000.0
    automatisation: dict[str, float] = field(default_factory=lambda: dict(AUTOMATISATION_CENTRALE))
    gain_assistance: float = GAIN_ASSISTANCE_CENTRAL

    def __post_init__(self) -> None:
        for motif, taux in self.automatisation.items():
            if not 0.0 <= taux <= 1.0:
                raise ValueError(f"Taux d'automatisation hors [0, 1] pour {motif} : {taux}")
        if not 0.0 <= self.gain_assistance <= 1.0:
            raise ValueError("gain_assistance doit être dans [0, 1]")


def dimensionner(
    df: pd.DataFrame,
    hypotheses: Hypotheses | None = None,
    scenarios: dict[str, float] | None = None,
) -> pd.DataFrame:
    """Une ligne par scénario (demandes écrites) : heures, ETP et euros gagnés par an, retour."""
    verifier_colonnes(df)
    h = hypotheses or Hypotheses()
    scenarios = scenarios or SCENARIOS
    # Périmètre : demandes écrites (docs/01-probleme.md). Le téléphone en est exclu,
    # comme dans la simulation et la priorisation ; la période reste celle du jeu complet.
    periode = df["date_reception"]
    df = df[df["canal"] != "telephone"]
    if df.empty:
        raise ValueError("Aucune demande écrite à dimensionner")

    dates = pd.to_datetime(periode)
    nb_jours = int((dates.max().normalize() - dates.min().normalize()).days) + 1
    facteur_an = 365 / nb_jours
    minutes_motif = df.groupby("motif")["duree_traitement_min"].sum() * facteur_an
    volume_an = len(df) * facteur_an

    lignes = []
    for nom, mult in scenarios.items():
        minutes_gagnees = 0.0
        for motif, minutes in minutes_motif.items():
            taux_auto = min(h.automatisation.get(str(motif), 0.0) * mult, 1.0)
            gain_assist = min(h.gain_assistance * mult, 1.0)
            minutes_gagnees += minutes * (taux_auto + (1 - taux_auto) * gain_assist)
        heures = minutes_gagnees / 60
        gain_eur = heures * h.cout_horaire_charge_eur
        cout_run = h.cout_run_fixe_annuel_eur + h.cout_run_par_demande_eur * volume_an
        gain_net = gain_eur - cout_run
        retour_mois = h.cout_build_eur / (gain_net / 12) if gain_net > 0 else float("inf")
        lignes.append(
            {
                "scenario": nom,
                "heures_gagnees_an": round(heures),
                "etp_liberes": round(minutes_gagnees / MINUTES_PAR_ETP_AN, 2),
                "part_effort_gagnee": round(minutes_gagnees / minutes_motif.sum(), 3),
                "gain_brut_eur_an": round(gain_eur),
                "cout_run_eur_an": round(cout_run),
                "gain_net_eur_an": round(gain_net),
                "retour_investissement_mois": round(retour_mois, 1),
            }
        )
    return pd.DataFrame(lignes).set_index("scenario")
