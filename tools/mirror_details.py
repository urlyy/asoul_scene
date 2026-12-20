"""29 · Water plants and the lone timber post. Metres, Y up, -Z forward."""
from math import atan, cos, exp, pi, sin, tan

import numpy as np


class Mesh:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.colors = []

    def sweep(self, sections, caps=None):
        """Join successive counterclockwise cross sections, including end caps."""
        first = len(self.vertices)
        for i, section in enumerate(sections):
            start = len(self.vertices)
            n = len(section)
            for j, (point, rgb) in enumerate(section):
                self.vertices.append(point)
                self.colors.append(rgb)
                if i:
                    a = start + j
                    b = start + (j+1) % n
                    self.faces.extend([(a-n, b-n, b), (a-n, b, a)])
        if caps == 'center':
            for base, step in [(first, -1), (start, 1)]:
                mid = len(self.vertices)
                self.vertices.append(np.mean(self.vertices[base:base+n], axis=0))
                self.colors.append(np.mean(self.colors[base:base+n], axis=0))
                self.faces.extend((mid, base+i, base+(i+step)%n) for i in range(n))
            return
        if caps is None:
            caps = [(0, j, j+1) for j in range(1, n-1)]
        for a,b,c in caps:
            self.faces.extend([(first+a, first+c, first+b), (start+a, start+b, start+c)])

    def arrays(self, name):
        return (name, np.asarray(self.vertices, np.float32), np.asarray(self.faces, np.int32),
                np.clip(np.asarray(self.colors, np.float32) / 255, 0, 1))


def anchor(x, y):
    # Intersect reference-frame bearings with the water. The foot of the post
    # is halfway between its cap and the rippled reflection of that cap.
    f = 540 / tan(pi/9)
    p = atan(142/f)
    scale = 1.35 / ((y-540)*cos(p) + f*sin(p))
    return np.array([(x-960)*scale, 0., ((y-540)*sin(p)-f*cos(p))*scale])


def blade(mesh, rng, base, h, lean, width):
    # V-fold, vein, edges and underside all travel with the twisting leaf.
    section = [(-1, 0, 1.08), (-.53, -.23, .87), (0, -.44, 1.13),
               (.53, -.23, .99), (1, 0, 1.07), (.53, -.10, .96),
               (0, -.25, .77), (-.53, -.10, .94)]
    turn, twist = rng.uniform(-1.25, 1.25, 2)
    bow, depth = rng.uniform(-.17, .17, 2) * h
    hue = rng.uniform([51., 78., 68.], [79., 107., 86.])
    rings = []
    for t in [-.14, .01, .13, .25, .38, .52, .64, .74, .83, .91, .97, 1.]:
        a = turn + twist*t
        reach = .4*t + .6*t*t
        center = base + [lean*reach + bow*sin(pi*t), h*t, depth*reach]
        span = width*.5*(.83+.2*sin(pi*t)-.76*t**4)
        tone = hue*(.52+.49*sin(1.8*t)) + np.array([19., 14., 2.])*t**4
        rings.append([(center + [span*(x*cos(a)+z*sin(a)), 0, span*(x*sin(a)-z*cos(a))],
                       tone*value) for x, z, value in section])
    # Bridge the non-convex end across its width, following the fold.
    mesh.sweep(rings, [(0, 1, 7), (1, 2, 7), (2, 6, 7), (2, 3, 6), (3, 5, 6), (3, 4, 5)])


def reeds(origin, habit, seed):
    # Root positions, blade heights and lateral bends follow five distinct
    # silhouettes, including the nearly submerged patch behind the dancer.
    mesh = Mesh()
    rng = np.random.default_rng(seed)
    for x, z, blades in habit:
        for i, (height, bend) in enumerate(blades):
            offset = (i-.5*(len(blades)-1))*.014
            root = origin + [x + offset, 0, z + rng.uniform(-.016, .016)]
            w = min(.035, .013 + height*.065) * rng.uniform(.87, 1.1)
            blade(mesh, rng, root, height, bend, w)
    return mesh


def post(origin):
    mesh = Mesh()
    rng = np.random.default_rng(296)
    timber = np.array([113., 84., 66.])
    metal = np.array([77., 85., 92.])
    bronze = np.array([148., 106., 61.])

    def round_part(x, z, profile, rgb, sides=48):
        rings = []
        for h, r, light in profile:
            ring = []
            for a in np.arange(sides)*(2*pi/sides):
                value = (.93 + .16*sin(a) - .12*cos(a) + .04*sin(9*a+h))*rng.uniform(.915, 1.085)
                ring.append((origin + [x+r*cos(a), h, z-r*sin(a)], rgb*light*value))
            rings.append(ring)
        mesh.sweep(rings, 'center')

    def pile(x, z, short):
        # Warp annual rings around the knots. Dark wet fibres at the waterline
        # and occlusion under the fittings follow local height, even in the reflection.
        sides = 144 if short else 192
        rings = []
        levels = ([-.18, -.01, *np.linspace(.002, .144, 13), .155] if short else
                  [-.18, -.01, .012, .064, .11, .19, .238, .332, .35,
                   *np.linspace(.38, 2.73, 54), 2.771, 2.858, 2.876, 2.92,
                   2.96, 3.05, 3.14, 3.224, 3.275, 3.34, 3.48])
        angles = np.arange(sides)*(2*pi/sides)
        fibres = rng.normal(0, .09, sides)
        for h in levels:
            r = .162-.009*(h/.155)**8 if short and h > 0 else .162 if short else .144-.005*h
            ring = []
            for i, a in enumerate(angles):
                d = sin((a-1.14)*.5)*13
                e = (h-1.67)*5.6
                knot = exp(-d*d-e*e)
                angle = a + .06*d*knot + .012*sin(5*h+4*a) + .018*sin(2*h+8*a)
                grain = (.09*cos(21*angle) + .105*sin(53*angle+.7*cos(6*a))
                         + .065*sin(81*angle) + fibres[i] + rng.normal(0, .035))
                value = .95 + grain + .09*sin(4*a+h) - .15*sin(a+.4)
                value *= 1 - .55*knot*(.6+.4*cos(24*(d*d+e*e)))
                value *= .50 + .5*min(1, max(0, (h+.03+.021*sin(8*a))/.19))
                if not short:
                    for band in (.285, 2.815, 3.385):
                        value *= 1-.49*exp(-((h-band)/.067)**2)
                    value *= 1-.50*exp(-((h-3.03)/.24)**2)
                rad = r+.0025*grain+.0014*sin(7*a+h)
                ring.append((origin + [x+rad*cos(a), h, z-rad*sin(a)], timber*value))
            rings.append(ring)
        if short:
            # Concentric growth rings on the sawn end, bevelled below the lip.
            for r in np.linspace(.147, .005, 29):
                ring = []
                for a in angles:
                    phase = r*505 + sin(4*a)*r*9 + .5*cos(7*a)
                    value = 1.1 + .12*sin(phase) + rng.normal(0, .049)
                    ring.append((origin + [x+r*cos(a), .16, z-r*sin(a)], timber*value))
                rings.append(ring)
        mesh.sweep(rings, 'center')

    pile(0, 0, False)
    pile(.76, .12, True)
    for h in (.24, 2.77, 3.34):
        collar = [(0, .127, .42), (.008, .153, .52), (.014, .155, 1.22),
                  (.018, .155, .96), (.026, .153, .84), (.066, .153, .89),
                  (.074, .155, 1.13), (.081, .155, 1.32), (.09, .126, .84)]
        round_part(0, 0, [(h+y, r, v) for y, r, v in collar], metal)
        for a in np.arange(6)*pi/3:
            round_part(.151*cos(a), .151*sin(a), [(h+.031, .006, .54), (h+.042, .014, .99),
                                                   (h+.051, .013, 1.11), (h+.059, .006, 1.38)],
                       metal, 10)
    round_part(0, 0, [(3.44, .121, .61), (3.452, .145, .93), (3.461, .146, 1.34),
                      (3.47, .143, .76), (3.526, .142, .93), (3.54, .136, 1.24),
                      (3.567, .095, 1.09), (3.57, .068, 1.29)], metal)

    # Shallow double pitch. The metal flashing extends past both end faces,
    # leaving no common triangles on the cut timber and the roof trim.
    def pitch(x):
        return 3.11 - .50*abs(x) + .115*x*x

    def beam():
        rings = []
        for x in np.linspace(-1.267, 1.267, 83):
            section = []
            def point(z, h, value):
                value *= 1-.41*exp(-((x*x+z*z)/.065))
                value *= 1-.49*exp(-((h-.069)/.038)**2)
                section.append((origin + [x, pitch(x)+h, z], timber*value))
            for z in np.linspace(.241, -.241, 36):
                point(z, -.06, .64 + .081*cos(135*z+sin(7*x)) + rng.normal(0, .04))
            for side in [-1, 1]:
                for h in np.linspace(-.05, .074, 23)[::-side]:
                    t = h + .003*sin(8*x+12*h) + .002*cos(14*x-35*h)
                    grain = .13*sin(305*t) + .086*sin(548*t+cos(29*h+x))
                    point(side*.25, h, .94+.08*side+grain+rng.normal(0, .048))
                if side < 0:
                    # Both long sides must sample the end grain at the same
                    # density. A single edge here pulled it into a fan.
                    for z in np.linspace(-.243, .243, 36):
                        point(z, .081, .59)
            rings.append(section)
        # Continue the wood across each exposed end in smaller nested contours.
        for index in (0, -1):
            edge = rings[index]
            center = np.mean([v for v,c in edge], axis=0)
            for scale in np.linspace(.98, .03, 28):
                rim = []
                for v, _ in edge:
                    p = center + scale*(v-center)
                    p[0] += (.002 if index else -.002)*(1-scale)
                    y, z = p[1]-center[1], p[2]-center[2]
                    r = np.hypot(y+.036+.004*sin(46*z), .86*z-.043)
                    tone = .83 + .083*cos(139*r) + rng.normal(0, .023)
                    rim.append((p, timber*tone))
                if index:
                    rings.append(rim)
                else:
                    rings.insert(0, rim)
        mesh.sweep(rings, 'center')

    beam()
    rings = []
    for x in np.linspace(-1.30, 1.30, 87):
        section = []
        outline = [(.334, .066, .51), (-.334, .066, .51), (-.34, .072, .64),
                   (-.34, .109, .95), (-.34, .12, 1.25)]
        for z in np.linspace(-.331, .331, 39):
            ao = 1-.53*exp(-(x*x+z*z)/.039)
            tone = (1.19 + .07*cos(z*44+x*6) + .044*sin(x*15+z*66))*ao
            outline.append((z, .126, tone))
        outline.extend([(.34, .12, 1.31), (.34, .109, 1.03), (.34, .072, .66)])
        for z, y, value in outline:
            section.append((origin+[x, pitch(x)+y, z], metal*value*rng.uniform(.94, 1.06)))
        rings.append(section)
    mesh.sweep(rings, 'center')
    for z in (-.299, 0., .299):
        seam = []
        for x in np.linspace(-1.298, 1.298, 81):
            seam.append([(origin+[x, pitch(x)+y, z+offset], metal*light)
                         for offset, y, light in ((.009, .117, .56), (-.009, .117, .59),
                                                  (-.006, .139, .79), (0, .143, 1.47),
                                                  (.006, .139, .89))])
        mesh.sweep(seam, 'center')

    # Hanging silhouette resolved as an unlit bronze fitting. Sweep the lip
    # from the dark hollow interior to the outside of the bell.
    round_part(.46, 0, [(2.28, .013, .61), (2.35, .013, .75),
                        (2.59, .013, .97), (2.81, .013, .74), (2.91, .013, .44)], timber)
    for y in (2.354, 2.791):
        round_part(.46, 0, [(y, .023, .61), (y+.012, .034, 1.19), (y+.022, .028, .85),
                            (y+.045, .028, .75), (y+.057, .036, 1.22)], metal)
    round_part(.46, 0, [(2.29, .073, .21), (2.264, .102, .25), (2.13, .131, .37),
                        (2.101, .137, .54), (2.099, .15, .78), (2.103, .156, 1.11),
                        (2.115, .156, 1.18), (2.121, .15, .69), (2.13, .145, .75),
                        (2.137, .148, 1.24), (2.142, .147, 1.15), (2.148, .14, .81),
                        (2.194, .128, .99), (2.251, .12, .92), (2.28, .117, .74),
                        (2.285, .121, 1.13), (2.29, .119, 1.22), (2.295, .114, .84),
                        (2.315, .105, .99), (2.339, .084, 1.07), (2.351, .062, 1.22),
                        (2.358, .042, .72)], bronze, 64)
    round_part(.46, 0, [(2.072, .016, .41), (2.088, .034, .69), (2.115, .033, .62),
                        (2.135, .012, .49), (2.30, .011, .21)], metal)
    return mesh


def geometry():
    """Yield name, vertices, triangle indices, and per-vertex sRGB in [0,1]."""
    dense = [(-.15, -.042, [(.225, -.036), (.172, .013), (.041, .03)]),
             (-.055, .016, [(.034, -.021), (.115, .034), (.067, .039)]),
             (.045, .03, [(.041, -.026), (.093, -.022), (.074, .015)]),
             (.091, .062, [(.14, -.03), (.1, -.025), (.069, .032)]),
             (.147, .048, [(.046, -.021), (.093, -.018)])]
    sparse = [(-.25, .10, [(.184, .033), (.089, -.03)]),
              (-.16, .08, [(.056, .029)]), (-.05, .12, [(.09, -.039), (.05, .03)]),
              (.235, -.14, [(.31, -.04), (.395, .052)])]
    low = [(-.12, .06, [(.043, .012)]), (-.035, .035, [(.027, -.01)]),
           (.132, -.05, [(.084, -.015), (.119, .025)])]
    for i, (x, y, habit) in enumerate([(1528, 523, dense), (1548, 500, dense),
                                      (1466, 474, dense), (1270, 469, sparse),
                                      (947, 499, low)]):
        yield reeds(anchor(x, y), habit, 290+i).arrays(f'Reeds_{i+1}')
    yield post(anchor(1154, 406)).arrays('Post')
