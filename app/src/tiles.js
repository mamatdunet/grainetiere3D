// The tiles of the rebuilt abbey, one by one: hollow ones, each cover with the channel beside it, those of the ridges, and the flat ones
// of the pointed roofs. Where each lies comes from pipeline/whole/roofs.py. They are drawn by blocks: with their thickness close to the eye,
// simpler further off, and beyond `reach` the slope they lie on is painted as they are.
import * as THREE from 'three';
import { TILE_FRAGMENT, TILE_VERTEX } from './color-shaders.js';
import { sendVertices } from './gpu.js';

const TILE_BYTES = 12;
// In metres, as laid in roofs.py: how far apart, and how much of each shows.
const HOLLOW = { wide: 0.215, shows: 0.36 };
const FLAT = { wide: 0.19, shows: 0.13 };
const RIDGE = { shows: 0.38 };
const CLOSE = 13;

class Shape {
  constructor() {
    this.position = [];
    this.normal = [];
    this.index = [];
  }

  // x: down the slope, y: across, z: away from it.
  point(p, n) {
    this.position.push(...p);
    this.normal.push(...n);
    return this.position.length / 3 - 1;
  }

  quad(a, b, c, d) { this.index.push(a, b, c, a, c, d); }

  // Part of a tapering tube: [x, radius, height of its middle] at each end. hollow: seen from inside.
  gutter([xa, ra, za], [xb, rb, zb], across, reach, pieces, hollow = false) {
    const way = hollow ? -1 : 1;
    let before = null;
    for (let k = 0; k <= pieces; k++) {
      const angle = -reach + (2 * reach * k) / pieces;
      const [s, c] = [Math.sin(angle), Math.cos(angle)];
      const now = [[xa, ra, za], [xb, rb, zb]].map(([x, r, z]) => this.point([x, across + r * s, z + way * r * c], [0, way * s, c]));
      if (before) this.quad(before[0], before[1], now[1], now[0]);
      before = now;
    }
  }

  // The thickness of a tube at its lower end.
  rim(x, radius, thick, z, across, reach, pieces) {
    let before = null;
    for (let k = 0; k <= pieces; k++) {
      const angle = -reach + (2 * reach * k) / pieces;
      const [s, c] = [Math.sin(angle), Math.cos(angle)];
      const now = [radius, radius - thick].map((r) => this.point([x, across + r * s, z + r * c], [1, 0, 0]));
      if (before) this.quad(before[0], before[1], now[1], now[0]);
      before = now;
    }
  }

  flat({ wide, shows }, thick) {
    const [y, a, b] = [wide / 2 - 0.003, -shows * 0.5 - 0.03, shows * 0.5 + 0.03];
    const top = [[a, -y, 0.004], [b, -y, 0.034], [b, y, 0.034], [a, y, 0.004]].map((p) => this.point(p, [-0.1, 0, 1]));
    this.quad(...top);
    if (!thick) return;
    const edge = (p, q, n) => {
      const [i, j, k, l] = [p, q, [q[0], q[1], q[2] - 0.022], [p[0], p[1], p[2] - 0.022]].map((r) => this.point(r, n));
      this.quad(i, j, k, l);
    };
    edge([b, -y, 0.034], [b, y, 0.034], [1, 0, 0]);
    edge([a, -y, 0.004], [b, -y, 0.034], [0, -1, 0]);
    edge([b, y, 0.034], [a, y, 0.004], [0, 1, 0]);
  }
}

function shapeOf(kind, close) {
  const shape = new Shape();
  if (kind === 1) {
    shape.flat(FLAT, close);
    return shape;
  }
  const { shows, wide } = kind === 2 ? { ...RIDGE, wide: 0 } : HOLLOW;
  const [a, b] = [-shows / 2 - 0.05, shows / 2 + 0.03];
  const pieces = close ? 8 : 3;
  if (kind === 2) {
    shape.gutter([a, 0.115, -0.02], [b, 0.135, 0], 0, 1.45, pieces);
    if (close) shape.rim(b, 0.135, 0.018, 0, 0, 1.45, pieces);
    return shape;
  }
  shape.gutter([a, 0.068, 0.012], [b, 0.083, 0.032], 0, 1.4, pieces);
  if (close) shape.rim(b, 0.083, 0.015, 0.032, 0, 1.4, pieces);
  shape.gutter([a, 0.083, 0.09], [b, 0.072, 0.095], wide / 2, 1.1, close ? 5 : 2, true);
  return shape;
}

export class Tiles {
  constructor(renderer, plan, bytes, material, box) {
    this.group = new THREE.Group();
    this.reach = { value: 60 };
    this.close = CLOSE;
    const sent = sendVertices(renderer, bytes, TILE_BYTES, { instanced: true });
    const drawn = material(TILE_VERTEX, TILE_FRAGMENT, box);
    const shapes = [0, 1, 2].map((kind) => [true, false].map((close) => {
      const { position, normal, index } = shapeOf(kind, close);
      return { position: new THREE.Float32BufferAttribute(position, 3), normal: new THREE.Float32BufferAttribute(normal, 3), index: new THREE.Uint16BufferAttribute(index, 1) };
    }));
    this.blocks = plan.blocks.map(([first, count, kind, x, y, z, radius]) => {
      const sphere = new THREE.Sphere(new THREE.Vector3(x, y, z), radius);
      const [close, far] = shapes[kind].map(({ position, normal, index }) => {
        const geometry = new THREE.InstancedBufferGeometry();
        geometry.setAttribute('position', position);
        geometry.setAttribute('normal', normal);
        geometry.setAttribute('lieu', sent('u16', 3, (first * TILE_BYTES) / 2, true));
        geometry.setAttribute('sens', sent('u8', 2, first * TILE_BYTES + 6, false));
        geometry.setAttribute('amb', sent('u8', 3, first * TILE_BYTES + 8, true));
        geometry.setIndex(index);
        geometry.instanceCount = count;
        geometry.boundingSphere = sphere;
        return geometry;
      });
      const mesh = new THREE.Mesh(far, drawn);
      this.group.add(mesh);
      return { mesh, close, far, sphere };
    });
  }

  // Before each picture: which blocks, and how fine.
  follow(eye) {
    for (const { mesh, close, far, sphere } of this.blocks) {
      const away = eye.distanceTo(sphere.center) - sphere.radius;
      mesh.visible = away < this.reach.value;
      mesh.geometry = away < this.close ? close : far;
    }
  }
}
