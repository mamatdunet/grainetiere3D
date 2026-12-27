// The monk's steps: what they fall on and where they ring. The sounds come from pipeline/life/steps.py, in rows: the
// surfaces in their order, then the robe. Loaded with the monk's walk, played with Web Audio.
import SOUNDS from './steps/pas.mp3?url';

const SLOT = 0.6;
const VARIANTS = 6;
const LEAD = 0.4; // seconds from the click that starts the file to the first row
const ROBE = 7;
// How long and how strong the place answers: nothing under the sky, a room, a gallery or a hall, the church.
// lasts: seconds; tone: Hz, above which stone gives nothing back; after: seconds before it does.
const RINGS = [null, { lasts: 0.45, tone: 3200, after: 0.006, strength: 0.16 }, { lasts: 1.1, tone: 2800, after: 0.014, strength: 0.22 }, { lasts: 3.4, tone: 2300, after: 0.03, strength: 0.34 }];

export class Steps {
  constructor() {
    this.ctx = new (window.AudioContext || window.webkitAudioContext)();
    this.out = this.ctx.createDynamicsCompressor();
    this.out.connect(this.ctx.destination);
    this.rings = RINGS.map((ring) => ring && this.echo(ring));
    this.left = false;
    this.last = [];
    this.load().catch((error) => console.error('pas', error));
  }

  async load() {
    const response = await fetch(SOUNDS);
    if (!response.ok) throw new Error(`pas : ${response.status}`);
    const sounds = await this.ctx.decodeAudioData(await response.arrayBuffer());
    // Some players keep the silence that the file format adds.
    this.start = sounds.getChannelData(0).findIndex((value) => Math.abs(value) > 0.3) / sounds.sampleRate + LEAD;
    this.sounds = sounds;
  }

  // What stone walls send back: noise that dies away, duller and duller.
  echo({ lasts, tone, after, strength }) {
    const { sampleRate } = this.ctx;
    const length = Math.ceil((lasts + after) * sampleRate);
    const answer = this.ctx.createBuffer(2, length, sampleRate);
    for (let side = 0; side < 2; side++) {
      const samples = answer.getChannelData(side);
      let dull = 0;
      for (let i = Math.ceil(after * sampleRate); i < length; i++) {
        const t = i / sampleRate - after;
        const cut = 1 - Math.exp((-2 * Math.PI * tone * Math.exp((-1.6 * t) / lasts)) / sampleRate);
        dull += cut * ((Math.random() * 2 - 1) * Math.exp((-6.9 * t) / lasts) - dull);
        samples[i] = dull;
      }
    }
    const walls = this.ctx.createConvolver();
    walls.buffer = answer;
    const gain = this.ctx.createGain();
    gain.gain.value = strength;
    gain.connect(walls).connect(this.out);
    return gain;
  }

  // Never the same twice in a row.
  pick(row) {
    let variant = Math.floor(Math.random() * (VARIANTS - 1));
    if (variant >= (this.last[row] ?? VARIANTS)) variant += 1;
    this.last[row] = variant;
    return this.start + (row * VARIANTS + variant) * SLOT;
  }

  sound(row, volume, ring, side = 0) {
    const source = this.ctx.createBufferSource();
    source.buffer = this.sounds;
    source.playbackRate.value = 0.94 + Math.random() * 0.12;
    const gain = this.ctx.createGain();
    gain.gain.value = volume * (0.85 + Math.random() * 0.3);
    let end = source.connect(gain);
    if (side && this.ctx.createStereoPanner) {
      const pan = this.ctx.createStereoPanner();
      pan.pan.value = side;
      end = end.connect(pan);
    }
    end.connect(this.out);
    if (this.rings[ring]) end.connect(this.rings[ring]);
    source.start(0, this.pick(row), SLOT - 0.02);
  }

  // surface, ring: from the map of the floor; haste: 0 to 1; climbing: on a stair, the heel comes down harder.
  play({ surface, ring }, haste = 0, climbing = false) {
    if (this.ctx.state === 'suspended') this.ctx.resume().catch(() => {});
    if (!this.sounds) return;
    this.left = !this.left;
    this.sound(surface, 0.62 * (1 + 0.45 * haste) * (climbing ? 1.2 : 1), ring, this.left ? -0.16 : 0.16);
    this.sound(ROBE, 0.16 + 0.2 * haste, 0);
  }

  close() {
    this.ctx.close().catch(() => {});
  }
}
