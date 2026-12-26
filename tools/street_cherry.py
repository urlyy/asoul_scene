"""The first three pairs of cherry trees and the three smaller street trees."""
from math import sin, cos, sqrt, tau
from random import Random
from street_mesh import ring, unit


def limb(g, path, radii, n=9):
    """Transport a fluted section round the branch, with continuous bark shading."""
    old = prev = None
    for i, ((x,y,z),r) in enumerate(zip(path,radii)):
        p,q = path[max(0,i-1)],path[min(len(path)-1,i+1)]
        a,b,c = unit(*(u-v for u,v in zip(q,p)))
        if i == 0:
            u,v,w = (0,1,0) if abs(a)>.82 else (1,0,0)
        d = a*u+b*v+c*w
        u,v,w = unit(u-a*d,v-b*d,w-c*d)
        row,colors=[],[]
        for j,(s,t) in enumerate(ring(n)):
            nx,ny,nz = u*s+(b*w-c*v)*t,v*s+(c*u-a*w)*t,w*s+(a*v-b*u)*t
            if r<.034: lit_scale=.745
            elif r<.067: lit_scale=.89
            else: lit_scale=1.
            depth = r*lit_scale*(1+.063*cos(3.5*j+i*.38)+.041*sin(j*.841+z))
            row.append((x+nx*depth,y+ny*depth,z+nz*depth))
            warm = max(0.,-.7*ny+.35*nx+.52*nz)
            shade = min(1.,.86+.1*sin(8*j+z)+.081*cos(4*j-z))
            lit = (.31+.75*warm)*shade*(.82 if z>3.61 else 1.)
            reflected=max(0,1-r/.071)*max(0,min(1,(z-3.05)/1.45))
            colors.append('%02x%02x%02x'%(int(25+42*lit+36*reflected),
                          int(14+22*lit+12*reflected),int(20+13*lit+30*reflected)))
        if i:
            for j in range(n):
                g.face((old[j-1],old[j],row[j],row[j-1]),
                       (prev[j-1],prev[j],colors[j],colors[j-1]),False)
        old,prev=row,colors
    g.face(row,colors,False)


def cluster(g,p,a,e,wide,mat,low,margin):
    """A curved spray rooted on a twig. Narrow at the foot and irregular at the tips."""
    x,y,z=p
    f,s=cos(a),sin(a)
    if abs(x)<4.46 and -16.2<y<-.13 and z>3.59:
        # Keep the overhanging sprays above the inner lamp casings.
        depth=(y+16.55)/1.36
        height=4.79+.107*depth+.28*(3.6-abs(x))
        if z<height and (e<.22 or abs(x)<2.56): return
        if z<height+.31 and e<0:e=.232
        if abs(x)<3.78 and y<-5.34 and z<6.27+.061*y:
            if e<.57: return
            wide*=.788
    k=sqrt(1-e*e)
    def point(u,t):
        w=(u-.5)*wide
        h=(t-.095)*wide
        bow=abs(2*u-1)*wide*.141
        xx=x-w*s+f*(h*k-bow*e)
        yy=y+w*f+s*(h*k-bow*e)
        return xx,yy,z+h*e+bow*k
    # Uniformly reduce a whole spray about its own attachment. Per-vertex
    # clipping collapses the sides of adjacent sprays onto identical planes.
    at_roof=g.origin[0]>33*1.36 and g.origin[1]<-100
    extent=1.
    for u in (0,.5,1):
        for t in (0,1):
            xx,yy,_=point(u,t)
            if margin and abs(xx)>margin:
                extent=min(extent,(margin-(x if xx>0 else -x))/abs(xx-x))
            if at_roof:
                d=-sin(1.19)*xx+cos(1.19)*yy
                base=-sin(1.19)*x+cos(1.19)*y
                if base>=2.516:return
                if d>2.516:extent=min(extent,(2.516-base)/(d-base))
            if yy<low:
                extent=min(extent,(y-low)/(y-yy))
    if extent<.07:return
    wide*=extent
    left,right=point(0,0),point(0,1)
    for start,end in ((0,.5),(.5,1)):
        lo,hi=point(end,0),point(end,1)
        g.panel([left,lo,hi,right],mat,start,end)
        left,right=lo,hi


def blossom(g,rng,x,y,stop):
    # The inner avenue is the original instanced grove. The entrance trunks
    # form a lower, kinked arcade; their two lateral leaders are not radial.
    inward=1 if x<0 else -1
    front=not stop and y<-15
    row=0 if front else 1 if y<-5 else 2
    scale=rng.uniform(.974,1.026)
    rad=rng.uniform(.133,.171)
    variant=rng.choice((0,1,2))
    phase=rng.random()*tau
    curl=rng.random()*tau
    station=stop and g.origin[0]/1.36<29
    if stop:
        row=0 if station else 1
        rad=.168 if station else .147
        inward=-1
    rot=.51 if stop else 0
    def position(u,v,h):
        u+=.078*sin(curl+h)*min(1,h/2)
        # Separate the foremost arm from the street-light shaft.
        if front and u>-.28 and v<.488:
            t=min(1.,(u+.28)*3.19,max(0,(h-2.87)*2.1))
            v+=(.488-v)*t*t*(3.-2.*t)
        if stop:
            u,v=.72*u-.49,.84*v
            u+=.49*max(0,1-h/3.5)
        xx=x+inward*(cos(rot)*u-sin(rot)*v)
        yy=y+cos(rot)*v+sin(rot)*u
        if not stop: xx=max(-6.05,min(xx,(5.45 if row==1 else 6.05)))
        return xx,yy,h*scale
    lean=.06*sin(phase)
    stem=[(x,y,.16),(x,y,.31)]
    for u,v,h in ((-.07,.02,1.19),(.03,.03,2.11),(.29,.07,2.75),
                  (.49,.09,3.37),(.48,.13,3.96),(.65,.34,4.37),
                  (.59,.56,4.91),(.37,.61,5.64),(.69,.8,6.23)):
        if stop:
            u,v=u*.96,v+.17
        stem.append(position(u+lean*(h-1),v,h))
    limb(g,stem,[rad*r for r in (1.38,1.07,.96,.88,.815,.728,.608,.516,.407,.265,.097)],12)
    for j in range(5):
        a=phase+j*1.257
        limb(g,[(x,y,.462),(x+.16*cos(a),y+.16*sin(a),.203),(x+.328*cos(a),y+.328*sin(a),.16)],
             [rad*.55,rad*.354,.018],6)
    # Each leader has several bends. Preserve the windows between them
    # where the lamp heads and the lit billboard are seen through the crowns.
    leaders=[(5,[(.93,.53,3.67),(1.43,.7,3.75),(1.6,.86,4.16),(2.03,1.,4.35),(2.84,1.32,4.6)]),
             (6,[(.17,-.45,4.38),(-.33,-.66,4.55),(-.74,-1.24,5.23)]),
             (7,[(1.11,.83,4.47),(1.31,.93,4.97),(1.49,1.16,5.65),(1.88,1.21,6.12)]),
             (8,[(1.14,-.52,5.31),(1.48,-1.07,5.76),(2.04,-1.36,5.9)]),
             (9,[(.36,1.31,5.94),(.95,2.05,6.37)])]
    def twist(u,v,h):
        if row==1: u,v=u*.94,.18-v*.925
        if row==2: u,v=u*.945,.31+v*.93
        if inward<0 and not stop: v+=.72*sin(h*1.88+phase)
        if stop: v=max(-1.14,min(1.14,v*.84))
        return position(u,v,h)
    arms=[]
    for root,pts in leaders:
        nodes=[stem[root]]+[twist(*p) for p in pts]
        limb(g,nodes,[rad*(.625-.51*i/len(pts)) for i in range(len(nodes))],9)
        arms.append(nodes)
    # Joint, axial displacement from trunk, depth, tip height.
    tips=[(0,1,1.17,.22,4.58),(0,2,1.54,1.91,4.15),(0,3,2.04,1.56,5.17),
          (0,4,2.83,1.65,5.29),(0,4,2.41,2.21,4.46),(0,5,3.29,.863,5.25),
          (1,1,-.36,-.63,4.95),(1,2,-.75,-1.14,5.39),(1,3,-.55,-1.78,5.51),
          (2,1,1.93,2.15,5.47),(2,3,2.68,1.27,5.89),(2,4,2.19,1.23,6.25),
          (3,1,.93,-1.98,5.36),(3,2,1.72,-1.11,6.18),(3,3,2.58,-.52,5.8),
          (4,1,.72,1.64,6.44),(4,2,1.33,1.04,6.83),(4,2,1.76,2.18,6.52)]
    margin=(6.01 if row!=1 else 5.73) if not stop else None
    for j,(parent,k,u,v,h) in enumerate(tips):
        base=arms[parent][k]
        bend=rng.uniform(-.23,.23)
        h+=rng.uniform(-.22,.193)+.106*sin(phase+j)
        if not stop and j in (0,1,4,5):
            h+=.291 if row!=2 else .157
        end=twist(u+bend,v,h)
        def joint(t):
            return tuple(a+(b-a)*t+rng.uniform(-.171,.171) for a,b in zip(base,end))
        m,n=joint(.34),joint(.73)
        limb(g,(base,m,n,end),(.054,.038,.021,.009),6)
        for i in range(5):
            start=(m,n,end,n,end)[i]
            angle=phase+j*2.4+rng.uniform(-2.54,2.54)
            d=rng.uniform(.19,.67)
            fall=i==3 or (i==1 and j%3==0)
            rise=rng.uniform(-.21,.11) if fall else rng.uniform(.18,.54)
            gap=min(start[1],y+.364) if front and parent!=1 else -1e6
            cap=margin-.138 if margin else 1e6
            tip=(min(cap,max(-cap,start[0]+cos(angle)*d)),max(gap,start[1]+d*sin(angle)),start[2]+rise)
            elbow=tuple(.58*b+.42*a for a,b in zip(start,tip))
            limb(g,[start,(elbow[0]-.03,elbow[1]+.041,elbow[2]+.078),tip],[.017,.011,.004],4)
            for t in range(5):
                a=angle+2.4*t
                shade=(tip[2]-4.4)*.36+.48+.24*sin(variant+j*.9)+rng.uniform(-.78,.81)
                grade=min(2,max(0,round(shade)))
                width=rng.uniform(.768,1.387)*(1.09 if j in (0,1,2,6,8,9,12) else 1.)
                up=rng.uniform(.32,.98) if t else .92
                if fall and t in (1,3,4):
                    up*=-.68
                    width*=.81
                if not stop and cos(a)*inward<0:width*=.905
                if stop and station and j in (0,1,2,4) and up<0: continue
                if front and parent==1 and t==1:
                    up=-.82
                    width*=1.17
                back=.046*t+.014*sin(phase+a)
                root=tuple(b+(c-b)*back for b,c in zip(tip,elbow))
                cluster(g,root,a,up,width,'bloom'+str(grade),min(root[1]-.105,gap-.108),margin)
        if not stop and parent in (0,2,3) and j%2==0:
            for k,root in enumerate((m,n)):
                for t in range(3):
                    angle=phase+1.825*j+2.18*t+k
                    cluster(g,root,angle,.697+.227*sin(angle),
                            .74+.16*cos(angle),'bloom'+str(1+(k+t)%2),-1e6,margin)
        if not stop and ((front and parent==1) or (not front and j in (0,2,4,6,9,11,14))):
            # Sprays on the older lateral forks droop below the main canopy.
            for l,start in enumerate((base,m,n)):
                a=phase+j*2.1+l*1.78
                for t in range(4):
                    heading=a+t*1.63
                    size=.941+.224*cos(heading+phase)
                    cluster(g,start,heading,-.61 if t==1 else .48+.29*sin(heading),
                            size,'bloom'+str((l+t)%2),-1e5,None)
