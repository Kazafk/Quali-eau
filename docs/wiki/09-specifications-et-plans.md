# 9. Spécifications et plans

[← Accueil](README.md)

Index de tous les documents de conception du dépôt. La colonne « État » compare chaque document au code au 2 décembre 2026.

## Spécification générale

| Document | Contenu | État |
|---|---|---|
| [`docs/archive/SPECIFICATION-v1.5.0.md`](../archive/SPECIFICATION-v1.5.0.md) | Vision, sources de données, algorithmes de scoring, recommandations, architecture, UX, roadmap, changelog (v1.5.0 du 05/08/2026) | **Archivée le 03/12/2026, partiellement périmée.** Conservée pour les renvois « § » du code. Ne décrit pas le calcul par réseau tel qu'implémenté, la vigilance, les paramètres ajoutés ni le déploiement actuel. Pour la méthode en vigueur : [page 3](03-methode-de-calcul.md) |
| [`README.md`](../../README.md) | Présentation, scoring, architecture, structure du dépôt | À jour sur l'essentiel |
| [`docs/veille-scientifique.md`](../veille-scientifique.md) | Procédure de revue d'un polluant | À jour |

## Spécifications de conception (août 2026)

| Document | Objet | État |
|---|---|---|
| [Carte nationale](../superpowers/specs/2026-08-06-carte-nationale-design.md) | Socle du site statique : carte des communes colorée par score | Implémentée |
| [Fiche communale](../superpowers/specs/2026-08-06-fiche-communale-design.md) | Panneau de détail au clic sur une commune | Implémentée, étendue depuis (réseaux, motifs, vigilance) |
| [Recherche et géolocalisation](../superpowers/specs/2026-08-06-recherche-geolocalisation-design.md) | Recherche par nom et « autour de moi » via geo.api.gouv.fr | Implémentée |
| [Page méthodologie](../superpowers/specs/2026-08-06-page-methodologie-design.md) | Page statique expliquant les scores | Implémentée, étendue depuis (réseaux, veille scientifique) |
| [Diagnostic transparent](../superpowers/specs/2026-08-06-diagnostic-transparent-design.md) | Expliquer chaque score : motifs du veto et 19 indicateurs détaillés | **Partielle** : les motifs du veto sont faits (`diagnostic_sanitaire`), pas les 19 indicateurs |
| [Module café / thé SCA](../superpowers/specs/2026-08-06-module-sca-design.md) | Indice spécialisé pour le café et le thé (TDS, calcium, alcalinité) | **Non implémenté** |
| [Deep linking et infobulle](../superpowers/specs/2026-08-06-deep-linking-tooltip-design.md) | Lien direct vers une commune ; infobulle au survol | Lien direct en place ; infobulle à confirmer |

## Plans d'implémentation (août 2026)

Plans détaillés tâche par tâche, conservés pour l'historique. Tous exécutés.

| Document | Objet |
|---|---|
| [Moteur de scoring](../superpowers/plans/2026-08-04-moteur-scoring.md) | Barèmes, veto, recommandations |
| [Pipeline d'ingestion](../superpowers/plans/2026-08-05-pipeline-ingestion.md) | Lecture des fichiers DIS |
| [Données réelles](../superpowers/plans/2026-08-05-donnees-reelles.md) | Passage du pipeline sur les exports complets |
| [Carte nationale — socle](../superpowers/plans/2026-08-06-carte-nationale-socle.md) | Site statique et carte |
| [Fiche communale](../superpowers/plans/2026-08-06-fiche-communale.md) | Panneau de détail |
| [Recherche et géolocalisation](../superpowers/plans/2026-08-06-recherche-geolocalisation.md) | Recherche de commune |
| [Page méthodologie](../superpowers/plans/2026-08-06-page-methodologie.md) | Page d'explication |

## Études

Les études scientifiques utilisées sont listées par polluant, avec leur DOI, dans le [référentiel](04-referentiel-polluants.md). Elles viennent de revues de littérature menées les 1er et 2 décembre 2026 (recherche Consensus). Limites de ces revues :

- La plupart des études sont observationnelles : associations, pas causalité démontrée.
- Les requêtes ciblaient surtout les effets sous les limites réglementaires, ce qui sur-représente les études qui en trouvent.
- Les dix derniers paramètres n'ont eu qu'une requête chacun au lieu des deux prévues par la procédure.
- Pour les bromates, les références sont listées mais le constat reste à rédiger.

## Changements de décembre 2026 non couverts par une spécification

Ces évolutions n'ont pas de document de conception dédié ; leur référence est le [journal des décisions](05-journal-des-decisions.md) et la description des pull requests #2 à #9.
