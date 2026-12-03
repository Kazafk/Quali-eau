import os
import re

from pipeline.exporter_wiki_github import PAGES, SOURCE, URL_DEPOT, convertir_lien, exporter, menu


def test_lien_entre_pages_devient_un_nom_de_page():
    assert convertir_lien("README.md") == "Home"
    assert convertir_lien("03-methode-de-calcul.md") == "Methode-de-calcul"
    assert convertir_lien("04-referentiel-polluants.md#nitrates") == "Referentiel-des-polluants#nitrates"


def test_lien_vers_le_depot_devient_absolu():
    assert convertir_lien("../veille-scientifique.md") == f"{URL_DEPOT}/docs/veille-scientifique.md"
    assert convertir_lien("../../README.md") == f"{URL_DEPOT}/README.md"
    assert convertir_lien("../archive/SPECIFICATION-v1.5.0.md") == f"{URL_DEPOT}/docs/archive/SPECIFICATION-v1.5.0.md"
    assert convertir_lien("../superpowers/specs/x.md") == f"{URL_DEPOT}/docs/superpowers/specs/x.md"


def test_lien_externe_et_ancre_inchanges():
    assert convertir_lien("https://kazafk.github.io/Quali-eau/") == "https://kazafk.github.io/Quali-eau/"
    assert convertir_lien("#veille") == "#veille"


def test_toutes_les_pages_du_wiki_sont_declarees():
    assert {f for f in os.listdir(SOURCE) if f.endswith(".md")} == set(PAGES)
    assert len({nom for nom, _ in PAGES.values()}) == len(PAGES)


def test_export_complet_sans_lien_relatif_restant(tmp_path):
    ecrits = exporter(str(tmp_path))
    assert set(ecrits) == {f"{nom}.md" for nom, _ in PAGES.values()} | {"_Sidebar.md"}
    noms = {nom for nom, _ in PAGES.values()}
    for fichier in ecrits:
        texte = (tmp_path / fichier).read_text(encoding="utf-8")
        for cible in re.findall(r"\]\(([^)\s]+)\)", texte):
            chemin = cible.split("#")[0]
            # Chaque lien est soit externe, soit une ancre, soit une page du wiki.
            assert cible.startswith(("https://", "#")) or chemin in noms, (fichier, cible)
    assert "synchronisée automatiquement" in (tmp_path / "Home.md").read_text(encoding="utf-8")
    assert menu().count("\n") == len(PAGES)
