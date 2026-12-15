import json

from discovery.cli import main


def test_cli_all(tmp_path, capsys):
    donnees = tmp_path / "demandes.csv"
    sortie = tmp_path / "results"
    main(["all", "--n", "800", "--donnees", str(donnees), "--sortie", str(sortie)])
    assert donnees.exists()
    base = json.loads((sortie / "baseline.json").read_text(encoding="utf-8"))
    assert base["nb_demandes"] == 800
    assert (sortie / "baseline_par_motif.csv").exists()
    assert (sortie / "dimensionnement.csv").exists()
    assert "central" in capsys.readouterr().out
