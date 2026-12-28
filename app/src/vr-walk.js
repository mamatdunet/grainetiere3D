// The abbey rebuilt, in a headset: one walks through it at eye level, among those who live there, or flies over it. Walls stop
// the walker, as they do the monk (see monk.js); the model is one made for headsets (see headset-scene.js).
import * as THREE from 'three';
import { HeadsetScene } from './headset-scene.js';
import { fromAxes, mapTurn, MAP_PLACES, rebuiltAt } from './map-places.js';
import { Floor, toAxes } from './monk.js';
import { Steps } from './steps.js';
import { eased, Panel, Y_UP_TO_Z_UP } from './vr.js';

const EYE = 1.6;
// Metres per second, on foot then in the air, and how much the trigger adds.
const PACE = 1.7;
const FLIGHT = 4;
const MOST_BOOST = 2.4;
const RISE = 3;
const STICK_RESPONSE = 10;
const DEADZONE = 0.15;
// Turning by steps, as headsets do, is what makes the fewest people dizzy.
const TURN = Math.PI / 6;
const TURN_AT = 0.7;
const TURN_AGAIN = 0.4;
const RISE_AT = 0.4;
const ASIDE = [0, 0.3, -0.3, 0.6, -0.6, 0.9, -0.9, 1.2, -1.2, 1.45, -1.45];
const APART = 0.5;
const STRIDE = 1.4;
// Eyes shut for a moment when one is taken elsewhere, in seconds.
const BLINK = 0.22;
const HELP_TIME = 20;
const TITLE_TIME = 5;
const STORY_TIME = 25;
const NOTE_TIME = 9;
const PLACE_EVERY = 400;
const LANDING = 0.15;
const LANDING_REACH = 1.5;
// Below this share of what the headset shows in a second, twice in a row, something is given up. Not in the first seconds.
const PACE_CHECK = { every: 2500, least: 0.8, times: 2, after: 5000 };
const [TRIGGER, STICK, LOWER, UPPER] = [0, 3, 4, 5];
const START = { at: [-1.2, 9.4], to: [-3.9, 12.3] };

const NOTE = ['Abbaye reconstruite : une interprétation', ['Ce n’est pas la vraie abbaye. Église, galeries, réfectoire et aile ouest sont en grande partie supposés.', 'Meubles, usage des salles et habitants sont inventés.']];
const HELP = [
  'Stick gauche : marcher vers où vous regardez',
  'Gâchette : aller plus vite',
  'Stick droit, à gauche ou à droite : tourner',
  'Stick droit, vers le haut : s’envoler ; vers le bas : redescendre',
  'A : lieu suivant    B : lieu précédent',
  'X : où suis-je ?    Y : cette aide',
  'Clic du stick droit : musique',
  'Bouton Oculus de la manette droite : quitter',
];
// Where the buttons lead, one after the other: as one would show someone round.
const ROUND = ['entree-abbaye', 'galerie_ouest', 'jardin', 'galerie-sud', 'grand_refectoire', 'salle_saint_benoit', 'galerie-est', 'salle_capitulaire', 'galerie-nord', 'nef', 'croisee', 'abside',
  'transept_nord', 'absidioles_sud', 'clocher', 'cellier', 'hotellerie', 'cuisine', 'aile-ouest', 'cote_est'];
const STOPS = ROUND.map((name) => MAP_PLACES.rebuilt.find(({ id, link, view }) => view && (link ?? id) === name)).filter(Boolean);

const UP = new THREE.Vector3(0, 0, 1);
const ahead = new THREE.Vector3();
const aside = new THREE.Vector3();

export class HeadsetWalk {
  // music, suns; nameOf: how a place of the rebuilt abbey is called; onLeave: where the walk stopped, back on the page.
  constructor(app) {
    this.app = app;
    this.active = false;
    this.model = new HeadsetScene(app.renderer, app.suns);
    this.rig = new THREE.Group();
    this.head = new THREE.PerspectiveCamera(70, 1, 0.05, 4000);
    this.panel = new Panel();
    this.dark = new THREE.Mesh(
      new THREE.SphereGeometry(0.3, 12, 8),
      new THREE.MeshBasicMaterial({ color: 0x000000, side: THREE.BackSide, transparent: true, depthTest: false, depthWrite: false }),
    );
    // The sign stays readable while the abbey is on its way.
    this.dark.renderOrder = 9.5;
    this.head.add(this.dark);
    this.rig.add(this.head, this.panel.mesh);
    this.pressed = new Map();
    this.pace = new THREE.Vector3();
    this.stop = -1;
  }

  // Must be called from a click: the headset asks for one. The abbey is fetched once inside.
  async enter() {
    const { renderer } = this.app;
    const session = await navigator.xr.requestSession('immersive-vr');
    this.session = session;
    this.sounds ??= new Steps();
    renderer.xr.enabled = true;
    renderer.xr.setReferenceSpaceType('local');
    renderer.setAnimationLoop((now) => { if (this.active) this.frame(now); });
    // The page draws points and does without smooth edges; walls cannot, and the chip of a headset does it for next to nothing.
    const usual = renderer.setRenderTargetTextures;
    renderer.setRenderTargetTextures = (target, ...rest) => {
      target.samples = 4;
      usual.call(renderer, target, ...rest);
    };
    this.restore = () => { renderer.setRenderTargetTextures = usual; };
    try {
      await renderer.xr.setSession(session);
    } catch (error) {
      this.restore();
      renderer.setAnimationLoop(null);
      renderer.xr.enabled = false;
      session.end().catch(() => {});
      throw error;
    }
    renderer.xr.setFoveation(1);
    renderer.autoClear = true;
    this.active = true;
    this.ready = false;
    this.failed = false;
    this.opened = false;
    this.flying = false;
    this.pace.set(0, 0, 0);
    this.shut = 1;
    this.dark.material.opacity = 1;
    this.previous = performance.now();
    this.strides = 0;
    this.goal = this.place = null;
    this.head.position.set(0, 0, 0);
    this.head.quaternion.identity();
    // Where the head is, and which way it looks, comes with the first picture.
    this.drawn = false;
    this.first = new Promise((resolve) => { this.sawFirst = resolve; });
    session.addEventListener('end', () => this.left());
    this.fetch();
  }

  fetch() {
    this.failed = false;
    this.model.scene.add(this.rig);
    this.fetching = Promise.all([this.model.load(), this.floor ?? Floor.load(), this.first]).then(([, floor]) => {
      if (this.model.failed) throw new Error('casque');
      this.floor = floor;
      if (!this.model.people) this.model.loadPeople().catch((error) => console.error('habitants', error));
      this.arrive([...START.at], Math.atan2(START.to[1] - START.at[1], START.to[0] - START.at[0]));
      this.ready = true;
      this.countFrom = 0;
    }).catch((error) => {
      console.error(error);
      this.failed = true;
    });
  }

  left() {
    const { renderer } = this.app;
    renderer.setAnimationLoop(null);
    renderer.xr.enabled = false;
    renderer.autoClear = false;
    this.restore();
    this.panel.hide();
    this.active = false;
    this.session = null;
    this.app.onLeave(this.ready ? { position: this.eye(new THREE.Vector3()), yaw: this.headYaw() } : null);
  }

  eye(into) {
    return into.setFromMatrixPosition(this.head.matrixWorld);
  }

  headYaw() {
    this.head.getWorldDirection(ahead);
    return Math.atan2(ahead.y, ahead.x);
  }

  placeRig() {
    this.rig.quaternion.setFromAxisAngle(UP, this.yaw ?? 0).multiply(Y_UP_TO_Z_UP);
    this.rig.updateMatrixWorld(true);
  }

  // Around the head, wherever it is in the room.
  turn(angle) {
    const before = this.eye(new THREE.Vector3());
    this.yaw += angle;
    this.placeRig();
    const after = this.eye(new THREE.Vector3());
    this.rig.position.add(before).sub(after);
    this.rig.updateMatrixWorld(true);
  }

  // Puts the eyes over a spot of the abbey's axes, looking a given way. z: up in the air, if there is no floor there.
  arrive([u, v], bearing, z = null) {
    this.yaw ??= 0;
    this.placeRig();
    const spot = this.floorNear(u, v, z);
    this.flying = !spot;
    const [x, y] = fromAxes(...(spot ?? [u, v]));
    this.turn(bearing + mapTurn - this.headYaw());
    const eye = this.eye(new THREE.Vector3());
    this.rig.position.x += x - eye.x;
    this.rig.position.y += y - eye.y;
    this.rig.position.z = spot ? this.floor.height(...spot) + EYE : z ?? EYE;
    this.rig.updateMatrixWorld(true);
    this.pace.set(0, 0, 0);
    this.arrived = true;
  }

  floorNear(u, v, z) {
    for (let far = 0; far <= LANDING_REACH; far += 0.15) {
      for (let k = 0; k < (far ? 12 : 1); k++) {
        const spot = [u + Math.cos((k * Math.PI) / 6) * far, v + Math.sin((k * Math.PI) / 6) * far];
        if (this.floor.free(...spot) && (z === null || Math.abs(this.floor.height(...spot) + EYE - z) < 2)) return spot;
      }
    }
    return null;
  }

  go(way) {
    if (this.goal) return;
    this.stop = (this.stop + way + STOPS.length) % STOPS.length;
    this.goal = STOPS[this.stop];
  }

  // The eyes shut, then open elsewhere. Shut as well while the abbey is on its way.
  blink(dt) {
    if (this.goal && this.shut >= 1) {
      const { view: [u, v, z, bearing] } = this.goal;
      this.arrive([u, v], (bearing * Math.PI) / 180, z);
      this.name(this.goal);
      this.goal = null;
    }
    const wanted = this.goal || !this.ready ? 1 : 0;
    this.shut += THREE.MathUtils.clamp(wanted - this.shut, -dt / BLINK, dt / BLINK);
    this.dark.material.opacity = this.shut;
    this.dark.visible = this.shut > 0;
  }

  justPressed(side, index, button) {
    const key = `${side}${index}`;
    const was = this.pressed.get(key);
    this.pressed.set(key, Boolean(button?.pressed));
    return Boolean(button?.pressed) && !was;
  }

  controls(dt) {
    let [walkX, walkY, turnX, turnY, boost] = [0, 0, 0, 0, 0];
    for (const { gamepad: pad, handedness } of this.session.inputSources) {
      if (!pad) continue;
      const isLeft = handedness === 'left';
      if (isLeft) [walkX, walkY] = [pad.axes[2] ?? 0, pad.axes[3] ?? 0];
      else [turnX, turnY] = [pad.axes[2] ?? 0, pad.axes[3] ?? 0];
      boost = Math.max(boost, pad.buttons[TRIGGER]?.value ?? 0);
      const [lower, upper, click] = [LOWER, UPPER, STICK].map((index) => this.justPressed(handedness, index, pad.buttons[index]));
      if (!this.ready) {
        if ((lower || upper) && this.failed) this.fetch();
        continue;
      }
      if (lower && isLeft) this.tell();
      else if (lower) this.go(1);
      if (upper && isLeft) this.help();
      else if (upper) this.go(-1);
      if (click && !isLeft) {
        const { music } = this.app;
        if (music.playing) music.pause();
        else music.play();
      }
    }
    if (!this.ready || this.goal) return;

    if (Math.abs(turnX) < TURN_AGAIN) this.turned = false;
    else if (Math.abs(turnX) > TURN_AT && !this.turned && Math.abs(turnX) > Math.abs(turnY)) {
      this.turned = true;
      this.turn(-Math.sign(turnX) * TURN);
    }

    const wanted = new THREE.Vector3();
    if (Math.hypot(walkX, walkY) > DEADZONE) {
      this.head.getWorldDirection(ahead).setZ(0).normalize();
      aside.crossVectors(ahead, UP);
      wanted.addScaledVector(ahead, -eased(walkY)).addScaledVector(aside, eased(walkX)).clampLength(0, 1).multiplyScalar((this.flying ? FLIGHT : PACE) * (1 + boost * (MOST_BOOST - 1)));
    }
    if (Math.abs(turnY) > RISE_AT && Math.abs(turnY) > Math.abs(turnX) && (this.flying || turnY < 0)) {
      this.flying = true;
      wanted.z = -eased(turnY) * RISE * (1 + boost * (MOST_BOOST - 1));
    }
    this.pace.lerp(wanted, 1 - Math.exp(-dt * STICK_RESPONSE));
    if (this.pace.lengthSq() < 1e-4) this.pace.set(0, 0, 0);
    this.move(dt);
  }

  move(dt) {
    const eye = this.eye(new THREE.Vector3());
    let [u, v] = toAxes(eye.x, eye.y);
    const { rig, pace, floor } = this;
    if (this.flying) {
      rig.position.addScaledVector(pace, dt);
      [u, v] = toAxes(eye.x + pace.x * dt, eye.y + pace.y * dt);
      const under = floor.free(u, v) ? floor.height(u, v) : null;
      const low = (under !== null && rig.position.z > under ? under : this.model.onGround(this.model.heights, 1, 0, eye.x, eye.y)) + EYE;
      if (pace.z <= 0 && rig.position.z <= low + LANDING) {
        // On its feet again where there is a floor; elsewhere, a step above what lies there.
        if (under !== null && pace.z < 0) this.flying = false;
        rig.position.z = Math.max(rig.position.z, low);
      }
      return;
    }
    const length = Math.hypot(pace.x, pace.y) * dt;
    let gone = 0;
    if (length > 0) {
      const way = Math.atan2(pace.y, pace.x) - mapTurn;
      // Someone who leaned into a wall of the abbey must be able to come out of it.
      const stuck = !floor.free(u, v);
      for (const turned of ASIDE) {
        const far = length * Math.cos(turned);
        const next = [u + Math.cos(way + turned) * far, v + Math.sin(way + turned) * far];
        if (!stuck && (!floor.free(...next) || this.isCrowded(next, [u, v]))) continue;
        const [x, y] = fromAxes(...next);
        rig.position.x += x - eye.x;
        rig.position.y += y - eye.y;
        [u, v] = next;
        gone = far;
        break;
      }
    }
    if (floor.free(u, v)) rig.position.z += (floor.height(u, v) + EYE - rig.position.z) * (1 - Math.exp(-dt * 9));
    const before = Math.floor(this.strides * 2);
    this.strides += gone / STRIDE;
    if (Math.floor(this.strides * 2) !== before && floor.free(u, v)) this.sounds.play(floor.underfoot(u, v), Math.min(gone / dt / PACE - 1, 1));
  }

  isCrowded([u, v], [fromU, fromV]) {
    return (this.model.people?.everyone ?? []).some((one) => {
      const { x, y, z } = one.shared.lieu.value;
      if (one.b === 'hen' || Math.abs(z + EYE - this.rig.position.z) > 1) return false;
      const [a, b] = toAxes(x, y);
      const next = Math.hypot(a - u, b - v);
      return next < APART * (one.b === 'donkey' ? 1.5 : 1) && next < Math.hypot(a - fromU, b - fromV);
    });
  }

  show(kind, title, lines, seconds) {
    this.panel.show(kind, title, lines, seconds, this.head);
  }

  help() {
    if (this.panel.kind === 'help') this.panel.hide();
    else this.show('help', 'Les manettes', HELP, HELP_TIME);
  }

  tell() {
    if (this.panel.kind === 'story') {
      this.panel.hide();
      return;
    }
    const place = rebuiltAt(this.eye(new THREE.Vector3()));
    this.show('story', place ? this.app.nameOf(place) : 'Autour de l’abbaye', [NOTE[0], ...NOTE[1]], STORY_TIME);
  }

  name(place) {
    this.place = place;
    if (this.panel.kind !== 'help') this.show('title', this.app.nameOf(place), ['Reconstitution : une interprétation.'], TITLE_TIME);
  }

  // The name of a place, as one walks into it.
  watchPlace(now) {
    if (now - (this.lookedAt ?? 0) < PLACE_EVERY) return;
    this.lookedAt = now;
    const here = rebuiltAt(this.eye(new THREE.Vector3()));
    // Twice in a row, so that walking along a wall does not make the name flicker.
    if (here && here === this.seen && here !== this.place && !['note', 'story'].includes(this.panel.kind)) this.name(here);
    this.seen = here;
  }

  // What is on its way, or what went wrong.
  wait() {
    const text = this.failed ? 'L’abbaye n’a pas pu être chargée. Appuyez sur A pour réessayer.' : `Chargement : ${Math.round(100 * this.model.progress)} %`;
    if (this.panel.kind !== 'wait') this.show('wait', 'L’abbaye reconstruite', [text], Infinity);
    else if (text !== this.waiting) this.panel.write('L’abbaye reconstruite', [text]);
    this.waiting = text;
  }

  keepUp(now) {
    if (now < this.openedAt + PACE_CHECK.after) return;
    if (!this.countFrom) Object.assign(this, { countFrom: now, count: 0 });
    this.count += 1;
    if (now - this.countFrom < PACE_CHECK.every) return;
    this.rate = (this.count * 1000) / (now - this.countFrom);
    this.slow = this.rate < (this.session.frameRate || 72) * PACE_CHECK.least ? this.slow + 1 : 0;
    if (this.slow >= PACE_CHECK.times) {
      this.slow = 0;
      this.model.spare();
    }
    this.countFrom = 0;
  }

  frame(now) {
    const { renderer } = this.app;
    const dt = Math.min((now - this.previous) / 1000, 0.1);
    this.previous = now;
    this.placeRig();
    if (this.drawn) this.controls(dt);
    this.panel.tick(dt);
    this.blink(dt);
    if (!this.ready) {
      if (this.drawn) this.wait();
    } else {
      if (!this.opened) {
        this.opened = true;
        this.openedAt = now;
        this.slow = 0;
        this.show('note', NOTE[0], [...NOTE[1], 'Bouton Y : les commandes des manettes.'], NOTE_TIME);
      }
      this.watchPlace(now);
      this.model.settle(now, dt, this.head, this.arrived);
      this.arrived = false;
      this.keepUp(now);
    }
    renderer.render(this.model.scene, this.head);
    this.drawn = true;
    this.sawFirst();
  }
}
