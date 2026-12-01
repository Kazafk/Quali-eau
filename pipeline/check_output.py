"""Garde-fou avant publication : refuse de déployer un jeu de données
manifestement cassé (téléchargement partiel, format DIS modifié, etc.).
Usage : python -m pipeline.check_output public/data"""
import json
import os
import sys

# La France compte ~34 900 communes ; un build sain en score > 34 000.
MIN_COMMUNES_SCOREES = 30_000
MAX_PART_SANS_DONNEES = 0.05


def verifier(output_dir: str) -> list[str]:
    """Retourne la liste des anomalies (vide si le jeu est publiable)."""
    erreurs: list[str] = []
    try:
        with open(os.path.join(output_dir, "index.json"), encoding="utf-8") as f:
            index = json.load(f)
        with open(os.path.join(output_dir, "carte_scores.json"), encoding="utf-8") as f:
            carte = json.load(f)
    except (OSError, ValueError) as e:
        return [f"fichier de sortie illisible : {e}"]

    scorees = index.get("nb_communes_scorees", 0)
    sans = index.get("nb_communes_sans_donnees", 0)
    if scorees < MIN_COMMUNES_SCOREES:
        erreurs.append(f"{scorees} communes scorées (< {MIN_COMMUNES_SCOREES} attendu)")
    total = scorees + sans
    if total and sans / total > MAX_PART_SANS_DONNEES:
        erreurs.append(f"{sans}/{total} communes sans données (> {MAX_PART_SANS_DONNEES:.0%})")
    if len(carte) != total:
        erreurs.append(f"carte_scores.json contient {len(carte)} communes, index.json en annonce {total}")
    nb_fiches = len(os.listdir(os.path.join(output_dir, "communes"))) if os.path.isdir(os.path.join(output_dir, "communes")) else 0
    if nb_fiches != total:
        erreurs.append(f"{nb_fiches} fiches communales sur disque, {total} attendues")
    return erreurs


if __name__ == "__main__":
    anomalies = verifier(sys.argv[1] if len(sys.argv) > 1 else os.path.join("public", "data"))
    for a in anomalies:
        print(f"::error::Données non publiables — {a}")
    sys.exit(1 if anomalies else 0)
