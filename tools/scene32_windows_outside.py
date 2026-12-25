"""Daylit exterior for 32. All distances and colour falloff are in object space."""
from math import cos, sin, tau, sqrt
from random import Random

import cv2
import numpy as np


GROUND = -7.5


def _sky(m):
    # Overexposed haze at the horizon, a trace of blue high above it.
    rings = [(-25, (238, 247, 230)), (-3, (249, 249, 250)),
             (1, (255, 252, 254)), (11, (255, 254, 255)),
             (28, (250, 251, 255)), (75, (214, 239, 255))]
    points, colors, faces = [], [], []
    n = 36
    for j, (y, color) in enumerate(rings):
        for k in range(n):
            a = k*tau/n
            points.append((77*cos(a), y, 6+77*sin(a)))
            colors.append(color)
            if j:
                i = (j-1)*n + k
                l = (j-1)*n + (k+1)%n
                faces.append((i, l, l+n, i+n))
    faces.append(tuple(range(len(points)-n, len(points))))
    faces.append(tuple(reversed(range(n))))
    m.mesh('Sky', points, faces, colors)


def _campus(m, rng):
    # A soft painted repeating bay. Only the wall detail is blurred. Roofs
    # and returns have real depth so the nearer wings occlude the distant ones.
    h, w = 384, 768
    image = np.zeros((h, w, 3), np.float32)
    image[:] = (251, 191, 180)
    image[0:13] = (247, 221, 201)
    image[14:25] = (218, 143, 140)
    image[:, :12] = (219, 157, 135)
    image[:, 15:27] = (251, 220, 186)
    for x in (90, 433):
        image[57:284, x-12:x+250] = (247, 212, 199)
        image[70:266, x:x+237] = (178, 122, 125)
        image[88:269, x+4:x+232] = (110, 194, 252)
        image[170:266, x+4:x+100] = (149, 194, 245)
        image[91:269, x+108:x+122] = (230, 216, 206)
        image[139:151, x+4:x+232] = (212, 212, 227)
        image[275:320, x-5:x+244] = (228, 143, 151)
    # Wrap the convolution kernel through adjacent bays.
    image = cv2.GaussianBlur(np.tile(image, (3, 3, 1)), (0, 0), 27)[h:h*2, w:w*2]
    # Sky reflected in the glass and veiling light in front of the roofs.
    image = np.tile(image, (7, 1, 1))
    height = np.arange(len(image))[:, None, None]/h
    haze = .22 + .58*np.exp(-height*2.3)
    image = image*(1-haze) + np.array((251,244,252))*haze
    tex = m.texture('Distant glazing', np.rint(image).astype(np.uint8))
    for x, z, width, length, roof, tint in [
            (15.7, -32, 5.4, 17.28, 1.74, (250, 254, 255)),
            (21.8, -14.17, 7, 21.87, .33, (255, 247, 253)),
            (17.7, 9.2, 9, 20.5, 3.42, (244, 244, 252)),
            (7.5, 31, 16, 8, 1.31, (248, 246, 254)),
            (6.0, -42, 13, 9, 2.62, (247, 248, 255)),
            (43.7, -24, 8, 47, 1.88, (247, 248, 255))]:
        center = x+width/2, (roof+GROUND-.2)/2, z+length/2

        def uv(u, v, w, nx, ny, nz):
            f = (w-z)/length if nx else (u-x)/width
            if ny:
                return ((u-x)/width, (w-z)/length*.015)
            return (f*round((length if nx else width)/4.35), (roof-v)/(1.82*7))

        def color(u, v, w, nx, ny, nz):
            return np.array(tint)*(1.0 if nx else .953)

        m.box('Outer wings', center, (width, roof-GROUND+.2, length),
              color, tex=tex, uv=uv, shade=False)
        m.box('Parapets', (center[0], roof+.093, center[2]),
              (width+.22, .186, length+.22), (233, 214, 225), shade=False)
        m.box('Parapets', (center[0], roof+.221, center[2]),
              (width+.27, .07, length+.27), (248, 237, 234), shade=False)
        for dx in (.28, .72):
            m.box('Rooftops', (x+dx*width, roof+.48, z+length*rng.uniform(.32, .67)),
                  (2, .45, 1.9), (246, 234, 246), shade=False)


def _crown(m, x, y, z, scale, rng, warm, foreground):
    """Three depths of leaf clusters with individual dappled edges."""
    p, colors, faces = [], [], []
    gold = np.array([255, 254, 119]) if warm else np.array([233, 245, 157])
    shade = np.array([168, 189, 84]) if warm else np.array([155, 211, 146])

    def cluster(cx, cy, cz, radius, light):
        origin = len(p)
        p.append((cx, cy-radius*.75, cz))
        colors.append(.36*gold+.64*shade)
        for j in range(3):
            for i in range(7):
                a = tau*(i+j*.33) / 7
                r = radius*rng.uniform(.75, 1.2)*(1.0 if j == 1 else .78)
                h = radius*((j-1)*.46+rng.uniform(-.12, .12))
                p.append((cx+r*cos(a), cy+h, cz+r*sin(a)))
                t = min(1, light+j*.19 + rng.uniform(-.19, .18))
                colors.append((1-t)*shade+t*gold)
                k = origin+1+j*7
                l, u = k+i, k+(i+1)%7
                if j == 0:
                    faces.append((origin, l, u))
                else:
                    faces.append((l-7, l, u, u-7))
        tip = len(p)
        p.append((cx, cy+radius*.74, cz))
        colors.append(gold)
        for i in range(7):
            faces.append((tip, tip-7+(i+1)%7, tip-7+i))

    branch = (x, y-2*scale, z)
    m.cylinder('Trunks', (x, GROUND-.12, z), branch, .16*scale, (197, 177, 148), 8,
               shade=False)
    if foreground:
        # The first canopy is seen from two sides. Leave glimpses of the
        # wall and sky between the individual sprays at different depths.
        stems = [(8.34,2.03,-7.87), (8.1,1.57,-7.62), (8.71,1.78,-7.31),
                 (8.39,1.45,-6.57), (8.46,1.63,-6.34), (8.14,1.83,-5.72),
                 (8.21,.98,-5.41), (8.72,1.07,-5.75), (8.45,1.11,-6.65),
                 (8.08,.44,-6.23), (8.63,.86,-7.23), (8.62,1.49,-8.37),
                 (8.27,.75,-4.5), (8.12,.90,-4.33), (8.51,1.28,-4.20),
                 (8.68,1.17,-3.66), (8.37,1.32,-3.47)]
        for cx,cy,cz in stems:
            fork = (cx+.21,cy-.32,cz-.23)
            m.cylinder('Branches', branch, fork, .026, (185,166,136), 6, shade=False)
            m.cylinder('Twigs', fork, (cx,cy,cz), .015, (188,175,117), 5, shade=False)
            for i in range(18):
                a = tau*i/18
                r = rng.uniform(.06, .49)
                light = rng.uniform(.15,1.03)
                cluster(cx+rng.uniform(-.17,.17), cy+r*sin(a)*.61, cz+r*cos(a),
                        rng.uniform(.050,.162), light)
        cluster(x+.24,y-.32,z,.96,.26)
        m.mesh('Sunlit foliage', p, faces, colors)
        return
    cluster(x, y, z, 1.55*scale, .35)
    for j in range(3):
        for k in range(6):
            a = tau*(k+j*.372)/6 + rng.uniform(-.2, .2)
            r = scale*(1.48-.37*j)*rng.uniform(.86, 1.19)
            top = (x+r*cos(a), y+scale*(.74*j-.54+rng.uniform(-.26, .26)), z+r*sin(a))
            if j < 2:
                m.cylinder('Branches', branch, top, .062*scale, (194, 181, 141),
                           6, shade=False)
            cluster(*top, scale*rng.uniform(.68, 1.0), .21+.19*j)
            for _ in range(2):
                b = a+rng.uniform(-1.3, 1.3)
                cluster(top[0]+scale*.9*cos(b), top[1]+scale*rng.uniform(-.43, .5),
                        top[2]+scale*.9*sin(b), scale*rng.uniform(.28, .48), .36+.16*j)
    m.mesh('Sunlit foliage', p, faces, colors)


def build(m):
    rng = Random(3208)
    _sky(m)
    _campus(m, rng)
    m.quad('Lawn', [(-49, GROUND, 62), (62, GROUND, 62),
                    (62, GROUND, -53), (-49, GROUND, -53)], (213, 226, 151))
    m.box('Footpath', (11.7, GROUND, 0), (2.1, .12, 48), (244, 226, 209),
          shade=False)
    for i, (x, y, z, r) in enumerate([
            (8.45, .45, -7.90, .83), (8.25, -.37, -4.92, .63),
            (8.8, -1.48, 2.40, .96), (14.0, -1.74, 5.2, 1.21),
            (8.2, -.50, 8.40, 1.22), (9.1, .65, 14.9, 1.12),
            (12.9, -.42, 19.2, 1.26), (8.1, -.53, 21.1, .91),
            (7.3, -.18, -13.7, 1.35)]):
        _crown(m, x, y, z, r, rng, i%3 != 2, i == 0)
