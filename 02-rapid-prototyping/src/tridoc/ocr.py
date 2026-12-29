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
    confiance: float = 100.0  # confiance moyenne de Tesseract (0-100) ; 100 hors OCR


def _utile(texte: str) -> int:
    return sum(c.isalnum() for c in texte)


def ocr_image(image, langue: str = LANGUE) -> tuple[str, float]:
    """OCR d'une image PIL : texte reconstitué ligne par ligne et confiance moyenne (0-100).

    La confiance est la moyenne des confiances de Tesseract par mot, pondérée par la longueur
    des mots ; 0 si aucun mot n'est reconnu. Elle sert à repérer les pages illisibles.
    """
    d = pytesseract.image_to_data(
        image, lang=langue, config="--psm 3", output_type=pytesseract.Output.DICT
    )
    lignes: dict[tuple[int, int, int], list[str]] = {}
    poids = total = 0.0
    for i, mot in enumerate(d["text"]):
        mot = mot.strip()
        conf = float(d["conf"][i])
        if not mot or conf < 0:
            continue
        cle = (d["block_num"][i], d["par_num"][i], d["line_num"][i])
        lignes.setdefault(cle, []).append(mot)
        poids += len(mot)
        total += conf * len(mot)
    texte = "\n".join(" ".join(mots) for _, mots in sorted(lignes.items()))
    return texte, round(total / poids, 1) if poids else 0.0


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
                texte, methode, confiance = couche, "texte", 100.0
            else:
                image = document[i].render(scale=DPI_OCR / 72).to_pil().convert("L")
                (texte, confiance), methode = ocr_image(image), "ocr"
            duree = round(time.perf_counter() - debut, 3)
            pages.append(Page(chemin.name, i + 1, texte.strip(), methode, duree, confiance))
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
