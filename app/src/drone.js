// A simulated flight by a racing drone: a first lap through the abbey as it stands, a second one through what has been
// rebuilt. The way was computed ahead, clear of the walls (see pipeline/fly_drone.py).
import laps from './drone.json';
import bellSound from './steps/cloche.mp3?url';
import told from './flight/names.json';
import namesSound from './flight/names.mp3?url';
import musicSound from './flight/music.mp3?url';

const { rate } = laps;
export const LAPS = ['today', 'rebuilt'];
export const lengthOf = (lap) => (laps[lap].length - 1) / rate;

// At a second of a lap: the room it is in, when that room has a model of its own.
const during = (spans, seconds) => spans.find(([, from, to]) => seconds >= from && seconds <= to)?.[0];
export const roomAt = (lap, seconds) => during(laps.rooms[lap], seconds);
// What to call the place it goes through; nothing outside.
export const nameAt = (lap, seconds) => during(laps.names[lap], seconds);

// The lap over, the drone climbs to where the whole abbey is seen at once, and stays there. Along the abbey's axes, as in
// pipeline/fly_drone.py: where, and what it faces.
export const CLIMB = 7;
const [COS, SIN] = [0.94552, 0.32556];
const HOVER = { at: [-44, -38, 46], to: [-8, 2, 0] };
export function climbAt(lap, since) {
  const keys = laps[lap];
  const [before, last] = keys.slice(-2);
  const { at: [u, v, z], to } = HOVER;
  const [du, dv, dz] = to.map((value, k) => value - HOVER.at[k]);
  const there = [u * COS + v * SIN, v * COS - u * SIN, z, Math.atan2(dv, du) - Math.atan2(SIN, COS), Math.atan2(dz, Math.hypot(du, dv)), 0];
  const t = Math.min(since / CLIMB, 1);
  const s = t * t * (3 - 2 * t);
  return last.map((from, k) => {
    const turn = k === 3 ? Math.atan2(Math.sin(there[k] - from), Math.cos(there[k] - from)) : there[k] - from;
    // It leaves at the speed it came with, and slows down to nothing.
    const pace = k < 3 ? (from - before[k]) * rate * CLIMB : 0;
    return from + turn * s + pace * t * (1 - t) * (1 - t);
  });
}

// The bell of the rebuilt tower: it starts to swing before the drone is there, and strikes at each end of its swing.
const BELL = { at: [16.8 * 0.94552 + 35.62 * 0.32556, -16.8 * 0.32556 + 35.62 * 0.94552, 22.9], swing: 0.2, every: 1.7, before: 3, after: 2 };
export function bellAt(lap, seconds) {
  const [, from, to] = laps.bell[lap][0] ?? [];
  const since = seconds - from + BELL.before;
  const left = to + BELL.after - seconds;
  if (!(since > 0 && left > 0)) return { lean: 0, strokes: 0 };
  const ease = (x) => { const k = Math.min(x / 2.5, 1); return k * k * (3 - 2 * k); };
  const swings = since / BELL.every;
  return { lean: BELL.swing * ease(since) * ease(left) * Math.sin(Math.PI * swings), strokes: Math.floor(swings + 0.5) };
}

// Where the drone is at a second of a lap: position, yaw, pitch and lean, on a smooth curve between the positions kept.
export function poseAt(lap, seconds) {
  const keys = laps[lap];
  const at = Math.min(Math.max(seconds * rate, 0), keys.length - 1);
  const i = Math.min(Math.floor(at), keys.length - 2);
  const t = at - i;
  const [a, b, c, d] = [i - 1, i, i + 1, i + 2].map((k) => keys[Math.min(Math.max(k, 0), keys.length - 1)]);
  return b.map((from, k) => {
    const [out, into] = [(c[k] - a[k]) / 2, (d[k] - from) / 2];
    const gap = c[k] - from;
    return from + t * (out + t * (3 * gap - 2 * out - into + t * (out + into - 2 * gap)));
  });
}

// Four propellers and the wind, made on the spot.
export class Motors {
  constructor() {
    const Context = window.AudioContext || window.webkitAudioContext;
    this.ctx = new Context();
    this.out = this.ctx.createGain();
    this.out.gain.value = 0;
    this.out.connect(this.ctx.destination);
    const muffled = this.ctx.createBiquadFilter();
    muffled.type = 'lowpass';
    muffled.frequency.value = 1500;
    const hum = this.ctx.createGain();
    hum.gain.value = 0.05;
    muffled.connect(hum).connect(this.out);
    this.propellers = [1, 1.013, 0.988, 1.021].map((ratio) => {
      const voice = this.ctx.createOscillator();
      voice.type = 'sawtooth';
      voice.connect(muffled);
      voice.start();
      return { voice, ratio };
    });
    const { sampleRate } = this.ctx;
    const noise = this.ctx.createBuffer(1, 2 * sampleRate, sampleRate);
    noise.getChannelData(0).forEach((_, i, samples) => { samples[i] = Math.random() * 2 - 1; });
    const wind = this.ctx.createBufferSource();
    wind.buffer = noise;
    wind.loop = true;
    this.band = this.ctx.createBiquadFilter();
    this.band.type = 'bandpass';
    this.band.Q.value = 0.6;
    this.wind = this.ctx.createGain();
    this.wind.gain.value = 0;
    wind.connect(this.band).connect(this.wind).connect(this.out);
    wind.start();
    // One stroke of a bell, played again at each (see pipeline/make_bell.py). Without it, the bell only swings.
    this.ringing = this.ctx.createGain();
    this.ringing.gain.value = 0;
    this.ringing.connect(this.ctx.destination);
    fetch(bellSound).then((answer) => answer.arrayBuffer()).then((data) => this.ctx.decodeAudioData(data)).then((stroke) => { this.stroke = stroke; }).catch((error) => console.error('cloche', error));
  }

  // One stroke more, never quite the same as the one before.
  strike(loud) {
    if (!this.stroke) return;
    const blow = this.ctx.createBufferSource();
    blow.buffer = this.stroke;
    const force = this.ctx.createGain();
    force.gain.value = (0.8 + 0.2 * Math.random()) * loud;
    blow.connect(force).connect(this.ringing);
    blow.start();
  }

  // Louder as one comes near.
  hearBell(x, y, z, heard) {
    const away = Math.hypot(x - BELL.at[0], y - BELL.at[1], z - BELL.at[2]);
    this.ringing.gain.setTargetAtTime(heard ? 0.55 * Math.min(1, 5 / away) : 0, this.ctx.currentTime, 0.15);
  }

  // speed in m/s, effort from 0 to 1: turns and climbs make the motors work.
  follow(speed, effort, heard) {
    const now = this.ctx.currentTime;
    for (const { voice, ratio } of this.propellers) voice.frequency.setTargetAtTime((150 + 9 * speed + 90 * effort) * ratio, now, 0.08);
    this.band.frequency.setTargetAtTime(350 + 45 * speed, now, 0.15);
    this.wind.gain.setTargetAtTime(Math.min(speed / 15, 1) ** 2 * 0.22, now, 0.15);
    this.out.gain.setTargetAtTime(heard ? 0.25 : 0, now, 0.12);
  }

  close() {
    for (const { gain } of [this.out, this.ringing]) gain.setTargetAtTime(0, this.ctx.currentTime, 0.08);
    setTimeout(() => this.ctx.close(), 400);
  }
}

// The music of the flight, and a voice that says where it goes, just before it gets there (see
// pipeline/make_flight_sound.py). Whatever the lap, the great ending of the piece comes with its last seconds.
const MUSIC = { ends: 238, level: 1, under: 0.35 };
export class Score {
  // Made from the click, as the motors: phones only let a sound start later if it was started by hand once.
  constructor(ctx, volume) {
    this.ctx = ctx;
    this.level = MUSIC.level * volume;
    this.audio = new Audio(musicSound);
    this.audio.preload = 'auto';
    this.gain = ctx.createGain();
    this.gain.gain.value = 0;
    ctx.createMediaElementSource(this.audio).connect(this.gain).connect(ctx.destination);
    this.audio.play().then(() => { if (!this.on) this.audio.pause(); }, () => {});
    // Nothing is drawn any more in a hidden page: the music must not go on without the flight.
    this.hide = () => { if (document.hidden) this.hold(); };
    document.addEventListener('visibilitychange', this.hide);
    fetch(namesSound).then((answer) => answer.arrayBuffer()).then((data) => ctx.decodeAudioData(data)).then((names) => { this.names = names; }).catch((error) => console.error('annonces', error));
  }

  // At each step: whether it is heard, and whether the voice speaks. `time` goes on during the climb; `jumped` when it
  // was moved by hand.
  follow(lap, time, heard, spoken, jumped) {
    if (!heard) {
      this.hold();
      return;
    }
    if (jumped || !this.on) {
      this.hush();
      this.audio.currentTime = Math.max(MUSIC.ends - lengthOf(lap) - CLIMB + time, 0);
    }
    if (!this.on) {
      this.on = true;
      clearTimeout(this.stopping);
      this.audio.play().catch((error) => { if (error.name !== 'AbortError') console.warn('musique du vol', error); });
    }
    const name = spoken && this.names ? told[lap].find(([clip, at]) => time >= at && time < at + told.clips[clip][1]) : null;
    if (name && name !== this.name) this.say(name);
    const speaking = this.voice && this.ctx.currentTime < this.until;
    this.gain.gain.setTargetAtTime(this.level * (speaking ? MUSIC.under : 1), this.ctx.currentTime, speaking ? 0.1 : 0.5);
  }

  say(name) {
    this.hush();
    const [from, length] = told.clips[name[0]];
    this.name = name;
    this.voice = this.ctx.createBufferSource();
    this.voice.buffer = this.names;
    this.voice.connect(this.ctx.destination);
    this.voice.start(0, from, length);
    this.until = this.ctx.currentTime + length;
  }

  hush() {
    this.voice?.stop();
    this.voice = null;
    this.name = null;
  }

  hold() {
    if (!this.on) return;
    this.on = false;
    this.hush();
    this.gain.gain.setTargetAtTime(0, this.ctx.currentTime, 0.1);
    this.stopping = setTimeout(() => this.audio.pause(), 500);
  }

  // The context is closed with the motors.
  close() {
    this.hold();
    document.removeEventListener('visibilitychange', this.hide);
  }
}
