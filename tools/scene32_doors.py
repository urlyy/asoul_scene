"""Scene 32. Timber frames, enamel hardware, frosted lights and passage wall."""

import cv2
import numpy as np
from scene32_wood import grain, timber


def _pane(m, name, index):
    # A blue satin base is all that is visible at the opening angle.
    # The passing light bands are view-dependent in the web viewer.
    h, w = 512, 384
    image = np.full((h, w, 3), (68, 94, 119), np.float32)
    rng = np.random.default_rng(170 + index)
    haze = np.zeros((h, w), np.float32)
    for _ in range(29):
        x, y = rng.integers([0, 0], [w, h])
        axes = tuple(rng.integers(14, 74, size=2))
        cv2.ellipse(haze, (x, y), axes, 58, 0, 360, rng.uniform(-.65, .95), -1)
    image += haze[..., None] * np.array([2.7, 2.2, 2.1])
    image = cv2.GaussianBlur(image, (0, 0), 9)
    y, x = np.mgrid[0:h, 0:w]
    edge = np.minimum(np.minimum(x, w-1-x) / w, np.minimum(y, h-1-y) / h)
    image *= (1 - .20 * np.exp(-51 * edge) - .06 * np.exp(-10 * y / h))[..., None]
    image += rng.normal(size=(h, w, 1)) * 1.15
    return m.texture(name, np.uint8(image), quality=94)


def _enamel(m):
    h, w = 1536, 1664
    u, v = np.meshgrid(np.linspace(0, 1, w), np.linspace(1, 0, h))
    # Coated timber, warm bounce at the foot, soft shadows under the fittings.
    rng = np.random.default_rng(32)
    image = np.empty((h, w, 3))
    for channel, stops in enumerate(((118, 112, 110, 110, 111),
                                     (64, 77, 80, 86, 73),
                                     (23, 34, 39, 46, 32))):
        axis = v + .055 * np.sin(3.9 * u + 2.5)
        image[:, :, channel] = np.interp(axis, [0, .18, .39, .56, 1], stops)
    image *= grain(v*.95+.17, u*2.014+.072, 'paint')
    image += rng.normal(size=(h, w, 1)) * 1.1
    penumbra = .23 * (np.exp(-66 * u) + np.exp(-84 * (1-u)) +
                      np.exp(-86 * v) + np.exp(-45 * (1-v)))
    for x in (.487, .967):
        penumbra += .30 * np.exp(-((np.maximum(abs(u-x)-.012, 0)/.014)**2 +
                                  (np.maximum(abs(v-.455)-.062, 0)/.014)**2))
    for x in (.26, .74):
        d = np.maximum(abs(u-x)-.175, abs(v-.75)-.162)
        penumbra += .12 * np.exp(-np.abs(d)*86.)
    image *= (1 - penumbra)[..., None]
    return m.texture("32 Satin", np.uint8(image), quality=96)


def _sign(m):
    h, w = 288, 684
    y, x = np.mgrid[0:h, 0:w]
    edge = np.minimum(np.minimum(x, w-1-x), np.minimum(y, h-1-y))
    image = np.uint8(np.array([150, 146, 141]) * (1 - .28 * np.exp(-edge/16))[..., None])
    for cx, number in ((197, '1'), (487, '3')):
        cv2.circle(image, (cx, 145), 101, (38, 37, 40), -1, cv2.LINE_AA)
        glyph = np.zeros((208, 200), np.uint8)
        cv2.putText(glyph, number, (26, 172), cv2.FONT_HERSHEY_SIMPLEX, 6.4,
                    255, 22, cv2.LINE_AA)
        weight = cv2.resize(glyph, (109, 201), interpolation=cv2.INTER_AREA)[..., None]/255
        pos = image[44:245, cx-54:cx+55]
        pos[:] = pos * (1 - weight) + np.array((169, 165, 157)) * weight
    return m.texture("32 13", image, quality=100)


def build(m):
    enamel = _enamel(m)
    glass = [_pane(m, f"32 Frost {i}", i) for i in range(9)]
    trim = "Frame"
    wood = timber(m, 'varnish')
    colors = {trim, "Sill", "Belt", "Skirting"}

    def wood_uv(axis, offset):
        def uv(x,y,z,nx,ny,nz):
            if abs(nz)>.9:
                return (y/2+offset, x) if axis == 1 else (x/2+offset, y)
            if axis == 1:
                return y/2+offset, z+x*.67
            return z/2+offset, y-x*.58
        return uv

    def box(name, x0, x1, y0, y1, z0, z1, color, **kw):
        if name in colors:
            axis = kw.pop('axis', 1 if y1-y0 > z1-z0 else 2)
            kw.update(tex=wood,uv=wood_uv(axis, z0*.17+.31))
        m.box(name, ((x0+x1)/2, (y0+y1)/2, (z0+z1)/2),
              (x1-x0, y1-y0, z1-z0), color, **kw)

    def lining(name, a, b, low, high, profile):
        # One mitred strip with an uninterrupted return through each corner.
        verts, faces, colors = [], [], []
        for i, (inset, depth, color) in enumerate(profile):
            x = -4 + depth
            verts.extend([(x, low+inset, b-inset), (x, low+inset, a+inset),
                          (x, high-inset, a+inset), (x, high-inset, b-inset)])
            colors.extend([tuple(bytes.fromhex(color))] * 4)
            if i:
                for j in range(4):
                    k, l = (i-1)*4+j, (i-1)*4+(j+1)%4
                    faces.append((k, l, l+4, k+4))
        for i, face in enumerate(faces):
            uv = wood_uv(1 if i%2 else 2, .11+a*.22)
            m.quad(name, [verts[j] for j in face],
                   np.array([colors[j] for j in face])*1.08, tex=wood,
                   uv=[uv(*verts[j],0,0,0) for j in face])

    def pane(a, b, low, high, index, small=False):
        if small:
            profile = [(0, -.031, '544222'), (.006, -.030, '795e33'),
                       (.011, -.033, '695131'), (.014, -.041, '45311d'),
                       (.018, -.059, '282428')]
            depth = -.059
        else:
            profile = [(0, .020, '502318'), (.004, .025, '986652'),
                       (.011, .024, '7a4530'), (.022, .012, '582719'),
                       (.027, -.009, '3e1f1a'), (.032, -.010, '754633'),
                       (.038, -.015, '653428'), (.040, -.029, '411e17')]
            depth = -.029
        lining(trim, a, b, low, high, profile)
        s = profile[-1][0]
        box("Frost", -4.083, -4+depth, low+s, high-s, a+s, b-s,
            '#ffffff', tex=glass[index], shade=False,
            uv=lambda x, y, z, nx, ny, nz: ((b-s-z)/(b-a-2*s), (high-s-y)/(high-low-2*s)))
        # Rear bead closes the reveal all the way back to the wall.
        lining(trim, a, b, low, high, [(s, depth, '48271d'), (s, -.082, '37211b'),
                                       (0, -.11, '5c3420'), (0, profile[0][1], '421d15')])

    def handle(z, shade):
        # Slim olive-bronze escutcheon with a raised lip at each end.
        c = .862
        def plate(w, y, h, back, front, tint):
            box("Latch", back, front, y-h/2, y+h/2, z-w/2, z+w/2,
                np.array(tint)*shade)
        plate(.076, c, .254, -4.031, -4.026, (67, 44, 22))
        plate(.063, c, .246, -4.026, -4.017, (79, 72, 44))
        for dz, color in [(-.029, (89, 78, 51)), (.029, (65, 57, 31))]:
            box("Patina", -4.017, -4.014, c-.122, c+.122, z+dz-.002,
                z+dz+.002, np.array(color)*shade)
        for sign in (-1, 1):
            y = c + sign*.129
            plate(.086, y, .012, -4.031, -4.012, (82, 61, 36))
            plate(.081, y+.003, .003, -4.012, -4.011, (110, 88, 51))
            y = c + sign*.107
            m.cylinder("Stud", (-4.017, y, z), (-4.015, y, z), .005,
                       np.array((64, 51, 34))*shade, n=16)
            y = c + sign*.074
            m.cylinder("Collar", (-4.017, y, z), (-4.009, y, z), .019,
                       np.array((81, 69, 42))*shade)
        # Keep the bend radius larger than the tube. The short return to
        # each socket is the colour of the plate, as on the original fitting.
        path = [(-4.013,-.074),(-3.995,-.074),(-3.989,-.074)]
        for t in np.linspace(0,np.pi*.5,13):
            path.append((-3.986+.021*np.sin(t), -.053-.021*np.cos(t)))
        for y in np.linspace(-.053, .053, 21)[1:]:
            path.append((-3.965+.004*(1-(y/.053)**2), y))
        path.extend((x,-y) for x,y in path[:15][::-1])
        p, faces, colors = [], [], []
        n = 32
        for row, (x, y) in enumerate(path):
            delta = np.subtract(path[min(row+1, len(path)-1)], path[max(0,row-1)])
            tx, ty = delta / np.linalg.norm(delta)
            blend = np.clip((-3.981-x)/.013,0,1)
            r = .01525 - .00225*blend
            for i in range(n):
                t = i*2*np.pi/n
                nx, ny, nz = ty*np.cos(t), -tx*np.cos(t), np.sin(t)
                p.append((x+nx*r, c+y+ny*r, z+nz*r))
                rim = max(0., nx*.967+nz*.255)**13
                base = np.array((42, 31, 35)) * (.87 + .17*nx + .27*ny - .14*nz)
                grip = base+rim*np.array((47, 50, 57))
                socket = np.array((86,74,47))*(1+.14*ny-.045*nz)
                colors.append(((1-blend)*grip+blend*socket) * shade)
                if row:
                    j, k = row*n+i, row*n+(i+1)%n
                    faces.append((j-n,j,k,k-n))
        faces += [tuple(range(n)),tuple(range(len(p)-1,len(p)-n-1,-1))]
        m.mesh("BowGrip",p,faces,colors,double=False)

    def jamb(a, b, low, high):
        # A continuous upright samples the changing bounce at the rail
        # and lintel. Split in height, not along the diagonal of a tall face.
        stops = [0., .09, .46, .66, .77, .96, 1.28, 1.88, 2.2, 2.775]
        def color(x, y, z, nx, ny, nz):
            k = np.interp(y, stops, [.73, .93, .84, .80, .90, 1.03, 1.07, .88, .97, 1.04])
            shade = 1 if nx > .9 else .65 if ny < 0 else .86
            return np.array((111, 54, 35))*k*shade
        axis = 1 if high-low > b-a else 2
        cuts = [low]+[y for y in stops if low<y<high]+[high]
        for y0,y1 in zip(cuts,cuts[1:]):
            box(trim, -4.15, -3.98, y0, y1, a, b, color, shade=False, axis=axis)
        if axis == 1:
            for t in (a+.003, b-.003):
                box(trim, -3.98, -3.9775, low, high, t-.0026, t+.0026, '#855340')
        else:
            box(trim, -3.98, -3.9775, low+.003, low+.009, a, b, '#875039')

    def door(start):
        a, b = start+.198, start+2.212
        mid = (a+b)/2
        box("Plaster", -4.15, -4., 0, 2.775, start, start+.071, '#838d99')
        # The first return fits under the stepped ends of the pier band.
        # Set its two shoulders in by 1 mm to avoid coplanar top/bottom
        # faces, keeping the overlap underneath all three mouldings.
        box("Belt", -4., -3.959, .581, .769, start, start+.071, '#956344',axis=2)
        jamb(start+.071, a, 0, 2.775)
        jamb(b, start+2.32, 0, 2.775)
        jamb(a, b, 2.667, 2.775)
        jamb(a, b, 1.893, 2.032)
        jamb(mid-.024, mid+.024, 2.032, 2.667)
        pane(a, mid-.024, 2.032, 2.667, 2)
        pane(mid+.024, b, 2.032, 2.667, 3)

        def board(l, r, y0, y1):
            box("Door", -4.11, -4.031, y0, y1, l, r, '#ffffff', tex=enamel,
                uv=lambda x, y, z, nx, ny, nz: ((b-z)/(b-a), 1-y/1.893), shade=False)
        board(a, b, 0, 1.136)
        board(a, b, 1.735, 1.893)
        board(a, a+.154, 1.136, 1.735)
        board(mid-.13, mid+.13, 1.136, 1.735)
        board(b-.154, b, 1.136, 1.735)
        pane(a+.154, mid-.13, 1.136, 1.735, 0, True)
        pane(mid+.13, b-.154, 1.136, 1.735, 1, True)
        handle(mid+.026,1.)
        handle(a+.066,.80)

    def light(a, b, i):
        jamb(a, a+.080, 0, 2.775)
        jamb(b-.063, b, 0, 2.775)
        c, d = a+.080, b-.063
        jamb(c, d, 2.667, 2.775)
        jamb(c, d, 1.893, 2.032)
        pane(c, d, 2.032, 2.667, 5 if not i else 6+i%3)
        pane(c, d, .78, 1.893, 4 if not i else 6+(i+1)%3)
        box("Dado", -4.15, -4., 0, .78, c, d, '#717684')
        box("Sill", -4., -3.962, .58, .78, c, d, '#764f40')
        box("Sill", -3.962, -3.956, .759, .78, c, d, '#8c563b')
        box("Sill", -3.962, -3.956, .58, .596, c, d, '#5c362a')

    def column(a, b):
        box("Pier", -4.15, -3.817, 0, 3.2, a, b, '#7d8390')
        box("Belt", -4.0, -3.784, .58, .77, a-.015, b+.015, '#895d48')
        for y in (.58, .758):
            box("Belt", -3.784, -3.78, y, y+.012, a-.015, b+.015,
                '#69402f' if y < .60 else '#966343')
        box("Skirting", -3.817, -3.81, 0, .038, a, b, '#767683')

    for a, b in ((.34, 3.74), (4.77, 7.23), (8.26, 11.66)):
        box("Lintel", -4.15, -4., 2.775, 3.2, a, b, '#657589')
    door(.34)
    light(2.66, 3.74, 0)
    column(3.74, 4.19)
    for a, b, start, end in ((4.19, 4.77, 4.205, 4.77), (7.23, 7.81, 7.23, 7.795)):
        box("Plaster", -4.15, -4., 0, 3.2, a, b, '#788290')
        # Stop flush with the 15 mm overhang of the column trim.
        box("Belt", -4., -3.959, .58, .77, start, end, '#845d45')
        box("Skirting", -4., -3.987, 0, .038, a, b, '#737783')
    for i in range(3):
        light(4.77+i*.82, 4.77+(i+1)*.82, i+1)
    column(7.81, 8.26)
    light(8.26, 9.34, 0)
    door(9.34)

    lining("Plaque", 1.25, 1.86, 2.827, 3.086,
           [(0, 0, '372419'), (0, .016, '473424'), (.004, .02, '806347'),
            (.018, .020, '4f402b'), (.024, .014, '372818')])
    m.quad("Plaque", [(-3.986, 2.851, 1.836), (-3.986, 2.851, 1.274),
                      (-3.986, 3.062, 1.274), (-3.986, 3.062, 1.836)],
           '#ffffff', tex=_sign(m))
