// Détail des mesures d'un réseau (data/mesures/{code_reseau}.json, produit par
// pipeline/detail_mesures.py) : un bloc repliable par paramètre, avec chaque
// mesure datée et un repère visuel quand elle dépasse le seuil ou le repère.
const MAX_LIGNES = 300;

function echapper(texte) {
  return String(texte ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

export function formaterNombreMesure(valeur) {
  if (valeur == null) return '';
  return Number(valeur).toLocaleString('fr-FR', { maximumSignificantDigits: 4 });
}

export function formaterDateMesure(iso) {
  const [annee, mois, jour] = String(iso).split('-');
  return `${jour}/${mois}/${annee}`;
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

function valeurHtml(mesure, unite) {
  const [, valeur, sousLq] = mesure;
  const texte = sousLq
    ? `non détecté${valeur > 0 ? ` (&lt; ${formaterNombreMesure(valeur)})` : ''}`
    : formaterNombreMesure(valeur);
  return `${texte}${!sousLq && unite ? ` ${echapper(unite)}` : ''}`;
}

const LIBELLES_ETAT = { seuil: 'au-dessus du seuil', repere: 'au-dessus du repère' };

export function parametreHtml(parametre) {
  const r = resumeParametre(parametre);
  const unite = parametre.unite;
  const seuils = [];
  if (parametre.limite != null) seuils.push(`seuil ${formaterNombreMesure(parametre.limite)} ${echapper(unite)}`);
  if (parametre.repere != null) {
    seuils.push(parametre.repere === 0 ? 'repère de précaution : toute quantité' : `repère de précaution ${formaterNombreMesure(parametre.repere)} ${echapper(unite)}`);
  }
  const pastille = r.auDessusSeuil ? 'seuil' : r.auDessusRepere ? 'repere' : 'ok';
  const signal = r.auDessusSeuil
    ? ` · <strong>${r.auDessusSeuil} au-dessus du seuil</strong>`
    : r.auDessusRepere ? ` · ${r.auDessusRepere} au-dessus du repère` : '';
  const lignes = parametre.mesures.slice(0, MAX_LIGNES).map((m) => {
    const etat = etatMesure(m, parametre);
    return `<tr class="mesure-${etat || 'ok'}"><td>${formaterDateMesure(m[0])}</td><td>${valeurHtml(m, unite)}</td><td>${etat ? LIBELLES_ETAT[etat] : ''}</td></tr>`;
  }).join('');
  const reste = parametre.mesures.length - MAX_LIGNES;
  return `
    <details class="mesures-parametre">
      <summary><span class="mesures-pastille mesures-pastille-${pastille}"></span>
        <span class="mesures-nom">${echapper(parametre.nom)}</span>
        <span class="mesures-resume">${r.nb} mesure${r.nb > 1 ? 's' : ''} · dernière : ${valeurHtml(r.derniere, unite)} le ${formaterDateMesure(r.derniere[0])}${signal}</span>
      </summary>
      ${seuils.length ? `<p class="mesures-seuils">${seuils.join(' · ')}${r.max != null ? ` · maximum mesuré ${formaterNombreMesure(r.max)} ${echapper(unite)}` : ''}</p>` : ''}
      <table class="mesures-table"><thead><tr><th>Date</th><th>Valeur</th><th></th></tr></thead><tbody>${lignes}</tbody></table>
      ${reste > 0 ? `<p class="mesures-seuils">${reste} mesures plus anciennes non affichées.</p>` : ''}
    </details>`;
}

export function bacteriologieHtml(conclusions) {
  if (!conclusions || !conclusions.length) return '';
  const nonConformes = conclusions.filter((c) => !c[1]).length;
  const lignes = conclusions.slice(0, MAX_LIGNES).map((c) =>
    `<tr class="mesure-${c[1] ? 'ok' : 'seuil'}"><td>${formaterDateMesure(c[0])}</td><td>${c[1] ? 'conforme' : 'non conforme'}</td></tr>`).join('');
  const reste = conclusions.length - MAX_LIGNES;
  return `
    <details class="mesures-parametre">
      <summary><span class="mesures-pastille mesures-pastille-${nonConformes ? 'seuil' : 'ok'}"></span>
        <span class="mesures-nom">Bactériologie</span>
        <span class="mesures-resume">${conclusions.length} prélèvement${conclusions.length > 1 ? 's' : ''} · dernier : ${conclusions[0][1] ? 'conforme' : 'non conforme'} le ${formaterDateMesure(conclusions[0][0])}${nonConformes ? ` · <strong>${nonConformes} non conforme${nonConformes > 1 ? 's' : ''}</strong>` : ''}</span>
      </summary>
      <p class="mesures-seuils">Conclusion officielle de chaque prélèvement.</p>
      <table class="mesures-table"><thead><tr><th>Date</th><th>Conclusion</th></tr></thead><tbody>${lignes}</tbody></table>
      ${reste > 0 ? `<p class="mesures-seuils">${reste} prélèvements plus anciens non affichés.</p>` : ''}
    </details>`;
}

export function mesuresHtml(detail) {
  const blocs = [bacteriologieHtml(detail.bacteriologie), ...(detail.parametres || []).map(parametreHtml)].join('');
  if (!blocs) return '<p class="panel-indispo">Aucune mesure sur les 24 derniers mois.</p>';
  return `<p class="mesures-seuils">Mesures du contrôle sanitaire sur ce réseau, de la plus récente à la plus ancienne. « Non détecté » : sous la limite de quantification du laboratoire. Touchez un paramètre pour voir ses mesures.</p>${blocs}`;
}
