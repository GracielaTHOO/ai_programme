# Plan de la semaine : Projet 2, Rapid Prototyping IA

> Programme « 7 projets IA, une semaine chacun ». Projet 2 sur 7 : passer d'un **brief client**
> ([brief-projet-2.md](../../01-customer-discovery/docs/brief-projet-2.md), issu du projet 1) à
> une **application de démonstration évaluée** en une semaine.

## Le cas

La Mutuelle Alizé (**fictive**) pilote le tri automatique des demandes écrites. Le prototype
reçoit une demande (mail, message de l'espace adhérent ou courrier numérisé) et ses pièces
jointes, puis : extrait le texte, type chaque pièce, qualifie la demande (motif, urgence,
réclamation), liste les pièces manquantes, extrait les champs des devis, et présente le tout
dans une interface de validation. **Rien n'est envoyé à l'adhérent** : l'humain décide.

Toutes les données sont **synthétiques** (générées par `tridoc.synth`).

## Critères d'acceptation (repris du brief)

| Critère | Seuil | Mesuré à |
|---|---|---|
| Rappel de la détection des réclamations | ≥ 97 % | J2 |
| F1 macro sur le motif | ≥ 0,85 | J2 |
| Exactitude des champs de devis (montant total, reste à charge) | ≥ 95 % | J3 |
| Pièces manquantes correctement signalées | ≥ 90 % | J3 |
| Temps de traitement d'une demande | < 10 s | J1 (OCR), J4 (bout en bout) |
| Aucune donnée envoyée hors du périmètre déclaré | revue de code | J5 |
| Chaque sortie de l'IA indique sa source (page, extrait) | 100 % | J3, J4 |

## Livrables

| # | Livrable | Fichier | Jour |
|---|----------|---------|------|
| 1 | Plan de la semaine | `docs/PLAN.md` | J1 |
| 2 | Décisions de démarrage (OCR, modèles, volume) | `docs/01-decisions.md` | J1 |
| 3 | Générateur de demandes et de pièces annotées, scans simulés | `src/tridoc/synth.py`, `documents.py` | J1 |
| 4 | Fabrication des données et jeu de test annoté | `docs/02-donnees-synthetiques.md`, `data/test/annotations.jsonl` | J1 |
| 5 | Extraction du texte (OCR local) et sa qualité | `src/tridoc/ocr.py`, `results/ocr_qualite_test.csv` | J1 |
| 6 | Typage des pièces, qualification (motif, urgence, réclamation), option LLM | `src/tridoc/classement.py`, `llm.py`, `docs/03-qualification.md` | J2 |
| 7 | Extraction des champs de devis, pièces manquantes, pages à vérifier | `src/tridoc/extraction.py`, `docs/04-extraction.md` | J3 |
| 8 | Interface de validation (correction en un clic), journal des accès | `app.py`, `src/tridoc/traitement.py` | J4 |
| 9 | Rapport d'évaluation, revue de code, PR | `docs/05-evaluation.md`, PR GitHub | J5 |

## Jour par jour

### J1 : lundi 21 décembre, cadrage et données
- [x] Trancher les 3 questions du brief (validées par Graciela) → `docs/01-decisions.md`
- [x] Référentiel : 8 motifs, 7 types de pièces, pièces attendues par motif
- [x] Générateur déterministe : messages, courriers, 7 types de pièces, vérité terrain
- [x] Scans simulés à 3 niveaux de dégradation (léger, moyen, fort)
- [x] OCR local (couche texte PDF, sinon Tesseract `fra`), provenance page par page
- [x] Mesure de la qualité de l'OCR (CER) par niveau de dégradation
- [x] Tests (pytest, couverture ≥ 90 %), lint (ruff), CI GitHub Actions

### J2 : mercredi 23 décembre (rattrapage), typage et qualification
- [x] Typage des pièces (TF-IDF caractères + régression logistique, « illisible » sous 30 caractères)
- [x] Qualification : motif, urgence, réclamation, avec seuil réglé pour un rappel ≥ 97 % sur les réclamations
- [x] Option LLM (un seul appel structuré) branchée derrière la même interface, désactivée par défaut
- [x] Évaluation : F1 macro, rappel réclamations, matrice de confusion → `docs/03-qualification.md`
- [x] Jeu de robustesse de 48 messages écrits à la main : le test généré est trop facile

### J3 : mercredi 23 décembre, extraction et provenance
- [x] Champs des devis (montant total, part Sécurité sociale, reste à charge, professionnel, date)
- [x] Jeu complémentaire de 100 devis (les 300 demandes n'en contiennent que ≈ 25)
- [x] Pièces attendues / manquantes ; chaque sortie porte sa source (fichier, page, extrait)
- [x] Scans « fort » : détection des pages illisibles par la confiance de Tesseract et renvoi
      explicite au gestionnaire plutôt qu'une sortie fausse → `docs/04-extraction.md`

### J4 : mardi 29 décembre (décalé), interface de validation
- [x] Application de démonstration (`app.py`, Streamlit) : file par priorité, détail, correction en un clic
- [x] Journal des accès et des corrections (minimisation : pas de texte de santé dans les journaux)
- [x] Temps de traitement bout en bout par demande, affiché pour chaque demande

### J5 : mardi 29 décembre, évaluation et livraison
- [x] Rapport d'évaluation contre les 7 critères du brief → `docs/05-evaluation.md`
- [x] Revue de code (périmètre des données, provenance) : 3 problèmes corrigés au J5, 3 en cours de semaine
- [x] README final, PR

## Définition de « terminé »

- Chaque chiffre des documents est reproductible par une commande `python -m tridoc …`.
- CI verte : lint, tests sur Python 3.11 et 3.13, couverture ≥ 90 %, vérité terrain à jour.
- Une PR relisible : description, captures, décisions et limites.
