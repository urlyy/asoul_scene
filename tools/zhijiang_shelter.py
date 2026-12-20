"""Scene 24: island shelter, recycling bins and hanging flowers, measured at 00:02.10.
The geometry helpers passed to build() belong to the single-scene Blender exporter.
"""
from math import cos, sin, pi, tau, exp
from random import Random
from mathutils import Vector


def graded(g, corners, shades):
    i = len(g.points)
    g.points.extend(corners)
    g.faces.append(tuple(range(i, i + len(corners))))
    g.colors.extend(g.rgb(c) for c in shades)


def between(g, a, b, color):
    """Join equal rings. A vertex has the same colour on both adjoining panels."""
    ca, cb = [color(p) for p in a], [color(p) for p in b]
    for k in range(len(a)):
        graded(g, [a[k-1], a[k], b[k], b[k-1]], [ca[k-1], ca[k], cb[k], cb[k-1]])


def recycling(g, material, x, blue):
    # The mouths go through a rolled lip into the shaded, closed inner liner.
    y = 18.73
    wall = '90bed4' if blue else 'aaca51'
    line = '8cd9e2' if blue else 'c1e066'
    cavity = '454034' if blue else '4f4127'

    def shell(inset, depth):
        ring = []
        for j,(sx,sz) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
            radius = .104 if sz > 0 else .022
            for k in range(8):
                a = (j + k/7)*pi/2
                ring.append((x+sx*(.211-radius)+(radius-inset)*cos(a), y+depth,
                             1.285+sz*(.521-radius)+(radius-inset)*sin(a)))
        return ring

    def coat(p):
        u,d,z = p[0]-x, p[1]-y, p[2]
        edge = abs(u)/.211
        gain = .895 + .115*(z-1.04) - .092*edge*edge - .094*min(1,d*5)
        gain += .136*exp(-((u+.065)/.155)**2-((z-1.58)/.39)**2)
        gain -= .091*exp(-(z-.764)/.079)
        return g.tone(wall,gain)

    # Use seven subdivisions on every corner of both perimeter loops.
    def slot(inset, depth):
        ring = []
        for j,(sx,sz) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
            for k in range(8):
                a=(j+k/7)*pi/2
                ring.append((x+sx*.076+(.057-inset)*cos(a), y+depth,
                             1.621+sz*.057+(.057-inset)*sin(a)))
        return ring

    outer = shell(.018,0)
    rim = slot(-.011,0)
    between(g,outer,rim,coat)
    between(g,rim,slot(.002,.008),lambda p:g.tone(coat(p),1.035 if p[2] < 1.621 else .87))
    between(g,slot(.002,.008),slot(.006,.027),lambda p:g.tone(wall,.36 if p[2]<1.621 else .25))
    between(g,slot(.006,.027),slot(.006,.129),lambda p:g.tone(cavity,.84))
    graded(g,slot(.006,.129),[g.tone(cavity,.91+.56*(1.745-p[2])) for p in slot(.006,.129)])
    prev = outer
    for inset,d,gain in [(.006,.006,1.),(0,.019,.96),(0,.306,.92),(.006,.322,.86),(.018,.329,.81)]:
        nxt=shell(inset,d)
        between(g,prev,nxt,lambda p:g.tone(coat(p),gain*(.96+.12*(p[2]-1.35))))
        prev=nxt
    graded(g,prev[::-1],[g.tone(wall,.72)]*len(prev))
    # Hinge, fasteners, bottom ventilation and raised markings on the front skin.
    g.box(x,y+.165,.77,.373,.298,.018,'383d3f',.009)
    for k in range(4):
        u=x+(k-1.5)*.061
        g.box(u,y-.0014,.845,.037,.004,.064,g.tone(wall,1.025),.013,1)
        g.box(u,y-.004,.865,.021,.004,.032,g.tone(wall,.44),.009,1)
        g.box(u,y-.005,.829,.026,.003,.009,g.tone(wall,.85),.002,1)
    for u in (-.177,.177):
        for z in (1.369,1.49,1.704):
            g.rod((x+u,y-.004,z),(x+u,y+.003,z),.0056,g.tone(wall,.62),8)
    for u,z in [(-.132,1.11),(.128,1.11),(.138,.993),(-.126,.993)]:
        g.rod((x+u,y-.003,z),(x+u,y+.002,z),.012,g.tone(wall,1.087),10)
    if blue:
        marking=[(-.08,-.056),(.08,-.056),(0,.076),(-.08,-.056)]
    else:
        marking=[(-.06,.065),(.06,.065),(-.06,-.065),(.06,-.065),(-.06,.065)]
    for a,b in zip(marking,marking[1:]):
        g.beam((x+a[0],y-.0037,1.314+a[1]),(x+b[0],y-.0037,1.314+b[1]),.011,.003,line)
    for u in (-.057,-.019,.019,.057):
        g.box(x+u,y-.002,1.205,.021,.003,.016,line)
    g.finish('天蓝分类箱' if blue else '草绿分类箱',material)


# The shelter has two pitches meeting directly above the columns. The exposed
# front half contains the three diffusers. The rear half is sheet metal.
RIDGE_Y = 18.95
GIRDER_HEIGHT = .184


def underside(y):
    return 3.707 + (.154 if y < RIDGE_Y else .098)*abs(y-RIDGE_Y)


def beam_section(x,outer,inner,width,web,flange):
    # Local coordinates run from the outside of a rolled flange towards the
    # other flange. This also works along the curved transition into a post.
    y,z=outer
    dy,dz=inner[0]-y,inner[1]-z
    depth=(dy*dy+dz*dz)**.5
    a,b=width*.5,web*.5
    r=min(.009,.44*(a-b),.44*(depth-2*flange))
    f=flange
    half=[(a-.002,0),(a,.002),(a,f-.002),(a-.002,f),
          (b+r,f),(b+.29*r,f+.29*r),(b,f+r),
          (b,depth-f-r),(b+.29*r,depth-f-.29*r),(b+r,depth-f),
          (a-.002,depth-f),(a,depth-f+.002),(a,depth-.002),(a-.002,depth)]
    profile=half+[(-u,v) for u,v in reversed(half)]
    return [(x+u,y+dy*v/depth,z+dz*v/depth) for u,v in profile]


def braces(g,x,steel):
    y=RIDGE_Y
    def bearing(d):
        return underside(d)-GIRDER_HEIGHT

    # A continuous rafter. The kink is a shared cross-section, without two
    # coincident end caps at the lowest point of the shallow valley.
    rows=[]
    for d in (17.013,17.57,18.15,y,19.63,20.626):
        rows.append(beam_section(x,(d,bearing(d)),(d,underside(d)),.131,.021,.016)[::-1])
    g.loft(rows,'72757c')
    g.finish('候车棚 · 折坡通长工字梁',steel)

    # The paired rolled members continue all the way to the base. A narrow
    # joining plate between their backs stops below the open fork.
    g.box(x,y,1.925,.112,.023,2.244,'737278',.003)
    g.box(x,y,.836,.157,.216,.149,'606267',.01)
    g.box(x,y,.778,.218,.242,.035,'454752',.012)
    # The two brackets are separate at the crown. Each has a straight run
    # bearing against the rafter and a swept return into the column. Inner
    # and outer curves are tangent to the post and the corresponding pitch.
    for sign in (-1,1):
        front=sign<0
        pitch=.154 if front else .098
        end=17.475 if front else 20.189
        shoulder=18.335 if front else 19.49
        depth=.152 if front else .162
        def curve(t,inside):
            foot=y+sign*(.008 if inside else .096)
            d=shoulder-sign*((.062 if front else .012) if inside else 0)
            top=bearing(d)+(.003 if inside else -depth)
            run=(.123 if front else .206) if inside else (.242 if front else .225)
            z0=3.018
            lift=(.186 if front else .19) if inside else (.256 if front else .255)
            a=1-t
            return (foot+sign*((3*a*t*t+t**3)*abs(d-foot)-3*a*t*t*run),
                    z0+(top-z0)*(3*a*t*t+t**3)+3*a*a*t*lift-3*a*t*t*run*pitch)

        sections=[beam_section(x,(y+sign*.096,h),(y+sign*.008,h),.134,.106,.015)
                  for h in (.857,2.932)]
        for k in range(25):
            t=k/24
            # The web thickens through the turn into the square steel post.
            blend=t*t*(3-2*t)
            ring=beam_section(x,curve(t,False),curve(t,True),
                              .134-.004*blend,.106-.066*blend,.015)
            sections.append(ring)
        for d in ((shoulder+end)*.5,end):
            sections.append(beam_section(x,(d,bearing(d)-depth),
                                         (d,bearing(d)+.003),.13,.04,.015))
        g.loft(sections if front else [r[::-1] for r in sections],
               '747478' if front else '525c72')
        for d in ((17.59,18.09) if front else (19.71,20.066)):
            z=bearing(d)
            for u in (-.041,.041):
                g.pole(x+u,d,z-.026,z+.025,.011,'595963',6)
                g.pole(x+u,d,z+.017,z+.02,.014,'85818b',12)
        for h in (2.938,3.066):
            g.rod((x-.062,y+sign*.046,h),(x+.062,y+sign*.046,h),.011,'494857',8)
        if not front:
            for d in (19.82,20.012):
                z=bearing(d)-depth*.48
                g.rod((x-.028,d,z),(x+.028,d,z),.013,'3d4658',8)
    g.finish('候车棚 · 连续弯制的前后托臂与钢柱',steel)


def canopy(g,material,steel):
    left,right=-7.992,-.724
    x,w=(left+right)*.5,right-left
    front,back=16.88,20.695
    # Build all structural layers on the same two planes. The narrow
    # transverse sections stay normal to the roof in silhouette.
    def sloped_box(u,a,b,lo,hi,width,c):
        rows=[]
        for d in (a,b):
            z=underside(d)
            rows.append([(u+dx,d,z+h) for dx,h in
                         [(-width/2,lo),(-width/2,hi),(width/2,hi),(width/2,lo)]])
        g.loft(rows,c)
    for a,b in ((front,RIDGE_Y),(RIDGE_Y,back)):
        sloped_box(x,a,b,.054,.112,w,'52738b')
        for u in (left+.043,right-.043):
            sloped_box(u,a,b,-.034,.063,.086,'515967')
            sloped_box(u,a,b,-.044,-.032,.103,'666879')
        for u in (-7.434,-1.04):
            sloped_box(u,a,b,-.002,.062,.082,'72747a')
    sloped_box(x,back-.134,back,-.066,.079,w-.024,'535f71')
    sloped_box(x,back-.148,back,-.071,-.057,w-.025,'4f5767')
    sloped_box(x,front-.036,front+.039,.025,.118,w+.027,'52758d')
    sloped_box(x,front-.023,front+.078,-.048,.035,w-.039,'8b8a89')
    g.finish('顶棚 · 两坡顶板、端框和后檐',steel)

    bars=(16.946,17.62,18.195,18.667)
    for a,b in ((bars[-1],RIDGE_Y),(RIDGE_Y,back-.134)):
        sloped_box(x,a,b,.004,.057,w-.102,'626a77')
    sloped_box(x,RIDGE_Y+.012,RIDGE_Y+.089,-.038,.01,w-.131,'898e96')
    g.finish('顶棚 · 谷底封板与折边',g.paint('AwningTray'))

    for idx,y in enumerate(bars):
        # A shallow metal divider catches the warm light from both sides.
        sloped_box(x,y-.05,y+.05,-.002,.059,w-.139,'88858a')
        if idx in (1,2):
            for u in (-7.434,-1.04):
                for dx in (-.04,.04):
                    z=underside(y)
                    g.pole(u+dx,y,z-.027,z-.011,.011,'575564',6)
    g.finish('顶棚 · 三格灯板压条',g.paint('AwningTrim'))
    for j,(a,b) in enumerate(zip(bars,bars[1:])):
        def light(u,v):
            edge=abs(2*(v-a)/(b-a)-1)
            pools=(1.06,.98,.51)[j]*exp(-((u+5.887)/1.13)**2)
            pools+=(.71,1.05,1.02)[j]*exp(-((u+2.433)/1.06)**2)
            strength=.64+.338*pools-.038*edge**2
            if j==2: strength-=.108*(v-a)/(b-a)
            return g.tone('fff9f0',strength)
        start=len(g.points)
        g.grid([-7.434+6.394*k/96 for k in range(97)],
               [a+(b-a)*k/12 for k in range(13)],.033,light)
        for u,v in ((left+.068,-7.434),(-1.04,right-.068)):
            g.grid([u,v],[a,b],.033,lambda u,v:g.rgb('888f94'))
        for k in range(start,len(g.points)):
            u,v,h=g.points[k]
            g.points[k]=(u,v,h+underside(v))
    g.finish('顶棚 · 随坡度分格的漫射板',material)
    for j in range(12):
        u=left+.132+(j+.5)*(w-.264)/12
        g.box(u,front-.029,underside(front)+.004,(w-.264)/12-.022,.016,.018,
              g.tone('f2f3ff',1.-.44*j/11),.003,0)
    g.finish('顶棚 · 分段檐口亮边',material)


def planter(g,material,rng,x,y,post):
    # A small bent hanger with a turned-up end and two thin suspension wires.
    dx,dy=x-post,y-RIDGE_Y
    reach=(dx*dx+dy*dy)**.5
    pts=[(post+dx*t,RIDGE_Y+dy*t,z) for t,z in
         [(0,2.967),(1-.092/reach,2.967),(1-.057/reach,2.958),
          (1-.035/reach,2.931),(1-.022/reach,2.883)]]
    for i in range(9):
        a=pi*i/8
        t=1-.022*cos(a)/reach
        pts.append((post+dx*t,RIDGE_Y+dy*t,2.873-.022*sin(a)))
    for a,b in zip(pts,pts[1:]):
        g.rod(a,b,.006,'4e4e5c',8)
    for s in (-1,1):
        g.rod((x+s*.115,y,2.428),(x,y,2.855),.0026,'878684',6)
    for z,top,r,upper,color in [(2.225,2.253,.079,.086,'e0cbb0'),
                                (2.253,2.408,.086,.127,'fff5d5'),
                                (2.408,2.433,.134,.136,'fff8e0')]:
        g.pole(x,y,z,top,r,color,16,upper)
    g.pole(x,y,2.428,2.436,.122,'534432',16)
    for j in range(35):
        t=tau*j/35+rng.uniform(-.1,.1)
        radius=rng.uniform(.043,.212)
        base=Vector((x+.38*radius*cos(t),y+.38*radius*sin(t),2.433))
        end=Vector((x+radius*cos(t),y+radius*sin(t),2.724-.91*radius+rng.uniform(-.028,.042)))
        g.rod(base,end,.0045,'697c32',5,.0029)
        for k in range(4):
            angle=t+rng.choice([-.61,.61])
            seg=base.lerp(end,.18+.239*k)
            reach=Vector((.084*cos(angle),.084*sin(angle),rng.uniform(-.042,.051)))
            u=Vector((-.029*sin(angle),.029*cos(angle),.006))
            mid=seg+reach*.5+Vector((0,0,.012))
            c=rng.choice(['50602a','a5b147','6e8234','7f9335','a9b352'])
            graded(g,[seg,mid+u,seg+reach,mid-u],
                   [g.tone(c,.62),g.tone(c,.97),g.tone(c,1.24),g.tone(c,.81)])
        if j%3==0:
            # Petals in tilted rosettes with separate centres.
            c=rng.choice(['ac8ed6','c2a2df','d7c1f7','faf3ec'])
            n=Vector((.66*cos(t),.66*sin(t),.74)).normalized()
            u=Vector((-sin(t),cos(t),0))
            v=n.cross(u)
            g.rod(end,end+n*.014,.008,'ffeeaa',6)
            for k in range(5):
                angle=k*tau/5
                a=(u*cos(angle)+v*sin(angle))*.031
                b=(v*cos(angle)-u*sin(angle))*.014
                tip=end+a+n*.017
                graded(g,[end,tip-a*.42+b,tip,tip-a*.42-b],
                       [g.tone(c,.67),c,g.tone(c,1.12),g.tone(c,.88)])
    g.finish('挂篮与浅紫小花',material)


def build(g):
    material=g.paint('Shelter')
    rng=Random(2436)
    recycling(g,material,-6.987,True)
    recycling(g,material,-6.545,False)
    g.group('02 ｜ 候车棚、灯带与吊篮')
    steel=g.paint('AwningSteel')
    for x in (-7.434,-1.04):
        braces(g,x,steel)
    canopy(g,material,steel)
    for x,post,y in [(-7.759,-7.434,18.826),(-7.103,-7.434,18.899),(-1.04,-1.04,18.739)]:
        planter(g,material,rng,x,y,post)
