# 2. Données sources

[← Accueil](README.md)

## Origine

Jeu de données « Résultats du contrôle sanitaire de l'eau distribuée commune par commune » (data.gouv.fr, extraction SISE-Eaux). Un ZIP par année civile, téléchargé par une URL stable déclarée dans `pipeline/download_data.py` (`ZIPS`).

Chaque ZIP contient trois fichiers texte séparés par des virgules :

| Fichier | Contenu | Clés utiles |
|---|---|---|
| `DIS_PLV_{année}.txt` | Prélèvements | `referenceprel`, `cdreseau`, `inseecommuneprinc`, `dateprel`, `plvconformitebacterio`, `plvconformitechimique` |
| `DIS_RESULT_{année}.txt` | Résultats d'analyse | `referenceprel`, `cdparametre` (code SANDRE), `rqana` (valeur), `limitequal` |
| `DIS_COM_UDI_{année}.txt` | Référentiel commune ↔ réseau | `inseecommune`, `quartier`, `cdreseau`, `nomreseau` |

Seules les années recouvrant la fenêtre de 730 jours sont téléchargées. Le référentiel commune ↔ réseau est lu dans l'année la plus récente.

## Paramètres lus

| Usage | Paramètre | Code SANDRE | Unité |
|---|---|---|---|
| Sécurité | Nitrates | 1340 | mg/L |
| Sécurité | Nitrites | 1339 | mg/L |
| Sécurité | Plomb, arsenic, cadmium, nickel | 1382, 1369, 1388, 1386 | µg/L |
| Sécurité | Total des pesticides | 6276 | µg/L |
| Sécurité | Pesticides et métabolites pertinents (14 molécules) | 1107, 1108, 1113, 1129, 1177, 1208, 1209, 1473, 1506, 1667, 1877, 1907, 2974, 7717 | µg/L |
| Sécurité | Métabolites non pertinents | 8865 (chlorothalonil R471811), 6894 et 6895 (métazachlore OXA et ESA) | µg/L |
| Sécurité | PFAS, somme de 20 substances | 8847 | µg/L |
| Sécurité | Trihalométhanes, 4 substances | 2036 | µg/L |
| Sécurité | Bromates | 1751 | µg/L |
| Sécurité, cosmétique | Manganèse | 1394 | µg/L |
| Sécurité, goût | Turbidité | 1295 | NFU |
| Minéraux | Chlorures, sulfates | 1337, 1338 | mg/L |
| Goût | Chlore libre | 1398 | mg/L |
| Cosmétique | Chlore total | 1399 | mg/L |
| Cosmétique | Dureté (TH) | 1345, et 7972 depuis 2026 | °f |
| Cosmétique | pH | 1302 | — |
| Cosmétique | Cuivre, fer | 1392, 1393 | mg/L, µg/L |
| Sécurité | Bactériologie | conclusion du prélèvement (`plvconformitebacterio`) | — |

Seuls quatre libellés de molécules ont été vérifiés sur les données (1473 chlorothalonil, 6894 et 6895 métazachlore OXA et ESA, 7717 chlorothalonil R417888). Les autres s'affichent par leur code.

## Pièges découverts dans les données

Ces points ont chacun causé un défaut avant d'être compris. Ils sont à connaître avant toute modification du parseur.

| Constat | Conséquence | Traitement |
|---|---|---|
| Une valeur sous la limite de quantification est écrite `<0,05` | Comptée à 0,05, elle pénalisait une eau où rien n'est détecté | Compte pour 0 dans la moyenne |
| Depuis 2026, la dureté est codée **7972** au lieu de 1345 (7 lignes en 2026 sous 1345, contre ~74 000 par an avant) | La dureté disparaissait de 88 % des fiches | Alias 7972 → 1345 à l'ingestion |
| `DIS_PLV` contient une ligne par (prélèvement, réseau), et aussi une ligne par réseau amont | Environ un prélèvement sur six est rattaché à plusieurs réseaux | Un prélèvement compte pour chacun de ses réseaux |
| `inseecommuneprinc` est la commune du prélèvement, pas la liste des communes desservies | Les communes jamais prélevées sur place n'avaient pas de données | Rattachement commune → réseaux par `DIS_COM_UDI` |
| Les codes d'arrondissements (Paris, Lyon, Marseille) | Fiches éclatées | Normalisés vers la commune parente |
| Valeurs non numériques (`N.M.`, `<SEUIL`, `?`) | Erreur de lecture | Lignes ignorées |
| Un métabolite classé « non pertinent » n'a pas de limite à 0,1 µg/L mais une valeur indicative de 0,9 µg/L | Fausses alertes sanitaires (Paris, Lille, Nantes) | Liste dédiée `METABOLITES_NON_PERTINENTS` |
| Une nouvelle année demande une nouvelle ressource data.gouv | Les données cessent de se mettre à jour au 1er janvier | Avertissement dans le journal du workflow ; ajout manuel dans `ZIPS` |

## Présents dans les fichiers mais non utilisés

- `plvconformitechimique` : conclusion chimique de l'ARS, lue mais pas exploitée.
- Calcium, magnésium, conductivité, titre alcalimétrique : prévus pour le module café/thé (voir [spécifications](09-specifications-et-plans.md)).
- Chlorites, bromométhane, trihalométhanes individuels.

## Vérifier un code ou une valeur

Les fichiers ne sont pas accessibles depuis tous les environnements de travail. Deux moyens ont servi :

- **Hub'eau** (API publique `qualite_eau_potable/resultats_dis`) : interroger une commune et un code de paramètre, pour vérifier une valeur ou une conclusion ARS.
- **Étape de diagnostic temporaire dans une pull request** : un script lit les fichiers pendant le build de validation et imprime les codes, libellés, unités et effectifs. Voir [Exploitation](07-exploitation.md).
