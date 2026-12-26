"""场景 2 · 巷口上方的球囊、吊索与环形底座。"""
from math import cos, sin, tau, exp


# All angles refer to the same centre, including the underside details.
Y = -4.2


def point(r, a, z):
    return r * cos(a), Y + r * sin(a), z


def tint(rgb, k, shine=0):
    return ''.join('%02x' % min(255, round(int(rgb[j:j+2], 16) * k + shine * white))
                   for j, white in zip((0, 2, 4), (1, .94, .80)))


def lathe(g, profile, count, origin=(0, Y), gores=0):
    """Join (radius, height, colour) rings. Gold fades into a cool horizon."""
    previous = None
    for r, z, color in profile:
        ring = []
        for i in range(count):
            a = tau * i / count
            seam = ((1 + cos(gores * a)) * .5) ** 5 if gores else 0
            radius = r * (1 - seam * .027)
            p = (origin[0] + radius * cos(a), origin[1] + radius * sin(a), z)
            if gores:
                hot = exp((cos(a + 1.77) - 1) * 85 - ((z - 20.89) / .105) ** 2)
                hot += .38 * exp((cos(a + 2.55) - 1) * 77 - ((z - 20.82) / .11) ** 2)
                c = tint(color, 1 - .23 * seam - .09 * cos(a), 167 * hot)
            else:
                c = color
            ring.append((p, c))
        if previous:
            for i in range(count):
                corners = (previous[i-1], previous[i], ring[i], ring[i-1])
                g.face([v for v, _ in corners], [c for _, c in corners], shade=False)
        previous = ring


def envelope(g):
    g.group('球囊 · 金色顶盖与分瓣蒙皮')
    lathe(g, [
        (.54, 16.84, '151525'), (.77, 16.94, '181927'),
        (1.04, 17.14, '1c1f2b'), (1.35, 17.65, '21232e'),
        (1.59, 18.18, '232733'), (1.79, 18.74, '252a36'),
        (1.91, 19.20, '232633'), (1.96, 19.60, '1b1d28'),
        (1.93, 19.96, '151721'), (1.88, 20.16, '292532'),
        (1.82, 20.34, '44373a'), (1.72, 20.51, '675040'),
        (1.60, 20.63, '745f4d'), (1.46, 20.73, '786860'),
        (1.30, 20.82, '877567'), (1.12, 20.89, '90806e'),
        (.91, 20.96, '8a7662'), (.70, 21.01, '76624e'),
        (.48, 21.04, '645143'), (.23, 21.06, '554539')], 96, gores=8)
    for z, radius, h, color in [
        (21.06, .25, .054, '443637'), (21.10, .18, .032, '967955'),
        (16.89, .71, .15, '191d29'), (16.79, .63, .06, '4d4a54'),
        (16.72, .45, .09, '242838')]:
        g.tube(point(0, 0, z-h/2), point(0, 0, z+h/2), radius, color, n=32)

    # The small paired gold and rose globes keep their different offsets
    # along the street. They remain distinct from either viewing direction.
    g.group('两翼 · 金色及蔷薇色小球')
    for x, dy, z, r, rose in [
        (-3.41, .36, 14.54, .365, True), (-2.95, .94, 14.82, .354, True),
        (-2.33, -.33, 14.29, .315, False), (-1.71, .16, 14.83, .295, False),
        (1.93, -.32, 14.48, .335, False), (2.73, .18, 14.89, .34, True),
        (3.51, -.12, 14.43, .365, True), (3.81, .62, 15.29, .298, False),
        (2.95, 1.04, 15.99, .282, False)]:
        r *= 1.11
        palette = (('282431', '242431', '2d2934', '493744', 'aa6767', 'efb199', 'ffcab1')
                   if rose else
                   ('242731', '202831', '2b3334', '48462a', 'a89724', 'ebce33', 'ffdf59'))
        previous = None
        for j in range(13):
            a = (j/12 - .5) * tau/2
            current = []
            for i in range(16):
                b = tau * i/16
                rr = r * cos(a) * (1 + .09 * sin(a))
                p = (x + rr*cos(b), Y + dy + rr*sin(b), z + 1.13*r*sin(a))
                glint = exp(53*(cos(b+1.96)-1) - ((a-.785)/.20)**2)
                c = tint(palette[max(0, min(6, j-4))], 1 - .11*cos(b), 120*glint)
                current.append((p, c))
            if previous:
                for i in range(16):
                    strip = [previous[i-1], previous[i], current[i], current[i-1]]
                    if j == 1:
                        strip.pop(0)
                    if j == 12:
                        strip.pop()
                    g.face([v for v, _ in strip], [c for _, c in strip], shade=False)
            previous = current


def platform(g):
    g.group('悬台 · 锥芯、下罩与内凹底灯')
    # The shell wraps up into an inset cavity underneath the platform.
    lathe(g, [
        (.10, 11.02, '26425d'), (.51, 10.95, '1e354a'), (.74, 10.93, '122032'),
        (1.02, 10.79, '132934'), (1.10, 10.75, '244557'), (1.17, 10.74, '68ebfe'),
        (1.22, 10.74, '58c3db'), (1.25, 10.73, '294258'), (1.31, 10.72, '172536'),
        (1.43, 10.74, '091423'), (1.70, 11.01, '132946'), (1.76, 11.13, '15263d'),
        (1.86, 11.21, '15202f'), (1.92, 11.25, '282d40'), (1.92, 11.35, '111523'),
        (1.77, 11.43, '303140'), (1.77, 11.51, '161928'), (2.12, 11.73, '202638'),
        (2.12, 11.81, 'd05a33'), (2.08, 11.84, 'ff8150'), (1.55, 11.89, '21293e'),
        (1.26, 12.04, '344961'), (.90, 12.26, '32506a'), (.64, 12.72, '232741'),
        (.73, 13.44, '171d28'), (.49, 14.53, '1a202a'), (.24, 17.225, '222634')], 48)
    g.tube(point(0, 0, 10.98), point(0, 0, 11.11), .145, '599ebc', n=18)
    g.tube(point(0, 0, 16.02), point(0, 0, 16.10), 1.34, '191a27', n=40)
    g.tube(point(0, 0, 16.00), point(0, 0, 16.11), 1.08, '292737', n=40)
    for k in range(8):
        a = .25 + tau*k/8
        # Nested blue lit panels set into the bevel of the bottom shell.
        for width, h, r, c in [
            (.219, .195, 1.61, '142e55'), (.184, .167, 1.625, '16467b'),
            (.150, .125, 1.64, '1682d9'), (.115, .091, 1.652, '30d4ff'),
            (.084, .056, 1.66, 'bef5ff')]:
            g.face([point(r + dz*.96, a + da, 10.89 + dz)
                    for da, dz in [(-width,-h/2), (width,-h/2), (width,h/2), (-width,h/2)]],
                   c, shade=False)
        g.box(point(1.90, a+.39, 11.293), (.095, .66, .155), '533431', angle=a+.39)
        g.box(point(1.95, a+.39, 11.293), (.02, .57, .075), '6bd4ff', angle=a+.39)
        g.tube(point(.46, a, 10.95), point(1.01, a, 10.79), .023, '32566a', n=6)

    g.group('悬台 · 橙光边梁与拉索')
    for k in range(5):
        a = tau*k/5 - 1.97
        b = a + tau/10
        p = point(3.72, b, 12.42)
        for side in [-1, 1]:
            q = point(1.72, b + side*.42, 11.76)
            g.tube(q, p, .055, '303748', n=7)
            g.tube(point(.81, b, 12.34), point(3.20, b + side*.23, 12.44),
                   .041, '384253', n=7)
        g.tube(p, point(3.72, b+tau/5, 12.42), .096, '1b2130', n=8)
        g.box(point(3.045, a, 12.47), (.32, 3.41, .30), '212637', angle=a)
        g.box(point(3.15, a, 12.602), (.137, 3.18, .058), '706457', angle=a)
        for r, h, c in [(3.204, .163, 'b44520'), (3.217, .106, 'ff692a'),
                        (3.225, .043, 'ff8e4c')]:
            g.box(point(r, a, 12.48), (.019, 2.895, h), c, angle=a)
        g.tube(point(3.67, b, 12.35), point(3.67, b, 12.60), .158, '394253', n=10)
        g.ball(point(3.67, b, 12.603), (.093, .093, .06), 'ffebcc', n=8, rings=4)

        # Use round stays so the cyan edge also reads from underneath.
        last = None
        for j in range(25):
            t = j/24
            u = 1-t
            radius = .34*u**3 + 3*.86*t*u*u + 3*1.42*t*t*u + 3.67*t**3
            z = 16.74*u**3 + 3*15.31*t*u*u + 3*12.74*t*t*u + 12.61*t**3
            v = point(radius, b, z)
            if last:
                g.tube(last, v, .027, '69ecf5', n=6)
            last = v


def build(g):
    envelope(g)
    platform(g)
