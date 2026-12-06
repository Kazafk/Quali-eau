"""Orchestrateur : fenêtre temporelle, résolution réseau/PLM, puis calcul
complet de la fiche communale (§5.3) via le moteur de scoring déjà testé
(pipeline.scoring / pipeline.aggregation / pipeline.recommendations)."""
import glob
import json
import os
from datetime import date, datetime, timezone

from pipeline.models import ConclusionBacterio


def selectionner_fenetre_jours(dates_prelevements: list, date_reference: date) -> int:
    """§2.5.1 — 12 mois (365j), étendu à 24 (730j) si moins de 4 dates de
    prélèvement distinctes tombent dans les 12 derniers mois. Utilise le
    nombre de dates distinctes comme proxy du nombre d'analyses (une même
    date peut porter plusieurs paramètres)."""
    dates_12_mois = {d for d in dates_prelevements if (date_reference - d).days <= 365}
    return 365 if len(dates_12_mois) >= 4 else 730


def evaluer_bacteriologie(historique: list) -> tuple[bool, bool]:
    """§3.1.1 — évalue (conforme_dernier, resolu) à partir de l'historique
    ConclusionBacterio de la fenêtre, pour alimenter score_bacteriologie.

    Correctif (revue finale) : la première version de cette fonction
    retournait (conforme_dernier=True, resolu=True) pour le cas "résolu",
    mais score_bacteriologie vérifie conforme_dernier EN PREMIER et
    court-circuite à 100 dès qu'il est vrai — donc resolu=True n'était
    jamais consulté et le cas 50 n'était jamais atteignable. Redéfinition
    compatible avec le contrat réel (déjà verrouillé par les tests de
    score_bacteriologie) : conforme_dernier=True signifie "aucun incident
    dans toute la fenêtre" (dossier vierge) ; conforme_dernier=False avec
    resolu=True signifie "un incident a existé dans la fenêtre mais le
    dernier enregistrement est conforme" (résolu) ; conforme_dernier=False
    avec resolu=False signifie "le dernier enregistrement est non conforme"
    (actif). Entièrement dérivable de l'ordre chronologique, sans nécessiter
    de distinction prélèvement de routine / prélèvement de contrôle (absente
    de DIS_PLV) — l'ambiguïté flaguée dans le plan est résolue par cette
    redéfinition, pas contournée."""
    if not historique:
        return True, False
    historique_trie = sorted(historique, key=lambda c: c.date_prelevement)
    if all(c.conforme for c in historique_trie):
        return True, False
    dernier = historique_trie[-1]
    if dernier.conforme:
        return False, True
    return False, False


def choisir_reseau_principal(reseaux: list, nb_prelevements_par_reseau: dict) -> str | None:
    """§2.5.4 — retourne le code du réseau ayant le plus de prélèvements
    récents parmi ceux desservant la commune. None si aucun réseau connu."""
    if not reseaux:
        return None
    return max(
        (r.code_reseau for r in reseaux),
        key=lambda code: nb_prelevements_par_reseau.get(code, 0),
    )


from pipeline.aggregation import moyenne_ponderee
from pipeline.scoring import (
    score_bacteriologie, score_pesticides, score_pfas, score_metal_toxique,
    score_nitrates_securite, score_nitrates_mineraux, score_chlorures, score_sulfates,
    score_chlore_gout, score_turbidite, score_durete, score_chlore_cosmetique, score_ph,
    score_cuivre, score_fer, score_manganese, veto_sanitaire, arrondi,
)
from pipeline.recommendations import generate_recommendations

# §2.4 — pesticides et métabolites PERTINENTS : limite de qualité
# réglementaire de 0,1 µg/L par molécule (dépassement = non-conformité).
PESTICIDE_CODES = [
    "1107", "1108", "1113", "1129", "1177", "1208", "1209", "1473",
    "1506", "1667", "1877", "1907", "2974", "7717",
]

# Métabolites classés NON PERTINENTS par l'Anses : pas de limite de qualité,
# mais une valeur indicative de 0,9 µg/L (arrêté du 11 janvier 2007 modifié).
# Les traiter au seuil de 0,1 µg/L déclenchait un veto sanitaire là où l'ARS
# conclut à la conformité (cas de Paris : R471811 entre 0,2 et 0,9 µg/L,
# prélèvements tous « C »). code SANDRE -> valeur indicative en µg/L.
METABOLITES_NON_PERTINENTS = {
    "8865": 0.9,  # Chlorothalonil R471811 — non pertinent (avis Anses du 29/04/2024)
    # Métazachlore OXA (479M04) et ESA (479M08) : jugés « non toxicologiquement
    # pertinents » par l'EFSA (EFSA Journal 2017;15(6):4833 — ni cancérogénicité
    # ni toxicité générale partagées avec la molécule mère ; DJA de 0,33 et
    # 0,2 mg/kg pc/j). Le classement Anses correspondant n'a pas pu être relu
    # directement : à confirmer.
    "6894": 0.9,  # Métazachlore OXA
    "6895": 0.9,  # Métazachlore ESA
}
LIMITE_QUALITE_PESTICIDE = 0.1  # µg/L par molécule pertinente

# §2.3 / §3.1.1 v1.5 — LQ seule, pas de RQ documentée pour ces métaux toxiques
METAUX_LQ = {
    "1382": 10.0,  # Plomb, µg/L
    "1369": 10.0,  # Arsenic, µg/L
    "1388": 5.0,   # Cadmium, µg/L
    "1386": 20.0,  # Nickel, µg/L
}

# Seuls ces codes SANDRE alimentent calculer_fiche_commune — filtrer dès
# l'accumulation évite de charger ~200 codes jamais utilisés en mémoire
# pour chaque commune (limitation mémoire notée lors de la revue finale
# du plan précédent).
# Trihalométhanes (4 substances) : sous-produits de la chloration, µg/L.
# Code vérifié sur les fichiers DIS 2025 et 2026 (~35 000 mesures par an).
CODE_THM = "2036"
LIMITE_QUALITE_THM = 100.0  # µg/L, limite réglementaire

# Bromates, µg/L. Code et limite vérifiés sur les fichiers DIS 2025 et 2026.
CODE_BROMATES = "1751"
LIMITE_QUALITE_BROMATES = 10.0  # µg/L, limite réglementaire

CODES_CONSOMMES = set(PESTICIDE_CODES) | set(METABOLITES_NON_PERTINENTS) | set(METAUX_LQ) | {
    "6276", "8847", "1340", "1339", "1337", "1338", "1398", "1295",
    "1345", "1399", "1302", "1392", "1393", "1394",
    CODE_THM, CODE_BROMATES,
}

# Plomb : un dépassement isolé ne déclenche pas de veto communal. Le plomb
# provient le plus souvent des canalisations de l'immeuble où le prélèvement
# est fait, pas du réseau : une seule mesure à un robinet ne doit pas classer
# toute la commune en alerte (cas réel de Paris : 1 mesure à 13 µg/L). Elle
# est remontée dans `alertes_localisees` avec sa date et son réseau. À partir
# de 2 dépassements dans la fenêtre, le plomb retrouve le traitement normal.
CODE_PLOMB = "1382"
SEUIL_DEPASSEMENTS_PLOMB_VETO = 2

# Codes SANDRE équivalents, ramenés au code historique utilisé par le moteur.
# Depuis les exports 2026, le titre hydrotimétrique (TH) est rapporté sous
# 7972 et non plus 1345 (7 lignes en 2026 contre ~74 000 par an avant, vérifié
# sur les fichiers DIS). Sans cet alias, la dureté disparaît des fiches à
# mesure que les mesures 2025 sortent de la fenêtre.
ALIAS_CODES_PARAMETRE = {
    "7972": "1345",  # Titre hydrotimétrique (TH), °f
}

FENETRE_MAX_JOURS = 730  # borne haute de selectionner_fenetre_jours (§2.5.1) — une mesure
                          # plus ancienne ne peut jamais entrer dans un calcul de score.


def _moyenne_ou_zero(mesures: list, date_reference: date) -> float:
    if not mesures:
        return 0.0
    valeur = moyenne_ponderee(mesures, date_reference)
    return valeur if valeur is not None else 0.0


def _valeur_disponible(mesures_par_parametre: dict, code: str, fenetre, date_reference: date):
    """Retourne (valeur, disponible). disponible=False si aucune mesure
    dans la fenêtre pour ce code SANDRE — l'appelant doit alors EXCLURE ce
    paramètre du calcul plutôt que de lui substituer 0.0 (§3 : un paramètre
    absent ne doit jamais compter comme un score parfait)."""
    m = fenetre(mesures_par_parametre.get(code, []))
    if not m:
        return None, False
    return moyenne_ponderee(m, date_reference), True


def _score_pondere_avec_veto(composantes: list, veto_actif: bool, veto_composante):
    """composantes : list[(note: float | None, poids_nominal: float)].
    Combine par moyenne pondérée en renormalisant sur les composantes
    disponibles (§3) ; chaque composante disponible est arrondie avant
    combinaison (convention déjà utilisée par les formules de la spec).
    Si veto_actif et qu'une composante de veto est disponible, plafonne le
    résultat à cette composante (arrondie). Retourne None si aucune
    composante n'est disponible."""
    disponibles = [(arrondi(note), poids) for note, poids in composantes if note is not None]
    if not disponibles:
        return None
    poids_total = sum(poids for _, poids in disponibles)
    brut = sum(note * poids for note, poids in disponibles) / poids_total
    if veto_actif and veto_composante is not None:
        brut = min(brut, arrondi(veto_composante))
    return arrondi(max(0.0, min(100.0, brut)))


# Libellés des molécules dont le code SANDRE a été vérifié sur Hub'eau ; les
# autres sont affichées par leur code plutôt que sous un nom non vérifié.
NOMS_PESTICIDES = {
    # Libellés lus dans DIS_RESULT_2026 (colonne libminparametre).
    "1107": "Atrazine",
    "1108": "Atrazine déséthyl",
    "1113": "Bentazone",
    "1129": "Carbendazime",
    "1177": "Diuron",
    "1208": "Isoproturon",
    "1506": "Glyphosate",
    "1877": "Imidaclopride",
    "1907": "AMPA",
    "1473": "Chlorothalonil",
    "6894": "Métazachlore OXA",
    "6895": "Métazachlore ESA",
    "7717": "Chlorothalonil R417888",
}


def parametres_historique() -> list:
    """Paramètres suivis par l'historique sur 24 mois (pipeline/historique.py),
    avec le seuil d'alerte du site : (code, nom, unité, seuil). Le plomb en est
    exclu (alertes localisées), ainsi que les métabolites non pertinents, qui
    n'ont pas de limite de qualité."""
    parametres = [
        ("1340", "Nitrates", "mg/L", 50.0),
        ("1339", "Nitrites", "mg/L", 0.1),
        ("1369", "Arsenic", "µg/L", METAUX_LQ["1369"]),
        ("1388", "Cadmium", "µg/L", METAUX_LQ["1388"]),
        ("8847", "PFAS (somme de 20 substances)", "µg/L", 0.1),
        ("6276", "Total des pesticides", "µg/L", 0.5),
        (CODE_THM, "Trihalométhanes (4 substances)", "µg/L", LIMITE_QUALITE_THM),
        (CODE_BROMATES, "Bromates", "µg/L", LIMITE_QUALITE_BROMATES),
    ]
    for code in PESTICIDE_CODES:
        nom = NOMS_PESTICIDES.get(code, f"Pesticide (code SANDRE {code})")
        parametres.append((code, nom, "µg/L", LIMITE_QUALITE_PESTICIDE))
    return parametres


def _fr(valeur: float) -> str:
    """Nombre au format français, 3 chiffres significatifs (0.123 -> '0,123')."""
    return f"{valeur:.3g}".replace(".", ",")


def construire_diagnostic_sanitaire(*, bact_actif: bool, nitrates: float, nitrites: float,
                                     pb: float, as_: float, cd: float,
                                     pesticide_molecule_max: float, pesticide_molecule_code: str | None,
                                     pesticide_total: float, pfas: float, thm: float = 0.0,
                                     bromates: float = 0.0) -> dict:
    """Décompose le veto sanitaire en motifs lisibles (spec « diagnostic
    transparent »). Reprend une à une les conditions de `veto_sanitaire`
    (mêmes seuils, mêmes comparaisons strictes) : `veto_actif` est donc
    toujours égal à `scores.boisson.veto_sanitaire`. Les valeurs sont les
    moyennes pondérées de la fenêtre, celles-là mêmes qui déclenchent le veto."""
    motifs = []

    def ajouter(parametre, code, valeur, unite, seuil):
        motifs.append({
            "parametre": parametre, "code_sandre": code, "valeur": round(valeur, 4),
            "unite": unite, "seuil_limite": seuil,
            "message": f"{parametre} : {_fr(valeur)} {unite} en moyenne sur la période, "
                       f"pour une limite de {_fr(seuil)} {unite}.",
        })

    if bact_actif:
        motifs.append({
            "parametre": "Bactériologie", "code_sandre": None, "valeur": None, "unite": None,
            "seuil_limite": None,
            "message": "Le dernier prélèvement est non conforme sur le plan bactériologique.",
        })
    if nitrates > 50:
        ajouter("Nitrates", "1340", nitrates, "mg/L", 50)
    if nitrites > 0.1:
        ajouter("Nitrites", "1339", nitrites, "mg/L", 0.1)
    if pb > 10:
        ajouter("Plomb", "1382", pb, "µg/L", 10)
    if as_ > 10:
        ajouter("Arsenic", "1369", as_, "µg/L", 10)
    if cd > 5:
        ajouter("Cadmium", "1388", cd, "µg/L", 5)
    if pesticide_molecule_max > 0.1:
        nom = NOMS_PESTICIDES.get(pesticide_molecule_code, f"Pesticide (code SANDRE {pesticide_molecule_code})")
        ajouter(nom, pesticide_molecule_code, pesticide_molecule_max, "µg/L", 0.1)
    if pesticide_total > 0.5:
        ajouter("Total des pesticides", "6276", pesticide_total, "µg/L", 0.5)
    if pfas > 0.1:
        ajouter("PFAS (somme de 20 substances)", "8847", pfas, "µg/L", 0.1)
    if thm > LIMITE_QUALITE_THM:
        ajouter("Trihalométhanes (4 substances)", CODE_THM, thm, "µg/L", LIMITE_QUALITE_THM)
    if bromates > LIMITE_QUALITE_BROMATES:
        ajouter("Bromates", CODE_BROMATES, bromates, "µg/L", LIMITE_QUALITE_BROMATES)
    return {"veto_actif": bool(motifs), "motifs": motifs}


def isoler_depassement_plomb(mesures_plomb: list) -> tuple[list, list]:
    """Sépare les mesures de plomb de la fenêtre en (mesures retenues pour le
    score, alertes localisées). S'il y a exactement un dépassement de la
    limite de qualité, il est retiré du calcul et renvoyé comme alerte
    localisée ; avec 0 ou >= 2 dépassements, toutes les mesures sont retenues
    et aucune alerte localisée n'est émise (le veto normal s'applique)."""
    limite = METAUX_LQ[CODE_PLOMB]
    depassements = [m for m in mesures_plomb if not m.sous_lq and m.valeur > limite]
    if not depassements or len(depassements) >= SEUIL_DEPASSEMENTS_PLOMB_VETO:
        return mesures_plomb, []
    isole = depassements[0]
    retenues = [m for m in mesures_plomb if m is not isole]
    return retenues, [isole]


def calculer_fiche_commune(code_insee: str, mesures_par_parametre: dict,
                            historique_bacterio: list, date_reference: date,
                            noms_reseaux: dict | None = None) -> dict:
    """Assemble la fiche communale complète (§5.3) pour une commune, à partir
    des Mesure déjà jointes (dict[code_parametre, list[Mesure]]) et de
    l'historique de conformité bactériologique. Tout paramètre absent de la
    fenêtre pour un sous-score est exclu (min) ou son poids est renormalisé
    (moyenne pondérée) sur les composantes disponibles (§3) ; si TOUTES les
    composantes d'un sous-score sont absentes, ce sous-score vaut None et le
    parent se recalcule sans lui. `donnees_partielles` reflète si un tel
    renormalisation a eu lieu quelque part dans la fiche."""

    toutes_dates = [m.date_prelevement for mesures in mesures_par_parametre.values() for m in mesures]
    if not toutes_dates:
        return {"commune": {"code_insee": code_insee}, "statut_donnees": "indisponible", "scores": None}

    fenetre_jours = selectionner_fenetre_jours(toutes_dates, date_reference)

    def fenetre(mesures):
        return [m for m in mesures if 0 <= (date_reference - m.date_prelevement).days <= fenetre_jours]

    # --- Bactériologie (§3.1.1), filtrée sur la fenêtre (correctif C2 : la
    # docstring d'evaluer_bacteriologie exige déjà un historique "de la
    # fenêtre", ce filtrage manquait). ---
    historique_fenetre = [
        h for h in historique_bacterio
        if 0 <= (date_reference - h.date_prelevement).days <= fenetre_jours
    ]
    if historique_fenetre:
        conforme_dernier, resolu = evaluer_bacteriologie(historique_fenetre)
        p_bact = score_bacteriologie(conforme_dernier, resolu)
    else:
        conforme_dernier, resolu = True, False  # pas de non-conformité connue -> pas de veto par défaut
        p_bact = None

    # --- Pesticides & PFAS (§3.1.1) ---
    pesticide_total, pesticide_total_dispo = _valeur_disponible(mesures_par_parametre, "6276", fenetre, date_reference)
    pesticide_molecule_max = None
    pesticide_molecule_code = None
    molecule_dispo = False
    for code in PESTICIDE_CODES:
        v, dispo = _valeur_disponible(mesures_par_parametre, code, fenetre, date_reference)
        if dispo:
            molecule_dispo = True
            if pesticide_molecule_max is None or v > pesticide_molecule_max:
                pesticide_molecule_max, pesticide_molecule_code = v, code
    # Métabolites non pertinents : ramenés à l'échelle de la limite de qualité
    # (valeur / valeur indicative × 0,1) pour ne dégrader la note qu'à
    # l'approche de LEUR seuil. Ils pèsent sur P_pest mais jamais sur le veto
    # sanitaire ni sur les recommandations : dépasser une valeur indicative
    # n'est pas une non-conformité sanitaire.
    molecule_max_note = pesticide_molecule_max
    non_pertinent_dispo = False
    valeurs_precaution = {}  # id de polluant (pipeline/precaution.py) -> moyenne pondérée
    for code, valeur_indicative in METABOLITES_NON_PERTINENTS.items():
        v, dispo = _valeur_disponible(mesures_par_parametre, code, fenetre, date_reference)
        if dispo:
            non_pertinent_dispo = True
            if code == "8865":
                valeurs_precaution["chlorothalonil_r471811"] = v
            equivalent = v / valeur_indicative * LIMITE_QUALITE_PESTICIDE
            molecule_max_note = equivalent if molecule_max_note is None else max(molecule_max_note, equivalent)
    if pesticide_total_dispo or molecule_dispo or non_pertinent_dispo:
        p_pest = score_pesticides(pesticide_total or 0.0, molecule_max_note or 0.0)
    else:
        p_pest = None

    pfas_total, pfas_dispo = _valeur_disponible(mesures_par_parametre, "8847", fenetre, date_reference)
    p_pfas = score_pfas(pfas_total) if pfas_dispo else None

    # --- Plomb : dépassement isolé -> alerte localisée, hors score et hors veto ---
    plomb_retenu, plomb_isole = isoler_depassement_plomb(fenetre(mesures_par_parametre.get(CODE_PLOMB, [])))
    if plomb_isole:
        mesures_par_parametre = {**mesures_par_parametre, CODE_PLOMB: plomb_retenu}
    alertes_localisees = [
        {
            "code_parametre": CODE_PLOMB,
            "parametre": "Plomb",
            "valeur": m.valeur,
            "unite": "µg/L",
            "limite_qualite": METAUX_LQ[CODE_PLOMB],
            "date_prelevement": m.date_prelevement.isoformat(),
            "code_reseau": m.code_reseau,
            "nom_reseau": (noms_reseaux or {}).get(m.code_reseau),
        }
        for m in plomb_isole
    ]

    # --- Métaux toxiques (§3.1.1 v1.5, LQ seule) ---
    valeurs_metaux = {}
    notes_metaux = []
    for code, lq in METAUX_LQ.items():
        v, dispo = _valeur_disponible(mesures_par_parametre, code, fenetre, date_reference)
        if dispo:
            valeurs_metaux[code] = v
            notes_metaux.append(score_metal_toxique(v, lq))
    p_metaux = min(notes_metaux) if notes_metaux else None

    # --- Nitrates/nitrites sécurité (§3.1.1 P_nitrates) ---
    nitrates, nitrates_dispo = _valeur_disponible(mesures_par_parametre, "1340", fenetre, date_reference)
    nitrites, nitrites_dispo = _valeur_disponible(mesures_par_parametre, "1339", fenetre, date_reference)
    if nitrates_dispo or nitrites_dispo:
        p_nitrates = score_nitrates_securite(nitrates or 0.0, nitrites or 0.0)
    else:
        p_nitrates = None

    # --- Vigilance (principe de précaution, pipeline/precaution.py) ---
    # Eau conforme mais au-dessus d'un repère tiré de la littérature : abaisse
    # S_sécurité (note entre 100 et 60), sans jamais déclencher le veto.
    manganese_sante, manganese_sante_dispo = _valeur_disponible(mesures_par_parametre, "1394", fenetre, date_reference)
    for ident, valeur, dispo in (
        ("nitrates", nitrates, nitrates_dispo), ("pfas", pfas_total, pfas_dispo),
        ("arsenic", valeurs_metaux.get("1369"), "1369" in valeurs_metaux),
        ("plomb", valeurs_metaux.get("1382"), "1382" in valeurs_metaux),
        ("cadmium", valeurs_metaux.get("1388"), "1388" in valeurs_metaux),
        ("manganese", manganese_sante, manganese_sante_dispo),
        ("turbidite", *_valeur_disponible(mesures_par_parametre, "1295", fenetre, date_reference)),
        ("trihalomethanes", *_valeur_disponible(mesures_par_parametre, CODE_THM, fenetre, date_reference)),
    ):
        if dispo:
            valeurs_precaution[ident] = valeur

    composantes_securite = [p for p in (p_bact, p_pest, p_pfas, p_metaux, p_nitrates) if p is not None]
    # Trihalométhanes au-dessus de la limite de qualité : même barème que les
    # nitrates (50 à la limite, décroissant ensuite). Absents de
    # `securite_partielle` : tous les prélèvements ne les mesurent pas.
    thm = valeurs_precaution.get("trihalomethanes") or 0.0
    if thm > LIMITE_QUALITE_THM:
        composantes_securite.append(50.0 * LIMITE_QUALITE_THM / thm)
    bromates, bromates_dispo = _valeur_disponible(mesures_par_parametre, CODE_BROMATES, fenetre, date_reference)
    bromates = bromates if bromates_dispo else 0.0
    if bromates > LIMITE_QUALITE_BROMATES:
        composantes_securite.append(50.0 * LIMITE_QUALITE_BROMATES / bromates)
    _, p_precaution = evaluer_vigilance(valeurs_precaution)
    if p_precaution is not None:
        composantes_securite.append(p_precaution)
    s_securite = min(composantes_securite) if composantes_securite else None
    securite_partielle = not (p_bact is not None and p_pest is not None and p_pfas is not None
                               and p_metaux is not None and p_nitrates is not None)

    # --- Minéraux & goût (§3.1.2, §3.1.3) ---
    nitrates_mineraux_note = score_nitrates_mineraux(nitrates) if nitrates_dispo else None
    chlorures, chlorures_dispo = _valeur_disponible(mesures_par_parametre, "1337", fenetre, date_reference)
    chlorures_note = score_chlorures(chlorures) if chlorures_dispo else None
    sulfates, sulfates_dispo = _valeur_disponible(mesures_par_parametre, "1338", fenetre, date_reference)
    sulfates_note = score_sulfates(sulfates) if sulfates_dispo else None
    s_mineraux = _score_pondere_avec_veto(
        [(nitrates_mineraux_note, 0.70), (chlorures_note, 0.15), (sulfates_note, 0.15)],
        veto_actif=False, veto_composante=None,
    )
    mineraux_partielle = not (nitrates_dispo and chlorures_dispo and sulfates_dispo)

    chlore_libre, chlore_libre_dispo = _valeur_disponible(mesures_par_parametre, "1398", fenetre, date_reference)
    chlore_gout_note = score_chlore_gout(chlore_libre) if chlore_libre_dispo else None
    turbidite, turbidite_dispo = _valeur_disponible(mesures_par_parametre, "1295", fenetre, date_reference)
    turbidite_note = score_turbidite(turbidite) if turbidite_dispo else None
    s_gout = _score_pondere_avec_veto(
        [(chlore_gout_note, 0.60), (turbidite_note, 0.40)],
        veto_actif=False, veto_composante=None,
    )
    gout_partielle = not (chlore_libre_dispo and turbidite_dispo)

    bact_actif = (not conforme_dernier) and (not resolu)
    veto = veto_sanitaire(
        bact_actif=bact_actif, nitrates=nitrates or 0.0, nitrites=nitrites or 0.0,
        pb=valeurs_metaux.get("1382", 0.0), as_=valeurs_metaux.get("1369", 0.0),
        cd=valeurs_metaux.get("1388", 0.0),
        pesticide_molecule_max=pesticide_molecule_max or 0.0, pesticide_total=pesticide_total or 0.0,
        pfas=pfas_total or 0.0, thm=thm, bromates=bromates,
    )
    diagnostic_sanitaire = construire_diagnostic_sanitaire(
        bact_actif=bact_actif, nitrates=nitrates or 0.0, nitrites=nitrites or 0.0,
        pb=valeurs_metaux.get("1382", 0.0), as_=valeurs_metaux.get("1369", 0.0),
        cd=valeurs_metaux.get("1388", 0.0),
        pesticide_molecule_max=pesticide_molecule_max or 0.0, pesticide_molecule_code=pesticide_molecule_code,
        pesticide_total=pesticide_total or 0.0, pfas=pfas_total or 0.0, thm=thm, bromates=bromates,
    )
    vigilance, _ = evaluer_vigilance(
        valeurs_precaution, codes_en_alerte={m["code_sandre"] for m in diagnostic_sanitaire["motifs"]},
    )
    # --- Mémoire : un dépassement revenu sous le seuil pèse encore sur la
    # sécurité, de moins en moins, pendant 24 mois (pipeline/historique.py). ---
    historique = construire_historique(
        mesures_par_parametre, historique_bacterio, parametres_historique(), date_reference,
        codes_en_alerte={m["code_sandre"] for m in diagnostic_sanitaire["motifs"]},
        bact_en_alerte=bact_actif,
    )
    # --- Exposition par polluant (vue nationale, pipeline/vue_nationale.py) ---
    valeurs_theme = {}
    for ident, valeur, dispo in (
        ("pfas", pfas_total, pfas_dispo), ("nitrates", nitrates, nitrates_dispo),
        ("nitrites", nitrites, nitrites_dispo), ("bromates", bromates, bromates_dispo),
        ("pesticides", pesticide_total if pesticide_total_dispo else max(
            pesticide_molecule_max or 0.0, *(
                _valeur_disponible(mesures_par_parametre, c, fenetre, date_reference)[0] or 0.0
                for c in METABOLITES_NON_PERTINENTS)),
         pesticide_total_dispo or molecule_dispo or non_pertinent_dispo),
        ("bacteriologie", None, bool(historique_fenetre)),
    ):
        if dispo:
            valeurs_theme[ident] = valeur
    for ident in ("trihalomethanes", "arsenic", "plomb", "cadmium", "manganese", "turbidite"):
        if ident in valeurs_precaution:
            valeurs_theme[ident] = valeurs_precaution[ident]
    exposition = evaluer_exposition(
        valeurs_theme, diagnostic_sanitaire["motifs"], vigilance, historique,
        alertes_localisees, codes_pesticides=PESTICIDE_CODES)

    note_memoire = appliquer_memoire(
        historique, date_reference, bacterio_deja_penalisee=p_bact is not None and p_bact < 100,
        alerte_en_cours=veto)
    score_sans_memoire = _score_pondere_avec_veto(
        [(s_securite, 0.55), (s_mineraux, 0.25), (s_gout, 0.20)],
        veto_actif=veto, veto_composante=s_securite,
    )
    if note_memoire is not None and s_securite is not None:
        # Retranchée (et non « min ») : sinon elle disparaît derrière la note de
        # précaution, déjà plus basse dans la plupart des communes concernées.
        s_securite = max(0.0, s_securite - (100.0 - note_memoire))
    score_boisson_val = _score_pondere_avec_veto(
        [(s_securite, 0.55), (s_mineraux, 0.25), (s_gout, 0.20)],
        veto_actif=veto, veto_composante=s_securite,
    )
    # Points réellement perdus sur la note Boisson du fait de la mémoire (arrondis
    # et pondération compris).
    points_memoire = (score_sans_memoire - score_boisson_val
                      if score_boisson_val is not None and score_sans_memoire is not None else 0)

    # --- Cosmétique (§3.2) ---
    th, th_dispo = _valeur_disponible(mesures_par_parametre, "1345", fenetre, date_reference)
    chlore_total, chlore_total_dispo = _valeur_disponible(mesures_par_parametre, "1399", fenetre, date_reference)
    ph, ph_dispo = _valeur_disponible(mesures_par_parametre, "1302", fenetre, date_reference)
    cuivre, cuivre_dispo = _valeur_disponible(mesures_par_parametre, "1392", fenetre, date_reference)
    fer, fer_dispo = _valeur_disponible(mesures_par_parametre, "1393", fenetre, date_reference)
    manganese, manganese_dispo = _valeur_disponible(mesures_par_parametre, "1394", fenetre, date_reference)

    durete_note = score_durete(th) if th_dispo else None
    chlore_cosmetique_note = score_chlore_cosmetique(chlore_total) if chlore_total_dispo else None
    ph_note = score_ph(ph) if ph_dispo else None
    notes_metaux_depots = []
    if cuivre_dispo:
        notes_metaux_depots.append(score_cuivre(cuivre))
    if fer_dispo:
        notes_metaux_depots.append(score_fer(fer))
    if manganese_dispo:
        notes_metaux_depots.append(score_manganese(manganese))
    metaux_depots_dispo = bool(notes_metaux_depots)
    metaux_depots_note = min(notes_metaux_depots) if notes_metaux_depots else None

    score_cosmetique_val = _score_pondere_avec_veto(
        [(durete_note, 0.45), (chlore_cosmetique_note, 0.25), (ph_note, 0.15), (metaux_depots_note, 0.15)],
        veto_actif=False, veto_composante=None,
    )
    cosmetique_partielle = not (th_dispo and chlore_total_dispo and ph_dispo and metaux_depots_dispo)

    donnees_partielles = securite_partielle or mineraux_partielle or gout_partielle or cosmetique_partielle

    # --- Recommandations (§4) — n'inclure une clé que si le paramètre est
    # réellement disponible, pour respecter le contrat déjà existant de
    # generate_recommendations (.get(code) -> None si absent pour th/nitrates/
    # chlore/fer/cuivre ; .get(code, 0.0) -> 0.0 si absent pour les totaux). ---
    mesures_recommandations = {}
    if th_dispo:
        mesures_recommandations["1345"] = th
    if chlore_libre_dispo:
        mesures_recommandations["1398"] = chlore_libre
    if chlore_total_dispo:
        mesures_recommandations["1399"] = chlore_total
    if nitrates_dispo:
        mesures_recommandations["1340"] = nitrates
    if nitrites_dispo:
        mesures_recommandations["1339"] = nitrites
    if pesticide_total_dispo:
        mesures_recommandations["6276"] = pesticide_total
    if pfas_dispo:
        mesures_recommandations["8847"] = pfas_total
    if fer_dispo:
        mesures_recommandations["1393"] = fer
    if cuivre_dispo:
        mesures_recommandations["1392"] = cuivre
    if molecule_dispo:
        mesures_recommandations["_pesticide_molecule_max"] = pesticide_molecule_max
    recommandations = generate_recommendations(mesures_recommandations, bact_actif=bact_actif)

    return {
        "commune": {"code_insee": code_insee},
        "statut_donnees": "complet",
        "scores": {
            "donnees_partielles": donnees_partielles,
            "boisson": {
                "score": score_boisson_val,
                "veto_sanitaire": veto,
                "points_memoire": points_memoire,
                "sous_scores": {
                    "securite_sanitaire": arrondi(s_securite) if s_securite is not None else None,
                    "mineraux_equilibre": arrondi(s_mineraux) if s_mineraux is not None else None,
                    "gout_organoleptique": arrondi(s_gout) if s_gout is not None else None,
                },
            },
            "cosmetique": {
                "score": score_cosmetique_val,
                "sous_scores": {
                    "durete_calcaire": arrondi(durete_note) if durete_note is not None else None,
                    "chlore_agressivite": arrondi(chlore_cosmetique_note) if chlore_cosmetique_note is not None else None,
                    "respect_ph": arrondi(ph_note) if ph_note is not None else None,
                    "metaux_depots": arrondi(metaux_depots_note) if metaux_depots_note is not None else None,
                },
            },
        },
        "diagnostic_sanitaire": diagnostic_sanitaire,
        "vigilance": vigilance,
        "historique": historique,
        "exposition": exposition,
        "alertes_localisees": alertes_localisees,
        "recommandations": recommandations,
    }


from pipeline.precaution import evaluer_vigilance, referentiel_public
from pipeline.historique import appliquer_memoire, construire_historique
from pipeline.detail_mesures import CODES_COMPOSITION, catalogue_parametres, ecrire_detail_mesures
from pipeline.vue_nationale import ecrire_vue_nationale, evaluer_exposition
from pipeline.dis_parser import (
    ReseauRef, load_udi_reseaux, charger_prelevements_multi, iter_mesures_avec_prelevement_multi,
)


FENETRE_PRELEVEMENTS_RECENTS_JOURS = 365  # « prélèvements récents » de §2.5.4


def choisir_reseau_principal_score(codes: list, statuts: dict, nb_prelevements_par_reseau: dict) -> str | None:
    """§2.5.4 — réseau principal d'une commune : parmi ses réseaux disposant
    de données exploitables, celui qui compte le plus de prélèvements
    récents ; à égalité, le plus petit code (choix stable d'un build à
    l'autre). None si aucun réseau n'a de données."""
    exploitables = [c for c in codes if statuts.get(c) == "complet"]
    if not exploitables:
        return None
    return min(exploitables, key=lambda c: (-nb_prelevements_par_reseau.get(c, 0), c))


def assembler_fiche_commune(code_insee: str, reseaux: list, fiches_reseaux: dict,
                             nb_prelevements_par_reseau: dict) -> dict:
    """Assemble la fiche d'une commune à partir des fiches de ses réseaux
    (§2.5.4). `reseaux` : list[ReseauRef] desservant la commune (doublons de
    code possibles, un par quartier). Le niveau racine de la fiche porte les
    données du réseau principal — c'est lui que colore la carte — et
    `reseaux` liste tous les réseaux ; chaque réseau non principal y embarque
    ses propres scores, pour le sélecteur du panneau."""
    par_code: dict = {}
    for r in reseaux:
        entree = par_code.setdefault(r.code_reseau, {"nom": r.nom_reseau, "quartiers": []})
        if r.nom_reseau and not entree["nom"]:
            entree["nom"] = r.nom_reseau
        if r.quartier and r.quartier not in entree["quartiers"]:
            entree["quartiers"].append(r.quartier)

    statuts = {c: fiches_reseaux[c]["statut_donnees"] for c in par_code if c in fiches_reseaux}
    principal = choisir_reseau_principal_score(list(par_code), statuts, nb_prelevements_par_reseau)

    liste = []
    for code in sorted(par_code, key=lambda c: (c != principal, -nb_prelevements_par_reseau.get(c, 0), c)):
        entree = {
            "code_reseau": code,
            "nom_reseau": par_code[code]["nom"] or None,
            "quartiers": par_code[code]["quartiers"],
            "nb_prelevements_recents": nb_prelevements_par_reseau.get(code, 0),
            "principal": code == principal,
        }
        if code != principal:
            entree.update(fiches_reseaux.get(code) or {"statut_donnees": "indisponible", "scores": None})
        liste.append(entree)

    fiche = {"commune": {"code_insee": code_insee}}
    if principal is None:
        fiche.update({"statut_donnees": "indisponible", "scores": None})
    else:
        fiche.update(fiches_reseaux[principal])
    fiche["reseau_principal"] = principal
    fiche["reseaux"] = liste
    return fiche


def construire_fiches(plv_paths: list[str], result_paths: list[str], udi_path: str, date_reference: date,
                      detail_mesures: dict | None = None) -> dict:
    """Charge PLV+RESULT (fusionnés sur plusieurs années, §2.1) + UDI
    (référentiel réseau, une seule année — la plus récente) et construit
    la fiche de CHAQUE commune connue, y compris celles sans aucune mesure
    (§2.5.6 : fiche "indisponible", jamais une absence silencieuse).

    Le calcul se fait PAR RÉSEAU (§2.5.4) : la qualité de l'eau est une
    propriété du réseau de distribution, pas du lieu où le préleveur s'est
    arrêté. Chaque réseau est scoré à partir de tous les prélèvements qui lui
    sont rattachés (un prélèvement rattaché à plusieurs réseaux compte pour
    chacun), puis chaque commune reçoit les réseaux que lui attribue le
    référentiel DIS_COM_UDI. Si aucun de ces réseaux n'a de données (ou si la
    commune est absente du référentiel), on retient à défaut les réseaux des
    prélèvements effectués sur son territoire.

    Note : un réseau n'a des données "exploitables" que s'il a au moins une
    mesure sur un paramètre de CODES_CONSOMMES (cohérent avec §3).

    Si `detail_mesures` (dict) est fourni, il reçoit pour chaque réseau scoré
    ses mesures brutes et ses conclusions bactériologiques, pour l'export du
    détail des mesures (pipeline/detail_mesures.py)."""
    prelevements = charger_prelevements_multi(plv_paths)
    reseaux_par_commune = load_udi_reseaux(udi_path)

    mesures_par_reseau: dict = {}
    mesures_composition_par_reseau: dict = {}
    for info, code_parametre, mesure in iter_mesures_avec_prelevement_multi(result_paths, prelevements):
        code_parametre = ALIAS_CODES_PARAMETRE.get(code_parametre, code_parametre)
        # Les paramètres de composition (calcium, magnésium, TAC...) ne servent
        # qu'au détail des mesures : rangés à part pour ne peser ni sur la
        # fenêtre de calcul ni sur le statut « exploitable » d'un réseau.
        if code_parametre in CODES_COMPOSITION:
            cible = mesures_composition_par_reseau if detail_mesures is not None else None
        elif code_parametre in CODES_CONSOMMES:
            cible = mesures_par_reseau
        else:
            continue
        if cible is None or not 0 <= (date_reference - mesure.date_prelevement).days <= FENETRE_MAX_JOURS:
            continue
        for code_reseau in info.codes_reseaux:
            cible.setdefault(code_reseau, {}).setdefault(code_parametre, []).append(mesure)

    historique_bacterio_par_reseau: dict = {}
    nb_prelevements_par_reseau: dict = {}
    reseaux_preleves_par_commune: dict = {}
    for info in prelevements.values():
        anciennete = (date_reference - info.date_prelevement).days
        for code_reseau in info.codes_reseaux:
            reseaux_preleves_par_commune.setdefault(info.code_insee, set()).add(code_reseau)
            if 0 <= anciennete <= FENETRE_PRELEVEMENTS_RECENTS_JOURS:
                nb_prelevements_par_reseau[code_reseau] = nb_prelevements_par_reseau.get(code_reseau, 0) + 1
            if info.conforme_bacterio is not None:
                historique_bacterio_par_reseau.setdefault(code_reseau, []).append(
                    ConclusionBacterio(date_prelevement=info.date_prelevement, conforme=info.conforme_bacterio)
                )

    noms_reseaux = {r.code_reseau: r.nom_reseau for refs in reseaux_par_commune.values() for r in refs}

    fiches_reseaux: dict = {}

    def fiche_reseau(code_reseau: str) -> dict:
        if code_reseau not in fiches_reseaux:
            fiche = calculer_fiche_commune(
                "", mesures_par_reseau.get(code_reseau, {}),
                historique_bacterio_par_reseau.get(code_reseau, []), date_reference,
            )
            del fiche["commune"]
            # Une mesure partagée entre réseaux porte le code du premier : dans
            # la fiche d'un réseau, l'alerte localisée désigne ce réseau-ci.
            for alerte in fiche.get("alertes_localisees", []):
                alerte["code_reseau"] = code_reseau
                alerte["nom_reseau"] = noms_reseaux.get(code_reseau)
            fiches_reseaux[code_reseau] = fiche
            if detail_mesures is not None and fiche["statut_donnees"] == "complet":
                detail_mesures[code_reseau] = ({**mesures_composition_par_reseau.get(code_reseau, {}),
                                                **mesures_par_reseau.get(code_reseau, {})},
                                               historique_bacterio_par_reseau.get(code_reseau, []))
        return fiches_reseaux[code_reseau]

    codes_connus = set(reseaux_par_commune) | set(reseaux_preleves_par_commune)

    fiches = {}
    for code_insee in codes_connus:
        reseaux = list(reseaux_par_commune.get(code_insee, []))
        # Liste (et non générateur) : tous les réseaux doivent être calculés,
        # pas seulement jusqu'au premier qui a des données.
        statuts = [fiche_reseau(r.code_reseau)["statut_donnees"] for r in reseaux]
        if "complet" not in statuts:
            deja = {r.code_reseau for r in reseaux}
            for code_reseau in sorted(reseaux_preleves_par_commune.get(code_insee, set()) - deja):
                fiche_reseau(code_reseau)
                reseaux.append(ReseauRef(code_reseau=code_reseau, nom_reseau=noms_reseaux.get(code_reseau, "")))
        fiches[code_insee] = assembler_fiche_commune(code_insee, reseaux, fiches_reseaux, nb_prelevements_par_reseau)
    return fiches


def construire_carte_scores(fiches: dict) -> dict:
    """Extrait de `fiches` (sortie de construire_fiches) le sous-ensemble
    minimal nécessaire à la coloration de la carte nationale côté client :
    score_boisson, score_cosmetique, statut_donnees par commune. N'ajoute
    aucun champ au schéma existant des fiches (classe A-E, historique,
    etc. restent hors du pipeline, calculés côté front-end)."""
    carte = {}
    for code_insee, fiche in fiches.items():
        scores = fiche.get("scores")
        carte[code_insee] = {
            "score_boisson": scores["boisson"]["score"] if scores else None,
            "score_cosmetique": scores["cosmetique"]["score"] if scores else None,
            "statut_donnees": fiche["statut_donnees"],
        }
    return carte


def _trouver_fichiers(raw_dir: str, motif: str) -> list[str]:
    """Résout tous les fichiers DIS correspondant au motif, à plat dans
    raw_dir OU dans ses sous-répertoires annuels (data/raw/{annee}/...,
    layout réel produit par pipeline/download_data.py). Retourne une liste
    triée (donc chronologique pour des noms suffixés par année)."""
    correspondances = sorted(
        glob.glob(os.path.join(raw_dir, motif)) + glob.glob(os.path.join(raw_dir, "*", motif))
    )
    if not correspondances:
        raise FileNotFoundError(f"Aucun fichier correspondant à {motif!r} dans {raw_dir} (ni ses sous-répertoires)")
    return correspondances


def main(raw_dir: str, output_dir: str, date_reference: date | None = None) -> None:
    """Point d'entrée batch : fusionne les fichiers DIS_PLV/DIS_RESULT de
    toutes les années trouvées sous `raw_dir` (à plat ou dans des
    sous-répertoires annuels, §2.1), utilise le référentiel DIS_COM_UDI le
    plus récent uniquement (snapshot, pas une série temporelle), et écrit
    une fiche JSON par commune sous `output_dir/communes/{code_insee}.json`
    + un `index.json` global + un `carte_scores.json` (résumé léger pour
    la carte nationale, cf. `construire_carte_scores`)."""
    date_reference = date_reference or datetime.now(timezone.utc).date()
    plv_paths = _trouver_fichiers(raw_dir, "DIS_PLV*.txt")
    result_paths = _trouver_fichiers(raw_dir, "DIS_RESULT*.txt")
    udi_path = _trouver_fichiers(raw_dir, "DIS_COM_UDI*.txt")[-1]  # référentiel réseau : année la plus récente uniquement

    detail_mesures: dict = {}
    fiches = construire_fiches(plv_paths, result_paths, udi_path, date_reference, detail_mesures=detail_mesures)
    ecrire_detail_mesures(
        detail_mesures,
        catalogue_parametres(NOMS_PESTICIDES, PESTICIDE_CODES, METABOLITES_NON_PERTINENTS, LIMITE_QUALITE_PESTICIDE,
                             seuils_alerte={code: seuil for code, _, _, seuil in parametres_historique()}),
        output_dir, FENETRE_MAX_JOURS, date_reference,
    )
    del detail_mesures

    communes_dir = os.path.join(output_dir, "communes")
    os.makedirs(communes_dir, exist_ok=True)
    for code_insee, fiche in fiches.items():
        with open(os.path.join(communes_dir, f"{code_insee}.json"), "w", encoding="utf-8") as f:
            json.dump(fiche, f, ensure_ascii=False, indent=2)

    index = {
        "genere_le": datetime.now(timezone.utc).isoformat(),
        "nb_communes_scorees": sum(1 for f in fiches.values() if f["statut_donnees"] == "complet"),
        "nb_communes_sans_donnees": sum(1 for f in fiches.values() if f["statut_donnees"] == "indisponible"),
    }
    with open(os.path.join(output_dir, "index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)

    carte_scores = construire_carte_scores(fiches)
    with open(os.path.join(output_dir, "referentiel_polluants.json"), "w", encoding="utf-8") as f:
        json.dump(referentiel_public(), f, ensure_ascii=False, indent=2)

    ecrire_vue_nationale(fiches, output_dir)

    with open(os.path.join(output_dir, "carte_scores.json"), "w", encoding="utf-8") as f:
        json.dump(carte_scores, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    main(
        raw_dir=os.path.join(PROJECT_ROOT, "data", "raw"),
        output_dir=os.path.join(PROJECT_ROOT, "public", "data"),
    )
