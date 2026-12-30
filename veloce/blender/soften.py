"""Card renders: turn the hard studio shadow into a contact shadow that dies away from the car, then encode webp.
python soften.py out-dir file.png ..."""
import sys, os
import numpy as np
from PIL import Image, ImageFilter


def soften(im, reach=.032):
    a = np.asarray(im.convert('RGBA')).astype(np.float32); h, w = a.shape[:2]; al = a[..., 3] / 255; lum = a[..., :3].max(2)
    car = (al > .992) & (lum > 16); solid = np.asarray(Image.fromarray((car * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5))) > 0
    rows = np.arange(h)[:, None]; low = np.where(solid.any(0), (solid * rows).max(0), 0).astype(np.float32); k = max(3, w // 60) | 1
    low = np.array([low[max(0, i - k):i + k + 1].max() for i in range(w)]); low = np.convolve(np.pad(low, k, 'edge'), np.ones(2 * k + 1) / (2 * k + 1), 'valid')
    d = np.clip(rows - low[None] + h * .012, 0, None) / (w * reach); fade = np.exp(-d * 1.1); shadow = np.clip((22 - lum) / 14, 0, 1) * (rows > low[None] - h * .012)
    a[..., 3] *= 1 - shadow * (1 - fade); return Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA')


def save(png, out):
    n = os.path.basename(png)[:-4]; im = soften(Image.open(png)); f = os.path.join(out, f'{n}.webp'); im.save(f, quality=88, method=6); return f, im


if __name__ == '__main__':
    for p in sys.argv[2:]: print(save(p, sys.argv[1])[0])
