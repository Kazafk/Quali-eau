"""Exporte docs/wiki/ au format du wiki GitHub (onglet Wiki du dépôt).

La source reste docs/wiki/, versionnée et relue avec le code. Le wiki GitHub
en est une copie, poussée par le workflow sync-wiki.yml. Différences de format :
la page d'accueil s'appelle Home, les liens entre pages se font par nom de page
(sans extension), et les liens vers le reste du dépôt deviennent absolus.

Usage : python -m pipeline.exporter_wiki_github <dossier_de_sortie>
"""
import os
import re
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(RACINE, "docs", "wiki")
URL_DEPOT = "https://github.com/Kazafk/Quali-eau/blob/master"

# fichier source -> (nom de page du wiki, libellé du menu)
PAGES = {
    "README.md": ("Home", "Accueil"),
    "01-vue-d-ensemble.md": ("Vue-d-ensemble", "1. Vue d'ensemble"),
    "02-donnees-sources.md": ("Donnees-sources", "2. Données sources"),
    "03-methode-de-calcul.md": ("Methode-de-calcul", "3. Méthode de calcul"),
    "04-referentiel-polluants.md": ("Referentiel-des-polluants", "4. Référentiel des polluants"),
    "05-journal-des-decisions.md": ("Journal-des-decisions", "5. Journal des décisions"),
    "06-resultats-mesures.md": ("Resultats-mesures", "6. Résultats mesurés"),
    "07-exploitation.md": ("Exploitation", "7. Exploitation"),
    "08-points-ouverts.md": ("Points-ouverts", "8. Points ouverts"),
    "09-specifications-et-plans.md": ("Specifications-et-plans", "9. Spécifications et plans"),
}
AVIS = ("\n\n---\n*Page synchronisée automatiquement depuis "
        f"[`docs/wiki/`]({URL_DEPOT}/docs/wiki) — toute modification faite ici sera écrasée.*\n")
_LIEN = re.compile(r"\]\(([^)\s]+)\)")


def convertir_lien(cible: str) -> str:
    """Lien d'une page de docs/wiki/ -> lien valable dans le wiki GitHub."""
    if cible.startswith(("http://", "https://", "#", "mailto:")):
        return cible
    chemin, _, ancre = cible.partition("#")
    suffixe = f"#{ancre}" if ancre else ""
    if chemin in PAGES:
        return PAGES[chemin][0] + suffixe
    absolu = os.path.normpath(os.path.join("docs", "wiki", chemin)).replace(os.sep, "/")
    return f"{URL_DEPOT}/{absolu}{suffixe}"


def convertir_page(texte: str) -> str:
    return _LIEN.sub(lambda m: f"]({convertir_lien(m.group(1))})", texte).rstrip() + AVIS


def menu() -> str:
    return "\n".join(f"- [{libelle}]({nom})" for nom, libelle in PAGES.values()) + "\n"


def exporter(destination: str) -> list[str]:
    """Écrit les pages du wiki GitHub dans `destination` ; retourne les fichiers écrits."""
    presentes = {f for f in os.listdir(SOURCE) if f.endswith(".md")}
    if presentes != set(PAGES):
        raise SystemExit(f"Pages de docs/wiki/ non déclarées dans PAGES ou manquantes : "
                         f"{sorted(presentes ^ set(PAGES))}")
    os.makedirs(destination, exist_ok=True)
    ecrits = []
    for fichier, (nom, _) in PAGES.items():
        with open(os.path.join(SOURCE, fichier), encoding="utf-8") as f:
            contenu = convertir_page(f.read())
        with open(os.path.join(destination, f"{nom}.md"), "w", encoding="utf-8") as f:
            f.write(contenu)
        ecrits.append(f"{nom}.md")
    with open(os.path.join(destination, "_Sidebar.md"), "w", encoding="utf-8") as f:
        f.write(menu())
    return ecrits + ["_Sidebar.md"]


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage : python -m pipeline.exporter_wiki_github <dossier_de_sortie>")
    for nom in exporter(sys.argv[1]):
        print("écrit :", nom)
