"""Test de l'interface avec le banc d'essai de Streamlit (sans navigateur)."""

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from tridoc.jeu import ecrire_jeu  # noqa: E402
from tridoc.synth import generer  # noqa: E402

APP = str(Path(__file__).resolve().parents[1] / "app.py")


@pytest.fixture
def donnees(tmp_path, monkeypatch):
    demandes = [
        d
        for d in generer(60, graine=4)
        if d.canal != "courrier" and not any(p.degradation for p in d.pieces)
    ][:4]
    ecrire_jeu(demandes, tmp_path, graine=1)
    monkeypatch.setenv("TRIDOC_DONNEES", str(tmp_path))
    monkeypatch.setenv("TRIDOC_N_ENTRAINEMENT", "300")
    return tmp_path, demandes


def test_validation_en_un_clic(donnees):
    dossier, demandes = donnees
    at = AppTest.from_file(APP, default_timeout=120).run()
    assert not at.exception
    assert "Rien n'est envoyé" in at.info[0].value
    assert at.sidebar.metric[0].value == "4"
    choisie = at.sidebar.radio[0].value
    # Sans identifiant, la validation est refusée.
    at.button[0].click().run()
    assert at.error and "identifiant" in at.error[0].value
    at.sidebar.text_input[0].input("camille.gestion").run()
    at.toggle[0].set_value(not at.toggle[0].value)  # correction de la réclamation
    at.button[0].click().run()
    assert at.success and "reclamation" in at.success[0].value
    assert (dossier / choisie / "decision.json").exists()
    journal = (dossier / "journal_acces.jsonl").read_text(encoding="utf-8")
    assert '"consultation"' in journal and '"correction"' in journal
    assert at.sidebar.metric[0].value == "3"  # la demande traitée quitte la file


def test_dossier_absent(tmp_path, monkeypatch):
    monkeypatch.setenv("TRIDOC_DONNEES", str(tmp_path / "rien"))
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert at.error and "introuvable" in at.error[0].value
