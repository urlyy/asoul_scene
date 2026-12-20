"""Double bogie diesel for scene 24. The body is lofted in horizontal sections.
Datum at the pilot, local depth running back toward the passenger coaches.
Reference: 00:02.10 for cab, 00:06.70 for intake banks, 02:58.90 for running gear.
"""
from math import cos, sin, pi, tau, exp, sqrt, atan2
from mathutils import Vector

Y = 23.34
NOSE = -7.812
REAR = -24.90
W = 1.56
GREEN = '1f5244'
SEA = '235b53'
PEARL = '869297'
ALLOY = '87939d'
RUBBER = '1d2c38'
STEEL = '465b6d'


def patch(g, vertices, color):
    start = len(g.points)
    g.points.extend(vertices)
    g.faces.append((start,start+1,start+2,start+3))
    g.colors.extend([g.rgb(color)]*4 if isinstance(color,str) else color)


def run(g, centres, radius, color, segments=8):
    # Parallel transport the section, avoiding open mitres at hose bends.
    pts = [Vector(p) for p in centres]
    rings=[]
    normal=(pts[1]-pts[0]).orthogonal().normalized()
    for i,p in enumerate(pts):
        t=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
        second=t.cross(normal).normalized()
        normal=second.cross(t)
        rings.append([p+radius*(cos(k*tau/segments)*normal+sin(k*tau/segments)*second)
                      for k in range(segments)])
    g.loft(rings,color)


def bezier(g, ctrl, r, c, count=14):
    a,b,d,e=map(Vector,ctrl)
    run(g, [a*(1-t)**3 + 3*b*t*(1-t)**2 + 3*d*t*t*(1-t)+e*t**3
            for t in (j/count for j in range(count+1))],r,c)


# z, setback, half-width, livery on strip immediately below z
SECTIONS=[
    (2.015,.094,1.495,'122c30'),(2.056,.063,1.534,'17342e'),
    (2.106,.053,1.549,'1b4336'),(2.279,.052,1.553,GREEN),
    (2.332,.045,1.557,'205442'),(2.685,.055,1.56,'215442'),
    (2.741,.058,1.56,'225644'),(2.790,.059,1.56,'899496'),
    (2.864,.06,1.56,'265344'),(2.909,.061,1.56,'3e6759'),
    (2.988,.062,1.56,PEARL),(3.148,.065,1.56,PEARL),
    (3.405,.065,1.56,PEARL),(3.478,.066,1.56,PEARL),
    (3.562,.066,1.56,PEARL),(3.612,.069,1.56,PEARL),
    (3.648,.072,1.56,PEARL),(3.755,.094,1.56,PEARL),
    (4.142,.173,1.56,PEARL),(4.385,.221,1.547,'24665b'),
    (4.639,.273,1.534,'24665b'),(4.747,.29,1.501,'25675d'),
    (4.835,.312,1.429,'27685f'),(4.928,.363,1.305,'26675c'),
    (5.038,.504,1.073,'2c6a61'),(5.124,.665,.834,'2d695e'),
    (5.178,.805,.526,'2e695d'),(5.195,.885,.322,'316a5e')]


def section(z):
    for a,b in zip(SECTIONS,SECTIONS[1:]):
        if z<=b[0]:
            t=(z-a[0])/(b[0]-a[0])
            return a[1]+(b[1]-a[1])*t, a[2]+(b[2]-a[2])*t
    return SECTIONS[-1][1:3]


# The first long segment on either side of the centre post is a plane.
# Short bevels break from it at the A-pillars, before turning into the side.
# q, fraction of half breadth, setback, local outward direction
CHEEKS = [
    (0., 0., 0., 0.), (1/32, .034, .005, .112),
    (18/32, .608, .107, .112), (20/32, .670, .148, .394),
    (21/32, .713, .19, .548),
    (25/32, .897, .311, .53), (26/32, .93, .342, .87),
    (30/32, .991, .469, 1.19), (31/32, .998, .511, 1.41),
    (1., 1., .555, pi/2)]


def front(t,z,offset=0):
    setback,w=section(z)
    q=min(1.,abs(t))
    for a,b in zip(CHEEKS,CHEEKS[1:]):
        if q<=b[0]:
            f=(q-a[0])/(b[0]-a[0])
            width,cut,angle=(m+f*(n-m) for m,n in zip(a[1:],b[1:]))
            # The upper roof rounds off above the windscreen.
            crown=max(0.,min(1.,(z-4.69)/.46))
            cut*=1.-.27*crown
            return (NOSE-setback-cut+offset*cos(angle),
                    Y+(1 if t>=0 else -1)*(w*width+offset*sin(angle)),z)


def livery(g,metal):
    def row(z):
        _,w=section(z)
        # Both ends carry a driving cab. Reflect the rear cheek, preserving the winding.
        rim=[(x,Y-w,z) for x in (-22.97,-22.12,-16.,-13.36,-10.30,-9.48)]
        cap=[front(i/32,z) for i in range(-32,33)]
        rim.extend(cap)
        rim.extend((x,Y+w,z) for x in (-9.48,-10.30,-13.36,-16.,-22.12,-22.97))
        rim.extend((NOSE+REAR-x,y,z) for x,y,z in cap[::-1])
        return rim
    rows=[row(z) for z,*_ in SECTIONS]
    def tint(c,p):
        x,y,z=p
        # The green roof stops short of the silver cab. The highlight follows curvature.
        if z>=4.142 and (x>-10.28 or x<-22.14) and c.startswith('2') and z<4.92:
            c='849194'
        a=(.97+.068*max(0,1-abs(x+8.25)/2.9)-.09*exp(-((x+14)/3)**2))
        if z>4.14: a*=.91+.13*(z-4.14)
        return g.tone(c,a)
    for j,(lo,hi) in enumerate(zip(rows,rows[1:])):
        c=SECTIONS[j+1][3]
        for k in range(len(lo)):
            pts=(lo[k-1],lo[k],hi[k],hi[k-1])
            patch(g,pts,[tint(c,p) for p in pts])
    for ps,c in [(rows[0][::-1],'101c25'),(rows[-1],'295e53')]:
        start=len(g.points)
        g.points.extend(ps)
        g.face(tuple(range(start,len(g.points))),c,False)
    g.finish('机车 · 折面驾驶室与收肩顶盖',metal)


def sash(g,glazing):
    # Four sided nested loops, rounded in parameter space and wrapped to the sloping nose.
    # Split windscreen, clipped radii and a separate metal bead.
    def outline(mid,z,w,h,r,off):
        path=[]
        for j,(u,v) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
            for k in range(5):
                a=(j+k/4)*pi/2
                path.append((mid+(w-r*.58)*u+r*.58*cos(a),z+(h-r)*v+r*sin(a)))
            nx,ny=[(-1,1),(-1,-1),(1,-1),(1,1)][j]
            start=path[-1]
            end=(mid+nx*(w-r*.58)+r*.58*cos((j+1)*pi/2),z+ny*(h-r)+r*sin((j+1)*pi/2))
            for k in range(1,17):
                path.append(tuple(a+(b-a)*k/17 for a,b in zip(start,end)))
        return [front(t,h,off) for t,h in path]
    for s in (-1,1):
        mid=s*.290
        rings=[outline(mid,4.075,.267-d*.56,.48-d,.055-d*.56,off)
               for d,off in [(0,.004),(.015,.013),(.032,.019),(.042,.012),(.048,.009)]]
        for a,b,c in zip(rings,rings[1:],['747d80','89959a','525e62','38434a']):
            g.loft([a,b],c,False)
    g.finish('风挡 · 内嵌金属框和密封圈',g.paint('CabFrame'))
    for s in (-1,1):
        mid=s*.290
        # Leave a wide, solid return at each A-pillar.
        def vertex(u,v):
            z=4.075+v*.433
            radius=.028
            dz=max(0.,abs(v*.433)-(.433-radius))
            w=.241-.58*(radius-sqrt(max(0.,radius*radius-dz*dz)))
            return front(mid+u*w,z,.01)
        for k in range(24):
            for l in range(12):
                u,v=k/12-1,l/6-1
                quad=[(u,v),(u+1/12,v),(u+1/12,v+1/6),(u,v+1/6)]
                patch(g,[vertex(a,b) for a,b in quad],
                      [g.tone('556779',.81-.17*b+.22*abs(a)) for a,b in quad])
    g.finish('驾驶室 · 双片后倾风挡与压条',glazing)


def trim(g,mat,sill):
    # Formed sections. Each profile includes the edges turned back to the body.
    # Use the same mitres at the two short corner facets as on the windscreen.
    def wrap(profile,limit):
        def path(t):
            return [front(t,z,off) for z,off,c in profile]
        def join(a,b):
            for j,(_,_,color) in enumerate(profile[1:]):
                patch(g,[a[j],b[j],b[j+1],a[j+1]],color)
        for k in range(-limit,limit):
            join(path(k/32),path((k+1)/32))
        for s in (-1,1):
            edge=path(s*limit/32)
            start=len(g.points)
            g.points.extend(edge)
            g.face(tuple(range(start,start+len(edge))),'475255',False)

    # The shoulder forms a shallow, round-ended silver moulding below the side
    # window. Only the front portion carries the green lip and polished bead.
    shoulder=[
        (3.59,-.007,'819199','819199'), (3.583,.029,'adb1ae','8894a1'),
        (3.553,.084,'e4e2d5','8a96a4'), (3.531,.089,'abb5b2','8794a2'),
        (3.443,.079,'50666c','86919d'), (3.418,.054,'44585f','818c99'),
        (3.41,-.007,'42565b','737f8b')]
    def cross_section(t,dx=None,cap=1.):
        u=max(0.,min(1.,(abs(t)-.435)/.246))
        u=u*u*(3-2*u)
        row=[]
        for z,off,_,_ in shoulder:
            h=3.464-.022*u+(z-3.50)*(1-.16*u)*cap
            depth=off*(1-.76*u)
            if dx is None:
                row.append(front(t,h,depth))
            else:
                row.append((NOSE-dx,Y+t*(W+depth),h))
        return row,u
    def seam(a,b):
        p,m=a
        q,n=b
        for j,(_,_,f,c) in enumerate(shoulder[1:]):
            def pigment(t):
                return tuple(i*(1-t)+k*t for i,k in zip(g.rgb(f),g.rgb(c)))
            patch(g,[p[j],q[j],q[j+1],p[j+1]],
                  [pigment(m),pigment(n),pigment(n),pigment(m)])
    for k in range(-32,32):
        seam(cross_section(k/32),cross_section((k+1)/32))
    for s in (-1,1):
        edge=cross_section(s)
        for k in range(10):
            theta=k*pi/18
            new=cross_section(s,.766+.071*sin(theta),max(.015,cos(theta)))
            seam(edge,new)
            edge=new
        i=len(g.points)
        g.points.extend(edge[0])
        g.face(tuple(range(i,len(g.points))),'828c92',False)
    g.finish('驾驶室 · 银灰侧条与前窗青灰托沿',sill)
    # Pink end panel sits in a dark rebate, above a stepped aluminium ledge.
    wrap([(2.588,-.007,''),(2.579,.045,'344a48'),(2.557,.084,'785e5c'),
          (2.535,.088,'c39591'),(2.352,.088,'a47978'),(2.332,.075,'754e50'),
          (2.296,.041,'282f33'),(2.287,-.004,'253333')],22)
    wrap([(2.298,-.008,''),(2.284,.08,'354047'),(2.259,.128,'c0c2b7'),
          (2.207,.124,'a3b0ae'),(2.187,.067,'50605e'),(2.186,-.008,'304541')],21)

    # The centre stripe has a short, nearly vertical jog to the grille.
    # Carry the gray paint down to it, with no exposed green slot.
    def bend(t):
        return .213*max(0.,min(1.,(.202-abs(t))/.053))
    samples=sorted({k/32 for k in range(-32,33)} | {-.202,-.149,.149,.202})
    def stripe(t):
        h=bend(t)
        return [front(t,z,off) for z,off in
                ((3.12,.003),(3.068-h,.009),(2.921-h,.012),
                 (2.896-h,.01),(2.877-h,-.003))]
    for a,b in zip(samples,samples[1:]):
        p,q=stripe(a),stripe(b)
        for k,c in enumerate([PEARL,'aeb6b8','7a8988','324e49']):
            patch(g,[p[k],q[k],q[k+1],p[k+1]],c)
    for s in (-1,1):
        edge=stripe(s)
        for j,c in enumerate([PEARL,'aeb6b8','7a8988','324e49']):
            a,b=edge[j:j+2]
            patch(g,[a,b,(NOSE-1.587,b[1],b[2]),(NOSE-1.587,a[1],a[2])],c)
    x=NOSE

    # A flanged recess: separate outer edge, return, inner lining and back wall.
    def well(y,z,w,h,lip,depth,edge):
        def ring(dx,d):
            return [(x+dx,y+u,z+v) for u,v in
                    g.rounded(w/2-d,h/2-d,max(.007,.026-.29*d))]
        rows=[ring(u,d) for u,d in [(lip-depth,0),(lip-.011,0),(lip,.011),
              (lip,.029),(lip-.014,.042),(lip-depth+.012,.043)]]
        for a,b,c in zip(rows,rows[1:],['556868',edge,edge,'586268','35434a']):
            g.loft([a,b],c,False)
        g.box(x+lip-depth+.006,y,z,.015,w-.078,h-.078,'15202b',.009,0)
    # Sink the return into the tapered shell. The dark liner sits in front
    # of the pink panel but behind the innermost lips of the seven louvers.
    well(Y,2.584,.457,.324,.117,.247,'a8b4af')
    g.box(x+.044,Y,2.584,.012,.388,.257,'18262c',.009,0)
    for j in range(7):
        z=2.467+j*.039
        # L-section louvers overlap in projection but have open slots between them.
        contour=[(.054,z+.014),(.12,z-.003),(.12,z-.013),(.054,z+.004)]
        g.loft([[(x+u,Y+s*.191,h) for u,h in contour] for s in (-1,1)],'596564')
        g.box(x+.12,Y,z-.006,.009,.385,.009,'bbc2b5')
    for s in (-1,1):
        p=front(.47*s,2.44,.12)
        g.pole(p[0],p[1],2.303,2.696,.015,'43484a')
        for z in (2.325,2.672):
            mount=front(.47*s,z)
            g.rod(mount,(p[0]+.02,p[1],z),.017,'5a605f')
            g.rod((p[0]+.018,p[1],z),(p[0]+.032,p[1],z),.019,'969c9a',6)
    g.finish('驾驶室 · 窗台、腰线折角、通风格栅与前托边',mat)

    for s in (-1,1):
        y=Y+s*1.134
        well(y,1.967,.354,.416,.192,.198,'aeb9ba')
        # Recessed glass and stepped reflector in a square steel pocket.
        g.rod((x+.012,y,1.96),(x+.092,y,1.96),.123,'485660',24,.114)
        g.rod((x+.092,y,1.96),(x+.118,y,1.96),.111,'838c92',24,.094)
        g.rod((x+.118,y,1.96),(x+.129,y,1.96),.086,'abb6b4',24,.079)
        g.rod((x+.129,y,1.96),(x+.136,y,1.96),.078,'8b999b',24,.069)
        for dy in (-.153,.153):
            for dz in (-.177,.177):
                g.rod((x+.19,y+dy,1.967+dz),(x+.2,y+dy,1.967+dz),.008,'50595b',6)
    g.finish('前梁 · 深框灯窝与内置反光杯',mat)


def cab(g,body,glazing,under,sill):
    # Build the two ends from the same cross sections, including the flush access door.
    old=set(g.collection.objects)
    sash(g,glazing)
    # Narrow centre mullion is proud of both raked panes.
    for z,h in [(3.602,4.148),(4.148,4.555)]:
        g.loft([[front(t,k,d) for t,d in
              ((-.021,0),(-.021,.024),(-.012,.036),(.012,.036),(.021,.024),(.021,0))]
              for k in (z,h)],'93a0a0')
    g.finish('风挡 · 竖向分窗柱',body)
    trim(g,body,sill)
    for s in (-1,1):
        b=Y+s*W
        def plate(d,z,width,height,c,offset=.035,depth=.014,r=0):
            g.box(NOSE-d,b+s*offset,z,width,depth,height,c,r,1)
        d=1.922
        # The bottom of the door is part of the painted waist, not a dark vertical cut-out.
        for offset in (-.435,.435):
            plate(d+offset,3.455,.091,1.138,'556774',.021,.02,.014)
            plate(d+offset,2.594,.115,.574,'182f34',.023,.021,.012)
            plate(d+offset+.042,3.188,.014,1.718,'485c65',.035)
            plate(d+offset-.042,3.465,.012,1.127,'92a2a9',.036)
            g.pole(NOSE-d-offset,b+s*.084,2.303,4.018,.012,'798997')
            for z in (2.327,3.03,4.005):
                g.rod((NOSE-d-offset,b+s*.019,z),(NOSE-d-offset,b+s*.096,z),.017,'475865')
        plate(d,4.049,.858,.012,'596e75',.015)
        plate(d,2.328,.848,.012,'485e62',.015)
        plate(d,3.701,.486,.622,'697c85',.024,.026,.083)
        plate(d,3.701,.459,.598,'75858f',.042,.019,.074)
        plate(d-.219,3.043,.132,.04,'b6b8b7',.058,.053,.014)
        for hh in (2.74,3.14,3.839):
            plate(d+.389,hh,.031,.094,'677576',.056,.034,.011)
        # Small white Cyrillic section mark visible behind the planter.
        # The mark crosses the curved cheek. Project the paint onto that
        # section, keeping the direction of the lettering on the opposite side.
        def cheek(u,v):
            return front(s*(.852+s*u*.805),2.447+v,.009)
        for u,v,w,h in [(-.028,0,.025,.13),(.015,.054,.061,.022),(.015,.003,.061,.022),
                         (.015,-.054,.061,.022),(.033,-.025,.025,.034)]:
            patch(g,[cheek(u+i*w*.5,v+j*h*.5) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))],'cfd7d6')
        for h,z,c in [(.018,2.606,'466858'),(.032,2.083,'213b36')]:
            plate(1.127,z,.824,h,c,.014,.012)
            for k in range(9):
                t0,t1=1-k*.027,1-(k+1)*.027
                patch(g,[front(s*t,z+u*h,.012) for t,u in ((t0,-.5),(t1,-.5),(t1,.5),(t0,.5))],c)
        # Flush side frame below the visor.
        plate(.99,3.84,.899,.662,'89969f',-.012,.068,.048)
        plate(.99,3.846,.869,.615,'adbac4',.024,.014,.042)
        g.finish('驾驶室 · 同色舱门、扶手与窗框',body)
        plate(d,3.701,.431,.57,'667889',.056,.012,.067)
        plate(.99,3.853,.832,.542,'506073',.035,.012,.034)
        plate(1.032,3.846,.038,.532,'8c9ca3',.049,.019)
        plate(.99,4.055,.813,.076,'39495c',.045,.012)
        g.finish('侧窗 · 烟蓝玻璃',glazing)
        # The reference only shows an outboard mirror on the platform side.
        if s<0:
            g.rod((NOSE-.644,b+s*.045,3.85),(NOSE-.497,b+s*.127,3.832),.009,'38404a')
            g.rod((NOSE-.632,b+s*.046,3.662),(NOSE-.50,b+s*.124,3.67),.009,'38404a')
            plate(.46,3.755,.092,.188,'152131',.122,.05,.012)
            g.finish('站台侧后视镜',under)

    # The green pilot is open above the low rubbing beam. Its two cheeks
    # sit behind the red buffer stops and the steel draw head.
    x=NOSE
    g.box(x-.439,Y,1.973,.863,2.804,.38,'305744',.025)
    g.box(x-.21,Y,1.491,.539,2.584,.336,'204033',.019)
    g.box(x-.301,Y,1.775,.718,2.645,.033,'1e3331',.008,0)
    # There is daylight between the lamp shelf and the drawbar carrier.
    # Twin seats support the outer corners. The centre gusset is set back.
    g.box(x-.179,Y,1.71,.456,.561,.164,'193234',.009,0)
    g.box(x-.125,Y,.779,.296,2.699,.116,'aa7b82',.015,0)
    g.box(x+.014,Y,.831,.055,2.695,.02,'b48084',.007,0)
    g.box(x-.197,Y,.638,.225,2.34,.198,'25353d',.013,0)
    g.box(x+.052,Y,1.49,.175,1.34,.34,'223e33',.014,0)
    g.box(x+.138,Y,1.49,.136,1.17,.304,'204132',.018,0)
    g.box(x+.29,Y,1.5,.332,.365,.258,'354354',.016)
    g.box(x+.462,Y-.081,1.49,.247,.398,.332,'3e495f',.035)
    g.box(x+.589,Y+.058,1.49,.152,.219,.291,'333d50',.018)
    g.pole(x+.466,Y-.102,1.648,1.706,.064,'626776',12)
    g.pole(x+.466,Y-.102,1.281,1.334,.062,'1e262e',12)
    # Stepped pilot with a cut-away on the hose side. The near inspection
    # plate is flush with the two dark slots below the hose connection.
    def pilot_row(d,lip,h):
        return [(x+u,Y+d,z) for u,z in [(-.286,h),(lip-.012,h),(lip,h+.013),
                (lip,1.294),(lip-.017,1.31),(-.286,1.31)]]
    g.loft([pilot_row(*t) for t in reversed([(-1.25,-.095,1.045),(-.95,.008,1.045),
            (-.22,.037,1.045),(.19,.022,1.051),(.35,-.036,1.053),
            (.51,-.165,1.143),(1.249,-.181,1.149)])],'234337')
    g.box(x+.032,Y-.868,1.169,.108,.609,.234,'264636',.009,0)
    for z in (1.116,1.178):
        g.box(x+.089,Y-.754,z,.014,.293,.038,'111f25',.005,0)
    g.box(x+.022,Y-.853,1.05,.123,.638,.026,'203736',.006,0)
    g.box(x-.186,Y+1.155,1.104,.119,.087,.151,'213337',.008,0)
    for s in (-1,1):
        g.box(x-.026,Y+s*1.126,1.712,.12,.087,.165,'283936',.008,0)
        g.box(x+.138,Y+s*.502,1.952,.322,.589,.388,'3e6147',.018,0)
        g.box(x+.298,Y+s*.502,1.952,.029,.472,.276,'233631',.018,0)
        g.box(x+.316,Y+s*.502,1.953,.024,.429,.229,'9f8569',.014,0)
        g.box(x+.331,Y+s*.502,2.049,.009,.415,.019,'bda583')
        g.box(x+.129,Y+s*.502,1.739,.337,.598,.038,'223432',.008,0)
        g.box(x+.135,Y+s*.502,2.153,.352,.609,.026,'658170',.007,0)
        for u in (-.26,.26):
            for h in (1.805,2.101):
                g.rod((x+.297,Y+s*.502+u,h),(x+.312,Y+s*.502+u,h),.009,'a3a68f',6)
        g.box(x-.26,Y+s*1.401,2.119,.465,.037,.047,'455f52',.009,1)

        # Short guards in faded red primer sit either side of the coupler.
        g.box(x+.163,Y+s*.617,1.517,.161,.123,.317,'254335',.009,0)
        g.box(x+.268,Y+s*.614,1.521,.069,.092,.319,'51323f',.007,0)
        for z in (1.366,1.682):
            g.box(x+.266,Y+s*.614,z,.086,.11,.021,'665964',.005,0)
            g.rod((x+.289,Y+s*.614,z),(x+.315,Y+s*.614,z),.014,'474f5d',8)
        # The narrow web brackets leave daylight above the bottom beam.
        g.box(x-.055,Y+s*.632,1.312,.348,1.29,.026,'162b2e',.006,0)
        for y in (.348,1.156):
            web=[(-.249,.826),(-.181,.826),(-.133,1.084),(-.242,1.088)]
            g.loft([[(x+u,Y+s*y+dy,z) for u,z in web] for dy in (.023,-.023)],'1b242f')
        # The elbow crosses the gap below the coupling, hugs the corner and
        # feeds a flexible return. A separate collar joins the beam fitting.
        b=Y+s*.916
        root=.173 if s<0 else .229
        g.rod((x+(.071 if s<0 else -.195),b,1.214),(x+root,b,1.214),.046,'4e303a',12)
        g.rod((x+root-.02,b,1.214),(x+root+.031,b,1.214),.039,'58313a',12)
        g.rod((x+root,b,1.097),(x+root,b,1.222),.038,'4b3137',12)
        g.pole(x+root,b,1.09,1.126,.04,'635359',12)
        if s<0:
            tail=[(root,.916,1.113),(.174,.928,1.067),(.157,.984,1.025),
                  (.156,1.006,.942),(.17,1.013,.803)]
            run(g,[(x+u,Y-dy,z) for u,dy,z in tail],.012,'241f2c',10)
            g.rod((x+.019,Y-1.013,.801),(x+.183,Y-1.013,.802),.018,'643841',10)
            u,v,h=.326,.528,.78
        else:
            tail=[(root,.916,1.113),(.249,.867,1.082),(.301,.803,1.032),
                  (.411,.701,.995),(.508,.616,.914),(.509,.598,.859),
                  (.483,.553,.814),(.419,.49,.795),(.337,.46,.786)]
            run(g,[(x+u,Y+dy,z) for u,dy,z in tail],.019,'17202c',10)
            u,v,h=tail[-1]
        g.rod((x+u-.081,Y+s*v,h),(x+u+.014,Y+s*v,h),.037,'552936',12)
        g.rod((x+u-.093,Y+s*v,h),(x+u-.064,Y+s*v,h),.046,'743742',12)
        g.box(x+u*.5-.021,Y+s*v,h,u-.065,.084,.07,'9c5657',.009,0)
    g.finish('车钩、分层前梁与制动软管',g.paint('Pilot'))
    # Opposite cab is part of the hull profile. The coach is only 44 cm away:
    # keep the close coupling but omit the extended front pilot hardware.
    for ob in list(g.collection.objects):
        if ob in old or ob.name.startswith('车钩、'): continue
        twin=g.link(ob.name+' · 另一端',ob.data)
        twin.location.x=NOSE+REAR
        twin.scale.x=-1
    g.box(REAR+.371,Y,1.736,.857,2.688,.638,'214637',.078)
    g.box(REAR+.236,Y,1.071,.36,2.612,.862,'203a39',.072)
    g.box(REAR-.141,Y,1.299,.39,.347,.351,'2f353d',.036)
    g.finish('后端梁',under)


def intake(g,s):
    # Lower cooling banks. A continuous folded surround, centre post and
    # tilted louvres sit proud of the recess, with shadow behind each lip.
    def band(x,w,profile,c):
        rows=[[(u,Y+s*(section(z)[1]+d),z) for d,z in profile] for u in (x-w/2,x+w/2)]
        g.loft(rows if s>0 else rows[::-1],c)

    def flat(x,z,w,h,depth,thick,c,r=0):
        g.box(x,Y+s*(W+depth),z,w,thick,h,c,r,1)

    mid=-11.659
    flat(mid,3.778,2.749,.832,.018,.03,'586f80',.018)
    for x in (mid-.673,mid+.673):
        flat(x,3.779,1.312,.74,.036,.016,'415768',.01)
        for j in range(9):
            step=.72/9
            z=3.422+j*step
            band(x,1.302,[(.043,z+.076),(.071,z+.026),(.071,z+.013),
                          (.063,z+.009),(.04,z+.054)],'536c7a')
    for x in (mid-1.352,mid,mid+1.352):
        flat(x,3.784,.06,.79,.055,.067,'60798a',.006)
    for z in (3.39,4.162):
        band(mid,2.744,[(.025,z-.023),(.071,z-.023),(.079,z-.013),
                         (.079,z+.014),(.069,z+.022),(.025,z+.022)],'59707f')

    # The upper air slots wrap over the shoulder. Follow the shell profile
    # for the bed, the blade edges, the edge channels and the rib returns.
    mid=-11.711
    def skin(x,w,z0,z1,off,c):
        zs=[z0]+[h for h,*_ in SECTIONS if z0<h<z1]+[z1]
        for a,b in zip(zs,zs[1:]):
            patch(g,[(x+u,Y+s*(section(h)[1]+off),h)
                     for u,h in [(-w/2,a),(w/2,a),(w/2,b),(-w/2,b)]],c)
    skin(mid,2.769,4.358,4.905,.02,'263b55')
    for j in range(14):
        z=4.378+j*.0365
        band(mid,2.706,[(.019,z+.033),(.044,z+.015),(.044,z+.006),
                        (.035,z+.004),(.018,z+.024)],'3d5874')
    for z in (4.366,4.895):
        band(mid,2.768,[(.014,z-.012),(.052,z-.012),(.057,z-.004),
                         (.057,z+.012),(.014,z+.012)],'263c52')
    for k in range(7):
        x=mid+(k-3)*.456
        w=.044 if k in (0,3,6) else .021
        levels=[4.377,4.639,4.747,4.835,4.89]
        rows=[]
        for z in levels:
            r=section(z)[1]
            rows.append([(x+u,Y+s*(r+v),z) for u,v in
                        [(-w/2,.013),(w/2,.013),(w/2,.058),(.37*w,.064),
                         (-.37*w,.064),(-w/2,.058)]])
        g.loft(rows if s>0 else rows[::-1],'4b6580')
    # Two long press lines and an overhanging folded waist rail.
    z=3.165
    band(mid,2.775,[(-.002,z-.007),(.009,z-.002),(.011,z+.003),
                     (-.002,z+.009)],'627e8b')
    band(mid,2.821,[(.001,2.739),(.062,2.739),(.079,2.754),(.079,2.799),
                     (.064,2.816),(.001,2.816)],'4a6c76')
    for x in (-13.068,-10.319):
        flat(x,3.468,.013,1.337,.013,.013,'566a71',.003)
    # Three rolled beads stop just before the handhold recess.
    for z in (2.497,2.551,2.605):
        band(-10.952,1.163,[(.001,z-.012),(.016,z-.009),(.022,z-.002),
                             (.017,z+.008),(.002,z+.011)],'355957')
    band(mid,2.81,[(.001,2.299),(.018,2.301),(.019,2.313),(.002,2.32)],'284946')


def sides(g,metal,glass):
    shutters=g.paint('CoolingBank')
    for s in (-1,1):
        intake(g,s)
        g.finish('进气室 · 斜顶通风槽、百叶与腰部折边',shutters)
        b=Y+s*W
        def plate(x,z,width,h,c,offset=.023,depth=.024,r=0.):
            g.box(x,b+s*offset,z,width,depth,h,c,r,1)
        def vent(x,z,w,h,count,shade,slat):
            plate(x,z,w+.068,h+.069,ALLOY,.021,.029,.031)
            plate(x,z,w+.01,h+.011,shade,.042,.027,.015)
            for i in range(count):
                t=(i+.5)/count
                plate(x,z+(t-.5)*h,w-.019,h/count*.68,g.tone(slat,.86+.15*(1-t)),.065,.046,.009)
        vent(-13.297,3.342,.512,.359,7,'506875','7e9398')
        vent(-14.373,2.495,.941,.494,11,'172f32','27514b')
        for z in (2.422,2.474,2.526):
            for a,w in [(-20.184,3.625),(-16.585,3.29),(-13.48,.704),(-12.481,1.059)]:
                plate(a,z,w,.022,'51776d',.026,.022,.009)
        for z in (3.021,3.069,3.119):
            plate(-17.582,z,8.863,.016,'99a8ab',.019,.023,.006)
        # Upper intake and removable access panels follow the curving roof.
        def surface(x,z,dx,dz,off,c):
            patch(g,[(a,Y+s*(section(h)[1]+off),h)
                     for a,h in [(x,z),(x+dx,z),(x+dx,z+dz),(x,z+dz)]],c)
        for j in range(12):
            surface(-14.224,4.263+.05*j,.897,.05,.015,'72879e' if j<7 else '465f70')
        g.finish('动力室 · 检修口和机身压筋',metal)
        for k in range(8):
            a=-14.314-1.016*k
            plate(a,3.683,.844,.756,'718791',.016,.025,.132)
            plate(a,3.675,.807,.719,'98a9ae',.037,.024,.121)
            plate(a,3.686,.764,.675,'394e57',.05,.021,.106)
            plate(a,3.709,.722,.605,'566e84',.064,.021,.098)
            if k in (1,2,3,5,6):
                plate(a-.059,3.71,.023,.578,'2e4259',.079,.01)
                plate(a,3.471,.613,.07,'3e5268',.08,.008)
                for dx in (-.178,.027,.199):
                    plate(a+dx,3.462,.094,.076,'717e89',.089,.01,.019)
        g.finish('动力室 · 圆角侧窗与内层立柱',glass)
        a=-15.93
        g.rod((a,b,3.328),(a,b+s*.089,3.328),.149,'93a8b6',28)
        for h,w in [(3.361,.222),(3.326,.175),(3.301,.128)]:
            plate(a,h,w,.009,'708a9d',.094,.009)
        g.finish('机身圆章',metal)
    # Raised green intake hood visible above the sloping shutters, including
    # the short step at the end of the fan bank beside the platform eave.
    g.box(-11.807,Y,5.103,2.673,2.385,.312,'255f53',.022,0)
    g.box(-11.82,Y,5.265,2.659,2.41,.035,'285e53',.008,0)
    for s in (-1,1):
        run(g,[(-10.565,Y+s*1.184,5.245),(-10.565,Y+s*1.184,5.282),
               (-10.54,Y+s*1.184,5.296),(-10.365,Y+s*1.184,5.296),
               (-10.349,Y+s*1.184,5.269),(-10.349,Y+s*1.184,4.941)],.009,'273f46')
    for x in (-22.17,-19.69,-13.215,-10.27):
        for s in (-1,1):
            run(g,[(x,Y+s*(w+.012),z) for z,_,w,_ in SECTIONS if z>4.06],.031,ALLOY)
        g.box(x,Y,5.197,.063,.65,.048,ALLOY)
    for x in (-21.27,-18.117,-14.599):
        g.box(x,Y,5.154,2.668,1.633,.164,'2d625b',.056,0)
        if x > -15:
            g.pole(x,Y,5.219,5.318,.585,'172f40',36)
            g.pole(x,Y,5.316,5.457,.613,'425a6c',36,.496)
            g.pole(x,Y,5.454,5.472,.496,'364f62',36,.453)
            continue
        g.pole(x,Y,5.221,5.301,.731,'224946',36)
        g.pole(x,Y,5.296,5.313,.66,'283d42',36)
        for k in range(-8,9):
            t=k*.069
            g.box(x+t,Y,5.327,.021,2*sqrt(.42-t*t),.026,'50666a')
        for dx in (-1.14,-.387,.387,1.14):
            for s in (-1,1): g.box(x+dx,Y+s*.805,5.167,.06,.078,.137,'264345')
    for x in (NOSE-2.86,REAR+2.86):
        g.pole(x,Y,5.15,5.265,.368,STEEL,28,.279)
    g.finish('弧顶加强箍、冷却风扇及检修盖',metal)


def underbody(g,mat,x):
    # The centre tank has a broad pressed cover with two shallow folds. The
    # space either side contains air receivers and suspended battery boxes.
    g.box(x,Y,1.87,16.03,2.073,.37,'15212a',.047,0)
    g.box(x,Y,1.668,15.58,1.123,.281,'101e28',.046,0)
    rows=[]
    for z,w,l in [(.456,.916,1.139),(.494,1.01,1.21),(.69,1.279,1.29),
                  (.869,1.365,1.32),(1.632,1.365,1.32),(1.755,1.19,1.26)]:
        rows.append([(x+u,Y+v,z) for u,v in g.rounded(l,w,.067)])
    g.loft(rows,'466274')
    for s in (-1,1):
        g.box(x,Y+s*1.371,1.295,2.632,.089,.872,'536a7a',.026,1)
        for z in (.887,1.213,1.552,1.714):
            g.box(x,Y+s*1.421,z,2.496,.023,.024,'526574',.008,0)
        for sign in (-1,1):
            a=x+sign*1.193
            g.box(a,Y+s*1.398,1.345,.122,.095,.91,'4f6372',.014,1)
            g.rod((a,Y+s*1.404,1.756),(a,Y+s*1.298,2.037),.032,'68798b')
            for z in (.977,1.697):
                g.rod((a,Y+s*1.44,z),(a,Y+s*1.462,z),.014,'7a8995',6)

            # Small service tap, receiver drain, two straps and curved feed.
            for dist,l,r in [(2.212,1.42,.219),(6.533,1.08,.182)]:
                a,b=x+dist*sign,Y+s*1.262
                z=1.861
                rings=[]
                for u,k in ((-l/2-.11,.21),(-l/2-.09,.68),(-l/2-.057,.901),
                            (-l/2,1),(l/2,1),(l/2+.057,.901),(l/2+.09,.68),(l/2+.11,.21)):
                    rings.append([(a+u,b+r*k*cos(t*tau/32),z+r*k*sin(t*tau/32)) for t in range(32)])
                g.loft(rings,'506778')
                for k in (-1,1):
                    t=a+k*l*.316
                    g.rod((t-.016,b,z),(t+.016,b,z),r+.006,'3e5666',28)
                    g.box(t,b,1.993,.054,.168,.175,'394d5a',.009)
                    g.pole(t,b,z-r-.039,z-r+.013,.019,'879397',8)
                if dist<3:
                    g.box(a-.155*sign,b+s*r,z-.039,.249,.021,.082,'273c4a',.017,1)
                    run(g,[(a-sign*(l/2+.095),b,z),(a-sign*(l/2+.174),b,z),
                           (x+sign*1.269,b,1.78),(x+sign*1.224,b,1.661)],.021,'8b969a')
            for offset,width in ((4.058,1.725),(5.898,.916)):
                a=x+sign*offset
                g.box(a,Y+s*1.16,1.918,width,.556,.311,'314656',.018,1)
                g.box(a,Y+s*1.442,1.91,width-.068,.016,.238,'354c5a',.01,1)
                for k in (-1,1):
                    g.box(a+k*(width/2-.079),Y+s*1.436,1.907,.036,.067,.292,'364554',.01,1)
            a=x+sign*5.172
            g.box(a,Y+s*1.321,1.983,.274,.329,.086,'526575',.019,1)
            g.pole(a,Y+s*1.317,1.906,1.969,.067,'72838b',10,.096)
            g.rod((a-.092,Y+s*1.317,1.914),(a+.092,Y+s*1.317,1.914),.013,'7d939a',8)
            for t in (3.937,4.237):
                g.pole(x+sign*t,Y+s*1.36,1.663,1.772,.018,'586676',8)
    g.finish('车底 · 折板油箱、电池组、风缸和气管',mat)


def wheel(g,a,s,z,r):
    # The running surface bears on the rail centre. The flange is inboard.
    cross=[(.595,.157),(.612,r-.15),(.614,r+.026),(.631,r+.04),
           (.652,r+.04),(.665,r+.024),(.675,r),(.776,r),(.801,r-.014),
           (.808,r-.064),(.808,r-.099),(.798,r-.113),(.783,r-.124),
           (.766,.367),(.794,.268),(.85,.238),(.875,.205),(.88,.158)]
    colors=['1c2c36','192736','35485a','435869','6b7886','617980',
            '657d87','79878d','506673','344754','223544','253845',
            '1b2d38','1a2d39','283843','384855','334653']
    base=len(g.points)
    n=44
    for d,radius in cross:
        for k in range(n):
            t=tau*k/n
            g.points.append((a+radius*cos(t),Y+s*d,z-s*radius*sin(t)))
    for j,c in enumerate(colors):
        for k in range(n):
            i=base+j*n
            u,v=i+k,i+(k+1)%n
            g.face((u,v,v+n,u+n),c)


def spring(g,a,b,low,high,radius,turns):
    # Close the pitch at both seats. The guide stays behind the coils.
    g.pole(a,b,low-.012,high+.015,radius*.636,'192530',16)
    for z in (low,high):
        g.pole(a,b,z-.027,z+.027,radius+.036,'435567',18)
    centers=[]
    for k in range(turns*14+1):
        t=k/(turns*14)
        ang=t*turns*tau
        lift=t-.027*sin(2*pi*t)
        centers.append((a+radius*cos(ang),b+radius*sin(ang),low+.027+(high-low-.054)*lift))
    run(g,centers,.024,'4c5868',8)


def suspension(g,a,s,sign,z):
    # Coordinates u point towards the nearest cab, d towards the outside.
    def at(u,d,h):
        return (a+sign*u,Y+s*d,h)
    def pin(u,d,h,r,length,paint,n=12):
        g.rod(at(u,d,h),at(u,d+length,h),r,paint,n)
    def link(u0,h0,u1,h1,d,w,depth,paint):
        g.beam(at(u0,d,h0),at(u1,d,h1),w,depth,paint)
    def block(u,d,h,w,depth,height,paint,rad=.013):
        g.box(*at(u,d,h),w,depth,height,paint,rad,1)

    # Raised spring behind the inboard arm, lower stack under a square keeper.
    spring(g,a-sign*.343,Y+s*1.239,.754,1.308,.111,7)
    spring(g,a+sign*.535,Y+s*1.224,.535,1.126,.15,7)
    block(-.343,1.229,1.307,.352,.274,.072,'455b68')
    block(.535,1.222,1.238,.373,.337,.17,'5d7180')
    block(.535,1.222,1.309,.437,.342,.036,'8a98a0',.006)
    block(.535,1.222,1.129,.291,.264,.06,'46596b')
    block(.535,1.224,.519,.387,.325,.086,'384f63')
    # Curved brake shoe and the slim vertical link visible beyond the spring.
    shoe=[]
    for k in range(13):
        theta=(k/12-.5)*1.22
        shoe.append([at(radius*cos(theta),d,z+radius*sin(theta))
                     for radius,d in [(.685,.659),(.751,.659),(.751,.819),(.685,.819)]])
    g.loft(shoe if s*sign>0 else shoe[::-1],'405164')
    block(.746,.891,z,.084,.231,.166,'3e5261')
    pin(.773,.763,z,.048,.281,'536775')
    pin(.773,1.041,z,.026,.022,'71808a',6)
    link(.797,1.244,.786,.779,.981,.072,.114,'556977')
    link(.786,.806,.69,.494,.981,.069,.113,'637685')
    link(.69,.491,.507,.514,1.016,.073,.133,'415569')
    pin(.79,1.019,.793,.063,.052,'526578')
    block(.783,1.146,1.252,.09,.32,.106,'475766')

    # One continuous cast arm with a bent heel leading into the axle box.
    outline=[(-.907,1.329),(-.613,1.329),(-.463,.858),(-.35,.824),
             (-.236,.835),(-.087,.915),(.17,1.149),(.254,1.211),
             (.316,1.203),(.351,1.163),(.32,1.105),(.124,.84),(.062,.778),
             (-.119,.707),(-.347,.673),(-.596,.673),(-.663,.738)]
    path=[[(a+sign*u,Y+s*d,h) for u,h in outline] for d in (1.224,1.421)]
    g.loft(path if sign*s>0 else path[::-1],'526979')
    block(-.544,1.319,.76,.239,.224,.137,'5d7281',.028)
    block(-.542,1.349,.823,.223,.166,.022,'758997',.005)
    link(.06,.838,.238,.537,1.148,.119,.188,'415668')
    link(.239,.543,.47,.515,1.149,.094,.181,'415769')
    pin(.226,1.214,.562,.057,.042,'233748')
    pin(.26,1.368,1.127,.05,.064,'6c828f')
    # Bearing cover, retaining ring and recessed central boss.
    for begin,end,r,c in ((.815,1.249,.206,'263c49'),(1.176,1.418,.223,'435768'),
                          (1.415,1.438,.184,'354957'),(1.436,1.463,.158,'536c79'),
                          (1.456,1.479,.104,'516675'),(1.478,1.496,.068,'75888b')):
        pin(0,begin,z,r,end-begin,c,24)
    for k in range(6):
        t=k*tau/6
        pin(.19*cos(t),1.406,z+.19*sin(t),.016,.031,'6c7e88',6)
    # Tie bar low down behind the hub; the two trucks are handed oppositely.
    block(-.756,1.147,1.267,.13,.137,.106,'435767')
    link(-.756,1.277,-.722,.535,1.159,.058,.063,'586879')
    pin(-.753,1.089,1.249,.036,.163,'607380')
    pin(-.722,1.12,.535,.049,.084,'465966')
    g.rod(at(-.732,1.17,.53),at(.696,1.025,.509),.017,'7b888b',10)
    # Horizontal brake cylinder, ferrules and clevis.
    for start,stop,r,c in ((-1.014,-.821,.037,'485a68'),(-.914,-.79,.059,'788895'),
                           (-.799,-.662,.084,'526879'),(-.675,-.614,.106,'38485a'),
                           (-.61,-.222,.141,'5f7282'),(-.635,-.598,.145,'728492'),
                           (-.239,-.201,.148,'435566'),(-.206,-.102,.103,'2b3b4b')):
        g.rod(at(start,1.447,1.443),at(stop,1.447,1.443),r,c,36)
    block(-.979,1.385,1.444,.123,.203,.13,'3d4e61')
    pin(-.982,1.477,1.444,.038,.043,'697c89',8)
    block(-.032,1.392,1.474,.17,.243,.214,'3f5266')
    pin(-.033,1.48,1.44,.113,.051,'2c4051',20)
    pin(-.033,1.522,1.44,.093,.047,'637b8b',20)
    pin(-.033,1.56,1.44,.037,.027,'4a5d6c',8)
    link(-.104,1.452,-.086,1.59,1.548,.039,.045,'617482')
    block(-.032,1.508,1.599,.145,.136,.034,'566979',.005)
    link(-.086,1.347,0,1.093,1.405,.052,.054,'526477')


def footsteps(g,x,s,sign):
    # The upper tread is on the locomotive. The wider lower step bolts to
    # the truck and passes outside the cylinder, with an offset at its heel.
    a=x+sign*6.533
    b=Y+s*1.592
    for k in (-1,1):
        g.box(a+.282*k,b,1.89,.047,.067,.316,'788691',.006,1)
        g.box(a+.293*k,Y+s*1.543,2.021,.135,.214,.059,'647582',.007)
        g.rod((a+.293*k,Y+s*1.641,2.021),(a+.293*k,Y+s*1.662,2.021),.015,'4a5968',6)
        g.beam((a+.282*k,b,1.79),(a+.234*k,b,1.738),.036,.059,'788d9b')
    g.box(a,b,1.733,.607,.139,.036,'788b99',.008,1)
    u,v=a-.303*sign,a+.427*sign
    b=Y+s*1.657
    for q in (u,v):
        g.box(q,Y+s*1.486,1.616,.061,.387,.053,'788b98',.009,1)
        g.rod((q,b,1.609),(q,b+s*.041,1.609),.017,'536473',8)
    g.box(u,b,1.245,.052,.08,.748,'738696',.006,1)
    g.box(v,b,1.416,.049,.074,.418,'64798b',.006,1)
    g.box(v-.084*sign,b,1.205,.215,.076,.046,'607887',.005,1)
    g.box(v-.158*sign,b,1.048,.048,.081,.327,'6b8290',.006,1)
    g.box(a-.022*sign,b,.868,.612,.166,.045,'6b8091',.012,1)
    g.box(a-.022*sign,b+s*.079,.883,.586,.012,.013,'93a6ab')
    for k in range(4):
        g.box(a-.022*sign,b+.038*(k-1.5),.894,.551,.015,.008,'576c7a')


def running_gear(g,under):
    mid=(NOSE+REAR)*.5
    z=.937
    radius=z-.265  # keep each tread on the railhead
    underbody(g,under,mid)
    mat=g.paint('TruckFrame')
    for sign in (-1,1):
        centre=mid+sign*4.761
        g.pole(centre,Y,1.481,1.834,.561,'273540',20)
        for u in (-1.06,1.06):
            g.box(centre+sign*u,Y,1.47,.338,2.337,.155,'334654',.037,0)
        for s in (-1,1):
            b=Y+s*1.139
            # Deep web, inset flange, and tapered ends of the side frame.
            profile=[(-3.19,1.286),(-3.19,1.432),(-3.062,1.571),
                     (2.849,1.571),(2.986,1.485),(2.986,1.344),
                     (2.89,1.296),(-2.832,1.296)]
            rows=[[(centre+sign*u,Y+s*d,h) for u,h in profile] for d in (.997,1.306)]
            g.loft(rows if sign*s>0 else rows[::-1],'51667b')
            g.box(centre-sign*.109,b,1.588,6.017,.364,.043,'647383',.009,1)
            g.box(centre-sign*.114,b+s*.16,1.55,5.897,.043,.06,'2c4053',.01,1)
            for u in (-1.019,1.153):
                a=centre+u*sign
                g.pole(a,b,1.601,1.794,.24,'354751',20)
                g.pole(a,b,1.603,1.64,.275,'23323e',20)
                for k in range(3):
                    g.box(a,b,1.666+k*.046,.44,.37,.022,'4c5351',.031)
            for u in (-2.836,-1.612,-.687,.559,1.434,2.615):
                g.rod((centre+sign*u,b+s*.153,1.508),(centre+sign*u,b+s*.189,1.508),.016,'728392',8)
        g.finish('转向架 · 主侧梁、横梁与旁承',mat)
        for k in (-1,0,1):
            a=centre+sign*k*2.125
            g.rod((a,Y-1.188,z),(a,Y+1.188,z),.159,'263948',16)
            g.rod((a,Y-.303,z),(a,Y+.303,z),.37,'1f3040',24)
            for s in (-1,1):
                wheel(g,a,s,z,radius)
                suspension(g,a,s,sign,z)
            g.finish('转向架 · 轮对、轴箱、悬挂与制动机构',mat)
        for s in (-1,1):
            footsteps(g,mid,s,sign)
        g.finish('驾驶室下双阶脚蹬',mat)


def build(g):
    g.group('06 ｜ 绿白双端内燃机车')
    body=g.paint('RailPaint')
    glass=g.paint('RailGlass')
    under=g.paint('Bogie')
    livery(g,body)
    cab(g,body,glass,under,g.paint('CabSill'))
    sides(g,body,glass)
    running_gear(g,under)
