from pipeline.cost_estimate import estimate_cost, VETO_THRESHOLDS


# Seuils de déclenchement des conseils liés au chlore. Les anciens seuils
# (carafe dès 0,05 mg/L de chlore libre, pommeau dès 0,15 mg/L de chlore
# total) correspondent au résiduel normal d'un réseau désinfecté : ces
# conseils sortaient pour 89 % et 74 % des communes et ne distinguaient plus
# rien. Ils sont réservés aux teneurs nettement perceptibles.
SEUIL_CARAFE_CHLORE_LIBRE = 0.30      # mg/L — conseil gratuit (laisser reposer l'eau)
SEUIL_POMMEAU_CHLORE_TOTAL = 0.50     # mg/L — conseil d'achat, seuil plus exigeant
# Le texte du conseil nitrates recommande un osmoseur « si > 40 mg/L » :
# l'estimation de coût de l'osmoseur n'est jointe qu'au-delà de ce seuil.
SEUIL_OSMOSEUR_NITRATES = 40.0        # mg/L


def generate_recommendations(mesures: dict, bact_actif: bool) -> list[dict]:
    """Matrice de recommandations personnalisées (§4), avec estimation
    budgétaire attachée (§4.1) pour les recommandations d'équipement.
    `mesures` : dict[code_sandre, valeur] pour le réseau principal de la commune.
    """
    recos: list[dict] = []

    if bact_actif:
        recos.append({
            "usage": "boisson",
            "type": "alerte_bacteriologique",
            "titre": "Non-conformité bactériologique active",
            "description": (
                "Relayez la consigne officielle ARS/préfecture "
                "(ébullition ou restriction) — ne jamais minimiser."
            ),
        })

    th = mesures.get("1345")
    chlore_libre = mesures.get("1398")
    chlore_total = mesures.get("1399")
    nitrates = mesures.get("1340")
    nitrites = mesures.get("1339")
    pesticide_total = mesures.get("6276", 0.0)
    pesticide_molecule_max = mesures.get("_pesticide_molecule_max", 0.0)
    pfas = mesures.get("8847", 0.0)
    fer = mesures.get("1393")
    cuivre = mesures.get("1392")

    if pesticide_total > 0.05 or pesticide_molecule_max > 0.1 or pfas > 0.02:
        candidats = [
            ("6276", pesticide_total, pesticide_total / VETO_THRESHOLDS["6276"]),
            ("_pesticide_molecule_max", pesticide_molecule_max,
             pesticide_molecule_max / VETO_THRESHOLDS["_pesticide_molecule_max"]),
            ("8847", pfas, pfas / VETO_THRESHOLDS["8847"]),
        ]
        code_ref, valeur_ref, _ = max(candidats, key=lambda c: c[2])
        reco = {
            "usage": "boisson",
            "type": "filtration_chimique",
            "titre": "Filtration recommandée (pesticides/PFAS)",
            "description": (
                "Filtration sous évier (bloc charbon actif haute densité "
                "ou osmose inverse selon le niveau de dépassement)."
            ),
        }
        cout = estimate_cost(code_ref, valeur_ref)
        if cout:
            reco["estimation_cout"] = cout
        recos.append(reco)

    if nitrates is not None and nitrates > 25:
        reco = {
            "usage": "boisson",
            "type": "nitrates_biberons",
            "titre": "Précaution nourrissons",
            "description": (
                "Éviter pour les biberons (< 15 mg/L conseillé). "
                "Osmoseur recommandé si > 40 mg/L."
            ),
        }
        cout = estimate_cost("1340", nitrates) if nitrates > SEUIL_OSMOSEUR_NITRATES else None
        if cout:
            reco["estimation_cout"] = cout
        recos.append(reco)

    if nitrites is not None and nitrites > 0.1:
        reco = {
            "usage": "boisson",
            "type": "nitrites_alerte",
            "titre": "Dépassement nitrites",
            "description": (
                "Teneur en nitrites au-dessus de la limite de qualité réglementaire "
                "(0,1 mg/L) — traitement par osmose inverse recommandé."
            ),
        }
        cout = estimate_cost("1339", nitrites)
        if cout:
            reco["estimation_cout"] = cout
        recos.append(reco)

    if th is not None and th > 25:
        reco = {
            "usage": "cosmetique",
            "type": "adoucisseur",
            "titre": "Dimensionner un adoucisseur adapté",
            "description": (
                f"TH de {th:.2f} °fH : un équipement dimensionné à ce niveau "
                "de dureté limite les régénérations trop fréquentes. "
                "Gardez un robinet non adouci pour la boisson et la cuisine : "
                "l'eau dure est associée à une moindre mortalité cardiovasculaire, "
                "et l'adoucissement remplace le calcium et le magnésium par du sodium."
            ),
        }
        cout = estimate_cost("1345", th)
        if cout:
            reco["estimation_cout"] = cout
        recos.append(reco)

    if chlore_total is not None and chlore_total > SEUIL_POMMEAU_CHLORE_TOTAL:
        recos.append({
            "usage": "cosmetique",
            "type": "pommeau_filtrant",
            "titre": "Protéger la peau du chlore",
            "description": "Pommeau de douche avec filtre KDF ou billes céramiques recommandé.",
        })

    if chlore_libre is not None and chlore_libre > SEUIL_CARAFE_CHLORE_LIBRE:
        recos.append({
            "usage": "boisson",
            "type": "carafe",
            "titre": "Optimiser le goût de l'eau",
            "description": (
                "Laissez reposer l'eau 20 minutes au frais en carafe ouverte "
                "pour éliminer le chlore avant dégustation."
            ),
        })

    if (fer is not None and fer > 200) or (cuivre is not None and cuivre > 0.5):
        recos.append({
            "usage": "cosmetique",
            "type": "metaux_traces",
            "titre": "Fer/cuivre élevé",
            "description": (
                "Laissez couler l'eau 30 s le matin avant consommation ; "
                "masque capillaire chélatant pour cheveux clairs/décolorés."
            ),
        })

    return recos
