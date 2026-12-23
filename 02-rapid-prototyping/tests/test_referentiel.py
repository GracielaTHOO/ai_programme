import pytest

from tridoc.referentiel import CANAUX, MOTIFS, PIECES_ATTENDUES, POIDS_MOTIFS, pieces_manquantes


def test_referentiel_coherent():
    assert set(MOTIFS) == set(POIDS_MOTIFS) == set(PIECES_ATTENDUES)
    assert sum(POIDS_MOTIFS.values()) == pytest.approx(1.0)
    assert sum(CANAUX.values()) == pytest.approx(1.0)


def test_pieces_manquantes():
    assert pieces_manquantes("devis", ["devis_dentaire"]) == []
    assert pieces_manquantes("devis", ["facture"]) == ["devis_dentaire | devis_optique"]
    assert pieces_manquantes("changement_situation", []) == ["rib"]
    assert pieces_manquantes("autre", []) == []


def test_motif_inconnu():
    with pytest.raises(KeyError):
        pieces_manquantes("chatbot", [])
