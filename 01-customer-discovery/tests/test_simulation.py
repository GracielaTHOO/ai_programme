import pandas as pd
import pytest

from discovery.simulation import (
    SCENARIOS_DEFAUT,
    Scenario,
    comparer,
    sensibilite,
    simuler,
    vers_heures_ouvrees,
)


def _demande(date, minutes, motif="autre", canal="email", reouvert=False):
    return {
        "id": date,
        "date_reception": pd.Timestamp(date),
        "canal": canal,
        "motif": motif,
        "nb_pieces_jointes": 0,
        "duree_traitement_min": minutes,
        "delai_reponse_h": 1.0,
        "reouvert": reouvert,
        "escalade": False,
        "satisfaction": pd.NA,
    }


def test_heures_ouvrees():
    dates = pd.Series(
        pd.to_datetime(
            [
                "2026-07-06 09:00",  # lundi ouverture -> 0
                "2026-07-06 13:30",  # lundi -> 4,5
                "2026-07-06 20:00",  # lundi soir -> mardi ouverture 8
                "2026-07-06 07:00",  # lundi avant l'ouverture -> 0
                "2026-07-11 10:00",  # samedi -> lundi suivant 40
                "2026-07-12 10:00",  # dimanche -> lundi suivant 40
                "2026-07-10 18:00",  # vendredi soir -> lundi suivant 40
            ]
        )
    )
    assert list(vers_heures_ouvrees(dates)) == [0.0, 4.5, 8.0, 0.0, 40.0, 40.0, 40.0]


def test_un_agent_file_fifo_calculee_a_la_main():
    # Trois demandes de 60 min à 9 h : réponses à 1 h, 2 h, 3 h.
    df = pd.DataFrame([_demande("2026-07-06 09:00", 60) for _ in range(3)])
    df["id"] = ["a", "b", "c"]
    r = simuler(df, Scenario("actuel"), agents=1, disponibilite=1.0, sla_h=2.5)
    assert r["delai_median_h"] == 2.0
    assert r["delai_p90_h"] == pytest.approx(2.8)
    assert r["part_hors_sla"] == pytest.approx(1 / 3, abs=1e-3)
    assert r["charge_capacite"] == 1.0


def test_tri_auto_fait_passer_les_reclamations_devant():
    df = pd.DataFrame(
        [
            _demande("2026-07-06 09:00", 60),
            _demande("2026-07-06 09:00", 60),
            _demande("2026-07-06 09:00", 60, motif="reclamation"),
        ]
    )
    actuel = simuler(df, Scenario("actuel"), agents=1, disponibilite=1.0)
    tri = simuler(
        df, Scenario("tri", tri_auto=True, minutes_tri_gagnees=0), agents=1, disponibilite=1.0
    )
    assert actuel["delai_median_reclamations_h"] == 3.0
    assert tri["delai_median_reclamations_h"] == 1.0


def test_relance_reprend_la_moitie_du_temps():
    df = pd.DataFrame([_demande("2026-07-06 09:00", 60, reouvert=True)])
    r = simuler(df, Scenario("actuel"), agents=1, disponibilite=1.0)
    assert r["relances_traitees"] == 1
    assert r["delai_median_h"] == 1.0
    # occupation 1 h + 0,5 h sur un horizon de 1 + 8 + 0,5 h
    assert r["charge_capacite"] == pytest.approx(1.5 / 9.5, abs=1e-3)


def test_telephone_exclu():
    df = pd.DataFrame(
        [_demande("2026-07-06 09:00", 10), _demande("2026-07-06 09:00", 10, canal="telephone")]
    )
    assert simuler(df, Scenario("actuel"), agents=1)["demandes_ecrites"] == 1
    with pytest.raises(ValueError, match="Aucune demande écrite"):
        simuler(df[df["canal"] == "telephone"], Scenario("actuel"))


def test_scenarios_ordonnes_sur_jeu_synthetique(demandes):
    res = comparer(demandes, agents=1, disponibilite=0.9)
    assert list(res.index) == [s.nom for s in SCENARIOS_DEFAUT]
    assert res["delai_median_h"].is_monotonic_decreasing
    assert res["charge_capacite"].is_monotonic_decreasing
    assert (
        res.loc["tri_auto_preparation", "relances_traitees"]
        < res.loc["actuel", "relances_traitees"]
    )


def test_deterministe(demandes):
    s = SCENARIOS_DEFAUT[2]
    assert simuler(demandes, s, agents=1, graine=3) == simuler(demandes, s, agents=1, graine=3)


def test_sensibilite_monotone(demandes):
    res = sensibilite(demandes, disponibilites=(0.6, 0.8, 1.0), agents=1)
    assert list(res.index) == [0.6, 0.8, 1.0]
    for col in res.columns:
        assert res[col].is_monotonic_decreasing


@pytest.mark.parametrize(
    "kwargs, message",
    [
        ({"agents": 0}, "agents"),
        ({"disponibilite": 0.0}, "disponibilite"),
        ({"disponibilite": 1.2}, "disponibilite"),
    ],
)
def test_parametres_invalides(demandes, kwargs, message):
    with pytest.raises(ValueError, match=message):
        simuler(demandes, Scenario("actuel"), **kwargs)


@pytest.mark.parametrize(
    "kwargs",
    [{"gain_preparation": 1.5}, {"baisse_reouvertures": -0.1}, {"minutes_tri_gagnees": -1}],
)
def test_scenario_invalide(kwargs):
    with pytest.raises(ValueError):
        Scenario("x", **kwargs)
