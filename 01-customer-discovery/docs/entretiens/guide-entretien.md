# Guide d'entretien semi-directif

> Durée : 45 min. Un interviewer, un preneur de notes. Enregistrement seulement avec accord.
> Règle d'or : on parle de ce que la personne **fait**, pas de ce qu'elle voudrait qu'une IA fasse.

## Principes

1. **Faits passés plutôt qu'opinions** : « Racontez-moi la dernière demande difficile » plutôt que
   « Est-ce que les demandes sont difficiles ? ».
2. **Pas de solution suggérée** : on ne prononce pas « IA », « chatbot » ou « automatiser » avant
   la dernière partie. Sinon on recueille des avis sur notre idée, pas des besoins.
3. **Creuser trois fois** : « Pourquoi ? Et ensuite ? Qu'est-ce que ça vous coûte ? ».
4. **Chiffrer** : combien de fois par jour, combien de temps, combien de relances.
5. **Noter les citations exactes**, entre guillemets, pour le codage.

## Déroulé

### 1. Contexte (5 min)
- Quel est votre rôle ? Depuis combien de temps ?
- À quoi ressemble une journée type ? Quels outils ouvrez-vous en arrivant ?

### 2. Le dernier cas concret (15 min)
- Racontez-moi la dernière demande que vous avez traitée, du début à la fin.
- À quel moment avez-vous dû chercher une information ? Où ? Combien de temps ?
- Qu'est-ce qui aurait pu mal se passer ? Est-ce déjà arrivé ?
- Et la dernière demande qui vous a vraiment fait perdre du temps ?

### 3. Douleurs et contournements (10 min)
- Qu'est-ce qui revient le plus souvent ? Qu'est-ce qui vous agace le plus ?
- Avez-vous des astuces, des modèles de réponse, des fichiers perso ?
- Qu'avez-vous déjà essayé pour améliorer les choses ? Pourquoi ça n'a pas marché ?

### 4. Mesure (5 min)
- Comment savez-vous qu'une journée s'est bien passée ?
- Quel chiffre regarde votre responsable ? Et vous ?

### 5. Projection (10 min, seulement maintenant)
- Si un assistant préparait une partie du travail, laquelle vous ferait gagner le plus ?
- Qu'est-ce qu'il ne devrait **jamais** faire seul ?
- Qu'est-ce qui vous ferait arrêter de l'utiliser ?

## Questions spécifiques par rôle

| Rôle | Questions ajoutées |
|---|---|
| Superviseure | Comment répartissez-vous le travail ? Comment voyez-vous les retards ? |
| Réclamations | Comment une réclamation arrive-t-elle jusqu'à vous ? Combien arrivent tard ? |
| DSI | Quelles API existent sur le SI de gestion ? Où sont hébergées les données ? |
| DPO | Quelles données de santé transitent dans les demandes ? Quelles conditions pour un traitement automatisé ? |
| Adhérent | Comment avez-vous contacté la mutuelle la dernière fois ? Qu'avez-vous fait en attendant ? |

## Codage après l'entretien

Chaque citation utile est suivie d'une annotation lue par `python -m discovery interviews` :

```markdown
> « Je jongle entre quatre fenêtres. » {douleur=recherche_info; gravite=3}
```

- `douleur` : un code de la liste `DOULEURS` (`src/discovery/interviews.py`).
- `gravite` : 1 = gêne, 2 = perte de temps régulière, 3 = bloque le travail ou nuit à l'adhérent.
