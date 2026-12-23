"""Évaluation du typage et de la qualification contre la vérité terrain.

Deux jeux :
- **test** : 300 demandes générées, lues comme en production (fichiers, OCR) ;
- **robustesse** : 48 messages écrits à la main, hors des gabarits du générateur, pour mesurer
  ce que les scores du jeu de test doivent au fait que train et test sortent du même moule.
"""

from __future__ import annotations

import json
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any

import pandas as pd
from sklearn.metrics import f1_score

from tridoc.classement import ILLISIBLE, Classeur, Qualification, lisible
from tridoc.extraction import CHAMPS_DEVIS, controler_pieces, extraire_devis, meme_valeur
from tridoc.lecture import CACHE, DemandeLue, Document, lire_demande
from tridoc.ocr import Page, extraire_fichier
from tridoc.synth import Demande


def _rappel(vrai: pd.Series, pred: pd.Series) -> float:
    positifs = vrai.astype(bool)
    return float((pred[positifs].astype(bool)).mean()) if positifs.any() else float("nan")


def _precision(vrai: pd.Series, pred: pd.Series) -> float:
    predits = pred.astype(bool)
    return float(vrai[predits].astype(bool).mean()) if predits.any() else float("nan")


def metriques_qualification(df: pd.DataFrame) -> dict[str, float]:
    """F1 macro et exactitude du motif, rappel et précision réclamation et urgence."""
    return {
        "demandes": len(df),
        "motif_f1_macro": round(f1_score(df.motif_vrai, df.motif_pred, average="macro"), 4),
        "motif_exactitude": round(float((df.motif_vrai == df.motif_pred).mean()), 4),
        "reclamation_rappel": round(_rappel(df.recl_vrai, df.recl_pred), 4),
        "reclamation_precision": round(_precision(df.recl_vrai, df.recl_pred), 4),
        "urgence_rappel": round(_rappel(df.urg_vrai, df.urg_pred), 4),
        "urgence_precision": round(_precision(df.urg_vrai, df.urg_pred), 4),
    }


def _ligne(q: Qualification, d_motif: str, d_recl: bool, d_urg: bool, **extra) -> dict:
    sources = [q.motif.source] + [t.source for t in q.types_pieces]
    sources += [x.source for x in (q.reclamation, q.urgence) if x.valeur]
    return {
        "id": q.id,
        "motif_vrai": d_motif,
        "motif_pred": q.motif.valeur,
        "motif_confiance": q.motif.confiance,
        "recl_vrai": d_recl,
        "recl_pred": q.reclamation.valeur,
        "recl_proba": q.reclamation.confiance,
        "urg_vrai": d_urg,
        "urg_pred": q.urgence.valeur,
        "sources_ok": all(s is not None and s.fichier for s in sources),
        "message_lisible": q.message_lisible,
        "extrait_motif": q.motif.source.extrait if q.motif.source else "",
        **extra,
    }


def evaluer_test(
    classeur: Classeur, demandes: list[Demande], dossier: Path
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Qualification]]:
    """Qualifie chaque demande lue sur disque ; renvoie (demandes, pièces, qualifications)."""
    lignes, pieces, qualifs = [], [], {}
    for d in demandes:
        lue = lire_demande(dossier / d.id)
        debut = time.perf_counter()
        q = classeur.qualifier(lue)
        duree = time.perf_counter() - debut
        qualifs[d.id] = q
        lignes.append(
            _ligne(
                q,
                d.motif,
                d.reclamation,
                d.urgence,
                canal=d.canal,
                duree_lecture_s=lue.duree_lecture_s,
                duree_qualif_s=round(duree, 3),
            )
        )
        for p, t in zip(d.pieces, q.types_pieces, strict=True):
            pieces.append(
                {
                    "piece": p.id,
                    "vrai": p.type,
                    "pred": t.valeur,
                    "confiance": t.confiance,
                    "degradation": p.degradation or "natif",
                }
            )
    return pd.DataFrame(lignes), pd.DataFrame(pieces), qualifs


def metriques_pieces(pieces: pd.DataFrame) -> dict[str, float]:
    lisibles = pieces[pieces.pred != ILLISIBLE]
    return {
        "pieces": len(pieces),
        "typage_exactitude": round(float((pieces.vrai == pieces.pred).mean()), 4),
        "typage_exactitude_lisibles": round(float((lisibles.vrai == lisibles.pred).mean()), 4),
        "part_illisibles": round(float((pieces.pred == ILLISIBLE).mean()), 4),
    }


def typage_par_degradation(pieces: pd.DataFrame) -> pd.DataFrame:
    g = pieces.assign(ok=pieces.vrai == pieces.pred, illisible=pieces.pred == ILLISIBLE)
    out = g.groupby("degradation").agg(
        pieces=("ok", "size"), exactitude=("ok", "mean"), illisibles=("illisible", "sum")
    )
    ordre = [o for o in ["natif", "leger", "moyen", "fort"] if o in out.index]
    return out.reindex(ordre).round(4)


def lire_robustesse(chemin: Path) -> list[dict]:
    with chemin.open(encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def evaluer_robustesse(classeur: Classeur | Any, exemples: list[dict]) -> pd.DataFrame:
    """Messages écrits à la main, sans pièce jointe, reçus par mail."""
    lignes = []
    for e in exemples:
        message = Document("message.txt", (Page("message.txt", 1, e["texte"], "message", 0.0),))
        lue = DemandeLue(e["id"], "email", "2026-12-01", e["objet"], message, ())
        q = classeur.qualifier(lue)
        lignes.append(_ligne(q, e["motif"], e["reclamation"], e["urgence"]))
    return pd.DataFrame(lignes)


def lire_documents(dossier: Path, noms: list[str]) -> dict[str, Document]:
    """Extrait le texte de fichiers isolés, avec le même cache que ``lire_demande``."""
    cache = dossier / CACHE
    memo = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
    for nom in noms:
        if nom not in memo:
            memo[nom] = [asdict(p) for p in extraire_fichier(dossier / nom)]
    cache.write_text(json.dumps(memo, ensure_ascii=False), encoding="utf-8")
    return {nom: Document(nom, tuple(Page(**p) for p in memo[nom])) for nom in noms}


def evaluer_devis(annotations: list[dict], dossier: Path) -> pd.DataFrame:
    """Une ligne par devis et par champ : attendu, obtenu, exact, source, alertes."""
    docs = lire_documents(dossier, [f"{a['id']}.pdf" for a in annotations])
    lignes = []
    for a in annotations:
        doc = docs[f"{a['id']}.pdf"]
        ext = extraire_devis(doc)
        a_verifier = bool(ext.alertes) or not lisible(doc)
        for champ in CHAMPS_DEVIS:
            obtenu = ext.champs[champ]
            lignes.append(
                {
                    "devis": a["id"],
                    "degradation": a["degradation"] or "natif",
                    "champ": champ,
                    "attendu": a[champ],
                    "obtenu": obtenu.valeur,
                    "exact": meme_valeur(champ, a[champ], obtenu.valeur),
                    "source": obtenu.source is not None,
                    "alerte": bool(ext.alertes),
                    "a_verifier": a_verifier,
                }
            )
    return pd.DataFrame(lignes)


def metriques_devis(df: pd.DataFrame) -> dict:
    par_champ = df.groupby("champ").exact.mean().round(4).to_dict()
    sures = df[~df.a_verifier]
    par_devis = df.groupby("devis").agg(ok=("exact", "all"), a_verifier=("a_verifier", "first"))
    errones = par_devis[~par_devis.ok]
    return {
        "devis": int(df.devis.nunique()),
        "exactitude_par_champ": par_champ,
        "devis_entierement_justes": round(float(par_devis.ok.mean()), 4),
        "devis_a_verifier": int(par_devis.a_verifier.sum()),
        # Sur les devis que le prototype ne renvoie pas au gestionnaire :
        "exactitude_par_champ_hors_a_verifier": sures.groupby("champ")
        .exact.mean()
        .round(4)
        .to_dict(),
        # Devis faux que rien ne signale : l'erreur qui passerait inaperçue.
        "erreurs_non_signalees": int((~errones.a_verifier).sum()),
        "verifications_inutiles": int((par_devis.ok & par_devis.a_verifier).sum()),
    }


def evaluer_pieces_manquantes(
    qualifs: dict[str, Qualification], demandes: list[Demande]
) -> pd.DataFrame:
    """Compare les pièces manquantes signalées à la vérité terrain, demande par demande."""
    lignes = []
    for d in demandes:
        c = controler_pieces(qualifs[d.id])
        lignes.append(
            {
                "id": d.id,
                "manquantes_vrai": " ; ".join(d.pieces_manquantes),
                "manquantes_pred": " ; ".join(c.manquantes),
                "a_verifier": " ; ".join(c.a_verifier),
                "exact": list(c.manquantes) == d.pieces_manquantes,
            }
        )
    return pd.DataFrame(lignes)
