"""33. Built volumes and returns aligned to the two turns of the route."""
from math import pi, sin, cos, exp
import numpy as np
import scene33_street_props as east
from scene33_street_parts import (g,b,r,ball,line,trans,panel,board,billboard,gradient,field,
                                   post,contact,rng,P,Bay,Front,condenser,shell)
from scene33_street_shops import trinkets, pets, ramen
from street_blocks import block, ducts

PALETTE=(('4c5465','686879'),('484858','7a7885'),('344057','525a69'),
         ('635561','86787d'),('504442','716968'),('5c6579','84889b'))


class StorefrontWall(east.Wall):
    # Make the returns of the bronze header, plinth and skirting project
    # past their backing panel. Shared side faces flash at oblique angles.
    def box(self,x,d,z,w,depth,h,color):
        trim={'756555':.018,'443f44':.022,'35313b':.04}
        super().box(x,d,z,w+trim.get(color,0),depth,h,color)


def storefront(width,kind=0):
    side=StorefrontWall(P,(-width/2,0),(width/2,0))
    n=max(1,round(width/4.25))
    for j in range(n):
        step=width/n
        x=(j+.5)*step
        canopy=('354133','374d41','435844','46614f') if kind==2 and j==0 else None
        east.storefront(side,x,step,j==0,canopy)
        if kind==1:
            # Hinged bronze awning with a line of underhung spotlights.
            m=x-width/2
            for l in (-1,1):
                a=m+l*(step/2-.051)
                r((a,-.02,3.363),(a,-.911,2.481),.047,'48343b',7)
                r((a,-.12,2.481),(a,-.908,2.481),.032,'443839',7)
            g.face([(m+u*(step/2-.026),-.889+.849*t,2.515+.868*t) for u,t in
                    ((-1,0),(1,0),(1,1),(-1,1))],
                   ['735342','735342','523b3a','523b3a'])
            b(m,-.919,2.473,step-.035,.12,.116,'3b3133')
            b(m,-.423,2.443,step*.65,.081,.036,'ffdeb8')
            for u in (-.396,.401):
                x0=m+u*step
                b(x0,-.177,1.229,.273,.398,2.451,'584e4b')
                b(x0,-.262,2.37,.113,.285,.087,'fff7b6')
                def beam(a,h):
                    power=exp(-((a-x0)/.115)**2-max(0,2.41-h)*2.9)
                    return [88+137*power,74+115*power,70+72*power]
                field(x0,-.381,1.47,.264,1.79,beam,5,14)
    if kind!=1:
        b(0,-.12,3.345,width-.018,.32,.517,'41404c')
        for j in range(3):
            b(0,-.311,3.255+.09*j,width,.101,.042,'55596a')
    for u in (-1,1):
        b(u*(width/2-.118),-.101,1.651,.217,.322,3.251,'4e5461')
    contact(0,-.23,width*.666,.721,depth=.23)


def roof(w,d,top,wall,trim):
    b(0,0,top-.134,w+.144,d+.15,.279,trim)
    b(0,0,top+.037,w-.16,d-.16,.079,'4f5264')
    for s in (-1,1):
        b(s*(w*.5-.111),0,top+.158,.135,d-.168,.283,wall)
        b(0,s*(d*.5-.111),top+.149,w-.14,.132,.273,wall)
    b(w*.182,0,top+.911,w*.293,d*.368,1.697,wall)
    b(w*.182,0,top+1.793,w*.296,d*.38,.099,trim)
    for j in range(max(1,int(w*.21))):
        x=-w*.393+j*1.7
        b(x,-d*.306,top+.565,1.408,1.117,1.016,'717784')
        for k in range(6):
            b(x,-d*.873*.35-.566,top+.263+.126*k,1.131,.051,.071,'444451')
    for i in range(2):
        x=-w*.211+i*.56
        h=rng.uniform(1.27,3.549)
        post(x,d*.206,top,h,.041,'45434f')
        post(x,d*.206,top,.855,.091,'737278')
        for j in range(3):
            ball(x,d*.206,top+h-.172*j,.084,.084,.06,'646576',7,4)


def upper(x0,y0,x1,y1,floors,kind=0,low=4.336,fronts=(0,1,2,3)):
    wall,trim=PALETTE[kind%len(PALETTE)]
    w,d=x1-x0,y1-y0
    pitch=(2.856,2.632,3.017,2.652,2.89,3.185)[kind]
    top=low+floors*pitch+.596
    with trans((x0+x1)*.5,(y0+y1)*.5,0):
        b(0,0,(low+top)/2,w,d,top-low,wall)
        roof(w,d,top,wall,trim)
        for i in fronts:
            span=w if not i%2 else d
            depth=d if not i%2 else w
            with trans(0,0,0,i*pi/2):
                with trans(0,-depth/2,0):
                    f=Front(P,rng,0,0)
                    n=min(15,max(3,round((span-1.5)/1.595)))
                    def mottled(a,h):
                        edge=(span/2-abs(a))
                        v=(h-low)%pitch
                        stem=min(1.,max(0.,(h-low)/9))
                        power=.898+.162*stem-.222*exp(-v/.45)-.106*exp(-edge/.366)
                        if kind==2:
                            power*=.75
                        elif kind==4:
                            power+=.063*sin(.64*a-.247*h)
                        return g.rgb(wall)*power
                    field(0,-.011,(low+top)*.5,span,top-low,mottled,9,floors*7)
                    # Stagger horizontal trim ends at facing property lines.
                    inset=.009*(i+1)
                    b(0,-.071,low+.11,span-inset,.19,.226,trim)
                    for j in range(floors):
                        h=low+j*pitch+1.65
                        lit=[k for k in range(n) if rng.random()<.14]
                        if kind in (1,4):
                            # Narrow recessed apartments, lit in different bays on each floor.
                            columns=max(1,round(span/3.628))
                            gap=(span-1.43)/columns
                            for k in range(columns):
                                a=(k+.5-columns/2)*gap
                                f.windows(a,-.023,h,gap*.57,1.608,2,
                                          [1] if rng.random()<.235 else (),True,kind==4)
                                b(a,-.131,h-.892,gap*.632,.289,.14,trim)
                            if j==0:
                                for k in range(columns-1):
                                    b((k+1-columns/2)*gap,-.119,(low+top)*.5,.23,.287,top-low-.633,trim)
                        elif kind in (2,3):
                            # Twin panes in a dark masonry reveal, divided by a service bay.
                            for sign in (-1,1):
                                f.windows(sign*span*.237,-.021,h,span*.399,1.69,max(2,n//2),lit,True,True)
                            for u in (-.028,.028):
                                b(span*u,-.134,h-.268,.065,.284,pitch-.095,trim)
                            b(0,-.184,h-1.019,span*.914,.471,.094,'575364')
                        else:
                            f.windows(-.224,0,h,span-2.28,1.485,n,lit,j%3==1,kind==5)
                        if kind in (1,2) and (i==1 or i==3):
                            for x in (-.186,.186):
                                p=x*span
                                b(p,-.46,h-.749,span*.272,.931,.131,'7c7b83')
                                b(p,-.89,h-.421,span*.272-.014,.118,.651,'353849')
                                b(p,-.888,h-.066,span*.272+.026,.159,.064,'8e8c99')
                                for s in (-1,1):
                                    b(p+s*(span*.136-.052),-.446,h-.429,.115,.837,.661,'474958')
                        elif j%2==0:
                            b(0,-.063,h-1.168,span-.044-inset,.196,.144,trim)
                    for s in (-1,1):
                        b(s*(span/2-.174),.03,(low+top)*.5,.227,.16,top-low-.178,trim)
                    if kind in (0,2,3):
                        u=span*.5-.438
                        post(u,-.133,low,top-low-.222,.081,'414353')
                        for j in range(floors):
                            post(u,-.133,low+j*pitch+.37,.08,.106,'82808e')
                        condenser(Bay(P,(-span/2,0),(span/2,0)),span-.87,low+1.02,.153)
    return top


def base(x0,y0,x1,y1,height,style=0):
    b((x0+x1)/2,(y0+y1)/2,height*.5,x1-x0,y1-y0,height,PALETTE[style][0])


def shutters(width,s=1):
    b(0,-.06,1.504,width,.16,2.986,'393c46')
    for j in range(39):
        b(0,-.145, .244+j*.07,width-.16,.049,.055,'505464')
    for k in (-1,1):
        b(k*(width/2-.087),-.098,1.482,.16,.201,2.911,'535569')
    b(0,-.067,3.191,width,.243,.359,'4f5160')
    b(0,-.154,.166,width-.016,.064,.084,'282932')
    if s:
        for i in range(3):
            b(-width/2+.635+i*.836,-.181,3.204,.776,.094,.122,'73717c')


def restaurant_island():
    # This central island is shared by two parallel streets. Leave depth for
    # the shop windows on both sides rather than projecting a whole facade.
    g.group('33 内街 · 住宅及商店')
    upper(8.21,-44.862,24.747,-34.251,4,2,5.26,fronts=(0,3))
    from scene33_pet_upper import over_pet
    over_pet()
    base(9.883,-44.858,22.719,-31.264,5.266,2)
    with trans(8.203,-28.634,.15,-pi/2):
        ramen()
        b(0,1.623,2.50,12,.249,5.1,'423943')
    for y,w in ((-39.746,10.197),):
        with trans(8.208,y,0,-pi/2):
            storefront(w)
            b(0,.892,2.561,w,1.731,5.135,'484257')
    # Blue service building. Its two recessed windows end at the projecting
    # lantern canopy, above the guard rail at the north end of the counter.
    with trans(8.208,-19.122,0,-pi/2):
        g.group('33 直街 · 蓝墙双窗')
        b(0,.993,2.558,6.907,1.489,5.118,'303c54')
        b(0,.113,.446,6.915,.296,.868,'283245')
        b(0,.144,3.626,6.915,.236,2.976,'344459')
        for x,w in ((-3.119,.653),(-.908,1.204),(2.236,2.443)):
            b(x,.117,1.516,w,.221,1.276,'324458')
        for x,w in ((-2.153,1.29),(.363,1.376)):
            b(x,.163,1.515,w,.106,1.297,'283041')
            gradient(x,.101,1.531,w-.038,1.225,'616d8a','34475f')
            for t in (-1,1):
                b(x+t*(w*.5-.017),.038,1.517,.046,.118,1.285,'293346')
                b(x,.025,1.518+t*.631,w+.041,.154,.058,'263448')
            for j in (0,1,2):
                gradient(x+w*(-.338+j/3),.083,1.53,w*.30,1.137,'657494','3b506c')
                b(x+w*(-.317+j/3),.065,1.276,.023,.018,.337,'79829e')
            b(x,-.042,.869,w+.113,.187,.056,'4d586e')
        for j in range(4):
            b(-3.037,-.036,.177+.136*j,.561,.135,.094,'424c5c')
    with trans(24.801,-39.536,.15,pi/2):
        pets()
        # Keep the adjoining shop beyond the last turntable's swept radius.
        # The right edge of the window reveal is at 5.6415 m.
        b(6.948,1.036,1.666,2.608,2.113,3.371,'3b3541')
        with trans(6.938,-.079,-.15,width=.88):
            shutters(2.897)
        with trans(5.329,.138,0,pi/2):
            b(2.973,.21,4.01,5.915,.372,2.145,'49252e')
            for j in range(26):
                b(2.964,-.023,2.975+.081*j,5.899,.069,.06,'542835')
            for j in range(3):
                gradient(.678+1.203*j,-.067,4.45,1.173,.696,'1f2230','272d3b')
            b(4.529,-.264,3.824,1.289,.589,1.272,'2c403d')
        b(6.913,-.247,3.351,2.462,.19,.269,'1d2537')
        b(-5.098,-.485,4.197,.419,1.052,2.823,'263443')
        b(-5.098,-1.024,4.157,.314,.045,2.528,'c1ff32')
    with trans(16.478,-44.862,0):
        storefront(16.457,0)
        b(-7.379,.709,2.458,1.734,1.476,4.927,'51434c')
        for i in range(4):
            x=-6.174+i*4.09
            b(x,-.069,4.192,4.02,.271,1.198,'3e4654')
        for i in range(6):
            b(0,-.303,3.517+i*.078,16.41,.123,.044,'474854')
        billboard(-.795,-.201,8.378,9.594,5.053)
    g.group('33 内街 · 阳台与天线')
    upper(8.208,-31.11,13.353,-15.662,3,2,5.13)
    base(9.884,-31.1,13.348,-15.668,5.146)
    base(13.348,-31.1,24.795,-15.668,3.675)
    b(19.061,-23.411,3.681,11.573,15.427,.085,'555767')
    with trans(24.814,-23.383,0,pi/2):
        storefront(15.385,2)
        import scene33_corner as corner
        # Leave the adjoining low roof clear between the projecting
        # balcony and the electrical block on the inner side of the street.
        b(3.517,3.319,4.413,6.091,6.548,1.476,'363c51')
        for j in range(5):
            gradient(1.246+j*1.086,.038,4.377,.962,.929,'242f44','30354a')
        with trans(4.613,0,0,width=.556):
            corner.upperwall()
    with trans(8.208,-19.122,0,-pi/2):
        for i in (-1,1):
            b(i*2.63,-.561,4.444,.22,1.219,1.245,'404253')
            b(i*2.63,-1.181,4.445,.222,.059,1.136,'bfe74b')
        ducts(Front(P,rng,0,0),3.235,3.74)
    g.group('33 海边街口 · 右侧立面')
    upper(8.209,-15.474,24.772,-8.21,3,1,4.542)
    base(8.215,-15.477,24.781,-8.218,4.577)
    with trans(8.214,-11.818,0,-pi/2):
        storefront(7.196,2)
    with trans(16.502,-8.201,0,pi):
        storefront(16.532,0)
        billboard(1.916,-.033,7.998,10.814,4.381,'Trio')
    with trans(24.789,-13.454,0,pi/2):
        shutters(4.005,0)


def first_street():
    g.group('33 饰品店 · 玻璃楼与设备')
    # The shop faces the short side street. The camera looks along its
    # left-hand return into the gap between the two balcony elevations.
    with trans(0,-16.56,0,0,.835,width=1/.835,height=1/.835):
        with trans(0,16.56,0):
            upper(38.864,-27.957,57.814,-16.56,5,2,4.327)
    base(38.869,-25.873,57.815,-16.548,4.35,2)
    with trans(47.7,-28,.15):
        trinkets()
        b(0,.133,3.965,7.302,.299,.431,'35343a')
        import scene33_facade
        scene33_facade.build()
        billboard(0,-.036,6.621,7.388,3.064,'Trio',1.395)
    # Set the storefront back behind the glass tower. The curved corner
    # keeps the projecting equipment and light boxes clear of the motor lane.
    b(49.745,-26.946,8.388,15.798,1.889,8.501,'323649')
    with trans(38.871,-20.973,0,-pi/2,width=.752):
        storefront(11.133,0)
        b(0,.533,2.166,11.209,.953,4.311,'343a51')
    b(41.666,-26.611,4.693,.326,2.347,9.396,'393c50')
    b(41.917,-27.796,2.125,.591,.208,4.204,'282d45')
    b(40.046,-25.887,1.336,3.49,2.197,2.66,'425d7f')
    for a,w in ((38.99,1.349),(40.401,1.343),(41.427,.617)):
        gradient(a,-27.003,1.132,w,2.163,'7b8fae','344d68')
        b(a-w/2-.021,-27.02,1.123,.045,.092,2.223,'202d47')
    # Shallow canopy around the western return, copper nosing on three sides.
    with trans(0,0,-.185):
        b(37.662,-26.573,2.403,1.523,2.779,.114,'171a2b')
        b(37.651,-27.964,2.449,1.536,.03,.039,'dba461')
        b(36.897,-26.559,2.442,.036,2.799,.052,'c38d57')
        b(38.433,-26.559,2.442,.041,2.796,.051,'d7a265')
        b(38.402,-26.544,2.381,.075,2.687,.137,'181829')
        for j in range(2):
            b(37.492,-25.882-.977*j,2.306,1.13,.082,.085,'151827')
            r((38.476,-25.884-.977*j,3.018),(37.083,-25.884-.977*j,2.451),.016,'242438')
    with trans(-.386,-.536,0):
        b(39.485,-25.212,5.821,2.645,2.466,7.149,'474d66')
        def reflection(u,h):
            glow=exp(-((u-38.751)/.263)**2-((h-2.432)/.137)**2)
            return (g.rgb('43445f')+np.array([19,21,35])*exp(-((u-38.771)/1.194)**2)
                    +np.array([151,118,63])*glow+np.array([21,13,16])*exp(-((h-2.45)/.57)**2))
        field(39.488,-26.461,3.227,2.623,1.884,reflection,31,28)
        for k in range(3):
            gradient(38.674+k*.143,-26.478,2.411,.115,.095,'bb9561','fff6d7')
        gradient(39.477,-26.469,6.882,2.611,5.302,'414762','34364a')
        for j in range(10):
            z=2.529+.476*j
            b(38.423,-26.377,z,.372,.392,.472,'515369')
            gradient(38.423,-26.575,z,.366,.468,'47495e','67667a')
        b(38.214,-25.247,6.779,.318,2.69,8.974,'3c496d')
        gradient(38.216,-26.605,5.617,.308,6.158,'474968','353c56')
        for h in (4.074,6.283):
            b(39.161,-25.885,h,2.603,1.914,.084,'1d1d2a')
            b(39.161,-26.856,h+.041,2.602,.031,.026,'6c6e7f')
            b(37.856,-25.886,h+.035,.017,1.913,.03,'494c5e')
            b(39.161,-26.843,h+.071,2.605,.04,.028,'373947')
        b(38.846,-26.736,4.48,.171,.349,.608,'665963')
        for h in (4.321,4.466,4.611):
            b(38.961,-26.741,h,.136,.326,.118,'cca577')
            b(39.037,-26.745,h,.039,.299,.087,'fff9e4')
            b(38.996,-26.911,h,.091,.021,.085,'ffefd8')
    # Mechanical shaft above the corner. Louvres and blade are supported
    # from the shop's structural return and stay above pedestrian headroom.
    b(38.214,-27.298,2.062,.315,.464,4.117,'505368')
    for j in range(6):
        z=.337+.66*j
        b(38.236,-27.539,z,.387,.092,.645,'444858')
        gradient(38.234,-27.588,z,.376,.631,'4d4d60','72717d')
    with trans(-1.348,-.716,0):
        b(37.632,-25.313,7.091,1.376,2.561,6.463,'42455a')
        for x in (37.138,37.694):
            b(x,-26.603,6.773,.527,.093,5.669,'2b3144')
            for k in range(44):
                b(x,-26.679,4.073+.126*k,.503,.074,.078,'555869')
        for z in (3.862,5.873,8.371,10.281):
            b(37.558,-25.584,z,1.878,1.544,.107,'252832')
        with trans(38.207,-26.666,0,pi/2):
            b(.18,.089,5.275,.648,.199,2.893,'262836')
            gradient(.187,-.017,4.981,.594,1.752,'805d23','ac8140')
            gradient(.187,-.017,6.28,.594,.811,'2b2a39','383947')
            for x in (-.147,.517):
                b(x,-.043,5.272,.044,.174,2.994,'3c4151')
                gradient(x,-.132,5.261,.039,2.983,'373c50','6b6d78')
            for h in (4.193,4.917,5.669,6.593):
                b(.201,-.146,h,.696,.057,.023,'272736')
                b(.785,.06,h,.603,.355,.037,'343950')
        b(38.453,-26.438,3.53,.552,.701,.603,'424250')
        gradient(38.452,-26.799,3.543,.551,.557,'2c2d3d','716d7f')
    for h in (3.863,6.327,8.852,10.119):
        b(37.856,-25.895,h,4.132,1.142,.13,'353b4b')
        r((36.331,-25.373,h),(39.081,-25.373,h+.851),.094,'404452')
    # Metal spine and bracing for the hanging duct.
    b(37.669,-24.761,6.925,3.888,.233,6.517,'353a4c')
    for h in (4.096,6.911,9.717):
        r((37.56,-24.511,h),(39.127,-24.514,h+.473),.043,'242836')
    # North and south blocks across the cross-street are distinct buildings.
    upper(38.919,-16.409,53.798,-8.232,4,3,4.468)
    base(38.916,-16.408,53.808,-8.238,4.491,3)
    with trans(38.913,-12.327,0,-pi/2):storefront(8.091)
    with trans(46.351,-8.234,0,pi):
        storefront(14.743,0)
        billboard(-.216,0,7.802,7.899,4.136)
    upper(41.157,-44.922,57.84,-43.083,4,4,4.683)
    base(41.165,-44.938,57.828,-43.081,4.696,4)
    with trans(49.445,-44.953,0):storefront(16.512,1)
    with trans(49.46,-43.08,0,pi):storefront(16.505,2)
    with trans(41.153,-44.011,0,-pi/2):shutters(1.791)
    g.group('33 内街 · 北端与对面广告')
    import scene33_corner as corner
    with trans(-1.048,5.937,-.088,0,1.12,width=1.017,height=.907):
        corner.headwall()
    with trans(32.995,-10.369,0):
        b(0,1.044,3.183,15.975,2.136,6.292,'494e5d')
        b(0,-.054,6.318,16.154,.31,.147,'737682')
        shutters(15.957)
    with trans(32.995,-8.205,0,pi):
        storefront(15.766)
    # Physical reverse-facing posters on the two northern shop vitrines.
    for j,key in enumerate(('海报粉贝','海报粉嘉')):
        with trans(24.814,-18.32-j*2,.15,pi/2):
            board(0,-.44,1.394,.866,1.173,key,.023,.295)
    from scene33_street_lanes import junction_screen
    junction_screen()


def hanging_signs():
    # Recessed ribbon of red vertical fins and a gold return around the green end.
    x,y,z=.55,-1.669,4.434
    b(x,y+.209,z,3.879,.501,1.069,'292a38')
    for i in range(70):
        a=x+1.849-(i+.5)*3.698/70
        c=('59202a','692832','702b31','56242f') if i>=15 else ('514a2f','565432','5c5735','625c36')
        b(a,y-.052,z,.048,.044,.978,c[i%4])
    for s in (-1,1):
        b(x,y-.057,z+.522*s,3.901,.153,.074,'88734c')
        b(x,y-.139,z+.522*s,3.887,.016,.029,'c2a16d')
        b(x+s*1.905,y-.066,z,.086,.157,1.004,'897858')
        a=x+1.395
        # Shallow arrow with a bevel, a light edge and a shadow on the flutes.
        for k,c in ((.081,'3e382a'),(.1,'b3ac8e')):
            g.face([(a,y-k,z+s*.247),(a+.209,y-k,z),(a+.097,y-k,z),(a-.103,y-k,z+s*.239)],c)
    for i in range(4):
        a=x+(i-1.5)*1.072
        b(a,y-.064,4.991,.128,.145,.086,'282537')
        line([(a,y-.116,4.987),(a,y-.147,5.234),(a,y-.199,5.266),(a,y-.876,5.308)],.031,'282537',9)
        b(a,y-.794,5.323,.144,.427,.061,'292937')
        b(a,y-.812,5.29,.102,.371,.018,'ede2ce')
    # Perpendicular signs are spaced away from the wall on pairs of steel brackets.
    for i,c in enumerate(('664135','356038','787578')):
        a,h=5.238,5.419+2.408*i
        for delta in (-.757,.757):
            b(a,-.538,h+delta,.082,1.457,.096,'3b3841')
            b(a,-.197,h+delta,.198,.294,.201,'555361')
        b(a,-1.673,h,.196,.873,2.353,'292837')
        for side in (-1,1):
            with trans(a+side*.099,-1.673,h,side*pi/2):
                gradient(0,-.008,0,.784,2.216,g.rgb(c)*.74,c)
        b(a,-2.114,h,.12,.022,2.222,c)
    # Recessed strip windows, two round vent caps and a downturned cowl.
    b(3.976,-.211,8.578,2.924,.429,9.531,'525261')
    for i in range(3):
        h=7.59+1.697*i
        b(4.003,-.437,h,2.616,.088,1.282,'282b38')
        for j in range(3):
            a=4.003+.842*(j-1)
            gradient(a,-.487,h,.805,1.193,'242a42','36394b')
            b(a-.424,-.486,h,.029,.054,1.214,'60616e')
    for i in range(2):
        a=2.878+.398*i
        for d,q,c in ((.524,.181,'232230'),(.549,.158,'78767c'),(.567,.119,'323343'),(.578,.057,'525360')):
            r((a,-d+.106,6.164),(a,-d,6.164),q,c,20)
    for j in range(9):
        b(3.124,-.483,6.522+j*.034,1.133,.162,.028,'2c2d3a' if j%2 else '454854')
    for h in (4.485,5.709):
        gradient(4.405,-.439,h,.864,.388,'23293d','33384c')
    for a in (2.627,2.693):
        line([(a,-.557,3.772),(a,-.554,6.47),(a+.077,-.544,6.851),(a+.076,-.55,11.649)],.022,'676777',8)
        for h in (4.272,6.26,7.166,9.335,11.602):
            b(a+(.071 if h>6.5 else 0),-.537,h,.056,.138,.049,'34333c')
    for a,h in ((3.092,4.788),(3.598,4.788)):
        b(a,-.46,h,.442,.154,.404,'343546')
        for i in range(14):
            def p(t,j):
                return a+j*.195,-.493-.346*sin(t*pi/28),h-.124+.363*cos(t*pi/28)
            c=g.rgb('9999a7')*(.641+.417*cos(i*pi/28))
            g.face([p(i,-1),p(i,1),p(i+1,1),p(i+1,-1)],c)
            for j in (-1,1):
                g.face([p(i,j),p(i+1,j),(a+j*.195,-.493,h-.124)],c*.721)
        b(a,-.675,h-.117,.369,.28,.054,'26232e')


def outfit_corner():
    import scene33_corner as corner
    corner.store()
    g.group('33 直街 · 嵌入式檐篷与立屏')
    for ya,yb,n,k in ((-33.934,-20.188,6,1),(-19.353,-8.312,3,4)):
        # L-shaped upper floors behind the service shaft; preserve the shop frontage.
        shore_y=-11.224 if k==4 else yb
        upper(-22.47,ya,-8.248,shore_y,n,k,4.058 if k==4 else 4.041)
        base(-22.478,ya+.008,-8.212,shore_y-.008,4.066 if k==4 else 4.049,k)
        # The vented utility bay beside the green shutter occupies the first return.
        span=yb-ya-(2.184 if k==1 else 0)
        with trans(-8.202,yb-.5*span,0,pi/2):
            storefront(span-.064,1)
            f=east.Wall(P,(-.5*(yb-ya),0),(.5*(yb-ya),0))
            for x in (1.906,4.249):
                east.compressor(f,x,3.85,False,-.071)
            if k==4:
                billboard(.55,-.072,8.806,3.617,8.172,'Diana',1.348,print_aspect=9/16,arms=False)
                hanging_signs()
            else:
                b(.009,-.493,3.462,4.843,.765,.175,'372e36')
                for j in range(7):
                    b(0,-.161,4.129+j*.177,5.274,.423,.141,'494c59')
    from scene33_street_parts import plant
    state=rng.getstate()
    plant(-16.655,-5.47,False,.074,.56)
    rng.setstate(state)
    waterfront()
    # Clad the corner in recessed slate panels on the two facing walls.
    # The camera passes the equipment access on its way to the upper landing.
    g.group('33 滨海街面 · 检修墙与格栅')
    with trans(-8.037,-7.652,0,pi/2):
        b(-2.732,1.287,6.654,2.371,2.893,13.304,'393c4b')
        b(-1.231,1.213,6.394,2.462,2.491,12.812,'343747')
        for side in range(2):
            with trans(0,0,0,side*pi/2,width=-1 if side else 1):
                for j in range(3):
                    a=-.412-.817*j
                    for k in range(12):
                        z=4.215+.718*k
                        b(a,-.062,z,.808,.134,.707,'414251' if side==0 else '5e5656')
                        gradient(a,-.132,z,.801,.699,'282e3e' if not side else '463d42',
                                 '373e51' if not side else '66584d')
                for z in (4.356,6.307,6.386,6.575,11.77):
                    b(-1.222,-.155,z+.064,2.464,.124,.061,'292c38')
                if side==0:
                    b(-1.093,-.197,7.483,.092,.161,4.027,'343848')
                    for i in range(2):
                        z=5.799+i*.325
                        b(-.078,-.159,z,.113,.073,.269,'222533')
                        for j in range(9):
                            b(-.078,-.211,z-.108+j*.027,.101,.039,.025,'444857')
                else:
                    # The metal inspection hatch is framed by a narrow chamfer.
                    b(-.417,-.182,4.916,.866,.231,1.267,'403e47')
                    b(-.432,-.148,5.953,.813,.047,.772,'514948')
                    b(-.432,-.183,5.952,.777,.063,.712,'6b605b')
                    # The grille faces down the street; its return projects
                    # onto the north wall of the same housing.
                    with trans(-.051,-.204,0,1.04):
                        b(-.036,-.014,4.918,.409,.274,1.172,'3c3c48')
                        b(-.037,-.158,5.259,.365,.062,.397,'55505a')
                        b(-.037,-.196,5.259,.334,.035,.37,'32313d')
                        for j in range(15):
                            b(-.037,-.227,5.101+j*.022,.309,.045,.019,'635e68')
                    # Short standoffs to the metal cladding and a lamp rail.
                    b(-1.255,-.211,7.796,2.372,.193,.118,'403e46')
                    for j in range(3):
                        a=-.467-.817*j
                        r((a,-.232,7.796),(a,-1.056,7.654),.014,'2b3141',8)
                        b(a,-1.061,7.697,.093,.149,.059,'3c3c43')
    g.group('33 滨海街面 · 弧形门廊和阶梯')


def coast():
    g.group('33 滨海街面 · 霓虹广告及商厦')
    for i,(x,w,y,d,n,k) in enumerate(((-29.827,13.904,-44.87,19.4,6,2),
                   (-45.164,16.19,-44.869,20.413,8,1))):
        block(Front(P,rng,x,y+9.33,0),w,d-8.51,n,*PALETTE[k],pitch=2.95)
        with trans(x,y+9.33,0):
            if i==0:
                billboard(0,-.23,8.743,6.363,3.391)
    gallery()


def _exhaust_rotor(x, angle):
    """Rolled inlet, recessed impeller and motor cap of the equipment at 84s."""
    with trans(x,0,2.372):
        def ring(points):
            prev=None
            for radius,d,col,light in points:
                row=[]
                for j in range(36):
                    a=j*pi/18
                    row.append(((radius*cos(a),-d,radius*sin(a)),
                                g.rgb(col)*(1+light*sin(a+.22))))
                if prev:
                    for j in range(36):
                        g.face(*zip(prev[j-1],prev[j],row[j],row[j-1]))
                prev=row
        # Opposing slopes on the two sides of the flared lip catch the light.
        ring([(.793,1.086,'1c2436',.17),(.771,1.134,'283349',.32),
              (.763,1.405,'2c3b54',.33),(.749,1.479,'32425a',.31),
              (.719,1.514,'374760',.19),(.672,1.526,'314057',.09),
              (.643,1.502,'2a3853',-.28),(.626,1.422,'364761',-.39),
              (.633,1.135,'222f48',-.43),(.638,1.09,'141b2b',.06)])
        r((0,-1.067,0),(0,-1.101,0),.651,'131b2a',36)
        # Sweep and twist each blade between the deep root and the narrow tip.
        for j in range(4):
            prev=None
            for rad,a,w,pitch in ((.132,-.25,.48,.034),(.247,-.13,.524,.057),
                                    (.418,.094,.598,.091),(.544,.262,.57,.089),
                                    (.603,.331,.473,.076),(.614,.364,.292,.07)):
                row=[]
                for v in (-1,-.42,.37,1):
                    t=angle+j*pi/2+a+v*w
                    d=1.267+pitch*v+.031*(1-v*v)
                    col=g.rgb('30405a')*(.84+.19*v-.13*sin(t)+.16*rad)
                    row.append(((rad*cos(t),-d,rad*sin(t)),col))
                if prev:
                    for k in range(3):
                        g.face(*zip(prev[k],row[k],row[k+1],prev[k+1]))
                prev=row
        ring([(.217,1.125,'1a2337',.26),(.202,1.326,'243048',.33),
              (.187,1.463,'35445b',.34),(.165,1.51,'303d56',.29),
              (.117,1.53,'29364e',.15),(.052,1.537,'24314a',.11)])
        r((0,-1.487,0),(0,-1.539,0),.053,'1e293e',16)


def _air_handler():
    # Wall-hung unit, mounting rails, shallow end service panel and drain.
    b(-5.183,-.599,2.378,3.977,.989,1.795,'24324a')
    b(-5.183,-.573,3.291,3.998,1.012,.052,'2d4057')
    b(-5.181,-.614,1.467,3.932,.917,.055,'192134')
    b(-5.191,-1.101,1.536,3.878,.066,.043,'182237')
    for z in (1.766,3.062):
        b(-7.201,-.6,z,.076,.68,.033,'33445b')
        for d in (-.89,-.307):
            b(-7.192,d,z-.016,.062,.046,.084,'263449')
    for x in (-6.075,-4.293):
        _exhaust_rotor(x,.136)
        b(x,-.117,2.369,.142,.224,1.767,'1b273b')
    b(-5.136,-.353,1.388,.083,.114,.219,'202c43')
    line([(-4.075+.426*j/10,-.875,1.46-.129*sin(pi*j/10)) for j in range(11)],
         .009,'141d2d',6)
    # Folded service lid. Both cheek panels taper into the facade at the top.
    b(-5.137,-.164,4.54,3.688,.211,2.25,'203048')
    left=[(-6.939,-.26,5.639),(-6.715,-.642,3.737),(-6.76,-.609,3.558),
          (-6.904,-.273,3.471),(-6.941,-.216,3.48)]
    right=[(-10.26-u,d,z) for u,d,z in left]
    g.face(left,'324962')
    g.face(right[::-1],'2a3e5a')
    for j,c in enumerate(('405d80','253752','1d2941','24374d','344966')):
        k=(j+1)%len(left)
        g.face([left[k],right[k],right[j],left[j]],c)
    for z in (4.98,5.32):
        d=-.26-(5.639-z)*.382/1.902
        b(-5.13,d-.005,z,2.943,.041,.037,'1c314f')
    b(-5.13,-.638,3.641,3.146,.048,.031,'58708d')
    # Service cabinet, slots on the front and louvres on the side return.
    b(-4.263,-.717,.737,1.888,1.307,1.178,'354f70')
    b(-4.263,-.718,1.319,1.916,1.33,.043,'57728c')
    for z in (1.209,1.101):
        b(-4.78,-1.379,z,.239,.034,.058,'162939')
    b(-5.212,-1.011,.913,.027,.638,.612,'182941')
    for i in range(10):
        b(-5.23,-1.015,.646+i*.06,.05,.612,.046,'314860')
    # Adjacent inclined access box. The two raised rails follow its slope.
    def ramp(x):
        return [(x,-.098,.151),(x,-1.363,.151),(x,-1.363,.296),
                (x,-.395,1.341),(x,-.098,1.341)]
    l,h=ramp(-7.142),ramp(-5.233)
    g.face(l,'1e2e44')
    g.face(h[::-1],'253752')
    for j,c in enumerate(('192334','1a2b40','334764','475c74','233349')):
        k=(j+1)%len(l)
        g.face([l[k],h[k],h[j],l[j]],c)
    for x in (-6.996,-5.375):
        p,q=(x,-1.413,.203),(x,-.402,1.318)
        r(p,q,.102,'364961',4,.971)
        b(x,-.841,.859,.173,.137,.062,'1c293e')
    b(-6.186,-1.373,.277,1.214,.064,.056,'19263a')
    contact(-5.164,-.865,2.617,1.222,depth=.39)


def _service_wall():
    # The equipment room projects in front of the set-back residential tower.
    b(.031,3.071,5.237,18.384,6.302,1.365,'304b6b')
    b(.008,-.047,3.06,18.434,.128,5.808,'344f70')
    b(.015,-.149,5.939,18.501,.261,.306,'344e6e')
    b(.021,-.137,5.757,18.457,.168,.051,'151f31')
    for x in (-3.037,2.205,6.834):
        b(x,-.113,2.937,.117,.074,5.565,'19293f')
    b(.311,-.117,3.035,17.668,.076,.087,'1b293f')
    # A pair of recessed high windows with illuminated lower panes.
    for x,w in ((-.424,4.17),(4.548,3.549)):
        b(x,-.163,4.972,w+.194,.171,.664,'192338')
        b(x,-.242,5.312,w+.334,.274,.062,'182034')
        for k in (-1,1):
            u=x+k*w*.25
            gradient(u,-.254,4.942,w*.5-.081,.522,'967f80','413e55')
            for j,(dx,h,col) in enumerate(((-.68,.241,'a68179'),(-.54,.273,'bc9480'),
                                            (.24,.232,'ad8e83'),(.52,.217,'f5cfb5'))):
                gradient(u+dx*w*.238,-.264,4.695+h*.5,.062 if j<3 else .098,
                         h,col,'585068')
        b(x,-.265,4.95,.077,.089,.539,'1d2333')
        b(x,-.255,4.625,w+.224,.179,.085,'354f70')
    # Smaller boxed exhaust at the far end, with two support brackets.
    b(7.881,-.322,4.932,1.02,.456,.788,'283952')
    r((7.864,-.544,4.945),(7.864,-.572,4.945),.31,'1a283e',24)
    r((7.864,-.568,4.945),(7.864,-.614,4.945),.091,'314059',12)
    def spoke(t,rad):
        return 7.864+rad*cos(t),-.581,4.945+rad*sin(t)
    for i in range(5):
        a=i*.4*pi
        g.face([spoke(a,.063),spoke(a+.237,.293),spoke(a+.935,.289),spoke(a+.55,.071)],
               '22354b')
    for x in (7.48,8.256):
        b(x,-.342,4.523,.102,.53,.047,'172236')
        r((x,-.08,4.277),(x,-.523,4.529),.035,'1c2942',6)
    # Roof vent on the near corner and its returning grille.
    b(-7.41,.325,6.442,2.682,1.002,.719,'344e70')
    b(-7.421,.319,6.804,2.729,1.025,.049,'425a72')
    for z in (6.571,6.694):
        b(-8.294,-.181,z,.29,.052,.059,'182538')
    b(-8.75,.155,6.404,.04,.542,.557,'152239')
    b(-8.175,-.122,5.243,.729,.053,.627,'152239')
    for j in range(9):
        b(-8.779,.155,6.19+j*.055,.039,.488,.04,'33475d')
        b(-8.175,-.162,5.005+j*.057,.63,.041,.044,'30465c')
    # Service door on the dark adjoining return with a screen and bent pipes.
    b(-9.893,-.207,1.903,2.438,.262,3.53,'1d293b')
    b(-8.753,-.267,2.012,.294,.373,3.864,'1d2635')
    b(-9.836,-.355,1.013,1.08,.079,1.759,'414f64')
    gradient(-9.81,-.4,1.012,.939,1.679,'182536','243348')
    for z in (.261,.328,.395):
        b(-9.812,-.416,z,.692,.035,.033,'273548')
    for x in (-10.49,-9.113):
        line([(x,-.332,.184),(x,-.446,.193),(x,-.467,.24),(x,-.467,1.974),
              (x,-.449,2.024),(x,-.344,2.036)],.018,'697787',8)
    b(-11.356,-.151,2.113,1.192,.416,1.884,'1c2736')
    for j in range(9):
        b(-11.342,-.374,1.312+j*.052,1.047,.043,.038,'26384c')
    b(-11.188,-.396,2.28,.863,.107,1.048,'141c2c')
    panel(-11.188,-.456,2.283,.786,.94,'Trio','ffffff',
          [(.513,.735),(.739,.735),(.739,.003),(.513,.003)])
    line([(-12.276,-.036,2.982),(-12.276,-.472,2.982),(-12.22,-.546,2.982),
          (-10.576,-.546,2.982),(-10.576,-.546,3.358)],.077,'182538')
    def hood(z,w,d):
        return [(-10.576+s*w,-.546+t*d,z) for s,t in ((-1,-1),(1,-1),(1,1),(-1,1))]
    lower,upper=hood(3.212,.27,.167),hood(3.61,.393,.258)
    g.face(lower[::-1],'132036')
    for j,col in enumerate(('223146','213049','25334a','1c2b41')):
        k=(j+1)%4
        g.face([lower[j],lower[k],upper[k],upper[j]],col)
    b(-10.576,-.546,3.605,.808,.54,.083,'2b3c5a')
    _air_handler()


def south():
    import scene33_west
    import scene33_corner as corner
    g.group('33 后街 · 通风设备与通信楼')
    for i,(x,w,d,n,k) in enumerate(((-44.229,18.222,17.058,4,2),(-24.101,20.383,16.167,2,1),
                                   (-5.457,15.269,18.49,6,4),(11.792,18.49,18.683,3,5),
                                   (29.102,15.093,15.907,5,2),(45.211,15.924,18.421,7,0))):
        f=(scene33_west.Riser if i==2 else Front)(P,rng,x,-61.376,2)
        if i==4:
            corner.nightwall(x)
            continue
        if i==3:
            base(2.559,-76.66,21.029,-61.363,4.587,2)
            upper(2.632,-77.9,20.438,-67.813,5,4,4.573)
        else:
            if i<2:
                f=Front(P,rng,x,-72.7,2)
                block(f,w,d,2,*PALETTE[2],pitch=2.816)
            else:
                block(f,w,d,n,*PALETTE[k],pitch=2.816)
        with trans(x,-61.376,0,pi):
            if i==2:
                corner.endwall()
                for j in range(4):
                    with trans(-5.371,-1.341,0,-.854):
                        board(0,0,2.743+j*1.873,1.173,1.576,'白猫灯箱',.089,.96)
            if i==3:
                _service_wall()
                billboard(5.14,6.144,9.392,6.26,3.123,'烟火')
                b(-4.57,-.638,7.651,.585,1.344,3.233,'263043')
                b(-4.57,-1.327,7.689,.418,.101,2.851,'b8f531')
            if i==5:
                billboard(0,0,7.604,8.994,4.774)
    scene33_west.vista()
    b(51.162,-53,1.584,.498,10.282,3.147,'545364')
    b(51.121,-53,3.169,.534,10.309,.121,'71707d')


def waterfront():
    """Curved corner platform and outside stair below the first lightbox."""
    g.group('33 滨海街面 · 弧形门廊和阶梯')
    with trans(-15.36,-8.204,0,pi):
        b(.075,1.531,1.976,13.969,3.105,4.036,"51505c")
        with trans(3.764,.048,0):
            storefront(6.518,2)
        b(-3.671,-.118,1.938,6.839,.415,3.991,'40414d')
        b(-3.671,-.277,3.938,6.996,.365,.192,'626371')
        # A short curved landing. Straight portions and radial bevels share end points.
        u=-5.547
        def arc(t,rad,h):
            return u+rad*cos(t),-.111-rad*sin(t),h
        sections=((1.422,2.307,'434856'),(1.571,2.427,'65616a'),
                  (1.682,2.587,'8a7b74'),(1.683,2.647,'635e65'),
                  (1.654,2.677,'968b80'),(1.556,2.754,'9c9390'))
        for j in range(16):
            a,c=pi*j/16,pi*(j+1)/16
            for (r0,z0,c0),(r1,z1,c1) in zip(sections,sections[1:]):
                g.face([arc(a,r0,z0),arc(c,r0,z0),arc(c,r1,z1),arc(a,r1,z1)],
                       [c0,c0,c1,c1])
            for rad,h,col in (sections[0],sections[-1]):
                g.face([arc(0,0,h),arc(a,rad,h),arc(c,rad,h)],col)
            if j>=5:
                if j%2==1:
                    r(arc(a,1.408,2.723),arc(a,1.408,3.638),.039,'322f3e')
                for h in (3.151,3.637):
                    r(arc(a,1.408,h),arc(c,1.408,h),.037,'3b3442')
        # Outside flat of the landing takes a short service door.
        b(u,-.349,3.849,1.778,.343,2.289,'252836')
        gradient(u,-.53,3.836,1.588,2.154,'484956','303944')
        b(u+.496,-.569,3.747,.251,.127,.045,'927b63')
        for z in (3.362,4.497):
            b(u-.865,-.546,z,.077,.095,.119,'8e8a8c')
        for j in range(14):
            v=-4.334+j*.286
            top=.15+(14-j)*.185
            b(v,-.917,top/2,.285,1.109,top,'554f55')
            b(v+.017,-.916,top-.029,.308,1.145,.061,'817880')
            if j%3==0 or j==13:
                post(v,-1.421,top-.072,.93,.032,'453e46')
        b(-4.675,-.921,1.347,.405,1.107,2.71,'554f55')
        b(-4.675,-.921,2.716,.411,1.132,.06,'9c9390')
        for h in (.393,.853):
            line([(-5.195,-1.452,2.754+h),(-4.334,-1.421,2.754+h),(-.612,-1.421,.334+h)],.037,'413840')
        contact(-3.6,-.81,3.026,1.285,depth=.44)
        # Return wall between main building and curved landing.
        b(-3.964,1.484,4.771,3.299,3.233,1.578,'484854')
        b(-4.816,-.236,4.851,1.783,.681,.969,'353544')
        for i in range(29):
            b(-4.884,-.606,4.373+i*.032,1.031,.073,.025,'6b6a78')
        # Three nested half-round treads, steel stringers and posts.
        def step(t,rad,z):
            return -1.761+rad*cos(t),.786-rad*sin(t),z
        for level in range(4):
            rad=2.005-level*.225
            z=5.233+.141*level
            profile=[(rad-.113,z-.283,'393643'),(rad,z-.138,'524a4b'),
                     (rad,z-.055,'70635a'),(rad-.035,z,'998b7b')]
            for j in range(28):
                a,c=pi*j/28,pi*(j+1)/28
                for (r0,z0,c0),(r1,z1,c1) in zip(profile,profile[1:]):
                    g.face([step(a,r0,z0),step(c,r0,z0),step(c,r1,z1),step(a,r1,z1)],[c0,c0,c1,c1])
                for rr,h,col in (profile[0],profile[-1]):
                    g.face([step(0,0,h),step(a,rr,h),step(c,rr,h)],col)
                if level==3 and j>=19:
                    if j%3==0: r(step(a,1.189,z),step(a,1.189,z+.693),.024,'2c2934')
                    r(step(a,1.189,z+.693),step(c,1.189,z+.693),.031,'342f37')
        for i in range(2):
            a=-2.577+1.452*i
            r((a,.919,4.028),(a,-.627,4.858),.084,'4d4d5a')
        b(-1.726,1.774,4.804,3.816,2.35,1.658,'45434d')
        b(-1.732,1.776,5.655,3.852,2.391,.055,'887e75')
        b(-1.739,2.749,6.542,1.511,.524,2.317,'31343f')
        gradient(-1.739,2.472,6.531,1.363,2.128,'474857','41444f')
        # Bracketed illuminated sign on the set-back wall.
        with trans(2.265,3.182,0,.187):
            billboard(0,0,9.213,2.726,2.238,'Winter',1.456)
            for sign in (-1,1):
                x=sign*1.204
                for k in range(5):
                    h=8.112+k*.441
                    r((x,.389,h),(x,-1.116,h+.483),.039,'4d4c56')
                    r((x,-1.116,h),(x,.389,h+.483),.034,'56525d')
        # Slim white pilasters and ventilation duct on the west return.
        for x in (1.173,5.759,6.883):
            b(x,2.743,8.716,.396,.721,9.344,'8e8f9e')
        b(6.266,2.435,7.758,.758,.322,5.743,'484d61')
        for k in range(31):
            b(6.266,2.248,4.971+.179*k,.728,.124,.107,'747787')


def gallery():
    g.group('33 滨海街面 · 白色幕墙及设备塔')
    with trans(-27.28,-10.508,0,pi):
        w=8.952
        b(0,7.187,5.417,w,14.477,10.834,'a9a9b5')
        with trans(0,7.217,0):
            roof(w,14.352,10.825,'929099','b3adac')
        f=Front(P,rng,0,0)
        for side in (-1,1):
            b(side*4.221,-.172,5.408,.537,.504,10.874,'b8b6ba')
            f2=f.corner(side*w*.5,5.586,side)
            for i in range(3):
                f2.windows(0,0,2.49+2.91*i,8.9,2.434,6,[0,2] if i==1 else [5],True)
        for i in range(3):
            h=2.266+2.984*i
            f.windows(0,-.152,h,7.781,2.613,5,[1] if i==1 else [3],True)
            b(0,-.355,h+1.543,7.913,.092,.211,'767782')
        b(0,-.193,10.16,8.154,.383,1.249,'bab7bd')
        for k in range(6):
            b(2.616-.948*k,-.417,10.214,.731,.084,.39,'9b9aa6')
        # Deep narrow return window on the last bay faces the bend.
        b(3.457,-1.082,5.297,1.974,2.181,10.634,'a7a5ad')
        b(3.449,-2.209,5.63,1.382,.172,7.148,'747484')
        for j in range(3):
            z=3.301+j*2.331
            gradient(3.452,-2.322,z,1.283,2.259,'424356','545267')
            b(3.426,-2.347,z,.036,.051,2.262,'3f4054')
            if j!=2:
                b(3.621,-2.367,z-.787,.161,.038,.294,'c7b9ac')
                b(3.313,-2.368,z-.665,.177,.04,.215,'e8d3b2')
        b(2.431,-1.055,5.372,.295,2.446,10.758,'b8b6bc')
        b(4.288,-1.066,5.333,.378,2.365,10.702,'aba9b3')
        with trans(2.267,-1.061,0,-pi/2):
            b(0,-.033,5.659,1.871,.085,7.432,'6f6f7c')
            for j in range(3):
                z=3.247+j*2.396
                gradient(0,-.092,z,1.767,2.286,'3e4053','56536a')
                b(0,-.125,z,.047,.049,2.291,'353646')
                b(-.165,-.134,z-.835,.138,.035,.287,'cec1bb')
                b(-.429,-.137,z-.796,.122,.041,.258,'a99282')
                b(0,-.123,z+1.162,1.853,.104,.064,'4d4e57')
        b(-3.28,-.477,2.734,2.345,.934,5.372,'999ba7')
        b(-3.28,-1.081,3.77,1.177,.681,1.776,'585c6a')
        for k in range(13):
            b(-3.28,-1.392,3.192+.099*k,1.093,.151,.056,'898996')
        for k in range(6):
            b(-4.241+k*.398,-.411,5.578,.311,.438,.36,'bcbec3')
    g.group('33 滨海街面 · 灯架、烟火屏和天线')
    for idx,(x,w,y,h,k) in enumerate([(-35.114,6.238,-10.138,11.384,3),(-41.142,5.542,-9.173,10.611,4),
                                     (-49.065,9.694,-9.031,13.477,0)]):
        with trans(x,y,0,pi):
            f=Front(P,rng,0,0)
            wall=('60414d','6c665e','8a8789')[idx]
            b(0,7.316,h*.5,w,14.654,h,wall)
            with trans(0,7.213,0):
                roof(w,14.416,h,wall,'87848c')
            for j in range(3):
                h0=4.102+2.45*j
                f.windows(0,-.062,h0,w-1.473,1.478,max(3,round(w*.622)),[1] if j==1 else (),True)
                if idx==1:
                    b(0,-.521,h0+.933,w*.799,1.018,.125,'878187')
                    b(0,-1.018,h0+.953,w*.813,.107,.081,'bcafb2')
            f.entry(0,.135,w-.975,'5b555c')
            b(-w*.425,-.229,h*.491,.184,.546,h*.973,'595866')
            if idx!=1:
                x1=-.4 if idx==0 else .3
                z=10.562 if idx==0 else 9.359
                width=4.158 if idx==0 else 4.887
                shift=1.501 if idx==0 else 3.916
                angle=-.485 if idx==0 else -.328
                with trans(x1,-shift,0,angle):
                    billboard(0,0,z,width,3.248 if idx==0 else 3.492,
                              '烟火' if idx==0 else 'Winter',arms=False)
                    # Steel crossbar and four elongated, tilted floodlights.
                    sill=z-(1.794 if idx==0 else 1.918)
                    b(0,-.994,sill,width+.256,.465,.103,'42404c')
                    for j in range(4):
                        a=(j-1.5)*width*.257
                        r((a,-.824,sill),(a,-2.071,sill-.074),.038,'363342')
                        r((a,-2.005,sill-.074),(a,-2.385,sill+.134),.096,'312e39',8)
                        r((a,-1.972,sill+.021),(a,-2.342,sill+.223),.046,'857b73',8)
                for s in (-1,1):
                    a=width*.362*s
                    u=x1+cos(angle)*a+.626*sin(angle)
                    stop=-shift+sin(angle)*a-.644*cos(angle)
                    for j in range(5):
                        h0=z-1.786+j*.718
                        r((u,0,h0),(u,stop,h0+.718),.042,'50505c')
                        r((u,stop,h0),(u,0,h0+.718),.042,'42434f')
                        b(u,-.252,h0+.351,.201,.629,.709,'40404d')
                    post(u,stop,z-1.786,3.611,.049,'363743')
            if idx==0:
                # Service bay directly below the New Year sign.
                with trans(1.025,-1.234,0,-.845):
                    b(0,.583,4.387,1.943,1.563,8.713,'333440')
                    b(-.139,-.235,5.692,1.496,.331,5.833,'41404e')
                    b(-.241,-.468,3.946,1.316,.332,3.317,'535162')
                    for j in range(3):
                        with trans(-.21,-.685,2.935+1.037*j,0,1.142):
                            condenser(Bay(P,(-1,0),(1,0)),1,0,.031)
                    b(-.201,-.529,6.353,1.176,.345,1.214,'646279')
                    for j in range(14):
                        b(-.201,-.725,5.881+j*.071,.991,.112,.043,'908e96')
                    for j in range(2):
                        b(-.211,-.416,7.583+j*.583,1.234,.079,.557,'2b2d3e')
                        gradient(-.211,-.463,7.585+j*.583,1.1,.467,'353747','44465b')
                    b(-.127,-.596,1.132,1.817,.457,2.244,'242533')
                b(-1.544,-.467,4.628,1.675,.829,8.651,'693f4b')
                for j in range(3):
                    b(-1.544,-.922,3.889+j*1.693,1.449,.105,.658,'262838')
                    gradient(-1.544,-.991,3.889+j*1.693,1.268,.457,'414252','4c4b62')
                    b(-1.544,-.966,3.556+j*1.693,1.538,.174,.058,'8c8792')
                # Three-leg antenna with diagonal bracing and horizontal ties.
                legs=((1.655,-2.991),(2.511,-2.964),(2.151,-2.32))
                for i,(a,d) in enumerate(legs):
                    e,f0=legs[(i+1)%3]
                    post(a,d,h-.052,3.786,.045,'40404c')
                    for j in range(3):
                        z0=h+.222+.938*j
                        r((a,d,z0),(e,f0,z0),.024,'565767')
                        r((a,d,z0),(e,f0,z0+.938),.023,'373946')
                    b(a,d,h-.091,.166,.195,.269,'807e83')
                    r((a,d,h+.095),(a,.962,h+.08),.104,'5f5e66')
                    r((a,d,h-.073),(a,.036,h-1.968),.084,'525260')
            if idx==1:
                for s in (-1,1):
                    post(s*.495,1.212,h,2.713,.055,'3b3b45')
                    for j in range(4):
                        r((s*.488,1.212,h+.644*j),(-s*.488,1.212,h+.644*(j+1)),.029,'45414d')
                post(.495,1.212,h,3.122,.019,'35333b')
