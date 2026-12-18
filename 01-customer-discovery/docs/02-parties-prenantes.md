# 02 · Parties prenantes

> Personnes **fictives**. Les prénoms servent à rendre les entretiens lisibles.

## Cartographie

| Rôle | Persona | Ce qu'il ou elle attend | Ce qui l'inquiète | Influence | Intérêt |
|---|---|---|---|---|---|
| Directrice relation adhérents (sponsor) | Hélène | Baisser les délais et les réclamations sans recruter | Un projet IA qui s'éternise ou fait la une | Forte | Fort |
| Gestionnaire service adhérents (utilisateur principal) | Karim | Moins de copier-coller, moins de relances | Être remplacé, devoir corriger une IA qui se trompe | Faible | Fort |
| Superviseure d'équipe | Sandrine | Voir la file en temps réel, répartir le travail | Perdre la main sur les priorités | Moyenne | Fort |
| Chargée des réclamations | Inès | Que les réclamations arrivent vite et bien qualifiées | Qu'une IA réponde à une réclamation | Moyenne | Moyen |
| DSI / architecte | Thomas | Une solution intégrée au SI existant, maintenable | Shadow IT, coûts d'API non maîtrisés, sécurité | Forte | Moyen |
| DPO | Claire | Conformité RGPD (données de santé, art. 9), AI Act | Données de santé envoyées hors UE, absence d'analyse d'impact | Forte (veto) | Moyen |
| Direction financière | Marc | Un retour sur investissement chiffré | Un budget qui dérive | Forte | Faible |
| Adhérent (bénéficiaire final) | Mme Diallo, 58 ans | Une réponse juste, rapide, compréhensible | Parler à un robot qui ne comprend pas | Faible | Fort |

## Matrice influence / intérêt

```mermaid
quadrantChart
    title Parties prenantes
    x-axis Faible intérêt --> Fort intérêt
    y-axis Faible influence --> Forte influence
    quadrant-1 Gérer de près
    quadrant-2 Satisfaire
    quadrant-3 Surveiller
    quadrant-4 Tenir informé
    Hélène (sponsor): [0.9, 0.85]
    Claire (DPO): [0.5, 0.9]
    Thomas (DSI): [0.55, 0.75]
    Marc (finance): [0.25, 0.7]
    Sandrine (superviseure): [0.8, 0.5]
    Inès (réclamations): [0.6, 0.45]
    Karim (gestionnaire): [0.9, 0.2]
    Adhérente: [0.85, 0.1]
```

## Stratégie d'engagement

| Quadrant | Qui | Action pendant la discovery |
|---|---|---|
| Gérer de près | Hélène, Claire, Thomas | Point hebdomadaire ; la DPO valide les hypothèses de données **avant** tout prototype |
| Satisfaire | Marc | Dimensionnement en 3 scénarios (prudent, central, ambitieux), pas de promesse unique |
| Tenir informé | Karim, Sandrine, Inès, adhérents | Entretiens J2, restitution des workflows J3, co-construction de la cible |

## Personas principaux

### Karim, gestionnaire service adhérents (utilisateur)

- 6 ans d'ancienneté, traite ≈ 35 demandes par jour.
- Outils : messagerie partagée, logiciel de gestion des contrats, base de remboursements,
  GED pour les courriers numérisés. Pas de vue unifiée de l'adhérent.
- **Job to be done** : « Quand je prends une demande, je veux comprendre tout de suite ce que
  veut l'adhérent et avoir les infos sous la main, pour répondre juste du premier coup. »
- Douleurs : alterner entre 4 fenêtres, retaper les mêmes réponses, relances d'adhérents
  qui n'ont pas compris la première réponse.

### Mme Diallo, adhérente (bénéficiaire)

- 58 ans, à l'aise avec le mail, pas avec l'espace adhérent.
- **Job to be done** : « Quand je ne comprends pas un remboursement, je veux savoir
  rapidement combien je vais toucher et quand, pour organiser mes dépenses de santé. »
- Douleurs : délai de plusieurs jours, réponses génériques, devoir renvoyer un document.

## Risques liés aux parties prenantes

| Risque | Parade |
|---|---|
| Rejet par les gestionnaires (« l'IA va nous remplacer ») | Positionner l'IA en assistant ; mesurer le temps libéré pour les dossiers complexes ; impliquer Karim dans les tests |
| Veto tardif de la DPO | L'associer dès J2 ; hébergement HDS en UE ; analyse d'impact (AIPD) dans le plan de pilote |
| Sponsor qui attend un chatbot | Montrer avec la baseline que le goulot est en back-office, pas en front |
| DSI non impliquée | Contraintes d'intégration recueillies en entretien J2 et intégrées au workflow cible J3 |
