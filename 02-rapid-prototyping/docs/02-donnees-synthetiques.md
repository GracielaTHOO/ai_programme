# 02 · Fabrication des données synthétiques

> Aucune donnée réelle : adhérents, professionnels, montants, IBAN et courriers sont inventés.
> Code : `src/tridoc/synth.py` (contenu et vérité terrain), `src/tridoc/documents.py` (rendu).

## Ce qu'on fabrique

Une **demande** = un message (mail, espace adhérent) ou un courrier papier numérisé, plus
0 à 3 pièces jointes. Chaque demande porte sa **vérité terrain** : motif, urgence,
réclamation oui / non, type et champs de chaque pièce, pièces manquantes.

```text
data/test/
├── annotations.jsonl      ← vérité terrain, une ligne par demande (versionnée)
└── D0001/                 ← documents (régénérés, non versionnés)
    ├── meta.json          ← ce que le SI fournirait : canal, date, objet, liste des fichiers
    ├── message.txt        ← ou courrier.pdf (scan) pour le canal courrier
    └── D0001-P1.pdf       ← pièce : PDF natif ou scan
```

`meta.json` ne contient **jamais** la vérité terrain : le prototype ne voit que ce qu'il verrait
en production.

## Hypothèses du scénario

| Paramètre | Valeur | Origine |
|---|---|---|
| Répartition des 8 motifs | 28 % question de remboursement … 5 % résiliation | projet 1 (`discovery.synth`) |
| Canaux écrits | mail 53 %, espace adhérent 29 %, courrier 18 % | projet 1, téléphone retiré |
| Réclamation exprimée dans un autre motif | 8 % | hypothèse : « je conteste », « médiateur »… |
| Faux amis (« ce n'est pas une réclamation ») | 6 % | pièges pour l'évaluation |
| Urgence explicite | 10 % | hypothèse |
| Urgence implicite | hospitalisation à moins de 10 jours | lue dans le compte rendu |
| Pièce attendue oubliée | 20 % | hypothèse (E1 du projet 1 : « il manque toujours quelque chose ») |
| Pièce non demandée en plus | 25 % | hypothèse |
| Pièce scannée ou photographiée (hors courrier) | 30 % | hypothèse |

Pièces attendues par motif (`tridoc.referentiel.PIECES_ATTENDUES`) : facture pour une question
de remboursement, devis optique ou dentaire pour un devis, RIB pour un changement de situation,
compte rendu médical pour une prise en charge hospitalière, attestation de la nouvelle
complémentaire pour une résiliation. Rien d'obligatoire pour les autres motifs.

## Les pièces

| Type | Contenu | Champs annotés |
|---|---|---|
| Devis optique | monture, 2 verres, total, part Sécurité sociale, reste à charge | 5 champs du brief |
| Devis dentaire | 1 à 3 actes, mêmes totaux | 5 champs du brief |
| Facture | prestation, total réglé | professionnel, montant |
| Attestation | employeur, autre complémentaire ou caisse | émetteur |
| RIB | titulaire, IBAN, BIC | titulaire, IBAN |
| Compte rendu | clinique, médecin, acte, date d'hospitalisation | établissement, médecin |
| Autre | justificatif de domicile, carte de tiers payant, relevé | aucun |

Les montants sont écrits à la française (`1 234,50 €`). Les IBAN ont une clé de contrôle
valide mais le code banque **99999**, qui n'existe pas.

## Les scans

Un scan est un PDF **sans couche texte** : la page est rendue en image, tournée, floutée,
bruitée puis compressée en JPEG. Trois niveaux, tirés au hasard (50 / 35 / 15 %) :

| Niveau | Résolution | Rotation | Flou | Grain | JPEG | Imite |
|---|---|---|---|---|---|---|
| léger | 200 dpi | ± 0,8° | 0,2-0,5 px | 4-8 % | 70-85 | scanner de bureau |
| moyen | 150 dpi | ± 1,8° | 0,6-1,0 px | 10-16 % | 45-60 | scanner de courrier rapide |
| fort | 110 dpi | ± 3° | 0,9-1,4 px | 16-24 % | 25-40 | photo de téléphone |

## Reproductibilité

Les tirages utilisent `random.Random` de la bibliothèque standard, stable d'une version de Python
à l'autre (au projet 1, NumPy changeait les tirages entre versions). Les PDF sont écrits en mode
`invariant` (sans horodatage). La CI régénère `annotations.jsonl` et vérifie qu'il est identique
à la version commitée.

```bash
python -m tridoc generer                    # jeu de test : 300 demandes, documents rendus
python -m tridoc generer --jeu entrainement --sans-fichiers
python -m tridoc ocr                        # qualité de l'OCR → results/
```

## Limites

- Les documents suivent quelques gabarits : un vrai flux mélange des centaines de mises en page.
- Pas d'écriture manuscrite ni de tampons ; les scans « fort » restent plus propres qu'une
  photo réelle prise de travers.
- Les messages sont courts et bien formés : pas de fautes, pas de fils de réponses.
