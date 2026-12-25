"""Scene 32. Five-strip parquet and daylight, both in floor metres.

Floor intersections in the front and oblique views locate the sash shadows.
Their measured profiles are independent of the reconstruction camera.
"""
import cv2
import numpy as np
from scene32_wood import grain as oak


# Two panels overlap in texture space by 2*32 texels. This keeps mip filters
# sampling the same wood and light on either side of the shared model edge.
PPM = 496
PAD = 32
W = 8 * PPM + 2 * PAD
H = 6 * PPM + 2 * PAD
TILE = .33735


def _bell(v):
    return np.exp(-v * v)


def _light():
    # Calculate the low frequencies at 124 samples/m. With the guard band
    # left in place this surface also supplies the shared edge of both UVs.
    h, w = (H - PAD) // 2, W // 4
    z = (np.arange(h, dtype=np.float32)[:, None] + .5 - PAD / 4) * (4 / PPM)
    x = (np.arange(w, dtype=np.float32)[None, :] + .5 - PAD / 4) * (4 / PPM) - 4.
    daylight = np.zeros((h, w), np.float32)
    bounce = np.zeros_like(daylight)
    # The second rail is wider than the others. A tied curtain shades the
    # first pane almost entirely above it. The opposite curtain leaves a slit.
    rails = (((x >= .511) & (x < 1.276)) |
             ((x > 1.486) & (x < 2.464)) |
             ((x > 2.518) & (x < 2.784)))
    curtain = 4.695 + .215 * np.maximum(2.0 - x, 0)
    slit = 7.165 + .149 * _bell((x - 1.175) / .49) + .14 * _bell((x - .46) / .36)
    for i in range(3):
        dz = z - i * 3.9
        sash = dz + 1.017 * x
        opening = (((sash > curtain) & (sash < 5.042 + .007 * x)) |
                   ((sash > 5.183 - .008 * x) & (sash < 5.893 + .012 * x)) |
                   ((sash > 5.984 - .004 * x) & (sash < 6.654 + .022 * x)) |
                   ((sash > slit) & (sash < 7.314)))
        daylight[rails & opening] = 1.
        bounce += 17 * _bell((sash - 4.52) / .74) * _bell((x - 3.14) / 1.12)
        bounce += 40 * _bell((dz - 3.37) / 1.21) * _bell((x - 1.24) / 1.36)
    sun = cv2.GaussianBlur(daylight, (0, 0), .89)
    bounce += 12 * cv2.GaussianBlur(daylight, (0, 0), 13)

    # The wall, plinths, piers and bin feet occlude the warm indirect light.
    # The door leaves sit 31 mm beyond the line of the plaster.
    door = ((z > .448) & (z < 2.552)) | ((z > 9.448) & (z < 11.552))
    edge = np.minimum(np.minimum(z, 12. - z), np.maximum(3.82 - x, 0.))
    edge = np.minimum(edge, np.maximum(4. + x + door * np.float32(.031), 0.))

    def contact(x0, x1, z0, z1):
        dx = np.maximum(np.maximum(x0 - x, x - x1), 0.)
        dz = np.maximum(np.maximum(z0 - z, z - z1), 0.)
        np.minimum(edge, np.sqrt(dx * dx + dz * dz), out=edge)

    contact(-3, 3, .105, .494)
    contact(-3.53, -3.005, .1, .526)
    contact(3.087, 3.425, .158, .394)
    contact(-4, -3.81, 3.74, 4.19)
    contact(-4, -3.81, 7.81, 8.26)
    for p in (3.77, 7.67):
        contact(3.61, 4., p, p + .405)
    for lo, hi in ((0, .34), (11.66, 12)):
        contact(-4, -3.65, lo, hi)
        contact(3.65, 4, lo, hi)
    ao = 1. - .30 * np.exp(-abs(edge) / .025) - .105 * np.exp(-abs(edge) / .175)
    sky = (np.tanh((x - .97) / 1.86) + 1) * .5
    lit = []
    for base, fill, gain, beam, rim in [
            (80, 32, 1., 238, 10),
            (56, 25, .668, 196, 26),
            (38, 22, .392, 137, 43)]:
        ambient = (base + fill * sky + gain * bounce) * ao
        lit.append(ambient + sun * (beam + rim * np.tanh((x - .92) / 1.32) - ambient))
    return np.stack(lit, axis=2)


def _wood():
    """Oak blocks, alternating their long axis every five strips."""
    rng = np.random.default_rng(32051)
    cuts = np.random.default_rng(32052)
    z = (np.arange(2 * (H - PAD), dtype=np.float32)[:, None] + .5 - PAD) / PPM
    x = (np.arange(W, dtype=np.float32)[None, :] + .5 - PAD) / PPM - 4
    u = (x + .0811) / TILE
    v = (z - 5.30534) / TILE
    col = np.floor(u).astype(int)
    row = np.floor(v).astype(int)
    u, v = u - col, v - row
    u, v = u.astype(np.float32), v.astype(np.float32)
    grain = np.empty((len(z), W), np.float32)
    for j in np.unique(row):
        yy = np.flatnonzero(row == j)
        for i in np.unique(col):
            xx = np.flatnonzero(col == i)
            along = (i + j) % 2 == 0
            a, b = (u[:, xx], v[yy]) if along else (v[yy].T, u[:, xx].T)
            r, s = len(a[0]), len(b)

            def fibres(width, height):
                noise = rng.standard_normal((height, width), dtype=np.float32)
                return cv2.resize(noise, (r, s), interpolation=cv2.INTER_CUBIC)

            strip = np.floor(5 * b).astype(int)
            tone = rng.normal(0, 1.43, (5, 1)).astype(np.float32)[strip[:, 0]]
            # Saw each strip separately, retaining growth rings along its
            # long axis. The same cut continues across the two atlas pages.
            u0, v0 = cuts.random((2, 5), dtype=np.float32)
            cut = oak(u0[strip] + a*(TILE/2), v0[strip] + b*TILE)[:, :, 1]
            texture = (tone + 44*(cut-1.) + .62 * fibres(6, 34) + .95 * fibres(8, 111) +
                       .55 * fibres(23, s) + .42 * fibres(r, s))
            # Millimetre-scale bevel and recessed joint. Integrate the dark
            # centre over a texel so subpixel offsets do not skip a joint.
            side = 5 * b - strip.astype(np.float32)
            width = np.minimum(side, 1 - side) * (TILE / 5)
            end = np.minimum(a, 1 - a) * TILE
            d = np.minimum(width, end)
            border = np.minimum(end, np.minimum(b, 1-b) * TILE)
            joint = (49 * _bell(d / .00118) + 5.6 * _bell(d / .00275) +
                     22 * _bell(border / .00183))
            bevel = 5.3 * _bell((d - .0023) / .00125)
            value = texture + bevel - joint
            grain[yy[0]:yy[-1]+1, xx[0]:xx[-1]+1] = value if along else value.T
    return grain


def build(m):
    grain, lighting = _wood(), _light()
    du, dv = PAD / W, PAD / H
    left = -4.031
    u0 = du + (left + 4) * PPM / W
    uv = [(u0, 1 - dv), (1 - du, 1 - dv), (1 - du, dv), (u0, dv)]
    for i in range(2):
        start = i * (H - 2 * PAD)
        y = start // 4
        rgb = np.empty((H, W, 3), np.uint8)
        detail = grain[start:start + H]
        for k in range(3):
            plane = cv2.resize(lighting[y:y + H // 4, :, k], (W, H),
                               interpolation=cv2.INTER_CUBIC)
            if k == 0:
                # The joint is in shade even in a pool of direct light.
                light = np.clip((plane-135)/95, 0., 1.)
                relief = detail + light * (.13*detail + .68*np.minimum(detail+6., 0.))
            plane += relief
            rgb[:, :, k] = np.clip(plane + .5, 0, 255).astype(np.uint8)
        name = 'Parquet ' + str(i + 1)
        tex = m.texture(name, rgb, quality=96)
        a, b = 6 * i, 6 * (i + 1)
        m.quad(name, [(left, 0, b), (4, 0, b), (4, 0, a), (left, 0, a)],
               '#ffffff', tex=tex, uv=uv, double=False)
