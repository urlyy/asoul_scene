"""Procedural wheat, meadow tussocks and wildflowers for scene 31."""
from functools import lru_cache
from math import ceil, cos, pi, sin, sqrt, tau
from random import Random

import cv2
import numpy as np
import scene31_mesh as m


def _tuft_texture(cereal, seed):
    """Paint individual blades and spikelets, with room for filtering at tile edges."""
    rng = Random(seed)
    u = rng.uniform
    n = 512
    rgba = np.zeros((n, n, 4), np.uint8)

    def fill(points, color):
        xy = np.rint(np.array(points) * n).astype(np.int32)
        cv2.fillPoly(rgba, [xy], (*color, 255))

    def blade(x, y, h, dx, w, color):
        # Broad, arched blades curl back towards their tips.
        t = x + dx
        a = x + dx*.18
        b = x + dx*.57
        c = y - h*.48
        d = y - h*.87
        fill([(x-w*.3, y), (a-w*.53, c), (b-w*.24, d), (t, y-h),
              (b+w*.24, d), (a+w*.53, c), (x+w*.3, y)], color)
        fill([(x, y), (a, c), (b, d), (t, y-h), (b+w*.21, d),
              (a+w*.41, c)], color*1.04)

    if cereal:
        for i in range(16):
            x = .17 + (i+u(-.4, .4))*.044
            dx = u(-.09, .09)
            top = u(.08, .307)
            h = u(.213, .322)
            j = u(-.044, .077)
            k = x+dx
            base = top+h
            # Reed-green stems continue through the first grains.
            fill([(x-.009, 1), (k-.006, base-.03), (k+.006, base-.03),
                  (x+.009, 1)], np.array([160, 197, 110])*u(.925,1.05))
            grain = np.array([247,220,104] if seed>=3102 else [247,213,69]) * u(.922,1.033)
            fill([(k-.015, base-.01), (k+j-.007, top), (k+j+.007, top),
                  (k+.015, base-.01)], grain*.93)
            for row in range(6):
                for side in (-1,1):
                    f = (row + side*.11)/6
                    a, b = k+j*f, base-f*h
                    w = side*(.027 - f*f*.012)
                    fill([(a, b), (a+w*.86+j/11, b-.012),
                          (a+w+j/6, b-.042), (a+j/5, b-.031)],
                         grain*(.93 + .1*f + .024*side))
            fill([(k+j-.008, top), (k+j, top-.034), (k+j+.009, top+.004)], grain)
            for sign in (-1,1):
                blade(x+dx*.53, .59, u(.13,.27), sign*u(.05,.15),
                      u(.022,.046), np.array([157,197,116])*u(.922,1.06))

    # Individual crowns leave air between the roots. Short leaves spread
    # horizontally beyond each crown while the tallest shoots stay central.
    for i in range(6):
        center = .18 + i*.129 + u(-.027,.027)
        reach = u(.62,.94) - .24*abs(center-.5)
        for _ in range(9 if cereal else 11):
            x = center + u(-.028,.028)
            dx = u(-.143,.143)
            if cereal:
                color = np.array([161,201,114])*u(.91,1.065)
                blade(x,1,u(.19,.625),dx,u(.021,.045),color)
            else:
                color = np.array([201,218,94])*u(.981,1.022)
                h = min(.948, reach*u(.68,1.27) - .67*abs(dx))
                blade(x,1,h,dx,u(.011,.034),color)
        for sign in (-1,1):
            blade(center,1,u(.12,.32),sign*u(.105,.155),u(.026,.043),
                  np.array([151,196,117] if cereal else [172,217,88])*u(.92,1.08))

    # Local occlusion at the roots. Fill the transparent texels with the
    # nearest blade colour so oblique mip samples never pick up black fringes.
    depth = np.linspace(0,1,n)[:,None,None]
    root = np.array([157,198,112] if cereal else [157,207,88])
    rgba[:,:,:3] = rgba[:,:,:3]*(1-depth**4) + root*depth**4
    rgba[:,:,3] = rgba[:,:,3]*(1-.35*depth[:,:,0]**5)
    rgba[:,-10:,:] = rgba[:,:10,:] = 0
    _, labels = cv2.distanceTransformWithLabels(
        (rgba[:,:,3] == 0).astype(np.uint8), cv2.DIST_L2, 5,
        labelType=cv2.DIST_LABEL_PIXEL)
    rgba[:,:,:3] = rgba[rgba[:,:,3] > 0,:3][labels-1]
    return rgba


@lru_cache(None)
def _material(cereal):
    name = '31 Wheat' if cereal else '31 Grass'
    tiles = [_tuft_texture(cereal, 3100+i) for i in range(4)]
    m.paint(name, np.vstack((np.hstack(tiles[:2]), np.hstack(tiles[2:]))), mask=True)
    return name


def _clump(x, y, h, w, tint, mat, rng):
    angle = rng.uniform(0, tau)
    for a in (angle, angle+rng.uniform(1.2,1.9)):
        # Independent offsets, lean and twist keep the field dense when
        # viewed down the rows or from above.
        dx, dy = cos(a)*w/2, sin(a)*w/2
        lean = h * rng.uniform(-.31,.31)
        ox, oy = -sin(a)*lean, cos(a)*lean
        sx, sy = x-ox*.29, y-oy*.29
        z = h*rng.uniform(.94,1.04)
        tx, ty = sx+ox, sy+oy
        s, t = .5*rng.randrange(2), .5*rng.randrange(2)
        if mat=='31 Wheat':
            t = .5 if x>0 else 0.
        lo, hi = s+.002, s+.498
        if rng.random()<.5:
            lo, hi = hi, lo
        uv = [(lo,t+.49), (hi,t+.49), (hi,t+.002), (lo,t+.002)]
        m.face([(sx-dx,sy-dy,-.009), (sx+dx,sy+dy,-.009),
                (tx+dx,ty+dy,z), (tx-dx,ty-dy,z)], tint, mat, uv)


def _ear(x, y, height, tint, rng):
    """Solid individual ears break the silhouettes along the field edges."""
    a = rng.uniform(0,tau)
    dx, dy = .10*cos(a), .10*sin(a)
    p = np.array((x,y,-.01))
    q = np.array((x+dx, y+dy, height*.80))
    tip = q + (.65*dx,.65*dy,height*.20)
    m.rod(p, q, .006, '99c773', n=3, taper=.72)
    col = tint * (.91,.83,.30)
    ring = [np.array([cos(a+i*pi/2),sin(a+i*pi/2),0])*.018 for i in range(4)]
    bottom = q+(tip-q)*.2
    top = q+(tip-q)*.69
    for i,d in enumerate(ring):
        e = ring[i-1]
        c = col * (.97+.045*sin(a+i*pi/2))
        m.face((q, bottom+d, bottom+e), c*.94)
        m.face((bottom+e,bottom+d,top+d*.87,top+e*.87),c)
        m.face((top+e*.87,top+d*.87,tip), c*1.05)
    for sign in (-1,1):
        base = p + (q-p)*rng.uniform(.28,.52)
        mid = base + (sign*dx*.65,sign*dy*.65,.15)
        side = np.array((-dy*.22,dx*.22,0))
        end = mid + (sign*dx,sign*dy,.064)
        m.face([base,mid+side,end,mid-side], '97c675')


def wheat(x1, x2, y1, y2, seed=1):
    rng = Random(seed)
    mat = _material(True)
    m.group('31 Wheat')
    nx, ny = ceil((x2-x1)/.38), ceil((y2-y1)/.38)
    for j in range(ny):
        for i in range(nx):
            x = x1 + (i+rng.uniform(.14,.86))*(x2-x1)/nx
            y = y1 + (j+rng.uniform(.14,.86))*(y2-y1)/ny
            d = (y-y1)/(y2-y1)
            wave = sin(x*1.4+y*.89) + .6*sin(x*.86-y*1.5)
            cluster = sin(x*5+y*.92)*sin(y*3.46-x*.86)
            rise = min(.27,max(0,abs(x)-5)*.031)
            rise -= .147*min(1.,max(0.,(x+14)*.23)) if x<0 else .132
            rise -= .117*max(0.,1.-abs(x+9)*.196)
            if seed==36:
                rise -= .25+.076*sin(x*4.1)
            elif seed==40:
                rise -= .434+.069*sin(x*3.14)
            h = (1.145 + rise - .164*d + .074*wave + .096*cluster) * rng.uniform(.855,1.106)
            # Cooler lower leaves on the shaded side of the path.
            shade = max(0,d-.42)/.58
            tint = np.array((253, 250-30*shade, 250)) * rng.uniform(.964,1.02)
            tint *= (1+.043*cluster,1+.062*cluster+.032*wave,1+.044*wave)
            if x>0:
                tint *= (1,1.022,1)
            _clump(x,y,h,rng.uniform(.74,.95),tint,mat,rng)
            if min(i, nx-i-1, j, ny-j-1)<3 or rng.random()<.095:
                _ear(x,y,h*rng.uniform(.86,1.01),tint,rng)


def grass(x, y, r, seed=1):
    rng = Random(seed)
    mat = _material(False)
    m.group('31 Meadow')
    count = max(1,ceil(pi*r*r*10))
    a = rng.uniform(0,tau)
    for i in range(count):
        # Golden-angle spacing with jitter and a shorter, open fringe.
        t = sqrt((i+.5)/count)
        a += 2.4 + rng.uniform(-.09,.09)
        reach = r*t + t**4*rng.uniform(-.07,.14)
        px,py = x+reach*cos(a),y+reach*sin(a)
        if 10.2<py<13.5 and 0<px<3.99:
            px += 1.13*sin((py-10.2)*pi/3.3)
        wave = sin(px*1.3+py*.72) + sin(py*1.66-px*.43)
        h = (.317 + .059*wave + .034*sin(px*7+py*1.57))*(1-.72*t**5)*rng.uniform(.66,1.24)
        if (px<0 and 18.8<py<20. or px>0 and 20.4<py<21.3):
            h *= .54
        warm = .5+.25*(sin(px*.91+py*.66)+cos(px*.29-py*.83))
        yellow = min(1.,max(0.,(-px-3.18)*.3))
        tint = (199+29*warm+37*yellow, rng.uniform(239,249), rng.uniform(239,252)-21*yellow)
        if -10.3<px<-8.44 and 14.9<py<16.4:
            h *= .41
        _clump(px,py,h,min(2.1*h,rng.uniform(.43,.69)*(1-.37*t**4)),tint,mat,rng)
        if t>.76 and i%2:
            # Scatter a few shorter, greener tufts outside the broad stems.
            reach += rng.uniform(.02,.41)
            _clump(px+.12*cos(a),py+.12*sin(a),rng.uniform(.058,.138),
                   rng.uniform(.19,.37), (221,242,250), mat, rng)


def bank_grass():
    """A few longer, bent leaves on the south verge of the crossing."""
    m.group('31 Meadow')
    rng = Random(3201)
    for x,y,h,num in [(-3.16,6.52,.246,21),(-2.94,6.21,.348,18),
                      (-2.79,6.08,.267,16),(-2.56,5.91,.249,7)]:
        for i in range(num):
            a = rng.uniform(0,tau)
            out = np.array((cos(a),sin(a),0.))
            half = np.array((-sin(a),cos(a),0.))*rng.uniform(.006,.012)
            foot = np.array([x,y,-.006])+out*rng.uniform(0.,.058)
            up = np.array([0.,0.,h*rng.uniform(.66,1.)])
            curl = out*rng.uniform(.024,.097)
            bend = foot+up*.54+curl*.32
            tip = foot+up+curl
            base = np.array([129,185,78])
            blade = np.array([188,218,79])*rng.uniform(.953,1.06)
            m.face([foot-half,foot+half,bend+half,bend-half],[base,base,blade,blade])
            m.face([bend-half,bend+half,tip],[blade,blade,blade*1.063])


def clear_rails(runs):
    """Keep each pair of crossed blade sprays together, outside the timber."""
    key = ('31 Meadow','31 Grass')
    vertices,colors,uv,index = m.groups[key]
    points = np.asarray(vertices).reshape(-1,8,3)
    # Draw the isolated tips at the gateposts back into the crop line.
    x,y,_ = points.mean(1).T
    near = (np.hypot(x-3.49,y-25.2)<.86)|(np.hypot(x-3.73,y-29.3)<.87)
    behind = near & (points[:,:,2].max(1)<.18)
    points[behind,:,0] += 1.12
    edges = []
    for run in runs:
        for a,b in zip(run,run[1:]):
            d = np.subtract(b,a)
            length = np.linalg.norm(d)
            dx,dy = d/length
            edges.append((a,np.array([[dx,-dy],[dy,dx]]),length))

    def overlaps(xy):
        hits = np.zeros(len(xy),bool)
        for p,axes,length in edges:
            local = (xy-p) @ axes
            left,near = local.min(1).T
            right,far = local.max(1).T
            hits |= (left<length+.104)&(right>-.104)&(near<.181)&(far>-.143)
        return hits

    # Try the shortest offsets first. The open ground by a corner may lie
    # beyond either adjoining run, so test each candidate against both.
    todo = np.flatnonzero(overlaps(points[:,:,:2]))
    for distance in [.108,.218,.337,.478,.65,.897,1.215,1.633]:
        for angle in np.arange(10)*tau/10:
            shift = distance*np.array([cos(angle),sin(angle)])
            blocked = overlaps(points[todo,:,:2]+shift)
            points[todo[~blocked],:,:2] += shift
            todo = todo[blocked]
            if not len(todo):
                m.groups[key] = points.reshape(-1,3),colors,uv,index
                return
    raise ValueError('31: grass intersects fence')


def flowers(x, y, style='pink', seed=1):
    rng = Random(seed)
    m.group('31 Wildflowers')
    pink = style == 'pink'
    count = 3 if seed==122 else rng.randint(3,5) if pink else rng.randint(7,11)
    for j in range(count):
        base = np.array((x+rng.uniform(-.32,.32), y+rng.uniform(-.24,.24), -.01))
        if seed==122:
            base[0] = x+.31*(j-1)
        h = rng.uniform(.28,.43) if pink else rng.uniform(.21,.323)
        if seed==122:
            h *= .56
        a = rng.uniform(0,tau)
        head = base + (.06*cos(a), .06*sin(a), h)
        m.rod(base,head,.005,'7aa758',n=4,taper=.72)
        for k in range(3):
            a += 2.4
            p = base+(head-base)*(.29+k*.22)
            q = p + (.092*cos(a),.092*sin(a),.055)
            side = np.array((-.023*sin(a),.023*cos(a),0))
            mid = (p+q)*.5
            m.face([p,mid+side,q,mid-side],['719e5b','84ae62','a1c568','8db963'])
        if pink:
            r = rng.uniform(.052,.069)*(1.35 if seed==122 else 1.18)
            c = rng.choice(['f9b8d8','facddc','ffd5d9'])
            m.ball(*head,r,r,r*.94,c,n=8,rings=5)
            for k in range(7):
                a += 2.4
                center = head + r*np.array([.74*cos(a),.74*sin(a),k*.15-.25])
                m.ball(*center,r*.39,r*.39,r*.38,c,n=5,rings=3)
        else:
            m.ball(*head,.019,.019,.013,'fff9af',n=6,rings=3)
            for k in range(5):
                a += tau/5
                axis = np.array([cos(a),sin(a),.40])
                side = np.array([-sin(a),cos(a),0])*.019
                p = head + axis*.035
                m.face([head,p+side,p+axis*.017,p-side],
                       ['76d5ff','a3eefb','dcffff','a3eefb'])
