# Projet 2 · Rapid Prototyping : tri des demandes écrites

> Programme AI Engineer, projet 2 sur 7. Cas **fictif** : la Mutuelle Alizé, mutuelle santé.
> Point de départ : le [brief client](../01-customer-discovery/docs/brief-projet-2.md) issu du projet 1.

**But** : en une semaine, un prototype qui reçoit une demande d'adhérent (mail ou courrier
numérisé, avec ses pièces jointes), en extrait le texte, type les pièces, qualifie la demande
(motif, urgence, réclamation), signale les pièces manquantes, lit les devis, et laisse un
gestionnaire valider ou corriger en un clic. Aucune réponse n'est envoyée à l'adhérent.

**État** : terminé. Verdict et limites : [rapport d'évaluation](docs/05-evaluation.md).

![Interface de validation](docs/apercu-app.png)

## Documents

| | |
|---|---|
| [PLAN.md](docs/PLAN.md) | Plan jour par jour, critères d'acceptation |
| [01-decisions.md](docs/01-decisions.md) | OCR local, LLM en option, volume des jeux ; qualité de l'OCR mesurée |
| [02-donnees-synthetiques.md](docs/02-donnees-synthetiques.md) | Comment les demandes, pièces et scans sont fabriqués |
| [03-qualification.md](docs/03-qualification.md) | Typage des pièces, motif, réclamation, urgence ; jeu de robustesse ; option LLM |
| [04-extraction.md](docs/04-extraction.md) | Champs des devis, pièces manquantes, pages « à vérifier » |
| [05-evaluation.md](docs/05-evaluation.md) | Rapport final : 7 critères du brief, interface, revue de code, suite |

## Résultats (critères du brief)

| Critère | Seuil | Mesuré |
|---|---|---|
| Rappel réclamations | ≥ 97 % | 100 % sur le test ; **83 %** sur 48 messages écrits à la main ❌ |
| F1 macro motif | ≥ 0,85 | 0,99 sur le test ; 0,88 sur les messages écrits à la main |
| Champs de devis exacts (total, reste à charge) | ≥ 95 % | 92-94 % ; **100 %** hors devis signalés « à vérifier » (9 %) |
| Pièces manquantes correctes | ≥ 90 % | 99,7 % |
| Temps par demande | < 10 s | 4,6 s au 95ᵉ centile |
| Source de chaque sortie | 100 % | 100 % |
| Aucune donnée hors du périmètre | revue de code | vérifié (télémétrie Streamlit coupée) |

## Lancer

Prérequis : Python ≥ 3.11 et Tesseract avec le français
(`sudo apt-get install tesseract-ocr tesseract-ocr-fra`, ou `brew install tesseract tesseract-lang`).

```bash
pip install -e ".[dev,app]"
python -m tridoc generer          # 300 demandes de test : documents + vérité terrain (≈ 20 s)
python -m tridoc generer-devis    # jeu complémentaire de 100 devis
python -m tridoc ocr              # qualité de l'extraction de texte → results/ (≈ 6 min)
python -m tridoc evaluer          # typage, qualification, devis, pièces manquantes → results/
streamlit run app.py              # interface de validation (60 premières demandes)
# Option LLM (payante, envoie le texte hors du poste) :
# pip install -e ".[llm]" && ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
# python -m tridoc evaluer-llm --accepter-envoi
pytest --cov=tridoc
```

## Structure

```text
app.py               interface de validation (Streamlit)
src/tridoc/
├── referentiel.py   8 motifs, 7 types de pièces, pièces attendues par motif
├── synth.py         demandes et pièces synthétiques + vérité terrain
├── documents.py     rendu PDF, courriers, scans dégradés (3 niveaux)
├── ocr.py           texte page par page : couche PDF ou Tesseract, avec provenance
├── mesures.py       taux d'erreur caractère (CER)
├── lecture.py       lecture d'une demande reçue (meta.json + fichiers), cache de l'OCR
├── classement.py    typage des pièces, motif, réclamation, urgence, avec leur source
├── extraction.py    champs des devis, contrôle de cohérence, pièces manquantes
├── llm.py           option : un seul appel structuré à Claude (désactivée par défaut)
├── traitement.py    demande de bout en bout, décision du gestionnaire, journal des accès
├── evaluation.py    métriques contre la vérité terrain et le jeu de robustesse
├── jeu.py           jeux de test / entraînement / devis, mesure de l'OCR
└── cli.py           python -m tridoc …
```
