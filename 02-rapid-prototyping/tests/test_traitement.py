import json

import pytest

from tridoc.classement import Decision, Qualification, Source
from tridoc.extraction import ControlePieces, ExtractionDevis
from tridoc.jeu import ecrire_jeu
from tridoc.lecture import DemandeLue, Document
from tridoc.ocr import Page
from tridoc.synth import generer
from tridoc.traitement import (
    DECISION,
    Proposition,
    enregistrer_decision,
    lire_decision,
    pseudonyme,
    traiter,
    valeurs_proposees,
)


@pytest.fixture
def dossier(tmp_path):
    demandes = generer(80, graine=4)
    natives = [
        d for d in demandes if d.canal != "courrier" and not any(p.degradation for p in d.pieces)
    ]
    choix = [
        next(d for d in natives if any(p.type.startswith("devis") for p in d.pieces)),
        next(d for d in natives if not d.pieces),
    ]
    ecrire_jeu(choix, tmp_path / "jeu", graine=1)
    return tmp_path / "jeu", choix


def test_proposition_avec_devis(dossier, classeur):
    rep, (avec_devis, _) = dossier
    p = traiter(rep / avec_devis.id, classeur)
    assert p.devis and p.duree_s >= 0
    valeurs = valeurs_proposees(p)
    assert {"motif", "reclamation", "urgence"} <= set(valeurs)
    assert any(k.startswith("devis:") and k.endswith(":montant_total") for k in valeurs)
    assert p.priorite in {0, 1, 2, 3}


def test_decision_et_journal_minimise(dossier, classeur, tmp_path):
    rep, (avec_devis, sans_piece) = dossier
    journal = tmp_path / "journal.jsonl"
    p = traiter(rep / avec_devis.id, classeur)
    cle = next(k for k in valeurs_proposees(p) if k.endswith(":montant_total"))
    corriges = enregistrer_decision(
        rep / avec_devis.id, p, {cle: "1.00", "urgence": True}, "camille.gestion", journal
    )
    assert cle in corriges
    decision = lire_decision(rep / avec_devis.id)
    assert decision["retenu"][cle] == "1.00" and decision["propose"][cle] != "1.00"
    assert decision["gestionnaire"] == pseudonyme("camille.gestion")

    q = traiter(rep / sans_piece.id, classeur)
    assert enregistrer_decision(rep / sans_piece.id, q, {}, "camille.gestion", journal) == []

    brut = journal.read_text(encoding="utf-8")
    lignes = [json.loads(x) for x in brut.splitlines()]
    assert [x["action"] for x in lignes] == ["correction", "validation"]
    # Ni le nom du gestionnaire, ni la valeur corrigée, ni le texte de la demande.
    assert "camille" not in brut and "1.00" not in brut
    assert avec_devis.texte[:20] not in brut


def test_champ_inconnu_refuse(dossier, classeur, tmp_path):
    rep, (d, _) = dossier
    p = traiter(rep / d.id, classeur)
    with pytest.raises(KeyError):
        enregistrer_decision(rep / d.id, p, {"iban": "x"}, "u", tmp_path / "j.jsonl")
    assert not (rep / d.id / DECISION).exists()
    assert lire_decision(rep / d.id) is None


def test_a_verifier_et_priorite():
    msg = Document("m.txt", (Page("m.txt", 1, "x", "message", 0.0),))
    lue = DemandeLue("D1", "email", "2026-12-01", "", msg, ())
    non = Decision(False, 1.0, None, "regle")
    oui = Decision(True, 1.0, None, "regle")
    motif = Decision("autre", 1.0, Source("m.txt", 1, ""), "modele")
    illisible = Qualification("D1", (), motif, non, non, message_lisible=False)
    devis = ExtractionDevis("V.pdf", {}, ("date introuvable",))
    p = Proposition(lue, illisible, ControlePieces((), ("P1.pdf",)), (devis,), 0.1)
    assert len(p.a_verifier) == 3 and p.priorite == 2

    vide = ControlePieces((), ())
    assert Proposition(lue, Qualification("D1", (), motif, oui, non), vide, (), 0).priorite == 0
    assert Proposition(lue, Qualification("D1", (), motif, non, oui), vide, (), 0).priorite == 1
    assert Proposition(lue, Qualification("D1", (), motif, non, non), vide, (), 0).priorite == 3
