"""Rendu des demandes synthétiques en fichiers : PDF natifs, courriers et scans simulés.

Un « scan » est un PDF sans couche texte : la page est rendue en image, légèrement tournée,
floutée, bruitée et compressée en JPEG, comme une numérisation de courrier ou une photo prise
au téléphone. Seul l'OCR peut alors en extraire le texte.
"""

from __future__ import annotations

import io
import json
import random
import time
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image, ImageFilter
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from tridoc.lecture import CACHE
from tridoc.synth import Demande, Piece

LARGEUR, HAUTEUR = A4
DATE_PDF = time.gmtime(1_767_225_600)  # 1er janvier 2026, format attendu par Pillow
# Paramètres de dégradation par niveau : résolution, rotation max (°), flou (rayon), grain,
# qualité JPEG. « fort » imite une photo de téléphone en mauvaise lumière.
NIVEAUX: dict[str, dict[str, tuple[float, float]]] = {
    "leger": {
        "dpi": (200, 200),
        "rot": (-0.8, 0.8),
        "flou": (0.2, 0.5),
        "grain": (0.04, 0.08),
        "jpeg": (70, 85),
    },
    "moyen": {
        "dpi": (150, 150),
        "rot": (-1.8, 1.8),
        "flou": (0.6, 1.0),
        "grain": (0.10, 0.16),
        "jpeg": (45, 60),
    },
    "fort": {
        "dpi": (110, 110),
        "rot": (-3.0, 3.0),
        "flou": (0.9, 1.4),
        "grain": (0.16, 0.24),
        "jpeg": (25, 40),
    },
}


def pdf_texte(lignes: list[str], titre: str = "") -> bytes:
    """PDF A4 natif (avec couche texte) contenant ``lignes``, une par ligne, retour auto."""
    tampon = io.BytesIO()
    c = canvas.Canvas(tampon, pagesize=A4, invariant=1)  # invariant : octets reproductibles
    if titre:
        c.setTitle(titre)
    y = HAUTEUR - 72
    for i, ligne in enumerate(lignes):
        c.setFont("Helvetica-Bold" if i == 0 else "Helvetica", 13 if i == 0 else 11)
        for morceau in _couper(ligne, 85):
            if y < 72:
                c.showPage()
                y = HAUTEUR - 72
                c.setFont("Helvetica", 11)
            c.drawString(64, y, morceau)
            y -= 18
        y -= 6
    c.showPage()
    c.save()
    return tampon.getvalue()


def _couper(texte: str, largeur: int) -> list[str]:
    """Coupe ``texte`` en lignes d'au plus ``largeur`` caractères (sur les espaces)."""
    lignes: list[str] = []
    for paragraphe in texte.split("\n"):
        courant = ""
        for mot in paragraphe.split(" "):
            if courant and len(courant) + 1 + len(mot) > largeur:
                lignes.append(courant)
                courant = mot
            else:
                courant = f"{courant} {mot}" if courant else mot
        lignes.append(courant)
    return lignes


def lignes_courrier(demande: Demande) -> list[str]:
    """Mise en page d'un courrier papier à partir du texte de la demande."""
    return [
        demande.adherent,
        f"N° adhérent : {demande.numero_adherent}",
        "Mutuelle Alizé - Service adhérents",
        f"Objet : {demande.objet or 'Ma demande'}",
        *demande.texte.split("\n\n"),
    ]


def numeriser(pdf: bytes, graine: int, niveau: str = "leger") -> bytes:
    """Transforme un PDF natif en scan : images dégradées, sans couche texte."""
    if niveau not in NIVEAUX:
        raise ValueError(f"Niveau de dégradation inconnu : {niveau}")
    p = NIVEAUX[niveau]
    rng = random.Random(graine)
    dpi = int(p["dpi"][0])
    document = pdfium.PdfDocument(pdf)
    images = []
    for page in document:
        img = page.render(scale=dpi / 72).to_pil().convert("L")
        img = img.rotate(
            rng.uniform(*p["rot"]), expand=False, fillcolor=255, resample=Image.Resampling.BILINEAR
        )
        img = img.filter(ImageFilter.GaussianBlur(rng.uniform(*p["flou"])))
        img = _bruiter(img, rng, alpha=rng.uniform(*p["grain"]))
        tampon = io.BytesIO()
        img.save(tampon, format="JPEG", quality=rng.randint(*map(int, p["jpeg"])))
        images.append(Image.open(io.BytesIO(tampon.getvalue())))
    document.close()
    sortie = io.BytesIO()
    # Dates fixes : sinon Pillow écrit l'heure courante et deux rendus diffèrent d'une seconde.
    images[0].save(
        sortie,
        format="PDF",
        resolution=dpi,
        save_all=True,
        append_images=images[1:],
        creationDate=DATE_PDF,
        modDate=DATE_PDF,
    )
    return sortie.getvalue()


def _bruiter(img: Image.Image, rng: random.Random, alpha: float) -> Image.Image:
    """Ajoute un grain de numérisation déterministe (bruit uniforme tiré de ``rng``)."""
    bruit = Image.frombytes("L", img.size, rng.randbytes(img.size[0] * img.size[1]))
    return Image.blend(img, bruit, alpha)


def rendre_piece(piece: Piece, graine: int) -> bytes:
    pdf = pdf_texte(piece.lignes, titre=piece.id)
    return numeriser(pdf, graine, piece.degradation) if piece.degradation else pdf


def ecrire_demande(demande: Demande, dossier: Path, graine: int) -> None:
    """Écrit une demande dans ``dossier/<id>/`` : message, pièces, ``meta.json``.

    ``meta.json`` contient ce que le SI fournirait (canal, date, objet), jamais la vérité terrain.
    Pour un courrier, l'objet n'est connu qu'en lisant le scan : il est laissé vide.
    """
    rep = dossier / demande.id
    rep.mkdir(parents=True, exist_ok=True)
    # Le cache d'OCR est indexé par nom de fichier : il ne doit pas survivre à une réécriture.
    (rep / CACHE).unlink(missing_ok=True)
    meta = {
        "id": demande.id,
        "canal": demande.canal,
        "date_reception": demande.date_reception,
        "objet": "" if demande.canal == "courrier" else demande.objet,
        "pieces": [],
    }
    if demande.canal == "courrier":
        courrier = numeriser(
            pdf_texte(lignes_courrier(demande)), graine, demande.degradation_courrier
        )
        (rep / "courrier.pdf").write_bytes(courrier)
        meta["message"] = "courrier.pdf"
    else:
        (rep / "message.txt").write_text(demande.texte, encoding="utf-8")
        meta["message"] = "message.txt"
    for i, piece in enumerate(demande.pieces):
        nom = f"{piece.id}.pdf"
        (rep / nom).write_bytes(rendre_piece(piece, graine * 1000 + i))
        meta["pieces"].append(nom)
    (rep / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
