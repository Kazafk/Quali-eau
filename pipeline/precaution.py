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
] + [
    {"id": ident, "code_sandre": code, "nom": nom, "unite": unite, "limite_reglementaire": limite,
     "repere_precaution": None, "plafond": None, "statut": "non_examine", "date_revue": None,
     "constat": "Pas encore passé en revue.", "sources": []}
    for ident, code, nom, unite, limite in [
        ("nitrites", "1339", "Nitrites", "mg/L", 0.1),
        ("nickel", "1386", "Nickel", "µg/L", 20.0),
        ("cuivre", "1392", "Cuivre", "mg/L", None),
        ("fer", "1393", "Fer", "µg/L", None),
        ("chlorures", "1337", "Chlorures", "mg/L", None),
        ("sulfates", "1338", "Sulfates", "mg/L", None),
        ("chlore", "1398, 1399", "Chlore libre et total", "mg/L", None),
        ("turbidite", "1295", "Turbidité", "NFU", None),
        ("ph", "1302", "pH", "", None),
        ("bacteriologie", "—", "Bactériologie", "", None),
    ]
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
            "valeur": round(valeur, 4), "unite": polluant["unite"],
            "repere_precaution": repere, "limite_reglementaire": limite,
            "message": f"{polluant['nom']} : {_fr(valeur)} {polluant['unite']} en moyenne — {situation}, "
                       f"mais {repere_txt}.",
            "constat": polluant["constat"],
            "source": {"reference": source["reference"], "url": f"https://doi.org/{source['doi']}"},
        })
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
            {**p, "sources": [{**s, "url": f"https://doi.org/{s['doi']}"} for s in p["sources"]]}
            for p in REFERENTIEL
        ],
    }
