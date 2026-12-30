"""The voice of the guided visit of the Projet 2030 (Claire Estelle, ElevenLabs), from raw recordings kept in data/voice/projet-1.mp3... (not in Git).

Each recording says a few lines of fly.py in a row, with an empty line between them; « ARCHI TRAV » is sent as « Archi Trav », and the years in letters.
Model : eleven_multilingual_v2. The first recordings, with eleven_v4, had a metallic grain. No limiter, and a finer sound file than the other
visit's : only the loudness is set, the same for all the recordings.
Usage : python3 voice.py cut    finds the lines in the recordings -> spoken.json, how long each one lasts; fly.py then gives them their time
        python3 voice.py join   puts them at that time -> app/src/voice/projet-visite.mp3 : a second of sound is a second of the visit
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from make_voice import OUT, RAW, length, silences  # noqa: E402

SPOKEN = HERE / 'spoken.json'
AGAIN = {}      # said again on their own : {line: name of the recording}
LINES = [5, 5, 5, 6, 6, 5, 4]        # in each recording
EDGE = .06                           # kept around the words, in seconds
PEAK = -1.5                          # dB, the loudest moment of the whole
said = json.loads((OUT.parent / 'drone.json').read_text())['said']['projet-visite']
# The lines as fly.py has them now : drone.json only follows once their length is known.
texts = [t for t in re.findall(r"[\[ ]'((?:[A-ZÀÉL’]).+?[.])'(?=[,\]])", (HERE / 'fly.py').read_text().split("'projet': dict")[0])]
if sum(LINES) != len(texts):
    sys.exit('the lines changed since the recordings')


def cut():
    """Seconds of each line in its recording. A line is about as long as its text says; the pause sought is the longest one near there."""
    found, first = [], 0
    for i, n in enumerate(LINES, 1):
        raw = RAW / f'projet-{i}.mp3'
        lines, whole = texts[first:first + n], length(raw)
        first += n
        quiet = [s for s in silences(raw) if s[1] < whole - .05]
        start = next((b for a, b in quiet if a < .02), 0)
        pauses = [s for s in quiet if s[0] > .02]
        # The choice of pauses that gives every line the same pace, long pauses first.
        best = {(0, start): (0, [])}
        size = [len(t) + 6 * t.count(' : ') + 5 * t.count('. ') + 12 * t.count('20') for t in lines]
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
    for line in found:
        if line[0] in AGAIN:
            line[1:] = AGAIN[line[0]], 0, round(length(RAW / f'{AGAIN[line[0]]}.mp3'), 2)
    SPOKEN.write_text(json.dumps(found, ensure_ascii=False, indent=0) + '\n')


def measure(*of):
    """Loudness (LUFS) and highest peak (dB) of a sound."""
    heard = subprocess.run(['ffmpeg', '-hide_banner', *of, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', heard)[-1]), float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', heard)[-1])


def join():
    where = {t: rest for t, *rest in json.loads(SPOKEN.read_text())}
    files = sorted({f for f, *_ in where.values()})
    loud = {f: measure('-i', RAW / f'{f}.mp3')[0] for f in files}
    level = sum(loud.values()) / len(loud)
    parts, names = [], ''
    for i, (t, start, end) in enumerate(said):
        f, a, b = where[t]
        if b - a > end - start + .05:
            sys.exit(f'no time for: {t}')
        parts.append(f'[{files.index(f)}:a]atrim={a}:{b},asetpts=PTS-STARTPTS,volume={level - loud[f]:.2f}dB,aresample=44100,afade=t=in:d=0.03,afade=t=out:st={b - a - .04:.3f}:d=0.04,'
                     f'adelay={round(start * 1000)}:all=1[p{i}]')
        names += f'[p{i}]'
    parts.append(f'{names}amix=inputs={len(said)}:normalize=0:duration=longest,asetpts=N/SR/TB[out]')
    whole, out = RAW / 'projet-visite.wav', OUT / 'projet-visite.mp3'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *(x for f in files for x in ('-i', RAW / f'{f}.mp3')), '-filter_complex', ';'.join(parts),
                    '-map', '[out]', '-ac', '1', '-ar', '44100', '-c:a', 'pcm_f32le', whole], check=True)
    gain = PEAK - measure('-i', whole)[1]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', whole, '-af', f'volume={gain:.2f}dB', '-ac', '1', '-ar', '44100', '-b:a', '128k', out], check=True)
    print(f'loudness of each {loud}, gain {gain:.1f} dB ->', measure('-i', out))
    print(f'{length(out):.1f} s, {out.stat().st_size / 1e6:.1f} MB')


{'cut': cut, 'join': join}[sys.argv[1]]()
