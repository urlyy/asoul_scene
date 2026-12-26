"""33. Continuous asphalt, crossing paint, traffic hardware, ground shading."""
from math import sin,cos,pi,exp,ceil
import numpy as np
import cv2 as cv
from scene33_street_parts import (g,b,r,ball,line,board,panel,gradient,rng,trans,post,rail,
                                  trees,contacts,contact,P,plant,hedge,lamp)


def junction_screen():
    """Portrait kiosk at the first turn, with a clipped display and open trestle."""
    with trans(32.139,-59.057,.15,pi,1.074):
        g.group('33 路口屏架')
        w,h,z=2.481,3.199,1.892
        def corners(expand,y,cut):
            a,c=w/2+expand,h/2+expand
            return [(xx,y,z+zz) for xx,zz in
                    ((-a+cut,-c),(a-cut,-c),(a,-c+cut),(a,c-cut),
                     (a-cut,c),(-a+cut,c),(-a,c-cut),(-a,-c+cut))]
        prev=corners(.052,.169,.079)
        g.face(prev[::-1],'31303c')
        for margin,depth,cut,tint in ((.073,.141,.088,'474754'),(.073,-.019,.088,'1e212b'),
                                     (.054,-.044,.074,'303240'),(.013,-.044,.056,'11111b'),
                                     (0,-.033,.051,'33333e')):
            pts=corners(margin,depth,cut)
            for i in range(8):
                g.face([prev[i-1],prev[i],pts[i],pts[i-1]],tint)
            prev=pts
        g.group('33 Junction slide')
        g.face(prev,'ffffff','海报粉乃',[(.5+xx/w,.5-(zz-z)/h) for xx,_,zz in prev])
        g.group('33 路口屏架')
        for s in (-1,1):
            r((s*1.178,.059,.292),(s*.984,.061,.033),.034,'262730')
            b(s*.984,.057,.0275,.162,.529,.055,'232431')
            b(s*.922,.088,3.629,.079,.087,.239,'242533')
            for zz in (.345,3.443):
                r((1.273*s,-.049,zz),(1.273*s,-.041,zz),.011,'61646d')
        b(0,.06,.057,2.403,.128,.042,'191a26')
        b(0,.055,3.727,2.061,.143,.081,'20222c')
        b(0,-.031,3.746,1.213,.063,.076,'0c0e15')
        panel(0,-.064,3.747,1.145,.019,c='afffa7')
        contact(0,0,1.541,.479)


def signal(x,y,angle=0,blue=False,red=False):
    width,height=(.792,.948) if blue else (.72,.853) if x in (-5.917,26.683) else (1,1)
    with trans(x,y,.15,angle,width=width,height=height):
        post(0,0,.041,4.476,.085,'272735')
        contact(0,0,.26,.24)
        for h in (0,.308,1.002,2.162,3.208):
            post(0,0,h,.089,.115,'3f3b45')
        line([(0,0,4.44),(.079,0,4.63),(.213,0,4.74),(6.773,0,4.74)],.069,'222432')
        if blue:
            b(0,-.085,2.296,.032,.011,4.314,'69d8ff')
            board(2.009,-.173,4.628,2.46,1.007,'Trio',.059,.225)
            board(4.881,-.164,4.628,2.317,.981,'A-SOUL',.05,.254)
            return
        # The two overhead displays share a steel arm. The larger display
        # hangs from folded end plates that taper to its lower edge.
        for j,(u,w,h,z) in enumerate(((-.115,1.754,.432,4.641),(4.507,2.312,.764,4.452))):
            b(u,0,z,w+.153,.299,h+.138,'141725')
            for side in (-1,1):
                with trans(u,0,z,(1-side)*pi/2):
                    b(0,-.152,0,w+.071,.028,h+.062,'2f303a')
                    panel(0,-.169,0,w,h,'灯杆横屏',
                          'eeeeff' if red else 'dbd5df' if j==0 else 'ecd9ec')
                if j:
                    x1=u+side*(w/2+.263)
                    x2=u+side*(w/2+.041)
                    points=[(x2,0,z+.42),(x1,0,z+.42),(x1,0,z+.064),(x2,0,z-.419)]
                    line(points,.0385,'171c29')
                    for xx,_,zz in points[1:3]:
                        r((xx,-.052,zz),(xx,.052,zz),.022,'454555')
        # All three near-side signal heads, including the lower one on the
        # post, use exactly three independently lit square cells on each side.
        animated=not red
        for u,z in ((0,2.844),(2.332,4.41),(6.73,4.41)):
            b(u,0,z,.404,.283,.981,'131823')
            for side in (-1,1):
                with trans(u,0,z,(1-side)*pi/2):
                    for j,(key,color) in enumerate((('red','ff2b45'),('yellow','ffc32a'),('green','64fa20'))):
                        zz=(1-j)*.314
                        b(0,-.155,zz,.364,.041,.307,'21242e')
                        if animated:
                            g.group('33 Crossing signal '+key)
                        panel(0,-.179,zz,.321,.279,c=color if j==(0 if red else 2) else '191d26')
                        if animated:
                            g.group('33 交通 · 信号柱与路灯')
                    b(0,-.191,.481,.4,.12,.034,'1a202c')
        if x==-5.917:
            b(.158,0,1.919,.24,.208,.254,'2e303b')
            b(.322,0,1.914,.148,.139,.165,'222737')
            post(.322,0,1.68,.193,.034,'3b3d45')
            return
        walk='ff3d58' if red else '5cff6c'
        for side in (1,-1):
            with trans(0,0,0,(1-side)*pi/2):
                b(0,-.136,1.71,.254,.132,.413,'161d22')
                ball(.018,-.216,1.817,.032,.015,.033,walk,7,4)
                for u,z,s,t in ((.011,.064,-.009,-.013),(-.009,.027,-.074,-.011),
                                (.003,.054,.061,.005),(-.011,-.014,.051,-.113),(-.005,-.01,-.065,-.086)):
                    r((u,-.223,1.71+z),(s,-.223,1.71+t),.013,walk,6)


def support(x,y):
    return .15 if (y>-48 and (x<-5 or 5<x<28 or x>38)) or y<-58 else 0


def bridge(a,b0,color):
    """Wall between two corresponding polygon loops."""
    for i in range(len(a)):
        g.face([a[i-1],a[i],b0[i],b0[i-1]],color)


def yellow_shell(sunlit):
    # The flared base carries a keyed joint below the yellow hollow shell.
    def col(c):
        return g.rgb(c) * ([1.14,1.03,.93] if sunlit else [.241,.289,.394])
    def front(x,z,offset=0):
        return x,-.25+.208*z-offset,z
    def rect(w,d,z):
        return [(-w,-d,z),(w,-d,z),(w,d,z),(-w,d,z)]
    half=.782
    plinth=rect(half,.25-.208*.042,.042)
    g.face(plinth[::-1],col('494751'))
    for u in (-.644,0,.644):
        b(u,0,.024,.215 if u else .749,.493,.052,col('cead30'))
    for s in (-1,1):
        with trans(0,0,0,(1-s)*pi/2):
            # Each circular socket really is recessed into the white plinth.
            for side in (-1,1):
                u=.558*side
                bounds=[front(u+.14*cos(i*pi/8)/max(abs(cos(i*pi/8)),abs(sin(i*pi/8))),
                              .148+.106*sin(i*pi/8)/max(abs(cos(i*pi/8)),abs(sin(i*pi/8))))
                        for i in range(16)]
                prev=bounds
                for radius,offset,tint in ((.082,0,'9ba9be'),(.072,-.008,'757881'),
                                           (.069,-.033,'272527'),(.061,-.04,'635323')):
                    ring=[front(u+radius*cos(i*pi/8),.148+radius*sin(i*pi/8),offset) for i in range(16)]
                    bridge(prev,ring,col(tint))
                    prev=ring
                g.face(prev,col('a28b29'))
            for l,h in ((-half,-.698),(-.418,.418),(.698,half)):
                g.face([front(l,.042),front(h,.042),front(h,.254),front(l,.254)],
                       [col('7681a0')]*2+[col('9ba9be')]*2)
            seam=[(-half,.276),(-.49,.276),(-.382,.368),(-.238,.368),
                  (-.179,.344),(.316,.344),(.407,.276),(half,.276)]
            for (l,a),(h,c) in zip(seam,seam[1:]):
                g.face([front(l,.254),front(h,.254),front(h,c),front(l,a)],
                       [col('9ba9be')]*2+[col('798298')]*2)
                g.face([front(l,a),front(h,c),front(h,c,.023),front(l,a,.023)],col('674f14'))
                g.face([front(l,a,.023),front(h,c,.023),front(h,.71,.023),front(l,.71,.023)],
                       [col('b69821')]*2+[col('e8c72f')]*2)
            # End faces follow the small overhang at the joint.
            for lo,hi,offset,c in ((.042,.276,0,'8794a8'),(.276,.71,.023,'9d821c')):
                a,d=front(half,lo,offset),front(half,hi,offset)
                g.face([a,(half,-a[1],lo),(half,-d[1],hi),d],col(c))
    prev=rect(half,.25-.208*.71+.023,.71)
    for w,d,z,tint in ((.794,.14,.721,'cda920'),(.794,.14,.747,'f0ce3a'),(.784,.13,.76,'f7d344'),
                       (.74,.082,.76,'eed14a'),(.727,.07,.741,'bca129'),(.727,.121,.412,'8b7214')):
        ring=rect(w,d,z)
        bridge(prev,ring,col(tint))
        prev=ring
    g.face(prev,col('725618'))


def green_shell():
    # Deep stamped panel, six vertical grooves and two folded reflective strips.
    half=.793
    def p(x,z,d=0):
        return x,-.262+z*.186-d,z
    b(0,0,.023,1.55,.499,.051,'1d2731')
    g.face([p(-half,.046),p(half,.046),(half,.262-.046*.186,.046),(-half,.262-.046*.186,.046)],'173235')
    for s in (-1,1):
        with trans(0,0,0,(1-s)*pi/2):
            def band(x1,x2,lo1,lo2,hi1,hi2,c1,c2,d=0):
                g.face([p(x1,lo1,d),p(x2,lo2,d),p(x2,hi2,d),p(x1,hi1,d)],[c1,c1,c2,c2])
            band(-half,half,.046,.046,.091,.091,'15302f','254644')
            band(-half,-.377,.091,.091,.522,.522,'1c4142','225e58')
            band(.377,half,.091,.091,.522,.522,'1c4142','225e58')
            band(-.377,-.241,.326,.447,.522,.522,'20524e','225e58')
            band(.241,.377,.447,.326,.522,.522,'20524e','225e58')
            band(-.241,.241,.447,.447,.522,.522,'215855','225e58')
            band(-half,half,.522,.522,.793,.793,'225e58','31786a')
            a=[(-.377,.091),(.377,.091),(.377,.326),(.241,.447),(-.241,.447),(-.377,.326)]
            edge=[p(x,z) for x,z in a]
            deep=[p(x*.944,.271+(z-.271)*.909,-.044) for x,z in a]
            bridge(edge,deep,'112e33')
            # The web is rebuilt around each narrow inset, leaving no face
            # over the front of the groove.
            lo=deep[0][2]
            left=deep[0][0]
            for k in range(6):
                cx=(k-2.5)*.106
                right=cx-.016
                band(left,right,lo,lo,.315,.315,'193736','1d4947',-.044)
                band(right,cx+.016,lo,lo,.125,.125,'193736','1a3939',-.044)
                groove=[p(cx+u,v,-.044) for u,v in ((-.016,.125),(.016,.125),(.016,.315),(-.016,.315))]
                recess=[p(cx+u,v,-.057) for u,v in ((-.009,.131),(.009,.131),(.009,.309),(-.009,.309))]
                bridge(groove,recess,'113033')
                g.face(recess,'133e40')
                left=cx+.016
            band(left,deep[1][0],lo,lo,.315,.315,'193736','1d4947',-.044)
            band(deep[0][0],deep[1][0],.315,.315,deep[2][2],deep[2][2],'1d4947','1d4947',-.044)
            g.face(deep[2:],'1d4947')
            for k in (-1,1):
                g.face([p(.184*k,.562,.005),p(.337*k,.562,.005),p(.337*k,.636,.005)],'b1bbc0')
                band(.337*k,.772*k,.562,.562,.636,.636,'adb2be','bcc3c9',.005)
                band(.164*k,.324*k,.603,.653,.646,.702,'b6bac2','c2cccf',.005)
                band(.324*k,.772*k,.653,.653,.702,.702,'b6bac2','c2cccf',.005)
            band(-.164,.164,.603,.603,.646,.646,'a7afb8','b5bfc0',.005)
            a,d=p(half,.046),p(half,.793)
            g.face([a,(half,-a[1],.046),(half,-d[1],.793),d],
                   ['183336','183336','27504e','27504e'])
    bottom=[p(-half,.793),p(half,.793),(half,.262-.793*.186,.793),(-half,.262-.793*.186,.793)]
    lid=[(-.784,-.089,.819),(.784,-.089,.819),(.784,.089,.819),(-.784,.089,.819)]
    bridge(bottom,lid,'438578')
    g.face(lid,'568c80')


def barrier(x,y,angle=0,yellow=False):
    with trans(x,y,support(x,y),angle,width=.854 if yellow and x>0 else 1,height=.792 if yellow else 1):
        if yellow:
            yellow_shell(x<0)
        else:
            green_shell()
        contact(0,0,1.175,.434)


def cone(x,y):
    underpass=x>22
    with trans(x,y,support(x,y),0,.837 if underpass else 1):
        # Stepped rubber base, flared shoulder and a hollow tip. The bright
        # pair of bands shares the taper of the plastic shell.
        profile=[(-.003,.207,'25232b'),(.019,.223,'38343c'),(.047,.222,'27212a'),
                 (.056,.207,'49414a'),(.076,.207,'302b33'),(.093,.195,'393339'),
                 (.127,.194,'39303a'),(.146,.171,'50454b'),(.166,.168,'6e2c28'),
                 (.211,.158,'9b3023'),(.481,.094,'c23624'),(.526,.083,'edd6c7'),
                 (.601,.065,'bd3526'),(.655,.052,'f6e2db'),(.768,.025,'cb412b'),
                 (.777,.019,'df6450'),(.777,.011,'8f3224'),(.745,.013,'6b241b')]
        dark=np.array((.21,.259,.356)) if underpass else np.array((.889,.941,.959))
        n=16
        prev=None
        for h,rad,c in profile:
            tint=g.rgb(c)*dark
            ring=[(rad*sin(2*pi*i/n),-rad*cos(2*pi*i/n),h) for i in range(n)]
            if prev is None:
                g.face(ring[::-1],tint)
            else:
                for i in range(n):
                    t=2*pi*(i-.5)/n
                    g.face([prev[i-1],prev[i],ring[i],ring[i-1]],tint*(.82+.21*cos(t-.83)))
            prev=ring
        g.face(prev,'241821')
        for k in range(4):
            with trans(0,0,0,k*pi/2+.44):
                # Angled reflective lens strips alternate with square plaques.
                def face(w,z1,z2,d,c):
                    g.face([(u*w,-.229+z*.242-d,z) for u,z in ((-1,z1),(1,z1),(1,z2),(-1,z2))],c)
                a=[(u*.047,-.202,.038) for u in (-1,1)]+[(u*.047,-.136,.276) for u in (1,-1)]
                b0=[(u*.041,-.229+.242*z,z) for u,z in ((-1,.047),(1,.047),(1,.268),(-1,.268))]
                bridge(a,b0,g.rgb('4c4149')*dark)
                g.face(b0,g.rgb('423038')*dark)
                face(.032,.062,.244,.003,'d9a832' if underpass else 'aa2143')
                face(.022,.078,.236,.006,'fff479' if underpass else 'ff4064')
                face(.029,.253,.263,.004,'ffe790' if underpass else 'ffb295')
            with trans(0,0,0,k*pi/2+.44+pi/4):
                r((0,-.158,.178),(0,-.197,.178),.039,g.rgb('51414c')*dark,8)
                face(.052,.132,.226,.005,g.rgb('ad8981')*dark)
                face(.045,.139,.219,.008,g.rgb('803038')*dark)
        contact(0,0,.391,.283)


def guard(x,y,angle,length=1.7,color='454753',height=.76):
    rail(x,y,angle,length,color,height)
    with trans(x,y,.15,angle):
        r((-length/2,0,height*.546),(length/2,0,height*.546),.031,'273442')


def mast_lamp(x,y):
    """Overhung street light with two independent drooping service loops."""
    with trans(x,y,0):
        line([(0,0,6.97),(-.053,0,7.159),(-.102,0,7.192),(-1.485,0,7.192)],.027,'242a36')
        b(-1.335,0,7.157,.144,.228,.143,'34343c')
        # Rounded nose, folded dark rim and a recessed glass underside.
        outline=[(-1.315,-.16),(-1.846,-.16),(-1.947,-.13),(-2.014,-.046),
                 (-2.014,.046),(-1.947,.13),(-1.846,.16),(-1.315,.16)]
        ring=None
        for scale,z,c in ((.86,7.295,'85818a'),(.994,7.248,'666676'),(1,7.174,'3a3c49'),
                          (.934,7.139,'141a27'),(.739,7.139,'292b36'),(.71,7.16,'464555')):
            pts=[(-1.666+(u+1.666)*scale,v*scale,z) for u,v in outline]
            if ring is None:g.face(pts,c)
            else:bridge(ring,pts,c)
            ring=pts
        g.face(ring,'807b7b')
        for a in (-1,1):
            post(-1.33,.089*a,7.043,.073,.027,'20202b')
        # The lower return hangs past the box then turns up to the gland.
        for knots in (((-1.335,-.089,7.067),(-1.128,-.14,6.302),(-.511,-.12,5.96),(-.465,-.111,6.455)),
                      ((-1.335,.089,7.067),(-.962,.158,5.238),(-.268,.178,4.492),(-.252,.105,5.732)),
                      ((-1.113,0,7.192),(-.689,-.049,7.213),(-.227,-.044,7.467),(-.044,0,7.776))):
            wire=[]
            for t in np.linspace(0,1,23):
                u=1-t
                wire.append(np.array([u**3,3*u*u*t,3*u*t*t,t**3]) @ knots)
            line(wire,.012,'272431',6)
        r((-.443,-.111,6.455),(-.497,-.111,6.455),.041,'37323f')
        post(-.252,.105,5.683,.059,.044,'302d3e')
        for j in range(6):
            b(-.236,-.206,6.509-j*.052,.314,.017,.023,'383d48')


def hardware():
    g.group('33 路口 · 路锥与护栏')
    # The barricade crosses the road beyond the kerb. Its short return
    # begins behind the first row and the final cone stays clear of the door.
    for i in range(6):
        with trans(-7.327,-57.064+i*1.638,0,pi/2,height=1.225):
            green_shell()
            contact(0,0,1.175,.434)
    for i in range(7):
        with trans(0,0,0,height=1.218):
            cone(-6.725,-57.724+1.582*i)
    for i in range(2):
        barrier(-8.691-i*1.645,-47.692)
        cone(-8.268-i*1.389,-47.115)
    cone(-9.62,-45.925)
    cone(-10.241,-45.768)
    for i in range(2):
        barrier(28.419-i*.034,-47.123+1.389*i,pi/2+.024,True)
    barrier(27.242,-47.326,0,True)
    barrier(25.813,-47.326,0,True)
    cone(28.181,-45.341)
    barrier(-7.233,-11.33,pi/2,True)
    for i in range(3):
        guard(5.312,-20.847+i*1.755,pi/2,1.596,'33394a')
    for x,y,a in ((-5.714,-32.72,pi/2),(-5.638,-10.12,pi/2),
                  (14.282,-47.351,0),(16.56,-47.351,0),
                  (27.788,-18.72,pi/2),(27.788,-16.92,pi/2),(41.71,-30.612,0),(40.012,-30.612,0),(38.37,-25.774,pi/2)):
        guard(x,y,a)
    for i in range(3):
        with trans(27.446,-37.485+i*1.271,.15,pi/2):
            from scene33_jewels import silk
            from scene33_street_parts import contact as stamp
            a=np.linspace(0,pi/2,15)
            curve=[(-.6,0,.003),(-.6,0,.257)]
            curve+=[(-.419-.181*cos(t),0,.397+.18*sin(t)) for t in a]
            curve+=[(.419+.181*sin(t),0,.397+.18*cos(t)) for t in a]
            curve+=[(.6,0,.257),(.6,0,.003)]
            silk(np.c_[curve,np.full(len(curve),.036)],'54565e',18,.437,59)
            silk(np.array([[-.595,0,.294,.016],[.595,0,.294,.016]]),'353834',14,.348,14)
            for a in (-.6,.6):
                post(a,0,-.001,.025,.049,'313444')
                stamp(a,0,.153,.137)
    rail(-7.426,-34.277,pi/2,1.309,'e3b834',.68)
    for i in range(3):
        guard(-.925+1.982*i,-59.411,0,1.811,'303645')
    for x,y,a in ((21.2,-47.421,0),(-18.194,-5.729,0)):
        guard(x,y,a,2.102)
    g.group('33 交通 · 信号柱与路灯')
    signal(-5.917,-6.425)
    signal(-50.0,-5.356,pi/2,red=True)
    signal(-5.838,-41.05)
    signal(26.683,-59.46,pi/2)
    signal(38.586,-59.38,pi,True)
    for x,y,s,t in ((-5.522,-25.431,1,0),(5.727,-14.018,-1,0),
                    (-23.622,-47.141,0,-1),(-40.03,-5.65,0,1)):
        lamp(P,x,y,s,t)
        contact(x,y,.32,.24)
    x,y=5.798,-8.622
    post(x,y,.15,7.727,.081,'43414b')
    for z in (6.721,7.481,7.786):
        b(x,y,z,2.135,.074,.067,'535463')
        for s in (-1,1):
            post(x+s*.744,y,z,.17,.053,'4c4649')
    b(x-.212,y,6.146,.499,.405,.835,'575b64')
    b(x-.212,y,6.593,.61,.465,.094,'7e8190')
    mast_lamp(x,y)
    # Pearl diffuser with a narrow metal return facing the approach.
    with trans(5.271,-16.263,.15):
        post(0,0,.003,3.654,.093,'333343')
        post(0,0,.002,.305,.163,'2c2a3c')
        b(0,-.063,2.679,.582,.328,1.462,'622e30')
        b(0,-.235,2.683,.533,.025,1.401,'edb483')
        gradient(0,-.255,2.683,.488,1.332,'fff4cb','ffffed')
        for z in (1.935,3.421):
            b(0,-.075,z,.616,.404,.059,'383740')
    for z in (5.777,6.712):
        line([(x,y,z),(x-.725,y,z),(x-.725,y,z+.372),(x-.226,y,z+.375)],.023,'464651')
    line([(x,y,2.1),(x,y,3.558),(x-.261,y,3.937)],.045,'4c4557')
    post(x-.262,y,3.116,.861,.19,'ffdda4')
    for z in (3.104,3.956):
        post(x-.262,y,z,.067,.226,'785338')
    g.group('33 道旁 · 花木与绿篱')
    for x,y,pink,a,k in (
            (-5.938,-36.018,True,pi,.809),
            (27.354,-27.019,True,pi,.857),(26.154,-34.894,True,pi,.481),
            (39.592,-15.021,True,0,.937),(-5.8,-25.941,True,pi,.795),
            (-5.884,-9.675,True,pi,.728),(-5.917,-18.869,True,pi,.747),
            (5.865,-13.214,True,0,.713),(6.781,-15.804,False,0,.597),(5.693,-22.173,False,0,1.045),(6.186,-39.541,True,0,.901),
            (39.841,-59.143,True,pi/2,.8),(-22.68,-6.542,False,-pi/2,.455),
            (-28.445,-6.119,False,-pi/2,.811),(12.252,-6.037,True,-pi/2,.994),
            (34.925,-5.972,False,-pi/2,.878),(18.575,-47.19,True,pi*.5,.925)):
        plant(x,y,pink,a,k)
    plant(37.254,-59.683,True,pi*.5,.759)
    plant(36.697,-12.681,True,pi*.5,1.278)
    for x,y,turn in ((27.175,-17.973,0),(26.858,-36.512,0),(39.614,-15.155,0),(29.271,-59.241,pi*.5),
                     (12.394,-58.856,pi*.5),(-37.411,-6.144,pi*.5),(46.561,-6.131,pi*.5),(6.265,-16.848,0)):
        hedge(x,y,turn,.963)


def ground_field():
    # Single world-space field shared by pavers, asphalt, kerbs and white paint.
    # Soft tree canopies and contact patches are evaluated at common vertices.
    sx=16
    h,nwidth=77*sx+1,108*sx+1
    ys,xs=np.indices((h,nwidth),dtype='f')
    xs=xs/sx-54
    ys=ys/sx-82
    sun=np.ones((h,nwidth),'f')
    def ramp(v):
        a=np.clip(v,0.,1.)
        return a*a*(3-2*a)
    shade=ramp((xs-2)/8)*ramp((-ys-29)/13)+.7*ramp((-xs-3)/12)*ramp((-ys-22)/13)
    shade*=1-.442*ramp((xs-19)/7)
    shade+=.29*ramp((xs-8)/11)*ramp((-ys-9)/14)
    shade=np.clip(shade,0,1)
    # Shop spill falls across the tiles in front of the glass.
    display=ramp((xs-23.5)/1.5)*ramp((28.6-xs)/1.43)*ramp((-ys-34)/2.11)*ramp((ys+45)/2.34)
    shade*=1-.87*display
    sun-=shade*.34
    deep=ramp((-ys-48)/3.12)*ramp((xs-1)/19)
    sun*=1-.389*deep
    rr=np.random.default_rng(136)
    leaves=np.zeros_like(sun)
    def dab(x,y,w,d,t,depth):
        k=max(w,d)*2
        il,ih=max(0,round((y-k+82)*sx)),min(h,round((y+k+82)*sx)+1)
        jl,jh=max(0,round((x-k+54)*sx)),min(nwidth,round((x+k+54)*sx)+1)
        x0,y0=xs[il:ih,jl:jh]-x,ys[il:ih,jl:jh]-y
        f=((x0*cos(t)+y0*sin(t))/w)**2+((x0*sin(t)-y0*cos(t))/d)**2
        sun[il:ih,jl:jh]*=1-depth*np.exp(-f*1.655)
    for x,y,k in trees:
        dab(x,y,k*.8,k*.75,0,.48)
        dab(x+.776*k,y-.46*k,2.6*k,1.91*k,.32,.209)
        for i in range(68):
            a,b0=rr.normal(0,.76,2)
            cv.circle(leaves,(round((x+54+a*k+1.03)*sx),round((y+82+b0*k-.55)*sx)),
                      int(rr.uniform(2,7)),.249,-1)
    for x,y,w,d,a,occlusion in contacts:
        dab(x,y,w,d,a,occlusion)
        dab(x+w*.144,y-d*.071,w*1.238,d*1.212,a,.16)
    sun-=cv.GaussianBlur(leaves,(13,13),2.44)
    sun=np.clip(sun,.339,1)
    rgb=sun[...,None]*(255-shade[...,None]*np.array([87,50,6]))
    # The first avenue gets warm diffuse light. A soft transition around
    # the intersection keeps the pavement and road on a common field.
    warm=ramp((xs-29)/7)*ramp((ys+50)/8)*ramp((-ys-21)/8)
    rgb+=warm[...,None]*np.array([32.,24.,18.])
    rgb-=ramp((29-xs)/14)[...,None]*ramp((-ys-17)/16)[...,None]*np.array([14.,12.,10.])
    # Indirect blue light below the eastern cherry crown. Gaps in the
    # projected foliage pick up a little warm light from the display.
    px=ys+29.91
    py=49.63-xs
    canopy=np.exp(-((px+.26*py)/1.03)**2-(py/1.16)**2)
    dapples=rr.random((h,nwidth),dtype='f')
    dapples=cv.GaussianBlur(dapples,(7,7),1.54)
    amount=np.clip(canopy*1.61+.156-(dapples-.46)*5,0,1)*np.minimum(1,canopy*4)
    rgb=rgb*(1-.63*amount[...,None])+amount[...,None]*[1,7,26]
    rgb+=np.maximum(0,dapples-.559)[...,None]*canopy[...,None]*[820,280,430]
    rgb+=display[...,None]*np.array([89.,71.,57.])
    rgb=np.maximum(rgb,0)
    def sample(x,y):
        a=np.rint((y+82)*sx).astype(int).clip(0,h-1)
        b0=np.rint((x+54)*sx).astype(int).clip(0,nwidth-1)
        return rgb[a,b0]
    return sample


def surface(sample,x0,y0,x1,y1,z,key,span,c=(1,1,1),step=.25):
    cols=ceil((x1-x0)/step)
    rows=ceil((y1-y0)/step)
    x,y=np.meshgrid(np.linspace(x0,x1,cols+1),np.linspace(y0,y1,rows+1))
    x,y=x.ravel(),y.ravel()
    xyz,col,uv,idx=g.groups.setdefault((g.name,key),([],[],[],[]))
    count=len(x)
    top=len(xyz)
    xyz.extend(np.c_[x,y,np.full(count,z)])
    col.extend(np.minimum(255,sample(x,y)*np.array(c)))
    uv.extend(np.c_[x/span,-y/span])
    base=np.arange(count).reshape(rows+1,cols+1)[:-1,:-1].ravel()
    idx.extend((top+base[:,None]+np.array([0,1,cols+2,0,cols+2,cols+1])).ravel())


def kerb(sample,x0,y0,x1,y1):
    horizontal=y0==y1
    for i in range(ceil(abs(x1-x0)+abs(y1-y0))):
        a,b0=(x0+i,y0) if horizontal else (x0,y0+i)
        c,d=(a+1,b0) if horizontal else (a,b0+1)
        col=sample(np.array([a,c]),np.array([b0,d]))
        g.face([(a,b0,-.019),(c,d,-.019),(c,d,.151),(a,b0,.151)],
               [col[0]*.46,col[1]*.46,col[1]*.536,col[0]*.536],
               '街道混凝土',[(0,1),(.45,1),(.45,.91),(0,.91)])


def ground():
    shade=ground_field()
    g.group('33 地面 · 接合车道')
    for x0,y0,x1,y1 in [(-54,-58,54,-48),(-5,-48,5,-5),(28,-48,38,-13),(38,-41,62,-31)]:
        # Preserve the brighter warm-grey road in front of the first two shops.
        if x0==28:
            raw=cv.imdecode(g.paints['Asphalt'][0],cv.IMREAD_COLOR)[:,:,::-1].astype('f')
            g.paint('首街灰沥青',np.array([93,89,91])+(raw-raw.mean(axis=(0,1)))*.83)
        surface(shade,x0,y0,x1,y1,0,'首街灰沥青' if x0>=28 else 'Asphalt',6,(1.02,1,.988))
    g.group('33 地面 · 方砖与路缘')
    for x0,y0,x1,y1 in [(-54,-48,-5,-5),(5,-48,28,-5),(38,-48,62,-41),(38,-31,62,-5),
                         (28,-13,38,-5),(-54,-82,54,-58)]:
        # Denser mesh only near the street, coarse vertices beneath foundations.
        a=min(x0+4,x1)
        c=max(x1-4,a)
        for xa,xb,step in ((x0,a,.205),(a,c,.56),(c,x1,.205)):
            if xb<=xa:continue
            surface(shade,xa,y0,xb,y1,.15,'小方砖',2.37 if x0==38 else 2.74 if x0==5 else 4.46,
                    (.951,.966,.986),.091 if xa==38 else step)
    for edge in [(-54,-58,54,-58),(-54,-48,-5,-48),(5,-48,28,-48),(38,-48,54,-48),
                 (28,-13,38,-13),(-5,-48,-5,-5),(5,-48,5,-5),(28,-48,28,-13),(38,-48,38,-41),(38,-31,38,-13),(38,-41,62,-41),(38,-31,62,-31)]:
        kerb(shade,*edge)
    for X,Y,A,B in [(-54,-58.18,54,-58),(-54,-48,-5,-47.82),(5,-48,28,-47.82),
                   (38,-48,54,-47.82),(28,-13,38,-12.82),(-5.18,-47.82,-5,-5),(5,-47.82,5.18,-5),
                   (27.82,-47.82,28,-13),(38,-47.82,38.18,-41.18),(38,-31,38.18,-13),(38,-41.18,62,-41),(38.18,-31,62,-30.82),(-54,-5.20,-5.18,-5),(5.18,-5.20,54,-5)]:
        surface(shade,X,Y,A,B,.155,'街道混凝土',2,(1.27,1.27,1.27),.52)
    g.group('33 车道 · 白线与过街条')
    def mark(x0,y0,x1,y1,c=(1,1,1)):
        surface(shade,x0,y0,x1,y1,.005,'街道标线',2,c,.81)
    for a in (-4.392,4.392):
        mark(a-.058,-40.594,a+.058,-8.427)
        if a<0:mark(a+32.945,-43.195,a+33.055,-13.466)
        else:
            # The line on this side is set in from the kerb.
            mark(a+32.817,-47.42,a+33.143,-41.076)
            mark(a+32.817,-30.926,a+33.143,-13.466)
            mark(38.165,-31.603,61.975,-31.277)
            mark(38.167,-40.437,61.973,-40.311)
        mark(-2.002,-53+a-.062,26.982,-53+a+.062)
    for y,end in ((-38.391,-30.946),(-26.754,-23.245),(-19.155,-15.147),(-10.975,-8.392)):
        mark(-.078,y,.078,end)
    for j in range(6):
        y=-45+j*5.14
        mark(32.931,y,33.069,y+2.166)
        mark(-.753+j*5.168,-53.065,1.389+j*5.168,-52.935)
    # The crossing sits just south of the overhead signals, bounded
    # by two white lines. The yellow line runs across the near approach.
    for j in range(12):
        x=-4.873+j*.843
        mark(x,-44.413,x+.457,-41.137)
    mark(-4.966,-44.745,4.966,-44.575)
    mark(-4.966,-40.979,4.966,-40.812)
    mark(-4.982,-46.562,4.982,-46.375,(1,.617,.183))
    mark(-6.944,-57.904,-6.809,-48.072)
    mark(27.841,-57.321,27.989,-48.692,(1.01,.621,.239))
    # White thresholds and inset iron utility lids at the shop entrances.
    for x,y in ((42.82,-31.895),(29.403,-43.472),(-3.957,-22.7),(31.026,-45.629)):
        post(x,y,0,.008,.337,'454449',32)
        post(x,y,.008,.003,.284,'373741',32)
        for j in range(-3,4):
            b(x,y+j*.057,.012,.403-abs(j)*.024,.013,.004,'262531')

    # Raised approach, flush ramp into the junction. Shift the white lines
    # and ironwork by exactly the same profile as the road underneath.
    for (label,mat),(verts,_,_,_) in g.groups.items():
        if mat!='首街灰沥青' and not label.startswith(('33 车道','33 路口 · 路锥与护栏')):continue
        pts=np.asarray(verts,dtype=float)
        m=(pts[:,0]>=28)&((pts[:,0]<=38)|((pts[:,1]>=-41)&(pts[:,1]<=-31)))&(pts[:,1]>=-48)
        pts[m,2]+=.107*np.clip((pts[m,1]+48)/4,0,1)
        verts[:]=list(pts)
