---
id: E4
role: dsi
persona: Thomas
date: 2026-12-16
duree_min: 40
---
# E4 · Thomas, architecte au DSI

> Entretien **fictif**, écrit pour illustrer la méthode.

## Contexte
Le SI de gestion est un progiciel du marché, hébergé chez un infogéreur certifié HDS.
Il expose une API REST en lecture pour les contrats et les remboursements.

## Le dernier cas concret
> « Un service a branché un outil en ligne pour résumer les mails, sans nous prévenir. On l'a coupé en une semaine. » {douleur=integration_si; gravite=3}

## Douleurs et contournements
> « La GED et la messagerie ne parlent pas au progiciel. Les gestionnaires font le lien à la main. » {douleur=recherche_info; gravite=2}

> « Le courrier passe par un prestataire de numérisation qui renvoie un PDF sans métadonnées. » {douleur=courrier_numerisation; gravite=2}

## Projection
> « L'API en lecture existe. Je veux que l'assistant passe par elle, avec un compte de service et des journaux, pas par des exports. »

> « Le coût des appels au modèle doit être plafonné et suivi par mois. »

> « Hébergement en France ou dans l'UE, chez un hébergeur HDS. Sinon ce n'est même pas la peine. » {douleur=conformite_donnees_sante; gravite=3}

## Ce qu'on retient
- Contraintes d'architecture claires : API en lecture, HDS, journalisation, coût plafonné.
- Le risque principal est le shadow IT, pas la technique.
