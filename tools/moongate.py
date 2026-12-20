"""Generate album entry 25. Run from repository root with Python, NumPy,
Shapely 2.1+, SciPy and PyMuPDF. Geometry uses X right, Y north, Z up.
No source video or frame is used as a texture.
"""
import json
import struct
import zlib
from pathlib import Path
from math import sin, cos, pi, tau
from collections import defaultdict
from functools import lru_cache

import numpy as np
import pymupdf
import shapely
from scipy.interpolate import CubicSpline

root = Path(__file__).resolve().parents[1]
rng = np.random.default_rng(22)
rand = rng.uniform
groups = defaultdict(list)
part = 'Court'
white, pink, gold = 'fff4ff', 'ecb1d6', 'c57e83'
ink, blue, lilac = '52418c', '7864c8', '9880e0'


@lru_cache(None)
def color(code):
    return np.array(list(bytes.fromhex(code)), float)


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-8)


def add(p, faces, c, mat='paint', uv=None, normals=None):
    p = np.asarray(p, float).reshape(-1, 3)
    f = np.asarray(faces, int).reshape(-1, 3)
    if normals is None:
        a, b, d = p[f].transpose(1, 0, 2)
        cross = np.cross(b-a, d-a)
        normals = np.zeros_like(p)
        for k in range(3):
            np.add.at(normals, f[:, k], cross)
    n = unit(normals)
    bad = np.linalg.norm(n, axis=1) < .99
    n[bad] = [0, 0, 1]
    rgb = color(c) if isinstance(c, str) else np.asarray(c).reshape(-1, 3)
    if mat in ('paint', 'tile', 'metal', 'porcelain'):
        diffuse = n @ [.36, -.45, .81]
        rim = np.maximum(n @ [-.52, .25, .81], 0)
        rgb = rgb * (.92 + .13*diffuse + .08*rim)[:, None] + rim[:, None]*[5, 9, 18]
    groups[part, mat].append((p, f, n, np.broadcast_to(rgb, p.shape), uv))


@lru_cache(None)
def grid_faces(h, w):
    i = (np.arange(h-1)[:, None]*w + np.arange(w-1)).ravel()
    return np.stack((i, i+1, i+w+1, i, i+w+1, i+w), 1).reshape(-1, 3)


def grid(p, c, mat='paint', uv=None, reverse=False):
    f = grid_faces(*p.shape[:2])
    add(p, f[:, ::-1] if reverse else f, c, mat, uv)


def curve(points, count=40):
    return CubicSpline(np.linspace(0, 1, len(points)), points)(np.linspace(0, 1, count))


def pipe(path, r, c, mat='paint', sides=10, closed=False):
    p = np.array(path, float)
    axis = unit(np.gradient(p, axis=0))
    ref = np.eye(3)[np.argmin(np.max(abs(axis), axis=0))]
    a = unit(np.cross(axis, ref))
    b = np.cross(axis, a)
    u = np.linspace(0, tau, sides+1)[None, :, None]
    ring = np.cos(u)*a[:, None] + np.sin(u)*b[:, None]
    v = p[:, None] + ring*np.asarray(r).reshape(-1, 1, 1)
    if not closed:
        v = np.concatenate(([np.tile(p[0], (sides+1, 1))], v, [np.tile(p[-1], (sides+1, 1))]))
    grid(v, c, mat)


def oval(center, size, c, mat='paint', n=16, tilt=0):
    v, a = np.meshgrid(np.linspace(-pi/2, pi/2, n//2+1), np.linspace(0, tau, n+1), indexing='ij')
    p = np.stack([np.cos(a)*np.cos(v), np.sin(a)*np.cos(v), np.sin(v)], 2)*size
    if tilt:
        p = p @ [[cos(tilt), 0, -sin(tilt)], [0, 1, 0], [sin(tilt), 0, cos(tilt)]]
    grid(p+center, c, mat)


def lathe(x, y, profile, c, mat='paint', n=32):
    a = np.linspace(0, tau, n+1)
    r, z = np.array(profile).T[:, :, None]
    grid(np.stack(np.broadcast_arrays(x+r*np.cos(a), y+r*np.sin(a), z), -1), c, mat)


def arc(x, y, z, r, a=0, b=tau, n=128):
    return [(x+r*cos(t), y+r*sin(t), z) for t in np.linspace(a, b, n+1)]


def hoop(x, y, z, radius, width, c, mat='metal', a=0, b=tau, n=96):
    pipe([(x+radius*cos(t), y, z+radius*sin(t)) for t in np.linspace(a,b,n+1)],
         width, c, mat, 8, True)


def panel(xz, y, depth, c, mat='paint', trim=None):
    poly = shapely.Polygon(xz).buffer(0)
    faces = shapely.constrained_delaunay_triangles(poly)
    pts = shapely.get_coordinates(faces).reshape(-1, 4, 2)[:, :3, :].reshape(-1, 2)
    front = np.insert(pts, 1, y, axis=1)
    triangles = np.arange(len(pts)).reshape(-1, 3)
    add(front, triangles[:, ::-1], c, mat)
    if depth:
        add(front+[0, depth, 0], triangles, c, mat)
        rim = np.insert(np.array([*xz, xz[0]]), 1, y, axis=1)
        grid(np.array([rim, rim+[0, depth, 0]]), c, mat)
        if trim:
            pipe(rim, *trim, 'metal', closed=True)


def box(x, y, z, w, d, h, c, mat='paint'):
    panel([(x-w/2,z-h/2), (x+w/2,z-h/2), (x+w/2,z+h/2), (x-w/2,z+h/2)], y-d/2,d,c,mat)


def inlay():
    # Draw in the plane of the court. 500 units from centre to outer ring.
    # The entire quadrant repeats, including the offset leaf and its spur.
    svg = ['''<svg xmlns="http://www.w3.org/2000/svg" width="4096" height="4096"
        viewBox="-527.5 -527.5 1875 1875">
        <rect x="-528" y="-528" width="1876" height="1876" fill="#bab4fa"/>
        <g fill="#996891" stroke="#edb6bc" stroke-width="1.45"
           stroke-linejoin="round" stroke-linecap="round">''']
    # One closed outline across the axes. Rotate the control points rather
    # than rasterising separate sectors and trying to cover their seams.
    quadrant = [
        ('Q',383,102,353,114), ('L',353,142),
        ('C',332,154,328,177,327,219), ('Q',288,181,250,171),
        ('L',248,189), ('Q',206,179,156,191), ('Q',151,248,176,293),
        ('Q',156,300,145,320), ('Q',151,330,161,338), ('Q',150,341,142,353),
        ('L',114,353), ('Q',102,383,126,410)
    ]
    outline = ['M410 126']
    for k in range(4):
        for cmd,*coords in quadrant:
            p = np.array(coords).reshape(-1,2)
            for _ in range(k):
                p = np.column_stack((p[:,1],820-p[:,0]))
            outline.append(cmd+' '.join(map(str,p.ravel())))
    svg.append('<path d="'+' '.join(outline)+' Z"/>')
    # Four softly rounded, separated spear points and their forked sockets.
    finial = '''M404 25 Q391 51 380 92 C382 109 406 110 409 100
        Q411 36 404 25 Z M397 39 Q384 55 358 73
        C333 93 362 119 378 94 Z'''
    socket = '''M353 140 C352 174 372 185 389 193
        Q410 167 431 193 C448 185 468 174 467 140
        M388 193 Q410 181 432 193 M393 192 Q400 195 400 201
        Q410 197 420 201 Q420 195 427 192'''
    # Work in the local frame of each emblem so that both ear lobes
    # meet the crescent at the same height even on the diagonal leaves.
    def rabbit(x,y,diagonal):
        angle = -45 if diagonal else 180
        ear = ('M10 -37.3 C16 -42 21 -64 14 -67 C9 -70 .6 -55 .6 -40.2'
               if diagonal else
               'M8.3 -38.2 C13 -43 16 -60 11 -63 C7 -65 .6 -53 .6 -40.2')
        paw = ' M21.5 9.7 Q26.1 18.3 22.5 27 Q17.5 24 14 19' if diagonal else ''
        pair = ''.join(f'<path transform="scale({s} 1)" d="{ear}{paw}"/>' for s in (-1,1))
        return f'''<g transform="translate({x} {y}) rotate({angle})">
            <circle r="23.6"/>
            <path d="M-19 -23 Q0 -35 19 -23 C18 -33 9 -40 0 -40 C-9 -40 -18 -33 -19 -23 Z"/>
            {pair}</g>'''

    blade = '''M358 281 Q349 251 327 219 M176 293
        C201 332 256 362 302 395 M151 346 Q157 341 161 338
        M271 189 C277 197 274 207 269 215 Q265 228 277 226
        Q294 247 319 265 L355 278 Q310 243 286 215
        Q281 193 271 189 Z
        M276 276 C317 265 357 275 397 301 M274 276 Q272 295 252 302
        M251 306 Q248 319 251 337 Q265 370 300 392
        M261 317 Q290 341 307 369 L304 376 Z
        M298 352 Q305 344 296 330 Q310 331 303 310
        Q330 330 309 360'''
    for i in range(4):
        svg.append(f'<g transform="rotate({90*i} 410 410)">')
        for sign in (1,-1):
            svg.append(f'<g transform="translate({410-410*sign} 0) scale({sign} 1)">')
            svg.append(f'<path d="{finial}" stroke-width="2.6"/>')
            svg.append('''<path d="M357 124 C370 142 401 117 401 159
                C402 164 406 164 406 157 L406 123" fill="none"/></g>''')
        svg.append(f'''<g fill="none" stroke="#ffdbcb">
            <path d="{socket}"/>{rabbit(410,232,False)}
            <path d="{blade}"/>{rabbit(238,268,True)}
            <path stroke="#edb6bc" d="M161 338 Q169 333 176 332"/>
            </g></g>''')
    svg.append('''<g transform="translate(410 410)"><circle r="107" fill="#bcb6fc"/>
       <circle r="99" fill="none" stroke="#895b82" stroke-width="2"/>''')
    # Paint the continuous highlight last so that the next spoke's
    # undercoat cannot clip the previous one at the six junctions.
    for tint, width in [('#8c668d',2.1),('#ffdcbd',.83)]:
        for i in range(6):
            svg.append(f'''<path transform="rotate({60*i})" fill="none" stroke="{tint}"
                stroke-width="{width}" d="M0 -99 L0 -45 Q14.434 -25 38.9711 -22.5"/>''')
    svg.append('</g></g></svg>')
    with pymupdf.open(stream=''.join(svg).encode(), filetype='svg') as doc:
        return doc[0].get_pixmap().tobytes('png')


def disc(r, z, c, mat, n=192):
    a = np.linspace(0, tau, n, endpoint=False)
    xy = np.vstack(([0, 0], np.stack((np.cos(a), np.sin(a)), 1)))
    f = [[0, i+1, (i+1)%n+1] for i in range(n)]
    add(np.column_stack((xy*r, np.full(n+1, z))), f, c, mat, xy*[.5, -.5]+.5)


def lamp(x, y, z, s=1):
    def turn(profile, col, m='metal', n=8):
        lathe(x,y,[(r*s,z+h*s) for r,h in profile],col,m,n)
    turn([(0,0),(.085,.052),(.119,.103),(.119,.126),(.148,.143),(.148,.16),(0,.16)],'864b68')
    turn([(.13,.152),(.13,.41)],'ffdeef','lamp')
    turn([(0,.41),(.186,.407),(.218,.43),(.128,.46),(.06,.51),(.025,.556),(0,.556)],'af6875')
    turn([(.179,.414),(.213,.429),(.185,.437)],'f4b996')
    for k in range(8):
        a = k*pi/4
        pipe([(x+.133*s*cos(a),y+.133*s*sin(a),z+h*s) for h in [.15,.415]],.012*s,'986778','metal',5)
    oval((x,y,z+.565*s),(.042*s,)*3,'c68480','metal',10)


def court():
    global part
    part = 'Mirror'
    disc(19, -.045, '898dec', 'pond')
    lathe(0,0,[(5.94,-.48),(6,-.18),(6,0),(5.97,.012)],'976589','metal',192)
    for r, h, w, col in [(5.98,.012,.017,'f9cab8'),(.676,.012,.012,gold),(.647,.012,.009,pink)]:
        pipe(arc(0,0,h,r,n=256),w,col,'metal',8,True)

    # The main floor and the smaller lobes are separate enamel shelves.
    # Preserve the original plan UV on all three levels of the recess.
    def band(theta, inner, outer, z):
        r = np.stack([np.broadcast_to(r,theta.shape) for r in (inner,outer)])
        x,y = r*np.sin(theta),r*np.cos(theta)
        points = np.stack((x,y,np.full_like(x,z)),axis=-1)
        grid(points,'ffffff','enamel',np.stack((.5+x/12,.5-y/12),axis=-1).reshape(-1,2))

    def edging(theta, radius, profile, offset=(0,0)):
        rows = [np.column_stack((offset[0]+(radius+dr)*np.sin(theta),
                                 offset[1]+(radius+dr)*np.cos(theta),
                                 np.full_like(theta,h))) for dr,h,_ in profile]
        shades = np.array([color(c) for _,_,c in profile])[:,None,:]
        grid(np.array(rows),np.broadcast_to(shades,np.shape(rows)),'silk')

    # The narrow outside lip is barely proud of the floor. Its deeper
    # inside wall closes the recess and covers the tips of both tiers.
    bottom, middle = -.023,-.0145
    band(np.linspace(0,tau,193),3.185,6,0)
    band(np.linspace(0,tau,577),2.76,3.15,bottom)
    edging(np.linspace(0,tau,1153),0,[
        (3.118,bottom-.001,'573152'),(3.118,.001,'77405c'),
        (3.120,.005,'b37387'),(3.123,.007,'e89fac'),
        (3.151,.007,'d592aa'),(3.153,.005,'ab687f'),
        (3.155,.001,'763959'),(3.157,.001,'733b5d'),
        (3.158,.001,'b1aef5'),(3.172,.001,'b6b2f9'),
        (3.173,.001,'7e405d'),(3.175,.001,'703959'),
        (3.177,.005,'aa657c'),(3.180,.007,'dc99b0'),
        (3.203,.007,'d594ae'),(3.206,.005,'bb798e'),
        (3.208,.003,'814663'),(3.208,-.002,'653856')])

    # Ease just the crest where it meets the rim. Leave the two sides
    # tangent to the original curve and the bottom of the valley sharp.
    def rounded(d, span):
        s = np.minimum(1,d/span)
        return d*s*(2-s)

    # A rivet on the axis of each tall lobe. The sides run inwards to
    # a sharp valley halfway between rivets. The vertical face is on the
    # outside only, with the rolled top flush against the central floor.
    count = 18
    step = tau/count
    u = np.linspace(0,count,count*64+1)
    theta = u*step
    t = 1-rounded(1-abs(2*(u%1)-1),.17)
    radius = 2.804+.317*t*(1.36-.36*t)
    band(theta,0,radius-.010,0)
    edging(theta,radius,[(-.010,0,'c880a0'),(-.007,.002,'e39eaf'),
                         (.006,.002,'dc95ac'),(.010,0,'ac647f'),
                         (.010,-.003,'844760'),(.010,middle,'663551'),
                         (.010,bottom,'533150')])

    # Each short lobe starts behind two adjacent shoulders, on the
    # valley axis. Both feet continue under the upper surface and the
    # rounded crown runs under the unbroken inner wall of the double rim.
    u = np.linspace(-1,1,41)
    r = 3.119-.135*rounded(np.abs(u),.32)-.019*u*u
    for k in range(count):
        a = k*step
        theta = a+step*(.5+.28*u)
        band(theta,2.775,r-.008,middle)
        edging(theta,r,[(-.008,middle,'c286a1'),(-.005,middle+.0015,'d793ac'),
                        (.005,middle+.0015,'d18fa9'),(.008,middle,'ab6989'),
                        (.008,bottom,'733954')])
        edging(np.linspace(0,tau,33),0,[
            (0,.006,'e9a6b5'),(.021,.006,'d48ca5'),(.024,.005,'e59aad'),
            (.026,.003,'aa5875'),(.026,.0003,'703052'),(.026,-.001,'5d3053')],
            offset=(2.826*sin(a),2.826*cos(a)))

    part = 'Promenades'
    for k in range(4):
        a = k*pi/2
        def radial(r, w, h):
            return [sin(a)*r+cos(a)*w,cos(a)*r-sin(a)*w,h]
        for sign in (-1,1):
            path = [radial(r,sign*w,(.018 if r<18 else .106)) for r,w in [(5.86,1.23),(6.26,.87),(6.86,.68),(7.6,.64),(17.6,.64),(18.3,.78),(19.25,1.16)]]
            path = np.array(path)
            grid(np.array([path, [radial(r,0,.018 if r<18 else .106) for r in [5.86,6.26,6.86,7.6,17.6,18.3,19.25]]]), '8884dd','silk')
            pipe(path,.047,'edaaa3','metal')
            x,y,z = path[2]
            lathe(x,y,[(.093,.019),(.116,.063),(.079,.087),(0,.087)],gold,'metal',12)
            theta = pi/2-a
            angle = theta+sign*(.363 if k in (0,2) else .244)
            x,y,_ = arc(0,0,0,5.99,angle,angle,1)[0]
            pipe([(x,y,-.1),(x,y,.39)],.018,gold,'metal')
            lamp(x,y,.34,.91)
        for i in range(2):
            start = a+.19+i*.61
            end = start+.557
            pipe(arc(0,0,.211,6.04,start,end,28),.024,'ac6475','metal')
            for t in np.linspace(start+.042,end-.042,3):
                x,y = 6.04*cos(t),6.04*sin(t)
                pipe([(x,y,-.125),(x,y,.218)],.037,'975779','metal',8)
    part = 'Perimeter'
    # The lower apron receives tree roots outside the pool. Close the
    # undersides as well, since the viewer allows unrestricted movement.
    lathe(0,0,[(0,-.91),(18.8,-.91),(18.86,-.48),(28,-.48),(28.1,-.66),(27,-1.08),(0,-1.08)],'7362ae','paint',256)
    for r in (19.76,27.88):
        pipe(arc(0,0,-.44,r,n=240),.054,gold,'metal',8,True)
    lathe(0,0,[(18.7,-.45),(18.7,-.035),(18.74,.1),(19.65,.1),(19.65,-.48),(18.7,-.45)],'954e73','metal',256)
    lathe(0,0,[(18.674,-.042),(18.674,.081)],'70fafd','radiant',256)
    pipe(arc(0,0,.088,18.73,n=256),.035,'e6acb4','metal',8,True)
    for k in range(64):
        a = tau*k/64
        if k not in (14,15,17,18):
            oval((18.78*cos(a),18.78*sin(a),.094),(.14,.14,.072),'cf8d87','metal',10)
        if k%8==4 and k not in (12,20):
            lamp(19*cos(a),19*sin(a),.1,1.2)
    lathe(0,-20.9,[(2.2,-.44),(2.67,-.12),(2.7,.09),(0,.09)],blue,'paint',80)
    pipe(arc(0,-20.9,.106,2.68),.048,gold,'metal',8,True)


def side_roof(side):
    # Arc length along the pool. The pan tiles drop into shallow troughs
    # between three overlapping rows of raised barrel tiles.
    count = 30
    start = .237
    pitch = .0325
    def point(t,u=0,h=0):
        a = start+pitch*t
        r = 18.93+2.13*u
        z = 1.285+2.29*np.maximum(1-t/16,0)**1.51+1.20*np.maximum((t-19)/11,0)**2.4
        # Lower the buried end of the ridge beneath the open curl.
        z -= .86*max(1-t/2.73,0)**1.16*max(u,0)**2.35
        return np.array([side*r*sin(a),r*cos(a),z+1.87*u+.165*u*u+h])
    def beam(u,z,w,d,c):
        rows = np.array([[point(t,u+du,z+dz) for t in np.linspace(0,count,121)]
                         for du,dz in [(-w,-d),(-w,d),(w,d),(w,-d),(-w,-d)]])
        for i in range(4):
            grid(rows[i:i+2],c,reverse=side<0)
        for i in (0,-1):
            add(rows[:4,i],[[0,1,2],[0,2,3]],c)
    beam(.49,-.249,.51,.075,'554795')
    beam(.212,-.52,.04,.09,'594695')
    beam(.51,-.53,.058,.116,'7058b4')
    beam(.015,-.135,.051,.064,'904459')
    beam(.013,-.408,.03,.061,'6651ad')
    pipe([point(t,-.037,-.028) for t in np.linspace(0,count,141)],.015,'e8acac','metal')
    beam(1.057,.068,.063,.135,'7552c3')
    beam(1.049,.201,.057,.031,'7652c0')
    for j in range(3):
        u0 = j/3
        pan = np.array([[point(t,u,-.019+.018*np.cos(t*tau)-.073*(u-u0)) for t in np.linspace(0,count,count*10+1)]
                         for u in np.linspace(u0,u0+.33334,5)])
        grid(pan,'6966b8','tile',reverse=side<0)
        # Lapped lower edges follow the concavity of each pan.
        lip = pan[0]
        grid(np.stack((lip-[0,0,.031 if j else .175],lip)),'564c9b',reverse=side<0)
        if j:
            pipe(lip,.006,'51488a','silk',6)
    for k in range(count+1):
        a = start+k*pitch
        out = np.array([side*sin(a),cos(a),0])
        across = np.array([side*cos(a),-sin(a),0])
        for j in range(3):
            tubes = []
            for du,r in [(-.015,.089),(-.009,.107),(.014,.106),(.316,.093),(.329,.092)]:
                u = j/3+du
                v = np.linspace(0,pi,15)[:,None]
                tubes.append(point(k,u,-.008)+r*(np.cos(v)*across+np.sin(v)*([0,0,1]-.68*out)))
            grid(np.array(tubes),'7773c6','tile',reverse=side>0)
        p = point(k,-.032,-.082)
        pipe([p+.092*out,p-.072*out],.135,'944c60','metal',18)
        q = np.linspace(0,tau,23)[:,None]
        pipe(p-.077*out+.095*(np.cos(q)*across+np.sin(q)*[0,0,1]),.009,'ce8780','metal',7,True)
        oval(p-.082*out,(.029,.025,.03),'cf877f','metal',10)
        for d in [-.24,.24]:
            if 0<k+d<count:
                pipe([point(k+d,u,-.339) for u in np.linspace(-.019,1,6)],.083,'504177','paint',4)
    for t in (0,count):
        p = [point(t,u,-.06) for u in np.linspace(0,1,24)]
        pipe(p,.139,'6953b4')
    # Solid openwork finial, with a hooked end over the inner gable.
    def slab(path,y,depth,c,trim=None):
        panel([(side*x,z) for x,z in path],y,depth,c,trim=trim)
    outline = curve([(4.15,3.39),(4.19,4.08),(4.43,4.83),(4.66,5.01),
                     (5.36,5.29),(5.61,5.46),(5.51,5.61),(5.32,5.48),(5.26,5.39),
                     (5.13,5.44),(5.18,5.63),(5.63,6.02),(6.35,6.38),(7.18,6.59),
                     (7.69,6.61),(7.83,6.47),(7.78,6.26),(7.62,6.26),(7.53,6.39),
                     (6.88,6.32),(6.16,6.08),(6.39,6.05),(6.48,5.98),(6.16,5.94),
                     (5.96,5.77),(5.97,5.48),(6.29,5.32),(6.79,5.37)],145)
    slab([*outline,(6.91,4.57),(4.87,3.33)],19.64,.61,'7254bc')
    slab([(3.86,3.27),(4.34,3.79),(5.57,3.12),(5.78,2.53),
          (6.13,2.41),(6.27,2.12),(4.83,2.17),(4.33,2.42)],19.96,.55,'6655ac')
    slab([(4.96,7.15),(5.95,7.39),(5.93,6.84),(5.16,6.53),(5.06,6.56)],19.74,1.18,'6656ad')
    slab([(3.73,3.16),(4.11,4.35),(4.45,4.87),(5.14,4.64),(5.15,3.29),(4.51,2.85),(4.02,2.76)],19.54,.53,'6750b1')
    # Graduated arch under the lantern rail, connecting the gate to the
    # first of the curled feet. Solid beams keep the side elevation intact.
    first = 8.46
    def stringer(curve_points,w,d,col):
        p = np.array(curve_points)
        dirs = unit(np.cross(np.gradient(p,axis=0),[0,0,1]))
        sections = np.stack([p+dirs*a+[0,0,b] for a,b in [(-w,-d),(-w,d),(w,d),(w,-d),(-w,-d)]])
        for j in range(4):
            grid(sections[j:j+2],col,reverse=side>0)
        for i in (0,-1):
            add(sections[:4,i],[[0,1,2],[0,2,3]],col)
    for u in (.18,.8):
        span = curve([[4.71*side,20.08,2.11],[5.58*side,19.82,2.27],
                      [6.68*side,18.53,1.89],[7.96*side,17.9,1.21],point(first,u,.39-point(first,u)[2])],60)
        span[:,1] += u*(1-np.linspace(0,1,len(span)))*.64
        stringer(span,.12,.157,'7059b2')
    stringer([point(t,.38,.156-point(t,.38)[2]) for t in np.linspace(first-.4,count,101)],.18,.103,'6852ad')
    for t in (first,17,26,count):
        base = point(t,.26)
        a = start+t*pitch
        axis = np.array([side*cos(a),-sin(a),0])
        outward = np.array([side*sin(a),cos(a),0])
        # Swept bracket with a pierced spiral beneath the eaves.
        path = curve([(.13,.076),(-.28,.27),(-.53,.58),(-.49,.84),(-.20,1.03),
                      (.14,1.04),(.32,.89),(.3,.71),(.16,.62),(.06,.68)],48)
        # Keep the brass bead and the support below the tile bed.
        support = [base+axis*d*1.31+[0,0,z*(base[2]-.706)-base[2]] for d,z in path]
        stringer(support,.18,.161,'7359b5')
        for shift in (-.1,.1):
            pipe(np.array(support)+shift*outward,.17,'7359b5')
        pipe(np.array(support)-outward*.275,.012,'c18894','metal')
        p = base-.2*outward
        oval((p[0],p[1],.154),(.32,.24,.213),'6154a1')
        q = np.linspace(.0,pi,33)[:,None]
        pipe([p[0],p[1],.129]+.31*np.cos(q)*axis+.197*np.sin(q)*[0,0,1]-.174*outward,.036,'995974','metal')
    for t in ((0 if side<0 else 1),first-.65,17,26,count):
        hook = point(t,-.094,-.26)
        pipe([point(t,0,-.18),hook,hook-[0,0,.21]],.019,gold,'metal')
        lamp(hook[0],hook[1],hook[2]-.645,.94)
        pipe([hook-[0,0,.657],hook-[0,0,.94]],.011,'ab7089')


def roof(count,side):
    def point(t,u,h=0):
        x = 10.24*t
        y = 18.56+.54*t*t
        z = 7.716+.21*t*t+1.31*t**5+1.352*np.exp(-(x/1.435)**3.5)
        return np.array([side*x,y+u*2.59,z+max(u,0)**1.51*(1.073+.167*np.exp(-(x/2.56)**4))+h])
    def rail(u,h,r,c,mat='paint'):
        pipe([point(t,u,h) for t in np.linspace(0,1,100)],r,c,mat,12)
    # Share the first and last samples of each tile row with its riser.
    # Free-standing seam pipes intersected the slope at grazing angles.
    ts = np.linspace(0,1,179)
    for row in range(4):
        u = np.linspace(row/4,(row+1)/4,8)
        body = np.array([[point(t,v,-.072+(v-u[0])*.175) for t in ts] for v in u])
        grid(body,'736ec5','glaze',reverse=side<0)
        edge = np.array([body[0]+[0,0,.04375 if row else -.123],body[0]])
        grid(edge,'5a509a','silk')
    rail(0,-.148,.109,'914864','metal')
    rail(-.035,-.088,.013,'ffc6b2','metal')
    rail(1,.046,.135,'7054ae')
    rail(1,.143,.051,'6957ba')
    rail(.075,-.32,.129,ink)
    rail(.66,-.48,.142,blue)
    # Leave the middle of the arch clear between the first pair of end caps.
    for t in (.355+np.arange(count)*(10.24-.355)/(count-1))/10.24:
        pipe([point(t,u,-.252) for u in np.linspace(.015,1,8)],.102,ink,'paint',6)
        for j in range(4):
            pipe([point(t,u,.008) for u in np.linspace(j/4,(j+1)/4,4)], [.117,.108,.098,.098], '8d84d7','tile',10)
        p = point(t,-.019,-.077)
        pipe([p,p+[0,-.125,0]],.148,'95465e','metal',24)
        hoop(p[0],p[1]-.132,p[2],.116,.008,'bd7481',n=24)
        oval(p+[0,-.137,0],(.066,.016,.066),'a25363','metal',18)
    underside = np.array([[point(t,u,-.195) for t in ts] for u in np.linspace(0,1,21)])
    grid(underside,'60529e',reverse=side>0)
    edge = [point(1,u,.088) for u in np.linspace(0,1,16)]
    pipe(edge,.146,'7656b8')
    pipe(curve([edge[-1],edge[-1]+[.29*side,0,.21],edge[-1]+[.28*side,0,.59]]),.131,blue)
    p = point(1,.03,-.26)
    pipe([p,p-[0,0,.58]],.022,gold,'metal')
    lamp(p[0],p[1],p[2]-1.372,1.53)
    pipe([p-[0,0,1.372],p-[0,0,2.05]],.013,'be6885')



def roof_rabbit(x,y,z,s):
    # Small seated silhouettes seen from behind. Both look out over the ridge.
    def piece(p, dims, lean=0, ear=False):
        a,v = np.meshgrid(np.linspace(0,tau,41),np.linspace(-pi/2,pi/2,25))
        X,Y,H = np.cos(a)*np.cos(v),np.sin(a)*np.cos(v),np.sin(v)
        local = np.stack([X*(1+.12*H if ear else 1),Y,H],2)*dims
        local = local @ [[cos(lean),0,-sin(lean)],[0,1,0],[sin(lean),0,cos(lean)]]
        points = (local+p)*s+[x,y,z]
        rgb = color('936ad0') + H[...,None]*[9,11,12] + X[...,None]*[10,10,15]
        rgb += np.clip(-.82*X+.34*H+.24,0,1)[...,None]**4*[42,40,20]
        grid(points,rgb,'silk')
    piece((.037,.01,.218),(.201,.185,.246),-.17)
    piece((0,0,.583),(.283,.244,.251))
    for k in (-1,1):
        piece((k*.121,.025,1.036),(.108,.09,.277),k*.155-.05,True)
        piece((k*.13,-.025,.087),(.133,.106,.116))
    piece((.121,-.149,.19),(.074,.085,.077))


def crest():
    # Vary the rolled inset across the height. A single closed profile per
    # side gives the inside edge real depth when the camera passes behind it.
    from scipy.interpolate import PchipInterpolator
    profile = [(10.54,1.24,1.24),(10.61,.76,1.84),(10.74,.48,2.53),
               (10.95,.355,2.94),(11.24,.46,3.17),(11.85,1.17,3.40),
               (12.50,1.52,3.49),(13.10,1.645,3.49),(13.9,1.63,3.37),
               (14.77,1.54,3.12),(15.8,1.29,2.67),(16.55,1.07,2.19),
               (17.16,.87,1.63),(17.53,.81,1.17),(17.61,.935,.935)]
    h,lo,hi = np.array(profile).T
    z = h[0]+(h[-1]-h[0])*(.5-.5*np.cos(np.linspace(0,pi,207)))
    left,right = (PchipInterpolator(h,k)(z) for k in (lo,hi))
    # A broad face, a dark turned lip on the inside and a thin outer edge.
    u = np.r_[np.linspace(0,1,67),np.linspace(1,0,19)]
    U,Z = np.meshgrid(u,z)
    w = (right-left)[:,None]
    X = left[:,None]+U*w
    # Taper the inner bevel without letting it wrap onto the lower face.
    inside = np.clip(1-U/np.minimum(.32/np.maximum(.001,w),.29),0,1)
    outside = np.clip(1-(1-U)/np.minimum(.082/np.maximum(.001,w),.19),0,1)
    roll = np.maximum(inside,outside)
    end = np.clip(np.minimum(Z-h[0],h[-1]-Z)/.292,0,1)
    depth = (.32*(1-roll**2)+.06*np.sin(pi*U))*np.sqrt(end*(2-end))
    depth[:,67:] *= -1
    Y = 20.26-depth
    base = color('7463e4') + np.clip((Z-12)/4,0,1)[...,None]*[0,13,10]
    base += np.exp(-((Z-10.63)/.41)**2-((X-.93)/1.16)**2)[...,None]*[29,26,13]
    # Faint swept marks in the upper glaze.
    swirl = np.hypot((X-1.73+.35*(Z-15.64))/.96,(Z-15.77)/1.91)
    mark = np.exp(-((swirl-.76)/.155)**2)+.85*np.exp(-((swirl-.42)/.143)**2)
    mark += np.exp(-((X-3.12+.25*(Z-14.01))/.158)**2-((Z-14.01)/.41)**2)
    base += mark[...,None]*[16,20,9]
    ink = color('4f3887')+np.clip((Z-12)/3,0,1)[...,None]*[8,23,45]
    k = (np.clip(roll*5,0,1)*(.26+.74*end))[...,None]
    tint = base*(1-k)+ink*k
    for sign in (-1,1):
        grid(np.stack([X*sign,Y,Z+.075],2),tint,'silk',reverse=sign<0)
    # The flared cap is supported by a narrow luminous collar on a saddle.
    lathe(0,20.26,[(0,10.003),(.55,10.003),(.566,10.278),(0,10.337)],'ffdcff','lamp',72)
    lathe(0,20.26,[(.54,10.262),(.89,10.319),(.945,10.351),(.928,10.485),(.84,10.527),
                   (.51,10.624),(.424,10.732),(.32,10.985),(.20,11.105),(0,11.193)],'6650b0','paint',80)
    for side in (-1,1):
        route = [(0,10.035),(.71,10.04),(1.06,10.11),(1.27,10.301),(1.429,10.304),
                 (1.527,10.043),(1.372,9.987),(1.55,9.53),(1.456,9.48),(1.16,9.696),(0,9.63)]
        panel([(side*x,h) for x,h in route],19.55,1.80,'6453b6','silk')
        pipe([(side*x,19.534,h) for x,h in curve([(0,9.87),(.74,9.88),(1.16,9.923)],33)],.022,'503d95')
    # Recess the lantern behind the eave. A violet graduated niche replaces
    # the freestanding brass ring. The overhanging tiles occlude its upper lip.
    panel([(-1.53,6.96),(-1.53,7.81),(-.78,8.765),(.78,8.765),(1.53,7.81),(1.53,6.96)],
          19.46,1.36,'6553b1','silk')
    box(0,19.88,7.132,2.88,1.28,.365,'6654a9')
    box(0,19.94,6.954,2.77,1.23,.057,'483782')
    for s in (-1,1):
        pipe([(s*x,19.427,h) for x,h in [(.75,8.69),(1.38,7.86),(1.21,7.367),(.92,7.367),(.623,7.54)]],
             .018,'987bd7','silk')
    oval((0,19.127,8.111),(.767,.337,.69),'fff0fb','opal',80)
    # A short return beneath the peak clips the top of the luminous lens.
    panel([(-.967,8.491),(-.556,8.666),(.556,8.666),(.967,8.491),
           (.541,8.859),(-.541,8.859)],18.664,.508,'6c56ab','silk')
    # Local spill, graded in radius on the two lamp surfaces, so moving the
    # camera cannot drag a halo across the door or the foreground.
    for y,z,r,stretch in [(18.34,7.93,1.96,.933),(19.37,10.143,.927,.331)]:
        a = np.linspace(0,tau,113)
        rads = np.linspace(0,1,74)[:,None]
        u,v = rads*np.cos(a),rads*np.sin(a)
        grid(np.stack([r*u,y+.09*rads**2+0*u,z+r*stretch*v],2),'ff9dfd','lanternGlow',
             np.stack([u,v],2).reshape(-1,2)*.5+.5)



def stair_cheek(side):
    # Continuous from the nosing of the bottom tread to the top landing.
    # Each horizontal section has a rounded front and a straight inner
    # return that seats against the steps. The hares can be hidden separately.
    rows = []
    for h,x,w in curve([(.07,2.51,3.36),(.13,2.07,3.36),(.29,1.83,3.24),
                        (.53,1.674,3.17),(.83,1.615,3.18),(1.1,1.69,3.21),
                        (1.31,1.81,3.32),(1.5,1.95,3.36),(1.61,2.15,3.36)],52):
        y = 18.54+1.48*(h/1.61)**1.61
        rear = max(y+.34,18.83+1.17*(h-.21))
        rows.append([(side*p,q,h) for p,q in [
            (w,y+.14),(x+.25,y+.02),(x+.083,y),(x+.018,y+.02),(x,y+.09),
            (1.803,rear),(1.803,20.95),(w,20.95),(w,y+.14)]])
    wall = np.array(rows)
    tint = np.array([color(c) for c in ['5546a6','6258c2','756ccc','8075ca','7566c5',
                                         '6052aa','574699','614fa2','5546a6']])
    grid(wall,np.broadcast_to(tint,wall.shape),'silk',reverse=side>0)
    for row in (wall[0],wall[-1]):
        top = np.vstack((row,[(side*2.65,20.49,row[0,2])]))
        add(top,[[9,i,i+1] for i in range(8)],'6654b5','silk')
    pipe(wall[:,3]+[0,-.007,0],.014,'d4a3c4','metal',8)
    box(side*2.62,19.49,.069,1.62,2.31,.133,'53469b')


def gate_guardian(side):
    # Separate from the paired miniature roof ornaments. The archway forms
    # have a continuous outer mantle with an upswept hollow hem. Work in a
    # local frame 292 units high, with +U facing away from the stairs.
    scale = .00945
    base = np.array([side*2.57,18.49,.122])
    axes = scale*np.array([side,1,1])
    def world(p):
        return base + np.asarray(p)*axes

    lathe(base[0],base[1],[(0,.012),(.728,.012),(.779,.102),(.756,.145),(0,.145)],'6258aa','paint',64)

    # Non-circular, leaning cross-sections. Offset the hem across the
    # width of each section so that the two points sweep in opposite arcs.
    profile = [(0,29,40,16,0),(20,21,47,24,-1),(48,12,51,31,-2),
               (82,5,49,36,-3),(113,1,43,36,-3),(141,0,40,35,-2),
               (155,0,37.3,34.5,-1.3),(170,0,36.42,34.05,-.6),
               (185,0,36.2,33.9,0),(197,0,36,33.47,.4),
               (207,0,35.5,32.42,.75),(214,0,34.55,31.05,1),
               (221,0,32.85,29.14,1.22),(229,0,28.55,24.86,1.63),
               (235,0,20.75,18.9,1.85),(239,0,11.2,10.4,2),(240.7,0,0,0,2)]
    # The broad dome rounds into nearly parallel sides. Keep most of the
    # flare below the neck, where the hands meet the shoulders.
    shell = CubicSpline(np.arange(len(profile)),profile)
    levels = np.r_[np.linspace(0,9,70,endpoint=False),np.linspace(9,16,106)]
    back = np.linspace(0,pi,57)[:-1]
    angles = np.r_[back,np.linspace(pi,tau,129)]
    u,v = np.cos(angles), np.sin(angles)
    rows, colors = [],[]
    for h,x,rx,ry,b in shell(levels):
        z = 14+h*.944 + (23*(1-u*u)+7*u+5*(v+1))*np.exp(-max(h,0)/42)*np.clip((230-h)/50,0,1)
        X = x+rx*u
        # The muzzle grows out of the same surface. Its upper edge blends
        # into the brow, the lower edge rolls back into the throat.
        dz = z-213.65
        radius = np.hypot(X/16.3,dz/(11.1+.22*np.maximum(dz,0)))
        underside = np.clip(.5-dz/15,0,1)
        pad = np.exp(-1.84*radius**(2.65+1.63*underside))*np.clip(-v*2,0,1)
        Y = b+ry*v-5.05*pad
        rows.append(np.column_stack((X,Y,z)))
        wash = np.clip((z-23)/126,0,1)[:,None]
        tint = color('fbb9f1')*(1-wash)+color('be91f2')*wash
        light = (.09+.91*np.clip((z-187)/58,0,1)**2)[:,None]
        tint += light*[36,43,16]
        tint += (u*u)[:,None]*[18,15,4]
        tint -= (np.exp(-((h-145)/18)**2)*u**6)[:,None]*[78,60,34]
        tint += ((-u*.5+.5)**4+.22*v)[:,None]*[32,33,16]
        tint -= ((np.maximum(v,0)+.09)*.52)[:,None]*[88,102,66]
        tint += np.exp(-((z-229)/12)**2)[:,None]*[12,18,6]
        tint += (np.maximum(-u,0)**3*np.clip((z-152)/32,0,1))[:,None]*[13,15,6]
        tint += (pad*np.clip((dz+3)/7,0,1))[:,None]*[16,17,9]
        # Light enters from the steps. The soft edge is strongest at the
        # outer cheek and tapers away under the centre of the muzzle.
        shade = np.exp(-((radius-.90)/.148)**2)*np.clip((221-z)/10,0,1)*np.maximum(0,-v)
        tint -= (shade*np.clip(.32+.035*X,.13,.84))[:,None]*[27,26,14]
        eye = np.exp(-np.hypot((abs(X)-16.24)/2.84,(z-222.4)/3.85)**2)*np.clip(-v*3,0,1)
        tint -= eye[:,None]*[17,18,10]
        colors.append(tint)
    mantle = np.array(rows)
    # Weld the lighting across the longitudinal seam and smoothly fade
    # the directional wash as the section closes between the two ears.
    tint = np.array(colors)
    cap = np.clip((mantle[:,:,2:3]-230)/11.2,0,1)
    cap = cap*cap*(3-2*cap)
    tint = tint*(1-cap)+color('efd4ff')*cap
    du = np.gradient(mantle,axis=1)
    du[:,0] = du[:,-1] = (mantle[:,1]-mantle[:,-2])*.5
    normals = unit(np.cross(du,np.gradient(mantle,axis=0)))
    normals = unit(normals*(1-cap)+cap*[0,0,1])*[side,1,1]
    faces = grid_faces(*mantle.shape[:2])
    add(world(mantle),faces[:,::-1] if side<0 else faces,tint,'jade',normals=normals.reshape(-1,3))
    # Interpolate depth on the actual front half of each latitude. This
    # seats the eyes and nose on the shell when viewed in profile too.
    def face_depth(x,z):
        face = mantle[:,len(back):]
        ix = np.searchsorted(face[:,0,2],z).clip(1,len(face)-1)
        def at(k):
            return np.array([np.interp(a,face[b,:,0],face[b,:,1])
                             for a,b in zip(x.ravel(),k.ravel())]).reshape(x.shape)
        t = (z-face[ix-1,0,2])/(face[ix,0,2]-face[ix-1,0,2])
        return at(ix-1)*(1-t)+at(ix)*t

    # Rounded triangular tip, with a very shallow dip between the lobes.
    levels = [(-1.95,0,0),(-1.77,.66,.57),(-1.29,1.24,.94),(-.41,2.3,1.24),
              (.46,2.88,1.36),(1.06,2.77,1.16),(1.49,2.19,.62),(1.66,0,0)]
    t = np.linspace(0,tau,57)
    coords,shades = [],[]
    for height,rx,ry in curve(levels,33):
        xx = .95*rx*np.cos(t)
        hx = 219.48+height-.44*np.exp(-(xx/1.15)**2)*np.clip(height,0,1)
        coords.append(np.column_stack([xx,face_depth(xx,hx)+ry*np.sin(t),hx]))
        shades.append(color('a57bca')+np.full((len(t),1),height)*[12,11,5]+np.sin(t)[:,None]*[3,4,1])
    grid(world(np.array(coords)),np.array(shades),'jade',reverse=side<0)
    lining = mantle[0].copy()
    lining[:,:2] = (lining[:,:2]-[29,0])*.88+[29,0]
    lining[:,2] += 4
    grid(world(np.stack([mantle[0],lining,lining*[.08,.08,0]+[28,0,65]])),'a27edf','jade')
    # Eye inlays follow the actual cheek surface, including its pitch.
    # The narrow ceramic rim makes them visible at grazing angles without
    # painting a dark patch over the entire forehead.
    zz = 222.4
    a,vv = np.meshgrid(np.linspace(0,tau,41),np.linspace(-pi/2,pi/2,21))
    u,v = np.cos(np.linspace(0,tau,113)),np.sin(np.linspace(0,tau,113))
    for sign in (-1,1):
        hh = zz+2.99*np.sin(vv)
        xx = sign*(16.24+1.93*np.cos(a)*np.cos(vv)-.14*(hh-zz))
        depth = face_depth(xx,hh)+.94*np.sin(a)*np.cos(vv)
        tint = color('8b69ae')+np.sin(vv)[...,None]*[14,11,8]
        grid(world(np.stack([xx,depth,hh],2)),tint,'silk',reverse=side*sign<0)

        # The inner ear is taller and reflects the light over the steps.
        # The outer one leans outward, with both roots seated behind the brow.
        if sign<0:
            keys = [(14,9,232,2),(18,10,241,5),(24,12,258,8.45),
                    (31,14,276,7.72),(35,15,285,4.2),(36,15,286,0)]
        else:
            keys = [(15,9,231,2),(22,10,241,5.4),(31,11,257,8.65),
                    (40,13,271,7.2),(45,14,278,3.35),(46,14,279,0)]
        path = curve(keys,43)
        offsets = np.stack([u,.76*v,-sign*(.33 if sign<0 else .62)*u],1)
        ear = path[:,None,:3]*[sign,1,1]+path[:,None,3:4]*offsets
        tint = color('dec1fc' if sign<0 else 'bd94ec')+(sign*u)[None,:,None]*[-13,-15,-6]
        tint -= np.maximum(0,v)[None,:,None]*[57,51,33]
        tint = tint+np.clip((ear[:,:,2:3]-238)/44,0,1)*[18,16,8]
        tint += (np.exp(-((sign*u+.51)/.24)**2))[None,:,None]*[22,20,10]
        grid(world(ear),tint,'jade',reverse=side<0)

        # A tapered ellipsoid, tilted outwards from the shoulder. The
        # fingertips face forward while the back joins the mantle.
        beta = np.linspace(-pi/2,pi/2,49)[:,None]
        along = np.sin(beta)
        radius = np.cos(beta)
        sections = np.stack([sign*(39.1+4.5*along+10.85*radius*u),
                             -8-22.4*along+0*v,151.7+1.63*along+14.58*radius*v],2)
        tip = np.clip((along-.25)/.75,0,1)**2
        tint = color('b180d6')+tip[...,None]*[53,52,31]+v[None,:,None]*[19,16,8]*radius[...,None]
        tint += (along[...,None]+.5)*[7,7,2]
        wrist = np.exp(-((along-.59)/.194)**2)
        tint -= wrist[...,None]*[26,21,11]
        if sign>0:
            tint += [8,9,6]
        else:
            tint -= np.clip(1-abs(along-.49),0,1)[...,None]*[22,17,9]
        grid(world(sections),tint,'jade',reverse=side*sign<0)

    # A continuous loop from one hand to the other behind the neck. Width
    # vectors at each knot turn the wide return edge-on at the outer hand.
    # The short broad tail lies in front of the stair cheek, the longer
    # outer tail turns gradually to a fine edge.
    over = [(0,43,199,0,0,6.45),(39,39,202,0,0,6.34),
            (62,26,203,1,0,6.42),(71,10,201,3,2,5.43),
            (70,-3,196,3.65,5,3.71),(63,-11,187,3.65,5.01,1.24),
            (50,-16,176,2.03,6.46,-.4),(43,-18,166,2.23,5.32,.5),
            (48,-20,155,2.18,5.09,.08),(47,-17,143,2,4.14,-1),
            (45,-18,132,3.56,4.1,-.92),(53,-17,116,2.4,4.76,-.6),
            (66,-15,102,.9,4.34,.62),(84,-12,90,.22,4.85,.47),
            (105,-8,82,.12,3.45,.39),(121,-6,80,0,0,.03)]
    inner = [(0,43,199,0,0,6.45),(39,36,192,0,0,6.66),
             (61,26,189,1,0,6.52),(69,10,187,4,1,5.13),
             (69,-5,183,5,2,3.92),(63,-16,175,5.3,.6,4.14),
             (50,-22,170,4.37,.6,5.43),(39,-25.3,162,5.15,.1,3.62),
             (36.94,-26.5,151,3.58,-1.68,.29),(39,-25,141,4.17,-1.1,-1.37),
             (49,-20,134,4.61,-2.4,-2),(65,-16,119,1.05,-5.08,.31),
             (86,-18,105,2.28,-4.1,4.37),(103,-16,94,3.11,.33,5.46),
             (111,-12,88,2.76,2.4,3.24),(114,-10,80,0,0,.03)]
    ribbon = curve(np.vstack([np.array(inner[:0:-1])*[-1,1,1,-1,1,1],over]),369)
    center,span = np.split(ribbon,2,axis=1)
    tangent = unit(np.gradient(center,axis=0))
    normal = unit(np.cross(tangent,span))
    s = np.linspace(-1,1,9)[None,:,None]
    silk = center[:,None,:]+span[:,None,:]*s + normal[:,None,:]*(1-s*s)*np.minimum(np.linalg.norm(span,axis=1)[:,None,None]*.17,1)
    # Turn the fabric over the wrist instead of piercing the hand. In
    # ellipsoid coordinates the contact surface is the unit sphere.
    for sign in (-1,1):
        x,y,z = silk.transpose(2,0,1)
        t = (-8-y)/22.4
        q = np.stack([(sign*x-39.1-4.5*t)/10.85,t,(z-151.7-1.63*t)/14.58],2)
        dist = np.linalg.norm(q,axis=2,keepdims=True)
        q *= 1+np.logaddexp(0,(1.041-dist)*20)/np.maximum(20*dist,.01)
        a,b,c = q.transpose(2,0,1)
        silk[:] = np.stack([sign*(10.85*a+39.1+4.5*b),-8-22.4*b,151.7+1.63*b+14.58*c],2)
    lighting = np.clip(-normal[:,1:2]*.24+normal[:,2:3]*.39,-.3,.6)[:,None,:]
    tint = color('b881e5')+lighting*[63,46,30]+s*s*[12,9,7]
    tint -= np.exp(-((silk[:,:,2:3]-151)/13)**2)*[45,36,19]
    tint += np.clip((135-silk[:,:,2:3])/46,0,1)*[29,16,8]
    grid(world(silk),tint,'ribbon')
    for edge in [0,-1]:
        pipe(world(silk[:,edge]),.00235,'d6a9ed','ribbon',6)


def gate():
    global part
    part = 'Moon gate'
    box(0,20.91,-.29,11,4.7,.66,ink)
    box(0,21.45,.52,6.57,2.9,1.12,'6855a6')
    box(0,21.6,1.485,6.32,1.91,.25,'7964be')
    for i in range(8):
        h = .136+.19*i
        box(0,18.95+i*.236,h,3.65,.25,.216,'7764b3')
        box(0,18.822+i*.236,h+.108,3.64,.023,.022,'c2a5ec','metal')
    # A real aperture with a luminous inner disc and an engraved bezel.
    cy,cz = 20.27,4.21
    a = np.linspace(0,tau,193)
    def bezel(r,y):
        return np.column_stack((r*np.cos(a),np.full_like(a,y),cz+r*np.sin(a)))
    # Recessed purple face with a silver wave border. At 10 and 2 o'clock
    # the band breaks into free-standing cloud scrolls.
    loops = [(2.185,20.27),(2.24,20.21),(2.49,20.21),(2.49,21.32),(2.16,21.32),(2.185,20.27)]
    grid(np.array([bezel(*v) for v in loops]),'654bb0','silk')
    hoop(0,21.34,cz,2.18,.051,gold)
    hoop(0,21.34,cz,2.43,.084,blue)
    def at(t,r,y):
        return np.stack(np.broadcast_arrays(r*np.cos(t),y,cz+r*np.sin(t)),axis=-1)
    # Alternating engraved scallops and a small fan at six o'clock.
    for start,end,count in [(.95,pi-.95,4),(pi-.53,1.5*pi-.135,6),
                            (1.5*pi+.135,tau+.53,6)]:
        angle = np.linspace(start,end,count*72+1)
        wave = np.linspace(0,count*tau,len(angle))
        lip = 1.984+.013*np.cos(wave*2)
        crest_r = 2.085-.075*np.tanh(1.42*np.cos(wave))
        band = np.array([at(angle,r,20.164) for r in (lip,2.055,2.134,2.175)])
        silver = np.array([color(c) for c in ['cbbce6','b7a8dd','c2b1e3','c8b7e6']])
        grid(band,np.broadcast_to(silver[:,None,:],band.shape),'silk')
        for r in [2.18,lip,crest_r-.023,crest_r+.022]:
            pipe(at(angle,r,20.139),.009,'e4d8ef','silk',7)
        pipe(at(angle,crest_r,20.147),.014,'785c9f','silk',7)
        for i in range(count*2+1):
            t = start+(end-start)*i/(2*count)
            for j in range(-2,3):
                if not start<=t+.018*j<=end:
                    continue
                r = (2.151-.002*j*j) if i%2==0 else (2.011+.002*j*j)
                oval(at(t+.018*j,r,20.151),(.011,.009,.018),'9782b7','silk',8)
    pipe(at(np.linspace(1.5*pi-.15,1.5*pi+.15,60),2.18,20.138),.012,'d4c2e4','silk',8)
    plume = curve([(-.192,-1.975),(-.114,-2.082),(0,-2.145),(.114,-2.082),(.192,-1.975)],35)
    panel([(x,cz+z) for x,z in plume],20.149,.019,'beadde','silk')
    pipe([(x,20.134,cz+z) for x,z in plume],.008,'f1e1f4','silk',7)
    for j in range(-3,4):
        pipe([(j*.012,20.131,cz-2.114),(j*.052,20.131,cz-1.980)],.006,'9983c1','silk',6)
    for s in (-1,1):
        flourish = [(1.22,1.78),(1.42,1.66),(1.58,1.53),(1.66,1.38),(1.65,1.18),(1.71,.98),(1.66,.91),(1.61,.99),(1.63,1.04)]
        for path,thickness in [(flourish,.028), ([(1.31,1.71),(1.22,1.61),(1.14,1.67),(1.19,1.71),(1.24,1.68)],.019),
                   ([(1.59,1.49),(1.74,1.44),(1.78,1.34),(1.72,1.31),(1.7,1.36)],.024),
                   ([(1.57,1.49),(1.49,1.37),(1.51,1.23),(1.6,1.18),(1.61,1.28),(1.56,1.3)],.022),
                   ([(1.52,1.53),(1.4,1.54),(1.34,1.63),(1.42,1.64)],.025),
                   ([(1.66,1.05),(1.75,1.23),(1.69,1.31),(1.64,1.28)],.02)]:
            p = curve(path,36)
            pipe([(s*x,20.129,cz+z) for x,z in p],thickness*(.51+.68*np.sin(np.linspace(0,pi,len(p)))),'f1e4fa','silk',7)
    portal = bezel(2.20,cy)
    pts = np.vstack(([0,cy,cz],portal))
    add(pts,[[0,i,i+1] for i in range(1,len(pts)-1)],'ffffff','vortex',
        pts[:,[0,2]]/[4.4,-4.4]+[.5,.5+cz/4.4])

    for s in (-1,1):
        box(s*3.11,20.795,4.57,.09,.52,7.06,ink)
    # Close the top and bottom reveals on both sides of the opening.
    for z in (1.04,8.1):
        box(0,20.795,z,6.32,.52,.048,ink)
    for sy in [20.54,21.05]:
        # Infill from the circular opening to the rectangular lintel.
        q = np.stack((np.cos(a),np.sin(a)),1)
        outer = q/np.max(abs(q),axis=1,keepdims=True)*[3.15,3.53]+[0,4.57]
        grid(np.array([bezel(2.436,sy),np.insert(outer,1,sy,axis=1)]),'654bb0','silk')
    for side in (-1,1):
        part = 'Gate pillars'
        # The framing post flares at both ends. Its outside edge curves
        # inward above the stepped foot and carries a fine bronze reveal.
        outer = curve([(4.96,1.55),(5.21,2.23),(4.74,2.44),(4.15,2.91),
                       (3.77,3.53),(3.61,4.16),(3.68,4.99),(3.96,5.83),(4.43,6.72),(4.45,7.53)],103)
        inner = curve([(1.535,1.55),(1.855,2.33),(2.105,3.24),(2.204,4.44),
                       (2.18,5.57),(2.101,6.7),(1.984,7.53)],103)
        # Interpolate both post edges at the same elevation. Let light fall
        # across the fluted reveal and fade to cool blue under the brackets.
        z = np.linspace(1.55,7.53,131)
        u,h = np.meshgrid(np.linspace(0,1,26),z)
        inner_x = np.interp(z,inner[:,1],inner[:,0])
        inner = np.column_stack((inner_x,z))
        outer_x = np.interp(z,outer[:,1],outer[:,0])
        outer = np.column_stack((outer_x,z))
        span = (outer_x-inner_x)[:,None]
        x = inner_x[:,None]+span*u
        face = np.stack([side*x,19.875+.021*np.sin(u*pi),h],2)
        soft = np.exp(-((h-3.87)/2.02)**2)
        base = color('5b50b8')+soft[...,None]*[42,41,43]
        base += np.exp(-u**2*4.1-((h-2.38)/1.61)**2)[...,None]*[34,54,31]
        base += (np.sin(pi*u)**3*soft)[...,None]*[10,8,5]
        base -= (np.clip((h-5.25)*.86,0,1)*np.clip(2.5-abs(u-.54)*7.,0,1))[...,None]*[13,13,20]
        base += np.clip((u-.69)*12,0,1)[...,None]*[14,13,9]
        grid(face,base,'silk',reverse=side<0)
        rear = face.copy()
        rear[...,1] = 21.15
        grid(rear,'6755b0','silk',reverse=side>0)
        for edge in [0,-1]:
            grid(np.array([face[:,edge],rear[:,edge]]),'7563bd','silk')
            grid(np.array([face[edge],rear[edge]]),'6453ac','silk')
        def line(path,y,r,c):
            pipe([(side*x,y,z) for x,z in path],r,c,'metal')
        line(inner,19.858,.012,'a887b8')
        band = outer.copy()
        band[:,0] -= .289
        grid(np.array([[(side*x,19.808,z) for x,z in a] for a in (outer,band)]),'5747a7','silk')
        line(band,19.798,.038,'d69887')
        path = curve([(3.22,1.53),(3.35,2.11),(3.18,2.69),(3.29,3.12),(3.42,3.47)],48)
        line(path,19.846,.018,'b78cad')
        for k in [0,1]:
            line(curve([(3.49+.52*k,1.58),(3.58+.52*k,1.95),
                        (3.77+.52*k,2.24),(4.04+.43*k,2.42+.25*(1-k))]),19.851,.016,'bc92ad')
        for j in range(3):
            if j<2:
                box(side*3.30,20.37,7.4-.314*j,3.88-j*.61,2.03-.36*j,.368,'6659b8')
            box(side*3.66,20.26,1.618-.154*j,3.13-j*.26,1.98-j*.17,.176,'6251a7')
        haunch = [(1.31,7.65),(2.55,7.51),(3.8,7.47),(3.8,7.04),(2.574,7.04),
                  (2.574,6.719),(2.321,6.627),(1.872,6.766),(1.46,6.942)]
        panel([(side*x,z) for x,z in haunch],19.21,1.08,'6655bc','silk')
        bracket = [(1.31,7.59),(2.43,7.58),(2.43,6.776),(2.249,6.601),
                   (1.894,6.67),(1.557,6.812),(1.364,7.098)]
        panel([(side*x,z) for x,z in bracket],19.13,1.425,'6352ad','silk')
        panel([(side*x,z) for x,z in [(1.263,6.989),(1.67,7.3),(2.294,6.967),(2.39,6.165),
                                     (2.116,6.243),(1.69,6.46)]],20.075,.688,'715aca','silk')
        for k in [0,1]:
            line(curve([(1.396+k*.307,7.68),(1.457+k*.316,7.17+k*.072),(1.712+k*.175,6.821+k*.219),
                        (2.218,6.708+k*.291)],39),19.095,.03,'ae7481')
        line([(3.769,7.44),(3.769,7.014)],19.16,.023,'bb8492')
        line([(1.52,7.58),(2.34,7.531),(3.774,7.426)],19.18,.026,'be91bb')
        foot = [(2.48,.13),(2.73,1.249),(4.8,1.249),(4.7,.81),(4.89,.69),(3.96,.69),
                (4.06,1.08),(3.54,1.08),(3.37,.55),(3.44,.31),(3.7,.13)]
        panel([(side*x,z) for x,z in foot],19.55,1.54,'6552a8')
        part = 'Wave plinths'
        wave = curve([(4.46,.093),(4.44,.41),(4.58,.86),(4.97,1.21),(5.5,1.414),
                      (6.05,1.38),(6.36,1.17),(6.48,.85),(6.42,.568),(6.26,.435),
                      (6.18,.38),(6.39,.291),(6.88,.19),(7.52,.094)],109)
        wave[:,0] -= .24
        panel([(side*x,z) for x,z in wave],18.426,.82,'6057a8')
        line(wave,18.405,.047,'934f66')
        line(curve([(4.93,.10),(4.91,.45),(5.15,.73),(5.52,.872),(5.86,.806),
                    (6.04,.54),(5.97,.259),(6.14,.158),(6.53,.11)],74)-[.24,0],18.399,.039,'905067')
        box(side*5.94,18.94,.027,3.26,1.13,.143,'6851aa')
        part = 'Stair cheeks'
        stair_cheek(side)
        part = 'Jade hares'
        gate_guardian(side)
        part = 'Cloud relief'
        h = cz + (-.355 if side<0 else -.012)
        peaks = ([(.98,0),(1.07,.069),(1.3,.123),(1.48,.32),(1.56,.33),(2.02,.775),
                  (2.11,.764),(2.62,.082),(2.74,0),(1.63,.021),(1.5,-.041),(1.32,.017)] if side<0 else
                 [(.99,0),(1.22,.221),(1.61,.653),(1.68,.655),(1.86,.424),
                  (1.99,.863),(2.22,.156),(2.43,.062),(2.54,.071),(2.52,0),(1.86,-.039)])
        # Softened corners of the two translucent peaks.
        for _ in range(2):
            p = np.array(peaks)
            q = np.roll(p,-1,axis=0)
            peaks = np.stack([.82*p+.18*q,.18*p+.82*q],1).reshape(-1,2)
        panel([(side*x,z+h) for x,z in peaks],19.705,0,'f0e7f0','mountains')
        # The cloud is one folded line, longer on the right, not three rings.
        ends = ([2.80,1.02,2.98,1.26,2.04] if side<0 else [1.91,1.06,2.9,2.29])
        for j,(a0,a1) in enumerate(zip(ends,ends[1:])):
            height = h-.092-.147*j
            path = [(side*a0,19.661,height),(side*a1,19.661,height)]
            if j < len(ends)-2:
                path.extend([(side*(a1+np.sign(a1-a0)*.0735*sin(q)),19.661,height-.0735*(1-cos(q))) for q in np.linspace(.15,pi,14)])
            pipe(path,.014,'f3eaff','silk',8)
        for j in range(2 if side<0 else 1):
            v = (.063+j*.58) if side<0 else .141
            t = np.linspace(0,pi,24)
            path = [(side*(1.06+v-.078*sin(q)),19.645,h-.165-.294*j+.073*cos(q)) for q in t]
            pipe(path,.012,'e5d9ff','silk',6)

        part = 'Pagoda'
        roof(18,side)
        part = 'West wing' if side<0 else 'East wing'
        side_roof(side)
    part = 'Crown'
    crest()
    roof_rabbit(4.73,19.34,7.889,1.045)
    roof_rabbit(5.402,19.462,7.909,.756)
    part = 'Moon'
    oval((0,29.6,11.43),(11.73,.55,10.64),'fff7ff','moon',112)
    # A continuous embossed scroll border follows the moon's own rim.
    for r,thick,tint in [(11.63,.041,'a55769'),(11.49,.063,'8f4964')]:
        pipe([(r*cos(t),28.95,11.43+.907*r*sin(t)) for t in np.linspace(0,tau,457)],thick,tint,'silk',8,True)
    for k in range(16):
        a = tau*k/16
        def moon_point(t,r,y):
            return np.stack(np.broadcast_arrays(r*np.cos(a+t),y,11.43+.907*r*np.sin(a+t)),axis=-1)
        v = np.linspace(-1,1,97)
        t = v*pi/16
        r = 10.645-.656*np.cos(pi*v)+.065*np.cos(2*pi*v)
        grid(np.stack([moon_point(t,r,28.944),moon_point(t,11.52,28.944)]),'88465d','silk')
        for rr,line_tint in [(r-.145,'914f60'),(r+.133,'fcf0eb')]:
            pipe(moon_point(t,rr,28.898),.029,line_tint,'silk',7)
        for s in (-1,1):
            path = curve([(0,10.328),(.35,10.515),(.82,10.967),(1.33,11.332),
                          (1.59,11.31),(1.53,11.176),(1.26,11.165)],49)
            pipe(moon_point(s*path[:,0]/11,path[:,1],28.884),.044,'fff2fa','silk',7)
            path = curve([(.5,9.98),(.91,10.078),(1.15,10.169),(1.16,10.351),
                          (1.47,10.477),(1.78,10.685),(1.8,10.868),(1.62,10.883),(1.648,10.784)],48)
            pipe(moon_point(s*path[:,0]/11,path[:,1],28.88),.066,'8c4358','silk',8)



def tree(origin, size, hue):
    tips, trunk = [], []
    def guide(points):
        # Curve the stems around the side roof and the lanterns before
        # growing any leaves. Each blade keeps its full width and length.
        if origin[1]<=16:
            return points
        q = np.array(points,float)
        x,y,z = q.T
        radius = np.hypot(x,y)
        lower = 21.74-np.clip((z-4.75)*1.32,0,1.95)
        q[:,:2] *= (1+np.logaddexp(0.,(lower-radius)*3.1)/(radius*3.1))[:,None]
        over = np.clip((z-4.96)/1.89,0,1)
        over = over*over*(3-2*over)
        if abs(origin[0])<12:
            y += np.logaddexp(0.,(22.54-y)*2.4)*over/2.4
        else:
            x += np.sign(x)*np.logaddexp(0.,(11.32-abs(x))*2.4)*over/2.4
        return q

    def branch(base, direction, length, depth):
        length *= rand(.82,1.19)
        end = base + direction*length
        joint = (base+end)*.5 + rand(-.18,.18,3)*length
        if depth == 3:
            bend = np.array([.17,-.091,0])*length
            path = curve([base,base+.23*(end-base)+bend,joint-bend*.51,end],15)
        else:
            path = curve([base, joint, end], 6 if depth else 4)
        if depth==3:
            trunk.extend(path)
        shaped = guide(path)
        axis = unit(np.gradient(shaped,axis=0))
        ref = np.eye(3)[np.argmin(np.max(abs(axis),axis=0))]
        w = unit(np.cross(axis,ref))
        a = np.linspace(0,tau,15 if depth>=2 else 8)[None,:,None]
        n = w[:,None]*np.cos(a)+np.cross(axis,w)[:,None]*np.sin(a)
        surf = shaped[:,None]+n*np.linspace(.066,.015,len(path))[:,None,None]*length
        light = np.maximum(0,n @ [.74,-.52,.42])**1.45
        rim = np.maximum(0,n @ [-.76,.42,.47])**1.3
        col = color('434074')+light[:,:,None]*[87,114,111]+rim[:,:,None]*[117,118,134]
        grid(surf,col,'bark')
        if not depth:
            tips.append(end)
            return
        phase = rand(0,tau)
        for t in range(4):
            a = phase+t*pi/2
            vec = direction*.51 + np.array([cos(a),sin(a),rand(-.36,.81)])
            if origin[1]>16:
                vec[1] = max(vec[1],-.27)
                vec[2] += .115
            branch(path[-1-(t%2)], unit(vec), length*.696, depth-1)
    x,y,z = origin
    branch(np.array(origin),np.array([.16,-.07,1]),size*2.52,3)
    # Fine arched twigs. Each leaf starts on its twig, with broad shoulders,
    # a rolled edge and a gently drooping end. Keep the foliage double sided.
    def sprays(roots, reach, tint, low=False):
        count = len(roots)
        theta = rand(0,tau,count)
        d = np.column_stack((np.cos(theta),np.sin(theta),rand(-.75,.72,count)))
        across = np.column_stack((-np.sin(theta),np.cos(theta),np.zeros(count)))
        span = reach*rand(.51,1,(count,1))
        up = np.array([0,0,1])
        def shoot(t):
            return guide(roots+span*(t*d+(.16*np.sin(pi*t)-.18*t*t)*up))
        # Slender connected branchlets, using a triangular section.
        q = np.stack([shoot(t) for t in (0,.48,1)],1)
        radial = unit(np.cross(across,d))
        a = np.arange(3)*tau/3
        cap = across[:,None]*np.cos(a)[:,None]+radial[:,None]*np.sin(a)[:,None]
        twigs = q[:,:,None]+cap[:,None]*np.array([.009,.005,.001])[None,:,None,None]*size
        faces = [[3*j+i,3*j+(i+1)%3,3*j+i+3,3*j+i+3,3*j+(i+1)%3,3*j+(i+1)%3+3] for i in range(3) for j in range(2)]
        add(twigs,np.arange(count)[:,None]*9+np.ravel(faces),'92cbea' if low else 'ada5df','foliage')
        pos,axes = [],[]
        for k in range(8):
            t = (k+rand(.2,.98,(count,1)))/8
            pos.append(shoot(t))
            axes.append(unit(d*.59+(-1)**k*across*(1.13-t*.67)+rand(-.34,.34,d.shape)+(.39-t*.62)*up))
        p,axis = np.vstack(pos),np.vstack(axes)
        length = rand(.145,.255,(len(p),1))*size*(.906 if low else 1.0)
        w = unit(np.cross(axis,up+rand(-.48,.48,axis.shape)))
        normal = np.cross(w,axis)
        # Rounded lanceolate contour, with the widest section beyond halfway.
        t = np.array([0,.24,.60,.85,1,.85,.60,.24])[None,:,None]
        u = np.array([0,.71,1,.59,0,-.59,-1,-.71])[None,:,None]
        blade = p[:,None]+length[:,None]*(axis[:,None]*t+w[:,None]*u*rand(.215,.326,(len(p),1,1))
                  +normal[:,None]*(.117*np.sin(pi*t)-.081*t*t+.04*u*u))
        # Cool skylight is strongest near the water. On the far bank the
        # crowns catch the pink light of the moon in groups of sprays.
        weight = np.clip(.54+.24*np.sin(p[:,0]*1.3)+.2*np.sin(p[:,2]*1.62)+tint,0,1)[:,None]
        light = rand(.85,1.052,(len(p),1)) + .062*axis[:,2:3]
        if origin[1]>16:
            pinkness = np.clip(.69*weight+(.37 if x>0 else .17)
                               +.15*np.sin(1.7*p[:,1:2]+p[:,2:3]),0,1)
            lit = np.clip(.46+.27*np.cos(p[:,0:1]*1.87+p[:,1:2])
                          +.25*np.sin(p[:,2:3]*2.18-p[:,1:2])+.18*axis[:,2:3],0,1)
            col = color('b7dfff')*(1-pinkness)+color('ffdaf5')*pinkness
            col = (col+lit*[28,22,9]-[9,4,2])*(.953+.75*(light-.94))
            if x<0:
                col -= [3,5,0]
            else:
                # Soft reflected moonlight on the blossom side of the crown.
                col += [4,6,10]*np.exp(-((p[:,2:3]-6.13)/1.51)**2)
        elif low:
            caustic = np.exp(-np.maximum(.0,p[:,2:3])**2/.52)
            col = color('74dfff')+weight*[62,-28,-6]+caustic*[-4,26,6]
            col = col*(1.0+.70*(light-.945))
        else:
            col = (color('a4e3ff')*(1-weight)+color('fadffa')*weight)*(.38+.68*light)
        colors = col[:,None]*(.96+.073*t+.02*u)
        add(blade,np.arange(len(p))[:,None]*8+[0,1,7,1,2,7,7,2,6,2,3,6,6,3,5,3,4,5],colors,'foliage')
    sprays(np.repeat(tips,12,axis=0),.83*size,hue)
    if origin[1]>16:
        # Lower cloud of foliage behind the eave. Keep the front finial clear.
        state = rng.bit_generator.state
        for sign in [-1,1]:
            end = np.array(origin)+[sign*2.41,-.86,6.66]
            path = curve([trunk[9],trunk[9]+[sign,0,-.22],end+[0,0,-.57],end],16)
            pipe(guide(path),np.linspace(.114,.014,len(path)),'7884bc','bark')
            sprays(np.repeat(path[5:],9,axis=0),1.74,.13)
        for sign in (-1,1):
            limb = curve([trunk[11],trunk[11]+[sign*.9,-.27,1.32],np.array(origin)+[sign*1.75,-.34,7.73]],12)
            pipe(guide(limb),np.linspace(.12,.015,len(limb)),'8798d4','bark')
            sprays(np.repeat(limb[6:],16,axis=0),1.68,.16)
        # Shape the outer canopy above the far eaves. Each fork is joined
        # to its trunk, with shorter branchlets on the underside.
        if abs(x)>12:
            for reach,zend,front in [(12.35,7.26,18.94),(14.23,8.03,17.24),(16.02,8.88,17.42),
                                    (16.31,6.26,16.24)]:
                end = np.array([np.sign(x)*reach,front,zend])
                mid = .46*trunk[11]+.54*end+[0,-.47,.39]
                lead = curve([trunk[11],mid,end],16)
                pipe(guide(lead),np.linspace(.079,.011,len(lead)),'7d89c2','bark')
                sprays(np.repeat(lead[7:],11,axis=0),1.49,.19)
            # Backlit sprays above the lanterns, with two lower forks
            # arching toward the pond in front of the main branches.
            for reach,front,zend in [(11.62,18.21,9.30),(13.33,18.71,9.37),(15.27,19.64,10.14),
                                     (11.67,16.85,6.31),(13.38,16.06,6.85)]:
                end = np.array([np.sign(x)*reach,front,zend])
                start = trunk[12]
                lead = curve([start,start+[0,-.8,1.28],end+[0,.94,.51],end],19)
                pipe(guide(lead),np.linspace(.073,.009,len(lead)),'8f98cd','bark')
                sprays(np.repeat(lead[10:],12,axis=0),1.36,.13)
            if x>0:
                for end in ([11.46,16.39,6.19],[12.48,16.67,5.39]):
                    lead = curve([trunk[12],trunk[12]+[0,-1.,.88],np.array(end)+[.28,.8,.46],end],19)
                    pipe(guide(lead),np.linspace(.058,.007,len(lead)),'939bcd','bark')
                    sprays(np.repeat(lead[11:],16,axis=0),1.14,.04)
        else:
            for reach,zend in [(8.96,7.78),(10.94,8.67),(12.56,10.22)]:
                end = np.array([np.sign(x)*reach,23.19 if zend>9 else 21.12,zend])
                lead = curve([trunk[12],trunk[12]+[.22,-.96,.73],end],14)
                pipe(guide(lead),np.linspace(.075,.015,len(lead)),'7d89c2','bark')
                sprays(np.repeat(lead[6:],14,axis=0),1.55,-.27 if zend>9 else .04)

        rng.bit_generator.state = state
    if size<1.4:
        # Boughs dipping back over the water, below the crown.
        inward = unit(np.array([-x,-y,0.]))
        tangent = np.array([-inward[1],inward[0],0.])
        for sign in (-1,1):
            run = inward*(max(0,np.hypot(x,y)-17.3)+1.44)+sign*tangent*(1.36 if sign<0 else 2.36)
            start = trunk[7 if sign==1 else 11]
            main = curve([start,start+run*.31+[0,0,.29],start+run*.73+[0,0,.08],
                          start+run+[0,0,.39-start[2]]],22)
            pipe(main,np.linspace(.081,.018,len(main)),'7384bf','paint',10)
            roots = []
            for i in range(5,22,2):
                for k in (-1,1):
                    tail = main[i]+run*.12+k*tangent*rand(.24,.86)+[0,0,rand(-.21,.48)]
                    twig = curve([main[i],(main[i]+tail)*.5+[0,0,.127],tail],8)
                    pipe(twig,np.linspace(.033,.009,len(twig)),'748aca','paint',7)
                    roots.extend(twig[2:])
            sprays(np.repeat(roots,2,axis=0),.75,-.47,True)
            sprays(np.repeat(main[6:],6,axis=0),.98,-.33,True)
            state = rng.bit_generator.state
            sprays(np.repeat(main[-4:],14,axis=0),.82,-.53,True)
            if np.hypot(x,y)<18:
                # Fold the higher branches down into the water-level sprays.
                droop = curve([trunk[12],trunk[12]+run*.46+[0,0,.35],
                               main[16]+[0,0,1.09],main[20]+[0,0,.27]],21)
                pipe(droop,np.linspace(.061,.013,len(droop)),'7191c8','bark')
                sprays(np.repeat(droop[3:],12,axis=0),.849,-.47,True)
                tuft = droop[9:19]+tangent[None]*np.sin(np.linspace(0,pi,10))[:,None]*sign*.49
                pipe(tuft,np.linspace(.032,.009,len(tuft)),'8eadd2','bark')
                sprays(np.repeat(tuft[3:],8,axis=0),.607,-.38,True)
                sprays(np.repeat(droop[2:11],12,axis=0),1.08,-.18)
            rng.bit_generator.state = state


def lotus(x,y,s,rotation):
    # Side elevation measured against the centre of the flower at 00:01.
    # The floating saucer, half-open cup and four raised petals have
    # independent profiles. The stamens remain visible through the gap.
    for tier,(count,offset,reach,height,halfwidth) in enumerate([
            (7,.151+pi/7,.354,.099,.127),(7,.249,.291,.16,.119),(4,pi/4+.126,.19,.287,.088)]):
        for k in range(count):
            a = rotation+offset+k*tau/count
            t,u = np.meshgrid(np.linspace(0,1,15),np.linspace(-1,1,9),indexing='ij')
            extent = np.sin(pi*t)**.9*(.76+.43*t)
            if tier==2:
                r = .052+(reach-.052)*(.27*t+.73*np.sin(t*pi*.5))
                z = .038+(height-.038)*t**1.09
            else:
                r = .019+(reach-.019)*t
                z = .008+tier*.007+(height-.008-tier*.007)*(.24*t+.76*t**3.45)
            w = halfwidth*extent*u
            if tier==2:
                w *= .79+.21*np.minimum(1,t*1.58)
            r -= extent*u*u*(.022 if tier==2 else .014)
            z += extent*u*u*(.015 if tier==2 else .014)
            surf = np.stack((r*cos(a)-w*sin(a),r*sin(a)+w*cos(a),z),2)*s+[x,y,0]
            tips = ['a35cd9','9c59dc','ae64e1']
            roots = ['f592de','da74e6','fa98eb']
            b = np.clip(t**1.32,0,1)[:,:,None]
            col = color(roots[tier])*(1-b)+color(tips[tier])*b
            col += (u*u*extent)[:,:,None]*[26,18,11]+np.exp(-((z-.025)/.061)**2)[:,:,None]*[38,21,12]
            grid(surf,col,'petal')
            edge = np.vstack((surf[:,0],surf[-2::-1,-1]))
            pipe(edge,.0021*s,'ffae97','petalRim',6,True)
    oval((x,y,.101*s),(.029*s,.029*s,.011*s),'ffdf91','pollen',24)
    for k in range(8):
        a = tau*k/8
        oval((x+.027*s*cos(a),y+.027*s*sin(a),.103*s),(.006*s,.006*s,.007*s),'ffca8a','pollen',8)
    span = np.linspace(0,tau,97)
    xs,ys = np.cos(span),np.sin(span)
    def ring(r):
        return np.column_stack((x+r*xs*s,y+r*ys*s,np.full_like(xs,.004)))
    for radius in [.363,.532]:
        rings = np.array([ring(radius-.0032),ring(radius+.0032)])
        grid(rings,'ffd293' if radius<.46 else 'de94bc','ripple',(rings[:,:,:2]-[x,y]).reshape(-1,2)+.5)
    glow = np.array([ring(r) for r in np.linspace(0,.85,17)])-[0,0,.002]
    grid(glow,'ff83d2','poolGlow',(glow[:,:,:2]-[x,y]).reshape(-1,2)/1.7+.5)


def garden():
    global part
    for i,(x,y,s,hue) in enumerate([(-9.5,23.87,1.92,-.12),(9.37,24.36,1.91,.1),(-14.2,20.45,1.45,-.08),
            (14.2,19.8,1.47,.06),(-16.87,4.79,1.1,-.39),(16.85,4.72,1.16,-.29),(-12.3,-12.7,1.18,-.2),
            (12.34,-12.98,1.34,-.4),(-6.3,-21.48,.92,-.16),(6.27,-23.38,.86,-.19)]):
        part = 'Grove %02d'%i
        tree((x,y,-.54),s,hue)
        if np.hypot(x,y)>19.7:
            lathe(x,y,[(.99,-.48),(.96,-.33),(.74,-.28),(0,-.28)],'9084cc')
            pipe(arc(x,y,-.329,.95,n=48),.027,'cb91ac','metal',6,True)
    part = 'Lotus'
    # Groups spaced along the two side pools, with uninterrupted sightlines
    # through the centre aisle. Keep the wave rings of neighbours apart.
    flowers = [(8.92,12.05,.85),(8.28,7.2,.95),(6.25,8.81,.74),(7.31,10.23,.82),
               (-13.34,8.06,.96),(-9.73,11.38,.91),(-9.84,7.28,.88),(-7.09,6.34,.77),(-8.54,5.56,1.06),
               (-7.64,-6.23,1.04),(-8.46,-11.99,.76),(-13.41,-9.54,.91),(-10.39,-7.84,.86),
               (-10.08,-6.,1.05),(11.51,-9.13,.89),(8.83,-10.32,.86),(10.12,-11.18,.93),
               (9.31,-5.8,1.01),(7.84,-6.21,.72)]
    for i,(x,y,s) in enumerate(flowers):
        lotus(x,y,s,0 if i==9 else .19*i)

    part = 'Horizon'
    for radius,col in [(95,'b793e0'),(78,'9986da')]:
        for i in range(39):
            a = tau*i/39
            x,y = radius*cos(a),radius*sin(a)
            height = rand(1.5,5.2)+(radius-78)*.04
            rows = []
            shift = rand(-4,4)
            for t in np.linspace(-.2,1,11):
                r = (1-t)**.63*rand(6.5,10)
                rows.append([(x+r*cos(v)+shift*t,y+r*sin(v),t*height-1) for v in np.linspace(0,tau,13)])
            grid(np.array(rows),col,'mist')
    oval((0,0,0),(180,180,180),'d590fa','sky',96)
    # Fixed points of light in the celestial sphere.
    for i in range(850):
        a,e = rand(0,tau),rand(.03,1.45)
        s = rand(.024,.146)
        oval((160*cos(e)*cos(a),160*cos(e)*sin(a),160*sin(e)),(s,s,s),'fff4ed','silk',6)


# Each live trail is a separate spline, in hundredths of the disc radius.
# Sample controls every five frames at 30 Hz: strength, width, then five
# points. Hold the tip still at zero intensity before reusing its slot.
wisp_step = 1/6
wisp_count = 30


def trail(start, keys):
    assert len(keys)+6 <= wisp_count
    off = wisp_count-len(keys)
    empty = [[0,*keys[-1][1:]]]*(off//2)+[[0,*keys[0][1:]]]*(off-off//2)
    return np.roll(keys+empty,start,axis=0).tolist()


wisps = [
    # The long upper curl grows from the left arc, crosses the top and
    # drifts out at upper right, while a new highlight rises underneath.
    trail(22,[
        [.12,2.4,-4,-22,-7,-18,-8,-12,-6,-7,-2,-3],
        [.38,2.2,-12,-24,-9,-17,-7,-8,-7,-4,-4,1],
        [.72,2.8,-9,-14,-12,-7,-11,1,-6,6,0,9],
        [.86,3.4,-7,-21,-15,-12,-18,2,-11,11,-3,9],
        [.92,3.3,3,-28,-19,-17,-25,-3,-20,10,-6,7],
        [.78,2.5,8,-34,-24,-20,-30,-3,-20,14,-6,6],
        [.71,2.5,-20,-24,-33,-7,-21,12,-14,8,-3,6],
        [.72,2.5,-30,-16,-35,3,-25,9,-15,6,-3,4],
        [.76,2.5,-35,-9,-32,1,-21,4,-13,4,-5,2],
        [.80,2.35,-39,-13,-32,-2,-24,1,-13,1,-4,0],
        [.81,2.26,-40,-21,-34,-9,-26,-3,-14,-2,-3,-2],
        [.84,2.17,-44,-29,-34,-14,-27,-7,-14,-5,1,-5],
        [.83,2.22,-46,-33,-31,-17,-19,-11,-7,-8,5,-16],
        [1.02,2.15,-45,-35,-24,-20,-7,-11,7,-27,19,-25],
        [1.05,2.22,-42,-38,-22,-24,-3,-16,9,-28,25,-24],
        [.96,2.4,-37,-42,-19,-30,0,-22,12,-30,32,-27],
        [.85,2.7,-24,-52,-10,-36,8,-27,23,-30,40,-24],
        [.75,2.85,-17,-55,2,-41,15,-33,30,-31,44,-23],
        [.56,3.2,-6,-57,9,-41,23,-34,34,-31,49,-28],
        [.38,3.6,2,-59,17,-45,31,-34,41,-32,54,-28],
        [.21,4.2,11,-61,24,-47,35,-38,47,-31,58,-26],
        [.06,4.6,23,-61,31,-48,41,-39,51,-33,61,-24]]),
    # A soft pool of light falls below the centre. Its far edge continues
    # moving down as the finer thread to the left comes into view.
    trail(26,[
        [.07,2.4,4,-14,9,-23,12,-25,17,-23,20,-19],
        [.44,2.8,3,-10,8,-19,13,-22,21,-23,24,-16],
        [.64,3.6,2,-6,10,-17,15,-20,20,-21,27,-18],
        [.58,4.1,-2,-16,7,-23,14,-27,23,-28,31,-22],
        [.37,4.6,-1,-28,6,-34,15,-37,27,-37,36,-28],
        [.19,4.9,-5,-41,4,-43,13,-46,22,-44,39,-34]]),
    trail(27,[
        [.20,2.3,-4,2,4,5,11,8,15,9,20,8],
        [.44,3.,-3,3,4,8,12,12,14,18,14,22],
        [.79,4.5,-4,7,7,11,15,16,16,24,12,34],
        [.94,5.4,-3,8,9,16,19,21,14,29,8,43],
        [.90,5.5,0,12,8,23,18,28,20,22,20,9],
        [.78,5.,-4,14,4,26,14,34,21,25,24,10],
        [.67,4.2,-14,21,-2,35,14,40,20,32,27,18],
        [.50,4.1,-10,32,4,41,16,43,23,37,32,20],
        [.32,4.3,-1,42,9,46,20,44,28,35,38,27],
        [.12,4.9,7,50,16,51,24,47,35,38,47,30]]),
    trail(1,[
        [.13,2.4,2,31,-2,24,-2,17,2,11,3,7],
        [.33,2.1,5,35,-5,26,-5,17,0,10,3,4],
        [.51,2.,3,40,-9,29,-10,19,-5,10,2,3],
        [.59,2.1,-5,41,-15,31,-14,19,-9,12,-1,3],
        [.61,2.5,-18,40,-20,24,-14,16,-9,11,-4,2],
        [.58,2.6,-32,33,-25,20,-17,14,-11,9,-5,0],
        [.52,3.3,-44,23,-31,14,-21,12,-12,8,-4,1],
        [.47,4.,-50,12,-37,9,-25,7,-16,4,-8,0],
        [.39,4.4,-54,2,-37,2,-28,1,-21,2,-11,2],
        [.30,5.,-56,-9,-42,-6,-30,-2,-20,1,-11,2],
        [.18,4.8,-54,-19,-40,-11,-30,-5,-20,0,-15,4],
        [.06,4.9,-53,-31,-43,-22,-32,-12,-19,-6,-13,2]]),
    # Two new curls emerge in the centre before the old arms disappear.
    trail(8,[
        [.07,2.,-10,-11,-8,-7,-5,-5,-3,-4,-2,-4],
        [.36,2.3,-14,-15,-10,-10,-7,-6,-4,-4,-1,-3],
        [.72,2.75,-15,-20,-12,-14,-8,-8,-5,-6,-2,-4],
        [.79,2.9,-12,-27,-11,-17,-10,-11,-7,-7,-2,-5],
        [.71,3.25,-3,-33,-9,-25,-11,-18,-10,-12,-5,-7],
        [.76,3.4,4,-39,-5,-31,-11,-24,-13,-19,-10,-13],
        [.65,3.6,7,-43,-4,-35,-10,-29,-15,-26,-19,-20],
        [.53,3.9,8,-51,-1,-43,-7,-37,-11,-32,-13,-23],
        [.49,4.4,-17,-51,-12,-39,-6,-29,-5,-19,-4,-7],
        [.52,4.5,-6,-49,-6,-32,-5,-20,-4,-12,-2,-5],
        [.39,3.3,9,-47,1,-35,-5,-22,-8,-14,-7,-7],
        [.24,3.1,32,-38,14,-29,2,-17,-5,-11,-8,-6],
        [.11,2.8,43,-33,30,-22,15,-13,8,-9,3,-7]]),
    trail(9,[
        [.22,2.3,-8,18,-7,14,-5,11,-4,9,-2,6],
        [.68,2.8,-13,25,-9,19,-6,14,-4,10,-1,5],
        [.83,3.2,-19,27,-14,22,-9,17,-6,12,-3,6],
        [.76,3.,-27,23,-20,20,-13,19,-9,15,-4,8],
        [.69,3.2,-34,17,-28,18,-18,19,-11,15,-6,8],
        [.55,3.6,-38,12,-31,16,-23,18,-14,16,-6,11],
        [.41,4.,-44,5,-37,12,-29,16,-19,17,-10,14],
        [.28,4.6,-49,-1,-43,9,-34,17,-24,21,-12,19],
        [.15,4.8,-53,-9,-46,7,-39,18,-28,23,-18,26]]),
    trail(13,[
        [.28,2.4,-12,12,-7,10,-3,10,1,10,4,10],
        [.69,2.65,-14,17,-6,13,0,14,6,17,11,18],
        [.83,3.5,-9,10,-1,15,6,20,6,26,3,31],
        [.65,3.4,2,5,-1,16,-5,28,-9,32,-22,37],
        [.59,3.5,1,7,-6,19,-12,32,-19,36,-33,35],
        [.44,3.8,-2,11,-11,20,-20,30,-29,34,-46,29],
        [.28,4.,-8,14,-16,22,-27,25,-36,28,-48,22],
        [.10,4.2,-14,13,-26,18,-34,21,-43,19,-53,13]]),
    trail(18,[
        [.23,2.2,-19,-12,-15,-9,-12,-7,-7,-6,-5,-4],
        [.60,2.5,-20,-16,-16,-10,-12,-6,-7,-4,-3,-3],
        [.70,3.,-21,-21,-17,-14,-12,-9,-9,-6,-4,-3],
        [.75,3.3,-13,-28,-16,-21,-16,-15,-10,-10,-5,-6],
        [.74,4.2,19,-31,-12,-28,-20,-21,-15,-14,-8,-8],
        [.70,4.3,31,-30,-12,-32,-17,-26,-15,-19,-10,-13],
        [.51,4.2,39,-30,-8,-37,-14,-33,-12,-24,-9,-14],
        [.31,3.8,36,-38,-1,-45,-9,-38,-8,-24,-6,-16],
        [.13,3.5,23,-43,-2,-51,-7,-46,-6,-34,-4,-26]])
]


def still_mist(x,y):
    # Same strands as the web material at phase zero, baked only into the
    # disc's own UV space. No captured frame is used.
    result = np.zeros_like(x)
    for keys in wisps:
        strength, width, *xy = (np.array(keys[-1])+4*np.array(keys[0])+keys[1])/6
        if not strength:
            continue
        points = curve(np.reshape(xy,(5,2)),13)/100
        value = np.zeros_like(x)
        for j,((a,b),(c,d)) in enumerate(zip(points,points[1:])):
            u,v = c-a,d-b
            t = np.clip(((x-a)*u+(y-b)*v)/(u*u+v*v),0,1)
            ds = (x-a-t*u)**2+(y-b-t*v)**2
            s = (j+t)/12
            falloff = np.sin(pi*s)**.72 * (.70+.30*np.exp(-((s-.5)/.17)**2))
            w = width*.01*(1.44-.54*np.sin(pi*s))
            value = np.maximum(value,falloff*(.53*np.exp(-ds/w**2)+.47*np.exp(-ds/(w*2.8)**2)))
        result += value*strength
    return result


def vortex_texture():
    # One long forked brushstroke and one short streak per half-turn.
    # Knots are (angle in degrees, inner radius, outer radius, intensity).
    # The same original artwork drives the GLB still and the live UV rotation.
    from scipy.ndimage import gaussian_filter
    y,x = np.mgrid[-1:1:768j,-1:1:768j]
    r = np.hypot(x,y)
    a = np.arctan2(y,x)
    t = (np.degrees(a)+25)%180-25
    def stroke(knots):
        u,lo,hi,alpha = np.array(knots).T
        L,H,A = (np.interp(t,u,b) for b in (lo,hi,alpha))
        f = np.clip((r-L)/np.maximum(H-L,.001),0,1)
        return A*np.sin(pi*f)**.46
    large = stroke([(-12,.74,.74,0),(5,.717,.748,.12),(16,.664,.75,.57),
                    (25,.608,.741,.81),(30,.584,.74,.95),(34,.648,.738,.76),
                    (41,.631,.739,.9),(48,.59,.739,1),(54,.571,.721,1),
                    (61,.546,.688,.94),(68,.523,.598,.77),(70,.522,.522,0)])
    barb = stroke([(-15,.733,.734,0),(-3,.622,.712,.53),(7,.563,.659,.74),(12,.566,.566,0)])
    small = stroke([(83,.759,.759,0),(100,.674,.756,.46),(109,.626,.747,.72),
                    (112,.605,.733,.8),(115,.639,.721,.68),(122,.596,.706,.96),
                    (127,.571,.635,.94),(132,.539,.539,0)])
    ink = np.maximum.reduce([large,barb,small])
    light = .59*gaussian_filter(ink,4.7)+.51*gaussian_filter(ink,14)+.39*gaussian_filter(ink,38)
    def soft(u,spread):
        return np.exp(-(u/spread)**2)
    center = .68*soft(r,.33)+.37*soft(r-.323,.026)-.14*soft(r-.287,.03)+.12*soft(r-.45,.048)
    rgb = np.array([103,84,182])+center[:,:,None]*[7,26,41]
    rgb = rgb+light[:,:,None]*[-10,126,88]
    t = np.clip((r-.29)/.39,0,1)
    rgb += (1-t*t*(3-2*t))[:,:,None]*[17,23,28]
    rgb += still_mist(x,y)[:,:,None]*[73,70,43]
    image = np.clip(rgb,0,255).astype('uint8')
    def chunk(tag, data):
        return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data))
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',768,768,8,2,0,0,0))+
            chunk(b'IDAT',zlib.compress(b''.join(b'\0'+row.tobytes() for row in image)))+
            chunk(b'IEND',b''))


def export():
    binary = bytearray()
    gltf = dict(asset={'version':'2.0'}, scene=0, scenes=[{'name':'25','nodes':[]}], nodes=[], meshes=[],
                accessors=[], bufferViews=[], materials=[], extensionsUsed=['KHR_materials_unlit'])

    def view(data):
        gltf['bufferViews'].append(dict(buffer=0,byteOffset=len(binary),byteLength=len(data)))
        binary.extend(data)
        binary.extend(bytes(-len(binary)%4))
        return len(gltf['bufferViews'])-1

    def accessor(data,kind,typ=5126,extent=False):
        data = np.ascontiguousarray(data,dtype={5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'}[typ])
        info = dict(bufferView=view(data.tobytes()),count=len(data),componentType=typ,type=kind)
        if extent:
            info.update(min=data.min(0).tolist(),max=data.max(0).tolist())
        if typ==5121:
            info['normalized']=True
        gltf['accessors'].append(info)
        return len(gltf['accessors'])-1

    gltf['images']=[dict(bufferView=view(img),mimeType='image/png') for img in (inlay(),vortex_texture())]
    gltf['textures']=[dict(source=0),dict(source=1)]
    materials = {}
    triangles = 0
    for (section,mat),chunks in groups.items():
        if mat not in materials:
            m = dict(name=mat,doubleSided=True,extensions={'KHR_materials_unlit':{}},
                     pbrMetallicRoughness={'metallicFactor':0,'roughnessFactor':.56})
            if mat in ('enamel','vortex'):
                m['pbrMetallicRoughness']['baseColorTexture']={'index':int(mat=='vortex')}
            if mat=='vortex':
                m['extras']={'mist':{'step':wisp_step,'paths':wisps}}
            if mat in ('poolGlow','lanternGlow','mountains','ribbon'):
                m['alphaMode']='BLEND'
            if mat=='ribbon':
                m['pbrMetallicRoughness']['baseColorFactor']=[1,1,1,.83]
            if mat=='mountains':
                m['pbrMetallicRoughness']['baseColorFactor']=[1,1,1,.58]
            if mat=='poolGlow':
                m['pbrMetallicRoughness']['baseColorFactor']=[1,1,1,.56]
            emission = {'opal':1.17,'lamp':2.04,'radiant':1.58,'ripple':1.71,'petalRim':1.19,'pollen':1.83}
            if mat in emission:
                m['extras']={'glow':emission[mat]}
            materials[mat]=len(materials)
            gltf['materials'].append(m)
        pos,fs,ns,cs,uv = zip(*chunks)
        p = np.concatenate(pos)
        n = np.concatenate(ns)
        rgb = np.clip(np.concatenate(cs)/255,0,1)
        linear = np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
        if mat=='sky':
            k = np.clip(p[:,2:3]/48,0,1)
            linear = [1,.55,.91]*(1-k)+[.39,.157,.85]*k
        offsets = np.cumsum([0]+[len(v) for v in pos[:-1]])
        f = np.concatenate([a+b for a,b in zip(fs,offsets)])
        v0,v1,v2 = p[f].transpose(1,0,2)
        f = f[np.linalg.norm(np.cross(v1-v0,v2-v0),axis=1)>1e-10]
        triangles += len(f)
        alpha = np.full(len(p),255)
        if mat=='poolGlow':
            alpha = np.rint(177*np.exp(-19*np.sum((np.concatenate(uv)-.5)**2,axis=1)))
        if mat=='lanternGlow':
            r = 2*np.linalg.norm(np.concatenate(uv)-.5,axis=1)
            alpha = np.rint(255*(.43*np.exp(-5*r*r)+.215*np.exp(-((r-.353)/.131)**2))*np.clip(4-4*r,0,1))
        attrs = dict(POSITION=accessor(p[:,[0,2,1]]*[1,1,-1],'VEC3',extent=True),
                     NORMAL=accessor(n[:,[0,2,1]]*[1,1,-1],'VEC3'),
                     COLOR_0=accessor(np.column_stack((np.rint(linear*255),alpha)),'VEC4',5121))
        if uv[0] is not None:
            attrs['TEXCOORD_0']=accessor(np.concatenate(uv),'VEC2')
        idx = accessor(f.ravel(),'SCALAR',5123 if len(p)<65536 else 5125)
        num = len(gltf['nodes'])
        gltf['nodes'].append(dict(name=section+' '+mat,mesh=num))
        gltf['scenes'][0]['nodes'].append(num)
        gltf['meshes'].append(dict(primitives=[dict(material=materials[mat],indices=idx,attributes=attrs)]))
    gltf['buffers']=[dict(byteLength=len(binary))]
    metadata = json.dumps(gltf,separators=(',',':'),allow_nan=False).encode()
    metadata += b' '*(-len(metadata)%4)
    header = struct.pack('<4sIII4s',b'glTF',2,28+len(metadata)+len(binary),len(metadata),b'JSON')
    (root/'models/25.glb').write_bytes(header+metadata+struct.pack('<I4s',len(binary),b'BIN\0')+binary)
    pitch = -.0195
    camera = dict(position=[0,1.33,8.13],quaternion=[sin(pitch/2),0,0,cos(pitch/2)],fov=34.4,shift=[0,0])
    (root/'models/25.json').write_text(json.dumps(dict(camera=camera),indent=2)+'\n', encoding='utf8')
    print(triangles, 'triangles,', len(binary),'bytes')


if __name__ == '__main__':
    catalog = json.loads((root/'models/scenes.json').read_text(encoding='utf8'))
    if not any(s['code']=='25' and s['id']=='moongate' for s in catalog):
        raise RuntimeError('Verify the album entry before exporting scene 25')
    court()
    gate()
    garden()
    export()
