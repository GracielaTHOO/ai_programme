"""Extraction du texte des documents, page par page, avec sa provenance.

Décision du J1 (``docs/01-decisions.md``) : OCR **local** (Tesseract, langue ``fra``). Rien ne
sort de la machine. Pour chaque page, on lit d'abord la couche texte du PDF ; si elle est vide
ou trop courte (scan), on rend la page en image et on la passe à Tesseract.

Chaque page renvoyée garde sa source (fichier, numéro de page, méthode) : c'est ce qui permet
à l'interface d'afficher, pour chaque sortie de l'IA, la page et l'extrait dont elle vient.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

import pdfplumber
import pypdfium2 as pdfium
import pytesseract

SEUIL_COUCHE_TEXTE = 20
"""En dessous de ce nombre de caractères utiles, la page est considérée comme un scan."""
DPI_OCR = 300
LANGUE = "fra"


@dataclass(frozen=True)
class Page:
    """Texte d'une page et sa provenance."""

    fichier: str
    numero: int  # à partir de 1
    texte: str
    methode: str  # "texte" (couche PDF), "ocr" (Tesseract) ou "message" (texte brut)
    duree_s: float


def _utile(texte: str) -> int:
    return sum(c.isalnum() for c in texte)


def ocr_image(image, langue: str = LANGUE) -> str:
    """OCR d'une image PIL avec Tesseract (segmentation automatique de la page)."""
    return pytesseract.image_to_string(image, lang=langue, config="--psm 3")


def extraire_pdf(chemin: Path, forcer_ocr: bool = False) -> list[Page]:
    """Texte de chaque page d'un PDF : couche texte si elle existe, sinon OCR."""
    pages: list[Page] = []
    with pdfplumber.open(chemin) as pdf:
        couches = [(p.extract_text() or "") for p in pdf.pages]
    document = pdfium.PdfDocument(chemin)
    try:
        for i, couche in enumerate(couches):
            debut = time.perf_counter()
            if not forcer_ocr and _utile(couche) >= SEUIL_COUCHE_TEXTE:
                texte, methode = couche, "texte"
            else:
                image = document[i].render(scale=DPI_OCR / 72).to_pil().convert("L")
                texte, methode = ocr_image(image), "ocr"
            pages.append(
                Page(
                    chemin.name,
                    i + 1,
                    texte.strip(),
                    methode,
                    round(time.perf_counter() - debut, 3),
                )
            )
    finally:
        document.close()
    return pages


def extraire_fichier(chemin: Path, forcer_ocr: bool = False) -> list[Page]:
    """Texte d'un fichier de demande : ``.txt`` (message) ou ``.pdf`` (courrier, pièce)."""
    suffixe = chemin.suffix.lower()
    if suffixe == ".txt":
        return [Page(chemin.name, 1, chemin.read_text(encoding="utf-8").strip(), "message", 0.0)]
    if suffixe == ".pdf":
        return extraire_pdf(chemin, forcer_ocr=forcer_ocr)
    raise ValueError(f"Format non pris en charge : {chemin.name}")
