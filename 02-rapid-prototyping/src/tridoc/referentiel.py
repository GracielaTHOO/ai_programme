"""Référentiel métier du prototype : motifs, types de pièces, pièces attendues.

Les huit motifs sont ceux du projet 1 (``01-customer-discovery``). Les pièces attendues par
motif sont des **hypothèses** de la Mutuelle Alizé (fictive), documentées dans
``docs/02-donnees-synthetiques.md`` et faciles à modifier ici.
"""

from __future__ import annotations

MOTIFS: dict[str, str] = {
    "question_remboursement": "Question sur un remboursement",
    "attestation": "Demande d'attestation (droits, tiers payant)",
    "devis": "Devis optique ou dentaire",
    "changement_situation": "Changement de situation (RIB, adresse...)",
    "prise_en_charge_hospi": "Prise en charge hospitalière",
    "reclamation": "Réclamation",
    "resiliation": "Résiliation",
    "autre": "Autre demande",
}

# Répartition des motifs, reprise du projet 1 (synth.MOTIFS).
POIDS_MOTIFS: dict[str, float] = {
    "question_remboursement": 0.28,
    "attestation": 0.14,
    "devis": 0.12,
    "changement_situation": 0.12,
    "prise_en_charge_hospi": 0.08,
    "reclamation": 0.10,
    "resiliation": 0.05,
    "autre": 0.11,
}

TYPES_PIECES: dict[str, str] = {
    "devis_optique": "Devis optique",
    "devis_dentaire": "Devis dentaire",
    "facture": "Facture",
    "attestation": "Attestation",
    "rib": "RIB",
    "compte_rendu": "Compte rendu médical",
    "autre": "Autre pièce",
}

# Pièces attendues : chaque élément est un ensemble de types acceptés (« un devis optique OU
# dentaire » s'écrit {"devis_optique", "devis_dentaire"}).
PIECES_ATTENDUES: dict[str, tuple[frozenset[str], ...]] = {
    "question_remboursement": (frozenset({"facture"}),),
    "attestation": (),
    "devis": (frozenset({"devis_optique", "devis_dentaire"}),),
    "changement_situation": (frozenset({"rib"}),),
    "prise_en_charge_hospi": (frozenset({"compte_rendu"}),),
    "reclamation": (),
    "resiliation": (frozenset({"attestation"}),),
    "autre": (),
}

CANAUX: dict[str, float] = {"email": 0.53, "espace_adherent": 0.29, "courrier": 0.18}
"""Canaux écrits seulement (le téléphone est hors périmètre) ; parts du projet 1 renormalisées."""


def pieces_manquantes(motif: str, types_recus: list[str] | set[str]) -> list[str]:
    """Renvoie les pièces attendues pour ``motif`` qui ne figurent pas parmi ``types_recus``.

    Chaque pièce manquante est nommée par ses types acceptés joints par « | ».
    """
    if motif not in PIECES_ATTENDUES:
        raise KeyError(f"Motif inconnu : {motif}")
    recus = set(types_recus)
    return [
        " | ".join(sorted(acceptes)) for acceptes in PIECES_ATTENDUES[motif] if not acceptes & recus
    ]
