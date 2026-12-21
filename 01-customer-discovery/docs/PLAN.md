# Plan de la semaine : Projet 1, Customer Discovery IA

> Programme « 7 projets IA, une semaine chacun » pour un profil AI / Forward Deployed Engineer.
> Projet 1 sur 7 : avant de coder une solution IA, savoir **quel problème** on résout,
> **pour qui**, **dans quel workflow**, et **comment on saura que ça marche**.

## Organisation

Dépôt `ai-programme` (un dossier par projet). Ce projet vit dans `01-customer-discovery/`,
sur une branche dédiée fusionnée par pull request en fin de semaine.

## Le cas

**Mutuelle Alizé** est une mutuelle santé **fictive** (≈ 60 000 adhérents, 9 ETP au service
adhérents). Elle reçoit ≈ 80 000 demandes par an par mail, espace adhérent, courrier et téléphone.
La direction envisage « de l'IA » pour absorber la charge. Le rôle du Forward Deployed Engineer :
transformer cette envie floue en un problème cadré, mesuré et priorisé.

Toutes les données, personnes et entretiens sont **synthétiques**. Aucune donnée réelle
d'assuré, d'entreprise ou de client n'est utilisée.

## Livrables

| # | Livrable | Fichier | Jour |
|---|----------|---------|------|
| 1 | Plan de la semaine | `docs/PLAN.md` | J1 |
| 2 | Énoncé du problème, hypothèses, périmètre | `docs/01-probleme.md` | J1 |
| 3 | Parties prenantes, personas, matrice influence/intérêt | `docs/02-parties-prenantes.md` | J1 |
| 4 | Générateur de demandes synthétiques + baseline | `src/discovery/` | J1 |
| 5 | Guide d'entretien + 6 entretiens synthétiques + synthèse | `docs/entretiens/` | J2 |
| 5 bis | Fabrication des données synthétiques | `docs/donnees-synthetiques.md` | J2 |
| 6 | Cartographie des workflows actuel / cible (Mermaid), simulation | `docs/03-workflows.md` | J3 |
| 7 | Métriques de succès : nord, guardrails, baseline, cibles | `docs/04-metriques.md` | J4 |
| 8 | Dimensionnement et priorisation des cas d'usage | `docs/05-priorisation.md` | J4 |
| 9 | Recommandation go / no-go + brief du projet 2 | `docs/06-recommandation.md`, `docs/brief-projet-2.md` | J5 |
| 10 | Revue de code, PR, release notes | PR GitHub | J5 |

## Jour par jour

### J1 : mardi 15 décembre, cadrage
- [x] Choisir le problème métier et l'entreprise fictive
- [x] Énoncé du problème (format « Qui / Quoi / Pourquoi maintenant / Comment on le saura »)
- [x] Cartographie des parties prenantes et personas
- [x] Package `discovery` : générateur synthétique déterministe, baseline, dimensionnement, CLI
- [x] Tests (pytest, couverture ≥ 90 %), lint (ruff), CI GitHub Actions

### J2 : mercredi 16 décembre, recueil des besoins
- [x] Guide d'entretien semi-directif (questions ouvertes, pas de solution suggérée)
- [x] 6 entretiens synthétiques (gestionnaire, superviseur, réclamations, DSI, DPO, adhérent)
- [x] Grille de synthèse : douleurs, fréquence, gravité, citations, contradictions
- [x] Carte d'empathie et « Jobs To Be Done » des personas
- [x] Outil : `discovery.interviews` pour coder les entretiens (tags → matrice douleurs × rôles), tests
- [x] Page `docs/donnees-synthetiques.md` : comment les données fictives sont fabriquées

### J3 : jeudi 17 décembre, workflows
- [x] Workflow actuel (as-is) en Mermaid : réception → tri → traitement → réponse → relance
- [x] Points de friction chiffrés avec la baseline (délais, réouvertures, effort par motif)
- [x] Workflow cible (to-be) avec l'IA : où elle agit, où l'humain valide (human-in-the-loop)
- [x] Contraintes : RGPD (données de santé, art. 9), HDS, AI Act (transparence), réclamations (ACPR)
- [x] Outil : simulation de file d'attente (`discovery.simulation`) et analyse de sensibilité

### J4 : vendredi 18 décembre, métriques et priorisation
- [x] Arbre de métriques : North Star, métriques d'entrée, guardrails (erreurs, réclamations, équité)
- [x] Baseline, cible à 3 mois et à 12 mois, méthode de mesure (avant/après par étapes + tirages aléatoires)
- [x] Dimensionnement (heures, ETP, €, retour sur investissement)
- [x] Matrice valeur × faisabilité ÷ risque (`discovery.priorisation`), choix du premier cas d'usage
- [x] Rapport HTML généré (`python -m discovery report`) publié en artefact CI

### J5 : lundi 21 décembre, recommandation et livraison
- [x] Recommandation go / no-go, plan de pilote 8 semaines, risques et parades
- [x] Brief client pour le projet 2 (Rapid Prototyping : traitement de documents)
- [x] Revue de code complète : 3 problèmes trouvés et corrigés (périmètre du dimensionnement,
      unité du délai cible, reproductibilité des tirages entre versions de NumPy)
- [x] README final, rapport HTML, pull request, CI verte

## Définition de « terminé »

- Chaque affirmation chiffrée des documents est reproductible avec `python -m discovery all`.
- CI verte (lint, tests sur Python 3.11 et 3.13, couverture ≥ 90 %, résultats à jour).
- Une PR relisible : description, captures, liste des décisions et des limites.
- Un lecteur recruteur comprend en 2 minutes le problème, la méthode et la recommandation.
