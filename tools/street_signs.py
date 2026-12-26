"""Scene 2. Bake the four sign faces in their own local UV coordinates."""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
VIDEO = ROOT.parent / 'scenes_todo' / '11重新建' / '2025.04.30 恋爱幸运曲奇.mp4'
OUT = ROOT / '.work' / 'extend2' / 'maps'


def save(name, bgr):
    data = np.rint(bgr).clip(0, 255).astype(np.uint8)
    ok, encoded = cv2.imencode('.jpg', data, [cv2.IMWRITE_JPEG_QUALITY, 97,
                                              cv2.IMWRITE_JPEG_SAMPLING_FACTOR,
                                              cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
    if not ok:
        raise RuntimeError(name)
    encoded.tofile(str(OUT / (name + '.jpg')))


def uv_samples(video, frame, quads, height, radius):
    """Track the mounting frame in both directions, ignoring dynamic content."""
    video.set(cv2.CAP_PROP_POS_FRAMES, frame - radius)
    frames = [video.read()[1] for _ in range(2 * radius + 1)]
    masks, gray = [], []
    for src in frames:
        b, g, r = cv2.split(src.astype(np.int16))
        # The large foreground petals have far more magenta than either LED.
        m = ((r - g > 76) & (b - g > 15) & (r > 173)).astype(np.uint8)
        masks.append(cv2.dilate(m, np.ones((9, 9), np.uint8)))
        gray.append(cv2.cvtColor(src, cv2.COLOR_BGR2GRAY))
    xy = np.float32([q for _, corners in quads for q in corners])
    x, y, w, h = cv2.boundingRect(xy)
    roi = np.zeros_like(masks[0])
    roi[y-50:y+h+50, x-60:x+w+60] = 1
    keys = cv2.goodFeaturesToTrack(gray[radius], 800, .006, 6,
                                   mask=roi * (1 - masks[radius]))
    samples, fallback = [], []
    for i in range(len(frames)):
        if i == radius:
            matrix = np.eye(3)
        else:
            # Estimate the short camera motion from corresponding static details.
            pts, valid, errors = cv2.calcOpticalFlowPyrLK(
                gray[radius], gray[i], keys, None, winSize=(31, 31), maxLevel=4)
            good = (valid[:, 0] == 1) & (errors[:, 0] < 22.)
            if good.sum() < 14:
                continue
            motion, keep = cv2.estimateAffinePartial2D(
                keys[good], pts[good], method=cv2.RANSAC, ransacReprojThreshold=2.)
            if motion is None or keep.sum() < 12:
                continue
            matrix = np.vstack((motion, (0, 0, 1)))
        parts, raw = [], []
        for width, corners in quads:
            uv = np.float32([(0, 0), (width, 0), (width, height), (0, height)])
            warp = np.linalg.inv(matrix @ cv2.getPerspectiveTransform(uv, np.float32(corners)))
            image = cv2.warpPerspective(frames[i], warp, (width, height),
                                        flags=cv2.INTER_CUBIC).astype(np.float32)
            mask = cv2.warpPerspective(masks[i], warp, (width, height),
                                       flags=cv2.INTER_NEAREST, borderValue=1)
            raw.append(image.copy())
            image[mask > 0] = np.nan
            parts.append(image)
        samples.append(np.hstack(parts))
        fallback.append(np.hstack(raw))
    data = np.stack(samples, 0)
    holes = ~np.isfinite(data).any(axis=0)
    if holes.any():
        data[0, holes] = np.median(np.stack([f[holes] for f in fallback]), axis=0)
    return np.nanmedian(data, axis=0)


def group(video):
    # Two physical faces meet behind the centre of the group.
    image = uv_samples(video, 1890, [
        (290, [(943, 226), (1124, 168), (1124, 425), (944, 439)]),
        (424, [(1124, 168), (1478, 146), (1480, 405), (1124, 425)]),
    ], 340, 10)
    # Exclude the pedestrian at the far edge and the tree below the display.
    image = image[:275, 57:635, :]
    image[:, :68] = image[:, 68:69]
    return image + 1.1 * (image - cv2.GaussianBlur(image, (0, 0), 1.9))


def live(video):
    # Demodulate the filmed LED stripes, then simulate a stable emitter pitch
    # on the sign itself to avoid interference between two moiré patterns.
    image = uv_samples(video, 30, [
        (928, [(1199, 671), (1762, 591), (1774, 807), (1202, 857)]),
    ], 320, 16)
    low = cv2.GaussianBlur(image, (21, 7), 3., sigmaY=.9)
    fine = cv2.GaussianBlur(low, (0, 0), 7.)
    x = np.arange(928)
    stripe = 1. - .125 * np.cos(x * 2 * np.pi / 8)
    return (low + .55 * (low - fine)) * stripe[None, :, None]


def store():
    w, h = 1080, 360
    y, x = np.mgrid[:h, :w] / h
    shade = .52 + .53 * np.sin(y * 2.28) - .11 * (x - 1.5) ** 2
    base = shade[..., None] * (46, 78, 32)
    img = Image.new('L', (w, h))
    font = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 248)
    for i, c in enumerate('便利店'):
        # Each glyph has its own hand-set baseline on the lit board.
        glyph = Image.new('L', img.size)
        pos = ((405,674,935)[i], (169,176,170)[i])
        ImageDraw.Draw(glyph).text(pos, c, font=font, anchor='mm', fill=255, stroke_width=3)
        glyph = glyph.rotate((8,13,-5)[i], center=pos, resample=Image.Resampling.BICUBIC)
        img.paste(255, mask=glyph)
    lit = np.asarray(img).astype(np.float32)[:, :, None] / 255
    for radius, gain in ((31., .17), (9., .22), (2.4, .38)):
        blurred = cv2.GaussianBlur(lit[:, :, 0], (0, 0), radius)
        base += gain * blurred[..., None] * (235, 254, 16)
    return base * (1 - lit) + lit * (248, 255, 17)


def network():
    rng = np.random.default_rng(242)
    w, h = 2048, 512
    y, x = np.mgrid[:h, :w]
    mist = .28 + .16 * np.sin(x * .007 + y * .018)
    image = np.zeros((h, w, 3), np.float32) + (27, 22, 21)
    image += mist[..., None] * (39, 25, 9)
    image += rng.normal(0, 1.6, (h, w))[..., None]
    light = np.zeros_like(image)
    for i in range(150):
        cx, cy = rng.uniform((0, 0), (w, h))
        theta = rng.uniform(-.9, .9)
        size = rng.uniform(20, 450)
        rot = np.array([[np.cos(theta), np.sin(theta)], [-np.sin(theta), np.cos(theta)]])
        col = rng.choice([(112, 99, 56), (155, 133, 118), (205, 185, 24), (137, 77, 16)])
        color = (col * rng.uniform(.25, 1.)).tolist()
        points = (np.array([[0, 0], [size, 0], [size * .72, rng.uniform(-49, 68)]])
                  @ rot + [cx - .5 * size, cy]).astype(np.int32)
        if i % 4:
            cv2.polylines(light, [points], i % 2 == 0, color, int(rng.integers(1, 5)))
        else:
            points[1] = (points[1] * .32 + points[0] * .68).astype(np.int32)
            cv2.fillConvexPoly(light, points, color)
    image += .7 * cv2.GaussianBlur(light, (0, 0), 8.) + .9 * light
    return image.astype(np.float32)


def flyers():
    """Only the four small door decals. The rest is modeled glazing."""
    video = cv2.VideoCapture(str(ROOT.parent/'scenes_todo'/'1'/'2026.01.22 Stuck with U.mp4'))
    video.set(cv2.CAP_PROP_POS_MSEC,50000)
    ok, frame = video.read()
    video.release()
    if not ok:
        raise IOError('B50')
    for i,(x,y) in enumerate(((240,215),(276,212),(245,264),(281,260))):
        src = np.float32([(x,y),(x+31,y-3),(x+35,y+39),(x+4,y+42)])*frame.shape[1]/1160
        warp = cv2.getPerspectiveTransform(src,np.float32(((0,0),(64,0),(64,88),(0,88))))
        save('flyer'+str(i),cv2.warpPerspective(frame,warp,(64,88)))


if __name__ == '__main__':
    flyers()
    OUT.mkdir(parents=True, exist_ok=True)
    video = cv2.VideoCapture(str(VIDEO))
    if not video.isOpened():
        raise FileNotFoundError(VIDEO)
    save('store', store())
    save('network', network())
    save('live', live(video))
    save('group', group(video))
    video.release()
