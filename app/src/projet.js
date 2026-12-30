// The Projet 2030: today's abbey, with what its architects propose to add to it. Drawn after the sketches of ARCHI TRAV (François
// Jeanneau, with 6.K Architecture, July 2021) and the programme of 2025: three galleries of the cloister, the refectory, the nave, and in a
// second version the transept and the choir too (see pipeline/projet). Volumes and materials are theirs; the furniture, the stair and the
// lamps are supposed. It is added to the coloured scene of today, in the same coordinates.
import * as THREE from 'three';
import { MeshoptDecoder } from 'meshoptimizer/decoder';
import { CHURCH_VERTEX, PROJECT_DEPTH, PROJECT_FRAGMENT, PROJECT_GLASS } from './color-shaders.js';
import { FILES } from './color-files.js';
import { sendVertices, unpackIndex, unpackVertices } from './gpu.js';

const VERTEX_BYTES = 16;
const SHADE_BYTES = 4;
const ABBEY_TURN = -0.3316;
// Which pieces stand in each version.
const VERSIONS = { projet: ['base', 'front'], projet2: ['base', 'choir'] };
export const isProject = (standing) => standing in VERSIONS;
// Along the abbey's axes: from, to. The first that holds the eye tells how wide it opens (expo in projet.json).
const ROOMS = [
  ['up', [-12, -13.5, 0.95], [3.6, -4.2, 6.5]],
  ['ground', [-12, -13.6, -3], [3.6, -4.3, 0.95]],
  ['nave', [-23.2, 31, -1], [13, 41.2, 7.5]],
  ['gallery', [7.6, -3.9, -3], [12, 29.3, 2.6]],
  ['gallery', [-15.8, -4.2, -3], [7.6, 0.1, 2.6]],
  ['gallery', [-14.4, 24.2, -3], [12, 29.3, 2.6]],
  ['gallery', [-21.6, -4.2, -3], [-15.8, 0.1, 1]],
];
const CHOIR = [['choir', [13, 20.8, -1], [21, 49.6, 11]], ['choir', [21, 30.5, -1], [34, 40.7, 11]]];

export class Project {
  static async load(settings) {
    const answers = await Promise.all(['projet.json', 'projet.bin'].map((name) => fetch(FILES[`./color/${name}`])));
    const bad = answers.find(({ ok }) => !ok);
    if (bad) throw new Error(`projet : ${bad.status}`);
    const [plan, buffer] = await Promise.all([answers[0].json(), answers[1].arrayBuffer(), MeshoptDecoder.ready]);
    return new Project(settings, plan, new Uint8Array(buffer));
  }

  constructor({ renderer, material, box }, plan, data) {
    const [vertexBytes, indexBytes] = plan.t;
    this.parts = plan.parts;
    this.expo = plan.expo;
    const attribute = sendVertices(renderer, unpackVertices(plan.v, VERTEX_BYTES, data.subarray(0, vertexBytes)), VERTEX_BYTES);
    const index = unpackIndex(renderer, plan.i, plan.v, data.subarray(vertexBytes, vertexBytes + indexBytes));
    const own = { ...box, cloche: { value: 0 } };
    const [solid, glass, depth] = [
      material(CHURCH_VERTEX, PROJECT_FRAGMENT, own),
      material(CHURCH_VERTEX, PROJECT_GLASS, own, {}, { transparent: true, depthWrite: false }),
      material(CHURCH_VERTEX, PROJECT_DEPTH, own),
    ];
    const made = (paint) => {
      const geometry = new THREE.BufferGeometry();
      geometry.setAttribute('pos', attribute('u16', 3, 0, true));
      geometry.setAttribute('nor', attribute('i8', 3, 6, true));
      geometry.setAttribute('mat', attribute('u8', 1, 9, false));
      geometry.setAttribute('amb', attribute('u16', 3, 5, true));
      geometry.setIndex(index);
      const mesh = new THREE.Mesh(geometry, [paint]);
      mesh.frustumCulled = false;
      return mesh;
    };
    // The panes come last in each piece; they let the sun through.
    this.solid = [made(solid), made(depth)];
    this.panes = made(glass);
    this.drawn = new THREE.Group().add(this.solid[0], this.panes);
    this.caster = this.solid[1];

    const { size: [width, height, depthOf] } = plan.shade;
    const each = width * height * depthOf;
    const shades = unpackVertices((2 * each) / SHADE_BYTES, SHADE_BYTES, data.subarray(vertexBytes + indexBytes));
    this.shades = [0, 1].map((k) => {
      const texture = new THREE.Data3DTexture(shades.slice(k * each, (k + 1) * each), width, height, depthOf);
      texture.format = THREE.RedFormat;
      texture.minFilter = texture.magFilter = THREE.LinearFilter;
      texture.unpackAlignment = 1;
      texture.needsUpdate = true;
      return texture;
    });
  }

  // Shows one version. Returns its number for the shaders, below 0 since today's abbey stays, and the light left to it.
  choose(version) {
    this.version = version;
    for (const mesh of [...this.solid, this.panes]) mesh.geometry.clearGroups();
    for (const name of VERSIONS[version]) {
      const [from, count, opaque] = this.parts[name];
      for (const { geometry } of this.solid) geometry.addGroup(from, opaque, 0);
      if (count > opaque) this.panes.geometry.addGroup(from + opaque, count - opaque, 0);
    }
    const second = version === 'projet2';
    return { restit: second ? -2 : -1, shade: this.shades[Number(second)] };
  }

  exposureAt({ x, y, z }) {
    const at = [x * Math.cos(ABBEY_TURN) + y * Math.sin(ABBEY_TURN), y * Math.cos(ABBEY_TURN) - x * Math.sin(ABBEY_TURN), z];
    const room = [...(this.version === 'projet2' ? CHOIR : []), ...ROOMS].find(([, low, high]) => at.every((value, k) => value > low[k] && value < high[k]));
    return room ? this.expo[room[0]] : null;
  }
}
