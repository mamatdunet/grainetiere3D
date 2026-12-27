"""The pictures of the trees, from the npm package @dgreenheck/ez-tree 1.1.0: python3 pictures.py <its folder>
Leaves: oak, ash, aspen (yellow there, green here) and bark, side by side. The colour goes on under what is see-through, so
that no pale rim shows from afar. Writes app/src/color/feuilles.webp and ecorce.jpg.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

SOURCE = Path(sys.argv[1]) / 'src' / 'lib' / 'assets'
OUT = Path(__file__).resolve().parents[2] / 'app' / 'src' / 'color'
SIDE = 512
sheet = np.zeros((SIDE, SIDE * 3, 4), 'u1')
for k, name in enumerate(('oak', 'ash', 'aspen')):
    picture = np.asarray(Image.open(SOURCE / 'leaves' / f'{name}_color.png').convert('RGBA')).astype('f4') / 255
    if name == 'aspen':
        grey = picture[..., :3] @ [.4, .5, .1]
        green = np.clip(grey[..., None] * [.62, .78, .30], 0, 1)
        leaf = np.clip((picture[..., 0] - picture[..., 2] - .15) * 5, 0, 1)[..., None]
        picture[..., :3] = picture[..., :3] * (1 - leaf) + green * leaf
    alpha = picture[..., 3]
    _, (j, i) = ndimage.distance_transform_edt(alpha < .8, return_indices=True)
    picture[..., :3] = picture[..., :3][j, i]
    small = lambda channel: np.asarray(Image.fromarray((channel * 255).astype('u1')).resize((SIDE, SIDE), Image.LANCZOS))
    sheet[:, k * SIDE:(k + 1) * SIDE] = np.stack([small(picture[..., c]) for c in range(4)], -1)
Image.fromarray(sheet).save(OUT / 'feuilles.webp', quality=82, alpha_quality=80, exact=True)
Image.open(SOURCE / 'bark' / 'oak_color_1k.jpg').convert('RGB').resize((SIDE, SIDE), Image.LANCZOS).save(OUT / 'ecorce.jpg', quality=80)
print('mean leaf colours', [(sheet[:, k * SIDE:(k + 1) * SIDE][sheet[:, k * SIDE:(k + 1) * SIDE, 3] > 200][:, :3].mean(0)).round() for k in range(3)])
