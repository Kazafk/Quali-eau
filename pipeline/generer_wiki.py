"""Génère docs/wiki/04-referentiel-polluants.md à partir de pipeline/precaution.py.

La page du wiki ne doit jamais diverger du référentiel appliqué par le
pipeline : elle est produite par ce script, et un test vérifie que le fichier
versionné est à jour. Usage : python -m pipeline.generer_wiki
"""
import os

from pipeline.precaution import REFERENTIEL, seuil_renforce

CHEMIN = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "docs", "wiki", "04-referentiel-polluants.md")
LIBELLES_STATUT = {
    "recherche_plus_severe": "Recherche plus sévère",
    "aligne": "Alignée",
    "a_surveiller": "Signal à surveiller",
    "non_examine": "Non examiné",
}
ORDRE_STATUT = ["recherche_plus_severe", "a_surveiller", "aligne", "non_examine"]


def _nombre(valeur, unite: str) -> str:
    if valeur is None:
        return "—"
    texte = f"{valeur:g}".replace(".", ",")
    return f"{texte} {unite}".strip()


def generer() -> str:
    lignes = [
        "# Référentiel des polluants et veille scientifique",
        "",
        "> Page **générée** par `python -m pipeline.generer_wiki` à partir de `pipeline/precaution.py`.",
        "> Ne pas la modifier à la main : corriger le référentiel, puis régénérer.",
        "",
        "Pour chaque paramètre : la limite réglementaire, le repère de précaution retenu quand la recherche",
        "est plus sévère, le seuil à partir duquel la vigilance est dite « renforcée », le constat de la revue",
        "de littérature et ses sources. La méthode de revue est décrite dans",
        "[`docs/veille-scientifique.md`](../veille-scientifique.md) ; l'effet sur le score dans",
        "[Méthode de calcul](03-methode-de-calcul.md).",
        "",
        "## Tableau de synthèse",
        "",
        "| Paramètre | Code SANDRE | Limite réglementaire | Repère de précaution | Vigilance renforcée dès | Statut | Revue |",
        "|---|---|---|---|---|---|---|",
    ]
    tries = sorted(REFERENTIEL, key=lambda p: (ORDRE_STATUT.index(p["statut"]), p["nom"]))
    for p in tries:
        repere = p["repere_precaution"]
        repere_txt = "toute valeur quantifiée" if repere == 0 else _nombre(repere, p["unite"])
        renforce = _nombre(seuil_renforce(p), p["unite"]) if repere is not None else "—"
        lignes.append(
            f"| {p['nom']} | {p['code_sandre']} | {_nombre(p['limite_reglementaire'], p['unite'])} | "
            f"{repere_txt} | {renforce} | {LIBELLES_STATUT[p['statut']]} | {p['date_revue'] or '—'} |"
        )
    for statut in ORDRE_STATUT:
        groupe = [p for p in tries if p["statut"] == statut]
        if not groupe:
            continue
        lignes += ["", f"## {LIBELLES_STATUT[statut]}", ""]
        for p in groupe:
            lignes += [f"### {p['nom']}", "", p["constat"], ""]
            for s in p["sources"]:
                lignes.append(f"- {s['reference']} — <https://doi.org/{s['doi']}>")
            if p["sources"]:
                lignes.append("")
    lignes += [
        "## Lecture des statuts",
        "",
        "- **Recherche plus sévère** : des études rapportent des effets sous la limite réglementaire. Un repère de "
        "précaution s'applique : la fiche affiche une vigilance et le score de sécurité baisse.",
        "- **Signal à surveiller** : la littérature signale un effet, sans seuil exploitable avec les données "
        "disponibles. Aucun effet sur le score ; à réexaminer en priorité.",
        "- **Alignée** : la réglementation est au moins aussi stricte que la littérature.",
        "",
    ]
    return "\n".join(lignes)


if __name__ == "__main__":
    with open(CHEMIN, "w", encoding="utf-8") as f:
        f.write(generer())
    print(f"Écrit : {CHEMIN}")
