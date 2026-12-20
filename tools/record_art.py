"""Recover the printed artwork of 26 from local reference footage (OpenCV + numpy).

Only the flat, printed areas are sampled, never the shop geometry or sky. Coordinates
are individual 1920x1080 frame pixels in TL, TR, BR, BL order. The resulting images
use the apparent colours at night; the small covers sit inside separate frames.
"""
from pathlib import Path

import cv2 as cv
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.work' / 'record'
MASTER = ROOT.parent / 'scenes_todo' / '12' / '2025.05.15 Температура（温度）.mp4'


def capture(frame, corners, size=(192, 192)):
    """Track the print itself across neighbouring frames, then reject outliers."""
    w, h = size
    uv = np.float32([(0, 0), (w-1, 0), (w-1, h-1), (0, h-1)])
    corners = np.float32(corners)
    base = cv.cvtColor(frames[frame], cv.COLOR_BGR2GRAY)
    # Seed LK inside the printed surface. Out-of-plane points produce parallax.
    xx, yy = np.meshgrid(np.linspace(.10, .90, 10), np.linspace(.10, .90, 10))
    p = cv.perspectiveTransform(
        np.float32(np.stack((xx*(w-1), yy*(h-1)), -1)).reshape(-1, 1, 2),
        cv.getPerspectiveTransform(uv, corners))
    samples = []
    for i in range(frame-3, frame+4):
        photo = frames[i]
        transform = cv.getPerspectiveTransform(corners, uv)
        if frame != i:
            gray = cv.cvtColor(photo, cv.COLOR_BGR2GRAY)
            q, found, errors = cv.calcOpticalFlowPyrLK(
                base, gray, p, None, winSize=(23, 23), maxLevel=3)
            keep = ((found == 1) & (errors < 10)).ravel()
            if keep.sum() < 20:
                continue
            cam, inliers = cv.estimateAffinePartial2D(
                q[keep], p[keep], ransacReprojThreshold=.75)
            if cam is None or inliers.sum() < 20:
                continue
            transform = transform @ np.vstack((cam, (0, 0, 1)))
        samples.append(cv.warpPerspective(photo, transform, size, flags=cv.INTER_LANCZOS4))
    return np.median(samples, axis=0).astype(np.float32)


def save(name, bgr, strength=.70):
    # Recover edge contrast softened by video compression. Work on luminance
    # only, so subsampled chroma edges are not made more conspicuous.
    luma = cv.cvtColor(bgr, cv.COLOR_BGR2GRAY)
    detail = luma - cv.GaussianBlur(luma, (0, 0), 2.2)
    result = np.clip(bgr + strength * detail[:, :, None], 0, 255)
    ok, png = cv.imencode('.png', np.round(result).astype(np.uint8))
    if not ok:
        raise OSError(name)
    (OUT / (name + '.png')).write_bytes(png.tobytes())


def records():
    upper = [
        (2048, [(1586,22), (1701,23), (1701,138), (1587,136)]),
        (2090, [(1769,140), (1874,144), (1877,253), (1771,251)]),
        (2523, [(99,70), (185,81), (184,165), (98,156)]),
        (2523, [(378,105), (454,114), (454,195), (377,187)])]
    lower = [
        (2045, [(1565,610), (1716,612), (1718,762), (1567,762)]),
        (2077, [(1676,698), (1819,700), (1821,847), (1678,845)]),
        (2523, [(79,523), (191,528), (190,636), (78,634)]),
        (2523, [(284,530), (386,534), (385,640), (282,638)])]
    for i, (frame, corners) in enumerate(upper):
        save(f'upper{i}', capture(frame, corners))
    for i, (frame, corners) in enumerate(lower):
        img = capture(frame, corners)
        # Undo the blue acrylic strip tint on the bottom 59% of the jacket.
        # The actual strip is a separate part in the scene.
        alpha = np.clip((np.arange(192)[:, None, None] - 75.) / 5., 0., 1.)
        if i < 2:
            img += alpha * (img * .34 - [14., 6., 9.])
        else:
            img += alpha * (img * .285 - [14., 7., 10.])
        # Suppress the narrow reflected rim along the strip's upper edge.
        r = np.arange(1, 7, dtype=np.float32)[:, None, None] / 7
        img[75:81] = img[74] * (1 - r) + img[81] * r
        save(f'lower{i}', img, .87)


def prints():
    poster = capture(4159, [(133,95), (418,85), (421,652), (138,640)], (512, 788))
    # Balance the slowly shifting LED tint between the oblique and frontal views.
    save('poster', poster * 1.135 + np.float32([5, 3, 9]))
    # Isolate the LED strokes, throwing away the filmed halo.
    indicator = capture(4159, [(469,173), (508,173), (508,290), (469,290)], (96,288))
    mask = np.clip((indicator[:,:,1:2]-92)/96.,0.,1.)
    save('indicator', np.float32([28,23,18])+mask*np.float32([-23,218,235]))
    side = capture(2581, [(1086,24), (1296,31), (1289,355), (1084,355)], (256, 400))
    # The very top left lies behind a branch. Continue the blue margin there.
    for row in range(36):
        n = max(0, 15 - row // 2)
        side[row, :n] = side[row, n:n+1]
    save('side', side)
    door = capture(2916, [(315,80), (487,81), (494,317), (322,316)], (256, 350))
    save('door', door)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    video = cv.VideoCapture(str(MASTER))
    frames = {}
    for middle in (2045, 2048, 2077, 2090, 2523, 2581, 2916, 4159):
        video.set(cv.CAP_PROP_POS_FRAMES, middle-3)
        for idx in range(middle-3, middle+4):
            ok, frames[idx] = video.read()
            if not ok:
                raise IOError(f'Cannot read frame {idx} of {MASTER}')
    video.release()
    records()
    prints()
