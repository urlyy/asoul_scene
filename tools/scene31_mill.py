"""Masonry and four sails for 31. Coordinates are in Blender metres."""
from math import cos, sin, radians, tau

import cv2
import numpy as np

import scene31_mesh as m


def _masonry():
    # Irregular courses under a thin coat of lime plaster. UVs wrap at the rear.
    rng = np.random.default_rng(3108)
    h, w = 1152, 1728
    blocks = np.full((h, w), 203., np.float32)
    for row in range(32):
        v = row * 36
        u = int(rng.integers(-84, 0))
        while u < w:
            d = int(rng.integers(48, 91))
            value = rng.normal(231, 7)
            if rng.random() < .032 and not (v > h*.57 and abs(u-w/2) < 315):
                value -= rng.uniform(19, 41)
            corners = np.array([[u+1, v+2], [u+d-2, v+1], [u+d-1, v+34], [u+1, v+34]],
                               'i') + rng.integers(-1, 2, (4, 2), dtype='i')
            cv2.fillConvexPoly(blocks, corners, value)
            cv2.line(blocks, tuple(corners[0]), tuple(corners[1]), value+14, 2)
            u += d
    rough = cv2.GaussianBlur(blocks, (5, 5), 1.3)
    for size, strength in ((4, 5.), (13, 4.), (48, 3.), (124, 4.), (350, 6.), (960, 9.)):
        field = rng.normal(0, strength, (size, size*2)).astype('f')
        rough += cv2.resize(field, (w, h), interpolation=cv2.INTER_CUBIC)
    # A few individual discoloured blocks visible between the lower rooftops.
    image = np.repeat(rough[:, :, None], 3, axis=2)
    for u, v, width, height, tint in (
        (.4525,.770,.040,.036,[.86,.76,.81]),
        (.565,.712,.012,.039,[.87,.75,.76]),
        (.545,.635,.013,.029,[.76,.81,.88]),
    ):
        r, c = int(v*h), int(u*w)
        image[r-int(h*height/2):r+int(h*height/2), c-int(w*width/2):c+int(w*width/2)] *= tint
    m.paint('31 Limewash', image)


def _round_wall():
    _masonry()
    n = 80
    # Colour is tied to the circumference, including the soft east rim.
    def point(i, z):
        a = tau * (i/n-.5)
        r = 3.2-1.2*z/11.8
        sun = max(0., .98*sin(a)-.16*cos(a))**1.64
        sky = max(0., -sin(a))**1.4
        tint = (m.rgb('707da3') + m.rgb('a39477')*sun + m.rgb('10131b')*sky)
        foot = .78 + .22*min(1., max(0., z/.67))
        eave = 1.-.25*max(0., (z-11.)/.8)
        return (r*sin(a), -r*cos(a), z), tint*foot*eave, (i/n, 1-z/11.8)

    course = (-.17, .08, .3, .67, 2., 4., 6., 8., 10., 11., 11.65, 11.8)
    for i in range(n):
        for lo, hi in zip(course, course[1:]):
            p, c, uv = zip(point(i, lo), point(i+1, lo), point(i+1, hi), point(i, hi))
            m.face(p, c, '31 Limewash', uv)
    m.rod((0,0,-.24), (0,0,.14), 3.255, '5a647d', n, .993)
    for z, r, h, c in [(11.47,2.115,.14,'493846'), (11.61,2.16,.25,'594550'),
                        (11.86,2.55,.11,'382f40'), (11.97,2.59,.09,'70525b')]:
        m.rod((0,0,z), (0,0,z+h), r, c, n)


def _cap():
    rng = np.random.default_rng(583)
    n = 48
    # The uncovered upper storey follows the reddish tiles on the lower ridge.
    for j in range(16):
        t, u = j/16, (j+1)/16
        r = 2.6*(1-t)**1.27+.045
        s = 2.6*(1-u)**1.27+.014
        z, h = 12.+t*3.85, 12.+u*3.85
        for i in range(n):
            a, b = tau*i/n, tau*(i+1)/n
            c = m.rgb('995c66')*(rng.uniform(.92,1.04)+.24*cos(a-.5))
            p, q = (r*sin(a),-r*cos(a),z), (r*sin(b),-r*cos(b),z)
            m.face([p,q,(s*sin(b),-s*cos(b),h),(s*sin(a),-s*cos(a),h)],
                   [c*1.18,c*1.18,c*.78,c*.78])
            m.face([p,(s*sin(a),-s*cos(a),z),(s*sin(b),-s*cos(b),z),q], c*.64)
    m.rod((0,0,15.52), (0,0,16.51), .105, '4b3941', 10, .4)
    m.ball(0,0,16.12,.17,.17,.2,'be8f59')
    m.rod((0,0,16.48), (0,0,16.87), .082, 'a88458', 10, 0)


def _openings():
    # Sink reveals into the tapered surface, with projecting sills.
    for a, z in ((0, 7.25), (1.51, 4.2), (-1.51, 4.2), (3.14, 7.25),
                 (-1.51, 9.2), (1.51, 9.2)):
        r = 3.2-1.2*z/11.8
        with m.transform(0,0,z,a):
            m.box(0,-r,0,.62,.18,1.06,'41374a')
            m.box(0,-r-.106,0,.48,.05,.9,'37405a')
            m.box(0,-r-.135,0,.055,.045,.91,'745458')
            m.box(0,-r-.145,.10,.49,.056,.047,'745458')
            m.box(0,-r-.102,-.53,.82,.36,.095,'76606a')
            m.box(0,-r,.53,.73,.31,.12,'726073')
    with m.transform(0,0,0,-2.04):
        m.box(0,-3.08,1.07,1.34,.27,2.14,'372e3e')
        for i in range(7):
            m.box((i-3)*.153,-3.23,1,.148,.068,1.99,m.rgb('58454f')*(.92+i*.02))
        for z in (.33,1.59):
            m.box(0,-3.27,z,1.11,.051,.095,'493947')
        m.ball(.32,-3.322,.93,.068,.07,.068,'ba904f')
        m.box(0,-3.102,2.18,1.58,.42,.19,'504150')
        m.box(0,-3.375,.08,1.62,.63,.16,'657088')


def _sails():
    # All visible parts rotating around the axle use one mesh and Paint material.
    m.group('Sails')
    for i in range(4):
        a = radians(11.6) + tau*i/4
        axis = np.array((sin(a),0.,-cos(a)))
        tangent = np.array((cos(a),0.,sin(a)))
        depth = np.array((0.,1.,0.))

        def slat(u, v, reach, width, y, thickness, color):
            c = m.rgb(color)
            center = axis*u+tangent*v+depth*y
            du, dv, dy = axis*(reach/2), tangent*(width/2), depth*(thickness/2)
            top = [center-du-dv-dy,center+du-dv-dy,center+du+dv-dy,center-du+dv-dy]
            back = [p+2*dy for p in top]
            m.face(top, c)
            m.face(back[::-1], c*1.2)
            for k in range(4):
                m.face([top[k-1],back[k-1],back[k],top[k]], c*(1.34 if k%2 else .83))

        slat(4.09,0.,8.07,.116,0,.18,'392f40')
        for sign in (-1, 1):
            slat(5.21,sign*.929,5.83,.096,.01,.118,'343043')
            for j in range(5):
                u = 2.45+j*1.115
                w = .27 if j%3 == 1 else .295
                for k in range(2):
                    v = sign*(.307+.306*k)
                    slat(u+.546,v,1.101,w,.046,.043,'29283c' if k else '262739')
        for j in range(6):
            slat(2.415+j*1.132,0,.09,2.007,-.07,.072,'353144')
    for near, far, radius, col in ((-.22,.32,.46,'3d3443'),(-.27,-.22,.41,'967057'),
                                   (-.34,-.27,.25,'56414a')):
        m.rod((0,near,0),(0,far,0),radius,col,24)
    m.ball(0,-.335,0,.15,.1,.15,'bd9465')


def tower(x, y, z):
    m.group('Mill')
    with m.transform(x,y,z):
        _round_wall()
        _cap()
        _openings()
        m.rod((0,-1.42,11.9), (0,-3.38,11.9), .255, '4b3946', 20)
        m.rod((0,-2.6,11.9), (0,-2.74,11.9), .349, '725458', 20)
        with m.transform(0,-3.58,11.9):
            _sails()
