"""Street trees and beds, with individually branched flowering shoots."""
from math import cos, sin, sqrt, tau
from random import Random

from street_mesh import ring, unit


def branch(g, pts, widths, bark, n=6):
    """Continuous tapered rings follow the centreline, joined at the bends."""
    for i, ((x,y,z), r) in enumerate(zip(pts,widths)):
        p, q = pts[max(0,i-1)], pts[min(len(pts)-1,i+1)]
        a,b,c = unit(*(u-v for u,v in zip(q,p)))
        # Transport a radial vector into the new cross-section.
        if not i:
            u,v,w = (0,1,0) if abs(a)>.82 else (1,0,0)
        d = a*u+b*v+c*w
        u,v,w = unit(u-a*d,v-b*d,w-c*d)
        row = [(x+r*(u*s+(b*w-c*v)*t),y+r*(v*s+(c*u-a*w)*t),
                z+r*(w*s+(a*v-b*u)*t)) for s,t in ring(n)]
        if i:
            for j in range(n):
                g.face((old[j-1],old[j],row[j],row[j-1]),bark)
        old = row
    g.face(row,bark)


def spray(g, p, side, angle, height, mat, limit=-1e6):
    # Root of the pictured stem lies at UV (.5,.1).
    x,y,z = p
    a,b = cos(angle),sin(angle)
    c,d = sqrt(1-height*height),height
    g.panel([(x+side*(-b*u+a*c*v),max(limit,y+side*(a*u+b*c*v)),z+side*d*v)
             for u,v in ((-.5,-.1),(.5,-.1),(.5,.9),(-.5,.9))], mat)


def crown(g, rng, x, y, cherry, stop=False):
    if cherry:
        from street_cherry import blossom
        return blossom(g,rng,x,y,stop)
    wall_tree = 25.2<x<25.6 and -12.1<y<-11.8
    h = rng.uniform(5.32,6.68)
    r = rng.uniform(.085,.13)
    bark = '302326' if x==0 and y==0 else '453636'
    a = rng.random()*tau
    pts = [(x,y,.14),(x,y,.32)]
    for k, level in enumerate((1.24,2.38,3.11,3.89,4.93,5.67,6.21)):
        z = level*h/7
        sway = r*(.79+.15*k)
        pts.append((x+sway*sin(a+k*1.53),
                    y+sway*cos(a+k*1.26),z))
    branch(g,pts,[r*s for s in (1.42,1.03,.94,.91,.77,.63,.51,.35,.14)],bark,10)
    for i in range(5):
        u,v = cos(1.257*i+a), sin(1.257*i+a)
        branch(g,[(x,y,.49),(x+.16*u,y+.16*v,.19),(x+.32*u,y+.32*v,.15)],
               (r*.54,r*.41,.012),bark,5)
    b0 = rng.random()*tau
    bcount = 13
    for j in range(bcount):
        t = j/(bcount-1)
        az = b0+2.400*j
        dx,dy = cos(az),sin(az)
        spread = (.58+.42*sin(t*3.14+.32))*(1-.45*t*t)
        if j==bcount-1:
            spread = .07
        radius = 1.28*spread*rng.uniform(.82,1.13)
        if wall_tree and dy>dx:
            radius *= .562
        px = x+dx*radius
        py = y+dy*radius
        pz = (4.13+t*2.33)*h/7 + rng.uniform(-.21,.27)
        base = pts[min(len(pts)-1,3+int(4.9*t))]
        def bend(f):
            return (base[0]+(px-base[0])*f+rng.uniform(-.106,.106),
                    base[1]+(py-base[1])*f+rng.uniform(-.106,.106),
                    base[2]+(pz-base[2])*f+rng.uniform(-.141,.141))
        mid,elbow,end = bend(.34),bend(.74),(px,py,pz)
        branch(g,(base,mid,elbow,end),(.651*r,.438*r,.229*r,.018),bark)
        for i in range(4):
            stem = (mid,elbow,end,elbow,end)[i]
            ang = az+rng.uniform(-2.14,2.14)
            c,s = cos(ang),sin(ang)
            length = rng.uniform(.19,.64) * .65
            if wall_tree and s>c: length *= .54
            sx,sy,sz = stem
            qx = sx+length*c
            qz = sz+rng.uniform(.22,.64)
            ty=sy+length*s
            tip = qx,ty,qz
            branch(g,(stem,((sx+qx)*.5,sy+length*s*.67,qz-.11),tip),
                   (.021,.017,.006),bark,4)
            for k in range(4):
                f = ang+2.4*k
                shade = (qz/h-.63)*3.9+rng.uniform(-.85,.8)+.51
                light = max(0,min(2,round(shade)))
                tone = 'leaf'+str(light)
                wide = rng.uniform(.61,.90)
                spray(g,tip,wide,f,rng.uniform(.09,.99) if k else .97,tone)
    if x==0 and y==0:
        fill=Random(617)
        for i in range(24):
            a=i*2.4
            u,v=cos(a)*fill.uniform(.25,.74),sin(a)*fill.uniform(.34,.81)
            z=fill.uniform(2.56,4.61)
            tip=(u,v,z)
            branch(g,[pts[3],(u*.56,v*.38,z-.35),tip],(.037,.024,.01),bark)
            for k in range(9):
                spray(g,tip,fill.uniform(.64,1.05),a+2.4*k,fill.uniform(.15,.92),'leaf'+str(fill.choice((0,1,1,2))))


def tree_base(g,x,y):
    g.shadow(x,y,1.58,1.65,z=.115)
    g.box((x,y,.135),(.863,.864,.059),'666375')
    g.box((x,y,.165),(.785,.784,.021),'362d38')
    for i in range(4):
        for sign in (-1,1):
            u = (i-1.5)*.191
            g.box((x+.34*sign,y+u,.18),(.058,.182,.019),'58535b')
            g.box((x+u*.8,y+.34*sign,.18),(.146,.058,.019),'58535b')


def tree(g,rng,x,y,cherry=True,stop=False):
    tree_base(g,x,y)
    crown(g,rng,x,y,cherry,stop)


def hedge(g,rng,x,y,across=False):
    length,width = (2.4,.9) if across else (2.9,1.05)
    def span(a,b):
        return (a,b) if across else (b,a)
    g.shadow(x,y,*span(length+.45,width+.51),z=.116)
    g.box((x,y,.15),(*span(length,width),.081),'666473')
    g.box((x,y,.19),(*span(length-.10,width-.10),.021),'302d34')
    for i in range(9):
        for j in range(3):
            dx,dy = span((i-4)*(length-.56)/8,(j-1)*.217)
            p = (x+dx,y+dy,.22)
            rise = rng.uniform(.34,.50)-.025*abs(j-1)
            if across:
                rise += (.017,.265,.095,.076,.338,.112,.074,.244,.034)[i]-.041*abs(j-1)
            q = (p[0]+.024,p[1]-.024,rise)
            g.tube(p,q,.021,'443036',4,.012)
            for k in range(16):
                a = rng.random()*tau
                grade = 'leaf'+str(rng.choice((0,0,1,1,1,2)) if k>6 else 0)
                size = rng.uniform(.38,.59)
                spray(g,q if k>6 else p,size,a,rng.uniform(.26,.99),grade)


def build(g):
    rng = Random(41232)
    from street_layout import frame,pos,face_point,SHELTER,STOP_SCALE,LEVEL
    for side in (-1,1):
        x,y,_=pos(side*4.16,.058)
        for j,(u,v) in enumerate([(x,y),(side*5.24,-8.8),(side*4.86,-1.65)]):
            g.group(('东' if side>0 else '西')+'侧 · 樱树与树池')
            tree(g,rng,u,v)
        g.group('街内 · 花圃与绿篱')
        for yy in (-12.8,-5.19,1.77):
            hedge(g,rng,side*5.06,yy)
        # Keep the box grounded when trimming the leaves below the red bands.
        height=.782 if side>0 else .957
        frame(g,side*6.2,-1.65,.11*(.97-height),angle=-side*.61,size=(.952,.864,height))
        g.group('街口 · 低矮绿篱')
        hedge(g,rng,0,0,True)
        g.reset_frame()
        frame(g,z=LEVEL-.106*.92,size=.92)
        g.group('横街 · 绿树与树池')
        for i in range(4):
            x=36.15+8.3*i
            tree(g,rng,side*x/.92,(x-37.72)/.92,False)
        g.reset_frame()
    frame(g)
    g.group('两侧 · 近街绿树与树池')
    for side in (-1,1):
        for j in range(3):
            tree(g,rng,side*(25.39+2.53*j),-11.933+2.53*j,False)
    frame(g,-36.97,-67.34,LEVEL-.106*1.667,size=(1.286,1.283,1.667))
    g.group('广场 · 绿树与树池')
    tree(g,rng,0,0,False)
    frame(g,z=LEVEL-.106)
    g.group('广场 · 绿树与树池')
    for x in (-63.62,-67.61):
        frame(g,x,-92.38-x,LEVEL-.106*.85,size=(.635,.635,.85))
        g.group('广场 · 灯牌后的绿树与树池')
        tree(g,rng,0,0,False)
    # A16 / A120: one trunk in front of the first support, a second
    # just beyond the bench. The third crown rises behind the canopy.
    for station,offset,h,spread in ((38.74,.025,.564,.724),(30.82,-4.118,.585,.854),
                                    (26.61,3.46,.654,.857)):
        u,v=face_point(*SHELTER,(station-31.09)*STOP_SCALE,offset*STOP_SCALE)
        frame(g,u,v,LEVEL-.106*h,size=(spread,spread,h))
        g.group('候车亭 · 沿路樱树与树池')
        tree(g,rng,0,0,True,True)
    g.reset_frame()
