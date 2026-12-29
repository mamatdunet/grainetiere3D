// In the skin of a monk, in a headset: the walk of monk.js, whose words, voices and manners these are, but led by the controllers of
// vr-walk.js. What is said is read on a panel below the face of whoever speaks, and answers are pointed at, or chosen with the stick.
import * as THREE from 'three';
import { Monk, PEOPLE } from './monk.js';

const PANEL = { width: 1024, height: 860, metres: 1.15, distance: 1.25, drop: 0.62, tilt: 0.42 };
const FONT = 'Lato, "Helvetica Neue", sans-serif';
const [LEAST_ROW, LINE] = [68, 42];
// How far the left stick is pushed for the visitor to walk off, once someone is speaking.
const WALKS_OFF = 0.6;
const PICK_AT = 0.6;

const part = (id) => document.getElementById(`monk-${id}`);

// Cuts a text in lines that fit.
function rowsOf(context, text, width) {
  const rows = [];
  let row = '';
  for (const word of text.split(' ')) {
    if (row && context.measureText(`${row} ${word}`).width > width) {
      rows.push(row);
      row = word;
    } else row = row ? `${row} ${word}` : word;
  }
  if (row) rows.push(row);
  return rows;
}

function sheet(width, height, metres, order) {
  const canvas = Object.assign(document.createElement('canvas'), { width, height });
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(metres, (metres * height) / width), new THREE.MeshBasicMaterial({ map: texture, transparent: true, depthTest: false, depthWrite: false }));
  mesh.renderOrder = order;
  mesh.visible = false;
  return { canvas, texture, mesh, context: canvas.getContext('2d') };
}

export class HeadsetMonk extends Monk {
  // From the click itself, for the voices. arrive: takes the visitor to a spot of the abbey's axes, eyes shut on the way.
  constructor({ arrive }) {
    super({
      camera: { position: new THREE.Vector3(), fov: 70 }, look: { yaw: 0, pitch: 0 }, applyLook() {}, crowd: () => this.people, steady: () => true, onSpeaking() {}, isTouch: true, silentSteps: true,
    });
    this.arrive = arrive;
    this.people = null;
    this.chosen = 0;
    this.next = -1;
    this.unlock();
    this.board = sheet(PANEL.width, PANEL.height, PANEL.metres, 10.5);
    // What the button does now, below what one looks at.
    this.tag = sheet(900, 92, 0.62, 11);
    this.tag.mesh.position.set(0, -0.33, -1);
    this.dot = new THREE.Mesh(new THREE.CircleGeometry(0.008, 16), new THREE.MeshBasicMaterial({ color: 0xffe2a8, transparent: true, depthTest: false }));
    this.dot.renderOrder = 12;
    this.beam = new THREE.Line(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(6), 3)), new THREE.LineBasicMaterial({ color: 0xffe2a8, transparent: true, opacity: 0.6, depthTest: false }));
    this.beam.renderOrder = 12;
    this.beam.frustumCulled = false;
    this.dot.visible = this.beam.visible = false;
    this.ray = new THREE.Raycaster();
  }

  help = [
    'Stick gauche : marcher    Gâchette gauche : presser le pas',
    'Stick droit, à gauche ou à droite : tourner',
    'A ou gâchette droite, devant quelqu’un : lui parler',
    'Pour répondre : visez une phrase avec la manette droite, puis gâchette. Ou stick droit de haut en bas, puis A',
    'B : prendre congé, ou aller trouver quelqu’un d’autre',
    'X : où suis-je ?    Y : ouvrir ou fermer cette aide',
    'Clic du stick droit : musique',
    'Bouton Oculus de la manette droite : quitter',
  ];

  // Nothing turns the head of who wears the headset.
  turn() {}

  // Called by goTo, in monk.js.
  standAt([u, v], [tu, tv], pitch, z) {
    this.arrive([u, v], Math.atan2(tv - v, tu - u), z);
  }

  // The button of the right hand: speaks to whoever is there, then says what is chosen.
  press() {
    if (!this.talk) {
      this.chosen = 0;
      this.speakTo();
      this.placed = false;
      return;
    }
    part('choices').children[this.chosen]?.click();
  }

  // The other one: takes leave, or goes to the next of those who have something to say.
  leave() {
    if (this.talk) this.farewell();
    // They come after the walls: as soon as they are there.
    else if (!this.people?.embodied) this.asked = true;
    else {
      this.next = (this.next + 1) % PEOPLE.length;
      this.gesture = null;
      part('gesture').hidden = true;
      this.goTo(PEOPLE[this.next]);
    }
  }

  // The stick chooses once each time it is pushed.
  choose(push) {
    const way = Math.abs(push) > PICK_AT ? Math.sign(push) : 0;
    if (way && way !== this.pushed && this.talk) {
      const count = part('choices').children.length;
      this.chosen = (this.chosen + way + count) % count;
    }
    this.pushed = way;
  }

  // walk: how far the stick is pushed. Returns whether the visitor may walk.
  mayWalk(walk) {
    if (!this.talk) return true;
    if (walk < WALKS_OFF) return false;
    this.walkOff();
    return true;
  }

  // Once the visitor has moved. feet: the height of the floor; gone: metres since the last picture; hand: where the right controller is
  // and what it points at, if it is held.
  follow(dt, { eye, yaw, feet, spot, gone, strides, hand, head }) {
    this.camera.position.copy(eye);
    this.look.yaw = yaw;
    const elsewhere = !this.begun || Math.hypot(spot[0] - this.u, spot[1] - this.v) >= 1;
    this.begun = true;
    [this.u, this.v] = spot;
    this.z = feet;
    this.strides = strides;
    this.going += (Math.min(gone / Math.max(dt, 1e-3) / 1.5, 1) - this.going) * (1 - Math.exp(-dt * 8));
    // The body follows the eyes, not at once: one may look aside.
    const lag = Math.atan2(Math.sin(yaw - this.facing), Math.cos(yaw - this.facing));
    if (elsewhere) this.facing = yaw;
    else if (Math.abs(lag) > 1 || this.going > 0.2) this.facing += lag * (1 - Math.exp(-dt * 6));
    if (this.people && !this.people.embodied) this.people.embody(true);
    else if (this.people && this.asked) {
      // One picture later, everyone is in their place.
      this.asked = false;
      this.leave();
    }
    this.wear();
    this.mingle(dt);
    this.showTag();
    this.showBoard(head);
    this.point(hand);
  }

  showTag() {
    const { mesh, context, canvas, texture } = this.tag;
    const near = !this.talk && this.near;
    mesh.visible = Boolean(near) && part('gesture').hidden;
    const text = near ? `A : parler à ${part('talk-name').textContent}` : '';
    if (!text || text === this.tag.text) return;
    this.tag.text = text;
    context.clearRect(0, 0, canvas.width, canvas.height);
    context.font = `40px ${FONT}`;
    const width = Math.min(context.measureText(text).width + 80, canvas.width);
    context.fillStyle = 'rgba(13, 12, 10, 0.8)';
    context.beginPath();
    context.roundRect((canvas.width - width) / 2, 0, width, canvas.height, 46);
    context.fill();
    context.fillStyle = '#f8f5ef';
    context.textAlign = 'center';
    context.textBaseline = 'middle';
    context.fillText(text, canvas.width / 2, canvas.height / 2 + 2, canvas.width - 60);
    texture.needsUpdate = true;
  }

  // Name, words, and what can be said back; or what someone who does not speak does.
  showBoard(head) {
    const { mesh } = this.board;
    const nods = !this.talk && !part('gesture').hidden;
    mesh.visible = Boolean(this.talk) || nods;
    if (!mesh.visible) {
      this.written = null;
      this.placed = false;
      return;
    }
    const options = this.talk ? [...part('choices').children] : [];
    this.chosen = Math.min(this.chosen, Math.max(options.length - 1, 0));
    const says = this.talk ? { name: part('name').textContent, role: part('role').textContent, line: part('line').textContent } : { name: '', role: '', line: part('gesture').textContent };
    const texts = options.map((button) => ({ text: button.lastChild.textContent.trim(), asked: button.classList.contains('asked') }));
    const state = JSON.stringify([says, texts, this.chosen]);
    if (state !== this.written) {
      this.written = state;
      this.write(says, texts);
    }
    if (this.placed) return;
    // Low, below the face of the one who speaks, turned up towards the eyes. It stays there.
    this.placed = true;
    const one = (this.talk ?? this.gesture)?.one.shared.lieu.value;
    const way = one ? Math.atan2(one.y - this.camera.position.y, one.x - this.camera.position.x) - this.look.yaw : 0;
    const ahead = new THREE.Vector3(0, 0, -1).applyQuaternion(head.quaternion).setY(0).normalize().applyAxisAngle(new THREE.Vector3(0, 1, 0), way);
    mesh.position.copy(head.position).addScaledVector(ahead, PANEL.distance);
    mesh.position.y -= PANEL.drop;
    mesh.rotation.set(-PANEL.tilt, Math.atan2(-ahead.x, -ahead.z), 0, 'YXZ');
  }

  write({ name, role, line }, options) {
    const { context, canvas, texture } = this.board;
    const inner = canvas.width - 112;
    context.textAlign = 'start';
    context.textBaseline = 'alphabetic';
    context.font = `36px ${FONT}`;
    const said = rowsOf(context, line, inner);
    context.font = `32px ${FONT}`;
    let y = (name ? 142 : 40) + said.length * 48;
    this.rows = options.map(({ text, asked }) => {
      const lines = rowsOf(context, text, inner - 24);
      const row = { from: y, to: y + Math.max(LEAST_ROW, lines.length * LINE + 26), lines, asked };
      y = row.to + 8;
      return row;
    });
    context.clearRect(0, 0, canvas.width, canvas.height);
    context.fillStyle = 'rgba(13, 12, 10, 0.88)';
    context.beginPath();
    context.roundRect(0, 0, canvas.width, Math.min(y + 24, canvas.height), 28);
    context.fill();
    if (name) {
      context.fillStyle = '#f8f5ef';
      context.font = '400 46px Marcellus, Georgia, serif';
      context.fillText(name, 56, 66);
      const after = context.measureText(name).width + 76;
      context.fillStyle = '#a99d88';
      context.font = `28px ${FONT}`;
      context.fillText(role, after, 64, canvas.width - after - 48);
    }
    context.fillStyle = '#f2e6cf';
    context.font = `36px ${FONT}`;
    said.forEach((row, k) => context.fillText(row, 56, (name ? 128 : 74) + k * 48));
    context.font = `32px ${FONT}`;
    this.rows.forEach(({ from, to, lines, asked }, k) => {
      context.fillStyle = k === this.chosen ? '#d9b26a' : 'rgba(255, 255, 255, 0.08)';
      context.beginPath();
      context.roundRect(40, from, canvas.width - 80, to - from, 16);
      context.fill();
      context.fillStyle = k === this.chosen ? '#17140f' : asked ? '#948a79' : '#f8f5ef';
      const top = (from + to) / 2 - ((lines.length - 1) * LINE) / 2 + 11;
      context.font = k === this.chosen ? `700 31px ${FONT}` : `32px ${FONT}`;
      lines.forEach((row, i) => context.fillText(row, 68, top + i * LINE));
    });
    texture.needsUpdate = true;
  }

  // hand: a matrix, in the coordinates of the survey.
  point(hand) {
    const { mesh, canvas } = this.board;
    this.dot.visible = this.beam.visible = false;
    if (!hand || !this.talk || !mesh.visible) return;
    mesh.updateWorldMatrix(true, false);
    this.ray.ray.origin.setFromMatrixPosition(hand);
    this.ray.ray.direction.set(0, 0, -1).transformDirection(hand);
    const [hit] = this.ray.intersectObject(mesh);
    if (!hit) return;
    const y = (1 - hit.uv.y) * canvas.height;
    const k = this.rows.findIndex(({ from, to }) => y >= from && y <= to);
    // A hand that rests on the panel does not undo what the stick chose.
    if (k >= 0 && k !== this.aimed) this.chosen = k;
    this.aimed = k;
    const at = mesh.parent.worldToLocal(hit.point.clone());
    this.dot.position.copy(at);
    this.dot.quaternion.copy(mesh.quaternion);
    const { position } = this.beam.geometry.attributes;
    position.setXYZ(0, ...mesh.parent.worldToLocal(this.ray.ray.origin.clone()).toArray());
    position.setXYZ(1, ...at.toArray());
    position.needsUpdate = true;
    this.dot.visible = this.beam.visible = true;
  }

  close() {
    super.close();
    for (const { mesh, texture } of [this.board, this.tag]) {
      mesh.removeFromParent();
      mesh.geometry.dispose();
      mesh.material.dispose();
      texture.dispose();
    }
    for (const mesh of [this.dot, this.beam]) {
      mesh.removeFromParent();
      mesh.geometry.dispose();
      mesh.material.dispose();
    }
  }
}
