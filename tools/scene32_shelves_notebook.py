"""Scene 32. Wirebound pad, glazed cup and the thin books propped on the pad."""
from math import cos, sin, exp, pi, tau


def _tone(rgb, k):
    return tuple(round(channel * k) for channel in rgb)


def _strip(m, name, rows, wrap=False):
    """Join rings of (position, colour) samples."""
    n = len(rows[0])
    points, colors = zip(*(pair for row in rows for pair in row))
    faces = []
    for j in range(len(rows) - int(not wrap)):
        a = j*n
        b = ((j+1) % len(rows))*n
        for i in range(n):
            k = (i+1) % n
            faces.append((a+i, b+i, b+k, a+k))
    m.mesh(name, list(points), faces, list(colors))


def _cup(m):
    # The lip folds inward to a darker glaze. Use the same surface for
    # the inside wall and the visible base when looking down from above.
    name = '32 Cup'
    profile = [
        (.030, .000, .50), (.034, .000, .48), (.034, .003, .61),
        (.037, .006, .69), (.038, .009, .74), (.039, .020, .84),
        (.043, .045, .97), (.044, .065, 1.), (.045, .090, .97),
        (.0445, .091, 1.19), (.043, .092, 1.43), (.041, .091, 1.13),
        (.0405, .089, .74), (.039, .064, .60), (.035, .018, .48),
        (.033, .012, .38), (.026, .010, .41), (.014, .010, .48),
    ]
    rows = []
    n = 64
    for j, (radius, h, brightness) in enumerate(profile):
        row = []
        for i in range(n):
            a = tau*i/n
            normal = .72*cos(a) + .24*sin(a)
            k = brightness * (1 + .30*normal*(1 if j <= 11 else -1))
            glint = 0
            if 4 <= j <= 9:
                # Narrow streaks of reflected light on the sunlit side.
                glint = (.62*exp(-500*(a-.55)**2) + .34*exp(-600*(a-.88)**2))
                glint *= exp(-((h-.063)/.024)**2)
            color = tuple(round(c*k + glint*v) for c,v in zip((46, 82, 114), (102, 115, 122)))
            row.append(((radius*cos(a), 1.116+h, .36+radius*sin(a)), color))
        rows.append(row)
    _strip(m, name, rows)
    for idx, base in [(0, (25, 42, 56)), (-1, (22, 39, 55))]:
        points = [p for p, color in rows[idx]]
        if idx == -1:
            points.reverse()
        m.mesh(name, points, [tuple(range(n))], base)

    # Swept ceramic handle. Both ends embed into the outer wall.
    rows = []
    for j in range(25):
        a = pi*j/24
        row = []
        for i in range(10):
            b = tau*i/10
            r = .0052*cos(b)
            x = -.0397 - .0028*cos(a) - (.031+r)*sin(a)
            y = 1.161 + (.027+r)*cos(a)
            z = .360 + .0056*sin(b)
            color = _tone((32, 59, 82), 1+.18*cos(a)*cos(b)+.16*sin(b))
            row.append(((x,y,z),color))
        rows.append(row)
    _strip(m, name, rows)


def _notebook(m):
    name = '32 Wirebound pad'
    # A lip under the sheet block gives the metal rings clearance.
    m.box(name, (0,1.1015,.352), (.36,.003,.218), '#213a3d')
    centers = [(.5+i-5)*.034 for i in range(10)]
    sections = [(-.18,.18,.243,.473), (-.18,.18,.484,.491)]
    for l,r in zip([-.18]+[c+.003 for c in centers], [c-.003 for c in centers]+[.18]):
        sections.append((l,r,.473,.484))
    for l,r,a,b in sections:
        mid = (l+r)/2
        z = (a+b)/2
        m.box(name, (mid,1.1085,z), (r-l,.011,b-a), '#9d9a8c')
        if a == .243:
            # Subdivide only the cover under the cup for a soft contact shadow.
            cols = [-.18,-.11,-.08]+[.005*i for i in range(-14,15)]+[.08,.11,.16,.18]
            depths = [.243,.27,.28]+[.36+.005*i for i in range(-14,15)]+[.44,.473]
            points, colors, faces = [], [], []
            nx = len(cols)
            for j,d in enumerate(depths):
                for i,x in enumerate(cols):
                    points.append((x,1.116,d))
                    dist = max(0., (x*x + (d-.36)**2)**.5-.034)
                    k = 1-.54*exp(-dist/.009)-.29*exp(-(max(.16-x,0)/.027))
                    colors.append(_tone((39, 78, 78), k))
                    q = j*nx+i
                    if i and j:
                        faces.append((q-nx-1,q-1,q,q-nx))
            m.mesh(name, points, faces, colors)
            for x in (l,r):
                side = [(x,1.114,a),(x,1.114,b),(x,1.116,b),(x,1.116,a)]
                m.quad(name, side if x == l else side[::-1], '#263e41')
            for d in (a,b):
                side = [(l,1.114,d),(r,1.114,d),(r,1.116,d),(l,1.116,d)]
                m.quad(name, side if d == b else side[::-1], '#263e41')
        else:
            m.box(name,(mid,1.115,z),(r-l,.002,b-a),'#234648')
    for x in centers:
        rows = []
        for j in range(24):
            a = tau*j/24
            row = []
            for i in range(6):
                b = tau*i/6
                r = .0095+.0011*sin(b)
                p = (x-.0011*cos(b), 1.111+r*cos(a), .485+r*sin(a))
                row.append((p, _tone((27,26,31), 1+.35*sin(b)*cos(a)+.38*cos(b))))
            rows.append(row)
        _strip(m, name, rows, True)


def _books(m):
    # Rest the left end of the stack on the pad, its right end on the shelf.
    # Heights are perpendicular to the slope, shared by all three books.
    slope = .016/(.50-.18)
    norm = (1+slope*slope)**.5

    def point(x,y,z):
        return x+y*slope/norm, 1.1+(.50-x)*slope+y/norm, z

    def layer(x,z,w,d,angle,b,t,tint):
        def corner(i,j,h):
            return point(x+i*w*.5*cos(angle)-j*d*.5*sin(angle), h,
                         z+j*d*.5*cos(angle)+i*w*.5*sin(angle))
        corners = [corner(i,j,h) for h in (b,t) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        for ids,fac in [((3,2,6,7),1.),((2,1,5,6),1.13),((1,0,4,5),.8),
                        ((0,3,7,4),.75),((0,1,2,3),.6),((7,6,5,4),1.17)]:
            m.quad('32 Thin books', [corners[i] for i in ids], _tone(tint, fac))

    height = 0.
    for x,z,w,d,a,h,cover,paper in [
        (.328,.302,.344,.234,0.,.019,(96,67,61),(166,144,122)),
        (.315,.306,.320,.219,-.115,.015,(103,42,51),(141,95,92)),
        (.362,.301,.358,.233,.093,.015,(46,69,58),(165,161,137)),
    ]:
        layer(x,z,w,d,a,height,height+.0018,cover)
        layer(x,z,w-.004,d-.004,a,height+.0018,height+h-.0018,paper)
        layer(x,z,w,d,a,height+h-.0018,height+h,cover)
        height += h


def build(m):
    _notebook(m)
    _cup(m)
    _books(m)
