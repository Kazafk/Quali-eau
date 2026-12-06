# 3. Méthode de calcul

[← Accueil](README.md)

Version en vigueur au 2 décembre 2026. La version grand public est la [page méthodologie du site](https://kazafk.github.io/Quali-eau/methodologie.html). La spécification d'origine est archivée (`docs/archive/SPECIFICATION-v1.5.0.md`) ; cette page fait foi avec le code.

## 1. Du prélèvement à la valeur

1. **Par réseau.** Chaque réseau de distribution est noté avec tous les prélèvements qui lui sont rattachés.
2. **Fenêtre.** 365 jours si le réseau compte au moins 4 dates de prélèvement sur 12 mois, sinon 730 jours.
3. **Moyenne pondérée.** Chaque mesure pèse `e^(−λ·âge)`, avec une demi-vie de 180 jours. Une mesure sous la limite de quantification compte pour 0.
4. **Par commune.** La commune reçoit les réseaux que lui attribue `DIS_COM_UDI`. Le **réseau principal** est celui qui a des données et le plus de prélèvements sur 12 mois ; c'est lui que colore la carte. À défaut de données sur ces réseaux, on retient les réseaux prélevés sur place.

## 2. Score Boisson & Santé

`Boisson = 0,55 × Sécurité + 0,25 × Minéraux + 0,20 × Goût`, plafonné au score de sécurité en cas d'alerte sanitaire.

### Sécurité = le plus bas des éléments suivants

| Élément | Barème |
|---|---|
| Bactériologie | 100 si le dernier prélèvement est conforme ; 50 si une non-conformité a été résolue ; 0 sinon |
| Pesticides | 100 sous 0,05 µg/L ; de 100 à 70 jusqu'à 0,5 µg/L de total ; au-delà d'une limite, `50 × limite / valeur` |
| PFAS | 100 sous 0,02 µg/L ; de 90 à 60 jusqu'à 0,1 µg/L ; au-delà, au plus 30 |
| Métaux (plomb, arsenic, cadmium, nickel) | 100 jusqu'à la limite ; au-delà `70 × limite / valeur` |
| Nitrates et nitrites | 100 jusqu'à la limite ; au-delà `50 × limite / valeur` |
| Trihalométhanes, bromates | Au-delà de la limite, `50 × limite / valeur` |
| **Note de précaution** | Pour chaque polluant à repère : 100 jusqu'au repère, puis baisse linéaire jusqu'à 60 à la limite réglementaire |

### Minéraux

`0,70 × nitrates + 0,15 × chlorures + 0,15 × sulfates`. Les nitrates valent 100 sous 10 mg/L, 85 sous 25, 65 sous 40, 40 jusqu'à 50, puis 0. Ils pèsent donc deux fois dans le score : ici et dans la sécurité.

### Goût

`0,60 × chlore libre + 0,40 × turbidité`, par paliers.

## 3. Alerte sanitaire

Dépassement d'une limite réglementaire, sur la moyenne pondérée. Elle plafonne le score et s'affiche avec son motif.

| Paramètre | Seuil d'alerte |
|---|---|
| Bactériologie | Dernier prélèvement non conforme, non résolu |
| Nitrates | > 50 mg/L |
| Nitrites | > 0,1 mg/L (plus strict que la limite au robinet de 0,5 mg/L) |
| Plomb, arsenic | > 10 µg/L |
| Cadmium | > 5 µg/L |
| Pesticide ou métabolite pertinent | > 0,1 µg/L par molécule |
| Total des pesticides | > 0,5 µg/L |
| PFAS (somme de 20) | > 0,1 µg/L |
| Trihalométhanes | > 100 µg/L |
| Bromates | > 10 µg/L |

**Exception plomb.** Un seul dépassement de plomb sur la période ne déclenche pas l'alerte : il est sorti du calcul et affiché comme **alerte localisée** (valeur, date, réseau). À partir de deux dépassements, l'alerte s'applique.

**Métabolites non pertinents** (chlorothalonil R471811, métazachlore ESA et OXA) : évalués par rapport à leur valeur indicative de 0,9 µg/L, jamais d'alerte.

## 4. Vigilance (principe de précaution)

Eau conforme, mais au-dessus d'un repère tiré de la littérature. Elle abaisse le score de sécurité sans déclencher d'alerte. Les repères et leurs sources sont dans le [référentiel](04-referentiel-polluants.md).

- **Simple** : au-dessus du repère. Repliée sur la fiche.
- **Renforcée** : au moins à mi-chemin entre le repère et la limite. Détaillée sur la fiche avec son constat et sa source.

Un polluant déjà en alerte n'est pas répété en vigilance. Un statut « signal à surveiller » n'a aucun effet sur le score.

## 5. Historique sur 2 ans

Les scores portent sur la période récente : une eau qui a dépassé une limite puis a été traitée retrouve un bon score. L'historique redonne la mémoire. Pour chaque paramètre soumis à un seuil d'alerte, il relit les mesures individuelles des 730 derniers jours et, s'il y a eu au moins un dépassement, affiche : le nombre de mesures concernées, la période, la valeur maximale, la dernière mesure, et si l'alerte est encore en cours ou si la valeur est revenue sous le seuil.

- Paramètres suivis : bactériologie, nitrates, nitrites, arsenic, cadmium, PFAS, total des pesticides, molécules de pesticides, trihalométhanes, bromates.
- Exclus : le plomb (traité par les alertes localisées) et les métabolites non pertinents (pas de limite de qualité).
- **Effet sur le score (« mémoire »).** Un dépassement revenu sous le seuil retire encore des points de sécurité : `pénalité = 30 × persistance × (1 − ancienneté / 730 jours)`, retranchée de la note de sécurité (elle s'ajoute donc à une éventuelle vigilance). La persistance vaut `min(1, 2 × part des mesures en dépassement)` ; l'ancienneté est celle du dernier dépassement. Au plus 30 points de sécurité juste après un dépassement persistant (16,5 points sur la note Boisson), 3 points au plus pour une mesure isolée sur vingt, plus rien au bout de 24 mois. Jamais d'alerte ; pas de cumul avec une alerte en cours, ni avec la règle bactériologique « incident résolu » (note 50) quand elle s'applique déjà. La fiche affiche les points retirés et la date d'effacement.

Exemple réel, réseau de Ternay : PFAS au-dessus de 0,1 µg/L jusqu'en octobre 2025, puis retour sous la limite après la mise en service d'un traitement sur charbons actifs.

## 5 bis. Carte par polluant (vue nationale)

Module `pipeline/vue_nationale.py`. Chaque fiche porte `exposition` : pour chaque polluant recherché, un niveau et la teneur moyenne de la période.

| Niveau | Sens | Origine dans la fiche |
|---|---|---|
| 5 | Alerte en cours | motif de `diagnostic_sanitaire` (ou historique `en_cours`) |
| 4 | Dépassement il y a moins de 2 ans | `historique` au statut `passe` ; plomb : alerte localisée |
| 3 | Vigilance renforcée | `vigilance`, niveau `renforcee` |
| 2 | Vigilance | `vigilance`, niveau `simple` |
| 1 | Recherché, sans signal | valeur disponible sur la période |
| absent | Non recherché | aucune mesure |

- Douze thèmes : PFAS, pesticides (total, molécules, métabolites), nitrates, trihalométhanes, bromates, arsenic, plomb, cadmium, manganèse, nitrites, turbidité, bactériologie.
- Le niveau est dérivé de la fiche : la carte ne peut pas contredire une fiche.
- Sorties : `data/polluants/index.json` (décompte national par niveau, limite et repère de chaque thème) et `data/polluants/{id}.json` (commune → `[niveau, valeur]`, chargé à la demande).
- Site : menu « Par polluant », légende avec décompte, liste des 100 communes les plus exposées ; lien direct `?polluant=pfas`.
- Limites : réseau principal seulement ; liste triée par teneur et non par population.

## 5 ter. Composition et détail des mesures

Module `pipeline/detail_mesures.py`. Un fichier par réseau scoré, `data/mesures/{code_reseau}.json`, chargé quand le lecteur ouvre « Composition et toutes les mesures (24 mois) » au bas de la fiche.

- **Paramètres des scores** (`CODES_CONSOMMES`) : toutes les mesures des 24 derniers mois.
- **Paramètres de composition** (`CODES_COMPOSITION`, sans effet sur les scores) : alcalinité TAC `1347`, calcium `1374`, magnésium `1372`, sodium `1375`, potassium `1367`, hydrogénocarbonates `1327`, fluorures `7073`, conductivité à 25 °C `1303`, ammonium `1335`, aluminium `1370`, carbone organique total `1841`. Codes, unités, limite (fluorures 1,5 mg/L) et références de qualité lus dans `DIS_RESULT_2026`.
- Trois groupes à l'affichage : composition de l'eau, polluants et substances indésirables, traitement et aspect.
- **Composition moyenne sur 12 mois** (calculée dans le navigateur) : moyenne simple des mesures des 12 mois précédant la mesure la plus récente du réseau ; une mesure non détectée compte pour 0. Type d'eau d'après la dureté moyenne : très douce < 8 °f, douce 8–15, moyennement dure 15–25, dure 25–35, très dure > 35 (paliers du score « Dureté & calcaire »).
- Chaque paramètre porte son seuil d'alerte (celui qui déclenche l'alerte du site) et son repère de précaution : la fiche signale chaque mesure qui les dépasse. Une référence de qualité est affichée sans signalement.
- Format compact : dates en jours depuis `base`, mesure `[jours, valeur]` suivie de `1` si elle est sous la limite de quantification.
- Limites : la moyenne de composition n'est pas la moyenne pondérée des scores ; l'équilibre calcocarbonique (qualitatif), la température et les analyses non listées ne sont pas repris.

## 6. Score Cosmétique & Lavage

`0,45 × dureté + 0,25 × chlore total + 0,15 × pH + 0,15 × dépôts métalliques` (le plus bas de cuivre, fer, manganèse). La dureté vaut 100 entre 8 et 15 °f, puis baisse.

## 7. Recommandations

| Recommandation | Déclenchement |
|---|---|
| Alerte bactériologique | Non-conformité active |
| Filtration | Total pesticides > 0,05 µg/L, molécule > 0,1 µg/L ou PFAS > 0,02 µg/L |
| Précaution nourrissons | Nitrates > 25 mg/L ; devis d'osmoseur seulement au-delà de 40 mg/L |
| Alerte nitrites | > 0,1 mg/L |
| Adoucisseur | Dureté > 25 °f, avec le conseil de garder un robinet non adouci pour la boisson |
| Pommeau filtrant | Chlore total > 0,50 mg/L |
| Carafe (laisser reposer) | Chlore libre > 0,30 mg/L |
| Traces métalliques | Fer > 200 µg/L ou cuivre > 0,5 mg/L |

## 8. Classes

A : 80 à 100 · B : 60 à 79 · C : 40 à 59 · D : 20 à 39 · E : 0 à 19.

## 9. Données partielles

Un sous-score absent est ignoré et les poids restants sont renormalisés. La fiche porte `donnees_partielles`. Une commune sans aucune mesure exploitable est « indisponible ».
