"""Interface en ligne de commande : ``python -m discovery <commande>`` (voir ``--help``)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from discovery.interviews import lire_dossier, matrice_douleurs
from discovery.metrics import baseline_par_motif, calculer_baseline
from discovery.priorisation import prioriser
from discovery.report import generer_rapport
from discovery.simulation import comparer, sensibilite
from discovery.sizing import dimensionner
from discovery.synth import generer_demandes

DONNEES_DEFAUT = Path("data/demandes.csv")
RESULTATS_DEFAUT = Path("results")
ENTRETIENS_DEFAUT = Path("docs/entretiens")


def _charger(chemin: Path) -> pd.DataFrame:
    if not chemin.exists():
        raise SystemExit(f"{chemin} introuvable : lancez d'abord `python -m discovery synth`.")
    return pd.read_csv(chemin, parse_dates=["date_reception"], dtype={"satisfaction": "Int64"})


def cmd_synth(args: argparse.Namespace) -> None:
    df = generer_demandes(n=args.n, graine=args.graine)
    args.donnees.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.donnees, index=False)
    print(f"{len(df)} demandes synthétiques écrites dans {args.donnees}")


def cmd_baseline(args: argparse.Namespace) -> None:
    df = _charger(args.donnees)
    args.sortie.mkdir(parents=True, exist_ok=True)
    base = calculer_baseline(df)
    (args.sortie / "baseline.json").write_text(
        json.dumps(base.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    par_motif = baseline_par_motif(df)
    par_motif.to_csv(args.sortie / "baseline_par_motif.csv")
    print(json.dumps(base.to_dict(), indent=2, ensure_ascii=False))
    print(par_motif.to_string())


def cmd_sizing(args: argparse.Namespace) -> None:
    df = _charger(args.donnees)
    args.sortie.mkdir(parents=True, exist_ok=True)
    res = dimensionner(df)
    res.to_csv(args.sortie / "dimensionnement.csv")
    print(res.to_string())


def cmd_interviews(args: argparse.Namespace) -> None:
    mentions = lire_dossier(args.entretiens)
    args.sortie.mkdir(parents=True, exist_ok=True)
    mentions.to_csv(args.sortie / "entretiens_mentions.csv", index=False)
    matrice = matrice_douleurs(mentions)
    matrice.to_csv(args.sortie / "douleurs.csv")
    print(f"{len(mentions)} mentions codées dans {mentions['entretien'].nunique()} entretiens")
    print(matrice.drop(columns="libelle").to_string())


def cmd_simulate(args: argparse.Namespace) -> None:
    df = _charger(args.donnees)
    args.sortie.mkdir(parents=True, exist_ok=True)
    res = comparer(df)
    res.to_csv(args.sortie / "simulation.csv")
    sens = sensibilite(df)
    sens.to_csv(args.sortie / "simulation_sensibilite.csv")
    print(res.to_string())
    print("\nPart hors 2 jours ouvrés selon la disponibilité des agents :")
    print(sens.to_string())


def cmd_prioritize(args: argparse.Namespace) -> None:
    df = _charger(args.donnees)
    douleurs = matrice_douleurs(lire_dossier(args.entretiens))
    args.sortie.mkdir(parents=True, exist_ok=True)
    res = prioriser(df, douleurs)
    res.to_csv(args.sortie / "priorisation.csv")
    print(res.drop(columns="libelle").to_string())


def cmd_report(args: argparse.Namespace) -> None:
    chemin = args.sortie / "rapport.html"
    chemin.write_text(generer_rapport(args.sortie), encoding="utf-8")
    print(f"Rapport écrit dans {chemin}")


def cmd_all(args: argparse.Namespace) -> None:
    cmd_synth(args)
    cmd_baseline(args)
    cmd_sizing(args)
    cmd_interviews(args)
    cmd_simulate(args)
    cmd_prioritize(args)
    cmd_report(args)


def construire_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="discovery", description=__doc__)
    sub = parser.add_subparsers(dest="commande", required=True)
    for nom, fonction, aide in (
        ("synth", cmd_synth, "génère les demandes synthétiques"),
        ("baseline", cmd_baseline, "calcule les indicateurs de référence"),
        ("sizing", cmd_sizing, "dimensionne l'opportunité (3 scénarios)"),
        ("interviews", cmd_interviews, "code les entretiens en matrice douleurs × rôles"),
        ("simulate", cmd_simulate, "simule la file d'attente selon 3 scénarios"),
        ("prioritize", cmd_prioritize, "classe les cas d'usage (valeur × faisabilité ÷ risque)"),
        ("report", cmd_report, "génère le rapport HTML à partir de results/"),
        ("all", cmd_all, "enchaîne toutes les étapes"),
    ):
        p = sub.add_parser(nom, help=aide)
        p.add_argument("--donnees", type=Path, default=DONNEES_DEFAUT)
        p.add_argument("--sortie", type=Path, default=RESULTATS_DEFAUT)
        p.add_argument("--entretiens", type=Path, default=ENTRETIENS_DEFAUT)
        p.add_argument("--n", type=int, default=20_000)
        p.add_argument("--graine", type=int, default=42)
        p.set_defaults(fonction=fonction)
    return parser


def main(argv: list[str] | None = None) -> None:
    args = construire_parser().parse_args(argv)
    args.fonction(args)


if __name__ == "__main__":
    main()
