import pytest
from conftest import tesseract

from tridoc.documents import numeriser, pdf_texte
from tridoc.mesures import cer
from tridoc.ocr import extraire_fichier

LIGNES = ["OPTIQUE DU PORT", "Montant total : 569,00 €", "Reste à charge : 559,91 €"]


def test_couche_texte(tmp_path):
    chemin = tmp_path / "natif.pdf"
    chemin.write_bytes(pdf_texte(LIGNES))
    (page,) = extraire_fichier(chemin)
    assert page.methode == "texte" and page.numero == 1 and page.fichier == "natif.pdf"
    assert "569,00 €" in page.texte


def test_message_texte(tmp_path):
    chemin = tmp_path / "message.txt"
    chemin.write_text("  Bonjour  \n", encoding="utf-8")
    (page,) = extraire_fichier(chemin)
    assert page.texte == "Bonjour" and page.methode == "message"


def test_format_non_pris_en_charge(tmp_path):
    with pytest.raises(ValueError):
        extraire_fichier(tmp_path / "photo.heic")


@tesseract
def test_ocr_scan_leger(tmp_path):
    chemin = tmp_path / "scan.pdf"
    chemin.write_bytes(numeriser(pdf_texte(LIGNES), graine=3, niveau="leger"))
    (page,) = extraire_fichier(chemin)
    assert page.methode == "ocr"
    assert cer("\n".join(LIGNES), page.texte) < 0.05


@tesseract
def test_forcer_ocr(tmp_path):
    chemin = tmp_path / "natif.pdf"
    chemin.write_bytes(pdf_texte(LIGNES))
    (page,) = extraire_fichier(chemin, forcer_ocr=True)
    assert page.methode == "ocr" and "Montant" in page.texte
