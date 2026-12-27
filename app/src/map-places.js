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
  { id: 'sacristie', on: [[11.5, 14.9, 25, 20.6, -1, 5]] },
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
// Some places are only there in the laser's points: the rebuilt map leads to them too, in the abbey of today.
const POINTS_ONLY = new Set(['sacristie', 'refectoire_moines', 'tour_defense']);
// Rebuilt, some places are higher, or longer.
const TALLER = {
  sacristie: [[11.5, 14.9, 25, 20.6, -1, 8]],
  salle_capitulaire: [[11.5, 4, 25, 14.9, -1, 8]],
  passage_champs: [[11.9, 0.6, 25, 4, -1, 8]],
  refectoire_moines: [[13.6, -13.8, 21, -6.4, -1, 8]],
  tour_defense: [tower(25.6, -13.3, 4, -2, 10)],
  tour_sommet: [tower(...WEST_TOWER, 5.4, 13)],
  salle_saint_benoit: [[3.2, -13.8, 13.1, -3.4, -1.2, 8]],
  galerie_ouest: [[-21.8, 0, -15.9, 29.4, -1, 2.6]],
  galerie_etage: [[-21.8, -4, -15.9, 29.4, 2.6, 6]],
};
// And two rooms are not as today's: seen from another spot, one under a name of its own (pipeline/walls/rooms_then.py).
const THEN = {
  salle_capitulaire: { view: [13.4, 9.2, -0.3, 0, 3] },
  salle_saint_benoit: { title: 'La salle commune et sa cheminée', view: [6, -11.6, -0.5, 48, -1] },
};
const rebuilt = [
  ...both.map((place) => (POINTS_ONLY.has(place.id) ? { ...place, asToday: true } : place)).map((place) => (TALLER[place.id] ? { ...place, on: TALLER[place.id] } : place)).map((place) => ({ ...place, ...THEN[place.id] })),
  ...west.map((place) => (TALLER[place.id] ? { ...place, on: TALLER[place.id] } : place)),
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
  { id: 'mur_ouest', title: 'Le cellier', link: 'cellier', on: [[-30.6, 8.8, -22, 29.2, -2, 7.5]], view: [-24, 26.8, -0.3, 250, -2] },
  { id: 'mur_ouest', title: 'L’hôtellerie', link: 'hotellerie', on: [[-30.6, -0.4, -22, 8.8, -2, 7.5]], view: [-28.6, 0.9, -0.3, 45, -2] },
  { id: 'mur_ouest', title: 'L’entrée de l’abbaye', link: 'entree-abbaye', on: [[-30.6, -5, -21.8, -0.4, -2, 7.5]], view: [-29.4, -2.9, -0.5, 0, 2] },
  { id: 'mur_ouest', title: 'L’ancienne cuisine', link: 'cuisine', on: [[-30.6, -13, -21.8, -5, -2, 7.5]], view: [-22.6, -6.6, -0.6, 218, -3] },
];
export const MAP_PLACES = { today, rebuilt };
export const linkOf = ({ id, link }) => link ?? id;

const { axis, left, high, scale, pad } = mapProjection;
export const mapTurn = axis;
const [cos, sin] = [Math.cos(axis), Math.sin(axis)];
export const fromAxes = (u, v) => [u * cos - v * sin, u * sin + v * cos];

// The place of the rebuilt abbey one stands in, if any. One stands above a place that lies on the ground.
const HEADROOM = 4;
export function rebuiltAt({ x, y, z }) {
  const [u, v] = [x * cos + y * sin, -x * sin + y * cos];
  return rebuilt.find(({ on, asToday }) => !asToday && on.some((shape) => {
    if (shape.round) return Math.hypot(u - shape.round[0], v - shape.round[1]) < shape.round[2] && z > shape.round[3] && z < shape.round[4];
    const [low, south, east, north, bottom, top = bottom + HEADROOM] = shape;
    return u > low && u < east && v > south && v < north && z > bottom && z < top;
  })) ?? null;
}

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
