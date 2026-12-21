# 01 · Customer Discovery IA

Projet 1 sur 7 du [programme AI Engineer](../README.md). Avant de coder une solution IA,
cadrer le problème métier d'un client fictif, la **Mutuelle Alizé**, qui veut « de l'IA »
pour son service adhérents : recueil des besoins, cartographie des workflows, métriques de
succès, dimensionnement et recommandation.

> Entreprise, personnes, entretiens et données sont **synthétiques**.

## En 30 secondes

- **Demande du client** : « un chatbot » pour un service adhérents débordé.
- **Ce que la discovery montre** : le goulot est le **tri** et la **recherche d'information**,
  pas la rédaction ; la file tourne à 98 % de sa capacité, donc un petit gain de temps fait
  tomber les retards ; les adhérents qui écrivent par courrier sont les plus pénalisés.
- **Recommandation** : pilote de 8 semaines (tri automatique, puis préparation des dossiers,
  validation humaine systématique), chantier d'organisation en parallèle, **pas de chatbot**.
- **Enjeu** : ≈ 2,6 ETP rendus aux dossiers complexes, retour sur investissement ≈ 11 mois,
  réponses sous 2 jours ouvrés sans relance de 73 % à 85 %.

## Livrables

| Document | Contenu |
|---|---|
| [PLAN.md](docs/PLAN.md) | Plan de la semaine, jour par jour |
| [01-probleme.md](docs/01-probleme.md) | Énoncé du problème, chiffres de référence, hypothèses, périmètre |
| [02-parties-prenantes.md](docs/02-parties-prenantes.md) | Cartographie, matrice influence/intérêt, personas |
| [donnees-synthetiques.md](docs/donnees-synthetiques.md) | Comment les données fictives sont fabriquées, ce qu'elles valent |
| [entretiens/](docs/entretiens/) | [Guide d'entretien](docs/entretiens/guide-entretien.md), 6 entretiens synthétiques, [synthèse](docs/entretiens/synthese.md) |
| [03-workflows.md](docs/03-workflows.md) | Workflows actuel et cible, simulation de la file, contraintes |
| [04-metriques.md](docs/04-metriques.md) | North Star, métriques d'entrée, garde-fous, méthode de mesure |
| [05-priorisation.md](docs/05-priorisation.md) | Priorisation de 7 cas d'usage (dont une alternative sans IA), dimensionnement |
| [06-recommandation.md](docs/06-recommandation.md) | **Go conditionnel** pour un pilote de 8 semaines (tri puis préparation), no-go sur le chatbot |
| [brief-projet-2.md](docs/brief-projet-2.md) | Brief client du prototype de traitement de documents (projet 2) |

## Outillage

Le package `discovery` produit les chiffres cités dans les documents, de façon reproductible.

```bash
cd 01-customer-discovery
pip install -e ".[dev]"
python -m discovery all      # toutes les étapes, écrit data/ et results/
pytest                       # 72 tests
```

| Commande | Rôle | Sortie |
|---|---|---|
| `synth` | 20 000 demandes adhérents synthétiques (graine fixe) | `data/demandes.csv` |
| `baseline` | Délais, réouvertures, satisfaction, effort et ETP, par motif | `results/baseline.json`, `results/baseline_par_motif.csv` |
| `sizing` | Heures, ETP et euros en jeu, 3 scénarios, retour sur investissement | `results/dimensionnement.csv` |
| `interviews` | Code les entretiens annotés en matrice douleurs × rôles | `results/douleurs.csv`, `results/entretiens_mentions.csv` |
| `simulate` | File d'attente des demandes écrites : 3 scénarios et sensibilité | `results/simulation.csv`, `results/simulation_sensibilite.csv` |
| `prioritize` | Classe les cas d'usage : valeur × faisabilité ÷ risque | `results/priorisation.csv` |
| `report` | Rapport HTML autonome (aussi publié en artefact de la CI) | `results/rapport.html` |

## Résultats de référence (graine 42)

| Indicateur | Valeur |
|---|---|
| Demandes par jour ouvré | 303 |
| Délai médian / 90ᵉ centile (écrit) | 33 h / 95 h |
| Demandes écrites hors 2 jours ouvrés | 17 % (courrier : 49 %) |
| Taux de réouverture | 12 % |
| Effort annualisé | 9,0 ETP |
| Premier cas d'usage | Tri et qualification automatiques, puis préparation du dossier |
| Gain retenu (tri + préparation) | ≈ 2,6 ETP, retour sur investissement ≈ 11 mois |
| Hors 2 jours ouvrés (simulation) | 23 % aujourd'hui, 0 % avec tri automatique |
