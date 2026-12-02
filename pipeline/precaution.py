"""Référentiel de veille scientifique par polluant et niveau « vigilance ».

Deux niveaux coexistent dans une fiche :
- l'ALERTE SANITAIRE (`diagnostic_sanitaire`) : dépassement d'une limite
  réglementaire, inchangée ;
- la VIGILANCE (`vigilance`) : eau conforme, mais au-dessus d'un repère de
  précaution tiré de la littérature scientifique. Elle abaisse le sous-score
  de sécurité sans jamais déclencher de veto.

Règle retenue : PRINCIPE DE PRÉCAUTION. Quand des études publiées rapportent
des effets sous la limite réglementaire, le repère est le niveau le plus bas
solidement rapporté, même si d'autres études ne le confirment pas.

Chaque entrée porte sa date de revue : `polluants_a_revoir` signale celles
qui datent de plus d'un an ou n'ont jamais été examinées (voir
docs/veille-scientifique.md pour la procédure).
"""
from datetime import date

DELAI_REVUE_JOURS = 365

# statut :
#   "recherche_plus_severe"  -> repère de précaution appliqué (vigilance + score)
#   "aligne"                 -> la réglementation est au moins aussi stricte que la littérature
#   "a_surveiller"           -> signal dans la littérature, mais pas de seuil exploitable
#                               (ou paramètre pas encore suivi) : aucun effet sur le score
#   "non_examine"            -> pas encore passé en revue
#
# `plafond` : valeur à laquelle la note de précaution atteint son plancher (60).
# C'est la limite réglementaire quand il y en a une, sinon 2 × le repère.
REFERENTIEL = [
    {
        "id": "nitrates", "code_sandre": "1340", "nom": "Nitrates", "unite": "mg/L",
        "limite_reglementaire": 50.0, "repere_precaution": 4.0, "plafond": 50.0,
        "statut": "recherche_plus_severe", "date_revue": "2026-12-02",
        "constat": "La limite de 50 mg/L protège le nourrisson de la méthémoglobinémie, pas des effets "
                   "chroniques. Une cohorte danoise de 1,7 million de personnes rapporte un sur-risque de "
                   "cancer colorectal dès 3,87 mg/L ; une méta-analyse ne confirme pas ce lien.",
        "sources": [
            {"reference": "Schullehner et al., 2018, International Journal of Cancer", "doi": "10.1002/ijc.31306"},
            {"reference": "Ward et al., 2018, Int. J. Environ. Res. Public Health", "doi": "10.3390/ijerph15071557"},
            {"reference": "Picetti et al., 2022, Environmental Research (ne confirme pas)", "doi": "10.1016/j.envres.2022.112988"},
        ],
    },
    {
        "id": "arsenic", "code_sandre": "1369", "nom": "Arsenic", "unite": "µg/L",
        "limite_reglementaire": 10.0, "repere_precaution": 5.0, "plafond": 10.0,
        "statut": "recherche_plus_severe", "date_revue": "2026-12-02",
        "constat": "Sur-risque cardiovasculaire rapporté sous 10 µg/L (dont +20 % de maladie coronarienne "
                   "entre 5 et 10 µg/L) ; aucun seuil sûr identifié.",
        "sources": [
            {"reference": "Medgyesi et al., 2024, Environmental Health Perspectives", "doi": "10.1289/ehp14410"},
            {"reference": "Xu, Mondal & Polya, 2020, Int. J. Environ. Res. Public Health", "doi": "10.3390/ijerph17072536"},
            {"reference": "D'Ippoliti et al., 2015, PLoS ONE", "doi": "10.1371/journal.pone.0138182"},
        ],
    },
    {
        "id": "plomb", "code_sandre": "1382", "nom": "Plomb", "unite": "µg/L",
        "limite_reglementaire": 10.0, "repere_precaution": 3.0, "plafond": 10.0,
        "statut": "recherche_plus_severe", "date_revue": "2026-12-02",
        "constat": "Aucun seuil pour les effets neurologiques chez l'enfant ; la plombémie des jeunes "
                   "enfants augmente dès 3,3 µg/L dans l'eau du robinet.",
        "sources": [
            {"reference": "Levallois et al., 2018, Current Environmental Health Reports", "doi": "10.1007/s40572-018-0193-0"},
            {"reference": "Levallois et al., 2013, J. Expo. Sci. Environ. Epidemiol.", "doi": "10.1038/jes.2012.129"},
        ],
    },
    {
        "id": "cadmium", "code_sandre": "1388", "nom": "Cadmium", "unite": "µg/L",
        "limite_reglementaire": 5.0, "repere_precaution": 0.0, "plafond": 5.0,
        "statut": "recherche_plus_severe", "date_revue": "2026-12-02",
        "constat": "Cancérogène : aucun niveau d'exposition sûr ne peut être défini, l'exposition doit "
                   "être aussi basse que possible. Toute valeur quantifiée est signalée.",
        "sources": [
            {"reference": "Nordberg et al., 2018, Pure and Applied Chemistry (rapport IUPAC)", "doi": "10.1515/pac-2016-0910"},
        ],
    },
    {
        "id": "pfas", "code_sandre": "8847", "nom": "PFAS (somme de 20 substances)", "unite": "µg/L",
        "limite_reglementaire": 0.1, "repere_precaution": 0.004, "plafond": 0.1,
        "statut": "recherche_plus_severe", "date_revue": "2026-12-02",
        "constat": "La dose tolérable de l'EFSA (4 PFAS) est très inférieure à ce que permet la limite "
                   "européenne ; le Danemark retient 2 ng/L et la Suède 4 ng/L pour la somme de ces 4 PFAS. "
                   "Faute de cette somme dans les données, le repère de 4 ng/L est appliqué à la somme des 20 "
                   "(approximation prudente).",
        "sources": [
            {"reference": "EFSA CONTAM Panel, 2020, EFSA Journal", "doi": "10.2903/j.efsa.2020.6223"},
            {"reference": "Grung et al., 2024, Science of the Total Environment", "doi": "10.1016/j.scitotenv.2024.174550"},
            {"reference": "Reinikainen et al., 2024, Environment International (juge la dose EFSA trop prudente)", "doi": "10.1016/j.envint.2024.108614"},
        ],
    },
    {
        "id": "manganese", "code_sandre": "1394", "nom": "Manganèse", "unite": "µg/L",
        "limite_reglementaire": None, "repere_precaution": 78.0, "plafond": 156.0,
        "statut": "recherche_plus_severe", "date_revue": "2026-12-02",
        "constat": "Associé à des déficits de QI chez l'enfant : 78 µg/L est la borne basse de la "
                   "concentration associée à une baisse de 1 % du QI de performance. Résultats moins nets à "
                   "faible dose.",
        "sources": [
            {"reference": "Kullar et al., 2019, Environment International", "doi": "10.1016/j.envint.2019.05.083"},
            {"reference": "Bouchard et al., 2017, NeuroToxicology (pas d'association nette à faible dose)", "doi": "10.1016/j.neuro.2017.07.024"},
        ],
    },
    {
        "id": "chlorothalonil_r471811", "code_sandre": "8865", "nom": "Chlorothalonil R471811", "unite": "µg/L",
        "limite_reglementaire": 0.9, "repere_precaution": 0.1, "plafond": 0.9,
        "statut": "recherche_plus_severe", "date_revue": "2026-12-02",
        "constat": "Classé non pertinent par l'Anses (valeur indicative 0,9 µg/L), mais aucune étude "
                   "toxicologique propre n'a été trouvée : son classement initial découlait de la "
                   "cancérogénicité du chlorothalonil. Signalé dès 0,1 µg/L, seuil appliqué en Suisse.",
        "sources": [
            {"reference": "EFSA, 2018, EFSA Journal", "doi": "10.2903/j.efsa.2018.5126"},
            {"reference": "Kiefer et al., 2020, Water Research", "doi": "10.1016/j.watres.2020.116066"},
        ],
    },
    {
        "id": "metazachlore_esa_oxa", "code_sandre": "6895, 6894", "nom": "Métazachlore ESA et OXA", "unite": "µg/L",
        "limite_reglementaire": 0.9, "repere_precaution": None, "plafond": None,
        "statut": "aligne", "date_revue": "2026-12-02",
        "constat": "L'EFSA les juge non toxicologiquement pertinents sur la base d'études dédiées "
                   "(ni cancérogénicité ni toxicité générale partagées avec le métazachlore).",
        "sources": [{"reference": "EFSA, 2017, EFSA Journal", "doi": "10.2903/j.efsa.2017.4833"}],
    },
    {
        "id": "pesticides", "code_sandre": "6276 et molécules", "nom": "Pesticides et métabolites pertinents", "unite": "µg/L",
        "limite_reglementaire": 0.1, "repere_precaution": None, "plafond": None,
        "statut": "aligne", "date_revue": "2026-12-02",
        "constat": "La limite de 0,1 µg/L par molécule est déjà plus stricte que les valeurs "
                   "toxicologiques par substance de l'OMS.",
        "sources": [{"reference": "Voutchkova et al., 2021, GEUS Bulletin", "doi": "10.34194/geusb.v47.6090"}],
    },
    {
        "id": "durete", "code_sandre": "1345", "nom": "Dureté (TH)", "unite": "°f",
        "limite_reglementaire": None, "repere_precaution": None, "plafond": None,
        "statut": "aligne", "date_revue": "2026-12-02",
        "constat": "Aucun risque sanitaire : une eau dure est au contraire associée à une moindre "
                   "mortalité cardiovasculaire. Conséquence : il est conseillé de ne pas boire l'eau adoucie.",
        "sources": [
            {"reference": "Bykowska-Derda et al., 2023, Foods", "doi": "10.3390/foods12173255"},
            {"reference": "Tian et al., 2025, Environmental Health", "doi": "10.1186/s12940-025-01166-7"},
        ],
    },
]

# Revue du 2026-12-02 des dix paramètres restants (une requête par polluant).
REFERENTIEL += [
    {
        "id": "turbidite", "code_sandre": "1295", "nom": "Turbidité", "unite": "NFU",
        "limite_reglementaire": 2.0, "repere_precaution": 0.5, "plafond": 2.0,
        "statut": "recherche_plus_severe", "date_revue": "2026-12-02",
        "constat": "La turbidité de l'eau distribuée est associée aux gastro-entérites dans 11 villes "
                   "sur 17 étudiées, y compris pour des eaux filtrées et conformes ; l'association est plus "
                   "forte aux turbidités élevées, mais elle n'est pas retrouvée partout. La littérature ne "
                   "fixe pas de seuil : le repère est la référence de qualité la plus stricte en usage "
                   "(0,5 NFU en sortie de traitement), la limite étant de 2 NFU au robinet.",
        "sources": [
            {"reference": "Beaudeau, 2018, Int. J. Environ. Res. Public Health", "doi": "10.3390/ijerph15050867"},
            {"reference": "De Roos et al., 2017, Environmental Health Perspectives", "doi": "10.1289/ehp1090"},
            {"reference": "Tinker et al., 2008, J. Expo. Sci. Environ. Epidemiol. (pas d'association pour l'eau filtrée)", "doi": "10.1038/jes.2008.68"},
        ],
    },
    {
        "id": "trihalomethanes", "code_sandre": "2036", "nom": "Trihalométhanes (4 substances)", "unite": "µg/L",
        "limite_reglementaire": 100.0, "repere_precaution": 20.0, "plafond": 100.0,
        "statut": "recherche_plus_severe", "date_revue": "2026-12-02",
        "constat": "Sous-produits de la chloration. Une méta-analyse rapporte un sur-risque de cancer de "
                   "la vessie au-dessus de 41 µg/L, sous la limite européenne de 100 µg/L ; une cohorte "
                   "suédoise ne trouve aucun lien sous 20 µg/L, niveau retenu comme repère.",
        "sources": [
            {"reference": "Helte et al., 2025, Environmental Health Perspectives", "doi": "10.1289/ehp14505"},
            {"reference": "Helte et al., 2021, ISEE Conference Abstracts (pas de lien sous 20 µg/L)", "doi": "10.1289/isee.2021.o-to-077"},
        ],
    },
    {
        "id": "bromates", "code_sandre": "1751", "nom": "Bromates", "unite": "µg/L",
        "limite_reglementaire": 10.0, "repere_precaution": None, "plafond": None,
        "statut": "a_surveiller", "date_revue": "2026-12-02",
        "constat": "Paramètre suivi : alerte au-delà de la limite réglementaire de 10 µg/L. "
                   "Constat de la revue de littérature à compléter ; aucun repère de précaution n'est "
                   "appliqué pour l'instant.",
        "sources": [
            {"reference": "Röhl et al., 2022, Archives of Toxicology", "doi": "10.1007/s00204-022-03255-9"},
            {"reference": "Fawell & Walker, 2006, Toxicology", "doi": "10.1016/j.tox.2005.12.019"},
            {"reference": "Bull & Cotruvo, 2014, Ozone: Science & Engineering", "doi": "10.1080/01919512.2014.941762"},
        ],
    },
    {
        "id": "chlore", "code_sandre": "1398, 1399", "nom": "Chlore libre et total", "unite": "mg/L",
        "limite_reglementaire": None, "repere_precaution": None, "plafond": None,
        "statut": "a_surveiller", "date_revue": "2026-12-02",
        "constat": "Un essai randomisé chez 197 nourrissons trouve que l'eau chlorée enrichit les fonctions "
                   "de résistance aux antibiotiques du microbiote intestinal, sans en changer la composition "
                   "d'ensemble. Signal récent, sans seuil exploitable ; la chloration reste indispensable.",
        "sources": [
            {"reference": "Parkin et al., 2026, Communications Medicine", "doi": "10.1038/s43856-026-01626-2"},
            {"reference": "Chen et al., 2026, Journal of Hazardous Materials", "doi": "10.1016/j.jhazmat.2026.141965"},
        ],
    },
    {
        "id": "chlorures", "code_sandre": "1337", "nom": "Chlorures", "unite": "mg/L",
        "limite_reglementaire": 250.0, "repere_precaution": None, "plafond": None,
        "statut": "a_surveiller", "date_revue": "2026-12-02",
        "constat": "La salinité de l'eau (chlorure de sodium) est associée à une pression artérielle plus "
                   "élevée dans environ la moitié des études. C'est le sodium, non mesuré ici, qui est en "
                   "cause : pas de seuil exploitable sur les chlorures.",
        "sources": [
            {"reference": "Xeni et al., 2023, Environmental Research: Health", "doi": "10.1088/2752-5309/ace076"},
            {"reference": "Rosinger et al., 2025, Hypertension", "doi": "10.1161/hypertensionaha.125.24751"},
        ],
    },
    {
        "id": "bacteriologie", "code_sandre": "—", "nom": "Bactériologie", "unite": "",
        "limite_reglementaire": None, "repere_precaution": None, "plafond": None,
        "statut": "a_surveiller", "date_revue": "2026-12-02",
        "constat": "Les bactéries indicatrices (E. coli, entérocoques) prédisent mal la présence de virus "
                   "et de protozoaires : des pathogènes sont détectés dans des eaux conformes. Pas de seuil "
                   "exploitable avec les données du contrôle sanitaire ; la vigilance sur la turbidité "
                   "compense en partie.",
        "sources": [
            {"reference": "Richiardi et al., 2023, Water", "doi": "10.3390/w15162964"},
            {"reference": "Salvador et al., 2020, Water", "doi": "10.3390/w12102824"},
        ],
    },
    {
        "id": "nitrites", "code_sandre": "1339", "nom": "Nitrites", "unite": "mg/L",
        "limite_reglementaire": 0.5, "repere_precaution": None, "plafond": None,
        "statut": "aligne", "date_revue": "2026-12-02",
        "constat": "Très peu d'études portent sur les nitrites de l'eau eux-mêmes (4 sur 59 dans une "
                   "méta-analyse). Le site alerte déjà dès 0,1 mg/L (limite en sortie de traitement), soit "
                   "plus bas que la limite au robinet de 0,5 mg/L et que la valeur guide de l'OMS (3 mg/L).",
        "sources": [
            {"reference": "Picetti et al., 2022, Environmental Research", "doi": "10.1016/j.envres.2022.112988"},
            {"reference": "Christensen et al., 2025, J. Toxicol. Environ. Health B", "doi": "10.1080/10937404.2025.2559344"},
        ],
    },
    {
        "id": "nickel", "code_sandre": "1386", "nom": "Nickel", "unite": "µg/L",
        "limite_reglementaire": 20.0, "repere_precaution": None, "plafond": None,
        "statut": "aligne", "date_revue": "2026-12-02",
        "constat": "L'EFSA fixe une dose journalière tolérable de 13 µg/kg ; à 20 µg/L, l'eau en apporte "
                   "une faible part. Réserve : les personnes sensibilisées au nickel peuvent réagir à de "
                   "faibles doses prises à jeun.",
        "sources": [
            {"reference": "EFSA CONTAM Panel, 2020, EFSA Journal", "doi": "10.2903/j.efsa.2020.6268"},
            {"reference": "Haber et al., 2017, Regulatory Toxicology and Pharmacology", "doi": "10.1016/j.yrtph.2017.03.011"},
        ],
    },
    {
        "id": "cuivre", "code_sandre": "1392", "nom": "Cuivre", "unite": "mg/L",
        "limite_reglementaire": 2.0, "repere_precaution": None, "plafond": None,
        "statut": "aligne", "date_revue": "2026-12-02",
        "constat": "Un essai randomisé chez le nourrisson ne trouve aucun effet indésirable à 2 mg/L ; "
                   "les troubles digestifs apparaissent au-delà de 3 mg/L chez l'adulte.",
        "sources": [
            {"reference": "Olivares et al., 1998, J. Pediatr. Gastroenterol. Nutr.", "doi": "10.1002/j.1536-4801.1998.tb00768.x"},
            {"reference": "Taylor et al., 2019, Environmental Management", "doi": "10.1007/s00267-019-01234-y"},
        ],
    },
    {
        "id": "fer", "code_sandre": "1393", "nom": "Fer", "unite": "µg/L",
        "limite_reglementaire": 200.0, "repere_precaution": None, "plafond": None,
        "statut": "aligne", "date_revue": "2026-12-02",
        "constat": "La référence de 200 µg/L est d'abord esthétique. Les études rapportant des effets "
                   "portent sur des teneurs bien plus élevées ou sont de faible qualité ; une revue russe "
                   "recommande de ne pas dépasser 300 µg/L.",
        "sources": [
            {"reference": "Egorova & Kanatnikova, 2020, Hygiene and Sanitation", "doi": "10.47470/0016-9900-2020-99-5-504-508"},
            {"reference": "Browning et al., 2025, PLOS Water", "doi": "10.1371/journal.pwat.0000234"},
        ],
    },
    {
        "id": "sulfates", "code_sandre": "1338", "nom": "Sulfates", "unite": "mg/L",
        "limite_reglementaire": 250.0, "repere_precaution": None, "plafond": None,
        "statut": "aligne", "date_revue": "2026-12-02",
        "constat": "Effet laxatif rapporté à des teneurs élevées, sans seuil établi ; rien sous la "
                   "référence de 250 mg/L.",
        "sources": [
            {"reference": "Backer, 2000, Critical Reviews in Clinical Laboratory Sciences", "doi": "10.1080/10408360091174259"},
        ],
    },
    {
        "id": "ph", "code_sandre": "1302", "nom": "pH", "unite": "",
        "limite_reglementaire": None, "repere_precaution": None, "plafond": None,
        "statut": "aligne", "date_revue": "2026-12-02",
        "constat": "Pas d'effet sanitaire direct dans la plage 6,5 – 9. Un pH bas accroît la libération "
                   "de plomb et de cuivre par les canalisations : ce risque est suivi par ces métaux.",
        "sources": [
            {"reference": "Ng & Lin, 2015, Environmental Chemistry", "doi": "10.1071/en15156"},
            {"reference": "Hsu et al., 2024, Environmental Pollution", "doi": "10.1016/j.envpol.2024.124154"},
        ],
    },
]

PAR_ID = {p["id"]: p for p in REFERENTIEL}
NOTE_PLANCHER = 60.0


def _fr(valeur: float) -> str:
    return f"{valeur:.3g}".replace(".", ",")


def note_precaution(valeur: float, repere: float, plafond: float) -> float:
    """Note de précaution d'un polluant : 100 jusqu'au repère, puis décroissance
    linéaire jusqu'à 60 au plafond (la limite réglementaire quand elle existe),
    et 60 au-delà — où les barèmes réglementaires, plus sévères, prennent le relais."""
    if valeur <= repere:
        return 100.0
    if valeur >= plafond:
        return NOTE_PLANCHER
    return 100.0 - (100.0 - NOTE_PLANCHER) * (valeur - repere) / (plafond - repere)


def seuil_renforce(polluant: dict) -> float:
    """Seuil à partir duquel une vigilance est dite « renforcée » : à mi-chemin
    entre le repère de précaution et le plafond (la limite réglementaire quand
    elle existe). En dessous, la vigilance est « simple » : l'eau est plus proche
    du repère que de la limite. Sert uniquement à hiérarchiser l'affichage — avec
    un repère nitrates à 4 mg/L, 71 % des communes sont en vigilance, ce qui ne
    distingue plus rien ; le score, lui, reste calculé dès le repère."""
    return polluant.get("repere_renforce", (polluant["repere_precaution"] + polluant["plafond"]) / 2)


def evaluer_vigilance(valeurs: dict, codes_en_alerte: set = frozenset()) -> tuple[list, float | None]:
    """`valeurs` : id de polluant -> moyenne pondérée de la fenêtre (absent si non
    mesuré). Retourne (liste des vigilances, note de précaution minimale ou None
    si aucun polluant à repère n'est mesuré). Un polluant déjà en alerte
    sanitaire n'est pas répété en vigilance."""
    vigilances, notes = [], []
    for ident, valeur in valeurs.items():
        polluant = PAR_ID.get(ident)
        if polluant is None or polluant["repere_precaution"] is None or valeur is None:
            continue
        repere, limite = polluant["repere_precaution"], polluant["limite_reglementaire"]
        notes.append(note_precaution(valeur, repere, polluant["plafond"]))
        if valeur <= repere or polluant["code_sandre"] in codes_en_alerte:
            continue
        if limite is None:
            situation = "il n'existe pas de limite sanitaire réglementaire"
        elif valeur > limite:
            situation = f"au-dessus de la valeur indicative de {_fr(limite)} {polluant['unite']}"
        else:
            situation = f"conforme à la limite de {_fr(limite)} {polluant['unite']}"
        repere_txt = ("toute valeur quantifiée est signalée" if repere == 0
                      else f"au-dessus du repère de précaution de {_fr(repere)} {polluant['unite']}")
        source = polluant["sources"][0]
        vigilances.append({
            "id": ident, "parametre": polluant["nom"], "code_sandre": polluant["code_sandre"],
            "niveau": "renforcee" if valeur >= seuil_renforce(polluant) else "simple",
            "valeur": round(valeur, 4), "unite": polluant["unite"],
            "repere_precaution": repere, "limite_reglementaire": limite,
            "message": f"{polluant['nom']} : {_fr(valeur)} {polluant['unite']} en moyenne — {situation}, "
                       f"mais {repere_txt}.",
            "constat": polluant["constat"],
            "source": {"reference": source["reference"], "url": f"https://doi.org/{source['doi']}"},
        })
    vigilances.sort(key=lambda v: v["niveau"] != "renforcee")  # renforcées d'abord, ordre stable
    return vigilances, (min(notes) if notes else None)


def polluants_a_revoir(aujourdhui: date) -> list[str]:
    """Noms des polluants jamais examinés ou dont la revue a plus d'un an."""
    a_revoir = []
    for p in REFERENTIEL:
        if p["date_revue"] is None:
            a_revoir.append(f"{p['nom']} (jamais examiné)")
        elif (aujourdhui - date.fromisoformat(p["date_revue"])).days > DELAI_REVUE_JOURS:
            a_revoir.append(f"{p['nom']} (revue du {p['date_revue']})")
    return a_revoir


def referentiel_public() -> dict:
    """Contenu de data/referentiel_polluants.json (page méthodologie)."""
    return {
        "principe": "Principe de précaution : quand des études publiées rapportent des effets sous la "
                    "limite réglementaire, le repère retenu est le niveau le plus bas solidement rapporté.",
        "polluants": [
            {**p, "seuil_renforce": seuil_renforce(p) if p["repere_precaution"] is not None else None,
             "sources": [{**s, "url": f"https://doi.org/{s['doi']}"} for s in p["sources"]]}
            for p in REFERENTIEL
        ],
    }
