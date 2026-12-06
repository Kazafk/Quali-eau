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
    # Vue nationale par polluant : un fichier par thème annoncé, décompte cohérent.
    chemin_polluants = os.path.join(output_dir, "polluants", "index.json")
    if os.path.exists(chemin_polluants):
        try:
            with open(chemin_polluants, encoding="utf-8") as f:
                polluants = json.load(f)
            for theme in polluants["themes"]:
                with open(os.path.join(output_dir, "polluants", f"{theme['id']}.json"), encoding="utf-8") as f:
                    carte_theme = json.load(f)
                attendu = sum(v for k, v in theme["nb_communes"].items() if k != "0")
                if len(carte_theme) != attendu:
                    erreurs.append(f"polluants/{theme['id']}.json : {len(carte_theme)} communes, {attendu} annoncées")
        except (OSError, ValueError, KeyError) as e:
            erreurs.append(f"vue nationale par polluant illisible : {e}")
    return erreurs


COMMUNES_TEMOINS = {"75056": "Paris", "69123": "Lyon", "13055": "Marseille", "31555": "Toulouse",
                    "44109": "Nantes", "59350": "Lille", "67482": "Strasbourg", "33063": "Bordeaux"}


def _classe(score):
    if score is None:
        return "-"
    return "A" if score >= 80 else "B" if score >= 60 else "C" if score >= 40 else "D" if score >= 20 else "E"


def resume(output_dir: str) -> str:
    """Synthèse lisible du jeu généré (répartition des classes, vetos et
    leurs motifs, fréquence de chaque recommandation, communes témoins).
    Imprimée dans le journal du workflow : permet de juger l'effet d'un
    changement de méthode sur les données réelles AVANT de le fusionner."""
    from collections import Counter
    communes_dir = os.path.join(output_dir, "communes")
    classes = {"boisson": Counter(), "cosmetique": Counter()}
    recos, motifs = Counter(), Counter()
    n = vetos = localisees = ecart_reseaux = nb_en_vigilance = 0
    vigilances, renforcees, historiques = Counter(), Counter(), Counter()
    nb_historique_passe = nb_penalite_5 = nb_penalite_15 = 0
    nb_points_memoire = nb_classe_memoire = somme_points_memoire = 0
    nb_renforcee = 0
    nb_reseaux = Counter()
    temoins = {}
    for nom in os.listdir(communes_dir):
        with open(os.path.join(communes_dir, nom), encoding="utf-8") as f:
            fiche = json.load(f)
        scores = fiche.get("scores")
        if not scores:
            continue
        n += 1
        for usage in classes:
            classes[usage][_classe(scores[usage]["score"])] += 1
        nb_reseaux[min(len(fiche.get("reseaux", [])), 5)] += 1
        ecart_reseaux += any(
            r.get("scores") and abs(r["scores"]["boisson"]["score"] - scores["boisson"]["score"]) >= 20
            for r in fiche.get("reseaux", []) if not r.get("principal") and r.get("scores")
            and r["scores"]["boisson"]["score"] is not None and scores["boisson"]["score"] is not None
        )
        vetos += bool(scores["boisson"]["veto_sanitaire"])
        localisees += bool(fiche.get("alertes_localisees"))
        pts = scores["boisson"].get("points_memoire") or 0
        if pts >= 1:
            nb_points_memoire += 1
            somme_points_memoire += pts
            if _classe(scores["boisson"]["score"]) != _classe(scores["boisson"]["score"] + pts):
                nb_classe_memoire += 1
        penalite = max((h.get("penalite_score", 0) for h in fiche.get("historique", [])), default=0)
        if penalite >= 5:
            nb_penalite_5 += 1
        if penalite >= 15:
            nb_penalite_15 += 1
        passes = [h["parametre"] for h in fiche.get("historique", []) if h["statut"] == "passe"]
        nb_historique_passe += bool(passes)
        for parametre in passes:
            historiques[parametre.split(" (code SANDRE")[0]] += 1
        for v in fiche.get("vigilance", []):
            vigilances[v["parametre"]] += 1
            if v.get("niveau") == "renforcee":
                renforcees[v["parametre"]] += 1
        nb_en_vigilance += bool(fiche.get("vigilance"))
        nb_renforcee += any(v.get("niveau") == "renforcee" for v in fiche.get("vigilance", []))
        for m in (fiche.get("diagnostic_sanitaire") or {}).get("motifs", []):
            motifs[m["parametre"]] += 1
        for r in fiche.get("recommandations", []):
            recos[r["type"]] += 1
        code = nom[:-5]
        if code in COMMUNES_TEMOINS:
            temoins[code] = (scores["boisson"]["score"], scores["cosmetique"]["score"],
                             scores["boisson"]["veto_sanitaire"])
    if not n:
        return "Aucune commune scorée."
    lignes = [f"Communes scorées : {n}"]
    for usage, compteur in classes.items():
        lignes.append(f"Classes {usage} : " + "  ".join(
            f"{c} {100 * compteur[c] / n:.1f}%" for c in "ABCDE-" if compteur[c]))
    lignes.append(f"Vetos sanitaires : {vetos} ({100 * vetos / n:.1f}%)  |  alertes localisées : {localisees}")
    lignes.append("Réseaux par commune : " + "  ".join(
        f"{k}{'+' if k == 5 else ''}: {nb_reseaux[k]}" for k in sorted(nb_reseaux))
        + f"  |  communes dont un réseau secondaire s'écarte de >= 20 points (boisson) : {ecart_reseaux}")
    lignes.append("Motifs de veto : " + ", ".join(f"{k} {v}" for k, v in motifs.most_common()))
    lignes.append(f"Communes en vigilance : {nb_en_vigilance} ({100 * nb_en_vigilance / n:.1f}%) — "
                  + ", ".join(f"{k} {100 * v / n:.1f}%" for k, v in vigilances.most_common()))
    lignes.append(f"  dont vigilance renforcée : {nb_renforcee} ({100 * nb_renforcee / n:.1f}%) — "
                  + ", ".join(f"{k} {100 * v / n:.1f}%" for k, v in renforcees.most_common()))
    lignes.append(f"Communes avec un dépassement passé sur 24 mois, revenu sous le seuil : {nb_historique_passe} "
                  f"({100 * nb_historique_passe / n:.1f}%) — "
                  + ", ".join(f"{k} {v}" for k, v in historiques.most_common()))
    lignes.append(f"  pénalité mémoire d'au moins 5 points : {nb_penalite_5} ({100 * nb_penalite_5 / n:.1f}%) ; "
                  f"d'au moins 15 points : {nb_penalite_15} ({100 * nb_penalite_15 / n:.1f}%)")
    lignes.append(f"  note Boisson réellement abaissée par la mémoire : {nb_points_memoire} communes "
                  f"({100 * nb_points_memoire / n:.1f}%), {somme_points_memoire / max(nb_points_memoire, 1):.1f} points "
                  f"en moyenne ; changent de classe : {nb_classe_memoire}")
    chemin_polluants = os.path.join(output_dir, "polluants", "index.json")
    if os.path.exists(chemin_polluants):
        with open(chemin_polluants, encoding="utf-8") as f:
            polluants = json.load(f)
        lignes.append("Exposition par polluant (alerte / dépassement < 2 ans / vigilance renforcée / vigilance / "
                      "sans signal / non recherché) :")
        for theme in polluants["themes"]:
            c = theme["nb_communes"]
            lignes.append(f"  {theme['id']:<16} " + " / ".join(str(c[k]) for k in "543210"))
    chemin_mesures = os.path.join(output_dir, "mesures", "index.json")
    if os.path.exists(chemin_mesures):
        with open(chemin_mesures, encoding="utf-8") as f:
            bilan = json.load(f)
        tailles = sorted(
            os.path.getsize(os.path.join(output_dir, "mesures", nom))
            for nom in os.listdir(os.path.join(output_dir, "mesures")) if nom != "index.json")
        lignes.append(
            f"Détail des mesures : {bilan['nb_reseaux']} réseaux, {bilan['nb_mesures']} mesures, "
            f"{bilan['octets'] / 1e6:.0f} Mo au total ; fichier médian {tailles[len(tailles) // 2] / 1e3:.1f} ko, "
            f"plus gros {tailles[-1] / 1e3:.0f} ko" if tailles else "Détail des mesures : aucun fichier")
    taille_site = sum(os.path.getsize(os.path.join(racine, nom))
                      for racine, _, noms in os.walk(output_dir) for nom in noms)
    lignes.append(f"Taille de public/data : {taille_site / 1e6:.0f} Mo (limite GitHub Pages : 1 000 Mo pour le site)")
    lignes.append("Recommandations : " + ", ".join(f"{k} {100 * v / n:.1f}%" for k, v in recos.most_common()))
    for code, nom in COMMUNES_TEMOINS.items():
        if code in temoins:
            b, c, veto = temoins[code]
            lignes.append(f"  {nom:<11} boisson {b}  cosmétique {c}{'  VETO' if veto else ''}")
    return "\n".join(lignes)


if __name__ == "__main__":
    dossier = sys.argv[1] if len(sys.argv) > 1 else os.path.join("public", "data")
    anomalies = verifier(dossier)
    if not anomalies:
        print(resume(dossier))
        from datetime import date
        from pipeline.precaution import polluants_a_revoir
        a_revoir = polluants_a_revoir(date.today())
        if a_revoir:
            print("::warning::Veille scientifique à faire ou à refaire (docs/veille-scientifique.md) : "
                  + ", ".join(a_revoir))
    for a in anomalies:
        print(f"::error::Données non publiables — {a}")
    sys.exit(1 if anomalies else 0)
