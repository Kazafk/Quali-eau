# 5. Journal des décisions

[← Accueil](README.md)

Une ligne par choix de méthode ou d'architecture : ce qui a été décidé, pourquoi, et la pull request. Ajouter les nouvelles décisions en bas.

## Avant décembre 2026

Les choix de conception d'origine (scoring dual, site statique, carte nationale, fiche communale, recherche, page méthodologie) sont décrits dans la spécification d'origine (archivée : `docs/archive/SPECIFICATION-v1.5.0.md`) et dans les documents listés en [page 9](09-specifications-et-plans.md).

## 1er et 2 décembre 2026

| # | Décision | Pourquoi | PR |
|---|---|---|---|
| 1 | Une mesure sous la limite de quantification compte pour 0 | Comptée à la limite, elle pénalisait une eau où rien n'est détecté (91 au lieu de 100) | [#2](https://github.com/Kazafk/Quali-eau/pull/2) |
| 2 | Le chlorothalonil R471811 est jugé à sa valeur indicative de 0,9 µg/L, sans alerte | Classé non pertinent par l'Anses en 2024 ; au seuil de 0,1 µg/L, Paris, Lille et Nantes sortaient en « Critique » alors que l'ARS les déclarait conformes | [#2](https://github.com/Kazafk/Quali-eau/pull/2) |
| 3 | Les données générées sortent du dépôt ; un seul workflow génère et publie | L'ancien déploiement republiait un instantané d'août à chaque push | [#2](https://github.com/Kazafk/Quali-eau/pull/2) |
| 4 | Un dépassement isolé de plomb devient une alerte localisée, sans veto communal | Une seule mesure à 13 µg/L classait tout Paris en alerte ; le plomb vient le plus souvent des canalisations de l'immeuble | [#3](https://github.com/Kazafk/Quali-eau/pull/3) |
| 5 | La dureté est lue sous le code 7972 en plus de 1345 | Changement de code dans les exports 2026 ; la dureté avait disparu de 88 % des fiches | [#4](https://github.com/Kazafk/Quali-eau/pull/4) |
| 6 | La fiche affiche le motif de chaque alerte sanitaire | « Alerte sanitaire » sans paramètre ni valeur n'était pas vérifiable | [#4](https://github.com/Kazafk/Quali-eau/pull/4) |
| 7 | Carafe au-dessus de 0,30 mg/L de chlore libre, pommeau au-dessus de 0,50 mg/L de chlore total | Les anciens seuils sortaient ces conseils pour 89 % et 74 % des communes | [#4](https://github.com/Kazafk/Quali-eau/pull/4) |
| 8 | Chaque pull request lance le pipeline complet sans publier, et imprime une synthèse | Mesurer l'effet d'un changement de méthode sur les données réelles avant de fusionner | [#4](https://github.com/Kazafk/Quali-eau/pull/4) |
| 9 | Un score par réseau ; la carte montre le réseau principal | La qualité dépend du réseau, pas de la commune ; les réseaux n'étaient pas distingués | [#5](https://github.com/Kazafk/Quali-eau/pull/5) |
| 10 | Le métazachlore ESA et OXA sont jugés à 0,9 µg/L, sans alerte | L'EFSA (2017) les juge non toxicologiquement pertinents. Classement Anses non relu | [#5](https://github.com/Kazafk/Quali-eau/pull/5) |
| 11 | Deux niveaux : alerte (réglementaire) et vigilance (repère de précaution) | Demande : vérifier pour chaque polluant l'alignement recherche / réglementation et privilégier la précaution. Remplacer les limites par les repères aurait mis presque toutes les communes en alerte | [#6](https://github.com/Kazafk/Quali-eau/pull/6) |
| 12 | Repère nitrates à 4 mg/L | Seuil le plus bas publié (cohorte danoise), retenu par précaution bien qu'une méta-analyse ne le confirme pas | [#6](https://github.com/Kazafk/Quali-eau/pull/6) |
| 13 | Le R471811 repasse en vigilance dès 0,1 µg/L | Aucune étude toxicologique propre trouvée : la précaution s'applique | [#6](https://github.com/Kazafk/Quali-eau/pull/6) |
| 14 | Le manganèse devient un paramètre de santé | Associé à des déficits de QI chez l'enfant | [#6](https://github.com/Kazafk/Quali-eau/pull/6) |
| 15 | L'adoucisseur est recommandé avec le conseil de garder un robinet non adouci | Une eau dure est associée à une moindre mortalité cardiovasculaire | [#6](https://github.com/Kazafk/Quali-eau/pull/6) |
| 16 | Statut « signal à surveiller » ; turbidité en vigilance dès 0,5 NFU | Revue des dix derniers paramètres. La littérature ne donne pas de seuil pour la turbidité : référence la plus stricte en usage | [#7](https://github.com/Kazafk/Quali-eau/pull/7) |
| 17 | Vigilance graduée : « renforcée » à mi-chemin de la limite, « simple » repliée | 71 % des communes étaient en vigilance nitrates ; le repère est conservé, l'affichage hiérarchisé | [#8](https://github.com/Kazafk/Quali-eau/pull/8) |
| 18 | Les trihalométhanes sont suivis : vigilance dès 20 µg/L, alerte au-delà de 100 µg/L | Sous-produits du chlore, non lus jusque-là | [#8](https://github.com/Kazafk/Quali-eau/pull/8) |
| 19 | Les bromates sont suivis : alerte au-delà de 10 µg/L, pas de repère pour l'instant | Présents dans les fichiers ; constat de la revue et repère restent à rédiger | [#9](https://github.com/Kazafk/Quali-eau/pull/9) |
| 20 | Wiki dans `docs/wiki/`, page du référentiel générée depuis le code | Rassembler spécifications, études et informations en un point d'entrée | [#10](https://github.com/Kazafk/Quali-eau/pull/10) |
| 21 | L'onglet Wiki de GitHub est une copie synchronisée de `docs/wiki/` | Le wiki GitHub n'a pas d'API et n'est pas accessible en écriture hors du dépôt ; un workflow le pousse par git, la source restant relue avec le code | [#11](https://github.com/Kazafk/Quali-eau/pull/11) |
| 22 | Historique des dépassements sur 24 mois, informatif, sans effet sur le score | Les communes du sud de Lyon, en dépassement PFAS jusqu'à fin 2025 puis traitées, s'affichaient sans trace de ce passé | [#12](https://github.com/Kazafk/Quali-eau/pull/12) |
| 23 | Un dépassement passé retire des points de sécurité, de façon dégressive sur 24 mois | Demande : sensibiliser aux pollutions récentes et pas seulement à l'instant présent | [#13](https://github.com/Kazafk/Quali-eau/pull/13) |
| 24 | Carte nationale par polluant, à six niveaux dérivés des fiches | Demande : voir quelles communes sont exposées à un polluant donné (PFAS, etc.) | [#14](https://github.com/Kazafk/Quali-eau/pull/14) |
| 25 | Détail des mesures par réseau, en fichiers chargés à la demande | Demande : voir pour chaque ville le détail des mesures connues | [#17](https://github.com/Kazafk/Quali-eau/pull/17) |
| 26 | Composition de l'eau (calcium, magnésium, TAC, etc.) dans le détail, sans effet sur les scores ; libellés de neuf pesticides lus dans les fichiers DIS | Demande : ajouter type, dureté, composition | [#19](https://github.com/Kazafk/Quali-eau/pull/19) |

## Décisions prises par défaut, à confirmer

Ces choix ont été faits sans arbitrage explicite et peuvent être revus.

- **Historique** : il compte les mesures individuelles au-dessus du seuil, alors que l'alerte porte sur la moyenne pondérée ; un dépassement ponctuel peut donc figurer à l'historique sans qu'il y ait jamais eu d'alerte.
- **Barème de la pénalité mémoire** : 30 points de sécurité au plus, retranchés (et non un plafond : un plafond n'abaissait que 844 communes de 2,5 points en moyenne), persistance pleine dès une mesure sur deux, décroissance linéaire. Choix de calibrage, pas un barème publié.
- **Seuil « à mi-chemin »** de la vigilance renforcée : règle d'affichage, pas un seuil publié.
- **Repère turbidité à 0,5 NFU** : référence de qualité en sortie de traitement, faute de seuil dans la littérature.
- **PFAS** : le repère de 4 ng/L vise la somme de 4 PFAS ; il est appliqué à la somme des 20, seule disponible.
- **Réseau principal** : choisi au nombre de prélèvements, pas à la population desservie (absente des fichiers).
- **Nitrites** : alerte à 0,1 mg/L, plus bas que la limite au robinet de 0,5 mg/L.
- **Valeurs réglementaires** de la turbidité et des nitrites : citées de mémoire de la réglementation française, non revérifiées.
