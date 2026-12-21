# Brief client · Projet 2 (Rapid Prototyping)

> Rédigé à l'issue de la discovery (projet 1). Client, données et personnes **fictifs**.

## Contexte

La Mutuelle Alizé lance un pilote de tri automatique des demandes écrites (voir
`06-recommandation.md`). Le premier verrou est la **réception** : 15 % des demandes arrivent
par courrier, numérisées en PDF sans métadonnées, et la moitié d'entre elles dépasse le délai
cible de 2 jours ouvrés. Les demandes numériques portent souvent des pièces jointes
(devis, factures, comptes rendus) que personne ne lit avant le traitement.

## Ce que le client attend du prototype

Une application qui, pour chaque demande reçue (texte du mail ou PDF numérisé, avec ses
pièces jointes) :

1. **extrait le texte** des documents, y compris des scans ;
2. **identifie le type de chaque pièce** (devis optique, devis dentaire, facture, attestation,
   RIB, compte rendu médical, autre) ;
3. **qualifie la demande** : motif parmi les 8 du projet 1, urgence, **réclamation oui / non** ;
4. **liste les pièces attendues et manquantes** pour ce motif ;
5. **extrait les champs utiles** d'un devis (montant total, part Sécurité sociale, reste à
   charge, professionnel, date) ;
6. affiche le tout dans une interface de validation où le gestionnaire **corrige en un clic**.

## Critères d'acceptation

| Critère | Seuil |
|---|---|
| Rappel de la détection des réclamations (jeu de test annoté) | ≥ 97 % |
| F1 macro sur le motif | ≥ 0,85 |
| Exactitude des champs de devis (montant total, reste à charge) | ≥ 95 % |
| Pièces manquantes correctement signalées | ≥ 90 % |
| Temps de traitement d'une demande | < 10 s |
| Aucune donnée envoyée hors du périmètre déclaré | Vérifié par revue de code |
| Chaque sortie de l'IA indique sa source (page, extrait) | 100 % |

## Contraintes

- **Données synthétiques uniquement** : courriers, devis et factures générés, jamais de
  données réelles d'assurés.
- Données de santé : minimisation (ne garder que les champs utiles), journalisation des accès.
- Aucune réponse envoyée à l'adhérent : le prototype qualifie et prépare, l'humain décide.
- Livrable en une semaine : application de démonstration, jeu de test annoté, rapport
  d'évaluation, CI.

## Hors périmètre

Rédaction de réponses, chatbot, intégration réelle au SI (simulée par des fichiers), passage
en production.

## Questions à trancher au démarrage

1. OCR local ou service managé ? (Coût, hébergement HDS, qualité sur les scans.)
2. Un modèle de langage par tâche, ou un seul appel structuré qui renvoie tous les champs ?
3. Quel volume de documents synthétiques pour un jeu de test crédible ? (Proposition : 300
   demandes, 600 pièces, annotées.)
