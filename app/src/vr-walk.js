// The abbey in a headset, as it stands or rebuilt: one walks through it at eye level, or flies over it. Walls stop the walker, as they do
// the monk (see monk.js); the models are made for headsets (see headset-scene.js). A drone or a guide may lead instead (see vr-rides.js), or one goes
// on foot as a monk, and talks with those one meets (see vr-monk.js).
import * as THREE from 'three';
import { HeadsetScene } from './headset-scene.js';
import { toAxes } from './floor.js';
import { fromAxes, mapTurn, MAP_PLACES, placeAt } from './map-places.js';
import { Steps } from './steps.js';
import tourPlan from './tour.json';
import { eased, Panel, Y_UP_TO_Z_UP } from './vr.js';
import { Film, Flight, Guided } from './vr-rides.js';

const EYE = 1.6;
// Metres per second, on foot then in the air, and how much the trigger adds.
const PACE = 1.7;
const FLIGHT = 4;
const MOST_BOOST = 2.4;
const RISE = 3;
const STICK_RESPONSE = 10;
const DEADZONE = 0.15;
// Radians per second, the stick pushed all the way.
const TURNING = Math.PI / 2;
const RISE_AT = 0.4;
const ASIDE = [0, 0.3, -0.3, 0.6, -0.6, 0.9, -0.9, 1.2, -1.2, 1.45, -1.45];
const APART = 0.5;
const STRIDE = 1.4;
// Eyes shut for a moment when one is taken elsewhere, in seconds.
const BLINK = 0.22;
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

const NOTES = {
  rebuilt: ['Abbaye reconstruite : une interprétation', ['Ce n’est pas la vraie abbaye. Église, galeries, réfectoire et aile ouest sont en grande partie supposés.', 'Meubles, usage des salles et habitants sont inventés.']],
  today: ['L’abbaye d’aujourd’hui', ['Les vestiges, relevés au laser. Le modèle est allégé pour le casque : de près, la pierre est redessinée.']],
};
const HELP = [
  'Stick gauche : marcher vers où vous regardez',
  'Gâchette : aller plus vite',
  'Stick droit, à gauche ou à droite : tourner',
  'Stick droit, vers le haut : s’envoler ; vers le bas : redescendre',
  'A : lieu suivant    B : lieu précédent',
  'X : où suis-je ?    Y : ouvrir ou fermer cette aide',
  'Clic du stick droit : musique',
  'Bouton Oculus de la manette droite : quitter',
];
// Where the buttons lead, one after the other: as one would show someone round.
const ROUND = {
  rebuilt: ['entree-abbaye', 'galerie_ouest', 'jardin', 'galerie-sud', 'grand_refectoire', 'salle_saint_benoit', 'galerie-est', 'salle-de-jour', 'salle_capitulaire', 'sacristie',
    'galerie-nord', 'nef', 'croisee', 'abside', 'transept_nord', 'absidioles_sud', 'clocher', 'dortoir', 'bibliotheque', 'galerie_etage', 'grenier', 'grande-salle', 'chambre-abbe',
    'tour_abbe', 'tour_sommet', 'cuisine', 'hotellerie', 'cellier', 'aile-ouest', 'cote_est'],
  today: ['cloitre', 'salle_capitulaire', 'passage_champs', 'refectoire_moines', 'salle_saint_benoit', 'grand_refectoire', 'boutique', 'galerie_ouest', 'galerie_etage', 'ancienne_cuisine', 'tour_garde', 'tour_abbe',
    'tour_sommet', 'mur_ouest', 'nef', 'croisee', 'abside', 'transept_nord', 'absidioles_sud', 'cote_est', 'tour_defense'],
};
// Without a view of its own, a place opens where the tour begins it.
function viewOf({ id, view }) {
  if (view) return view;
  const { ground, chain, from } = tourPlan.places.find((place) => place.id === id);
  const [x, y, z, yaw] = tourPlan.chains[ground ?? chain][from];
  return [...toAxes(x, y), z, THREE.MathUtils.radToDeg(yaw - mapTurn)];
}
const stopsOf = (abbey) => ROUND[abbey].map((name) => MAP_PLACES[abbey].find(({ id, link, view }) => (view || abbey === 'today') && (link ?? id) === name)).filter(Boolean)
  .map((place) => ({ place, view: viewOf(place) }));

// Which button opens the list of buttons: always in the lower right corner of what one sees.
const BADGE = { at: [0.48, -0.46, -1], wide: 0.17 };
class Badge {
  constructor() {
    this.canvas = Object.assign(document.createElement('canvas'), { width: 256, height: 96 });
    this.texture = new THREE.CanvasTexture(this.canvas);
    this.texture.colorSpace = THREE.SRGBColorSpace;
    this.mesh = new THREE.Mesh(
      new THREE.PlaneGeometry(BADGE.wide, (BADGE.wide * 96) / 256),
      new THREE.MeshBasicMaterial({ map: this.texture, transparent: true, depthTest: false, depthWrite: false }),
    );
    this.mesh.renderOrder = 11;
    this.mesh.position.set(...BADGE.at);
    this.mesh.lookAt(0, 0, 0);
  }

  say(text) {
    if (text === this.text) return;
    this.text = text;
    const context = this.canvas.getContext('2d');
    context.clearRect(0, 0, 256, 96);
    context.fillStyle = 'rgba(13, 12, 10, 0.72)';
    context.beginPath();
    context.roundRect(0, 0, 256, 96, 48);
    context.fill();
    context.fillStyle = '#f8f5ef';
    context.beginPath();
    context.arc(48, 48, 36, 0, 2 * Math.PI);
    context.fill();
    context.textBaseline = 'middle';
    context.font = '38px Lato, "Helvetica Neue", sans-serif';
    context.fillText(text, 100, 51, 140);
    context.fillStyle = '#17140f';
    context.textAlign = 'center';
    context.font = '700 50px Lato, "Helvetica Neue", sans-serif';
    context.fillText('Y', 48, 52);
    context.textAlign = 'start';
    this.texture.needsUpdate = true;
  }
}

const UP = new THREE.Vector3(0, 0, 1);
const ahead = new THREE.Vector3();
const aside = new THREE.Vector3();

export class HeadsetWalk {
  // music, voice, suns; textOf: what is said of a place, its title first; onLeave: which abbey it was and where one stopped, back on the page.
  constructor(app) {
    this.app = app;
    this.active = false;
    this.rig = new THREE.Group();
    this.head = new THREE.PerspectiveCamera(70, 1, 0.05, 4000);
    this.panel = new Panel();
    this.dark = new THREE.Mesh(
      new THREE.SphereGeometry(0.3, 12, 8),
      new THREE.MeshBasicMaterial({ color: 0x000000, side: THREE.BackSide, transparent: true, depthTest: false, depthWrite: false }),
    );
    // The sign stays readable while the abbey is on its way.
    this.dark.renderOrder = 9.5;
    this.badge = new Badge();
    this.head.add(this.dark, this.badge.mesh);
    this.rig.add(this.head, this.panel.mesh);
    this.pressed = new Map();
    this.pace = new THREE.Vector3();
    this.turnRate = 0;
    this.aim = new THREE.Matrix4();
  }

  // Must be called from a click: the headset asks for one. The abbey is fetched once inside. abbey: 'today' or 'rebuilt'; led: by a
  // 'drone', a 'guide', or nobody; as a 'monk', one walks and talks.
  async enter(abbey = 'rebuilt', led = null) {
    const { renderer } = this.app;
    const ride = led === 'drone' ? new Flight(this.app, abbey === 'rebuilt') : led === 'guide' ? new Guided(this.app) : null;
    this.monk = led === 'monk' ? new this.app.HeadsetMonk({ arrive: (spot, bearing, z) => { this.goal ??= () => this.arrive(spot, bearing, z === undefined ? null : z + EYE); } }) : null;
    try {
      await this.open(led === 'drone');
    } catch (error) {
      ride?.close();
      this.monk?.close();
      throw error;
    }
    const seen = led === 'drone' ? `film-${abbey}` : abbey;
    this.abbey = abbey;
    if (seen !== this.seen) {
      const old = this.model;
      if (old) {
        old.scene.remove(this.rig);
        this.cleared = old.free().catch((error) => console.error(error));
      }
      this.model = led === 'drone' ? new Film(abbey, this.app.films) : new HeadsetScene(renderer, this.app.suns, abbey === 'rebuilt');
      this.seen = seen;
      this.stops = stopsOf(abbey);
    }
    this.ride = ride;
    this.stop = -1;
    this.active = true;
    this.fetch();
  }

  // A film is all in the distance: it can do with more pixels, as nothing else has to be drawn.
  async open(film) {
    const { renderer } = this.app;
    const session = await navigator.xr.requestSession('immersive-vr', film ? { optionalFeatures: ['layers'] } : {});
    this.session = session;
    this.sounds ??= new Steps();
    renderer.xr.enabled = true;
    renderer.xr.setReferenceSpaceType('local');
    renderer.xr.setFramebufferScaleFactor(film ? 1.25 : 1);
    renderer.setAnimationLoop((now) => { if (this.active) this.frame(now); });
    // The page draws points and does without smooth edges; walls cannot, and the chip of a headset does it for next to nothing.
    const usual = renderer.setRenderTargetTextures;
    renderer.setRenderTargetTextures = (target, ...rest) => {
      target.samples = 4;
      usual.call(renderer, target, ...rest);
    };
    // What the headset shows by itself lies behind: nothing must cover it.
    const clear = [renderer.getClearColor(new THREE.Color()), renderer.getClearAlpha()];
    if (film) renderer.setClearColor(0, 0);
    this.restore = () => {
      renderer.setRenderTargetTextures = usual;
      renderer.setClearColor(...clear);
    };
    try {
      await renderer.xr.setSession(session);
    } catch (error) {
      this.restore();
      renderer.setAnimationLoop(null);
      renderer.xr.enabled = false;
      session.end().catch(() => {});
      throw error;
    }
    renderer.xr.setFoveation(film ? 0 : 1);
    renderer.autoClear = true;
    this.ready = false;
    this.failed = false;
    this.opened = false;
    this.flying = false;
    this.pace.set(0, 0, 0);
    this.shut = 1;
    this.dark.material.opacity = 1;
    this.previous = performance.now();
    this.strides = 0;
    this.turnRate = 0;
    this.goal = this.place = null;
    this.head.position.set(0, 0, 0);
    this.head.quaternion.identity();
    // Where the head is, and which way it looks, comes with the first picture.
    this.drawn = false;
    this.first = new Promise((resolve) => { this.sawFirst = resolve; });
    session.addEventListener('end', () => this.left());
  }

  fetch() {
    this.failed = false;
    const { model } = this;
    model.scene.add(this.rig);
    if (this.monk) {
      this.head.add(this.monk.tag.mesh);
      this.rig.add(this.monk.board.mesh, this.monk.dot, this.monk.beam);
    }
    this.fetching = Promise.all([Promise.resolve(this.cleared).then(() => model.load()), this.first]).then(() => {
      if (model.failed) throw new Error(model.file);
      if (!this.active || model !== this.model) return;
      model.adapting = this.ride?.adapting ?? 1.6;
      this.floor = model.floors[0];
      model.loadPeople();
      this.ride?.through?.(model);
      model.lay?.(this.session, this.app.renderer.xr);
      if (this.ride) this.board();
      else this.arrive([...START.at], Math.atan2(START.to[1] - START.at[1], START.to[0] - START.at[0]));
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
    this.model.leave?.();
    this.session = null;
    this.ride?.close();
    this.monk?.close();
    this.monk = null;
    this.app.onLeave(this.abbey, this.ready ? this.ride?.spot?.() ?? { position: this.eye(new THREE.Vector3()), yaw: this.headYaw() } : null);
    this.ride = null;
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

  // The highest floor one can come down to from there.
  floorUnder(u, v, eye) {
    let best = null;
    for (const floor of this.model.floors) for (const height of floor.heights(u, v)) if (height < eye && !(best?.height > height)) best = { floor, height };
    return best;
  }

  // Chooses the storey as well.
  floorNear(u, v, z) {
    for (let far = 0; far <= LANDING_REACH; far += 0.15) {
      for (let k = 0; k < (far ? 12 : 1); k++) {
        const spot = [u + Math.cos((k * Math.PI) / 6) * far, v + Math.sin((k * Math.PI) / 6) * far];
        for (const floor of this.model.floors) {
          const heights = floor.heights(...spot).filter((height) => z === null || Math.abs(height + EYE - z) < 2);
          if (!heights.length) continue;
          this.floor = floor;
          return [...spot, z === null ? heights[0] : heights.reduce((a, b) => (Math.abs(b + EYE - z) < Math.abs(a + EYE - z) ? b : a))];
        }
      }
    }
    return null;
  }

  go(way) {
    if (this.goal) return;
    this.stop = this.stop < 0 && way < 0 ? this.stops.length - 1 : (this.stop + way + this.stops.length) % this.stops.length;
    const { place, view: [u, v, z, bearing] } = this.stops[this.stop];
    this.goal = () => {
      this.arrive([u, v], (bearing * Math.PI) / 180, z);
      this.name(place);
    };
  }

  // Led by the drone or by the guide: the eyes are where they were when it began, whether one stands or sits.
  board() {
    this.yaw ??= 0;
    this.placeRig();
    this.seat = this.head.position.clone();
    const { yaw } = this.ride.step(0, false);
    this.turned = yaw - (this.headYaw() - this.yaw);
    this.ledYaw = yaw;
    this.carry(0, false);
    this.arrived = true;
  }

  carry(dt, awake) {
    const { x, y, z, yaw } = this.ride.step(dt, awake);
    this.turned += this.turnRate * dt;
    this.yaw = this.turned + yaw - this.ledYaw;
    this.placeRig();
    this.model.turn?.(this.yaw);
    this.rig.position.set(x, y, z).sub(aside.copy(this.seat).applyQuaternion(this.rig.quaternion));
    this.rig.updateMatrixWorld(true);
    const { ride } = this;
    if (ride.leap) {
      this.leap(ride.leap);
      ride.leap = null;
    }
    if (ride.justEnded) {
      ride.justEnded = false;
      this.show('note', ...ride.ending(), Infinity);
    }
    // The guide names each place as one gets there.
    if (ride.arrivedAt && awake) {
      this.name(MAP_PLACES.today.find(({ id }) => id === ride.arrivedAt) ?? { id: ride.arrivedAt });
      ride.arrivedAt = null;
    }
  }

  leap(then) {
    if (!then || this.goal) return;
    this.goal = () => {
      then();
      if (this.panel.kind === 'note') this.panel.hide();
      this.board();
    };
  }

  // The eyes shut, then open elsewhere. Shut as well while the abbey is on its way.
  blink(dt) {
    if (this.goal && this.shut >= 1) {
      const { goal } = this;
      this.goal = null;
      goal();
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
      const { monk } = this;
      if (isLeft) [walkX, walkY] = [pad.axes[2] ?? 0, pad.axes[3] ?? 0];
      else [turnX, turnY] = [pad.axes[2] ?? 0, pad.axes[3] ?? 0];
      if (isLeft || !monk) boost = Math.max(boost, pad.buttons[TRIGGER]?.value ?? 0);
      const [lower, upper, click] = [LOWER, UPPER, STICK].map((index) => this.justPressed(handedness, index, pad.buttons[index]));
      if (!this.ready) {
        if ((lower || upper) && this.failed) this.fetch();
        continue;
      }
      const { ride } = this;
      const trigger = this.justPressed(handedness, TRIGGER, pad.buttons[TRIGGER]);
      if (monk && !isLeft && !this.goal) {
        if (lower || trigger) monk.press();
        if (upper) monk.leave();
      }
      if (lower && isLeft) this.tell();
      else if (lower && !monk) ride ? this.leap(ride.skip(1)) : this.go(1);
      if (upper && isLeft) this.help();
      else if (upper && !monk) ride ? this.leap(ride.skip(-1)) : this.go(-1);
      if (trigger && ride) this.hold();
      if (click && !isLeft && ride?.mute) ride.mute();
      else if (click && !isLeft) {
        const { music } = this.app;
        if (music.playing) music.pause();
        else music.play();
      }
    }
    if (!this.ready || this.goal) return;

    // Up and down share the stick: only a push that is mostly sideways turns.
    const sideways = Math.abs(turnX) > Math.abs(turnY) ? eased(turnX) : 0;
    this.turnRate += (-sideways * TURNING - this.turnRate) * (1 - Math.exp(-dt * STICK_RESPONSE));
    if (Math.abs(this.turnRate) < 1e-3) this.turnRate = 0;
    if (this.ride) return;
    if (this.turnRate) this.turn(this.turnRate * dt);

    const push = Math.hypot(walkX, walkY);
    this.monk?.choose(Math.abs(turnY) > Math.abs(turnX) ? turnY : 0);
    const wanted = new THREE.Vector3();
    if (push > DEADZONE && (this.monk?.mayWalk(push) ?? true)) {
      this.head.getWorldDirection(ahead).setZ(0).normalize();
      aside.crossVectors(ahead, UP);
      wanted.addScaledVector(ahead, -eased(walkY)).addScaledVector(aside, eased(walkX)).clampLength(0, 1).multiplyScalar((this.flying ? FLIGHT : PACE) * (1 + boost * (MOST_BOOST - 1)));
    }
    if (!this.monk && Math.abs(turnY) > RISE_AT && Math.abs(turnY) > Math.abs(turnX) && (this.flying || turnY < 0)) {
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
    const { rig, pace } = this;
    if (this.flying) {
      rig.position.addScaledVector(pace, dt);
      [u, v] = toAxes(eye.x + pace.x * dt, eye.y + pace.y * dt);
      const { floor, height } = this.floorUnder(u, v, eye.z) ?? {};
      const low = (floor ? height : this.model.onGround(this.model.heights, 1, 0, eye.x, eye.y)) + EYE;
      if (pace.z <= 0 && rig.position.z <= low + LANDING) {
        // On its feet again where there is a floor; elsewhere, a step above what lies there.
        if (floor && pace.z < 0) Object.assign(this, { flying: false, floor });
        rig.position.z = Math.max(rig.position.z, low);
      }
      return;
    }
    const { floor } = this;
    const feet = rig.position.z - EYE;
    const length = Math.hypot(pace.x, pace.y) * dt;
    let gone = 0;
    if (length > 0) {
      const way = Math.atan2(pace.y, pace.x) - mapTurn;
      // Someone who leaned into a wall of the abbey must be able to come out of it.
      const stuck = !floor.free(u, v, feet);
      for (const turned of ASIDE) {
        const far = length * Math.cos(turned);
        const next = [u + Math.cos(way + turned) * far, v + Math.sin(way + turned) * far];
        if (!stuck && (!floor.free(...next, feet) || this.isCrowded(next, [u, v]))) continue;
        const [x, y] = fromAxes(...next);
        rig.position.x += x - eye.x;
        rig.position.y += y - eye.y;
        [u, v] = next;
        gone = far;
        break;
      }
    }
    if (floor.free(u, v, feet)) rig.position.z += (floor.height(u, v, feet) + EYE - rig.position.z) * (1 - Math.exp(-dt * 9));
    const before = Math.floor(this.strides * 2);
    this.strides += gone / STRIDE;
    if (Math.floor(this.strides * 2) !== before && floor.free(u, v, feet)) this.sounds.play(floor.underfoot(u, v, feet), Math.min(gone / dt / PACE - 1, 1));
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
    else this.show('help', 'Les manettes', (this.ride ?? this.monk)?.help ?? HELP, Infinity);
  }

  // What the monk needs to know of who walks for him.
  accompany(dt) {
    const eye = this.eye(new THREE.Vector3());
    const spot = toAxes(eye.x, eye.y);
    this.monk.people = this.model.people;
    this.monk.floor = this.floor;
    const gone = this.pace.length() * dt;
    this.monk.follow(dt, { eye, yaw: this.headYaw(), feet: this.rig.position.z - EYE, spot, gone, strides: this.strides, hand: this.hand(), head: this.head });
    if (this.monk.talk && this.panel.kind) this.panel.hide();
  }

  // Where the right controller points from.
  hand() {
    const { xr } = this.app.renderer;
    const source = [...this.session.inputSources].find(({ handedness, targetRaySpace }) => handedness === 'right' && targetRaySpace);
    const pose = source && xr.getFrame()?.getPose(source.targetRaySpace, xr.getReferenceSpace());
    return pose ? this.aim.fromArray(pose.transform.matrix).premultiply(this.rig.matrixWorld) : null;
  }

  // Pause, or on again; at the end, from the beginning.
  hold() {
    const { ride } = this;
    this.leap(ride.press());
    if (ride.held) this.show('note', 'En pause', ['Gâchette : reprendre.'], Infinity);
    else if (this.panel.kind === 'note') this.panel.hide();
  }

  tell() {
    if (this.panel.kind === 'story') {
      this.panel.hide();
      return;
    }
    const place = this.ride ? this.ride.stop : this.here();
    const [title, , ...told] = place ? this.app.textOf(place, this.abbey) : [this.ride?.where?.() ?? 'Autour de l’abbaye'];
    const [note, lines] = NOTES[this.abbey];
    this.show('story', title, this.abbey === 'today' && told.length ? told : [note, ...lines], STORY_TIME);
  }

  here() {
    return placeAt(MAP_PLACES[this.abbey], this.eye(new THREE.Vector3()));
  }

  name(place) {
    this.place = place;
    if (this.panel.kind === 'help') return;
    const [title, role] = this.app.textOf(place, this.abbey);
    this.show('title', title, [this.abbey === 'today' ? role : 'Reconstitution : une interprétation.'], TITLE_TIME);
  }

  // The name of a place, as one walks into it.
  watchPlace(now) {
    if (now - (this.lookedAt ?? 0) < PLACE_EVERY) return;
    this.lookedAt = now;
    const here = this.here();
    // Twice in a row, so that walking along a wall does not make the name flicker.
    if (here && here === this.glimpsed && here !== this.place && !['note', 'story'].includes(this.panel.kind)) this.name(here);
    this.glimpsed = here;
  }

  // What is on its way, or what went wrong.
  wait() {
    const text = this.failed ? 'L’abbaye n’a pas pu être chargée. Appuyez sur A pour réessayer.' : `Chargement : ${Math.round(100 * this.model.progress)} %`;
    const title = this.ride?.title ?? (this.abbey === 'today' ? 'L’abbaye d’aujourd’hui' : 'L’abbaye reconstruite');
    if (this.panel.kind !== 'wait') this.show('wait', title, [text], Infinity);
    else if (text !== this.waiting) this.panel.write(title, [text]);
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
    if (this.ready && this.ride) this.carry(dt, this.session.visibilityState === 'visible' && this.shut < 1 && !this.goal);
    this.panel.tick(dt);
    this.badge.say(this.panel.kind === 'help' ? 'fermer' : 'aide');
    this.blink(dt);
    if (!this.ready) {
      if (this.drawn) this.wait();
    } else {
      if (!this.opened) {
        this.opened = true;
        this.openedAt = now;
        this.slow = 0;
        if (this.ride?.where) this.show('note', this.ride.title, ['Regardez où vous voulez, tout autour de vous. Assis, c’est plus confortable.', 'Gâchette : pause.    Bouton Y : les commandes.'], NOTE_TIME);
        else if (!this.ride) this.show('note', NOTES[this.abbey][0], [...NOTES[this.abbey][1], this.monk ? 'Approchez-vous des habitants pour leur parler. Bouton Y : les commandes.' : 'Bouton Y : les commandes des manettes.'], NOTE_TIME);
      }
      if (this.monk) this.accompany(dt);
      if (!this.ride && !this.monk?.talk) this.watchPlace(now);
      this.model.settle(now, dt, this.head, this.arrived, this.ride?.soon?.() ?? null);
      this.arrived = false;
      this.keepUp(now);
      // The film waits for the network.
      const late = Boolean(this.ride?.late);
      if (!late) this.lateFrom = now;
      if (now - this.lateFrom > 1500 && !this.panel.kind) this.show('late', 'Un instant…', ['Le film arrive.'], Infinity);
      else if (!late && this.panel.kind === 'late') this.panel.hide();
    }
    renderer.render(this.model.scene, this.head);
    this.drawn = true;
    this.sawFirst();
  }
}
