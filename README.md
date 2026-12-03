# 💧 Quali'eau — Évaluation de la Qualité de l'Eau du Robinet en France

> **Quali'eau** est un service web d'évaluation grand public et expert de la qualité de l'eau du robinet en France, basé sur les données officielles du contrôle sanitaire des ARS (**SISE-EAUX** / **data.gouv.fr** et API **Hub'eau**).
> 
> Il unifie les approches sanitaires et physico-chimiques en proposant une notation sous forme de **double score (Nutri-Score A à E)** adapté aux 2 grands usages de la vie quotidienne : **Boisson & Santé** 🥤 et **Cosmétique & Lavage** 🧴.

---

## 📌 Sommaire

- [🌟 Vision & Objectifs](#-vision--objectifs)
- [📊 Système de Scoring Dual (A à E)](#-système-de-scoring-dual-a-à-e)
  - [🥤 Usage 1 : Boisson & Santé](#-usage-1--boisson--santé)
  - [🧴 Usage 2 : Cosmétique, Peau & Lavage](#-usage-2--cosmétique-peau--lavage)
  - [☕ Indice Spécialisé Café / Thé (SCA)](#-indice-spécialisé-café--thé-sca)
- [💡 Recommandations & Estimation Budgétaire](#-recommandations--estimation-budgétaire)
- [🏗️ Architecture Technique](#️-architecture-technique)
  - [Pipeline de Données Batch (Python)](#pipeline-de-données-batch-python)
  - [Front-End Statique (GitHub Pages)](#front-end-statique-github-pages)
- [📁 Structure du Dépôt](#-structure-du-dépôt)
- [🚀 Guide de Démarrage & Développement](#-guide-de-démarrage--développement)
  - [Prérequis](#prérequis)
  - [Exécution du Pipeline de Données](#exécution-du-pipeline-de-données)
  - [Lancement du Serveur Web Local](#lancement-du-serveur-web-local)
- [🧪 Tests & Validation](#-tests--validation)
- [⚖️ Mentions Légales & Licence](#️-mentions-légales--licence)

---

## 🌟 Vision & Objectifs

En France, l'eau du robinet est l'aliment le plus surveillé, mais les données brutes d'analyses sanitaires restent complexes et éparpillées. **Quali'eau** traduit automatiquement ces millions de mesures brutes en indicateurs simples et actionnables.

```mermaid
flowchart TD
    A["<b>SISE-EAUX / data.gouv.fr</b><br/>• Prélèvements & résultats DIS<br/>• Conclusions sanitaires ARS"] -->|batch hebdomadaire| B["<b>Moteur de Calcul Quali'eau</b><br/>• Agrégation temporelle & spatiale<br/>• Normalisation & seuils sanitaires"]
    B --> C["🥤 <b>SCORE BOISSON</b><br/>• Sécurité Sanitaire<br/>• Minéraux & Équilibre<br/>• Profil Goût & Saveur<br/>• Indice Café/Thé (SCA)"]
    B --> D["🧴 <b>SCORE COSMÉTIQUE / LAVAGE</b><br/>• Calcaire & Dureté TH<br/>• Chlore & Irritation<br/>• Respect pH Cutané<br/>• Métaux & Dépôts"]
```

---

## 📊 Système de Scoring Dual (A à E)

Les deux scores sont exprimés sur une échelle de **0 à 100** avec attribution d'une lettre de **A** à **E** :

| Score Global | Classe | Niveau d'Appréciation |
| :---: | :---: | :--- |
| **80 – 100** | **A** | **Parfait** — Qualité optimale pour cet usage |
| **60 – 79** | **B** | **Bon** — Très bonne qualité générale |
| **40 – 59** | **C** | **Moyen** — Qualité passable, légers désagréments |
| **20 – 39** | **D** | **Passable** — Inconfort marqué ou paramètres dégradés |
| **0 – 19** | **E** | **Critique** — Risque sanitaire ou inconfort fort |

---

### 📚 Wiki du projet

Spécifications, études, méthode en vigueur, journal des décisions, résultats mesurés et exploitation sont rassemblés dans le **[wiki](docs/wiki/README.md)**.

---

### 🚰 Un score par réseau de distribution

Chaque réseau (UDI) est noté à partir de tous les prélèvements qui lui sont rattachés. Une commune reçoit les réseaux que lui attribue le référentiel `DIS_COM_UDI` : la carte affiche le **réseau principal** (le plus de prélèvements sur 12 mois), la fiche expose tous les réseaux (`reseaux[]`) et le panneau propose un sélecteur.

---

### 🔎 Veille scientifique & principe de précaution

Pour chaque polluant, la limite réglementaire est comparée à la littérature scientifique (`pipeline/precaution.py`, procédure dans `docs/veille-scientifique.md`). Quand des études rapportent des effets sous la limite, un **repère de précaution** s'applique : l'eau reste conforme (pas d'alerte sanitaire), mais la fiche affiche une **vigilance** sourcée et le score de sécurité baisse (100 au repère, 60 à la limite). Les revues sont datées et à refaire chaque année ; le workflow signale celles qui sont en retard.

---

### 🥤 Usage 1 : Boisson & Santé

#### Formule globale :

$$S_{\text{boisson}} = 0{,}55 \cdot S_{\text{securite}} + 0{,}25 \cdot S_{\text{mineraux}} + 0{,}20 \cdot S_{\text{gout}}$$

#### 🛡️ Veto Sanitaire (Facteur limitant)

En cas de dépassement sanitaire grave, le score global est immédiatement plafonné :

$$S_{\text{boisson}} = \min(S_{\text{boisson}}, S_{\text{securite}})$$

Sont concernés par le veto :
- Non-conformité bactériologique active (ex. *E. coli*, Entérocoques)
- Nitrates > 50 mg/L ou Nitrites > 0,1 mg/L
- Trihalométhanes (sous-produits du chlore) > 100 µg/L
- Bromates > 10 µg/L
- Métaux lourds hors normes (Plomb > 10 µg/L, Arsenic > 10 µg/L, Cadmium > 5 µg/L) — un dépassement de plomb sur un seul prélèvement est signalé sur la fiche (date, réseau) sans plafonner le score ; le veto s'applique à partir de deux dépassements
- Dépassement de pesticides (molécule ou métabolite pertinent > 0,1 µg/L, ou total > 0,5 µg/L) — les métabolites classés *non pertinents* par l'Anses (chlorothalonil R471811, métazachlore ESA et OXA) sont évalués par rapport à leur valeur indicative de 0,9 µg/L et ne déclenchent pas le veto
- Dépassement de PFAS (somme des 20 PFAS > 0,1 µg/L)

#### Composition des Sous-Scores Boisson :

1. **Sécurité Sanitaire** ($S_{\text{securite}}$) :

   $$S_{\text{securite}} = \min(P_{\text{bact}}, P_{\text{pest}}, P_{\text{pfas}}, P_{\text{metaux}}, P_{\text{nitrates}})$$

2. **Minéraux & Équilibre** ($S_{\text{mineraux}}$) :

   $$S_{\text{mineraux}} = 0{,}70 \cdot N_{\text{nitrates}} + 0{,}15 \cdot N_{\text{chlorures}} + 0{,}15 \cdot N_{\text{sulfates}}$$

3. **Profil Gustatif** ($S_{\text{gout}}$) :

   $$S_{\text{gout}} = 0{,}60 \cdot N_{\text{chlore}} + 0{,}40 \cdot N_{\text{turbidite}}$$

---

### 🧴 Usage 2 : Cosmétique, Peau & Lavage

#### Formule globale :

$$S_{\text{cosmetique}} = 0{,}45 \cdot S_{\text{durete}} + 0{,}25 \cdot S_{\text{chlore}} + 0{,}15 \cdot S_{\text{pH}} + 0{,}15 \cdot S_{\text{metaux\_depots}}$$

#### Composition des Sous-Scores Cosmétique :

1. **Dureté & Calcaire** ($S_{\text{durete}}$) : basé sur le Titre Hydrotimétrique (TH en °fH).
   - *3 à 8 °fH* : Idéal pour la peau (Score 90–100)
   - *15 à 25 °fH* : Eau moyennement dure (Score 75–100)
   - *> 35 °fH* : Eau très dure (dessèchement cutané, tartre, surconsommation de savon)
2. **Chlore & Agressivité** ($S_{\text{chlore}}$) : évaluation de l'évaporation du chlore sous la douche et de l'oxydation de la kératine/film hydrolipidique.
3. **Respect Cutané** ($S_{\text{pH}}$) : adéquation avec le pH physiologique de la peau (~4,7–5,5). Plage idéale de l'eau : 6,8–7,4.
4. **Métaux & Dépôts** ($S_{\text{metaux\_depots}}$) :

   $$S_{\text{metaux\_depots}} = \min(N_{\text{Cu}}, N_{\text{Fe}}, N_{\text{Mn}})$$

---

### ☕ Indice Spécialisé Café / Thé (SCA Standard)

En complément, Quali'eau fournit un **Coffee & Tea Index** calculé selon les standards de la *Specialty Coffee Association* :
- **TDS estimé** : Cible ~150 mg/L ($0{,}65 \times \text{Conductivite}$)
- **Dureté calcique (GH)** : Cible ~68 mg/L $\text{CaCO}_3$ (~6,8 °fH)
- **Alcalinité totale (TAC / KH)** : Cible ~40 mg/L $\text{CaCO}_3$ (~4,0 °fH)
- **Chlore total** : Cible 0 mg/L

---

## 💡 Recommandations & Estimation Budgétaire

Pour chaque problème détecté (eau calcaire, chlore, polluants), des recommandations personnalisées et impartiales sont générées avec une **estimation budgétaire par palier technologique** (CAPEX/OPEX) :

### Dureté & Calcaire (Adoucisseurs / Douche)
- **15–25 °fH** : Adoucisseur standard 10–15 L (~700 € – 900 € | ~15 €/an)
- **25–40 °fH** : Adoucisseur reinforced 20–25 L (~1 200 € – 1 600 € | ~50 € – 70 €/an)
- **> 40 °fH** : Adoucisseur haute capacité > 25 L (~1 600 € – 2 000 € | ~70 € – 100 €/an)

### Polluants Chimiques (Filtration Eau de Boisson)
- **Dépassement modéré** : Filtre sous-évier à charbon actif (~80 € – 120 € | ~30 €/an)
- **Dépassement élevé** : Osmoseur inverse 3 étages (~200 € – 300 € | ~60 €/an)
- **Dépassement extrême (veto)** : Osmoseur à pompe de perméat + reminéralisation (~450 € – 700 € | ~90 €/an)

---

## 🏗️ Architecture Technique

Le projet adopte une **architecture 100 % statique hébergée sur GitHub Pages**, garantissant zéro coût d'hébergement et des performances optimales.

```mermaid
flowchart TD
    subgraph GitHub_Actions ["GitHub Actions (cron hebdo lundi 6h UTC, ou push sur master)"]
        direction TB
        G1["1. download_data.py<br/><i>Téléchargement ZIPs DIS data.gouv</i>"] --> G2["2. compute_scores.py<br/><i>Parsing TXT, agrégation & scoring</i>"]
        G2 --> G3["3. check_output.py<br/><i>Garde-fou avant publication</i>"]
        G3 --> G4["4. deploy-pages<br/><i>Publication directe (aucune donnée committée)</i>"]
    end

    subgraph GitHub_Pages ["Hébergement GitHub Pages (CDN)"]
        direction TB
        P1["<b>index.html / map.js / panel.js / style.css</b><br/><i>Vanilla JS + MapLibre GL</i>"]
        P2["<b>data/carte_scores.json</b><br/><i>Scores par commune pour la carte (géométries jointes côté client)</i>"]
        P3["<b>data/communes/{code}.json</b><br/><i>~35 000 fiches lazy-loaded</i>"]
    end

    GitHub_Actions -->|Deploy| GitHub_Pages
```

> Les fichiers de `public/data/` sont **générés** par le pipeline et ne sont pas versionnés : il faut exécuter le pipeline une fois (voir ci-dessous) avant de lancer le site en local.

---

## 📁 Structure du Dépôt

```
Quali'eau/
├── .github/
│   └── workflows/
│       └── update-data.yml      # Génération des données + déploiement GitHub Pages
├── pipeline/
│   ├── download_data.py         # Téléchargement & extraction des données SISE-EAUX
│   ├── compute_scores.py        # Moteur d'agrégation, de scoring et d'estimation budgétaire
│   ├── check_output.py          # Garde-fou de cohérence avant publication
│   └── requirements.txt         # Dépendances Python du pipeline
├── public/                      # Site web statique servi par GitHub Pages
│   ├── index.html               # Interface utilisateur principale
│   ├── map.js                   # Cartographie interactive (MapLibre GL)
│   ├── panel.js                 # Affichage des fiches communales et graphiques
│   ├── style.css                # Style CSS Vanilla (Design moderne & responsive)
│   └── data/                    # Généré par le pipeline, non versionné
│       ├── index.json           # Stats nationales & métadonnées du build
│       ├── carte_scores.json    # Scores par commune pour la carte nationale
│       └── communes/            # ~35 000 fiches JSON communales individuelles
├── tests/                       # Unit tests (pytest) pour le moteur de calcul
├── docs/archive/SPECIFICATION-v1.5.0.md  # Spécification d'origine, archivée (les « § » du code y renvoient)
└── README.md                    # Documentation générale du projet
```

---

## 🚀 Guide de Démarrage & Développement

### Prérequis

- **Python 3.12+**
- **Node.js / npm** (optionnel, pour un serveur local de dev type `serve` ou `http-server`)
- **Git**

### Exécution du Pipeline de Données

1. Installez les dépendances Python :
   ```bash
   pip install -r pipeline/requirements.txt
   ```

2. Téléchargez les données officielles SISE-EAUX (data.gouv.fr) :
   ```bash
   python -m pipeline.download_data
   ```

3. Calculez les scores et générez les fichiers JSON statiques :
   ```bash
   python -m pipeline.compute_scores
   ```

### Lancement du Serveur Web Local

Pour tester le site en local, vous pouvez utiliser le serveur HTTP natif de Python :

```bash
# Se placer dans le dossier public
cd public

# Lancement du serveur HTTP local sur le port 8000
python -m http.server 8000
```

Ouvrez ensuite `http://localhost:8000` dans votre navigateur.

---

## 🧪 Tests & Validation

Les tests automatisés vérifient la précision du moteur de calcul, le respect des règles de veto et l'exactitude des équations de scoring :

```bash
pytest tests/
```

---

## ⚖️ Mentions Légales & Licence

- **Source des données** : Ministère de la Santé / ARS via [data.gouv.fr](https://www.data.gouv.fr/fr/datasets/resultats-du-controle-sanitaire-de-leau-distribuee-commune-par-commune/) & API [Hub'eau](https://hubeau.eaufrance.fr/).
- **Licence des données** : Licence Ouverte / Open Licence (Etalab).
- **Avertissement** : Quali'eau est un outil d'information et d'évaluation indépendant. Seules les consignes et bulletins officiels émis par la Préfecture et l'ARS font foi sur le plan sanitaire réglementaire.
