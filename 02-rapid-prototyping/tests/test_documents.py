import io
import json

import pdfplumber
import pytest

from tridoc.documents import NIVEAUX, _couper, ecrire_demande, numeriser, pdf_texte
from tridoc.synth import generer


def _texte(pdf: bytes) -> str:
    with pdfplumber.open(io.BytesIO(pdf)) as doc:
        return "".join(p.extract_text() or "" for p in doc.pages)


def test_pdf_natif_reproductible_et_lisible():
    a = pdf_texte(["TITRE", "Montant total : 12,00 €"])
    assert a == pdf_texte(["TITRE", "Montant total : 12,00 €"])
    assert "Montant total : 12,00 €" in _texte(a)


def test_pdf_long_sur_plusieurs_pages():
    pdf = pdf_texte([f"ligne {i}" for i in range(60)])
    with pdfplumber.open(io.BytesIO(pdf)) as doc:
        assert len(doc.pages) == 2


def test_couper():
    assert _couper("a bb ccc dd", 5) == ["a bb", "ccc", "dd"]
    assert _couper("x\ny", 10) == ["x", "y"]


@pytest.mark.parametrize("niveau", sorted(NIVEAUX))
def test_scan_sans_couche_texte(niveau):
    scan = numeriser(pdf_texte(["Bonjour", "Texte de test"]), graine=1, niveau=niveau)
    assert scan.startswith(b"%PDF")
    assert _texte(scan).strip() == ""


def test_scan_deterministe():
    pdf = pdf_texte(["Bonjour"])
    assert numeriser(pdf, 5, "moyen") == numeriser(pdf, 5, "moyen")


def test_niveau_inconnu():
    with pytest.raises(ValueError):
        numeriser(pdf_texte(["x"]), 1, "illisible")


def test_ecrire_demande_sans_verite_terrain(tmp_path):
    demandes = generer(40, graine=2)
    courrier = next(d for d in demandes if d.canal == "courrier" and d.pieces)
    mail = next(d for d in demandes if d.canal != "courrier" and d.pieces)
    for d in (courrier, mail):
        ecrire_demande(d, tmp_path, graine=1)
        meta = json.loads((tmp_path / d.id / "meta.json").read_text(encoding="utf-8"))
        assert (tmp_path / d.id / meta["message"]).exists()
        assert len(meta["pieces"]) == len(d.pieces)
        assert not {"motif", "reclamation", "urgence", "pieces_manquantes"} & set(meta)
    assert (tmp_path / courrier.id / "courrier.pdf").exists()
    assert (tmp_path / mail.id / "message.txt").read_text(encoding="utf-8") == mail.texte
