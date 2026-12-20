"""30. Two areca palms in grain-matched planters with inset brass collars."""
from math import pi, cos, sin, exp
import numpy as np

POTS = [(-4.28, -.93, -.018), (4.29, -.81, -.018)]


def _planter(mesh, centre, west):
    def turn(name, profile, shade, grain=False):
        vs, fs, cs, uv = [], [], [], []
        count = 80
        for row, (r, z, value) in enumerate(profile):
            for k in range(count+1):
                a = 2*pi*k/count
                x, y = cos(a), sin(a)
                vs.append(centre + (r*x, r*y, z))
                cs.append(np.asarray(shade(x, y, z))*value)
                uv.append((2*k/count, z*1.85))
                if k and row:
                    i = len(vs)-2
                    fs.append((i-count-1, i-count, i+1, i))
        mesh(name, vs, fs, cs, 'timber' if grain else '', uv if grain else None)

    def stain(x, y, z):
        if west:
            return np.array([82, 66, 67])+np.array([7, 11, 16])*max(0., -x-.3*y)
        return np.array([91, 62, 58])+np.array([126, 61, 30])*(.51+.46*x-.19*y)

    def brass(x, y, z):
        h = (z-.292)/.12
        if west:
            base = np.array([94, 84, 64])+np.array([61, 55, 27])*(.58+.37*x)
            return base+(np.array([68, 52, 26])*exp(-((x-.72)/.29)**2)
                         +np.array([48, 89, 112])*exp(-((x+.25)/.18)**2))*h*h
        base = np.array([126, 85, 56])+np.array([64, 60, 34])*(.6+.39*x)
        return base+np.array([85, 84, 65])*(.32+exp(-((x-.09)/.42)**2))*h*h

    turn('Areca · walnut', [(.0001, .004, .52), (.226, 0., .52), (.235,.004,.68),
                             (.245,.017,.87), (.248,.033,.93), (.248,.12,.99),
                             (.247,.241,1.08), (.245,.28,1.09), (.244,.289,1.1),
                             (.241,.293,1.2), (.232,.294,1.13), (.215,.294,.68),
                             (.214,.26,.6)], stain, True)
    turn('Areca · brushed brass', [(.221,.283,.71), (.222,.293,.8),
                                    (.224,.299,.97), (.224,.33,1.), (.224,.37,1.),
                                    (.224,.393,1.), (.224,.406,1.), (.223,.411,1.2),
                                    (.219,.414,1.15), (.211,.414,1.04), (.209,.411,.62),
                                    (.209,.404,.46), (.209,.35,.34)], brass)
    turn('Areca · compost', [(.211,.367,.79), (.185,.374,.91), (.124,.377,1.),
                              (.055,.376,.67), (.0001,.374,.58)], lambda *_: [51, 39, 28], True)


# Projected spread and depth relative to the cluster, height of rachis tip,
# arch lift, number of blade pairs, light intercepted from each side window.
_FRONDS = [
    (-.77, .07, 1.78, .06, 16, .81, .80),
    (-.12, .34, 1.68, .02, 14, .90, .72),
    ( .38, .30, 1.78, .09, 15, .78, .60),
    ( .75, .05, 1.63, .24, 16, .54, .88),
    (-.17,-.32, 1.67, .05, 15, .72, 1.07),
    ( .49,-.34, 1.68, .11, 15, .42, .53),
    ( .28, .61, 1.31, .20, 12, .42, .34),
    (-.61, .23, 1.15, .29, 12, .55, .54),
    (-.70,-.12, 1.11, .34, 14, .99, .62),
    ( .59, .20, 1.13, .20, 13, .44, .51),
    ( .56,-.30, 1.04, .22, 10, .46, .74),
    ( .14,-.55, 1.15, .34, 11, .43, .95),
    (-.48,-.43,  .91, .46, 10, .73, .54),
    (-.51, .35,  .79, .26, 10, .52, .48),
    ( .57, .04,  .66, .42, 11, .43, .38),
    ( .30,-.44,  .82, .21,  8, .47, .58),
    (-.40,-.41,  .68, .38,  8, .89, .81),
    (-.36,-.02,  .51, .35,  7, .82, .65),
    ( .39,-.21,  .52, .28,  7, .49, .40),
    ( .11, .34,  .64, .31,  7, .49, .41),
    (-.18,-.41,  .74, .20,  8, .52, .56),
    (-.48,-.12, 1.04,.28,14,.62,.71),
    ( .55,-.04, 1.55,.29,16,.63,.55),
    (-.44, .17, 1.58,.24,17,.70,.67),
    ( .33,-.33,  .59,.23, 9,.76,.96),
    (-.32,-.32,  .56,.21, 8,.56,.87),
    ( .25,-.3,  1.08,.2,11,.67,.70),
]


def _unit(v):
    return v / np.linalg.norm(v)


def _leaves(mesh, centre, west):
    rng = np.random.default_rng(907)
    vertices, faces, colors = [], [], []
    up = np.array([0.,0.,1.])
    for dx, dy, h, lift, pairs, blue, gold in _FRONDS:
        if not west and gold > 1.:
            h = 1.78
        axis = np.array([dx, dy, 0.])
        across = _unit(np.cross(up, axis))
        base = _unit(axis)*rng.uniform(.052, .106) + across*rng.uniform(-.078, .078)
        base[2] = .35
        tip = axis+h*up
        knee = base + (axis-base+base[2]*up)*.12 + up*(h-base[2]+lift)
        bend = rng.uniform(-.11, .11)
        # The outer leaves tip forward as their petioles pass through the canopy.
        def stem(t):
            p = (1-t)**2*base+2*t*(1-t)*knee+t*t*tip
            d = 2*((1-t)*(knee-base)+t*(tip-knee))
            return p+across*bend*t*(1-t), _unit(d+across*bend*(1-2*t))
        if west:
            diffuse = np.array([45, 49, 25])+np.array([100, 133, 39])*blue**2
        else:
            diffuse = np.array([66, 55, 30])+np.array([180, 154, 35])*gold**2
        n = pairs*2
        for i in range(n+1):
            t = i/n
            p, d = stem(t)
            normal = np.cross(across, d)
            r = .0025+.008*(1-t)**1.4
            idx = len(vertices)
            for k in range(6):
                a = 2*pi*k/6
                vertices.append(p+r*(across*cos(a)+normal*sin(a)))
                shade = (.75+.23*sin(a)+.13*t)*(1-.52*exp(-t*9))
                colors.append((diffuse+[35,21,4])*shade)
                if i:
                    j = idx+k
                    l = idx+(k+1)%6
                    faces.append((j-6,l-6,l,j))
        faces.extend([(idx,idx+1,idx+2,idx+3),(idx,idx+3,idx+4,idx+5)])
        for k in range(2*pairs+1):
            side = 1 if k%2 else -1
            ratio = k/(2*pairs)
            t = .137+.815*ratio
            p, d = stem(t)
            plane = _unit(np.cross(d, across))
            s = sin(pi*ratio)
            span = min(.375, .031*pairs)*(.76+.28*s-.39*ratio)*rng.uniform(.89, 1.11)
            aim = _unit(d*(.71+.65*ratio) + across*side*(.91-.57*ratio)
                        + plane*rng.uniform(.05,.22))
            flare = plane*rng.uniform(.052,.115) + up*.029
            drop = up*rng.uniform(.10,.315)
            tint = diffuse*rng.uniform(.84,1.19) + rng.uniform(-10,10)*np.array([1,.37,.29])
            half = rng.uniform(.013,.021)*(.75+.37*s)
            tilt = rng.uniform(-.51,.51)
            for u, width in ((0,.14),(.13,.84),(.33,1.),(.56,.87),(.76,.60),(.9,.32),(1.,.043)):
                point = p + span*(aim*u+flare*(3.6*u*(1-u))-drop*u*u)
                tangent = _unit(aim + flare*(3.6-7.2*u)-2*u*drop)
                twist = tilt+u*.52
                lateral = _unit(np.cross(tangent, plane+twist*across*side))
                norm = np.cross(lateral, tangent)
                value = .66+.36*sin(pi*.78*u)+.055*ratio
                for m in (-1,0,1):
                    vertices.append(point+half*width*(m*lateral-abs(m)*.32*norm))
                    colors.append(tint*value*(1.15 if m==0 else .87+.12*side*m))
                if u:
                    for j in range(len(vertices)-6,len(vertices)-4):
                        faces.append((j,j+1,j+4,j+3))
    # Identical cultivar, turned to expose the inward-facing bud.
    sign = 1 if west else -1
    v = np.asarray(vertices) @ np.array([[.938*sign,.347,0],[-.347*sign,.938,0],[0,0,1.]])
    # Back fronds turn into the room ahead of the vertical wall moulding.
    v[:,1] -= .45*np.maximum(v[:,1]-.24,0.)
    # The broadest fans also curve forward of the tied curtains.
    outer = -sign*v[:,0]
    w = np.clip((outer-.18)/.365,0.,1.)
    v[:,1] -= w*w*(3-2*w)*np.maximum(0.,v[:,1]+.32)*.97
    v[:,0] += sign*.25*np.maximum(outer-.41,0.)
    mesh('Areca · pinnate foliage', v+centre, faces, np.clip(colors,0,255))


def build(mesh):
    for pos in POTS:
        _planter(mesh,np.array(pos),pos[0]<0)
        _leaves(mesh,np.array(pos),pos[0]<0)
