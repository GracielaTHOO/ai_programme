# Projet 2 · Rapid Prototyping : tri des demandes écrites

> Programme AI Engineer, projet 2 sur 7. Cas **fictif** : la Mutuelle Alizé, mutuelle santé.
> Point de départ : le [brief client](../01-customer-discovery/docs/brief-projet-2.md) issu du projet 1.

**But** : en une semaine, un prototype qui reçoit une demande d'adhérent (mail ou courrier
numérisé, avec ses pièces jointes), en extrait le texte, type les pièces, qualifie la demande
(motif, urgence, réclamation), signale les pièces manquantes, lit les devis, et laisse un
gestionnaire valider ou corriger en un clic. Aucune réponse n'est envoyée à l'adhérent.

**État** : J1 fait (données et OCR). Voir le [plan de la semaine](docs/PLAN.md).

## Documents

| | |
|---|---|
| [PLAN.md](docs/PLAN.md) | Plan jour par jour, critères d'acceptation |
| [01-decisions.md](docs/01-decisions.md) | OCR local, LLM en option, volume des jeux ; qualité de l'OCR mesurée |
| [02-donnees-synthetiques.md](docs/02-donnees-synthetiques.md) | Comment les demandes, pièces et scans sont fabriqués |

## Lancer

Prérequis : Python ≥ 3.11 et Tesseract avec le français
(`sudo apt-get install tesseract-ocr tesseract-ocr-fra`, ou `brew install tesseract tesseract-lang`).

```bash
pip install -e ".[dev]"
python -m tridoc generer          # 300 demandes de test : documents + vérité terrain (≈ 20 s)
python -m tridoc ocr              # qualité de l'extraction de texte → results/
pytest --cov=tridoc
```

## Structure

```text
src/tridoc/
├── referentiel.py   8 motifs, 7 types de pièces, pièces attendues par motif
├── synth.py         demandes et pièces synthétiques + vérité terrain
├── documents.py     rendu PDF, courriers, scans dégradés (3 niveaux)
├── ocr.py           texte page par page : couche PDF ou Tesseract, avec provenance
├── mesures.py       taux d'erreur caractère (CER)
├── jeu.py           jeux de test / entraînement, mesure de l'OCR
└── cli.py           python -m tridoc …
```
