"""Typage des pièces et qualification des demandes (motif, urgence, réclamation).

Décision D2 (``docs/01-decisions.md``) : moteur **local** par défaut, explicable.

- **Type de pièce** : TF-IDF sur n-grammes de caractères (robuste aux erreurs d'OCR) et
  régression logistique. Une page sans texte exploitable est déclarée ``illisible``.
- **Motif** : TF-IDF sur mots (1-2 grammes) de l'objet, du message et des types de pièces
  jointes, régression logistique.
- **Réclamation** : régression logistique dédiée dont le **seuil est réglé pour le rappel**
  (critère du brief : ≥ 97 %), complétée par le motif « réclamation ».
- **Urgence** : règles lisibles (marqueurs explicites, hospitalisation à moins de 10 jours).

Chaque décision porte sa **source** : fichier, page et extrait qui l'ont emportée.
"""

from __future__ import annotations

import inspect
import re
from dataclasses import dataclass
from datetime import date

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import Pipeline, make_pipeline

from tridoc.documents import lignes_courrier
from tridoc.lecture import DemandeLue, Document
from tridoc.synth import DELAI_URGENCE_HOSPI_J, Demande

ILLISIBLE = "illisible"
MIN_CARACTERES_LISIBLES = 30
SEUIL_CONFIANCE_OCR = 85.0
"""Sous ce seuil de confiance Tesseract, une page est « à vérifier » : sur le jeu de test, toutes
les pages des scans légers et moyens sont au-dessus de 90 (voir docs/04-extraction.md)."""
RAPPEL_CIBLE_RECLAMATION = 0.99
"""Rappel visé sur l'entraînement (validation croisée), avec marge sur le seuil du brief (97 %)."""

MARQUEURS_URGENCE = re.compile(
    r"\burgent|\burgence\b|\bau plus vite\b|\bpressante?\b|\bpressée?\b|\btrès vite\b"
    r"|\bfaire vite\b|avant la fin de la semaine|\bdès que possible\b|\baujourd'hui même\b"
    r"|\ben priorité\b|\bsous \d+ ?(?:h|heures)\b|\b(?:après-)?demain\b",
    re.IGNORECASE,
)
NEGATIONS = ("rien d'", "pas d'", "pas ", "aucune ", "aucun ")
DATE_HOSPI = re.compile(
    r"hospitalisation programm[ée]e le\s+(\d{2})/(\d{2})/(\d{4})", re.IGNORECASE
)


@dataclass(frozen=True)
class Source:
    """D'où vient une décision : fichier, page (à partir de 1) et extrait."""

    fichier: str
    page: int
    extrait: str


@dataclass(frozen=True)
class Decision:
    valeur: str | bool
    confiance: float
    source: Source | None
    methode: str  # "modele", "regle", "seuil"…


@dataclass(frozen=True)
class Qualification:
    id: str
    types_pieces: tuple[Decision, ...]
    motif: Decision
    reclamation: Decision
    urgence: Decision
    message_lisible: bool = True  # False : courrier mal numérisé, qualification à vérifier


# --------------------------------------------------------------------------- textes


def texte_message_entrainement(d: Demande) -> str:
    """Texte du message tel que le prototype le lit (objet + corps, ou courrier entier)."""
    if d.canal == "courrier":
        return "\n".join(lignes_courrier(d))
    return f"{d.objet}\n{d.texte}"


def texte_message_lu(lue: DemandeLue) -> str:
    return f"{lue.objet}\n{lue.message.texte}" if lue.objet else lue.message.texte


def jetons_pieces(types: list[str]) -> str:
    """Les types de pièces deviennent des mots pour le modèle de motif (``piecerib``…)."""
    return " ".join(f"piece{t.replace('_', '')}" for t in types)


def lisible(doc: Document) -> bool:
    """Assez de texte, et OCR assez sûr de lui sur chaque page."""
    assez = sum(c.isalnum() for c in doc.texte) >= MIN_CARACTERES_LISIBLES
    return assez and min(p.confiance for p in doc.pages) >= SEUIL_CONFIANCE_OCR


# --------------------------------------------------------------------------- provenance


def _phrases(texte: str) -> list[str]:
    return [p.strip() for p in re.split(r"(?<=[.!?])\s+|\n+", texte) if p.strip()]


def localiser(doc: Document, motifs: list[str]) -> Source:
    """Première phrase de ``doc`` qui contient l'un des ``motifs`` (par ordre de priorité)."""
    for m in motifs:
        for page in doc.pages:
            for phrase in _phrases(page.texte):
                if m.lower() in phrase.lower():
                    return Source(doc.fichier, page.numero, phrase[:200])
    premiere = doc.pages[0]
    return Source(doc.fichier, premiere.numero, (_phrases(premiere.texte) or [""])[0][:200])


def termes_decisifs(modele: Pipeline, texte: str, classe: str | bool, k: int = 5) -> list[str]:
    """Les ``k`` termes du texte qui poussent le plus le modèle vers ``classe``."""
    vect, clf = modele[0], modele[-1]
    x = vect.transform([texte])
    if len(clf.classes_) == 2:
        poids = clf.coef_[0] if classe == clf.classes_[1] else -clf.coef_[0]
    else:
        poids = clf.coef_[list(clf.classes_).index(classe)]
    contrib = x.multiply(poids).tocsr()
    noms = vect.get_feature_names_out()
    ordre = np.argsort(-contrib.data)[:k]
    return [noms[contrib.indices[i]].strip() for i in ordre if contrib.data[i] > 0]


# --------------------------------------------------------------------------- modèles


def _regression_logistique(c: float) -> LogisticRegression:
    """Régression logistique de régularisation ``1/c`` (``alpha`` remplace ``C`` en 1.10)."""
    options = {"max_iter": 2000, "class_weight": "balanced"}
    if "alpha" in inspect.signature(LogisticRegression).parameters:
        return LogisticRegression(alpha=1 / c, **options)
    return LogisticRegression(C=c, **options)  # pragma: no cover - scikit-learn < 1.10


def _modele_mots(c: float = 4.0) -> Pipeline:
    return make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=2, strip_accents=None),
        _regression_logistique(c),
    )


def _modele_caracteres() -> Pipeline:
    return make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True, min_df=2),
        _regression_logistique(4.0),
    )


class Classeur:
    """Modèles entraînés sur le jeu d'entraînement (textes propres, sans OCR)."""

    def __init__(self, entrainement: list[Demande], graine: int = 0) -> None:
        pieces = [p for d in entrainement for p in d.pieces]
        self.typeur = _modele_caracteres().fit(
            ["\n".join(p.lignes) for p in pieces], [p.type for p in pieces]
        )

        textes = [texte_message_entrainement(d) for d in entrainement]
        avec_pieces = [
            f"{t}\n{jetons_pieces([p.type for p in d.pieces])}"
            for t, d in zip(textes, entrainement, strict=True)
        ]
        self.modele_motif = _modele_mots().fit(avec_pieces, [d.motif for d in entrainement])

        y_recl = np.array([d.reclamation for d in entrainement])
        self.modele_reclamation = _modele_mots(c=8.0)
        plis = StratifiedKFold(n_splits=5, shuffle=True, random_state=graine)
        proba_oof = cross_val_predict(
            self.modele_reclamation, textes, y_recl, cv=plis, method="predict_proba"
        )[:, 1]
        self.seuil_reclamation = seuil_pour_rappel(proba_oof, y_recl, RAPPEL_CIBLE_RECLAMATION)
        self.modele_reclamation.fit(textes, y_recl)

    # ---------------------------------------------------------------- pièces

    def typer(self, doc: Document) -> Decision:
        texte = doc.texte
        if not lisible(doc):
            return Decision(ILLISIBLE, 0.0, Source(doc.fichier, 1, ""), "regle")
        proba = self.typeur.predict_proba([texte])[0]
        i = int(np.argmax(proba))
        classe = str(self.typeur.classes_[i])
        termes = termes_decisifs(self.typeur, texte, classe)
        return Decision(classe, round(float(proba[i]), 3), localiser(doc, termes), "modele")

    # ---------------------------------------------------------------- demande

    def qualifier(self, lue: DemandeLue) -> Qualification:
        types = tuple(self.typer(doc) for doc in lue.pieces)
        texte = texte_message_lu(lue)
        jetons = jetons_pieces([str(t.valeur) for t in types if t.valeur != ILLISIBLE])

        proba = self.modele_motif.predict_proba([f"{texte}\n{jetons}"])[0]
        i = int(np.argmax(proba))
        motif = str(self.modele_motif.classes_[i])
        termes = [t for t in termes_decisifs(self.modele_motif, texte, motif) if t]
        d_motif = Decision(
            motif, round(float(proba[i]), 3), localiser(lue.message, termes), "modele"
        )

        p_recl = float(self.modele_reclamation.predict_proba([texte])[0][1])
        est_recl = p_recl >= self.seuil_reclamation or motif == "reclamation"
        termes_r = termes_decisifs(self.modele_reclamation, texte, True)
        d_recl = Decision(
            est_recl,
            round(p_recl, 3),
            localiser(lue.message, termes_r) if est_recl else None,
            "seuil" if p_recl >= self.seuil_reclamation else ("motif" if est_recl else "seuil"),
        )
        return Qualification(lue.id, types, d_motif, d_recl, urgence(lue), lisible(lue.message))


def seuil_pour_rappel(proba: np.ndarray, y: np.ndarray, rappel: float) -> float:
    """Plus grand seuil dont le rappel (sur ``proba`` hors échantillon) atteint ``rappel``."""
    positifs = np.sort(proba[y.astype(bool)])
    if positifs.size == 0:
        raise ValueError("Aucun exemple positif pour régler le seuil")
    # On peut manquer au plus floor((1 - rappel) * n) positifs.
    manques = int(np.floor((1 - rappel) * positifs.size + 1e-9))
    return float(positifs[manques])


# --------------------------------------------------------------------------- urgence


def urgence(lue: DemandeLue) -> Decision:
    """Urgence par règles : marqueur explicite, ou hospitalisation à moins de 10 jours."""
    for page in lue.message.pages:
        for m in MARQUEURS_URGENCE.finditer(page.texte):
            avant = page.texte[max(0, m.start() - 8) : m.start()].lower()
            if any(avant.endswith(n) for n in NEGATIONS):  # « rien d'urgent »
                continue
            return Decision(True, 1.0, localiser(lue.message, [m.group(0)]), "regle")
    recu = date.fromisoformat(lue.date_reception)
    for doc in lue.pieces:
        for page in doc.pages:
            m = DATE_HOSPI.search(page.texte)
            if not m:
                continue
            try:
                jour = date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
            except ValueError:  # date mal lue par l'OCR
                continue
            if (jour - recu).days < DELAI_URGENCE_HOSPI_J:
                return Decision(True, 1.0, Source(doc.fichier, page.numero, m.group(0)), "regle")
    return Decision(False, 1.0, None, "regle")
