"""Record the voice-over of the guided tour from narration.json, one file per place, with ElevenLabs.

Only the places named on the command line, or those without a raw recording yet, are sent: every character is
billed. The raw recordings stay in data/voice/ (not in Git). The files the site plays are made from them: each
place is recorded in one go, then spread over the time the tour spends there, with pauses between paragraphs.
A short silence comes first, so that a second of sound is a second of the tour.
The key is read from ELEVENLABS_API_KEY.
"""
import base64
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "voice"
OUT = ROOT / "app" / "src" / "voice"
VOICE = "6vTyAgAT8PncODBcLjRf"  # Claire Estelle
MODEL = "eleven_v4"
AT_ONCE = 3            # recordings asked for at the same time, within what the account allows
BREAK = "\n\n"
LEAD = 1.0             # silence before the first word, in seconds
TAIL = 1.0             # and at least this much after the last one
PACE = (0.92, 1.08)    # the voice's own pace is quick for a slow walk; faster only when it would not fit
PAUSE = (0.5, 2.5)     # added between two paragraphs
QUIET = 10 ** (-45 / 20)  # below this level nobody speaks
SILENCE = 0.12         # shorter than this, in seconds, it is only the inside of a word
FADE = 0.03
LOUDNESS = "loudnorm=I=-18:TP=-2:LRA=11"


def length(path):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]))


def record(name, text):
    request = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}/with-timestamps?output_format=mp3_44100_128",
        json.dumps({"text": text, "model_id": MODEL, "language_code": "fr"}).encode(),
        {"xi-api-key": os.environ.get("ELEVENLABS_API_KEY", "none"), "content-type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=300) as answer:
            result = json.loads(answer.read())
            print(f"{name}: {answer.headers.get('character-cost')} credits, check {result.get('quality_check')}")
    except urllib.error.HTTPError as error:
        sys.exit(f"{name}: {error.code} {error.read().decode()}")
    (RAW / f"{name}.mp3").write_bytes(base64.b64decode(result["audio_base64"]))
    (RAW / f"{name}.json").write_text(json.dumps(result["alignment"], ensure_ascii=False))


def timing(name, text):
    """When each character starts, in seconds of the raw recording."""
    times = json.loads((RAW / f"{name}.json").read_text())
    if "".join(times["characters"]) != text:
        sys.exit(f"{name}: narration.json changed since the recording, name this place to record it again")
    return times["character_start_times_seconds"]


def silences(path):
    """Where nobody speaks in a recording: pairs of seconds."""
    sound = np.frombuffer(subprocess.check_output(
        ["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]), np.int16) / 32768
    slot = 160  # 10 ms
    level = np.sqrt((sound[:len(sound) // slot * slot].reshape(-1, slot) ** 2).mean(1))
    edges = np.diff(np.concatenate([[0], level < QUIET, [0]]))
    return [(a / 100, b / 100) for a, b in zip(np.flatnonzero(edges > 0), np.flatnonzero(edges < 0)) if b - a >= SILENCE * 100]


def paragraph_cuts(name, text):
    """The middle of the silence between two paragraphs, in seconds of the raw recording.

    The dates given with a recording are right for the start of a word, but the last sign of a paragraph is said to
    last until the next one: the silence is looked for in the sound itself, just before the next paragraph starts.
    """
    starts, quiet = timing(name, text), silences(RAW / f"{name}.mp3")
    cuts, at = [], text.find(BREAK)
    while at >= 0:
        begins = starts[at + len(BREAK)]
        # The longest one: a breath can come between it and the first word.
        near = [span for span in quiet if begins - 0.8 < span[1] < begins + 0.2]
        if not near:
            sys.exit(f"{name}: no silence found before {text[at + len(BREAK):][:30]!r}, at {begins:.1f} s")
        before, after = max(near, key=lambda span: span[1] - span[0])
        cuts.append((before + after) / 2)
        at = text.find(BREAK, at + 1)
    return cuts


def fit(spoken, cuts, room):
    """How fast to play a recording, and how long to pause between its paragraphs, to fill the time there is."""
    free = room - LEAD - TAIL
    tempo = min(max(spoken / max(free - PAUSE[0] * cuts, 1), PACE[0]), PACE[1])
    return tempo, min(max((free - spoken / tempo) / cuts, 0), PAUSE[1]) if cuts else 0


def clock(name, text, room):
    """Turns seconds of the raw recording into seconds of the place, as assemble() lays them out."""
    cuts = paragraph_cuts(name, text)
    tempo, pause = fit(length(RAW / f"{name}.mp3"), len(cuts), room)
    return lambda second: LEAD + second / tempo + pause * sum(cut < second for cut in cuts)


def assemble(name, text, room):
    raw, out = RAW / f"{name}.mp3", OUT / f"{name}.mp3"
    cuts, spoken = paragraph_cuts(name, text), length(raw)
    tempo, pause = fit(spoken, len(cuts), room)
    edges = [0, *cuts, spoken]
    # The breath of the room must not stop dead where the added pause begins.
    parts = [f"[0:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS,aresample=44100,"
             f"afade=t=in:d={FADE},afade=t=out:st={b - a - FADE:.3f}:d={FADE},atempo={tempo:.4f}"
             f"{f',apad=pad_dur={pause:.3f}' if b != spoken and pause else ''}[p{i}]"
             for i, (a, b) in enumerate(zip(edges, edges[1:]))]
    joined = "".join(f"[p{i}]" for i in range(len(parts)))
    graph = (";".join(parts) + f";{joined}concat=n={len(parts)}:v=0:a=1,{LOUDNESS},"
             f"adelay={int(LEAD * 1000)}:all=1,aresample=44100,asetpts=N/SR/TB[out]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-filter_complex", graph, "-map", "[out]",
                    "-ac", "1", "-ar", "44100", "-b:a", "80k", out], check=True)
    final = length(out)
    print(f"{name:20}{room:4} s, voice {final:6.1f} s ({final / room:4.0%}), {len(text) / spoken:4.1f} characters/s, "
          f"tempo {tempo:.2f}, pauses {pause:.1f} s{'  TOO LONG' if final > room else ''}")
    return final


def main():
    texts = json.loads((ROOT / "pipeline" / "narration.json").read_text())
    places = json.loads((ROOT / "pipeline" / "tour_plan.json").read_text())["places"]
    asked = sys.argv[1:]
    unknown = set(asked) - set(texts)
    if unknown:
        sys.exit(f"not in narration.json: {', '.join(sorted(unknown))}")
    RAW.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    lines = {place["id"]: BREAK.join(texts[place["id"]]) for place in places}
    missing = [name for name in lines if name in asked or (not asked and not (RAW / f"{name}.mp3").exists())]
    with ThreadPoolExecutor(AT_ONCE) as pool:
        list(pool.map(lambda name: record(name, lines[name]), missing))
    total = 0
    for place in places:
        name = place["id"]
        if (RAW / f"{name}.mp3").exists():
            total += assemble(name, lines[name], place["to"] - place["from"])
    print(f"{total / 60:.1f} minutes of voice")


if __name__ == "__main__":
    main()
