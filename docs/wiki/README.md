# Wiki Quali'eau

Point d'entrée unique vers les spécifications, les études et les informations du projet.
Site : <https://kazafk.github.io/Quali-eau/> · Dépôt : <https://github.com/Kazafk/Quali-eau>

## Comprendre le projet

| Page | Contenu |
|---|---|
| [1. Vue d'ensemble](01-vue-d-ensemble.md) | Ce que fait le site, architecture, parcours d'une donnée |
| [2. Données sources](02-donnees-sources.md) | Fichiers du contrôle sanitaire, codes SANDRE, pièges découverts |
| [3. Méthode de calcul](03-methode-de-calcul.md) | Scores, alerte sanitaire, vigilance, recommandations |
| [4. Référentiel des polluants](04-referentiel-polluants.md) | Limites, repères de précaution, constats et sources par polluant (page générée) |

## Suivre le projet

| Page | Contenu |
|---|---|
| [5. Journal des décisions](05-journal-des-decisions.md) | Chaque choix de méthode, sa raison et la pull request associée |
| [6. Résultats mesurés](06-resultats-mesures.md) | Chiffres nationaux à chaque étape, grandes villes |
| [7. Exploitation](07-exploitation.md) | Déploiement, validation avant fusion, cron, opérations courantes |
| [8. Points ouverts](08-points-ouverts.md) | Ce qui reste à vérifier, à décider ou à faire |

## Documents de référence

| Page | Contenu |
|---|---|
| [9. Spécifications et plans](09-specifications-et-plans.md) | Index de tous les documents de conception du dépôt, avec leur état |
| [Veille scientifique : procédure](../veille-scientifique.md) | Comment refaire la revue d'un polluant |
| [Page méthodologie du site](https://kazafk.github.io/Quali-eau/methodologie.html) | Version grand public |

## Tenir le wiki à jour

- La page 4 est **générée** depuis `pipeline/precaution.py` (`python -m pipeline.generer_wiki`) ; un test échoue si elle n'est plus à jour.
- Les autres pages sont écrites à la main. Toute pull request qui change la méthode, les données lues ou l'exploitation met à jour la page concernée et ajoute une ligne au [journal des décisions](05-journal-des-decisions.md).
- L'onglet **Wiki** de GitHub est une copie de ce dossier, poussée par le workflow `sync-wiki.yml` à chaque fusion qui le modifie. Ne pas y écrire directement : la copie est écrasée.
- Les chiffres de la page 6 viennent de la synthèse imprimée par le build de validation de chaque pull request.

*État du wiki : 2 décembre 2026.*
