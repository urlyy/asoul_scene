"""33. Individual shopfronts, fitted case, pets and street food counter."""
from math import sin,cos,pi,tau,exp
import numpy as np
from scene33_street_parts import (b,r,ball,trans,post,line,field,panel,gradient,board,
                                  doll,contact,rng,g,uv)


def trinkets():
    import scene33_jewels
    scene33_jewels.build()


def pets():
    import scene33_pets as details
    import scene33_window,scene33_balloons
    g.group('33 宠物 · 店招与猫耳入口')
    b(.12,1.937,2.554,10.985,.858,5.108,'51303b')
    b(.12,.462,3.966,10.979,1.504,2.241,'572737')
    for k in range(27):
        z=2.929+k*.079
        b(.12,-.323,z,10.93,.071,.062,'522535')
    b(.522,-.361,3.647,4.71,.055,.669,'dbdad2')
    details.lettering()
    g.face([(-5.374,-.031,0),(-1.381,-.031,0),(-1.381,-.031,2.865),(-5.374,-.031,2.865)],
           'd2c6ca','水磨石',[(0,1.31),(1.75,1.31),(1.75,0),(0,0)])
    with trans(-3.657,-.961,0,width=1.068,height=1.083):
        details.portal()
    with trans(-.055,-.322,-.093):
        scene33_balloons.build()
    for _ in range(12):rng.random()
    scene33_window.build(details)


def spun(profile,n=24):
    """Cross-section of lacquer, glazed ceramics and thin rolled metal."""
    from scene33_jewels import strip
    t=tau*np.arange(n)[None,:]/n
    radius,z=np.array([p[:2] for p in profile]).T[:,:,None]
    points=np.stack([radius*np.cos(t),radius*np.sin(t),z+0*t],-1)
    color=np.stack([g.rgb(row[2]) for row in profile])[:,None,:]
    strip(points,color*(.84-.15*np.sin(t)-.09*np.cos(t)+.14*np.cos(2*t+.39)**12)[:,:,None],seal=True)


def ramen_emblem():
    # The soup is tilted down towards the street. The outer lip rises to
    # the right. Garnishes, egg and noodles all sit in the same tilted plane.
    g.group('33 加碗面 · 斜碗与配料')
    for x in (-2.34,-1.744):
        r((x,-.868,4.859),(x,-1.359,5.491),.062,'372a38',10)
    with trans(-1.954,-1.572,5.874,.622,1.171):
        a,h=.88,-.441
        tilt=np.array(((cos(h),0,sin(h)),(0,1,0),(-sin(h),0,cos(h))))
        g.frame=(g.frame[0]@tilt@np.array(((1,0,0),(0,cos(a),-sin(a)),(0,sin(a),cos(a)))),g.frame[1])
        spun([(.372,-.651,'512731'),(.394,-.643,'9d3b3a'),(.408,-.563,'632a36'),
              (.536,-.532,'852838'),(.702,-.472,'912533'),(.87,-.384,'a42730'),
              (1.019,-.254,'ab2732'),(1.143,-.092,'9f222e'),(1.171,-.012,'592334'),
              (1.176,.019,'aa5960'),(1.16,.043,'ffe8d8'),(1.124,.042,'f7ede5'),
              (1.086,-.012,'dfcdba'),(1.029,-.103,'8a6240'),
              (1.014,-.095,'ae7045'),(.89,-.082,'cb8b4a'),(.32,-.076,'da9e57')],48)
        with trans(-.193,.412,-.018,.173):
            ball(0,0,.062,.437,.369,.286,'e5dfdb',28,13)
            ball(.054,-.026,.294,.208,.194,.089,'ab6822',22,9)
        for i in range(4):
            t=np.linspace(.92+i*.31,2.66*pi+i*.239,40)
            radius=.51-.075*i
            path=np.stack([.067+radius*np.cos(t),-.135+radius*.618*np.sin(t),
                           -.048+.039*np.sin(2*t+i*.93)+i*.033],-1)
            line(path,.038,'f4d9a1',9)
        for x,y in ((-.773,-.374),(-.617,-.439),(-.579,-.218),(.591,.303),(.726,.177),(.724,.434)):
            with trans(x,y,-.101):
                spun([(.097,0,'2a5024'),(.124,.09,'7ca441'),(.11,.127,'a7bf54'),
                      (.057,.121,'70962c'),(.055,.034,'2d481c')],14)
        for s in (-1,1):
            r((.13,-.182+.065*s,-.085),(1.728,.706+.168*s,.384),.027,'502126',10,1.67)


def bench(width=1.376,bright=False):
    # Bent sheet with an actual through-opening at both ends. The inner
    # radius of each opening and the turned edges are visible in side view.
    from scene33_jewels import strip
    def corners(w,h,rad,z):
        return np.array([(u*(w-rad)+rad*cos(t),z+v*(h-rad)+rad*sin(t))
                         for i,(u,v) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1)))
                         for t in np.linspace(i*pi/2,(i+1)*pi/2,5)])
    rim=corners(.269,.1928,.016,.1922)
    hole=corners(.147,.104,.036,.172)
    for s in (-1,1):
        x=s*(width/2-.019)
        def end(d,p):
            return np.column_stack([np.full(len(p),x+d*s),p])
        strip(np.stack([end(.019,rim),end(.019,hole),end(-.019,hole),
                        end(-.019,rim),end(.019,rim)]),
              np.array([g.rgb(a) for a in ('a69f93','928c83','3e414b','646571','777980')])[:,None,:])
        contact(x,0,.233,.329,depth=.69)
    # The bend sweeps continuously from one outer corner to the other.
    bend=[(-width/2,.385),(-width/2+.009,.406),(-width/2+.024,.419),
          (-width/2+.047,.423),(width/2-.047,.423),(width/2-.024,.419),
          (width/2-.009,.406),(width/2,.385),(width/2-.038,.38),(-width/2+.038,.38)]
    edge=['635f60','959289','c9c3ae','fff4c5' if bright else 'ccc3b9','fff3cb' if bright else 'd8d0c6',
          'beb6a5','978e86','6a6872','333339','30303a']
    for s in (-1,1):
        g.face([(x,.27*s,z) for x,z in bend],'44474e')
    strip(np.array([[(x,y,z) for x,z in bend] for y in (-.27,.27)]),
          np.array([g.rgb(a) for a in edge]))
    contact(0,0,width*.547,.338,depth=.29)


def cat_sign():
    # Outline traced in the front plane of the menu return, including
    # the raised tail and the negative space between the feet.
    outline=[(478,1214),(482,1212),(488,1214),(494,1218),(506,1220),(512,1222),
             (521,1220),(528,1221),(530,1224),(528,1233),(525,1241),(525,1249),
             (521,1262),(529,1276),(538,1285),(551,1293),(552,1297),(548,1300),
             (541,1301),(542,1306),(550,1304),(558,1304),(561,1307),(560,1313),
             (555,1318),(544,1321),(541,1333),(536,1342),(526,1349),(512,1355),
             (509,1366),(504,1371),(494,1374),(489,1372),(490,1368),(498,1363),
             (499,1350),(490,1348),(481,1342),(474,1333),(468,1319),(467,1310),
             (461,1314),(456,1314),(454,1310),(457,1302),(463,1287),(467,1273),
             (468,1252),(467,1239),(468,1234),(474,1228)]
    def point(p,y=0):
        return (.011*(p[0]-505),y,.086+.011*(1374-p[1]))
    def cross(a,c,p):
        return (c[0]-a[0])*(p[1]-a[1])-(c[1]-a[1])*(p[0]-a[0])
    points=outline.copy()
    while len(points)>2:
        for i,c in enumerate(points):
            a,d=points[i-1],points[(i+1)%len(points)]
            if cross(a,c,d)<=0: continue
            if any(cross(a,c,q)>=0 and cross(c,d,q)>=0 and cross(d,a,q)>=0
                   for q in points if q not in (a,c,d)): continue
            tri=[a,c,d]
            g.face([point(q) for q in tri],
                   [g.rgb('f1ede2')*(.78+.19*(1374-q[1])/162) for q in tri])
            g.face([point(q,.046) for q in reversed(tri)],'b29f89')
            points.pop(i)
            break
        else:
            raise ValueError('Invalid cat sign contour')
    for a,c in zip(outline,outline[1:]+outline[:1]):
        g.face([point(a),point(c),point(c,.046),point(a,.046)],'786054')
    def ink(contour,rad=.006,color='685259',y=-.015):
        # Stitch one continuous round stroke. Cutting independent rods on
        # each corner stacks their end faces exactly on top of one another.
        from scene33_jewels import strip,norm
        q=np.array([point(p,y) for p in contour])
        tangent=norm(np.roll(q,-1,axis=0)-q)
        side=norm(np.cross(tangent+np.roll(tangent,1,axis=0),[0.,-1.,0.]))
        if contour[0]!=contour[-1]:
            side[[0,-1]]=np.cross(tangent[[0,-2]],[0.,-1.,0.])
        t=tau*np.arange(8)[None,:,None]/8
        tube=q[:,None,:]+rad*(side[:,None,:]*np.cos(t)+np.array([0.,-1.,0.])*np.sin(t))
        strip(tube,g.rgb(color)*(.93+.07*np.sin(t)),seal=contour[0]!=contour[-1])
    ink(outline+[outline[0]],.019,'f6e6ce',.001)
    ink(outline+[outline[0]],.008,'684c4a',-.018)
    ink([(478,1230),(482,1226),(488,1228)],.009)
    ink([(478,1233),(483,1230),(487,1232)],.008)
    ink([(497,1232),(502,1233),(506,1235)],.011)
    ink([(499,1235),(502,1236),(505,1238)],.006)
    ink([(490,1235),(492,1236),(493,1235)],.008)
    ink([(519,1299),(530,1301),(541,1301)],.006)
    ink([(470,1304),(467,1310)],.007)
    ink([(490,1344),(497,1345),(501,1343),(499,1350)],.006)
    ink([(542,1306),(544,1314),(544,1321)],.007)
    for s in (-1,1):
        tri=[(485,1265),(485+s*9,1259),(485+s*10,1268),(485+s*8,1272)]
        g.face([point(p,-.005) for p in tri],'bba699')
        ink(tri+tri[:1],.006)
    ball(*point((485,1265),-.023),.029,.016,.029,'987969')
    post(.007,.062,.014,.568,.024,'524552')
    post(.007,.013,.005,.038,.295,'353544',24)
    contact(0,0,.413,.303)


def menu():
    g.group('33 加碗面 · 转角餐牌和白猫')
    b(0,.344,1.44,2.013,.79,2.884,'343442')
    b(0,-.117,1.274,1.854,.177,2.345,'50525f')
    b(0,-.221,1.35,1.774,.073,1.976,'393844')
    b(0,-.226,.078,2.016,.125,.123,'561d2a')
    b(0,-.254,.153,2.022,.09,.044,'792438')
    field(0,-.262,1.35,1.746,1.959,
          lambda x,z:g.rgb('272632')+53*exp(-((x+.69)**2+(z-1.64)**2)*3.45),16,12)
    for s in (-1,1):
        b(s*.88,-.268,1.35,.018,.021,1.96,'776e77')
        b(0,-.268,1.35+s*.987,1.771,.024,.016,'99888b')
        for t in (-1,1):
            x,z=s*.868,1.35+t*.969
            g.face([(x,-.285,z),(x-s*.091,-.285,z),(x,-.285,z-t*.094)],'a79b98')
            ball(x-s*.017,-.289,z-t*.019,.011,.008,.011,'403945',8,5)
    # Each horizontal plaque has a rolled rim, a shadow gap and separate
    # end caps. Reuse only its own line of the original text atlas.
    for j,w in enumerate((.694,1.151,1.147,1.153,1.154,1.157,1.56,1.318)):
        z=2.058 if j==0 else 1.769-.194*(j-1)
        h=.241 if j==0 else .149
        b(0,-.296,z,w+.044,.065,h+.034,'211f2b')
        for s in (-1,1):
            r((-.5*w-.012,-.342,z+s*h*.525),(.5*w+.012,-.342,z+s*h*.525),
              .011,'73656a' if s==1 else '3f4046',8)
            b(s*(w*.5+.016),-.337,z,.024,.043,h+.001,'3d3541')
        v=30+95*j
        panel(0,-.346,z,w,h,'餐牌','d4ced4',
              [((34+412*u)/480,(v+3+76*q)/820) for u,q in uv])
    with trans(.94,-.629,0,-.16,.82):
        cat_sign()


def customer(i):
    from scene33_pets import horse
    from scene33_jewels import sample,silk
    horse(2 if i==0 else 5)
    if i==0:
        with trans(0,.008,.724):
            spun([(.184,-.011,'bb9f8c'),(.212,0,'eaddd0'),(.211,.013,'fff9e8'),(.184,.024,'ece1d7')])
    elif i==1:
        with trans(0,-.024,1.069):
            g.frame=(g.frame[0]@np.array(((cos(.102),0,sin(.102)),(0,1,0),(-sin(.102),0,cos(.102)))),g.frame[1])
            spun([(.196,-.037,'141821'),(.365,-.026,'1c2323'),(.382,-.012,'505042'),
                  (.377,.003,'d9d7ac'),(.244,.013,'dedcb4'),(.249,.029,'1a1c24'),
                  (.24,.066,'1c1c23'),(.239,.072,'343e36'),(.223,.166,'444938'),
                  (.217,.179,'d7d2a9'),(.19,.184,'f4e8c8')],30)
    else:
        # The coat covers the belly but leaves the tail below its hem.
        spun([(.235,.173,'352f39'),(.271,.214,'514448'),(.285,.269,'50464a'),
              (.257,.397,'39323c'),(.23,.525,'3a3038'),(.22,.663,'43363c'),
              (.197,.698,'221e24'),(.206,.776,'463942'),(.188,.798,'615054')])
        for s in (-1,1):
            ball(s*.065,.218,.509,.017,.011,.047,'81a0a1')
            ball(s*.068,.206,.572,.014,.012,.012,'a5afbf')
        ball(0,-.022,1.084,.202,.196,.116,'1e1d25',17,8)
        for j in range(13):
            t=tau*j/13
            x,y=.199*sin(t),-.203*cos(t)
            silk(sample([(.21*x,.21*y-.018,1.175,.035),(.92*x,.84*y-.027,1.13,.052),
                         (x,y-.026,1.078,.034),(x+.038,y-.034,1.045+.039*sin(3*t),.007)],3),
                 '201e25',8,.04,6)


def ramen_counter():
    from scene33_pets import horse
    g.group('33 加碗面 · 木格柜台与后厨')
    for x in (-5.883,-.116,2.928,5.802):
        b(x,-.153,1.37825,.228,.381,2.7585,'353747')
    gradient(-2.948,.074,1.48,5.629,2.56,'574442','282d3d')
    # Rounded upper corners of the two-pane serving hatch.
    b(-3.735,.023,1.589,2.118,.088,1.387,'35384b')
    for x in (-4.24,-3.23):
        gradient(x,-.028,1.61,.957,1.31,'3b4052','25263a')
    for s in (-1,1):
        x=-3.735+1.054*s
        b(x,-.056,1.597,.105,.14,1.23,'474a60')
        line([(x-.132*s*(1-cos(t)),-.062,2.212+.132*sin(t))
              for t in np.linspace(0,pi/2,8)],.058,'555770',8)
    b(-3.735,-.064,2.344,1.87,.119,.103,'55586a')
    b(-3.735,-.064,1.63,.051,.109,1.369,'484b62')
    with trans(-3.583,-.339,.882,-.06,.865):
        horse(5)
        with trans(0,-.039,1.044):
            spun([(.176,-.015,'e0d9d0'),(.191,.015,'f1eadd'),(.188,.071,'c6bfbf'),
                  (.216,.272,'e5e1e1'),(.207,.288,'f6f2eb')])
        for s in (-1,1):
            r((0,-.178,.79),(.108*s,-.208,.809),.023,'93a258',10,2.43)
            ball(.126*s,-.02,.503,.103,.191,.188,'f3eadc',12)
        ball(0,-.195,.79,.038,.027,.037,'697a38')
    b(-2.939,-.604,.47075,5.548,1.306,.9435,'41293a')
    b(-2.939,-.743,.981,5.666,1.452,.089,'31242b')
    b(-2.934,-.705,1.031,5.643,1.469,.024,'9b7853')
    for j in range(63):
        x=-5.607+j*.086
        b(x,-1.268,.507,.079,.047,.816,('693e3c','72423e','804744')[j%3])
    for z in (.041,.107):
        b(-2.949,-1.284,z,5.47,.061,.044,'601d2b')
    b(-3.411,-.561,1.192,2.875,.154,.31,'906b48')
    for j in range(6):
        gradient(-3.411,-.643,1.064+j*.05,2.869,.044,'76513c','a27b55')
    b(-3.411,-.582,1.354,2.939,.249,.041,'c0945f')
    for x in (-4.689,-1.167):
        with trans(x,-1.183,1.039):
            spun([(.077,0,'343332'),(.08,.029,'384039'),(.15,.082,'596b59'),
                  (.196,.151,'748a70'),(.199,.17,'969e7d'),(.18,.17,'52695b'),(.142,.098,'232f2d')],18)
    with trans(-3.957,-1.146,1.039):
        spun([(.051,.001,'542831'),(.063,.018,'974646'),(.047,.115,'aa5450'),
              (.029,.143,'ab7973'),(.024,.192,'e0beb3'),(.034,.2,'efe9d9'),(.035,.228,'f5e4c8')],12)
    with trans(-3.788,-1.142,1.039):
        spun([(.07,0,'443835'),(.071,.103,'a08d5a'),(.077,.121,'bdb17d'),
              (.068,.136,'473734'),(.07,.145,'ddc695')],12)
    g.group('33 加碗面 · 通孔长凳与顾客')
    for i,x in enumerate((-4.794,-3.137,-1.481)):
        with trans(x,-2.088,0,scale=.838):
            bench()
            with trans(0,-.011,.422,pi+.048*(i-1),.881):
                customer(i)


def street_vents():
    # Service wall opposite the ramen shop. Left bay, two white vent
    # hoods, their bent conduits and the double yellow rail at the curb.
    from scene33_jewels import strip
    from scene33_street_parts import rail
    g.group('33 直街 · 换气风帽及管线')
    b(-6.501,-.191,1.74,3.427,.483,3.46,'595c69')
    for z in (.937,2.683):
        gradient(-6.501,-.439,z,3.415,1.723,'696977','454b62')
    for x in (-7.121,-5.947):
        # The duct bends down into a hollow lip, with a recessed vent.
        for s in (-1,1):
            b(x+s*.222,-.561,2.927,.027,.232,.357,'8f9098')
        path=[(-.449,3.148),(-.547,3.148)]+[(-.547-.217*sin(t),2.931+.217*cos(t))
               for t in np.linspace(.11,pi/2,10)]+[(-.764,2.749)]
        pts=np.array([[(x+u,d,z) for u in (-.243,.243)] for d,z in path])
        c=np.array([g.rgb('cac8bc')*(.85+.35*exp(-((z-3.109)/.048)**2)) for d,z in path])
        strip(pts,c[:,None,:],False)
        for s in (-1,1):
            g.face([(x+s*.242,d,z) for d,z in path]+[(x+s*.242,-.449,2.749)],'a6a7ab')
        b(x,-.613,2.777,.438,.283,.015,'222936')
        for i in range(5):
            b(x,-.507-i*.049,2.749,.409,.015,.009,'595e6e')
        b(x,-.756,2.759,.491,.029,.031,'969797')
    b(-5.111,-.683,2.782,.619,.528,1.051,'7c7e87')
    for z in (2.531,3.019):
        b(-5.107,-.963,z,.486,.045,.376,'242a3b')
        for j in range(10):
            b(-5.107,-.99,z-.166+.036*j,.469,.023,.014,'4d525d')
    b(-5.427,-.699,2.784,.028,.408,.925,'252c3d')
    for j in range(21):
        b(-5.447,-.699,2.353+.043*j,.02,.389,.017,'494e5b')
    b(-5.181,-.456,.781,.673,.073,1.525,'474b5b')
    b(-5.451,-.521,.791,.043,.073,.105,'8f8c8a')
    for i in range(3):
        z=1.431+.037*i
        radius=.197-.037*i
        path=[(-7.913,-.492,z)]+[(-6.711+radius*sin(t),-.492,z+radius*(1-cos(t)))
              for t in np.linspace(0,pi/2,9)]+[(-6.711+radius,-.492,3.162)]
        line(path,.013,'ababab',7)
    for x in (-7.882,-6.816):
        b(x,-.495,1.467,.086,.087,.146,'2c3140')
    for z in (1.848,2.485,3.12):
        b(-6.555,-.49,z,.144,.068,.042,'2c3142')
    line([(-7.391+.41*t,-.493,1.437-.149*sin(pi*t)) for t in np.linspace(0,1,15)],.012,'87888c')
    with trans(-5.787,-.776,-.15):
        rail(0,0,0,1.309,'e3b834',.68)
    for x in (-7.216,-5.787):
        r((x-.654,-.776,.359),(x+.654,-.776,.359),.029,'c69a24',10)
    g.group('33 直街 · 窗口与暖光矮凳')
    for i,x in enumerate((-3.377,.022)):
        w=2.601 if i==0 else 3.256
        b(x,-.287,1.166,w,.294,2.305,'343847')
        def wash(u,h):
            p=max(0,2.344-h)
            v=exp(-((u-x-.17)/(.205+p*.279))**2-.885*p)
            return g.rgb('292d40')+np.array([178,145,92])*v
        field(x,-.442,1.373,w-.079,1.811,wash,22,16)
        for j in (-.481,-.137,.18,.481):
            b(x+j*w,-.462,1.37,.034,.056,1.83,'888283')
        for h in (.453,2.31):
            b(x,-.477,h,w-.016,.112,.062,'888589')
        b(x+.17,-.546,2.343,.399,.213,.049,'ffedbd')
        for j in range(6):
            b(x,-.493,.042+.063*j,w-.02,.117,.048,'494956')
        with trans(x+.383,-.857,0,scale=.818):
            bench(1.576,True)
        if i==0:
            panel(x-.827,-.505,1.377,.612,.866,'沿街海报1','8f8582')


def ramen():
    with trans(-1.573,-16.405,0,pi):
        street_vents()
    g.group('33 直街 · 车挡横撑')
    for x,y in ((-7.787,-2.808),(-9.594,-2.997)):
        r((x-.848,y,.364),(x+.848,y,.364),.034,'24433a',10)
    g.group('33 沿街柜台 · 檐板与灯笼')
    b(0,.8,2.42,12,1.43,4.84,'4c3e40')
    b(0,-.777,3.958,11.989,1.748,1.979,'302836')
    b(0,-.945,2.943,12.067,2.137,.128,'23232b')
    b(-7.644,-1.127,2.952,3.277,1.801,.113,'292833')
    b(-7.581,-1.181,2.891,3.153,.114,.053,'504759')
    b(0,-1.668,4.928,12.07,.072,.086,'ad8e55')
    panel(-3.117,-1.658,4.013,3.274,1.157,'加碗面')
    panel(.455,-1.658,4.013,2.203,1.157,'拉面')
    for i in range(14):
        with trans((i-8)*1.107,-1.822,2.623,0,.837):
            post(0,0,.208,.131,.014,'32202d')
            spun([(.069,-.251,'1a1722'),(.074,-.21,'32202e'),(.092,-.202,'66222d'),
                  (.132,-.162,'741426')]+
                 [(.133+.019*sin(j*pi/20)-.009*(j%2),-.15+.015*j,'5b101e' if j%2 else '861226')
                  for j in range(21)]+[(.124,.167,'89262b'),(.093,.195,'81242d'),
                                       (.072,.199,'381b28'),(.072,.227,'271926')],14)
    ramen_emblem()
    ramen_counter()
    with trans(.071,-1.047,0,1.188):
        menu()
    g.group('33 加碗面 · 侧门')
    gradient(4.348,.047,1.264,2.426,2.506,'4d4041','2b2932')
    for x in (3.175,4.315,5.465):
        b(x,-.051,1.234,.08,.247,2.456,'443739')
    for z in (.141,2.379):
        b(4.33,-.053,z,2.408,.257,.155,'443739')
    for i in (-1,1):
        post(4.316+i*.12,-.214,1.055,.428,.026,'b79164')
