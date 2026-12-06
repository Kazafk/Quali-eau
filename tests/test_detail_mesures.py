"""Détail des mesures connues, par réseau."""
import json
from datetime import date

from pipeline.compute_scores import (LIMITE_QUALITE_PESTICIDE, METABOLITES_NON_PERTINENTS, NOMS_PESTICIDES,
                                     PESTICIDE_CODES, CODES_CONSOMMES, parametres_historique)
from pipeline.detail_mesures import catalogue_parametres, detail_reseau, ecrire_detail_mesures
from pipeline.models import ConclusionBacterio, Mesure

DATE_REF = date(2026, 12, 3)


def _catalogue():
    return catalogue_parametres(NOMS_PESTICIDES, PESTICIDE_CODES, METABOLITES_NON_PERTINENTS, LIMITE_QUALITE_PESTICIDE,
                                seuils_alerte={code: seuil for code, _, _, seuil in parametres_historique()})


def test_le_catalogue_couvre_tous_les_parametres_exploites_par_le_site():
    assert {c[0] for c in _catalogue()} == set(CODES_CONSOMMES)


def test_le_seuil_du_detail_est_celui_qui_declenche_l_alerte_du_site():
    seuils = {code: seuil for code, _, _, seuil, _ in _catalogue()}
    assert seuils["1339"] == 0.1      # nitrites : seuil d'alerte du site
    assert seuils["8847"] == 0.1 and seuils["1340"] == 50.0
    assert seuils["8865"] == 0.9      # métabolite non pertinent : valeur indicative


def test_le_detail_liste_les_mesures_de_la_plus_recente_a_la_plus_ancienne():
    mesures = {"8847": [Mesure(0.19, False, date(2025, 8, 25)), Mesure(0.035, False, date(2026, 10, 9)),
                        Mesure(0.002, True, date(2026, 1, 5))],
               "9999": [Mesure(1.0, False, date(2026, 1, 1))]}  # code inconnu : ignoré
    detail = detail_reseau(mesures, [ConclusionBacterio(date(2026, 10, 9), True),
                                     ConclusionBacterio(date(2026, 11, 2), False)], _catalogue())
    assert [p["code"] for p in detail["parametres"]] == ["8847"]
    pfas = detail["parametres"][0]
    assert pfas["mesures"] == [["2026-10-09", 0.035, 0], ["2026-01-05", 0.002, 1], ["2025-08-25", 0.19, 0]]
    assert (pfas["limite"], pfas["repere"], pfas["unite"]) == (0.1, 0.004, "µg/L")
    assert detail["bacteriologie"] == [["2026-11-02", 0], ["2026-10-09", 1]]


def test_un_fichier_par_reseau_et_un_bilan(tmp_path):
    detail = {
        "R1": ({"1340": [Mesure(12.34567, False, date(2026, 5, 1))]},
               [ConclusionBacterio(date(2020, 1, 1), False)]),  # hors des 24 mois : écartée
        "R2": ({}, []),                                          # rien à écrire
    }
    bilan = ecrire_detail_mesures(detail, _catalogue(), str(tmp_path), 730, DATE_REF)
    assert bilan["nb_reseaux"] == 1 and bilan["nb_mesures"] == 1
    contenu = json.loads((tmp_path / "mesures" / "R1.json").read_text(encoding="utf-8"))
    assert contenu["parametres"][0]["mesures"] == [["2026-05-01", 12.35, 0]]
    assert contenu["bacteriologie"] == []
    assert not (tmp_path / "mesures" / "R2.json").exists()
