"""Scene 32. Recessed windows, rails and tied, pleated curtains."""
from math import cos, sin, pi, exp

import cv2
import numpy as np

import scene32_windows_outside
from scene32_wood import timber

TRACK_X = 3.645


def _weave(m):
    # Two crossed yarn directions, with soft slubs and fine stitches.
    rng = np.random.default_rng(3211)
    w, h = 512, 1024
    y, x = np.indices((h, w))
    warp = np.cos(x * pi / 2)
    weft = np.sin(y * pi * 2 / 5)
    tint = (246 + (warp + weft) * 2 + warp * weft
            + rng.normal(0, 1.1, (h, w))
            + rng.normal(0, 1.5, (1, w))
            + cv2.resize(rng.normal(0, 1., (8, 240)), (w, h)))
    for line in (6, 9, h - 10, h - 7):
        tint[line] += np.where(x[line] % 7 > 4, 1, -7)
    return m.texture('Linen', np.repeat(tint.clip(0, 255).astype('uint8')[:, :, None], 3, 2), quality=100)


def _curtain(m, cloth, edge, side, phase):
    # A closed section around each gathered bundle. Varying the section
    # towards the rail lets the cloth fan out while keeping the hem vertical.
    n = 96
    first = phase == 0
    mid = 1.294 if first else 1.321
    bottom = .595 if first else .61
    top = 3.041
    center = TRACK_X

    def section(y):
        u = max(0., (y - mid) / (top - mid))
        lower = max(0., (mid - y) / (mid - bottom))
        pinch = exp(-((y - mid) / .092) ** 2)
        w = (.236 if first else .182 if side < 0 else .158) + .013 * lower ** .76
        w += (.126 if first else .197) * u ** 1.4 - .009 * pinch
        r = .071 + .005 * lower + .009 * u - .008 * pinch
        z = edge + side * (w + .017 - .018 * lower + .028 * u)
        return r, w, z, pinch

    def loft(name, levels, func, closed):
        verts, uv, col, faces = [], [], [], []
        for j, level in enumerate(levels):
            for i in range(n + 1):
                p, rgb, v = func(i / n * 2 * pi, level)
                verts.append(p)
                uv.append((i / n, v))
                col.append(rgb)
                if i and j:
                    k = len(verts) - 1
                    faces.append((k - n - 2, k - n - 1, k, k - 1)[::side])
        if closed:
            # The pleats make the rim concave. Bridge corresponding folds
            # across the depth instead of using a self-overlapping fan.
            for j, sign in ((0, -1), (len(levels) - 1, 1)):
                base = j * (n + 1)
                for i in range(-n // 4, n // 4):
                    ids = [i, i + 1, n // 2 - i - 1, n // 2 - i]
                    face = tuple(dict.fromkeys(base + k % n for k in ids))
                    faces.append(face[::sign * side])
        m.mesh(name, verts, faces, col, tex=cloth, uv=uv)

    def fold(a, h):
        r, w, z, pinch = section(h)
        b = sin(a)
        c = cos(a)
        t = (h - bottom) / (top - bottom)
        s = b + .045 * sin(phase + t * 4. + a * 3.) + .045 * t
        pleat = cos(4 * pi * s + .22 * sin(a * 7 + phase) + .62 * phase + .2)
        ridge = cos(8 * pi * s + .53 * phase + .4) * .35
        detail = (pleat + ridge) * (1 - .88 * pinch)
        x = center - c * (r + .014 * detail)
        z += side * w * b
        y = h + .009 * (cos(a * 9 + phase) + .65 * sin(a * 4)) * max(0, 1 - t * 10)
        # Backlight is strongest on the exposed edge, with the gathered
        # shadow fading upwards and a soft hem at the bottom.
        edge_light = max(0, b) ** 6
        sky = exp(-((h - 1.92) / .65) ** 2)
        light = ((7 + 4 * t) * pleat + 8 * ridge + 4 * cos(a * 3 + phase)
                 - 10 * pinch - 9 * exp(-((h - 3.02) / .11) ** 2)
                 + 5 * sky - 4 * (1 - t)
                 - 6 * exp(-((h - bottom - .017) / .005) ** 2)
                 + max(0, -c) * 36 + 2 * cos(19 * a + .9 * t))
        if first:
            # The two slanting shadows stay on the folds at the sunlit edge.
            height = h - .76 * (x - center) - .28 * (z - edge - .44)
            shade = (exp(-((height - 1.068) / .041)**4)
                     + exp(-((height - 1.281) / .042)**4))
            light += edge_light * (58 + 27 * sky - 25 * t**3) * (1 - .94 * shade)
            light += 9 * exp(-((h - 1.79) / .4)**2)
            warm = .3 + 2 * edge_light + 2.7 * sky - 1.6 * t
        else:
            light += 17 * max(-b, 0)**7 - 7 - 6 * edge_light
            warm = -1.8
        return (x, y, z), (115 + light + 2 * warm, 113 + light + warm, 115 + light), 1 - t

    levels = [bottom, bottom+.012, bottom+.017, bottom+.022, .70, .85]
    if first:
        levels.extend(np.linspace(.89, 1.408, 29))
    else:
        levels.extend([1.07, mid-.14, mid-.091, mid-.056, mid-.03, mid,
                       mid+.03, mid+.056, mid+.089])
    levels.extend([mid+.14, 1.58, 1.70, 1.84, 2., 2.18, 2.34, 2.52,
                   2.7, 2.86, 2.96, 3.01, 3.03, top])
    loft('Pleated curtains', levels, fold, True)

    def belt(a, level):
        d, allowance, bevel = level
        y = mid + d
        r, w, z, _ = section(y)
        b = sin(a)
        c = cos(a)
        x = center - c * (r + allowance)
        z += side * (w + allowance) * b
        glow = 3 * c + 2 * sin(3 * a) + bevel + 24 * max(-c, 0)
        if first:
            height = y - .76 * (x - center) - .28 * (z - edge - .44)
            glow += 66 * max(b, 0)**6 * (1 - exp(-((height - 1.281) / .042)**4))
        else:
            glow += 4 + 8 * max(-b, 0)**8
        return (x, y, z), (116 + glow, 114 + glow, 117 + glow), .5 - d * 9

    loft('Curtain ties', [(-.053, -.015, -28), (-.053, .009, -12), (-.05, .013, 5),
                          (-.045, .013, -3), (-.04, .013, 1), (0, .016, 0),
                          (.04, .013, 1), (.045, .013, -2), (.05, .013, 5),
                          (.053, .009, 2), (.053, -.015, -15)], belt, False)

    # Sliding runners under the curtain track.
    r, w, z, _ = section(top)
    for dz in np.linspace(-w + .03, w - .03, 9):
        m.box('Curtain runners', (center, 3.059, z + dz), (.023, .044, .023), '#b8b5b0')


def _bevel(m, name, a, b, x, y, dx, dy, base, reflection, tex=None):
    """Closed rail with a narrow, softly lit chamfer facing the room."""
    low, high = y - dy / 2, y + dy / 2
    left, right = x - dx / 2, x + dx / 2
    profile = [(left, low), (left, high - .006), (left + .004, high - .001),
               (left + .006, high), (right, high), (right, low)]
    base = np.array(base) * (255 / 230 if tex is not None else 1)
    tint = [base - 5, base, np.array(reflection), base + 49, base + 34, base - 7]
    # The full height of the slope is sampled, so the highlight fades
    # instead of becoming a row of high-contrast dots at grazing incidence.
    for i in range(len(profile)):
        j = (i + 1) % len(profile)
        points = [(*profile[k], z) for k, z in [(i, a), (i, b), (j, b), (j, a)]]
        uv = [(.5 * pz, -py - (px - left)) for px, py, pz in points]
        m.quad(name, points, [tint[i], tint[i], tint[j], tint[j]], tex=tex, uv=uv,
               double=False)
    for z, sign in ((a, 1), (b, -1)):
        m.mesh(name, [(px, py, z) for px, py in profile],
               [tuple(range(len(profile)))[::sign]], base, tex=tex, uv=_board_uv, double=False)


def _apron(m, oak, a, b):
    # Cross section of a continuous sill board. Carry both the grain and
    # the soft pools of reflected light around the bevels.
    section = [(3.837, .582, -26), (3.78, .582, -24), (3.775, .588, -15),
               (3.775, .60, -3), (3.775, .658, 1), (3.775, .749, 4),
               (3.775, .762, -5), (3.78, .768, 7), (3.837, .768, 6)]
    verts, shades, uv, faces = [], [], [], []
    n = len(section)
    for j, z in enumerate(np.linspace(a, b, 73)):
        s = z - a
        warm = cos(6.1 * (s - .72))
        light = exp(-((s - .87) / .73)**2)
        shade = (17 * exp(-((s - .38) / .27)**2)
                 + 23 * exp(-((s - 2.93) / .26)**2)
                 + 12 * exp(-(min(s, b - z) / .17)**2))
        base = np.array([153 + 5 * warm, 109 + 7 * warm + 13 * light,
                         82 + 4 * warm + 5 * light])
        for k, (x, y, d) in enumerate(section):
            verts.append((x, y, z))
            shades.append((base + d - shade) * (255 / 230))
            v = (.582 - (x - 3.775) if k < 2 else .768 + x - 3.775 if k > 6 else y)
            uv.append((.5 * z, -v))
            if j:
                q = j * n + k
                r = j * n + (k + 1) % n
                faces.append((q - n, q, r, r - n))
    # The ends meet the piers. Fan from the back corner, off the front face.
    faces += [tuple(range(n)), tuple(range(len(verts) - 1, len(verts) - n - 1, -1))]
    m.mesh('Window apron', verts, faces, shades, tex=oak, uv=uv)
    _bevel(m, 'Window sill edge', a - .007, b + .007, 3.782, .765, .036, .018,
           (184, 126, 96), (255, 233, 185), oak)
    for name, x, y, dx, dy, overrun, base in [
            ('Window sill', 3.875, .789, .207, .034, .006, (110, 86, 86)),
            ('Window sill bead', 3.835, .809, .138, .026, .012, (150, 110, 77)),
            ('Window sill lip', 3.835, .826, .141, .009, .008, (195, 157, 106))]:
        def polish(x, y, z, nx, ny, nz):
            return (np.array(base) + 17 * ny + 4 * nz) * (255 / 230)
        m.box(name, (x, y, (a + b) / 2), (dx, dy, b - a + overrun), polish,
              tex=oak, shade=False, uv=_board_uv)


def _board_uv(x, y, z, nx, ny, nz):
    if nz:
        return .5 * x, -y
    return .5 * z, -y if nx else x


def _wall(m, oak, a, b):
    """Wainscot with soft AO and window light in surface coordinates."""
    centre = (a + b) * .5
    width = b - a
    m.box('Window lintel', (3.88, 3.087, centre), (.12, .234, width + .006), '#9ea6b0')
    m.box('Window wall', (3.99, .403, centre), (.312, .814, width + .004), '#c0bdbb')
    m.box('Window skirting', (3.823, .025, centre), (.028, .054, width), '#a69daf')
    m.box('Window skirting bead', (3.82, .052, centre), (.024, .005, width + .006), '#b1a9af')
    zs = np.linspace(a, b, 49)
    colours = []
    vertices = []
    faces = []
    rows = [(.043, (134, 130, 124)), (.06, (148, 144, 135)), (.12, (174, 170, 160)),
            (.23, (179, 175, 165)), (.405, (170, 163, 162)), (.525, (161, 155, 164)),
            (.563, (151, 142, 150)), (.589, (116, 110, 119))]
    for j, (y, base) in enumerate(rows):
        for i, z in enumerate(zs):
            p = min(z - a, b - z)
            contact = 16 * exp(-((p - .12) / .13) ** 2)
            diffuse = 4 * cos(z * 3.78 + .23) - contact
            vertices.append((3.82, y, z))
            colours.append([v + diffuse for v in base])
            if i and j:
                k = len(vertices) - 1
                faces.append((k - len(zs) - 1, k - len(zs), k, k - 1))
    m.mesh('Reflected light', vertices, faces, colours)
    _apron(m, oak, a, b)


def _frame(m, a, b):
    """Two outer lights, two inner lights and paired sliding channels."""
    center = (a + b) * .5
    width = b - a
    for y, direction in ((.85, 1), (2.95, -1)):
        m.box('Window casing', (3.84, y, center), (.148, .04, width + .006), '#75665d')
        for x in (3.799, 3.849):
            m.box('Window track', (x, y + direction * .022, center),
                  (.01, .04, width - .026), '#b9a487')
        if direction > 0:
            _bevel(m, 'Window casing bead', a + .004, b - .004, 3.768, y + .02,
                   .02, .009, (133, 119, 106), (226, 215, 182))
        else:
            m.box('Window casing bead', (3.772, y - .02, center),
                  (.016, .008, width - .008), '#aa9e92')
    for z in (a + .017, b - .017):
        m.box('Jambs', (3.832, 1.90, z), (.13, 2.066, .034), '#80756b')

    # Lit return on the front rail, dark brush seal, then the rear rail.
    # The narrow band of reflected colour changes at both crossbars.
    def stile(x, z, dz, rear=False):
        section = [(-.02, -dz, -8), (-.02, dz - .004, -8), (-.017, dz, 0),
                   (-.012, dz, 5), (.012, dz, 18), (.02, dz, -8),
                   (.02, -dz, 0)]
        verts, faces, colours = [], [], []
        n = len(section)
        levels = [(.867, .42), (.926, .58), (1.055, .74), (1.115, .04),
                  (1.182, 0), (1.36, .06), (1.52, .45), (1.65, .95),
                  (1.88, 1), (2.09, .94), (2.16, .62), (2.24, .6),
                  (2.38, .87), (2.67, .88), (2.84, .64), (2.933, .22)]
        for j, (y, light) in enumerate(levels):
            for i, (u, v, d) in enumerate(section):
                verts.append((x + u, y, z + v))
                lip = (0, 0, .62, 1, 1, .1, 0)[i]
                if rear:
                    lip *= .66
                h = 103 + d + 5 * cos(6 * z) + light * (73 + 58 * lip)
                colours.append((h + 7 + 7 * light, h + 2 + 7 * light, h + 1 - 6 * lip))
                if j:
                    k = n * j + i
                    l = n * j + (i + 1) % n
                    faces.append((k - n, l - n, l, k))
        m.mesh('Vertical sash', verts, faces, colours)

    spans = (a + .034, a + .827, a + 1.71, a + 2.548, b - .034)
    for z in (spans[1], spans[3]):
        stile(3.799, z, .018)
        stile(3.849, z, .016, True)
        m.box('Draught seals', (3.824, 1.9, z), (.017, 2.065, .017), '#736a61')
        m.box('Sash catches', (3.778, 1.51, z), (.012, .041, .021), '#817871')
    for d in (-1, 1):
        stile(3.799, spans[2] + .012 * d, .011)
    m.box('Meeting seal', (3.799, 1.9, spans[2]), (.032, 2.065, .007), '#736a61')

    for i in range(4):
        # Inset the glazing bars in the same channel as their uprights.
        x = 3.849 if i in (0, 3) else 3.799
        lo = spans[i] + (0, .016, .021, .014)[i]
        hi = spans[i + 1] - (.014, .021, .016, 0)[i]
        _bevel(m, 'Horizontal sash', lo, hi, x, .886, .036, .037,
               (103, 95, 86), (220, 211, 183))
        for y, height, tone in ((1.176, .028, (104, 96, 92)),
                                (2.905, .052, (144, 137, 131))):
            def trim(x, y, z, nx, ny, nz):
                return np.array(tone) + 19 * ny + 5 * cos(5 * (z - a))
            m.box('Horizontal sash', (x, y, (lo + hi) / 2), (.036, height, hi - lo),
                  trim, shade=False)

    def transom(x, y, z, nx, ny, nz):
        reflected = 135 + 17 * ny + 145 * (y - 2.137)
        return reflected + 12, reflected + 8, reflected
    m.box('Horizontal sash', (3.817, 2.188, center), (.09, .126, width - .062),
          transom, shade=False)


def _pier(m, oak, z):
    def plaster(x, y, z, nx, ny, nz):
        h = 10 * nz + 3 * sin((y - .55) * 3) - 19 * exp(-((y - .675) / .16)**2)
        base = (155, 162, 170) if y > .67 else (151, 149, 164)
        return tuple(v + h for v in base)

    levels = (0, .19, .43, .57, .74, .8, .96, 1.7, 2.6, 3.2)
    for lo, hi in zip(levels, levels[1:]):
        m.box('Window pier', (3.88, (lo + hi) / 2, z), (.54, hi - lo, .405),
              plaster, shade=False)
    for y, h, lip, base in [(.589, .018, .024, (130, 90, 64)),
                            (.676, .156, .022, (155, 113, 83)),
                            (.763, .018, .025, (179, 129, 94))]:
        def tint(x, y, z, nx, ny, nz):
            return (np.array(base) + 15 * nz + 21 * ny + 22 * (y - .68)) * (255 / 230)
        m.box('Pier rail', (3.728, y, z), (.236 + 2 * lip, h, .405 + 2 * lip),
              tint, tex=oak, uv=_board_uv, shade=False)


def build(m):
    cloth = _weave(m)
    oak = timber(m, 'varnish')
    for i in range(3):
        a = .37 + 3.9 * i
        b = a + 3.35
        left = a - .03 if i == 0 else a - .095
        right = b + .05 if i != 2 else 11.66
        _wall(m, oak, left, right)
        for l, r in [(left, a), (b, right)]:
            m.box('Window reveal', (3.866, 1.892, (l + r) / 2),
                  (.13, 2.164, r - l), '#b4b8be')
        _frame(m, a, b)
        m.box('Curtain track', (TRACK_X, 3.093, (a + b) / 2), (.066, .036, 3.38), '#b0acaa')
        m.box('Curtain rail', (TRACK_X, 3.075, (a + b) / 2), (.027, .009, 3.375), '#605d5a')
        for z in [a, (a + b) / 2, b]:
            m.box('Ceiling bracket', (TRACK_X, 3.15, z), (.056, .1, .05), '#8d8c89')
        _curtain(m, cloth, a + (.163 if i == 0 else .093), 1, i)
        _curtain(m, cloth, b - .22, -1, i + 1.32)
        if i < 2:
            _pier(m, oak, right + .2025)
    # Keep the exterior on its own focus plane in both renderers.
    before = set(m.batches)
    scene32_windows_outside.build(m)
    m.exterior = m.batches.keys() - before
