// What carries the visitor along in a headset: the flights of the drone and the guided visit, along the ways that the page follows
// (drone.json, tour.json). The guide goes through the same light model as the walk (see vr-walk.js); the flights are films, all around. The body feels none of it: the horizon stays level,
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
// The music of the flight, in seconds.
const MUSIC_LASTS = 238;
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

// The way of a lap at that pace, picture by picture.
class Lap {
  constructor(lap) {
    const keys = laps[lap];
    this.lap = lap;
    this.yaws = softened(keys.map((key) => key[3]), laps.rate);
    this.paces = paces(keys, this.yaws, laps.rate);
    this.length = lengthOf(lap);
    Object.assign(this, { time: 0, climb: 0, ended: false });
  }

  step(dt) {
    if (this.time < this.length) this.time = Math.min(this.time + dt * valueAt(this.paces, this.time * laps.rate), this.length);
    else this.climb += dt;
    this.ended = this.climb >= CLIMB / CLIMBING;
    const climbing = this.climb > 0;
    const pose = climbing ? climbAt(this.lap, this.climb * CLIMBING) : poseAt(this.lap, this.time);
    let yaw = valueAt(this.yaws, this.time * laps.rate);
    if (climbing) yaw += between(yaw, pose[3]) * THREE.MathUtils.smootherstep(this.climb * CLIMBING, 0, CLIMB);
    return { x: pose[0], y: pose[1], z: pose[2], yaw };
  }
}

// Every picture of the film of a flight (see pipeline/film_360.mjs): where the drone is in its lap, where it stands and what it faces.
export function filmOf(lap, fps) {
  const way = new Lap(lap);
  const pictures = [];
  for (let dt = 0; !way.ended; dt = 1 / fps) {
    const pose = way.step(dt);
    pictures.push({ ...pose, time: way.time, climb: way.climb });
  }
  return pictures;
}

// The film, all around: too much to draw as it goes for a headset, it was drawn ahead. It stands in for a model (see headset-scene.js).
// The best first: 5760 points around, which only H.265 allows in a headset; the same film, less fine, for what cannot read it; then the first films.
const FILMS = {
  today: ['vols/aujourdhui-2.mp4', 'vols/aujourdhui-2.webm', 'vols/aujourdhui.webm'],
  rebuilt: ['vols/reconstruite-2.mp4', 'vols/reconstruite-2.webm', 'vols/reconstruite.webm'],
};
const found = {};
// Films this browser could not read. Only trying tells: asked beforehand (canPlayType), a headset may say no to what it reads.
const unread = new Set();
// Which films of a flight are there. Returns whether there is one.
export async function findFilm(lap, base) {
  const there = await Promise.all(FILMS[lap].map(async (file) => {
    const answer = await fetch(`${base}/${file}`, { method: 'HEAD' }).catch(() => null);
    return answer?.ok && answer.headers.get('content-type')?.startsWith('video/');
  }));
  found[lap] = FILMS[lap].filter((file, i) => there[i]);
  return found[lap].length > 0;
}
const PICTURES = 30;
// Seconds of film to be there before it starts.
const AHEAD = 6;
// Seconds a film may be there without a picture coming out of it.
const FILM_PATIENCE = 8;
export class Film {
  floors = [];
  scene = new THREE.Scene();
  exposure = 1;
  spared = 0;

  constructor(lap, base) {
    this.base = base;
    this.files = found[lap];
    this.video = Object.assign(document.createElement('video'), { muted: true, playsInline: true, preload: 'auto', crossOrigin: 'anonymous' });
    const texture = new THREE.VideoTexture(this.video);
    texture.generateMipmaps = false;
    texture.minFilter = texture.magFilter = THREE.LinearFilter;
    // At no distance: both eyes see the same, whichever way the head leans.
    this.ball = new THREE.Mesh(new THREE.IcosahedronGeometry(10, 2), new THREE.ShaderMaterial({
      uniforms: { film: { value: texture } },
      side: THREE.BackSide,
      depthTest: false,
      depthWrite: false,
      vertexShader: 'varying vec3 way;void main(){way=position;gl_Position=projectionMatrix*viewMatrix*vec4(position+cameraPosition,1.);}',
      fragmentShader: 'varying vec3 way;uniform sampler2D film;void main(){vec3 d=normalize(way);gl_FragColor=vec4(texture2D(film,vec2(.5-atan(d.y,d.x)/6.2831853,.5+asin(clamp(d.z,-1.,1.))/3.1415927)).rgb,1.);}',
    }));
    this.ball.frustumCulled = false;
    this.scene.add(this.ball);
  }

  // Where the headset knows how, it shows the film by itself, behind what is drawn here: sharper, and nothing to copy at each picture.
  lay(session, xr) {
    const front = xr.getBaseLayer();
    if (!window.XRMediaBinding || !window.XRProjectionLayer || !(front instanceof window.XRProjectionLayer) || !session.enabledFeatures?.includes('layers')) return;
    try {
      const layer = new window.XRMediaBinding(session).createEquirectLayer(this.video, { space: xr.getReferenceSpace(), layout: 'mono' });
      Object.assign(layer, { radius: 0, centralHorizontalAngle: 2 * Math.PI, upperVerticalAngle: Math.PI / 2, lowerVerticalAngle: -Math.PI / 2 });
      session.updateRenderState({ layers: [layer, front] });
      this.layer = layer;
      this.ball.visible = false;
    } catch (error) { console.warn('film', error); }
  }

  // yaw: how far the visitor has been turned. The middle of the film is ahead of the drone, to the east of the scene.
  turn(yaw) {
    if (!this.layer || yaw === this.turned) return;
    this.turned = yaw;
    const half = -(yaw + Math.PI / 2) / 2;
    this.layer.transform = new window.XRRigidTransform({}, { x: 0, y: Math.sin(half), z: 0, w: Math.cos(half) });
  }

  // Out of the headset.
  leave() {
    this.layer = this.turned = null;
    this.ball.visible = true;
  }

  get buffered() {
    const { buffered, currentTime, duration } = this.video;
    for (let i = 0; i < buffered.length; i++) if (buffered.start(i) <= currentTime + 0.1 && buffered.end(i) > currentTime) return Math.min((buffered.end(i) - currentTime) / Math.min(AHEAD, duration - currentTime - 0.1), 1);
    return 0;
  }

  get progress() { return this.buffered; }

  // The best film not known to be unreadable.
  get file() { return this.files.find((file) => !unread.has(file)); }

  open(from = 0) {
    const { video } = this;
    this.waited = 0;
    video.src = `${this.base}/${this.file}`;
    video.load();
    if (from) video.currentTime = from;
  }

  // This one cannot be read: on to the next, from the same moment. Not what the network does: it says so once the film has begun to come.
  next(why) {
    if (this.gone) return;
    console.warn('film', this.file, why);
    if (this.files.filter((file) => !unread.has(file)).length < 2) {
      this.failed = true;
      return;
    }
    const { currentTime } = this.video;
    unread.add(this.file);
    this.open(currentTime);
  }

  load() {
    this.failed = false;
    this.loading ??= new Promise((resolve) => {
      const { video } = this;
      const wait = setInterval(() => {
        if (this.gone || this.failed) this.loading = null;
        else {
          const there = this.buffered >= 1;
          if (there && video.readyState >= 3 && !video.videoWidth) this.next('no picture');
          if (there && video.readyState < 3 && (this.waited += 0.1) > FILM_PATIENCE) this.next('no picture in time');
          if (!(video.readyState >= 3 && this.buffered >= 1)) return;
        }
        clearInterval(wait);
        resolve();
      }, 100);
      video.onerror = () => {
        if (this.gone) return;
        const { code, message } = video.error ?? {};
        if (code === 2) this.failed = true;
        else this.next(`${code} ${message}`);
      };
      this.open();
    });
    return this.loading;
  }

  loadPeople() { /* they are in the film */ }

  settle() { /* nothing to choose */ }

  spare() { return false; }

  async free() {
    this.gone = true;
    this.video.pause();
    this.video.removeAttribute('src');
    this.video.load();
    this.ball.geometry.dispose();
    this.ball.material.uniforms.film.value.dispose();
    this.ball.material.dispose();
  }
}

export class Flight {
  title = 'Vol en drone';
  keys = [
    'Tournez la tête : vous voyez tout autour de vous',
    'Gâchette : pause ou reprise',
    'A : 10 secondes plus loin    B : 10 secondes en arrière',
    'Stick droit, à gauche ou à droite : tourner',
    'X : où suis-je ?    Y : ouvrir ou fermer cette aide',
    'Clic du stick droit : couper ou remettre le son',
    'Bouton Oculus de la manette droite : quitter',
  ];

  get help() {
    const { video, file } = this.film ?? {};
    return video?.videoWidth ? [...this.keys, `Film : ${video.videoWidth} points tout autour${file.endsWith('.mp4') ? '' : file.includes('-2.') ? ', format de secours' : ', ancien film'}`] : this.keys;
  }

  // From the click itself, or browsers would refuse the sound.
  constructor(app, rebuilt) {
    this.app = app;
    this.lap = rebuilt ? 'rebuilt' : 'today';
    this.pictures = filmOf(this.lap, PICTURES);
    this.loud = true;
    Object.assign(this, { held: false, ended: false, moved: true, strokes: 0, speed: 0 });
    try {
      this.motors = new Motors();
      this.score = new Score(this.motors.ctx, app.music.volume);
    } catch (error) { console.error('son du vol', error); }
    // The flight has a music of its own.
    this.musicWas = app.music.playing;
    if (this.musicWas) app.music.pause();
  }

  // What it is watched through, once in the headset. The help says which film it is: from outside, nobody can tell.
  through(film) {
    this.film = film;
    this.video = film.video;
    this.video.currentTime = 0;
  }

  seek(seconds) {
    this.video.currentTime = seconds;
    Object.assign(this, { held: false, ended: false, moved: true });
  }

  // At the end, the same button starts it again. Returns what to do with the eyes shut, if anything.
  press() {
    if (this.ended) return () => this.seek(0);
    this.held = !this.held;
    return null;
  }

  skip(way) {
    const { currentTime, duration } = this.video;
    return () => this.seek(THREE.MathUtils.clamp(currentTime + way * SKIP, 0, duration - 2));
  }

  mute() {
    this.loud = !this.loud;
  }

  get picture() {
    return this.pictures[Math.min(Math.round((this.video?.currentTime ?? 0) * PICTURES), this.pictures.length - 1)];
  }

  // awake: whether the visitor sees it. The film turns with the drone: the eyes stay where they are.
  step(dt, awake) {
    const { video } = this;
    if (awake && video.ended && !this.ended) this.ended = this.justEnded = true;
    const wanted = awake && !this.held && !this.ended;
    if (wanted && video.paused) video.play().catch((error) => { if (error.name !== 'AbortError') console.warn('film', error); });
    else if (!wanted && !video.paused) video.pause();
    // The film may have to wait for the network: so does its sound.
    this.late = wanted && (video.seeking || video.readyState < 3);
    const heard = this.loud && wanted && !this.late;
    const { x, y, z, time, climb } = this.picture;
    const [a, b, c] = this.at ?? [x, y, z];
    this.at = [x, y, z];
    const gone = wanted && !this.moved && dt > 0 ? Math.min(Math.hypot(x - a, y - b, z - c) / dt, 20) : 0;
    this.speed += (gone - this.speed) * Math.min(3 * dt, 1);
    const left = (video.duration || 0) - video.currentTime;
    this.score?.follow(this.lap, time + climb, heard && left <= MUSIC_LASTS, this.moved, left);
    if (!this.late) this.moved = false;
    this.motors?.follow(this.speed, 0.15, heard);
    const { strokes } = bellAt(this.lap, time);
    this.motors?.hearBell(x, y, z, heard);
    if (heard && strokes === this.strokes + 1) this.motors?.strike(strokes < 2 ? 0.6 : 1);
    this.strokes = strokes;
    return { x: 0, y: 0, z: 0, yaw: 0 };
  }

  where() {
    return nameAt(this.lap, this.picture.time) ?? 'Au-dessus de l’abbaye';
  }

  // Where the page goes on from.
  spot() {
    const { x, y, z, yaw } = this.picture;
    return { position: new THREE.Vector3(x, y, z), yaw };
  }

  ending() {
    return ['Le vol est terminé', ['Gâchette : revoir le vol.', 'Bouton Oculus de la manette droite : quitter.']];
  }

  close() {
    this.video?.pause();
    this.score?.close();
    this.motors?.close();
    if (this.musicWas) this.app.music.play();
  }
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
