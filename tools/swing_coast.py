"""Sunlit bay for 28. All distances in Blender metres, +Y is seaward."""
import math
import numpy as np


def shore(x):
    # Continue the diagonal shoreline into a gently curved cove.
    a = np.clip(x, -8, 7.5)
    bank = a + 4 * np.tanh((x - a) / 4)
    return (6.6 - .85 * bank + .075 * np.sin(2.1 * x)
            + .038 * np.sin(5.48 * x) + .021 * np.cos(11.3 * x))


def generate(temp):
    import cv2
    rng = np.random.default_rng(203)

    def save(name, rgb):
        bgr = np.clip(rgb[..., ::-1], 0, 255).astype(np.uint8)
        cv2.imencode('.jpg', bgr, [1, 96])[1].tofile(str(temp / (name + '.jpg')))

    def periodic(width, height):
        # Cubic interpolation through the wrap, including the first derivative.
        field = rng.standard_normal((height, width)).astype('f')
        j, i = np.mgrid[:h, :w].astype('f')
        return cv2.remap(field, i * width / w, j * height / h,
                         cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP)

    w, h = 4096, 608
    # Latitude ramp, then soft clusters in several layers above the horizon.
    y = np.linspace(.83, -.06, h, dtype='f')[:, None]
    x = np.linspace(-np.pi, np.pi, w, endpoint=False, dtype='f')[None, :]
    base = np.stack([np.interp(y, [-.06, .035, .1, .21, .265, .5, .83], values)
                     for values in [[214, 212, 201, 162, 137, 105, 90],
                                    [234, 229, 224, 211, 199, 181, 163],
                                    [250, 251, 247, 242, 238, 236, 229]]], axis=-1).astype('f')
    sky = np.repeat(base, w, axis=1)
    coverage = periodic(18, 6) * .53 + periodic(60, 14) * .45 + periodic(95, 29) * .23
    # Broad horizontal puffs, with a high band at the angle of the opening shot.
    core = np.full((h, w), -1., dtype='f')
    for az, el, ax, ay in [
        (-.47, .18, .09, .035), (-.42, .21, .043, .027), (-.39, .157, .069, .024),
        (-.34, .263, .073, .037), (-.16, .27, .083, .046), (-.087, .248, .043, .031),
        (.062, .237, .113, .071), (.009, .196, .104, .028), (.189, .207, .115, .033),
        (.227, .181, .053, .029), (.29, .195, .04, .024),
        (.49, .125, .084, .03), (.59, .115, .069, .039), (.61, .071, .11, .022),
        (.755, .139, .063, .044), (.836, .118, .049, .032), (.908, .099, .044, .027),
        (.784, .068, .054, .018), (.844, .065, .048, .014), (.97, .063, .049, .019)
    ]:
        core = np.maximum(core, 1 - ((x - az) / ax) ** 2 - ((y - el) / ay) ** 2)
    coverage = coverage * np.clip((np.abs(x) - .35) * 7, .22, 1.) - .64
    banks = np.maximum(core, coverage) + periodic(231, 53) * .23 + periodic(550, 90) * .12
    opacity = np.clip((banks + .24) * 1.37, 0, 1) * np.clip((y - .016) * 7., 0, 1)
    opacity *= np.clip((.81 - y) * 5., 0, 1)
    opacity = cv2.GaussianBlur(opacity, (0, 0), 3.7)
    sky += opacity[..., None] * (np.array([253, 253, 255], 'f') - sky)
    save('swing-sky', sky)

    # Compact ripples and foam for the static glTF. The viewer advects this
    # texture on the water surface and adds the headland reflection.
    w, h = 1536, 768
    d = np.linspace(18., 0., h, dtype='f')[:, None]
    waves = periodic(14, 76) * 5 + periodic(31, 154) * 4 + periodic(76, 237) * 2
    turbulence = periodic(16, 6) * .46 + periodic(75, 33) * .3 + periodic(180, 108) * .22
    lace = np.exp(-((d - .165 - turbulence * .116) / .115) ** 2)
    c = np.array([211, 235, 249], 'f') + np.exp(-d[..., None] / 3.8) * np.array([-19, -19, -26], 'f')
    c = c + (waves * np.exp(-d / 7.6) + lace * (41 + turbulence * 24))[..., None]
    save('swing-tide', c)


def build(grid, rng):
    def dome(u, v):
        theta, alt = (u - .5) * 2 * math.pi, (v - .5) * math.pi
        dist = 96 * math.cos(alt)
        return ((dist * math.sin(theta), dist * math.cos(theta), 96 * math.sin(alt)),
                [255] * 3, (u, min(.998, max(.002, (alt + .06) / .89))))

    grid('Summer cloud bank', 160, 90, dome, 'swing-sky')

    def bay(u, v):
        x = 26 * (u - .5)
        x += math.copysign(max(0., abs(x) - 10.) ** 3 * 2.7, x)
        d = v ** 3 * 105
        y = float(shore(x)) + d
        return (x, y, .013), [255] * 3, (x / 22, min(.99, d / 18))

    grid('Tidal shelf', 560, 46, bay, 'swing-tide')

    # A spit of warm sand below the angular rocks, visible off to the right.
    def sandbar(u, v):
        angle = 2 * math.pi * u
        x = 16.6 + 5.22 * v * math.cos(angle)
        y = 4.6 + 4.83 * v * math.sin(angle)
        height = .32 * (1 - v ** 3) + .037 * math.sin(2 * x - 3 * y) - .10
        light = .94 + .025 * math.sin(3.2 * y) + .024 * math.sin(1.9 * x - y)
        return (x, y, height), np.array([238, 217, 200]) * light

    grid('Sand spit', 76, 19, sandbar)
    # Separate strata and blocky outcrops. Normals from the continuous
    # surfaces keep adjacent facets from producing hard triangle boundaries.
    def block(x, y, w, d, h, phase):
        def point(u, v):
            a = 2 * math.pi * u
            lobe = math.sin(a * 3 + phase)
            wall = max(abs(math.sin(a)), abs(math.cos(a)), .8)
            slope = (.85 + .17 * lobe + .09 * math.cos(6 * a - v * 2)) / wall
            r = slope * max(0, min(1 - v * .17, 2.65 * (1 - v))) ** .62
            return np.array([x + .38 + w * (r * math.cos(a) + .35 * v),
                             y - .54 + d * (r * math.sin(a) - .26 * v),
                             h * v * (.81 + r * .16 * lobe + .062 * math.sin(7 * v + phase)) - .08])

        def cliff(u, v):
            p = point(u, v)
            t = min(.998, v)
            normal = np.cross(point(u + .002, t) - point(u - .002, t),
                              point(u, t + .001) - point(u, t - .001))
            light = max(0, normal @ [.12, -.86, .5] / max(np.linalg.norm(normal), 1e-8))
            light = min(1., max(0., (light - .29) * 2.45))
            shade = .88 + .085 * v + .034 * math.sin(p[0] * 5 - p[2] * 4)
            rgb = np.array([114., 118., 133.]) + np.array([73., 51., 35.]) * light ** 1.6
            return p, shade * rgb

        grid('Weathered granite', 23, 11, cliff)

    for b in [
        (13.96, 8.03, 1.11, .92, .73), (14.5, 7.3, 1.25, 1.04, .96),
        (15.79, 6.91, 1.91, 1.32, 1.75), (16.6, 5.89, 1.68, 1.08, 3.61),
        (16.55, 4.18, 1.52, 1.54, 3.33), (17.88, 2.7, 1.92, 1.85, 2.58),
        (16.85, 1.62, 1.56, 1.12, 1.61), (15.13, 5.83, 1., 1.16, 1.48),
        (14.71, 4.18, 1., 1.35, 1.87), (14.26, 5.68, 1.21, .98, .86),
        (15.4, 2.81, 1.18, .98, 1.16), (15.93, 1.31, .86, .72, .76),
        (13.35, 6.39, .68, .61, .5), (12.19, 8.15, .38, .51, .36),
        (15.56, 6.62, 1.77, 1.85, 1.94), (16.1, 6.05, 1.2, .95, 2.88)
    ]:
        block(*b, rng.uniform(0, 6.28))
