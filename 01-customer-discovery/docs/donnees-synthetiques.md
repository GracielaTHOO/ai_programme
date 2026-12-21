# Comment les données fictives sont fabriquées

> Ce projet n'utilise **aucune donnée réelle**. Cette page explique d'où viennent les chiffres,
> ce qu'ils valent et ce qu'ils ne valent pas.

## Pourquoi des données synthétiques

Un Forward Deployed Engineer arrive souvent chez un client **avant** d'avoir accès à ses
données (contrat, AIPD, habilitations). Il doit pourtant préparer la méthode : quels
indicateurs calculer, quels tableaux montrer, quels tests écrire. Un jeu synthétique permet de
tout construire et tester ; le jour où les vraies données arrivent, on remplace le fichier
d'entrée et les mêmes commandes produisent les vrais chiffres.

## Deux types de données fictives

| Type | Fichier | Fabriqué par | Rôle |
|---|---|---|---|
| Demandes adhérents (chiffres) | `data/demandes.csv` | `src/discovery/synth.py`, tirage aléatoire | Calculer la baseline et le dimensionnement |
| Entretiens (texte) | `docs/entretiens/E*.md` | Écrits à la main, cohérents avec les personas | Montrer la méthode de recueil et de codage |

## Les demandes : quatre étapes

### 1. Écrire les hypothèses

Chaque hypothèse est une constante lisible dans `synth.py`, pas un nombre caché dans un calcul.

| Hypothèse | Valeur | Justification |
|---|---|---|
| Taille de la mutuelle | ≈ 60 000 adhérents | Ordre de grandeur d'une mutuelle régionale. La DREES dénombre 249 mutuelles actives en santé en 2024 ([rapport 2025](https://drees.solidarites-sante.gouv.fr/publications-communique-de-presse-documents-de-reference/rapports/251218-rapport-organismes-complementaires)), de tailles très variées. |
| Volume | 20 000 demandes par trimestre | Hypothèse : ≈ 1,3 demande écrite ou appel par adhérent et par an. |
| Mix des motifs | remboursement 28 %, attestation 14 %, devis 12 %… | Hypothèse, à remplacer par un comptage réel. |
| Mix des canaux | mail 45 %, espace adhérent 25 %, courrier 15 %, téléphone 15 % | Hypothèse. |
| Durée de traitement | 3 min (attestation) à 20 min (réclamation) | Hypothèse, à chronométrer en observation. |
| Délai médian de réponse | 26 à 30 h (numérique), 72 h (courrier) | Hypothèse : le courrier ajoute numérisation et indexation. |
| Réponse à l'enquête de satisfaction | 30 % | Hypothèse. |
| Durée annuelle de travail | 1 607 h par ETP | Durée légale du travail en France (35 h). |
| Coût horaire chargé | 38 € | Hypothèse pour un gestionnaire, charges comprises. |

Pour situer l'enjeu, la DREES indique qu'en 2024 les mutuelles ont consacré **9,1 %** de leurs
cotisations santé aux frais d'administration et **3,8 %** aux frais de gestion des sinistres,
et que les charges de gestion représentent **19 %** des cotisations des mutuelles
([rapport 2025](https://drees.solidarites-sante.gouv.fr/publications-communique-de-presse-documents-de-reference/rapports/251218-rapport-organismes-complementaires),
fiches 4.4 et principaux enseignements). Le service adhérents fait partie de ces frais : c'est
pourquoi la productivité de la gestion est un sujet de direction.

### 2. Tirer au hasard selon ces hypothèses

Pour chacune des 20 000 demandes, NumPy tire :

- **une date** : jours ouvrés plus chargés, lundi à 1,4 fois la normale, heures centrées sur 13 h ;
- **un canal et un motif**, selon les pourcentages ci-dessus ;
- **une durée de traitement**, selon une loi gamma : toujours positive, la plupart des demandes
  proches de la moyenne, quelques-unes beaucoup plus longues ;
- **un délai de réponse**, selon une loi log-normale : la plupart rapides, une longue traîne de
  demandes oubliées (c'est ce qui crée les 17 % de réponses au-delà de 2 jours ouvrés).

La **graine** (42 par défaut) fixe le hasard : mêmes paramètres et mêmes versions de NumPy et
pandas, mêmes 20 000 lignes à chaque exécution. NumPy ne garantit pas les mêmes tirages d'une
version à l'autre : la CI régénère donc `results/` avec les versions figées dans
`constraints-py313.txt` et vérifie qu'ils n'ont pas changé.

### 3. Ajouter des liens de cause à effet

Des données tirées indépendamment seraient irréalistes. On ajoute donc :

| Lien | Effet dans le code |
|---|---|
| Le courrier coûte plus cher | durée × 1,5 (ouverture, numérisation) |
| Les pièces jointes prennent du temps | + 1,5 min par pièce |
| Une réponse lente provoque des relances | probabilité de réouverture × (1 + délai / 96 h) |
| Les réclamations s'escaladent | 30 % contre 4 % pour les autres motifs |
| Délai, relance et escalade font baisser la satisfaction | note = 4,3 − 0,012 × délai − 1 × relance − 0,5 × escalade + bruit |

Les tests (`tests/test_synth.py`) vérifient que ces liens tiennent : courrier plus lent que le
mail, réclamations plus escaladées, proportions proches des hypothèses.

### 4. Calculer les indicateurs

`baseline` calcule délais, réouvertures, satisfaction et ETP ; `sizing` applique des taux
d'automatisation supposés par motif (`src/discovery/sizing.py`) pour estimer le gain.

## Les entretiens

Les six transcriptions sont **écrites**, pas générées par un programme. Chacune suit le guide
d'entretien et reste cohérente avec les personas et les chiffres (Karim traite 35 demandes par
jour, soit 303 demandes par jour ouvré pour 9 ETP). Les citations sont annotées
(`{douleur=…; gravite=…}`) et `python -m discovery interviews` les agrège.

## Ce que ces chiffres valent

- Ils montrent une **méthode reproductible et testée**, pas la réalité d'une mutuelle.
- Les conclusions (« le tri pèse plus que la rédaction ») découlent en partie des hypothèses
  choisies : avec de vraies données, elles peuvent changer, et c'est le but de la mesure.
- Pour passer au réel : remplacer `data/demandes.csv` par un export anonymisé du client au même
  format (colonnes listées dans `synth.COLONNES`), puis relancer `baseline` et `sizing`.
