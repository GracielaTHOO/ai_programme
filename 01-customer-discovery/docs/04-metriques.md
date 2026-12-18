# 04 · Métriques de succès

> Baselines tirées du jeu synthétique (`results/baseline.json`, graine 42) et de la
> simulation (`results/simulation.csv`). Cibles = hypothèses à négocier avec le sponsor.

## Principe

Une seule métrique ne suffit pas : on peut baisser les délais en répondant vite et faux.
On suit donc trois étages :

1. une **North Star** qui résume la valeur pour l'adhérent et pour la mutuelle ;
2. des **métriques d'entrée** que l'équipe pilote chaque semaine et qui font bouger la North Star ;
3. des **garde-fous** qui arrêtent le pilote s'ils se dégradent, quel que soit le gain.

```mermaid
flowchart TD
    NS["North Star<br/>Demandes écrites résolues<br/>sous 2 jours ouvrés, sans relance"]
    E1[Délai réception → qualification] --> NS
    E2[Réclamations routées le jour même] --> NS
    E3[Temps de traitement moyen] --> NS
    E4[Pièces manquantes signalées<br/>dans l'accusé de réception] --> NS
    NS -.surveillée par.- G[Garde-fous : rappel réclamations,<br/>réouvertures, satisfaction, conformité, coût, équité]
```

## 1. North Star

**Part des demandes écrites qui reçoivent une première réponse sous 2 jours ouvrés et ne sont
pas rouvertes dans les 15 jours.**

Elle combine la rapidité (ce que l'adhérente attend, E6) et la justesse (ce que craignent
gestionnaires et réclamations, E1, E3). Une réponse rapide mais incomplète ne compte pas.

| | Valeur |
|---|---|
| Baseline (jeu synthétique, 48 h calendaires comme approximation) | **60 %** |
| Cible fin de pilote (3 mois) | 75 % |
| Cible 12 mois | 85 % |

## 2. Métriques d'entrée

| Métrique | Définition | Baseline | Cible 3 mois | Cible 12 mois | Levier |
|---|---|---|---|---|---|
| Délai de qualification | Médiane réception → motif et urgence attribués | Non mesuré (E2 : tri manuel partiel) | < 15 min | < 5 min | Tri automatique |
| Réclamations routées à J0 | Part des réclamations chez la chargée le jour de réception | Non mesuré ; E3 : jusqu'à 9 jours | 80 % | 95 % | Détection des réclamations |
| Temps de traitement moyen | Minutes agent par demande écrite | 11,2 min | 9,5 min | 8,5 min | Tri + préparation |
| Pièces manquantes signalées à J0 | Part des demandes incomplètes dont l'accusé liste la pièce | ≈ 0 % | 60 % | 85 % | Qualification des pièces attendues |
| Demandes hors 2 jours ouvrés (simulation) | Part des demandes écrites au-delà de 16 h ouvrées | 36 % | < 15 % | < 5 % | Effet de seuil (03-workflows) |
| Charge de la file | Temps de traitement ÷ capacité disponible | 98 % | < 90 % | < 85 % | Tous |

Les deux premières lignes ne sont **pas mesurées aujourd'hui** : la première tâche du pilote
est d'instrumenter la file (horodatage de chaque étape) pendant 2 semaines **avant** d'activer
l'IA, pour disposer d'une vraie baseline.

## 3. Garde-fous

Si un garde-fou franchit son seuil d'arrêt, on suspend la fonction concernée et on analyse
avant de reprendre.

| Garde-fou | Baseline | Seuil d'alerte | Seuil d'arrêt | Pourquoi |
|---|---|---|---|---|
| **Rappel** de la détection des réclamations | — | < 97 % | < 95 % | Une réclamation manquée coûte bien plus qu'une fausse alerte (E3, ACPR) |
| Taux de réouverture | 12 % | > 12 % | > 14 % | L'IA ne doit pas dégrader la justesse |
| Réclamations dont la cause est une erreur liée à l'IA | 0 | ≥ 1 par mois | ≥ 3 par mois | Ligne rouge des entretiens |
| Satisfaction moyenne (enquête) | 3,67 / 5 | < 3,6 | < 3,5 | Perception adhérent |
| Écart de délai courrier / numérique | 73 % contre 24 % hors 48 h | L'écart augmente | L'écart augmente 2 mois de suite | Équité : le courrier sert souvent les adhérents âgés ou moins équipés |
| Incident de conformité (données de santé) | 0 | — | ≥ 1 | RGPD art. 9, HDS (E4, E5) |
| Coût du modèle par demande | — | > 0,04 € | > 0,08 € | Plafond fixé avec la DSI (E4) |
| Part des tris corrigés par un humain | — | > 15 % | > 25 % | Indique une précision insuffisante |

## 4. Métriques du modèle (évaluées hors ligne, voir projet 6)

| Tâche | Métrique principale | Seuil pour passer en pilote |
|---|---|---|
| Détection des réclamations | Rappel, puis précision | Rappel ≥ 97 % sur 500 demandes annotées |
| Motif (8 classes) | F1 macro | ≥ 0,85 |
| Pièces attendues | Précision par type de pièce | ≥ 0,90 |
| Brouillon (phase ultérieure) | Taux d'acceptation sans modification | Mesuré, pas de seuil au pilote |

## 5. Méthode de mesure

Le délai est une propriété de la **file entière** : si la moitié des demandes passe par le tri
automatique, l'autre moitié en profite aussi (la file se vide plus vite). Un A/B test classique
sur les demandes sous-estimerait donc l'effet. On combine :

| Ce qu'on mesure | Méthode | Pourquoi |
|---|---|---|
| Délais, charge, North Star | Avant / après, avec 2 semaines d'instrumentation sans IA, puis activation par étapes (tri, puis préparation) | Effet sur la file entière ; les étapes séparent l'effet de chaque levier |
| Qualité du tri, rappel réclamations | Double codage : sur un échantillon aléatoire de 50 demandes par semaine, un humain qualifie sans voir la proposition de l'IA | Mesure non biaisée de la précision |
| Temps de traitement | Tirage aléatoire par demande : dossier préparé ou non | Effet individuel mesurable sans contamination |
| Saisonnalité | Comparaison aux mêmes semaines de l'année précédente, ajustée du volume | Évite d'attribuer à l'IA une baisse saisonnière |

**Durée** : 8 semaines (2 d'instrumentation, 3 de tri seul, 3 de tri et préparation). Avec
≈ 1 300 demandes écrites par semaine, deux semaines par étape (≈ 2 600 demandes) détectent une
variation de 5 points de la North Star (60 % → 65 %) avec une puissance d'environ 96 % au seuil
de 5 % (test de deux proportions). Les demandes d'une même semaine ne sont pas indépendantes :
on confirme sur la troisième semaine plutôt que de conclure sur un seul test.

## 6. Ce qui fera dire « on arrête »

- Un seuil d'arrêt franchi deux semaines de suite malgré correction.
- La North Star ne progresse pas de 5 points après 6 semaines d'IA active.
- L'alternative sans IA (gain de disponibilité, voir `05-priorisation.md`) obtient le même
  résultat à moindre coût.
