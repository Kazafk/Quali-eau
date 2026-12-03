"""Historique des dépassements sur 24 mois, et pénalité « mémoire » sur le score."""
from datetime import date, timedelta

from pipeline.compute_scores import calculer_fiche_commune, parametres_historique
from pipeline.historique import construire_historique, historique_bacteriologie, historique_parametre
from pipeline.models import ConclusionBacterio, Mesure

DATE_REF = date(2026, 12, 3)


def _m(valeur, jour, sous_lq=False):
    return Mesure(valeur=valeur, sous_lq=sous_lq, date_prelevement=date.fromisoformat(jour))


# Cas réel du réseau de Ternay : PFAS au-dessus de 0,1 µg/L jusqu'en octobre 2025,
# puis traitement sur charbons actifs et retour sous la limite.
PFAS_TERNAY = [
    _m(0.161, "2024-12-16"), _m(0.149, "2025-02-21"), _m(0.126, "2025-04-18"), _m(0.156, "2025-06-23"),
    _m(0.190, "2025-08-25"), _m(0.136, "2025-10-17"), _m(0.085, "2025-11-17"), _m(0.035, "2025-12-15"),
    _m(0.016, "2026-01-16"), _m(0.006, "2026-02-03"), _m(0.001, "2026-03-17"), _m(0.006, "2026-05-12"),
    _m(0.019, "2026-07-10"),
]


def _pfas(mesures, en_alerte=False):
    return historique_parametre(mesures, "PFAS (somme de 20 substances)", "8847", "µg/L", 0.1, DATE_REF, en_alerte)


def test_depassements_passes_puis_retour_sous_le_seuil():
    h = _pfas(PFAS_TERNAY)
    assert (h["nb_mesures"], h["nb_depassements"], h["statut"]) == (13, 6, "passe")
    assert (h["premier_depassement"], h["dernier_depassement"]) == ("2024-12-16", "2025-10-17")
    assert (h["valeur_max"], h["date_valeur_max"]) == (0.190, "2025-08-25")
    assert h["derniere_valeur"] == 0.019
    assert h["message"] == (
        "PFAS (somme de 20 substances) : 6 mesures sur 13 au-dessus de 0,1 µg/L, du 16/12/2024 au 17/10/2025 "
        "(maximum 0,19 µg/L le 25/08/2025). Dernière mesure : 0,019 µg/L le 10/07/2026.")


def test_aucun_depassement_pas_d_entree():
    assert _pfas([_m(0.05, "2026-03-01"), _m(0.1, "2026-06-01")]) is None  # 0,1 pile : pas un dépassement


def test_un_seul_depassement_formulation_au_singulier():
    h = _pfas([_m(0.12, "2025-09-01"), _m(0.03, "2026-06-01")])
    assert "1 mesure sur 2 au-dessus de 0,1 µg/L, le 01/09/2025" in h["message"]


def test_mesures_de_plus_de_24_mois_ignorees():
    assert _pfas([_m(0.3, "2024-11-01"), _m(0.02, "2026-06-01")]) is None  # 762 jours avant la référence
    assert _pfas([_m(0.3, "2024-12-10"), _m(0.02, "2026-06-01")]) is not None


def test_mesure_sous_lq_ne_compte_pas_comme_depassement_et_s_affiche_comme_telle():
    h = _pfas([_m(0.15, "2025-09-01"), _m(0.2, "2026-06-01", sous_lq=True)])
    assert h["nb_depassements"] == 1 and h["derniere_valeur"] is None
    assert "Dernière mesure : sous le seuil de quantification (01/06/2026)." in h["message"]


def test_statut_en_cours_quand_le_parametre_est_en_alerte():
    assert _pfas(PFAS_TERNAY, en_alerte=True)["statut"] == "en_cours"


def test_historique_bacteriologie():
    conclusions = [ConclusionBacterio(date.fromisoformat(j), c) for j, c in
                   [("2025-03-01", True), ("2025-06-10", False), ("2025-07-02", False), ("2026-09-01", True)]]
    h = historique_bacteriologie(conclusions, DATE_REF, en_alerte=False)
    assert h["nb_depassements"] == 2 and h["statut"] == "passe"
    assert h["message"] == ("Bactériologie : 2 prélèvements non conformes sur 4, du 10/06/2025 au 02/07/2025. "
                            "Dernier prélèvement : conforme (01/09/2026).")
    assert historique_bacteriologie(conclusions[:1], DATE_REF, en_alerte=False) is None


def test_ordre_alertes_en_cours_puis_plus_recentes():
    mesures = {"8847": PFAS_TERNAY, "1340": [_m(62.0, "2026-10-01"), _m(64.0, "2026-11-01")],
               "2036": [_m(130.0, "2026-02-01"), _m(40.0, "2026-10-01")]}
    entrees = construire_historique(mesures, [], parametres_historique(), DATE_REF,
                                    codes_en_alerte={"1340"}, bact_en_alerte=False)
    assert [(e["code_sandre"], e["statut"]) for e in entrees] == [
        ("1340", "en_cours"), ("2036", "passe"), ("8847", "passe")]


def test_plomb_et_metabolites_non_pertinents_absents_de_l_historique():
    codes = {code for code, *_ in parametres_historique()}
    assert "1382" not in codes and not codes & {"8865", "6894", "6895"}
    assert {"1340", "1339", "1369", "1388", "8847", "6276", "2036", "1751", "7717"} <= codes


def test_fiche_garde_la_memoire_et_le_score_en_tient_compte():
    # La fenêtre de calcul est de 365 jours (au moins 4 dates récentes) : les dépassements
    # de 2025 n'entrent plus dans la moyenne, mais l'historique les retient et retire des points.
    fiche = calculer_fiche_commune("69297", {"8847": PFAS_TERNAY}, [], DATE_REF)
    sans_score = calculer_fiche_commune("69297", {"8847": PFAS_TERNAY[7:]}, [], DATE_REF)["scores"]["boisson"]["score"]
    assert fiche["scores"]["boisson"]["veto_sanitaire"] is False  # jamais d'alerte pour un dépassement passé
    entree = fiche["historique"][0]
    assert (entree["code_sandre"], entree["statut"], entree["nb_depassements"]) == ("8847", "passe", 6)
    # 40 × min(1, 2 × 6/13) × (1 − 412/730) = 16,1 points ; s'efface 730 jours après le 17/10/2025.
    assert entree["penalite_score"] == 16.1
    assert entree["fin_penalite"] == "2027-10-17"
    assert fiche["scores"]["boisson"]["sous_scores"]["securite_sanitaire"] == 84
    assert fiche["scores"]["boisson"]["points_memoire"] == sans_score - fiche["scores"]["boisson"]["score"] > 0
    sans_passe = calculer_fiche_commune("69297", {"8847": PFAS_TERNAY[7:]}, [], DATE_REF)
    assert sans_passe["historique"] == []
    assert sans_passe["scores"]["boisson"]["sous_scores"]["securite_sanitaire"] == 96


def test_fiche_en_alerte_historique_en_cours():
    recentes = [_m(62.0, (DATE_REF - timedelta(days=j)).isoformat()) for j in (20, 50, 80, 110)]
    fiche = calculer_fiche_commune("99999", {"1340": recentes}, [], DATE_REF)
    assert fiche["scores"]["boisson"]["veto_sanitaire"] is True
    assert [(h["code_sandre"], h["statut"]) for h in fiche["historique"]] == [("1340", "en_cours")]


def test_penalite_memoire_maximale_juste_apres_un_depassement_persistant():
    from pipeline.historique import penalite_memoire
    assert penalite_memoire(10, 20, 0) == 40.0     # une mesure sur deux, hier : sécurité ramenée à 60
    assert penalite_memoire(20, 20, 0) == 40.0     # la persistance plafonne à 1


def test_penalite_memoire_decroit_lineairement_et_s_annule_a_24_mois():
    from pipeline.historique import penalite_memoire
    assert penalite_memoire(10, 20, 365) == 20.0
    assert penalite_memoire(10, 20, 730) == 0.0
    assert penalite_memoire(10, 20, 900) == 0.0


def test_penalite_memoire_faible_pour_un_depassement_isole():
    from pipeline.historique import penalite_memoire
    assert penalite_memoire(1, 20, 0) == 4.0
    assert penalite_memoire(0, 20, 0) == 0.0


def test_la_memoire_ne_penalise_pas_une_alerte_en_cours_et_retient_la_plus_forte_penalite():
    from pipeline.historique import appliquer_memoire
    entrees = [
        {"statut": "en_cours", "nb_depassements": 5, "nb_mesures": 5, "jours_depuis_dernier_depassement": 3,
         "dernier_depassement": "2026-11-30"},
        {"statut": "passe", "nb_depassements": 10, "nb_mesures": 20, "jours_depuis_dernier_depassement": 365,
         "dernier_depassement": "2025-12-03"},
        {"statut": "passe", "nb_depassements": 1, "nb_mesures": 20, "jours_depuis_dernier_depassement": 0,
         "dernier_depassement": "2026-12-03"},
    ]
    assert appliquer_memoire(entrees, DATE_REF) == 80.0
    assert [e["penalite_score"] for e in entrees] == [0, 20.0, 4.0]
    assert appliquer_memoire([entrees[0]], DATE_REF) is None


def test_la_memoire_ne_remonte_jamais_un_score():
    # Nitrates à 30 mg/L aujourd'hui (note de précaution ~77) et un dépassement isolé ancien :
    # la pénalité mémoire, plus faible, ne change rien.
    mesures = [_m(55.0, "2025-01-10")] + [_m(30.0, (DATE_REF - timedelta(days=j)).isoformat())
                                           for j in (20, 60, 100, 140, 180)]
    avec = calculer_fiche_commune("99999", {"1340": mesures}, [], DATE_REF)
    sans = calculer_fiche_commune("99999", {"1340": mesures[1:]}, [], DATE_REF)
    assert avec["historique"][0]["penalite_score"] < 1
    assert avec["scores"]["boisson"]["score"] == sans["scores"]["boisson"]["score"]
