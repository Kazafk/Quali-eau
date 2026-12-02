# Référentiel des polluants et veille scientifique

> Page **générée** par `python -m pipeline.generer_wiki` à partir de `pipeline/precaution.py`.
> Ne pas la modifier à la main : corriger le référentiel, puis régénérer.

Pour chaque paramètre : la limite réglementaire, le repère de précaution retenu quand la recherche
est plus sévère, le seuil à partir duquel la vigilance est dite « renforcée », le constat de la revue
de littérature et ses sources. La méthode de revue est décrite dans
[`docs/veille-scientifique.md`](../veille-scientifique.md) ; l'effet sur le score dans
[Méthode de calcul](03-methode-de-calcul.md).

## Tableau de synthèse

| Paramètre | Code SANDRE | Limite réglementaire | Repère de précaution | Vigilance renforcée dès | Statut | Revue |
|---|---|---|---|---|---|---|
| Arsenic | 1369 | 10 µg/L | 5 µg/L | 7,5 µg/L | Recherche plus sévère | 2026-12-02 |
| Cadmium | 1388 | 5 µg/L | toute valeur quantifiée | 2,5 µg/L | Recherche plus sévère | 2026-12-02 |
| Chlorothalonil R471811 | 8865 | 0,9 µg/L | 0,1 µg/L | 0,5 µg/L | Recherche plus sévère | 2026-12-02 |
| Manganèse | 1394 | — | 78 µg/L | 117 µg/L | Recherche plus sévère | 2026-12-02 |
| Nitrates | 1340 | 50 mg/L | 4 mg/L | 27 mg/L | Recherche plus sévère | 2026-12-02 |
| PFAS (somme de 20 substances) | 8847 | 0,1 µg/L | 0,004 µg/L | 0,052 µg/L | Recherche plus sévère | 2026-12-02 |
| Plomb | 1382 | 10 µg/L | 3 µg/L | 6,5 µg/L | Recherche plus sévère | 2026-12-02 |
| Trihalométhanes (4 substances) | 2036 | 100 µg/L | 20 µg/L | 60 µg/L | Recherche plus sévère | 2026-12-02 |
| Turbidité | 1295 | 2 NFU | 0,5 NFU | 1,25 NFU | Recherche plus sévère | 2026-12-02 |
| Bactériologie | — | — | — | — | Signal à surveiller | 2026-12-02 |
| Bromates | 1751 | 10 µg/L | — | — | Signal à surveiller | 2026-12-02 |
| Chlore libre et total | 1398, 1399 | — | — | — | Signal à surveiller | 2026-12-02 |
| Chlorures | 1337 | 250 mg/L | — | — | Signal à surveiller | 2026-12-02 |
| Cuivre | 1392 | 2 mg/L | — | — | Alignée | 2026-12-02 |
| Dureté (TH) | 1345 | — | — | — | Alignée | 2026-12-02 |
| Fer | 1393 | 200 µg/L | — | — | Alignée | 2026-12-02 |
| Métazachlore ESA et OXA | 6895, 6894 | 0,9 µg/L | — | — | Alignée | 2026-12-02 |
| Nickel | 1386 | 20 µg/L | — | — | Alignée | 2026-12-02 |
| Nitrites | 1339 | 0,5 mg/L | — | — | Alignée | 2026-12-02 |
| Pesticides et métabolites pertinents | 6276 et molécules | 0,1 µg/L | — | — | Alignée | 2026-12-02 |
| Sulfates | 1338 | 250 mg/L | — | — | Alignée | 2026-12-02 |
| pH | 1302 | — | — | — | Alignée | 2026-12-02 |

## Recherche plus sévère

### Arsenic

Sur-risque cardiovasculaire rapporté sous 10 µg/L (dont +20 % de maladie coronarienne entre 5 et 10 µg/L) ; aucun seuil sûr identifié.

- Medgyesi et al., 2024, Environmental Health Perspectives — <https://doi.org/10.1289/ehp14410>
- Xu, Mondal & Polya, 2020, Int. J. Environ. Res. Public Health — <https://doi.org/10.3390/ijerph17072536>
- D'Ippoliti et al., 2015, PLoS ONE — <https://doi.org/10.1371/journal.pone.0138182>

### Cadmium

Cancérogène : aucun niveau d'exposition sûr ne peut être défini, l'exposition doit être aussi basse que possible. Toute valeur quantifiée est signalée.

- Nordberg et al., 2018, Pure and Applied Chemistry (rapport IUPAC) — <https://doi.org/10.1515/pac-2016-0910>

### Chlorothalonil R471811

Classé non pertinent par l'Anses (valeur indicative 0,9 µg/L), mais aucune étude toxicologique propre n'a été trouvée : son classement initial découlait de la cancérogénicité du chlorothalonil. Signalé dès 0,1 µg/L, seuil appliqué en Suisse.

- EFSA, 2018, EFSA Journal — <https://doi.org/10.2903/j.efsa.2018.5126>
- Kiefer et al., 2020, Water Research — <https://doi.org/10.1016/j.watres.2020.116066>

### Manganèse

Associé à des déficits de QI chez l'enfant : 78 µg/L est la borne basse de la concentration associée à une baisse de 1 % du QI de performance. Résultats moins nets à faible dose.

- Kullar et al., 2019, Environment International — <https://doi.org/10.1016/j.envint.2019.05.083>
- Bouchard et al., 2017, NeuroToxicology (pas d'association nette à faible dose) — <https://doi.org/10.1016/j.neuro.2017.07.024>

### Nitrates

La limite de 50 mg/L protège le nourrisson de la méthémoglobinémie, pas des effets chroniques. Une cohorte danoise de 1,7 million de personnes rapporte un sur-risque de cancer colorectal dès 3,87 mg/L ; une méta-analyse ne confirme pas ce lien.

- Schullehner et al., 2018, International Journal of Cancer — <https://doi.org/10.1002/ijc.31306>
- Ward et al., 2018, Int. J. Environ. Res. Public Health — <https://doi.org/10.3390/ijerph15071557>
- Picetti et al., 2022, Environmental Research (ne confirme pas) — <https://doi.org/10.1016/j.envres.2022.112988>

### PFAS (somme de 20 substances)

La dose tolérable de l'EFSA (4 PFAS) est très inférieure à ce que permet la limite européenne ; le Danemark retient 2 ng/L et la Suède 4 ng/L pour la somme de ces 4 PFAS. Faute de cette somme dans les données, le repère de 4 ng/L est appliqué à la somme des 20 (approximation prudente).

- EFSA CONTAM Panel, 2020, EFSA Journal — <https://doi.org/10.2903/j.efsa.2020.6223>
- Grung et al., 2024, Science of the Total Environment — <https://doi.org/10.1016/j.scitotenv.2024.174550>
- Reinikainen et al., 2024, Environment International (juge la dose EFSA trop prudente) — <https://doi.org/10.1016/j.envint.2024.108614>

### Plomb

Aucun seuil pour les effets neurologiques chez l'enfant ; la plombémie des jeunes enfants augmente dès 3,3 µg/L dans l'eau du robinet.

- Levallois et al., 2018, Current Environmental Health Reports — <https://doi.org/10.1007/s40572-018-0193-0>
- Levallois et al., 2013, J. Expo. Sci. Environ. Epidemiol. — <https://doi.org/10.1038/jes.2012.129>

### Trihalométhanes (4 substances)

Sous-produits de la chloration. Une méta-analyse rapporte un sur-risque de cancer de la vessie au-dessus de 41 µg/L, sous la limite européenne de 100 µg/L ; une cohorte suédoise ne trouve aucun lien sous 20 µg/L, niveau retenu comme repère.

- Helte et al., 2025, Environmental Health Perspectives — <https://doi.org/10.1289/ehp14505>
- Helte et al., 2021, ISEE Conference Abstracts (pas de lien sous 20 µg/L) — <https://doi.org/10.1289/isee.2021.o-to-077>

### Turbidité

La turbidité de l'eau distribuée est associée aux gastro-entérites dans 11 villes sur 17 étudiées, y compris pour des eaux filtrées et conformes ; l'association est plus forte aux turbidités élevées, mais elle n'est pas retrouvée partout. La littérature ne fixe pas de seuil : le repère est la référence de qualité la plus stricte en usage (0,5 NFU en sortie de traitement), la limite étant de 2 NFU au robinet.

- Beaudeau, 2018, Int. J. Environ. Res. Public Health — <https://doi.org/10.3390/ijerph15050867>
- De Roos et al., 2017, Environmental Health Perspectives — <https://doi.org/10.1289/ehp1090>
- Tinker et al., 2008, J. Expo. Sci. Environ. Epidemiol. (pas d'association pour l'eau filtrée) — <https://doi.org/10.1038/jes.2008.68>


## Signal à surveiller

### Bactériologie

Les bactéries indicatrices (E. coli, entérocoques) prédisent mal la présence de virus et de protozoaires : des pathogènes sont détectés dans des eaux conformes. Pas de seuil exploitable avec les données du contrôle sanitaire ; la vigilance sur la turbidité compense en partie.

- Richiardi et al., 2023, Water — <https://doi.org/10.3390/w15162964>
- Salvador et al., 2020, Water — <https://doi.org/10.3390/w12102824>

### Bromates

Paramètre suivi : alerte au-delà de la limite réglementaire de 10 µg/L. Constat de la revue de littérature à compléter ; aucun repère de précaution n'est appliqué pour l'instant.

- Röhl et al., 2022, Archives of Toxicology — <https://doi.org/10.1007/s00204-022-03255-9>
- Fawell & Walker, 2006, Toxicology — <https://doi.org/10.1016/j.tox.2005.12.019>
- Bull & Cotruvo, 2014, Ozone: Science & Engineering — <https://doi.org/10.1080/01919512.2014.941762>

### Chlore libre et total

Un essai randomisé chez 197 nourrissons trouve que l'eau chlorée enrichit les fonctions de résistance aux antibiotiques du microbiote intestinal, sans en changer la composition d'ensemble. Signal récent, sans seuil exploitable ; la chloration reste indispensable.

- Parkin et al., 2026, Communications Medicine — <https://doi.org/10.1038/s43856-026-01626-2>
- Chen et al., 2026, Journal of Hazardous Materials — <https://doi.org/10.1016/j.jhazmat.2026.141965>

### Chlorures

La salinité de l'eau (chlorure de sodium) est associée à une pression artérielle plus élevée dans environ la moitié des études. C'est le sodium, non mesuré ici, qui est en cause : pas de seuil exploitable sur les chlorures.

- Xeni et al., 2023, Environmental Research: Health — <https://doi.org/10.1088/2752-5309/ace076>
- Rosinger et al., 2025, Hypertension — <https://doi.org/10.1161/hypertensionaha.125.24751>


## Alignée

### Cuivre

Un essai randomisé chez le nourrisson ne trouve aucun effet indésirable à 2 mg/L ; les troubles digestifs apparaissent au-delà de 3 mg/L chez l'adulte.

- Olivares et al., 1998, J. Pediatr. Gastroenterol. Nutr. — <https://doi.org/10.1002/j.1536-4801.1998.tb00768.x>
- Taylor et al., 2019, Environmental Management — <https://doi.org/10.1007/s00267-019-01234-y>

### Dureté (TH)

Aucun risque sanitaire : une eau dure est au contraire associée à une moindre mortalité cardiovasculaire. Conséquence : il est conseillé de ne pas boire l'eau adoucie.

- Bykowska-Derda et al., 2023, Foods — <https://doi.org/10.3390/foods12173255>
- Tian et al., 2025, Environmental Health — <https://doi.org/10.1186/s12940-025-01166-7>

### Fer

La référence de 200 µg/L est d'abord esthétique. Les études rapportant des effets portent sur des teneurs bien plus élevées ou sont de faible qualité ; une revue russe recommande de ne pas dépasser 300 µg/L.

- Egorova & Kanatnikova, 2020, Hygiene and Sanitation — <https://doi.org/10.47470/0016-9900-2020-99-5-504-508>
- Browning et al., 2025, PLOS Water — <https://doi.org/10.1371/journal.pwat.0000234>

### Métazachlore ESA et OXA

L'EFSA les juge non toxicologiquement pertinents sur la base d'études dédiées (ni cancérogénicité ni toxicité générale partagées avec le métazachlore).

- EFSA, 2017, EFSA Journal — <https://doi.org/10.2903/j.efsa.2017.4833>

### Nickel

L'EFSA fixe une dose journalière tolérable de 13 µg/kg ; à 20 µg/L, l'eau en apporte une faible part. Réserve : les personnes sensibilisées au nickel peuvent réagir à de faibles doses prises à jeun.

- EFSA CONTAM Panel, 2020, EFSA Journal — <https://doi.org/10.2903/j.efsa.2020.6268>
- Haber et al., 2017, Regulatory Toxicology and Pharmacology — <https://doi.org/10.1016/j.yrtph.2017.03.011>

### Nitrites

Très peu d'études portent sur les nitrites de l'eau eux-mêmes (4 sur 59 dans une méta-analyse). Le site alerte déjà dès 0,1 mg/L (limite en sortie de traitement), soit plus bas que la limite au robinet de 0,5 mg/L et que la valeur guide de l'OMS (3 mg/L).

- Picetti et al., 2022, Environmental Research — <https://doi.org/10.1016/j.envres.2022.112988>
- Christensen et al., 2025, J. Toxicol. Environ. Health B — <https://doi.org/10.1080/10937404.2025.2559344>

### Pesticides et métabolites pertinents

La limite de 0,1 µg/L par molécule est déjà plus stricte que les valeurs toxicologiques par substance de l'OMS.

- Voutchkova et al., 2021, GEUS Bulletin — <https://doi.org/10.34194/geusb.v47.6090>

### Sulfates

Effet laxatif rapporté à des teneurs élevées, sans seuil établi ; rien sous la référence de 250 mg/L.

- Backer, 2000, Critical Reviews in Clinical Laboratory Sciences — <https://doi.org/10.1080/10408360091174259>

### pH

Pas d'effet sanitaire direct dans la plage 6,5 – 9. Un pH bas accroît la libération de plomb et de cuivre par les canalisations : ce risque est suivi par ces métaux.

- Ng & Lin, 2015, Environmental Chemistry — <https://doi.org/10.1071/en15156>
- Hsu et al., 2024, Environmental Pollution — <https://doi.org/10.1016/j.envpol.2024.124154>

## Lecture des statuts

- **Recherche plus sévère** : des études rapportent des effets sous la limite réglementaire. Un repère de précaution s'applique : la fiche affiche une vigilance et le score de sécurité baisse.
- **Signal à surveiller** : la littérature signale un effet, sans seuil exploitable avec les données disponibles. Aucun effet sur le score ; à réexaminer en priorité.
- **Alignée** : la réglementation est au moins aussi stricte que la littérature.
