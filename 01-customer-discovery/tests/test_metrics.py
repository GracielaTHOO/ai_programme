import pandas as pd
import pytest

from discovery.metrics import baseline_par_motif, calculer_baseline, jours_ouvres_ecoules


def _mini() -> pd.DataFrame:
    """Jeu minuscule dont les indicateurs se calculent à la main."""
    return pd.DataFrame(
        {
            "id": ["A", "B", "C", "D"],
            "date_reception": pd.to_datetime(
                ["2026-07-06 09:00", "2026-07-06 10:00", "2026-07-07 11:00", "2026-07-07 12:00"]
            ),
            "canal": ["email", "email", "courrier", "telephone"],
            "motif": ["attestation", "reclamation", "reclamation", "autre"],
            "nb_pieces_jointes": [0, 1, 2, 0],
            "duree_traitement_min": [3.0, 20.0, 40.0, 5.0],
            "delai_reponse_h": [10.0, 50.0, 100.0, 0.1],
            "reouvert": [False, True, False, False],
            "escalade": [False, True, True, False],
            "satisfaction": pd.array([5, 2, pd.NA, pd.NA], dtype="Int64"),
        }
    )


def test_baseline_calculee_a_la_main():
    b = calculer_baseline(_mini())
    assert b.nb_demandes == 4
    assert b.nb_jours == 2
    assert b.demandes_par_jour_ouvre == 2.0  # lundi et mardi
    assert b.delai_median_h == 50.0  # téléphone exclu : 10, 50, 100
    # A : lundi même jour ; B : lun. 10 h + 50 h = mer. (2 j) ; C : mar. + 100 h = sam. (4 j)
    assert b.part_hors_2j_ouvres == pytest.approx(1 / 3, abs=1e-3)
    assert b.taux_reouverture == 0.25
    assert b.taux_escalade == 0.5
    assert b.satisfaction_moyenne == 3.5
    assert b.taux_reponse_enquete == 0.5
    assert b.heures_traitement == pytest.approx(68 / 60, abs=0.05)


def test_baseline_par_motif_trie_par_effort():
    res = baseline_par_motif(_mini())
    assert list(res.index) == ["reclamation", "autre", "attestation"]
    assert res.loc["reclamation", "volume"] == 2
    assert res["part_effort"].sum() == pytest.approx(1.0, abs=1e-3)


def test_colonnes_manquantes():
    with pytest.raises(ValueError, match="Colonnes manquantes"):
        calculer_baseline(_mini().drop(columns=["canal"]))


def test_jeu_vide():
    with pytest.raises(ValueError, match="vide"):
        calculer_baseline(_mini().iloc[0:0])


def test_baseline_sur_jeu_synthetique(demandes):
    b = calculer_baseline(demandes)
    assert 0 < b.taux_reouverture < 0.5
    assert b.delai_p90_h > b.delai_median_h
    assert b.etp_annualises > 0


def test_jours_ouvres_ecoules():
    reception = pd.Series(
        pd.to_datetime(["2026-07-06 10:00", "2026-07-11 10:00", "2026-07-10 17:00"])
    )
    delais = pd.Series([53.0, 48.0, 72.0])  # lun → mer ; sam → lun ; ven → lun
    assert list(jours_ouvres_ecoules(reception, delais)) == [2, 0, 1]
