"""Vue nationale par polluant : pour chaque commune, un niveau d'exposition à
chaque polluant suivi, afin de répondre à « quelles communes sont exposées
aux PFAS ? » sans ouvrir 35 000 fiches.

Le niveau est dérivé de ce que la fiche affiche déjà pour le réseau principal
(alerte, historique, vigilance) : la carte par polluant ne peut donc jamais
contredire une fiche.

    5  alerte en cours          limite réglementaire dépassée en moyenne
    4  dépassement récent       limite dépassée il y a moins de 24 mois, revenue sous le seuil
    3  vigilance renforcée      conforme, au-delà de la mi-distance repère -> limite
    2  vigilance                conforme, au-dessus du repère de précaution
    1  recherché, sans signal
    (absent) non recherché sur la période

« Non recherché » n'est pas « absent » : c'est l'information la plus
importante pour les PFAS, dont le contrôle n'est obligatoire que depuis 2026.
"""
import json
import os
from collections import Counter

from pipeline.precaution import PAR_ID

NIVEAUX = {
    5: "Alerte en cours",
    4: "Dépassement il y a moins de 2 ans",
    3: "Vigilance renforcée",
    2: "Vigilance",
    1: "Recherché, sans signal",
    0: "Non recherché",
}

# id du thème -> nom affiché, unité, limite réglementaire, id(s) du référentiel
# de précaution (repère et vigilance), codes SANDRE des alertes et de l'historique.
# `None` dans `codes` désigne la bactériologie (pas de code SANDRE unique).
THEMES = [
    {"id": "pfas", "nom": "PFAS (somme de 20 substances)", "unite": "µg/L", "limite": 0.1,
     "referentiel": ["pfas"], "codes": {"8847"}},
    {"id": "pesticides", "nom": "Pesticides et métabolites", "unite": "µg/L", "limite": 0.5,
     "referentiel": ["chlorothalonil_r471811", "metazachlore_esa_oxa", "pesticides"], "codes": {"6276"},
     "note": "Valeur affichée : total des pesticides quand il est mesuré, sinon la molécule la plus élevée "
             "(limite 0,1 µg/L par molécule, 0,5 µg/L pour le total)."},
    {"id": "nitrates", "nom": "Nitrates", "unite": "mg/L", "limite": 50.0,
     "referentiel": ["nitrates"], "codes": {"1340"}},
    {"id": "trihalomethanes", "nom": "Trihalométhanes (sous-produits de chloration)", "unite": "µg/L",
     "limite": 100.0, "referentiel": ["trihalomethanes"], "codes": {"2036"}},
    {"id": "bromates", "nom": "Bromates", "unite": "µg/L", "limite": 10.0,
     "referentiel": ["bromates"], "codes": {"1751"}},
    {"id": "arsenic", "nom": "Arsenic", "unite": "µg/L", "limite": 10.0,
     "referentiel": ["arsenic"], "codes": {"1369"}},
    {"id": "plomb", "nom": "Plomb", "unite": "µg/L", "limite": 10.0,
     "referentiel": ["plomb"], "codes": {"1382"},
     "note": "Le plomb vient surtout des canalisations des immeubles : un dépassement isolé ne dit rien "
             "du reste de la commune."},
    {"id": "cadmium", "nom": "Cadmium", "unite": "µg/L", "limite": 5.0,
     "referentiel": ["cadmium"], "codes": {"1388"}},
    {"id": "manganese", "nom": "Manganèse", "unite": "µg/L", "limite": None,
     "referentiel": ["manganese"], "codes": set()},
    {"id": "nitrites", "nom": "Nitrites", "unite": "mg/L", "limite": 0.1,
     "referentiel": ["nitrites"], "codes": {"1339"}},
    {"id": "turbidite", "nom": "Turbidité", "unite": "NFU", "limite": 2.0,
     "referentiel": ["turbidite"], "codes": set()},
    {"id": "bacteriologie", "nom": "Bactériologie", "unite": None, "limite": None,
     "referentiel": ["bacteriologie"], "codes": {None}},
]
PAR_THEME = {t["id"]: t for t in THEMES}


def codes_theme(theme: dict, codes_pesticides=()) -> set:
    if theme["id"] == "pesticides":
        return theme["codes"] | set(codes_pesticides)
    return theme["codes"]


def evaluer_exposition(valeurs: dict, motifs: list, vigilance: list, historique: list,
                       alertes_localisees: list = (), codes_pesticides=()) -> dict:
    """`valeurs` : id de thème -> moyenne de la fenêtre (None si recherché mais
    sans valeur chiffrable, absent si non recherché). Retourne, pour chaque thème
    recherché ou porteur d'un historique, {"niveau": 1..5, "valeur": float | None}."""
    exposition = {}
    codes_alerte = {m["code_sandre"] for m in motifs}
    passes = {h["code_sandre"] for h in historique if h["statut"] == "passe"}
    en_cours = {h["code_sandre"] for h in historique if h["statut"] == "en_cours"}
    niveaux_vigilance = {}
    for v in vigilance:
        niveaux_vigilance[v["id"]] = 3 if v.get("niveau") == "renforcee" else 2
    plomb_localise = any(a.get("code_parametre") == "1382" for a in alertes_localisees)

    for theme in THEMES:
        codes = codes_theme(theme, codes_pesticides)
        niveau = 0
        if codes & codes_alerte or codes & en_cours:
            niveau = 5
        elif codes & passes or (theme["id"] == "plomb" and plomb_localise):
            niveau = 4
        else:
            niveau = max((niveaux_vigilance.get(i, 0) for i in theme["referentiel"]), default=0)
            if niveau == 0 and theme["id"] in valeurs:
                niveau = 1
        if niveau:
            valeur = valeurs.get(theme["id"])
            exposition[theme["id"]] = {"niveau": niveau,
                                       "valeur": round(valeur, 4) if valeur is not None else None}
    return exposition


def construire_vue_nationale(fiches: dict) -> tuple[dict, dict]:
    """Retourne (index, cartes) : `cartes[id]` associe à chaque commune où le
    polluant a été recherché `[niveau, valeur]` ; `index` porte, par thème, le
    décompte national par niveau et les seuils affichés en légende."""
    cartes = {t["id"]: {} for t in THEMES}
    nb_communes = 0
    for code_insee, fiche in fiches.items():
        if fiche.get("statut_donnees") != "complet":
            continue
        nb_communes += 1
        for ident, e in (fiche.get("exposition") or {}).items():
            cartes[ident][code_insee] = [e["niveau"], e["valeur"]]
    themes = []
    for theme in THEMES:
        carte = cartes[theme["id"]]
        compte = Counter(n for n, _ in carte.values())
        reperes = [PAR_ID[i]["repere_precaution"] for i in theme["referentiel"]
                   if i in PAR_ID and PAR_ID[i].get("repere_precaution") is not None]
        themes.append({
            "id": theme["id"], "nom": theme["nom"], "unite": theme["unite"],
            "limite_reglementaire": theme["limite"],
            "repere_precaution": reperes[0] if reperes else None,
            "note": theme.get("note"),
            "nb_communes": {str(n): compte.get(n, 0) for n in (5, 4, 3, 2, 1)}
            | {"0": nb_communes - len(carte)},
        })
    index = {"niveaux": {str(n): lib for n, lib in NIVEAUX.items()}, "nb_communes": nb_communes, "themes": themes}
    return index, cartes


def ecrire_vue_nationale(fiches: dict, output_dir: str) -> dict:
    index, cartes = construire_vue_nationale(fiches)
    dossier = os.path.join(output_dir, "polluants")
    os.makedirs(dossier, exist_ok=True)
    with open(os.path.join(dossier, "index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)
    for ident, carte in cartes.items():
        with open(os.path.join(dossier, f"{ident}.json"), "w", encoding="utf-8") as f:
            json.dump(carte, f, ensure_ascii=False, separators=(",", ":"))
    return index
