"""How the lips move in each answer of the monk's walk, drawn from its recording (app/src/dialogues/*.mp3).

  python3 make_lips.py      writes app/src/lips.json; needs ffmpeg

For each recording, one byte for each picture, in base 64: how far the mouth opens (high half, 0 to 15) and how much the lips are
rounded (low half). Open: loud, and with the high first formant of an « a ». Hissing keeps the teeth together. Rounded: little
voice above 1400 Hz, as in « ou ». To be run again when a recording changes.
"""
import base64
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

APP = Path(__file__).resolve().parent.parent / 'app/src'
RATE = 16000
PICTURES = 25           # a second
WINDOW = 640


def lips(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(RATE), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    sound = np.pad(np.frombuffer(raw, 'f4'), WINDOW // 2)
    count = (len(sound) - WINDOW) * PICTURES // RATE + 1
    frames = np.stack([sound[k * RATE // PICTURES:][:WINDOW] for k in range(count)]) * np.hanning(WINDOW)
    power = np.abs(np.fft.rfft(frames)) ** 2
    hertz = np.fft.rfftfreq(WINDOW, 1 / RATE)
    band = lambda low, high: power[:, (hertz >= low) & (hertz < high)].sum(1) + 1e-9
    voice = 10 * np.log10(band(150, 3800))
    loud = np.clip((voice - np.percentile(voice, 92) + 24) / 24, 0, 1)
    spoken = loud > .35
    # From what this voice does the least to what it does the most.
    spread = lambda x: np.clip((x - np.percentile(x[spoken], 10)) / max(np.ptp(np.percentile(x[spoken], [10, 90])), 1e-6), 0, 1)
    high = spread(np.log(band(550, 1200) / band(150, 450)))
    front = spread(np.log(band(1400, 3200) / band(250, 1000)))
    hiss = band(4000, 7800) / (band(4000, 7800) + band(150, 3800))
    wide = (loud ** 1.4 * (.35 + .65 * high) * (1 - .8 * np.clip(hiss * 1.6 - .3, 0, 1))) ** .8
    rounded = (1 - front) * (1 - .6 * high) * np.clip(loud * 2, 0, 1)
    pack = lambda x: np.round(np.clip(x, 0, 1) * 15).astype('u1')
    return base64.b64encode((pack(wide) << 4 | pack(rounded)).tobytes()).decode(), wide


if __name__ == '__main__':
    paths = sorted((APP / 'dialogues').glob('*.mp3'))
    with ThreadPoolExecutor(6) as pool:
        done = list(pool.map(lips, paths))
    (APP / 'lips.json').write_text(json.dumps({'rate': PICTURES, 'lines': {path.stem: line for path, (line, _) in zip(paths, done)}}, separators=(',', ':')))
    every = np.concatenate([wide for _, wide in done])
    print(len(paths), 'recordings', round(len(every) / PICTURES), 's; open, share of the time over .1, .3, .6:', *(round(float((every > x).mean()), 2) for x in (.1, .3, .6)))
