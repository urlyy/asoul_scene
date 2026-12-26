"""Street 2. Sidewalk datum +.11 m. North is +Y, the original alley."""
from math import atan2, cos, sin, sqrt, pi, tau, hypot, exp
from random import Random


def platform(y):
    # The threshold at the bollards is a dropped kerb. B24 sees the
    # transverse stop bar behind it while lower B8/B88 barely clear it.
    return .149 + .851*max(0.,min(1.,(-y-9.175)/1.561))


def paving(g, pts, z, key, span, angle=0):
    c,s = cos(angle)/span,sin(angle)/span
    # The platform uses two unequal pitches, .1025 by .1255 in survey units.
    aspect=.1025/.1255 if key=='sandstone' else 1.
    g.uv([(x,y,z*platform(y) if key=='sandstone' else z) for x,y in pts],key,[(x*c+y*s,(y*c-x*s)*aspect) for x,y in pts])


def sidewalk(g,run,z):
    # Triangulate concave kerbs in XY. All faces share world-scale UVs,
    # including the splayed corners around the pedestrian landings.
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    pts=[Vector((x,y,0.)) for x,y in run]
    for triangle in tessellate_polygon([pts]):
        paving(g,[run[i] for i in triangle],z,'slate',6.28)


def rect(g,x1,y1,x2,y2,z,key,span):
    paving(g, [(x1,y1),(x2,y1),(x2,y2),(x1,y2)],z,key,span)


def line(g,p,q,w,color,z=.006):
    x,y=p
    X,Y=q
    d=hypot(y-Y,x-X)
    a,b=(y-Y)*w/(2*d),(X-x)*w/(2*d)
    pts=[(x-a,y-b),(X-a,Y-b),(X+a,Y+b),(x+a,y+b)]
    if color=='white':
        paving(g,pts,z,'paintmark',6)
    else:
        g.face([(*v,z) for v in pts],color,False)


def stripe(g,x,y1,y2,w,count):
    # A continuous film of paint, so minification covers adjacent stripes.
    g.panel([(x-w/2,y1,.005),(x+w/2,y1,.005),(x+w/2,y2,.005),(x-w/2,y2,.005)],
            'cross_side' if x else 'crossing',0,1,0,count/8)


def lane(g,x1,x2,y):
    g.panel([(x1,y-.24,.004),(x1,y+.24,.004),(x2,y+.24,.004),(x2,y-.24,.004)],
            'lane',0,1,0,abs(x2-x1)/1.7)


def curb(g,a,b,z=.11,w=.14):
    x,y=a
    X,Y=b
    angle=atan2(Y-y,X-x)
    g.box(((x+X)/2,(y+Y)/2,z*.5),(hypot(X-x,Y-y),w,z+.008),'898286',angle)


def plaza_edge(g, half, level):
    """Four continuous mitred returns, inset joints and a rounded sandstone nose."""
    rng = Random(183)
    corners=[(-half,-78.07),(half,-78.07),(half,-99.28),(-half,-99.28)]
    for a,b in zip(corners,corners[1:]+corners[:1]):
        x,y=a
        dx,dy=b[0]-x,b[1]-y
        length=hypot(dx,dy)
        dx,dy=dx/length,dy/length
        count=round(length/1.064)
        def pt(t,d,h):
            u=d+t*(length-2*d)
            return x+dx*u+dy*d,y+dy*u-dx*d,h
        for i in range(count):
            color=rng.choice(('aba29c','b3a9a1','b3a8a2','b5ada5','aba39e'))
            for l,r,joint in ((0,.013,True),(.013,1,False)):
                start,end=(i+l)/count,(i+r)/count
                h=level+.017 if not joint else level+.011
                course=[(-.013,-.003,'575259'),(-.013,level-.018,'7a7475'),
                        (-.005,level+.004,'bfb3ab'),(.018,h,'c7bcb2'),
                        (.204,h-.002,color),(.228,level+.006,'9e938c'),
                        (.244,level+.002,'807879'),(.259,level,'a09791')]
                for (d,z,_),(D,Z,c) in zip(course,course[1:]):
                    g.face((pt(start,d,z),pt(start,D,Z),pt(end,D,Z),pt(end,d,z)),
                           '8b827e' if joint else c,False)
                # Join adjacent stones along the recessed edge without side overlaps.
                if joint:
                    for t in (start,end):
                        for d,D,z,Z in ((-.005,.018,level+.004,level+.011),(.018,.204,level+.011,level+.009),(.204,.228,level+.009,level+.006)):
                            p=[pt(t,d,z),pt(t,D,Z)]
                            if D!=.228: p.append(pt(t,D,Z+.006))
                            if d!=-.005: p.append(pt(t,d,z+.006))
                            g.face(p,'837b7c',False)


def apron_mark(g,s):
    # The outer return lies fully on the asphalt, parallel to x+y=4.435.
    pts=[(2.565,-8.75),(7.744,-3.716),(4.808,-.78),(2.51,-.78)]
    normals=[]
    for (x,y),(X,Y) in zip(pts,pts[1:]):
        length=hypot(x-X,y-Y)
        normals.append(((y-Y)/length,(X-x)/length))
    for (x,y),(u,v),(a,b) in zip(pts,normals[:1]+normals,normals+normals[-1:]):
        gain=.064/(1+u*a+v*b)
        strip=[(s*(x+i*(u+a)*gain),y+i*(v+b)*gain,.006) for i in (-1,1)]
        if x!=pts[0][0]:
            g.face([prev[0],prev[1],strip[1],strip[0]],'eca33e',False)
        prev=strip


def road(g):
    from street_layout import frame, LEVEL, SEAM, S
    frame(g)
    g.group('街口 · 横街沥青与外侧广场')
    # Stop at the existing edge. Even below the pavement an asphalt
    # polygon would be visible through the old recessed grout joints.
    rect(g,-111,-126,111,SEAM,-.003,'asphalt',15)
    for left,right in ((-111,-22.9/S),(22.9/S,111)):
        rect(g,left,SEAM,right,65,-.003,'asphalt',15)
    # The south platform is bounded by two asphalt access lanes, not a
    # concrete sheet cutting across the pavement (A6, A41 and A120).
    half=7.3
    step=21.77
    # The two 14.47 m access lanes turn behind the platform, leaving
    # the south arcade a clear, continuous apron.
    rect(g,-half,-99.28,half,-78.07,LEVEL,'concrete',13.7)
    rect(g,-111,-126,111,-110.19,LEVEL,'slate',6.28)
    plaza_edge(g,half,LEVEL)
    curb(g,(-step,-110.19),(step,-110.19),LEVEL)
    for s in (-1,1):
        start=s*step
        # A shallow inset defines the bus bay and the parking pocket.
        # Widen the sidewalk over the full crossing width. Both returns
        # flare back into the kerb while the first parked car stays clear.
        def landing(u,v):
            return 25.29+(u-v)/sqrt(2),-42.34+(u+v)/sqrt(2)
        run=[(s*x,y) for x,y in ((step,-110.19),(step,-70.25),(29.46,-59.71),
              (31.85,-57.32),landing(-3.62,-11.8),landing(5.42,-11.8),
              landing(6.085,-16.837),*([landing(68,-16.837),landing(71,-14.2),
                landing(74,-14.2),landing(77,-10.15),landing(87,-10.15)] if s==1 else []),(111,19.56))]
        sidewalk(g,run+[(s*111,-110.19)],LEVEL)
        for i,(a,b) in enumerate(zip(run,run[1:])):
            curb(g,a,b,LEVEL+.001+.00075*(i%2))
        # Finish both short crossings flush with the two kerbs.
        g.panel([(s*x,y,.005) for x,y in ((half,-82.44),(half,-87.44),
                   (step,-87.44),(step,-82.44))],'crossing',0,1,0,2.)
    # North-side kerbs are paired obliques. The crossing inner edge and
    # storefront share the same 45 degree line (x+y stays constant).
    for sign in (-1,1):
        points=[(2.795,-.52),(4.955,-.52),(23.15,-18.715),(24.35,-18.715),
                (30,-8.71),(45.202,SEAM-.015),(23.05,SEAM),(2.795,SEAM)]
        ring=[(sign*x,y) for x,y in points]
        sidewalk(g,ring,LEVEL)
        for i,(a,b) in enumerate(zip(ring[:5],ring[1:6])):
            curb(g,a,b,LEVEL+.0008*(i%2))
        edge=2.795*sign
        for i in range(20):
            y=-.52 + (i+.5)*(SEAM+.52)/20
            col = '84828a' if y<1.9 else '64636d' if y<4 else '444e62'
            g.box((edge+.072*sign,y,.042),(.146,(SEAM+.52)/20-.003,.08),col)
            if i%6==2:
                g.box((edge-.008*sign,y,.044),(.014,.074,.015),'b29d98')
        x=sign*2.729
        g.face([(x+dx,y,.0018) for dx,y in ((-.06,-.52),(.06,-.52),(.06,SEAM),(-.06,SEAM))],
               ['a59da2','a59da2','455165','455165'],False)
        # The green threshold follows the shop doors and sits just behind
        # the curb, clear of the crossing paint on the asphalt below.
        g.box((10.923*sign,-5.242,LEVEL+.012),(3.96,.871,.018),'38924f',-sign*pi/4)
    for side in (-1,1):
        verts=[(side*x,y) for x,y in [(23.05,SEAM),(45.202,SEAM-.015),(103.93,65),(22.9/S,65),(22.9/S,SEAM)]]
        for j in range(1,4):
            paving(g,[verts[0],verts[j],verts[j+1]],LEVEL,'slate',6.28)
        curb(g,verts[1],verts[2],LEVEL)
    g.panel([(-2.795,-.52,0),(2.795,-.52,0),(2.795,SEAM,0),(-2.795,SEAM,0)],'wetbrick')
    g.box((0,-19,-.53),(230,224,.78),'363c54')
    # The front and side pedestrian approaches correspond to three edges
    # of the chamfered platform, with raised segmented granite edging.
    g.group('街口 · 方砖平台与弧角收边')
    boundary=[(-3.065,-9.175),(-6.99,-13.1),(-6.99,-18.84),(-3.065,-22.765),
              (3.065,-22.765),(6.99,-18.84),(6.99,-13.1),(3.065,-9.175)]
    rng=Random(934)
    # One plane grades the entrance, and the remaining paving is level.
    # Splitting the two side bevels here keeps grout and coping continuous.
    boundary=[(-4.626,-10.736),*boundary[1:-1],(4.626,-10.736),boundary[-1],boundary[0]]
    paving(g,[boundary[i] for i in (0,-3,-2,-1)],LEVEL,'sandstone',4.92,pi/4)
    flat=boundary[:-2]
    for a,b in zip(flat,flat[1:]+flat[:1]):
        paving(g,[(0,-15.97),a,b],LEVEL,'sandstone',4.92,pi/4)
    # Intersect the two offset lines at each corner. A common mitre
    # closes both the outer stone bevel and the recessed dark joint.
    def normal(a,b):
        dx,dy=b[0]-a[0],b[1]-a[1]
        length=hypot(dx,dy)
        return dy/length,-dx/length
    edges=list(zip(boundary,boundary[1:]+boundary[:1]))
    normals=[normal(a,b) for a,b in edges]
    mitres=[]
    for n,m in zip(normals[-1:]+normals[:-1],normals):
        factor=1+n[0]*m[0]+n[1]*m[1]
        mitres.append(((n[0]+m[0])/factor,(n[1]+m[1])/factor))
    for index,(a,b) in enumerate(edges):
        start,end=mitres[index],mitres[(index+1)%len(edges)]
        dx,dy=b[0]-a[0],b[1]-a[1]
        L=hypot(dx,dy)
        steps=round(L/.63)
        def point(t,d,h):
            xx=a[0]+t*dx+d*((1-t)*start[0]+t*end[0])
            yy=a[1]+t*dy+d*((1-t)*start[1]+t*end[1])
            return xx,yy,h*platform(yy)
        g.face([point(u,d,h) for u,d,h in ((0,.114,-.004),(1,.114,-.004),(1,.114,.073),(0,.114,.073))],'312b31',False)
        g.face([point(u,d,h) for u,d,h in ((0,-.088,.079),(1,-.088,.079),(1,.083,.079),(0,.083,.079))],'695755',False)
        for j in range(steps):
            t0,t1=(j+.006)/steps,(j+.994)/steps
            c=rng.choice(('aea59e','b4aba2','aaa29f','bdb0aa','b5aca5'))
            for d0,d1,h0,h1,tint in [(-.164,-.133,LEVEL,.122,'756b68'),(-.133,.091,.122,.118,c),(.091,.115,.118,.071,'d3c8bd')]:
                g.face([point(t0,d0,h0),point(t1,d0,h0),point(t1,d1,h1),point(t0,d1,h1)],tint,False)
    g.group('街口 · 车道框与斜向斑马线')
    for s in (-1,1):
        # Survey corners (8.616,-4.192), (11.924,-7.513),
        # (3.516,-9.31), (6.797,-12.557). Short crossings flank
        # a rectangular give-way box bordered by triangular yellow lines.
        def stripe_point(u,v):
            return (s*(8.644+u*3.29-v*5.2725),-4.209-u*3.29-v*5.2725)
        for j in range(9):
            v=(j+.5)/9
            line(g,stripe_point(.063,v),stripe_point(.937,v),.388,'white')
        for u in (.019,.981):
            line(g,stripe_point(u,0),stripe_point(u,1),.194,'white')
        line(g,(s*2.37,-.696),(s*2.37,-8.76),.195,'white')
        apron_mark(g,s)
    for y in (-.696,-8.76):
        line(g,(-2.271,y),(2.271,y),.132,'white')
    # The 55 m long south crossing and the two island crossings are
    # distinct from the short diagonal pair (A6/A41/A120).
    stripe(g,0,-78.07,-22.765,5.16,58)
    for s in (-1,1):
        frame(g,25.29*s,-42.34,angle=s*pi/4)
        g.group('车道 · 分叉横街斑马线')
        # Survey axes for the diagonal crossings.
        # The island edge has |X|-Y=25.83. The sidewalk return has v=-11.8.
        # The midpoint of the bevel has |X|+Y=-15.775. Its two cut ends
        # therefore meet the kerb at both ends without touching the median.
        u=(-15.775+17.05)/sqrt(2)
        stripe(g,s*u,-11.8,(67.63-25.83)/sqrt(2),4.94,51)
        for j in range(5,61,6):
            for y in (-9.377,-5.6,6.1,13.24):
                lane(g,s*j,s*(j+2.42),y)
        # Keep the continuous edge markings behind the parking pockets.
        lane(g,s*19.3,s*69.2,-13.55)
        lane(g,s*35.8,s*69.2,18.76)
    frame(g,paint='paint.metal')
    g.group('街口 · 黑色防撞柱与双反射圈')
    for i,(x,y,base,h) in enumerate([(x,0,0,.714) for x in (-2.7,-.9,.9,2.7)]+
                 [(s*8.25,-3.34,LEVEL,.598) for s in (-1,1)]+[(-12.58,-7.67,LEVEL,.637)]):
        band=('bfa791' if i in (0,3) else '605550') if i<4 else 'b8aaa1'
        turned(g,x,y,base,h,[
            (0,.093,'2a2423'),(.027,.093,'413937'),(.033,.086,'534a42'),
            (.033,.062,'312b27'),(.099,.062,'52473e'),(.105,.057,'312827'),
            (.231,.057,'403831'),(.592,.057,'453e36'),(.701,.057,'332c27'),
            (.706,.063,'554b42'),(.747,.063,'473c30'),(.753,.063,band),
            (.792,.063,band),(.799,.063,'2b2521'),(.924,.063,'413630'),
            (.946,.063,'352e27'),(.956,.062,'665248'),(.973,.062,'594d48')])
        g.ball((x,y,base+.967*h),(.062,.062,.031),'6d6053',20,7)
        g.ball((x-.011,y-.022,base+.997*h),(.021,.013,.012),'fff5de',10,4)
        if i>=4:
            for q in (0,.21):
                g.tube((x,y,base+.164+q),(x,y,base+.202+q),.061,'cac7ba',14)
        g.shadow(x+.042,y-.018,.554,.364,base+.004)
    # The fine flower scatter on the pavement is baked with the brick
    # texture so it cannot flicker or appear above the ground.
    g.reset_frame()


def turned(g,x,y,base,height,profile):
    # Shared ring colours preserve the soft axial highlight across facets.
    # The stepped collars have no coincident end caps.
    from street_mesh import ring
    previous=None
    for z,r,tint in profile:
        row=[]
        tones=[]
        for dx,dy in ring(24):
            row.append((x+r*dx,y+r*dy,base+height*z))
            light=.793-.11*dy+.063*dx+.092*exp(-((dx+.356)/.21)**2)
            tones.append(bytes(round(k*light) for k in bytes.fromhex(tint)).hex())
        if previous is None:
            g.face(row[::-1],tint,False)
        else:
            pts,colors=previous
            for k in range(len(row)):
                g.face([pts[k-1],pts[k],row[k],row[k-1]],
                       [colors[k-1],colors[k],tones[k],tones[k-1]],False)
        previous=row,tones
    g.face(row,tint,False)


def lamp(g,x,y,dx,dy):
    g.shadow(x+.06,y-.03,.71,.45,.115)
    def pt(offset,z):
        return (x+dx*offset,y+dy*offset,z)
    turned(g,x,y,0.,1.,[
        (.11,.106,'403c40'),(.163,.106,'585155'),(.18,.094,'857e7d'),
        (.18,.084,'51474a'),(.322,.084,'756e6d'),(.34,.071,'958780'),
        (.34,.062,'554f4f'),(.71,.062,'756e68'),(1.22,.062,'77706b'),
        (3.61,.062,'716a69'),(4.89,.057,'6d6667')])
    p=pt(0,4.89)
    for l,z in [(.032,5.09),(.12,5.24),(.26,5.35),(.46,5.43),(1.43,5.73)]:
        q=pt(l,z)
        g.tube(p,q,.051,'716976',10)
        p=q
    # A tapered metal housing with a recessed opal lower half.
    for i in range(2):
        prev=None
        for t,w in [(1.27,.049),(1.48,.133),(1.82,.167),(2.06,.093),(2.17,.011)]:
            points=[]
            for k in range(8):
                u=pi*(i+k/7)
                v=sin(u)*w*(.74 if not i else .53)
                points.append((x+dx*(t-v*.3)-dy*w*cos(u),y+dy*(t-v*.3)+dx*w*cos(u),5.683+(t-1.27)*.31+v))
            if prev:
                for j in range(7):
                    g.face([prev[j],points[j],points[j+1],prev[j+1]],
                        ('55424b','ae8d80','f3c6a7','fff0dd','d99e84','866b64','55434b')[j] if not i else ('827989','686574','514654','413942','474049','605764','b2aeb3')[j],False)
            prev=points


def signal(g,x,y,ground=.11,sign=1,pedestrian=False,blue=False,back=False):
    # Two box lenses share a post. The reverse side keeps its service cover.
    z=ground
    top=3.25 if pedestrian else 5.28
    if blue:
        # B33/B154 registration. The long housing spans .91..1.41;
        # the narrow retainer spans 2.01..2.17. The light strip runs
        # into the paving without a silver foot or a second bottom band.
        g.tube((x,y,z),(x,y,z+top),.093,'16110e',28)
        g.box((x,y-.098,2.438),(.046,.013,4.792),'85cfff')
        for bottom,upper,r in ((.91,1.405,.119),(2.008,2.171,.122),(2.765,3.256,.127)):
            g.tube((x,y,bottom),(x,y,upper),r,'171518',24)
            for h in (bottom,upper-.021):
                g.tube((x,y,h),(x,y,h+.021),r+.005,'201c1d',24)
        for s in (-1,1):
            outline=[(-.096,.92),(.096,.92),(.131,.969),(.131,1.348),
                     (.101,1.397),(-.101,1.397),(-.131,1.348),(-.131,.969)]
            # The retainer has a recessed black front and a short warm
            # bevel visible in B8. Its screws are part of the casing.
            def flange(j,out,scale):
                u,h=outline[j]
                return (x+scale*u,y+s*out,1.159+scale*(h-1.159))
            for k in range(8):
                g.face([flange(k-1,0,1),flange(k,0,1),flange(k,.124,1),
                        flange(k-1,.124,1)],'26201d')
                g.face([flange(k-1,.124,1),flange(k,.124,1),flange(k,.14,.869),
                        flange(k-1,.14,.869)],'43352b' if k==5 else '201919',False)
            g.face([flange(k,.14,.869) for k in range(8)],
                   ['211a17']*3+['29201b']*3+['251f1c']*2,False)
            for u in (-.075,.075):
                for h in (1.002,1.316):
                    g.tube((x+u,y+s*.139,h),(x+u,y+s*.145,h),.009,'433b32',6)
        from street_layout import LEVEL
        g.panel([(x+u,y+v,LEVEL*platform(y+v)+.003) for u,v in
                 ((-.386,-.172),(.324,-.172),(.324,.172),(-.386,.172))],'shadow')
    else:
        g.tube((x,y,z),(x,y,z+top),.068 if pedestrian else .09,'201c22',20)
        for h in (0,.183,1.115,2.16,3.16):
            g.tube((x,y,z+h),(x,y,z+h+.071),.091 if pedestrian else .118,'28252b',16)
        g.shadow(x,y,.54,.47,z+.007)
    for side in (-1,1):
        if not blue and not back and pedestrian:
            g.box((x,y+side*.137,z+1.84),(.294,.173,.436),'20202b')
            g.box((x,y+side*.222,z+1.85),(.229,.033,.363),'111521')
            g.box((x,y+side*.156,z+2.188),(.283,.173,.239),'24232d')
            g.box((x,y+side*.241,z+2.189),(.217,.031,.184),'191723')
            g.box((x,y+side*.238,z+2.304),(.305,.158,.032),'33303c')
            # Folded visor and the two exposed mounting screws on each side.
            for f in (-1,1):
                g.box((x+f*.135,y+side*.245,z+2.226),(.017,.112,.145),'27252b')
                for h in (1.698,1.989):
                    g.tube((x+f*.145,y+side*.141,z+h),
                           (x+f*.154,y+side*.141,z+h),.016,'56504d',6)
            g.box((x,y+side*.237,z+2.049),(.307,.123,.023),'393333')
            # Tiny walking figure inside the pedestrian signal.
            def led(u,v):
                return (x+u,y+side*.246,z+1.84+v)
            green='52db4c' if side<0 or sign>0 else 'f02536'
            g.ball(led(.015,.105),(.029,.013,.028),green,8,4)
            for p,q in [((.009,.066),(-.009,-.022)),((-.003,.034),(-.069,-.005)),
                        ((.008,.042),(.062,-.009)),((-.011,-.014),(.052,-.12)),
                        ((-.006,-.013),(-.064,-.101))]:
                g.tube(led(*p),led(*q),.014,green,6)
        elif not blue and not back:
            g.box((x,y+side*.144,z+2.619),(.276,.172,.475),'13141a')
            g.box((x,y+side*.241,z+2.627),(.151,.023,.272),'3fd243' if sign>0 else 'e42936')
            g.box((x+sign*.087,y+side*.126,z+2.304),(.389,.195,.135),'17171e')
    if pedestrian:
        top_box=3.048 if back else 2.91
        half=.543 if back else .4245
        g.box((x,y,top_box),(.17,.29,half*2),'272326')
        for side in (-1,1):
            g.box((x,y+.148*side,top_box),(.138,.012,2*half-.054),'211d1e')
            for end in (-1,1):
                h=top_box+end*(half-.057)
                g.tube((x,y+.152*side,h),(x,y+.16*side,h),.011,'574941',6)
        if back:
            for h in (1.74,2.43):
                g.box((x-.12*sign,y,h),(.271,.241,.38),'181820')
        return
    length=sign*(4.48 if blue else 7.1)
    g.tube((x,y,z+4.66),(x,y,z+4.96),.096,'343443')
    g.tube((x,y,z+4.95),(x+sign*.22,y,z+5.17),.094,'343443')
    g.tube((x+sign*.22,y,z+5.17),(x+length,y,z+5.17),.084,'323443')
    if not blue:
        for t in (.35,.94):
            u=x+length*t
            g.box((u,y,z+4.92),(.431,.35,1.117),'151522')
            for i,c in enumerate(('241e29','232334','42de52') if ground<.15 and sign>0 and abs(g.origin[0])<34.
                                  else ('251f29','ffe443','1b2227')):
                for face in (-1,1):
                    v=z+5.255-i*.331
                    g.box((u,y+face*.186,v),(.325,.059,.322),'11111a')
                    g.box((u,y+face*.227,v),(.241,.028,.254),c)
                    g.box((u,y+face*.257,v+.143),(.343,.19,.033),'1b1823')
    for i,mid in enumerate((.585,1.082) if blue else (.082,.643)):
        u=x+length*mid
        w=(2.02 if blue else (1.67 if i==0 else 2.65))
        h=.84 if blue else .89
        v=z+5.02
        g.box((u,y,v),(w+.165,.29,h+.18),'211f2d')
        # Preserve each source's proportions in its physical light box.
        if blue:
            art,aspect,focus=('winter',1696/960,.593) if i else ('group',578/275,.532)
        elif i:
            art,aspect,focus='trafficB',1696/960,.516
        else:
            art,aspect,focus='trafficA',560/996,.812
        height=min(1.,aspect*h/w)
        lower=max(0.,min(1.-height,focus-height/2))
        for side in (-1,1):
            g.panel([(u+dx*side*w,y+side*.153,v+dh*h) for dx,dh in
                     ((.5,-.5),(-.5,-.5),(-.5,.5),(.5,.5))],art,0,1,lower,lower+height)


def fixtures(g):
    from street_layout import frame,LEVEL
    # These lamps follow the same curved profile as the inner avenue poles.
    for s in (-1,1):
        for x,y in ((3.747,-.279),(3.143,2.822)):
            frame(g,s*x,y,LEVEL-.11*(.856 if y<0 else .838),size=(.778 if y<0 else .793,.876,.856 if y<0 else .838),paint='paint.metal')
            g.group('街口 · 椭圆灯头与弯臂')
            lamp(g,0,0,-s,0)
        frame(g,s*3.02,8.12,.0764-.11*.793,size=(.859,.876,.793),paint='paint.metal')
        g.group('街巷 · 树间弯臂灯')
        lamp(g,0,0,-s,0)
        frame(g,s*8.29,-3.55,LEVEL-.11*.86,size=(.80,.80,.86),paint='paint.metal')
        g.group('街口 · 人行道弯臂灯')
        lamp(g,0,0,-.707*s,-.707)
        frame(g,paint='paint.metal')
        g.group('街口 · 人行信号灯')
        signal(g,s*8.827,-4.052,ground=LEVEL,pedestrian=True,sign=s)
        signal(g,s*6.57,-13.176,ground=LEVEL,pedestrian=True,sign=s,back=True)
    frame(g, -12.92,-7.96,LEVEL-.11*.825,size=.825,paint='paint.metal')
    g.group('街口 · 房车后的弯臂灯')
    lamp(g,0,0,.707,-.707)
    frame(g,paint='paint.metal')
    for side in (-1,1):
        # The traffic mast is bolted to the shop sidewalk. Only the arm
        # is cantilevered into the roadway, clear above passing vehicles.
        frame(g,side*23.24,-17.78,angle=-side*pi/4,paint='paint.metal')
        g.group('街口 · 商街悬臂信号灯')
        signal(g,0,0,ground=LEVEL,sign=side)
        frame(g,side*24.16,-13.85,LEVEL-.11,angle=side*pi/4,paint='paint.metal')
        g.group('街口 · 外侧灯头')
        for i in range(7):
            lamp(g,side*(11.61+11.73*i),0,0,-1)
    frame(g,paint='paint.metal')
    g.group('街口 · 蓝灯立柱与横杆')
    signal(g,-2.429,-10.038,ground=LEVEL*platform(-10.038),blue=True)
    rng=Random(69)
    for s in (-1,1):
        frame(g,25.29*s,-42.34,angle=s*pi/4)
        g.group('街口 · 分隔带与车道尽端')
        length=65.6
        x=s*(4.4+length*.5)
        g.box((x,0,.139),(length,2.94,.29),'515360')
        g.box((x,0,.314),(length+.026,3.0,.071),'858392')
        g.box((x,0,.423),(length-.25,2.73,.19),'354637')
        for k in range(int(length*6.2)):
            xx=x+rng.uniform(-.49,.49)*length
            y=rng.uniform(-.93,.93)
            for j in range(4):
                a=rng.random()*pi
                h=rng.uniform(.49,1.02)
                g.panel([(xx+u*cos(a),y+u*sin(a),z) for u,z in
                         ((-.45,.413),(.45,.413),(.45,h),(-.45,h))],'leaf'+str(j%3))
        # Parked yellow barricades across the far service entrance.
        for t in (-9.67,-5.253,5.253,9.67):
            u=s*65.37
            for j in (-1,1):
                g.box((u,t+j*.563,.198),(.079,.084,.39),'6a6154')
                g.box((u,t+j*.563,.031),(.387,.177,.062),'383542')
                v=t+j*1.143
                g.box((u,v,.028),(.311,.307,.056),'594b4c')
                for lower,upper,r0,r1,hue in ((.056,.185,.135,.097,'bc543a'),
                                                (.185,.269,.097,.075,'e1d7bd'),
                                                (.269,.462,.075,.02,'b84a35')):
                    g.tube((u,v,lower),(u,v,upper),r0,hue,8,r2=r1)
            g.box((u,t,.476),(.161,1.526,.315),'dc9f39')
            for face in (-1,1):
                for j in range(4):
                    g.face([(u+.098*face,t-.723+j*.361+dy,.476+h) for dy,h in
                            ((0,-.129),(.123,-.129),(.283,.129),(.16,.129))],'664930',False)
        frame(g,25.29*s,-42.34,LEVEL-.11,angle=s*pi/4,paint='paint.metal')
        g.group('街口 · 横街灯具')
        for u in (7,21,35,49):
            lamp(g,u*s,-17.646,0,1)
        for u,v in ((4.98,1.04),(4.993,-12.07)):
            frame(g,s*(25.29+(u-v)/sqrt(2)),-42.34+(u+v)/sqrt(2),angle=-s*pi/4,paint='paint.metal')
            g.group('车道 · 悬臂信号灯')
            signal(g,0,0,ground=.518 if v>0 else LEVEL,sign=1,pedestrian=v<0 and s>0,back=v<0 and s>0)
    g.reset_frame()


def lamp_trim(g):
    # Add a rounded reflector lip to the existing steel lamp housings.
    # Use the evaluated contours to keep the seam and opal insert intact.
    import bpy
    from mathutils import Vector
    g.reset_frame(paint='paint.metal')
    g.group('街巷 · 内街灯壳金属反边')
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH' or not ob.name.startswith('流线灯壳'):continue
        points=[ob.matrix_world@p.co for p in ob.data.vertices]
        center=sum(points,Vector((0,0,0)))/len(points)
        if abs(center.x)>3.25 or not .3<center.y<44:continue
        row,colors=[],[]
        for p in points:
            v=p-center
            # The upper roll reflects the sky, with a darker lower return.
            h=v.z+.289*v.x*(1 if center.x>0 else -1)
            light=exp(-((h-.067)/.029)**2)
            colors.append('%02x%02x%02x'%tuple(int(c+light*add) for c,add in
                             ((68,155),(61,148),(66,134))))
            row.append(tuple(center+Vector((v.x*1.041,v.y*1.103,v.z*1.094))))
        for face in ob.data.polygons:
            g.face([row[k] for k in face.vertices],[colors[k] for k in face.vertices],False)
    g.reset_frame()


def horizon(g):
    g.group('街口 · 云层与远山')
    rng=Random(654)
    # Enclose the distant offices and west peaks from all road-level angles.
    radius=248.
    for k in range(120):
        for j in range(16):
            pts=[]
            for i,h in ((k,j),(k+1,j),(k+1,j+1),(k,j+1)):
                a,b=i*tau/120,-.061+h*1.626/16
                pts.append((radius*cos(b)*sin(a),radius*cos(b)*cos(a)-62,radius*sin(b)))
            g.panel(pts,'horizon',k/120,(k+1)/120,j/16,(j+1)/16)
        a=k*tau/120
        b=(k+1)*tau/120
        # Continue below the lowest sky sample. Roof-level cameras can see
        # past the last row of buildings and below the old horizon ring.
        def sky_point(t,phi):
            return radius*cos(phi)*sin(t),radius*cos(phi)*cos(t)-62,radius*sin(phi)
        last=-.061
        for nxt in (-.292,-.61,-.99,-1.356):
            g.panel([sky_point(a,nxt),sky_point(b,nxt),sky_point(b,last),sky_point(a,last)],
                    'horizon',k/120,(k+1)/120,.004,.0012)
            last=nxt
        g.uv([(0,-62,-radius),sky_point(b,last),sky_point(a,last)],'horizon',
             [((k+.5)/120,.004),((k+1)/120,.004),(k/120,.004)])
        def ground(angle,r,z):
            return r*sin(angle),r*cos(angle)-62,z
        for ri,ro,zi,zo,c0,c1 in ((.2,151.,-.237,-.237,'585766','66687b'),
                                  (151.,192.,-.237,-1.826,'66687b','717d93'),
                                  (192.,245.,-1.826,-8.368,'717d93','98b1cf')):
            g.face([ground(a,ri,zi),ground(b,ri,zi),ground(b,ro,zo),ground(a,ro,zo)],
                   (c0,c0,c1,c1),False)
        r=radius*cos(1.565)
        top=radius*sin(1.565)
        g.uv([(0,-62,radius),(r*sin(a),r*cos(a)-62,top),(r*sin(b),r*cos(b)-62,top)],
             'horizon',[((k+.5)/120,1.),(k/120,1.),((k+1)/120,1.)])
    # Carry the snow line and rock colour across all neighbouring cells.
    # The snow cap in A41–43 sits above the low horizontal office block.
    def snow(point):
        _,y,z=point
        exposed=sin(y*1.6+z*.94)*sin(y*.71-z*.67)
        line=21.91+1.16*sin(y*.573)+.65*cos(y*.834)+1.6*exposed
        t=min(1.,max(0.,(z-line+2.61)/4.88))
        t*=t*(3-2*t)
        rock=(100,107,126)
        ice=(214,234,246)
        grain=exposed*12+rng.uniform(-9,7)
        return bytes(min(255,round(a+(b-a)*t+grain)) for a,b in zip(rock,ice)).hex()
    def slope(prev,row):
        pts,colors=prev
        tint=[snow(p) for p in row]
        for j in range(1,len(row)):
            g.face([pts[j-1],row[j-1],row[j],pts[j]],
                   [colors[j-1],tint[j-1],tint[j],colors[j]],False)
        return row,tint
    for s in (-1,1):
        prev=None
        for i in range(401):
            y=-73+i*.3975
            peak=22+6*sin(.104*y)+4*cos(.271*y)
            if s<0:
                summit=34.76-.029*(y-46.4)**2
                peak=max(peak,summit)
            peak+=.28*cos(y*1.23)+rng.uniform(-.37,.37)
            row=[(s*(159-t+.27*sin(y+t)+rng.random()*.44),y,
                  peak*(1-t*.0575)+rng.uniform(-.38,.38)) for t in range(21)]
            if i==0:
                first=prev=(row,[snow(p) for p in row])
            else:
                prev=slope(prev,row)
        # The two returns reuse every adjoining position and colour.
        for endpoint,sgn in ((first,-1),(prev,1)):
            last=endpoint
            for j in range(1,50):
                t=j/49
                blend=min(1.,j/8)
                blend*=blend*(3-2*blend)
                depth=endpoint[0][0][1]+sgn*j*1.467
                peak=(19.34+4.86*cos(j*.336)+2.17*sin(j*.842))*(1-t*t)-t*5
                row=[]
                for m,(ex,_,ez) in enumerate(endpoint[0]):
                    target=s*(159-m+2.57*sin(j*.38+m*.0375))
                    z=peak*max(0.,1-.0575*m)-max(0,m-16)*1.1325
                    row.append((ex+(target-ex)*blend,depth,ez+(z-ez)*blend))
                last=slope(last,row)


def build(g):
    road(g)
    fixtures(g)
    lamp_trim(g)
    horizon(g)
