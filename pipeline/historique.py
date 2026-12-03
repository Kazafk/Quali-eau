"""Historique des dépassements sur 24 mois.

Les scores sont calculés sur les 12 derniers mois (ou 24 si les analyses sont
rares) avec une moyenne qui favorise les mesures récentes. Conséquence : une
commune qui a dépassé une limite pendant des mois, puis dont l'eau a été
traitée, s'affiche comme n'importe quelle autre. Ce module redonne la mémoire :
pour chaque paramètre soumis à un seuil d'alerte, il relit les mesures
individuelles des 730 derniers jours et signale les dépassements passés.

Il pèse aussi sur le score (« mémoire ») : un dépassement revenu sous le seuil
retire des points de sécurité, de moins en moins à mesure qu'il s'éloigne, et
plus rien au bout de 24 mois (voir `penalite_memoire`). Il ne déclenche jamais
d'alerte. Le plomb en est exclu : ses dépassements isolés ont leur propre traitement
(alertes localisées), car ils reflètent le plus souvent l'immeuble prélevé.
"""
from datetime import date

FENETRE_HISTORIQUE_JOURS = 730

# Pénalité « mémoire » sur le score de sécurité pour un dépassement passé.
#   pénalité = 30 × persistance × (1 − ancienneté / 730 jours)
# - retranchée de la note de sécurité (un simple plafond disparaissait derrière
#   la note de précaution : 844 communes touchées, 2,5 points en moyenne) ;
# - 30 points au plus, soit 16,5 points sur la note Boisson ;
# - persistance = min(1, 2 × part des mesures en dépassement sur 24 mois) :
#   pleine dès qu'une mesure sur deux a dépassé, faible pour un dépassement
#   isolé (1 mesure sur 20 -> 3 points au plus) ;
# - décroissance linéaire avec l'ancienneté du DERNIER dépassement, nulle à 730 jours.
PENALITE_MEMOIRE_MAX = 30.0


def penalite_memoire(nb_depassements: int, nb_mesures: int, jours_depuis_dernier: int) -> float:
    if nb_mesures <= 0 or nb_depassements <= 0:
        return 0.0
    persistance = min(1.0, 2.0 * nb_depassements / nb_mesures)
    recence = max(0.0, 1.0 - jours_depuis_dernier / FENETRE_HISTORIQUE_JOURS)
    return PENALITE_MEMOIRE_MAX * persistance * recence


def appliquer_memoire(entrees: list, date_reference: date, bacterio_deja_penalisee: bool = False,
                      alerte_en_cours: bool = False) -> float | None:
    """Renseigne `penalite_score` et `fin_penalite` sur chaque entrée revenue
    sous le seuil, et retourne la note de sécurité « mémoire » (100 − la plus
    forte pénalité), ou None s'il n'y a rien à retenir. Une entrée encore en
    alerte n'est pas pénalisée ici : le veto s'en charge déjà. Idem pour la
    bactériologie quand la règle « incident résolu » (note 50) s'applique déjà,
    et pour toute la fiche quand une alerte sanitaire est en cours (elle domine)."""
    from datetime import timedelta
    penalites = []
    for e in entrees:
        if (alerte_en_cours or e["statut"] != "passe"
                or (bacterio_deja_penalisee and e["code_sandre"] is None)):
            e["penalite_score"] = 0
            continue
        p = penalite_memoire(e["nb_depassements"], e["nb_mesures"], e["jours_depuis_dernier_depassement"])
        e["penalite_score"] = round(p, 1)
        e["fin_penalite"] = (date.fromisoformat(e["dernier_depassement"])
                             + timedelta(days=FENETRE_HISTORIQUE_JOURS)).isoformat()
        penalites.append(p)
    return (100.0 - max(penalites)) if penalites else None


def _fr(valeur: float) -> str:
    return f"{valeur:.3g}".replace(".", ",")


def _jour(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def historique_parametre(mesures: list, nom: str, code: str, unite: str, limite: float,
                         date_reference: date, en_alerte: bool) -> dict | None:
    """Historique d'un paramètre chiffré. None s'il n'a jamais dépassé son
    seuil d'alerte sur la période. Un dépassement est une mesure quantifiée
    strictement supérieure au seuil (même comparaison que le veto)."""
    periode = sorted(
        (m for m in mesures if 0 <= (date_reference - m.date_prelevement).days <= FENETRE_HISTORIQUE_JOURS),
        key=lambda m: m.date_prelevement,
    )
    depassements = [m for m in periode if not m.sous_lq and m.valeur > limite]
    if not depassements:
        return None
    maximum = max(depassements, key=lambda m: m.valeur)
    derniere = periode[-1]
    dernier_depassement = depassements[-1].date_prelevement
    derniere_txt = (f"sous le seuil de quantification ({_jour(derniere.date_prelevement)})" if derniere.sous_lq
                    else f"{_fr(derniere.valeur)} {unite} le {_jour(derniere.date_prelevement)}")
    if len(depassements) == 1:
        constat = f"1 mesure sur {len(periode)} au-dessus de {_fr(limite)} {unite}, le {_jour(dernier_depassement)}"
    else:
        constat = (f"{len(depassements)} mesures sur {len(periode)} au-dessus de {_fr(limite)} {unite}, "
                   f"du {_jour(depassements[0].date_prelevement)} au {_jour(dernier_depassement)}")
    return {
        "parametre": nom, "code_sandre": code, "unite": unite, "seuil_alerte": limite,
        "nb_mesures": len(periode), "nb_depassements": len(depassements),
        "premier_depassement": depassements[0].date_prelevement.isoformat(),
        "dernier_depassement": dernier_depassement.isoformat(),
        "valeur_max": maximum.valeur, "date_valeur_max": maximum.date_prelevement.isoformat(),
        "derniere_valeur": None if derniere.sous_lq else derniere.valeur,
        "date_derniere_mesure": derniere.date_prelevement.isoformat(),
        "jours_depuis_dernier_depassement": (date_reference - dernier_depassement).days,
        "statut": "en_cours" if en_alerte else "passe",
        "message": f"{nom} : {constat} (maximum {_fr(maximum.valeur)} {unite} le "
                   f"{_jour(maximum.date_prelevement)}). Dernière mesure : {derniere_txt}.",
    }


def historique_bacteriologie(conclusions: list, date_reference: date, en_alerte: bool) -> dict | None:
    """Historique des prélèvements bactériologiques non conformes."""
    periode = sorted(
        (c for c in conclusions if 0 <= (date_reference - c.date_prelevement).days <= FENETRE_HISTORIQUE_JOURS),
        key=lambda c: c.date_prelevement,
    )
    non_conformes = [c for c in periode if not c.conforme]
    if not non_conformes:
        return None
    dernier = non_conformes[-1].date_prelevement
    if len(non_conformes) == 1:
        constat = f"1 prélèvement non conforme sur {len(periode)}, le {_jour(dernier)}"
    else:
        constat = (f"{len(non_conformes)} prélèvements non conformes sur {len(periode)}, "
                   f"du {_jour(non_conformes[0].date_prelevement)} au {_jour(dernier)}")
    etat = "conforme" if periode[-1].conforme else "non conforme"
    return {
        "parametre": "Bactériologie", "code_sandre": None, "unite": None, "seuil_alerte": None,
        "nb_mesures": len(periode), "nb_depassements": len(non_conformes),
        "premier_depassement": non_conformes[0].date_prelevement.isoformat(),
        "dernier_depassement": dernier.isoformat(),
        "valeur_max": None, "date_valeur_max": None, "derniere_valeur": None,
        "date_derniere_mesure": periode[-1].date_prelevement.isoformat(),
        "jours_depuis_dernier_depassement": (date_reference - dernier).days,
        "statut": "en_cours" if en_alerte else "passe",
        "message": f"Bactériologie : {constat}. Dernier prélèvement : {etat} "
                   f"({_jour(periode[-1].date_prelevement)}).",
    }


def construire_historique(mesures_par_parametre: dict, conclusions_bacterio: list, parametres: list,
                          date_reference: date, codes_en_alerte: set, bact_en_alerte: bool) -> list:
    """`parametres` : liste de (code, nom, unité, seuil d'alerte). Retourne les
    entrées des paramètres ayant dépassé leur seuil sur 24 mois : celles encore
    en alerte d'abord, puis les plus récentes."""
    entrees = []
    bact = historique_bacteriologie(conclusions_bacterio, date_reference, bact_en_alerte)
    if bact:
        entrees.append(bact)
    for code, nom, unite, limite in parametres:
        entree = historique_parametre(mesures_par_parametre.get(code, []), nom, code, unite, limite,
                                      date_reference, code in codes_en_alerte)
        if entree:
            entrees.append(entree)
    entrees.sort(key=lambda e: (e["statut"] != "en_cours", e["jours_depuis_dernier_depassement"]))
    return entrees
