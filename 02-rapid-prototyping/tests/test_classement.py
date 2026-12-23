import numpy as np
import pytest

from tridoc.classement import (
    ILLISIBLE,
    Classeur,
    jetons_pieces,
    localiser,
    seuil_pour_rappel,
    texte_message_entrainement,
    urgence,
)
from tridoc.lecture import DemandeLue, Document
from tridoc.ocr import Page
from tridoc.synth import generer


def _doc(nom: str, *textes: str) -> Document:
    return Document(nom, tuple(Page(nom, i, t, "message", 0.0) for i, t in enumerate(textes, 1)))


def _lue(texte: str, pieces=(), date="2026-12-01", objet="") -> DemandeLue:
    return DemandeLue("X1", "email", date, objet, _doc("message.txt", texte), tuple(pieces))


def test_seuil_pour_rappel():
    proba = np.array([0.1, 0.2, 0.9, 0.8, 0.3, 0.6])
    y = np.array([0, 0, 1, 1, 0, 1])
    assert seuil_pour_rappel(proba, y, 1.0) == pytest.approx(0.6)
    assert seuil_pour_rappel(proba, y, 0.6) == pytest.approx(0.8)  # un positif peut manquer
    with pytest.raises(ValueError):
        seuil_pour_rappel(proba, np.zeros(6), 0.9)


def test_jetons_et_textes():
    assert jetons_pieces(["devis_optique", "rib"]) == "piecedevisoptique piecerib"
    d = next(x for x in generer(30, graine=1) if x.canal == "courrier")
    assert "Mutuelle Alizé" in texte_message_entrainement(d)


def test_localiser_renvoie_la_phrase():
    doc = _doc("m.txt", "Bonjour.", "Je souhaite résilier. Merci.")
    src = localiser(doc, ["inconnu", "résilier"])
    assert (src.fichier, src.page, src.extrait) == ("m.txt", 2, "Je souhaite résilier.")
    assert localiser(doc, ["absent"]).extrait == "Bonjour."


def test_urgence_explicite_et_negation():
    assert urgence(_lue("C'est urgent, merci.")).valeur is True
    assert urgence(_lue("Opération après-demain.")).valeur is True
    assert urgence(_lue("Rien d'urgent, merci.")).valeur is False
    assert urgence(_lue("Bonjour, une question.")).source is None


def test_urgence_hospitalisation_proche():
    cr = _doc("cr.pdf", "COMPTE RENDU\nHospitalisation programmée le 05/12/2026.")
    loin = _doc("cr.pdf", "Hospitalisation programmée le 20/01/2027.")
    faux = _doc("cr.pdf", "Hospitalisation programmée le 45/13/2026.")
    d = urgence(_lue("Prise en charge svp", [cr]))
    assert d.valeur is True and d.source.fichier == "cr.pdf"
    assert urgence(_lue("Prise en charge svp", [loin])).valeur is False
    assert urgence(_lue("Prise en charge svp", [faux])).valeur is False


def test_typage(classeur: Classeur):
    devis = _doc("p.pdf", "OPTIQUE DU PORT\nDEVIS NORMALISÉ OPTIQUE\nMontant total : 569,00 €")
    rib = _doc("r.pdf", "RELEVÉ D'IDENTITÉ BANCAIRE\nIBAN : FR76 9999 9000 0000 0000 0000 000")
    assert classeur.typer(devis).valeur == "devis_optique"
    t = classeur.typer(rib)
    assert t.valeur == "rib" and t.source.fichier == "r.pdf" and 0 < t.confiance <= 1
    assert classeur.typer(_doc("s.pdf", "~~ ~ ..")).valeur == ILLISIBLE


def test_qualification_complete(classeur: Classeur):
    rib = _doc("r.pdf", "RELEVÉ D'IDENTITÉ BANCAIRE\nIBAN : FR76 9999 9000 0000 0000 0000 000")
    q = classeur.qualifier(_lue("Merci d'enregistrer mon nouveau RIB.", [rib], objet="RIB"))
    assert q.motif.valeur == "changement_situation"
    assert q.motif.source.fichier == "message.txt"
    assert q.reclamation.valeur is False and q.reclamation.source is None
    assert [t.valeur for t in q.types_pieces] == ["rib"]


def test_reclamation_detectee_avec_source(classeur: Classeur):
    q = classeur.qualifier(
        _lue("Je conteste formellement votre décision, je saisirai le médiateur.")
    )
    assert q.reclamation.valeur is True
    assert q.reclamation.source.extrait
    assert classeur.seuil_reclamation > 0


def test_page_peu_sure_est_illisible(classeur: Classeur):
    texte = "RELEVÉ D'IDENTITÉ BANCAIRE\nIBAN : FR76 9999 9000 0000 0000 0000 000"
    peu_sur = Document("r.pdf", (Page("r.pdf", 1, texte, "ocr", 0.0, 60.0),))
    assert classeur.typer(peu_sur).valeur == ILLISIBLE
    q = classeur.qualifier(DemandeLue("X", "courrier", "2026-12-01", "", peu_sur, ()))
    assert q.message_lisible is False
