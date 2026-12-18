import json
from pathlib import Path

from discovery.cli import main

ENTRETIENS = Path(__file__).resolve().parents[1] / "docs" / "entretiens"


def test_cli_all(tmp_path, capsys):
    donnees = tmp_path / "demandes.csv"
    sortie = tmp_path / "results"
    args = ["all", "--n", "800", "--donnees", str(donnees), "--sortie", str(sortie)]
    main([*args, "--entretiens", str(ENTRETIENS)])
    assert donnees.exists()
    base = json.loads((sortie / "baseline.json").read_text(encoding="utf-8"))
    assert base["nb_demandes"] == 800
    assert (sortie / "baseline_par_motif.csv").exists()
    assert (sortie / "dimensionnement.csv").exists()
    assert (sortie / "douleurs.csv").exists()
    assert (sortie / "simulation.csv").exists()
    assert (sortie / "simulation_sensibilite.csv").exists()
    assert (sortie / "priorisation.csv").exists()
    assert (sortie / "rapport.html").exists()
    sortie_texte = capsys.readouterr().out
    assert "central" in sortie_texte
    assert "6 entretiens" in sortie_texte
