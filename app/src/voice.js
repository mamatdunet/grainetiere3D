// The voice-over of the guided tour: one recording per place, made to last as long as the tour stays there
// (see pipeline/make_voice.py), so that a second of sound is a second of the tour.
const FILES = import.meta.glob('./voice/*.mp3', { eager: true, query: '?url', import: 'default' });
export const MAX_RATE = 1.4;

export class Voice {
  constructor(onChange) {
    this.onChange = onChange;
    this.enabled = true;
    this.place = null;
    this.wanted = false;
    this.failed = false;
    this.audio = new Audio();
    this.audio.preload = 'auto';
    this.audio.addEventListener('error', () => { this.failed = true; });
  }

  // Must be called from a click: phones only let an element speak later if it was started by hand once.
  unlock() {
    if (this.audio.src) return;
    this.audio.src = Object.values(FILES)[0];
    this.audio.muted = true;
    this.audio.play().then(() => { if (!this.wanted) this.audio.pause(); }, () => {}).finally(() => { this.audio.muted = false; });
  }

  // The tour is now at this many seconds into this place.
  cue(place, seconds) {
    if (place !== this.place) {
      this.audio.pause();
      this.place = place;
      this.failed = !FILES[`./voice/${place}.mp3`];
      if (this.failed) return;
      this.audio.src = FILES[`./voice/${place}.mp3`];
    }
    // Before the length is known, the browser keeps the position asked for and starts from there.
    this.audio.currentTime = seconds;
  }

  // Called at every step of the tour, with whether it is moving and how fast compared with its planned pace.
  follow(moving, rate) {
    const wanted = moving && this.enabled && !this.failed && this.place !== null && !this.audio.ended;
    if (wanted) {
      const playbackRate = Math.min(Math.max(rate, 1), MAX_RATE);
      if (this.audio.playbackRate !== playbackRate) this.audio.playbackRate = playbackRate;
    }
    if (wanted === this.wanted) return;
    this.wanted = wanted;
    if (wanted) {
      this.audio.play().catch((error) => {
        // Pausing or changing place while it starts is no failure.
        if (error.name === 'AbortError') return;
        console.warn('voix', error);
        this.failed = true;
      });
    } else this.audio.pause();
    this.onChange();
  }

  get speaking() {
    return this.wanted && !this.audio.ended;
  }

  setEnabled(enabled) {
    this.enabled = enabled;
    this.onChange();
  }
}
