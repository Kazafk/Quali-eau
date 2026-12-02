"""Score par réseau (§2.5.4) : chaque réseau est scoré avec ses prélèvements,
chaque commune reçoit ses réseaux et un réseau principal."""
from datetime import date

from pipeline.compute_scores import assembler_fiche_commune, choisir_reseau_principal_score, construire_fiches
from pipeline.dis_parser import ReseauRef, load_prelevements, load_udi_reseaux

DATE_REF = date(2026, 12, 1)
ENTETE_PLV = ("cddept,cdreseau,inseecommuneprinc,nomcommuneprinc,cdreseauamont,nomreseauamont,pourcentdebit,"
              "referenceprel,dateprel,heureprel,conclusionprel,ugelib,distrlib,moalib,plvconformitebacterio,"
              "plvconformitechimique,plvconformitereferencebact,plvconformitereferencechim\n")
ENTETE_RESULT = ("cddept,referenceprel,cdparametresiseeaux,cdparametre,libmajparametre,libminparametre,"
                 "libwebparametre,qualitparam,insituana,rqana,cdunitereferencesiseeaux,cdunitereference,"
                 "limitequal,refqual,valtraduite,casparam,referenceanl\n")
ENTETE_UDI = "inseecommune,nomcommune,quartier,cdreseau,nomreseau,debutalim\n"


def _plv(reseau, commune, ref, jour, amont=""):
    return f'"001","{reseau}","{commune}","X","{amont}","","","{ref}","{jour}","09h00","x","","","","C","C","C","C"\n'


def _nitrates(ref, valeur):
    return f'"001","{ref}","NO3","1340","NITRATES","Nitrates",,"N","L","{valeur}","mg/L","162","","","0","","A"\n'


def _fiches(tmp_path, plv, result, udi):
    (tmp_path / "DIS_PLV.txt").write_text(ENTETE_PLV + "".join(plv), encoding="utf-8")
    (tmp_path / "DIS_RESULT.txt").write_text(ENTETE_RESULT + "".join(result), encoding="utf-8")
    (tmp_path / "DIS_COM_UDI.txt").write_text(ENTETE_UDI + "".join(udi), encoding="utf-8")
    return construire_fiches([str(tmp_path / "DIS_PLV.txt")], [str(tmp_path / "DIS_RESULT.txt")],
                             str(tmp_path / "DIS_COM_UDI.txt"), DATE_REF)


def _deux_reseaux(tmp_path):
    """Commune 01001 : R1 (3 prélèvements récents, nitrates 12) et R2 (1 prélèvement,
    nitrates 62 -> veto). Commune 01002 : desservie par R1, jamais prélevée sur place."""
    plv = [_plv("R1", "01001", f"A{i}", f"2026-0{i}-10") for i in (3, 6, 9)] + [_plv("R2", "01001", "B1", "2026-08-01")]
    result = [_nitrates(f"A{i}", "12") for i in (3, 6, 9)] + [_nitrates("B1", "62")]
    udi = ['"01001","VILLE","CENTRE","R1","RESEAU UN","2010-01-01"\n',
           '"01001","VILLE","GARE","R1","RESEAU UN","2010-01-01"\n',
           '"01001","VILLE","HAMEAU","R2","RESEAU DEUX","2010-01-01"\n',
           '"01002","VOISINE","-","R1","RESEAU UN","2010-01-01"\n']
    return _fiches(tmp_path, plv, result, udi)


def test_reseau_principal_est_celui_qui_a_le_plus_de_prelevements_recents(tmp_path):
    fiche = _deux_reseaux(tmp_path)["01001"]
    assert fiche["reseau_principal"] == "R1"
    assert fiche["scores"]["boisson"]["veto_sanitaire"] is False  # la racine = réseau principal
    assert [r["code_reseau"] for r in fiche["reseaux"]] == ["R1", "R2"]
    assert fiche["reseaux"][0] == {"code_reseau": "R1", "nom_reseau": "RESEAU UN", "quartiers": ["CENTRE", "GARE"],
                                   "nb_prelevements_recents": 3, "principal": True}


def test_un_reseau_secondaire_garde_son_propre_score_et_son_veto(tmp_path):
    secondaire = _deux_reseaux(tmp_path)["01001"]["reseaux"][1]
    assert secondaire["principal"] is False and secondaire["quartiers"] == ["HAMEAU"]
    assert secondaire["scores"]["boisson"]["veto_sanitaire"] is True
    assert secondaire["diagnostic_sanitaire"]["motifs"][0]["parametre"] == "Nitrates"


def test_les_reseaux_ne_sont_plus_melanges(tmp_path):
    # Avant : moyenne de 12, 12, 12 et 62 sur la commune (> 25 mg/L). Maintenant : R1 = 12.
    fiche = _deux_reseaux(tmp_path)["01001"]
    assert fiche["scores"]["boisson"]["sous_scores"]["mineraux_equilibre"] == 85  # palier 10-25 mg/L
    assert fiche["diagnostic_sanitaire"] == {"veto_actif": False, "motifs": []}


def test_commune_desservie_mais_jamais_prelevee_recoit_le_score_de_son_reseau(tmp_path):
    fiches = _deux_reseaux(tmp_path)
    assert fiches["01002"]["statut_donnees"] == "complet"
    assert fiches["01002"]["reseau_principal"] == "R1"
    assert fiches["01002"]["scores"] == fiches["01001"]["scores"]


def test_prelevement_rattache_a_plusieurs_reseaux_compte_pour_chacun(tmp_path):
    plv = [_plv("R1", "01001", "P1", "2026-06-10"), _plv("R3", "01001", "P1", "2026-06-10")]
    udi = ['"01001","VILLE","-","R1","UN","2010-01-01"\n', '"01003","AUTRE","-","R3","TROIS","2010-01-01"\n']
    fiches = _fiches(tmp_path, plv, [_nitrates("P1", "30")], udi)
    assert fiches["01001"]["reseau_principal"] == "R1"
    assert fiches["01003"]["reseau_principal"] == "R3"
    assert fiches["01003"]["scores"] == fiches["01001"]["scores"]


def test_lignes_reseau_amont_ne_dupliquent_pas_le_reseau(tmp_path):
    chemin = tmp_path / "plv.txt"
    chemin.write_text(ENTETE_PLV + _plv("R1", "01001", "P1", "2026-06-10", amont="AM1")
                      + _plv("R1", "01001", "P1", "2026-06-10", amont="AM2"), encoding="utf-8")
    assert load_prelevements(str(chemin))["P1"].codes_reseaux == ["R1"]


def test_commune_absente_du_referentiel_retombe_sur_les_reseaux_preleves_chez_elle(tmp_path):
    fiches = _fiches(tmp_path, [_plv("R9", "01009", "Z1", "2026-06-10")], [_nitrates("Z1", "10")],
                     ['"01001","VILLE","-","R1","UN","2010-01-01"\n'])
    assert fiches["01009"]["statut_donnees"] == "complet"
    assert fiches["01009"]["reseau_principal"] == "R9"
    assert fiches["01009"]["reseaux"][0]["nom_reseau"] is None


def test_reseau_du_referentiel_sans_donnees_repli_sur_le_reseau_preleve_sur_place(tmp_path):
    fiches = _fiches(tmp_path, [_plv("R9", "01001", "Z1", "2026-06-10")], [_nitrates("Z1", "10")],
                     ['"01001","VILLE","-","R1","UN","2010-01-01"\n'])
    fiche = fiches["01001"]
    assert fiche["reseau_principal"] == "R9"
    assert {r["code_reseau"]: r.get("statut_donnees") for r in fiche["reseaux"]} == {"R9": None, "R1": "indisponible"}


def test_commune_dont_aucun_reseau_n_a_de_donnees_est_indisponible(tmp_path):
    fiches = _fiches(tmp_path, [_plv("R1", "01001", "A1", "2026-06-10")], [_nitrates("A1", "10")],
                     ['"01001","VILLE","-","R1","UN","2010-01-01"\n', '"01099","FANTOME","-","R7","SEPT","2010-01-01"\n'])
    fiche = fiches["01099"]
    assert fiche["statut_donnees"] == "indisponible" and fiche["scores"] is None
    assert fiche["reseau_principal"] is None
    assert fiche["reseaux"][0]["code_reseau"] == "R7"


def test_choix_du_principal_ignore_un_reseau_sans_donnees_et_departage_par_code():
    statuts = {"R1": "indisponible", "R2": "complet", "R3": "complet"}
    assert choisir_reseau_principal_score(["R1", "R2", "R3"], statuts, {"R1": 50, "R2": 4, "R3": 4}) == "R2"
    assert choisir_reseau_principal_score(["R1"], statuts, {"R1": 50}) is None


def test_alerte_localisee_designe_le_reseau_de_la_fiche(tmp_path):
    plomb = '"001","P1","PB","1382","PLOMB","Plomb",,"N","L","13","µg/L","133","","","13","","A"\n'
    plv = [_plv("R1", "01001", "P1", "2026-06-10"), _plv("R3", "01001", "P1", "2026-06-10")]
    udi = ['"01001","VILLE","-","R1","UN","2010-01-01"\n', '"01003","AUTRE","-","R3","TROIS","2010-01-01"\n']
    fiches = _fiches(tmp_path, plv, [plomb], udi)
    assert fiches["01001"]["alertes_localisees"][0]["nom_reseau"] == "UN"
    assert fiches["01003"]["alertes_localisees"][0]["nom_reseau"] == "TROIS"


def test_quartier_tiret_est_ignore(tmp_path):
    chemin = tmp_path / "udi.txt"
    chemin.write_text(ENTETE_UDI + '"01001","VILLE","-","R1","UN","2010-01-01"\n', encoding="utf-8")
    assert load_udi_reseaux(str(chemin))["01001"] == [ReseauRef("R1", "UN", "")]
