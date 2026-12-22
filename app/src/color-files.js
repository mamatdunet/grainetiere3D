// The files of the model in colour, and the places of the tour it covers: enough for the page to offer it, without
// loading anything of it before the visitor asks (see color.js).
export const FILES = import.meta.glob('./color/*.{json,bin}', { eager: true, query: '?url', import: 'default' });
// Without its three files, the site offers the points only.
export const colorAvailable = ['scene.json', 'scene.bin', 'ground.bin'].every((name) => FILES[`./color/${name}`]);
// Elsewhere, in the closed rooms, it is dark and full of holes: the points show them better.
export const COLOR_PLACES = new Set([
  'abords', 'entree', 'cloitre', 'galerie_ouest', 'mur_ouest', 'nef', 'croisee', 'abside', 'transept_nord',
  'absidioles_sud', 'cote_est', 'retour_cloitre', 'grand_refectoire', 'galerie_etage', 'ancienne_cuisine',
]);
