"""Rapport HTML statique : une page autonome qui rassemble les résultats de ``results/``.

La page ne contient ni date ni chemin absolu, pour que deux exécutions identiques produisent
le même fichier (la CI vérifie que ``results/`` est à jour).
"""

from __future__ import annotations

import html
import json
from pathlib import Path

import pandas as pd

FICHIERS_REQUIS: tuple[str, ...] = (
    "baseline.json",
    "baseline_par_motif.csv",
    "dimensionnement.csv",
    "douleurs.csv",
    "simulation.csv",
    "simulation_sensibilite.csv",
    "priorisation.csv",
)

STYLE = """
body { font-family: system-ui, -apple-system, "Segoe UI", sans-serif; margin: 0;
       color: #1f2328; background: #f6f8fa; line-height: 1.5; }
main { max-width: 1040px; margin: 0 auto; padding: 32px 24px 64px; }
h1 { font-size: 1.8rem; margin-bottom: 4px; }
h2 { font-size: 1.25rem; margin-top: 40px; border-bottom: 1px solid #d0d7de; padding-bottom: 4px; }
.sous-titre { color: #59636e; margin-top: 0; }
.avertissement { background: #fff8c5; border: 1px solid #d4a72c; border-radius: 6px;
                 padding: 8px 12px; }
.chiffres { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
            gap: 12px; margin: 16px 0; }
.chiffre { background: #fff; border: 1px solid #d0d7de; border-radius: 8px; padding: 12px; }
.chiffre .valeur { font-size: 1.6rem; font-weight: 600; }
.chiffre .libelle { color: #59636e; font-size: 0.9rem; }
table { border-collapse: collapse; background: #fff; font-size: 0.9rem; width: 100%;
        font-variant-numeric: tabular-nums; }
th, td { border: 1px solid #d0d7de; padding: 4px 8px; text-align: right; vertical-align: top; }
th:first-child, td.texte { text-align: left; }
tbody th { font-weight: 600; }
thead th { background: #eaeef2; }
.table { overflow-x: auto; }
footer { margin-top: 48px; color: #59636e; font-size: 0.85rem; }
"""


def _pourcent(x: float) -> str:
    return f"{x * 100:.0f} %".replace(".", ",")


def _nombre(x: float, decimales: int = 1) -> str:
    texte = f"{x:,.{decimales}f}".replace(",", "\u202f").replace(".", ",")
    return texte


def _cellule(valeur: object, fmt: str | None) -> tuple[str, bool]:
    """Texte affiché et indicateur « numérique » (aligné à droite)."""
    if valeur is None or (isinstance(valeur, float) and pd.isna(valeur)):
        return "–", True
    if isinstance(valeur, bool):
        return ("oui" if valeur else "non"), False
    if fmt == "%":
        return _pourcent(float(valeur)), True
    if isinstance(valeur, int | float):
        decimales = 0 if fmt == "0" or float(valeur).is_integer() else int(fmt or 1)
        return _nombre(float(valeur), decimales), True
    return str(valeur).replace("_", " "), False


def _table(
    df: pd.DataFrame,
    colonnes: dict[str, str] | None = None,
    formats: dict[str, str] | None = None,
    entete_index: str = "",
) -> str:
    """Tableau HTML : texte à gauche, nombres à droite ; formats par colonne : %, 0, 1, 2."""
    colonnes = colonnes or {c: c for c in df.columns}
    formats = formats or {}
    titres = [entete_index, *colonnes.values()]
    entete = "".join(f"<th>{html.escape(str(t).replace('_', ' '))}</th>" for t in titres)
    lignes = []
    for index, ligne in df.iterrows():
        cellules = [f"<th>{html.escape(str(index).replace('_', ' '))}</th>"]
        for col in colonnes:
            texte, numerique = _cellule(ligne[col], formats.get(col))
            classe = "" if numerique else ' class="texte"'
            cellules.append(f"<td{classe}>{html.escape(texte)}</td>")
        lignes.append("<tr>" + "".join(cellules) + "</tr>")
    return (
        f'<div class="table"><table><thead><tr>{entete}</tr></thead>'
        f"<tbody>{''.join(lignes)}</tbody></table></div>"
    )


def _chiffre(valeur: str, libelle: str) -> str:
    return (
        f'<div class="chiffre"><div class="valeur">{html.escape(valeur)}</div>'
        f'<div class="libelle">{html.escape(libelle)}</div></div>'
    )


def charger_resultats(dossier: Path) -> dict[str, object]:
    """Lit les fichiers de résultats ; lève une erreur claire s'il en manque."""
    manquants = [f for f in FICHIERS_REQUIS if not (dossier / f).exists()]
    if manquants:
        raise FileNotFoundError(
            f"Fichiers manquants dans {dossier} : {', '.join(manquants)}. "
            "Lancez d'abord `python -m discovery all`."
        )
    return {
        "baseline": json.loads((dossier / "baseline.json").read_text(encoding="utf-8")),
        "par_motif": pd.read_csv(dossier / "baseline_par_motif.csv", index_col=0),
        "dimensionnement": pd.read_csv(dossier / "dimensionnement.csv", index_col=0),
        "douleurs": pd.read_csv(dossier / "douleurs.csv", index_col=0),
        "simulation": pd.read_csv(dossier / "simulation.csv", index_col=0),
        "sensibilite": pd.read_csv(dossier / "simulation_sensibilite.csv", index_col=0),
        "priorisation": pd.read_csv(dossier / "priorisation.csv", index_col=0),
    }


def generer_rapport(dossier: Path) -> str:
    """Construit la page HTML à partir des résultats du dossier."""
    r = charger_resultats(dossier)
    b = r["baseline"]
    sim = r["simulation"]
    prio = r["priorisation"]
    premier = prio.index[0]

    chiffres = "".join(
        [
            _chiffre(_nombre(b["demandes_par_jour_ouvre"], 0), "demandes par jour ouvré"),
            _chiffre(_pourcent(b["part_hors_2j_ouvres"]), "demandes écrites hors 2 jours ouvrés"),
            _chiffre(_pourcent(b["taux_reouverture"]), "taux de réouverture"),
            _chiffre(_nombre(b["etp_annualises"]), "ETP consommés (annualisés)"),
            _chiffre(_pourcent(sim.loc["actuel", "charge_capacite"]), "charge de la file"),
            _chiffre(premier.replace("_", " "), "premier cas d'usage"),
        ]
    )

    sens = r["sensibilite"].copy()
    sens.index = [_pourcent(i) for i in sens.index]

    sections = [
        "<h1>Customer Discovery IA · Mutuelle Alizé</h1>",
        '<p class="sous-titre">Projet 1 du programme AI Engineer · rapport généré par '
        "<code>python -m discovery report</code></p>",
        '<p class="avertissement">Entreprise, personnes et données <strong>fictives</strong>. '
        "Les chiffres illustrent une méthode reproductible, pas une organisation réelle.</p>",
        f'<div class="chiffres">{chiffres}</div>',
        "<h2>1. Où part l'effort</h2>",
        _table(
            r["par_motif"],
            {
                "volume": "volume",
                "part_effort": "part de l'effort",
                "duree_moyenne_min": "durée moy. (min)",
                "taux_reouverture": "réouverture",
                "satisfaction": "satisfaction",
            },
            {
                "part_effort": "%",
                "duree_moyenne_min": "1",
                "taux_reouverture": "%",
                "satisfaction": "2",
            },
            "motif",
        ),
        "<h2>2. Douleurs citées en entretien</h2>",
        _table(
            r["douleurs"],
            {
                "libelle": "douleur",
                "nature": "nature",
                "nb_entretiens": "entretiens",
                "score": "score",
            },
        ),
        "<h2>3. Simulation de la file d'attente</h2>",
        "<p>8 gestionnaires disponibles 79 % du temps ; délai cible de 2 jours ouvrés.</p>",
        _table(
            sim,
            {
                "delai_median_h": "délai médian (h ouvrées)",
                "delai_p90_h": "90e centile",
                "part_hors_sla": "hors 2 j ouvrés",
                "delai_median_reclamations_h": "réclamations (médiane)",
                "charge_capacite": "charge",
            },
            {"part_hors_sla": "%", "charge_capacite": "%"},
            "scénario",
        ),
        "<p>Part hors 2 jours ouvrés selon la disponibilité des agents :</p>",
        _table(sens, formats=dict.fromkeys(sens.columns, "%"), entete_index="disponibilité"),
        "<h2>4. Priorisation des cas d'usage</h2>",
        "<p>Priorité = valeur × faisabilité ÷ risque "
        "(valeur : heures gagnées et douleurs, 1 à 5).</p>",
        _table(
            prio,
            {
                "libelle": "cas d'usage",
                "ia": "IA",
                "heures_gagnees_an": "heures/an",
                "valeur": "valeur",
                "faisabilite": "faisabilité",
                "risque": "risque",
                "priorite": "priorité",
            },
            {"heures_gagnees_an": "0", "valeur": "2", "priorite": "2"},
            "code",
        ),
        "<h2>5. Dimensionnement global</h2>",
        _table(
            r["dimensionnement"],
            {
                "heures_gagnees_an": "heures/an",
                "etp_liberes": "ETP",
                "gain_net_eur_an": "gain net (€/an)",
                "retour_investissement_mois": "retour (mois)",
            },
            {
                "heures_gagnees_an": "0",
                "etp_liberes": "2",
                "gain_net_eur_an": "0",
                "retour_investissement_mois": "1",
            },
            "scénario",
        ),
        "<footer>Sources et hypothèses : docs/donnees-synthetiques.md, docs/03-workflows.md, "
        "docs/04-metriques.md, docs/05-priorisation.md.</footer>",
    ]
    corps = "\n".join(sections)
    return (
        '<!DOCTYPE html>\n<html lang="fr">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        "<title>Customer Discovery IA · Mutuelle Alizé</title>\n"
        f"<style>{STYLE}</style>\n</head>\n<body>\n<main>\n{corps}\n</main>\n</body>\n</html>\n"
    )
