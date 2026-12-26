"""场景 2 的西侧街角。坐标以米计，沿逆时针轮廓布置立面。"""

from math import atan2, ceil, cos, hypot, pi, sin
from random import Random


class Bay:
    """Local coordinates are distance along the wall, projection, elevation."""

    def __init__(self, g, a, b):
        self.g = g
        self.x, self.y = a
        dx, dy = b[0] - self.x, b[1] - self.y
        self.length = hypot(dx, dy)
        self.tx, self.ty = dx / self.length, dy / self.length
        self.angle = atan2(dy, dx)

    def p(self, u, out, z):
        return (self.x + self.tx * u + self.ty * out,
                self.y + self.ty * u - self.tx * out, z)

    def box(self, u, out, z, w, depth, h, color):
        self.g.box(self.p(u, out, z), (w, depth, h), color, self.angle)

    def plane(self, x0, x1, out, z0, z1):
        return [self.p(u, out, z) for u, z in
                ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]

    def rect(self, x0, x1, out, z0, z1, color):
        self.g.face(self.plane(x0, x1, out, z0, z1), color, shade=False)

    def stroke(self, path, out, width, color):
        for (a, b), (c, d) in zip(path, path[1:]):
            k = .5 * width / hypot(d - b, c - a)
            dx, dz = (d - b) * k, (a - c) * k
            self.g.face([self.p(u, out, v) for u, v in
                         ((a + dx, b + dz), (c + dx, d + dz),
                          (c - dx, d - dz), (a - dx, b - dz))],
                        color, shade=False)

    def poster(self, x, width, z0, z1, material, out=.33, uv=(0, 1, 0, 1)):
        for i in (-.38, .38):
            self.box(x + width * i, out * .32, (z0 + z1) * .5,
                     .15, out * .77, z1 - z0 + .4, '595462')
        self.box(x, out - .068, (z0 + z1) * .5, width + .16,
                 .135, z1 - z0 + .16, '242130')
        self.box(x, out + .018, (z0 + z1) * .5, width + .068,
                 .05, z1 - z0 + .068, '73737f')
        self.g.panel(self.plane(x - width / 2, x + width / 2, out + .054,
                                z0, z1), material, *uv)


def shell(g, points, z0, z1, color, roof=None):
    # Convex outline. Both ends of each wall share exactly the same corners.
    for a, b in zip(points, points[1:] + points[:1]):
        g.face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], color)
    for j in range(2, len(points)):
        g.face([(*points[0], z0), (*points[j], z0), (*points[j - 1], z0)], color)
        g.face([(*points[0], z1), (*points[j - 1], z1), (*points[j], z1)], roof or color)


def condenser(w, x, z, out):
    g = w.g
    w.box(x, out + .18, z, 1.1, .42, .84, '8c8790')
    w.box(x, out + .39, z, 1.01, .03, .76, '736e76')
    for r, d, col in ((.334, .416, '494957'), (.290, .437, '2a2934'),
                      (.104, .454, '727078')):
        g.tube(w.p(x - .1, out + d - .02, z), w.p(x - .1, out + d, z),
               r, col, n=20)
    for i in range(-4, 5):
        half = (.27 ** 2 - (i * .06) ** 2) ** .5
        w.rect(x - .1 - half, x - .1 + half, out + .46,
               z + .06 * i - .006, z + .06 * i + .006, '66616a')
    for i in range(7):
        w.rect(x + .28, x + .435, out + .418,
               z + .16 - i * .07, z + .185 - i * .07, '423e4b')
    w.rect(x + .28, x + .436, out + .418, z + .22, z + .28, 'bd8a74')
    for off in (-.39, .39):
        w.box(x + off, out + .2, z - .45, .07, .48, .08, '454351')
        w.box(x + off, out - .015, z - .40, .062, .1, .39, '454351')
    g.tube(w.p(x + .51, out + .09, z - .22), w.p(x + .78, out + .09, z - .24),
           .034, '534f5b', n=6)
    g.tube(w.p(x + .78, out + .09, z - .24), w.p(x + .78, out - .18, z - .24),
           .034, '534f5b', n=6)


def shop(w, side, rng):
    g, width = w.g, w.length
    # Aluminium transom, coloured fascia and the inset sign trays.
    for lo, hi, d, col in [
        (.112, .22, .225, '282632'), (2.69, 2.96, .21, '454251'),
        (2.98, 3.18, .23, '605661'), (3.18, 3.53, .27, '2d435a'),
        (3.53, 3.83, .275, '873343'), (3.83, 4.16, .27, '345065'),
        (4.16, 5.15, .31, '746773'), (5.15, 5.21, .335, '998995'),
    ]:
        w.box(width / 2, d / 2 - .015, (hi + lo) * .5,
              width, d + .03, hi - lo, col)
    count = max(1, round(width / 4.15))
    for k in range(count):
        x = (k + .5) * width / count
        col = ('7d3042', 'a05c42', '77283e', '8f3541')[(side * 2 + k) % 4]
        w.box(x, .325, 4.662, width / count - .14, .05, .825, col)
        for sign in (-1, 1):
            at = x + sign * (width / count / 2 - .14)
            w.rect(at - .017, at + .017, .36, 4.56, 4.75, 'a07c7e')
    n = max(1, round(width / 4.8))
    step = width / n
    for j in range(n + 1):
        x = j * step
        w.box(x, .106, 1.45, .345, .39, 2.69, '695864')
        w.box(x, .133, .27, .383, .43, .315, '453f4c')
        w.box(x, .14, 2.66, .38, .40, .22, '504754')
        if j == n:
            break
        m = max(3, round(step / 1.1))
        dx = (step - .4) / m
        entrance = (side + j) % 3 == 0
        for k in range(m):
            a = x + .2 + k * dx
            b = a + dx
            door = entrance and k in (m // 2 - 1, m // 2)
            base = .18 if door else .52
            w.box(a, .082, 1.406, .065, .13, 2.51, '847986')
            w.box((a + b) / 2, .101, 2.207, dx - .055, .08, .061, '696677')
            w.rect(a, b, .031, 2.23, 2.68, rng.choice(('463e49', '394151', '393341')))
            w.rect(a, b, .03, base, 2.183, rng.choice(('272735', '32303e', '302d3e', '2c3344')))
            # Grey reflections of the opposite building stop at each mullion.
            z = 1.31 + .11 * k
            g.face([w.p(a, .04, z), w.p(b, .04, z + .11),
                    w.p(b, .04, 2.18), w.p(a, .04, 2.18)], '444358')
            w.rect(a + .085, a + .111, .05, base + .02, 2.17, '585567')
            if door:
                u = a + .17 if k == m // 2 else b - .17
                w.box(u, .131, 1.135, .035, .05, .48, 'b8acaa')
                w.rect(a + .05, b - .04, .061, 1.378, 1.413, '867c83')
            else:
                w.box((a + b) / 2, .048, .346, dx - .045, .09, .359, '494451')
                w.box((a + b) / 2, .109, .537, dx - .008, .17, .056, '78727e')
        if entrance:
            mid = x + .2 + (m // 2) * dx
            w.box(mid, .388, 2.87, 2 * dx + .28, .66, .226, '822537')
            w.box(mid, .409, 2.753, 2 * dx + .35, .695, .029, '50343e')
            for off in (-.76, .76):
                w.box(mid + off, .519, 2.736, .27, .13, .012, 'ebc7b2')
        elif (side + j) % 3 == 1:
            w.poster(x + .22 + .5 * dx, min(.72, dx - .17), .68, 1.97,
                     'portrait', .16)
    for i in range(int(width // 7) + 1):
        condenser(w, (i + .47) * width / (int(width // 7) + 1), 3.685, .284)


def entrance(w, x):
    """Sliding doors with vinyl films and a three-panel enamel rain hood."""
    g = w.g
    w.box(x, .042, 1.414, 3.25, .12, 2.63, '453f48')
    w.box(x, .104, 1.256, 2.4, .101, 2.31, '837984')
    for s in (-1, 1):
        a = x + s * .575
        w.rect(a - .537, a + .537, .163, .184, 2.342, '2b2739')
        w.rect(a - .537, a + .537, .172, 1.26, 2.336, '383647')
        w.rect(a - .53, a + .53, .178, .196, .629, '223960')
        w.rect(a - .53, a + .53, .183, .815, .931, '1a3058')
        w.rect(a - .53, a + .53, .189, .902, .927, '324d75')
        w.box(a, .158, .146, 1.093, .083, .041, 'a69992')
        w.box(a, .177, 2.358, 1.12, .037, .037, '4f4853')
    for k, material in enumerate(('flyer0','flyer1','flyer2','flyer3')):
        a = x - .959 + (k % 2) * .423
        h = 1.619 - (k // 2) * .57
        w.rect(a - .01, a + .392, .19, h - .02, h + .52,
               ('695846', '526235', '434860', '51272a')[k])
        crop = .035
        g.panel(w.plane(a + .003, a + .386, .199, h + .012, h + .504),
                material, crop, 1 - crop, .03, .97)
    w.rect(x + .345, x + .847, .19, .992, 1.813, '1c1b2b')
    w.stroke([(x+u,z) for u,z in ((.66,1.71),(.56,1.58),(.57,1.49),(.683,1.395),
                                    (.685,1.29),(.594,1.171))], .199,.012,'413d56')
    w.box(x, .476, 2.68, 3.593, .91, .095, '2c2735')
    for s in (-1, 1):
        w.box(x + s * 1.702, .132, 2.11, .063, .113, 1.51, '383242')
    for i in range(3):
        a, b = x - 1.77 + i * 1.18, x - .59 + i * 1.18
        def edge(u, t, r):
            return w.p(u, .21 + .695*r*sin(t*pi/32),
                       2.72 + .54*r*cos(t*pi/32))
        # Rolled enamel with a narrow metal joint. A continuous colour
        # ramp also keeps the highlight legible in the offline renderer.
        colors=('381a22','471f23','562329','60262c','6a2b30','782f33',
                '843b39','99514a','813832','712c2a','602227','58212a',
                '551d24','541e22','511b21','471c20','381822')
        for j in range(16):
            c0,c1=colors[j:j+2]
            dark='29212b'
            shine=('494049','685956','756563','877a71','decab6','988584','6a5a55','544648')[j//2]
            for start,end,radius,paint in ((a+.029,b-.029,1,[c0,c1,c1,c0]),
                                            (a,a+.015,1.005,dark),
                                            (a+.015,a+.029,1.005,shine),
                                            (b-.029,b-.015,1.005,shine),
                                            (b-.015,b,1.005,dark)):
                g.face([edge(start,j,radius),edge(start,j+1,radius),
                        edge(end,j+1,radius),edge(end,j,radius)],paint,shade=False)
            if i != 1:
                u=a if not i else b
                g.face([w.p(u,.21,2.72),edge(u,j+1,1.005),edge(u,j,1.005)],'593040')


def corner_store(w, rng):
    """The ochre brick shop seen looking north from the pedestrian island."""
    n = w.length
    w.box(n / 2, .012, 1.595, n - .018, .056, 3.03, '463d44')
    # The two side reveals are modelled separately so the inset panes can
    # keep continuous reflections across the divisions of the sliding doors.
    for k in range(26):
        z = .115 + k * .116
        x = .02 + (k % 2) * .17
        while x < n - .03:
            b = min(x + .354, n - .013)
            if b > x:
                w.rect(x, b, .048, z, z + .105,
                       rng.choice(('56454a', '5a484c', '59474b', '5e4b4e')))
            x += .368
    count = 4
    step = (n - 4.07) / count
    for j in range(count):
        x = .16 + (j + .5) * step
        size = step - .55
        w.box(x, .078, 1.40, size + .2, .12, 2.61, '4b444c')
        w.box(x, .147, 1.471, size, .045, 1.93, '7c7581')
        for k in range(3):
            a = x - size / 2 + k * size / 3 + .038
            b = a + size / 3 - .064
            w.rect(a, b, .179, .56, 2.38, '292735')
            w.rect(a, b, .185, 1.631, 2.38, '413b48')
        w.box(x, .164, 2.51, size + .235, .086, .139, '39343e')
        if j == 2:
            w.g.panel(w.plane(x-.32,x+.074,.193,1.12,1.81),'portrait')
        if j == 1:
            w.rect(x-.454,x+.181,.194,1.733,2.252,'182427')
            w.g.panel(w.plane(x-.395,x+.109,.204,1.802,2.185),'flyer1',.08,.94,.08,.72)
    entrance(w, n - 1.922)
    for i in range(16):
        z = 3.114 + .067 * i
        col = ('34485c', '2d435b', '31475d')[i % 3]
        if 5 <= i < 10:
            col = ('792531', '862b33')[i % 2]
        w.box(n / 2, .129, z, n, .307, .0665, col)
        w.rect(.015, n - .015, .288, z - .032, z - .021, '322b3a')
    w.box(n / 2, .128, 4.98, n, .327, 1.598, '615964')
    w.box(n / 2, .209, 5.759, n + .019, .356, .063, '8f858b')
    for j, c in enumerate(('782c3b', '884038', '95512d', '792538', '83343a')):
        x = (j + .5) * (n / 5)
        w.box(x, .314, 4.99, n / 5 - .049, .118, 1.456, '90818b')
        w.rect(x - n / 10 + .105, x + n / 10 - .105, .385, 4.36, 5.648, c)
    for x in (2.263,):
        condenser(w, x, 3.604, .311)
        w.box(x + .985, .482, 3.572, .301, .41, .61, '7c7380')
        for i in range(7):
            w.rect(x + .897, x + 1.08, .698, 3.35 + .065 * i,
                   3.394 + .065 * i, '383443')
        path = [(x - .014, 3.28), (x - .014, 3.035), (x + .13, 2.89),
                (x + 1.37, 2.89), (x + 1.51, 3.02), (x + 1.51, 3.22)]
        for (a, b), (c, d) in zip(path, path[1:]):
            w.g.tube(w.p(a, .33, b), w.p(c, .33, d), .032, '38303b', n=7)


def marquee(w):
    """Louvred display with four diagonal marks and a wireframe funnel."""
    g = w.g
    span = w.length
    w.box(span / 2, .281, 8.952, span - .32, .516, 5.124, '46404d')
    for j in range(3):
        w.box(.9 + j * (span - 1.8) / 2, .151, 8.952, .156, .47, 5.53, '655763')
    w.box(span / 2, .579, 8.972, span - .694, .136, 4.723, '221f2e')
    for j in range(42):
        z = 6.669 + j * .109
        w.rect(.381, span - .381, .66, z, z + .023, '312c3c')
    pitch = (span - 1.15) / 4
    for j in range(4):
        x = .397 + j * pitch
        width = pitch * .476
        for i in range(14):
            a, b = i / 14, (i + 1) / 14
            pos = lambda u, v: w.p(x + u + v * pitch * .61, .678, 9.67 + 1.46 * v)
            g.face([pos(0, a), pos(width, a), pos(width, b), pos(0, b)],
                   ('ece04b', 'eadb47', 'eddf4c')[i % 3], shade=False)
    center=span*.668
    g.panel(w.plane(center-1.70,center+1.70,.687,6.462,9.562),'wire')
    for x in (.982, span / 2, span - .982):
        g.tube(w.p(x, .413, 6.468), w.p(x, .89, 6.847), .036, '393447', n=6)
        w.box(x, .869, 6.891, .429, .168, .145, '55505e')
        w.box(x, .858, 6.967, .366, .126, .024, 'b5a9aa')


def giant_screen(g):
    # At each station, share the same vertex positions and UV between the
    # adjoining modules. The image bends continuously around both returns.
    g.group('西楼 · 弧面主屏与检修边框')
    guide = [(-42.94,5.32),(-32.45,-4.35),(-25.72,-9.68),
             (-21.39,-12.59),(-18.08,-12.69),(-16.62,-11.74),(-9.61,-3.14)]
    track = [guide[0]]
    for a, b, c in zip(guide, guide[1:], guide[2:]):
        for j in range(9):
            t = j / 8
            track.append(tuple(q + .41 * ((1 - t)**2 * (p - q) + t**2 * (r - q))
                               for p, q, r in zip(a, b, c)))
    track.append(guide[-1])
    arc = [0.]
    for a, b in zip(track, track[1:]):
        arc.append(arc[-1] + hypot(b[0] - a[0], b[1] - a[1]))
    def station(i, offset, z):
        x, y = track[i]
        return (x + offset * (x + 21.7) * .083, y + offset * (y - 1.88) * .083, 14.98+(z-12.104)*1.327)
    def rim(i, offset, low, high):
        return [station(k, offset, z) for k, z in
                ((i, low), (i + 1, low), (i + 1, high), (i, high))]
    for i in range(len(track) - 1):
        u0, u1 = (.203 + .586 * arc[k] / arc[-1] for k in (i, i + 1))
        g.panel(rim(i, 0, 12.104, 27.204), 'winter', u0, u1, .076, .614)
        g.face(rim(i, -.45, 12., 27.363)[::-1], '323445')
        for bottom, top, color, depth in [
            (11.33, 12., '746467', -.118), (12., 12.104, '343142', 0),
            (27.204, 27.363, '404052', 0)
        ]:
            g.face(rim(i, depth, bottom, top), color)
        for z, d0, d1, color in [
            (11.33, -.118, -.43, '453846'),
            (12., 0, -.118, '504a56'), (27.363, -.45, 0, '726a71')
        ]:
            g.face([station(i, d0, z), station(i + 1, d0, z),
                    station(i + 1, d1, z), station(i, d1, z)], color)
        if i % 4 == 0:
            for z in (11.58, 27.052):
                p = station(i, -.32, z)
                g.tube(p, station(i, -3.044, z), .136, '424052', n=6)
    for i in (0, -1):
        g.face([station(i, d, z) for d, z in
                ((0, 12.), (-.45, 12.), (-.45, 27.363), (0, 27.363))], '332e3d')
        g.tube(station(i, -.028, 11.4), station(i, -.028, 27.33), .071,
               '605b72', n=7)


def windows(w, low, high, rng, step=2.48, warm=.22):
    """Tinted spandrels, sky reflections and dots of tungsten interior light."""
    width = w.length
    rows = int((high - low) / step)
    count = max(3, round(width / 1.499))
    dx = (width - .415) / count
    for k in range(rows):
        z = low + k * step
        h = step * .763
        w.box(width / 2, .073, z + .048, width - .043, .197, .14, '232436')
        w.box(width / 2, .082, z + h + .204, width - .032, .234, .092, '555368')
        for j in range(count):
            a = .231 + j * dx
            b = a + dx - .056
            z0, z1 = z + .136, z + h + .141
            if rng.random() < warm:
                w.rect(a, b, .061, z0, z1, rng.choice(('946c6e', '72535d', '936973')))
                w.rect(a + .13, b - .085, .078, z0 + .048, z1 - .245,
                       rng.choice(('dc9983', 'c58a7b', 'f8bd8d')))
                w.rect(a + .19, b - .145, .087, z1 - .38, z1 - .303, 'fce0b6')
                for n in range(4):
                    x = a + .236 + n * .153
                    zz = z0 + .298 + n * .198
                    w.rect(x, x + .082, .093, zz, zz + .072, 'fff3d4')
                w.rect(a + .065, b - .196, .106, z0, z0 + .28, '665366')
            else:
                w.rect(a, b, .051, z0, z1, rng.choice(('473e56', '393850', '454158',
                                                          '565064', '2c334c', '453b52')))
                if rng.random() < .5:
                    w.rect(a + .031, b - .041, .062, z1 - .178, z1 - .051, '5d586d')
                if rng.random() < .28:
                    w.rect(a + .183, a + .32, .073, z0 + .45, z1 - .206, '695268')
            if j % 3 == 0:
                w.box(a - .025, .073, z + h * .5 + .13, .059, .11, h, '2f2d3f')


def stairs(g):
    """Two half-flights per floor in the setback behind the corner shop."""
    g.group('西楼 · 安全梯与管线')
    g.box((-10.647, -13.296, 8.385), (7.302, 10.632, 16.73), '3c465c')
    g.box((-7.378, -20.352, 7.232), (.518, 3.663, 14.374), '252d40')
    for f in range(6):
        z = .13 + 2.8 * f
        g.box((-11.836, -18.646, z + 1.28), (3.56, .18, 2.47), '586079')
        for x in (-12.724, -11.257):
            g.box((x, -18.76, z + 1.65), (.91, .211, .957), '38384c')
            g.box((x, -18.862, z + 1.65), (.715, .071, .798), '3b425d')
        g.box((-12.504, -20.128, z - .116), (1.29, 2.928, .268), '3f455e')
        if f < 5:
            g.box((-7.933, -20.128, z + 1.328), (1.15, 2.91, .172), '414966')
            g.box((-7.933, -21.568, z + 1.653), (1.17, .132, .866), '404961')
            g.box((-10.198,-20.116,z+1.326),(4.386,.205,2.653),'55607d')
            for half in range(2):
                y = -20.903 + half * 1.393
                for k in range(10):
                    x = -11.859 + (k + .5) * .335 if not half else -8.509 - (k + .5) * .335
                    g.box((x, y, z + half * 1.4 + k * .14 + .015),
                          (.335, 1.338, .25), '565e73')
                a, b = (-11.86, -8.51) if not half else (-8.51, -11.86)
                underside = z + half * 1.4 - .331
                g.face([(a,y-.688,underside),(a,y+.688,underside),
                        (b,y+.688,underside+1.4),(b,y-.688,underside+1.4)],'2f364b',False)
                for front in (y - .688, y + .688):
                    a, b = (-11.86, -8.51) if not half else (-8.51, -11.86)
                    low = z + half * 1.4
                    for z0, z1, col, d in ((-.331, .093, '2f374c', .004),
                                            (.093, .938, '62728e', .007)):
                        g.face([(a, front - d, low + z0), (b, front - d, low + 1.4 + z0),
                                (b, front - d, low + 1.4 + z1), (a, front - d, low + z1)], col)
                if half==0:
                    for k in range(14):
                        u=-11.86+(k+.492)*3.35/14
                        level=z+.093+(k+.51)*.1
                        g.box((u,-21.61,level),(.204,.058,.034),'9da4ad')
                        g.box((u-.093,-21.604,level-.05),(.021,.036,.069),'454e65')
            g.box((-12.508, -21.569, z + .338), (1.289, .112, .848), '444d68')
            g.box((-13.09, -20.12, z + .344), (.12, 2.881, .84), '4e5a72')
        if f in (1, 3):
            g.box((-7.069, -20.905, z + 1.246), (.264, 1.276, 2.257), '232231')
            g.panel([(-6.917, y, zz) for y, zz in
                     ((-21.5, z + .19), (-20.31, z + .19),
                      (-20.31, z + 2.32), (-21.5, z + 2.32))], 'sideB' if f==1 else 'sideA')
    for level in (0,2.8,5.6,8.4,11.2):
        g.box((-7.782,-21.323,level+2.422),(.88,.431,1.168),'222a40')
        g.box((-7.755,-21.548,level+2.419),(.716,.04,1.049),'171d30')
        g.box((-7.48,-21.577,level+2.323),(.054,.04,.237),'79808e')
    for i in range(2):
        u=-7.234+i*.331
        g.box((u,-22.213,1.94),(.283,.22,.629),'596379')
        g.box((u,-22.331,1.94),(.233,.038,.509),'79849a')
        g.tube((u,-22.244,.74),(u,-22.244,1.717),.027,'6c7892')
        g.tube((u,-22.245,2.22),(u,-22.245,4.98),.031,'647086')
        z = .54 + i * .235
        bend = -17.41 - i * .39
        path = [(-8.004, -22.19, z), (-6.717, -22.19, z),
                (-6.617, -22.09, z), (-6.617, bend - .118, z),
                (-6.617, bend, z + .162), (-6.617, bend, 4.041),
                (-7.129, bend, 4.041)]
        for a, b in zip(path, path[1:]):
            g.tube(a, b, .083, '545d71', n=8)
        g.tube((-7.485, -22.19, z), (-7.278, -22.19, z), .104, '8891a2', n=8)
        g.box((-7.952, -22.169, z), (.237, .432, .223), '343c52')


def tower(g, rng):
    g.group('西楼 · 阶梯玻璃塔楼与屋顶')
    # Stair landings and the edge of the tower are both supported by the
    # concrete core. Successive office floors cantilever over the side lane.
    for z0,z1,x,y in [(13.87,18.8,-4.29,5.83),(18.8,24.56,-2.89,5.43),
                        (24.56,34.86,-.29,5.21),(34.86,42.283,-1.21,5.87)]:
        width = x + 22.731
        depth = 16.28 - y
        g.box((x - width * .5, y + depth * .5, (z0 + z1) / 2),
              (width, depth, z1 - z0), '1d263c')
        g.box((x - width * .5, y + depth * .5, z0 + .032),
              (width + .106, depth + .09, .169), '2f3143')
        front = Bay(g, (-22.67 if z0 > 27 else -14.303, y), (x, y))
        windows(front, z0 + .201, z1 - .16, rng, step=2.064, warm=.34)
        windows(Bay(g, (x, y), (x, 16.19)), z0 + .212, z1 - .1,
                rng, step=2.064, warm=.2)
        windows(Bay(g, (x, 16.28), (-22.731, 16.28)), z0 + .21, z1 - .14,
                rng, step=2.064, warm=.132)
        for k in range(2 if z0 < 16 else 1):
            condenser(front, front.length - 1.107 - 1.265 * k, z0 + .819, .221)
    g.box((-14.27, 11.127, 42.387), (17.358, 14.66, .322), '424454')
    g.box((-14.44, 10.963000000000001, 43.095), (9.075, 7.378, 1.335), '414152')
    for i in range(4):
        x = -18.39 + 1.86 * i
        g.box((x, 9.277999999999999, 44.187), (1.44, 1.192, .885), '585967')
        for j in range(7):
            g.box((x, 8.638000000000002, 43.872 + .093 * j),
                  (1.27, .152, .056), '323346')
    for x, h in ((-20, 4.86), (-19.4, 3.34)):
        g.tube((x, 14, 42.54), (x, 14, 42.54 + h), .071, '323142', n=8, r2=.032)
        g.ball((x, 14, 42.54 + h), (.058, .058, .092), 'ed5850', n=8, rings=4)


def build(g):
    from street_layout import frame, WEST
    rng=Random(4712)
    frame(g)
    g.group('西楼 · 红雨棚、门贴和转角橱窗')
    edge=(-18.83,-11.64)
    front=(-10.10,-2.91)
    side=(-10.32,-.86)
    corner=(-24.93,-8.79)
    end=(-41.83,6.65)
    shell(g,[end,corner,edge,front,side,(-17.42,7.74),(-26.16,14.94)],.039,5.85,'3c3541')
    main=Bay(g,edge,front)
    corner_store(main,rng)
    w=Bay(g,front,side)
    w.box(w.length/2,.033,1.505,w.length-.004,.133,2.837,'373842')
    for j in range(2):
        w.rect(j+.046,j+.976,.106,.498,2.331,'272d41')
        w.rect(j+.046,j+.976,.109,1.543,2.331,'39394c')
    for i in range(16):
        z=3.114+.067*i
        w.box(w.length/2,.127,z,w.length,.307,.0665,'792531' if 5<=i<10 else '31475d')
    w.box(w.length/2,.13,4.978,w.length,.316,1.556,'797078')
    w.rect(.09,w.length-.09,.302,4.284,5.62,'69252d')
    for u in (.84,1.27):
        w.box(u,.341,3.69,.421,.129,.612,'54535e')
        w.rect(u-.175,u+.175,.409,3.459,3.932,'303144')
    w=Bay(g,side,(-17.42,7.74))
    w.box(w.length/2,.056,1.621,w.length,.19,3.26,'343744')
    for a,b in ((end,corner),(corner,edge)):
        shop(Bay(g,a,b),1,rng)
    g.group('西楼 · 弧顶基座与导向屏')
    shell(g,[end,corner,edge,front,side,(-17.42,7.74),(-26.16,14.94)],5.85,31.9,'1c2936')
    # Poster wraps around the chamfer: its two panels share a vertical seam.
    back=[(-26.41,-8.214),(-18.87,-12.476),(-15.66,-9.255)]
    for i,(a,b) in enumerate(zip(back,back[1:])):
        w=Bay(g,a,b)
        w.box(w.length/2,-.115,9.33,w.length,.202,5.75-.04*i,'29202a')
        g.panel(w.plane(0,w.length,0,6.54,12.05),'group',(.0,.724)[i],(.724,1.)[i],0,1)
    w=Bay(g,end,corner)
    w.poster(w.length*.56,7.149,6.23,11.6,'sideB',.687,(.104,.896,.262,.695))
    w.poster(w.length*.113,4.012,5.97,10.49,'sideA',.657,(0,1,.184,.922))
    for p,q in ((edge,front),(end,corner),(corner,edge)):
        w=Bay(g,p,q)
        for k in range(ceil(w.length/3.3)):
            w.box(k*3.3,.026,10.176,.091,.172,8.486,'645760')
        w.box(w.length/2,.105,13.954,w.length,.454,.64,'6f6261')
    frame(g,-.13,-.25,1.32,size=(1,1,1.085))
    g.group('西楼 · 鳍片屏与线框')
    marquee(Bay(g,(-15.68,-8.63),front))
    # Tuck the rear of the staircase against the original west wall.
    # The original west wall starts at survey Y=7.76. Put both flights
    # in front, including the rear half-landing (max Y=7.71).
    frame(g,-.928,21.848,size=(.676,.758,.828))
    stairs(g)
    frame(g,2.979,1.198)
    g.group('西楼 · 后巷窄窗、垃圾箱与路锥')
    g.box((-13.86,6.85,6.39),(3.24,3.13,12.74),'575d79')
    w=Bay(g,(-15.48,5.285),(-12.24,5.285))
    for j in range(5):
        w.box(1.87,.059,1.525+2.34*j,.735,.157,1.201,'343849')
        w.rect(1.56,2.17,.148,1.04+2.34*j,2.05+2.34*j,'57566a')
        w.rect(1.59,2.03,.155,1.19+2.34*j,1.941+2.34*j,'5c5160' if j==0 else '4d5071')
        if j==0:
            w.rect(1.681,1.923,.161,1.182,1.329,'f7ce9e')
    for i in range(5):
        z=1.392+2.344*i
        w.box(1.271,.101,z,.537,.143,1.063,'282e44')
        w.rect(1.066,1.463,.189,z-.434,z+.448,'494e68')
        if i==0:
            w.rect(1.118,1.345,.198,z-.383,z-.223,'fff0ce')
    for x in (-14.298,-13.151):
        g.box((x,4.641,.502),(.995,.762,.754),'225051')
        g.box((x,4.641,.909),(1.08,.819,.085),'377373')
        g.box((x,4.622,.967),(.977,.677,.065),'396764')
        g.box((x,4.228,.882),(.259,.03,.062),'7f9491')
        for dx in (-.374,.374):
            g.tube((x+dx-.041,4.41,.159),(x+dx+.041,4.41,.159),.083,'222332',10)
        g.shadow(x,4.60,1.33,1.014,.085)
    for x in (-13.693,-12.772):
        y=4.02
        g.box((x,y,.109),(.322,.34,.058),'6d3335')
        for a,b,c in ((.12,.303,'b53e36'),(.303,.396,'ebe2d9'),(.396,.574,'c2423c')):
            g.tube((x,y,a),(x,y,b),.16-a*.248,c,12,.16-b*.248)
    frame(g)
    giant_screen(g)
    tower(g,rng)
    g.reset_frame()
