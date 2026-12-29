"""Lecture d'une demande reçue : métadonnées du SI, texte du message et des pièces.

C'est l'entrée du prototype : il ne voit que ce que le SI lui donnerait (``meta.json`` et les
fichiers), jamais la vérité terrain. Le texte extrait est mis en cache dans ``.ocr.json`` à côté
des fichiers pour ne pas relancer l'OCR à chaque évaluation.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from tridoc.ocr import Page, extraire_fichier

CACHE = ".ocr.json"


@dataclass(frozen=True)
class Document:
    """Un fichier de la demande et ses pages."""

    fichier: str
    pages: tuple[Page, ...]

    @property
    def texte(self) -> str:
        return "\n".join(p.texte for p in self.pages)


@dataclass(frozen=True)
class DemandeLue:
    """Ce que le prototype sait d'une demande après lecture."""

    id: str
    canal: str
    date_reception: str
    objet: str
    message: Document
    pieces: tuple[Document, ...]

    @property
    def duree_lecture_s(self) -> float:
        docs = (self.message, *self.pieces)
        return round(sum(p.duree_s for d in docs for p in d.pages), 3)


def _lire_cache(rep: Path) -> dict[str, list[dict]]:
    chemin = rep / CACHE
    if chemin.exists():
        return json.loads(chemin.read_text(encoding="utf-8"))
    return {}


def lire_demande(rep: Path, cache: bool = True) -> DemandeLue:
    """Lit ``rep/meta.json`` et extrait le texte de chaque fichier (OCR si besoin)."""
    meta = json.loads((rep / "meta.json").read_text(encoding="utf-8"))
    memo = _lire_cache(rep) if cache else {}
    modifie = False

    def document(nom: str) -> Document:
        nonlocal modifie
        if nom not in memo:
            memo[nom] = [asdict(p) for p in extraire_fichier(rep / nom)]
            modifie = True
        return Document(nom, tuple(Page(**p) for p in memo[nom]))

    lue = DemandeLue(
        id=meta["id"],
        canal=meta["canal"],
        date_reception=meta["date_reception"],
        objet=meta.get("objet", ""),
        message=document(meta["message"]),
        pieces=tuple(document(nom) for nom in meta["pieces"]),
    )
    if cache and modifie:
        (rep / CACHE).write_text(json.dumps(memo, ensure_ascii=False), encoding="utf-8")
    return lue
