# 1. Vue d'ensemble

[← Accueil](README.md)

## Ce que fait Quali'eau

Quali'eau note la qualité de l'eau du robinet de chaque commune française à partir des résultats du contrôle sanitaire (données publiques SISE-Eaux, publiées sur data.gouv.fr). Deux scores de 0 à 100, classés de A à E :

- **Boisson & Santé** : sécurité sanitaire, minéraux, goût.
- **Cosmétique & Lavage** : dureté, chlore, pH, dépôts métalliques.

Chaque fiche communale affiche aussi :

- une **alerte sanitaire** quand une limite réglementaire est dépassée, avec le paramètre, la valeur et la limite ;
- une **vigilance** quand l'eau est conforme mais au-dessus d'un repère de précaution tiré de la littérature scientifique ;
- un **historique sur 2 ans** des dépassements, y compris ceux qui ont été résolus depuis ;
- une **alerte localisée** pour un dépassement isolé de plomb ;
- des **recommandations** (filtration, adoucisseur, précautions nourrissons) ;
- le détail par **réseau de distribution** quand la commune en a plusieurs.

## Architecture

Site 100 % statique, sans serveur ni base de données.

```
data.gouv.fr (ZIP annuels DIS)
        │  pipeline/download_data.py
        ▼
fichiers DIS_PLV / DIS_RESULT / DIS_COM_UDI
        │  pipeline/compute_scores.py   (un score par réseau, puis par commune)
        ▼
public/data/  (index.json, carte_scores.json, referentiel_polluants.json, communes/{code}.json, polluants/index.json, polluants/{id}.json, mesures/{code_reseau}.json)
        │  pipeline/check_output.py     (garde-fou + synthèse)
        ▼
GitHub Pages  (index.html, map.js, panel.js, methodologie.html)
```

- **Pipeline** : Python, sans dépendance lourde. Lit les fichiers en flux, calcule, écrit ~35 000 fiches JSON.
- **Site** : JavaScript sans framework, carte MapLibre GL. La carte charge `carte_scores.json` ; une fiche communale est chargée au clic.
- **Données générées** : jamais versionnées. Elles sont produites puis publiées par le workflow GitHub Actions.
- **Géométries** : fond de carte des communes fourni par un dépôt tiers, joint côté navigateur.

## Modules du pipeline

| Fichier | Rôle |
|---|---|
| `pipeline/download_data.py` | Télécharge les ZIP annuels utiles à la fenêtre de calcul |
| `pipeline/vue_nationale.py` | Niveau d'exposition par polluant et fichiers `data/polluants/` de la carte nationale |
| `pipeline/detail_mesures.py` | Détail des mesures par réseau (`data/mesures/{code_reseau}.json`), chargé à la demande par la fiche |
| `pipeline/dis_parser.py` | Lit prélèvements, résultats et référentiel commune ↔ réseau |
| `pipeline/aggregation.py` | Moyenne pondérée dans le temps, valeurs sous la limite de quantification |
| `pipeline/scoring.py` | Barèmes des sous-scores et condition de veto |
| `pipeline/precaution.py` | Référentiel des polluants, repères de précaution, calcul de la vigilance |
| `pipeline/historique.py` | Historique des dépassements sur 24 mois |
| `pipeline/recommendations.py`, `cost_estimate.py` | Recommandations et estimations de coût |
| `pipeline/compute_scores.py` | Orchestration : fiche par réseau, assemblage par commune, écriture des JSON |
| `pipeline/check_output.py` | Refuse de publier un jeu cassé ; imprime la synthèse nationale |
| `pipeline/generer_wiki.py` | Génère la page 4 de ce wiki |

## Contrat d'une fiche communale

`public/data/communes/{code_insee}.json` — le niveau racine porte le réseau principal.

| Champ | Contenu |
|---|---|
| `statut_donnees` | `complet` ou `indisponible` |
| `exposition` | Par polluant recherché : `niveau` (1 à 5) et `valeur` moyenne ; alimente la carte par polluant |
| `scores.boisson`, `scores.cosmetique` | Score, sous-scores, `veto_sanitaire` |
| `diagnostic_sanitaire` | `veto_actif` et `motifs[]` (paramètre, valeur, limite, message) |
| `vigilance[]` | Paramètre, valeur, repère, `niveau` (`simple` ou `renforcee`), constat, source |
| `historique[]` | Paramètres ayant dépassé leur seuil d'alerte sur 24 mois : nombre de mesures, période, maximum, dernière mesure, `statut` (`passe` ou `en_cours`), `penalite_score` et `fin_penalite` (les points réellement perdus sur la note Boisson sont dans `scores.boisson.points_memoire`) |
| `alertes_localisees[]` | Dépassement isolé de plomb : valeur, date, réseau |
| `recommandations[]` | Type, texte, estimation de coût éventuelle |
| `reseau_principal`, `reseaux[]` | Réseaux de la commune ; les réseaux secondaires embarquent leurs propres scores |
