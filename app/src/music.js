// Kevin MacLeod (incompetech.com), CC BY 4.0: credited in the credits dialog. All four are levelled to -20 LUFS.
const LEVEL = 0.6;
// What is left of the music under the voice-over.
const DUCKED = 0.3;
const TRACKS = [
  { name: 'Meditation Impromptu 01', url: new URL('./music/track-01.mp3', import.meta.url).href, level: LEVEL },
  { name: 'Clean Soul', url: new URL('./music/track-02.mp3', import.meta.url).href, level: LEVEL },
  { name: 'Meditation Impromptu 03', url: new URL('./music/track-03.mp3', import.meta.url).href, level: LEVEL },
  { name: 'Bittersweet', url: new URL('./music/track-04.mp3', import.meta.url).href, level: LEVEL },
];

function shuffled(items) {
  const order = [...items];
  for (let i = order.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [order[i], order[j]] = [order[j], order[i]];
  }
  return order;
}

export class Music {
  constructor(onChange, { single = false } = {}) {
    this.onChange = onChange;
    this.volume = 0.6;
    this.playing = false;
    this.ducked = false;
    this.order = single ? TRACKS.slice(0, 1) : shuffled(TRACKS);
    this.position = 0;
  }

  get tracks() {
    return this.order.length === 1 ? this.order : TRACKS;
  }

  get current() {
    return this.order[this.position];
  }

  // Must be called from a click or a key press: browsers refuse sound otherwise.
  setup() {
    if (this.audio) return;
    this.audio = new Audio();
    this.audio.preload = 'auto';
    this.audio.loop = this.order.length === 1;
    this.audio.addEventListener('ended', () => this.next());
    const Context = window.AudioContext || window.webkitAudioContext;
    this.ctx = new Context();
    this.gain = this.ctx.createGain();
    this.gain.gain.value = 0;
    // A gain node rather than audio.volume, which iPhones ignore.
    this.ctx.createMediaElementSource(this.audio).connect(this.gain).connect(this.ctx.destination);
    this.audio.src = this.order[this.position].url;
  }

  async play() {
    this.setup();
    this.playing = true;
    this.onChange();
    try {
      await this.ctx.resume();
      await this.audio.play();
      this.fade(1);
    } catch (error) {
      console.warn('musique', error);
      this.playing = false;
      this.onChange();
    }
  }

  pause() {
    this.playing = false;
    this.audio?.pause();
    this.onChange();
  }

  next() {
    this.choose(this.order[(this.position + 1) % this.order.length]);
  }

  choose(track) {
    this.setup();
    this.position = this.order.indexOf(track);
    this.audio.src = track.url;
    this.gain.gain.value = 0;
    this.onChange();
    if (this.playing) this.play();
  }

  setVolume(value) {
    this.volume = value;
    if (this.playing) this.fade(0.1);
  }

  duck(ducked) {
    if (ducked === this.ducked) return;
    this.ducked = ducked;
    if (this.playing) this.fade(ducked ? 0.6 : 1.5);
  }

  fade(seconds) {
    const now = this.ctx.currentTime;
    const level = this.volume * this.order[this.position].level * (this.ducked ? DUCKED : 1);
    this.gain.gain.cancelScheduledValues(now);
    this.gain.gain.setValueAtTime(this.gain.gain.value, now);
    this.gain.gain.linearRampToValueAtTime(level, now + seconds);
  }
}
