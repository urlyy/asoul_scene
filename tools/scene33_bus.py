"""The parked open-top double-decker of 33. Vehicle origin at wheelbase centre."""
from math import sin, cos, tau, pi
import numpy as np
from scene31_mesh import box,ball,rod,group,rgb,transform,face
from scene33_art import UV

# Park east of the T junction. The coach is static in all three outputs.
CENTER=15.36
CURBSIDE=3.22
RED='671327'
METAL='888698'


def shell(x,y,w,d,r,levels):
    """Rounded bodywork with continuous highlights through the corners."""
    last=None
    for z,inset,col in levels:
        pts=[]
        cs=[]
        for i,(s,t) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            for j in range(9):
                a=(i+j/8)*pi/2
                pts.append((x+s*(w/2-r)+(r-inset)*cos(a),y+t*(d/2-r)+(r-inset)*sin(a),z))
                glint=1+.17*cos(a-.33)+.24*max(0,cos(4*a-.8))**8
                cs.append(rgb(col)*glint)
        if last is None: face(pts[::-1],rgb(col)*.7)
        else:
            for i in range(len(pts)):
                face([last[i-1],last[i],pts[i],pts[i-1]],[cc[i-1],cc[i],cs[i],cs[i-1]])
        last,cc=pts,cs
    face(pts,rgb(col)*1.05)


def wheel(x,s):
    def disk(r,y0,y1,c,n=40):
        rod((x,s*y0,.53),(x,s*y1,.53),r,c,n)

    def polar(t,r,y):
        return x+r*cos(t),s*y,.53+r*sin(t)

    def arc(a,b,profile,n):
        for i in range(n):
            t=a+(b-a)*i/n
            T=a+(b-a)*(i+1)/n
            for (r,y,_),(R,Y,c) in zip(profile,profile[1:]):
                k=.86+.16*sin(t)+.07*cos(t)
                face([polar(t,r,y),polar(t,R,Y),polar(T,R,Y),polar(T,r,y)],rgb(c)*k)

    # Tire, rolled edge and dished hub. Recessed vent apertures are
    # behind the lip and the centre cap, including on the pavement side.
    disk(.53,.84,1.217,'16151b')
    arc(0,tau,[(.53,1.217,None),(.507,1.245,'19191d'),(.477,1.267,'202028'),
               (.379,1.279,'22222b'),(.337,1.272,'17161b'),(.318,1.276,'16161c'),
               (.314,1.292,'555565'),(.306,1.298,'9898a8'),(.284,1.288,'676678')],48)
    disk(.285,1.218,1.288,'51505d')
    disk(.192,1.281,1.309,'424252')
    disk(.134,1.302,1.322,'656370')
    disk(.116,1.32,1.333,'484655')
    for i in range(10):
        a=i*tau/10
        p,z=x+cos(a)*.236,.53+.236*sin(a)
        rod((p,s*1.284,z),(p,s*1.294,z),.045,'242430',14)
        rod((p,s*1.291,z),(p,s*1.297,z),.039,'10111a',14)
        p,z=x+cos(a)*.16,.53+.16*sin(a)
        rod((p,s*1.304,z),(p,s*1.316,z),.014,'81808e',8)

    # The arch runs only to the sill. A separate grey crescent closes the
    # space between the top of the opening and the horizontal splash guard.
    arc(-.094,pi+.094,[(.631,.94,None),(.631,1.299,'544957'),(.624,1.311,'bfb8bf'),
                       (.581,1.313,'6b6b78'),(.57,1.3,'383741'),(.57,.878,'211f29')],44)
    low=.704
    arc(low,pi-low,[(.573,1.268,None),(.573,1.298,'7a7885'),(.563,1.304,'ababbb')],32)
    cap=[polar(t,.563,1.304) for t in np.linspace(low,pi-low,33)]
    face(cap,['4e4e5d' if p[2]>.982 else '464654' for p in cap])
    face([cap[0],cap[-1],polar(pi-low,.563,1.248),polar(low,.563,1.248)],'23212b')

    # Fill the curved corners between arch and side panels. The heel sits
    # behind the wheel trim instead of leaving a square hole above the tire.
    for sign in (-1,1):
        y=s*1.215
        col='771326' if x<0 and sign<0 else '521026'
        for i in range(20):
            a,b=i*pi/40,(i+1)*pi/40
            p,q=(x+sign*.616*cos(t) for t in (a,b))
            face([(p,y,.53+.616*sin(a)),(q,y,.53+.616*sin(b)),(q,y,1.176),(p,y,1.176)],col)


def door(s):
    # The door and the rear quarter-light share a broad, mitred surround.
    x,w=4.778,1.092
    assert x-w/2 > 3.56+.631+.02
    def frame(border,depth):
        a,b=x-w/2+border,x+w/2-border
        l,h=.501+border,3.012-border
        return [(a,depth*s,l),(b,depth*s,l),(b,depth*s,h),(a,depth*s,h)]
    old=frame(0,1.184)
    for border,depth,tint in [(.0,1.28,'373340'),(.018,1.297,'686571'),
                              (.065,1.302,'555361'),(.072,1.296,'42414c'),
                              (.136,1.312,'575864'),(.147,1.283,'888694')]:
        ring=frame(border,depth)
        for i,k in enumerate((.95,1.13,1.05,.86)):
            face([old[i-1],old[i],ring[i],ring[i-1]],rgb(tint)*k)
        old=ring
    face(old,['11121b','191823','1b1d2e','171a2b'])
    box(x,1.293*s,1.763,w-.278,.044,.143,'51515f')
    box(x,1.317*s,1.701,w-.296,.011,.011,'747281')


def railings(s):
    # The two corner speaker enclosures wrap around the ends of the roof.
    # All uprights are behind the baffle. Nothing crosses a speaker cone.
    def tube(a,b,r,c=RED):
        rod((a[0],s*a[1],a[2]),(b[0],s*b[1],b[2]),r,c,10)
    def rivet(x,z,y=1.245):
        tube((x,y-.007,z),(x,y+.006,z),.016,'88726b')
        ball(x,s*(y+.005),z,.012,.005,.012,'96817a',8,5)
    for u,v in [(-3.859,-2.913),(4.766,5.727)]:
        x=u+.537 if u<0 else v-.548
        shell((u+v)/2,s*.963,v-u,.548,.096,[(3.274,.013,'380915'),(3.302,0,'540d1e'),
              (3.838,0,'580e1e'),(3.868,.012,'84202e')])
        for r,depth,col in [(.222,1.254,'39333a'),(.213,1.266,'787179'),
                            (.198,1.275,'50484f'),(.187,1.278,'0b0c12')]:
            rod((x,s*(depth-.036),3.57),(x,s*depth,3.57),r,col,32)
        for z in (3.339,3.808):
            rivet(v-.048 if u<0 else u+.048,z,1.237)
    # Each painted panel corner has a small domed fastener. The panel
    # sits slightly in front of the two longitudinal rails.
    box(.833,s*1.201,3.576,3.056,.088,.567,'520d20')
    for x in (-.657,.071,1.601,2.323):
        for z in (3.328,3.823):
            rivet(x,z)
    for z in (3.274,3.858,4.045):
        tube((-3.634,1.166,z),(5.497,1.166,z),.023,'771227')
    for j in range(6):
        x=-2.935+j*1.539
        tube((x,1.161,3.196),(x,1.161,4.045),.024,'681127')
    for endpoint,inward in ((-3.79,1),(5.653,-1)):
        for z in (3.274,3.858,4.045):
            # Short radius elbows on the rails which wrap around the deck.
            for t in range(8):
                def bend(k):
                    a=pi*k/16
                    return endpoint+inward*.156*(1-cos(a)),1.01+.156*sin(a),z
                tube(bend(t),bend(t+1),.023,'741025')
    # Separate strings with a common high tie. The alternating ivory
    # and ochre pennants follow the local tangent at each attachment.
    for span,(start,end) in enumerate([(-3.57,.82),(.82,5.358)]):
        def knot(t):
            return (start+t*(end-start),1.292,4.066-.735*t*(1-t))
        for j in range(42):
            tube(knot(j/42),knot((j+1)/42),.006 if span else .0055,'463b44')
        for j in range(13):
            t=(j+.5)/13
            a,b=knot(t-.0217),knot(t+.0217)
            x,y,z=knot(t)
            odd=(j+span)%2
            c=rgb('ac8344' if odd else '96abc2')
            def p(v):
                return v[0],s*v[1],v[2]
            tip=(x+.043*(2*t-1),s*(y+.017+.014*sin(j*1.9)),z-.194)
            mid=(x,s*(y+.013),z-.005)
            face([p(a),mid,tip],[c*.78,c,c*.93])
            face([mid,p(b),tip],[c,c*.92,c*.93])
    for j,x in enumerate((-3.57,.82,5.358)):
        tube((x,1.163,4.046),(x,1.292,4.066),.008,'4b333c')
        for dx,dy,dz,c in [(-.188,.21,.129,'60ae7f'),(.121,.128,.16,'af569f'),(-.104,.025,.046,'cc6539')]:
            if j==0 and c=='60ae7f':
                continue
            u,y,z=x+dx,1.245-dy,4.046+dz+(.07 if j==2 else 0)
            tube((x,1.174,4.046),(u,y,z),.007,'d7c0a3')
            ball(u,s*y,z,.176,.174,.183,c,18,13)
            ball(u-.072,s*(y+.126),z+.109,.015,.01,.015,'f8e7e0',7,6)


def sticker(x,y,z,w,h,key,flip=False):
    a,b=x-w/2,x+w/2
    if flip:a,b=b,a
    face([(a,y,z-h/2),(b,y,z-h/2),(b,y,z+h/2),(a,y,z+h/2)],'d0d2df',key,UV)


def body():
    group('33 Bus chassis')
    box(.58,0,.586,10.27,1.75,.236,'282431')
    for x in [-3.85,3.56]:
        rod((x,-1.024,.53),(x,1.024,.53),.11,'3e3840')
        for s in (-1,1): wheel(x,s)
    for a,b in [(-4.693,-4.466),(-3.234,2.944),(4.176,5.863)]:
        box((a+b)/2,0,.831,b-a,2.424,.693,'681221')
        for s in (-1,1):
            box((a+b)/2,s*1.221,.494,b-a-.006,.036,.061,'423846')
            box((a+b)/2,s*1.226,.503,b-a-.011,.042,.025,'9691a2')
    # Compact bonnet. Front wheel, bumper and the squared driver cab
    # are measured from the same axle as the rear access door.
    shell(-3.916,0,1.596,2.449,.209,[(1.148,0,'730a1d'),(1.476,0,'760c23'),
         (1.591,.018,'831026'),(1.686,.058,'68081a'),(1.722,.149,'49091b')])
    box(-4.705,0,1.113,.071,1.562,.873,'877981')
    box(-4.748,0,1.112,.025,1.434,.77,'211e28')
    for j in range(15): box(-4.766,0,.786+j*.046,.023,1.38,.014,'544a55')
    box(-4.768,0,.593,.213,2.62,.228,METAL)
    box(5.852,0,.546,.18,2.589,.169,METAL)
    for s in (-1,1):
        for z,r,c in [(.897,.152,'f9e3b5'),(1.26,.109,'e58852')]:
            rod((-4.675,s*.965,z),(-4.766,s*.965,z),r+.026,'6f6365',22)
            rod((-4.761,s*.965,z),(-4.775,s*.965,z),r,c,22)
    group('33 Bus coachwork')
    shell(1.126,0,9.536,2.474,.15,[(1.158,.024,'5c101e'),(1.42,.005,'581023'),
          (2.19,0,'620d23'),(2.664,0,'510e1c'),(2.98,.012,'400b19'),(3.007,.025,'480c15')])
    shell(.969,0,9.928,2.535,.16,[(3.004,.06,'410d1d'),(3.032,0,'681224'),
         (3.19,0,'610e1f'),(3.218,.014,'4d2330'),(3.244,.047,'292333')])
    # Rear access, body mouldings, corner lenses and side posters.
    for s in (-1,1):
        y=1.251*s
        # One continuous dark window with a steel gasket. The group
        # livery crosses the sill, leaving both ends of the glass visible.
        box(.48,y,1.822,6.59,.044,1.091,'8a8084')
        box(.48,y+s*.026,1.822,6.484,.022,1.003,'1b1a26')
        # Tinted glass, reflected horizon and the turned rear corner.
        def pane(x,z):
            fade=np.exp(-((z-2.243)/.143)**2)
            # Low blue reflections along the lintel and the pavement.
            shine=17*np.maximum(0,np.cos(x*2.221-z*.516))**8
            shine+=18*np.exp(-((x+.65*z+1.91)/.23)**2)+9*np.exp(-((z-1.352)/.117)**2)
            return np.array([34.,33.,46.])+np.array([29.,37.,46.])*fade+shine
        for i in range(38):
            for j in range(8):
                pts=[(-2.755+.17*(i+a),1.291*s,1.326+.124*(j+c)) for a,c in ((0,0),(1,0),(1,1),(0,1))]
                face(pts,[pane(x,z) for x,dy,z in pts])
        def bend(t,z):
            return 5.643+.279*sin(t),s*(1.038+.226*cos(t)),z
        for t0,t1 in [(-1,0)]+[(i*pi/26,(i+1)*pi/26) for i in range(13)]:
            for z0,z1,c in [(1.067,1.106,'938d91'),(1.106,2.152,None),(2.152,2.197,'897b7e')]:
                def edge(t,h):
                    return bend(t,h+.169) if t>=0 else (5.299,s*1.264,h+.169)
                pts=[edge(t,h) for t,h in ((t0,z0),(t1,z0),(t1,z1),(t0,z1))]
                face(pts,c or [pane(x,z)*.836 for x,dy,z in pts])
        for radius,dep,tint in [(.146,1.258,'706468'),(.128,1.296,'77727b'),(.113,1.302,'13131b')]:
            rod((5.548,(dep-.037)*s,2.785),(5.548,dep*s,2.785),radius,tint,28)
        for j in range(7):
            a=.56+j*.49
            ball(5.548+.164*cos(a),1.26*s,2.785+.164*sin(a),.022,.028,.022,'ab9aa2',9,6)
        sticker(.48,y+s*.049,1.763,6.303,2.486,'车身三人贴绘',s>0)
        for u in (-2.941,2.589):
            box(u,1.244*s,.781,.188,.053,.081,'84818c')
        door(s)
        box(-3.359,y,2.309,.504,.042,.393,'655c65')
        box(-3.359,y+s*.028,2.309,.457,.031,.331,'20202c')
        for x in (-2.747,2.481):
            box(x,s*1.253,2.887,.197,.046,.065,'9c95a0')
        # Lavender dome lenses in the deep red roof valance.
        for x in (-3.362,4.726):
            rod((x,s*1.253,3.123),(x,s*1.278,3.123),.085,'481728',24)
            ball(x,s*1.277,3.123,.075,.042,.075,'aa8caf',20,12)
        for z,c in [(.694,'e9d396'),(.884,'ed3441'),(2.892,'ff6046')]:
            rod((5.856,s*.9,z),(5.963,s*.9,z),.087,c,16)
        box(-3.641,s*.537,2.302,.048,1.021,1.016,'453d46')
        box(-3.668,s*.537,2.302,.026,.917,.923,'1e2230')
        rod((-3.688,s*.849,1.886),(-3.704,s*.631,2.18),.017,'535765',7)
    box(5.906,0,2.104,.037,1.549,1.478,'39303d')
    face([(5.93,-.736,1.64),(5.93,.736,1.64),(5.93,.736,2.466),(5.93,-.736,2.466)],'d7cfce','Winter',UV)
    box(5.878,0,.876,.089,2.294,.68,'781426')
    box(5.926,0,.731,.06,.57,.126,'d6b782')
    for s,key in [(-1,'Eileen'),(1,'Diana')]:
        box(5.903,s*.995,2.00,.032,.409,.737,'a49b9d')
        q=s*.995
        face([(5.925,q-.185,1.67),(5.925,q+.185,1.67),(5.925,q+.185,2.33),(5.925,q-.185,2.33)],
             'ded7dd',key,UV)
    group('33 Bus deck')
    for k in range(6):
        x=-2.568+k*1.296
        for s in (-1,1):
            box(x,s*.685,3.339,.452,.749,.207,'551220')
            box(x,s*.685,3.439,.471,.777,.069,'641421')
            box(x+.237,s*.685,3.474,.104,.77,.108,'661123')
            box(x+.237,s*.685,3.521,.116,.783,.022,'741427')
    for s in (-1,1):
        railings(s)
    for x in (-3.79,5.653):
        for z in (3.274,3.858,4.045):
            rod((x,-1.01,z),(x,1.01,z),.023,'6c1124',10)


def build():
    with transform(CENTER,CURBSIDE,0):
        body()
