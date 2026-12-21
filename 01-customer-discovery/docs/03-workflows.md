# 03 · Workflows actuel et cible

> Processus **fictif** de la Mutuelle Alizé, reconstitué à partir des entretiens E1 à E6.
> Chiffres : `python -m discovery all` (graine 42) → `results/`.

## 1. Workflow actuel (as-is)

```mermaid
flowchart LR
    A[Adhérent] -->|mail 45 %<br/>espace adhérent 25 %| B[Boîte partagée]
    A -->|courrier 15 %| C[Prestataire<br/>de numérisation]
    C -->|PDF sans métadonnées<br/>+2 jours| B
    B --> D{Superviseure trie<br/>les 50 premières}
    D -->|le reste :<br/>ordre d'arrivée| E[Gestionnaire<br/>lit et qualifie]
    E --> F[Recherche : contrat,<br/>remboursements, GED, fil]
    F --> G{Pièce<br/>manquante ?}
    G -->|oui, vue tard| H[Demande de pièce<br/>à l'adhérent]
    H -.->|relance| B
    G -->|non| I[Rédaction<br/>modèle Word perso]
    I --> J[Réponse envoyée]
    J -.->|incomprise ou incomplète<br/>12 % de réouverture| B
    E -->|réclamation<br/>reconnue tard| K[Chargée des<br/>réclamations]
```

### Étapes et frictions

| # | Étape | Qui | Friction observée | Mesure (baseline ou entretien) |
|---|---|---|---|---|
| 1 | Réception | Système | Le courrier passe par la numérisation | Délai médian courrier **73 h** contre 30 h par mail ; **49 %** des courriers au-delà de 2 jours ouvrés, contre 10 % en numérique |
| 2 | Tri | Superviseure | Tri manuel partiel, le reste en ordre d'arrivée | E2 : 50 demandes triées sur 420 le lundi |
| 3 | Lecture et qualification | Gestionnaire | Chaque demande lue pour savoir de quoi elle parle | E2 ; hypothèse de 1,5 min par demande |
| 4 | Recherche d'information | Gestionnaire | 4 outils non reliés | E1 : **6 min sur 9** passées à chercher |
| 5 | Contrôle des pièces | Gestionnaire | Pièce manquante découverte en cours de traitement | 49 % des demandes écrites ont une pièce jointe ; E1, E6 |
| 6 | Rédaction | Gestionnaire | Modèles dispersés dans des fichiers personnels | E1 : 80 modèles dans un Word |
| 7 | Réponse | Gestionnaire | Jargon (« BRSS », « classe A ») | E6 : réponse incomprise, appel derrière |
| 8 | Relance | Adhérent | Les réponses lentes génèrent des relances | Réouverture **17,8 %** au-delà de 2 jours ouvrés contre **11,6 %** en dessous |
| 9 | Réclamation | Chargée réclamations | Réclamation noyée dans le flux standard | E3 : arrivée après 9 jours ; réclamations = **21 %** de l'effort |

**Ce que montre la carte** : les frictions 2 à 5 ont lieu **avant** la rédaction. Elles
expliquent l'essentiel du temps et des délais, et elles ne demandent pas de parler à
l'adhérent : c'est là qu'une IA prend le moins de risques pour le plus de gain.

## 2. Workflow cible (to-be)

```mermaid
flowchart LR
    A[Adhérent] --> B[Réception unifiée<br/>mail, espace, courrier OCR]
    B --> Q[IA : qualification<br/>motif, urgence, réclamation,<br/>pièces attendues]
    Q -->|réclamation détectée| K[Chargée des réclamations<br/>le jour même]
    Q -->|pièce manquante| P[Accusé de réception<br/>listant la pièce à fournir]
    Q --> F[File priorisée<br/>vue superviseure : risque de<br/>dépasser 2 jours ouvrés]
    F --> E[Gestionnaire]
    R[IA : dossier préparé<br/>contrat, remboursements,<br/>historique, brouillon] --> E
    E -->|valide, corrige<br/>ou réécrit| J[Réponse envoyée<br/>mention d'assistance IA]
    E -.->|correction du tri| Q
```

### Qui fait quoi

| Étape | IA | Humain | Garde-fou |
|---|---|---|---|
| Réception | OCR du courrier (projet 2), rattachement à l'adhérent | — | Taux de rattachement mesuré ; doute → file « à identifier » |
| Qualification | Motif, urgence, détection de réclamation, pièces attendues | Corrige le tri en un clic | Les corrections alimentent l'évaluation (projet 6) |
| Réclamations | Détecte, route, **ne répond jamais** | Chargée des réclamations répond et signe | Ligne rouge E3 ; seuil de détection réglé pour le **rappel** |
| Pièces manquantes | Liste la pièce à fournir dans l'accusé de réception | Valide le modèle d'accusé une fois | Message type relu par la conformité |
| Préparation | Rassemble contrat, remboursements, historique via l'API en lecture | — | Accès en lecture seule, compte de service, journaux (E4) |
| Brouillon | Propose une réponse en langage clair | **Valide, modifie ou rejette** avant envoi | Aucun envoi automatique au pilote (E1, E5) |
| Pilotage | File priorisée et indicateurs | Superviseure affecte le travail | Tableau de bord des délais réels |

**Human-in-the-loop** : au pilote, **aucune réponse ne part sans validation humaine**. L'IA
trie, prépare et propose ; l'humain décide. L'envoi automatique de certains motifs simples
(attestations) ne sera envisagé qu'après mesure de la précision sur plusieurs semaines.

## 3. Ce que la simulation dit des délais

`python -m discovery simulate` rejoue les 17 012 demandes écrites du trimestre dans une file
d'attente : 8 gestionnaires, disponibles 79 % de leur temps pour la file (le reste : téléphone,
réunions, absences), délai cible de **2 jours ouvrés** (16 h ouvrées). Le modèle est décrit
dans `src/discovery/simulation.py`. La disponibilité de 79 % est **calée** pour que le scénario
actuel approche la baseline mesurée (23 % simulés contre 17 % observés hors 2 jours ouvrés) :
la marge est si étroite qu'un point de plus vide la file (voir la sensibilité).

| Scénario | Délai médian | 90ᵉ centile | Hors 2 jours ouvrés | Réclamations (médiane) | Charge de la capacité |
|---|---|---|---|---|---|
| Actuel | 9,9 h | 18,1 h | **23 %** | 10,0 h | 98 % |
| Tri automatique | 2,0 h | 5,3 h | 0 % | 0,5 h | 89 % |
| Tri + préparation | 0,7 h | 3,8 h | 0 % | 0,5 h | 73 % |

### Pourquoi un petit gain change tout

Le tri automatique n'économise que 1,5 minute par demande, soit ≈ 13 % des 11 minutes moyennes. Il suffit
pourtant à faire tomber les délais, parce que la file actuelle tourne à **98 % de sa
capacité** : à ce niveau, chaque minute en plus crée un retard qui s'accumule toute la
semaine, et chaque minute en moins le résorbe. C'est un résultat classique de la théorie des
files d'attente, et il explique le ressenti des équipes : « on est toujours en retard » alors
que la charge semble à peine supérieure aux moyens.

### Sensibilité à l'hypothèse de disponibilité

Part des demandes hors 2 jours ouvrés (`results/simulation_sensibilite.csv`) :

| Disponibilité des agents | Actuel | Tri automatique | Tri + préparation |
|---|---|---|---|
| 62 % | 88 % | 75 % | 0 % |
| 66 % | 87 % | 66 % | 0 % |
| 70 % | 80 % | 7 % | 0 % |
| 74 % | 71 % | 0 % | 0 % |
| **79 % (référence)** | **23 %** | **0 %** | **0 %** |
| 82 % | 0 % | 0 % | 0 % |

Lecture :

- Le tri seul est **fragile** : si la disponibilité réelle tombe sous 70 % (épidémie de grippe,
  départ non remplacé), il ne suffit plus. Tri **et** préparation tiennent sur toute la plage.
- Inversement, 4 points de disponibilité gagnés sans IA (moins de réunions, meilleure
  répartition téléphone) auraient le même effet que le tri. **Cette alternative non IA doit
  figurer dans la recommandation.**
- Les 0 % sont un artefact du modèle (pas d'absences imprévues, pas de pics exceptionnels) :
  on retient l'**ordre des scénarios et l'effet de seuil**, pas les valeurs absolues.

## 4. Contraintes à respecter

| Contrainte | Source | Conséquence sur le workflow cible |
|---|---|---|
| Données de santé = données sensibles | RGPD art. 9 ; E5 | Base légale, minimisation, AIPD **avant** le pilote |
| Hébergement des données de santé | Code de la santé publique, certification HDS ; E4 | Modèle et stockage chez un hébergeur certifié HDS en France ou dans l'UE |
| Transparence envers l'adhérent | AI Act art. 50, applicable depuis le 2 août 2026 ([Goodwin](https://www.goodwinlaw.com/en/insights/publications/2026/08/alerts-technology-dpc-eu-ai-act-transparency-obligations-now-in-force)) ; E5 | Mention d'assistance IA dans les réponses ; contact humain toujours possible |
| Réclamations : réponse sous deux mois | Recommandation ACPR 2022-R-01, effective au 31 décembre 2022 ([Actu-Juridique](https://www.actu-juridique.fr/breves/assurances/traitement-des-reclamations-lacpr-recommande-de-nouvelles-bonnes-pratiques/)) ; E3 | Détection dès la réception ; réponse humaine uniquement |
| Pas de réutilisation des données pour l'entraînement | E5 | Clause contractuelle avec le fournisseur du modèle |
| Intégration au SI, coûts maîtrisés | E4 | API en lecture, compte de service, journalisation, plafond mensuel de coût |

> Les mentions réglementaires sont un cadrage pour un cas fictif, pas un avis juridique.

## 5. Questions ouvertes pour J4

1. Quelle précision minimale de détection des réclamations ? (Un faux négatif coûte bien plus
   cher qu'un faux positif.)
2. Comment mesurer le gain de la préparation sans chronométrer les gestionnaires en continu ?
3. Faut-il comparer le pilote à une équipe témoin, ou mesurer avant et après ?
