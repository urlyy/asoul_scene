"""Fit low-frequency corrections to baked indirect light, in world coordinates.

Inputs are matched Blender and uncorrected WebGL images and floating-point
surface positions from tools/calibration/. Install numpy, scipy and pillow.
Run python tools/fit_irradiance.py [scene numbers]. View 3 is held out.
"""
import argparse
import base64
import json
import os

import numpy as np
from PIL import Image
from scipy.sparse import csr_matrix

from scene_catalog import ROOT, load_catalog, select_scenes

WORK = ROOT / os.environ.get('CALIBRATION_ROOT', '.work')
CAPTURES = WORK / 'calibration'
SIZE = np.array([22, 14, 22])
COUNT = SIZE.prod()


def image(path):
    with Image.open(path) as frame:
        return np.asarray(frame.convert('RGB').resize((480, 270), Image.Resampling.LANCZOS),
                          dtype=np.float32).reshape(-1, 3) / 255.


def linear(pixel):
    return np.where(pixel <= .04045, pixel / 12.92, ((pixel + .055) / 1.055)**2.4)


def samples(code, view):
    prefix = f'{code}-{view}'
    positions = np.fromfile(WORK / f'worldPos/{prefix}.bin', '<f4').reshape(-1, 3)
    reference = image(CAPTURES / f'{prefix}-blender.jpg' if view else ROOT / f'public/stills/{code}.jpg')
    web = image(CAPTURES / f'{prefix}-web.jpg')
    # Discard empty pixels and incomplete edges. The browser uses the original
    # lamp response at HDR peaks, even if the reference is clipped there.
    valid = np.isfinite(positions).all(axis=1) & (web.max(axis=1) < .95) & (reference.max(axis=1) < .99)
    if not valid.any():
        raise ValueError(f'No usable samples for {prefix}. Check the camera pose and exposure.')
    return positions[valid], web[valid], reference[valid]


def basis(p, center, scale):
    # Compactify the far field so a large sky dome does not consume the
    # resolution needed by furniture. This mapping is also used in GLSL.
    offset = p - center
    uvw = .5 + .5 * offset / (scale + np.abs(offset))
    grid = uvw * (SIZE - 1)
    lo = np.minimum(np.floor(grid).astype(np.int32), SIZE - 2)
    f = grid - lo
    corners = np.indices((2, 2, 2)).reshape(3, -1).T
    strides = np.array([1, SIZE[0], SIZE[0] * SIZE[1]])
    index = (lo @ strides)[:, None] + (corners @ strides)
    weights = np.ones_like(index, dtype=np.float32)
    for axis in range(3):
        weights *= np.where(corners[:, axis], f[:, axis, None], 1. - f[:, axis, None])
    return csr_matrix((weights.ravel(), index.ravel(), np.arange(0, index.size+1, 8)),
                      shape=(len(grid), COUNT))


def solve(A, web, reference):
    # Robust, regularized least squares on log2 RGB gains. The row sums of
    # A'WA bound its diagonal, so each update is a weighted residual splat.
    src, dst = linear(web), linear(reference)
    target = np.clip(np.log2((dst + .003) / (src + .003)), -1.4, 1.4)
    confidence = np.clip(web * 4., .1, 1.) / (1. + (np.abs(web-reference) / .13)**2)
    field = np.zeros((COUNT, 3), np.float32)
    T = A.T.tocsr()
    for _ in range(7):
        delta = target - A @ field
        weight = confidence / np.sqrt(1. + (delta / .18)**2)
        # Weak zero prior and a six-neighbour smoothness term suppress
        # unsupported corrections in volumes never seen during calibration.
        volume = field.reshape(*SIZE[::-1], 3)
        padded = np.pad(volume, [(1, 1)]*3 + [(0, 0)], mode='edge')
        neighbours = sum(np.roll(padded, s, axis=a)[1:-1, 1:-1, 1:-1]
                         for a in range(3) for s in (-1, 1)).reshape(-1, 3)
        field += (T @ (weight * delta) + 1.5 * neighbours - 13. * field) / (T @ weight + 13.)
        field = np.clip(field, -.72, .85)
    return field


def fit(code):
    sets = [samples(code, v) for v in range(4)]
    points, web, ref = [np.concatenate(blocks)[::2] for blocks in zip(*sets[:3])]
    center = np.median(points, axis=0)
    scale = np.maximum(np.median(np.abs(points - center), axis=0)*1.6, .6)
    field = solve(basis(points, center, scale), web, ref)
    # Quantize to 1/128 stop. Empty cells encode exactly neutral light.
    pixels = np.rint(field * 128 + 128).astype(np.uint8)
    errors = []
    for p, x, y in sets:
        gain = basis(p, center, scale) @ (pixels.astype(np.float32) / 128 - 1.)
        shifted = linear(x) * np.exp2(gain)
        prediction = np.where(shifted <= .0031308, shifted*12.92, 1.055*shifted**(1/2.4)-.055)
        errors.append([np.mean(abs(x-y))*255., np.mean(abs(prediction-y))*255.])
    path = ROOT / f'src/indirect/{code}.json'
    path.parent.mkdir(exist_ok=True)
    payload = dict(size=SIZE.tolist(), center=center.tolist(), scale=scale.tolist(),
                   rgb=base64.b64encode(pixels.tobytes()).decode('ascii'))
    path.write_text(json.dumps(payload, indent=2, allow_nan=False)+'\n', encoding='utf8')
    print(code, ' '.join(f'{a:.2f}->{b:.2f}' for a,b in errors), flush=True)


def measure(code):
    """Compare actual, full-frame WebGL outputs. Include highlights and water."""
    errors = []
    for v in range(4):
        prefix = f'{code}-{v}'
        ref = image(CAPTURES / f'{prefix}-blender.jpg' if v else ROOT / f'public/stills/{code}.jpg')
        errors.append([np.abs(image(CAPTURES / f'{prefix}-{s}.jpg') - ref).mean() * 255
                       for s in ('web', 'corrected')])
    print(code, ' '.join(f'{a:.3f}->{b:.3f}' for a, b in errors))
    return errors


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('codes', nargs='*')
    parser.add_argument('--verify', action='store_true', help='Measure corrected images without fitting')
    args = parser.parse_args()
    codes = [s['code'] for s in select_scenes(load_catalog(), args.codes)]
    if not codes:
        parser.error('Specify the scene numbers to calibrate.')
    if args.verify:
        scores = np.array([measure(code) for code in codes])
        print('mean absolute RGB error, 0-255', scores.mean(axis=(0, 1)))
        print('held-out view', scores[:, 3].mean(axis=0))
    else:
        for number in codes:
            fit(number)
