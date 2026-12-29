# 04 · Extraction des devis, pièces manquantes, pages à vérifier (J3)

> Code : `src/tridoc/extraction.py`, règle « à vérifier » dans `src/tridoc/classement.py`.
> Chiffres : `python -m tridoc generer-devis && python -m tridoc evaluer`.

## Principe : mieux vaut « à vérifier » qu'une valeur fausse

Un gestionnaire corrige facilement ce qu'on lui signale. Ce qui coûte cher, c'est l'erreur qui
passe inaperçue : un reste à charge faux annoncé à un adhérent, une réclamation classée en
simple question. Le prototype a donc trois sorties possibles pour chaque champ : une valeur sûre
**avec sa source**, une valeur **à vérifier**, ou rien.

## Pages illisibles : la confiance de Tesseract

Tesseract donne une confiance (0-100) par mot ; on garde la moyenne par page, pondérée par la
longueur des mots. Sur les 335 documents du jeu de test :

| Dégradation | Confiance (min - médiane) | CER moyen |
|---|---|---|
| scan léger | 92 - 94 | 0,01 % |
| scan moyen | 90 - 94 | 0,7 % |
| scan fort | 0 - 60 | 35 % |

Toutes les pages des scans léger et moyen sont au-dessus de 90. Le seuil est fixé à **85**, sous
ce plancher avec une marge, sans regarder les erreurs : à ce seuil, 25 des 27 documents à plus
de 5 % d'erreurs sont signalés. Une pièce sous le seuil devient « illisible », un message sous
le seuil rend toute la qualification « à vérifier ».

**Limite** : le seuil est calé sur nos scans simulés. Sur le pilote, il faudra le recaler sur
de vrais courriers (une centaine suffit) en regardant la même distribution.

## Champs des devis

Règles ancrées sur les libellés du devis normalisé (« Montant total », « Remboursement Sécurité
sociale », « Reste à charge », « Date du devis ») ; le professionnel est la première ligne. Chaque
champ garde la ligne dont il vient. Deux contrôles produisent une **alerte** :

- un champ introuvable ;
- des montants incohérents : total − Sécurité sociale ≠ reste à charge, au centime près.

Jeu complémentaire : **100 devis** (50 optiques, 50 dentaires, 43 % scannés comme dans le flux),
car les 300 demandes n'en contiennent qu'une vingtaine.

| Critère du brief | Seuil | Tous les devis | Devis non signalés (91) |
|---|---|---|---|
| Montant total exact | ≥ 95 % | 92 % | **100 %** |
| Reste à charge exact | ≥ 95 % | 94 % | **100 %** |
| Part Sécurité sociale | | 91 % | 100 % |
| Date | | 94 % | 98,9 % |
| Professionnel | | 100 % | 100 % |

Toutes les erreurs viennent des 10 scans « fort ». 9 sont signalées (page illisible ou alerte de
cohérence). **Une seule erreur passe inaperçue** : une date lue « 2028 » au lieu de « 2026 »
(V021). Un contrôle de vraisemblance (date du devis postérieure à la réception) l'aurait
attrapée : à ajouter.

Le contrôle de cohérence a aussi révélé un défaut du code pendant la revue : une tolérance d'un
centime laissait passer une part Sécurité sociale lue 0,06 € au lieu de 0,05 €. Elle est
maintenant d'un demi-centime.

**Lecture pour le brief** : le seuil de 95 % n'est atteint que si l'on compte les devis signalés
comme traités par l'humain. C'est le fonctionnement voulu (l'IA prépare, l'humain valide), mais
il faut le dire au client : 9 % des devis partiront en vérification manuelle, tant que les photos
de téléphone resteront dans le flux.

## Pièces manquantes

Pour le motif proposé, on compare les pièces attendues (`referentiel.PIECES_ATTENDUES`) aux types
des pièces lisibles reçues. Une pièce illisible peut être la pièce attendue : elle couvre alors
une pièce attendue au lieu de la déclarer manquante, sinon on réclamerait à l'adhérent un
document qu'il a déjà envoyé (première version : 8 erreurs de ce type sur 9).

| Critère du brief | Seuil | Mesuré (300 demandes) |
|---|---|---|
| Pièces manquantes correctement signalées | ≥ 90 % | **99,7 %** |

La seule erreur : un courrier illisible dont le motif est faux, donc la liste des pièces aussi
(il est signalé « à vérifier »).

## Provenance

Chaque sortie porte `Source(fichier, page, extrait)` : motif, réclamation, urgence et type de
pièce (`03-qualification.md`), chaque champ de devis (la ligne lue). Mesuré : 100 % des sorties
du jeu de test ont une source.
