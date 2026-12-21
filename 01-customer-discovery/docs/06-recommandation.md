# 06 · Recommandation

> Note de décision pour la direction de la relation adhérents de la Mutuelle Alizé (**fictive**).
> Chiffres reproductibles : `python -m discovery all`.

## La décision demandée

**Go conditionnel pour un pilote de 8 semaines** : tri et qualification automatiques des
demandes écrites, puis préparation des dossiers, **sans aucun envoi automatique à l'adhérent**.
En parallèle, et sans attendre l'IA, un chantier d'organisation pour rendre du temps aux
gestionnaires.

**No-go sur le chatbot adhérent** à ce stade.

## Pourquoi

| Constat | Preuve |
|---|---|
| Le problème n'est pas la rédaction mais le tri et la recherche d'information | Recherche : 6 min sur 9 (E1) ; douleur n° 1 des entretiens ; la rédaction répétitive est la moins citée |
| La file tourne à 98 % de sa capacité : un petit gain de temps fait tomber les retards | Simulation : 1,5 min gagnée par demande → 0 % hors 2 jours ouvrés, contre 23 % |
| Les retards touchent d'abord les adhérents qui écrivent par courrier | 49 % des courriers hors 2 jours ouvrés, contre 10 % en numérique |
| Les réclamations arrivent trop tard chez la personne qui les traite | E3 : jusqu'à 9 jours ; recommandation ACPR : réponse sous deux mois |
| Les équipes acceptent une IA qui prépare, pas une IA qui répond seule | 4 entretiens sur 6 |
| Le chatbot cumule faible valeur, risque maximal et refonte du front | Priorité 0,58, quinze fois moins que le tri (8,45) |

## Ce que l'on gagne

| | Valeur |
|---|---|
| Temps rendu aux gestionnaires | ≈ 4 200 h par an, soit **≈ 2,6 ETP** réaffectés aux dossiers complexes |
| Gain brut | ≈ 160 k€ par an (38 €/h chargés) |
| Coût | ≈ 120 k€ de construction, ≈ 33 k€ par an de fonctionnement |
| Retour sur investissement | **≈ 11 mois** |
| North Star (réponses sous 2 jours ouvrés, sans relance) | 73 % aujourd'hui → **85 %** à 3 mois → 92 % à 12 mois |

Les heures gagnées ne deviennent des économies que si le temps est réaffecté : nous
recommandons de l'engager **explicitement** sur les réclamations, les prises en charge
hospitalières et le rappel des adhérents, et de l'annoncer aux équipes **sans réduction
d'effectif**.

## Conditions du go

1. **Analyse d'impact (AIPD) validée par la DPO avant toute donnée réelle** ; hébergement
   certifié HDS en France ou dans l'UE ; aucune réutilisation des données pour l'entraînement.
2. **Validation humaine de toute réponse** pendant le pilote ; mention d'assistance IA et
   contact humain possible (AI Act, art. 50).
3. **Rappel de détection des réclamations ≥ 97 %** mesuré hors ligne sur 500 demandes
   annotées avant mise en service.
4. **Accès au SI en lecture seule** par l'API existante, compte de service, journaux, plafond
   de coût mensuel validé par la DSI.
5. **Deux semaines d'instrumentation de la file sans IA** pour mesurer la vraie baseline.

## Plan du pilote (8 semaines)

```mermaid
gantt
    dateFormat  YYYY-MM-DD
    axisFormat  S%W
    title Pilote tri et préparation
    section Préalables
    AIPD, hébergement HDS, annotation de 500 demandes :p0, 2027-01-04, 4w
    section Pilote
    Instrumentation sans IA            :p1, after p0, 2w
    Tri et qualification              :p2, after p1, 3w
    Tri et préparation des dossiers   :p3, after p2, 3w
    Décision de généralisation        :milestone, after p3, 0d
    section En parallèle
    Organisation : téléphone, réunions :o1, after p0, 8w
```

| Étape | Ce qui change | Ce qu'on mesure | Critère pour passer à la suite |
|---|---|---|---|
| Instrumentation (2 sem.) | Horodatage de chaque étape | Baseline réelle : délais, charge, North Star | Données complètes sur 95 % des demandes |
| Tri (3 sem.) | Qualification, détection des réclamations, pièces attendues | Délai de qualification, rappel réclamations, tris corrigés | Rappel ≥ 97 % ; tris corrigés < 15 % ; aucun garde-fou franchi |
| Tri + préparation (3 sem.) | Dossier préparé pour chaque demande | Temps de traitement (tirage aléatoire), North Star | North Star + 5 points ; temps de traitement − 10 % |

## Risques et parades

| Risque | Probabilité | Impact | Parade |
|---|---|---|---|
| Réclamation non détectée | Moyenne | Fort | Seuil réglé pour le rappel ; double codage hebdomadaire ; arrêt sous 95 % |
| Relecture machinale des dossiers préparés | Moyenne | Moyen | Afficher les sources ; échantillon de contrôle ; pas de brouillon de réponse au pilote |
| Rejet par les gestionnaires | Moyenne | Fort | Engagement sans réduction d'effectif ; Karim et Sandrine dans l'équipe projet ; correction du tri en un clic |
| Veto tardif de la DPO | Faible si associée tôt | Fort | AIPD en préalable, pas en parallèle |
| Gain absorbé par une hausse saisonnière | Moyenne | Moyen | Comparaison aux mêmes semaines de l'année précédente |
| Dérive des coûts du modèle | Faible | Moyen | Plafond mensuel, coût par demande suivi comme garde-fou |

## Critères d'arrêt

On arrête, ou on revient à l'étape précédente, si :

- un seuil d'arrêt de garde-fou (`04-metriques.md`) est franchi deux semaines de suite ;
- la North Star ne gagne pas 5 points après 6 semaines d'IA active ;
- le chantier d'organisation seul obtient le même résultat : on garde alors l'organisation et on
  réserve l'IA à la préparation des dossiers complexes.

## Et ensuite

Si le pilote est concluant : lecture automatique des courriers (pour réduire l'écart d'équité
courrier / numérique), puis brouillons de réponse validés. Le chatbot ne sera réexaminé
qu'avec 6 mois de mesures sur la précision du tri.

Le premier prototype à construire est décrit dans le [brief du projet 2](brief-projet-2.md).

---

*Cas fictif réalisé à des fins de formation. Les mentions réglementaires sont un cadrage, pas
un avis juridique.*
