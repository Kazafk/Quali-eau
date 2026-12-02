"""Niveau « vigilance » : repères de précaution tirés de la littérature."""
from datetime import date

import pytest

from pipeline.compute_scores import calculer_fiche_commune
from pipeline.models import Mesure
from pipeline.precaution import (
    PAR_ID, REFERENTIEL, evaluer_vigilance, note_precaution, polluants_a_revoir, referentiel_public,
)

DATE_REF = date(2026, 12, 1)


def _mesures(valeur, n=5):
    return [Mesure(valeur=valeur, sous_lq=False, date_prelevement=date(2026, 11, 1)) for _ in range(n)]


def test_note_precaution_100_au_repere_60_au_plafond_lineaire_entre_les_deux():
    assert note_precaution(4.0, 4.0, 50.0) == 100.0
    assert note_precaution(27.0, 4.0, 50.0) == 80.0
    assert note_precaution(50.0, 4.0, 50.0) == 60.0
    assert note_precaution(80.0, 4.0, 50.0) == 60.0  # au-delà : les barèmes réglementaires prennent le relais


def test_valeur_sous_le_repere_ni_vigilance_ni_penalite():
    vigilances, note = evaluer_vigilance({"nitrates": 3.0, "arsenic": 2.0})
    assert vigilances == [] and note == 100.0


def test_aucun_polluant_a_repere_mesure_pas_de_note():
    assert evaluer_vigilance({}) == ([], None)


def test_vigilance_porte_message_constat_et_source():
    vigilances, note = evaluer_vigilance({"arsenic": 7.5})
    assert note == 80.0
    v = vigilances[0]
    assert v["message"] == ("Arsenic : 7,5 µg/L en moyenne — conforme à la limite de 10 µg/L, "
                            "mais au-dessus du repère de précaution de 5 µg/L.")
    assert v["source"]["url"].startswith("https://doi.org/10.")
    assert v["constat"] == PAR_ID["arsenic"]["constat"]


def test_cadmium_toute_valeur_quantifiee_est_signalee():
    vigilances, _ = evaluer_vigilance({"cadmium": 0.4})
    assert "toute valeur quantifiée est signalée" in vigilances[0]["message"]
    assert evaluer_vigilance({"cadmium": 0.0})[0] == []


def test_manganese_sans_limite_sanitaire_reglementaire():
    vigilances, note = evaluer_vigilance({"manganese": 117.0})
    assert note == 80.0
    assert "il n'existe pas de limite sanitaire réglementaire" in vigilances[0]["message"]


def test_r471811_au_dessus_de_la_valeur_indicative_reste_une_vigilance():
    vigilances, note = evaluer_vigilance({"chlorothalonil_r471811": 1.5})
    assert note == 60.0
    assert "au-dessus de la valeur indicative de 0,9 µg/L" in vigilances[0]["message"]


def test_polluant_deja_en_alerte_n_est_pas_repete_en_vigilance():
    vigilances, note = evaluer_vigilance({"nitrates": 62.0}, codes_en_alerte={"1340"})
    assert vigilances == [] and note == 60.0


def test_fiche_conforme_mais_en_vigilance_score_abaisse_sans_veto():
    # Nitrates à 27 mg/L : conforme (< 50), mais au-dessus du repère de 4 mg/L.
    fiche = calculer_fiche_commune("99999", {"1340": _mesures(27.0)}, [], DATE_REF)
    assert fiche["scores"]["boisson"]["veto_sanitaire"] is False
    assert fiche["diagnostic_sanitaire"]["motifs"] == []
    assert fiche["scores"]["boisson"]["sous_scores"]["securite_sanitaire"] == 80
    assert [v["id"] for v in fiche["vigilance"]] == ["nitrates"]


def test_fiche_en_alerte_nitrates_un_seul_signal():
    fiche = calculer_fiche_commune("99999", {"1340": _mesures(62.0)}, [], DATE_REF)
    assert fiche["scores"]["boisson"]["veto_sanitaire"] is True
    assert fiche["vigilance"] == []


def test_fiche_manganese_devient_un_parametre_de_sante():
    fiche = calculer_fiche_commune("99999", {"1394": _mesures(117.0)}, [], DATE_REF)
    assert fiche["scores"]["boisson"]["sous_scores"]["securite_sanitaire"] == 80
    assert [v["id"] for v in fiche["vigilance"]] == ["manganese"]


def test_fiche_tout_sous_les_reperes_score_inchange():
    fiche = calculer_fiche_commune(
        "99999", {"1340": _mesures(3.0), "1369": _mesures(2.0), "8847": _mesures(0.002)}, [], DATE_REF)
    assert fiche["vigilance"] == []
    assert fiche["scores"]["boisson"]["sous_scores"]["securite_sanitaire"] == 100


@pytest.mark.parametrize("polluant", REFERENTIEL, ids=lambda p: p["id"])
def test_referentiel_coherent(polluant):
    assert polluant["statut"] in {"recherche_plus_severe", "aligne", "a_surveiller", "non_examine"}
    if polluant["statut"] in {"aligne", "a_surveiller"}:
        # Examiné mais sans repère : aucun effet sur le score, mais sourcé et daté.
        assert polluant["repere_precaution"] is None and polluant["sources"] and polluant["date_revue"]
    if polluant["statut"] == "recherche_plus_severe":
        # Un repère appliqué doit être sourcé, daté, et plus strict que la limite.
        assert polluant["repere_precaution"] is not None and polluant["plafond"] > polluant["repere_precaution"]
        assert polluant["sources"] and polluant["date_revue"]
        if polluant["limite_reglementaire"] is not None:
            assert polluant["repere_precaution"] < polluant["limite_reglementaire"]
    if polluant["statut"] == "non_examine":
        assert polluant["repere_precaution"] is None and polluant["date_revue"] is None
    for source in polluant["sources"]:
        assert source["doi"].startswith("10.") and source["reference"]


def test_polluants_a_revoir_signale_les_non_examines_et_les_revues_de_plus_d_un_an():
    assert polluants_a_revoir(date(2026, 12, 3)) == []  # tout a été examiné le 2026-12-02
    assert "Nitrates (revue du 2026-12-02)" in polluants_a_revoir(date(2028, 1, 1))
    assert len(polluants_a_revoir(date(2028, 1, 1))) == len(REFERENTIEL)


def test_polluants_a_revoir_signale_une_entree_jamais_examinee(monkeypatch):
    jamais = {"nom": "Uranium", "date_revue": None}
    monkeypatch.setattr("pipeline.precaution.REFERENTIEL", [jamais])
    assert polluants_a_revoir(date(2026, 12, 3)) == ["Uranium (jamais examiné)"]


def test_identifiants_du_referentiel_uniques():
    ids = [p["id"] for p in REFERENTIEL]
    assert len(ids) == len(set(ids)) == len(PAR_ID)


def test_turbidite_conforme_mais_au_dessus_du_repere_declenche_une_vigilance():
    # 1,25 NFU : sous la limite de 2 NFU au robinet, au-dessus du repère de 0,5 NFU.
    fiche = calculer_fiche_commune("99999", {"1295": _mesures(1.25)}, [], DATE_REF)
    assert [v["id"] for v in fiche["vigilance"]] == ["turbidite"]
    assert fiche["scores"]["boisson"]["sous_scores"]["securite_sanitaire"] == 80
    assert fiche["scores"]["boisson"]["veto_sanitaire"] is False


def test_signal_a_surveiller_n_a_aucun_effet_sur_le_score():
    # Chlorures : statut « a_surveiller », donc ni vigilance ni pénalité de sécurité.
    assert PAR_ID["chlorures"]["statut"] == "a_surveiller"
    fiche = calculer_fiche_commune("99999", {"1337": _mesures(240.0), "1340": _mesures(2.0)}, [], DATE_REF)
    assert fiche["vigilance"] == []
    assert fiche["scores"]["boisson"]["sous_scores"]["securite_sanitaire"] == 100


def test_referentiel_public_expose_les_liens_doi():
    ref = referentiel_public()
    nitrates = next(p for p in ref["polluants"] if p["id"] == "nitrates")
    assert nitrates["sources"][0]["url"] == "https://doi.org/10.1002/ijc.31306"
    assert "précaution" in ref["principe"]


def test_seuil_renforce_a_mi_chemin_entre_repere_et_plafond():
    from pipeline.precaution import seuil_renforce
    assert seuil_renforce(PAR_ID["nitrates"]) == 27.0      # (4 + 50) / 2
    assert seuil_renforce(PAR_ID["manganese"]) == 117.0    # (78 + 156) / 2, pas de limite réglementaire


def test_niveau_simple_juste_au_dessus_du_repere_renforcee_a_mi_chemin():
    assert evaluer_vigilance({"nitrates": 12.0})[0][0]["niveau"] == "simple"
    assert evaluer_vigilance({"nitrates": 27.0})[0][0]["niveau"] == "renforcee"
    assert evaluer_vigilance({"nitrates": 40.0})[0][0]["niveau"] == "renforcee"


def test_le_niveau_ne_change_pas_le_score():
    # Le score reste calculé dès le repère : le niveau n'est qu'un tri d'affichage.
    assert evaluer_vigilance({"nitrates": 12.0})[1] == pytest.approx(100 - 40 * 8 / 46)


def test_vigilances_renforcees_listees_en_premier():
    vigilances, _ = evaluer_vigilance({"nitrates": 12.0, "arsenic": 9.0, "plomb": 4.0})
    assert [(v["id"], v["niveau"]) for v in vigilances] == [
        ("arsenic", "renforcee"), ("nitrates", "simple"), ("plomb", "simple")]


def test_referentiel_public_expose_le_seuil_renforce():
    ref = {p["id"]: p for p in referentiel_public()["polluants"]}
    assert ref["nitrates"]["seuil_renforce"] == 27.0
    assert ref["cuivre"]["seuil_renforce"] is None


def test_thm_conformes_au_dessus_du_repere_vigilance_sans_veto():
    # 40 µg/L : conforme (< 100), au-dessus du repère de 20 µg/L -> note 90, vigilance simple.
    fiche = calculer_fiche_commune("99999", {"2036": _mesures(40.0)}, [], DATE_REF)
    assert fiche["scores"]["boisson"]["veto_sanitaire"] is False
    assert fiche["scores"]["boisson"]["sous_scores"]["securite_sanitaire"] == 90
    assert [(v["id"], v["niveau"]) for v in fiche["vigilance"]] == [("trihalomethanes", "simple")]


def test_thm_a_mi_chemin_de_la_limite_vigilance_renforcee():
    fiche = calculer_fiche_commune("99999", {"2036": _mesures(70.0)}, [], DATE_REF)
    assert [(v["id"], v["niveau"]) for v in fiche["vigilance"]] == [("trihalomethanes", "renforcee")]


def test_thm_au_dessus_de_la_limite_alerte_sanitaire_avec_motif():
    fiche = calculer_fiche_commune("99999", {"2036": _mesures(125.0)}, [], DATE_REF)
    assert fiche["scores"]["boisson"]["veto_sanitaire"] is True
    assert fiche["diagnostic_sanitaire"]["motifs"][0]["message"] == (
        "Trihalométhanes (4 substances) : 125 µg/L en moyenne sur la période, pour une limite de 100 µg/L.")
    assert fiche["scores"]["boisson"]["sous_scores"]["securite_sanitaire"] == 40  # 50 × 100 / 125
    assert fiche["vigilance"] == []  # déjà en alerte : pas de doublon


def test_thm_a_la_limite_exacte_pas_de_veto():
    fiche = calculer_fiche_commune("99999", {"2036": _mesures(100.0)}, [], DATE_REF)
    assert fiche["scores"]["boisson"]["veto_sanitaire"] is False


def test_thm_sous_le_repere_aucun_effet():
    fiche = calculer_fiche_commune("99999", {"2036": _mesures(12.0)}, [], DATE_REF)
    assert fiche["vigilance"] == []
    assert fiche["scores"]["boisson"]["sous_scores"]["securite_sanitaire"] == 100


def test_bromates_au_dessus_de_la_limite_alerte_avec_motif():
    fiche = calculer_fiche_commune("99999", {"1751": _mesures(12.5)}, [], DATE_REF)
    assert fiche["scores"]["boisson"]["veto_sanitaire"] is True
    assert fiche["diagnostic_sanitaire"]["motifs"][0]["message"] == (
        "Bromates : 12,5 µg/L en moyenne sur la période, pour une limite de 10 µg/L.")
    assert fiche["scores"]["boisson"]["sous_scores"]["securite_sanitaire"] == 40  # 50 × 10 / 12,5


def test_bromates_sous_la_limite_ni_alerte_ni_vigilance():
    # Pas de repère de précaution appliqué pour l'instant (statut « a_surveiller »).
    fiche = calculer_fiche_commune("99999", {"1751": _mesures(6.0), "1340": _mesures(2.0)}, [], DATE_REF)
    assert fiche["scores"]["boisson"]["veto_sanitaire"] is False
    assert fiche["vigilance"] == []
    assert fiche["scores"]["boisson"]["sous_scores"]["securite_sanitaire"] == 100
