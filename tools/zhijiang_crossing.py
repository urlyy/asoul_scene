"""Crossing and utilities for 24. Measurements in metres, Z up.
00:02.10 for the front, 00:40 and 01:31 for the return and rear housings.
"""
from math import cos, sin, tau
from mathutils import Vector


def _tube(g, a, b, c, d, radius, color, steps=12, sides=6):
    """Bent conduit with a continuous section following a cubic centreline."""
    a,b,c,d=map(Vector,(a,b,c,d))
    u=(b-a).orthogonal().normalized()
    rings=[]
    for k in range(steps+1):
        t=k/steps
        q=1-t
        p=a*q**3+b*(3*t*q*q)+c*(3*t*t*q)+d*t**3
        direction=((b-a)*q*q+(c-b)*(2*t*q)+(d-c)*t*t).normalized()
        u=(u-direction*direction.dot(u)).normalized()
        v=direction.cross(u)
        rings.append([p+radius*(u*cos(tau*j/sides)+v*sin(tau*j/sides)) for j in range(sides)])
    g.loft(rings,color)


def _drum(g,x,y,z,sign,weathered):
    """Spun stepped covers. The three front faces stay unlit in the source."""
    # Profile follows the thin back shell out to its rolled lip, the annulus,
    # the upturned inner cylinder and the smaller, almost flat centre cap.
    profile=[
        (.045,.058,'3b4658'),(.079,.090,'424f63'),(.113,.157,'556074'),
        (.132,.206,'677083'),(.143,.216,'97969e'),(.167,.219,'b4b1b5'),
        (.173,.212,'88828c'),(.177,.174,'746f79'),(.174,.162,'3d3b47'),
        (.183,.157,'827e89'),(.246,.154,'88838c'),(.261,.149,'bbb1ad'),
        (.267,.142,'605d68'),(.268,.136,'726d73'),(.27,.094,'6b686e'),
        (.272,.035,'67666d')]
    n=48
    rings=[]
    for offset,radius,_ in profile:
        ids=[]
        for k in range(n):
            angle=tau*k/n
            ids.append(len(g.points))
            g.points.append((x+sign*radius*cos(angle),y-sign*offset,z+radius*sin(angle)))
        rings.append(ids)
    g.face(tuple(reversed(rings[0])),profile[0][2],False)
    for j in range(1,len(profile)):
        for k in range(n):
            theta=(k-.5)*tau/n
            ids=(rings[j-1][k-1],rings[j-1][k],rings[j][k],rings[j][k-1])
            # Highlights from the small lamp above and to the left of the cover.
            strength=1 if j>12 else .72+.21*sin(theta)-.13*sign*cos(theta)
            if j in (4,5,6,10,11):
                strength+=.61*max(0,.669*sin(theta)-.743*sign*cos(theta))**12
            g.face(ids,g.tone(profile[j][2],strength),False)
    g.face(tuple(rings[-1]),'67666d',False)
    if weathered:
        for dx,dz in [(-.081,-.011),(-.052,-.02),(.068,.049),(.025,.089)]:
            g.rod((x+dx,y-sign*.265,z+dz),(x+dx,y-sign*.274,z+dz),.009,'4e4c56',8)


def _warning(g,x,y,s,metal):
    yellow,black='d6aa26','111c28'
    # Two opposing warning installations with a full barrel, rather than discs
    # facing the main camera. Missing areas are filled from the reverse view.
    for k in range(19):
        z=.132+.237*k
        g.pole(x,y,z,z+.237,.061,black if k%2 else yellow,20)
    g.pole(x,y,4.633,4.678,.061,yellow,20,.039)
    for t in (-1,1):
        g.beam((x-.64,y-s*(.098+t*.023),4.285+t*.341),
               (x+.64,y-s*(.098+t*.023),4.285-t*.341),.175,.041,yellow)
        for a in (-.108,.108):
            h=4.285-t*a*.532
            g.rod((x+a,y-s*.057,h),(x+a,y-s*.153,h),.012,'947331',8)
    # End of the loudspeaker peeks past the upper left bar.
    g.rod((x,y,4.601),(x-s*.167,y,4.601),.013,'7d848f')
    a=Vector((x-s*.141,y,4.645))
    b=Vector((x-s*.232,y-s*.052,4.424))
    g.rod(a,b,.047,'82868e',20,.131)
    g.rod(a,a+(a-b)*.08,.046,'b0aaa6',16,.038)
    g.rod(b,b+(b-a)*.042,.136,'a6a8ae',24)
    g.rod(b+(b-a)*.042,b+(b-a)*.054,.117,'31323c',24)
    g.finish('道口 · 警示斜板、扬声器与标杆',g.steel)

    for h in [1.792,3.857]:
        g.pole(x,y,h,h+.068,.077,'878189',20)
        for side in (-1,1):
            g.box(x+side*.087,y,h+.034,.035,.084,.062,'726f77',.007)
            g.rod((x+side*.08,y-.051,h+.034),(x+side*.08,y+.05,h+.034),.013,'a9a4a2',6)
    g.box(x,y-.077*s,3.565,.801,.055,.066,'a9a3a2',.012,0)
    g.box(x,y-.038*s,3.307,.063,.066,.591,'73717b')
    for t in (-1,1):
        _tube(g,(x+t*.383,y-.061*s,3.554),(x+t*.361,y-.175*s,3.279),
              (x-t*.047,y-.119*s,3.409),(x,y-.095*s,3.145),.012,'b5b1b3')
    for dx,h in [(-.377,3.54),(.377,3.54),(0,3.128)]:
        g.rod((x+dx,y-.024*s,h),(x+dx,y-.114*s,h),.054,'585561',14)
        _drum(g,x+dx,y,h,s,dx<0)
    g.finish('道口 · 三联卷边金属罩与连接管',metal)


def _boom(g,x,y,s,metal):
    # Ground plate, radial reinforcing gussets and the barrier motor are offset
    # from the mast. The striped arm has a splice and a separate rest at its tip.
    g.box(x+s*.113,y,.057,.816,.559,.154,'c5b9a1',.028)
    for t in (-1,1):
        for i in range(2):
            def p(u,v,z):
                return (x+u,y+v,z) if i else (x+v,y+u,z)
            g.loft([[p(t*a,b,z) for a,z in [(.037,.137),(.209,.137),(.065,.453),(.037,.453)]]
                    for b in (-.016,.016)],'7d808a')
    a,b=x+s*.221,y+s*.064
    g.box(a,b,.418,.137,.177,.573,'666974',.012)
    g.box(a,b,.889,.356,.277,.507,'121b26',.019,1)
    g.box(a,b,.897,.366,.283,.021,'262a33')
    for q in (-1,1):
        g.rod((a,b,.985),(a,b+.162*q,.985),.136,'202733',20)
        g.rod((a,b+.162*q,.985),(a,b+.17*q,.985),.059,'475568',20)
        g.quad([(a+u*s,b+.172*q,z) for u,z in [(-.143,.821),(-.008,.821),(.108,.963),(-.016,.963)]],
               'aea12d')
    g.finish('栏机 · 钢板底座与转动箱',g.steel)
    g.box(a+s*.166,b,.985,.294,.141,.163,'85858a',.015,0)
    for u in (.079,.271):
        g.box(a+s*u,b,.985,.024,.154,.178,'9c9c9f',.014,0)
        for q in (-1,1):
            g.rod((a+s*u,b+q*.073,.985),(a+s*u,b+q*.086,.985),.012,'545862',6)
    g.finish('栏杆 · 铝合金抱箍',metal)
    # Construct alternating diagonal paint bands in one skin, with no overlapping decals.
    length=8.45
    for k in range(37):
        u0=.237+k*(length-.237)/37
        u1=.237+(k+1)*(length-.237)/37
        h=.058 if k<18 else .049
        def corners(u):
            rake=.78 if .26<u<length-.1 else 0.
            return [(a+s*(u+v*rake),b+d,.985+v) for d,v in g.rounded(.044,h,.012)]
        g.loft([corners(u0),corners(u1)],'131e2d' if k%2==0 else 'c0b644',False)
    g.box(a+s*4.228,b,.985,.117,.101,.124,'232d3a',.012,0)
    end=a+s*length
    g.box(end,b,.411,.093,.106,1.044,'313848')
    g.box(end,b,.973,.193,.173,.259,'151d29',.014,1)
    for q in (-1,1):
        g.beam((end-.043,b+.088*q,.928),(end+.043,b+.088*q,1.018),.069,.006,'a19334')
    g.finish('栏杆 · 斜纹双节杆与支架',g.steel)


def _equipment(g,x,y,metal,rise):
    # Retain the old-paint unwrap but stop the concrete at the distribution box.
    g.post(x,y,5.915+rise)
    a,b=x-.145,y-.061
    def shell(u,z):
        angle=(u-.5)*tau
        return (a+.101*sin(angle),b-.101*cos(angle),z+rise*(.26+.74*(z-4.971)/.703))
    for j in range(24):
        u,v=j/24,(j+1)/24
        g.quad([shell(u,4.971),shell(v,4.971),shell(v,5.674),shell(u,5.674)],None)
        g.uv.extend([(u,0),(v,0),(v,1),(u,1)])
    g.finish('高位设备 · 黑黄防护套',g.sleeve)
    g.pole(a,b,4.957,4.982,.087,'2b323b',20,.102)
    g.pole(a,b,5.672,5.729,.101,'4b5668',20,.073)
    g.pole(a,b,5.713,5.81,.043,'384455')
    for z in (5.103,5.544):
        g.pole(a,b,z,z+.043,.108,'9da1a8',24)
        g.pole(x,y,z,z+.038,.079,'8c8c8f',18)
        g.box(x-.098,y-.089,z+.023,.168,.062,.038,'848895',.008)
        g.rod((x-.058,y-.111,z+.022),(x-.058,y-.132,z+.022),.014,'bab5af',8)
    g.box(x+.075,y,5.34,.134,.044,.041,'8b8984')
    g.box(x+.116,y-.014,5.34,.082,.132,.192,'dfae27',.011)
    for h in (5.286,5.395):
        g.rod((x+.102,y-.08,h),(x+.102,y-.092,h),.007,'726b4b',8)
    # Armoured line on the left and two distinct drooping return loops.
    g.pole(a-.116,b,4.888,5.668,.009,'555d69',6)
    _tube(g,(a-.116,b,5.656),(a-.10,b,5.774),(x-.091,y-.095,5.771),
          (x-.071,y-.111,5.907),.009,'8c8990')
    _tube(g,(a-.035,b,4.973),(a-.027,b-.051,4.718),(x-.052,y-.094,4.754),
          (x-.053,y-.079,5.117),.009,'a4a2a6')
    _tube(g,(a+.034,b-.011,4.977),(a+.042,b-.115,4.541),(x-.046,y-.182,4.614),
          (x-.061,y-.132,5.951),.007,'737787')
    _tube(g,(x+.11,y+.031,5.967),(x+.149,y-.126,5.353),(x+.119,y-.238,5.156),
          (x-.026,y-.113,5.927),.011,'aca8a6')
    def position(z):
        return z+rise*max(.16,min(1.,.26+.74*(z-4.971)/.703))
    g.points[:]=[(u,v,position(z)) for u,v,z in g.points]
    g.finish('高位设备 · 护套、接线盒及回线',metal)
    g.box(x+.117,y-.084,position(5.34),.069,.008,.18,'ffdf48',.007,1)
    g.finish('黄色接线盒面板',g.lamp)


def _fixture(g,x,y,metal,bearing,tilt,rise):
    # Mount each pair about its own pole. Apply the same rotation to both
    # conductor sockets so the wires remain attached even on the oblique arms.
    def mount(u,v,z):
        dx,dy=u-x,v-y
        climb=tilt*max(-1.,min(1.,dx/.43)) if abs(dx)>.2 else 0.
        return (x+dx*cos(bearing)-dy*sin(bearing),
                y+dx*sin(bearing)+dy*cos(bearing),z+rise+climb)
    def fixed(name,mat):
        g.points[:]=[mount(*p) for p in g.points]
        g.finish(name,mat)
    # Slim steel mast and small porcelain terminals, not a concrete extension.
    g.box(x,y,5.971,.358,.31,.275,'303c51',.019)
    g.box(x,y-.152,5.982,.294,.024,.181,'414b59',.012,1)
    for t in (-1,1):
        g.box(x,y,5.971+t*.137,.366,.344,.037,'5d616e',.011)
        for u in (-.112,.112):
            g.rod((x+u,y-.165,5.975+t*.073),(x+u,y-.179,5.975+t*.073),.012,'969395',8)
    g.pole(x,y,6.097,6.956,.033,'344152',12,.024)
    g.pole(x,y,6.93,6.987,.034,'384455')
    for t in (-1,1):
        a=x+t*.123
        g.pole(a,y,6.097,6.272,.028,'172335',10)
        for i in range(3):
            g.pole(a,y,6.143+i*.043,6.164+i*.043,.041,'324056',10,.033)
        g.pole(a,y,6.27,6.293,.024,'8e9292',10)
        end=x+t*.494
        g.rod((x,y,6.404),(end,y-.078,6.574),.021,'333d4c',10)
        g.rod((x+t*.043,y,6.404),(end-t*.1,y-.072,6.528),.011,'9da0a0',8)
        g.pole(end,y-.078,6.538,6.581,.084,'383e4b',18,.111)
        g.pole(end,y-.078,6.581,6.62,.111,'4f5865',18,.074)
        g.pole(end,y-.078,6.62,6.636,.074,'363b47',18,.033)
        g.pole(end,y-.078,6.531,6.544,.105,'bab1a5',18)
        g.rod((end,y-.078,6.533),(end,y-.078,6.077),.006,'9b9ba2',6)
        g.rod((end-.096,y-.078,6.094),(end+.096,y-.078,6.094),.008,'d4cbc0',6)
        _tube(g,(x,y-.03,6.899),(x+t*.064,y-.06,6.512),
              (end-t*.037,y-.08,6.548),(end,y-.079,6.588),.008,'313948',8)
        _tube(g,(end,y-.081,6.097),(end-t*.028,y-.064,5.854),
              (x+.16*t,y-.01,5.761),(x+.141*t,y-.013,5.962),.006,'98959d',9)
    fixed('路灯 · 配电箱、斜臂与金属罩',metal)
    for side in (-1,1):
        a=x+side*.494
        g.pole(a,y-.078,6.505,6.535,.075,'fff7e8',18,.096)
        fixed('路灯',g.lamp)
    return [mount(x+s*.494,y-.078,6.531) for s in (-1,1)]


def build(g):
    metal=g.paint('BellMetal')
    for x,y,s in [(3.937,14.46,1),(12.84,24.88,-1)]:
        _warning(g,x,y,s,metal)
        _boom(g,x,y,s,metal)
    g.group('05 ｜ 架空线与路灯')
    for y,positions in [(14.49,[-53,-39,-25,-7.69,3.32,17.6,32,46]),
                        (24.92,[-49,-35,-21,-6.95,2.62,11.68,25,39])]:
        for j,x in enumerate(positions):
            # The shelter lamp is almost end-on. The next one is canted.
            bearing,tilt,rise={
                -6.95:(-1.16,.13,.19),2.62:(-.66,.153,.086),
                3.32:(-.27,.079,.187),-7.69:(-.38,-.064,.155)
            }.get(x,(.22,.023,0.))
            _equipment(g,x,y,metal,rise)
            left,right=_fixture(g,x,y,metal,bearing,tilt,rise)
            if j:
                # The visibly sagging catenary is slung from the lamp ends.
                # The other overhead conductor is close to horizontal.
                prev=positions[j-1]
                g.cable(right_socket,left,(x-prev)*(.11 if x==3.32 else .081),.0091,'283145',32)
                g.cable((prev,y,6.96+previous_rise),(x,y,6.96+rise),.067,.0067,'273142',14)
                g.finish('架空线 · 灯间弧垂与上部直线',g.steel)
            right_socket,previous_rise=right,rise
