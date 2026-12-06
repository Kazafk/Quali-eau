"""Détail des mesures connues, par réseau, et composition de l'eau."""
import json
import os
from datetime import date

from pipeline.compute_scores import (LIMITE_QUALITE_PESTICIDE, METABOLITES_NON_PERTINENTS, NOMS_PESTICIDES,
                                     PESTICIDE_CODES, CODES_CONSOMMES, construire_fiches, parametres_historique)
from pipeline.detail_mesures import CODES_COMPOSITION, catalogue_parametres, detail_reseau, ecrire_detail_mesures
from pipeline.models import ConclusionBacterio, Mesure

DATE_REF = date(2026, 12, 3)
BASE = date(2024, 12, 3)
FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "fixtures")


def _catalogue():
    return catalogue_parametres(NOMS_PESTICIDES, PESTICIDE_CODES, METABOLITES_NON_PERTINENTS, LIMITE_QUALITE_PESTICIDE,
                                seuils_alerte={code: seuil for code, _, _, seuil in parametres_historique()})


def test_le_catalogue_couvre_les_parametres_des_scores_et_ceux_de_la_composition():
    codes = [p["code"] for p in _catalogue()]
    assert set(codes) == set(CODES_CONSOMMES) | CODES_COMPOSITION
    assert len(codes) == len(set(codes))
    assert not CODES_COMPOSITION & set(CODES_CONSOMMES)  # la composition ne touche pas aux scores


def test_le_seuil_du_detail_est_celui_qui_declenche_l_alerte_du_site():
    par_code = {p["code"]: p for p in _catalogue()}
    assert par_code["1339"]["limite"] == 0.1      # nitrites : seuil d'alerte du site
    assert par_code["8847"]["limite"] == 0.1 and par_code["1340"]["limite"] == 50.0
    assert par_code["8865"]["limite"] == 0.9      # métabolite non pertinent : valeur indicative
    assert par_code["7073"]["limite"] == 1.5      # fluorures : limite lue dans les fichiers DIS


def test_la_composition_n_a_ni_seuil_d_alerte_ni_repere_mais_peut_porter_une_reference():
    par_code = {p["code"]: p for p in _catalogue()}
    for code in ("1374", "1372", "1347", "1327", "1367"):
        assert par_code[code]["groupe"] == "composition"
        assert par_code[code]["limite"] is None and par_code[code]["repere"] is None
    assert "200 mg/L" in par_code["1375"]["reference"]
    assert par_code["1340"]["groupe"] == "polluants" and par_code["1398"]["groupe"] == "traitement"


def test_le_detail_liste_les_mesures_de_la_plus_recente_a_la_plus_ancienne():
    mesures = {"8847": [Mesure(0.19, False, date(2025, 8, 25)), Mesure(0.035, False, date(2026, 10, 9)),
                        Mesure(0.002, True, date(2026, 1, 5))],
               "1374": [Mesure(99.6, False, date(2026, 10, 9))],
               "9999": [Mesure(1.0, False, date(2026, 1, 1))]}  # code inconnu : ignoré
    detail = detail_reseau(mesures, [ConclusionBacterio(date(2026, 10, 9), True),
                                     ConclusionBacterio(date(2026, 11, 2), False)], _catalogue(), BASE)
    assert detail["base"] == "2024-12-03"
    assert [p["code"] for p in detail["parametres"]] == ["1374", "8847"]  # composition d'abord
    pfas = detail["parametres"][1]
    j = lambda d: (d - BASE).days
    assert pfas["mesures"] == [[j(date(2026, 10, 9)), 0.035], [j(date(2026, 1, 5)), 0.002, 1],
                               [j(date(2025, 8, 25)), 0.19]]
    assert (pfas["limite"], pfas["repere"], pfas["unite"]) == (0.1, 0.004, "µg/L")
    assert detail["bacteriologie"] == [[j(date(2026, 11, 2)), 0], [j(date(2026, 10, 9)), 1]]


def test_un_fichier_par_reseau_et_un_bilan(tmp_path):
    detail = {
        "R1": ({"1340": [Mesure(12.34567, False, date(2026, 5, 1))], "1303": [Mesure(353.0, False, date(2026, 5, 1))]},
               [ConclusionBacterio(date(2020, 1, 1), False)]),  # hors des 24 mois : écartée
        "R2": ({}, []),                                          # rien à écrire
    }
    bilan = ecrire_detail_mesures(detail, _catalogue(), str(tmp_path), 730, DATE_REF)
    assert bilan["nb_reseaux"] == 1 and bilan["nb_mesures"] == 2
    texte = (tmp_path / "mesures" / "R1.json").read_text(encoding="utf-8")
    contenu = json.loads(texte)
    jour = (date(2026, 5, 1) - BASE).days
    assert [p["mesures"] for p in contenu["parametres"]] == [[[jour, 353]], [[jour, 12.35]]]
    assert f"[{jour},353]" in texte  # entier écrit sans décimale
    assert contenu["bacteriologie"] == []
    assert not (tmp_path / "mesures" / "R2.json").exists()


def test_la_composition_ne_change_ni_les_scores_ni_le_statut_des_reseaux():
    args = dict(
        plv_paths=[os.path.join(FIXTURES_DIR, "DIS_PLV_sample.txt")],
        result_paths=[os.path.join(FIXTURES_DIR, "DIS_RESULT_sample.txt")],
        udi_path=os.path.join(FIXTURES_DIR, "DIS_COM_UDI_sample.txt"), date_reference=date(2026, 8, 5))
    detail = {}
    assert construire_fiches(**args) == construire_fiches(**args, detail_mesures=detail)
    assert detail
