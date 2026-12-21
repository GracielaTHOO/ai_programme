import shutil

import pytest
from tests_chemins import ENTRETIENS

from discovery.cli import main
from discovery.report import FICHIERS_REQUIS, _cellule, generer_rapport


@pytest.fixture(scope="module")
def resultats(tmp_path_factory):
    dossier = tmp_path_factory.mktemp("res")
    args = ["all", "--n", "1500", "--donnees", str(dossier / "d.csv"), "--sortie", str(dossier)]
    main([*args, "--entretiens", str(ENTRETIENS)])
    return dossier


def test_rapport_complet_et_deterministe(resultats):
    page = generer_rapport(resultats)
    assert page.startswith("<!DOCTYPE html>")
    for titre in ("Où part l'effort", "Douleurs", "Simulation", "Priorisation", "Dimensionnement"):
        assert titre in page
    assert "fictives" in page
    assert generer_rapport(resultats) == page
    assert (resultats / "rapport.html").read_text(encoding="utf-8") == page


def test_fichier_manquant(resultats, tmp_path):
    for nom in FICHIERS_REQUIS[:-1]:
        shutil.copy(resultats / nom, tmp_path / nom)
    with pytest.raises(FileNotFoundError, match="priorisation.csv"):
        generer_rapport(tmp_path)


@pytest.mark.parametrize(
    "valeur, fmt, attendu",
    [
        (0.364, "%", ("36 %", True)),
        (1234.5, "1", ("1\u202f234,5", True)),
        (8.0, "1", ("8", True)),
        (True, None, ("oui", False)),
        ("tri_auto", None, ("tri auto", False)),
        (float("nan"), None, ("–", True)),
    ],
)
def test_format_cellule(valeur, fmt, attendu):
    assert _cellule(valeur, fmt) == attendu


def test_html_echappe(resultats, tmp_path):
    for nom in FICHIERS_REQUIS:
        shutil.copy(resultats / nom, tmp_path / nom)
    chemin = tmp_path / "priorisation.csv"
    chemin.write_text(chemin.read_text("utf-8").replace("Envoi", "<script>Envoi"), "utf-8")
    assert "<script>" not in generer_rapport(tmp_path)
