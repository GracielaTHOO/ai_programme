"""Priorisation des cas d'usage : valeur × faisabilité ÷ risque.

La **valeur** combine deux sources indépendantes, à parts égales :

- les heures gagnées par an, calculées sur le jeu de demandes (``heures_gagnees_an``) ;
- le poids des douleurs adressées, tiré des entretiens (``score_douleurs``).

Chacune est ramenée sur une échelle de 1 à 5 entre les candidats, puis moyennée.
Faisabilité et risque (1 à 5) sont des jugements d'équipe, notés dans ``CAS_USAGE`` avec
leur justification, pour qu'un relecteur puisse les contester.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from discovery.metrics import MINUTES_PAR_ETP_AN, verifier_colonnes


@dataclass(frozen=True)
class CasUsage:
    """Un cas d'usage candidat et ses hypothèses."""

    code: str
    libelle: str
    ia: bool
    douleurs: tuple[str, ...]
    faisabilite: int  # 5 = faisable avec l'existant, 1 = gros chantier
    risque: int  # 5 = erreur visible par l'adhérent ou non conforme, 1 = sans conséquence
    justification: str
    motifs: tuple[str, ...] | None = None  # None = tous les motifs
    canaux: tuple[str, ...] = ("email", "espace_adherent", "courrier")
    minutes_par_demande: float = 0.0  # gain fixe par demande concernée
    part_duree: float = 0.0  # gain proportionnel à la durée de traitement
    heures_fixes_an: float = 0.0  # gain qui ne dépend pas des demandes (organisation)

    def __post_init__(self) -> None:
        for nom in ("faisabilite", "risque"):
            if getattr(self, nom) not in range(1, 6):
                raise ValueError(f"{self.code} : {nom} doit être un entier de 1 à 5")
        if not 0.0 <= self.part_duree <= 1.0:
            raise ValueError(f"{self.code} : part_duree doit être dans [0, 1]")
        if self.minutes_par_demande < 0 or self.heures_fixes_an < 0:
            raise ValueError(f"{self.code} : les gains doivent être positifs")


CAS_USAGE: tuple[CasUsage, ...] = (
    CasUsage(
        "tri_qualification",
        "Tri et qualification automatiques à la réception",
        ia=True,
        douleurs=("tri_manuel", "reclamation_mal_routee", "file_invisible", "pieces_manquantes"),
        faisabilite=4,
        risque=2,
        justification="Classification de textes courts ; l'erreur est corrigée par un humain "
        "avant toute réponse. Risque principal : réclamation non détectée.",
        minutes_par_demande=1.5,
    ),
    CasUsage(
        "preparation_dossier",
        "Préparation du dossier (contrat, remboursements, historique)",
        ia=True,
        douleurs=("recherche_info", "relances"),
        faisabilite=3,
        risque=2,
        justification="Dépend de l'API en lecture du SI (E4) ; aucune sortie vers l'adhérent.",
        part_duree=0.20,
    ),
    CasUsage(
        "brouillon_reponse",
        "Brouillon de réponse en langage clair, validé par le gestionnaire",
        ia=True,
        douleurs=("reponses_repetitives", "reponse_incomprehensible"),
        faisabilite=4,
        risque=3,
        justification="Génération de texte relue avant envoi ; risque d'erreur de montant "
        "si la relecture devient machinale.",
        motifs=(
            "question_remboursement",
            "attestation",
            "devis",
            "changement_situation",
            "prise_en_charge_hospi",
            "resiliation",
            "autre",
        ),
        part_duree=0.10,
    ),
    CasUsage(
        "reponse_auto_attestations",
        "Envoi automatique des attestations",
        ia=True,
        douleurs=("reponses_repetitives", "delai_reponse"),
        faisabilite=4,
        risque=3,
        justification="Document standard issu du SI ; risque d'envoi au mauvais ayant droit.",
        motifs=("attestation",),
        part_duree=0.70,
    ),
    CasUsage(
        "chatbot_adherent",
        "Chatbot en libre-service sur l'espace adhérent",
        ia=True,
        douleurs=("delai_reponse",),
        faisabilite=2,
        risque=5,
        justification="Réponse directe à l'adhérent sur ses remboursements (données de santé) ; "
        "ligne rouge des entretiens E1, E3, E5 ; refonte du front nécessaire.",
        motifs=("question_remboursement", "attestation"),
        part_duree=0.30,
    ),
    CasUsage(
        "ocr_courrier",
        "Lecture automatique des courriers numérisés (projet 2)",
        ia=True,
        douleurs=("courrier_numerisation",),
        faisabilite=3,
        risque=2,
        justification="OCR et extraction sur documents hétérogènes ; vérifiable par l'humain.",
        canaux=("courrier",),
        part_duree=0.25,
    ),
    CasUsage(
        "disponibilite_organisation",
        "Sans IA : +4 points de disponibilité (réunions, répartition du téléphone)",
        ia=False,
        douleurs=("file_invisible", "delai_reponse"),
        faisabilite=4,
        risque=1,
        justification="Alternative révélée par la sensibilité de la simulation (J3) ; "
        "dépend de l'adhésion managériale.",
        heures_fixes_an=0.04 * 8 * MINUTES_PAR_ETP_AN / 60,
    ),
)


def _echelle_1_5(serie: pd.Series) -> pd.Series:
    etendue = serie.max() - serie.min()
    if etendue == 0:
        return pd.Series(3.0, index=serie.index)
    return 1 + 4 * (serie - serie.min()) / etendue


def heures_gagnees(df: pd.DataFrame, cas: CasUsage) -> float:
    """Heures gagnées par an pour un cas d'usage, annualisées depuis la période du jeu."""
    verifier_colonnes(df)
    dates = pd.to_datetime(df["date_reception"])
    nb_jours = int((dates.max().normalize() - dates.min().normalize()).days) + 1
    masque = df["canal"].isin(cas.canaux)
    if cas.motifs is not None:
        masque &= df["motif"].isin(cas.motifs)
    cible = df[masque]
    minutes = len(cible) * cas.minutes_par_demande
    minutes += cas.part_duree * float(cible["duree_traitement_min"].sum())
    return minutes * (365 / nb_jours) / 60 + cas.heures_fixes_an


def prioriser(
    df: pd.DataFrame,
    douleurs: pd.DataFrame,
    cas_usage: tuple[CasUsage, ...] = CAS_USAGE,
) -> pd.DataFrame:
    """Classe les cas d'usage par score = valeur × faisabilité ÷ risque.

    ``douleurs`` est la matrice produite par ``interviews.matrice_douleurs`` (colonne ``score``).
    """
    if not cas_usage:
        raise ValueError("Aucun cas d'usage à prioriser")
    if "score" not in douleurs.columns:
        raise ValueError("La matrice des douleurs doit contenir une colonne 'score'")
    score_douleur = douleurs["score"]
    inconnues = {d for c in cas_usage for d in c.douleurs} - set(score_douleur.index)
    lignes = []
    for c in cas_usage:
        lignes.append(
            {
                "cas_usage": c.code,
                "libelle": c.libelle,
                "ia": c.ia,
                "heures_gagnees_an": round(heures_gagnees(df, c)),
                # Une douleur absente des entretiens compte pour zéro : elle n'a pas été citée.
                "score_douleurs": round(
                    float(score_douleur.reindex(c.douleurs).fillna(0).sum()), 2
                ),
                "faisabilite": c.faisabilite,
                "risque": c.risque,
            }
        )
    res = pd.DataFrame(lignes).set_index("cas_usage")
    res["etp"] = (res["heures_gagnees_an"] * 60 / MINUTES_PAR_ETP_AN).round(2)
    valeur = (_echelle_1_5(res["heures_gagnees_an"]) + _echelle_1_5(res["score_douleurs"])) / 2
    res["valeur"] = valeur.round(2)
    res["priorite"] = (valeur * res["faisabilite"] / res["risque"]).round(2)
    res.attrs["douleurs_non_citees"] = sorted(inconnues)
    return res.sort_values("priorite", ascending=False)
