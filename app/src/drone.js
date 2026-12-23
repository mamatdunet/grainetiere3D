// A simulated flight by a racing drone: a first lap through the abbey as it stands, a second one through what has been
// rebuilt. The way was computed ahead, clear of the walls (see pipeline/fly_drone.py).
import laps from './drone.json';

const { rate } = laps;
export const LAPS = ['today', 'rebuilt'];
export const lengthOf = (lap) => (laps[lap].length - 1) / rate;

// At a second of a lap: the room it is in, when that room has a model of its own, and what to call the place.
const during = (spans, seconds) => spans.find(([, from, to]) => seconds >= from && seconds <= to)?.[0];
export const roomAt = (lap, seconds) => during(laps.rooms[lap], seconds);
export const nameAt = (lap, seconds) => during(laps.names[lap], seconds);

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
  }

  // speed in m/s, effort from 0 to 1: turns and climbs make the motors work.
  follow(speed, effort, heard) {
    const now = this.ctx.currentTime;
    for (const { voice, ratio } of this.propellers) voice.frequency.setTargetAtTime((150 + 9 * speed + 90 * effort) * ratio, now, 0.08);
    this.band.frequency.setTargetAtTime(350 + 45 * speed, now, 0.15);
    this.wind.gain.setTargetAtTime(Math.min(speed / 15, 1) ** 2 * 0.22, now, 0.15);
    this.out.gain.setTargetAtTime(heard ? 0.6 : 0, now, 0.12);
  }

  close() {
    this.out.gain.setTargetAtTime(0, this.ctx.currentTime, 0.08);
    setTimeout(() => this.ctx.close(), 400);
  }
}
