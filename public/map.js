import { NO_DATA, SCORE_THRESHOLDS } from './scoring.js';
import { joindreScoresSurGeojson, resolveCodeInsee } from './geo_join.js';
import { afficherCommune, afficherCommuneSansDonnees, initPanel } from './panel.js';
import { initRecherche } from './search.js';
import {
  centreFeature, indexerCommunes, joindreExpositionSurGeojson, legendeExpositionHtml, panneauPolluantHtml,
} from './polluants.js';

const CARTE_SCORES_URL = './data/carte_scores.json';
// Épinglé au dernier commit ayant touché ce fichier (vérifié via l'API GitHub) plutôt
// que la branche master mutable — évite qu'un changement amont (format, suppression)
// casse silencieusement la carte en production.
const GEOJSON_URL = 'https://raw.githubusercontent.com/gregoiredavid/france-geojson/45daa2d069a8da3ec4efb6672388fc3dc02e36e2/communes-version-simplifiee.geojson';
const POLLUANTS_URL = './data/polluants';
const ZOOM_BORDURES_DEBUT = 7;
const ZOOM_BORDURES_PLEIN = 9;
const MAP_STYLE = 'https://tiles.openfreemap.org/styles/positron';

let carteScores = null;
let geojson = null;
let map = null;
let indicateurActif = 'score_boisson';
let chargementReussi = false;
let indexPolluants = null;
let indexCommunes = null;
const cartesPolluants = new Map();
let polluantActif = '';

async function chargerDonnees() {
  const [reponseScores, reponseGeojson] = await Promise.all([
    fetch(CARTE_SCORES_URL),
    fetch(GEOJSON_URL),
  ]);
  if (!reponseScores.ok || !reponseGeojson.ok) {
    throw new Error(`Échec du chargement (scores: ${reponseScores.status}, geojson: ${reponseGeojson.status})`);
  }
  carteScores = await reponseScores.json();
  geojson = await reponseGeojson.json();
}

function afficherErreur() {
  document.getElementById('map-error').hidden = false;
  document.getElementById('map').hidden = true;
  document.getElementById('recherche-input').disabled = true;
  document.getElementById('btn-geoloc').disabled = true;
}

export function selectionnerCommune(code, nom) {
  if (!carteScores[code]) {
    afficherCommuneSansDonnees(code, nom);
    return;
  }
  afficherCommune(code, nom);
}

function onClicCommune(event) {
  const feature = event.features[0];
  const code = resolveCodeInsee(feature.properties.code);
  selectionnerCommune(code, feature.properties.nom);
}

export function centrerEtSelectionner(code, nom, lon, lat) {
  map.flyTo({ center: [lon, lat], zoom: 11 });
  selectionnerCommune(code, nom);
}

function renderLegend() {
  const lignes = SCORE_THRESHOLDS.map(
    (p) => `<div class="legend-row"><span class="legend-swatch" style="background:${p.couleur}"></span>${p.classe} — ${p.libelle}</div>`
  );
  lignes.push(
    `<div class="legend-row"><span class="legend-swatch" style="background:${NO_DATA.couleur}"></span>${NO_DATA.libelle}</div>`
  );
  document.getElementById('legend').innerHTML = lignes.join('');
}

function activerIndicateur(indicateur) {
  if (!map || !map.getSource('communes')) {
    return;
  }
  indicateurActif = indicateur;
  polluantActif = '';
  document.getElementById('select-polluant').value = '';
  document.getElementById('select-polluant').classList.remove('active');
  renderLegend();
  document.getElementById('btn-boisson').classList.toggle('active', indicateur === 'score_boisson');
  document.getElementById('btn-cosmetique').classList.toggle('active', indicateur === 'score_cosmetique');
  joindreScoresSurGeojson(geojson, carteScores, indicateurActif);
  map.getSource('communes').setData(geojson);
}

async function activerPolluant(id) {
  if (!id) {
    activerIndicateur(indicateurActif);
    return;
  }
  const theme = indexPolluants.themes.find((t) => t.id === id);
  if (!theme || !map || !map.getSource('communes')) return;
  polluantActif = id;
  const select = document.getElementById('select-polluant');
  select.value = id;
  select.classList.add('active');
  document.getElementById('btn-boisson').classList.remove('active');
  document.getElementById('btn-cosmetique').classList.remove('active');
  try {
    if (!cartesPolluants.has(id)) {
      const reponse = await fetch(`${POLLUANTS_URL}/${id}.json`);
      if (!reponse.ok) throw new Error(`HTTP ${reponse.status}`);
      cartesPolluants.set(id, await reponse.json());
    }
  } catch (erreur) {
    console.error(erreur);
    afficherContenuPanneau('<p class="panel-erreur">Impossible de charger la carte de ce polluant. Réessayez plus tard.</p>');
    return;
  }
  if (polluantActif !== id) return; // un autre choix a été fait pendant le chargement
  const carte = cartesPolluants.get(id);
  joindreExpositionSurGeojson(geojson, carte);
  map.getSource('communes').setData(geojson);
  document.getElementById('legend').innerHTML = legendeExpositionHtml(theme);
  indexCommunes = indexCommunes || indexerCommunes(geojson);
  afficherContenuPanneau(panneauPolluantHtml(theme, carte, indexCommunes));
}

async function initPolluants() {
  const select = document.getElementById('select-polluant');
  try {
    const reponse = await fetch(`${POLLUANTS_URL}/index.json`);
    if (!reponse.ok) throw new Error(`HTTP ${reponse.status}`);
    indexPolluants = await reponse.json();
  } catch (erreur) {
    console.error(erreur);
    select.hidden = true; // la carte des scores reste utilisable sans la vue par polluant
    return;
  }
  for (const theme of indexPolluants.themes) {
    const option = document.createElement('option');
    option.value = theme.id;
    option.textContent = theme.nom;
    select.appendChild(option);
  }
  select.addEventListener('change', () => activerPolluant(select.value));
  document.getElementById('panel-content').addEventListener('click', (event) => {
    const bouton = event.target.closest('.classement-commune');
    if (!bouton) return;
    const commune = indexCommunes && indexCommunes.get(bouton.dataset.code);
    if (!commune) return;
    const [lon, lat] = centreFeature(commune.feature);
    centrerEtSelectionner(bouton.dataset.code, commune.nom, lon, lat);
  });
  const demande = new URLSearchParams(window.location.search).get('polluant');
  if (demande) activerPolluant(demande);
}

function initBascule() {
  document.getElementById('btn-boisson').addEventListener('click', () => activerIndicateur('score_boisson'));
  document.getElementById('btn-cosmetique').addEventListener('click', () => activerIndicateur('score_cosmetique'));
}

function initCarte() {
  renderLegend();
  initBascule();
  initPanel();
  initRecherche(centrerEtSelectionner);
  joindreScoresSurGeojson(geojson, carteScores, indicateurActif);

  map = new maplibregl.Map({
    container: 'map',
    style: MAP_STYLE,
    center: [2.5, 46.6],
    zoom: 4.5,
  });
  map.addControl(new maplibregl.NavigationControl(), 'top-right');

  map.on('load', () => {
    map.addSource('communes', { type: 'geojson', data: geojson });
    map.addLayer({
      id: 'communes-fill',
      type: 'fill',
      source: 'communes',
      paint: {
        'fill-color': ['coalesce', ['get', 'color'], NO_DATA.couleur],
        'fill-opacity': 0.75,
      },
    });
    map.addLayer({
      id: 'communes-line',
      type: 'line',
      source: 'communes',
      // Bordures invisibles à l'échelle nationale (elles blanchissent la carte),
      // puis progressivement visibles entre les zooms 7 et 9.
      minzoom: ZOOM_BORDURES_DEBUT,
      paint: {
        'line-color': '#ffffff',
        'line-width': ['interpolate', ['linear'], ['zoom'], ZOOM_BORDURES_DEBUT, 0.2, 11, 0.8],
        'line-opacity': ['interpolate', ['linear'], ['zoom'], ZOOM_BORDURES_DEBUT, 0, ZOOM_BORDURES_PLEIN, 1],
      },
    });
    map.on('click', 'communes-fill', onClicCommune);
    map.on('mouseenter', 'communes-fill', () => { map.getCanvas().style.cursor = 'pointer'; });
    map.on('mouseleave', 'communes-fill', () => { map.getCanvas().style.cursor = ''; });
    chargementReussi = true;
    initPolluants();
  });

  map.on('error', (e) => {
    console.error('Erreur MapLibre :', e.error);
    if (!chargementReussi) {
      afficherErreur();
    }
  });
}

async function demarrer() {
  try {
    await chargerDonnees();
    initCarte();
  } catch (erreur) {
    console.error(erreur);
    afficherErreur();
  }
}

demarrer();
