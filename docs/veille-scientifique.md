# Veille scientifique par polluant

Objectif : vérifier, pour chaque polluant noté par Quali'eau, si la recherche
publiée est alignée avec la limite réglementaire, et appliquer le **principe
de précaution** quand elle ne l'est pas.

Le référentiel vit dans `pipeline/precaution.py` (`REFERENTIEL`). Il alimente
le niveau « vigilance » des fiches et le tableau de la page méthodologie
(`data/referentiel_polluants.json`).

## Quand refaire la revue

- Au moins **une fois par an** par polluant. Le workflow affiche un
  avertissement listant les polluants jamais examinés ou dont `date_revue`
  a plus de 365 jours.
- Dès qu'un polluant est ajouté au pipeline.
- Dès qu'un avis d'agence (Anses, EFSA, OMS) change un classement ou une valeur.

## Procédure pour un polluant

1. **Relever la limite réglementaire** en vigueur et ce qu'elle protège
   (effet aigu, effet chronique, seuil analytique, valeur indicative).
2. **Chercher la littérature** (Consensus ou équivalent) avec deux requêtes :
   une sur les effets *sous* la limite, une neutre sur la toxicité du polluant.
   La première seule sur-représente les études qui trouvent un effet.
3. **Privilégier** méta-analyses, revues systématiques et grandes cohortes ;
   noter l'affiliation des auteurs (industrie, agence) et les études qui ne
   confirment pas.
4. **Trancher le statut** :
   - `recherche_plus_severe` : des études solides rapportent des effets sous
     la limite. Le repère de précaution est le niveau le plus bas solidement
     rapporté, **même si d'autres études ne le confirment pas**.
   - `aligne` : la réglementation est au moins aussi stricte que la littérature.
   - `a_surveiller` : la littérature signale un effet, mais sans seuil
     exploitable avec les données disponibles (ou le paramètre n'est pas encore
     suivi). Aucun effet sur le score ; à réexaminer en priorité à la revue suivante.
   - En l'absence de données toxicologiques propres à une substance, la
     précaution s'applique : on retient le seuil le plus strict en usage.
5. **Renseigner l'entrée** : `repere_precaution`, `plafond` (limite
   réglementaire, ou 2 × le repère s'il n'y en a pas), `constat` en une ou deux
   phrases, `sources` (référence + DOI, y compris celles qui ne confirment
   pas), `date_revue`.
6. **Valider sur données réelles** : le build de la pull request affiche la
   part de communes en vigilance par polluant.

## Ce que la vigilance fait et ne fait pas

- Elle abaisse le sous-score de sécurité : 100 au repère, 60 à la limite
  réglementaire.
- Elle ne déclenche **jamais** le veto sanitaire, réservé aux dépassements
  réglementaires.
- Elle s'affiche sur la fiche avec sa source.

## Limites connues

- La plupart des études citées sont observationnelles : associations, pas
  causalité démontrée.
- PFAS : le repère (4 ng/L) vise la somme de 4 PFAS ; il est appliqué à la
  somme des 20, seule disponible — approximation prudente.
- Signaux sans seuil exploitable (`a_surveiller`) : chlore résiduel et
  microbiote, chlorures et pression artérielle, limites des bactéries
  indicatrices.
- Bromates (code SANDRE 1751, limite 10 µg/L) : suivis, avec alerte au-delà
  de la limite. Le constat de la revue et un éventuel repère de précaution
  restent à rédiger.
- La revue du 2026-12-02 des dix derniers paramètres n'a utilisé qu'une
  requête par polluant (au lieu des deux prévues) : à compléter à la prochaine revue.
