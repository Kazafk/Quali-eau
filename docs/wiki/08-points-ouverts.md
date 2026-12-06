# 8. Points ouverts

[← Accueil](README.md)

État au 2 décembre 2026. Retirer une ligne quand elle est traitée, et noter la décision dans le [journal](05-journal-des-decisions.md).

## À vérifier

| Sujet | Détail |
|---|---|
| Affichage | Encadrés plomb, motifs d'alerte, sélecteur de réseau, vigilance simple et renforcée, tableau de la méthodologie : jamais vus dans un navigateur, ni sur mobile |
| Cron | Étape anti-désactivation à contrôler au premier run planifié |
| Classement Anses du métazachlore ESA et OXA | La décision s'appuie sur l'EFSA ; l'avis français n'a pas pu être relu |
| Valeurs réglementaires | Turbidité (0,5 et 2 NFU) et nitrites au robinet (0,5 mg/L) citées de mémoire |
| Libellés des pesticides | Douze codes s'affichent sans nom faute de vérification |

## À décider

| Sujet | Options |
|---|---|
| Repère nitrates | Garder 4 mg/L, ou remonter vers 9 mg/L (seuil de la même cohorte pour le côlon) |
| Bromates | Rédiger le constat de la revue et fixer ou non un repère sous 10 µg/L |
| Adoucisseur | Recommandé à 43 % des communes avec un devis de 1 200 à 1 600 € : garder, relever le seuil ou retirer le devis |
| Filtration | Déclenchée dès 0,05 µg/L de pesticides ou 0,02 µg/L de PFAS, soit 29 % des communes |
| Charbon actif | Peu efficace contre le chlorothalonil R471811 ; l'osmose inverse l'élimine à 98 % ou plus |
| Nitrites | Alerte à 0,1 mg/L alors que la limite au robinet est de 0,5 mg/L |
| Nitrates | Pèsent deux fois dans le score (sécurité et minéraux) |

## À faire

| Sujet | Détail |
|---|---|
| Renvois « § » du code | Les commentaires du code citent les paragraphes de la spécification d'origine, archivée dans `docs/archive/` et figée ; à remplacer peu à peu par des renvois au wiki |
| Diagnostic transparent | Seule la partie « motifs » de la spec est faite ; les 19 indicateurs complets restent à faire |
| Module café / thé | Spécifié, jamais implémenté |
| Deep linking et infobulle | Le lien direct vers une commune (`?commune=`) est en place ; l'infobulle au survol ne semble pas implémentée (à confirmer dans un navigateur) |
| Conclusion chimique de l'ARS | Lue mais pas affichée |
| Deuxième requête de revue | Les dix derniers paramètres n'ont eu qu'une requête au lieu de deux |
| Métabolites du métazachlore 479M09 et 479M11 | Jugés préoccupants par l'EFSA, non suivis |
| Sodium | Non lu ; c'est lui qui porte le signal « salinité et pression artérielle » |
| TFA | PFAS à chaîne ultra-courte, absent de la somme des 20 réglementés ; non lu |
| Somme des 4 PFAS | Non disponible ; le repère est appliqué à la somme des 20 |
| Tests du site | Aucun test JavaScript ; fond de carte dépendant d'un dépôt tiers ; MapLibre épinglé sur la version majeure seulement |
| Régression sur communes réelles | Jeu de test d'une cinquantaine de communes prévu, non fait |
| Licence | Pas de fichier LICENSE |
