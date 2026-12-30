// The places one can point at on the map, for the abbey today and for the rebuilt one: where each stands along the
// abbey's own axes (u to the east, v to the north, in metres), from the laser's floor plan, and where one arrives.
// on: boxes [west, south, east, north, bottom, top] or towers [middle u, middle v, radius, bottom, top]; a box without
// a top lies flat on the ground. Without a view of its own, a place opens where the tour begins it.
// view: [u, v, z, bearing, tilt], bearing in degrees from the east, anticlockwise.
// link: its name in the address, where its id would not be enough.
import mapProjection from './minimap.json';

const WEST_TOWER = [-31.4, -16.5, 4.7];
const tower = (...round) => ({ round });
const both = [
  { id: 'abords', on: [[-24, -30, 8, -17, -1.8]] },
  { id: 'cote_est', on: [[28.5, -6, 36, 30, -1]], view: [34, 6, 1, 110, 8] },
  { id: 'salle_capitulaire', on: [[11.5, 4, 25, 14.9, -1, 5]] },
  { id: 'passage_champs', on: [[11.9, 0.6, 25, 4, -1, 5]] },
  { id: 'refectoire_moines', on: [[13.6, -13.8, 21, -6.4, -1, 5]] },
  { id: 'tour_defense', on: [tower(25.6, -13.3, 4, -2, 6.5)] },
  { id: 'salle_saint_benoit', on: [[3.2, -13.8, 13.6, -3.4, -1.2, 5]] },
  { id: 'tour_garde', on: [tower(...WEST_TOWER, -2.5, 1.3)] },
  { id: 'tour_abbe', on: [tower(...WEST_TOWER, 1.3, 5.4)] },
  { id: 'tour_sommet', on: [tower(...WEST_TOWER, 5.4, 9.6)] },
];
const west = [
  { id: 'entree', on: [[-21.8, -4, -15.9, 0, -1, 2.6]] },
  { id: 'galerie_ouest', on: [[-21.8, 0, -15.9, 23.3, -1, 2.6]], view: [-18.6, 2, -0.2, 90, 2] },
  { id: 'galerie_etage', on: [[-21.8, -4, -15.9, 23.3, 2.6, 6]] },
];
const today = [
  ...both,
  ...west,
  { id: 'cloitre', on: [[-15.4, -3.4, 11.2, 29.2, -0.7]] },
  { id: 'mur_ouest', on: [[-29, -4, -22.6, 21, -1.2]], view: [-33, 22, 0.3, -65, 8] },
  { id: 'nef', on: [[-22, 31.4, 12.8, 40.6, 0]] },
  { id: 'croisee', on: [[13.2, 31.4, 20.4, 40.6, 0]] },
  { id: 'abside', on: [[20.4, 31.4, 31, 40, 0]] },
  { id: 'transept_nord', on: [[20.4, 40, 28, 47.5, -0.5, 10.5]] },
  { id: 'absidioles_sud', on: [[20.4, 20.8, 28, 31.4, -0.5, 10.5]] },
  { id: 'grand_refectoire', on: [[-11.4, -13.6, 3.2, -4, -0.9]] },
  { id: 'boutique', on: [[-21.5, -14.8, -11.4, -4, -1, 5]] },
  { id: 'ancienne_cuisine', on: [[-27, -14, -21.8, -4.6, -1.2]], view: [-28.5, -8, 0.1, 20, 10] },
];
// Rebuilt, every room has its own place, upstairs and in the towers too: where to see it from, and its name where it is not today's.
const THEN = {
  salle_capitulaire: { on: [[11.5, 4, 25, 14.9, -2, 2.6]], view: [13.4, 9.2, -0.3, 0, 3] },
  passage_champs: { on: [[11.9, 0.6, 25, 4, -2, 2.6]], view: [13.5, 2.3, -0.3, 0, 2] },
  refectoire_moines: { title: 'La salle de jour des moines', link: 'salle-de-jour', on: [[13.4, -13.6, 25, -2.5, -2, 2.6]], view: [22.5, -3.6, -0.5, 215, 2] },
  tour_defense: { on: [tower(25.6, -13.3, 4, -2, 12)], view: [24.6, -12.6, -0.5, 315, 0] },
  salle_saint_benoit: { title: 'La salle commune et sa cheminée', on: [[4.4, -13.8, 13.4, -3.4, -2, 2.6]], view: [6, -11.6, -0.5, 48, -1] },
  tour_garde: { on: [tower(...WEST_TOWER, -2.8, 1.2)], view: [-31.4, -15, -1, 262, -6] },
  tour_abbe: { title: 'Le cabinet de l’abbé, dans sa tour', on: [tower(...WEST_TOWER, 1.2, 5.3)], view: [-30, -14.8, 2.87, 235, -6] },
  tour_sommet: { on: [tower(...WEST_TOWER, 5.3, 13)], view: [-32.5, -18.2, 7.02, 55, 0] },
  galerie_ouest: { on: [[-21.8, 0, -15.9, 29.4, -2, 1.3]] },
  galerie_etage: { on: [[-21.8, -4, -15.9, 29.4, 1.3, 6]], view: [-18.5, 24, 2.98, -88, 0] },
};
const rebuilt = [
  ...[...both, ...west].map((place) => ({ ...place, ...THEN[place.id] })),
  { id: 'salle_capitulaire', title: 'La sacristie', link: 'sacristie', on: [[12.4, 14.9, 25, 20.4, -2, 2.6]], view: [13.6, 17.3, -0.3, 8, 3] },
  { id: 'salle_capitulaire', title: 'Le dortoir des moines', link: 'dortoir', on: [[12.8, -13.6, 25, 20.4, 2.6, 10]], view: [18.2, 18, 4.35, -90, 1] },
  { id: 'salle_saint_benoit', title: 'La bibliothèque', link: 'bibliotheque', on: [[4.4, -13.8, 12.8, -3.4, 2.6, 9]], view: [6, -5.2, 4.35, -50, 0] },
  { id: 'cloitre', title: 'Le jardin du cloître', link: 'jardin', on: [[-11.4, 0.6, 7.6, 25.2, -0.7]], view: [-1.5, 3.5, 0.2, 70, 6] },
  { id: 'cloitre', title: 'La galerie sud', link: 'galerie-sud', on: [[-15.9, -3.9, 11.6, 0.6, -1, 3.6]], view: [9, -1.7, 0.1, 180, 2] },
  { id: 'cloitre', title: 'La galerie est', link: 'galerie-est', on: [[7.6, 0.6, 11.6, 25.2, -1, 3.6]], view: [9.7, 21, 0, 270, 2] },
  { id: 'cloitre', title: 'La galerie nord', link: 'galerie-nord', on: [[-16.6, 25.2, 11.6, 29.4, -1, 3.6]], view: [-18.6, 27.4, -0.1, 0, 2] },
  { id: 'nef', title: 'La nef de l’église', on: [[-23.5, 29.6, 12.8, 41.8, 0, 15]], view: [-20, 35.6, 1.4, 0, 8] },
  { id: 'croisee', on: [[12.8, 29.6, 21, 41.8, 0, 13]], view: [9, 35.6, 1.5, 0, 14] },
  { id: 'croisee', title: 'La chambre des cloches, en haut du clocher', link: 'clocher', on: [[12.6, 31.2, 21.2, 40.2, 13, 24]], view: [14, 32.75, 22.6, 229, -20] },
  { id: 'abside', title: 'Le chœur de l’église', on: [[21, 31, 32, 40.6, 0, 13]], view: [18.5, 35.6, 1.5, 0, 10] },
  { id: 'transept_nord', on: [[12.8, 41.8, 28, 50, 0, 13]], view: [17, 41, 1.6, 90, 14] },
  { id: 'absidioles_sud', title: 'Le transept sud', on: [[12.8, 20.6, 28, 29.6, 0, 13]], view: [16.8, 30.6, 1.6, 270, 14] },
  { id: 'grand_refectoire', on: [[-21.6, -15, 3.2, -4, -1, 8]], view: [-13.5, -7.2, 0.2, -12, 6] },
  { id: 'mur_ouest', title: 'L’aile ouest, vue du dehors', link: 'aile-ouest', on: [[-37, -8, -30.6, 29.2, -2]], view: [-44, 0, 0.6, 38, 8] },
  { id: 'mur_ouest', title: 'Le cellier', link: 'cellier', on: [[-30.6, 8.8, -22, 29.2, -2.4, 1.6]], view: [-24, 26.8, -0.4, 250, -2] },
  { id: 'mur_ouest', title: 'L’hôtellerie', link: 'hotellerie', on: [[-30.6, -0.4, -22, 8.8, -2.4, 1.6]], view: [-28.6, 0.9, -0.3, 45, -2] },
  { id: 'mur_ouest', title: 'L’entrée de l’abbaye', link: 'entree-abbaye', on: [[-30.6, -5, -21.8, -0.4, -2.4, 1.6]], view: [-29.4, -2.9, -0.58, 0, 2] },
  { id: 'mur_ouest', title: 'La cuisine de l’abbé', link: 'cuisine', on: [[-30.6, -13.8, -21.8, -5, -2.4, 1.6]], view: [-22.6, -6.6, -0.7, 218, -3] },
  { id: 'mur_ouest', title: 'La chambre de l’abbé', link: 'chambre-abbe', on: [[-30.6, -13.8, -21.8, -5.4, 1.6, 7.5]], view: [-24, -12, 3.4, 110, 0] },
  { id: 'mur_ouest', title: 'La grande salle de l’abbé', link: 'grande-salle', on: [[-30.6, -5.4, -21.8, 8.7, 1.6, 7.5]], view: [-25.4, 7.5, 3.4, -90, 3] },
  { id: 'mur_ouest', title: 'La chambre des hôtes', link: 'chambre-hotes', on: [[-30.6, 8.7, -21.8, 17, 1.6, 7.5]], view: [-25.4, 10, 3.4, 90, 0] },
  { id: 'mur_ouest', title: 'Le grenier', link: 'grenier', on: [[-30.6, 17, -21.8, 29.2, 1.6, 7.5]], view: [-25.4, 27.5, 3.4, -90, 2] },
];
// The Projet 2030: only what it adds. id: the place of today it stands on.
const project = [
  { id: 'abords', title: 'L’entrée, à l’ouest', link: 'entree', on: [[-41, -5, -21.7, 0, -2.6, 2]], view: [-38.5, -2.45, -0.2, 0, 2] },
  { id: 'grand_refectoire', title: 'Le réfectoire : l’accueil et la boutique', link: 'accueil', on: [[-11.6, -13.6, 3.4, -4.1, -2.4, 0.95]], view: [1, -9.6, -0.5, 172, -2] },
  { id: 'grand_refectoire', title: 'Le réfectoire : la salle de l’étage', link: 'etage', on: [[-11.6, -13.6, 3.4, -4.1, 0.95, 6.5]], view: [1.2, -5.4, 2.6, 205, 2] },
  { id: 'cloitre', title: 'La galerie sud', link: 'galerie-sud', on: [[-15.8, -4, 11.8, 0.4, -2.4, 2]], view: [9, -1.9, -0.4, 180, 0] },
  { id: 'cloitre', title: 'La galerie est', link: 'galerie-est', on: [[7, 0.4, 11.8, 24, -2.4, 2]], view: [9.4, 1.5, -0.4, 91, 0] },
  { id: 'cloitre', title: 'La galerie nord', link: 'galerie-nord', on: [[-14.4, 24, 11.8, 29.3, -2, 2.6]], view: [8, 26.6, 0.6, 180, 0] },
  { id: 'cloitre', title: 'Le jardin du cloître', link: 'jardin', on: [[-14.4, 0.4, 7, 24, -1.8]], view: [-9.5, 4, -0.2, 52, 5] },
  { id: 'nef', title: 'La nef', link: 'nef', on: [[-23.2, 31, 13, 41.4, -0.6, 7.5]], view: [-21, 35.5, 1.35, 0, 4] },
  { id: 'nef', title: 'La façade de la nef', link: 'parvis', on: [[-34, 30, -23.4, 43, -1.4]], view: [-39, 44, 0.8, -28, 7] },
  { id: 'croisee', title: 'Les ruines du chœur', link: 'choeur', on: [[13, 31.4, 32, 40.4, -0.5]], view: [27, 34.2, 1.3, 174, 6] },
];
export const MAP_PLACES = { today, rebuilt, projet: project };
export const linkOf = ({ id, link }) => link ?? id;

const { axis, left, high, scale, pad } = mapProjection;
export const mapTurn = axis;
const [cos, sin] = [Math.cos(axis), Math.sin(axis)];
export const fromAxes = (u, v) => [u * cos - v * sin, u * sin + v * cos];

// The place of an abbey one stands in, if any. One stands above a place that lies on the ground.
const HEADROOM = 4;
export function placeAt(places, { x, y, z }) {
  const [u, v] = [x * cos + y * sin, -x * sin + y * cos];
  return places.find(({ on }) => on.some((shape) => {
    if (shape.round) return Math.hypot(u - shape.round[0], v - shape.round[1]) < shape.round[2] && z > shape.round[3] && z < shape.round[4];
    const [low, south, east, north, bottom, top = bottom + HEADROOM] = shape;
    return u > low && u < east && v > south && v < north && z > bottom && z < top;
  })) ?? null;
}

export const placeIn = (state, eye) => placeAt(MAP_PLACES[state], eye);

// Seen from the south-west, along the axes of the buildings.
const spot = (u, v, z) => [((u - v) * Math.cos(Math.PI / 6) - left) * scale + pad, (-(u + v) / 2 - z - high) * scale + pad];
export const onMap = (x, y, z) => spot(x * cos + y * sin, -x * sin + y * cos, z);

// What the eye sees of a block: the outline of all its corners.
function outline(points) {
  const sorted = [...points].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const half = (list) => {
    const kept = [];
    for (const [x, y] of list) {
      while (kept.length > 1) {
        const [[ax, ay], [bx, by]] = kept.slice(-2);
        if ((bx - ax) * (y - ay) - (by - ay) * (x - ax) > 0) break;
        kept.pop();
      }
      kept.push([x, y]);
    }
    return kept.slice(0, -1);
  };
  return [...half(sorted), ...half(sorted.reverse())];
}

function footprint(shape) {
  if (shape.round) {
    const [u, v, radius, bottom, top] = shape.round;
    const round = Array.from({ length: 24 }, (_, k) => [u + radius * Math.cos((k * Math.PI) / 12), v + radius * Math.sin((k * Math.PI) / 12)]);
    return { ground: round, bottom, top, near: u + v - radius };
  }
  const [low, south, east, north, bottom, top = bottom] = shape;
  return { ground: [[low, south], [east, south], [east, north], [low, north]], bottom, top, near: low + south, flat: top === bottom };
}

// The drawing of each place and the point where its name goes, the farthest first: the nearest then hide the others.
export function drawPlaces(places) {
  return places.map((place) => {
    const blocks = place.on.map(footprint);
    const outlines = blocks.map(({ ground, bottom, top }) => outline(ground.flatMap(([u, v]) => [spot(u, v, bottom), spot(u, v, top)])));
    const all = outlines.flat();
    return {
      place,
      path: outlines.map((points) => `M${points.map((point) => point.map((n) => n.toFixed(1)).join(',')).join('L')}Z`).join(''),
      middle: (Math.min(...all.map(([x]) => x)) + Math.max(...all.map(([x]) => x))) / 2,
      top: Math.min(...all.map(([, y]) => y)),
      order: [blocks[0].flat ? 1e3 : 0, blocks[0].near, -blocks[0].bottom],
    };
  }).sort((a, b) => b.order[0] - a.order[0] || b.order[1] - a.order[1] || b.order[2] - a.order[2]);
}
