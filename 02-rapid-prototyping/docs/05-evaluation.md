# 05 · Rapport d'évaluation et revue de code (J5)

> Client : Mutuelle Alizé (**fictive**). Données **synthétiques** uniquement.
> Chiffres reproductibles : `python -m tridoc generer && python -m tridoc generer-devis &&
> python -m tridoc evaluer` → `results/metriques_qualification.json`.

## Verdict

Le prototype **fait ce que demande le brief** sur les données générées : il lit les courriers
scannés, type les pièces, qualifie la demande, signale les pièces manquantes, lit les devis et
présente le tout au gestionnaire, qui valide ou corrige en un clic. Chaque sortie cite sa source.

Deux réserves comptent plus que les scores :

1. **Le rappel des réclamations n'est pas prouvé.** 100 % sur le test généré, mais **83 %** sur
   48 messages écrits à la main, sous le seuil de 97 %. C'est le critère le plus important
   (obligation ACPR) et le seul qui reste rouge.
2. **10 % des demandes (31 sur 300) et 9 % des devis partent « à vérifier »**, à cause des
   photos de téléphone (courrier ou pièce illisible). C'est voulu (une valeur signalée vaut mieux qu'une valeur fausse), mais le gain
   de temps attendu doit en tenir compte.

**Recommandation** : passer au pilote, à condition de mesurer le rappel des réclamations sur
de vrais messages annotés avant la mise en service (condition 3 du projet 1), et de comparer
l'option LLM au moteur local sur ce même jeu.

## Les 7 critères du brief

| # | Critère | Seuil | Mesuré | | Détail |
|---|---|---|---|---|---|
| 1 | Rappel de la détection des réclamations | ≥ 97 % | 100 % (test) · **83 %** (écrits à la main) | ❌ | [03](03-qualification.md) |
| 2 | F1 macro sur le motif | ≥ 0,85 | 0,99 (test) · 0,88 (écrits à la main) | ✅ | [03](03-qualification.md) |
| 3 | Champs de devis exacts (total, reste à charge) | ≥ 95 % | 92 % / 94 % sur 100 devis · **100 %** hors devis signalés | ⚠️ | [04](04-extraction.md) |
| 4 | Pièces manquantes correctement signalées | ≥ 90 % | 99,7 % | ✅ | [04](04-extraction.md) |
| 5 | Temps de traitement d'une demande | < 10 s | 4,6 s au 95ᵉ centile, 6,0 s au max | ✅ | [01](01-decisions.md) |
| 6 | Aucune donnée hors du périmètre déclaré | revue de code | vérifié, après une correction (télémétrie Streamlit) | ✅ | ci-dessous |
| 7 | Chaque sortie indique sa source | 100 % | 100 % | ✅ | [04](04-extraction.md) |

Le critère 3 est atteint **si l'on compte les devis signalés comme traités par l'humain**, ce
qui est le fonctionnement prévu (l'IA prépare, l'humain valide). Une seule erreur de devis passe
sans signalement sur 100 (une date lue « 2028 »).

## L'interface de validation (J4)

`streamlit run app.py` (capture : [apercu-app.png](apercu-app.png)).

- **File triée par priorité** : réclamations, puis urgences, puis demandes « à vérifier », puis
  le reste ; une demande validée quitte la file.
- **Proposition et source côte à côte** : chaque valeur affiche le fichier, la page et l'extrait
  dont elle vient ; à droite, le texte lu et le document d'origine.
- **Correction en un clic** : liste déroulante (motif, type de pièce), interrupteur
  (réclamation, urgence), champ prérempli (devis). « Valider » enregistre la décision.
- **Alertes** en tête : message mal numérisé, pièce illisible, montants incohérents, pièces
  manquantes.
- **Traçabilité** : `decision.json` par demande (proposé, retenu, champs corrigés) ; journal des
  accès `journal_acces.jsonl` (horodatage, gestionnaire pseudonymisé, demande, action, **noms**
  des champs corrigés). Le journal ne contient ni texte de document ni valeur de champ
  (minimisation, données de santé) : c'est testé.

Les corrections enregistrées sont la matière du réentraînement et du suivi en pilote : la part
de propositions corrigées par champ est l'indicateur à suivre chaque semaine.

## Revue de code

Relecture complète du dossier, centrée sur le périmètre des données, la provenance et la
justesse des mesures. Problèmes trouvés et corrigés pendant la semaine :

| Problème | Risque | Correction |
|---|---|---|
| Streamlit envoie par défaut des statistiques d'usage à `data.streamlit.io` (vu dans les journaux du proxy au J4) | donnée sortant du poste : critère 6 | `.streamlit/config.toml` : `gatherUsageStats = false` |
| Le cache d'OCR était indexé par nom de fichier : régénérer un jeu sans vider le dossier faisait évaluer l'ancien texte | mesures fausses sans erreur visible | le cache est supprimé à chaque réécriture des fichiers ; test ajouté |
| Option LLM : un document contenant `</document>` pouvait fermer sa balise et glisser des consignes | injection de consignes | balise échappée ; test ajouté |
| Contrôle de cohérence des devis au centime près : 0,06 € lu pour 0,05 € passait | erreur non signalée | tolérance d'un demi-centime (J3) |
| Pillow écrivait l'heure courante dans les PDF scannés | jeux non reproductibles, CI rouge sur 3.11 | dates fixes (J3) |
| `meta.json` donnait l'objet des courriers, que le SI ne connaît pas avant lecture | score flatteur sur les courriers | objet vide pour les courriers (J2) |

Vérification du périmètre : seul `tridoc/llm.py` importe un client réseau (`anthropic`), et
il refuse de s'initialiser sans `perimetre_accepte=True`. L'OCR (Tesseract), les modèles
(scikit-learn) et l'interface tournent en local.

**Non corrigé, à traiter avant des données réelles** :
- le pseudonyme du gestionnaire est un hachage sans clé : retrouvable à partir de la liste des
  employés ; en production, un HMAC avec une clé secrète ;
- pas de contrôle de vraisemblance des dates de devis (date postérieure à la réception) ;
- le professionnel d'un devis est la première ligne lue, sans contrôle ;
- le générateur choisit le texte du message indépendamment de la pièce jointe (un message
  parle d'un dentiste, le devis joint est optique) : sans effet sur les mesures, mais à
  corriger pour la démonstration.

## Limites de l'évaluation

- **Données générées** : 7 types de pièces sur quelques gabarits, pas d'écriture manuscrite,
  messages courts. Le jeu de robustesse (48 messages) a été vu avant l'enrichissement du
  générateur : ses chiffres sont optimistes.
- **Option LLM non mesurée** : faute de clé API personnelle. Commande prête :
  `python -m tridoc evaluer-llm --accepter-envoi` (48 appels).
- **Seuil « à vérifier »** (confiance OCR 85) calé sur nos scans simulés : à recaler sur une
  centaine de vrais courriers.
- **Temps** mesurés sur 4 cœurs, OCR seul sur la machine.

## Pour le pilote

1. Annoter 500 demandes réelles (après AIPD et hébergement HDS) ; mesurer le rappel des
   réclamations du moteur local **et** de l'option LLM sur ce jeu ; ne garder que ce qui passe
   97 %.
2. Recaler le seuil de confiance OCR sur de vrais courriers.
3. Suivre chaque semaine la part de propositions corrigées, par champ, à partir des
   `decision.json`.
