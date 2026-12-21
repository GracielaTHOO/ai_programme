import math

import pytest

from discovery.sizing import Hypotheses, dimensionner


def test_scenarios_ordonnes(demandes):
    res = dimensionner(demandes)
    assert list(res.index) == ["prudent", "central", "ambitieux"]
    assert res["heures_gagnees_an"].is_monotonic_increasing
    assert res["retour_investissement_mois"].is_monotonic_decreasing


def test_part_effort_bornee(demandes):
    res = dimensionner(demandes)
    assert ((res["part_effort_gagnee"] >= 0) & (res["part_effort_gagnee"] <= 1)).all()


def test_aucune_automatisation_ni_assistance(demandes):
    h = Hypotheses(automatisation={}, gain_assistance=0.0)
    res = dimensionner(demandes, h, {"nul": 1.0})
    assert res.loc["nul", "heures_gagnees_an"] == 0
    assert res.loc["nul", "gain_net_eur_an"] < 0
    assert math.isinf(res.loc["nul", "retour_investissement_mois"])


def test_automatisation_totale_plafonnee(demandes):
    motifs = demandes["motif"].unique()
    h = Hypotheses(automatisation={m: 1.0 for m in motifs})
    res = dimensionner(demandes, h, {"max": 2.0})
    assert res.loc["max", "part_effort_gagnee"] == pytest.approx(1.0)


@pytest.mark.parametrize("taux", [-0.1, 1.5])
def test_hypotheses_invalides(taux):
    with pytest.raises(ValueError):
        Hypotheses(automatisation={"attestation": taux})
