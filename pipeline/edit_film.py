"""Puts together the film of a lap of the drone: the pieces shot by film_drone.mjs, the sound of the drone made on the
spot (four propellers, the wind, an echo under the vaults), and the title of what is only an interpretation.
    python edit_film.py <folder of the pieces> <today|rebuilt> <film.mp4>
"""
import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import butter, fftconvolve, sosfilt

SOUND = 48_000
FPS = 25
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
TITLES = {
    'today': "Abbaye de La Grainetière\nVol simulé dans l'abbaye d'aujourd'hui",
    'rebuilt': "Abbaye de La Grainetière\nVol simulé dans une reconstitution : une interprétation, pas l'abbaye telle qu'elle était",
}
# When there is a roof overhead, in seconds of each lap, and how much it echoes: see again when the way changes.
ECHOES = {
    'today': [(25, 28.6, 0.8), (31, 34.4, 0.7), (42.9, 47.5, 0.5), (48.4, 55, 0.6), (64.6, 70.1, 0.6)],
    'rebuilt': [(11, 66, 1), (67, 70, 0.5), (70.5, 83, 0.8), (85, 96, 0.3), (97, 100, 0.5), (101.5, 107, 0.9), (109, 131, 0.4), (132, 137, 0.5), (137.5, 148, 0.4), (149, 154, 0.5), (154.5, 167, 1), (181, 191, 0.4)],
}
ALWAYS = {'rebuilt': 'Reconstitution : interprétation'}


def soundtrack(lap, seconds):
    flight = json.loads((Path(__file__).parents[1] / 'app/src/drone.json').read_text())
    keys = np.array(flight[lap])
    rate = flight['rate']
    count = int(seconds * SOUND)
    now = np.arange(count) / SOUND

    def spread(values):
        return np.interp(now, np.arange(len(values)) / rate, values)

    speeds = gaussian_filter1d(np.gradient(keys[:, :3], axis=0) * rate, 2, axis=0, mode='nearest')
    speed = np.linalg.norm(speeds, axis=1)
    # What the motors are asked for: to climb, to turn, to brake.
    push = np.linalg.norm(np.gradient(speeds, axis=0) * rate + [0, 0, 9.81], axis=1) / 9.81 - 1
    effort = gaussian_filter1d(np.clip(push, -0.4, 1.2), 1.5)
    turn = gaussian_filter1d(np.gradient(np.unwrap(keys[:, 3])) * rate, 2)
    random = np.random.default_rng(3)
    ears = np.zeros((count, 2))
    motors = [(1, 1, 0.7), (1.013, -1, 0.3), (0.988, 1, 0.35), (1.021, -1, 0.65)]
    for ratio, way, side in motors:
        # Never quite steady.
        waver = gaussian_filter1d(random.normal(size=len(keys) * 4), 3)
        pitch = (150 + 6 * spread(speed) + 95 * spread(effort) + way * 12 * spread(turn)
                 + 14 * np.interp(now, np.arange(len(waver)) / rate / 4, waver)) * ratio
        phase = 2 * np.pi * np.cumsum(pitch) / SOUND
        voice = sum(np.sin(k * phase + k * k) * share for k, share in enumerate([1, 0.75, 0.5, 0.42, 0.2, 0.24, 0.1, 0.12, 0.06, 0.05], 1))
        ears += voice[:, None] * [side, 1 - side] * (1 + 0.5 * spread(effort))[:, None]
    ears *= 0.05
    noise = random.normal(size=(count, 2))
    # The hiss of the blades, then the wind, louder with the speed.
    ears += sosfilt(butter(2, [1800, 7000], 'band', fs=SOUND, output='sos'), noise, axis=0) * (0.05 + 0.05 * spread(np.clip(effort, 0, 1)))[:, None]
    wind = noise.mean(1, keepdims=True) * 0.6 + noise * 0.5
    force = np.minimum(spread(speed) / 15, 1)[:, None] ** 2
    ears += (sosfilt(butter(1, [90, 500], 'band', fs=SOUND, output='sos'), wind, axis=0) * 0.5
             + sosfilt(butter(1, [400, 1400], 'band', fs=SOUND, output='sos'), wind, axis=0) * 0.25 * force) * force
    # Walls and vaults send the sound back.
    closed = np.zeros(len(keys))
    for start, end, share in ECHOES[lap]:
        closed[int(start * rate):int(end * rate) + 1] = share
    closed = spread(gaussian_filter1d(closed, 3))[:, None]
    length = int(1.1 * SOUND)
    tail = random.normal(size=(length, 2)) * np.exp(-np.arange(length) / SOUND * 6)[:, None]
    tail = sosfilt(butter(1, 2500, 'low', fs=SOUND, output='sos'), tail, axis=0)
    tail /= np.sqrt((tail ** 2).sum(0))
    ears += fftconvolve(ears * closed, tail, axes=0)[:count] * 0.55
    ears *= (np.minimum(now / 0.8, 1) * np.minimum((seconds - now) / 1.5, 1))[:, None]
    ears = np.tanh(ears / np.percentile(np.abs(ears), 99.5) * 0.5)
    return (ears * 30_000).astype(np.int16)


def main():
    folder, lap, film = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    pieces = sorted(folder.glob(f'{lap}-???.mp4'))
    if [int(piece.stem[-3:]) for piece in pieces] != list(range(len(pieces))):
        sys.exit('des morceaux manquent')
    frames = sum(int(subprocess.check_output(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v', '-show_entries',
                                              'stream=nb_read_packets', '-of', 'csv=p=0', piece]).strip().strip(b',')) for piece in pieces)
    seconds = frames / FPS
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        (work / 'list.txt').write_text(''.join(f"file '{piece.resolve()}'\n" for piece in pieces))
        with wave.open(str(work / 'sound.wav'), 'wb') as out:
            out.setnchannels(2)
            out.setsampwidth(2)
            out.setframerate(SOUND)
            out.writeframes(soundtrack(lap, seconds).tobytes())
        shown = "alpha='min(1,max(0,min((t-0.6)/0.6,(5.6-t)/0.8)))'"
        drawn = []
        for rank, line in enumerate(TITLES[lap].split('\n')):
            (work / f'{rank}.txt').write_text(line)
            drawn.append(f"drawtext=fontfile={FONT}:textfile={work}/{rank}.txt:fontsize={[52, 28][rank]}:fontcolor=white:shadowcolor=black@.6"
                         f":shadowx=2:shadowy=2:x=90:y={[880, 952][rank]}:{shown}")
        if lap in ALWAYS:
            (work / 'always.txt').write_text(ALWAYS[lap])
            drawn.append(f"drawtext=fontfile={FONT}:textfile={work}/always.txt:fontsize=22:fontcolor=white@.8:shadowcolor=black@.5"
                         f":shadowx=1:shadowy=1:x=w-tw-40:y=h-th-36:enable='gt(t,5.6)'")
        fades = f'fade=in:0:15,fade=out:{frames - 25}:25'
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', work / 'list.txt', '-i', work / 'sound.wav',
                        '-vf', ','.join([*drawn, fades]), '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-maxrate', '16M', '-bufsize', '32M',
                        '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', '-shortest', film], check=True)


if __name__ == '__main__':
    main()
