# 01 · Décisions de démarrage

> Les trois questions ouvertes du brief, tranchées le 21/12 (recommandations validées par
> Graciela). Format : décision, raisons, ce qu'on abandonne, quand revenir dessus.

## D1 · OCR local (Tesseract) plutôt qu'un service managé

**Décision.** Le texte est extrait localement : couche texte du PDF quand elle existe, sinon
Tesseract 5 en français sur la page rendue à 300 dpi (`tridoc.ocr`).

**Raisons.**
- **Périmètre des données** : le brief exige qu'aucune donnée ne sorte du périmètre déclaré.
  Des courriers de santé envoyés à un service d'OCR en nuage imposent un hébergeur certifié HDS,
  un contrat de sous-traitance et une mise à jour de l'AIPD. En local, la question ne se pose pas.
- **Coût nul et CI reproductible** : Tesseract s'installe en une ligne sur le runner GitHub.
- **Qualité suffisante sur nos documents** : mesurée dès le J1 (voir ci-dessous) plutôt que supposée.

**Ce qu'on abandonne.** La meilleure qualité possible sur les photos très dégradées et
l'écriture manuscrite, où les services managés sont meilleurs.

**Quand revenir dessus.** Si le CER des scans « fort » empêche d'atteindre les seuils du brief
(J2-J3), ou si le pilote montre des courriers manuscrits. Le module isole l'OCR derrière
`extraire_fichier()` : changer de moteur ne touche pas au reste.

## D2 · Pipeline local par défaut, LLM en option en un seul appel structuré

**Décision.** Chaque tâche a d'abord une version locale et explicable (règles, petit modèle
TF-IDF + régression logistique). Une option LLM, désactivée par défaut, fera **un seul appel
structuré par demande** (schéma JSON de tous les champs, avec la source de chaque valeur).

**Raisons.**
- Un appel structuré unique coûte moins cher et donne des sorties cohérentes entre elles
  (le motif et les pièces attendues ne se contredisent pas) ; un appel par tâche multiplie la
  latence et le coût par six.
- Le défaut local garde la CI gratuite et déterministe, et sert de **référence** : on saura
  ce que le LLM apporte vraiment, chiffres à l'appui.
- Le rappel des réclamations (≥ 97 %) se règle par un seuil sur un score : plus simple à
  maîtriser avec un classifieur probabiliste qu'avec un LLM.

**Ce qu'on abandonne.** La compréhension fine des formulations rares, qu'un LLM gère mieux.

**Quand revenir dessus.** Si le F1 macro du motif reste sous 0,85 en local.

## D3 · Volume : 300 demandes de test, 1 200 d'entraînement

**Décision.** Deux jeux générés avec des graines distinctes :

| Jeu | Demandes | Pièces | Graine | Fichiers |
|---|---|---|---|---|
| test | 300 | 264 | 2027 | documents rendus (PDF, scans) + vérité terrain |
| entraînement | 1 200 | 1 096 | 2026 | vérité terrain seulement (textes) |

**Raisons.** 300 demandes donnent ≈ 55 réclamations : assez pour mesurer un rappel de 97 %
à quelques points près, pas mieux (un seul raté = 1,8 point). Le jeu de test est rendu en
vrais fichiers pour que l'évaluation passe par l'OCR, comme en production.

**Écart avec le brief.** Le brief proposait 600 pièces : avec les taux de pièces jointes du
projet 1, 300 demandes en portent 264 (564 documents en comptant les courriers). Les devis
étant rares (≈ 20), l'exactitude des champs sera mesurée sur un **jeu complémentaire de 100
devis** au J3.

## Qualité de l'OCR mesurée au J1

`python -m tridoc generer && python -m tridoc ocr` (Tesseract 5.3, 300 dpi) :

| Dégradation | Documents | CER moyen | CER médian | Documents à CER < 2 % | Durée médiane |
|---|---|---|---|---|---|
| PDF natif (couche texte) | 152 | 0 % | 0 % | 100 % | < 0,01 s |
| scan léger | 99 | 0 % | 0 % | 100 % | 1,5 s |
| scan moyen | 63 | 0,04 % | 0 % | 100 % | 1,6 s |
| scan fort | 18 | **44 %** | 24 % | 6 % | 1,6 s |

Source : `results/ocr_qualite_test.csv` (détail par document : `results/ocr_detail_test.csv`).
332 documents = 68 courriers numérisés + 264 pièces jointes (les 232 messages texte n'ont pas
besoin d'extraction).

**Lecture.**
- Sur 95 % des documents, l'extraction est **exacte** : le prototype ne perdra pas de
  points à cause de l'OCR sur ces documents.
- Les scans « fort » (photo de téléphone, 5 % des documents) **s'effondrent** : 7 sur 18
  dépassent 50 % d'erreurs, souvent un texte vide ou du charabia. Trois prétraitements testés
  (filtre médian, flou gaussien, binarisation d'Otsu) n'améliorent pas assez le résultat
  (meilleur CER moyen : 31 %). Ce n'est pas réglé au J1 : au J3, ces pages seront **détectées**
  (confiance de Tesseract) et renvoyées au gestionnaire comme « illisibles » plutôt que de
  produire une qualification fausse. C'est le principal risque de D1.
- **Temps** : 1,5 s par page scannée ; 4,4 s au 95ᵉ centile pour l'ensemble des documents d'une
  demande, 6,6 s au maximum. Le budget de 10 s du brief laisse ≈ 3 s à la qualification.
  Mesure sur 4 cœurs, OCR lancé seul (un premier passage en parallèle des tests donnait des
  pics à 80 s : en production, l'OCR doit avoir ses cœurs réservés).
