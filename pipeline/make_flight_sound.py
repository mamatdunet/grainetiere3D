"""The music of the drone's flight, from the original file: writes app/src/flight/music.mp3."""
import subprocess
import sys
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent.parent / "app" / "src" / "flight"
RATE = 44100
LOUD, EVENED = -14, 0.6  # the loud passages, in dB, and how much of the way to them the others are brought


def level_music(original):
    """The quiet passages would be lost under the motors: they are brought closer to the loud ones, slowly."""
    sound = np.frombuffer(subprocess.check_output(
        ["ffmpeg", "-v", "error", "-i", original, "-ac", "2", "-ar", str(RATE), "-f", "f32le", "-"]), np.float32).reshape(-1, 2)
    slot = RATE // 10
    power = (sound[:len(sound) // slot * slot] ** 2).mean(1).reshape(-1, slot).mean(1)
    around = np.hanning(41)
    decibels = 10 * np.log10(np.convolve(power, around / around.sum(), "same") + 1e-9)
    # Not the silence after the last note.
    lift = np.where(decibels > -40, EVENED * (LOUD - decibels), 0)
    gain = 10 ** (np.interp(np.arange(len(sound)), (np.arange(len(lift)) + 0.5) * slot, lift) / 20)
    raw = (sound * gain[:, None] * 0.5).astype(np.float32).tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "-", "-af",
                    "volume=5dB,alimiter=limit=0.8:level=false", "-b:a", "128k", OUT / "music.mp3"], input=raw, check=True)


if len(sys.argv) != 2:
    sys.exit("usage: make_flight_sound.py original.mp3")
OUT.mkdir(parents=True, exist_ok=True)
level_music(sys.argv[1])
