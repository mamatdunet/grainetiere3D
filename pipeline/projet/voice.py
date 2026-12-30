"""The voice of the guided visit of the Projet 2030 (Claire Estelle, ElevenLabs), from raw recordings kept in data/voice/projet-1.mp3... (not in Git).

Each recording says a few lines of fly.py in a row, with an empty line between them; « ARCHI TRAV » is sent as « Archi Trav ».
Usage : python3 voice.py cut    finds the lines in the recordings -> spoken.json, how long each one lasts; fly.py then gives them their time
        python3 voice.py join   puts them at that time -> app/src/voice/projet-visite.mp3 : a second of sound is a second of the visit
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from make_voice import LOUDNESS, OUT, RAW, length, silences  # noqa: E402

SPOKEN = HERE / 'spoken.json'
# Said again on their own : the recording, and what the line was when the others were recorded.
AGAIN = {
    'La galerie de l’est abriterait la façade de la salle capitulaire, où les moines tenaient conseil.': ('projet-8', None),
    'Cette visite en est une interprétation, faite pour ce site d’après les esquisses du cabinet ARCHI TRAV. Cette interprétation en 3D n’a pas été soumise à validation au cabinet par l’auteur de ce site.':
        ('projet-11', 'Cette visite en est une interprétation, faite pour ce site d’après les esquisses du cabinet ARCHI TRAV. Les architectes ne l’ont pas validée.'),
    'Le dossier du projet, soumis pour étude à la direction régionale des affaires culturelles début 2025, préférerait garder l’entrée au sud, mais elle n’est pas illustrée ici.':
        ('projet-12', 'Le programme de 2025 préférerait garder l’entrée au sud, mais il ne la dessine pas.'),
    'Le dossier soumis début 2025 préfère la nef seule.': ('projet-10', 'Le programme de 2025 préfère la nef seule.'),
    'Un dossier a été déposé en janvier 2025 pour obtenir l’avis des services de l’État.': ('projet-13', 'En janvier 2025, l’avis des services de l’État était encore attendu.'),
    'Au nord, l’absidiole disparue retrouverait ses murs, en bois et en verre.': ('projet-14', ''),      # added since : not in the others
}
LINES = [5, 5, 5, 6, 6, 5, 4]        # in each recording
EDGE = .06                           # kept around the words, in seconds
said = json.loads((OUT.parent / 'drone.json').read_text())['said']['projet-visite']
texts = [line for line, *_ in said]
first_texts = [t for t in texts if AGAIN.get(t, (0, t))[1] != '']
if sum(LINES) != len(first_texts):
    sys.exit('the lines changed since the recordings')


def cut():
    """Seconds of each line in its recording. A line is about as long as its text says; the pause sought is the longest one near there."""
    found, first = [], 0
    for i, n in enumerate(LINES, 1):
        raw = RAW / f'projet-{i}.mp3'
        lines, whole = first_texts[first:first + n], length(raw)
        first += n
        quiet = [s for s in silences(raw) if s[1] < whole - .05]
        start = next((b for a, b in quiet if a < .02), 0)
        pauses = [s for s in quiet if s[0] > .02]
        # The choice of pauses that gives every line the same pace, long pauses first.
        best = {(0, start): (0, [])}
        size = [len(t) + 6 * t.count(' : ') + 5 * t.count('. ') + 12 * t.count('20') for t in (AGAIN.get(t, (0, None))[1] or t for t in lines)]
        pace = (whole - start) / sum(size)
        for k in range(n):
            ends = pauses if k < n - 1 else [(whole, whole)]
            step = {}
            for (_, at), (cost, way) in best.items():
                for a, b in ends:
                    if a <= at:
                        continue
                    c = cost + (((a - at) / (size[k] * pace) - 1) * 4) ** 2 + max(0, .6 - (b - a)) * 2 * (k < n - 1)
                    if (k + 1, b) not in step or c < step[k + 1, b][0]:
                        step[k + 1, b] = c, way + [(at, a)]
            best = step
        cost, way = min(best.values())
        for t, (a, b) in zip(lines, way):
            a, b = max(a - EDGE, 0), min(b + EDGE, whole)
            found.append([t, f'projet-{i}', round(a, 2), round(b, 2)])
            print(f'{i} {a:6.2f} {b:6.2f} {len(t) / (b - a):5.1f} c/s  {t[:70]}')
    found += [[t, '', 0, 0] for t in texts if t not in first_texts]
    for line in found:
        if line[0] in AGAIN:
            name = AGAIN[line[0]][0]
            line[1:] = name, 0, round(length(RAW / f'{name}.mp3'), 2)
    SPOKEN.write_text(json.dumps(found, ensure_ascii=False, indent=0) + '\n')


def join():
    where = {t: rest for t, *rest in json.loads(SPOKEN.read_text())}
    files = sorted({f for f, *_ in where.values()})
    parts, names = [], ''
    for i, (t, start, end) in enumerate(said):
        f, a, b = where[t]
        if b - a > end - start + .05:
            sys.exit(f'no time for: {t}')
        parts.append(f'[{files.index(f)}:a]atrim={a}:{b},asetpts=PTS-STARTPTS,aresample=44100,afade=t=in:d=0.03,afade=t=out:st={b - a - .04:.3f}:d=0.04,'
                     f'adelay={round(start * 1000)}:all=1[p{i}]')
        names += f'[p{i}]'
    parts.append(f'{names}amix=inputs={len(said)}:normalize=0:duration=longest,{LOUDNESS},aresample=44100,asetpts=N/SR/TB[out]')
    out = OUT / 'projet-visite.mp3'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *(x for f in files for x in ('-i', RAW / f'{f}.mp3')), '-filter_complex', ';'.join(parts),
                    '-map', '[out]', '-ac', '1', '-ar', '44100', '-b:a', '80k', out], check=True)
    print(f'{length(out):.1f} s, {out.stat().st_size / 1e6:.1f} MB')


{'cut': cut, 'join': join}[sys.argv[1]]()
