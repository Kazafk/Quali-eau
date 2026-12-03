// Vue nationale par polluant : coloration de la carte par niveau d'exposition
// (data/polluants/{id}.json, produit par pipeline/vue_nationale.py) et liste
// des communes les plus exposées.
import { resolveCodeInsee } from './geo_join.js';

export const NIVEAUX_EXPOSITION = [
  { niveau: 5, couleur: '#c2185b', libelle: 'Alerte en cours' },
  { niveau: 4, couleur: '#7e57c2', libelle: 'Dépassement il y a moins de 2 ans' },
  { niveau: 3, couleur: '#f2994a', libelle: 'Vigilance renforcée' },
  { niveau: 2, couleur: '#f4d35e', libelle: 'Vigilance' },
  { niveau: 1, couleur: '#a8d5ba', libelle: 'Recherché, sans signal' },
  { niveau: 0, couleur: '#d5d5d5', libelle: 'Non recherché' },
];
const PAR_NIVEAU = Object.fromEntries(NIVEAUX_EXPOSITION.map((n) => [n.niveau, n]));
const NOMS_VILLES_ARRONDISSEMENTS = { 75056: 'Paris', 69123: 'Lyon', 13055: 'Marseille' };

function echapper(texte) {
  return String(texte ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

export function formaterValeur(valeur, unite) {
  if (valeur == null) return '';
  const texte = Number(valeur.toPrecision(3)).toLocaleString('fr-FR', { maximumSignificantDigits: 3 });
  return unite ? `${texte} ${unite}` : texte;
}

export function joindreExpositionSurGeojson(geojson, carte) {
  for (const feature of geojson.features) {
    const entree = carte[resolveCodeInsee(feature.properties.code)];
    feature.properties.color = PAR_NIVEAU[entree ? entree[0] : 0].couleur;
  }
  return geojson;
}

export function legendeExpositionHtml(theme) {
  const total = theme.nb_communes;
  const lignes = NIVEAUX_EXPOSITION.map((n) => {
    const nb = total[String(n.niveau)] ?? 0;
    return `<div class="legend-row"><span class="legend-swatch" style="background:${n.couleur}"></span>${n.libelle} <span class="legend-nb">${nb.toLocaleString('fr-FR')}</span></div>`;
  });
  return `<div class="legend-titre">${echapper(theme.nom)}</div>${lignes.join('')}`;
}

// Point représentatif d'une commune : centre de la boîte englobante (suffit pour centrer la carte).
export function centreFeature(feature) {
  let minX = Infinity; let minY = Infinity; let maxX = -Infinity; let maxY = -Infinity;
  const parcourir = (coords) => {
    if (typeof coords[0] === 'number') {
      minX = Math.min(minX, coords[0]); maxX = Math.max(maxX, coords[0]);
      minY = Math.min(minY, coords[1]); maxY = Math.max(maxY, coords[1]);
    } else {
      coords.forEach(parcourir);
    }
  };
  parcourir(feature.geometry.coordinates);
  return [(minX + maxX) / 2, (minY + maxY) / 2];
}

// code INSEE -> { nom, feature } ; Paris, Lyon et Marseille sont rattachées à leur premier arrondissement.
export function indexerCommunes(geojson) {
  const index = new Map();
  for (const feature of geojson.features) {
    const code = resolveCodeInsee(feature.properties.code);
    if (!index.has(code)) {
      index.set(code, { nom: NOMS_VILLES_ARRONDISSEMENTS[code] ?? feature.properties.nom, feature });
    }
  }
  return index;
}

export function classerCommunes(carte, niveauMin = 2, limite = 100) {
  return Object.entries(carte)
    .filter(([, [niveau]]) => niveau >= niveauMin)
    .sort(([codeA, [nA, vA]], [codeB, [nB, vB]]) => nB - nA || (vB ?? -1) - (vA ?? -1) || codeA.localeCompare(codeB))
    .slice(0, limite)
    .map(([code, [niveau, valeur]]) => ({ code, niveau, valeur }));
}

export function panneauPolluantHtml(theme, carte, communes) {
  const nb = theme.nb_communes;
  const total = Object.values(nb).reduce((a, b) => a + b, 0);
  const recherche = total - (nb['0'] ?? 0);
  const exposees = (nb['5'] ?? 0) + (nb['4'] ?? 0) + (nb['3'] ?? 0) + (nb['2'] ?? 0);
  const pct = (n) => (total ? (100 * n / total).toLocaleString('fr-FR', { maximumFractionDigits: 1 }) : '0');
  const seuils = [];
  if (theme.limite_reglementaire != null) seuils.push(`limite réglementaire ${formaterValeur(theme.limite_reglementaire, theme.unite)}`);
  if (theme.repere_precaution != null) {
    seuils.push(theme.repere_precaution === 0
      ? 'repère de précaution : toute quantité mesurée'
      : `repère de précaution ${formaterValeur(theme.repere_precaution, theme.unite)}`);
  }
  const lignes = classerCommunes(carte).map((c) => {
    const commune = communes.get(c.code);
    const nom = commune ? commune.nom : c.code;
    const n = PAR_NIVEAU[c.niveau];
    return `<li><button type="button" class="classement-commune" data-code="${echapper(c.code)}">
      <span class="legend-swatch" style="background:${n.couleur}" title="${n.libelle}"></span>
      <span class="classement-nom">${echapper(nom)} <small>(${echapper(c.code.slice(0, c.code.startsWith('97') ? 3 : 2))})</small></span>
      <span class="classement-valeur">${echapper(formaterValeur(c.valeur, theme.unite))}</span></button></li>`;
  });
  const liste = lignes.length
    ? `<h3>Communes les plus exposées</h3>
       <p class="panel-code">Classées par niveau puis par teneur moyenne. Les 100 premières sur ${exposees.toLocaleString('fr-FR')}. Touchez une commune pour ouvrir sa fiche.</p>
       <ol class="classement">${lignes.join('')}</ol>`
    : '<p>Aucune commune au-dessus du repère de précaution pour ce polluant.</p>';
  return `<h2>${echapper(theme.nom)}</h2>
    ${seuils.length ? `<p class="panel-code">${echapper(seuils.join(' · '))}</p>` : ''}
    <ul class="exposition-resume">
      <li><strong>${(nb['5'] ?? 0).toLocaleString('fr-FR')}</strong> communes en alerte (${pct(nb['5'] ?? 0)} %)</li>
      <li><strong>${(nb['4'] ?? 0).toLocaleString('fr-FR')}</strong> avec un dépassement il y a moins de 2 ans</li>
      <li><strong>${((nb['3'] ?? 0) + (nb['2'] ?? 0)).toLocaleString('fr-FR')}</strong> en vigilance, dont ${(nb['3'] ?? 0).toLocaleString('fr-FR')} renforcée</li>
      <li><strong>${(nb['0'] ?? 0).toLocaleString('fr-FR')}</strong> où il n'a pas été recherché (${pct(nb['0'] ?? 0)} %)</li>
    </ul>
    <p class="panel-code">Recherché dans ${recherche.toLocaleString('fr-FR')} communes sur ${total.toLocaleString('fr-FR')}. « Non recherché » ne veut pas dire absent. Le niveau est celui du réseau principal de la commune.</p>
    ${theme.note ? `<p class="panel-code">${echapper(theme.note)}</p>` : ''}
    ${liste}`;
}
