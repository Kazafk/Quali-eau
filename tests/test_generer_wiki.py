from pipeline.generer_wiki import CHEMIN, generer
from pipeline.precaution import REFERENTIEL


def test_page_wiki_du_referentiel_est_a_jour():
    # Si ce test échoue : `python -m pipeline.generer_wiki`, puis committer le fichier.
    with open(CHEMIN, encoding="utf-8") as f:
        assert f.read() == generer()


def test_page_wiki_couvre_tous_les_polluants_et_leurs_sources():
    page = generer()
    for polluant in REFERENTIEL:
        assert f"### {polluant['nom']}" in page
        for source in polluant["sources"]:
            assert f"https://doi.org/{source['doi']}" in page


def test_liens_internes_du_wiki_pointent_vers_des_fichiers_existants():
    import glob
    import os
    import re

    wiki = os.path.dirname(CHEMIN)
    pages = glob.glob(os.path.join(wiki, "*.md"))
    assert len(pages) >= 10
    casses = []
    for page in pages:
        with open(page, encoding="utf-8") as f:
            for lien in re.findall(r"\]\(([^)#]+?)(?:#[^)]*)?\)", f.read()):
                if not lien.startswith("http") and not os.path.exists(os.path.normpath(os.path.join(wiki, lien))):
                    casses.append((os.path.basename(page), lien))
    assert casses == []
