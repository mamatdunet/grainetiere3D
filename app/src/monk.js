// The walk of a monk through the rebuilt abbey, at eye level: he goes round walls, tables and people, and talks with those he
// meets. What he says is chosen in writing; they answer aloud (see dialogues.json, pipeline/make_dialogues.py and
// pipeline/life/walk.py). People and words are invented, as the place itself is a hypothesis.
import * as THREE from 'three';
import { MeshoptDecoder } from 'meshoptimizer/decoder';

import { FILES } from './color-files.js';
import dialogues from './dialogues.json';
import lips from './lips.json';
import { fromAxes, mapTurn } from './map-places.js';
import { Steps } from './steps.js';

const SOUNDS = import.meta.glob('./dialogues/*.mp3', { eager: true, query: '?url', import: 'default' });
export const PEOPLE = dialogues.people;
// Metres and metres per second.
const EYE = 1.6;
const PACE = 1.5;
const HURRY = 2.9;
const TURNING = 1.7;
// How far two steps take him.
const STRIDE = { walking: 1.4, hurrying: 2.1 };
const REACH = 2.7;
const APART = 0.55;
const MAKES_WAY = 1.3;
const STARTS = { at: [-1.2, 9.4], to: [-3.9, 12.3] };
// Which way to slide along what stands in the way, from the least to the most aside.
const ASIDE = [0, 0.3, -0.3, 0.6, -0.6, 0.9, -0.9, 1.2, -1.2, 1.45, -1.45];
// Round a post or through a door missed by a little: what is looked for is a spot this far ahead, not too far aside, that a few steps reach.
const DETOUR = { ahead: 1.2, aside: 0.8, steps: 3.2, turned: 0.6 };
const REPLY_TIME = { least: 1.6, each: 0.055 };
const GESTURE_TIME = 5;
// Seconds of walk before one is reminded of the quicker pace, of rest that start the count again, and how long it shows.
const REMINDER = { after: 10, pause: 1.5, shown: 6, times: 2 };
// Seconds the lips take to go most of the way to their next shape, and how far ahead of the voice they are.
const LIPS = { ease: 0.035, ahead: 0.04 };
// What is said takes the bottom of the picture: the face goes above it, by this share of its height over the middle.
const FACE_HIGH = 0.29;

// Those who do not speak: a Benedictine house keeps silent, all the more at the office and at table.
const HER = new Set(['woman']);
const GESTURES = {
  office: 'L’office est commencé : les yeux sur son livre, il ne répond pas.',
  sing: 'Il chante l’office. On n’interrompt pas un psaume.',
  pray: 'En prière. Mieux vaut passer sans bruit.',
  eat: 'Il porte un doigt à ses lèvres : au réfectoire, on se tait pour écouter la lecture.',
  recite: 'Il lit à voix haute pour ceux qui mangent, et ne s’arrête que le repas fini.',
  read: 'Il lève les yeux, sourit, et reprend sa lecture sans un mot.',
  write: 'Il lève sa plume, incline la tête, puis reprend sa ligne.',
  walk: 'Il s’arrête, incline la tête et poursuit son chemin : le silence est de règle.',
  stir: 'Il désigne la marmite du menton : le repas n’attend pas.',
  hoe: 'Il s’appuie un instant sur son outil, salue de la tête et se remet au travail.',
  sweep: 'Il écarte son balai pour te laisser passer.',
  rest: 'Il incline la tête, les mains dans les manches.',
  listen: 'Il te salue d’un signe, sans rompre le silence.',
  stand: 'Il te salue avec respect et s’écarte.',
};
const HER_GESTURE = 'Elle te salue d’un signe de tête et baisse les yeux.';
const BEASTS = { donkey: 'L’âne dresse une oreille, puis retourne à son herbe.', sheep: 'Le mouton te regarde en mâchant.', hen: 'La poule s’écarte en caquetant.' };
const FOLK = {
  woman: 'une femme', pilgrim: 'un pèlerin', villager: 'un villageois', cook: 'un cuisinier', digger: 'un jardinier', donkey: 'un âne', sheep: 'un mouton', hen: 'une poule',
};
const MONKS_CLOTH = '2a2725';
const nameOf = ({ b, t }) => FOLK[b] ?? (t[0] === MONKS_CLOTH ? 'un moine' : t[0] === '5d4933' ? 'un convers' : 'un voyageur');

const [cos, sin] = [Math.cos(mapTurn), Math.sin(mapTurn)];
export const toAxes = (x, y) => [x * cos + y * sin, -x * sin + y * cos];
const between = (a, b) => Math.atan2(Math.sin(a - b), Math.cos(a - b));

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

const part = (id) => document.getElementById(`monk-${id}`);
// Kept from one walk to the next, for the list of those still to be met.
const met = new Set();
const LINES = new Map(PEOPLE.map((lines) => [lines.who, lines]));

export class Monk {
  constructor({ camera, look, applyLook, crowd, steady, onSpeaking, isTouch }) {
    Object.assign(this, { camera, look, applyLook, crowd, steady, onSpeaking, isTouch });
    [this.u, this.v] = STARTS.at;
    this.z = 0;
    this.keys = new Set();
    this.stick = { x: 0, y: 0 };
    this.going = 0;
    this.strides = 0; // two steps each
    this.reminder = { walked: 0, still: 0, left: 0, times: REMINDER.times };
    this.pace = [0, 0];
    this.sound = true;
    this.facing = 0;
    this.near = null;
    this.talk = null;
    this.audio = new Audio();
    this.audio.preload = 'auto';
    this.audio.addEventListener('ended', () => this.said());
    this.audio.addEventListener('error', () => { this.silent = true; });
    try { this.steps = new Steps(); } catch (error) { console.error('pas', error); }
    this.listeners = new AbortController();
    this.setup();
  }

  // From the click that opens the mode: phones only let an element speak later if it was started by hand once.
  unlock() {
    this.audio.src = Object.values(SOUNDS)[0];
    this.audio.muted = true;
    this.audio.play().then(() => { if (!this.talk) this.audio.pause(); }, () => {}).finally(() => { this.audio.muted = false; });
  }

  async load() {
    this.floor = await Floor.load();
    this.standAt(STARTS.at, STARTS.to);
  }

  standAt([u, v], [tu, tv], pitch = -0.06) {
    [this.u, this.v] = [u, v];
    this.z = this.floor.height(u, v);
    const [x, y] = fromAxes(u, v);
    const [tx, ty] = fromAxes(tu, tv);
    this.look.yaw = Math.atan2(ty - y, tx - x);
    this.look.pitch = pitch;
    this.facing = this.look.yaw;
    this.pace = [0, 0];
    this.detour = null;
    this.place();
  }

  place(bob = 0) {
    const [x, y] = fromAxes(this.u, this.v);
    this.camera.position.set(x, y, this.z + EYE + bob);
    this.applyLook();
  }

  // The body, a little behind the eyes.
  wear() {
    const people = this.crowd();
    if (!people?.embodied) return;
    const [x, y] = fromAxes(this.u, this.v);
    const back = 0.14;
    people.embodied = {
      x: x - Math.cos(this.facing) * back, y: y - Math.sin(this.facing) * back, z: this.z, facing: this.facing, moving: this.going, phase: this.strides * 2 * Math.PI,
    };
  }

  setup() {
    const { signal } = this.listeners;
    const on = (element, type, act) => element.addEventListener(type, act, { signal });
    on(part('talk'), 'click', () => this.speakTo());
    on(part('meet'), 'click', () => this.showPeople(part('people').hidden));
    on(part('people-close'), 'click', () => this.showPeople(false));
    on(part('dialog-close'), 'click', () => this.endTalk());
    on(part('sound'), 'click', () => {
      this.sound = !this.sound;
      part('sound').setAttribute('aria-pressed', String(this.sound));
      if (!this.sound) this.audio.pause();
      if (this.speaking) this.timeReply(0.6);
    });
    const stick = part('stick');
    const knob = part('knob');
    let held = null;
    const drag = (event) => {
      const box = stick.getBoundingClientRect();
      const half = box.width / 2;
      const [dx, dy] = [(event.clientX - box.left - half) / half, (event.clientY - box.top - half) / half];
      const length = Math.max(Math.hypot(dx, dy), 1);
      this.stick = { x: dx / length, y: -dy / length };
      knob.style.transform = `translate(${this.stick.x * half * 0.6}px, ${-this.stick.y * half * 0.6}px)`;
    };
    on(stick, 'pointerdown', (event) => {
      held = event.pointerId;
      stick.setPointerCapture(held);
      drag(event);
      event.preventDefault();
    });
    on(stick, 'pointermove', (event) => { if (event.pointerId === held) drag(event); });
    for (const end of ['pointerup', 'pointercancel']) {
      on(stick, end, (event) => {
        if (event.pointerId !== held) return;
        held = null;
        this.stick = { x: 0, y: 0 };
        knob.style.transform = '';
      });
    }
  }

  // Returns whether the key was one of the walk's.
  press(event) {
    const { code } = event;
    if (this.talk && !event.repeat) {
      const rank = /^(?:Digit|Numpad)([1-9])$/.exec(code)?.[1];
      const button = rank && part('choices').children[rank - 1];
      if (button) {
        button.click();
        return true;
      }
    }
    if (code === 'KeyE' && !this.talk) {
      if (!event.repeat) this.speakTo();
      return true;
    }
    if (code === 'Escape' && (this.talk || !part('people').hidden)) {
      this.endTalk();
      this.showPeople(false);
      return true;
    }
    if (!/^(Key[WASD]|Arrow\w+|Shift\w+)$/.test(code)) return false;
    // Walking off ends a conversation; not a key still held from before it.
    if (this.talk && (event.repeat || code.startsWith('Shift'))) return true;
    this.walkOff();
    this.keys.add(code);
    return true;
  }

  // By the visitor's own hand.
  lookAround(dx, dy) {
    this.raise = undefined;
    if (this.talk) this.talk.settling = 0;
    this.turn(dx, dy);
  }

  turn(dx, dy) {
    this.look.yaw += dx;
    this.look.pitch = THREE.MathUtils.clamp(this.look.pitch + dy, -1.35, 1.2);
    this.applyLook();
  }

  // Returns whether the picture must be drawn again.
  step(dt) {
    if (!this.floor) return false;
    const { keys, look } = this;
    const down = (...codes) => codes.some((code) => keys.has(code));
    let ahead = (down('KeyW', 'ArrowUp') ? 1 : 0) - (down('KeyS', 'ArrowDown') ? 1 : 0) + this.stick.y;
    let aside = (down('KeyD') ? 1 : 0) - (down('KeyA') ? 1 : 0) + this.stick.x;
    const turning = (down('ArrowLeft') ? 1 : 0) - (down('ArrowRight') ? 1 : 0);
    if (this.talk) [ahead, aside] = [0, 0];
    if (turning && !this.talk) look.yaw += turning * TURNING * dt;
    if (this.raise !== undefined && !this.talk) {
      const left = this.raise - look.pitch;
      if (Math.abs(left) < 0.01) this.raise = undefined;
      else this.turn(0, left * (1 - Math.exp(-dt * 5)));
    }
    const strength = Math.min(Math.hypot(ahead, aside), 1);
    const pace = strength * (down('ShiftLeft', 'ShiftRight') ? HURRY : PACE);
    const way = look.yaw - mapTurn - Math.atan2(aside, ahead);
    const eased = 1 - Math.exp(-dt * 9);
    this.pace[0] += ((strength ? Math.cos(way) * pace : 0) - this.pace[0]) * eased;
    this.pace[1] += ((strength ? Math.sin(way) * pace : 0) - this.pace[1]) * eased;
    const speed = Math.hypot(...this.pace);
    const moved = speed > 0.02 ? this.move(this.pace[0] * dt, this.pace[1] * dt) : 0;
    const before = this.strides;
    const haste = THREE.MathUtils.clamp((moved / Math.max(dt, 1e-3) - PACE) / (HURRY - PACE), 0, 1);
    this.strides += moved / (STRIDE.walking + (STRIDE.hurrying - STRIDE.walking) * haste);
    this.remind(dt, moved > 0, haste > 0.3);
    const steady = this.steady();
    this.going += (Math.min(moved / Math.max(dt, 1e-3) / PACE, 1) - this.going) * (1 - Math.exp(-dt * 8));
    if (this.going < 0.01) this.going = 0;
    const floor = this.floor.height(this.u, this.v);
    const rise = floor - this.z;
    if (this.sound && Math.floor(before * 2) !== Math.floor(this.strides * 2)) this.steps?.play(this.floor.underfoot(this.u, this.v), haste, Math.abs(rise) > 0.05);
    this.z = Math.abs(rise) < 0.004 ? floor : this.z + rise * (1 - Math.exp(-dt * 11));
    // The body follows the eyes, and the steps at once.
    const lag = between(look.yaw, this.facing);
    this.facing += lag * (1 - Math.exp(-dt * (moved ? 9 : 4)));
    const busy = moved > 0 || turning !== 0 || this.going > 0 || Math.abs(rise) > 0.004 || Math.abs(lag) > 0.01;
    if (busy) this.place(steady ? 0 : this.going * 0.022 * Math.cos(this.strides * 4 * Math.PI));
    this.wear();
    return this.mingle(dt) || busy;
  }

  // Whoever has walked for long at the usual pace is told, twice at most, that there is a quicker one.
  remind(dt, walking, hurrying) {
    if (this.isTouch) return;
    const { reminder } = this;
    // Known already.
    if (hurrying) Object.assign(reminder, { left: 0, times: 0 });
    if (hurrying || this.talk) reminder.walked = 0;
    reminder.still = walking ? 0 : reminder.still + dt;
    if (reminder.still > REMINDER.pause) reminder.walked = 0;
    else if (walking && reminder.left <= 0) reminder.walked += dt;
    if (reminder.times > 0 && reminder.walked > REMINDER.after) Object.assign(reminder, { walked: 0, times: reminder.times - 1, left: REMINDER.shown });
    if (reminder.left > 0) reminder.left -= dt;
    part('hurry').hidden = !(reminder.left > 0) || Boolean(this.talk);
  }

  // Straight on, or along what stands in the way. Returns how far.
  move(du, dv) {
    const wanted = Math.hypot(du, dv);
    const way = Math.atan2(dv, du);
    const go = (turn, length) => {
      const [u, v] = [this.u + Math.cos(way + turn) * length, this.v + Math.sin(way + turn) * length];
      if (!this.floor.free(u, v) || this.crowded(u, v)) return 0;
      [this.u, this.v] = [u, v];
      return length;
    };
    if (this.detour && Math.abs(between(way, this.detour.way)) > DETOUR.turned) this.detour = null;
    if (!this.detour) {
      const straight = go(0, wanted);
      if (straight) return straight;
      this.detour = this.findDetour(way);
    }
    if (this.detour) {
      const { path } = this.detour;
      const far = () => Math.hypot(path[0][0] - this.u, path[0][1] - this.v);
      while (path.length && far() < 0.01) path.shift();
      const gone = path.length ? go(Math.atan2(path[0][1] - this.v, path[0][0] - this.u) - way, Math.min(wanted, far())) : 0;
      if (!gone || !path.length) this.detour = null;
      if (gone) return gone;
    }
    for (const turn of ASIDE) {
      const gone = go(turn, wanted * Math.cos(turn));
      if (gone) return gone;
    }
    this.pace = [0, 0];
    return 0;
  }

  // The shortest way on foot, cell after cell, to a spot straight ahead; null where there is nothing but wall.
  findDetour(way) {
    const { step } = this.floor;
    const reach = Math.ceil(DETOUR.steps / step);
    const side = 2 * reach + 1;
    const from = new Int32Array(side * side).fill(-1);
    const length = new Float32Array(side * side);
    const start = reach * side + reach;
    const open = (spot) => this.floor.free(...spot) && !this.crowded(...spot);
    const spot = (cell) => [this.u + ((cell % side) - reach) * step, this.v + (Math.floor(cell / side) - reach) * step];
    from[start] = start;
    const queue = [start];
    for (let next = 0; next < queue.length; next++) {
      const cell = queue[next];
      const [u, v] = spot(cell);
      const [ahead, aside] = [(u - this.u) * Math.cos(way) + (v - this.v) * Math.sin(way), (v - this.v) * Math.cos(way) - (u - this.u) * Math.sin(way)];
      if (ahead >= DETOUR.ahead && Math.abs(aside) <= DETOUR.aside) {
        const path = [];
        for (let at = cell; at !== start; at = from[at]) path.unshift(spot(at));
        return { way, path };
      }
      if (length[cell] > DETOUR.steps) continue;
      for (const [du, dv] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]) {
        const other = cell + dv * side + du;
        const [x, y] = [(cell % side) + du, Math.floor(cell / side) + dv];
        if (x < 0 || y < 0 || x >= side || y >= side || from[other] >= 0 || !open(spot(other))) continue;
        // No cutting of corners.
        if (du && dv && !(open(spot(cell + du)) && open(spot(cell + dv * side)))) continue;
        from[other] = cell;
        length[other] = length[cell] + step * Math.hypot(du, dv);
        queue.push(other);
      }
    }
    return null;
  }

  crowded(u, v) {
    return (this.crowd()?.everyone ?? []).some((one) => {
      if (one.b === 'hen') return false;
      const { x, y, z } = one.shared.lieu.value;
      if (Math.abs(z - this.z) > 1) return false;
      const [a, b] = toAxes(x, y);
      const next = Math.hypot(a - u, b - v);
      return next < APART * (one.b === 'donkey' ? 1.5 : 1) && next < Math.hypot(a - this.u, b - this.v);
    });
  }

  // Those around: who can be spoken to, who waits for the way to be free, who turns round to answer.
  mingle(dt) {
    const people = this.crowd();
    if (!people) return false;
    const { x: ex, y: ey } = this.camera.position;
    let best = null;
    let changing = false;
    for (const one of people.everyone) {
      const { x, y, z } = one.shared.lieu.value;
      const away = Math.hypot(x - ex, y - ey);
      const answering = this.talk?.one === one || (this.gesture?.one === one && this.gesture.left > 0);
      const level = Math.abs(z - this.z) < 1.1;
      if (one.walk) {
        const [cx, cy] = one.shared.cap.value;
        const inTheWay = level && away < MAKES_WAY && ((ex - x) * cx + (ey - y) * cy) / Math.max(away, 0.01) > 0.35;
        if (inTheWay || answering) one.held += dt;
      }
      const goal = answering ? 1 : 0;
      if (one.heed !== goal) {
        one.heed = Math.abs(goal - one.heed) < 0.01 ? goal : one.heed + (goal - one.heed) * (1 - Math.exp(-dt * 4));
        changing = true;
      }
      one.speaking = answering && Boolean(this.speaking);
      if (this.moveLips(one, dt)) changing = true;
      if (!answering && one.heed === 0 && (away > REACH || !level)) continue;
      if (answering) one.toward = Math.atan2(ey - y, ex - x);
      const off = Math.abs(between(Math.atan2(y - ey, x - ex), this.look.yaw));
      if (away > REACH || !level || off > 0.75) continue;
      if (!this.floor.seen(one.rank, away, Math.atan2(ey - y, ex - x) - mapTurn)) continue;
      const score = away * (1 + off * 1.5) * (this.lines(one) ? 0.4 : 1);
      if (!best || score < best.score) best = { one, score };
    }
    this.showNear(this.talk ? null : best?.one ?? null);
    if (this.gesture?.left > 0) {
      this.gesture.left -= dt;
      if (this.gesture.left <= 0) part('gesture').hidden = true;
    }
    if (this.talk) {
      // Eyes on the one who speaks.
      const { x, y, z } = this.talk.one.shared.lieu.value;
      const head = z + (/^(sit_|kneeler)/.test(this.talk.one.b) ? 1.15 : 1.52);
      const turn = between(Math.atan2(y - ey, x - ex), this.look.yaw);
      const rise = Math.atan2(head - this.camera.position.z, Math.hypot(x - ex, y - ey)) - THREE.MathUtils.degToRad(this.camera.fov) * FACE_HIGH - this.look.pitch;
      if (this.talk.settling > 0) {
        this.talk.settling -= dt;
        const k = 1 - Math.exp(-dt * 5);
        this.turn(turn * k, rise * k);
        changing = true;
      }
      if (this.speaking && (this.speaking.left -= dt) <= 0) this.said();
    }
    return changing || Boolean(this.speaking);
  }

  lines(one) {
    return LINES.get(one.rank);
  }

  showNear(one) {
    if (one === this.near) return;
    this.near = one;
    const button = part('talk');
    button.hidden = !one;
    if (one) part('talk-name').textContent = this.lines(one)?.name ?? nameOf(one);
  }

  // To the one in front: a conversation, or a sign of the head.
  speakTo() {
    const one = this.near;
    if (!one || this.talk) return;
    const lines = this.lines(one);
    this.showPeople(false);
    if (!lines) {
      const text = BEASTS[one.b] ?? (HER.has(one.b) ? HER_GESTURE : GESTURES[one.a] ?? GESTURES.stand);
      this.gesture = { one, left: GESTURE_TIME };
      part('gesture').textContent = text;
      part('gesture').hidden = false;
      return;
    }
    const locked = Boolean(document.pointerLockElement);
    if (locked) document.exitPointerLock();
    part('gesture').hidden = true;
    this.gesture = null;
    this.keys.clear();
    this.talk = { one, lines, asked: new Set(), settling: 1.4, pitch: this.look.pitch, locked };
    met.add(lines.id);
    part('name').textContent = lines.name;
    part('role').textContent = lines.role;
    part('dialog').hidden = false;
    this.showNear(null);
    this.answer(0);
    this.showChoices();
    part('choices').firstElementChild.focus({ preventScroll: true });
  }

  showChoices() {
    const { lines, asked } = this.talk;
    const buttons = lines.choices.map(([text], k) => {
      const button = document.createElement('button');
      button.classList.toggle('asked', asked.has(k));
      button.append(Object.assign(document.createElement('kbd'), { textContent: k + 1 }), ` ${text}`);
      button.addEventListener('click', () => {
        if (this.talk?.leaving) return;
        asked.add(k);
        button.classList.add('asked');
        this.answer(k + 1);
      });
      return button;
    });
    const leave = document.createElement('button');
    leave.append(Object.assign(document.createElement('kbd'), { textContent: buttons.length + 1 }), ' Prendre congé');
    leave.className = 'monk-leave';
    leave.addEventListener('click', () => this.farewell());
    part('choices').replaceChildren(...buttons, leave);
  }

  // Aloud, and in writing. Muted, or without its recording, the words stay for as long as it takes to read them.
  answer(rank) {
    const { lines } = this.talk;
    const text = rank === 0 ? lines.greeting : lines.choices[rank - 1]?.[1] ?? lines.farewell ?? dialogues.farewell;
    // What he does comes before what he says.
    const [, aside, words] = /^(?:\((.+?)\) ?)?(.*)$/.exec(text);
    part('line').textContent = [aside, words && `« ${words} »`].filter(Boolean).join(' ');
    const source = SOUNDS[`./dialogues/${lines.id}-${rank}.mp3`];
    this.audio.pause();
    this.silent = !source || !this.sound;
    const shapes = lips.lines[`${lines.id}-${rank}`];
    this.shapes = shapes ? Uint8Array.from(atob(shapes), (letter) => letter.charCodeAt(0)) : null;
    this.lipTime = 0;
    this.heard = null;
    this.speaking = { left: Infinity };
    this.timeReply(text.length);
    if (!this.silent) {
      this.audio.src = source;
      // Its own end closes the reply; the time is only there in case it never comes.
      this.speaking.left = text.length * 0.12 + 6;
      this.audio.play().catch((error) => {
        if (error.name === 'AbortError') return;
        console.warn('voix', error);
        this.silent = true;
        this.timeReply(text.length);
      });
    }
    this.onSpeaking(!this.silent);
  }

  // The lips follow the recording, picture by picture (see pipeline/make_lips.py); in silence, they go through it all the same.
  moveLips(one, dt) {
    const line = one.speaking && this.talk?.one === one ? this.shapes : null;
    if (!line && !one.lips[0] && !one.lips[1]) return false;
    let goal = [0, 0];
    if (line) {
      const mute = this.silent || !this.sound;
      const heard = this.audio.currentTime;
      // Some browsers tell the time of a sound by jumps: between two, it goes on by itself.
      if (mute) this.lipTime += dt;
      else if (heard === this.heard) this.lipTime += heard > 0 && !this.audio.paused ? Math.min(dt, 0.1) : 0;
      else this.lipTime = heard;
      this.heard = heard;
      const x = (this.lipTime + LIPS.ahead) * lips.rate;
      const at = (k) => line[k] ?? 0;
      const k = Math.floor(x);
      const f = x - k;
      goal = [4, 0].map((shift) => (((at(k) >> shift) & 15) * (1 - f) + ((at(k + 1) >> shift) & 15) * f) / 15);
    }
    const ease = 1 - Math.exp(-dt / LIPS.ease);
    one.lips = one.lips.map((value, k) => (Math.abs(goal[k] - value) < 0.004 ? goal[k] : value + (goal[k] - value) * ease));
    return true;
  }

  timeReply(length) {
    if (this.speaking) this.speaking.left = REPLY_TIME.least + length * REPLY_TIME.each;
  }

  said() {
    if (!this.speaking) return;
    this.speaking = null;
    this.onSpeaking(false);
    if (this.talk?.leaving) this.endTalk();
  }

  farewell() {
    if (!this.talk) return;
    // Asked twice: at once.
    if (this.talk.leaving) {
      this.endTalk();
      return;
    }
    this.talk.leaving = true;
    this.answer(this.talk.lines.choices.length + 1);
  }

  // Without a word: by a step, or a click on the image. The mouse turns the head again if it did before.
  walkOff() {
    if (!this.talk) return;
    const { locked } = this.talk;
    this.endTalk();
    if (locked) Promise.resolve(document.getElementById('view').requestPointerLock?.()).catch(() => {});
  }

  endTalk() {
    if (!this.talk) return;
    this.audio.pause();
    this.raise = this.talk.pitch;
    this.talk = null;
    if (this.speaking) {
      this.speaking = null;
      this.onSpeaking(false);
    }
    part('dialog').hidden = true;
    this.near = undefined;
    document.getElementById('view').focus({ preventScroll: true });
  }

  // The list of those who have something to say, and the way to them.
  showPeople(wanted) {
    part('people').hidden = !wanted;
    part('meet').setAttribute('aria-expanded', String(wanted));
    if (!wanted) return;
    this.endTalk();
    const everyone = this.crowd()?.everyone ?? [];
    const away = ({ who }) => {
      if (!everyone[who]) return Infinity;
      const { x, y } = everyone[who].shared.lieu.value;
      const [u, v] = toAxes(x, y);
      return Math.hypot(u - this.u, v - this.v);
    };
    const nearest = PEOPLE.reduce((best, lines) => (away(lines) < away(best) ? lines : best)).place;
    part('people-list').replaceChildren(...Object.entries(dialogues.places).map(([place, title]) => {
      const here = PEOPLE.filter((lines) => lines.place === place);
      const group = document.createElement('details');
      group.name = 'monk-people';
      group.open = place === nearest;
      const summary = document.createElement('summary');
      summary.append(title, Object.assign(document.createElement('span'), { textContent: here.length }));
      const choices = document.createElement('div');
      choices.append(...here.map((lines) => {
        const button = document.createElement('button');
        const name = Object.assign(document.createElement('strong'), { textContent: lines.name });
        const known = met.has(lines.id) ? ` · rencontré${HER.has(everyone[lines.who]?.b) ? 'e' : ''}` : '';
        const role = Object.assign(document.createElement('span'), { textContent: lines.role + known });
        button.append(name, role);
        button.addEventListener('click', () => {
          this.showPeople(false);
          this.goTo(lines);
        });
        return button;
      }));
      group.append(summary, choices);
      return group;
    }));
    part('people-list').querySelector('[open] > summary').focus({ preventScroll: true });
  }

  // Within talking distance, in front of them as much as the place allows.
  goTo({ who, from }) {
    const one = this.crowd()?.everyone[who];
    if (!one) return;
    const { x, y } = one.shared.lieu.value;
    const [u, v] = toAxes(x, y);
    // Where something would hide them from most sides, the best one is given.
    if (from && this.floor.free(...from)) {
      this.standAt(from, [u, v]);
      return;
    }
    let best = null;
    for (let k = 0; k < 48; k++) {
      const angle = (k / 48) * 2 * Math.PI;
      for (const away of [1.7, 2, 2.3]) {
        const [a, b] = [u + Math.cos(angle) * away, v + Math.sin(angle) * away];
        if (!this.floor.free(a, b) || !this.floor.seen(who, away, angle)) continue;
        const closest = Math.min(...this.crowd().everyone.filter((other) => other !== one).map((other) => {
          const [ou, ov] = toAxes(other.shared.lieu.value.x, other.shared.lieu.value.y);
          return Math.hypot(ou - a, ov - b);
        }));
        if (closest < 0.7) continue;
        const score = Math.abs(between(angle + mapTurn, one.d)) + Math.abs(away - 1.7) + 2 * Math.max(1.8 - closest, 0);
        if (!best || score < best.score) best = { score, at: [a, b] };
      }
    }
    if (best) this.standAt(best.at, [u, v]);
  }

  close() {
    this.endTalk();
    this.audio.pause();
    this.audio.removeAttribute('src');
    this.steps?.close();
    this.listeners.abort();
    const people = this.crowd();
    people?.embody(false);
    for (const one of people?.everyone ?? []) Object.assign(one, { heed: 0, speaking: false, lips: [0, 0] });
    if (document.pointerLockElement) document.exitPointerLock();
    for (const id of ['talk', 'gesture', 'hurry', 'dialog', 'people']) part(id).hidden = true;
    part('meet').setAttribute('aria-expanded', 'false');
  }
}
