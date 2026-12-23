import pandas as pd
import pytest

from tridoc.cli import ROBUSTESSE
from tridoc.evaluation import (
    evaluer_robustesse,
    evaluer_test,
    lire_robustesse,
    metriques_pieces,
    metriques_qualification,
    typage_par_degradation,
)
from tridoc.jeu import ecrire_jeu
from tridoc.referentiel import MOTIFS
from tridoc.synth import generer


def test_metriques_qualification():
    df = pd.DataFrame(
        {
            "motif_vrai": ["a", "a", "b", "b"],
            "motif_pred": ["a", "b", "b", "b"],
            "recl_vrai": [True, True, False, False],
            "recl_pred": [True, False, True, False],
            "urg_vrai": [False] * 4,
            "urg_pred": [False] * 4,
        }
    )
    m = metriques_qualification(df)
    assert m["motif_exactitude"] == 0.75
    assert m["reclamation_rappel"] == 0.5 and m["reclamation_precision"] == 0.5
    assert pd.isna(m["urgence_rappel"]) and pd.isna(m["urgence_precision"])


def test_metriques_pieces():
    p = pd.DataFrame(
        {
            "vrai": ["rib", "facture", "rib"],
            "pred": ["rib", "illisible", "rib"],
            "degradation": ["natif", "fort", "leger"],
        }
    )
    m = metriques_pieces(p)
    assert m["typage_exactitude"] == pytest.approx(0.6667, abs=1e-4)
    assert m["typage_exactitude_lisibles"] == 1.0 and m["part_illisibles"] == pytest.approx(
        0.3333, abs=1e-4
    )
    assert list(typage_par_degradation(p).index) == ["natif", "leger", "fort"]


def test_jeu_de_robustesse_valide():
    exemples = lire_robustesse(ROBUSTESSE)
    assert len(exemples) == 48
    assert {e["motif"] for e in exemples} == set(MOTIFS)
    assert all(e["motif"] != "reclamation" or e["reclamation"] for e in exemples)


def test_evaluations_bout_en_bout(tmp_path, classeur):
    demandes = [
        d
        for d in generer(60, graine=9)
        if not any(p.degradation for p in d.pieces) and d.canal != "courrier"
    ][:8]
    ecrire_jeu(demandes, tmp_path, graine=1)
    qualif, pieces, qualifs = evaluer_test(classeur, demandes, tmp_path)
    assert set(qualifs) == {d.id for d in demandes}
    assert len(qualif) == 8 and qualif.sources_ok.all()
    assert len(pieces) == sum(len(d.pieces) for d in demandes)
    robu = evaluer_robustesse(classeur, lire_robustesse(ROBUSTESSE)[:5])
    assert len(robu) == 5 and set(robu.columns) >= {"motif_vrai", "motif_pred"}
