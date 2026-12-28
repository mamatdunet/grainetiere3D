// What carries the visitor along in a headset: the flights of the drone and the guided visit, along the ways that the page follows
// (drone.json, tour.json), through the same light models as the walk (see vr-walk.js). The body feels none of it: the horizon stays level,
// turns are spread out and the fastest passages slowed down. The visitor looks wherever they like.
import * as THREE from 'three';
import { along, bellAt, CLIMB, climbAt, lengthOf, Motors, nameAt, poseAt, Score } from './drone.js';
import laps from './drone.json';
import tourPlan from './tour.json';

// How far a turn is spread before and after, in seconds.
const SPREAD = 1.6;
// No faster than this in a headset, in metres then in radians per second.
const GENTLE = { speed: 7, turn: THREE.MathUtils.degToRad(45) };
const SKIP = 10;
const CLIMBING = 0.6;
// A place is walked into when it begins near where the last one ended, otherwise the eyes shut on the way.
const NEARBY = 1.5;
// How long the visit waits for a voice that is late, in seconds.
const PATIENCE = 6;

const between = (from, to) => Math.atan2(Math.sin(to - from), Math.cos(to - from));

// The way a drone or a guide faces, every tick, without the sharp turns.
function softened(yaws, rate) {
  const whole = [yaws[0]];
  for (let i = 1; i < yaws.length; i++) whole.push(whole[i - 1] + between(yaws[i - 1], yaws[i]));
  const reach = Math.ceil(2 * SPREAD * rate);
  return whole.map((_, i) => {
    let [sum, weight] = [0, 0];
    for (let k = -reach; k <= reach; k++) {
      const share = Math.exp(-0.5 * (k / (SPREAD * rate)) ** 2);
      sum += share * whole[THREE.MathUtils.clamp(i + k, 0, whole.length - 1)];
      weight += share;
    }
    return sum / weight;
  });
}

function valueAt(list, at) {
  const i = THREE.MathUtils.clamp(Math.floor(at), 0, list.length - 2);
  return THREE.MathUtils.lerp(list[i], list[i + 1], THREE.MathUtils.clamp(at - i, 0, 1));
}

// How fast the flight goes at each tick, as a share of its usual pace: slowed down ahead of time, not at once.
function paces(keys, yaws, rate) {
  const least = keys.map((key, i) => {
    const next = keys[Math.min(i + 1, keys.length - 1)];
    const speed = Math.hypot(next[0] - key[0], next[1] - key[1], next[2] - key[2]) * rate;
    const turn = Math.abs(yaws[Math.min(i + 1, keys.length - 1)] - yaws[i]) * rate;
    return Math.min(1, GENTLE.speed / speed, GENTLE.turn / turn);
  });
  const around = (list, i) => list.slice(Math.max(i - rate, 0), i + rate + 1);
  const lowest = least.map((_, i) => Math.min(...around(least, i)));
  return lowest.map((_, i) => { const near = around(lowest, i); return near.reduce((sum, value) => sum + value, 0) / near.length; });
}

export class Flight {
  title = 'Vol en drone';
  adapting = 5;
  help = [
    'Tournez la tête : vous voyez tout autour de vous',
    'Gâchette : pause ou reprise',
    'A : 10 secondes plus loin    B : 10 secondes en arrière',
    'Stick droit, à gauche ou à droite : tourner',
    'X : où suis-je ?    Y : ouvrir ou fermer cette aide',
    'Clic du stick droit : couper ou remettre le son',
    'Bouton Oculus de la manette droite : quitter',
  ];

  // From the click itself, or browsers would refuse the sound.
  // silent: only for the way it follows.
  constructor(app, rebuilt, silent = false) {
    this.app = app;
    this.lap = rebuilt ? 'rebuilt' : 'today';
    const keys = laps[this.lap];
    this.yaws = softened(keys.map((key) => key[3]), laps.rate);
    this.paces = paces(keys, this.yaws, laps.rate);
    this.length = lengthOf(this.lap);
    this.loud = !silent;
    this.restart();
    if (silent) return;
    try {
      this.motors = new Motors();
      this.score = new Score(this.motors.ctx, app.music.volume);
    } catch (error) { console.error('son du vol', error); }
    // The flight has a music of its own.
    this.musicWas = app.music.playing;
    if (this.musicWas) app.music.pause();
    this.restart();
  }

  // Real seconds from there to the end, slowed down as it is.
  left() {
    let left = 0;
    for (let i = Math.floor(this.time * laps.rate); i < this.paces.length - 1; i++) left += 1 / (laps.rate * this.paces[i]);
    return left + CLIMB / CLIMBING - this.climb;
  }

  restart() {
    Object.assign(this, { time: 0, climb: 0, held: false, ended: false, moved: true, strokes: 0, speed: 0 });
  }

  // At the end, the same button starts it again. Returns whether the eyes must shut on the way.
  press() {
    if (!this.ended) {
      this.held = !this.held;
      return null;
    }
    return () => this.restart();
  }

  skip(way) {
    const to = THREE.MathUtils.clamp(this.time + way * SKIP, 0, this.length - 1);
    return () => Object.assign(this, { time: to, climb: 0, held: false, ended: false, moved: true });
  }

  mute() {
    this.loud = !this.loud;
  }

  // awake: whether the visitor sees it. Returns where the eyes are and the way they face.
  step(dt, awake) {
    const moving = awake && !this.held && !this.ended;
    if (moving) {
      if (this.time < this.length) this.time = Math.min(this.time + dt * valueAt(this.paces, this.time * laps.rate), this.length);
      else this.climb += dt;
      if (this.climb >= CLIMB / CLIMBING) this.ended = this.justEnded = true;
    }
    const climbing = this.climb > 0;
    const pose = climbing ? climbAt(this.lap, this.climb * CLIMBING) : poseAt(this.lap, this.time);
    const [x, y, z] = pose;
    let yaw = valueAt(this.yaws, this.time * laps.rate);
    if (climbing) yaw += between(yaw, pose[3]) * THREE.MathUtils.smootherstep(this.climb * CLIMBING, 0, CLIMB);
    const before = this.at ?? [x, y, z];
    this.at = [x, y, z];
    const gone = moving && !this.moved && dt > 0 ? Math.min(Math.hypot(x - before[0], y - before[1], z - before[2]) / dt, 20) : 0;
    this.speed += (gone - this.speed) * Math.min(6 * dt, 1);
    const left = this.left();
    this.score?.follow(this.lap, this.time + this.climb, this.loud && moving && left <= 238, this.moved, left);
    this.moved = false;
    this.motors?.follow(this.speed, 0.15, this.loud && moving);
    const { strokes } = bellAt(this.lap, this.time);
    this.motors?.hearBell(x, y, z, this.loud && moving);
    if (moving && strokes === this.strokes + 1) this.motors?.strike(strokes < 2 ? 0.6 : 1);
    this.strokes = strokes;
    return { x, y, z, yaw };
  }

  // Where it will be shortly, for the rooms to be there in time.
  soon() {
    const [x, y, z] = poseAt(this.lap, this.time + 4);
    return { x, y, z };
  }

  where() {
    return nameAt(this.lap, this.time) ?? 'Au-dessus de l’abbaye';
  }

  ending() {
    return ['Le vol est terminé', ['Gâchette : revoir le vol.', 'Bouton Oculus de la manette droite : quitter.']];
  }

  close() {
    this.score?.close();
    this.motors?.close();
    if (this.musicWas) this.app.music.play();
  }
}

// Every picture of the film of a flight (see pipeline/film_360.mjs): where the drone is in its lap, where it stands and what it faces.
export function filmOf(lap, fps) {
  const flight = new Flight({ music: { playing: true, pause() {} } }, lap === 'rebuilt', true);
  const pictures = [];
  for (let dt = 0; !flight.ended; dt = 1 / fps) {
    const pose = flight.step(dt, true);
    pictures.push({ ...pose, time: flight.time, climb: flight.climb });
  }
  return pictures;
}

// The guided visit, on foot from beginning to end: the page opens it from the sky, a headset had better not.
const STOPS = tourPlan.places.map((place) => ({ ...place, keys: tourPlan.chains[place.ground ?? place.chain] }));

export class Guided {
  title = 'Visite guidée';
  adapting = 2.5;
  help = [
    'Tournez la tête : vous voyez tout autour de vous',
    'Gâchette : pause ou reprise',
    'A : lieu suivant    B : lieu précédent',
    'Stick droit, à gauche ou à droite : tourner',
    'X : le texte sur ce lieu    Y : ouvrir ou fermer cette aide',
    'Clic du stick droit : musique',
    'Bouton Oculus de la manette droite : quitter',
  ];

  constructor(app) {
    this.app = app;
    this.yaws = new Map();
    app.voice.unlock();
    this.begin(0);
  }

  get stop() { return STOPS[this.index]; }

  begin(index) {
    Object.assign(this, { index, time: STOPS[index].from, held: false, ended: false, waited: 0 });
    const { keys } = this.stop;
    if (!this.yaws.has(keys)) this.yaws.set(keys, softened(keys.map((key) => key[3]), 1));
    this.app.voice.cue(this.stop.id, 0);
    this.arrivedAt = this.stop.id;
  }

  press() {
    if (!this.ended) {
      this.held = !this.held;
      return null;
    }
    return () => this.begin(0);
  }

  skip(way) {
    const index = THREE.MathUtils.clamp(this.index + way, 0, STOPS.length - 1);
    return () => this.begin(index);
  }

  step(dt, awake) {
    const { voice } = this.app;
    const moving = awake && !this.held && !this.ended;
    // The way and the voice were made to last the same time: the walk follows the voice.
    voice.follow(moving, 1);
    if (moving) {
      const told = this.time - this.stop.from;
      const heard = voice.speaking && voice.place === this.stop.id && !voice.audio.seeking ? voice.audio.currentTime : null;
      const late = heard === null ? 0 : told - heard;
      if (late > 1 && this.waited < PATIENCE) this.waited += dt;
      else this.time += dt * (heard === null ? 1 : THREE.MathUtils.clamp(1 - 0.5 * late, 0.5, 1.5));
      if (this.time >= this.stop.to && !(voice.speaking && this.waited < PATIENCE)) this.next();
      else if (this.time >= this.stop.to) this.waited += dt;
    }
    const at = Math.min(this.time, this.stop.to);
    const [x, y, z] = along(this.stop.keys, at, 1);
    return { x, y, z, yaw: valueAt(this.yaws.get(this.stop.keys), at) };
  }

  next() {
    if (this.index === STOPS.length - 1) {
      this.time = this.stop.to;
      this.ended = this.justEnded = true;
      return;
    }
    const next = STOPS[this.index + 1];
    const [x, y, z] = along(this.stop.keys, this.stop.to, 1);
    const [a, b, c] = next.keys[next.from];
    if (next.keys === this.stop.keys && Math.hypot(a - x, b - y, c - z) < NEARBY) this.begin(this.index + 1);
    else this.leap = this.skip(1);
  }

  soon() {
    const stop = this.time + 8 < this.stop.to ? this.stop : STOPS[Math.min(this.index + 1, STOPS.length - 1)];
    const [x, y, z] = along(stop.keys, stop === this.stop ? this.time + 8 : stop.from, 1);
    return { x, y, z };
  }

  ending() {
    return ['La visite est terminée', ['Gâchette : la recommencer.    B : revoir le dernier lieu.', 'Bouton Oculus de la manette droite : quitter.']];
  }

  close() {
    this.app.voice.follow(false, 1);
  }
}
