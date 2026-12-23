import pytest
from conftest import tesseract

from tridoc.cli import main
from tridoc.jeu import JEUX, demandes_du_jeu, lire_annotations


def test_generer_et_relire(tmp_path, capsys):
    main(["generer", "--jeu", "test", "--n", "5", "--donnees", str(tmp_path)])
    assert "5 demandes" in capsys.readouterr().out
    annotations = lire_annotations(tmp_path / "test")
    assert [a["id"] for a in annotations] == [d.id for d in demandes_du_jeu("test", 5)]
    assert (tmp_path / "test" / "D0005" / "meta.json").exists()


def test_generer_sans_fichiers(tmp_path):
    main(
        [
            "generer",
            "--jeu",
            "entrainement",
            "--n",
            "3",
            "--donnees",
            str(tmp_path),
            "--sans-fichiers",
        ]
    )
    assert len(lire_annotations(tmp_path / "entrainement")) == 3
    assert not (tmp_path / "entrainement" / "T0001").exists()


def test_jeux_disjoints():
    assert JEUX["test"]["graine"] != JEUX["entrainement"]["graine"]
    textes_test = {d.texte for d in demandes_du_jeu("test", 50)}
    assert demandes_du_jeu("entrainement", 1)[0].id.startswith("T")
    assert len(textes_test) > 40


def test_ocr_sans_documents(tmp_path):
    with pytest.raises(SystemExit):
        main(["ocr", "--n", "2", "--donnees", str(tmp_path)])


@tesseract
def test_ocr_bout_en_bout(tmp_path, capsys):
    main(["generer", "--n", "4", "--donnees", str(tmp_path)])
    main(["ocr", "--n", "4", "--donnees", str(tmp_path), "--sortie", str(tmp_path / "res")])
    assert (tmp_path / "res" / "ocr_detail_test.csv").exists()
    assert "cer_moyen" in capsys.readouterr().out


def test_evaluer_sans_documents(tmp_path):
    with pytest.raises(SystemExit):
        main(["evaluer", "--n", "2", "--donnees", str(tmp_path)])


@tesseract
def test_evaluer_bout_en_bout(tmp_path, capsys):
    main(["generer", "--n", "3", "--donnees", str(tmp_path)])
    main(["generer-devis", "--n", "4", "--donnees", str(tmp_path)])
    sortie = tmp_path / "res"
    main(["evaluer", "--n", "3", "--donnees", str(tmp_path), "--sortie", str(sortie)])
    assert (sortie / "metriques_qualification.json").exists()
    assert (sortie / "confusion_motif.csv").exists()
    assert "robustesse" in capsys.readouterr().out


def test_evaluer_sans_devis(tmp_path):
    main(["generer", "--n", "2", "--donnees", str(tmp_path)])
    with pytest.raises(SystemExit):
        main(["evaluer", "--n", "2", "--donnees", str(tmp_path), "--sortie", str(tmp_path)])


def test_evaluer_llm_exige_un_accord(tmp_path):
    with pytest.raises(PermissionError):
        main(["evaluer-llm", "--sortie", str(tmp_path)])


def test_generer_devis(tmp_path, capsys):
    main(["generer-devis", "--n", "3", "--donnees", str(tmp_path), "--sans-fichiers"])
    assert "3 devis" in capsys.readouterr().out
    assert len(lire_annotations(tmp_path / "devis")) == 3
