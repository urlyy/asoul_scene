"""Market furniture for 31. Dimensions are in local coordinates, front is -Y."""
from math import cos, sin, pi, tau, exp
from random import Random
from functools import lru_cache
import cv2
import numpy as np
import scene31_mesh as m


@lru_cache(maxsize=1)
def _materials():
    rng = np.random.default_rng(311)
    y, x = np.mgrid[:512, :512]
    def grain(h, w):
        return cv2.resize(rng.standard_normal((h, w)), (512, 512), interpolation=cv2.INTER_CUBIC)
    def mono(name, value):
        m.paint(name, np.clip(np.repeat(value[:, :, None], 3, 2), 0, 255).astype('uint8'))
    folds = .3*grain(16,6)+.4*grain(9,22)
    mono('S31 Linen', 232 + 4*grain(32, 32) + 4*grain(512, 512)
         + 6*np.cos(pi*x/2) + 5*np.sin(pi*y/2) + 4*np.sin(pi*(x+y)/3)
         + 7*np.cos(x*.09+folds) + 5*np.sin(y*.13+folds))
    grain_map = grain(46, 4)
    mono('S31 Plank', 220 + 11*grain_map + 6*grain(256, 7) + 3*grain(512, 512)
         + 7*np.sin(1.35*y + 3*grain(12, 4) + grain_map))
    row = y//128
    dx = (x + row*32) % 64
    dy = y % 128
    block = rng.uniform(-14, 14, (4, 8))[row, ((x+row*32)//64) % 8]
    mono('S31 Slate', 209 + block + 7*grain(24, 24) + 5*grain(128, 128)
         + 4*grain(512, 512) + 15*dy/128 - 41*np.exp(-dy/14)
         - 53*np.exp(-np.minimum(dx, 64-dx)/2.4) + 20*(dy>123))


def _beam(p, q, width, depth, tint):
    """Square beams, with the grain always parallel to the centreline."""
    p, q = np.asarray(p,float), np.asarray(q,float)
    axis = q - p
    length = np.linalg.norm(axis)
    axis /= length
    side = np.cross(axis, (0, 0, 1) if abs(axis[2])<.99 else (0, 1, 0))
    side /= np.linalg.norm(side)
    up = np.cross(side, axis)
    ends = [side*width/2, up*depth/2, -side*width/2, -up*depth/2]
    corners = [v + ends[i-1] for i,v in enumerate(ends)]
    tint = m.rgb(tint)
    m.face([p+a for a in corners], tint*.75)
    m.face([q+a for a in reversed(corners)], tint*.83)
    for i, a in enumerate(corners):
        b = corners[(i+1)%4]
        n = ends[i]/np.linalg.norm(ends[i])
        c = tint * (.98 + n[0]*.1 + n[2]*.19)
        v = i*.22
        m.face([p+a,q+a,q+b,p+b], c, 'S31 Plank', [(0,v), (length*.65,v),
                (length*.65,v+.2),(0,v+.2)])


def _jar(x,y,z,r,h,col):
    # Rolled rim with a short, shadowed inner wall.
    c = m.rgb(col)
    last = None
    for width,height,k in [(.65,0,.55), (1,.37,.92), (.9,.66,1.12), (.45,.81,.86),
                           (.46,.92,.81), (.56,.94,1.17), (.56,1,1.25), (.4,1,.82), (.4,.83,.39)]:
        ring = [(x+width*r*cos(i*tau/16),y+width*r*sin(i*tau/16),z+height*h) for i in range(16)]
        if last:
            for i in range(16):
                def glaze(j):
                    side = cos((j-1)*tau/16)
                    shine = max(0.,cos((j+3)*tau/16))**14
                    return c*(.85+.27*side)+np.array([31,32,39])*shine
                a,b = glaze(i-1),glaze(i)
                m.face([last[i-1], last[i], ring[i], ring[i-1]],
                       [a*old,b*old,b*k,a*k])
        else:
            m.face(ring[::-1], c*.5)
        old, last = k, ring
    m.face(last, c*.28)


def _table(x,y,w,d,top):
    for i in (-1, 1):
        for j in (-1, 1):
            u, v = x+i*(w/2-.10), y+j*(d/2-.09)
            _beam((u,v,-.018),(u,v,top-.055),.083,.083,'574752')
        v = y+i*(d/2-.09)
        for z in (.24, top-.115):
            _beam((x-w/2+.06,v,z), (x+w/2-.06,v,z), .065,.092,'66535a')
    for k in range(4):
        v = y+d*((k+.5)/4-.5)
        _beam((x-w/2,v,top-.03),(x+w/2,v,top-.03),d/4-.003,.06,'8e7571')


def _produce(rng, x, y, z, squash):
    # One slatted tray of fruit or a ridged pumpkin, resting on a table.
    if squash:
        m.ball(x,y,z+.133,.18,.18,.135,'965229',n=9,rings=4)
        for j in range(9):
            a = j*tau/9
            m.ball(x+.122*cos(a), y+.122*sin(a), z+.142,.086,.086,.14,
                   m.rgb('b46a37')*(.92+.09*cos(a)), n=6,rings=4)
        m.rod((x,y,z+.24),(x-.025,y,z+.36),.029,'72533a',n=6,taper=.58)
        return
    m.box(x,y,z+.021,.61,.38,.042,'463443')
    for i in (-1,1):
        _beam((x-.32,y+i*.19,z+.081),(x+.32,y+i*.19,z+.081),.027,.137,'956953')
        m.box(x+i*.303,y,z+.081,.03,.35,.138,'805246')
    c = m.rgb(rng.choice(['9fa64b','c4543a','c59649','b34246']))
    for j in range(4):
        for k in range(2):
            u,v = x+(j-1.5)*.138, y+(k-.5)*.158
            m.ball(u,v,z+.12,.07,.073,.08,c*rng.uniform(.85,1.22),n=6,rings=4)
    for j in (-1,0,1):
        m.ball(x+j*.14, y,z+.209,.072,.07,.079,c*rng.uniform(.94,1.1),n=6,rings=4)


def _flags(half, y, h, count, tassels=False):
    palette = ['b94160','619db8','91b654','dcb454','984982']
    def point(i):
        u = i*2/count-1
        return half*u, y, h-.094*(1-u*u)
    for i in range(count):
        a, b = point(i), point(i+1)
        m.rod(a,b,.009,'473c4b',n=5)
        x,_,z = point(i+.5)
        w = half/count*(.48 if tassels else .86)
        col = m.rgb(palette[(3*i+1)%len(palette)])
        h0 = .32 if tassels else .21
        bottom = z-h0-.043*cos(i*4)
        for k in (-1,1):
            pts = [(x,y,z+.001),(x+w*k,y,z+.001+(b[2]-a[2])*k*.34)]
            if tassels:
                pts.append((x+w*k+.025,y+.023,bottom))
            pts.append((x+.025,y-.034,bottom-.027))
            m.face(pts, [col*.59, col*.64] + [col*(.93+k*.1)]*(len(pts)-2))


def _fabric(p0, p1, q0, q1, count, palette, sag, valance):
    """Stripe boundaries share the same curved surface, down to the rolled hem."""
    p0,p1,q0,q1 = map(np.array, (p0,p1,q0,q1))
    direction = (q0+q1-p0-p1)/2
    direction[2] = 0
    direction /= np.linalg.norm(direction)
    def meridian(t):
        a = p0*(1-t)+p1*t
        b = q0*(1-t)+q1*t
        ripple = sin(t*tau*count)*.013 + .006*sin(t*count*12)*sin(pi*t)
        cloth = []
        for u in (0,.12,.31,.59,.83,.963,1):
            pt = a*(1-u)+b*u
            pt[2] += (ripple-sag)*sin(pi*u)
            cloth.append((pt, 1.03+.09*cos(u*6)+ripple*5, u*.8))
        turn = direction
        if sag > .05:  # The square canopy's four rolled hems meet at mitred corners.
            turn = direction + (q1-q0)/np.linalg.norm(q1-q0)*(2*t-1)**9
        for u,k in ((.11,1.12),(.29,.92),(.76,.8),(.96,.72),(1,.98)):
            pt = b+turn*(.019+.021*sin(u*2.6)+ripple*u)
            pt[2] -= (valance-.017*cos(t*count*tau))*u
            cloth.append((pt, k+ripple*5, .80+u*.2))
        return cloth
    last = meridian(0)
    for i in range(1, count*4+1):
        section = meridian(i/(count*4))
        c = m.rgb(palette[((i-1)//4)%len(palette)])
        for j in range(1,len(section)):
            a,b = last[j-1],last[j]
            d,e = section[j],section[j-1]
            corners = [a,b,d,e]
            m.face([p[0] for p in corners], [p[1]*c for p in corners], 'S31 Linen',
                   [((i-1+(k>1))*.126, p[2]) for k,p in enumerate(corners)])
        last = section


def _tent(kind,rng,seed):
    orange = kind=='orange'
    flag = kind=='flag'
    w,d,h = {'stripe':(1.65,1.15,2.6),'orange':(1.5,1.5,2.25),'flag':(1.6,1.,2.45)}[kind]
    post = '524151' if orange else '3a3446'
    if orange:
        for i in (-1,1):
            for j in (-1,1):
                u,v = 1.32*i,1.32*j
                m.rod((u,v,-.015),(u,v,1.731),.034,post)
                mid = (.99*i,.99*j,1.877)
                m.rod((u,v,1.716),mid,.027,post)
                m.rod(mid,(.49*i,.49*j,h-.049),.027,post)
            for flip in (0,1):
                def pt(t,r,z):
                    return (i*r,t*r,z) if flip else (t*r,i*r,z)
                _fabric(pt(-1,.49,h),pt(1,.49,h),pt(-1,1.463,1.716),pt(1,1.463,1.716),
                        5,('d99b61','e6dfe5'),.055,.18)
                _beam(pt(-1,1.32,1.713),pt(1,1.32,1.713),.055,.055,post)
                _beam(pt(-1,.49,h-.049),pt(1,.49,h-.049),.05,.053,post)
        m.face([(-.49,-.49,h),(.49,-.49,h),(.49,.49,h),(-.49,.49,h)], 'e4b381',
               'S31 Linen',[(0,0),(1,0),(1,1),(0,1)])
        _flags(1.32,-1.32,1.71,15,True)
    else:
        roof = h-.66
        pole = d-.22
        for i in (-1,1):
            u = i*(w-.62)
            cloth = ('43465a','919bad') if seed==625 else ('43465a','acb4c9')
            _fabric((0,-d,h),(0,d,h),((w-.037)*i,-d,roof),((w-.037)*i,d,roof),
                    7,cloth,.047,.182)
            _beam((u,-pole,roof-.081),(u,pole,roof-.081),.08,.086,post)
            for j in (-1,1):
                v = j*pole
                _beam((u,v,-.015),(u,v,roof+.116),.096,.096,post)
                _beam((u,v,roof-.48),(u-.42*i,v,roof-.055),.085,.075,post)
                _beam((u,v,roof-.44),(u,v-.37*j,roof-.07),.085,.067,post)
                m.box(u,v,roof-.4,.113,.114,.055,'665765')
                middle = ((w-.037)*i*.5,v,h-.455)
                _beam((0,v,h-.085),middle,.099+.004*i,.117,post)
                _beam(middle,((w-.02)*i,v,roof-.089),.09,.117,post)
            _beam((-w+.08,i*pole,roof-.055),(w-.08,i*pole,roof-.055),.098,.109,post)
            _beam((0,i*pole,roof-.036),(0,i*pole,h-.052),.094,.094,post)
        _beam((0,-d,h-.079),(0,d,h-.079),.092,.09,post)
        if flag:
            _flags(w-.12,-pole-.043,roof-.012,11)
    _table(0,-.31,2.46,.76,.69)
    if seed==625:
        # A tray of bread and low earthenware on the outer counter.
        m.rod((.74,-.35,.69),(.74,-.35,.745),.263,'808088',13,1.07)
        for i in range(3):
            m.ball(.71+i*.017,-.46+i*.113,.841,.217,.083,.119,'b17442')
        _jar(-.91,-.33,.69,.133,.163,'814752')
        _jar(-.63,-.21,.69,.143,.236,'73443f')
    elif seed==620:
        _produce(rng,-.83,-.34,.69,True)
        m.box(.73,-.31,.76,.64,.38,.14,'5c4544')
        _jar(.71,-.31,.83,.122,.193,'55506e')
    elif orange:
        for k in (-1,0,1):
            _jar(k*.62,-.36,.69,.141,.188+.06*k,('47526f','6c5345','774653')[k])
            m.rod((k*.62,-.36,.68),(k*.62,-.36,.721),.187,'baa7a2',12,1.18)
        if seed==623:
            _table(0,.54,2.33,.48,1.05)
            for k in range(9):
                _jar(-.96+.237*k,.49,1.05,.104,.217+rng.uniform(-.072,.099),
                     rng.choice(['9c6d5d','515373','bb9262','a57d72']))
            _flags(1.33,-1.378,1.47,13)
    else:
        _produce(rng,.38,-.33,.69,False)
        for i in range(4):
            _jar(-.86+.216*i,-.34,.69,.093,.214+rng.uniform(-.087,.11),'726670')
        for i in (0,1):
            x = -1.06+i*.65
            m.box(x,-.91,.126,.61,.44,.244,'473840')
            for k in range(3):
                _beam((x-.32,-1.15,.065+.086*k),(x+.32,-1.15,.065+.086*k),
                      .036,.065,'765b53')
        if seed==627:
            _flags(1.54,-1.142,1.83,16,True)
        elif seed==626:
            m.face([(-.86,-1.04,2.098),(.48,-1.04,2.098),(.34,-1.04,2.32),(-.64,-1.04,2.32)],
                   ['943350','9a4053','a64664','ae4355'],'S31 Linen',[(0,1),(1,1),(1,0),(0,0)])
    _jar(.81,.44,0,.21,.466,'846051')
    _jar(.455,.38,0,.145,.348,'50667d')


def _blue():
    # Shallow roof and a striped curtain along the rear, tensioned between
    # four poles. The solid blue wings lap over the edge of the curtain.
    palette = ('385894','91a0ba')
    def height(y):
        return .69*max(0.,y/1.148)
    for s in (-1,1):
        z = 2.07-height(s*1.148)
        _fabric((-1.56,0,2.19),(1.56,0,2.19),(-1.56,s*1.148,z),
                (1.56,s*1.148,z),9,palette,.036,.244)
        _beam((-1.54,s*1.08,z-.058),(1.54,s*1.08,z-.058),.083,.097,'32405e')
        for a in (-1,1):
            h = 2.071-height(a*1.148)
            _beam((s*1.48,a*1.08,0),(s*1.48,a*1.08,h-.01),.068,.068,'39405b')
            x = s*1.56
            m.face([(x,0,2.19),(x,1.148*a,h),(x,1.148*a,h-.26),(x,0,1.895)],
                   '324d7e','S31 Linen',[(0,0),(1,0),(1,.3),(0,.3)])
    for i in range(9):
        x = -1.53+i*.34
        coat = m.rgb(palette[i%2])*.54
        for j in range(4):
            z = .322*j+.004
            a,b = 1.14-.069*sin(.77*j),1.14-.069*sin(.77*(j+1))
            m.face([(x,a,z),(x+.34,a,z),(x+.34,b,z+.322),(x,b,z+.322)],
                   [coat*.74,coat*.85,coat*.82,coat*.71],'S31 Linen',[(0,0),(.5,0),(.5,1),(0,1)])
    for i in range(3):
        x = .92+i*.21
        m.rod((x,-1.114,2.001),(x,-1.114,1.51),.011,'7c838d',5)
        m.rod((x,-1.114,1.31),(x,-1.114,1.515),.041,'777793',6,.46)
    for j in range(4):
        y0 = -.94+j*.52
        c = m.rgb(palette[j%2])*.81
        m.face([(1.48,y0,.005),(1.48,y0+.52,.005),
                (1.48,y0+.52,1.865-height(y0+.52)),(1.48,y0,1.865-height(y0))],
               [c*.7,c*.79,c,c*.86],'S31 Linen',[(0,1),(.78,1),(.78,0),(0,0)])
    _table(0,-.307,2.9,.89,.81)
    for x in [-.88,0,.88]:
        m.box(x,-.416,.923,.73,.59,.222,'5c4851')
    _produce(Random(76),-.88,-.48,1.034,False)


def _camp():
    # The far flysheet is open on both long sides. Rope tension makes the
    # horizontal folds dip between the two short struts at each gable.
    for sign in (-1,1):
        _fabric((-1.94,0,2.76),(1.94,0,2.76),(-1.94,1.22*sign,1.103),
                (1.94,1.22*sign,1.103),3,('525768',),.078,.17)
        _beam((1.88*sign,0,-.038),(1.88*sign,0,2.91),.114,.123,'383d46')
        for s in (-1,1):
            _beam((1.88*sign,s*1.18,-.02),(1.88*sign,s*1.18,1.126),.076,.095,'373c47')
            _beam((1.88*sign,s*1.18,1.088),(1.88*sign,-s*.122,2.942),.069,.069,'424352')
        for j in range(7):
            def edge(t,k):
                a = k/7
                return sign*(1.89+.036*sin(a*18)),1.21*t*(1-a),1.097+1.675*a-.209*(1-t*t)*(1-a)
            for i in range(10):
                u,v = i*.2-1,i*.2-.8
                count = 3 if j==6 else 4
                m.face([edge(u,j),edge(v,j),edge(v,j+1),edge(u,j+1)][:count],
                       ['3b404d','42465a','60677b','5b6372'][:count],'S31 Linen',
                       [(u,0),(v,0),(v,.2),(u,.2)][:count])
    _beam((-1.89,0,2.688),(1.89,0,2.688),.096,.09,'42404f')


def well(x,y):
    m.group('Well')
    with m.transform(x,y,0,-.14,1.13,height=1.337):
        for i in (-1,1):
            for j in (-1,1):
                m.box(.237*i,j*.316,.212,.472,.164,.425,'525267')
            m.box(i*.39,0,.211,.169,.47,.422,'565568')
            m.box(.403*i,0,.893,.10,.111,.956,'433647')
            m.box(.415*i,0,.981,.133,.145,.151,'473a46')
        m.box(0,0,.261,.75,.63,.062,'262b39')
        m.box(0,0,1.376,1.019,.143,.138,'42364a')
        m.rod((-.49,0,1.074),(.5,0,1.074),.076,'7b6359')
        m.rod((-.175,0,1.074),(.176,0,1.074),.099,'524952')
        m.rod((0,.069,.473),(0,.069,1.05),.014,'403640')
        for u,v,z in [(0,.069,.354),(.57,-.14,.002)]:
            m.rod((u,v,z),(u,v,z+.248),.115,'6b544f',9,1.16)
            for h in [.04,.212]:
                m.rod((u,v,z+h),(u,v,z+h+.021),.136,'3b3646',9)
            m.rod((u,v,z+.246),(u,v,z+.251),.116,'35303c',9)


def _shop_roof():
    for side in (-1,1):
        # Individual eave boards over a continuous plank underside.
        top = [(-2.15,0,2.95), (2.15,0,2.95), (2.15,side*1.3,2.044),(-2.15,side*1.3,2.044)]
        base = [(x,y,z-.106) for x,y,z in top]
        m.face(top, '535972' if side<0 else '63657b', 'S31 Slate',
               [(0,0),(2.55,0),(2.55,1),(0,1)])
        m.face(base[::-1], '342d3b')
        for j in range(1,4):
            k = (j+1)%4
            m.face([top[j],top[k],base[k],base[j]],'514354')
        _beam((-2.11,side*1.207,1.93),(2.11,side*1.207,1.93),.128,.154,'664b50')
        _beam((-2.026,side*.96,1.823),(2.026,side*.96,1.823),.14,.16,'584250')
        for a in (-1,1):
            x,y = 1.887*side,.96*a
            _beam((x,y,-.016),(x,y,2.183),.174,.174,'543d4a')
            _beam((x,y,1.37),(x-.36*side,y,1.805),.11,.11,'684250')
            _beam((x,y,1.42),(x,y-.58*a,2.04),.11,.11,'57404c')
            for z in (.22,.88,1.35):
                m.box(x,y,z,.207,.207,.068,'82808a')
        # A slight overhang at the mortise keeps the end plate face proud
        # of the corner posts, including along the narrow side of the shop.
        _beam((1.89*side,-1.18,1.984),(1.89*side,1.18,1.984),.192,.153,'473645')
        for x in (-1.9, 0.,1.9):
            _beam((x,0,2.761),(x,side*1.24,1.89),.135,.125,'523c4a')
    _beam((-2.12,0,2.762),(2.12,0,2.762),.145,.152,'564354')


def _backdrop():
    # The lantern throws a soft apricot pool across the boards in object space.
    for j in range(12):
        z = .092+.178*j
        _beam((-1.883,1.01,z),(1.883,1.01,z),.095,.175,'62474a')
        def shade(u,v):
            warm = exp(-((u-1.35)**2+(v-1.235)**2)*1.62)
            fill = exp(-((u+.2)**2+(v-1.48)**2)*1.5)
            return m.rgb('4b3945') + m.rgb('623e28')*warm + m.rgb('301c15')*fill
        for i in range(20):
            x = (i-10)*.18
            pts = [(x,.957,z-.086),(x+.18,.957,z-.086),
                   (x+.18,.957,z+.086),(x,.957,z+.086)]
            m.face(pts,[shade(u,v) for u,_,v in pts], 'S31 Plank',[(u*.42,v) for u,_,v in pts])
    # Apricot plaster arch set against the dark upright boards.
    for i in range(12):
        u,v = .11+i*.133,.11+(i+1)*.133
        h,k = 1.904+.243*sin(i*pi/12),1.904+.243*sin((i+1)*pi/12)
        m.face([(u,.897,.098),(v,.897,.098),(v,.897,k),(u,.897,h)],
               ['856052','936552','cba081','cda382'],'H.Render',
               [(u,.98),(v,.98),(v,0),(u,0)])
    # Arched lamp and the two crossing sprigs of its grille.
    with m.transform(.306,0,.196):
        _lamp()


def _lamp():
    curve = [(1.04-.235*cos(i*pi/12),.82,1.098+.204*sin(i*pi/12)) for i in range(13)]
    path = [(1.275,.82,.67),(.805,.82,.67)]+curve
    for i,p in enumerate(path):
        q = path[i-1]
        m.face([p,q,(1.04,.82,1.02)],['ecbc78','ecbc78','fffdd3'],'Opal')
        m.rod(p,q,.026,'703f36',n=7)
        m.face([p,q,(q[0],.959,q[2]),(p[0],.959,p[2])],'734644')
    for sign in (-1,1):
        for i in range(5):
            def vine(t):
                return 1.04 + sign*(.212*sin(t*2.9-.37)),.786,.68+.573*t
            m.rod(vine(i/5),vine((i+1)/5),.016,'653635',n=5)
        m.rod((1.04,.793,.787),(1.25 if sign==1 else .83,.793,1.11),.011,'623837',n=5)
        m.rod((1.04,.779,1.187),(1.27 if sign==1 else .81,.801,.943),.017,'664336',n=7,taper=1.19)


def _ivy(x,y,z,length,seed):
    rng = Random(seed)
    for n in range(4):
        height = length*rng.uniform(.57,1.1)
        start = (x+.057*n,y,z)
        for j in range(8):
            t = (j+1)/8
            end = (x+n*.062+.062*sin(t*6.1+n),y-.04*sin(t*4+n)-.03,z-t*height)
            m.rod(start,end,.009,'49513e',5)
            for s in (-1,1):
                if j%2 and s<0:
                    continue
                size = rng.uniform(.069,.137)*(1-.29*t)
                angle = s*rng.uniform(.26,1.47)
                axis = size*np.array((sin(angle),rng.uniform(-.67,-.19),-cos(angle)))
                across = size*np.array((cos(angle),rng.uniform(-.35,.35),sin(angle)))
                base = np.array(end)+axis*.15
                m.rod(end,base,.0043,'42724e',4)
                c = m.rgb(rng.choice(['47724a','478554','3b8458','6c9d58']))
                mid = base+.4*axis+[0,-.012,.003]
                for side in (-1,1):
                    rim = [base+axis*a+across*b*side for a,b in
                           ((0,0),(-.042,.152),(.10,.297),(.32,.334),(.66,.196),(1.,0))]
                    for a,b in zip(rim,rim[1:]):
                        m.face([a,b,mid],[c*(.89+.13*side),c*(.79+.09*side),c*1.39])
                m.rod(base,mid,.0026,c*1.36,4)
                m.rod(mid,base+axis,.002,c*1.12,4,.2)
            start = end


def _ornaments():
    def wire(i):
        u = i/12
        return (u-.5)*3.8,-1.111,1.86-.117*sin(u*pi*2)**2
    for i in range(12):
        m.rod(wire(i),wire(i+1),.011,'46303c',n=6)
        x,y,z = wire(i+.5)
        z -= .12+.024*cos(3*i)
        m.rod((x,y,z+.012),(x,y,wire(i+.5)[2]),.007,'5a4149',n=5)
        m.rod((x,y,z),(x,y,z+.034),.034,'a6845c')
        if i<7:
            color = ('86d0ad','ffc18b','ffdce1','95dbaf','74c59e','ffa887','b1e5d0')[i]
            m.ball(x,y,z-.057,.057,.057,.068,color,n=16,rings=9)
            m.ball(x-.018,y-.053,z-.047,.012,.011,.015,'fff7e7',n=5,rings=3,flat=True)
        elif i%2:
            for j in range(3):
                a = j*pi/3
                m.rod((x-.119*cos(a),y,z-.119+.119*sin(a)),
                      (x+.119*cos(a),y,z-.119-.119*sin(a)),.014,'b7dbeb',n=6)
        else:
            m.rod((x,y,z-.192),(x,y,z-.016),.096,'41a974',taper=.2)
            m.ball(x,y,z-.188,.03,.03,.054,'ffc770',n=6,rings=3)


def _goods(rng):
    _table(0,-.489,3.34,.724,.697)
    _table(-.03,.572,3.295,.575,.641)
    for i in range(5):
        x = -1.287+.446*i
        _jar(x,.508,.641,.142, rng.uniform(.24,.57), rng.choice(['b16b55','976750','7e86a1','d38d6f']))
    # Bound books, two tied parcels and a small raised board of glazed ceramics.
    for stack in range(2):
        x = -1.372 + .452*stack
        for i in range(5-stack*2):
            cover = rng.choice(['504698','73523e','633b48','305257','653051'])
            with m.transform(x,-.552,.698+.079*i,rng.uniform(-.29,.29)):
                m.box(0,0,.04,.368,.25,.065,'98774f')
                for h in [.006,.073]:
                    m.box(0,0,h,.383,.264,.012,cover)
                m.box(-.184,0,.04,.024,.255,.064,cover)
        _jar(x,-.516,1.093-.158*stack,.124,.324,'a86e5b')
    for i in range(2):
        h = .697+i*.272
        with m.transform(-.463+.035*i,-.463-.038*i,h,-.10+.29*i):
            m.box(0,0,.136,.421,.35,.272,('a1725e','c59073')[i])
            m.box(0,0,.137,.022,.358,.278,'ddad87')
            m.box(0,-.067,.136,.427,.021,.277,'ddad87')
    for i,c in enumerate(['526390','b97348','ae5550','445c8d','cc8a57']):
        _jar(.061+.311*i,-.45,.697,.131,(.296,.197,.281,.149,.155)[i],c)
    for i in (-1,1):
        x = 1.374*i
        _jar(x,-1.022,0,.23,.54,'945749')
        for j in range(9):
            a = j*tau/9
            p = (x,-1.022,.482)
            q = (x+.174*cos(a),-1.022+.174*sin(a),rng.uniform(.65,.892))
            m.rod(p,q,.007,'438256',n=5)
            c = m.rgb(rng.choice(['ceb0ae','d997b9','eebc56']))
            m.ball(*q,.028,.026,.031,c*.86,n=7,rings=4)
            for k in range(5):
                v = a+k*tau/5
                p = q+np.array([.03*cos(v),.019*sin(v),.022*sin(v)])
                m.ball(*p,.026,.026,.026,c*rng.uniform(.89,1.2),n=6,rings=4)

    # A sloping book rack and violet cloth folded over its front rail.
    for u in (-1.585,-.936):
        _beam((u,-.976,.687),(u+.111,-.52,1.624),.086,.095,'965139')
    for j in range(4):
        p = (-1.58+.026*j,-.947+.115*j,.735+.215*j)
        _beam(p,(p[0]+.65,p[1],p[2]),.055,.135,'773f32')
    _fabric((-1.413,-.62,1.37),(-.962,-.62,1.37),(-1.412,-.776,1.324),
            (-.962,-.776,1.324),3,('7856cc','6f66e7'),.026,.139)
    _ivy(.08,-1.24,1.984,.544,899)
    m.box(1.856,-1.058,1.242,.331,.163,.086,'533641')
    _ivy(1.75,-1.06,1.226,.963,324)
    with m.transform(-.48,-1.252,0,-.068):
        m.box(0,0,.212,.817,.586,.424,'5b3934')
        for s in (-1,1):
            for j in range(3):
                _beam((-.423,s*.299,.087+j*.127),(.423,s*.299,.087+j*.127),.038,.11,'875d51')
            _beam((s*.419,-.288,.332),(s*.419,.288,.332),.047,.107,'9c6951')
    with m.transform(-.381,-1.246,.424,.129):
        m.box(0,0,.197,.493,.41,.394,'916052')
        for i in (-1,1):
            for j in range(3):
                _beam((-.25,i*.211,.064+j*.132),(.25,i*.211,.064+j*.132),.021,.122,'cf9366')
            _beam((.173*i,-.226,.009),(.173*i,-.226,.395),.041,.028,'9c6550')
            for h in [.058,.341]:
                m.rod((.173*i,-.241,h),(.173*i,-.255,h),.012,'503740',6)
        _jar(0,0,.394,.131,.256,'8a4c3e')
    _jar(.373,-.75,.697,.116,.335,'25469a')


def stall(x,y,z,kind,angle=0,scale=1,seed=1,width=1,height=1):
    _materials()
    rng = Random(seed)
    with m.transform(x,y,z,angle,scale,width,height):
        if kind=='shop':
            m.group('31 Timber stand',origin=(x,y,z),angle=angle,scale=scale,width=width,height=height)
            _shop_roof()
            _backdrop()
            _ornaments()
            _goods(rng)
        else:
            m.group('31 Canvas stands')
            if kind=='blue':
                _blue()
            elif kind=='tent':
                _camp()
            else:
                _tent(kind,rng,seed)
