"""The sound of the drone's flight: the names of the places, said just before it gets there, and the music.

`record` asks ElevenLabs for the names, all in one go so that the tone is the same (key read from ELEVENLABS_API_KEY,
about 330 credits); the raw recording is kept in data/voice/ (in Git, unlike the others). Without it, they are only cut and
dated again: after fly_drone.py, since when to speak follows from the names in drone.json.
Writes app/src/flight/names.mp3 and names.json. With `music <original>`, also app/src/flight/music.mp3.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from make_voice import BREAK, RAW, record

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "app" / "src" / "flight"
RATE = 44100
QUIET = 10 ** (-56 / 20)  # the last sounds of a word are very soft
TAKE = "flight"  # the recording, in data/voice/
MUTE = 10 ** (-70 / 20)  # between two names the recording is mute, below any breath of the voice
GAP = 0.4     # silence between two names in the file
EARLY = 0.35  # a name is over this long before the drone is there
LOUD, EVENED = -14, 0.6  # the loud passages of the music, in dB, and how much of the way to them the others are brought
APART = 0.15  # and at least this much before the next one

NAMES = {
    "nef": "La nef de l’église.",
    "transept": "Le transept.",
    "croisee": "La croisée du transept.",
    "choeur": "Le chœur.",
    "transept-nord": "Le transept nord, et ses absidioles.",
    "transept-sud": "Le transept sud, et ses absidioles.",
    "retour": "De retour dans l’église.",
    "cloitre": "Le cloître.",
    "galerie-est": "La galerie est.",
    "galerie-sud": "La galerie sud.",
    "galerie-ouest": "La galerie ouest.",
    "galerie-nord": "La galerie nord.",
    "capitulaire": "La salle capitulaire.",
    "passage": "Le passage aux champs.",
    "boutique": "La boutique des moines.",
    "tour": "La tour de l’abbé.",
    "salle-commune": "La salle commune, et sa cheminée.",
    "refectoire": "Le grand réfectoire.",
    "entree": "L’entrée de l’abbaye.",
    "cuisine": "L’ancienne cuisine.",
    "hotellerie": "L’hôtellerie.",
    "cellier": "Le cellier.",
    "cloches": "La chambre des cloches.",
}
TEXT = BREAK.join(NAMES.values())

# In the order of the flight: which name of drone.json (its place in the list) is told, and how. The others are only
# crossed, or come too soon after one another. A third value: how much earlier still.
TOLD = {
    "today": [(0, "nef"), (1, "transept"), (2, "choeur"), (4, "cloitre"), (5, "capitulaire"), (7, "passage"),
              (8, "cloitre"), (9, "galerie-ouest"), (10, "boutique"), (11, "tour", 1.5)],
    "rebuilt": [(0, "nef"), (1, "croisee"), (2, "choeur"), (3, "croisee"), (4, "transept-nord"), (5, "croisee"),
                (6, "transept-sud"), (7, "galerie-est"), (8, "capitulaire"), (9, "galerie-est"), (10, "salle-commune"),
                (11, "galerie-sud"), (12, "refectoire"), (13, "entree"), (14, "cuisine"), (16, "hotellerie"),
                (18, "galerie-ouest"), (19, "cellier"), (21, "galerie-nord"), (22, "retour"), (25, "cloches", 3)],
}


def name_cuts(sound):
    """The middle of the silence after each name. The dates given with the recording are too loose for names so short."""
    slot = RATE // 100
    level = np.sqrt((sound[:len(sound) // slot * slot].reshape(-1, slot) ** 2).mean(1))
    edges = np.diff(np.concatenate([[0], level < MUTE, [0]]))
    cuts = [(a + b) / 200 for a, b in zip(np.flatnonzero(edges > 0), np.flatnonzero(edges < 0)) if b - a >= 6]
    if len(cuts) != len(NAMES):
        sys.exit(f"{TAKE}: {len(cuts)} silences for {len(NAMES)} names")
    return cuts


def cut_names():
    sound = np.frombuffer(subprocess.check_output(
        ["ffmpeg", "-v", "error", "-i", RAW / f"{TAKE}.mp3", "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"]),
        np.int16).astype(np.float32) / 32768
    edges = [0, *name_cuts(sound)]
    slot, parts, clips, at = RATE // 100, [], {}, 0.0
    for name, begin, end in zip(NAMES, edges, edges[1:]):
        piece = sound[int(begin * RATE):int(end * RATE)]
        level = np.sqrt((piece[:len(piece) // slot * slot].reshape(-1, slot) ** 2).mean(1))
        heard = np.flatnonzero(level > QUIET)
        piece = piece[max(heard[0] - 3, 0) * slot:(heard[-1] + 8) * slot].copy()
        rise, fall = int(0.012 * RATE), int(0.04 * RATE)
        piece[:rise] *= np.linspace(0, 1, rise)
        piece[-fall:] *= np.linspace(1, 0, fall)
        # All as loud as one another.
        loud = np.sqrt((piece[np.abs(piece) > 0.01] ** 2).mean())
        piece *= min(0.13 / loud, 0.95 / np.abs(piece).max())
        clips[name] = [round(at, 3), round(len(piece) / RATE, 3)]
        parts += [piece, np.zeros(int(GAP * RATE), np.float32)]
        at += len(piece) / RATE + int(GAP * RATE) / RATE
    raw = (np.concatenate(parts) * 32767).astype(np.int16).tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(RATE), "-ac", "1", "-i", "-", "-b:a", "80k",
                    OUT / "names.mp3"], input=raw, check=True)
    return clips


def dates(clips, names):
    told = {}
    for lap, order in TOLD.items():
        told[lap], limit = [], float("inf")
        for number, name, *earlier in reversed(order):
            arrival = names[lap][number][1]
            start = min(arrival - EARLY - sum(earlier), limit - APART) - clips[name][1]
            told[lap].insert(0, [name, round(start, 2)])
            limit = start
            print(f"{lap:8}{start:6.1f} s, {arrival - start - clips[name][1]:4.1f} s before {names[lap][number][0]}: {name}")
    return told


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


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1:2] == ["music"]:
        level_music(sys.argv[2])
    if sys.argv[1:2] == ["record"]:
        RAW.mkdir(parents=True, exist_ok=True)
        record(TAKE, TEXT)
    clips = cut_names()
    told = dates(clips, json.loads((ROOT / "app" / "src" / "drone.json").read_text())["names"])
    (OUT / "names.json").write_text(json.dumps({"clips": clips, **told}, ensure_ascii=False) + "\n")


main()
