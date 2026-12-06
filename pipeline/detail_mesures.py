"""Détail des mesures connues, réseau par réseau : toutes les mesures des 24
derniers mois pour les paramètres que le site exploite, plus la composition
de l'eau (calcium, magnésium, alcalinité...), afin que chacun puisse vérifier
d'où viennent un score, une alerte ou une vigilance, et connaître son eau.

Un fichier par réseau (`data/mesures/{code_reseau}.json`), chargé à la demande
par la fiche : une commune desservie par trois réseaux n'embarque rien tant que
le lecteur n'ouvre pas le détail.

Format compact (près de dix millions de mesures) :
    {"base": "2024-12-06",
     "parametres": [{"code", "nom", "unite", "groupe", "limite", "repere", "reference",
                     "mesures": [[672, 0.035], [300, 0.002, 1], ...]}],
     "bacteriologie": [[672, 1], ...]}
- une date est un nombre de jours depuis `base` ;
- une mesure est [jours, valeur], suivie de 1 si elle est sous la limite de quantification ;
- une conclusion bactériologique est [jours, 1 si conforme sinon 0] ;
- les mesures sont triées de la plus récente à la plus ancienne.
"""
import json
import os
from datetime import timedelta

from pipeline.precaution import PAR_ID

# (code SANDRE, nom affiché, unité, groupe, id du référentiel de précaution ou None).
# L'ordre est celui de l'affichage. Codes, unités et références de qualité des
# paramètres de composition : lus dans DIS_RESULT_2026 (libminparametre, refqual).
_PARAMETRES = [
    ("1345", "Dureté (TH)", "°f", "composition", "durete"),
    ("1347", "Alcalinité (TAC)", "°f", "composition", None),
    ("1374", "Calcium", "mg/L", "composition", None),
    ("1372", "Magnésium", "mg/L", "composition", None),
    ("1375", "Sodium", "mg/L", "composition", None),
    ("1367", "Potassium", "mg/L", "composition", None),
    ("1327", "Hydrogénocarbonates (bicarbonates)", "mg/L", "composition", None),
    ("1337", "Chlorures", "mg/L", "composition", "chlorures"),
    ("1338", "Sulfates", "mg/L", "composition", "sulfates"),
    ("7073", "Fluorures", "mg/L", "composition", None),
    ("1303", "Conductivité à 25 °C", "µS/cm", "composition", None),
    ("1302", "pH", "", "composition", "ph"),
    ("8847", "PFAS (somme de 20 substances)", "µg/L", "polluants", "pfas"),
    ("6276", "Total des pesticides", "µg/L", "polluants", None),
    ("8865", "Chlorothalonil R471811", "µg/L", "polluants", "chlorothalonil_r471811"),
    ("1340", "Nitrates", "mg/L", "polluants", "nitrates"),
    ("1339", "Nitrites", "mg/L", "polluants", "nitrites"),
    ("1335", "Ammonium", "mg/L", "polluants", None),
    ("2036", "Trihalométhanes (4 substances)", "µg/L", "polluants", "trihalomethanes"),
    ("1751", "Bromates", "µg/L", "polluants", "bromates"),
    ("1369", "Arsenic", "µg/L", "polluants", "arsenic"),
    ("1382", "Plomb", "µg/L", "polluants", "plomb"),
    ("1388", "Cadmium", "µg/L", "polluants", "cadmium"),
    ("1386", "Nickel", "µg/L", "polluants", "nickel"),
    ("1394", "Manganèse", "µg/L", "polluants", "manganese"),
    ("1370", "Aluminium", "µg/L", "polluants", None),
    ("1392", "Cuivre", "mg/L", "polluants", "cuivre"),
    ("1393", "Fer", "µg/L", "polluants", "fer"),
    ("1295", "Turbidité", "NFU", "traitement", "turbidite"),
    ("1398", "Chlore libre", "mg/L", "traitement", None),
    ("1399", "Chlore total", "mg/L", "traitement", None),
    ("1841", "Carbone organique total", "mg/L", "traitement", None),
]
# Paramètres exportés pour le seul détail des mesures : aucun effet sur les scores.
CODES_COMPOSITION = {"1347", "1374", "1372", "1375", "1367", "1327", "7073", "1303", "1335", "1370", "1841"}
_LIMITES_HORS_REFERENTIEL = {"6276": 0.5, "7073": 1.5}
# Références de qualité (indicateurs de fonctionnement, pas des limites sanitaires) :
# affichées telles quelles, sans signaler les mesures qui s'en écartent.
_REFERENCES_QUALITE = {
    "1375": "référence de qualité : 200 mg/L au plus",
    "1303": "référence de qualité : entre 200 et 1 100 µS/cm",
    "1335": "référence de qualité : 0,1 mg/L au plus",
    "1370": "référence de qualité : 200 µg/L au plus",
    "1841": "référence de qualité : 2 mg/L au plus",
}
GROUPES = {"composition": "Composition de l'eau", "polluants": "Polluants et substances indésirables",
           "traitement": "Traitement et aspect"}


def catalogue_parametres(noms_pesticides: dict, codes_pesticides, metabolites_non_pertinents: dict,
                         limite_pesticide: float, seuils_alerte: dict | None = None) -> list:
    """Liste ordonnée des paramètres affichables, en dictionnaires
    {code, nom, unite, groupe, limite, repere, reference}.
    `seuils_alerte` (code -> seuil) prime sur le référentiel : le détail doit
    signaler un dépassement exactement là où le site déclenche une alerte
    (nitrites : 0,1 mg/L, et non la limite « réseau » du référentiel)."""
    seuils_alerte = seuils_alerte or {}
    catalogue = []
    vus = set()
    for code, nom, unite, groupe, ident in _PARAMETRES:
        polluant = PAR_ID.get(ident) if ident else None
        limite = polluant.get("limite_reglementaire") if polluant else _LIMITES_HORS_REFERENTIEL.get(code)
        catalogue.append({
            "code": code, "nom": nom, "unite": unite, "groupe": groupe,
            "limite": seuils_alerte.get(code, limite),
            "repere": polluant.get("repere_precaution") if polluant else None,
            "reference": _REFERENCES_QUALITE.get(code),
        })
        vus.add(code)
    for code in sorted(set(codes_pesticides) | set(metabolites_non_pertinents)):
        if code in vus:
            continue
        catalogue.append({
            "code": code, "nom": noms_pesticides.get(code, f"Pesticide (code SANDRE {code})"), "unite": "µg/L",
            "groupe": "polluants", "limite": metabolites_non_pertinents.get(code, limite_pesticide),
            "repere": None, "reference": None,
        })
    return catalogue


def _nombre(valeur: float):
    """4 chiffres significatifs : assez pour 0,0021 µg/L, sans bruit binaire.
    Un entier reste un entier (353 et non 353.0) pour alléger les fichiers."""
    arrondi = float(f"{valeur:.4g}")
    return int(arrondi) if arrondi == int(arrondi) else arrondi


def detail_reseau(mesures_par_parametre: dict, conclusions_bacterio: list, catalogue: list, date_base) -> dict:
    def jours(d):
        return (d - date_base).days

    parametres = []
    for parametre in catalogue:
        mesures = mesures_par_parametre.get(parametre["code"])
        if not mesures:
            continue
        lignes = sorted(
            ([jours(m.date_prelevement), _nombre(m.valeur)] + ([1] if m.sous_lq else []) for m in mesures),
            key=lambda ligne: ligne[0], reverse=True,
        )
        parametres.append({**parametre, "mesures": lignes})
    bacteriologie = sorted(
        ([jours(c.date_prelevement), 1 if c.conforme else 0] for c in conclusions_bacterio),
        key=lambda ligne: ligne[0], reverse=True,
    )
    return {"base": date_base.isoformat(), "parametres": parametres, "bacteriologie": bacteriologie}


def ecrire_detail_mesures(detail_par_reseau: dict, catalogue: list, output_dir: str, fenetre_jours: int,
                          date_reference) -> dict:
    """`detail_par_reseau` : code_reseau -> (mesures_par_parametre, conclusions_bacterio).
    Écrit un fichier par réseau et retourne des compteurs (pour la synthèse du build)."""
    dossier = os.path.join(output_dir, "mesures")
    os.makedirs(dossier, exist_ok=True)
    date_base = date_reference - timedelta(days=fenetre_jours)
    nb_fichiers = nb_mesures = octets = 0
    for code_reseau, (mesures, conclusions) in detail_par_reseau.items():
        conclusions = [c for c in conclusions if 0 <= (date_reference - c.date_prelevement).days <= fenetre_jours]
        detail = detail_reseau(mesures, conclusions, catalogue, date_base)
        if not detail["parametres"] and not detail["bacteriologie"]:
            continue
        texte = json.dumps(detail, ensure_ascii=False, separators=(",", ":"))
        with open(os.path.join(dossier, f"{code_reseau}.json"), "w", encoding="utf-8") as f:
            f.write(texte)
        nb_fichiers += 1
        nb_mesures += sum(len(p["mesures"]) for p in detail["parametres"])
        octets += len(texte.encode("utf-8"))
    bilan = {"nb_reseaux": nb_fichiers, "nb_mesures": nb_mesures, "octets": octets}
    with open(os.path.join(dossier, "index.json"), "w", encoding="utf-8") as f:
        json.dump(bilan, f)
    return bilan
