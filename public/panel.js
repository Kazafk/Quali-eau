import { classeFromScore } from './scoring.js';
import { mesuresHtml } from './mesures.js';

const LABELS_SOUS_SCORES = {
  securite_sanitaire: 'Sécurité sanitaire',
  mineraux_equilibre: 'Minéraux & équilibre',
  gout_organoleptique: 'Goût & saveur',
  durete_calcaire: 'Dureté & calcaire',
  chlore_agressivite: 'Chlore & agressivité',
  respect_ph: 'Respect du pH',
  metaux_depots: 'Métaux & dépôts',
};

export function echapperHtml(texte) {
  return String(texte)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

// Motifs du veto sanitaire (diagnostic_sanitaire.motifs) : quel paramètre,
// quelle valeur, quelle limite. Absent des fiches générées avant cet ajout.
export function motifsVetoHtml(diagnostic) {
  const motifs = diagnostic && diagnostic.motifs;
  if (!motifs || motifs.length === 0) return '';
  const items = motifs.map((m) => `<li>${echapperHtml(m.message)}</li>`).join('');
  return `<ul class="veto-motifs">${items}</ul><p class="veto-source">Seules les consignes de l'ARS et de la préfecture font foi.</p>`;
}

export function jaugeHtml(titre, score, sousScores, vetoSanitaire, diagnostic) {
  if (score == null) {
    return `<div class="jauge"><h3>${titre}</h3><p class="jauge-indispo">Données insuffisantes</p></div>`;
  }
  const c = classeFromScore(score);
  const alerte = vetoSanitaire ? `<p class="jauge-veto">⚠ Alerte sanitaire</p>${motifsVetoHtml(diagnostic)}` : '';
  const lignes = Object.entries(sousScores || {})
    .map(([cle, valeur]) => `<div class="sous-score-row"><span>${LABELS_SOUS_SCORES[cle] || cle}</span><span>${valeur == null ? '—' : valeur}</span></div>`)
    .join('');
  return `
    <div class="jauge">
      <h3>${titre}</h3>
      <div class="jauge-score" style="color:${c.couleur}">${score} — ${c.classe} (${c.libelle})</div>
      ${alerte}
      <div class="sous-scores">${lignes}</div>
    </div>`;
}

function formaterDate(iso) {
  const [annee, mois, jour] = String(iso).split('-');
  return jour && mois && annee ? `${jour}/${mois}/${annee}` : String(iso);
}

function formaterNombre(valeur) {
  return String(valeur).replace('.', ',');
}

// Dépassement isolé (un seul prélèvement) : affiché avec sa date et son réseau,
// sans peser sur le score de la commune (cf. page méthodologie).
export function alertesLocaliseesHtml(alertes) {
  if (!alertes || alertes.length === 0) return '';
  const items = alertes.map((a) => {
    const reseau = a.nom_reseau ? `, réseau ${echapperHtml(a.nom_reseau)}` : '';
    return `<p><strong>${echapperHtml(a.parametre)} : ${echapperHtml(formaterNombre(a.valeur))} ${echapperHtml(a.unite)}</strong> (limite ${echapperHtml(formaterNombre(a.limite_qualite))} ${echapperHtml(a.unite)}) le ${echapperHtml(formaterDate(a.date_prelevement))}${reseau}.</p>`;
  }).join('');
  return `
    <div class="alerte-localisee">
      <h3>⚠ Prélèvement isolé non conforme</h3>
      ${items}
      <p>Un seul prélèvement est concerné : il n'est pas compté dans le score de la commune. Le plomb provient le plus souvent des canalisations de l'immeuble et non du réseau public. Si votre immeuble est ancien, faites vérifier vos canalisations ou demandez une analyse à votre robinet.</p>
    </div>`;
}

// Vigilance : eau conforme, mais au-dessus d'un repère de précaution tiré de
// la littérature scientifique (voir la page méthodologie). Deux niveaux
// d'affichage : « renforcée » (à mi-chemin de la limite ou au-delà), détaillée ;
// « simple » (juste au-dessus du repère), repliée pour ne pas noyer la fiche.
function ligneVigilance(v, avecConstat) {
  const source = v.source && v.source.url
    ? ` <a href="${echapperHtml(v.source.url)}" target="_blank" rel="noopener">${echapperHtml(v.source.reference)}</a>`
    : '';
  const constat = avecConstat ? `<br>${echapperHtml(v.constat)}` : '';
  return `<li><strong>${echapperHtml(v.message)}</strong>${constat}${source}</li>`;
}

export function vigilanceHtml(vigilances) {
  if (!vigilances || vigilances.length === 0) return '';
  // Les fiches générées avant l'ajout du niveau sont traitées comme renforcées.
  const renforcees = vigilances.filter((v) => v.niveau !== 'simple');
  const simples = vigilances.filter((v) => v.niveau === 'simple');
  const lien = '<p><a href="methodologie.html#veille">Comment ces repères sont choisis</a></p>';
  const replie = simples.length === 0 ? '' : `
      <details class="vigilance-simple">
        <summary>${simples.length} ${simples.length > 1 ? 'paramètres légèrement' : 'paramètre légèrement'} au-dessus d'un repère de précaution</summary>
        <p>Plus proches du repère de précaution que de la limite réglementaire.</p>
        <ul>${simples.map((v) => ligneVigilance(v, false)).join('')}</ul>
      </details>`;
  if (renforcees.length === 0) {
    return `<div class="vigilance vigilance-legere">${replie}${lien}</div>`;
  }
  return `
    <div class="vigilance">
      <h3>🔎 Vigilance renforcée (principe de précaution)</h3>
      <p>Ces paramètres ne déclenchent pas d'alerte réglementaire, mais ils sont au moins à mi-chemin entre le repère de précaution et la limite. Ce n'est pas une alerte sanitaire.</p>
      <ul>${renforcees.map((v) => ligneVigilance(v, true)).join('')}</ul>${replie}
      ${lien}
    </div>`;
}

// Historique sur 24 mois : dépassements passés d'un seuil d'alerte. Les scores
// ne portent que sur la période récente ; ce bloc rappelle ce qui s'est passé avant.
export function historiqueHtml(historique) {
  if (!historique || historique.length === 0) return '';
  const items = historique.map((h) => {
    const etat = h.statut === 'en_cours'
      ? '<span class="historique-etat historique-en-cours">Alerte en cours</span>'
      : '<span class="historique-etat historique-passe">Revenu sous le seuil</span>';
    const penalite = h.penalite_score >= 0.5
      ? ` <em>Pèse encore ${echapperHtml(formaterNombre(Math.round(h.penalite_score)))} point${Math.round(h.penalite_score) > 1 ? 's' : ''} sur le score de sécurité, de moins en moins jusqu'au ${echapperHtml(formaterDate(h.fin_penalite))}.</em>`
      : '';
    return `<li>${etat} ${echapperHtml(h.message)}${penalite}</li>`;
  }).join('');
  return `
    <details class="historique"${historique.some((h) => h.statut === 'passe') ? ' open' : ''}>
      <summary>🕘 Historique sur 2 ans</summary>
      <p>Dépassements relevés sur les 24 derniers mois. Un dépassement revenu sous le seuil retire encore des points, de moins en moins avec le temps.</p>
      <ul>${items}</ul>
    </details>`;
}

function sectionRecommandations(titre, items) {
  if (!items || items.length === 0) return '';
  const html = items.map((r) => {
    const cout = r.estimation_cout
      ? `<p class="reco-cout">${r.estimation_cout.materiel} — ${r.estimation_cout.achat_eur} € (entretien : ${r.estimation_cout.entretien_annuel_eur})</p>`
      : '';
    return `<div class="reco"><strong>${r.titre}</strong><p>${r.description}</p>${cout}</div>`;
  }).join('');
  return `<h4>${titre}</h4>${html}`;
}

export function recommandationsHtml(recommandations) {
  if (!recommandations || recommandations.length === 0) return '';
  const parUsage = { boisson: [], cosmetique: [] };
  for (const r of recommandations) {
    (parUsage[r.usage] || (parUsage[r.usage] = [])).push(r);
  }
  return `<h3>Recommandations</h3>${sectionRecommandations('🥤 Boisson & Santé', parUsage.boisson)}${sectionRecommandations('🧴 Cosmétique & Lavage', parUsage.cosmetique)}`;
}

const cacheFiches = new Map();
let requeteActuelle = 0;

function fermerPanneau() {
  document.getElementById('panel').hidden = true;
}

function ouvrirPanneau() {
  document.getElementById('panel').hidden = false;
}

// Données à afficher pour un réseau : le réseau principal est porté par la
// racine de la fiche, les autres par leur entrée dans fiche.reseaux.
export function donneesReseau(fiche, codeReseau) {
  const reseau = (fiche.reseaux || []).find((r) => r.code_reseau === codeReseau);
  return !reseau || reseau.principal ? fiche : reseau;
}

export function libelleReseau(reseau) {
  const nom = reseau.nom_reseau || `Réseau ${reseau.code_reseau}`;
  const quartiers = reseau.quartiers && reseau.quartiers.length ? ` — ${reseau.quartiers.join(', ')}` : '';
  return `${nom}${quartiers}${reseau.principal ? ' (principal)' : ''}`;
}

// Sélecteur affiché seulement si la commune est desservie par plusieurs réseaux.
export function selecteurReseauxHtml(fiche, codeSelectionne) {
  const reseaux = fiche.reseaux || [];
  if (reseaux.length < 2) return '';
  const options = reseaux.map((r) =>
    `<option value="${echapperHtml(r.code_reseau)}"${r.code_reseau === codeSelectionne ? ' selected' : ''}>${echapperHtml(libelleReseau(r))}</option>`
  ).join('');
  return `
    <div class="reseaux">
      <label for="select-reseau">Cette commune est desservie par ${reseaux.length} réseaux de distribution :</label>
      <select id="select-reseau">${options}</select>
      <p class="reseaux-note">La carte affiche le score du réseau principal (le plus contrôlé). Votre facture d'eau ou votre mairie indique le réseau de votre adresse.</p>
    </div>`;
}

function rendreFiche(nom, codeInsee, fiche, codeReseau) {
  const contenu = document.getElementById('panel-content');
  const entete = `<h2>${echapperHtml(nom)}</h2><p class="panel-code">${echapperHtml(codeInsee)}</p>`;
  if (fiche.statut_donnees === 'indisponible') {
    contenu.innerHTML = `${entete}<p class="panel-indispo">Aucune donnée disponible pour cette commune.</p>`;
    return;
  }
  const selection = codeReseau || fiche.reseau_principal;
  const donnees = donneesReseau(fiche, selection);
  const corps = donnees.statut_donnees === 'indisponible' || !donnees.scores
    ? '<p class="panel-indispo">Aucune donnée disponible pour ce réseau.</p>'
    : `
    ${alertesLocaliseesHtml(donnees.alertes_localisees)}
    ${jaugeHtml('🥤 Boisson & Santé', donnees.scores.boisson.score, donnees.scores.boisson.sous_scores, donnees.scores.boisson.veto_sanitaire, donnees.diagnostic_sanitaire)}
    ${vigilanceHtml(donnees.vigilance)}
    ${historiqueHtml(donnees.historique)}
    ${jaugeHtml('🧴 Cosmétique & Lavage', donnees.scores.cosmetique.score, donnees.scores.cosmetique.sous_scores, false)}
    ${recommandationsHtml(donnees.recommandations)}
    <details class="mesures" id="detail-mesures" data-reseau="${echapperHtml(selection)}">
      <summary>📋 Composition et toutes les mesures (24 mois)</summary>
      <div id="detail-mesures-contenu"><p class="panel-chargement">Chargement…</p></div>
    </details>`;
  contenu.innerHTML = `${entete}${selecteurReseauxHtml(fiche, selection)}${corps}`;
  const detail = document.getElementById('detail-mesures');
  if (detail) {
    detail.addEventListener('toggle', () => { if (detail.open) chargerMesures(detail.dataset.reseau); }, { once: true });
  }
  const select = document.getElementById('select-reseau');
  if (select) {
    select.addEventListener('change', () => rendreFiche(nom, codeInsee, fiche, select.value));
  }
}

async function chargerMesures(codeReseau) {
  const cible = document.getElementById('detail-mesures-contenu');
  try {
    const reponse = await fetch(`./data/mesures/${encodeURIComponent(codeReseau)}.json`);
    if (!reponse.ok) throw new Error(`HTTP ${reponse.status}`);
    const detail = await reponse.json();
    // La fiche a pu changer (autre commune, autre réseau) pendant le chargement.
    const encore = document.getElementById('detail-mesures');
    if (!encore || encore.dataset.reseau !== codeReseau) return;
    cible.innerHTML = mesuresHtml(detail);
  } catch (erreur) {
    console.error(erreur);
    if (cible.isConnected) {
      cible.innerHTML = '<p class="panel-erreur">Impossible de charger le détail des mesures. Réessayez plus tard.</p>';
    }
  }
}

function afficherErreurPanneau(nom) {
  document.getElementById('panel-content').innerHTML =
    `<h2>${echapperHtml(nom)}</h2><p class="panel-erreur">Impossible de charger les données de cette commune. Réessayez plus tard.</p>`;
}

export function afficherCommuneSansDonnees(codeInsee, nom) {
  ouvrirPanneau();
  requeteActuelle += 1; // invalide toute requête déjà en vol pour une commune précédente
  document.getElementById('panel-content').innerHTML =
    `<h2>${echapperHtml(nom)}</h2><p class="panel-code">${codeInsee}</p><p class="panel-indispo">Aucune donnée disponible pour cette commune.</p>`;
}

export async function afficherCommune(codeInsee, nom) {
  ouvrirPanneau();
  requeteActuelle += 1;
  const monNumero = requeteActuelle;
  document.getElementById('panel-content').innerHTML = `<h2>${echapperHtml(nom)}</h2><p class="panel-chargement">Chargement…</p>`;

  if (cacheFiches.has(codeInsee)) {
    rendreFiche(nom, codeInsee, cacheFiches.get(codeInsee));
    return;
  }

  try {
    const reponse = await fetch(`./data/communes/${codeInsee}.json`);
    if (!reponse.ok) {
      throw new Error(`HTTP ${reponse.status}`);
    }
    const fiche = await reponse.json();
    if (monNumero !== requeteActuelle) return;
    cacheFiches.set(codeInsee, fiche);
    rendreFiche(nom, codeInsee, fiche);
  } catch (erreur) {
    if (monNumero !== requeteActuelle) return;
    console.error(erreur);
    afficherErreurPanneau(nom);
  }
}

// Contenu libre dans le panneau (vue par polluant) ; annule un chargement de fiche en cours.
export function afficherContenuPanneau(html) {
  requeteActuelle += 1;
  ouvrirPanneau();
  document.getElementById('panel-content').innerHTML = html;
}

export function initPanel() {
  document.getElementById('panel-close').addEventListener('click', fermerPanneau);
}
