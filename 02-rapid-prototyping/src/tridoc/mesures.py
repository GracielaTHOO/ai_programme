"""Mesures de qualité de l'extraction de texte."""

from __future__ import annotations

import re


def normaliser(texte: str) -> str:
    """Réduit les blancs à une espace : on mesure le contenu, pas la mise en page."""
    return re.sub(r"\s+", " ", texte).strip()


def levenshtein(a: str, b: str) -> int:
    """Distance d'édition (insertions, suppressions, substitutions), en O(len(a) * len(b))."""
    if len(a) < len(b):
        a, b = b, a
    precedente = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        courante = [i]
        for j, cb in enumerate(b, start=1):
            courante.append(
                min(precedente[j] + 1, courante[j - 1] + 1, precedente[j - 1] + (ca != cb))
            )
        precedente = courante
    return precedente[-1]


def cer(reference: str, hypothese: str) -> float:
    """Taux d'erreur caractère (CER) après normalisation des espaces. 0 = parfait."""
    ref, hyp = normaliser(reference), normaliser(hypothese)
    if not ref:
        return 0.0 if not hyp else 1.0
    return levenshtein(ref, hyp) / len(ref)
