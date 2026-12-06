# 6. Résultats mesurés

[← Accueil](README.md)

Chiffres nationaux tirés de la synthèse imprimée par le pipeline sur les données réelles. Ils changent à chaque mise à jour hebdomadaire des données ; ceux-ci datent des builds des 1er et 2 décembre 2026.

## État en ligne (2 décembre 2026)

| Indicateur | Valeur |
|---|---|
| Communes scorées | 34 851 (aucune sans données) |
| Boisson A / B / C / D / E | 64,0 / 26,2 / 3,8 / 3,4 / 2,6 % |
| Cosmétique A / B / C / D | 25,2 / 59,0 / 15,5 / 0,3 % |
| Communes en alerte sanitaire | 2 674 (7,7 %) |
| Communes avec une alerte localisée (plomb) | 478 |
| Communes avec au moins une vigilance | 81,7 % |
| dont vigilance renforcée | 26,6 % |
| Communes à 1 / 2 / 3 / 4 / 5 réseaux ou plus | 28 434 / 4 098 / 1 190 / 517 / 612 |

### Motifs d'alerte (nombre de communes)

Total des pesticides 1 657 · chlorothalonil R417888 1 056 · bactériologie 236 · molécule au code SANDRE 1108 : 217 · nitrates 188 · PFAS 40 · molécule au code SANDRE 1506 : 31 · nitrites 21 · trihalométhanes 18 · arsenic 15 · plomb 15 · bromates 2.

### Vigilance par polluant (part des communes)

| Polluant | Toute vigilance | Renforcée |
|---|---|---|
| Nitrates | 70,8 % | 18,2 % |
| Chlorothalonil R471811 | 32,0 % | 10,0 % |
| Trihalométhanes | 19,4 % | 1,1 % |
| PFAS | 15,1 % | 1,2 % |
| Cadmium | 7,0 % | aucune |
| Turbidité | 5,5 % | 1,2 % |
| Plomb | 3,0 % | 0,6 % |
| Arsenic | 1,6 % | 0,6 % |
| Manganèse | 0,1 % | 0,1 % |

### Recommandations (part des communes)

Adoucisseur 43,1 % · carafe 30,1 % · filtration 29,3 % · précaution nourrissons 21,0 % · pommeau filtrant 7,5 % · traces métalliques 1,2 % · alerte bactériologique 0,7 %.

### Grandes villes (boisson / cosmétique)

Paris 77 / 68 · Lyon 95 / 91 · Marseille 98 / 82 · Toulouse 85 / 73 · Nantes 88 / 73 · Lille 84 / 58 · Strasbourg 67 / 74 · Bordeaux 93 / 78.

## Évolution au fil des changements

| Étape | Boisson A | Boisson D + E | Alertes sanitaires | Fait marquant |
|---|---|---|---|---|
| Données d'août 2026, avant correctifs | 74,6 % | 11,6 % | 4 709 (13,6 %) | Paris 11, Lille 20, Nantes 30 |
| Valeurs sous la limite + R471811 (#2) | 86,3 % | 4,1 % | — | Lille et Nantes à 88 |
| Plomb isolé (#3) | 86,5 % | 4,0 % | — | Paris de 54 à 92 ; 83 communes changent |
| Dureté, motifs, recommandations (#4) | 86,8 % | 4,0 % | 1 769 (5,1 %) | Carafe de 89 à 28 %, pommeau de 74 à 8 % |
| Score par réseau + métazachlore (#5) | 78,8 % | 6,0 % | 2 655 (7,6 %) | Les communes héritent des analyses de leur réseau |
| Vigilance (#6) | 65,1 % | 6,0 % | 2 655 | 76,8 % des communes en vigilance |
| Turbidité (#7) | 64,5 % | 6,0 % | 2 655 | Turbidité : 5,5 % des communes |
| Trihalométhanes, vigilance graduée (#8) | 64,0 % | 6,0 % | 2 672 | 18 communes au-dessus de 100 µg/L |
| Bromates (#9) | 64,0 % | 6,0 % | 2 674 | 2 communes au-dessus de 10 µg/L |

## Lecture

- La baisse de la classe A à l'étape #5 vient probablement de ce qu'une commune hérite désormais des analyses faites ailleurs sur son réseau, notamment les pesticides. Explication plausible, non démontrée commune par commune.
- La vigilance (#6) fait glisser environ 14 % des communes de A vers B sans toucher aux classes basses ni aux alertes.
- Le libellé du code 1108 a été lu depuis dans les fichiers DIS (« Atrazine déséthyl ») ; à la date de ces mesures, la fiche l'affichait « Pesticide (code SANDRE 1108) ».
