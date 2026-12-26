"""The two returns in scene 33, in street coordinates (metres)."""
from math import pi, sin, cos, exp
import numpy as np
from scene33_street_parts import (g,b,ball,r,line,post,gradient,field,panel,board,trans,contact,
                                  Bay, Front, condenser,P, rng)


def antenna(x,y,h,length):
    post(x,y,h,length,.029,'38394a',8)
    post(x,y,h,length*.62,.058,'50525e',10)
    for f,q in ((.18,.091),(.27,.142),(.39,.132),(.61,.093)):
        ball(x,y,h+length*f,q,q,q*1.19,'5e6071',10,7)
    r((x,y,h+length*.86),(x,y,h+length*1.15),.024,'43495a',8,.42)


def enclosure(x,y,z,w,h):
    # Single span back panel with different radii on the inner and outer lips.
    corners=((1,1),(1,-1),(-1,-1),(-1,1))
    def loop(d,offset,rad):
        points=[]
        for j,(u,v) in enumerate(corners):
            a=(1-j)*pi/2
            for i in range(6):
                t=a-i*pi/10
                points.append((x+u*(w/2+offset-rad)+rad*cos(t),y+d,
                               z+v*(h/2+offset-rad)+rad*sin(t)))
        return points
    rings=[(loop(.38,.262,.217),'202130'),(loop(.02,.26,.215),'151520'),
           (loop(-.02,.22,.184),'31303a'),(loop(-.022,-.018,.166),'151722')]
    for (p,c),(q,d) in zip(rings,rings[1:]):
        for j in range(len(p)):
            g.face([p[j-1],p[j],q[j],q[j-1]],[c,c,d,d])
    p=rings[0][0]
    g.face(p,'272835')
    p=loop(.01,-.018,.166)
    q=rings[-1][0]
    for j in range(len(p)):
        g.face([p[j-1],p[j],q[j],q[j-1]],'14141c')
    g.face(p,'fffdff','Winter',[(.5+(a-x)/w,.5-(c-z)/h) for a,b0,c in p])
    top=z+h/2+.245
    for s in (-1,1):
        line([(x+s*.353*w,y+.258,top-.025),(x+s*.297*w,y+.267,top+.452),
              (x+s*.267*w,y+.267,top+.516),(x+s*.147*w,y+.267,top+.516)],.074,'191a25',10)
        for t in (-1,1):
            b(x+s*.316*w,y+.717,z+t*.35*h,.133,.718,.142,'353342')
    b(x,y+.253,top+.535,.518*w,.208,.208,'222531')
    b(x,y+.138,top+.542,.468*w,.039,.086,'406d5e')
    b(x,y+.109,top+.549,.459*w,.021,.04,'abffaf')
    for j in (-1,1):
        for k in (0,1):
            u=x+j*(.28+.119*k)*w
            p=top+.41
            r((u,y+.966,p),(u,y-.308,p+.025),.036,'262735',8)
            b(u,y-.311,p-.036,.202,.307,.132,'1d1d27')
            b(u,y-.316,p-.112,.141,.22,.021,'efdfbc')


def headwall():
    g.group('33 内街 · 终端机房和框架')
    # Shared sight-lines from the shop entrance and the two balcony returns.
    with trans(14.849,-31.161,1.834,pi/2,scale=.6,width=1.235,height=1.35):
        b(2.002,.926,5.93,11.959,1.978,11.86,'465266')
        b(2.012,-.005,5.178,11.957,.273,.303,'242b39')
        b(2.016,.026,11.933,12.014,.172,.233,'444958')
        for j in range(2,7):
            a=(j-3)*2.245
            gradient(a,-.079,4.123,2.183,1.583,'374052','252938')
            b(a,-.099,3.225,2.261,.296,.194,'827565')
            b(a,-.149,2.696,2.011,.346,.601,'3c424d')
        for a in (4.613,6.817):
            b(a,-.213,9.016,2.076,.335,5.429,'343c50')
            for k in range(6):
                b(a,-.398,6.796+k*.838,1.757,.073,.392,'262e41')
        b(-.421,.587,12.034,7.209,1.754,5.731,'646576')
        b(-.414,.496,14.927,7.272,1.88,.128,'49495b')
        b(-.428,.452,15.254,6.628,1.611,.61,'262c3f')
        b(-.447,.307,16.439,6.679,1.708,1.794,'676879')
        for a in (-1.398,-.701,1.36,2.012):
            b(a,-.598,16.99,.173,.326,.165,'94929a')
            gradient(a+.035,-.573,16.594,.145,.596,'636479','404257')
        for a,z in ((-2.883,13.968),(-2.128,13.968),(-2.896,12.997)):
            b(a,-.344,z,.584,.184,.212,'363b50')
        for j in range(2):
            b(-3.334,-.586,15.978+j*.86,.891,.553,.825,'4d5062')
            gradient(-3.334,-.875,15.979+j*.86,.639,.649,'292e40','363c4c')
        for a,z,length in ((-2.682,17.262,1.596),(1.784,17.273,2.055),(2.367,17.295,2.576),
                           (-3.824,11.921,4.183)):
            antenna(a,.067,z,length)
        gradient(-.215,-.345,11.865,2.594,1.166,'354331','303a3b')
        enclosure(0,-1.531,7.697,8.084,3.837)
        b(-.429,.871,11.967,7.379,.947,5.622,'4a4b5b')
        b(-.443,1.204,16.434,6.681,.448,1.781,'525061')


def nightwall(x):
    g.group('33 路口 · 灰蓝机房立面')
    with trans(x,-61.376,0,pi):
        b(-.072,7.934,7.256,15.175,15.861,14.512,'222e43')
        # Recessed join between the office tower and its dark return.
        b(-8.629,-.551,4.318,2.797,1.334,8.635,'222e43')
        b(-8.614,-1.25,1.714,2.832,.146,.139,'161d2b')
        for j in range(5):
            a=(j-2)*2.997
            b(a,-.021,.875,2.948,.132,1.746,'182238')
            b(a+.581,-.084,.79,1.656,.222,1.564,'202a3b')
            gradient(a+.581,-.203,.867,1.608,1.361,'1d2634','1a253a')
            b(a,-.119,1.699,2.998,.256,.094,'131a2a')
            b(a,-.029,2.79,2.99,.205,2.083,'25334a')
        b(-.019,-.078,4.016,15.082,.412,.479,'212b3a')
        gradient(-1.157,-.172,3.223,3.512,.447,'182132','182234')
        b(-1.151,-.185,3.016,3.556,.087,.041,'30384b')
        b(.227,-.155,6.012,14.619,.512,3.641,'171722')
        b(.363,-.433,6.556,12.683,.138,2.613,'252d3e')
        for z in (9.033,11.55,13.683):
            for i in range(7):
                a=(i-3)*2.097
                b(a,-.074,z,1.929,.224,1.464,'181d2a')
                gradient(a,-.201,z,1.797,1.318,'304156','262c42')
        b(0,.789,14.53,15.291,1.829,.175,'41485c')
        b(-1.447,4.658,15.516,7.928,6.863,2.412,'343744')
    # The four visible rear elevations close the block, not just the camera side.
    with trans(x,-77.238,0):
        f=Front(P,rng,0,0)
        for j in range(4):
            f.windows(0,-.048,4.722+2.51*j,11.672,1.779,7,[j],True)
        f.entry(0,.144,8.322,'374659')
    g.group('33 后街 · 通风设备与通信楼')


def _corner_entry():
    # The navy door is recessed behind two rounded brick piers.
    b(0,-.016,1.527,4.287,.124,3.047,'1f293b')
    b(0,-.103,1.405,2.566,.124,2.576,'35455e')
    b(0,-.159,.174,2.556,.111,.043,'505971')
    for s in (-1,1):
        a=.614*s
        def glass(x,z):
            glint=.302*exp(-((x-.293)/.421)**2-((z-2.307)/.443)**2)
            k=.24+.68*(z-.285)/2.294
            return g.rgb('171b31')+g.rgb('101a22')*k+g.rgb('514958')*glint
        field(a,-.171,1.422,1.145,2.398,glass,11,13)
        gradient(a,-.178,.437,1.14,.449,'132047','19284c')
        gradient(a,-.178,.935,1.14,.131,'142343','1e3059')
        b(a,-.19,.672,1.14,.044,.022,'1b2c51')
        b(s*1.209,-.183,1.421,.054,.066,2.421,'24354d')
        b(s*1.699,-.135,1.47,.428,.092,2.732,'1c2839')
        b(s*1.46,-.191,1.48,.054,.059,2.683,'223146')
    b(0,-.181,1.399,.103,.078,2.441,'283851')
    b(0,-.187,2.614,2.422,.059,.06,'293951')
    for j in range(4):
        a=-.893+.452*(j%2)
        z=2.082-(j//2)*.596
        panel(a,-.189,z,.421,.577,'沿街海报'+str(j),'7a86b2')
    gradient(.705,-.193,1.674,.648,.899,'14172b','141626')
    for x,z in ((.588,1.918),(.834,1.393),(.651,1.542)):
        line([(x,-.199,z),(x+.089,-.199,z+.047),(x+.156,-.199,z+.116)],
             .006,'454257' if z>1.8 else '24263b',5)
    # One rolled fabric canopy with crimped metal bands and a closed soffit.
    b(0,-.529,2.896,3.831,.947,.102,'171926')
    ramp=('482126','5e2629','7a332e','93493f','a25346','92423a',
          '813430','792b2b','702626','692428','5a2025','472025','371c24')
    def p(x,j,k):
        a=j*pi/24
        return (x,-.177-.864*k*sin(a),2.911+.639*k*cos(a))
    for i in range(3):
        x=-1.904+1.269*i
        for j in range(12):
            edge=('433841','625451','9d8175','c4a08a','6e5c59','42363a')[j//2]
            for l,h,k,c in ((.035,1.234,1.,[ramp[j],ramp[j+1],ramp[j+1],ramp[j]]),
                            (.001,.017,1.003,'2d282f'),(.017,.035,1.003,edge),
                            (1.234,1.252,1.003,edge),(1.252,1.268,1.003,'292636')):
                g.face([p(x+l,j,k),p(x+l,j+1,k),p(x+h,j+1,k),p(x+h,j,k)],c)
            if i!=1:
                u=x+.003 if not i else x+1.267
                g.face([(u,-.177,2.911),p(u,j,1.003),p(u,j+1,1.003)],'281c28')
    b(0,-1.033,2.899,3.805,.041,.034,'594349')
    line([(1.874,-.134,2.884),(1.874,-.269,2.783),(1.874,-.269,1.893)],.021,'162131')
    b(1.874,-.259,1.824,.114,.132,.172,'525362')


def _corner_windows(w,west):
    # The long right face has a single continuous three-pane storefront.
    n=w.length
    margin=.429 if west else .491
    span=n-2*margin
    w.box(n*.5,.036,1.731,n-.021,.132,3.424,'302f37')
    w.box(n*.5,.113,1.524,span+.111,.098,1.989,'545361')
    w.box(n*.5,.117,.402,span+.113,.102,.49,'4d4b54')
    for j in range(3):
        x=margin+span*(j+.5)/3
        wid=span/3-.051
        def reflect(u,h):
            return (g.rgb('23283f')+g.rgb('362f36')*exp(-((h-1.053)/.656)**2)*.431
                    +g.rgb('132037')*(u+.5)**2*.24)
        with trans(*w.p(x,.171,0),w.angle):
            field(0,0,1.572,wid,1.779,reflect,5,8)
            gradient(0,-.004,.794,wid,.198,'262731','313139')
        if j>0:w.box(x-span/6,.171,1.558,.046,.051,1.898,'595b68')
    w.box(n*.5,.15,2.739,span+.083,.151,.374,'222736')
    if west:
        with trans(*w.p(n*.493,.18,0),w.angle):
            panel(0,-.006,1.465,.719,1.086,'沿街海报1','b9cbd3')
        condenser(w,n*.589,3.746,.357)
        return
    # Slim return conduit, suspended sign and electrical box at the far pier.
    a=n-.359
    for dx in (-.033,.041):
        line([w.p(a+dx,.178,3.404),w.p(a+dx,.207,2.652),
              w.p(a+dx+.062,.246,2.32),w.p(a+dx+.062,.246,2.091)],.019,'151c28')
    w.box(a,.337,1.788,.446,.43,.789,'77727b')
    w.box(a+.032,.563,1.781,.365,.053,.704,'55505a')
    w.box(a-.144,.577,1.77,.041,.044,.626,'8b8891')
    for x in (n*.436,n*.696):
        line([w.p(x,.064,3.199),w.p(x,.287,2.772),w.p(x,.579,2.761),
              w.p(x,.598,2.58)],.027,'242331')
    w.box(n*.567,.598,2.42,1.233,.093,.355,'291f31')
    for i in (-1,1):
        x=n*.567+i*.604
        g.face([w.p(x,.647,2.595),w.p(x+i*.084,.647,2.42),
                w.p(x,.647,2.244)],'291f31')


def _corner_trim(w,side):
    # Mitre all courses at the two 45-degree intersections. The same offsets
    # run along the canopy and sign, avoiding slit-shaped holes on the turn.
    n=w.length
    tangent=2**.5-1
    def ends(out):
        return (-out*tangent if side else 0.,n+out*tangent if side!=2 else n)
    def strip(out,z,out1,z1,c,c1,shadow=False):
        x0,x1=ends(out)
        y0,y1=ends(out1)
        steps=32 if shadow else 1
        def edge(k):
            t=k/steps
            s=1-.253*exp(-(.5*((t*4-.494-round(t*4-.494))/.149)**2)) if shadow else 1.
            return (w.p(x0+t*(x1-x0),out,z),w.p(y0+t*(y1-y0),out1,z1),
                    g.rgb(c)*s,g.rgb(c1)*s)
        a=edge(0)
        for j in range(steps):
            e=edge(j+1)
            g.face([a[0],e[0],e[1],a[1]],[a[2],e[2],e[3],a[3]])
            a=e
    for j in range(14):
        z=3.382+j*.091
        dark,mid,bright=(('341421','68232b','96373d') if 5<=j<9
                         else ('141a2c','263d56','42647a'))
        strip(.287,z,.311,z+.014,dark,mid)
        strip(.311,z+.014,.311,z+.068,mid,bright,side==1)
        strip(.311,z+.068,.287,z+.091,bright,dark)
    strip(.287,3.382,-.009,3.382,'192035','141822')
    strip(.287,4.656,.082,4.656,'182237','151924')
    if side!=1:
        w.box(n if side else 0,.157,4.021,.029,.317,1.287,'242839')
    for j in range(2):
        a=0 if j==0 else n
        # A running course around the pier is only visible at street level.
        m=.315 if side==1 else .419
        u=a+m*(.5-j)
        for i in range(28):
            z=.209+i*.116
            color=g.rgb('584d4a')*(.622+.426*exp(-((z-1.687)/1.15)**2))
            w.box(u,.105,z,m,.174,.105,color)
    # Continuous enamel panels with a real recessed face and a narrow silver rim.
    a,z=ends(.303)
    u=(a+z)*.5
    width=z-a-.039
    for t in (.182,.808):
        w.box(n*t,.164,4.725,.16,.181,.225,'50525b')
    w.box(u,.116,5.378,width-.057,.354,1.257,'555462')
    for sign in (-1,1):
        w.box(u,.291,5.393+.607*sign,width,.146,.101,'86838c')
        w.box(u,.371,5.393+.635*sign,width-.022,.028,.016,'b1adb2')
        w.box(u+sign*(width-.104)*.5,.296,5.393,.103,.142,1.119,'8e8992')
    if side==1:
        with trans(*w.p(u,.301,0),w.angle):
            def enamel(x,h):
                t=x/(width-.219)+.5
                v=.96-.277*exp(-.5*((t*4-.50-round(t*4-.50))/.186)**2)
                return g.rgb('82242f')*v*(1-.133*(h-5.34))
            field(0,0,5.39,width-.196,1.121,enamel,52,3)
        for i in range(4):
            x=u+width*(i-1.5)*.249
            # The four lights point down toward the face, on cranked steel arms.
            w.box(x,.253,6.06,.093,.179,.129,'272636')
            line([w.p(x,.258,6.063),w.p(x,.258,6.32),w.p(x,.308,6.409),
                  w.p(x,.822,6.489)],.035,'23232e',9)
            w.box(x,.258,6.224,.082,.079,.248,'575663')
            for s in (-1,1):
                w.box(x+s*.056,.252,6.217,.017,.083,.225,'282936')
            h=[(.639,6.424),(.979,6.482),(1.023,6.52),(.996,6.57),(.631,6.511)]
            for j in range(len(h)):
                d0,z0=h[j-1]
                d1,z1=h[j]
                g.face([w.p(x-.079,d0,z0),w.p(x+.079,d0,z0),
                        w.p(x+.079,d1,z1),w.p(x-.079,d1,z1)],
                       '343541' if j==2 else '181d2b')
            for s in (-1,1):
                g.face([w.p(x+s*.079,d,z) for d,z in h],'2b2b33')
            g.face([w.p(x+s*.06,d,z) for s,d,z in
                    ((-1,.669,6.42),(1,.669,6.42),(1,.942,6.468),(-1,.942,6.468))],'aaa8af')
    else:
        with trans(*w.p(u,.302,0),w.angle):
            gradient(0,0,5.386,width-.199,1.116,'64212a','551c27')
    if side==2:
        for x in (n*.6,n*.779):
            w.box(x,.344,4.033,.798,.13,.665,'777482')
            w.box(x,.415,4.039,.723,.038,.579,'20212b')
            for k in range(11):w.box(x,.458,3.788+.05*k,.704,.06,.019,'444651')


def store():
    from street_west import shell
    g.group('33 转角店 · 红蓝条板与雨篷')
    pts=[(-14.17,-45.776),(-10.807,-45.776),(-7.707,-42.676),
         (-7.707,-37.94),(-14.17,-37.94)]
    shell(P,pts,.012,5.844,'252635')
    for j in range(3):
        w=Bay(P,pts[j],pts[j+1])
        if j==1:
            with trans(*w.p(w.length/2,0,0),w.angle):
                _corner_entry()
        else:
            _corner_windows(w,j==0)
        _corner_trim(w,j)
    turnwall()


def turnwall():
    g.group('33 转角店 · 机房与退台')
    # A separate stair tower sits back behind the sign. Its projecting slabs
    # remain visible to the left on approach and disappear on the turn.
    with trans(-17.634,-43.232,0,1.448):
        b(.401,2.724,7.721,8.776,5.337,15.442,'373746')
        gradient(.412,.032,8.028,8.722,14.704,'292936','41404d')
        b(1.478,2.688,16.348,6.584,5.32,1.871,'41414e')
        for d in (.013,5.336):
            g.face([(-4.014,d,15.429),(-1.8,d,15.429),(-1.8,d,17.284)],'3d3d49')
        g.face([(-4.014,.012,15.429),(-1.8,.012,17.284),
                (-1.8,5.346,17.284),(-4.014,5.346,15.429)],'575663')
        b(-1.441,1.486,17.618,1.114,1.785,.702,'575766')
        antenna(-1.215,1.741,17.921,3.468)
        for x in (-3.602,2.47):
            post(x,-.041,1.281,14.447,.076,'262736')
            for z in (6.119,9.977,13.105,14.366):
                post(x,-.041,z,.088,.096,'656776')
            for z in (5.268,9.64,13.405):b(x,-.032,z,.115,.229,.106,'313442')
        for z in (10.938,12.498,14.072):
            b(1.673,-.027,z,.997,.16,.413,'61616e')
            gradient(1.673,-.117,z,.88,.303,'323340','232633')
        for x in (-2.072,-.773):
            b(x,-.187,13.376,.244,.499,.184,'77777e')
            def shadow(a,h):
                q=exp(-((a-x-.153*(13.371-h))/.189)**2)*min(1.,(h-11.95)/1.31)
                return g.rgb('3c3c48')*(1-.487*q)
            field(x+.105,.024,12.623,.843,1.325,shadow,8,7)
        line([(-2.819,-.04,10.407),(1.973,-.04,10.407),(1.973,-.04,10.966)],.021,'262733')
        for x in (-2.893,-2.25,.964,1.862,2.231):
            b(x,-.062,10.444,.12,.161,.096,'696978')
        enclosure(-.031,-.911,8.191,5.246,2.364)
        b(3.663,-.391,15.294,.741,.907,1.085,'454957')
        for j in range(8):
            b(3.663,-.861,14.929+j*.099,.622,.067,.052,'363846')
    # Broad landings with open outer corners and a deep, shadowed soffit.
    b(-20.446,-47.531,2.078,2.724,1.261,4.142,'303443')
    b(-20.853,-47.597,8.346,1.439,1.053,8.397,'283449')
    for j in range(5):
        z=4.25+1.97*j
        b(-19.648,-47.631,z,3.044,2.427,.167,'424452')
        b(-19.757,-47.693,z-.094,2.659,2.126,.057,'1d2330')
        b(-18.177,-47.624,z+.36,.135,2.433,.596,'393a44')
        b(-18.179,-47.627,z+.668,.167,2.467,.037,'73717b')
        b(-19.718,-48.751,z+.355,2.956,.15,.601,'3e414d')
        b(-19.742,-48.748,z+.663,2.989,.162,.039,'696978')
        b(-19.908,-46.901,z+.905,2.049,.736,1.828,'222a3c')
    # Join the stair tower to the taller grey building, leaving the lower
    # panels of the hanging screen clear behind the short return of the store.
    b(-15.381,-41.537,3.044,2.437,8.648,6.087,'353947')
    b(-15.635,-38.472,8.589,3.612,4.158,6.145,'494a56')
    b(-13.001,-41.671,5.877,3.581,4.215,1.386,'3c3d46')
    with trans(-12.507,-36.643,0,pi/2):
        b(0,2.356,8.691,8.468,4.73,17.382,'626371')
        gradient(.023,-.019,11.014,8.381,11.868,'484c5d','777885')
        for x in (-3.95,-2.654,-1.358,2.738,4.031):
            b(x,-.02,10.848,.021,.023,11.62,'4b5160')
        for z in (6.247,12.803,15.291):
            b(.419,-.066,z,5.386,.113,1.031,'2b3044')
            for j in range(6):
                gradient(-1.75+.865*j,-.136,z,.805,.89,'394258','2a3145')
        b(-.014,-.03,17.428,8.537,.415,.174,'444555')
        for a in (-2.833,-2.378,2.213):
            antenna(a,.559,17.403,2.117)
        # Muted green print, a narrow dark inset frame and projecting lamps.
        b(-.827,-.286,11.945,4.648,.549,5.703,'393c45')
        b(-.824,-.574,11.943,4.598,.062,5.648,'232832')
        with trans(-.824,-.615,11.943):
            _green_inset()
        for x in (-2.643,-1.914):
            b(x,-.084,8.681,.357,.213,.362,'3b3c48')
        for x in (-2.712,2.828):
            post(x,-.021,6.057,7.32,.064,'555769')
    _service_return()


def _service_return():
    g.group('33 转角店 · 侧巷和检修墙')
    # A small setback separates the glazed side of the corner from the next
    # shop. The shutter is recessed beneath the rounded green valance.
    with trans(-8.207,-34.928,0,pi/2):
        b(-.142,2.218,1.922,5.882,3.161,3.802,'343845')
        b(-2.062,.607,1.551,1.956,.203,2.808,'202b35')
        for j in range(34):
            z=.197+j*.079
            b(-2.061,.496,z,1.808,.09,.064,'293a31')
        for x in (-3.007,-1.118):
            b(x,.268,1.586,.142,.845,2.942,'313645')
        b(-2.057,.072,2.862,2.147,1.095,.135,'1d2530')
        for j in range(12):
            def arch(k,s):
                a=k*pi/24
                return -2.068+s*1.016,.548-.991*sin(a),2.889+.556*cos(a)
            c=g.rgb('425847')*(.79+.161*cos(j*pi/12))
            g.face([arch(j,-1),arch(j,1),arch(j+1,1),arch(j+1,-1)],c)
            for s in (-1,1):
                g.face([arch(j,s),arch(j+1,s),(-2.068+s*1.016,.548,2.889)],c*.63)
        for x in (-3.093,-1.047):
            line([(x,.539-.999*sin(i*pi/24),2.889+.572*cos(i*pi/24)) for i in range(13)],
                 .037,'595e63')
        # Banded bollard beside the rolling door.
        post(-1.287,-.166,.151,.518,.046,'994339')
        for z in (.233,.396,.551):
            post(-1.287,-.166,z,.061,.048,'c3b6a0')
        # The two vents, conduit and both yellow rails continue from
        # street_vents in the opposite block. Only the recessed backing and
        # cast shadows belong to the wall here.
        b(1.256,.394,1.887,3.587,1.151,3.758,'545969')
        b(-.721,.402,1.892,.638,1.539,3.774,'505663')
        def stucco(x,h):
            v=.927-.315*exp(-((h-3.599)/.277)**2)
            for a in (.746,1.92):
                v-=.457*exp(-((x-a-(3.069-h)*.124)/.214)**2-((h-3.032)/.882)**2)
            return g.rgb('777885')*v
        field(1.366,-.449,1.89,3.392,3.43,stucco,41,30)
        b(.998,-.452,1.934,2.685,.018,.024,'4e5361')
        # Set-back upper shop, rectangular blade sign and suspended roof gutter.
        b(.074,.389,3.902,6.122,1.432,.35,'85818a')
        b(.032,.591,3.705,6.089,1.554,.052,'343442')
        b(.071,2.143,6.621,6.037,4.075,5.09,'414453')
        b(.032,.045,4.967,6.016,.231,1.751,'303446')
        for j in range(5):
            gradient(-2.339+j*1.188,-.079,4.978,1.141,1.475,'303746','262c3d')
        b(.041,-.112,5.849,6.091,.125,.071,'5d5c6a')
        for a in (-1.588,.555):
            b(a,-.073,7.512,2.033,.376,3.046,'212637')
            gradient(a,-.273,7.529,1.888,2.847,'374151','515161')
        b(.05,.333,9.06,6.248,1.463,.252,'81808c')
        b(-2.974,.653,6.731,.129,1.255,4.225,'535361')
        # Narrow side facing the approach along the cross street.
        with trans(-2.983,.89,0,-pi/2):
            b(-1.064,.239,6.787,3.654,.408,4.489,'474654')
            b(-.728,-.151,7.904,2.038,.357,.832,'1f2f47')
            b(-.725,-.262,8.388,2.311,.358,.139,'325133')
            b(.091,-.038,7.224,.481,.191,.392,'5b5f68')
            for j in range(7):b(.09,-.159,7.091+.044*j,.426,.064,.021,'333340')
            for x in (-2.524,.578):
                post(x,-.048,4.643,4.213,.036,'636471')
            for j in (-1.784,-.453,.269):
                line([(j,-.032,9.094),(j,-.061,9.343),(j,-.593,9.439)],.03,'1a1d27')
                b(j,-.582,9.432,.123,.252,.052,'222631')
        for x in (-2.512,-1.079,.748):
            b(x,.421,9.558,.842,.71,.785,'696876')
            b(x,.049,9.633,.757,.119,.514,'393a49')


def _green_inset():
    # The pale green face has flat printed shapes under four raised lights.
    # Model the hard-edged shapes directly, keeping the shadows on the panel.
    def tint(x,h):
        light=.945-.164*max(0,(h-1.489))
        for i in range(4):
            x0=-1.695+i*1.13
            light-=.459*exp(-((x-x0-.25*(2.734-h))/.135)**2)*min(1,max(0,h+.379))
        light-=.36*exp(-((x+.276)/.076)**2)*min(1,max(0,h+1.461))
        return g.rgb('6b7365')*light
    field(0,0,0,4.403,5.457,tint,51,22)
    for x,h,w,d in ((-2.099,0,.197,5.449),(0,2.286,4.389,.867),
                    (-1.702,-1.566,.703,.391),(.666,1.548,.764,.651)):
        panel(x,-.006-.002*abs(h),h,w,d,c='334637')
    for x,h,rad in ((-1.689,.31,.334),(-1.412,-.356,.151)):
        poly=[(x+rad*cos(i*pi/12),-.018,h+rad*sin(i*pi/12)) for i in range(13)]
        g.face(poly,'2a3f34')
    g.face([(-2.19,-.021,-2.689),(-1.649,-.021,-2.213),
            (-2.19,-.021,-2.213)],'2c4432')
    for x in (-1.695,-.565,.565,1.695):
        line([(x,.355,2.821),(x,.355,3.098),(x,-.793,2.911)],.038,'252937')
        b(x,-.785,2.914,.159,.435,.082,'232632')
        b(x,-.831,2.874,.139,.311,.025,'949397')


def vista():
    g.group('33 横街 · 远端高楼群')
    # From this approach the separate returns of the narrow blue tower stand out
    # against several shorter, warmer neighbours.
    def highrise(x,y,width,depth,h,paint,tint,cap,course=1.41):
        with trans(x,y,0,pi/2):
            for side in range(4):
                w,d=(width,depth) if side%2==0 else (depth,width)
                with trans(0,0,0,side*pi/2):
                    c=g.rgb(tint)*[1.,.795,.823,.689][side]
                    u,v=max(2,round(w/1.027))/8,max(1,round(h/course))/6
                    g.face([(-w/2,-d/2,-.14),(w/2,-d/2,-.14),(w/2,-d/2,h),(-w/2,-d/2,h)],
                           [c*.72,c*.72,c,c],'Tower '+str(paint),[(0,v),(u,v),(u,0),(0,0)])
                    b(-w/2+.071,-d/2,h*.5,.147,.145,h,cap)
            for j in range(1,int(h/course)+1):
                b(0,0,j*course+.011*(abs(x)%8),width+.107,depth+.094,.069,cap)
            b(0,0,h+.148,width+.175,depth+.171,.332,cap)
            b(0,0,h+.598,width*.638,depth*.677,.789,cap)
    highrise(-84.2,-50.62,3.79,5.48,33.461,2,'a2b4d7','70829e',1.16)
    highrise(-88.11,-47.09,3.09,6.222,31.844,2,'95a5ce','5a6f90',1.16)
    highrise(-86.55,-53.27,1.502,4.49,32.183,2,'abbada','8291ad',1.16)
    highrise(-106.49,-69.202,5.011,6.04,21.835,0,'f3eee1','d4c8b9',1.17)
    highrise(-108.631,-72.779,2.197,6.62,19.237,2,'c0d5dd','b8b3b3')
    highrise(-94.031,-61.216,5.127,6.717,16.789,1,'d7d1d2','ac9fa2',1.183)
    highrise(-98.561,-63.731,2.034,4.187,18.117,2,'b3bed2','7c8294')
    for j,(x,y,w,hh) in enumerate(((-115,-83,6.371,15.402),(-110,-77.283,2.741,11.324),
                  (-123,-61.78,5.251,15.12),(-116,-56,4.124,13.594),(-112,-42,4.58,19.435))):
        highrise(x,y,w,4.536,hh,[0,1,3,4,2][j],'bfc7d2','979eae',1.447)
    b(-56.282,-50.029,2.347,11.712,39.112,4.742,'313643')
    b(-56.293,-49.87,4.778,11.844,39.448,.193,'676577')
    b(-43.139,-68.813,3.871,9.113,13.327,7.739,'222c37')
    b(-25.791,-42.994,2.697,6.995,9.501,5.402,'283042')
    b(-25.76,-42.86,5.445,7.047,9.541,.139,'454b58')
    for x in (-23.17,-26.134,-28.019):
        b(x,-47.719,2.634,.192,.18,5.169,'232b3e')
    for x in (-25.66,-24.29,-22.86):
        b(x,-47.848,2.611,.83,.187,.361,'3d4658')
        gradient(x,-47.957,2.605,.764,.296,'242735','1d2433')
    with trans(-30.085,-53,0,pi/2):
        line([(-5.157,-.148,2.269),(-1.093,-.148,2.269),(-.88,-.148,1.732),
              (1.112,-.148,1.732),(1.221,-.148,2.419),(4.78,-.148,2.419)],.051,'696b74',8)
        line([(-3.891,-.158,1.286),(-1.11,-.158,1.286),(-.934,-.158,.199)],.047,'707078',8)


def endwall():
    # Narrow bronze return and dark bands of offices behind the four cat signs.
    b(-5.824,-.566,6.251,2.498,1.144,12.479,'392630')
    b(-5.835,-1.167,5.312,1.686,.171,10.664,'171422')
    b(-3.661,-.686,6.385,1.783,1.398,12.763,'212735')
    with trans(-2.816,-1.326,0,-pi/2):
        for j in range(5):
            z=1.44+2.341*j
            b(0,-.079,z,1.807,.172,1.966,'161d2b')
            for i in range(3):
                a=(i-1)*.543
                gradient(a,-.174,z,.508,1.849,'34465c','212838')
    for j in range(5):
        z=1.14+2.365*j
        for i in range(4):
            x=.215+1.89*i
            b(x,-.311,z,1.902,.709,2.356,'1e2838')
            for k in range(3):
                a=x+.488*(k-1)
                gradient(a,-.681,z,.45,1.846,'384059','252b3e')
                if (k*7+j*13+i*11)%8==1:
                    gradient(a,-.689,z+.197,.431,1.359,'a28b86','eacdaa')


def upperwall():
    b(-1.403,3.456,5.563,10.631,7.114,.826,'344258')
    for j in range(10):
        b(-6.175+j*1.071,-.169,5.493,.911,.217,.537,'485068')
    b(1.923,4.43,7.831,4.837,8.761,4.193,'424456')
    for k in range(2):
        b(.908,-.051,7.027+k*1.719,1.445,.169,.751,'313849')
    antenna(1.633,1.883,9.826,4.84)
