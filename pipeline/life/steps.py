"""The sound of a monk's steps on each kind of ground, and of his robe: python3 steps.py <sounds> [out folder]

sounds: `public/sounds` of the npm package `game-sound-effects` 0.2.6, where Kenney's packs « Impact Sounds » and « RPG Audio »
are (kenney.nl, CC0 1.0). His recordings give the heel and the toe; what grinds, rustles or rings under them is drawn here,
always the same way. Writes app/src/steps/pas.mp3: one row of VARIANTS slots of SLOT seconds for each of the surfaces of walk.py,
in its order, then one for the robe. The first sound of the file is a click, for the player to find where it starts.
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy import signal

RATE = 44100
SLOT, VARIANTS, LEAD = .6, 6, .5
sounds = Path(sys.argv[1])
out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parent.parent.parent / 'app/src/steps'
R = np.random.default_rng(12)
N = int(SLOT * RATE)
t = np.arange(N) / RATE


def read(name):
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', sounds / f'{name}.mp3', '-ac', '1', '-ar', str(RATE), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, 'f4').astype('f8')


def put(sound, at=0., gain=1., pitch=1.):
    """In a slot, from a time on; pitch: played faster."""
    if pitch != 1:
        sound = np.interp(np.arange(0, len(sound) - 1, pitch), np.arange(len(sound)), sound)
    slot = np.zeros(N)
    i = int(at * RATE)
    n = min(len(sound), N - i)
    slot[i:i + n] = sound[:n] * gain
    return slot


def band(x, low, high):
    return signal.sosfilt(signal.butter(2, [low, high], 'band', fs=RATE, output='sos'), x)


def grains(count, low, high, start, end, weight=2.):
    """What cracks under the sole: many short knocks, more of them while the foot comes down and when it leaves."""
    slot = np.zeros(N)
    for _ in range(count):
        toe = R.uniform() < .4
        at = np.clip(R.normal(start + (.62 if toe else .22) * (end - start), .13 * (end - start)), 0, end)
        n = int(R.uniform(.0015, .007) * RATE)
        k = np.arange(n * 3) / RATE
        f = np.exp(R.uniform(np.log(low), np.log(high)))
        i = int(at * RATE)
        knock = np.sin(2 * np.pi * f * k + R.uniform(0, 6.28)) * np.exp(-k / (n / RATE)) * R.uniform(.1, 1) ** weight
        slot[i:i + len(knock)] += knock[:N - i]
    return slot


def swish(low, high, spans):
    noise = band(R.normal(size=N), low, high)
    shape = sum(g * np.exp(-((t - at) / wide) ** 2) for at, wide, g in spans)
    return noise * shape * (1 + .5 * band(R.normal(size=N), 12, 60) * 8)


def ring(modes, at=0.):
    slot = sum(g * np.sin(2 * np.pi * f * R.uniform(.96, 1.04) * t) * np.exp(-t / d) for f, d, g in modes)
    return put(slot, at)


def level(x, target):
    """The same loudness for all of a kind, as the ear counts it: the low end weighs little."""
    heard = signal.sosfilt(signal.butter(1, 500, 'high', fs=RATE, output='sos'), x)
    loud = np.sqrt((heard[:int(.3 * RATE)] ** 2).mean() + .06 * (x[:int(.3 * RATE)] ** 2).mean())
    return x * target / loud


leather = [read(f'rpg-audio/footstep0{k}') for k in range(10)]
wood, grass, snow, carpet = ([read(f'impact-sounds/footstep_{name}_00{k}') for k in range(5)] for name in ('wood', 'grass', 'snow', 'carpet'))
cloth = [read(f'rpg-audio/cloth{k}') for k in (1, 2, 3, 4)]
creaks = [read(f'rpg-audio/creak{k}') for k in (1, 2, 3)]


def stone(k):
    return put(leather[k]) + .5 * swish(1800, 6500, [(.05, .03, .02), (.12, .025, .012)])


def tile(k):
    return put(leather[9 - k], pitch=1.14) + .35 * swish(2500, 8000, [(.04, .02, .02), (.1, .02, .014)]) + ring([(1350, .016, .05), (2280, .011, .035), (3650, .007, .02)], .008)


def plank(k):
    x = put(wood[k % 5], gain=.8) + put(wood[(k + 2) % 5], .095 + .01 * (k % 3), .4, 1.3) + .5 * put(leather[k], gain=.8)
    x += ring([(148, .05, .3), (236, .04, .22), (412, .028, .16), (690, .016, .09)], .008)
    return x + (put(creaks[k % 3], .06, .1, .62) if k in (1, 4) else 0)


def gravel(k):
    return put(signal.sosfilt(signal.butter(1, 260, 'high', fs=RATE, output='sos'), snow[k % 5]), gain=.7, pitch=1.3) + .32 * grains(150, 1100, 7000, .0, .3) + swish(1500, 6000, [(.05, .035, .05), (.19, .04, .035)])


def lawn(k):
    return .5 * put(grass[k % 5], pitch=.9) + swish(1400, 6500, [(.045, .04, .05), (.17, .06, .06)]) + .05 * grains(26, 2500, 8000, .02, .32)


def earth(k):
    return .8 * put(carpet[(k * 2) % 5], pitch=.8) + .3 * put(snow[k % 5], pitch=.85) + .1 * grains(34, 500, 2600, .0, .26)


def straw(k):
    return .5 * put(carpet[k % 5], pitch=.9) + .26 * grains(120, 2600, 9500, .0, .34, 3.) + swish(3000, 9000, [(.06, .05, .03), (.2, .06, .04)])


def robe(k):
    return put(cloth[k % 4], .02, 1., 1. + .08 * (k // 4) - .1 * (k % 2))


fade = np.minimum(1, (N - np.arange(N)) / (.12 * RATE))
rows = [np.zeros(int(LEAD * RATE))]
rows[0][int(.1 * RATE):int(.1 * RATE) + 40] = .9
for make, loud in ((stone, .06), (tile, .06), (plank, .066), (gravel, .05), (lawn, .03), (earth, .034), (straw, .034), (robe, .03)):
    for k in range(VARIANTS):
        rows.append(np.tanh(level(make(k), loud) * fade))
out.mkdir(exist_ok=True)
data = np.concatenate(rows)
print(round(len(data) / RATE, 1), 's, peak', np.abs(data[int(LEAD * RATE):]).max().round(2))
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-i', '-', '-b:a', '80k', out / 'pas.mp3'], input=data.astype('f4').tobytes(), check=True)
