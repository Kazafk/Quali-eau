"""Vue nationale par polluant : niveau d'exposition de chaque commune."""
import json
from datetime import date, timedelta

from pipeline.compute_scores import PESTICIDE_CODES, calculer_fiche_commune
from pipeline.dis_parser import Mesure
from pipeline.vue_nationale import construire_vue_nationale, ecrire_vue_nationale, evaluer_exposition

DATE_REF = date(2026, 12, 3)


def _m(valeur, jours):
    return Mesure(code_reseau="R", date_prelevement=DATE_REF - timedelta(days=jours), valeur=valeur, sous_lq=False)


def _serie(valeur, jours=(20, 60, 100, 140, 180)):
    return [_m(valeur, j) for j in jours]


def test_un_polluant_non_recherche_est_absent_et_un_polluant_sans_signal_vaut_1():
    fiche = calculer_fiche_commune("01001", {"1340": _serie(2.0)}, [], DATE_REF)
    assert fiche["exposition"]["nitrates"] == {"niveau": 1, "valeur": 2.0}
    assert "pfas" not in fiche["exposition"]  # jamais recherché : ni « exposé » ni « sans signal »


def test_pfas_recherches_sans_rien_trouver_valent_1():
    fiche = calculer_fiche_commune("01001", {"8847": _serie(0.0)}, [], DATE_REF)
    assert fiche["exposition"]["pfas"] == {"niveau": 1, "valeur": 0.0}


def test_les_niveaux_suivent_vigilance_vigilance_renforcee_et_alerte():
    def niveau(valeur):
        return calculer_fiche_commune("01001", {"8847": _serie(valeur)}, [], DATE_REF)["exposition"]["pfas"]["niveau"]
    assert niveau(0.01) == 2    # au-dessus du repère de 0,004 µg/L
    assert niveau(0.08) == 3    # au-delà de la mi-distance repère -> limite
    assert niveau(0.15) == 5    # limite de 0,1 µg/L dépassée


def test_un_depassement_passe_vaut_4_meme_si_la_teneur_actuelle_est_faible():
    mesures = [_m(0.15, j) for j in (400, 430, 460)] + _serie(0.002)
    fiche = calculer_fiche_commune("69297", {"8847": mesures}, [], DATE_REF)
    assert fiche["scores"]["boisson"]["veto_sanitaire"] is False
    assert fiche["exposition"]["pfas"]["niveau"] == 4


def test_une_molecule_pesticide_en_alerte_classe_le_theme_pesticides_en_alerte():
    code = sorted(PESTICIDE_CODES)[0]
    fiche = calculer_fiche_commune("01001", {code: _serie(0.3)}, [], DATE_REF)
    assert fiche["exposition"]["pesticides"]["niveau"] == 5
    assert fiche["exposition"]["pesticides"]["valeur"] == 0.3


def test_un_plomb_isole_classe_le_theme_plomb_en_depassement_recent():
    exposition = evaluer_exposition({"plomb": 1.0}, [], [], [], [{"code_parametre": "1382"}])
    assert exposition["plomb"]["niveau"] == 4


def test_la_vue_nationale_compte_les_communes_par_niveau(tmp_path):
    fiches = {
        "A": {"statut_donnees": "complet", "exposition": {"pfas": {"niveau": 5, "valeur": 0.2}}},
        "B": {"statut_donnees": "complet", "exposition": {"pfas": {"niveau": 1, "valeur": 0.0}}},
        "C": {"statut_donnees": "complet", "exposition": {}},
        "D": {"statut_donnees": "indisponible", "scores": None},
    }
    index, cartes = construire_vue_nationale(fiches)
    assert cartes["pfas"] == {"A": [5, 0.2], "B": [1, 0.0]}
    pfas = next(t for t in index["themes"] if t["id"] == "pfas")
    assert pfas["nb_communes"] == {"5": 1, "4": 0, "3": 0, "2": 0, "1": 1, "0": 1}
    assert pfas["repere_precaution"] == 0.004 and pfas["limite_reglementaire"] == 0.1
    ecrire_vue_nationale(fiches, str(tmp_path))
    assert json.loads((tmp_path / "polluants" / "pfas.json").read_text(encoding="utf-8")) == cartes["pfas"]
    from pipeline.check_output import verifier
    assert not [e for e in verifier(str(tmp_path)) if "polluant" in e]
