// Détail des mesures d'un réseau (data/mesures/{code_reseau}.json, produit par
// pipeline/detail_mesures.py) : composition moyenne de l'eau, puis un bloc
// repliable par paramètre avec chaque mesure datée et un repère visuel quand
// elle dépasse le seuil d'alerte ou le repère de précaution.
//
// Format : une date est un nombre de jours depuis `detail.base` ; une mesure
// est [jours, valeur], suivie de 1 si elle est sous la limite de quantification.
const MAX_LIGNES = 300;
const JOUR_MS = 86400000;
const FENETRE_COMPOSITION_JOURS = 365;
const GROUPES = [
  ['composition', '💧 Composition de l\'eau'],
  ['polluants', '🧪 Polluants et substances indésirables'],
  ['traitement', '🚰 Traitement et aspect'],
];
// Paramètres repris dans le tableau de composition, dans l'ordre d'une étiquette d'eau.
const CODES_ETIQUETTE = ['1345', '1347', '1374', '1372', '1375', '1367', '1327', '1338', '1337', '1340', '7073', '1303', '1302'];

function echapper(texte) {
  return String(texte ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

export function formaterNombreMesure(valeur) {
  if (valeur == null) return '';
  return Number(valeur).toLocaleString('fr-FR', { maximumSignificantDigits: 4 });
}

export function dateDepuisBase(base, jours) {
  const [annee, mois, jour] = base.split('-').map(Number);
  const d = new Date(Date.UTC(annee, mois - 1, jour) + jours * JOUR_MS);
  const deux = (n) => String(n).padStart(2, '0');
  return `${deux(d.getUTCDate())}/${deux(d.getUTCMonth() + 1)}/${d.getUTCFullYear()}`;
}

// 'seuil' : au-dessus du seuil d'alerte ; 'repere' : au-dessus du repère de précaution ; '' sinon.
// Une mesure sous la limite de quantification n'est jamais signalée.
export function etatMesure([, valeur, sousLq], parametre) {
  if (sousLq) return '';
  if (parametre.limite != null && valeur > parametre.limite) return 'seuil';
  if (parametre.repere != null && valeur > parametre.repere) return 'repere';
  return '';
}

export function resumeParametre(parametre) {
  const mesures = parametre.mesures;
  const quantifiees = mesures.filter((m) => !m[2]);
  const auDessusSeuil = mesures.filter((m) => etatMesure(m, parametre) === 'seuil').length;
  const auDessusRepere = mesures.filter((m) => etatMesure(m, parametre) === 'repere').length;
  const max = quantifiees.length ? Math.max(...quantifiees.map((m) => m[1])) : null;
  return { nb: mesures.length, nbQuantifiees: quantifiees.length, auDessusSeuil, auDessusRepere, max, derniere: mesures[0] };
}

// Moyenne simple des mesures des 12 mois précédant la mesure la plus récente du
// réseau (une mesure non détectée compte pour 0, comme dans les scores).
export function moyenneRecente(parametre, jourMax) {
  const recentes = parametre.mesures.filter((m) => m[0] > jourMax - FENETRE_COMPOSITION_JOURS);
  if (!recentes.length) return null;
  const somme = recentes.reduce((total, m) => total + (m[2] ? 0 : m[1]), 0);
  return { moyenne: somme / recentes.length, nb: recentes.length };
}

// Classes de dureté alignées sur les paliers du score « Dureté & calcaire ».
export function classeDurete(th) {
  if (th < 8) return 'très douce';
  if (th <= 15) return 'douce';
  if (th <= 25) return 'moyennement dure';
  if (th <= 35) return 'dure';
  return 'très dure';
}

function valeurHtml(mesure, unite) {
  const [, valeur, sousLq] = mesure;
  const texte = sousLq
    ? `non détecté${valeur > 0 ? ` (&lt; ${formaterNombreMesure(valeur)})` : ''}`
    : formaterNombreMesure(valeur);
  return `${texte}${!sousLq && unite ? ` ${echapper(unite)}` : ''}`;
}

const LIBELLES_ETAT = { seuil: 'au-dessus du seuil', repere: 'au-dessus du repère' };

export function parametreHtml(parametre, base) {
  const r = resumeParametre(parametre);
  const unite = parametre.unite;
  const seuils = [];
  if (parametre.limite != null) seuils.push(`seuil ${formaterNombreMesure(parametre.limite)} ${echapper(unite)}`);
  if (parametre.repere != null) {
    seuils.push(parametre.repere === 0 ? 'repère de précaution : toute quantité' : `repère de précaution ${formaterNombreMesure(parametre.repere)} ${echapper(unite)}`);
  }
  if (parametre.reference) seuils.push(echapper(parametre.reference));
  if (r.max != null) seuils.push(`maximum mesuré ${formaterNombreMesure(r.max)} ${echapper(unite)}`);
  const pastille = r.auDessusSeuil ? 'seuil' : r.auDessusRepere ? 'repere' : 'ok';
  const signal = r.auDessusSeuil
    ? ` · <strong>${r.auDessusSeuil} au-dessus du seuil</strong>`
    : r.auDessusRepere ? ` · ${r.auDessusRepere} au-dessus du repère` : '';
  const lignes = parametre.mesures.slice(0, MAX_LIGNES).map((m) => {
    const etat = etatMesure(m, parametre);
    return `<tr class="mesure-${etat || 'ok'}"><td>${dateDepuisBase(base, m[0])}</td><td>${valeurHtml(m, unite)}</td><td>${etat ? LIBELLES_ETAT[etat] : ''}</td></tr>`;
  }).join('');
  const reste = parametre.mesures.length - MAX_LIGNES;
  return `
    <details class="mesures-parametre">
      <summary><span class="mesures-pastille mesures-pastille-${pastille}"></span>
        <span class="mesures-nom">${echapper(parametre.nom)}</span>
        <span class="mesures-resume">${r.nb} mesure${r.nb > 1 ? 's' : ''} · dernière : ${valeurHtml(r.derniere, unite)} le ${dateDepuisBase(base, r.derniere[0])}${signal}</span>
      </summary>
      ${seuils.length ? `<p class="mesures-seuils">${seuils.join(' · ')}</p>` : ''}
      <table class="mesures-table"><thead><tr><th>Date</th><th>Valeur</th><th></th></tr></thead><tbody>${lignes}</tbody></table>
      ${reste > 0 ? `<p class="mesures-seuils">${reste} mesures plus anciennes non affichées.</p>` : ''}
    </details>`;
}

export function bacteriologieHtml(conclusions, base) {
  if (!conclusions || !conclusions.length) return '';
  const nonConformes = conclusions.filter((c) => !c[1]).length;
  const lignes = conclusions.slice(0, MAX_LIGNES).map((c) =>
    `<tr class="mesure-${c[1] ? 'ok' : 'seuil'}"><td>${dateDepuisBase(base, c[0])}</td><td>${c[1] ? 'conforme' : 'non conforme'}</td></tr>`).join('');
  const reste = conclusions.length - MAX_LIGNES;
  return `
    <details class="mesures-parametre">
      <summary><span class="mesures-pastille mesures-pastille-${nonConformes ? 'seuil' : 'ok'}"></span>
        <span class="mesures-nom">Bactériologie</span>
        <span class="mesures-resume">${conclusions.length} prélèvement${conclusions.length > 1 ? 's' : ''} · dernier : ${conclusions[0][1] ? 'conforme' : 'non conforme'} le ${dateDepuisBase(base, conclusions[0][0])}${nonConformes ? ` · <strong>${nonConformes} non conforme${nonConformes > 1 ? 's' : ''}</strong>` : ''}</span>
      </summary>
      <p class="mesures-seuils">Conclusion officielle de chaque prélèvement.</p>
      <table class="mesures-table"><thead><tr><th>Date</th><th>Conclusion</th></tr></thead><tbody>${lignes}</tbody></table>
      ${reste > 0 ? `<p class="mesures-seuils">${reste} prélèvements plus anciens non affichés.</p>` : ''}
    </details>`;
}

// Tableau « étiquette » : composition moyenne sur 12 mois, comme sur une bouteille d'eau.
export function compositionHtml(detail) {
  const parametres = detail.parametres || [];
  const jourMax = Math.max(0, ...parametres.map((p) => p.mesures[0][0]));
  const parCode = new Map(parametres.map((p) => [p.code, p]));
  const lignes = [];
  let durete = null;
  for (const code of CODES_ETIQUETTE) {
    const parametre = parCode.get(code);
    const m = parametre && moyenneRecente(parametre, jourMax);
    if (!m) continue;
    if (code === '1345') durete = m.moyenne;
    const valeur = Number(m.moyenne.toPrecision(3)).toLocaleString('fr-FR', { maximumSignificantDigits: 3 });
    lignes.push(`<tr><td>${echapper(parametre.nom)}</td><td>${valeur}${parametre.unite ? ` ${echapper(parametre.unite)}` : ''}</td><td>${m.nb} mesure${m.nb > 1 ? 's' : ''}</td></tr>`);
  }
  if (!lignes.length) return '';
  const type = durete != null
    ? `<p class="composition-type">Eau <strong>${classeDurete(durete)}</strong> (dureté moyenne ${formaterNombreMesure(Number(durete.toPrecision(3)))} °f)</p>`
    : '';
  return `
    <div class="composition">
      <h4>Composition moyenne sur 12 mois</h4>
      ${type}
      <table class="mesures-table composition-table"><tbody>${lignes.join('')}</tbody></table>
    </div>`;
}

export function mesuresHtml(detail) {
  const base = detail.base;
  const parametres = detail.parametres || [];
  const groupes = GROUPES.map(([id, titre]) => {
    const blocs = parametres.filter((p) => (p.groupe || 'polluants') === id).map((p) => parametreHtml(p, base));
    if (id === 'polluants') blocs.unshift(bacteriologieHtml(detail.bacteriologie, base));
    const contenu = blocs.join('');
    return contenu ? `<h4>${titre}</h4>${contenu}` : '';
  }).join('');
  if (!groupes) return '<p class="panel-indispo">Aucune mesure sur les 24 derniers mois.</p>';
  return `${compositionHtml(detail)}
    <p class="mesures-seuils">Mesures du contrôle sanitaire sur ce réseau, de la plus récente à la plus ancienne. « Non détecté » : sous la limite de quantification du laboratoire. Touchez un paramètre pour voir ses mesures.</p>${groupes}`;
}
