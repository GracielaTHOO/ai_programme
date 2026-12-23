"""Extraction des champs d'un devis et contrôle des pièces attendues (J3).

Les champs d'un devis sont lus par des règles (expressions régulières ancrées sur les libellés
du devis normalisé), chacun avec sa source : fichier, page et ligne d'où il vient. Un contrôle
de cohérence (total − Sécurité sociale = reste à charge) signale au gestionnaire un montant
probablement mal lu, plutôt que de le laisser passer.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from tridoc.classement import ILLISIBLE, Qualification, Source
from tridoc.lecture import Document
from tridoc.referentiel import pieces_manquantes

CHAMPS_DEVIS = ("montant_total", "part_secu", "reste_a_charge", "professionnel", "date")
TYPES_DEVIS = ("devis_optique", "devis_dentaire")

_MONTANT = r"([0-9][0-9 \u00a0\u202f]*(?:[.,][0-9]{2})?)"
MOTIFS_CHAMPS: dict[str, re.Pattern[str]] = {
    "montant_total": re.compile(rf"montant total[^:\n]*:\s*{_MONTANT}", re.IGNORECASE),
    "part_secu": re.compile(rf"s[ée]curit[ée] sociale\s*:\s*{_MONTANT}", re.IGNORECASE),
    "reste_a_charge": re.compile(rf"reste [àa] charge[^:\n]*:\s*{_MONTANT}", re.IGNORECASE),
    "date": re.compile(r"date du devis\s*:\s*(\d{2}/\d{2}/\d{4})", re.IGNORECASE),
}
TOLERANCE_EUROS = 0.005  # au centime près (marge pour l'arrondi des flottants)


@dataclass(frozen=True)
class Champ:
    valeur: str | None
    source: Source | None


@dataclass(frozen=True)
class ExtractionDevis:
    fichier: str
    champs: dict[str, Champ]
    alertes: tuple[str, ...]


def montant_vers_decimal(texte: str) -> str | None:
    """``"1 234,50"`` → ``"1234.50"`` ; ``None`` si le texte n'est pas un montant."""
    brut = re.sub(r"[\s\u00a0\u202f]", "", texte).replace(",", ".")
    try:
        return f"{float(brut):.2f}"
    except ValueError:
        return None


def _ligne(texte: str, debut: int) -> str:
    a = texte.rfind("\n", 0, debut) + 1
    b = texte.find("\n", debut)
    return texte[a : b if b >= 0 else len(texte)].strip()


def extraire_devis(doc: Document) -> ExtractionDevis:
    """Les 5 champs du brief, leur source, et les alertes de cohérence."""
    champs: dict[str, Champ] = {}
    for nom, motif in MOTIFS_CHAMPS.items():
        champs[nom] = Champ(None, None)
        for page in doc.pages:
            m = motif.search(page.texte)
            if not m:
                continue
            valeur = m.group(1) if nom == "date" else montant_vers_decimal(m.group(1))
            if valeur is not None:
                src = Source(doc.fichier, page.numero, _ligne(page.texte, m.start()))
                champs[nom] = Champ(valeur, src)
                break
    premiere = doc.pages[0]
    entete = next((x.strip() for x in premiere.texte.splitlines() if x.strip()), "")
    champs["professionnel"] = Champ(
        entete or None, Source(doc.fichier, premiere.numero, entete) if entete else None
    )

    alertes = [f"{nom} introuvable" for nom in CHAMPS_DEVIS if champs[nom].valeur is None]
    total, secu, rac = (champs[k].valeur for k in ("montant_total", "part_secu", "reste_a_charge"))
    if total and secu and rac and abs(float(total) - float(secu) - float(rac)) > TOLERANCE_EUROS:
        alertes.append("montants incohérents : total − Sécurité sociale ≠ reste à charge")
    return ExtractionDevis(doc.fichier, champs, tuple(alertes))


def meme_valeur(champ: str, attendu: str, obtenu: str | None) -> bool:
    """Comparaison tolérante à la casse pour le professionnel, exacte pour le reste."""
    if obtenu is None:
        return False
    if champ == "professionnel":
        return attendu.casefold() == obtenu.casefold()
    return attendu == obtenu


@dataclass(frozen=True)
class ControlePieces:
    manquantes: tuple[str, ...]
    a_verifier: tuple[str, ...]  # pièces illisibles : le gestionnaire doit regarder


def controler_pieces(q: Qualification) -> ControlePieces:
    """Pièces attendues pour le motif proposé et absentes des pièces reçues.

    Une pièce illisible peut être l'une des pièces attendues : on ne déclare pas « manquante »
    une pièce qui se cache peut-être dans un scan illisible (on réclamerait à l'adhérent un
    document qu'il a envoyé). Chaque pièce illisible couvre au plus une pièce attendue et part
    « à vérifier » chez le gestionnaire.
    """
    lisibles = [str(t.valeur) for t in q.types_pieces if t.valeur != ILLISIBLE]
    illisibles = [
        t.source.fichier for t in q.types_pieces if t.valeur == ILLISIBLE and t.source is not None
    ]
    manquantes = pieces_manquantes(str(q.motif.valeur), lisibles)
    return ControlePieces(tuple(manquantes[len(illisibles) :]), tuple(illisibles))
