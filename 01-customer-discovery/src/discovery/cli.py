"""Interface en ligne de commande : ``python -m discovery synth|baseline|sizing|all``."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from discovery.metrics import baseline_par_motif, calculer_baseline
from discovery.sizing import dimensionner
from discovery.synth import generer_demandes

DONNEES_DEFAUT = Path("data/demandes.csv")
RESULTATS_DEFAUT = Path("results")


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


def cmd_all(args: argparse.Namespace) -> None:
    cmd_synth(args)
    cmd_baseline(args)
    cmd_sizing(args)


def construire_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="discovery", description=__doc__)
    sub = parser.add_subparsers(dest="commande", required=True)
    for nom, fonction, aide in (
        ("synth", cmd_synth, "génère les demandes synthétiques"),
        ("baseline", cmd_baseline, "calcule les indicateurs de référence"),
        ("sizing", cmd_sizing, "dimensionne l'opportunité (3 scénarios)"),
        ("all", cmd_all, "enchaîne synth, baseline et sizing"),
    ):
        p = sub.add_parser(nom, help=aide)
        p.add_argument("--donnees", type=Path, default=DONNEES_DEFAUT)
        p.add_argument("--sortie", type=Path, default=RESULTATS_DEFAUT)
        p.add_argument("--n", type=int, default=20_000)
        p.add_argument("--graine", type=int, default=42)
        p.set_defaults(fonction=fonction)
    return parser


def main(argv: list[str] | None = None) -> None:
    args = construire_parser().parse_args(argv)
    args.fonction(args)


if __name__ == "__main__":
    main()
