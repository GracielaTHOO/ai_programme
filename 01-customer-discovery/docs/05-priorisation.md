# 05 · Dimensionnement et priorisation des cas d'usage

> Calcul : `python -m discovery prioritize` → `results/priorisation.csv`.
> Hypothèses de chaque candidat : `CAS_USAGE` dans `src/discovery/priorisation.py`.

## Méthode

**Priorité = valeur × faisabilité ÷ risque**

| Axe | Échelle | Source |
|---|---|---|
| Valeur | 1 à 5 | Moyenne de deux notes ramenées sur 1-5 entre candidats : les **heures gagnées par an** (calculées sur les demandes) et le **poids des douleurs** adressées (score des entretiens) |
| Faisabilité | 1 à 5 | Jugement d'équipe : données disponibles, intégration au SI, maturité technique |
| Risque | 1 à 5 | Jugement d'équipe : visibilité d'une erreur par l'adhérent, conformité, réversibilité |

Diviser par le risque, plutôt que le soustraire, pénalise fortement les cas qui exposent
l'adhérent à une erreur : c'est la ligne rouge exprimée dans quatre entretiens sur six.

## Résultat

| Rang | Cas d'usage | IA | Heures/an | ETP | Valeur | Faisab. | Risque | **Priorité** |
|---|---|---|---|---|---|---|---|---|
| 1 | Tri et qualification automatiques | oui | 1 687 | 1,05 | 4,22 | 4 | 2 | **8,45** |
| 2 | Préparation du dossier | oui | 2 528 | 1,57 | 4,33 | 3 | 2 | **6,50** |
| 3 | +4 points de disponibilité (organisation) | **non** | 514 | 0,32 | 1,59 | 4 | 1 | **6,35** |
| 4 | Brouillon de réponse validé | oui | 1 007 | 0,63 | 1,75 | 4 | 3 | 2,33 |
| 5 | Lecture des courriers numérisés | oui | 758 | 0,47 | 1,52 | 3 | 2 | 2,27 |
| 6 | Envoi automatique des attestations | oui | 360 | 0,22 | 1,30 | 4 | 3 | 1,73 |
| 7 | Chatbot adhérent | oui | 847 | 0,53 | 1,45 | 2 | 5 | **0,58** |

```mermaid
quadrantChart
    title Valeur et facilité (faisabilité ÷ risque)
    x-axis Faible valeur --> Forte valeur
    y-axis Difficile ou risqué --> Facile et sûr
    quadrant-1 Faire en premier
    quadrant-2 Gains rapides
    quadrant-3 À éviter
    quadrant-4 Projets de fond
    Tri et qualification: [0.81, 0.44]
    Préparation du dossier: [0.83, 0.31]
    Organisation sans IA: [0.15, 0.95]
    Brouillon de réponse: [0.19, 0.26]
    OCR courrier: [0.13, 0.31]
    Attestations auto: [0.08, 0.24]
    Chatbot adhérent: [0.11, 0.05]
```

(Axe horizontal : (valeur − 1) ÷ 4. Axe vertical : faisabilité ÷ risque, ramené de [0,4 ; 4] à [0 ; 1], bornes resserrées pour l'affichage.)

## Lecture

1. **Tri et qualification d'abord.** Gain modeste en heures (1 ETP) mais il attaque quatre
   douleurs à la fois et, surtout, il fait passer la file sous son seuil de saturation
   (`03-workflows.md`) : c'est le levier qui fait tomber les délais.
2. **Préparation du dossier ensuite.** Plus gros gain en heures, mais dépend de l'API du SI :
   faisabilité 3. Elle rend le dispositif robuste quand la disponibilité baisse.
3. **L'alternative sans IA est troisième.** Réorganiser le téléphone et les réunions pour gagner
   4 points de disponibilité est presque aussi prioritaire que la préparation, pour un risque
   minimal. **Elle doit être lancée en parallèle**, pas opposée à l'IA : les deux leviers se
   cumulent et la combinaison protège contre les aléas (absences, pics).
4. **Le chatbot est dernier.** C'était l'intuition initiale du sponsor. Il vise une douleur peu
   citée, expose l'adhérent à des erreurs sur des données de santé et demande une refonte du
   front : priorité 0,58, quinze fois moins que le tri.

## Dimensionnement

| | Tri + préparation (cas 1 et 2) | Scénario central global (`sizing`) |
|---|---|---|
| Heures gagnées par an | ≈ 4 200 h | 4 883 h |
| ETP libérés | ≈ 2,6 | 3,0 |
| Gain brut à 38 €/h | ≈ 160 k€ | 186 k€ |

Le scénario central de `sizing` (J1) suppose en plus l'automatisation partielle de plusieurs
motifs (attestations, questions de remboursement), que la priorisation repousse à plus tard.
**On retient donc la colonne de gauche** pour la recommandation : ≈ 2,6 ETP rendus aux dossiers
complexes, sans réduction d'effectif (engagement à prendre envers les équipes, voir
`02-parties-prenantes.md`).

Coût estimé (hypothèses J1) : 120 k€ de construction, ≈ 33 k€ par an de fonctionnement.
Retour sur investissement ≈ 11 mois sur la colonne de gauche.

## Limites

- **Notes de faisabilité et de risque subjectives** : elles sont écrites avec leur justification
  dans le code pour être contestées en atelier. Un écart d'un point sur le risque du brouillon
  (3 → 2) le ferait passer devant l'OCR, pas devant le trio de tête.
- **Échelle relative** : la valeur est normalisée entre candidats. Sur un petit échantillon de
  demandes, les heures changent d'ordre de grandeur et le classement aussi (le test
  `test_catalogue_par_defaut_sur_le_jeu_de_reference` fixe le classement sur le jeu de référence).
- **Gains non additifs** : le tri et la préparation agissent sur les mêmes demandes ; la somme
  des heures est un majorant.
- Les gains en heures ne sont pas des économies tant que le temps libéré n'est pas réaffecté.
