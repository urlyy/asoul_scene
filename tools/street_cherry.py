"""The first three pairs of cherry trees and the three smaller street trees."""
from math import sin, cos, sqrt, tau
from street_florets import shoot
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
            lit_scale = min(1., .68 + 4.64*r)
            depth = r*lit_scale*(1+.063*cos(3.5*j+i*.38)+.041*sin(j*.841+z))
            row.append((x+nx*depth,y+ny*depth,z+nz*depth))
            warm = max(0.,-.7*ny+.35*nx+.52*nz)
            shade = min(1.,.86+.1*sin(8*j+z)+.081*cos(4*j-z))
            lit = (.31+.75*warm)*shade*(.82 if z>3.61 else 1.)
            reflected=max(0,1-r/.071)*max(0,min(1,(z-3.05)/1.45))
            colors.append('%02x%02x%02x'%(int(31+51*lit+29*reflected),
                          int(24+26*lit+16*reflected),int(10+12*lit+17*reflected)))
        if i:
            for j in range(n):
                g.face((old[j-1],old[j],row[j],row[j-1]),
                       (prev[j-1],prev[j],colors[j],colors[j-1]),False)
        old,prev=row,colors
    g.face(row,colors,False)


def cluster(g,p,a,e,wide,tone,low,margin):
    """Fit a flowering twig to the clearance around the lamps and facades."""
    x,y,z=p
    f,s=cos(a),sin(a)
    if g.origin[1]>-20 and abs(x)<4.46 and -16.2<y<-.13 and z>3.59:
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
    if g.origin[1]<-20:
        if z<4.54 and e<.34: return
        wide *= .655 if z<5.65 else .79
    if -11.7<y<-8.25 and 0<x<3.85:
        if x<3.61 and z<5.58 and e<.94: return
        if z < 5.11 and x<3.33: return
        if z < 4.76 and cos(a)<-.2: return
        if z < 5.8 and x<3.34: wide*=.57
    # Keep the overhang above the inner curved arm, with side branches
    # turning away from its shaft. Retain the foliage on the far tree.
    if -11.7<y<-6.35 and 2.36<x<4.34:
        if z>5.48 and e<.33: e=.42
        if x<3.97 and 4.5<z<5.48:
            if x>3.28 or e<.55:return
            wide*=.56
        if x>=3.97 and f<-.3 and z<5.38:wide*=.7
    rim = x>5.10 and y<-14.55
    if y<-16.5 and 4.8<x<5.36 and z>5.16:
        return
    if rim and (z<5.11 or (z<5.49 and e<.065)):
        return
    if rim:
        wide *= .834
        if e<.04: e=.11
    if y<-16.45 and rim and x+wide*min(f*.68,0)<5.31 and z>5.34:
        return
    if y<-12.82 and 0<x<2.54 and z<5.91:
        return
    if y<-15 and x< -5 and z<5.21 and e<.36:return
    shoot(g,p,a,e,wide,tone,rim)


def shelter_tree(side, depth, height):
    # Long arm towards the bench, shorter return towards the street.
    return .58*side+.815*depth, -.815*side+.58*depth, height


def shelter_forks():
    # The first stem turns across the roofline and only then climbs.
    stem = [(.06,.03,2.78), (.015,-.15,4.12), (-.4,-.21,4.33),
            (-.89,-.26,4.58), (-1.03,-.19,5.04), (-.97,-.28,5.67), (-1.14,-.04,6.71)]
    leaders = [
        (7,[(-1.37,.14,4.84),(-1.72,.42,5.12),(-1.86,.50,5.62),
            (-2.23,.64,5.8),(-2.83,.69,5.91)]),
        (5,[(.23,-.21,4.79),(.68,-.08,5.22),(1.18,-.04,5.93)]),
        (8,[(-.57,.27,5.41),(-.31,.48,5.92),(-.43,.56,6.47),(-.9,.43,7.36)]),
        (8,[(-1.13,-.61,5.7),(-1.33,-.78,6.36),(-1.25,-.55,6.98)]),
        (10,[(-1.02,.06,7.32),(-1.18,.18,7.89)])]
    # Separate side and rear lobes leave the older wood visible at the fork.
    tips = [
        (-1.43,1.08,4.66),(-1.74,1.35,4.78),(-1.73,.68,5.48),
        (-2.45,1.09,5.98),(-2.36,.18,5.03),(-2.94,.24,5.9),
        (.42,.84,4.87),(.9,-.59,5.82),(1.66,.38,5.24),
        (-.47,1.04,5.24),(-.27,.83,6.12),(-.67,.41,6.92),
        (-1.56,-.89,5.88),(-1.52,-.19,6.85),(-1.85,-.67,6.05),
        (-.99,.61,6.85),(-1.14,-.15,7.53),(-1.4,.72,7.1)]
    return ([shelter_tree(*p) for p in stem], leaders,
            [shelter_tree(*p) for p in tips])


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
        rad=.136 if station else .147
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
        if stop:
            h += max(0.,h-4.)*(.246 if station else .12)
        return xx,yy,h*scale
    lean=.06*sin(phase)
    stem=[(x,y,.16),(x,y,.31)]
    for u,v,h in ((-.07,.02,1.19),(.03,.03,2.11),(.29,.07,2.75),
                  (.49,.09,3.37),(.48,.13,3.96),(.65,.34,4.37),
                  (.59,.56,4.91),(.37,.61,5.64),(.69,.8,6.23)):
        if stop:
            u,v=u*.96,v+.17
        stem.append(position(u+lean*(h-1),v,h))
    near_right = front and inward<0
    middle = not stop and x>0 and row==1
    inner = not stop and x>0 and row==2
    if middle:
        stem[3:9] = [(4.74,-8.64,2.18),(4.36,-8.54,2.78),(3.98,-8.47,3.82),
                     (3.98,-8.46,4.19),(3.86,-8.58,4.86),(3.95,-8.69,5.42)]
    if station:
        stem[4:], shelter_arms, shelter_tips = shelter_forks()
    if near_right:
        # The first fork splits below the cross-arm. The outer limb, seen
        # against the red wall, runs back up behind the nearest lamppost.
        stem[4:10] = [(5.13,-16.14,2.83),(4.68,-15.97,3.85),(4.81,-15.97,4.42),
                      (4.77,-16.,5.05),(4.9,-15.82,5.56),(5.06,-15.75,5.98)]
    limb(g,stem,[rad*r for r in (1.38,1.07,.96,.88,.815,.728,.608,.516,.407,.265,.163)],12)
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
    if station:
        leaders=shelter_arms
    arms=[]
    gauges=[]
    for root,pts in leaders:
        orient=shelter_tree if station else twist
        nodes=[stem[root]]+[orient(*p) for p in pts]
        if inner and len(arms)==1:
            nodes[1:] = [(4.39,-1.46,4.82),(4.66,-1.85,5.24),(5.37,-2.13,5.8)]
        if middle and len(arms)==3:
            nodes[1:] = [(4.32,-8.42,5.54),(4.15,-7.89,6.04),(3.28,-7.85,6.46)]
        if middle and len(arms)==1:
            nodes[1:] = [(4.06,-8.63,4.51),(4.61,-8.56,4.83),(5.45,-8.13,5.27)]
        if middle and not arms:
            nodes[1:] = [(3.32,-8.87,4.29),(3.12,-9.09,4.44),(2.94,-9.21,4.49),
                         (2.32,-9.34,4.54),(1.61,-9.56,4.77)]
        if near_right and len(arms)<3:
            nodes[1:] = (
                [(4.25,-15.83,4.10),(3.73,-15.58,4.25),(3.39,-15.61,4.44),
                 (3.17,-15.35,5.0),(2.81,-15.17,5.56)],
                [(5.11,-16.3,4.34),(5.58,-16.52,4.75),(5.82,-16.66,5.33)],
                [(4.18,-15.32,5.03),(4.41,-15.16,5.52),(4.39,-14.9,6.08),(4.2,-14.7,6.44)]
            )[len(arms)]
        # Each fork carries less wood than its parent at the joint.
        # The outer leaders used to end thinner than the next twig began.
        shoulder = min(.625, {6:.585,7:.49,8:.38,9:.25,10:.145}.get(root,.625))
        sizes = [rad*(shoulder+(min(.205,.7*shoulder)-shoulder)*i/len(pts))
                 for i in range(len(nodes))]
        gauges.append(sizes)
        limb(g,nodes,sizes,9)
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
        if station:
            end = shelter_tips[j]
        elif stop and g.origin[0]>45 and j in (5,10,14):
            end=(end[0]-.62,end[1]+.59,end[2]+(.6 if j==14 else .33))
        elif stop and g.origin[0]<45 and j in (5,7,9):
            end=(end[0]-.24,end[1]+.22,end[2]-(.32 if j==5 else .08))
        if middle:
            # Expose the wall between the two crowns behind the lamp.
            end={0:(3.01,-9.18,4.98),2:(2.67,-10.33,5.03),
                 6:(5.47,-8.55,5.04),9:(3.69,-10.93,5.73),
                 12:(4.71,-7.51,5.91),13:(3.78,-7.82,6.48),
                 14:(2.83,-8.71,6.31)}.get(j,end)
        if inner:
            end={6:(4.43,-1.58,5.67),7:(5.31,-2.32,5.86),8:(5.17,-2.85,5.92)}.get(j,end)
        if near_right:
            end={0:(4.12,-15.53,5.1),1:(3.84,-14.36,5.0),4:(3.28,-14.14,5.41),
                 5:(2.47,-14.88,6.13),6:(5.55,-16.51,5.46),7:(5.71,-16.63,5.82),
                 8:(5.66,-17.26,5.66)}.get(j,end)
        if middle and j in (3,4,5):
            end={3:(2.42,-10.27,5.04),4:(2.08,-10.41,4.86),5:(1.72,-10.15,4.78)}[j]
        def joint(t):
            return tuple(a+(b-a)*t+rng.uniform(-.171,.171) for a,b in zip(base,end))
        m,n=joint(.34),joint(.73)
        thick=min(.054,.93*gauges[parent][k])
        taper=(thick,.73*thick,.48*thick,.32*thick)
        limb(g,(base,m,n,end),taper,6)
        for i in range(5):
            start=(m,n,end,n,end)[i]
            angle=phase+j*2.4+rng.uniform(-2.54,2.54)
            d=rng.uniform(.19,.67)
            if station:
                d*=.52 if j in (11,13,16,17) else .76
            if (inner and j in (6,7,8)) or (middle and j==0): d*=.72
            fall=i==3 or (i==1 and j%3==0)
            rise=rng.uniform(-.21,.11) if fall else rng.uniform(.18,.54)
            gap=min(start[1],y+.364) if front and parent!=1 else -1e6
            cap=margin-.138 if margin else 1e6
            tip=(min(cap,max(-cap,start[0]+cos(angle)*d)),max(gap,start[1]+d*sin(angle)),start[2]+rise)
            if near_right and parent==1:
                tip=(max(5.41,tip[0]),max(-16.64,tip[1]),tip[2])
            if middle and j in (0,2):
                tip=(min(3.01,tip[0]),tip[1],tip[2])
            if middle and j==9:
                tip=(max(3.98,tip[0]),tip[1],tip[2])
            if middle and j in (3,4,5):
                tip=(tip[0],tip[1],min(5.08,tip[2]))
            elbow=tuple(.58*b+.42*a for a,b in zip(start,tip))
            elbow=(elbow[0]-.03,elbow[1]+.041,elbow[2]+.078)
            gauge=min(.017,.88*taper[(1,2,3,2,3)[i]])
            limb(g,[start,elbow,tip],[gauge,gauge*.64,gauge*.28],5)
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
                if station:
                    if j in (10,11,13,16,17) and (i+2*t+j)%5==2:continue
                    if j in (0,1,2,4,6,9,12) and (up<0 or (i+t)%4==2): continue
                    if j in (11,13,16,17): width*=.78
                    if j in (0,1,4,6,12): width*=.85
                elif stop:
                    if g.origin[0]<45 and j in (0,1,6,7,8,15,16) and (i+t)%3!=1:continue
                    if g.origin[0]>45 and j in (13,15,16,17):width*=.73
                    if g.origin[0]<45 and (t+2*j+i)%4==0:continue
                elif middle and j in (0,6,9):
                    if up<0 or (i+t)%5==2:continue
                    width*=.82
                elif inner and j in (6,7,8):
                    if up<0 or (i+t)%4==2:continue
                    width*=.8
                # Stagger the open parts of the leading sprays. Keep the
                # outer fringe independent from the denser interior.
                if near_right and parent!=1 and (i+3*t+2*j)%7==1:continue
                if front and parent==1 and t==1 and inward>0:
                    up=-.82
                    width*=1.17
                back=.046*t+.014*(1+sin(phase+a))
                root=tuple(b+(c-b)*back for b,c in zip(tip,elbow))
                cluster(g,root,a,up,width,grade,min(root[1]-.105,gap-.108),margin)
        if not stop and parent in (0,2,3) and j%2==0 and not (middle and j==0):
            for k,root in enumerate((m,n)):
                for t in range(3):
                    angle=phase+1.825*j+2.18*t+k
                    cluster(g,root,angle,.697+.227*sin(angle),
                            .74+.16*cos(angle),1+(k+t)%2,-1e6,margin)
        if not stop and ((front and parent==1 and inward>0) or (not front and j in (0,2,4,6,9,11,14))):
            if (middle and j in (0,6,9)) or (inner and j==6): continue
            # Sprays on the older lateral forks droop below the main canopy.
            for l,start in enumerate((base,m,n)):
                a=phase+j*2.1+l*1.78
                for t in range(4):
                    heading=a+t*1.63
                    size=.941+.224*cos(heading+phase)
                    cluster(g,start,heading,-.61 if t==1 else .48+.29*sin(heading),
                            size,(l+t)%2,-1e5,5.988 if front and x<0 else None)
    if near_right:
        for p, a, e in [(arms[1][2],.12,.88), (arms[1][3],-.64,.71),
                        (arms[1][3],-1.33,.78), (arms[1][2],-1.84,.74)]:
            shoot(g,p,a,e,.767,2,True)
        # Low shaded spur below the outer fork, with the main bough visible.
        for k in range(9):
            a=k*2.4
            shoot(g,(4.67,-16.21,5.07),a,.41+.38*sin(a),.775+.13*cos(a),0)
        for k in range(6):
            a=k*.46+1.85
            shoot(g,stem[6],a,.59+.22*sin(a),.78,0)
        for i,base in enumerate([arms[0][1],arms[0][2],stem[6]]):
            end = [(4.02,-15.55,4.75),(3.87,-15.20,4.82),(4.67,-16.21,5.07)][i]
            limb(g,(base,end),(.031,.008),6)
            for j in range(5):
                shoot(g,end,i+j*2.4,.28+.49*sin(i+j),.63+.1*cos(j),0)
        # One fork turns upwards on the near face of the crown.
        limb(g,[arms[0][1],(4.04,-16.1,4.63),(4.34,-16.43,5.37),
                (4.33,-16.52,5.88),(4.16,-16.51,6.05)],
             [.064,.055,.055,.042,.015],7)
        # Fork sweeping forward through the flowers towards the street.
        peak=(2.47,-16.48,5.62)
        limb(g,[arms[0][3],(2.9,-16.15,4.76),(2.66,-16.41,4.89),
                (2.73,-16.47,5.24),peak,(2.17,-16.44,5.78)],
             [.052,.043,.04,.034,.026,.009],8)
        limb(g,[(2.73,-16.47,5.24),(2.94,-16.41,5.47),(3.03,-16.3,5.79)],
             [.033,.02,.007],6)
        # Irregular pendants on the underside, separate from the high crown.
        for start,tip,size in [
            (arms[0][3],(3.26,-16.23,4.83),.72),
            (arms[0][4],(2.79,-16.46,4.86),.61),
            (stem[6],(4.49,-16.18,4.56),.77),
            (arms[1][1],(5.36,-16.24,4.96),.69)]:
            limb(g,(start,tip),(.023,.009),5)
            for j in range(8):
                a=j*2.4+tip[0]
                shoot(g,tip,a,.23+.57*sin(a),size+.08*cos(j),j%2)
        for k in range(8):
            shoot(g,(4.04,-16.1,4.63),k*2.4,.41+.19*sin(k),.69,1)
    if front and inward>0:
        foot=arms[1][1]
        end=(-5.71,-16.01,5.14)
        limb(g,[foot,end],(.034,.009),5)
        for j in range(12):
            shoot(g,end,j*2.4,.51+.41*sin(j),.84+.14*cos(j),1)
    if front:
        # The leading twig shows above the double display in the long shot.
        p=stem[-1]
        q=(p[0]+inward*.73,p[1]+.12,p[2]+.84)
        r=(q[0]+inward*.37,q[1]+.29,q[2]+.74)
        limb(g,(p,q,r),(.021,.015,.008),6)
        for j,point in enumerate((q,r,tuple(.54*x+.46*y for x,y in zip(q,r)))):
            for k in range(10 if j<2 else 5):
                a=k*2.4+phase
                shoot(g,point,a,.29+.52*sin(a),1.06+.202*cos(a),1+(k+j)%2)
        p=arms[2][-1]
        q=(inward*-1.23,-14.82,6.77)
        b=(inward*-2.03,-14.63,6.47)
        limb(g,(p,b,q),(.024,.017,.008),6)
        for loc in [b,q,tuple(.43*x+.57*y for x,y in zip(b,q))]:
            for j in range(10 if loc in (q,b) else 5):
                shoot(g,loc,phase+j*2.4,.39+.45*cos(j),.819+.13*cos(j*2),1+j%2)
    if station:
        head=arms[4][-1]
        # Place the soft trailing clusters on the far side of the fork.
        for base,side,depth,z in ((arms[2][1],-.43,.9,4.89),(arms[2][1],-.13,1.18,5.48),
                                   (arms[2][1],-.56,-.56,5.66),(arms[1][2],.77,.84,5.36),(arms[1][3],1.82,.73,5.13)):
            end=shelter_tree(side,depth,z)
            limb(g,[base,end],(.023,.007),5)
            for k in range(13):
                a=k*2.4+depth
                shoot(g,end,a,.08+.64*sin(a*1.8),.72+.17*sin(1.4*k),k%2)
        for i,(side,depth,z) in enumerate(((-1.58,.02,8.12),(-1.32,.22,8.32),(-1.11,.36,7.83))):
            end=shelter_tree(side,depth,z)
            limb(g,[head,end],(.011,.006),5)
            for k in range(5):
                shoot(g,end,k*2.4+i,.26+.16*k,.69+.14*sin(k+i),1+k%2)
    if middle:
        # A low fork on the wall side rises behind the trailing blossoms.
        fork=(5.18,-9.64,4.19)
        limb(g,[stem[4],(4.92,-9.03,3.14),(5.04,-9.55,3.68),fork,
                (5.4,-9.69,4.55)],[.091,.079,.067,.04,.016],8)
        for start,tip,n,light in [
            (fork,(5.58,-9.5,4.21),8,1),
            (fork,(5.06,-9.65,3.95),6,0),
            (arms[1][1],(4.46,-8.27,4.76),5,0)]:
            limb(g,[start,tip],[.026,.008],5)
            for k in range(n):
                a=2.4*k+light
                shoot(g,tip,a,.15+.53*sin(1.22*a),.67+.085*cos(a),light,True)
        # Pendant racemes under the second fork, inside the first lamp.
        elbow = (4.85,-8.93,4.32)
        bend = (4.61,-9.03,4.08)
        limb(g,[arms[1][2],elbow,bend],[.028,.019,.008],6)
        # Offset smaller tufts along the hanging stems so the ends split.
        for start,tip in [(elbow,(4.51,-9.26,4.83)),(elbow,(4.71,-9.32,4.51))]:
            limb(g,[start,tip],[.016,.007],5)
            for k in range(7):
                a=k*2.4
                shoot(g,tip,a,-.48+.41*sin(a),.68+.1*cos(a),0)
        for j,q in enumerate((elbow,bend)):
            for k in range(5):
                a = j*2.8+k*2.4
                shoot(g,q,a,-.86+.105*sin(a),.562+.188*cos(a),0,True)
