"""Scene 31. Tapered limbs, a shaded crown and overlapping leaf sprays."""
from functools import lru_cache
from math import cos, sin, tau
from random import Random

import cv2
import numpy as np

import scene31_mesh as m


# Separate the quiet interior of a crown from the scattered bright tips.
_PALETTE = {
    'teal': ('328375', '3c927e', '92e4a5'),
    'crown': ('378e7a', '439a81', '9beaab'),
    'sunlit': ('38987a', '45ab85', '93eaa7'),
    'far': ('2f8174', '3c8b7b', '70be99'),
    'lime': ('488551', '599759', 'b9dc65'),
    'sunlime': ('5c974d', '75b25e', 'e0ec8a'),
    'bush': ('559049', '619950', '90bb62'),
    'mint': ('9cb290', 'afc9a7', 'dbedb7'),
}
_LEAVES = '31 Leaf sprays'
_TIPS = '31 New leaves'


@lru_cache(maxsize=2)
def _atlas(tips=False):
    """Opaque leafy masses and smaller, open sprays of sunlit leaves."""
    rand = Random(314159).uniform
    size = 512
    image = np.zeros((size*2, size*2, 4), np.uint8)
    # Extend the colour across empty texels to avoid dark fringes in mipmaps.
    image[..., :3] = 251
    for tile in range(4):
        x, y = tile%2 * size, tile//2 * size
        patch = image[y:y+size, x:x+size]

        def point(p):
            # Allow room for downsampling before adjacent tiles start to mix.
            return tuple(np.rint(.94*p + size/2).astype(int))

        def shoot(p, angle, length, count):
            d = np.array((cos(angle), sin(angle)))
            tip = p + length*d
            cv2.line(patch,point(p),point(tip),(246,246,246,255),4 if tips else 2)
            for j in range(count):
                a = angle + (0 if j == count-1 else (1 if j%2 else -1)*rand(.51, 1.31))
                origin = p + d * length * (j+1)/count
                v = np.array((cos(a), sin(a))) * (rand(36,74) if tips else rand(18,39))
                w = np.array((-v[1], v[0]))*rand(.18, .29)
                shape = [origin, origin+v*.25+w*.8, origin+v*.58+w,
                         origin+v*.85+w*.68, origin+v, origin+v*.73-w*.68,
                         origin+v*.42-w, origin+v*.16-w*.52]
                shade = round(rand(222,255) if tips else rand(240,255))
                poly = np.array([point(q) for q in shape], np.int32)
                cv2.fillConvexPoly(patch, poly, (shade, shade, shade, 255))

        center = np.zeros(2)
        if tips:
            for i in range(8):
                a = tau*(i+rand(-.29,.29))/8
                p = np.array([cos(a),sin(a)])*rand(0,23)
                shoot(p,a,rand(82,151),int(rand(7,13)))
        else:
            cv2.circle(patch,point(center),122,(250,250,250,255),-1)
            phase = rand(0,tau)
            for i in range(29):
                a = tau*(i+rand(-.41,.41))/29
                d = np.array((cos(a),sin(a)))
                radius = 138+13*sin(3*a+phase)+14*cos(7*a)+rand(-19,17)
                p = d*radius
                cv2.circle(patch,point(p),int(rand(29,54)),(251,251,251,255),-1)
                for j in range(4):
                    shoot(p*.96,a+rand(-1.,1.),rand(37,68),8)
        # Keep a narrow transparent gutter around every atlas cell.
        patch[:8,:,3] = patch[-8:,:,3] = 0
        patch[:,:8,3] = patch[:,-8:,3] = 0
        patch[:,:,3] = cv2.GaussianBlur(patch[:,:,3],(7,7),1.39)
    return image


def _wood(path, n=7):
    """Related rings keep the colour and topology continuous over a fork."""
    rings = []
    for i, (center, radius) in enumerate(path):
        direction = path[min(i+1,len(path)-1)][0] - path[max(i-1,0)][0]
        axis = direction / np.linalg.norm(direction)
        if i == 0:
            u = np.array((1., 0., 0.))
        u = u - axis*np.dot(axis, u)
        u = u / np.linalg.norm(u)
        v = np.cross(axis, u)
        pts, cols = [], []
        for j in range(n):
            a = tau*j/n
            normal = u*cos(a)+v*sin(a)
            pts.append(center + radius*(1+.055*sin(3*a+i*.51))*normal)
            direct = max(0., normal @ [.56, .52, .65])
            cols.append(np.array([52., 53., 66.]) * (.93 + .07*cos(4*a))
                        + direct * np.array((27., 23., 19.)))
        if rings:
            prev, shade = rings[-1]
            for j in range(n):
                m.face([prev[j-1], prev[j], pts[j], pts[j-1]],
                       [shade[j-1], shade[j], cols[j], cols[j-1]])
        rings.append((pts, cols))
    m.face(rings[0][0][::-1], '343542')
    m.face(rings[-1][0], '343542')


def _spray(p, u, v, tile, low, high, mat=_LEAVES):
    x, y = .5*(tile%2), .5*(tile//2)
    uv = [(x, y+.5), (x+.5, y+.5), (x+.5, y), (x, y)]
    corners = [p-u-v,p+u-v,p+u+v,p-u+v]
    if mat==_LEAVES and m.name in ('Trees','Shrubs'):
        # Bow the centre forward to keep adjoining branches from cutting
        # a straight edge across an entire cluster when seen from the side.
        direction = np.cross(u,v)
        bulge = .17*np.linalg.norm(u)/np.linalg.norm(direction)
        center = p+direction*bulge
        m.face([center,*corners,corners[0]],[(low+high)*.5,low,low,high,high,low],
               mat,[(x+.25,y+.25),*uv,uv[0]])
    else:
        m.face(corners,[low,low,high,high],mat,uv)


def tree(x, y, z, h, r, style='teal', seed=1):
    """Plant a tree at (x, y, z), with overall height h and crown radius r."""
    rng = Random(seed)
    rand = rng.uniform
    shrub = style in ('bush', 'mint')
    m.group('Shrubs' if shrub else 'Trees')
    m.paint(_LEAVES, _atlas(), mask=True)
    m.paint(_TIPS,_atlas(True),mask=True)
    tone = rand(.983,1.021)
    dark, base, light = [m.rgb(c)*tone for c in _PALETTE[style]]
    foot = np.array([x, y, z], dtype=float)
    up = np.array((0., 0., 1.))
    lean = np.array([rand(-.16, .16), rand(-.16, .16), 0.])*r
    crown_h = h * (.466 if shrub else rand(.304,.354))
    if style=='crown':
        crown_h = h*(.342 if x<0 else .282)
        if x<0:
            lean[0] = .16
    elif style=='sunlit':
        crown_h = h*.339
    elif style in ('lime','sunlime'):
        crown_h = h*.303
    center = foot + lean + up*(h-crown_h)
    radius = h * (.024 if shrub else rand(.014,.022))
    fork = center-up*crown_h*.76
    # Bury the lower ring at the downhill side of steep banks.
    sink = max(.032*h,.85*radius + .065) + .06
    if abs(x-8.13)<.01 and abs(y-50.34)<.01:
        sink += .36
    elif abs(x-17.51)<.01 and abs(y-50.47)<.01:
        sink += .09
    _wood([(foot-sink*up, radius*1.43), (foot+.045*h*up, radius*1.11),
           (fork, radius*.79), (center, radius*.53),
           (center+up*crown_h*.56, radius*.18)], 8)

    # Lobes are arranged around the trunk in uneven whorls. Lower limbs
    # carry the large rounded skirts, upper ones catch the warm skylight.
    phase = rand(0, tau)
    lobes = []
    for count, ring, level in ((4,.41,-.47),(6,.65,-.075),
                               (5,.49,.32),(2,.22,.619)):
        for j in range(count):
            a = phase + tau*(j+rand(-.16, .16))/count
            d = np.array([cos(a), sin(a), 0.])
            dz = level+rand(-.143,.118)
            tip = center+d*r*ring*rand(.72,1.12)+up*crown_h*dz
            if count > 1:
                start = fork if level < 0 else center
                knee = start*.48 + tip*.52 - up*crown_h*.045
                _wood([(start, radius*.4), (knee, radius*.24),
                       (tip, radius*.072)], 4)
            lobes.append((tip, dz, d))
        phase += 2.4

    m.ball(*center,r*.47,r*.47,crown_h*.51,(dark+base)*.5,n=12,rings=7,flat=True)
    # Close the fork with a few curled tufts so short stubs cannot show
    # through the very bottom of the foliage in a grazing view.
    for j in range(5):
        a = j*tau/5+phase
        v = np.array((cos(a),sin(a),0.))
        u = np.array((-sin(a),cos(a),0.))
        p = center-up*crown_h*.49+v*r*.175
        _spray(p,u*r*.44,(up*crown_h-v*r*.19)*.46,j%4,dark,base)
    for tip, level, d in lobes:
        side = np.dot(d,[.91,.414,0.])
        daylight = np.clip(.28+.55*level+.60*side+rand(-.26,.26),0.,1.)
        if style=='sunlit':
            daylight = np.clip(daylight+.27*(level<-.3)+.13,0.,1.)
        k = daylight*daylight
        low = dark+(base-dark)*daylight
        high = base+(light-base)*k*(.86 if style=='sunlime' else .48)
        scale = rand(.43,.638)*(1.07 if shrub else 1.)
        start = rand(0, tau)
        # The normals are fixed in world space. Even when seen edge-on,
        # every spray is backed by leaves in other directions.
        for j in range(5):
            a = start + j*tau/5
            v = np.array((cos(a), sin(a), 0.))
            u = np.array((-v[1], v[0], 0.))
            tilt = rand(-.31,.37)
            p = tip+v*r*rand(.017,.144)
            patch = 1.+.032*cos(a+tip[0])
            _spray(p, u*r*scale, (up*crown_h+v*r*tilt)*scale,
                   rng.randrange(4),low*patch,high*patch)
        for sign in (-1, 1):
            p = tip + sign*up*crown_h*.135
            # Fold the outer edge in towards the crown. A level sheet can
            # turn into a hairline at eye height during a sideways move.
            slope = rand(.20, .42)
            cap = scale*.72
            _spray(p, u*cap*r, (v*r-up*sign*slope*crown_h)*cap,
                   rng.randrange(4), low if sign < 0 else (low+high)*.5,
                   (low+high)*.5 if sign < 0 else high)
        # The sun catches only a few coherent bunches per bough. The plain
        # blue-green mass behind them keeps detail legible at a distance.
        if daylight<.29 or (style=='bush' and daylight<.85):
            continue
        for i in range(1+int(daylight*4)):
            a = start+i*2.4
            normal = np.array([cos(a),sin(a),0.])
            tangent = np.array([-normal[1],normal[0],0.])
            p = tip+scale*(normal*r*rand(.47,.79)+up*crown_h*rand(.35,.75))
            size = scale*rand(.29,.52)
            col = base+(light-base)*(.48+.48*daylight)*rand(.75,1.12)
            for j in range(3):
                offset = tangent*rand(-.52,.52)+up*rand(-.35,.35)
                q = p+offset*r*size
                b = a+j*1.1-.91
                w = np.array([cos(b),sin(b),0.])
                s = np.array([-w[1],w[0],0.])
                _spray(q,s*r*size,(up*crown_h+w*r*.55)*size,rng.randrange(4),
                       low+.23*(col-low),col,_TIPS)

    # Secondary shoots are grouped along curved, outward-growing boughs.
    # Their attachment points sit just inside the canopy. This carries the
    # same rim light down the side of a crown when seen from the street.
    if style=='mint':
        return
    strength = {'sunlit':.89,'sunlime':.96,'teal':.71,'crown':.82,
                'far':.52,'lime':.84,'bush':.44}[style]
    phase = -.87 if style in ('sunlit','lime') else -2.23 if style=='sunlime' else rand(-2.6,-1.)
    count = 13 if style=='bush' else 23
    for j in range(count):
        a = phase + j*2.399 + rand(-.14,.14)
        b = np.array((cos(a),sin(a),0.))
        lateral = np.array((-sin(a),cos(a),0.))
        t = ((j*5)%count)/(count-1)
        z0 = -.55+.99*t
        hot = max(0., .44+.43*cos(a-phase)+.24*z0+rand(-.26,.23))
        if j==0:
            z0,hot = -.32, .99
        depth = .88-.25*z0*z0
        origin = center+r*depth*b+up*z0*crown_h
        size = rand(.137,.234)
        for k in range(5):
            local = k*.25
            axis = a+.74*sin(k*2.4+j)
            front = np.array((cos(axis),sin(axis),0.))
            u = np.array((-sin(axis),cos(axis),0.))
            p = origin + lateral*r*size*(.71*sin(1.85*k)) + up*crown_h*size*1.42*local
            p += b*r*size*(.72*local-.13)
            q = size*rand(.64,1.14)
            shade = base + (light-base)*strength*hot*rand(.70,1.01)
            _spray(p,u*r*q,(up*crown_h+front*r*.56)*q,rng.randrange(4),
                   dark+(shade-dark)*.31,shade,_TIPS)
