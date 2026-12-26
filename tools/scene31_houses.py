"""Timber frames, pargetting, slate and hanging bulbs for 31.

All dimensions are defined in the building frame. The two long walls face
+/-X, the gables face +/-Y. All maps are drawn here in material space.
"""
from functools import lru_cache
from math import pi, sin, cos, hypot
import cv2
import numpy as np

import scene31_mesh as m

# The two dormered houses have independently measured overhangs, storey
# heights and window axes. Values are metres or fractions of wall length.
# overhang, rake, floor, dormer offset, half width, glass height above
# gutter, first-floor glass centre, window spacing, dormer ridge height
PROFILES = {
    2: (.54673,.53536,2.29518,.20265,.97849,.93867,3.2353,.35751,3.54005),
    4: (.39742,.41977,2.14334,.2365,.967,.84541,3.01585,.35064,3.22036),
}

@lru_cache(maxsize=1)
def _materials():
    rng = np.random.default_rng(326)

    def grain(n, nx, ny):
        a = rng.normal(size=(ny, nx)).astype('f')
        return cv2.resize(a, (n, n), interpolation=cv2.INTER_CUBIC)

    def grey(name, val):
        m.paint('H.' + name, cv2.cvtColor(np.clip(val, 0, 255).astype('uint8'), cv2.COLOR_GRAY2RGB))

    # Overlapping rows of slate, with slightly irregular cut edges. On each
    # shingle the top edge is shaded by the course above and the lip is pale.
    n, count = 1024, 16
    v, u = np.indices((n, n), dtype='f') / (n / count)
    v = (v + .029*grain(n,26,29)+.008*grain(n,174,96)) % count
    row = np.floor(v).astype(int)
    ux = u + (row % 2) * .5 + .029 * grain(n, 75, 39)+.059*grain(n,25,23)
    ix = np.floor(ux).astype(int) % count
    fx, fy = ux % 1, v % 1
    chip = np.maximum(abs(fx - .5) - .34, 0) * .72
    lip = .946 - fy - chip + .021 * grain(n, 166, 218)
    lip -= np.maximum(.0,grain(n,73,87)-.86)*.045
    stone = 219 + rng.normal(0, 7, (count, count))[row, ix]
    stone += 6*grain(n,8,8)+6*grain(n,23,25)
    stone += 4 * grain(n, 65, 62) + 2 * grain(n, n, n)
    stone += 2 * grain(n, 195, 164) - 12 * np.exp(-7 * fy)
    glint = np.clip(.58+.55*grain(n,42,27),0,1.3)
    stone += 32*glint*np.exp(-((lip-.047)/.089)**2) - 14*(lip<0)
    stone += 12 * (fx < .057) - 12 * (fx > .953)
    grey('Slates', stone)

    n = 512
    v, u = np.indices((n, n), dtype='f') / n
    planks = 218 + 5 * grain(n, 16, 14) + 7 * grain(n, 9, 176)
    planks += 5 * grain(n, 8, 355) + 3 * grain(n, 60, 94)
    lines = (v * 12 + .009 * grain(n, 8, 9)) % 1
    planks += 20 * (lines < .05) - 62 * (lines > .918) - 29 * np.exp(-lines * 7)
    grey('Siding', planks)
    grey('Render', 242 + 4 * grain(n, 128, 90) + 4 * grain(n, 18, 11) + 3 * grain(n, n, n))
    bricks = 215 + 6 * grain(n, 36, 48) + 5 * grain(n, 180, 256)
    bricks += 7 * grain(n, 19, 9)
    bricks -= 50 * (((v*12) % 1 < .09) | ((u*6 + np.floor(v*12)*.5) % 1 < .036))
    grey('Brick', bricks)

    # The leadwork stays legible in the narrow windows without a collection
    # of line-sized triangles. The border casts a shadow onto the glass.
    a, b = u*2.7 + v*3.5, u*2.7 - v*3.5
    lead = np.minimum(abs(a % 1 - .5), abs(b % 1 - .5))
    panes = rng.normal(0, 11, (12, 12))[np.floor(a+.5).astype(int), np.floor(b+.5).astype(int)]
    panes += 209 + 26*v - 30*u + 5*grain(n, 20, 20)
    panes -= 102*(lead < .058)
    panes += 26*((lead < .087) & (lead >= .058))
    panes -= 75*np.exp(-13*np.minimum.reduce([u, 1-u, v, 1-v]))
    grey('Leadlight', panes)


def _ribbon(p, q, width, depth, color, ridge=False):
    """A rectangular rafter or diagonal brace in the local XZ plane."""
    x, y, z = p
    u, _, v = q
    s = width / (2 * hypot(v-z, u-x))
    dx, dz = (z-v)*s, (u-x)*s
    verts = [(x-dx, z-dz), (u-dx, v-dz), (u+dx, v+dz), (x+dx, z+dz)]
    # Opposing bargeboards meet on a vertical mitre at the ridge. Cutting
    # their ends avoids rendering two overlapping triangles in the same plane.
    meet = u==0 and x!=0
    if meet or ridge:
        drop = width*.5 if ridge else dz-dx*(v-z)/(u-x)
        verts[1:3] = [(u,v-drop),(u,v+drop)]
        if ridge:
            verts[0],verts[3] = (x,z-drop),(x,z+drop)
    a = [(i, y-depth/2, j) for i,j in verts]
    b = [(i, y+depth/2, j) for i,j in verts]
    c = m.rgb(color)
    m.face(a, c)
    m.face(b[::-1], c*.89)
    for i, k in enumerate((1.13, .86, .77, .92)):
        if (meet and i==2) or (ridge and (i==0 or (i==2 and ridge!='end'))):
            continue
        m.face([a[i-1], b[i-1], b[i], a[i]], c*k)


def _panel(left, right, bottom, top, c0, c1, mat='Render', y=0):
    points = [(left,y,bottom), (right,y,bottom), (right,y,top), (left,y,top)]
    m.face(points, [c0,c0,c1,c1], 'H.'+mat, [(x/2.6, -z/2.2) for x,_,z in points])


def _window(x, z, w, h, warm=False, color='494353'):
    a, b = x-w/2, x+w/2
    high = z+h
    m.box(x, -.022, z+h/2, w+.155, .066, h+.16, '332f3a')
    m.face([(a,-.065,z), (b,-.065,z), (b,-.065,high), (a,-.065,high)],
           '675838' if warm=='loft' else 'b98549' if warm=='amber' else 'd99f50' if warm else '547c95',
           'H.Leadlight', [(0,1),(1,1),(1,0),(0,0)])
    for side in (-1, 1):
        m.box(x+side*(w/2+.046), -.069, z+h/2, .104, .096, h+.073, color)
    m.box(x,-.086,z-.042,w+.27,.17,.116,color)
    m.box(x,-.076,high+.04,w+.25,.142,.13,color)


def _door(x, h, stairs):
    w = min(.95, h*.49)
    h *= .89
    m.box(x,-.054,h/2,w+.14,.092,h-.028,'312735')
    for i in range(6):
        m.box(x+w*(i-2.5)/6,-.111,h*.48,w/6-.009,.04,h*.945,
              ['593e40','584348','603f43'][i%3])
    for s in (-1, 1):
        m.box(x+s*(w/2+.055),-.1,h/2-.014,.116,.213,h+.028,'735251')
        m.box(x-w*.31,-.149,h*(.50+s*.27),w*.34,.049,.051,'312632')
    m.box(x,-.107,h+.017,w+.31,.242,.139,'7c5851')
    m.ball(x+w*.35,-.172,h*.48,.048,.05,.048,'dca561',n=7,rings=4)
    if stairs:
        m.box(x,-.26,.046,w+.36,.57,.14,'817579')


def _wall(width, h, lower, rise, gable, front, sun, seed):
    """Facade, facing -Y, outside of upper wall at y=0."""
    a = width/2
    if h < 3.2:
        # The ridge-top cottages have one occupied storey and a gable loft.
        if seed==9:
            _panel(-a,a,-.19,h,'584754','634d56','Siding')
        else:
            _panel(-a,a,-.19,h,'69585d','85828a')
        m.box(0,-.023,.086,width+.055,.15,.27,'443b47')
        m.box(0,-.037,h-.048,width+.11,.159,.138,'453b4a')
        for sign in [-1,1]:
            m.box(sign*(a-.064),-.024,h/2,.138,.137,h,'453b4a')
        if gable:
            m.face([(-a,0,h),(a,0,h),(0,0,h+rise)],
                   ['74747c','74747c','6d6b75'],'H.Render',
                   [(-a/2,0),(a/2,0),(0,-rise/2)])
            if seed==3:
                for sign in (-1,1):
                    _ribbon((sign*a*.61,-.038,h+rise*.329),
                            (sign*a*.28,-.038,h-.04),.093,.108,'413842')
                return
            for sign in [-1,1]:
                m.box(sign*a*.35,-.04,h+rise*.32,.107,.099,rise*.662,'493e49')
                _ribbon((sign*a*.36,-.038,h),(sign*(a-.12),-.038,h+rise*.097),.094,.093,'423747')
            z = h+rise*.646
            for size,y,c in [(.122,-.06,'544249'),(.077,-.07,'25233a')]:
                m.face([(sin(i*pi/2)*size*rise,y,z+cos(i*pi/2)*size*rise) for i in range(4)],c)
            if seed!=9:
                _window(0,.55,.54,h*.36,False)
        else:
            for j in [-.16 if front and width<5.5 else -.4,.32]:
                m.box(j*a,-.036,h/2,.14,.117,h,'463743')
            _window(.66*a,.48,.62,h*.38,False)
            if front:
                _door((-.574 if width<5.5 else -.66)*a,min(h,2.13),True)
            else:
                _window(-.66*a,.48,.62,h*.38,False)
        return
    # The lower level is inset and set on a stone sill.
    base = lower
    r = a-.166
    _panel(-r, r, -.21, base, '986c64' if sun else '605968', '4d4655', 'Siding', .166)
    m.box(0, .169, .013, width-.27, .17, .255, '433e49')
    m.box(0, .045, base, width+.29, .49, .17 if gable else .183, '8d675a' if sun else '413b47')
    with m.transform(0, .166, 0):
        bays = 2 if gable or width<5 else 4
        for k in range(bays+1):
            xx = (r-.052)*(2*k/bays-1)
            m.box(xx,-.016,base/2,.124,.117,base+.035,'4b3d47')
            if 0 < k < bays:
                with m.transform(xx,0,0,-pi/2):
                    _ribbon((0,0,base-.38),(.31,0,base-.054),.11,.105,'3a333f')
        if sun:
            _door(-.716*r,base,False)
            for t in (-.904,-.34,.274):
                _panel(t*r-.235,t*r+.235,base*.292,base*.588,'65545e','4a3f49','Siding',-.073)
                m.box(t*r,-.085,base*.592,.519,.086,.061,'634953')
            for j in (-.49,-.01,.47):
                _ribbon((r*j,-.068,base-.049),(r*j+.59,-.068,.36),.121,.106,'60494b')
            _window(.72*r,base*.267,.49,base*.295,False,'564751')
        elif not gable:
            _door((-.73 if bays==4 else -.5)*r, base, front)
            if width > 6:
                _window(.72*r, base*.345, .47, base*.40, (seed%3 == 0))
        elif not front:
            for sign in (-1,1):
                _window(.47*r*sign, base*.34, .44, base*.37)

    warm = front and gable and seed==6
    light = m.rgb('cc9e88' if sun else 'c99c86' if warm else '838288' if seed==4 else '7b7b85')
    shade = m.rgb('636777') if sun else light*(.876 if warm else .974)
    timber = m.rgb('6b4f4a' if sun else '805c4f' if warm else '4c4650')
    mid = base+(h-base)*.41
    bays = 3 if gable else 4
    for j in range(bays):
        l, u = width*(j/bays-.5), width*((j+1)/bays-.5)
        bottom = light
        if sun:
            bottom = light*(.92 if j%2 else 1.04)
        _panel(l,u,base,mid,bottom,shade)
        _panel(l,u,mid,h,shade,shade*.983)
    if gable:
        m.face([(-a,0,h),(a,0,h),(0,0,h+rise)],
               [shade*.983,shade*.983,shade*.917], 'H.Render',
               [(-a/2.6,-h/2.2),(a/2.6,-h/2.2),(0,-(h+rise)/2.2)])
        for s in (-1,1):
            u = a*.337*s
            inset = .088 if seed in (8,11) else 0.
            top = h+rise*.672-inset
            _ribbon((u,-.042,base+.052),(s*(a-.095),-.042,h-.10),.178,.126,timber*.94)
            m.box(u,-.056,(base+top)/2,.179,.151,top-base,timber)
            _ribbon((u,-.037,top-.37),(s*(a*.22),-.037,h+rise*.774-inset),.16,.114,timber*.94)
        # Small lozenge in the gable head.
        z = h+rise*.71
        for size, y, tint in [(.137,-.072,'463744'),(.09,-.089,'28263a')]:
            pts = [(sin(i*pi/2)*size*rise*.82,y,z+cos(i*pi/2)*size*rise) for i in range(4)]
            m.face(pts,tint)
        wh = (h-base)*.383
        wz = PROFILES[seed][6]-wh/2 if seed in PROFILES else base+.42
        _window(0,wz,min(.54,width*.14),wh,warm or seed%5==0)
    else:
        for k in (-1,0,1):
            m.box(k*.50*a,-.05,(base+h)/2,.181,.15,h-base,timber)
        for sign in (-1, 1):
            wh = (h-base)*.398
            center,offset = PROFILES[seed][6:8] if seed in PROFILES else (base+.42+wh/2,.3665)
            _window(sign*offset*width,center-wh/2,min(.64,width*.116),wh,False,
                    '704c42' if sun else '484552')
    m.box(0,-.051,h-.02,width+.184,.184,.159 if gable else .164,timber*.94)
    for s in (-1,1):
        m.box(s*(a-.042),-.032,(h+base)/2,.18,.134,h-base-(.048 if gable else .072),timber)


def _bulbs(p, q, count, paired=False):
    m.rod(p,q,.016,'574149',n=5)
    for i in range(count):
        offset = (.079 if i%2 == 0 else -.079) if paired else 0
        t = (i+.5+offset)/count
        x,y,z = [u*(1-t)+v*t for u,v in zip(p,q)]
        m.box(x,y,z-.035,.069,.072,.102,'695246')
        r = .099 if paired else .077
        m.bulb(x,y,z-.06-r,r)


def _dormer(w, d, h, rise, radius, center, tile, sun, seed):
    # The dormer intersects both the eave beam and the roof. Its back
    # corners continue under the slate so no view through the valley opens.
    a,dz = PROFILES[seed][4:6]
    hh = rise*.49
    peak = PROFILES[seed][-1]-hh
    with m.transform(radius+.024, center, h, pi/2):
        shade = m.rgb('b99280' if sun else '79777c')
        beam = m.rgb('805649' if sun else '493f46')
        _panel(-a,a,0,hh,shade,shade*.94)
        m.face([(-a,0,hh),(a,0,hh),(0,0,hh+peak-.021)], [shade*.94,shade*.94,shade*.81],
               'H.Render',[(-a/2.6,-hh/2.2),(a/2.6,-hh/2.2),(0,-(hh+peak-.021)/2.2)])
        m.box(0,.024,.026,2*a+.166,.171,.17,beam)
        _window(0,dz-hh*.2725,min(.76,a*.62),hh*.545,'amber' if sun else 'loft',beam)
        m.box(0,radius*.5+.018,hh-.014,2*a+.03,radius,.135,'413844')
        for s in (-1,1):
            x = s*a
            m.face([(x,0,0),(x,.69*radius,0),(x,.69*radius,hh+.074),(x,0,hh+.074)],
                   '5c4b55','H.Siding',[(0,1),(.78,1),(.78,0),(0,0)])
            m.box(x,-.014,hh*.5,.117,.11,hh,beam)
            xx = s*(a+.177)
            z1 = hh+peak
            points = [(xx,-.21,hh-.10),(xx,.75*radius,hh-.10),(0,.97*radius,z1-.082),(0,-.21,z1)]
            m.face(points,m.rgb('436898') if sun else tile*.81,'H.Slates',[(0,.34),(.55,.34),(.66,0),(0,0)])
            _ribbon((xx,-.212,hh-.111),(0,-.212,z1+.016),.142,.146,beam*.81)
            m.box(xx-s*.062,.22*radius,hh-.141,.253,.74*radius,.139,beam*.83)
            m.box(x-s*.032,.218*radius,hh-.012,.145,.73*radius,.138,beam*.72)
        m.box(0,.414*radius,hh+peak-.047,.16,radius+.17,.111,beam)


def _profile(w,d,rise,seed):
    """Shared ridge curve for walls, purlins, soffits and slate."""
    overhang,rake = PROFILES[seed][:2] if seed in PROFILES else (.395,.438)
    if seed in (3,5):
        # The eaves on either side of the alley have a shorter overhang.
        overhang,rake = .258,.293
    a,b = w/2+overhang,d/2+rake
    def crest(t):
        lift = {3:.955,5:-.475,8:-1.03,10:-.425}.get(seed,0.)
        dip = .633*(1.-t*t)**2 if seed==3 else 0.
        return rise * (.902+.182*abs(t)**2.95)+lift*(t+1)*.5-dip
    return a,b,crest


def _roof(w,d,h,rise,kind,window,lit,seed):
    sun = lit is True
    a,b,crest = _profile(w,d,rise,seed)
    overhang = a-w/2
    center = d*PROFILES[seed][3] if window else 0.
    tile = {'blue':'80a6c7' if sun else '446ba3', 'red':'e58d8f', 'slate':'71849a'}[kind]
    tile = m.rgb(tile)
    if kind == 'red':
        tile *= 1.13
    rim = m.rgb('976855' if sun else '594149')

    # Bell-cast roof edge and upswept caps, with deeper shade in the valley
    # alongside the dormer. UVs run continuously from ridge to gutter.
    for side in (-1,1):
        light = tile if side > 0 else tile*np.array([.66,.68,.76])
        if seed==3 and side>0:
            light = m.rgb('bac2d6')
        if seed==8:
            light = m.rgb('4068a5' if side>0 else '415993')
        trim = rim if side > 0 else rim*.73
        cols = 42 if window and side > 0 else 26 if kind=='red' else 14
        rows = 20 if window and side > 0 else 14 if kind=='red' else 4

        def vert(i,j):
            u,t = i/cols*2-1, j/rows
            height = (1-t)*crest(u) - .084*rise*t*(1-t)
            k = 1.-.076*(1-t)**7
            color = light*k
            if window and side > 0:
                dist = abs(u*b-center + (d*.251 if sun else d*.089)*min(t*2.03,(1-t)*2.07))
                edge = 1.14 + d*.100*min(t,1.-t) - 1.5*max(0,.37-t)
                mix = min(1.,max(0.,(edge-dist+.19)/.33))*min(1,t*6)
                color = color*(1-mix)+mix*(m.rgb('3f659d') if sun else .89*color)
            if seed==3 and side>0:
                k = max(0.,min(1.,(u+.43)*1.9))
                color = color*(1-k)+m.rgb('405d88')*k
            if kind=='red':
                # The eaves fall into purple shade beneath the canopy.
                flecks = .38*cos(u*9+t*18)+.26*sin(13*u-8*t)+.17*cos(t*32-u*32)
                k = min(1.,max(0.,(u*.52+t-.94+flecks*.24)*2.6))
                if seed==5:
                    k = min(1.,max(0.,(u*.38+t-.74+flecks*.18)*4.6))
                    color = color*[1.02,1.071,1.062]
                if seed==11:
                    k = min(1.,k+.42+flecks*.14)
                if seed in (9,10):
                    k *= .37
                    color = color*[1.025,1.061,1.043]
                color = color*(1.-k)+k*m.rgb('875575')
            point = (side*a*t,b*u,h+height)
            return point, color, (b*u/5.27,t*hypot(a,rise)/(5.12 if kind=='red' else 6.14))

        grid = [[vert(i,j) for j in range(rows+1)] for i in range(cols+1)]
        for i in range(cols):
            for j in range(rows):
                corners = [grid[i][j],grid[i][j+1],grid[i+1][j+1],grid[i+1][j]]
                p,c,uv = zip(*corners[::side])
                m.face(list(p),list(c),'H.Slates',list(uv))
        m.box(a*side,0,h-.03,.145,2*b+.05,.182,trim)
        # A timber plate closes the strip between the projecting gutters
        # and the upper-storey panels, particularly visible when walking.
        m.box(side*(w/2+overhang/2-.045),0,h-.015,overhang+.052,d+.03,.112,'382f3f')
        # A dark soffit under both gable overhangs and short projecting
        # purlins, each tied into the truss.
        for s in (-1,1):
            yy = b*s
            top = h+crest(s)
            _ribbon((side*a,yy,h-.024),(0,yy,top+.012),.183,.17,trim)
            _ribbon((side*(a-.10),yy-s*.05,h-.231),(0,yy-s*.05,top-.406),
                    .18,.185,'393141')
            # In the ridge direction the arch at the wall is shallower
            # than the bargeboard. Seal the four rakes with inner rafters.
            truss_y = s*(d/2-.025)
            apex = h+crest(s*d/(2*b))
            m.face([(0,truss_y,h-.02),(side*(a-.078),truss_y,h-.02),
                    (0,truss_y,apex-.134)],'413a47')
            _ribbon((side*(a-.11),truss_y,h-.182),(0,truss_y,apex-.313),.159,.18,'3d3540')
            # Each square beam sits below the lowest slate covering its
            # full footprint, including the sharper end of a rising ridge.
            length = 1.08 if seed==4 and s>0 else .798
            low = min(crest(s*(1-(.198+length*.5)*i/(b*6))) for i in range(7))
            for j in range(1,6):
                t = j/6
                edge = t+.0715/a
                limit = (1-edge)*(low-.084*rise*edge)-.114
                z = min(crest(s*d/(2*b))*(1-t)-.297,limit)
                m.box(side*a*t,s*(b-.198),h+z,.143,length,.146,'49404a')
            m.face([(0,yy,top-.189),(side*a,yy,h-.158),
                    (side*a,yy-s*.535,h-.158),(0,yy-s*.535,h+crest(s*(1-.535/b))-.207)],'302e40')

    with m.transform(0,0,0,pi/2):
        for i in range(-7,7):
            u,v = i/7,(i+1)/7
            wood = m.rgb('977057') if seed==3 and i in range(-5,1) else rim*.89
            _ribbon((b*u,0,h+crest(u)+.073),(b*v,0,h+crest(v)+.073),.272,.316,wood,True)
        for sign in (-1,1):
            _ribbon((b*sign,0,h+crest(sign)+.073),((b+.29)*sign,0,h+crest(sign)+.22),.272,.316,rim,'end')
    if window:
        _dormer(w,d,h,rise,a,d*PROFILES[seed][3],tile,sun,seed)
    if sun:
        _bulbs((a,-b+.17,h-.094),(a,b-.17,h-.094),14,True)
        # Short pennants on the far rake, separate from the side bulbs.
        def cord(t):
            return np.array((a*(1-t)+.388,b-.087,h+t*crest(1)+.027))
        # The outer rake has a deep shadowed fascia behind the fabric.
        _ribbon((a*.94+.051,b+.10,h+.235),(.051,b+.10,h+crest(1)-.022),
                .28,.298,'342d41')
        m.rod(cord(.079),cord(.996),.02,'473442',6)
        for t in (.079,.516,.996):
            m.rod(cord(t),cord(t)-(.388,-.087,.027),.028,'563d43',6)
        for i in range(13):
            t = (i+1.484)/14.03
            x,y,z = cord(t)
            c = m.rgb(['db77a4','ffce86','d27393','d39ebc'][i%4])
            m.face([cord(t+.024),cord(t-.024),(x+.075,y-.207,z-.237)],
                   [c*.86,c*.98,c])
    elif lit == 'gable':
        for s in (-1,1):
            _bulbs((a*s,-b-.334,h+.01),(0,-b-.334,h+crest(-1)+.03),8)
            for f in (.04,.53):
                m.box(a*s*(1-f),-b-.19,h+f*crest(-1)+.015,.062,.334,.06,'52414a')
        m.box(0,-b-.19,h+crest(-1)+.03,.074,.334,.061,'52414a')

    # Masonry stack on the front slope, with a dark flue inset in the cap.
    if seed not in (2,4,9,10):
        return
    dx = {2:.24,4:-.226,9:-.241,10:-.216}[seed]
    dy = {2:-3.22,4:-.414*d}.get(seed,-.29*d)
    extra = {9:.498,10:.536}.get(seed,0.)
    with m.transform(dx,dy,h+rise):
        for i in range(4):
            with m.transform(0,0,0,i*pi/2):
                _panel(-.31,.31,-rise*.51,.69+extra,'493d46','65555a','Brick',-.31)
        m.box(0,0,.719+extra,.713,.713,.092,'614a45')
        m.box(0,0,.771+extra,.40,.40,.023,'282332')


def annex(x,y,angle):
    """Right-hand roof extending from the lower gable, with a rising bargeboard."""
    m.group('House %g %g'%(x,y))
    with m.transform(x,y,0,angle):
        r = 1.74
        for side in (-1,1):
            with m.transform(0,-side*1.872,0,0 if side==1 else pi):
                _panel(-r,r,-.07,2.11,'766f74','686779')
                for end in (-1,1):
                    m.box(end*r,-.033,1.058,.115,.138,2.176,'483d4b')
                m.box(0,-.045,2.076,3.59,.156,.145,'443a4b')
            for i,(u,v,h,k) in enumerate([(-1.97,.03,4.085,4.36),(.03,2.03,4.36,5.066)]):
                p = [(u,0,h),(v,0,k),(v,side*2.195,2.10),(u,side*2.195,2.10)]
                m.face(p,['5378af','597fb3','405f93','435b85'],'H.Slates',
                       [(i*.4,0),((i+1)*.4,0),((i+1)*.4,.6),(i*.4,.6)])
                if side>0:
                    _ribbon((u,0,h),(v,0,k),.26,.283,'4b3c44','end' if i else True)
            m.box(0,side*2.196,2.064,2*r+.55,.192,.164,'453441')
        for side in (-1,1):
            with m.transform(r*side,0,0,side*pi/2):
                h = 4.98 if side>0 else 4.118
                _panel(-1.87,1.87,-.09,2.126,'746a71','696576')
                m.face([(-1.87,0,2.126),(1.87,0,2.126),(0,0,h)],'655e72')
                m.box(0,-.044,2.076,3.8,.115,.165,'473b4b')
                _window(0,.546,.487,.718)
                for i in (-1,1):
                    _ribbon((i*2.209,-.19,2.083),(0,-.19,h+.038),.154,.184,'473a44')
    # The left end runs into the pale gable behind the eave. Keep the
    # outlet and the outer truss fixed while raking the front of the wing.
    for (label,_),(vertices,_,_,_) in m.groups.items():
        if label!=m.name:
            continue
        points = np.asarray(vertices)
        across = (points[:,1]-y)*sin(angle)+(points[:,0]-x)*cos(angle)
        setback = (2.03-across)[:,None]
        back = np.array([-sin(angle),cos(angle),0.])
        out = np.array([cos(angle),sin(angle),0.])
        rear = np.maximum(0.,(points-[x,y,0.])@back)
        vertices[:] = points+setback*(.852*back-.53*out)-rear[:,None]*[.695,.272,0.]


def house(x,y,z,w,d,eave,rise,angle,roof='blue',dormer=True,lit=False,seed=1):
    """Place a complete exterior. lit=True is the paired side string,
    lit='gable' puts the lights on the front bargeboards instead.
    """
    _materials()
    m.group('House %g %g' % (x, y),origin=(x,y,z),angle=angle,lit=lit,
            width=w,depth=d,eave=eave,seed=seed)
    with m.transform(x,y,z,angle):
        lower = PROFILES[seed][2] if seed in PROFILES else eave*.442
        _,b,crest = _profile(w,d,rise,seed)
        m.box(0,0,-.208,w-.32,d-.32,.12,'3d3542')
        if eave >= 3.2:
            m.box(0,0,lower,w+.178,d+.178,.107,'423948')
        for sign in (-1,1):
            with m.transform(0,-sign*d/2,0,0 if sign>0 else pi):
                end = {3:.88,5:-.30,8:-.87,10:-.403}.get(seed,0.) if sign<0 else 0.
                apex = min(rise+end,crest(-sign*d/(2*b))-.054)
                _wall(w,eave,lower,apex,True,sign>0,False,seed)
            with m.transform(sign*w/2,0,0,sign*pi/2):
                _wall(d,eave,lower,rise,False,sign>0,lit is True and sign>0,seed)
        _roof(w,d,eave,rise,roof,dormer,lit,seed)
    if seed in (2,3,4):
        # Sweep the ends of the two ridges over their rear trusses. The
        # dormers, side windows and lower gutters stay on the wall axes.
        for (label,_),(vertices,_,_,_) in m.groups.items():
            if label!=m.name:
                continue
            points = np.asarray(vertices)
            along = (points[:,1]-y)*cos(angle)-(points[:,0]-x)*sin(angle)
            high = np.maximum(0.,(points[:,2]-z-eave)/rise)
            along_axis = np.array([-sin(angle),cos(angle),0.])
            if seed==2:
                across = np.array([cos(angle),sin(angle),0.])
                reach = np.minimum(high/1.084,1.)*np.clip((along-d*.36)/(d*.14),0,1)
                lift = .35*across+1.46*along_axis+[0.,0.,.81]
            elif seed==3:
                # The light gable fans out to meet the lower blue roof.
                lift = np.array([cos(angle),sin(angle),0.])
                lateral = (points[:,0]-x)*cos(angle)+(points[:,1]-y)*sin(angle)
                reach = .251*np.maximum(lateral,0.)*np.clip(-along/(d*.33),0,1)
            else:
                reach = high*np.clip((along-d*.437)/(d*.063),0,1)
                lift = .482*along_axis
            vertices[:] = points+reach[:,None]*lift
