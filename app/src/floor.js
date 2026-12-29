import { MeshoptDecoder } from 'meshoptimizer/decoder';
import { FILES } from './color-files.js';
import { mapTurn } from './map-places.js';

const [cos, sin] = [Math.cos(mapTurn), Math.sin(mapTurn)];
// From the survey to the abbey's own axes.
export const toAxes = (x, y) => [x * cos + y * sin, -x * sin + y * cos];

// In metres, the most between the feet and the floor they come to.
const STEP = 0.75;

// Where one can walk, and how high the floor is there.
export class Floor {
  static async load() {
    const read = async (name, as) => {
      const response = await fetch(FILES[`./color/${name}`]);
      if (!response.ok) throw new Error(`${name} : ${response.status}`);
      return response[as]();
    };
    const [plan, packed] = await Promise.all([read('marche.json', 'json'), read('marche.bin', 'arrayBuffer'), MeshoptDecoder.ready]);
    let from = 0;
    const maps = plan.packed.map((length) => {
      const map = new Uint8Array(plan.wide * plan.deep);
      MeshoptDecoder.decodeVertexBuffer(map, map.length / 4, 4, new Uint8Array(packed, from, length));
      from += length;
      return map;
    });
    return new Floor(plan, maps.slice(0, maps.length / 2), maps.slice(maps.length / 2));
  }

  // cells: the heights of each floor, one above the other, from the lowest up; under: what they are made of.
  constructor(plan, cells, under) {
    Object.assign(this, plan, { cells, under });
  }

  at(u, v, map = this.cells[0]) {
    const i = Math.floor((u - this.west) / this.step);
    const j = Math.floor((v - this.south) / this.step);
    return i < 0 || j < 0 || i >= this.wide || j >= this.deep ? 0 : map[j * this.wide + i];
  }

  // Which of the floors there is within a step of the height z, if any; the lowest without z.
  level(u, v, z) {
    let best = -1;
    let away = z === undefined ? Infinity : STEP;
    for (const [k, map] of this.cells.entries()) {
      const found = this.at(u, v, map);
      if (!found) continue;
      if (z === undefined) return k;
      const gap = Math.abs(this.low + (found - 1) * this.scale - z);
      if (gap < away) [best, away] = [k, gap];
    }
    return best;
  }

  // The heights one can stand at there, from the lowest up.
  heights(u, v) {
    return this.cells.map((map) => this.at(u, v, map)).filter(Boolean).map((found) => this.low + (found - 1) * this.scale);
  }

  // What a step falls on, and how much the place rings: the ranks of steps.js.
  underfoot(u, v, z) {
    const found = Math.max(this.at(u, v, this.under[Math.max(this.level(u, v, z), 0)]) - 1, 0);
    return { surface: found % 8, ring: found >> 3 };
  }

  free(u, v, z) {
    return this.level(u, v, z) >= 0;
  }

  height(u, v, z) {
    return this.low + (this.at(u, v, this.cells[Math.max(this.level(u, v, z), 0)]) - 1) * this.scale;
  }

  // Whether no wall stands between someone who keeps still and this spot.
  seen(rank, away, angle) {
    const beams = this.sight[rank];
    if (!beams) return true;
    const turn = ((angle / (2 * Math.PI)) * beams.length + beams.length) % beams.length;
    const reach = (k) => parseInt(beams[k % beams.length], 36) / 10;
    return Math.max(reach(Math.floor(turn)), reach(Math.floor(turn) + 1)) > away - 0.15;
  }
}
