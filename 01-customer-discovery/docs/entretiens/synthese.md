# Synthèse des entretiens

> 6 entretiens **fictifs** (E1 à E6), un par rôle. Matrice produite par
> `python -m discovery interviews` → `results/douleurs.csv`.

## Ce qu'on a appris en une phrase

Le service adhérents ne manque pas de rédacteurs : il manque de **tri**, d'**information
rassemblée** et de **visibilité sur la file**. La réponse automatique à l'adhérent est la
partie la moins demandée et la plus risquée.

## Matrice douleurs × rôles

Gravité maximale citée (1 gêne, 2 perte de temps régulière, 3 bloquant ou nuisible à
l'adhérent). Score = nombre d'entretiens × gravité moyenne.

| Douleur | Nature | Gest. | Sup. | Récl. | DSI | DPO | Adh. | Entretiens | Score |
|---|---|---|---|---|---|---|---|---|---|
| Crainte qu'une IA réponde faux | contrainte | 2 | 1 | 3 | · | 2 | · | 4 | 8,0 |
| Chercher l'info dans plusieurs outils | douleur | 3 | · | 2 | 2 | · | · | 3 | 7,0 |
| Réclamations noyées dans le flux | douleur | · | 3 | 3 | · | · | · | 2 | 6,0 |
| Données de santé : RGPD, HDS | contrainte | · | · | · | 3 | 3 | · | 2 | 5,3 |
| Pièce manquante découverte tard | douleur | 3 | · | · | · | · | 2 | 2 | 5,0 |
| Relances d'adhérents | douleur | 2 | · | 3 | · | · | · | 2 | 5,0 |
| Courrier lent à numériser | douleur | · | 2 | · | 2 | · | · | 2 | 4,0 |
| Attendre plusieurs jours | douleur | · | · | · | · | · | 3 | 1 | 3,0 |
| Pas de vue sur la file | douleur | · | 3 | · | · | · | · | 1 | 3,0 |
| Outil non intégré au SI | contrainte | · | · | · | 3 | · | · | 1 | 3,0 |
| Tri manuel des demandes | douleur | · | 3 | · | · | · | · | 1 | 2,5 |
| Réponse jargonneuse | douleur | · | · | · | · | · | 2 | 1 | 2,0 |
| Réponses répétitives | douleur | 2 | · | · | · | · | · | 1 | 2,0 |

## Lecture

1. **La première ligne n'est pas un problème à résoudre, c'est une condition.** La crainte
   d'une IA qui répond faux traverse quatre rôles. Elle ne désigne pas un cas d'usage : elle
   impose qu'un humain valide toute réponse envoyée à un adhérent, au moins au début.
2. **La recherche d'information est la douleur n° 1.** Karim passe 6 minutes sur 9 à chercher.
   Un assistant qui rassemble contrat, remboursements et historique attaque l'effort sans
   jamais parler à l'adhérent.
3. **Le tri est le goulot invisible.** Réclamations mal routées, pièces manquantes vues tard,
   file sans visibilité : trois douleurs qui se résolvent au moment de la réception, par une
   **qualification automatique** (motif, urgence, réclamation, pièces attendues).
4. **La rédaction répétitive pèse peu** (score 2). L'intuition du sponsor (« un chatbot »)
   vise la douleur la moins citée.
5. **Ce que veut l'adhérente** : délai, justesse, clarté. Elle accepte un outil automatique
   s'il est juste et s'il reste un humain joignable.

## Contradictions et angles morts

| Observation | Conséquence |
|---|---|
| Le sponsor pense « chatbot », les équipes demandent tri et préparation | Recadrer au J4 avec les chiffres ; ne pas construire le chatbot en premier |
| La superviseure veut piloter les délais, mais aucun délai n'est mesuré | La baseline (`results/baseline.json`) devient un livrable en soi |
| La DPO voit un risque, mais le tri peut **réduire** l'exposition des pièces sensibles | Argument à porter dans l'analyse d'impact |
| Un seul adhérent interrogé | Biais fort : à compléter par l'enquête de satisfaction existante |

## Hypothèses de `01-probleme.md` après entretiens

| # | Hypothèse | Statut | Preuve |
|---|---|---|---|
| H1 | Le délai vient surtout du tri et de la recherche | **Soutenue** | E1 (6 min sur 9), E2, E4 |
| H2 | 40 à 50 % des questions de remboursement ont une réponse dans le SI | Non testée | Nécessite un échantillon codé à la main |
| H3 | Les réouvertures viennent de réponses incomplètes | **Soutenue** | E1, E6 (pièce manquante), E3 |
| H4 | Les adhérents préfèrent rapide et juste à « humain » | Soutenue, faiblement | E6 seule |
| H5 | La DPO accepte un modèle hébergé HDS | **Soutenue sous conditions** | E5 : AIPD, minimisation, transparence |
| H6 | Le chatbot n'est pas la bonne première brique | **Soutenue** | Score 2 sur la rédaction, ligne rouge réclamations (E3) |

## Jobs To Be Done

| Persona | Quand… | je veux… | pour… |
|---|---|---|---|
| Karim, gestionnaire | j'ouvre une demande | avoir le contrat, les remboursements et l'historique déjà rassemblés | répondre juste du premier coup |
| Sandrine, superviseure | j'arrive le lundi matin | voir la file triée par motif et par risque de dépasser 48 h | affecter le travail là où il compte |
| Inès, réclamations | une réclamation arrive | qu'elle me parvienne le jour même, avec son historique | respecter le délai réglementaire |
| Mme Diallo, adhérente | j'envoie un devis | savoir vite ce qui reste à ma charge, en clair | décider avec mon opticien |

## Carte d'empathie : Karim

| Dit | Pense |
|---|---|
| « Quatre fenêtres pour une question. » | Mon expertise sert à chercher, pas à conseiller. |
| « Qu'il n'envoie rien tout seul. » | Si ça se passe mal, c'est moi qui paierai. |

| Fait | Ressent |
|---|---|
| Garde 80 modèles de réponse dans un Word perso | Lassitude, sentiment de travail à la chaîne |
| Relit tout le fil à chaque relance | Pression du stock du soir |
