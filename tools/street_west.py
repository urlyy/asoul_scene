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
    w.box(width*.5,.112,.166,width-.012,.243,.107,'282632')
    w.box(width*.5,.102,2.891,width-.026,.224,.412,'40373a')
    if side==1:
        band(w,[0,.54,1],(['83482c','82422c','996340','995534'],
                            ['661a23','61181f','7b3030','71232a']))
    else:
        count = max(1,round(width/4.68))
        colours = ['752834','88332d','8d542d','721f2c']
        band(w,[k/count for k in range(count+1)],[colours[i%4] for i in range(count)])
    n = max(1, round(width / 4.8))
    step = width / n
    for j in range(n + 1):
        x = j * step
        if side != 1 or j:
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
            w.rect(a, b, .031, 2.23, 2.68, rng.choice(('40393b','383541','3d3840')))
            g.panel(w.plane(a,b,.03,base,2.183),'westWindow',k/m,(k+1)/m)
            w.rect(a+.042,a+.066,.049,base+.02,2.171,'4d454a')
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
    if side==1:
        x=width*.686
        condenser(w,x,3.606,.298)
        w.box(x+1.173,.43,3.58,.451,.374,.643,'665f64')
        for j in range(8):
            w.rect(x+1.012,x+1.33,.63,3.344+j*.06,3.386+j*.06,'312934')
    else:
        for i in range(int(width // 7)+1):
            condenser(w,(i+.47)*width/(int(width // 7)+1),3.656,.284)


def band(w, cuts, colours):
    """Continuous fascia with pressed metal ribs and recessed sign faces."""
    n = w.length
    w.box(n*.5, .12, 3.696, n-.004, .297, 1.232, '232734')
    w.g.panel(w.plane(0,n,.283,3.083,4.316),'westRib',0,min(1,n/9.1))
    # Narrow returns around the rebates catch the overhead light.
    w.box(n*.5,.155,5.045,n-.004,.32,1.436,'4c4446')
    w.box(n*.5,.19,5.749,n-.011,.39,.067,'82746b')
    w.box(n*.5,.164,4.348,n-.015,.364,.047,'726358')
    for a,b,colour in zip(cuts,cuts[1:],colours):
        x0,x1 = a*n+.049,b*n-.049
        w.box((x0+x1)/2,.321,5.038,x1-x0,.094,1.297,'746460')
        w.g.face(w.plane(x0+.066,x1-.066,.378,4.498,5.584),colour,False)
        w.rect(x0+.049,x1-.049,.383,4.466,4.496,'89756a')
        w.rect(x0+.049,x1-.049,.383,5.585,5.62,'513d3b')


def entrance(w, x):
    """Sliding doors and three rolled panels sharing a single light field."""
    g = w.g
    w.box(x,.042,1.414,3.25,.12,2.63,'42393a')
    w.box(x,.104,1.256,2.4,.101,2.31,'716661')
    w.box(x,.178,.134,2.43,.156,.039,'948578')
    w.box(x,.123,2.463,2.466,.082,.098,'393030')
    for j in range(2):
        a=x+(j-.5)*1.15
        g.panel(w.plane(a-.537,a+.537,.163,.184,2.342),'westDoor',j*.5,(j+1)*.5)
        w.box(a,.154,.164,1.088,.061,.027,'584f4c')
        w.box(a,.159,2.358,1.117,.04,.039,'453e3c')
        for offset in (-.546,.546):
            w.box(a+offset,.172,1.265,.017,.021,2.186,'50494a')
    w.box(x-.015,.168,1.263,.021,.018,2.239,'988882')
    for k, material in enumerate(('flyer0','flyer1','flyer2','flyer3')):
        a=x-.959+(k%2)*.423
        h=1.619-(k//2)*.57
        w.rect(a-.01,a+.392,.19,h-.02,h+.52,('594437','425126','34374c','482124')[k])
        g.panel(w.plane(a+.003,a+.386,.199,h+.012,h+.504),material,.035,.965,.03,.97)
    w.rect(x+.345,x+.847,.188,.992,1.813,'1c1922')
    w.stroke([(x+u,z) for u,z in ((.66,1.71),(.56,1.58),(.57,1.49),(.683,1.395),
                                    (.685,1.29),(.594,1.171))],.199,.013,'39333a')
    w.box(x,.476,2.68,3.593,.91,.095,'201d22')
    for s in (-1,1):
        w.box(x+s*1.702,.132,2.11,.063,.113,1.51,'383239')
    def edge(u,t,r):
        return w.p(u,.21+.695*r*sin(t*pi/32),2.72+.466*r*cos(t*pi/32))
    for i in range(3):
        a,b=x-1.77+i*1.18,x-.59+i*1.18
        for j in range(16):
            g.uv([edge(a+.029,j,1),edge(a+.029,j+1,1),edge(b-.029,j+1,1),edge(b-.029,j,1)],
                 'westEnamel',[(i/3,1-j/16),(i/3,1-(j+1)/16),((i+1)/3,1-(j+1)/16),((i+1)/3,1-j/16)])
            shine=('494049','62524c','a0927a','ffe4c4','fff9e6','c9b999','796556','554948')[j//2]
            for start,end,paint in ((a,a+.015,'29212b'),(a+.015,a+.029,shine),
                                    (b-.029,b-.015,shine),(b-.015,b,'29212b')):
                g.face([edge(start,j,1.008),edge(start,j+1,1.008),
                        edge(end,j+1,1.008),edge(end,j,1.008)],paint,False)
            if i!=1:
                u=a if not i else b
                g.face([w.p(u,.21,2.72),edge(u,j+1,1.008),edge(u,j,1.008)],'512129')


def shop_window(w, a, b, count, out=.179):
    """One connected reflection behind the steel mullions."""
    mid = (a+b)*.5
    w.box(mid,out-.098,1.403,b-a+.193,.114,2.598,'443b39')
    w.box(mid,out-.037,1.471,b-a,.045,1.93,'726866')
    for k in range(count):
        u=a+(b-a)*k/count
        v=a+(b-a)*(k+1)/count
        w.g.panel(w.plane(u+.033,v-.033,out,.56,2.38),'westWindow',k/count,(k+1)/count)
        w.rect(u+.022,u+.032,out+.004,.567,2.39,'998b7f')
    w.box(mid,out-.018,2.503,b-a+.226,.078,.143,'352f30')
    w.box(mid,out+.008,.512,b-a+.03,.041,.034,'918278')


def corner_store(w):
    n = w.length
    w.box(n/2,.012,1.595,n-.018,.056,3.03,'463d3b')
    w.g.panel(w.plane(.004,n-.004,.048,.109,3.119),'westBrick')
    split = (n-3.91)*.397
    shop_window(w,.212,split,2)
    shop_window(w,split+.5,n-3.91,3)
    w.rect(split*.5-.278,split*.5+.317,.194,1.637,2.214,'182427')
    w.g.panel(w.plane(split*.5-.237,split*.5+.245,.204,1.712,2.15),'flyer1',.08,.94,.08,.72)
    entrance(w,n-1.922)
    band(w,[0,.613,1],(['5d181e','60191f','792628','712028'],
                        ['69211d','742b22','8a4535','702b26']))
    # The return of the small auxiliary compressor is visible in B154.
    w.box(.634,.471,3.591,.209,.384,.572,'443b3e')
    for i in range(7):
        w.rect(.569,.694,.673,3.365+.065*i,3.403+.065*i,'363139')
    path=[(.534,3.31),(.534,3.042),(.643,2.913),(1.741,2.913),(1.816,3.011),(1.816,3.18)]
    for (a,b),(c,d) in zip(path,path[1:]):
        w.g.tube(w.p(a,.317,b),w.p(c,.317,d),.033,'352c2e',n=9)


def return_store(w):
    """Shop windows and side vent looking along the alley."""
    n=w.length
    shop_window(w,.142,n-.127,3,.18)
    band(w,[0,1],[['52141b','50151c','731d24','692126']])
    for u in (n*.39,n*.563):
        w.box(u,.337,3.695,n*.17,.123,.61,'686061')
        w.rect(u-.194,u+.194,.41,3.456,3.932,'22212a')
        for j in range(6):
            w.rect(u-.186,u+.186,.417,3.489+j*.072,3.505+j*.072,'393541')
    w.box(.073,.089,1.584,.186,.297,3.001,'504342')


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
                warm_tone = rng.choice(('a67261','996b5b','bd866b'))
                w.g.face(w.plane(a+.114,b-.081,.078,z0+.056,z1-.217),
                         ['78595a',warm_tone,warm_tone,'57434b'],False)
                for bias in (.33,.745):
                    u=a+(b-a)*bias
                    w.rect(u-.035,u+.035,.087,z0+.034,z1-.146,'493f49')
                w.rect(a+.218,b-.251,.09,z1-.379,z1-.306,'efd0ac')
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


def tower(g, rng):
    g.group('西楼 · 阶梯玻璃塔楼与屋顶')
    # Stair landings and the edge of the tower are both supported by the
    # concrete core. Successive office floors cantilever over the side lane.
    for z0,z1,x,y in [(13.87,18.8,-4.29,5.83),(18.8,24.56,-2.89,5.43),
                        (24.56,34.86,-1.438,5.21),(34.86,42.283,-2.061,5.87)]:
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
    edge=(-17.32,-10.13)
    front=(-10.10,-2.91)
    side=(-10.32,.392)
    corner=(-24.93,-8.79)
    end=(-41.83,6.65)
    shell(g,[end,corner,edge,front,side,(-17.42,7.74),(-26.16,14.94)],.039,5.85,'3c3541')
    main=Bay(g,edge,front)
    corner_store(main)
    return_store(Bay(g,front,side))
    w=Bay(g,side,(-17.42,7.74))
    w.box(w.length/2,.056,1.621,w.length,.19,3.26,'343744')
    shop(Bay(g,end,corner),2,rng)
    shop(Bay(g,corner,edge),1,rng)
    # Close the exposed mitre at each change of direction.
    for a,b,c in ((end,corner,edge),(corner,edge,front),(edge,front,side)):
        left,right=Bay(g,a,b),Bay(g,b,c)
        for lo,hi,d,col in [(3.083,4.316,.283,'273143'),(4.316,5.774,.352,'705e57')]:
            u,v=left.p(left.length,d,lo),right.p(0,d,lo)
            vs=[u,v,(*v[:2],hi),(*u[:2],hi)]
            if lo<4:
                g.panel(vs,'westRib',.75,.789,0,1)
            else:
                g.face(vs,col)
    g.group('西楼 · 弧顶基座与导向屏')
    shell(g,[end,corner,edge,front,side,(-17.42,7.74),(-26.16,14.94)],5.85,31.9,'1c2936')
    # Poster wraps around the chamfer: its two panels share a vertical seam.
    back=[(-26.41,-8.214),(-20.08,-10.69),(-17.18,-10.81)]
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
    marquee(Bay(g,(-17.10,-9.91),front))
    from street_stairs import build as stairwell
    stairwell(g)
    # Along the return rather than behind the corner window in B53.
    frame(g,4.746,-3.082)
    g.group('西楼 · 门侧箱体和低柜')
    g.box((-15.241,4.692,.534),(.765,.803,.895),'191925')
    g.box((-15.241,4.692,1.028),(.804,.857,.132),'394050')
    g.box((-15.241,4.692,1.107),(.735,.77,.041),'525565')
    # Anchor the vent box on the returning brick wall over the container.
    g.shadow(-15.241,4.661,.953,1.024,.084)
    frame(g)
    g.group('西楼 · 侧墙风箱与托臂')
    bay=Bay(g,side,(-17.42,7.74))
    bay.box(.84,.284,1.765,.534,.393,.758,'3c3e4b')
    bay.box(.84,.481,1.765,.462,.043,.702,'53525e')
    for i in range(7):
        bay.rect(.677,1.003,.51,1.594+i*.047,1.615+i*.047,'303340')
    for u in (.649,1.031):
        bay.box(u,.255,1.354,.063,.542,.071,'363542')
    frame(g,2.185,.71)
    g.group('西楼 · 后巷垃圾箱与路锥')
    for x in (-14.298,-13.151):
        g.box((x,4.641,.502),(.995,.762,.754),'225051')
        g.box((x,4.641,.909),(1.08,.819,.085),'377373')
        g.box((x,4.622,.967),(.977,.677,.065),'396764')
        g.box((x,4.228,.882),(.259,.03,.062),'7f9491')
        for dx in (-.374,.374):
            g.tube((x+dx-.041,4.41,.159),(x+dx+.041,4.41,.159),.083,'222332',10)
        g.shadow(x,4.60,1.33,1.014,.085)
    for x in (-13.105,-12.289):
        y=4.02
        g.box((x,y,.109),(.322,.34,.058),'6d3335')
        for a,b,c in ((.12,.303,'b53e36'),(.303,.396,'ebe2d9'),(.396,.574,'c2423c')):
            g.tube((x,y,a),(x,y,b),.16-a*.248,c,12,.16-b*.248)
    frame(g)
    giant_screen(g)
    tower(g,rng)
    g.reset_frame()
