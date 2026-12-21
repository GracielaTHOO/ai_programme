# 01 · Énoncé du problème

> Entreprise, personnes et chiffres **fictifs**. Les chiffres viennent du jeu synthétique
> (`python -m discovery all`, graine 42) et sont reproductibles.

## Demande initiale (telle que formulée par le client)

> « On veut mettre de l'IA au service adhérents. Les équipes sont débordées, les délais
> explosent et les adhérents se plaignent. Un chatbot, peut-être ? »
> — Directrice de la relation adhérents, Mutuelle Alizé

Cette demande mélange un **symptôme** (délais, plaintes), une **cause supposée** (charge) et une
**solution** (chatbot). Le travail de discovery consiste à les séparer avant de construire quoi
que ce soit.

## Contexte

| Élément | Valeur (synthétique) |
|---|---|
| Adhérents | ≈ 60 000 |
| Demandes reçues (T3 2026, 92 jours) | 20 000, soit ≈ 80 000 par an |
| Demandes par jour ouvré | 303 |
| Canaux | mail 45 %, espace adhérent 25 %, courrier 15 %, téléphone 15 % |
| Effort de traitement | 3 649 h sur le trimestre, **9,0 ETP** annualisés |
| Délai médian de première réponse (écrit) | 33 h |
| Délai au 90ᵉ centile | 95 h |
| Demandes écrites répondues au-delà de 2 jours ouvrés | **17 %** (courrier : **49 %**) |
| Taux de réouverture (relance de l'adhérent) | 12 % |
| Satisfaction moyenne (enquête, 30 % de répondants) | 3,67 / 5 |

## Où part l'effort

| Motif | Part du volume | Part de l'effort | Durée moyenne |
|---|---|---|---|
| Réclamation | 10 % | **21 %** | 22,6 min |
| Question sur un remboursement | 28 % | **18 %** | 7,2 min |
| Devis optique ou dentaire | 12 % | 17 % | 14,7 min |
| Prise en charge hospitalière | 8 % | 13 % | 17,9 min |
| Changement de situation | 12 % | 11 % | 10,1 min |
| Autre | 11 % | 11 % | 10,3 min |
| Résiliation | 5 % | 5 % | 12,0 min |
| Attestation | 14 % | 4 % | 3,4 min |

Lecture : les attestations sont nombreuses mais peu coûteuses. Les réclamations coûtent cher
mais doivent rester humaines. Les **questions de remboursement** et les **devis** combinent
volume, effort et caractère répétitif : ce sont les candidats naturels.

## Énoncé du problème

**Qui** : les 9 gestionnaires du service adhérents et les adhérents qui leur écrivent.

**Quoi** : près d'une demande écrite sur cinq, et la moitié des courriers, reçoit sa première
réponse au-delà de 2 jours ouvrés.
Les gestionnaires passent l'essentiel de leur temps à lire, qualifier, chercher l'information
dans 3 outils et rédiger des réponses à des questions répétitives, au détriment des dossiers
complexes (réclamations, hospitalisation).

**Pourquoi maintenant** : le volume augmente (réforme 100 % Santé, hausse des devis), le
recrutement est gelé, et les réclamations liées aux délais alimentent la résiliation.

**Comment on saura que c'est résolu** : la part des demandes écrites hors 2 jours ouvrés passe de 17 %
à moins de 5 %, sans hausse du taux de réouverture ni des réclamations (détail dans
`04-metriques.md`).

## Hypothèses à valider (J2 entretiens, J3 workflows)

| # | Hypothèse | Comment la tester | Statut |
|---|---|---|---|
| H1 | Le délai vient surtout du temps de tri et de recherche, pas du traitement métier | Entretiens gestionnaires + chronométrage par étape | À tester |
| H2 | 40 à 50 % des questions de remboursement ont une réponse dans les données du SI | Échantillon de 100 demandes codées à la main | À tester |
| H3 | Les réouvertures viennent de réponses incomplètes (pièce manquante non signalée) | Analyse des relances | À tester |
| H4 | Les adhérents préfèrent une réponse rapide et correcte à une réponse « humaine » | Entretien adhérent + enquête | À tester |
| H5 | La DPO acceptera un traitement de données de santé par un modèle hébergé HDS | Entretien DPO | À tester |
| H6 | Un chatbot grand public n'est **pas** la bonne première brique | Comparaison des cas d'usage J4 | À tester |

## Périmètre

**Dans le périmètre** : demandes écrites entrantes (mail, espace adhérent, courrier numérisé),
de la réception à la première réponse.

**Hors périmètre** : téléphonie, gestion des sinistres et remboursements eux-mêmes, fraude,
tarification, refonte du SI.

## Ce que ce projet n'est pas

Un cahier des charges de chatbot. Le livrable de fin de semaine est une **recommandation
argumentée** : quel cas d'usage tester en premier, avec quelle mesure de succès, et à quelles
conditions arrêter.
