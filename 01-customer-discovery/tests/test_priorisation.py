import pandas as pd
import pytest
from tests_chemins import ENTRETIENS

from discovery.interviews import lire_dossier, matrice_douleurs
from discovery.metrics import MINUTES_PAR_ETP_AN
from discovery.priorisation import CAS_USAGE, CasUsage, heures_gagnees, prioriser
from discovery.synth import generer_demandes


def _douleurs(**scores):
    return pd.DataFrame({"score": scores})


def _cas(code, **kwargs):
    defauts = dict(libelle=code, ia=True, douleurs=(), faisabilite=3, risque=3, justification="")
    defauts.update(kwargs)
    return CasUsage(code, **defauts)


def test_heures_gagnees_calculees_a_la_main(demandes):
    jours = (
        demandes["date_reception"].max().normalize() - demandes["date_reception"].min().normalize()
    ).days + 1
    attestations = demandes[
        (demandes["motif"] == "attestation") & (demandes["canal"] != "telephone")
    ]
    cas = _cas("a", motifs=("attestation",), minutes_par_demande=2.0, part_duree=0.5)
    attendu = 2.0 * len(attestations) + 0.5 * attestations["duree_traitement_min"].sum()
    attendu = attendu * 365 / jours / 60
    assert heures_gagnees(demandes, cas) == pytest.approx(attendu)


def test_heures_fixes_et_filtre_canal(demandes):
    cas = _cas("org", canaux=(), heures_fixes_an=100.0)
    assert heures_gagnees(demandes, cas) == pytest.approx(100.0)


def test_priorite_valeur_faisabilite_risque(demandes):
    cas = (
        _cas("fort", douleurs=("d1",), part_duree=0.5, faisabilite=5, risque=1),
        _cas("faible", douleurs=("d2",), part_duree=0.1, faisabilite=2, risque=4),
    )
    res = prioriser(demandes, _douleurs(d1=8.0, d2=2.0), cas)
    assert list(res.index) == ["fort", "faible"]
    assert res.loc["fort", "valeur"] == 5.0
    assert res.loc["faible", "valeur"] == 1.0
    assert res.loc["fort", "priorite"] == 25.0
    assert res.loc["faible", "priorite"] == 0.5


def test_douleur_non_citee_compte_zero(demandes):
    cas = (_cas("x", douleurs=("absente",), part_duree=0.2),)
    res = prioriser(demandes, _douleurs(autre=3.0), cas)
    assert res.loc["x", "score_douleurs"] == 0
    assert res.loc["x", "valeur"] == 3.0  # un seul candidat : milieu de l'échelle
    assert res.attrs["douleurs_non_citees"] == ["absente"]


def test_catalogue_par_defaut_sur_le_jeu_de_reference():
    # Le classement documenté dans docs/05-priorisation.md porte sur le jeu de référence
    # (20 000 demandes, graine 42) : un petit échantillon déplace l'échelle des heures.
    res = prioriser(generer_demandes(), matrice_douleurs(lire_dossier(ENTRETIENS)))
    assert len(res) == len(CAS_USAGE)
    assert res.index[0] == "tri_qualification"
    assert res.loc["chatbot_adherent", "priorite"] == res["priorite"].min()
    assert res.attrs["douleurs_non_citees"] == []
    assert res.loc["disponibilite_organisation", "heures_gagnees_an"] == round(
        0.04 * 8 * MINUTES_PAR_ETP_AN / 60
    )


@pytest.mark.parametrize(
    "kwargs",
    [{"faisabilite": 0}, {"risque": 6}, {"part_duree": 1.2}, {"minutes_par_demande": -1}],
)
def test_cas_invalide(kwargs):
    with pytest.raises(ValueError):
        _cas("x", **kwargs)


def test_entrees_invalides(demandes):
    with pytest.raises(ValueError, match="Aucun cas"):
        prioriser(demandes, _douleurs(a=1.0), ())
    with pytest.raises(ValueError, match="score"):
        prioriser(demandes, pd.DataFrame({"x": [1]}))
