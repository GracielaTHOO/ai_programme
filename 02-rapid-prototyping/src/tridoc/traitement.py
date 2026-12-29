"""Traitement d'une demande de bout en bout, et enregistrement de la décision du gestionnaire.

Lecture (OCR) → qualification → contrôle des pièces → extraction des devis. Le résultat est une
**proposition** : rien n'est envoyé à l'adhérent. Le gestionnaire valide ou corrige, et sa
décision est enregistrée avec l'écart entre la proposition et le choix final.

Journal des accès (minimisation, données de santé) : on y écrit **qui** a fait **quoi** sur
**quelle demande** et **quels champs** ont été corrigés, jamais le texte des documents ni la
valeur des champs. Les valeurs corrigées vont dans la décision, à côté des fichiers de la demande.
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from tridoc.classement import Classeur, Qualification
from tridoc.extraction import (
    TYPES_DEVIS,
    ControlePieces,
    ExtractionDevis,
    controler_pieces,
    extraire_devis,
)
from tridoc.lecture import DemandeLue, lire_demande

DECISION = "decision.json"


@dataclass(frozen=True)
class Proposition:
    lue: DemandeLue
    qualification: Qualification
    pieces: ControlePieces
    devis: tuple[ExtractionDevis, ...]
    duree_s: float

    @property
    def a_verifier(self) -> list[str]:
        """Raisons pour lesquelles le gestionnaire doit regarder de près."""
        raisons = []
        if not self.qualification.message_lisible:
            raisons.append("message mal numérisé : qualification incertaine")
        raisons += [f"pièce illisible : {f}" for f in self.pieces.a_verifier]
        for d in self.devis:
            raisons += [f"{d.fichier} : {a}" for a in d.alertes]
        return raisons

    @property
    def priorite(self) -> int:
        """Ordre de la file : réclamation, puis urgence, puis à vérifier (plus petit = d'abord)."""
        q = self.qualification
        if q.reclamation.valeur:
            return 0
        if q.urgence.valeur:
            return 1
        return 2 if self.a_verifier else 3


def traiter(rep: Path, classeur: Classeur) -> Proposition:
    """Prépare la proposition pour la demande rangée dans ``rep``."""
    debut = time.perf_counter()
    lue = lire_demande(rep)
    q = classeur.qualifier(lue)
    docs = {d.fichier: d for d in lue.pieces}
    devis = tuple(
        extraire_devis(docs[t.source.fichier])
        for t in q.types_pieces
        if t.valeur in TYPES_DEVIS and t.source is not None
    )
    duree = time.perf_counter() - debut + lue.duree_lecture_s  # OCR éventuellement en cache
    return Proposition(lue, q, controler_pieces(q), devis, round(duree, 3))


def valeurs_proposees(p: Proposition) -> dict[str, object]:
    """Les valeurs que le gestionnaire peut corriger, à plat."""
    q = p.qualification
    valeurs: dict[str, object] = {
        "motif": q.motif.valeur,
        "reclamation": q.reclamation.valeur,
        "urgence": q.urgence.valeur,
    }
    for t in q.types_pieces:
        if t.source is not None:
            valeurs[f"type:{t.source.fichier}"] = t.valeur
    for d in p.devis:
        for nom, champ in d.champs.items():
            valeurs[f"devis:{d.fichier}:{nom}"] = champ.valeur
    return valeurs


def pseudonyme(utilisateur: str) -> str:
    """Identifiant stable du gestionnaire, sans son nom en clair dans le journal."""
    return hashlib.sha256(utilisateur.encode("utf-8")).hexdigest()[:12]


def journaliser(
    journal: Path, utilisateur: str, demande: str, action: str, champs: list[str] | None = None
) -> None:
    """Ajoute une ligne au journal : horodatage, gestionnaire, demande, action, champs touchés."""
    ligne = {
        "horodatage": datetime.now(UTC).isoformat(timespec="seconds"),
        "gestionnaire": pseudonyme(utilisateur),
        "demande": demande,
        "action": action,
        "champs": champs or [],
    }
    journal.parent.mkdir(parents=True, exist_ok=True)
    with journal.open("a", encoding="utf-8") as f:
        f.write(json.dumps(ligne, ensure_ascii=False) + "\n")


def enregistrer_decision(
    rep: Path, p: Proposition, finales: dict[str, object], utilisateur: str, journal: Path
) -> list[str]:
    """Écrit ``decision.json`` (proposé, retenu, corrections) et journalise. Renvoie les champs
    corrigés."""
    proposees = valeurs_proposees(p)
    inconnus = set(finales) - set(proposees)
    if inconnus:
        raise KeyError(f"Champs inconnus : {sorted(inconnus)}")
    retenues = {**proposees, **finales}
    corriges = sorted(k for k in proposees if retenues[k] != proposees[k])
    decision = {
        "demande": p.lue.id,
        "gestionnaire": pseudonyme(utilisateur),
        "horodatage": datetime.now(UTC).isoformat(timespec="seconds"),
        "propose": proposees,
        "retenu": retenues,
        "corriges": corriges,
    }
    (rep / DECISION).write_text(
        json.dumps(decision, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    journaliser(
        journal, utilisateur, p.lue.id, "correction" if corriges else "validation", corriges
    )
    return corriges


def lire_decision(rep: Path) -> dict | None:
    chemin = rep / DECISION
    return json.loads(chemin.read_text(encoding="utf-8")) if chemin.exists() else None
