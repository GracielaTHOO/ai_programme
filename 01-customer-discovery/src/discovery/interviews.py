"""Codage des entretiens : des transcriptions Markdown annotées à une matrice douleurs × rôles.

Format d'un entretien (``docs/entretiens/E*.md``) :

    ---
    id: E1
    role: gestionnaire
    persona: Karim
    ---
    > « Je jongle entre quatre fenêtres. » {douleur=recherche_info; gravite=3}

Chaque annotation ``{douleur=<code>; gravite=<1-3>}`` code la citation qui la précède sur
la même ligne. Les codes autorisés sont dans ``DOULEURS`` : un code inconnu est une erreur,
pour éviter qu'une faute de frappe crée une douleur fantôme.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DOULEURS: dict[str, str] = {
    "recherche_info": "Chercher l'information dans plusieurs outils",
    "tri_manuel": "Lire et qualifier chaque demande à la main",
    "reponses_repetitives": "Rédiger encore et encore les mêmes réponses",
    "pieces_manquantes": "Pièce manquante découverte tard, aller-retour avec l'adhérent",
    "relances": "Relances d'adhérents sans réponse ou mal compris",
    "file_invisible": "Pas de vue sur la file, les priorités et les délais",
    "courrier_numerisation": "Courriers papier lents à numériser et indexer",
    "reclamation_mal_routee": "Réclamations noyées dans le flux standard",
    "peur_erreur_ia": "Crainte qu'une IA réponde faux à un adhérent",
    "conformite_donnees_sante": "Données de santé : RGPD, HDS, traçabilité",
    "integration_si": "Outil de plus, non intégré au SI existant",
    "delai_reponse": "Attendre plusieurs jours une réponse",
    "reponse_incomprehensible": "Réponse générique ou jargonneuse",
}

# Codes qui expriment une condition d'acceptation plutôt qu'un problème à résoudre :
# ils ne désignent pas un cas d'usage, ils encadrent la solution.
CONTRAINTES: frozenset[str] = frozenset(
    {"peur_erreur_ia", "conformite_donnees_sante", "integration_si"}
)

ROLES: tuple[str, ...] = (
    "gestionnaire",
    "superviseure",
    "reclamations",
    "dsi",
    "dpo",
    "adherent",
)

_ANNOTATION = re.compile(r"\{([^{}]*)\}")
_CITATION = re.compile(r"«\s*(.+?)\s*»")


@dataclass(frozen=True)
class Mention:
    """Une citation codée dans un entretien."""

    entretien: str
    role: str
    douleur: str
    gravite: int
    citation: str


def _lire_entete(lignes: list[str], source: str) -> tuple[dict[str, str], int]:
    if not lignes or lignes[0].strip() != "---":
        raise ValueError(f"{source} : en-tête '---' manquant en première ligne")
    entete: dict[str, str] = {}
    for i, ligne in enumerate(lignes[1:], start=1):
        if ligne.strip() == "---":
            return entete, i + 1
        cle, sep, valeur = ligne.partition(":")
        if not sep:
            raise ValueError(f"{source} : ligne d'en-tête invalide : {ligne!r}")
        entete[cle.strip()] = valeur.strip()
    raise ValueError(f"{source} : en-tête non fermé")


def _lire_annotation(brut: str, source: str) -> tuple[str, int]:
    champs: dict[str, str] = {}
    for morceau in brut.split(";"):
        cle, sep, valeur = morceau.partition("=")
        if not sep:
            raise ValueError(f"{source} : annotation invalide {{{brut}}}")
        champs[cle.strip()] = valeur.strip()
    douleur = champs.get("douleur", "")
    if douleur not in DOULEURS:
        raise ValueError(f"{source} : douleur inconnue {douleur!r}")
    try:
        gravite = int(champs.get("gravite", ""))
    except ValueError as exc:
        raise ValueError(f"{source} : gravité manquante ou non entière") from exc
    if gravite not in (1, 2, 3):
        raise ValueError(f"{source} : gravité hors de 1-3 ({gravite})")
    return douleur, gravite


def lire_entretien(texte: str, source: str = "<texte>") -> list[Mention]:
    """Extrait les mentions codées d'une transcription."""
    lignes = texte.splitlines()
    entete, debut = _lire_entete(lignes, source)
    for cle in ("id", "role"):
        if cle not in entete:
            raise ValueError(f"{source} : champ d'en-tête '{cle}' manquant")
    role = entete["role"]
    if role not in ROLES:
        raise ValueError(f"{source} : rôle inconnu {role!r}")

    mentions = []
    for num, ligne in enumerate(lignes[debut:], start=debut + 1):
        for brut in _ANNOTATION.findall(ligne):
            douleur, gravite = _lire_annotation(brut, f"{source}:{num}")
            citation = _CITATION.search(ligne)
            mentions.append(
                Mention(
                    entretien=entete["id"],
                    role=role,
                    douleur=douleur,
                    gravite=gravite,
                    citation=citation.group(1) if citation else "",
                )
            )
    return mentions


def lire_dossier(dossier: Path) -> pd.DataFrame:
    """Lit tous les ``E*.md`` d'un dossier et renvoie une ligne par mention."""
    fichiers = sorted(Path(dossier).glob("E*.md"))
    if not fichiers:
        raise ValueError(f"Aucun entretien E*.md dans {dossier}")
    mentions = [m for f in fichiers for m in lire_entretien(f.read_text("utf-8"), f.name)]
    return pd.DataFrame([m.__dict__ for m in mentions])


def matrice_douleurs(mentions: pd.DataFrame) -> pd.DataFrame:
    """Matrice douleurs × rôles (gravité maximale citée), avec nature et score de priorité.

    score = nombre d'entretiens qui citent la douleur × gravité moyenne.
    Une douleur citée par plusieurs rôles différents pèse plus qu'une douleur répétée
    par une seule personne.
    """
    if mentions.empty:
        raise ValueError("Aucune mention à agréger")
    pivot = mentions.pivot_table(
        index="douleur", columns="role", values="gravite", aggfunc="max", fill_value=0
    )
    pivot = pivot.reindex(columns=[r for r in ROLES if r in pivot.columns])
    g = mentions.groupby("douleur")
    pivot["nb_entretiens"] = g["entretien"].nunique()
    moyenne = g["gravite"].mean()
    pivot["gravite_moyenne"] = moyenne.round(2)
    pivot["score"] = (pivot["nb_entretiens"] * moyenne).round(2)
    pivot.insert(
        0, "nature", ["contrainte" if d in CONTRAINTES else "douleur" for d in pivot.index]
    )
    pivot.insert(0, "libelle", [DOULEURS[d] for d in pivot.index])
    return pivot.sort_values(["score", "nb_entretiens"], ascending=False)
