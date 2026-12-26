"""Scene 2. Street-facing shop bays, display brackets and the east return."""
from math import atan2, cos, hypot, pi, sin


class Wall:
    """Use metres along the wall, into the wall and up, in that order."""

    def __init__(self, g, start, end):
        self.g = g
        self.start = start
        a, b = end[0] - start[0], end[1] - start[1]
        self.length = hypot(a, b)
        self.angle = atan2(b, a)
        self.dx, self.dy = a / self.length, b / self.length

    def p(self, u, d, z):
        return (self.start[0] + self.dx*u - self.dy*d,
                self.start[1] + self.dy*u + self.dx*d, z)

    def box(self, x, d, z, w, depth, h, color):
        self.g.box(self.p(x, d, z), (w, depth, h), color, self.angle)

    def pipe(self, points, radius, color, n=8):
        for a, b in zip(points, points[1:]):
            self.g.tube(self.p(*a), self.p(*b), radius, color, n)

    def plane(self, x, d, z, w, h, color):
        self.g.face([self.p(x+dx*w, d, z+dz*h) for dx, dz in
                     ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))], color)

    def fade(self, x, d, z, w, h, lower, upper):
        self.plane(x, d, z, w, h, [lower, lower, upper, upper])


def compressor(f, x, z, twin=False, back=-.22):
    """The deep vent rims are separate from the condenser housing."""
    b = f.box
    b(x, back-.16, z, 1.20, .37, .89, '645f60')
    b(x, back-.19, z-.462, 1.24, .425, .05, '302c32')
    for dx in (-.445, .445):
        b(x+dx, back-.17, z-.52, .052, .39, .07, '484247')
    if twin:
        b(x-.34, back-.353, z, .325, .02, .735, '302d34')
        for i in range(6):
            b(x-.478+.055*i, back-.367, z, .017, .02, .73, '605457')
    for dz in ((-.205, .205) if twin else (0,)):
        u, h, r = x+(.138 if twin else .045), z+dz, (.177 if twin else .315)
        for d, radius, color in ((.37, r, '373339'), (.382, r*.84, '211e27'),
                                 (.406, r*.26, '625b5d')):
            f.pipe([(u, back-d+.045, h), (u, back-d, h)], radius, color, 20)
        for i in range(7):
            a = i*2*pi/7
            f.g.face([f.p(u+r*s*cos(a+t), back-.39, h+r*s*sin(a+t))
                      for s, t in ((.17, 0), (.69, .32), (.8, .58), (.22, .41))],
                     '332f36')
        for i in range(5):
            y = .238*(i-2)
            span = r * (.7-y*y)**.5
            b(u, back-.415, h+r*y, 2*span, .011, .012, '29252a')


def awning(f, x, width, colors):
    # The three curved glass panels fit between four tubular ribs.
    arc = [(x, -.14-.565*sin(i*pi/14), 2.758+.532*cos(i*pi/14)) for i in range(8)]
    for i in range(3):
        a, b = x + width*(i/3-.5), x + width*((i+1)/3-.5)
        for j, ((_, d, z), (_, dd, zz)) in enumerate(zip(arc, arc[1:])):
            f.g.face([f.p(a, d, z), f.p(a, dd, zz), f.p(b, dd, zz), f.p(b, d, z)],
                     colors[j//2])
    for i in range(4):
        u = x+width*(i/3-.5)
        f.pipe([(u, d, z) for _, d, z in arc], .02, '867663', 6)
        f.box(u, -.41, 2.73, .036, .58, .04, '3b3536')
    f.box(x, -.686, 2.733, width+.035, .068, .065, '302c32')
    for u in (x-width/2, x+width/2):
        for (_, d, z), (_, dd, zz) in zip(arc, arc[1:]):
            f.g.face([f.p(u, -.14, 2.758), f.p(u, d, z), f.p(u, dd, zz)], colors[-1])


def sticker(f, x, d, z, green):
    # Same paper artwork as the two upper notices across the street.
    # Both are visible face-on in the second clip at 02:25 and 01:45.
    w, h = (.431, .603) if green else (.361, .502)
    f.plane(x,d,z,w,h,'59633f' if green else '2c2529')
    f.g.panel([f.p(x+u*(w-.016),d-.009,z+v*(h-.017)) for u,v in
               ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))],
              'flyer1' if green else 'flyer0',.03,.97,.03,.97)


def storefront(f, x, width, entrance, canopy):
    """The glass, metal frame, header and tile returns have distinct depths."""
    b = f.box
    w = width-.5
    if entrance:
        b(x, -.035, 1.485, w, .09, 2.75, '2d292b')
        for i in range(4):
            u = x+w*(i/4-.375)
            d = -.103 if i in (1,2) else -.088
            f.fade(u, d, 1.113, w/4-.081, 1.89, '45424b', ('696670','625e66','69656a','6a6367')[i])
            f.plane(u, d-.003, 1.927, w/4-.083, .262, '635e68')
            if i in (1, 2):
                off = (1 if i == 1 else -1)*(w/8-.076)
                b(u+off, d-.042, 1.10, .023, .074, .324, '29242b')
                b(u+off, d-.087, 1.10, .02, .016, .32, '65616a')
            if canopy and i in (0, 2):
                sticker(f, u, d-.011, 1.25+i*.071, i == 2)
        b(x, -.112, 2.424, w, .078, .436, '756555')
        if not canopy:
            sticker(f, x-.37*w, -.125, .864, False)
            sticker(f, x-.37*w, -.126, 1.414, True)
        for i in range(8):
            u = x+w*(i/8-.4375)
            f.fade(u, -.157, 2.423, w/8-.024, .328, ('343447', '3e3d4e', '37384a')[i%3],
                   '666172' if i in (1,6) else '333242')
        b(x, -.11, .133, w+.01, .14, .048, '857975')
    else:
        b(x, -.033, 1.41, w, .082, 2.58, '756f73')
        for i in range(3):
            u = x+w*(i/3-1/3)
            f.fade(u, -.078, 1.485, w/3-.073, 1.94, '282632',
                   ('38343d', '3a3947','454455')[i])
            f.fade(u, -.082, 2.394, w/3-.048, .109, '454451', '363441')
            f.plane(u, -.084, .628, w/3-.048, .206, '2a2831')
        b(x, -.081, .333, w, .105, .446, '443f44')
        b(x, -.095, .192, w-.022, .132, .125, '35313b')
        b(x, -.096, 2.654, w+.025, .077, .224, '36323a')
        b(x, -.135, .556, w+.012, .086, .054, '787477')
    if canopy and not entrance:
        sticker(f, x-.39*w, -.106, 1.26, False)
        f.plane(x-.39*w, -.12, 1.4, .24, .062, '782a31')
    if canopy:
        awning(f, x, w+.027, canopy)


def shops(f, count, colors, offset=0):
    b, l = f.box, f.length
    # The first two bays carry the display and the paired sliding doors.
    cuts = [0, 4.10, 7.88, 11.55, 15.64, l] if count == 5 else [0, l]
    b(l/2, -.026, 3.005, l, .121, .535, '6e6a74')
    for i in range(count+1):
        u, w = cuts[i], .50
        if i in (0, count):
            u += .125 if i == 0 else -.125
            w = .25
        b(u, -.046, 1.674, w, .151, 3.132, '676672')
        for j in range(23):
            f.plane(u, -.131, .21+j*.132, w, .011, '4c4853')
        for j in range(1, round(w/.125)):
            f.plane(u-w/2+j*.125, -.133, 1.67, .009, 3.118, '53505d')
        b(u, -.106, .164, w+.004, .133, .096, '555159')
    green = ('467348','365d3c','27472c','21362a')
    red = ('9b4c4c','8d363c','6d2930','4b262c')
    blue = ('435478','2d3e65','29375b','1e253e')
    for i in range(count):
        j = i+offset
        step = cuts[i+1]-cuts[i]
        x = cuts[i]+step*.5
        storefront(f, x, step, j in (1,4), {1:green, 3:red, 5:blue}.get(j))
        b(x, -.108, 5.153, step-.015, .245, 1.381, '7c7774')
        darker = bytes(int(v*.69) for v in bytes.fromhex(colors[i])).hex()
        f.fade(x, -.239, 5.153, step-.134, 1.248, colors[i], darker)
        for k in range(12):
            c = ('82531e' if j == 1 else '7a2228') if 4 <= k < 8 else '2b5364'
            b(x, -.124, 3.285+k*.101, step-.003, .182, .092, c)
    b(l/2, -.158, 4.462, l-.01, .24, .064, '4c4141')
    for j in ((0,1,2,4) if count > 1 else (0,)):
        step = cuts[j+1]-cuts[j]
        x = cuts[j]+(.974 if j==0 else .781)
        compressor(f, x, 3.864, j == 1)
        if j in (0, 2) and count > 1:
            b(x+1.165, -.357, 3.82, .52, .367, .649, '66605f')
            b(x+1.237,-.548,3.83,.261,.039,.563,'34303b')
            for k in range(9):
                b(x+1.129+.027*k,-.574,3.83,.012,.024,.529,'787071')
            for k in (0,1):
                b(x+1.237,-.583,3.68+.303*k,.244,.016,.014,'554e53')
            for k in range(3):
                z=2.915+k*.054
                a=x+.396+.047*k
                end=x+step-.42-.047*k
                r=.18-.029*k
                path=[(a,-.317,3.45)]
                for j in range(8):
                    t=pi*j/14
                    path.append((a+r*(1-cos(t)),-.317,z+r*(1-sin(t))))
                for j in range(8):
                    t=pi*j/14
                    path.append((end-r*(1-sin(t)),-.317,z+r*(1-cos(t))))
                f.pipe(path+[(end,-.317,3.493)],.021,'26222a',10)
            f.pipe([(x+.755+t*(step-1.429)/16,-.341,2.95-.132*sin(t*pi/16))
                    for t in range(17)],.011,'211e25')
            for u in (x+.899, x+step-.892):
                b(u,-.331,2.967,.072,.138,.191,'5c555b')



def display(g, kind, low, high, x0, x1, y0, y1):
    """Octagonal steel frame. The display sits in a bevelled rebate."""
    f = Wall(g, (x0, y0), (x1, y1))
    w, b = f.length, f.box
    live = kind == 'live'
    h = high-low

    def outline(m, radius, d):
        a, r, z, t = -m, w+m, low-m, high+m
        return [f.p(x, d, y) for x,y in
                ((a+radius,z), (r-radius,z), (r,z+radius), (r,t-radius),
                 (r-radius,t), (a+radius,t), (a,t-radius), (a,z+radius))]

    def belt(a, b, color):
        for i in range(8):
            g.face([a[i-1], b[i-1], b[i], a[i]], color)

    back = outline(.42, .32, .55)
    apron = outline(.42, .32, -.047)
    lip = outline(.354, .27, -.114)
    edge = outline(.009, .22, -.114)
    glass = outline(0, .208, 0)
    belt(edge, lip, '211d20')
    belt(lip, apron, '3b3333')
    belt(apron, back, '25212a')
    belt(glass, edge, '11111b')
    for i in range(8):
        g.face([back[i], back[i-1], f.p(w/2, .55, low+h/2)], '21202a')

    # A black inset covers the four corners of the flat panel.
    for x, side in ((0, 1), (w, -1)):
        for z, sign in ((low,1), (high,-1)):
            g.face([f.p(x, -.012, z), f.p(x+side*.209, -.012, z),
                    f.p(x, -.012, z+.209*sign)], '121118')
    g.panel([f.p(0, 0, low), f.p(w, 0, low), f.p(w, 0, high), f.p(0, 0, high)], kind)

    # Set the wall shoes individually so neither frame floats at the splayed end.
    for u in (.82, w/2, w-.82):
        x, y, _ = f.p(u, .52, low)
        for z in ((low+.12, high-.18) if live else (low+.16, low+h/2, high-.24)):
            g.box((x, -.079, z), (.43,.185,1.22), '393235')
            g.box((x, (y-.1)/2, z), (.24, -.1-y, .24), '28232a')
            g.tube((x, -.135, z-.54), (x, y, z-.056), .092, '27232c', 6)
    b(w/2, .02, low-1.087, w+.16, .714, .147, '25202b')
    b(w/2, -.337, low-1.029, w+.204, .041, .047, '60595b')
    for u, sign in ((.42, 1), (w-.42, -1)):
        f.pipe([(u,.192,low-.32),(u+sign*.55,.192,low-1.081)], .156, '211d28', 6)
        for z in (low+.575, high-.575):
            for delta in (-.045, .045):
                b(u-sign*.622, -.123, z+delta, .055, .036, .039, '75685e')
    if live:
        for u in (-.518, w+.518):
            b(u, .232, low+1.415, .411, .471, 1.11, '8a827a')
            b(u, .203, low+1.427, .37, .494, 1.008, 'b0a89a')
            b(u, .16, high-.061, .35, .353, .523, '453c37')
        for u, sign in ((1.26, 1), (w-1.26, -1)):
            f.pipe([(u,.146,high+.29),(u+sign*.64,.146,high+1.19),
                    (u+sign*.81,.146,high+1.26)], .155, '30282b')
        b(w/2, .123, high+1.245, w-4.064, .384, .368, '272327')
        b(w/2, -.075, high+1.265, w-4.33, .056, .204, '10221b')
        f.plane(w/2, -.117, high+1.31, w-4.79, .071, '84ff94')
        f.plane(w/2, -.122, high+1.219, w-4.815, .035, '65d56b')


def side_columns(f, count):
    """The white lower vents, copper pipes and soffit have real relief."""
    b, l = f.box, f.length
    w = l/count
    for i in range(count):
        u = w*(i+.5)
        b(u, -.045, 7.218, w-.018, .116, 14.161, '645d5b')
        b(u, -.232, 8.481, w-.2, .333, 11.19, '595653')
        f.fade(u, -.405, 12.823, w-.211, 2.504, '595653', '372f2c')
        b(u, -.346, 1.478, w-.123, .595, 2.747, '827875')
        b(u, -.436, 2.848, w-.128, .246, .415, 'ad9d90')
        for j in range(6):
            a = u+(j-2.5)*(w-.218)/6
            b(a, -.648, 1.32, .141, .027, 2.18, '372b2b')
            b(a, -.65, 2.438, .087, .028, .065, '4b3c38')
            b(a-.073, -.665, 1.332, .024, .024, 2.128, 'a19b93')
        b(u, -.625, .192, w-.08, .126, .169, '7c6c62')
        b(u, -.505, 2.73, w-.107, .356, .077, '86786e')
        for z in (3.332, 3.796, 4.26):
            f.pipe([(u-w/2, -.566,z), (u+w/2, -.566,z)], .041, 'bd6e42')
        for z in (10.21, 12.921, 14.542):
            b(u, -.363, z, w-.32, .27, .131, '514944')
        b(u-w/2+.033, -.254, 7.449, .467, 1.202, 14.70, '564852' if i==0 else '908173')
        for z in (3.005, 6.167, 9.337, 12.507):
            b(u-w/2+.033, -.858, z, .466, .025, .024, '584f47')
        for z in (6.67,9.74,12.71):
            a=u-w/2+.315
            b(a,-.716,z,.122,.542,.159,'60504e')
            b(a+.125,-.998,z,.508,.173,.265,'977451')
            b(a+.125,-1.09,z,.421,.033,.195,'dfac7c')
            b(a+.125,-1.111,z-.062,.379,.021,.044,'f0c88c')
        a = u-w/2+.214
        f.pipe([(a,-.784,3.351), (a,-.865,3.482), (a,-.865,12.602),
                (a,-.84,12.692), (a,-.354,12.713)], .046, 'b76641')
        for z in (3.795, 7.338, 11.922):
            b(a, -.822, z, .142, .185, .064, '564437')
    # Slender illuminated projecting panels in front of the larger
    # vertical display. Their edge is visible from across the crossing.
    end = l-.116
    for h in (6.44,10.0,13.63):
        b(end-.05,-.577,h,.16,.68,.115,'353343')
    b(end,-1.588,10.04,.267,1.763,8.253,'292333')
    for i,(base,bar,accent) in enumerate((('ece557','fce6ab','effad4'),
                                        ('423557','b4357c','4f72a5'),
                                        ('ece943','eb3791','879f4f'))):
        z = 7.35+i*2.684
        for face in (-1,1):
            q=end+face*.146
            b(q,-1.613,z,.021,1.618,2.273,base)
            b(q+face*.014,-2.209,z,.009,.372,2.264,bar)
            b(q+face*.026,-1.605,z-.621,.013,1.615,.494,accent)
            if i==1:
                f.g.panel([f.p(q+face*.041,-1.60+face*t,z+v) for t,v in
                           ((-.696,-.767),(.696,-.767),(.696,1.074),(-.696,1.074))],
                          'portrait',.162,.745,.224,.919)
            else:
                b(q+face*.039,-1.572,z+.17,.012,1.13,.074,'f6e6a4')
    b(l/2, -.458, 15.415, l+.16, 1.459, 1.87, '5d4d43')
    b(l/2,-.31,16.586,l-.12,.71,.50,'3e3742')
    b(l/2, -.887, 16.673, l+.178, 1.016, .12, '292328')
    for i in range(4):
        z = 16.826+i*6.486
        b(l/2, -.099, z+.942, l-.02, .726, 1.894, '292328')
        f.g.panel([f.p(x,-.535,z+h) for x,h in ((.087,.049),(l-.087,.049),
                      (l-.087,1.841),(.087,1.841))],'louvers')
        b(l/2, -.28, z+4.02, l-.069, 1.74, 4.292, '493d39')
        b(l/2, -.912, z+6.132, l+.039, 1.228, .476, '302a2f')
        b(l/2, -.985, z+6.41, l-.044, 1.186, .108, '736459')


def lit_windows(f, start, stop, floors, count, seed, height=1.47):
    """Recessed ribbon glazing with occasional lit blinds and lamp reflections."""
    b = f.box
    w = (stop-start)/count
    for j, z in enumerate(floors):
        b((start+stop)/2, -.055, z, stop-start, .144, height+.14, '27242e')
        for i in range(count):
            u = start+(i+.5)*w
            t = (j*7+i*13+seed)%27
            glass = ('42465b','363d54','3e465c','4b4552','5c4d53')[t%5]
            lit = t < 3 or t == 12
            f.fade(u, -.137, z, w-.035, height, '9d7160' if lit else glass,
                   '705351' if lit else '25283b')
            if lit:
                for k in range(3):
                    f.fade(u+(k-1)*w*.312, -.151, z-.051, w*.269, height*.86,
                           ('c9896a','e6b68a','976858')[(k+t)%3], '594044')
                f.plane(u-.086, -.164, z+height*.295, w*.504, .052, 'ffe2b2')
            elif t >= 18:
                f.fade(u, -.148, z+height*.247, w-.057, height*.416, '4c4a5b','313347')
        b((start+stop)/2, -.103, z-height/2-.095, stop-start+.062, .332, .114, '29252a')



def alley(g):
    """The due-south wall is recessed behind the chamfered tiled store.
    Crossing the square reveals a fraction of a character or two full
    characters without changing the sign or cutting its geometry.
    """
    from street_layout import frame
    frame(g,4.87,4.54)
    g.group('东侧 · 后退的便利店、灰砖和蓝玻璃')
    g.box((3.42,2.18,10.98),(6.84,4.36,21.88),'413f48')
    f=Wall(g,(0,0),(6.84,0))
    b=f.box
    for i in range(21):
        for k in range(9):
            u=.30*k+(.13 if i%2 else 0.)
            f.plane(u+.124,-.012,.123+i*.128,.293,.119,('41414f','41424f','43424c')[(k+i*5)%3])
    b(3.42,-.056,2.812,6.874,.153,.265,'601928')
    b(.547,-.073,12.41,1.074,.171,18.99,'5c1d29')
    b(1.44,-.044,12.44,.69,.087,18.98,'5d5964')
    for j in range(7):
        z=4.25+2.69*j
        for x in (2.32,4.98,6.17):
            b(x,-.069,z,.776,.089,1.113,'787580')
            f.fade(x,-.125,z,.675,.982,'252837','3d4663')
            f.fade(x,-.13,z+.277,.648,.35,'484962','292e45')
        for x in (2.15,2.72,4.68,5.24):
            b(x,-.063,z+.965,.549,.083,.322,'76777d')
            f.plane(x,-.112,z+.965,.516,.262,'34364b')
        b(3.42,-.095,z+1.287,6.871,.236,.201,'622028')
    b(1.684,-.208,10.55,.246,.278,15.02,'1b1929')
    b(1.683,-.357,10.546,.132,.021,14.896,'274968')
    for z in (5.36,8.05,10.74,13.43,16.12):
        b(1.682,-.381,z,.169,.025,.087,'201c2a')
    b(1.21,-.114,2.375,.85,.204,.664,'5d5b65')
    b(1.21,-.132,2.041,.887,.217,.035,'232532')
    for r,d,c in ((.214,.221,'282631'),(.192,.231,'1c1e26'),(.062,.253,'55525c')):
        f.pipe([(1.29,-d+.016,2.37),(1.29,-d,2.37)],r,c,20)
    for j in range(9):
        f.plane(1.018,-.226,2.26+j*.044,.156,.009,'343540')
    f.pipe([(.436,-.089,1.035),(.436,-.089,1.202),(.489,-.089,1.255),
            (.593,-.089,1.289),(2.311,-.089,1.289),(2.448,-.089,1.378),
            (2.486,-.089,1.492),(2.486,-.089,2.694)],.037,'595862')
    for a in (.79,2.066):
        b(a,-.085,1.289,.069,.115,.111,'353443')
    b(.436,-.064,1.016,.095,.133,.153,'15382f')
    f.pipe([(.335,-.547,.08),(.335,-.547,.472),(.386,-.547,.573),(.462,-.547,.601),
            (1.172,-.547,.601),(1.272,-.547,.568),(1.318,-.547,.48),(1.318,-.547,.08)],.03,'84511d')
    f.pipe([(.335,-.547,.39),(1.318,-.547,.39)],.022,'845325')
    for a in (.335,1.318):
        b(a,-.547,.097,.122,.138,.032,'434250')
        g.shadow(a,-.547,.34,.22,z=.085)
    u=4.00
    b(u,-.086,1.028,2.121,.16,1.88,'181b2b')
    for j in range(4):
        f.fade(u+(j-1.5)*.513,-.18,1.032,.498,1.863,'292532','283550')
    for z in (.579,.809):
        b(u,-.196,z,2.04,.033,.103,'661728')
    b(u,-.265,1.012,.028,.16,.48,'706650')
    f.plane(3.223,-.204,1.321,.28,.356,'1d1a2a')
    sticker(f,3.228,-.211,.961,True)
    u=3.942
    b(u,-.686,2.372,2.179,.209,.673,'15332f')
    for bias in (-.797,.799):
        b(u+bias,-.345,2.315,.092,.674,.142,'272938')
    b(u,-.698,2.031,2.202,.227,.057,'797477')
    g.panel([f.p(u+du,-.806,z) for du,z in
             ((-1.042,2.055),(1.05,2.055),(1.034,2.692),(-1.058,2.692))],'store')
    f=Wall(g,(0,4.36),(0,0))
    for i in range(2):
        u=(i+.5)*2.155
        f.box(u,-.062,1.406,2.075,.116,2.592,'2e2a31')
        f.fade(u,-.128,1.429,1.947,2.417,'282d3b','48546a')
        f.box(u,-.146,1.409,.071,.066,2.377,'484047')
        for j in range(7):
            z=4.25+2.69*j
            f.box(u,-.126,z,1.94,.231,1.37,'23232b')
            f.fade(u,-.255,z,1.856,1.247,'303144','455265')
        f.box(u,-.111,2.812,2.159,.234,.275,'601928')
    g.shadow(3.96,-.318,3.45,.786,z=.083)
    from street_layout import anchor
    anchor(g,39.71,-28.84,39.4,5.94,-pi/4)
    blue_tower(g)
    g.reset_frame()


def blue_tower(g):
    g.group('东侧 · 玻璃楼与竖灯箱')
    g.box((36.658,-18.453,18.035),(6.104,20.774,36.018),'212632')
    a, b, c = (33.61,-28.84), (39.71,-28.84), (39.71,-8.066)
    f = Wall(g, a, b)
    lit_windows(f,.104,6.019, [5.48+3.039*j for j in range(10)],6,17,1.251)
    f.box(3.056,-.161,1.952,6.062,.391,3.742,'263040')
    for i in range(5):
        f.box(.625+i*1.213,-.363,1.658,1.162,.05,2.861,'242a3d')
    f.box(3.041,-.396,3.499,6.063,.735,.355,'353645')
    f.box(.183,-.14,18.34,.443,.526,35.611,'93909b')
    f.box(4.886,-.343,18.028,2.401,.541,18.4,'c9c6cc')
    for i in range(4):
        x = 4.886
        z = 9.045+4.521*i
        g.panel([f.p(x+u,-.624,z+v) for u,v in
                 ((-1.152,.01),(1.152,0),(1.152,4.398),(-1.152,4.398))], ('sideB','sideA','portrait','sideB')[i])
    f.box(1.20,-.412,10.05,1.492,.698,8.288,'332731')
    for j, color in enumerate(('ebe04d','b0366f','f6e552')):
        z = 7.441+j*2.551
        f.plane(1.201,-.778,z,1.36,2.197,color)
        f.plane(1.531,-.795,z,.293,2.183,('fff8bd','6649a2','f19669')[j])
        f.plane(1.2,-.818,z+.096,1.336,.142,'fff7ac')
    f = Wall(g,b,c)
    lit_windows(f,.175,20.496, [5.474+j*3.039 for j in range(10)],13,27,1.262)
    f = Wall(g,c,(33.61,-8.066))
    lit_windows(f,.175,6.02, [5.474+j*3.039 for j in range(10)],5,13,1.262)
    g.box((36.8,-17,36.979),(4.818,10.7,1.976),'41404b')


def build(g):
    from street_layout import frame, EAST
    alley(g)
    # The two display rails are parallel to the first row of AC compressors.
    frame(g,EAST[0]+.087,EAST[1]+.111,angle=EAST[2])
    g.group('东侧 · 斜向商厦与幕墙')
    l=19.24
    outline=[(0,0),(l,0),(l,28.3),(10.8,28.3),(0,5.29)]
    for a,b in zip(outline,outline[1:]+outline[:1]):
        g.face([(*a,.039),(*b,.039),(*b,43.812),(*a,43.812)],'61595a')
        f=Wall(g,a,b)
        f.box(f.length/2,0,43.874,f.length,.324,.218,'32303a')
    g.face([(*p,43.812) for p in outline],'504b4e')
    g.box((14.3,14.2,45.318),(9.74,11.8,3.122),'393f48')
    f=Wall(g,(0,0),(l,0))
    g.group('东侧 · 白釉砖商铺与空调机组')
    shops(f,5,('62412e','712431','812832','915d1e','702532'))
    for z in (7.38,10.574,13.771,16.966,20.161,23.355,26.55,29.74,32.935,36.13,39.325):
        f.plane(l/2,-.012,z,l,.022,'42393b')
    lit_windows(f,17.51,20.53,[8.31,11.31,14.31,18.18,29.84,33.15,36.46,39.51],4,12,.91)
    for z in (8.52,19.843):
        f.fade(9.86,-.026,z-.35,18.21,.921,'61595a','302934')
    short=Wall(g,outline[-1],outline[0])
    for z in (1.65,4.31,7.26,11.23,16.15,20.91):
        lit_windows(short,.145,4.74,[z],4,3,1.31)
    g.group('东侧 · 长柱廊与深色百叶')
    side_columns(Wall(g,outline[1],(l,30.14)),6)
    back=Wall(g,outline[2],outline[3])
    lit_windows(back,.35,9.95,[3.24+3.125*j for j in range(13)],7,3)
    flank=Wall(g,outline[3],outline[4])
    lit_windows(flank,.41,flank.length-.41,[18.23+j*3.248 for j in range(8)],15,13)
    g.group('东侧 · 双层显示屏与后托架')
    display(g,'live',9.81,15.84,1.07,18.63,-1.822,-1.93)
    display(g,'portrait',21.47,41.15,1.13,18.67,-1.91,-2.04)
    g.reset_frame()
