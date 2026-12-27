"""The bell of the rebuilt tower, heard when the drone comes to it: python3 make_bell.py <recording>

recording: « Friedhof Witikon, Glocke.ogg », one stroke of the bell of the cemetery of Witikon, Zurich (Wikimedia Commons, CC0 1.0).
Played slower, as a heavier bell would sound, without the town around it. Writes app/src/steps/cloche.mp3; needs ffmpeg.
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy import signal

RATE = 44100
SLOWER = .62            # a bell of 1.2 metres, against a small one
LASTS = 9.
OUT = Path(__file__).resolve().parent.parent / 'app/src/steps/cloche.mp3'

raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', sys.argv[1], '-ac', '1', '-ar', str(RATE), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
x = np.frombuffer(raw, 'f4').astype('f8')
x = x[np.argmax(np.abs(x) > .3 * np.abs(x).max()) - 200:][:int(7.6 * RATE)]
# What is under and over the bell is the street.
x = signal.sosfiltfilt(signal.butter(4, 330, 'high', fs=RATE, output='sos'), x)
at = np.arange(0, len(x) - 1, SLOWER)
x = np.interp(at, np.arange(len(x)), x)[:int(LASTS * RATE)]
# The first knock of the clapper is much louder than the bell: brought nearer to it.
size = np.sqrt(signal.sosfiltfilt(signal.butter(1, 30, 'low', fs=RATE, output='sos'), x ** 2).clip(1e-12))
x *= (np.minimum(1, .5 * np.percentile(size[:RATE], 90) / size)) ** .5
t = np.arange(len(x)) / RATE
x *= np.minimum(1, t / .002) * np.clip((t[-1] - t) / 2.5, 0, 1) ** 1.5
x *= .8 / np.abs(x).max()
F, P = signal.welch(x, RATE, nperseg=16384)
print(round(len(x) / RATE, 1), 's, partials', [round(float(F[k])) for k in sorted(signal.find_peaks(P, distance=8)[0], key=lambda k: -P[k])[:5]], 'Hz')
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-i', '-', '-b:a', '80k', OUT], input=x.astype('f4').tobytes(), check=True)
