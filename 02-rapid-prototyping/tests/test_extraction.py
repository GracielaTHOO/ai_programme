import pytest

from tridoc.classement import Decision, Qualification, Source
from tridoc.extraction import (
    controler_pieces,
    extraire_devis,
    meme_valeur,
    montant_vers_decimal,
)
from tridoc.lecture import Document
from tridoc.ocr import Page

DEVIS = """CABINET DENTAIRE DES TILLEULS
DEVIS POUR TRAITEMENT ET ACTES BUCCO-DENTAIRES
Date du devis : 12/11/2026
Montant total des honoraires : 1 450,00 €
Remboursement Sécurité sociale : 195,00 €
Reste à charge : 1 255,00 €"""


def _doc(*textes, confiance=100.0):
    return Document(
        "V1.pdf",
        tuple(Page("V1.pdf", i, t, "ocr", 0.0, confiance) for i, t in enumerate(textes, 1)),
    )


@pytest.mark.parametrize(
    ("texte", "attendu"),
    [
        ("1 450,00", "1450.00"),
        ("9,09 ", "9.09"),
        ("12", "12.00"),
        ("1\u202f234,5", "1234.50"),
        ("abc", None),
    ],
)
def test_montant(texte, attendu):
    assert montant_vers_decimal(texte) == attendu


def test_extraction_complete_avec_sources():
    ext = extraire_devis(_doc(DEVIS))
    valeurs = {k: c.valeur for k, c in ext.champs.items()}
    assert valeurs == {
        "montant_total": "1450.00",
        "part_secu": "195.00",
        "reste_a_charge": "1255.00",
        "date": "12/11/2026",
        "professionnel": "CABINET DENTAIRE DES TILLEULS",
    }
    assert ext.alertes == ()
    src = ext.champs["reste_a_charge"].source
    assert (src.fichier, src.page, src.extrait) == ("V1.pdf", 1, "Reste à charge : 1 255,00 €")


def test_alertes_incoherence_et_champ_manquant():
    faux = DEVIS.replace("1 255,00", "1 255,01")
    assert any("incohérents" in a for a in extraire_devis(_doc(faux)).alertes)
    sans_date = DEVIS.replace("Date du devis : 12/11/2026\n", "")
    assert extraire_devis(_doc(sans_date)).alertes == ("date introuvable",)
    vide = extraire_devis(_doc(""))
    assert vide.champs["professionnel"].valeur is None and len(vide.alertes) == 5


def test_champ_sur_deuxieme_page():
    p1, p2 = DEVIS.split("Montant total")
    ext = extraire_devis(_doc(p1, "Montant total" + p2))
    assert ext.champs["montant_total"].source.page == 2


def test_meme_valeur():
    assert meme_valeur("professionnel", "Optique du Port", "OPTIQUE DU PORT")
    assert not meme_valeur("montant_total", "12.00", None)
    assert not meme_valeur("montant_total", "12.00", "12.01")


def _q(motif, *types):
    d = [Decision(t, 1.0, Source(f"P{i}.pdf", 1, ""), "modele") for i, t in enumerate(types)]
    neutre = Decision(False, 1.0, None, "regle")
    return Qualification("D1", tuple(d), Decision(motif, 1.0, None, "modele"), neutre, neutre)


def test_controle_des_pieces():
    assert controler_pieces(_q("changement_situation", "rib")).manquantes == ()
    c = controler_pieces(_q("devis", "facture"))
    assert c.manquantes == ("devis_dentaire | devis_optique",) and c.a_verifier == ()
    # Le devis est peut-être la pièce illisible : à vérifier, pas « manquant ».
    c = controler_pieces(_q("devis", "facture", "illisible"))
    assert c.manquantes == () and c.a_verifier == ("P1.pdf",)
