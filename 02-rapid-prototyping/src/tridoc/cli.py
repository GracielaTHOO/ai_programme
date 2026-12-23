"""Interface en ligne de commande : ``python -m tridoc <commande>`` (voir ``--help``)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from tridoc.jeu import JEUX, demandes_du_jeu, ecrire_jeu, qualite_ocr, synthese_ocr

DONNEES = Path("data")
RESULTATS = Path("results")
ROBUSTESSE = Path("data/robustesse/demandes.jsonl")


def cmd_generer(args: argparse.Namespace) -> None:
    demandes = demandes_du_jeu(args.jeu, args.n)
    dossier = args.donnees / args.jeu
    chemin = ecrire_jeu(
        demandes, dossier, JEUX[args.jeu]["graine"], fichiers=not args.sans_fichiers
    )
    nb_pieces = sum(len(d.pieces) for d in demandes)
    print(f"{len(demandes)} demandes, {nb_pieces} pièces : vérité terrain dans {chemin}")


def cmd_generer_devis(args: argparse.Namespace) -> None:
    from tridoc.jeu import devis_du_jeu, ecrire_devis

    pieces = devis_du_jeu(args.n)
    chemin = ecrire_devis(pieces, args.donnees / "devis", fichiers=not args.sans_fichiers)
    print(f"{len(pieces)} devis : vérité terrain dans {chemin}")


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


def cmd_evaluer(args: argparse.Namespace) -> None:
    from tridoc.classement import Classeur
    from tridoc.evaluation import (
        evaluer_devis,
        evaluer_pieces_manquantes,
        evaluer_robustesse,
        evaluer_test,
        lire_robustesse,
        metriques_devis,
        metriques_pieces,
        metriques_qualification,
        typage_par_degradation,
    )
    from tridoc.jeu import lire_annotations

    demandes = demandes_du_jeu("test", args.n)
    dossier = args.donnees / "test"
    if not (dossier / demandes[-1].id).exists():
        raise SystemExit(f"Documents absents de {dossier} : lancez `python -m tridoc generer`.")
    dossier_devis = args.donnees / "devis"
    if not (dossier_devis / "annotations.jsonl").exists():
        raise SystemExit(f"Jeu de devis absent de {dossier_devis} : lancez `generer-devis`.")
    classeur = Classeur(demandes_du_jeu("entrainement"))
    qualif, pieces, qualifs = evaluer_test(classeur, demandes, dossier)
    robu = evaluer_robustesse(classeur, lire_robustesse(args.robustesse))
    manquantes = evaluer_pieces_manquantes(qualifs, demandes)
    devis = evaluer_devis(lire_annotations(dossier_devis), dossier_devis)

    duree = qualif.duree_lecture_s + qualif.duree_qualif_s
    metriques = {
        "test": {
            **metriques_qualification(qualif),
            **metriques_pieces(pieces),
            "provenance": round(float(qualif.sources_ok.mean()), 4),
            "pieces_manquantes_exactes": round(float(manquantes.exact.mean()), 4),
            "messages_a_verifier": int((~qualif.message_lisible).sum()),
            "duree_p95_s": round(float(duree.quantile(0.95)), 3),
            "duree_max_s": round(float(duree.max()), 3),
        },
        "test_messages_lisibles": metriques_qualification(qualif[qualif.message_lisible]),
        "robustesse": metriques_qualification(robu),
        "devis": metriques_devis(devis),
        "seuil_reclamation": round(classeur.seuil_reclamation, 4),
    }
    args.sortie.mkdir(parents=True, exist_ok=True)
    qualif.to_csv(args.sortie / "qualification_test.csv", index=False)
    pieces.to_csv(args.sortie / "typage_test.csv", index=False)
    typage_par_degradation(pieces).to_csv(args.sortie / "typage_par_degradation.csv")
    robu.to_csv(args.sortie / "qualification_robustesse.csv", index=False)
    manquantes.to_csv(args.sortie / "pieces_manquantes_test.csv", index=False)
    devis.to_csv(args.sortie / "extraction_devis.csv", index=False)
    devis.groupby(["degradation", "champ"]).exact.mean().unstack().round(4).to_csv(
        args.sortie / "extraction_devis_par_degradation.csv"
    )
    pd.crosstab(qualif.motif_vrai, qualif.motif_pred).to_csv(args.sortie / "confusion_motif.csv")
    (args.sortie / "metriques_qualification.json").write_text(
        json.dumps(metriques, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(metriques, ensure_ascii=False, indent=2))


def cmd_evaluer_llm(args: argparse.Namespace) -> None:
    """Option LLM sur les 48 messages de robustesse (48 appels payants)."""
    from tridoc.evaluation import evaluer_robustesse, lire_robustesse, metriques_qualification
    from tridoc.llm import QualifieurLLM

    qualifieur = QualifieurLLM(perimetre_accepte=args.accepter_envoi)
    robu = evaluer_robustesse(qualifieur, lire_robustesse(args.robustesse))
    args.sortie.mkdir(parents=True, exist_ok=True)
    robu.to_csv(args.sortie / "qualification_robustesse_llm.csv", index=False)
    metriques = metriques_qualification(robu)
    (args.sortie / "metriques_llm.json").write_text(
        json.dumps(metriques, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(metriques, ensure_ascii=False, indent=2))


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

    p = sous.add_parser("generer-devis", help="jeu complémentaire de 100 devis annotés")
    p.add_argument("--n", type=int, default=None)
    p.add_argument("--donnees", type=Path, default=DONNEES)
    p.add_argument("--sans-fichiers", action="store_true")
    p.set_defaults(func=cmd_generer_devis)

    p = sous.add_parser("ocr", help="mesurer la qualité de l'extraction de texte (CER)")
    commun(p)
    p.add_argument("--sortie", type=Path, default=RESULTATS)
    p.set_defaults(func=cmd_ocr)

    p = sous.add_parser("evaluer", help="typer les pièces, qualifier les demandes, mesurer")
    p.add_argument("--n", type=int, default=None, help="limiter aux n premières demandes")
    p.add_argument("--donnees", type=Path, default=DONNEES)
    p.add_argument("--robustesse", type=Path, default=ROBUSTESSE)
    p.add_argument("--sortie", type=Path, default=RESULTATS)
    p.set_defaults(func=cmd_evaluer)

    p = sous.add_parser("evaluer-llm", help="option LLM sur le jeu de robustesse (payant)")
    p.add_argument("--robustesse", type=Path, default=ROBUSTESSE)
    p.add_argument("--sortie", type=Path, default=RESULTATS)
    p.add_argument(
        "--accepter-envoi",
        action="store_true",
        help="accepter que le texte des demandes soit envoyé à l'API Claude",
    )
    p.set_defaults(func=cmd_evaluer_llm)
    return parser


def main(argv: list[str] | None = None) -> None:
    args = construire_parser().parse_args(argv)
    args.func(args)


if __name__ == "__main__":  # pragma: no cover
    main()
