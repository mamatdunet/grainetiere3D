"""Records what the people of the rebuilt abbey answer in the monk's walk (app/src/dialogues.json), with ElevenLabs.

  python3 make_dialogues.py <raw folder>            counts the characters, records nothing
  python3 make_dialogues.py <raw folder> --record   records what the raw folder lacks, then writes app/src/dialogues/*.mp3

Each recording is billed by the character: the raw ones are kept, and never asked for twice. The key comes from ELEVENLABS_API_KEY.
"""
import json
import os
import re
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / 'app/src'
MODEL = 'eleven_v4'
# Those of the account made for this model, shared by several people who do not stand together.
VOICES = {
    'Peter': 'JdwJ7jL68CWmQZuo7KgG', 'Maxime': '5Qfm4RqcAer0xoyWtoHC', 'Nicolas': 'WUAdt1wuIPYQ1XruI5dW',
    'Guillaume': 'ohItIVrXTBI80RrUECOD', 'Emilie': 'd3AXX0BlgJHYFCuH9X88', 'Maevys': 'x10MLxaAmShMYt7vs7pl',
    'Miss Radio': 'b6nVfb3l2zshrLZTvqbs',
}


def lines():
    plan = json.loads((APP / 'dialogues.json').read_text())
    for one in plan['people']:
        # Those who lower their voice, says what stands between brackets, whisper to the end.
        low = re.match(r'\([^)]*(bas|chuchot|penche)', one['greeting'])
        said = [one['greeting'], *(answer for _, answer in one['choices']), one.get('farewell', plan['farewell'])]
        for rank, text in enumerate(said):
            # What is done and not said stands between brackets.
            text = re.sub(r'\(.+?\) ?', '', text)
            if text:
                yield f"{one['id']}-{rank}", VOICES[one['voice']], '[whispers] ' + text if low else text


def record(voice, text):
    request = urllib.request.Request(
        f'https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=mp3_44100_128',
        json.dumps({'text': text, 'model_id': MODEL, 'language_code': 'fr'}).encode(),
        {'Content-Type': 'application/json', 'xi-api-key': os.environ.get('ELEVENLABS_API_KEY', 'none')})
    with urllib.request.urlopen(request, timeout=60) as answer:
        return answer.read()


raw = Path(sys.argv[1])
raw.mkdir(parents=True, exist_ok=True)
missing = [(name, voice, text) for name, voice, text in lines() if not (raw / f'{name}.mp3').exists()]
print(len(list(lines())), 'recordings,', len(missing), 'missing,', sum(len(text) for *_, text in missing), 'characters')
if '--record' in sys.argv:
    def one_more(line):
        (raw / f'{line[0]}.mp3').write_bytes(record(*line[1:]))
        print(line[0], flush=True)

    with ThreadPoolExecutor(3) as at_once:
        list(at_once.map(one_more, missing))
    (APP / 'dialogues').mkdir(exist_ok=True)
    for name, _, text in lines():
        if not (raw / f'{name}.mp3').exists():
            continue
        # Silences cut at both ends, the same loudness for all, one channel.
        trim = 'silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05'
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', raw / f'{name}.mp3', '-af',
                        f'{trim},areverse,{trim},areverse,loudnorm=I={-21 if text.startswith('[whispers]') else -18}:TP=-2:LRA=11,aresample=44100', '-ac', '1', '-b:a', '64k', APP / f'dialogues/{name}.mp3'], check=True)
