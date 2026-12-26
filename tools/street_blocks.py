"""Scene 2: buildings around the broad cross street, in Blender metres."""
from math import pi,cos,sin,exp
from street_layout import frame,anchor
from random import Random


class Front:
    """A facade with local +u to the viewer's right and +v into the building."""

    def __init__(self, g, rng, x, y, turn=0):
        self.g, self.rng = g, rng
        self.x, self.y, self.turn = x, y, turn
        self.c, self.s = ((1, 0), (0, 1), (-1, 0), (0, -1))[turn % 4]

    def point(self, u, v, z):
        return self.x + self.c*u - self.s*v, self.y + self.s*u + self.c*v, z

    def corner(self, u, v, turn):
        x, y, _ = self.point(u, v, 0)
        return Front(self.g, self.rng, x, y, self.turn + turn)

    def box(self, u, v, z, w, d, h, color):
        self.g.box(self.point(u, v, z), (w, d, h), color, angle=self.turn*pi/2)

    def strip(self, u, v, z, w, h, color):
        self.plane(v, [(u-w/2, z-h/2), (u+w/2, z-h/2),
                       (u+w/2, z+h/2), (u-w/2, z+h/2)], color)

    def gradient(self, u, v, z, w, h, bottom, top):
        self.strip(u, v, z, w, h, (bottom, bottom, top, top))

    def plane(self, v, points, color):
        self.g.face([self.point(u, v, z) for u, z in points], color, shade=False)

    def pipe(self, a, b, r, color):
        self.g.tube(self.point(*a), self.point(*b), r, color, n=8)

    def screen(self, u, v, z, w, h, image):
        if v<-.12:
            for off in (-.374,0,.374):
                self.box(u+off*w,(v+.055)/2,z,.14,-v+.096,h*.814,'272833')
        self.box(u, v-.1, z, w+.28, .38, h+.28, '1b1b28')
        self.box(u, v-.27, z, w+.1, .12, h+.1, '454452')
        self.g.panel([self.point(u+x*w/2, v-.34, z+y*h/2)
                      for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], image)

    def windows(self, u, v, z, w, h, count, lit=(), ribs=False, blue=False):
        """Recess the glazing between the sill, head and mullion profiles."""
        step = w / count
        dark = ('213149', '283854', '293b57', '2b3851', '2b3653') if blue else (
            '484660', '494860', '413f59', '46415c', '45485e', '47506a')
        warm = ('b98076', '996d6d', 'bf8f83', 'bc8874', 'c79084')
        self.box(u, v-.035, z, w+.14, .11, h+.11, '252733')
        self.box(u, v-.09, z+h/2+.01, w+.21, .24, .078, '343443')
        self.box(u, v-.083, z-h/2-.04, w+.18, .19, .065, '626577')
        for i in range(count):
            x = u+(i-(count-1)/2)*step
            color = self.rng.choice(warm if i in lit else dark)
            sky = '303a54' if blue else '34324b'
            self.gradient(x, v-.099, z-.018, step-.043, h-.066,
                          color, '725465' if i in lit else sky)
            if i in lit:
                # Baffles and reflected pools of light inside individual offices.
                for j in range(4):
                    a = x + (j-1.5)*step*.22
                    base = self.rng.choice(('dca480','c78279','e8b384','ba837c'))
                    self.gradient(a, v-.113, z-.065*h, step*.193, .78*h, base, '956871')
                self.strip(x, v-.132, z+.25*h, .61*step, .057*h, 'fff2d6')
                self.strip(x+.16*step, v-.126, z-.398*h, .47*step, .13*h, '82616a')
                if i % 2:
                    self.strip(x-.24*step, v-.127, z-.036*h, .112*step, .25*h, 'ffe7bc')
            elif ribs and self.rng.random() < .35:
                self.strip(x, v-.107, z+.31*h, step-.058, .128*h, '55536a')
            if i and ribs:
                self.box(x-step/2, v-.121, z, .041, .09, h-.056, '303146')

    def entry(self, u, z, w, trim):
        self.box(u, -.19, z+1.66, w+.3, .41, 3.32, '262836')
        self.box(u, -.4, z+.17, w+.32, .28, .29, '525062')
        count = max(3, int(w/1.2) | 1)
        s = w/count
        for i in range(count):
            x = u+(i-(count-1)/2)*s
            self.strip(x, -.418, z+1.55, s-.056, 2.87, '314054')
            self.plane(-.425, [(x-s*.43, z+1.12), (x+s*.44, z+1.68),
                               (x+s*.44, z+2.89), (x-s*.43, z+2.89)], '44556c')
            self.box(x-s*.5, -.427, z+1.55, .064, .13, 3.01, '565b6c')
        self.box(u, -.467, z+2.41, w, .12, .094, '293345')
        self.box(u, -.794, z+3.37, w+.63, 1.59, .24, trim)
        self.box(u, -1.57, z+3.29, w+.6, .081, .062, 'a89782')
        self.box(u, -.73, z+3.231, w-.9, .25, .056, 'f9d5a0')
        for sign in (-1, 1):
            self.box(u+sign*.39*s, -.53, z+1.26, .051, .09, .54, 'b2ad96')


def eastern_end(g, rng):
    f = Front(g, rng, 86, -59, -1)
    b, s = f.box, f.strip
    g.group('东段 · 白色幕墙与双排百叶')
    b(0, 7.7, 12.18, 35.4, 15.4, 24.36, '888da2')
    b(0, 7.7, 24.39, 35.62, 15.65, .37, 'a1a7b6')
    b(0, .12, 7.63, 35.65, .42, .21, '63687b')
    f.gradient(0, -.007, 15.92, 35.34, 16.56, '768096', '969bac')
    for i, lights in enumerate(((4,), (11, 12, 13, 14, 15), (8, 9, 10, 11, 12, 13), ())):
        z = 9.53+4.19*i
        f.windows(0, 0, z, 24.78, 2.07, 17, lights, True)
        for j in range(7):
            b(-14.94+j*4.98, -.022, z+1.87, 4.954, .09, 1.47,
              '8f94a8')
            f.gradient(-14.94+j*4.98, -.076, z+1.87, 4.954, 1.47, '848da3', '9298ad')
        if i == 3:
            for x, w in [(-7.56, 4.46), (-3.44, 2.95)]:
                s(x, -.167, z-.153, w, .341, 'fffcf5')
        if i == 2:
            for x in (.23,2.35,4.55,6.57):
                s(x, -.192, z+.012, .242, .805, 'fff0bf')
    for sign in (-1, 1):
        b(sign*16.9, -.068, 15.83, .35, .22, 15.42, '73798c')
        b(sign*17.37, -.093, 15.85, .34, .39, 15.44, '979dae')
        for mid in (13.7, 19.8):
            heights = [(-3,12.91), (-1.56,14.99), (1.56,14.99), (3,12.91)]
            f.plane(-.127, [(sign*x, mid+h) for h, x in heights], '636c82')
            for j in range(19):
                h = .303*(j-9)
                w = min(2.16, (3-abs(h))*1.51)
                b(sign*(12.83+w/2), -.193, mid+h, w, .22, .124, '778398')
        # Four storeys of reflected side windows carry round each corner.
        side = f.corner(sign*17.7, 7.7, sign)
        for j in range(5):
            side.windows(0, 0, 5.33+4.21*j, 13.88, 1.87, 9,
                         (2, 3) if j in (1, 4) else ())
    g.group('东段 · 下层光带及检修门')
    b(0, -.29, 4.41, 24.51, .86, 6.71, 'e3e5eb')
    b(0, -.23, .62, 24.66, .82, 1.16, '939399')
    f.gradient(0, -.731, 4.41, 24.42, 6.63, 'f7f8ff', 'ffffff')
    for j in range(3):
        f.windows(0, -.72, 2.31+2.16*j, 23.25, 1.03, 16,
                  ((9,), (0, 1, 2, 3, 8, 9, 10, 11), (10, 14))[j])
        if j == 1:
            s(2.42, -.889, 4.439, 2.61, .27, 'ffdf97')
    for sign in (-1, 1):
        x = sign*15.08
        b(x, -.24, 3.95, 5.43, 1.19, 7.53, 'e4e5e9')
        f.gradient(x, -.841, 3.95, 5.33, 7.46, 'eff1f9', 'ffffff')
        b(x, -.817, 5.54, 4.15, .17, 3.81, '8a8c97')
        b(x, -.92, 5.54, 3.97, .083, 3.69, 'b7b8be')
        b(x, -.86, 3.16, 3.81, .15, .47, '888992')
        for j in range(3):
            b(x, -.945, 3.02+j*.124, 3.62, .094, .047, '686c7a')
        f.pipe((x-1.95, -.989, 3.71), (x+1.95, -.989, 7.39), .048, '787c87')
    b(0, -.703, .869, 24.2, .069, .293, '715e48')
    for i in range(36):
        x = -11.78 + i*.66
        f.plane(-.746, [(x, .728), (x+.31, .728), (x+.089, 1.012), (x-.21, 1.012)], 'cfaa65')
    g.group('东段 · 屋顶屏及钢架')
    # The screen is raised on a shallow lattice above the parapet.
    for x in range(-15, 16, 3):
        b(x, 2.46, 28.7, .17, .21, 8.51, '303443')
        f.pipe((x, 6.53, 24.49), (x, 2.43, 31.86), .103, '394252')
    for z in (25, 27.3, 29.6, 31.9):
        b(0, 2.58, z, 31.2, .22, .112, '444956')
    f.screen(0, 2.15, 28.82, 32.47, 8.15, 'network')
    for x in (-15.7, 12.3, 14.6):
        b(x, .86, 25.01, 1.42, 1.12, .95, '686e7e')
        f.pipe((x, .221, 25.04), (x, .333, 25.04), .39, '383c49')
        f.pipe((x, .207, 25.04), (x, .241, 25.04), .14, '6e7986')
    for x in (-16.7, -16.25):
        f.pipe((x, 1.21, 24.42), (x, 1.21, 26.35), .047, '8b8d90')


def tower(g, rng, x, y, w, d, floors, style, step=2.94):
    """Distant offices. Some roofs have an offset communications core."""
    body, glass, trim = (
        ('313b52', '29364d', '4c5b70'),
        ('253459', '1d2d53', '526483'),
        ('343a4a', '293242', '434d61'),
        ('534e59', '3e4056', '6f6872'),
        ('202838', '1e2430', '333948'),
    )[style]
    height = floors*step+1
    g.box((x, y, height/2), (w, d, height), body)
    g.box((x, y, height+.17), (w+.18, d+.18, .44), trim)
    for j in range(floors):
        z = 1 + j*step
        g.box((x, y, z+step*.51), (w+.19, d+.19, step*.71), glass)
        if style != 2 or j % 3 == 1:
            g.box((x, y, z+.097), (w+.6, d+.6, .225 if style != 1 else .32), trim)
    # Add subdivisions only to the two visible faces of the skyline.
    for f, span in ((Front(g, rng, x, y-d/2 if y > -78 else y+d/2,
                           0 if y > -78 else 2), w),
                    (Front(g, rng, x-w/2 if x > 0 else x+w/2, y, -1 if x > 0 else 1), d)):
        for j in range(floors):
            z = 1 + j*step
            n = max(4, int(span/1.91))
            for i in range(n):
                chance = rng.random()
                if chance > .38:
                    continue
                color = ('d8af93' if chance < .012 and style not in (1,4) else
                         rng.choice(('33415d', '2d3f57', '283951','313853')))
                f.strip((i-(n-1)/2)*span/n, -.107, z+.51*step,
                        span/n-.074, .65*step, color)
        if style == 4:
            for u in (-.414,-.019,.372):
                f.box(u*span,-.21,height/2,.33,.69,height+.61,'3d465d')
        if style == 0:
            for u in (.36, -.421):
                f.box(u*span, -.17, height/2, .58, .72, height+.38, trim)
        if style == 2:
            f.box(.155*span, -.23, height/2, span*.16, .54, height-.59, '303546')
            for z in range(2, int(height), 3):
                f.box(.155*span, -.519, z, span*.161, .12, .35, '222a39')
    if style == 1:
        g.box((x-w*.24, y+d*.44, height/2+1.39), (w*.51, d*.25, height+2.95), '304467')
        g.box((x-w*.49, y+d*.28, height/2+1.5), (.85, d*.23, height+2.93), '697289')
    if style == 3:
        g.box((x, y, height+1.13), (w+.24, d*.84, 1.68), '867169')
    roof = 2.42 if style == 0 else 1.63
    g.box((x, y, height+roof/2-.073), (w*.66, d*.61, roof), body)
    if style in (0, 2):
        x0 = x-w*.185
        g.tube((x0, y, height+roof-.21), (x0, y, height+roof+1.49), .16, trim, n=8)
        g.box((x0, y, height+roof+1.53), (3.32, .29, .19), '767787')


def west_end(g, rng):
    g.group('西段 · 横带裙楼')
    f = Front(g, rng, -99.5, -60, 1)
    f.box(0, 6, 7.23, 24.2, 12, 14.46, '4d586e')
    for i in range(6):
        z = 1.86+i*2.17
        f.box(0, 5.98, z, 24.49, 12.28, 1.34, '2c3851')
        for j in range(12):
            f.strip((j-5.5)*2.1, -.175, z, 2.06, 1.25, rng.choice(('293751', '313f58', '39465a')))
    f.box(0, 5.95, 14.4, 24.69, 12.7, .67, '3d4556')
    f.box(0, -.26, .965, 24.22, .64, .318, '4c4b54')
    for j in range(-11, 12, 4):
        f.box(j, -.29, 1.76, .19, .34, 3.5, '5a626e')
    for j in range(6):
        f.box(-10+j*4, 2.11, 15.15, 2.07, 1.55, .84, '555768')
    g.group('西段 · 深蓝双塔与通信楼')
    # Slim communications office between the striped tower and the shops.
    tower(g,rng,-106,-26.17,8.13,7.24,10,0,3.121)
    g.box((-106,-26.17,33.31),(8.48,7.55,2.302),'565e74')
    g.box((-106,-26.17,34.51),(8.58,7.645,.17),'39445b')
    g.box((-106,-26.17,34.81),(6.11,4.86,.65),'737685')
    g.tube((-105.64,-26,35.11),(-105.64,-26,37.68),.093,'19273b')
    g.box((-105.64,-26,37.68),(.134,3.08,.119),'172135')
    tower(g, rng, -119, -94, 25, 24, 12, 2, 2.74)
    tower(g, rng, -88, -13.5, 13, 14, 8, 0)
    tower(g, rng, -109, -13, 16, 13, 8, 2)
    tower(g, rng, -87.96, -24, 12, 12, 6, 1)
    tower(g, rng, -101, -91, 16, 17, 9, 2)
    tower(g, rng, -123, -35, 14, 17, 11, 0)


def sign_stack(f, u, z, count):
    f.box(u, -.76, z, .18, 1.63, 3.12*count+.67, '292d39')
    for i in range(count):
        level = z + (i-(count-1)/2)*3.12
        f.box(u, -1.12, level, .41, 1.84, 3.07, '393848')
        if i == count-1:
            f.box(u, -1.12, level, .442, 1.77, 2.99, 'b32644' if count == 4 or f.x < -95 else '28edaf')
        else:
            for sign in (-1, 1):
                side = f.corner(u+sign*.207, -1.12, sign)
                f.g.panel([side.point(x*.844, -.01, level+y*1.49)
                           for x, y in ((-1,-1), (1,-1), (1,1), (-1,1))], ('sideB','sideA','portrait')[i])
        f.box(u, -2.042, level, .325, .03, 2.63,
              ('50536a', '51637b', '757b8a', '842b4b')[i % 4])


def ducts(f, u, z):
    """Wall-mounted air duct with a return elbow and flanged links."""
    f.box(u, -.565, z+2.12, 1.68, 1.18, 4.16, '565e71')
    for j in range(7):
        f.box(u, -1.18, z+.41+j*.47, 1.44, .18, .24, '3d4659')
        f.box(u, -1.26, z+.55+j*.47, 1.55, .24, .068, '78818f')
    f.pipe((u, -.63, z+4.12), (u, -.63, z+6.63), .481, '84848b')
    f.pipe((u, -.63, z+6.6), (u, -.35, z+6.93), .479, '88888f')
    f.pipe((u, -.36, z+6.92), (u, .07, z+6.92), .475, '686878')
    for h in (4.33, 6.35):
        f.pipe((u, -.63, z+h), (u, -.63, z+h+.119), .55, '515365')


def block(f, w, depth, floors, wall='414759', trim='61677a', pitch=3.19,
          screen=None, z0=.02, bright=False):
    """A shorter mixed-use building with a raised canopy and roof plant."""
    height = floors*pitch+4.48
    top = z0+height
    f.box(0, depth/2, z0+height/2, w, depth, height, wall)
    f.box(0, depth/2, top-.06, w+.53, depth+.57, .33, trim)
    f.box(0, depth/2, top+.23, w-.35, depth-.65, .38, '434857')
    f.box(w*.23, depth*.56, top+1.1, w*.27, depth*.47, 1.98, wall)
    for j in range(3):
        x = -w*.4+j*1.77
        f.box(x, 2.81, top+.87, 1.41, 1.31, 1.21, '575967')
        for i in range(3):
            f.strip(x, 2.126, top+.77+i*.18, 1.21, .089, '353947')
    for x in (-w*.28, w*.24):
        f.entry(x, z0+.078, w*.386, trim)
    f.box(0, depth/2-.15, z0+3.98, w+.14, depth+.48, .42, trim)
    sides = [f.corner(sign*w/2, depth/2, sign) for sign in (-1, 1)]
    back = f.corner(0, depth, 2)
    for sign in (-1, 1):
        f.box(sign*(w/2-.36), -.052, z0+height/2, .44, .23, height+.09, trim)
    for j in range(floors):
        z = z0+5.91+j*pitch
        if not screen or j >= 3:
            n = round(w/1.7)
            lit = [i for i in range(n) if f.rng.random() < (.27 if bright else .14)]
            f.windows(0, 0, z, w-1.74, pitch*.56, n, lit, j < 2)
        for side in sides:
            n = round(depth/2)
            lit = [i for i in range(n) if f.rng.random() < (.2 if bright else .06)]
            side.windows(0, 0, z, depth-1.55, pitch*.52, n, lit, False, True)
        if j % 2 == 1:
            back.windows(0, 0, z, w-1.71, pitch*.42, round(w/2), blue=True)
    if screen:
        f.screen(0, -.23, 4.62+pitch*1.41, w-.87, pitch*2.73, screen)
    return top


def north_side(g, rng):
    g.group('北侧 · 西端灯箱及橙褐裙楼')
    f = Front(g, rng, -42.7, -34.7)
    block(f, 16.41, 17.35, 3, '323949', '5c5564', screen='group')
    sign_stack(f, -7.28, 12.39, 4)
    for x in (-6.8, -2.9, 2.9, 6.8):
        f.pipe((x, .046, 14.1), (x, -1.76, 14.1), .046, '24273a')
        f.box(x, -1.67, 14.08, .68, .33, .11, '323446')
        f.box(x, -1.67, 14.01, .59, .26, .04, 'ead3ae')
    f = Front(g, rng, -60.4, -31.2)
    block(f, 17.3, 18.14, 6, '44485b', '8a8083', bright=True)
    f.screen(-3.21, -.46, 16.13, 7.88, 14.03, 'sideB')
    ducts(f, 7.25, 5.54)
    f = Front(g, rng, -75, -35.3)
    block(f, 10.92, 14, 4, '405361', '6a7886')
    f.box(.02, -.54, 8.12, 10.56, .41, 4.12, '29384a')
    f.screen(.02, -.86, 8.12, 10.11, 3.44, 'live')
    tower(g, rng, -57, -5, 17, 12, 9, 0)
    anchor(g,49.18,-35.3,51.2,18.44,pi/4,.94)
    g.group('北侧 · 东段玻璃配楼')
    f = Front(g, rng, 49.18, -35.3)
    block(f, 16, 22.44, 7, '243248', '465067', pitch=3.36, bright=True)
    # Offset blade sign, legible when looking along the street.
    f.screen(-3.1, -.48, 13.14, 8.84, 15.71, 'sideA')
    side = f.corner(-8, 9.88, -1)
    side.screen(0, -.43, 15.82, 10.9, 19.43, 'sideB')
    f = Front(g, rng, 66.12, -31.78)
    block(f, 16.82, 19.1, 4, '36506e', '697794')
    f.box(0, -.73, 11.33, 16.4, .91, 10.8, '232431')
    for i in range(8):
        x = -7.64+i*1.91
        f.plane(-1.23, [(x,14.44), (x+.91,14.44), (x+1.76,16.47), (x+.87,16.47)], 'd5b942')
    f.screen(0, -1.27, 10.23, 14.89, 6.89, 'group')
    f = Front(g, rng, 80, -35.88)
    block(f, 9.7, 22.6, 4, '3c4b62', '606c80')
    sign_stack(f, -3.43, 9.24, 3)
    tower(g, rng, 56, -4, 19, 14, 12, 0)
    tower(g, rng, 82.4, -6, 14, 13, 9, 3)


def southwest(g, rng):
    g.group('广场西侧 · 折角窗与大型卷门')
    f = Front(g, rng, -28, -95.2, 1)
    f.box(0,9.12,4.43,14.4,18.24,8.86,'344e75')
    f.box(0,9.12,8.79,14.59,18.58,.398,'475875')
    f.gradient(0,-.043,4.324,14.39,8.544,'31547b','335274')
    for h in (2.045,5.794):
        f.strip(0,-.064,h,14.39,.033,'1f3552')
        f.strip(0,-.066,h-.037,14.39,.023,'4d6481')
    f.box(0,-.078,4.492,14.4,.135,.102,'151f34')
    f.windows(0,0,7.317,13.35,.962,13,(),True)
    inside=Random(675)
    for i in (0,1,4,7,9,10,11,12):
        u=(i-6)*13.35/13
        f.gradient(u,-.147,7.318,.96,.875,'4e4555' if i else 'ce9576','7d625c')
        for j in range(4):
            x=u+(j-1.5)*.224
            f.strip(x,-.151,7.324,.036,.841,'493e49')
            if (i+j)%3==1:
                f.strip(x,-.166,7.39,.054,.65,'9d7c70')
        for j in range(23 if i>=9 else 7):
            x=u+inside.uniform(-.453,.454)
            z=inside.uniform(6.957,7.68)
            r=inside.uniform(.016,.064)
            f.strip(x,-.18-j*.0005,z,r,.96*r,inside.choice(('d79e75','fee7aa','b49280')))
        if i==0:
            f.gradient(u-.095,-.201,7.267,.358,.26,'ce966d','fff5ce')
            f.strip(u-.096,-.21,7.357,.262,.083,'fffedd')
    f.box(.195,-2.28,4.42,.083,.124,8.67,'171f2b')
    side = f.corner(7.2, 9.12, 1)
    side.gradient(0,-.043,4.29,18.215,8.552,'777583','797785')
    side.windows(3.98, 0, 7.25, 7.14, 1.08, 7, (4, 5), True)
    side.box(-1.5, -.07, 2.86, 14.6, .36, 5.76, '272e47')
    side.box(-1.5, -.29, 2.68, 14.25, .12, 5.35, '979097')
    for i in range(49):
        side.box(-8.49+i*.29, -.357, 2.74, .064, .093, 5.293, '464556')
    side.box(-1.5, -.27, 5.49, 14.31, .38, .23, '3a4158')
    side.entry(7.12, .106, 2.84, '66728b')
    g.group('广场西侧 · 屋顶设备及广告钢架')
    f = Front(g, rng, -40.90, -87.92, 2)
    f.box(0, 5.91, 14.3, 13.72, 11.82, 11.86, '74513d')
    for j in range(4):
        f.windows(0, 0, 10+j*2.74, 12.74, 2.13, 10, (6, 8) if j == 1 else (), True, True)
    for x in (-5.15, -2.58, 0, 2.58, 5.15):
        f.box(x, -.166, 14.33, .224, .16, 11.67, '986943')
    f.box(0, 5.91, 20.25, 13.98, 12.19, .45, '9f7147')
    f.screen(1.66, -.53, 14.61, 9.17, 4.58, 'group')
    for j in range(4):
        f.pipe((-.96+2.07*j,.039,11.43),(-.96+2.07*j,-1.721,11.43),.042,'232b3a')
        f.box(-.96+2.07*j,-1.74,11.52,.568,.362,.218,'342e34')
        f.box(-.96+2.07*j,-1.74,11.64,.47,.317,.061,'ebdfb3')
    f.pipe((-.96,-1.58,11.43),(5.31,-1.58,11.43),.066,'282e3a')
    reveal=f.corner(-6.86,5.91,-1)
    for j in range(4):
        reveal.windows(3.41,-.031,10.13+j*2.692,4.716,2.041,4,(),True,True)
        reveal.box(3.386,-.178,11.344+j*2.693,5.04,.19,.297,'8d5a34')
    for t in (1.156,2.213,3.403,4.599,5.81):
        reveal.box(t,-.212,14.387,.171,.221,11.671,'986540')
    reveal.pipe((1.05,-.391,8.72),(1.05,-.391,20.05),.092,'2d3039')
    f = Front(g,rng,-31.13,-94.93,1)
    f.box(-1.4,1.38,14.49,8.15,3.38,11.34,'302f28')
    from street_skyline import roof_service,blue_return
    roof_service(f)
    blue_return(g)
    g.group('西南侧 · 设备楼与竖屏')
    f = Front(g,rng,-55.85,-85.95,2)
    f.box(0,8.682,8.78,16.12,17.36,17.56,'8d8785')
    f.box(0,8.686,2.705,16.161,17.439,5.4,'234447')
    for x in (-6.8,-3.6,-.4,2.8,6.):
        f.box(x,-.106,2.71,.064,.22,5.393,'203739')
        f.box(x,-.061,11.56,.09,.127,12.19,'a5998a')
        f.windows(x,-.063,9.59,2.672,3.43,3)
    side=f.corner(-8.06,8.68,-1)
    side.box(0,-.063,11.471,17.364,.172,11.968,'465776')
    side.box(0,-.168,2.744,17.339,.245,5.433,'1b4146')
    for h in (7.371,10.22,13.09,15.82):
        side.windows(3.12,-.216,h,10.31,1.077,9,(2,6,7,8) if h>11 else (),True)
    for u in (2.79,5.68,8.32):
        side.box(u,-.306,2.73,.092,.108,5.397,'19383d')
    side.box(8.231,-.164,11.54,.735,.424,12.24,'ac9d8a')
    side.box(6.68,.584,18.18,3.31,2.56,1.84,'797268')
    side.box(6.68,.584,19.116,3.58,2.67,.203,'514c4a')
    sign_stack(Front(g,rng,-82.8,-85.65,2),0,9.72,2)
    f.screen(.22,-1.359,12.655,12.8,6.1,'network')
    for j in range(9):
        a=-6.004+1.43*j
        f.pipe((a,.027,15.89),(a,-1.29,14.65),.031,'292636')
        f.pipe((a,.027,9.65),(a,-1.29,10.87),.031,'292636')
        f.box(a,-1.31,12.73,.086,.139,4.55,'242434')
    f = Front(g, rng, -69.36, -88.8, 2)
    block(f, 11.88, 19.81, 4, '404c55', '406468', 3.08)
    sign_stack(Front(g,rng,-97.25,-84.82,2),0,11.78,3)
    f = Front(g, rng, -82.07, -89.7, 2)
    block(f, 12.06, 18.51, 5, '3d3f54', '62657b')
    f.screen(-.6, -.35, 12.17, 8.82, 15.77, 'portrait')
    rear=Front(g,rng,-95.02,-89.77,2)
    block(rear,13.39,13.7,3,'393c4b','686b75')
    rear.box(.48,3.67,15.241,9.36,7.84,3.52,'45445a')
    rear.box(.48,3.686,17.071,9.67,8.04,.174,'535565')
    for j in range(11):
        rear.box(-1.65,-.293,14.491+.17*j,3.27,.16,.066,'303445')
    for x,y,z,count in ((-82.8,-85.65,9.72,2),(-97.25,-84.82,11.78,3)):
        post=Front(g,rng,x,y,2)
        for h in (z-1.4*count+.26,z+1.4*count-.26):
            if count==2:
                for a,b in [((0,-.08,h),(0,1.93,h)),((0,1.93,h),(4.081,2.79,h)),
                            ((4.081,2.79,h),(4.081,4.359,h)),((0,.181,h),(4.081,2.79,h+.238))]:
                    post.pipe(a,b,.074,'292e3a')
                post.box(4.081,4.12,h,.246,.481,.472,'454354')
                continue
            post.box(0,2.266,h,.124,5.23,.153,'282b36')
            post.pipe((0,.27,h),(0,5.14,h+.863),.056,'333444')
            post.box(0,4.889,h,.42,.781,.344,'464658')


def southeast(g, rng):
    g.group('广场东侧 · 侧窗与檐口')
    f = Front(g, rng, 34.57, -89.8, 2)
    block(f, 13, 16.55, 3, '747786', '90939e', bright=True)
    side = f.corner(6.5, 8.25, 1)
    side.entry(1.7, .094, 6.32, '687481')
    ducts(side, -6.1, 4.2)
    g.group('广场东侧 · 朱红楼梯间及转角玻璃')
    f = Front(g, rng, 49.36, -86.3, 2)
    block(f, 11.82, 19.2, 7, '662a37', '4a2334', 3.24, bright=True)
    f.box(5.11, 8.24, 13.54, 2.08, 1.31, 27.01, '1c5354')
    bay=Front(g,rng,43.10,-84.25,3)
    bay.box(0,1.9,11.73,3.22,3.82,23.46,'542336')
    bay.box(0,-.079,16.95,3.28,.286,12.91,'6d1f33')
    bay.box(1.63,-.15,14.3,.35,.36,18.37,'164445')
    for j in range(5):
        for x in (-.60,.60):
            h=12.07+2.43*j
            bay.box(x,-.23,h,.84,.186,1.75,'3e2335')
            bay.gradient(x,-.331,h,.74,1.655,'384257' if j%2==0 else 'a46d65','475270' if j%2==0 else 'f6b28a')
        bay.box(0,-.19,h-1.169,3.48,.41,.178,'451e2d')
    for h in (7.241,9.672,14.34,16.72):
        for t in (1.021,2.176):
            f.gradient(t,-.481,h,.88,1.29,'885659','efaf85')
            f.strip(t,-.51,h,.036,1.314,'59444b')
    side = f.corner(5.91, 9.62, 1)
    side.box(-.91, -.29, 3.65, 15.34, .83, .46, 'a39e9f')
    side.entry(-4.65, .106, 6.34, '713344')
    g.group('东南侧 · 风管及检修平台')
    f = Front(g, rng, 61.23, -86.25, 2)
    block(f, 11.41, 22.7, 8, '565866', '83828c', 3.27)
    side = f.corner(5.705, 11.35, 1)
    for x in (-9.48, -7.41):
        ducts(side, x, 4.5)
        ducts(side, x, 13.03)
    f.box(2.61, -.63, 12.81, 4.61, 1.92, 25.6, '676673')
    f.box(2.61, -.91, 11.89, 4.82, 1.98, .89, '51535c')
    f.box(2.61, -.91, 12.31, 4.85, 2.04, .126, '88858c')
    ducts(f, -.91, 4.73)
    f = Front(g, rng, 75.83, -86.87, 2)
    block(f, 17.01, 18.34, 6, '465067', '747281')
    f.screen(-3.25, -.37, 11.86, 7.82, 13.92, 'sideA')
    tower(g, rng, 94, -96.7, 16.11, 21.7, 14, 0)
    tower(g, rng, 72, -110, 14.78, 13, 12, 3)


def plaza_back(g, rng):
    g.group('广场南侧 · 连廊和通长檐篷')
    f = Front(g, rng, 0, -112.4, 2)
    f.box(0, 5.54, 7.37, 55.82, 11.08, 14.74, '3d485b')
    for sign in (-1, 1):
        f.entry(8.2*sign, .1, 12.72, '55667d')
        f.entry(21.65*sign, .1, 9.07, '624655')
        for j in range(3):
            f.windows(sign*14.21, 0, 6.18+j*3.24, 25.7, 1.86, 18,
                      (2,3,4,8,12) if j == 0 else (7, 10), True)
        for j in range(5):
            u = sign*(1.44+6.41*j)
            f.box(u, -.268, 9.83, .33, 1.17, 10.31, '7b7884')
            f.box(u, -2.24, 2.01, .38, .47, 4.08, '777785')
            f.box(u, -2.24, .33, .47, .56, .5, '4a4e5f')
        f.box(sign*19.27, 5.3, 17.64, 16.33, 9.4, 6.21, '3b3e50')
        for j in range(2):
            f.windows(sign*19.27, .6, 16.4+j*2.75, 14.94, 1.28, 11, (4, 5, 8), blue=True)
    f.box(0, -1.16, 4.29, 55.96, 3.24, .58, '5b4757')
    f.box(0, -2.82, 4.12, 55.87, .22, .097, 'e29868')
    f.box(0, .49, 14.78, 56.22, 3.45, .46, '707482')
    f.screen(0, -.93, 9.86, 18.28, 6.23, 'live')
    for x in (-8, 0, 8):
        f.box(x, -.51, 9.66, .25, 1.19, 6.36, '1d2738')
    for x, w, h, style in ((-69, 18, 9, 2), (-50, 15, 9, 0), (-35, 12, 12, 2),
                            (38, 16, 9, 1), (54, 14, 8, 2)):
        tower(g, rng, x, -115.7, w, 14.12, h, style)


def build(g):
    rng = Random(802)
    # Survey of the side streets, A6/A41/A120/A188. Each anchor is
    # a matched corner on the street face, rather than a building centre.
    anchor(g,86,-59,77.53,16.93,.868,.892)
    eastern_end(g, Random(802))
    anchor(g,-99.5,-60,-94,20.85,-pi/4,.89)
    west_end(g, rng)
    anchor(g,-42.7,-34.7,-49.3,15.61,-pi/4,.91)
    north_side(g, rng)
    anchor(g,-28,-95.2,-39.39,-65.1,-pi/4,.931)
    southwest(g, rng)
    anchor(g,49.36,-86.3,45,-52.6,pi/4,.93)
    southeast(g, rng)
    frame(g)
    g.group('西景 · 蓝楼与高层天际线')
    for params in [(-62,-76.8,13,17,5,0),(-66,-45,14,14,9,0),
                   (-89,59,10,9,7,0),(-88,64,13,14,7,2),
                   (65,-44,11,11,14,2),(101.47,7.38,10.23,12.52,13,2),(98,24,14,11,9,0)]:
        tower(g,rng,*params)
    # This setback closes the oblique sight line behind the kerbside
    # cars without encroaching on the white end wall or the carriageway.
    g.group('东景 · 商街转角玻璃楼')
    tower(g,Random(656),100.87,-10.72,10.25,22.57,8,0)
    from street_skyline import skyline,east_service
    skyline(g)
    east_service(g)
    g.group('西景 · 雪峰')
    g.box((-65.8,-65.9,3.65),(17.21,12.868,7.34),'34465a')
    g.box((-65.8,-65.9,7.33),(17.41,13.12,.23),'4c5264')
    g.box((-62.4,-70.7,10.92),(13.682,10.844,7.04),'575f7a')
    g.box((-62.4,-70.7,14.493),(13.87,10.96,.266),'6d7281')
    mountain=Random(11968)
    prev=[]
    for j in range(22):
        pts=[]
        for i in range(113):
            y=6+i*.463+mountain.uniform(-.145,.145)
            peak=17.2+5.64*exp(-((y-30)*.111)**2)+.53*sin(y*.518)+.22*sin(y*1.36)+.125*sin(y*3.44)
            x=-110+j*.381+.67*sin(y*1.596+j*.27)+mountain.uniform(-.354,.317)
            z=peak-j*.659+mountain.uniform(-.251,.206)
            pts.append((x,y,z))
        if prev:
            for i in range(len(pts)-1):
                for a,b,c in [(prev[i],prev[i+1],pts[i]),(pts[i],pts[i+1],prev[i+1])]:
                    rock=c[2]<17.38+1.15*sin(c[1]*1.705)+mountain.uniform(-1,2)
                    light=a[0]<b[0]
                    palette=(['52637e','626d83','79849a'] if rock else
                             ['c9e0ed','d8f2f8','f7fcfb','e2f3fb'] if light else
                             ['a2bed3','bed2e7','97b7d1','c4d9e9'])
                    g.face([a,b,c],mountain.choice(palette),False)
        prev=pts
    # Close the return streets behind the two asphalt access roads.
    # Keep sight lines through the main junction open.
    g.group('广场背街 · 沿线写字楼')
    offices=Random(84861)
    for sign in (-1,1):
        for u,y,w,d,n,k in [(87,-103,16,16,6,0),(76,-88.8,9,12,8,2),
                            (98,-89,13,19,11,3),(103,-104,13,10,7,1)]:
            tower(g,offices,u*sign,y,w,d,n,k)
    tower(g,offices,92.55,-65.35,12.05,27.1,8,2)
    tower(g,offices,78.89,-66.4,14.3,17.5,6,1)
    # Terminate the narrow view between the blocks behind the bus stop.
    tower(g,offices,73.1,-112.45,11.17,10.71,5,2)
    plaza_back(g, rng)
    g.reset_frame()
    from street_hall import concourse
    concourse(g)
    # Surveyed cap on the original tower. Clear the narrow sky slot
    # between the projecting floors and the white billboard in A3–6.
    g.group('中央广场 · 顶层压檐与灯带')
    g.box((0,132.882,61.617),(70.95,18.85,.44),'3e3440')
    g.box((0,123.87,60.236),(70.918,1.116,2.94),'4f2936')
    g.box((0,123.258,61.704),(71.029,.196,.322),'887778')
    for i in range(15):
        g.box((4.705*i-32.22,123.126,61.823),(1.264,.164,.323),'fff6d8')
    g.group('街区 · 远处写字楼与屋顶')
    for x,y,w,d,n,k in [(-19,54.9,11,9,6,0),(16,55,13,8,6,2),(-46,39,13,10,12,1),
                        (47,40,14,11,14,3),(-7,-180,11,10,10,0),(13,-183,18,11,13,2)]:
        tower(g,rng,x,y,w,d,n,k)
    # Office behind the original red columns. Retain a clear silhouette.
    f=Front(g,rng,.17,53.47)
    f.box(0,4.7,13.368,24.45,9.35,22.568,'31364d')
    f.box(0,4.7,24.65,24.72,9.76,.54,'582c3b')
    for j in range(6):
        f.windows(0,0,11.99+2.29*j,23.7,1.38,16,[i for i in range(16) if rng.random()<.185],True)
    for x in (-12.12,-.4,12.12):
        f.box(x,-.045,17.95,.32,.51,13.07,'612f3a')
    for i in range(9):
        f.box(i*2.89-11.61,.03,24.992,.83,.22,.19,'ede4da')
    for x in (-8.1,7.1):
        f.box(x,4.72,25.102,5.44,3.75,.398,'414458')
