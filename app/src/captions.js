// What the page shows over the picture while the voice tells the place: subtitles, photographs, maps, and figures that count
// up as they are said. Everything is dated on the recordings (see pipeline/make_captions.py).
import captions from './captions.json';
import photos from './photos.json';

const FILES = import.meta.glob('./photos/*.jpg', { eager: true, query: '?url', import: 'default' });
const MAPS = import.meta.glob('./maps/*.svg', { query: '?raw', import: 'default' });
const COUNT_TIME = 1.2;
// A year counts from a lifetime before, anything else from nothing.
const YEAR = 1000;
const LIFETIME = 70;

const at = (list, seconds) => list?.find((item) => (item.from ?? item[0]) <= seconds && seconds < (item.to ?? item[1]));

export class Captions {
  constructor() {
    this.subtitles = document.getElementById('subtitles');
    this.photo = document.getElementById('tour-photo');
    this.figure = document.getElementById('tour-figure');
    this.map = document.getElementById('tour-map');
    this.wanted = false;
    this.place = null;
    this.shown = {};
    this.calm = matchMedia('(prefers-reduced-motion: reduce)');
  }

  // At this many seconds into this place; no place when there is nothing to show.
  show(place, seconds) {
    const told = captions[place];
    if (place !== this.place) {
      this.place = place;
      // Asked for ahead of time, for the picture to be there when its words come.
      for (const { photo } of told?.photos ?? []) new Image().src = FILES[`./photos/${photo}.jpg`];
      for (const { map } of told?.maps ?? []) MAPS[`./maps/${map}.svg`]().catch(() => { /* asked for again when it is to show */ });
    }
    this.showLine(this.wanted ? at(told?.lines, seconds) : undefined);
    this.showPhoto(at(told?.photos, seconds));
    this.showMap(at(told?.maps, seconds), seconds);
    this.showFigure(at(told?.figures, seconds), seconds);
  }

  showLine(line) {
    if (line === this.shown.line) return;
    this.shown.line = line;
    this.subtitles.hidden = !line;
    if (line) this.subtitles.firstElementChild.textContent = line[2];
  }

  showPhoto(cue) {
    if (cue === this.shown.photo) return;
    this.shown.photo = cue;
    if (!cue) this.photo.classList.remove('shown');
    // What leaves keeps its content while it fades.
    if (!cue) return;
    const { caption, author, licence, cropped, size } = photos[cue.photo];
    const image = this.photo.querySelector('img');
    const next = new Image();
    next.src = FILES[`./photos/${cue.photo}.jpg`];
    // The picture and its words change together, once it is there.
    next.decode().catch(() => { /* the words alone, then */ }).then(() => {
      if (this.shown.photo !== cue) return;
      this.photo.classList.toggle('large', Boolean(cue.large));
      [image.width, image.height] = size;
      image.src = next.src;
      image.alt = caption;
      this.photo.querySelector('.photo-caption').textContent = caption;
      this.photo.querySelector('.photo-credit').textContent = `${author}, ${licence}${cropped ? ', recadrée' : ''}`;
      this.photo.classList.add('shown');
    });
  }

  showMap(cue, seconds) {
    const drawing = this.map.querySelector('.map-drawing');
    if (cue !== this.shown.map) {
      this.shown.map = cue;
      if (!cue) this.map.classList.remove('shown');
      else {
        MAPS[`./maps/${cue.map}.svg`]().then((svg) => {
          if (this.shown.map !== cue) return;
          drawing.innerHTML = svg;
          drawing.setAttribute('aria-label', cue.caption);
          this.map.querySelector('.photo-caption').textContent = cue.caption;
          this.map.querySelector('.photo-credit').textContent = cue.credit ?? 'Contours : IGN';
          this.map.classList.add('shown');
        }).catch(() => { /* the visit goes on without it */ });
      }
    }
    cue?.items?.forEach(([when, name]) => drawing.querySelector(`[data-name="${name}"]`)?.classList.toggle('said', seconds >= when));
  }

  showFigure(cue, seconds) {
    if (cue !== this.shown.figure) {
      this.shown.figure = cue;
      this.figure.classList.toggle('shown', Boolean(cue));
      if (cue) {
        this.figure.querySelector('.figure-above').textContent = cue.above;
        this.figure.querySelector('.figure-below').textContent = cue.below;
        this.figure.querySelector('ul').replaceChildren(...(cue.items ?? []).map(([, text]) => {
          const item = document.createElement('li');
          item.textContent = text;
          return item;
        }));
        // Starts its entrance over, even right after another figure.
        this.figure.style.animation = 'none';
        this.figure.getBoundingClientRect();
        this.figure.style.animation = '';
      }
    }
    if (!cue) return;
    const [whole, number, unit] = cue.figure.match(/^(\d+)( [^\d–×]+)?$/) ?? [];
    let text = cue.figure;
    if (whole && !this.calm.matches) {
      const share = Math.min((seconds - cue.from) / COUNT_TIME, 1);
      const goal = Number(number);
      const start = goal > YEAR ? goal - LIFETIME : 0;
      text = `${Math.round(start + (goal - start) * (1 - (1 - share) ** 3))}${unit ?? ''}`;
    }
    const big = this.figure.querySelector('.figure-big');
    if (big.textContent !== text) big.textContent = text;
    cue.items?.forEach(([when], i) => this.figure.querySelector('ul').children[i].classList.toggle('said', seconds >= when));
  }
}

// One line for each photographer, with the licence and the originals, as the licences ask.
export function photoCredits() {
  const authors = new Map();
  for (const photo of Object.values(photos)) {
    const key = `${photo.author}|${photo.licence}`;
    if (!authors.has(key)) authors.set(key, { ...photo, pages: new Map() });
    if (photo.page) authors.get(key).pages.set(photo.page, photo.caption);
    authors.get(key).cropped ||= photo.cropped;
  }
  const link = (address, text) => Object.assign(document.createElement('a'), { href: address, textContent: text, target: '_blank', rel: 'noopener' });
  return [...authors.values()].map(({ author, licence, licenceUrl, pages, cropped }) => {
    const line = document.createElement('div');
    line.append(`${author}, `, licenceUrl ? link(licenceUrl, licence) : licence);
    if (pages.size) {
      line.append(' : ');
      [...pages.keys()].forEach((page, i) => line.append(i ? ', ' : '', link(page, `photo ${i + 1}`)));
      line.append(' (Wikimedia Commons', cropped ? ', réduites, certaines recadrées).' : ', réduite).');
    } else line.append('.');
    return line;
  });
}
