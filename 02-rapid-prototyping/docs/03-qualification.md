# 03 · Typage des pièces et qualification des demandes (J2)

> Code : `src/tridoc/classement.py` (moteur local), `src/tridoc/llm.py` (option LLM).
> Chiffres : `python -m tridoc evaluer` → `results/metriques_qualification.json`.

## Ce que fait le moteur local

| Tâche | Méthode | Pourquoi |
|---|---|---|
| Type de pièce | TF-IDF sur n-grammes de caractères (2-5) + régression logistique ; « illisible » si moins de 30 caractères utiles | les n-grammes de caractères tolèrent les erreurs d'OCR |
| Motif | TF-IDF sur mots (1-2 grammes) de l'objet, du message et des **types de pièces jointes** + régression logistique | un RIB joint dit beaucoup du motif |
| Réclamation | régression logistique dédiée, **seuil réglé pour un rappel de 99 %** en validation croisée sur l'entraînement, OU motif « réclamation » | le brief exige un rappel ≥ 97 % : on accepte des fausses alertes |
| Urgence | règles : marqueurs explicites (avec négation : « rien d'urgent »), hospitalisation à moins de 10 jours lue dans le compte rendu | peu de cas, besoin d'explicabilité |

Chaque décision porte sa **source** (fichier, page, extrait) : pour un modèle, la phrase qui
contient le terme qui a le plus pesé dans la décision ; pour une règle, la phrase qui la
déclenche. Le modèle est entraîné sur les 1 200 demandes d'entraînement (textes propres) et
évalué sur les 300 demandes de test **lues comme en production** (fichiers, OCR).

## Résultats sur le jeu de test (300 demandes, 266 pièces)

| Critère du brief | Seuil | Mesuré | |
|---|---|---|---|
| F1 macro sur le motif | ≥ 0,85 | **0,99** | ✅ |
| Rappel des réclamations | ≥ 97 % | **100 %** (précision 98 %) | ✅ |
| Source de chaque sortie | 100 % | **100 %** | ✅ |
| Temps de traitement d'une demande | < 10 s | **4,6 s** au 95ᵉ centile, 6,0 s au max | ✅ |

Typage des pièces : **100 % exact sur les pièces lisibles**. 20 pièces sur 266 (7,5 %), toutes
des scans « fort », sont déclarées « illisibles » et renvoyées au gestionnaire
(`results/typage_par_degradation.csv`, règle de confiance décrite dans `04-extraction.md`).

Les 2 erreurs de motif, 1 réclamation en trop et 1 urgence manquée viennent toutes de
**courriers mal numérisés** ; ces 13 courriers sont signalés « à vérifier ». Sur les 287 demandes
dont le message est lisible, motif, réclamation et urgence sont **100 % justes**.

## Le piège : un test trop facile

Entraînement et test sortent du **même générateur** : mêmes gabarits de phrases, mêmes
marqueurs. Un score de 99 % mesure surtout que le modèle a appris les gabarits. Pour le
vérifier, j'ai écrit à la main **48 messages hors gabarit** (6 par motif, 12 réclamations,
6 urgences ; `data/robustesse/demandes.jsonl`) : registres variés, fautes de frappe, colère
implicite, urgences formulées autrement.

| Jeu de robustesse (48 messages) | Générateur initial | Générateur enrichi |
|---|---|---|
| F1 macro motif | 0,72 | **0,88** |
| Rappel réclamations | **50 %** | **83 %** (10 sur 12) |
| Précision réclamations | 75 % | 100 % |
| Rappel urgence | 33 % | 100 % |

« Générateur enrichi » : 4 formulations de plus par motif, 5 marqueurs de mécontentement,
4 d'urgence, phrases de contexte neutres, et des règles d'urgence élargies (« demain »,
« sous 48 heures »…).

**Limite honnête** : j'ai enrichi le générateur et les règles **après** avoir vu les erreurs du
jeu de robustesse. Les chiffres de la deuxième colonne sont donc optimistes ; il faudrait un
nouveau jeu, écrit par quelqu'un d'autre, pour une mesure propre. La leçon pour le pilote :
**le rappel des réclamations doit se mesurer sur de vrais messages annotés** (les 500 demandes
de la condition 3 du projet 1), jamais sur des données générées.

Les deux réclamations encore manquées sont des mécontentements sans mot-clé : « je ne comprends
pas qu'on ne me réponde jamais, c'est lamentable » (R11) et « je suis profondément déçu » (R40).
C'est exactement ce qu'un LLM comprend mieux qu'un modèle de mots.

## Option LLM : un seul appel structuré

`tridoc.llm.QualifieurLLM` envoie la demande entière (documents balisés avec fichier et page) à
Claude (`claude-opus-5-6`, effort `low`) et impose un **schéma JSON** à la sortie : motif,
réclamation, urgence, type de chaque pièce, et pour chacun la source (fichier, page, extrait).
Même interface que le moteur local, donc même évaluation.

Garde-fous :
- **désactivée par défaut** ; il faut `perimetre_accepte=True` (ou `--accepter-envoi`), car le
  texte quitte le périmètre local, et le modèle demande une conservation de 30 jours côté API ;
- le contenu des documents est déclaré comme donnée, jamais comme instruction ;
- une sortie interrompue (refus, schéma non respecté) lève une erreur au lieu d'une
  qualification inventée ; une pièce oubliée par le modèle est marquée « illisible ».

Mesure : `python -m tridoc evaluer-llm --accepter-envoi` (48 appels sur le jeu de robustesse).
**Pas encore lancée** : il faut une clé API personnelle (`ant auth login` ou
`ANTHROPIC_API_KEY`). C'est elle qui dira si l'option LLM vaut son coût sur les réclamations.
