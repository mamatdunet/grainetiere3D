// The church as it may have stood, before it was pulled down after 1806. A hypothesis, not a survey: the plan follows
// the walls measured by laser and the heights come from old prints, the rest is supposed. The page says so whenever it
// is shown. It is added to the coloured scene, in the same coordinates, and a mask hides the ruins it stands on.
import * as THREE from 'three';
import { MeshoptDecoder } from 'meshoptimizer/decoder';
import { CHURCH_FRAGMENT, CHURCH_VERTEX, DEPTH_ONLY } from './color-shaders.js';
import { FILES } from './color-files.js';

const VERTEX_BYTES = 16;
// The mask and the heights of the floor: one value every 10 cm, along the abbey's own axes.
const GRID = { width: 630, depth: 350, step: 0.1 };
const ABBEY_TURN = -0.3316;
// West of this, in metres along the church, one is still outside the front.
const FRONT = -22.6;

async function read(name, as) {
  const response = await fetch(FILES[`./color/${name}`]);
  if (!response.ok) throw new Error(`${name} : ${response.status}`);
  return response[as]();
}

export class Church {
  constructor(plan, data, [plaster, granite], material, box) {
    const [vertexBytes, indexBytes] = plan.t;
    const vertices = new Uint8Array(plan.v * VERTEX_BYTES);
    const indices = new Uint8Array(plan.i * 4);
    MeshoptDecoder.decodeVertexBuffer(vertices, plan.v, VERTEX_BYTES, data.subarray(0, vertexBytes));
    MeshoptDecoder.decodeIndexBuffer(indices, plan.i, 4, data.subarray(vertexBytes, vertexBytes + indexBytes));
    // u16 position ×3, s8 normal ×3, u8 material, u16 light ×3.
    const shorts = new THREE.InterleavedBuffer(new Uint16Array(vertices.buffer), VERTEX_BYTES / 2);
    const signed = new THREE.InterleavedBuffer(new Int8Array(vertices.buffer), VERTEX_BYTES);
    const unsigned = new THREE.InterleavedBuffer(vertices, VERTEX_BYTES);
    const index = new THREE.BufferAttribute(new Uint32Array(indices.buffer), 1);
    const mesh = (chosen) => {
      const geometry = new THREE.BufferGeometry();
      geometry.setAttribute('pos', new THREE.InterleavedBufferAttribute(shorts, 3, 0, true));
      geometry.setAttribute('nor', new THREE.InterleavedBufferAttribute(signed, 3, 6, true));
      geometry.setAttribute('mat', new THREE.InterleavedBufferAttribute(unsigned, 1, 9, false));
      geometry.setAttribute('amb', new THREE.InterleavedBufferAttribute(shorts, 3, 5, true));
      geometry.setIndex(index);
      const made = new THREE.Mesh(geometry, chosen);
      made.frustumCulled = false;
      return made;
    };
    this.drawn = mesh(material(CHURCH_VERTEX, CHURCH_FRAGMENT, { ...box, enduit: { value: plaster }, granit: { value: granite } }));
    this.caster = mesh(material(CHURCH_VERTEX, DEPTH_ONLY, box));
    // The windows come last: they let the sun through.
    this.caster.geometry.setDrawRange(0, plan.n);

    // After two maps for walking about, that this viewer has no use for.
    const [west, south, columns, rows] = plan.g;
    const cells = GRID.width * GRID.depth;
    const grids = data.subarray(vertexBytes + indexBytes + (2 * columns * rows) / 8);
    this.corner = [west, south];
    this.floor = grids.slice(0, cells);
    this.mask = new THREE.DataTexture(grids.slice(cells, 2 * cells), GRID.width, GRID.depth, THREE.RedFormat, THREE.UnsignedByteType);
    this.mask.minFilter = this.mask.magFilter = THREE.LinearFilter;
    this.mask.needsUpdate = true;
  }

  static async load({ anisotropy, material, box }) {
    const texture = async (name) => {
      const made = new THREE.Texture(await createImageBitmap(await read(name, 'blob')));
      made.wrapS = made.wrapT = THREE.RepeatWrapping;
      made.flipY = false;
      made.anisotropy = anisotropy;
      made.needsUpdate = true;
      return made;
    };
    const [plan, data, ...textures] = await Promise.all([
      read('eglise.json', 'json'), read('eglise.bin', 'arrayBuffer'), texture('eglise-enduit.jpg'), texture('eglise-granit.jpg'), MeshoptDecoder.ready]);
    return new Church(plan, new Uint8Array(data), textures.slice(0, 2), material, box);
  }

  // How far along the church a point is, in metres from west to east, if it is over its floor; null elsewhere.
  along({ x, y }) {
    const u = x * Math.cos(ABBEY_TURN) + y * Math.sin(ABBEY_TURN);
    const v = -x * Math.sin(ABBEY_TURN) + y * Math.cos(ABBEY_TURN);
    const i = Math.floor((u - this.corner[0]) / GRID.step);
    const j = Math.floor((v - this.corner[1]) / GRID.step);
    if (u < FRONT || i < 0 || j < 0 || i >= GRID.width || j >= GRID.depth) return null;
    return this.floor[j * GRID.width + i] ? u : null;
  }
}
