from pathlib import Path

import pandas as pd
import pytest

from discovery.interviews import (
    CONTRAINTES,
    DOULEURS,
    lire_dossier,
    lire_entretien,
    matrice_douleurs,
)

DOSSIER = Path(__file__).resolve().parents[1] / "docs" / "entretiens"

EXEMPLE = """---
id: T1
role: gestionnaire
---
> « Quatre fenêtres pour une question. » {douleur=recherche_info; gravite=3}
Texte sans annotation.
> « Je retape la même réponse. » {douleur=reponses_repetitives; gravite=2}
"""


def test_lire_entretien_extrait_les_mentions():
    mentions = lire_entretien(EXEMPLE)
    assert [m.douleur for m in mentions] == ["recherche_info", "reponses_repetitives"]
    assert mentions[0].gravite == 3
    assert mentions[0].role == "gestionnaire"
    assert mentions[0].citation == "Quatre fenêtres pour une question."


@pytest.mark.parametrize(
    "texte, message",
    [
        ("pas d'en-tête", "en-tête '---' manquant"),
        ("---\nid: X\nrole: gestionnaire\n", "non fermé"),
        ("---\nid: X\n---\n", "'role' manquant"),
        ("---\nid: X\nrole: stagiaire\n---\n", "rôle inconnu"),
        ("---\nid: X\nrole: dpo\n---\n« a » {douleur=inventee; gravite=2}", "douleur inconnue"),
        ("---\nid: X\nrole: dpo\n---\n« a » {douleur=relances; gravite=5}", "hors de 1-3"),
        ("---\nid: X\nrole: dpo\n---\n« a » {douleur=relances}", "gravité manquante"),
        ("---\nid: X\nrole: dpo\n---\n« a » {relances}", "annotation invalide"),
        ("---\nid X\n---\n", "ligne d'en-tête invalide"),
    ],
)
def test_erreurs_explicites(texte, message):
    with pytest.raises(ValueError, match=message):
        lire_entretien(texte)


def test_matrice_score_et_nature():
    df = lire_dossier(DOSSIER)
    m = matrice_douleurs(df)
    assert m["score"].is_monotonic_decreasing
    assert set(m["nature"]) == {"douleur", "contrainte"}
    for code in CONTRAINTES & set(m.index):
        assert m.loc[code, "nature"] == "contrainte"
    ligne = m.loc["recherche_info"]
    assert ligne["score"] == pytest.approx(ligne["nb_entretiens"] * 7 / 3, abs=0.01)


def test_entretiens_du_depot_valides():
    df = lire_dossier(DOSSIER)
    assert df["entretien"].nunique() == 6
    assert set(df["douleur"]) <= set(DOULEURS)
    assert df["role"].nunique() == 6


def test_dossier_vide(tmp_path):
    with pytest.raises(ValueError, match="Aucun entretien"):
        lire_dossier(tmp_path)


def test_matrice_vide():
    with pytest.raises(ValueError, match="Aucune mention"):
        matrice_douleurs(pd.DataFrame())
