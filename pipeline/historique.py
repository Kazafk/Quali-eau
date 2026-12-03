"""Historique des dépassements sur 24 mois.

Les scores sont calculés sur les 12 derniers mois (ou 24 si les analyses sont
rares) avec une moyenne qui favorise les mesures récentes. Conséquence : une
commune qui a dépassé une limite pendant des mois, puis dont l'eau a été
traitée, s'affiche comme n'importe quelle autre. Ce module redonne la mémoire :
pour chaque paramètre soumis à un seuil d'alerte, il relit les mesures
individuelles des 730 derniers jours et signale les dépassements passés.

Purement informatif : l'historique ne modifie ni les scores ni les alertes.
Le plomb en est exclu : ses dépassements isolés ont leur propre traitement
(alertes localisées), car ils reflètent le plus souvent l'immeuble prélevé.
"""
from datetime import date

FENETRE_HISTORIQUE_JOURS = 730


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
