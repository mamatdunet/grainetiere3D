import { MeshoptDecoder } from 'meshoptimizer/decoder';
import { FILES } from './color-files.js';
import { mapTurn } from './map-places.js';

const [cos, sin] = [Math.cos(mapTurn), Math.sin(mapTurn)];
// From the survey to the abbey's own axes.
export const toAxes = (x, y) => [x * cos + y * sin, -x * sin + y * cos];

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
    const [cells, under] = plan.packed.map((length) => {
      const map = new Uint8Array(plan.wide * plan.deep);
      MeshoptDecoder.decodeVertexBuffer(map, map.length / 4, 4, new Uint8Array(packed, from, length));
      from += length;
      return map;
    });
    return new Floor(plan, cells, under);
  }

  constructor(plan, cells, under) {
    Object.assign(this, plan, { cells, under });
  }

  at(u, v, map = this.cells) {
    const i = Math.floor((u - this.west) / this.step);
    const j = Math.floor((v - this.south) / this.step);
    return i < 0 || j < 0 || i >= this.wide || j >= this.deep ? 0 : map[j * this.wide + i];
  }

  // What a step falls on, and how much the place rings: the ranks of steps.js.
  underfoot(u, v) {
    const found = Math.max(this.at(u, v, this.under) - 1, 0);
    return { surface: found % 8, ring: found >> 3 };
  }

  free(u, v) {
    return this.at(u, v) > 0;
  }

  height(u, v) {
    return this.low + (this.at(u, v) - 1) * this.scale;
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
