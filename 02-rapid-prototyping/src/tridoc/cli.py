"""Interface en ligne de commande : ``python -m tridoc <commande>`` (voir ``--help``)."""

from __future__ import annotations

import argparse
from pathlib import Path

from tridoc.jeu import JEUX, demandes_du_jeu, ecrire_jeu, qualite_ocr, synthese_ocr

DONNEES = Path("data")
RESULTATS = Path("results")


def cmd_generer(args: argparse.Namespace) -> None:
    demandes = demandes_du_jeu(args.jeu, args.n)
    dossier = args.donnees / args.jeu
    chemin = ecrire_jeu(
        demandes, dossier, JEUX[args.jeu]["graine"], fichiers=not args.sans_fichiers
    )
    nb_pieces = sum(len(d.pieces) for d in demandes)
    print(f"{len(demandes)} demandes, {nb_pieces} pièces : vérité terrain dans {chemin}")


def cmd_ocr(args: argparse.Namespace) -> None:
    demandes = demandes_du_jeu(args.jeu, args.n)
    dossier = args.donnees / args.jeu
    if not (dossier / demandes[-1].id).exists():
        raise SystemExit(f"Documents absents de {dossier} : lancez `python -m tridoc generer`.")
    detail = qualite_ocr(demandes, dossier)
    synthese = synthese_ocr(detail)
    args.sortie.mkdir(parents=True, exist_ok=True)
    detail.to_csv(args.sortie / f"ocr_detail_{args.jeu}.csv", index=False)
    synthese.to_csv(args.sortie / f"ocr_qualite_{args.jeu}.csv")
    print(synthese.to_string())


def construire_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tridoc", description=__doc__)
    sous = parser.add_subparsers(dest="commande", required=True)

    def commun(p: argparse.ArgumentParser) -> None:
        p.add_argument("--jeu", choices=sorted(JEUX), default="test")
        p.add_argument("--n", type=int, default=None, help="limiter aux n premières demandes")
        p.add_argument("--donnees", type=Path, default=DONNEES)

    p = sous.add_parser("generer", help="générer un jeu de demandes annotées et ses documents")
    commun(p)
    p.add_argument("--sans-fichiers", action="store_true", help="vérité terrain seulement")
    p.set_defaults(func=cmd_generer)

    p = sous.add_parser("ocr", help="mesurer la qualité de l'extraction de texte (CER)")
    commun(p)
    p.add_argument("--sortie", type=Path, default=RESULTATS)
    p.set_defaults(func=cmd_ocr)
    return parser


def main(argv: list[str] | None = None) -> None:
    args = construire_parser().parse_args(argv)
    args.func(args)


if __name__ == "__main__":  # pragma: no cover
    main()
