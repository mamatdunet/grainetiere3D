// The people and the animals of the rebuilt abbey: monks at the office, at table, at their desks or walking the galleries, lay
// brothers at work, travellers. All invented, as the rest of it is. See pipeline/life.
//
// Where each one is depends on the time alone: nothing is kept from one picture to the next.
import * as THREE from 'three';
import { MeshoptDecoder } from 'meshoptimizer/decoder';

import { FILES } from './color-files.js';
import { sendVertices, unpackIndex, unpackVertices } from './gpu.js';
import { PEOPLE_DEPTH, PEOPLE_FRAGMENT, PEOPLE_VERTEX, STAIN_FRAGMENT, STAIN_VERTEX } from './people-shaders.js';

const VERTEX_BYTES = 20;
const SIDES = 6;
// Metres between two places of a path.
const STEP = 0.35;
// Nearer than the first, a figure is drawn whole; farther than the second, not at all: for the finest picture, a phone, then a headset.
const REACH = { usual: [7, 70], light: [3.5, 38], sparing: [2.2, 25] };
const HEADS_NEAR = 0.6;
// Coats of hair laid one over the other: near then far, for the finest picture, a phone, then a headset.
const COATS = { usual: [16, 4], light: [9, 3], sparing: [5, 2] };
// So near the eye, a figure fades, for no one to be walked through: gone, then whole. Nearer still for one who walks among them.
const FADE = [0.45, 1.05];
const FADE_AMONG = [0.25, 0.5];
// Metres of a step, and seconds to turn round.
const STRIDE = 1.15;
const TURN = 1.6;
// Around the eye, where their shadows fall.
const SHADOW = { half: 17, size: 1536, light: 768 };
const smooth = (a, b, x) => {
  const t = THREE.MathUtils.clamp((x - a) / (b - a), 0, 1);
  return t * t * (3 - 2 * t);
};
const { sin, cos, PI } = Math;

// How each one moves: turns of the right arm, of the left arm (around x to the right, y ahead, z up), of the head
// (aside, down), and how far the back bends, from the seconds gone.
const still = [0, 0, 0];
const ACTS = {
  walk: () => ({ head: [0, 0.08] }),
  stand: (t) => ({ head: [0.35 * sin(t * 0.31) * sin(t * 0.17), 0.05 * sin(t * 0.4)], sway: 1 }),
  office: (t) => ({ head: [0.05 * sin(t * 0.4), 0.18 + 0.05 * sin(t * 0.7)], bend: 0.62 * smooth(0.55, 0.62, cycle(t, 26)) * smooth(0.94, 0.86, cycle(t, 26)), sway: 0.6 }),
  sing: (t) => ({ head: [0.12 * sin(t * 0.5), 0.12 + 0.03 * sin(t * 2.1)], right: [0.16 * sin(t * 1.5), 0, 0.2 * sin(t * 0.75)], sway: 0.7 }),
  pray: (t) => ({ head: [0, 0.38 + 0.1 * sin(t * 0.23)], bend: 0.12 + 0.05 * sin(t * 0.31) }),
  read: (t) => ({ head: [0.13 * sin(t * 0.9) * smooth(-0.6, 0.6, sin(t * 0.23)), 0.42] }),
  recite: (t) => ({ head: [0.1 * sin(t * 0.8), 0.3 + 0.16 * smooth(0.7, 0.9, sin(t * 0.6)) * -1 + 0.02 * sin(t * 6)], sway: 0.5 }),
  rest: (t) => ({ head: [0.4 * smooth(0.2, 0.9, sin(t * 0.21)) - 0.25 * smooth(0.3, 0.9, sin(t * 0.13 + 2)), 0.12 + 0.06 * sin(t * 0.3)] }),
  write: (t) => ({ head: [0.06 * sin(t * 0.5), 0.52], right: [0.012 * sin(t * 7), 0, 0.09 * sin(t * 0.55) + 0.012 * sin(t * 9)] }),
  // The spoon goes to the mouth, then back to the bowl.
  eat: (t) => {
    const up = smooth(0.18, 0.34, cycle(t, 6.5)) * smooth(0.62, 0.46, cycle(t, 6.5));
    return { head: [0.05 * sin(t * 0.4), 0.36 - 0.1 * up], right: [0.52 * up, 0, 0.1 * up], bend: 0.05 + 0.05 * up };
  },
  sweep: (t) => ({ head: [0.1 * sin(t * 1.9), 0.42], both: [0.05 * cos(t * 3.8), 0, 0.3 * sin(t * 1.9)], sway: 1.6 }),
  hoe: (t) => {
    const c = cycle(t, 2.6);
    const up = smooth(0, 0.42, c) * smooth(0.72, 0.52, c);
    return { head: [0, 0.3], both: [0.5 * up, 0, 0], bend: -0.2 * up };
  },
  stir: (t) => ({ head: [0.12 * sin(t * 0.4), 0.4], right: [0.09 * sin(t * 2.2), 0, 0.13 * cos(t * 2.2)], sway: 0.6 }),
  talk: (t) => {
    const on = smooth(-0.2, 0.4, sin(t * 0.45));
    return { head: [0.12 * sin(t * 1.1), 0.05 * sin(t * 2.3) * on], right: [(0.16 * sin(t * 2.4) + 0.1) * on, 0, 0.18 * sin(t * 1.3) * on], sway: 1 };
  },
  listen: (t) => ({ head: [0.06 * sin(t * 0.7), 0.1 + 0.12 * smooth(0.75, 0.95, sin(t * 0.8)) * sin(t * 5)], sway: 0.8 }),
  graze: (t) => ({ right: [-0.95 * smooth(-0.75, -0.35, sin(t * 0.23)) + 0.05 * sin(t * 2.6), 0, 0.14 * sin(t * 0.5)] }),
  peck: (t) => {
    const busy = smooth(-0.1, 0.2, sin(t * 0.37));
    return { bend: 0.75 * busy * smooth(0.3, 0.9, sin(t * 3.1)), aside: 0.9 * sin(Math.floor(t * 0.4) * 2.4) * smooth(0, 0.12, cycle(t, 2.5)) };
  },
};
// Who answers someone turns to them, or only the head when seated; the arms of those who hold something stay on it.
const SEATED = /^(sit_|kneeler)/;
const EMPTY_HANDS = new Set(['talker', 'walk', 'woman', 'villager']);
const NECK = 1.1;
const nearestTurn = (angle) => Math.atan2(sin(angle), cos(angle));
function cycle(t, length) {
  return ((t / length) % 1 + 1) % 1;
}

export class People {
  static async load({ renderer, material, uniforms, light, picture, sparing = false }) {
    const read = async (name, as) => {
      const response = await fetch(FILES[`./color/${name}`]);
      if (!response.ok) throw new Error(`${name} : ${response.status}`);
      return response[as]();
    };
    const [plan, data, skins] = await Promise.all([read('gens.json', 'json'), read('gens.bin', 'arrayBuffer'), picture('peaux.webp'), MeshoptDecoder.ready]);
    uniforms.peaux = { value: skins };
    return new People(renderer, plan, new Uint8Array(data), material, uniforms, light, sparing);
  }

  constructor(renderer, { figures, cast, places: [tail, count] }, data, material, uniforms, light, sparing) {
    this.renderer = renderer;
    this.material = material;
    this.uniforms = uniforms;
    // sparing: for a headset, that draws everything twice. No moving shadows either, only the stain at their feet.
    this.sparing = sparing;
    this.reach = sparing ? REACH.sparing : light ? REACH.light : REACH.usual;
    this.coats = sparing ? COATS.sparing : light ? COATS.light : COATS.usual;
    this.group = new THREE.Group();
    this.casters = new THREE.Scene();
    this.places = new Float32Array(data.slice(tail, tail + count * 12).buffer);
    const shades = data.subarray(tail + count * 12, tail + count * (12 + SIDES * 3));
    this.lights = Float32Array.from(shades, (byte) => 4 * (byte / 255) ** 2);
    this.figures = this.build(figures, data);

    const size = light ? SHADOW.light : SHADOW.size;
    this.shadow = new THREE.WebGLRenderTarget(size, size, {
      minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, format: THREE.RedFormat, depthTexture: new THREE.DepthTexture(size, size, THREE.UnsignedShortType),
    });
    this.sunCamera = new THREE.OrthographicCamera(-SHADOW.half, SHADOW.half, SHADOW.half, -SHADOW.half, 1, 120);
    this.sunCamera.up.set(0, 0, 1);
    uniforms.ombreG.value = this.shadow.depthTexture;
    this.frustum = new THREE.Frustum();
    this.around = new THREE.Sphere();
    this.view = new THREE.Matrix4();

    this.disc = new THREE.CircleGeometry(1, 20);
    this.everyone = cast.map((one, rank) => this.make(one, rank, material, this.disc));
    // Pictures drawn so far where someone could be seen.
    this.seen = false;
  }

  // The visitor becomes one of them: a body to look down at, and its shadow. Of the head, the shadow only.
  embody(wanted) {
    if (this.self) this.self.stain.visible = false;
    for (const { mesh, caster } of this.self?.meshes ?? []) mesh.visible = caster.visible = false;
    if (wanted) this.self ??= this.make({ b: 'walk', h: 'h_hood_m1', s: 1, t: ['2a2725', 'c99a7c', '3a2616', 'd8cdb4'], a: 'walk', p: [0, 1], d: 0 }, 0, this.material, this.disc);
    this.embodied = wanted;
  }

  drawSelf({ x, y, z, facing, moving, phase }) {
    const { shared, meshes, stain } = this.self;
    shared.lieu.value.set(x, y, z, 1);
    let best = Infinity;
    let from = 0;
    for (let i = 0; i < this.places.length / 3; i++) {
      const away = Math.hypot(this.places[i * 3] - x, this.places[i * 3 + 1] - y, 2 * (this.places[i * 3 + 2] - z));
      if (away < best) [best, from] = [away, i];
    }
    // The light of the nearest place known, eased.
    shared.cube.value.forEach((value, side) => {
      for (let c = 0; c < 3; c++) value.setComponent(c, THREE.MathUtils.lerp(value.getComponent(c), this.lights[(from * SIDES + side) * 3 + c], 0.12));
    });
    this.pose(this.self, 0, { facing, moving, phase });
    for (const { mesh, caster, levels, casts, isHead, coats } of meshes) {
      [mesh.geometry, caster.geometry] = [levels[isHead ? 1 : 0], casts[1]];
      if (coats) coats.value = levels[1].instanceCount;
      mesh.visible = !isHead;
      caster.visible = true;
    }
    stain.visible = true;
  }

  build(plans, data) {
    let at = 0;
    const slice = (length) => data.subarray(at, at += length);
    const read = ({ l }) => l.map(([vertexCount, indexCount, vertexBytes, indexBytes]) => {
      const attribute = sendVertices(this.renderer, unpackVertices(vertexCount, VERTEX_BYTES, slice(vertexBytes)), VERTEX_BYTES);
      const index = unpackIndex(this.renderer, indexCount, vertexCount, slice(indexBytes));
      return (copies = 0) => {
        const geometry = copies ? new THREE.InstancedBufferGeometry() : new THREE.BufferGeometry();
        if (copies) geometry.instanceCount = copies;
        geometry.setAttribute('pos', attribute('u16', 3, 0, true));
        geometry.setAttribute('nor', attribute('i8', 3, 6, true));
        geometry.setAttribute('mat', attribute('u8', 1, 9, false));
        geometry.setAttribute('part', attribute('u8', 1, 10, false));
        geometry.setAttribute('wei', attribute('u8', 2, 11, true));
        geometry.setAttribute('lieuPeau', attribute('u16', 2, 7, true));
        geometry.setAttribute('levre', attribute('u8', 2, 18, true));
        geometry.setIndex(index);
        return geometry;
      };
    });
    return Object.fromEntries(Object.entries(plans).map(([name, plan]) => {
      const levels = read(plan).map((geometry) => geometry());
      const coats = plan.hair && read(plan.hair);
      return [name, { ...plan, levels, hair: coats && { ...plan.hair, levels: coats.map((geometry, far) => geometry(this.coats[far])), casts: coats.map((geometry) => geometry()) } }];
    }));
  }

  make(one, rank, material, disc) {
    const body = this.figures[one.b];
    const vector = (values) => new THREE.Vector3(...values);
    const together = one.a === 'sweep' || one.a === 'hoe';
    const [right, left] = body.shoulders.map(vector);
    if (together) {
      right.add(left).multiplyScalar(0.5);
      left.copy(right);
    }
    if (one.b === 'sheep') right.set(0, 0.3, 0.64);
    if (one.b === 'donkey') right.set(0, 0.38, 0.95);
    const shared = {
      lieu: { value: new THREE.Vector4(0, 0, 0, one.s) },
      cap: { value: new THREE.Vector2(1, 0) },
      marche: { value: new THREE.Vector4() },
      penche: { value: 0 },
      epauleD: { value: right },
      epauleG: { value: left },
      brasD: { value: new THREE.Vector3() },
      brasG: { value: new THREE.Vector3() },
      cou: { value: vector(body.neck) },
      tete: { value: new THREE.Vector2() },
      teintes: { value: one.t.map((hex) => new THREE.Color().setHex(parseInt(hex, 16), THREE.SRGBColorSpace)) },
      cube: { value: Array.from({ length: SIDES }, () => new THREE.Vector3()) },
      plein: { value: 1 },
      bouche: { value: vector(this.figures[one.h]?.mouth ?? [0, 0, 0]) },
      parle: { value: new THREE.Vector2() },
      bete: { value: one.h ? 0 : one.b === 'hen' ? 2 : 1 },
      assis: { value: one.b.startsWith('sit_') || one.b === 'kneeler' ? 1 : 0 },
    };
    const pieces = [[this.figures[one.b], 0], ...(one.h ? [[this.figures[one.h], 1]] : [])];
    if (one.h && this.figures[one.h].hair) pieces.push([this.figures[one.h].hair, 2]);
    const meshes = pieces.map(([{ lo, sp, levels, casts = levels }, kind]) => {
      const own = { ...shared, lo: { value: vector(lo) }, sp: { value: vector(sp) }, enTete: { value: kind ? 1 : 0 } };
      const defines = kind === 2 ? { POIL: 1 } : {};
      if (kind === 2) own.couches = { value: levels[1].instanceCount };
      const mesh = new THREE.Mesh(levels[1], material(PEOPLE_VERTEX, PEOPLE_FRAGMENT, own, defines, { side: THREE.FrontSide }));
      const caster = new THREE.Mesh(casts[1], material(PEOPLE_VERTEX, PEOPLE_DEPTH, { ...own, couches: { value: 1.6 } }, defines));
      mesh.frustumCulled = caster.frustumCulled = false;
      this.group.add(mesh);
      this.casters.add(caster);
      return { mesh, caster, levels, casts, isHead: kind > 0, coats: own.couches };
    });
    const wide = { sheep: [0.34, 0.6], donkey: [0.42, 0.95], hen: [0.12, 0.17] }[one.b] ?? (one.b === 'kneeler' ? [0.36, 0.62] : [0.42, 0.42]);
    const stain = new THREE.Mesh(disc, material(STAIN_VERTEX, STAIN_FRAGMENT, { lieu: shared.lieu, cap: shared.cap, plein: shared.plein, large: { value: new THREE.Vector2(...wide) } }, {}, {
      transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -8, blending: THREE.CustomBlending, blendSrc: THREE.ZeroFactor, blendDst: THREE.SrcColorFactor,
    }));
    stain.frustumCulled = false;
    stain.renderOrder = 5;
    this.group.add(stain);
    return { ...one, rank, shared, meshes, stain, height: one.h ? 0.95 : one.b === 'hen' ? 0.2 : 0.7, late: rank * 7.31, walk: one.speed ? this.schedule(one) : null, heed: 0, toward: 0, held: 0, speaking: false, lips: [0, 0] };
  }

  // A walk: from one end to the other, a halt, a turn, and back; or round and round.
  schedule({ p: [, count], speed, round, waits: [first, last] = [0, 0] }) {
    if (round) {
      const length = count * STEP;
      return { length, total: length / speed, at: (t) => ({ s: (t * speed) % length, moving: 1, way: 1, turned: 0 }) };
    }
    const length = (count - 1) * STEP;
    const time = length / speed;
    const total = 2 * (time + TURN) + first + last;
    // Starts and stops gently.
    const eased = (t) => {
      const soft = Math.min(1.2, time / 3);
      const v = 1 / (time - soft);
      const x = t < soft ? (v * t * t) / (2 * soft) : t > time - soft ? 1 - (v * (time - t) ** 2) / (2 * soft) : v * (t - soft / 2);
      return { x, moving: Math.min(1, t / soft, (time - t) / soft) };
    };
    return {
      length,
      total,
      at: (when) => {
        let t = when % total;
        if (t < time) return { s: eased(t).x * length, moving: eased(t).moving, way: 1, turned: 0 };
        t -= time;
        if (t < last + TURN) return { s: length, moving: 0, way: 1, turned: smooth(last, last + TURN, t) };
        t -= last + TURN;
        if (t < time) return { s: (1 - eased(t).x) * length, moving: eased(t).moving, way: -1, turned: 0 };
        t -= time;
        return { s: 0, moving: 0, way: -1, turned: smooth(first, first + TURN, t) };
      },
    };
  }

  // Where someone on a path is, which way, and what light falls there.
  stand(one, t) {
    const { p: [from, count], walk, shared } = one;
    const place = shared.lieu.value;
    let facing = one.d;
    let moving = 0;
    let phase = 0;
    let [i, j, f] = [from, from, 0];
    if (walk) {
      const { s, moving: going, way, turned } = walk.at(t);
      const x = s / STEP;
      const wrap = (k) => from + (one.round ? (k + count) % count : THREE.MathUtils.clamp(k, 0, count - 1));
      [i, j, f] = [wrap(Math.floor(x)), wrap(Math.floor(x) + 1), x % 1];
      const [a, b] = [wrap(Math.floor(x) - 1), wrap(Math.floor(x) + 2)];
      const at = (k, axis) => this.places[k * 3 + axis];
      const slope = (axis) => THREE.MathUtils.lerp(at(j, axis) - at(a, axis), at(b, axis) - at(i, axis), f);
      facing = Math.atan2(slope(1), slope(0)) + (way < 0 ? PI : 0) + turned * PI;
      moving = Math.max(going, turned > 0 && turned < 1 ? 0.35 : 0);
      phase = (way * s + (turned * 0.8)) / (STRIDE * one.s) * 2 * PI;
    }
    for (let axis = 0; axis < 3; axis++) place.setComponent(axis, THREE.MathUtils.lerp(this.places[i * 3 + axis], this.places[j * 3 + axis], f));
    for (let side = 0; side < SIDES; side++) {
      const value = shared.cube.value[side];
      for (let c = 0; c < 3; c++) value.setComponent(c, THREE.MathUtils.lerp(this.lights[(i * SIDES + side) * 3 + c], this.lights[(j * SIDES + side) * 3 + c], f));
    }
    return { facing, moving, phase };
  }

  pose(one, t, { facing, moving, phase }) {
    const { shared, heed } = one;
    let { head = [0, 0.05], right = still, left = still, both, bend = 0, sway = 0, aside = 0 } = ACTS[one.a](t);
    if (heed > 0) {
      const { lerp } = THREE.MathUtils;
      const mix = (from, to) => from.map((value, k) => lerp(value, to[k], heed));
      const mood = ACTS[one.speaking ? 'talk' : 'listen'](t);
      const turn = nearestTurn(one.toward - facing);
      const seated = SEATED.test(one.b);
      const free = EMPTY_HANDS.has(one.b);
      head = mix(head, [mood.head[0] + (seated ? THREE.MathUtils.clamp(turn, -NECK, NECK) : 0), mood.head[1]]);
      if (!seated) facing += turn * heed;
      if (both) both = mix(both, still);
      right = mix(right, (free && mood.right) || still);
      left = mix(left, still);
      bend = lerp(bend, 0, heed);
      moving *= 1 - heed;
    }
    shared.cap.value.set(cos(facing + aside), sin(facing + aside));
    shared.marche.value.set(phase, moving, 0.5 + 0.5 * sin(t * 1.45), sway * 0.012 * sin(t * 0.8));
    shared.penche.value = bend;
    shared.brasD.value.set(...(both ?? right));
    shared.brasG.value.set(...(both ?? left));
    shared.tete.value.set(...head);
    shared.parle.value.set(...one.lips);
  }

  // Everyone in their place at this moment, for this eye. Returns whether someone in sight moves.
  update(seconds, camera, wanted) {
    this.group.visible = wanted;
    this.uniforms.gens.value = 0;
    if (!wanted) return false;
    this.frustum.setFromProjectionMatrix(this.view.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    const [near, far] = this.reach;
    let inSight = 0;
    let shaded = 0;
    for (const one of this.everyone) {
      const t = seconds + one.late;
      const where = this.stand(one, t - one.held);
      const { x, y, z } = one.shared.lieu.value;
      this.around.center.set(x, y, z + one.height);
      this.around.radius = one.h ? 1.25 : 1.1;
      const distance = camera.position.distanceTo(this.around.center);
      const flat = Math.hypot(camera.position.x - x, camera.position.y - y);
      const beside = Math.abs(camera.position.z - z - 0.9) < 1.3;
      const whole = beside ? smooth(...(this.embodied ? FADE_AMONG : FADE), flat) : 1;
      const seen = distance < far && whole > 0.02 && this.frustum.intersectsSphere(this.around);
      // Their shadows may be seen when they are not.
      const casts = !this.sparing && whole > 0.5 && distance < SHADOW.half + 3;
      one.stain.visible = seen;
      for (const { mesh, caster, levels, casts: shades, isHead, coats } of one.meshes) {
        mesh.visible = seen;
        caster.visible = casts;
        // Only the finest heads have a mouth that opens.
        const level = distance < near * (isHead ? HEADS_NEAR : 1) || (isHead && one.heed > 0) ? 0 : 1;
        if (mesh.geometry === levels[level]) continue;
        mesh.geometry = levels[level];
        caster.geometry = shades[level];
        if (coats) coats.value = levels[level].instanceCount;
      }
      if (!seen && !casts) continue;
      one.shared.plein.value = whole;
      this.pose(one, t, where);
      inSight += seen ? 1 : 0;
      shaded += casts ? 1 : 0;
    }
    this.count = inSight;
    if (this.embodied && this.embodied !== true) {
      this.drawSelf(this.embodied);
      shaded += 1;
    }
    if (shaded) this.castShadows(camera);
    return inSight + shaded > 0;
  }

  castShadows({ position }) {
    const { sunCamera, shadow, renderer, uniforms } = this;
    sunCamera.position.copy(position).addScaledVector(uniforms.L.value, 60);
    sunCamera.lookAt(position);
    sunCamera.updateMatrixWorld();
    uniforms.matG.value.multiplyMatrices(sunCamera.projectionMatrix, sunCamera.matrixWorldInverse);
    const before = renderer.getRenderTarget();
    renderer.setRenderTarget(shadow);
    renderer.clear();
    renderer.render(this.casters, sunCamera);
    renderer.setRenderTarget(before);
    uniforms.gens.value = 1;
  }
}
