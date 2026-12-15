import numpy as np
import pandas as pd
import pytest

from discovery.synth import CANAUX, COLONNES, MOTIFS, generer_demandes


def test_schema_et_taille(demandes):
    assert list(demandes.columns) == list(COLONNES)
    assert len(demandes) == 3_000
    assert demandes["id"].is_unique


def test_deterministe_pour_une_graine():
    a = generer_demandes(n=500, graine=1)
    b = generer_demandes(n=500, graine=1)
    c = generer_demandes(n=500, graine=2)
    pd.testing.assert_frame_equal(a, b)
    assert not a.equals(c)


def test_valeurs_dans_les_domaines(demandes):
    assert set(demandes["canal"]) <= set(CANAUX)
    assert set(demandes["motif"]) <= {m.code for m in MOTIFS}
    assert (demandes["duree_traitement_min"] > 0).all()
    assert (demandes["delai_reponse_h"] > 0).all()
    notes = demandes["satisfaction"].dropna()
    assert notes.between(1, 5).all()


def test_telephone_sans_piece_jointe(demandes):
    assert (demandes.loc[demandes["canal"] == "telephone", "nb_pieces_jointes"] == 0).all()


def test_dates_dans_la_periode():
    df = generer_demandes(n=1_000, debut="2026-01-01", jours=10, graine=3)
    assert df["date_reception"].min() >= pd.Timestamp("2026-01-01")
    assert df["date_reception"].max() < pd.Timestamp("2026-01-11")
    assert df["date_reception"].is_monotonic_increasing


def test_parts_de_volume_proches_des_hypotheses():
    df = generer_demandes(n=20_000, graine=11)
    parts = df["motif"].value_counts(normalize=True)
    for m in MOTIFS:
        assert parts[m.code] == pytest.approx(m.poids, abs=0.015)


def test_reclamations_plus_souvent_escaladees(demandes):
    taux = demandes.groupby(demandes["motif"] == "reclamation")["escalade"].mean()
    assert taux[True] > 2 * taux[False]


def test_courrier_plus_lent_que_email(demandes):
    med = demandes.groupby("canal")["delai_reponse_h"].median()
    assert med["courrier"] > med["email"] > med["telephone"]


@pytest.mark.parametrize("kwargs", [{"n": 0}, {"n": -5}, {"jours": 0}])
def test_parametres_invalides(kwargs):
    with pytest.raises(ValueError):
        generer_demandes(**kwargs)


def test_taux_reponse_enquete_autour_de_30_pourcent(demandes):
    assert np.isclose(demandes["satisfaction"].notna().mean(), 0.30, atol=0.04)
