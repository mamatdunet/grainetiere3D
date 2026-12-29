// What the abbey has lost, as it may have stood: the church, pulled down after 1806, three galleries of the cloister and
// the great refectory; and the west range with its rooms, whose inner wall alone still stands. A hypothesis, not a survey:
// the plan follows the walls measured by laser, the heights of the church come from old prints, the arcades from the west
// gallery, the west range from its torn stumps, a plan of 1978 and a print of 1843, the rest is supposed.
// The pointed roofs of the two round towers and the higher east range follow an artist's drawing of 2026. Its furniture (part `life`) and
// its people (people.js) are invented. The page says so
// whenever it is shown. It is added to the coloured scene, in the same coordinates, and a mask hides the ruins it stands on.
import * as THREE from 'three';
import { MeshoptDecoder } from 'meshoptimizer/decoder';
import { CHURCH_DEPTH, CHURCH_FRAGMENT, CHURCH_VERTEX } from './color-shaders.js';
import { FILES } from './color-files.js';
import { Tiles } from './tiles.js';
import { sendPicture, sendVertices, unpackIndex, unpackVertices } from './gpu.js';

const VERTEX_BYTES = 16;
const TILE_BYTES = 12;
// The ground the whole abbey takes, every 10 cm (emprise in color-shaders.js).
const FOOT = { west: -37, south: -21, width: 700, depth: 540, step: 0.1 };
// The mask and the heights of the floor: one value every 10 cm, along the abbey's own axes.
const GRID = { width: 630, depth: 700, step: 0.1 };
const ABBEY_TURN = -0.3316;
// West of this, in metres along the church, one is still outside the front.
const FRONT = -22.6;
// And the walls between the rooms, from south to north.
const REFECTORY_NORTH = -5.4;
const CHURCH_SOUTH = 29.45;
// Above this, in metres, one is over the roofs, or in the bell tower.
const ROOF = 9;
// Told and shown one at a time, except from the drone. The number each has in the shaders is its rank, from 1.
const PARTS = ['church', 'galleries', 'refectory', 'west'];
// The pieces of the model that stand with each: the bell and its frame, the corner of the galleries.
// All standing, the rest is a model of its own (abbaye.bin, see pipeline/whole), and the farmyard and the furniture are there too.
const WHOLE = ['church', 'belfry', 'galleries', 'refectory', 'chaire', 'life', 'farm'];
const PIECES = { church: ['church', 'belfry'], galleries: ['galleries', 'corner'], refectory: ['refectory', 'chaire'], west: ['west'] };
// The rooms of the west range, from the plan of the parts pulled down, and the corner of the galleries: from and to along the
// abbey's axes. Below their ceiling.
const CEILING = 1.4;
const WEST_ROOMS = [['store', -30.2, 9, -22.1, 28.4], ['guests', -29.6, -0.3, -21.8, 8.7], ['way', -30.3, -5.2, -21.4, -0.3], ['kitchen', -29.6, -13.8, -21.2, -5.2]];
// The bell chamber, at the top of the tower.
const BELFRY = { u: 16.8, v: 35.6, reach: 4.6, floor: 20.4, top: 25.5 };
const CORNER = ['corner', -21.5, 22.9, -15, 29.4];

async function read(name, as) {
  const response = await fetch(FILES[`./color/${name}`]);
  if (!response.ok) throw new Error(`${name} : ${response.status}`);
  return response[as]();
}

// Painted, to be read by the shaders.
function footOf(outlines) {
  const canvas = Object.assign(document.createElement('canvas'), { width: FOOT.width, height: FOOT.depth });
  const pen = canvas.getContext('2d', { willReadFrequently: true });
  pen.fillStyle = '#fff';
  for (const outline of outlines) {
    pen.beginPath();
    for (const [u, v] of outline) pen.lineTo((u - FOOT.west) / FOOT.step, (v - FOOT.south) / FOOT.step);
    pen.fill();
  }
  const { data } = pen.getImageData(0, 0, FOOT.width, FOOT.depth);
  const cells = new Uint8Array(FOOT.width * FOOT.depth).map((_, k) => data[k * 4 + 3]);
  const foot = new THREE.DataTexture(cells, FOOT.width, FOOT.depth, THREE.RedFormat, THREE.UnsignedByteType);
  foot.minFilter = foot.magFilter = THREE.LinearFilter;
  foot.unpackAlignment = 1;
  foot.needsUpdate = true;
  return foot;
}

const within = (shape, u, v) => {
  let inside = false;
  for (let i = 0, j = shape.length - 1; i < shape.length; j = i++) {
    const [[a, b], [c, d]] = [shape[i], shape[j]];
    if (b > v !== d > v && u < ((c - a) * (v - b)) / (d - b) + a) inside = !inside;
  }
  return inside;
};

export class Church {
  constructor(renderer, plan, data, [plaster, granite], material, box) {
    Object.assign(this, { renderer, material, box, tilesReach: { value: 60 } });
    const [vertexBytes, indexBytes] = plan.t;
    // How far the bell leans, set by who makes it ring (see main.js). Its shadow stays still.
    this.bell = { value: 0 };
    this.paints = [
      material(CHURCH_VERTEX, CHURCH_FRAGMENT, { ...box, cloche: this.bell, enduit: { value: plaster }, granit: { value: granite }, tuiles: this.tilesReach }),
      material(CHURCH_VERTEX, CHURCH_DEPTH, { ...box, cloche: { value: 0 } }),
    ];
    this.drawn = new THREE.Group();
    this.caster = new THREE.Group();
    this.old = this.add(renderer, plan, data);
    this.parts = plan.parts;
    this.granite = granite;

    // After two maps for walking about, that this viewer has no use for.
    const [west, south, columns, rows] = plan.g;
    const cells = GRID.width * GRID.depth;
    const grids = data.subarray(vertexBytes + indexBytes + (2 * columns * rows) / 8);
    this.corner = [west, south];
    this.floor = grids.slice(0, cells);
    this.mask = new THREE.DataTexture(grids.slice(cells, 3 * cells), GRID.width, GRID.depth, THREE.RGFormat, THREE.UnsignedByteType);
    this.mask.minFilter = this.mask.magFilter = THREE.LinearFilter;
    this.mask.needsUpdate = true;
  }

  // A model, drawn and for its shadow. u16 position ×3, s8 normal ×3, u8 material, u16 light ×3.
  add(renderer, plan, data) {
    const [vertexBytes, indexBytes] = plan.t;
    const attribute = sendVertices(renderer, unpackVertices(plan.v, VERTEX_BYTES, data.subarray(0, vertexBytes)), VERTEX_BYTES);
    const index = unpackIndex(renderer, plan.i, plan.v, data.subarray(vertexBytes, vertexBytes + indexBytes));
    return [this.drawn, this.caster].map((group, k) => {
      const geometry = new THREE.BufferGeometry();
      geometry.setAttribute('pos', attribute('u16', 3, 0, true));
      geometry.setAttribute('nor', attribute('i8', 3, 6, true));
      geometry.setAttribute('mat', attribute('u8', 1, 9, false));
      geometry.setAttribute('amb', attribute('u16', 3, 5, true));
      geometry.setIndex(index);
      // Arrays: only the pieces chosen are drawn, one after the other.
      const made = new THREE.Mesh(geometry, [this.paints[k]]);
      made.frustumCulled = false;
      group.add(made);
      return made;
    });
  }

  // What stands with everything: its walls, its rooms, its tiles, the ground it takes.
  async loadWhole(reach) {
    const [plan, buffer] = await Promise.all([read('abbaye.json', 'json'), read('abbaye.bin', 'arrayBuffer')]);
    const data = new Uint8Array(buffer);
    const { renderer } = this;
    this.whole = this.add(renderer, plan, data);
    for (const [k, mesh] of this.whole.entries()) for (const [from, count, opaque] of Object.values(plan.parts)) mesh.geometry.addGroup(from, k ? opaque : count, 0);
    this.tilesReach.value = reach;
    this.tiles = new Tiles(renderer, plan, unpackVertices(plan.tiles, TILE_BYTES, data.subarray(plan.t[0] + plan.t[1])), this.material, this.box);
    this.tiles.reach = this.tilesReach;
    this.drawn.add(this.tiles.group);
    this.rooms = plan.rooms;
    this.foot = footOf(plan.foot);
  }

  static async load({ renderer, anisotropy, material, box }) {
    const texture = async (name) => {
      const made = new THREE.Texture(await createImageBitmap(await read(name, 'blob')));
      made.wrapS = made.wrapT = THREE.RepeatWrapping;
      made.flipY = false;
      made.anisotropy = anisotropy;
      sendPicture(renderer, made);
      return made;
    };
    const [plan, data, ...textures] = await Promise.all([
      read('eglise.json', 'json'), read('eglise.bin', 'arrayBuffer'), texture('eglise-enduit.jpg'), texture('eglise-granit.jpg'), MeshoptDecoder.ready]);
    return new Church(renderer, plan, new Uint8Array(data), textures.slice(0, 2), material, box);
  }

  // Shows one building alone, by its name, or 'all' of them. The windows of each come last, and cast no shadow: they let
  // the sun through. Returns its number for the shaders.
  choose(part) {
    const all = part === 'all';
    for (const [k, { geometry }] of this.old.entries()) {
      geometry.clearGroups();
      // First in each piece, the triangles that something else takes the place of when everything stands.
      for (const [from, count, opaque, gone = 0] of (all ? WHOLE : PIECES[part]).map((name) => this.parts[name])) {
        const skipped = all ? gone : 0;
        geometry.addGroup(from + skipped, (k ? opaque : count) - skipped, 0);
      }
    }
    for (const mesh of [...(this.whole ?? []), ...(this.tiles ? [this.tiles.group] : [])]) mesh.visible = all;
    this.part = part;
    return part === 'all' ? PARTS.length + 1 : PARTS.indexOf(part) + 1;
  }

  // Which room of the building shown a point is over, and how far it is from west to east, in metres; null elsewhere.
  roomAt({ x, y, z }) {
    const u = x * Math.cos(ABBEY_TURN) + y * Math.sin(ABBEY_TURN);
    const v = -x * Math.sin(ABBEY_TURN) + y * Math.cos(ABBEY_TURN);
    const all = this.part === 'all';
    if (all && this.rooms) {
      const room = this.rooms.find(({ low, high, shape }) => z > low && z < high && within(shape, u, v));
      if (room) return { name: room.name, u, expo: room.expo };
      return Math.hypot(u - BELFRY.u, v - BELFRY.v) < BELFRY.reach && z > BELFRY.floor && z < BELFRY.top ? { name: 'belfry', u } : null;
    }
    const inside = ([, west, south, east, north]) => u > west && u < east && v > south && v < north;
    if (z > BELFRY.floor && z < BELFRY.top && (all || this.part === 'church') && Math.hypot(u - BELFRY.u, v - BELFRY.v) < BELFRY.reach) return { name: 'belfry', u };
    if (z > ROOF) return null;
    const drawn = z > CEILING ? null : (all || this.part === 'west') && WEST_ROOMS.find(inside);
    if (drawn) return { name: drawn[0], u };
    if (z < CEILING && (all || this.part === 'galleries') && inside(CORNER)) return { name: CORNER[0], u };
    const i = Math.floor((u - this.corner[0]) / GRID.step);
    const j = Math.floor((v - this.corner[1]) / GRID.step);
    if (u < FRONT || i < 0 || j < 0 || i >= GRID.width || j >= GRID.depth) return null;
    if (!this.floor[j * GRID.width + i]) return null;
    const name = v < REFECTORY_NORTH ? 'refectory' : v < CHURCH_SOUTH && (u < 11.2 || v < 20) ? 'galleries' : 'church';
    return name === this.part || all ? { name, u } : null;
  }
}
