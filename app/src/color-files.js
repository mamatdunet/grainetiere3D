// The files of the model in colour, and the places of the tour it covers: enough for the page to offer it, without
// loading anything of it before the visitor asks (see color.js).
export const FILES = import.meta.glob('./color/*.{json,bin,jpg,webp}', { eager: true, query: '?url', import: 'default' });
// Without its three files, the site offers the points only.
export const colorAvailable = ['scene.json', 'scene.bin', 'ground.bin'].every((name) => FILES[`./color/${name}`]);
export const COLOR_PLACES = new Set([
  'abords', 'entree', 'cloitre', 'galerie_ouest', 'mur_ouest', 'nef', 'croisee', 'abside', 'transept_nord',
  'absidioles_sud', 'cote_est', 'retour_cloitre', 'grand_refectoire', 'galerie_etage', 'ancienne_cuisine',
]);
// The closed rooms have models of their own, dressed with photographs or with their tints: the file of each, by its place.
// In the others, there is nothing but the dark inside of the walls: the points show them better.
export const COLOR_ROOMS = {
  boutique: 'boutique', salle_saint_benoit: 'saint-benoit', salle_capitulaire: 'salle-capitulaire', refectoire_moines: 'refectoire-moines',
  passage_champs: 'passage', tour_garde: 'tour-0', tour_abbe: 'tour-1', tour_sommet: 'tour-2',
};
