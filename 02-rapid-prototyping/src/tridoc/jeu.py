"""Jeux de données : écriture sur disque, relecture de la vérité terrain, qualité de l'OCR."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from tridoc.documents import ecrire_demande, lignes_courrier
from tridoc.mesures import cer
from tridoc.ocr import extraire_fichier
from tridoc.synth import Demande, generer

ANNOTATIONS = "annotations.jsonl"

# Jeux de référence (décision J1) : graines fixes, préfixes d'identifiants distincts.
JEUX: dict[str, dict] = {
    "test": {"n": 300, "graine": 2027, "prefixe": "D"},
    "entrainement": {"n": 1200, "graine": 2026, "prefixe": "T"},
}


def demandes_du_jeu(nom: str, n: int | None = None) -> list[Demande]:
    """Demandes d'un jeu de référence (les ``n`` premières si ``n`` est donné)."""
    cfg = JEUX[nom]
    return generer(n if n is not None else cfg["n"], cfg["graine"], cfg["prefixe"])


def ecrire_jeu(demandes: list[Demande], dossier: Path, graine: int, fichiers: bool = True) -> Path:
    """Écrit la vérité terrain (``annotations.jsonl``) et, si ``fichiers``, les documents."""
    dossier.mkdir(parents=True, exist_ok=True)
    chemin = dossier / ANNOTATIONS
    with chemin.open("w", encoding="utf-8") as f:
        for i, d in enumerate(demandes):
            f.write(json.dumps(d.annotation(), ensure_ascii=False, sort_keys=True) + "\n")
            if fichiers:
                ecrire_demande(d, dossier, graine * 100_000 + i)
    return chemin


def lire_annotations(dossier: Path) -> list[dict]:
    with (dossier / ANNOTATIONS).open(encoding="utf-8") as f:
        return [json.loads(ligne) for ligne in f if ligne.strip()]


def qualite_ocr(demandes: list[Demande], dossier: Path) -> pd.DataFrame:
    """CER et durée de l'extraction pour chaque document scanné ou natif du jeu.

    Le texte de référence est celui que le générateur a rendu dans le document.
    """
    lignes = []
    for d in demandes:
        docs: list[tuple[str, str, str, str]] = []  # fichier, nature, dégradation, référence
        if d.canal == "courrier":
            ref = "\n".join(lignes_courrier(d))
            docs.append(("courrier.pdf", "courrier", d.degradation_courrier, ref))
        for p in d.pieces:
            docs.append((f"{p.id}.pdf", p.type, p.degradation, "\n".join(p.lignes)))
        for fichier, nature, degradation, ref in docs:
            pages = extraire_fichier(dossier / d.id / fichier)
            texte = "\n".join(pg.texte for pg in pages)
            lignes.append(
                {
                    "demande": d.id,
                    "fichier": fichier,
                    "nature": nature,
                    "degradation": degradation or "natif",
                    "methode": pages[0].methode,
                    "cer": round(cer(ref, texte), 4),
                    "duree_s": round(sum(pg.duree_s for pg in pages), 3),
                }
            )
    return pd.DataFrame(lignes)


def synthese_ocr(detail: pd.DataFrame) -> pd.DataFrame:
    """CER moyen, médian, part des documents à CER < 2 %, durée médiane, par dégradation."""
    ordre = ["natif", "leger", "moyen", "fort"]
    g = detail.groupby("degradation")
    s = pd.DataFrame(
        {
            "documents": g.size(),
            "cer_moyen": g["cer"].mean().round(4),
            "cer_median": g["cer"].median().round(4),
            "part_cer_inf_2pct": g["cer"].apply(lambda c: (c < 0.02).mean()).round(3),
            "duree_mediane_s": g["duree_s"].median().round(3),
        }
    )
    return s.reindex([o for o in ordre if o in s.index])
