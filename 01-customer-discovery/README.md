# 01 · Customer Discovery IA

Projet 1 sur 7 du [programme AI Engineer](../README.md). Avant de coder une solution IA,
cadrer le problème métier d'un client fictif, la **Mutuelle Alizé**, qui veut « de l'IA »
pour son service adhérents : recueil des besoins, cartographie des workflows, métriques de
succès, dimensionnement et recommandation.

> Entreprise, personnes, entretiens et données sont **synthétiques**.

## Livrables

| Document | Contenu |
|---|---|
| [PLAN.md](docs/PLAN.md) | Plan de la semaine, jour par jour |
| [01-probleme.md](docs/01-probleme.md) | Énoncé du problème, chiffres de référence, hypothèses, périmètre |
| [02-parties-prenantes.md](docs/02-parties-prenantes.md) | Cartographie, matrice influence/intérêt, personas |
| [donnees-synthetiques.md](docs/donnees-synthetiques.md) | Comment les données fictives sont fabriquées, ce qu'elles valent |
| [entretiens/](docs/entretiens/) | [Guide d'entretien](docs/entretiens/guide-entretien.md), 6 entretiens synthétiques, [synthèse](docs/entretiens/synthese.md) |
| [03-workflows.md](docs/03-workflows.md) | Workflows actuel et cible, simulation de la file, contraintes |
| `04-metriques.md`, `05-priorisation.md` | Métriques de succès, dimensionnement (J4) |
| `06-recommandation.md` | Go / no-go et brief du projet 2 (J5) |

## Outillage

Le package `discovery` produit les chiffres cités dans les documents, de façon reproductible.

```bash
cd 01-customer-discovery
pip install -e ".[dev]"
python -m discovery all      # toutes les étapes, écrit data/ et results/
pytest                       # 52 tests
```

| Commande | Rôle | Sortie |
|---|---|---|
| `synth` | 20 000 demandes adhérents synthétiques (graine fixe) | `data/demandes.csv` |
| `baseline` | Délais, réouvertures, satisfaction, effort et ETP, par motif | `results/baseline.json`, `results/baseline_par_motif.csv` |
| `sizing` | Heures, ETP et euros en jeu, 3 scénarios, retour sur investissement | `results/dimensionnement.csv` |
| `interviews` | Code les entretiens annotés en matrice douleurs × rôles | `results/douleurs.csv`, `results/entretiens_mentions.csv` |
| `simulate` | File d'attente des demandes écrites : 3 scénarios et sensibilité | `results/simulation.csv`, `results/simulation_sensibilite.csv` |

## Résultats de référence (graine 42)

| Indicateur | Valeur |
|---|---|
| Demandes par jour ouvré | 303 |
| Délai médian / 90ᵉ centile (écrit) | 33 h / 95 h |
| Demandes écrites hors 48 h | 32 % |
| Taux de réouverture | 12 % |
| Effort annualisé | 9,0 ETP |
| Gain central estimé | 3,5 ETP, retour sur investissement en 8 mois |
| Hors 2 jours ouvrés (simulation) | 36 % aujourd'hui, 0 % avec tri automatique |
