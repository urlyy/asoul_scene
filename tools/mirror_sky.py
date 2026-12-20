"""Generate the upper sky for 29. Run locally with Python, NumPy and OpenCV.

Only scalar measurements of cloud cover are taken from the source. Azimuth
zero looks down -Z, positive toward +X. No scene geometry or reflected image
is included in the panorama. Both the view and the lake sample this sky.
"""
from pathlib import Path

import cv2
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
WIDTH = 8192
PPD = WIDTH / 360
TOP = 40
H = round(TOP * PPD)


def ramp(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lerp(a, b, weight):
    return a + (b - a) * weight


def noise(rng, x, y, sx, sy):
    """Periodic in azimuth. Amplitudes and wavelengths in degrees."""
    nx = int(round(360 / sx))
    field = rng.standard_normal((int(TOP / sy) + 6, nx), dtype=np.float32)
    return cv2.remap(field, x * (nx / WIDTH), y / (PPD * sy) + 2,
                     cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP)


def cover_measurements(az, elev):
    """Estimate an angular density field at ~0.12 degree resolution.

    The common horizon and cloud knots constrain yaw and focal length.
    The last three columns exclude the entire foreground and its halo.
    """
    # frame, yaw, horizon, focal length, left, right, cut height
    views = [
        (156, 0, 398, 1483.64, 744, 980, 300),
        (2026, -3.98, 546.8, 1492, 730, 1050, 335),
        (2818, -23.37, 350.8, 1506, 776, 1080, 212),
        (4578, -0.97, 302.9, 1491, 0, 0, 400),
        (5106, -15.84, 492.8, 1485, 880, 1040, 380),
        (5634, 1.69, 545.7, 1492, 806, 1123, 335),
        (5722, -3.55, 577, 1492, 457, 1060, 172),
    ]
    source = next((ROOT.parent / "scenes_todo" / "21").glob("cheer*mp4"))
    cap = cv2.VideoCapture(str(source))
    if (cap.get(3), cap.get(4)) != (1920, 1080):
        raise ValueError(f"Unexpected source dimensions for {source}")
    sums = np.zeros_like(az)
    weights = np.zeros_like(az)
    slope = np.tan(np.radians(elev))
    for frame, yaw, horizon, f, left, right, top in views:
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame)
        ok, pixels = cap.read()
        if not ok:
            raise RuntimeError(f"Cannot read frame {frame}")
        pitch = np.arctan((540 - horizon) / f)
        c, s = np.float32(np.cos(pitch)), np.float32(np.sin(pitch))
        a = np.radians(az - yaw)
        forward = np.cos(a)
        depth = forward * c - slope * s
        u = 960 + np.sin(a) * f / depth
        v = 540 - f * (forward * s + slope * c) / depth
        margin = np.minimum(u, 1919 - u)
        weight = ramp(10, 65, margin) * ramp(8, 38, v)
        weight *= ramp(25, 39, horizon - v)
        weight *= ramp(3, 25, np.maximum(np.maximum(left - u, u - right), top - v))
        # Red is most sensitive to opacity in the blue sky. Retain only
        # coarse density, suppressing codec blocks and sub-pixel glints.
        measurement = cv2.GaussianBlur(pixels[:, :, 2], (9, 9), 1.8)
        density = cv2.remap(measurement, u, v, cv2.INTER_LINEAR)
        weight *= 3 if frame == 156 else 1
        sums += weight * density
        weights += weight
    cap.release()
    # Conceal the rectangular boundary of the measurements where the
    # leftmost two lenses run out of usable sky at different elevations.
    distance = cv2.distanceTransform((weights > .16).astype('uint8'), cv2.DIST_L2, 5)
    feather = ramp(0, 23, distance)
    feather = lerp(1, feather, ramp(-29, -43, az) * ramp(5, 8, elev))
    return sums / np.maximum(weights, 1e-5), ramp(0, .82, weights) * feather


def measure_front():
    az, el = np.meshgrid(np.linspace(-63, 45, 901, dtype='f'),
                         np.linspace(0, 24, 201, dtype='f'))
    return cover_measurements(az, el)


def high_mist(rng, shape):
    """Soft high wisps, evaluated on a plane to close the meridian and pole."""
    h, w = shape
    y, x = np.indices((h // 4, w // 4), dtype='f')
    distance = y / (h // 4)
    phi = 2 * np.pi * x / (w // 4)
    u = np.sin(phi) * distance
    v = np.cos(phi) * distance
    mist = 0
    for factor in [1, 2, 4, 8, 16]:
        grid = rng.standard_normal((80 * factor, 9 * factor), dtype='f')
        mist += cv2.remap(grid, (1 + u) * (4 * factor), (1 + v) * (39 * factor),
                          cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP) / factor**.7
    mist = (5.6 * ramp(.25, 2.1, mist) + 2.1 * mist) * ramp(1, .76, distance)
    return cv2.resize(mist, (w, h), interpolation=cv2.INTER_CUBIC)


def puff_layer(rng, cloud_groups, x, y, warp_x, warp_y, texture, bright):
    """Paint overlapping cloud banks using lobes with displaced outlines."""
    layer = np.zeros_like(x)
    alpha = np.zeros_like(x)
    for cx, cy, radius in cloud_groups:
        lobes = [(cx, cy, radius, 1)]
        for _ in range(15):
            dx = rng.uniform(-2.15, 2.15)
            scale = rng.uniform(.23, .76) * (1 - .14 * abs(dx))
            dy = rng.uniform(-.34, .62) - .18 * abs(dx)
            lobes.append((cx + dx * radius, cy + dy * radius, scale * radius,
                          rng.uniform(.65, 1.05)))
        lobes.sort(key=lambda p: -p[1])
        for ax, ay, r, aspect in lobes:
            rx, ry = r * 1.26, r * aspect
            u = (ax + 180) * PPD
            v = ay * PPD - .5
            a = max(0, int(v - ry * PPD) - 5)
            b = min(H, int(v + ry * PPD) + 6)
            if a >= b:
                continue
            for center in (u, u - WIDTH, u + WIDTH):
                l = max(0, int(center - rx * PPD) - 5)
                h = min(WIDTH, int(center + rx * PPD) + 6)
                if l >= h:
                    continue
                roi = np.s_[a:b, l:h]
                dx = (x[roi] - center) / (rx * PPD)
                dy = (y[roi] - v) / (ry * PPD)
                d = 1 - np.sqrt(dx * dx + dy * dy)
                blend = ramp(-.04, min(.5, .08 + .28 / max(.1, r)), d)
                light = .8 * dy + .52 * dx
                rim = ramp(.23, .94, light + .06 * texture[roi])
                mass = 201 + bright + light * 14 + rim * 23 + 6 * texture[roi]
                layer[roi] = lerp(layer[roi], np.minimum(mass, 251), blend)
                alpha[roi] = lerp(alpha[roi], 1, blend)
    mx = x + PPD * warp_x
    my = y + PPD * warp_y
    def soften(im):
        warped = cv2.remap(im, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        return cv2.GaussianBlur(np.pad(warped, ((0, 0), (12, 12)), mode="wrap"),
                                (0, 0), PPD * .127)[:, 12:-12]
    return soften(layer), soften(alpha)


def windblown_crest(sky, az, el, warp_x, warp_y, texture):
    """Reconstruct the loose illuminated cap at 18 to 27 degrees."""
    roi = np.s_[int(15 * PPD):int(35 * PPD), int(155 * PPD):int(205 * PPD)]
    a, e, tx, ty, detail = (t[roi] for t in (az, el, warp_x, warp_y, texture))
    field = sky[roi].copy()
    # The left side dissolves into haze. The lit right edge separates from
    # the main mass in a flattened tuft, followed by a much thinner streak.
    for cx, cy, rx, ry, slope, opacity, tone in [
        (-5, 19, 10, 7, 0, .48, 189),
        (-6, 21, 7.6, 7, -.15, .70, 198),
        (-9, 24.2, 6.4, 4.6, -.22, .50, 196),
        (-13.6, 24.7, 5.5, .94, -.5, .36, 226),
        (-18.5, 23.5, 4.1, .45, -.52, .34, 212),
        (-3.8, 19, 7, 6.8, -.17, .84, 205),
        (-3.2, 24, 5.5, 4, -.55, .62, 217),
        (1.8, 22, 1.7, 5, .48, .94, 250),
        (3.2, 19.2, 2, 2.1, .23, .70, 249),
        (5.6, 21.4, 1.65, 1.12, -.54, .65, 224),
        (5.4, 24.4, 5.2, 1.12, .47, .64, 212),
        (9.2, 25.5, 5.2, .6, .31, .46, 231),
        (11.8, 25.1, 2.3, .65, .37, .26, 202),
    ]:
        dx = (a - cx + .61 * tx) / rx
        dy = (e - cy - slope * (a - cx) + .38 * ty) / ry
        mask = ramp(1.62, .18, dx * dx + dy * dy + .18 * detail)
        field = lerp(field, tone + detail * 7, opacity * mask)
    sky[roi] = lerp(sky[roi], field, ramp(16.7, 19, e) * ramp(34, 29, e)
                    * ramp(-24, -21, a) * ramp(23, 20, a))


def panorama():
    density, measured = measure_front()
    rng = np.random.default_rng(29)
    y, x = np.indices((H, WIDTH), dtype='f')
    az = (x + .5) / PPD - 180
    el = (y + .5) / PPD

    def fbm(sx, sy, levels=5, decay=.55):
        out = np.zeros_like(x)
        for i in range(levels):
            out += noise(rng, x, y, sx / 2**i, sy / 2**i) * decay**i
        return out

    warp_x = .69 * fbm(2.85, 2.35) + .08 * fbm(.39, .43, 3)
    warp_y = .58 * fbm(2.82, 2.6) + .09 * fbm(.4, .38, 3)
    texture = fbm(2.4, 1.45)
    sky = np.interp(el, [0, 3, 6, 9, 13, 19, 24, 32, 40],
                    [188, 145, 122, 99, 78, 65, 59, 52, 47]).astype('f')
    sky += 5 * fbm(24, 8) + 2 * fbm(3, 1)
    # Slender cirrus above the large cumulus, crossing the visible left gap.
    hazy = fbm(12, .85)
    sky += (10 * ramp(.2, 2.3, hazy) + 15 * ramp(1.55, 2.65, hazy))
    trail = el - (16.3 - .324 * (az + 32)) + .17 * warp_y
    sky += 60 * np.exp(-np.square(trail / .39)) * ramp(-59, -27, az) * ramp(-7, -16, az)
    # Larger rear groups and broken front banks, including the cloud crown
    # rising above the measured region at centre.
    groups = [
        [(-172, 13, 9), (-143, 10, 7), (-108, 11, 8), (-73, 14, 9),
         (-4.6, 17.8, 9.2), (-1, 22, 4), (24, 9, 5.4), (44, 9.8, 5.7),
         (67, 9, 5), (102, 14, 10), (133, 10, 6.5), (162, 11, 6)],
        [(i + rng.uniform(-4, 4), rng.uniform(4, 8), rng.uniform(3, 6.5))
         for i in range(-175, 180, 13)],
        [(i + rng.uniform(-2, 2), rng.uniform(3, 4), rng.uniform(1.7, 3.4))
         for i in range(-177, 180, 6)]
    ]
    for i, row in enumerate(groups):
        color, alpha = puff_layer(rng, row, x, y, warp_x / (i + 1), warp_y / (i + 1),
                                  texture, 2 + 8 * i)
        falloff = ramp(.85, 3, el) * ramp(35, 29, el)
        if i == 0:
            contour = ((az + 4.5 + .86 * warp_x) / 10.5)**2 + ((el - 15 + .78 * warp_y) / 7.6)**2
            crown = ramp(1.6, .75, contour) * ramp(22.6, 17, el)
            falloff *= lerp(1, crown, ramp(-35, -23, az) * ramp(25, 12, az))
        sky = sky * (1 - alpha * falloff) + color * falloff
    windblown_crest(sky, az, el, warp_x, warp_y, texture)
    # Diffuse backlit banks on the reverse side of the panorama.
    padded = np.pad(sky, ((0, 0), (22, 22)), mode="wrap")
    soft = cv2.GaussianBlur(padded, (0, 0), .24 * PPD)[:, 22:-22]
    sky = lerp(sky, soft, .72 * ramp(45, 130, np.abs(az)) * ramp(6, 12, el))
    # Transition to the calibrated angular cover with a soft, irregular edge.
    mx = (az + 63 + .11 * warp_x) / .12
    my = (el + .1 * warp_y) / .12
    ref, w = [cv2.remap(ch, mx, my, cv2.INTER_CUBIC) for ch in (density, measured)]
    w *= (ramp(-55, -44, az + warp_x) * ramp(33.7, 29.6, az + .75 * warp_x)
          * ramp(20, 17.9, el + warp_y * .42))
    front = ref + 2.15 * texture + .24 * (ref - cv2.GaussianBlur(ref, (0, 0), 5))
    sky = lerp(sky, front, np.clip(w, 0, 1))
    horizon = 215 + 12 * fbm(12, .75, 3) - 19 * ramp(.08, 1.6, el)
    sky = lerp(222, lerp(horizon, sky, ramp(.85, 2.15, el)), ramp(0, .66, el))
    sky = lerp(sky, 47, ramp(33, 40, el))
    # A cool blue base with pale highlights and a hint of lavender in white.
    key = [35, 48, 66, 85, 105, 125, 147, 166, 188, 212, 228, 244, 252]
    green = [73, 95, 119, 141, 162, 181, 193, 208, 221, 233, 241, 247, 249]
    blue = [145, 163, 181, 201, 217, 226, 232, 239, 246, 251, 254, 254, 255]
    sky = sky.clip(35, 252)
    out = np.empty((WIDTH // 2, WIDTH, 3), dtype=np.uint8)
    out[WIDTH // 4:] = [253, 238, 222]
    mist = high_mist(rng, (WIDTH // 4 - H, WIDTH))
    for k, pal in enumerate([blue, green, key]):
        val = np.interp(sky, key, pal)
        if k == 1:
            val += ramp(9, 2, el) * ramp(239, 145, sky) * 7
        out[WIDTH // 4 - H:WIDTH // 4, :, k] = np.rint(val[::-1]).clip(0, 255)
        alt = np.linspace(90, 40, WIDTH // 4 - H)
        zenith = np.interp(47, key, pal) - [15, 17, 9][k] * ramp(40, 88, alt)
        out[:WIDTH // 4 - H, :, k] = np.rint(zenith[:, None] + mist)
    return out


if __name__ == "__main__":
    path = ROOT / ".work" / "mirror" / "sky.jpg"
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, encoded = cv2.imencode(".jpg", panorama(), [cv2.IMWRITE_JPEG_QUALITY, 96])
    if not ok:
        raise RuntimeError(f"Cannot save {path}")
    path.write_bytes(encoded)
    print(path)
