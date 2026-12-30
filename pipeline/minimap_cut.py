"""Cut the pictures of minimap_color.mjs out along the edge of the site, and write them small enough for the page.

    python minimap_cut.py <folder of minimap_color.mjs> <app/src>
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

SITE = [(-44, -13), (-22, -18), (16, -30), (26, -32), (46, -22), (52, 25), (47, 45), (27, 50), (-25, 54), (-30, 46), (-46, 8)]
# Around the buildings, along their own axes.
ABBEY = [(-39, -24), (35, -24), (35, 53), (-29, 53), (-34, 30)]
GROUND, EDGE = -1.8, 0.9


def main(folder, out):
    folder, out = Path(folder), Path(out)
    plan = json.loads((folder / 'minimap.json').read_text())
    cos, sin = np.cos(plan['axis']), np.sin(plan['axis'])
    for state in ('today', 'rebuilt', 'projet'):
        if not (folder / f'{state}-ground.png').exists():
            continue
        picture = Image.open(folder / f'{state}-ground.png').convert('RGBA')
        sharp = picture.width / plan['width']

        def spot(x, y, z):
            u, v = x * cos + y * sin, -x * sin + y * cos
            return (((u - v) * np.cos(np.pi / 6) - plan['left']) * plan['scale'] + plan['pad']) * sharp, ((-(u + v) / 2 - z - plan['high']) * plan['scale'] + plan['pad']) * sharp

        site = Image.new('L', picture.size)
        ImageDraw.Draw(site).polygon([spot(x, y, GROUND) for x, y in SITE], fill=255)
        # The buildings rise above the edge of the site; the plants beyond it are left out.
        walls = np.array(Image.open(folder / f'{state}-walls.png').convert('RGBA')).astype(int)
        # Grey stone may be slightly greener than red, but never far from blue as leaves are.
        stone = (walls[..., 3] > 0) & ((walls[..., 0] >= walls[..., 1]) | (walls[..., 1] - walls[..., 2] < 24) & (walls[..., 1] - walls[..., 0] < 10) & (walls[..., 1] > 50))
        labels, _ = ndimage.label(ndimage.binary_opening(stone, iterations=2))
        sizes = np.bincount(labels.ravel())
        built = np.isin(labels, np.flatnonzero(sizes > 4000)[1:])
        # Nor the farm and the road, that stand beyond it: only what rises from where the abbey stands.
        stands = Image.new('L', picture.size)
        for z in range(-3, 32 if state == 'rebuilt' else 12):
            ImageDraw.Draw(stands).polygon([spot(u * cos - v * sin, u * sin + v * cos, z) for u, v in ABBEY], fill=255)
        built &= np.array(stands) > 0
        built = ndimage.binary_fill_holes(ndimage.binary_closing(built, iterations=3))
        shape = Image.fromarray(np.where(built | (np.array(site) > 0), 255, 0).astype('uint8')).filter(ImageFilter.GaussianBlur(0.8))
        pixels = np.array(picture)
        pixels[..., 3] = np.minimum(np.array(shape), pixels[..., 3])
        # The site is a slab: its edge shows below.
        slab = Image.new('RGBA', picture.size)
        draw = ImageDraw.Draw(slab)
        low = [spot(x, y, GROUND - EDGE) for x, y in SITE]
        high = [spot(x, y, GROUND) for x, y in SITE]
        for k in range(len(SITE)):
            j = (k + 1) % len(SITE)
            draw.polygon([high[k], high[j], low[j], low[k]], fill=(74, 66, 52, 255))
        Image.alpha_composite(slab, Image.fromarray(pixels)).save(out / f'minimap-{state}.webp', quality=82, method=6)
    (out / 'minimap.json').write_text(json.dumps(plan))


if __name__ == '__main__':
    main(*sys.argv[1:3])
