# Programme AI Engineer : 7 projets, 7 semaines

Portfolio orienté **AI Engineer / Forward Deployed Engineer** : un projet par semaine, chacun
livré avec code, tests, CI, revue de code et pull request.
Claude pour la génération de data, l'écriture de code
Moi pour le cadre, les prises de décisions, la revue de code, les PR et la finalisation des projets.

Fil rouge : la **Mutuelle Alizé**, mutuelle santé fictive. Toutes les données sont
synthétiques ou publiques.

| # | Projet | Compétence | Dossier | Statut |
|---|--------|------------|---------|--------|
| 1 | Customer Discovery | Choisir un problème métier, recueillir les besoins, cartographier les workflows, définir des métriques de succès | [01-customer-discovery](01-customer-discovery/) | Terminé · [recommandation](01-customer-discovery/docs/06-recommandation.md) |
| 2 | Rapid Prototyping | Application IA de traitement de documents à partir d’un brief client | [02-rapid-prototyping](02-rapid-prototyping/) | Terminé · [évaluation](02-rapid-prototyping/docs/05-evaluation.md) |
| 3 | Enterprise Integration | Backend reliant API, bases de données et authentification | `03-enterprise-integration` | À venir |
| 4 | Enterprise RAG | Assistant de connaissances interne : retrieval, sécurité, observabilité | `04-enterprise-rag` | À venir |
| 5 | Agentic Workflows | Outils, mémoire, orchestration, validations humaines | `05-agentic-workflows` | À venir |
| 6 | AI Evaluations | Cadre d'évaluation : qualité, fiabilité, régressions | `06-ai-evaluations` | À venir |
| 7 | Production Deployment | Full-stack Docker, cloud, CI/CD | `07-production-deployment` | À venir |

## Conventions

- Un dossier par projet, autonome (son `pyproject.toml`, ses tests, son workflow CI filtré par chemin).
- Une branche et une pull request par semaine ; `main` ne reçoit que des PR revues.
- Python ≥ 3.11, `ruff` (lint et format), `pytest` avec couverture ≥ 90 %.
- Documentation en français ; chaque chiffre cité est reproductible par une commande.

## Licence

MIT
