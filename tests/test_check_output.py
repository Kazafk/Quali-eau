import json

from pipeline.check_output import verifier


def _ecrire(tmp_path, scorees, sans, nb_carte=None, nb_fiches=None):
    total = scorees + sans
    (tmp_path / "communes").mkdir()
    for i in range(total if nb_fiches is None else nb_fiches):
        (tmp_path / "communes" / f"{i:05d}.json").write_text("{}")
    carte = {f"{i:05d}": {} for i in range(total if nb_carte is None else nb_carte)}
    (tmp_path / "carte_scores.json").write_text(json.dumps(carte))
    (tmp_path / "index.json").write_text(json.dumps(
        {"nb_communes_scorees": scorees, "nb_communes_sans_donnees": sans}))


def test_jeu_sain_est_publiable(tmp_path):
    _ecrire(tmp_path, 34_700, 120)
    assert verifier(str(tmp_path)) == []


def test_trop_peu_de_communes_scorees(tmp_path):
    _ecrire(tmp_path, 1_200, 10)
    assert any("communes scorées" in e for e in verifier(str(tmp_path)))


def test_trop_de_communes_sans_donnees(tmp_path):
    _ecrire(tmp_path, 31_000, 4_000)
    assert any("sans données" in e for e in verifier(str(tmp_path)))


def test_fiches_manquantes_sur_disque(tmp_path):
    _ecrire(tmp_path, 34_700, 120, nb_fiches=100)
    assert any("fiches communales" in e for e in verifier(str(tmp_path)))


def test_sortie_absente(tmp_path):
    assert verifier(str(tmp_path)) != []
