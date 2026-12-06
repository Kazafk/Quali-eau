"""Détail des mesures connues, réseau par réseau : toutes les mesures des 24
derniers mois pour les paramètres que le site exploite, afin que chacun puisse
vérifier d'où viennent un score, une alerte ou une vigilance.

Un fichier par réseau (`data/mesures/{code_reseau}.json`), chargé à la demande
par la fiche : une commune desservie par trois réseaux n'embarque rien tant que
le lecteur n'ouvre pas le détail.

Format compact (les gros réseaux ont des milliers de prélèvements) :
    {"parametres": [{"code", "nom", "unite", "limite", "repere",
                     "mesures": [["2026-10-09", 0.035, 0], ...]}],   # 1 = sous la limite de quantification
     "bacteriologie": [["2026-10-09", 1], ...]}                       # 1 = conforme
Les mesures sont triées de la plus récente à la plus ancienne.
"""
import json
import os

from pipeline.precaution import PAR_ID

# code SANDRE -> (nom affiché, unité, id du référentiel de précaution ou None).
# L'ordre est celui de l'affichage : santé d'abord, confort ensuite.
_PARAMETRES = [
    ("8847", "PFAS (somme de 20 substances)", "µg/L", "pfas"),
    ("6276", "Total des pesticides", "µg/L", None),
    ("8865", "Chlorothalonil R471811", "µg/L", "chlorothalonil_r471811"),
    ("1340", "Nitrates", "mg/L", "nitrates"),
    ("1339", "Nitrites", "mg/L", "nitrites"),
    ("2036", "Trihalométhanes (4 substances)", "µg/L", "trihalomethanes"),
    ("1751", "Bromates", "µg/L", "bromates"),
    ("1369", "Arsenic", "µg/L", "arsenic"),
    ("1382", "Plomb", "µg/L", "plomb"),
    ("1388", "Cadmium", "µg/L", "cadmium"),
    ("1386", "Nickel", "µg/L", "nickel"),
    ("1394", "Manganèse", "µg/L", "manganese"),
    ("1295", "Turbidité", "NFU", "turbidite"),
    ("1398", "Chlore libre", "mg/L", None),
    ("1399", "Chlore total", "mg/L", None),
    ("1345", "Dureté (TH)", "°f", "durete"),
    ("1302", "pH", "", "ph"),
    ("1337", "Chlorures", "mg/L", "chlorures"),
    ("1338", "Sulfates", "mg/L", "sulfates"),
    ("1392", "Cuivre", "mg/L", "cuivre"),
    ("1393", "Fer", "µg/L", "fer"),
]
_LIMITES_HORS_REFERENTIEL = {"6276": 0.5}


def catalogue_parametres(noms_pesticides: dict, codes_pesticides, metabolites_non_pertinents: dict,
                         limite_pesticide: float, seuils_alerte: dict | None = None) -> list:
    """Liste ordonnée des paramètres affichables : (code, nom, unité, seuil, repère).
    `seuils_alerte` (code -> seuil) prime sur le référentiel : le détail doit
    signaler un dépassement exactement là où le site déclenche une alerte
    (nitrites : 0,1 mg/L, et non la limite « réseau » du référentiel)."""
    seuils_alerte = seuils_alerte or {}
    catalogue = []
    vus = set()
    for code, nom, unite, ident in _PARAMETRES:
        polluant = PAR_ID.get(ident) if ident else None
        limite = polluant.get("limite_reglementaire") if polluant else _LIMITES_HORS_REFERENTIEL.get(code)
        repere = polluant.get("repere_precaution") if polluant else None
        catalogue.append((code, nom, unite, seuils_alerte.get(code, limite), repere))
        vus.add(code)
    for code in sorted(set(codes_pesticides) | set(metabolites_non_pertinents)):
        if code in vus:
            continue
        nom = noms_pesticides.get(code, f"Pesticide (code SANDRE {code})")
        limite = metabolites_non_pertinents.get(code, limite_pesticide)
        catalogue.append((code, nom, "µg/L", limite, None))
    return catalogue


def _nombre(valeur: float) -> float:
    """4 chiffres significatifs : assez pour 0,0021 µg/L, sans bruit binaire."""
    return float(f"{valeur:.4g}")


def detail_reseau(mesures_par_parametre: dict, conclusions_bacterio: list, catalogue: list) -> dict:
    parametres = []
    for code, nom, unite, limite, repere in catalogue:
        mesures = mesures_par_parametre.get(code)
        if not mesures:
            continue
        lignes = sorted(
            ([m.date_prelevement.isoformat(), _nombre(m.valeur), 1 if m.sous_lq else 0] for m in mesures),
            key=lambda ligne: ligne[0], reverse=True,
        )
        parametres.append({"code": code, "nom": nom, "unite": unite, "limite": limite, "repere": repere,
                           "mesures": lignes})
    bacteriologie = sorted(
        ([c.date_prelevement.isoformat(), 1 if c.conforme else 0] for c in conclusions_bacterio),
        key=lambda ligne: ligne[0], reverse=True,
    )
    return {"parametres": parametres, "bacteriologie": bacteriologie}


def ecrire_detail_mesures(detail_par_reseau: dict, catalogue: list, output_dir: str, fenetre_jours: int,
                          date_reference) -> dict:
    """`detail_par_reseau` : code_reseau -> (mesures_par_parametre, conclusions_bacterio).
    Écrit un fichier par réseau et retourne des compteurs (pour la synthèse du build)."""
    dossier = os.path.join(output_dir, "mesures")
    os.makedirs(dossier, exist_ok=True)
    nb_fichiers = nb_mesures = octets = 0
    for code_reseau, (mesures, conclusions) in detail_par_reseau.items():
        conclusions = [c for c in conclusions if 0 <= (date_reference - c.date_prelevement).days <= fenetre_jours]
        detail = detail_reseau(mesures, conclusions, catalogue)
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
