"""Scene 2. Resolve the upper display's UVs from the matching printed designs."""
import cv2
import numpy as np

from street_signs import VIDEO, OUT, save


def read(index):
    source = OUT.parent / 'before' / 'street' / f'{index}.jpg'
    if not source.is_file():
        source = OUT.parents[1] / 'surfaces' / 'street' / f'{index}.jpg'
    return cv2.imdecode(np.fromfile(str(source), np.uint8), cv2.IMREAD_COLOR)


def lower():
    # First-frame panel-to-film homography from matching print and signature details.
    proj = np.array([[.775887, .024124, -8.04933], [-.265947, 1.17233, -367.162],
                     [-.000146566, -.000068295, 1.]])
    cap = cv2.VideoCapture(str(VIDEO))
    detector = cv2.SIFT_create(contrastThreshold=.018)
    samples = []
    # Track the full sign over a short interval so the foreground petals move
    # across many different UVs. Register only the uncovered pattern details.
    for i in range(38):
        frame = cap.read()[1][:490, 1190:1780]
        b, g, r = cv2.split(frame.astype(np.int16))
        mask = ((r - g > 56) & (b - g > 9) & (r > 176)).astype(np.uint8)
        mask = cv2.dilate(mask, np.ones((9, 9), np.uint8))
        key, desc = detector.detectAndCompute(frame, 1 - mask)
        if not i:
            base, features = key, desc
            motion = np.eye(3)
        else:
            matches = cv2.BFMatcher().knnMatch(features, desc, k=2)
            good = [m for m, n in matches if m.distance < .80 * n.distance]
            if len(good) < 16:
                continue
            src = np.float32([base[m.queryIdx].pt for m in good])
            dst = np.float32([key[m.trainIdx].pt for m in good])
            motion, keep = cv2.findHomography(src, dst, cv2.RANSAC, 1.8)
            if motion is None or keep.sum() < 16:
                continue
        to_uv = np.linalg.inv(motion @ proj)
        out = cv2.warpPerspective(frame, to_uv, (560, 710),
                                  flags=cv2.INTER_CUBIC).astype(np.float32)
        missing = cv2.warpPerspective(mask, to_uv, (560, 710),
                                      flags=cv2.INTER_NEAREST, borderValue=1)
        out[missing > 0] = np.nan
        samples.append(out)
    cap.release()
    stack = np.stack(samples)
    holes = ~np.isfinite(stack[..., 0]).any(0)
    stack[0, holes] = 0.
    return np.nanmedian(stack, axis=0), holes


def patch(shape, points, spread):
    mask = np.zeros(shape[:2], np.float32)
    cv2.fillPoly(mask, [np.int32(points)], 1.)
    return cv2.GaussianBlur(mask, (0, 0), spread)[..., None]


def bake():
    displayed = read(2)[:710].astype(np.float32)
    # Registration from SIFT correspondences in the two original poster designs.
    transform = np.array([[.865414, -.05333, -107.293], [.05333, .865414, -73.702]])
    upper = cv2.warpAffine(read(0), transform, (560, 710),
                           flags=cv2.INTER_CUBIC).astype(np.float32)
    lower_sign, holes = lower()
    upper_mask = patch(displayed.shape, [
        (233, 119), (231, 105), (224, 91), (224, 80), (232, 71), (246, 69),
        (257, 64), (290, 59), (296, 49), (311, 45), (320, 52), (321, 66),
        (328, 75), (331, 86), (332, 99), (324, 104), (340, 132),
        (350, 196), (358, 242), (370, 273), (372, 302), (347, 339),
        (353, 359), (347, 387), (326, 414), (307, 436), (260, 454), (234, 439),
        (202, 378), (169, 281), (205, 211), (224, 195)], 1.6)
    dst = displayed * (1 - upper_mask) + upper * upper_mask
    # The last part of the sleeve lies between the two visible regions.
    # Follow the printed piping as the two UV charts meet in the folds.
    y, x = np.mgrid[:710, :560].astype(np.float32)
    t = np.clip((421 - y) / 102, 0, 1)
    u = np.maximum(x + t * 48, 384 + t * 3)
    v = np.maximum(y, 328 + .226 * u) + 4 * t
    bridge = cv2.remap(lower_sign, u, v, cv2.INTER_LINEAR)
    b = patch(dst.shape, [(341, 343), (377, 326), (400, 318), (394, 344),
                          (402, 375), (426, 401), (460, 423), (430, 450),
                          (373, 442), (365, 398)], 3.3)
    dst = dst * (1 - b) + bridge * b
    k = np.clip((404 - y) / 25, 0, 1)
    p = np.maximum(y, 328 + .226 * x)
    trim = cv2.remap(lower_sign, x - 4 * k, p, cv2.INTER_LINEAR)
    c = patch(dst.shape, [(327, 383), (347, 379), (380, 379),
                          (395, 405), (345, 420), (311, 416)], 2.7)
    dst = dst * (1 - c) + trim * c
    m = patch(displayed.shape, [(212, 380), (315, 388), (380, 415), (433, 426),
                                  (458, 449), (455, 619), (484, 728), (240, 728), (222, 680),
                                  (211, 574)], 2.4)
    m[holes] = 0
    dst = dst * (1 - m) + lower_sign * m
    dst += .36 * (dst - cv2.GaussianBlur(dst, (0, 0), 1.6))
    return cv2.resize(dst[:696], (560, 710), interpolation=cv2.INTER_CUBIC)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    save('portrait', bake())
