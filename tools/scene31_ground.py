"""Continuous turf, paths and foot shadows in world space, scene 31."""
import cv2
import numpy as np
from math import cos,sin,pi,tau
import scene31_mesh as m
import scene31_light as light
import scene31_turf as cover

# Concentrate texels along the paths without moving the material with the camera.
X = [-32,-13,-6,-3.52,3.52,6,13,32]
U = [0,760,1272,1708,3908,4344,4856,5616]
Y = [-5,4,16,22,42,62,90]
V = [0,360,2120,2568,3368,4168,5376]
shadows = np.zeros(tuple(n*25 for n in light.EXTENT),np.float32)
knolls = []
terraces = []


def tree_base(x,y):
    """Sample the irregular perimeter and lip of a raised planting bed."""
    ground = elevation(x,y)
    for u,v,rx,ry,profile in terraces:
        a,b = (x-u)/rx,(y-v)/ry
        if abs(a)>1.3 or abs(b)>1.3:
            continue
        t = np.arctan2(b,a)%tau*profile.shape[1]/tau
        i = int(t)
        k = profile[:,i]*(1.-t+i)+profile[:,(i+1)%profile.shape[1]]*(t-i)
        ground = max(ground,np.interp(np.hypot(a,b),k[::-1,0],k[::-1,1]))
    return ground


def elevation(x,y):
    z = 0.
    for u,v,h,a,b in knolls:
        k = ((x-u)/a)**2+((y-v)/b)**2
        z = max(z,h*(1.-min(1.,k))**1.65-.044)
    return z


def knoll(x,y,z,a,b):
    knolls.append((x,y,z,a,b))
    m.group('Rolling ground')
    count = 96
    prev = []
    for j in range(1,47):
        ring = []
        for i in range(count):
            t = i*tau/count
            px,py = x+a*cos(t)*j/46,y+b*sin(t)*j/46
            k = 1.+.11*cos(t)*sin(j*pi/46)+.043*cos(px*1.6)*sin(.82*py+px)
            c = (m.rgb('82b56b')+m.rgb('151c09')*sin(t*3+j*.132)*.5)*k
            point = (px,py,elevation(px,py) if j<43 else -.051)
            ring.append((point,c))
        for i in range(count):
            ends = [prev[i-1],prev[i]] if prev else [((x,y,elevation(x,y)),m.rgb('92bb72'))]
            p,color = zip(*(ends+[ring[i],ring[i-1]]))
            m.face(p,color,cover.COVER,np.asarray(p)[:,:2]/cover.PERIOD)
        prev = ring


def shade(x,y,w,d,depth=.25,angle=0):
    center = round((x+light.ORIGIN[0])*25),round((y+light.ORIGIN[1])*25)
    r = round(max(w,d)*12.5)+2
    a,b = center
    x0,y0 = max(0,a-r),max(0,b-r)
    part = shadows[y0:max(0,b+r),x0:max(0,a+r)]
    if part.size:
        tmp = np.zeros_like(part)
        cv2.ellipse(tmp,(a-x0,b-y0),(round(w*12.5),round(d*12.5)),angle*180/pi,0,360,depth,-1)
        np.maximum(part,tmp,out=part)


def footprint(x,y,w,d,a):
    c,s = cos(a),sin(a)
    pts = np.array([(x+i*w*c/2-j*d*s/2,y+i*w*s/2+j*d*c/2)
                    for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))])
    cv2.fillConvexPoly(shadows,np.int32((pts+light.ORIGIN)*25),.37)


def _understory(rng):
    """Straw and cut grass, grouped into small sprays with a dark lower lip."""
    n = 1536
    field = np.zeros((n,n),'f')
    for x,y in rng.uniform(0,n,(3800,2)):
        a = rng.uniform(0,tau)
        k = rng.uniform(.42,1.1)
        for angle,w,h in rng.uniform((-1.92,1.,6.),(1.92,3.,26.),(10,3)):
            u,v = cos(a+angle),sin(a+angle)
            px,py = x+u*w,y+v*w
            points = np.int32([(x,y),(px+.36*u*h-v*w,py+.36*v*h+u*w),
                               (px+u*h,py+v*h),(px+.68*u*h,py+.68*v*h)])
            cv2.fillConvexPoly(field,points-(1,2),-24*k)
            cv2.fillConvexPoly(field,points,rng.uniform(19,62)*k)
    return cv2.GaussianBlur(field,(3,3),.56)


def _gravel(rng):
    """A periodic micro-height field of cracked clay and loose angular chips."""
    n = 1536
    y,x = np.indices((n,n),dtype='f')
    def rough(scale):
        a = rng.standard_normal((scale,scale),dtype='f')
        return cv2.remap(a,x*(scale/n),y*(scale/n),cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP)

    u,v = x+3.6*rough(97)+1.4*rough(360),y+2.4*rough(92)+1.1*rough(330)
    h = 1.9*rough(79)+.86*rough(324)+.4*rough(699)
    for size,power in [(48,4.),(16,1.6)]:
        count = n//size
        jitter = rng.uniform(.09,.91,(count,count,2)).astype('f')
        xx = np.floor(u/size).astype('i')
        yy = np.floor(v/size).astype('i')
        near = np.full_like(x,1e6)
        far = near.copy()
        for i in range(-1,2):
            for j in range(-1,2):
                dx,dy = np.moveaxis(jitter[(yy+j)%count,(xx+i)%count],2,0)
                d = ((xx+i+dx)*size-u)**2+((yy+j+dy)*size-v)**2
                far = np.minimum(far,np.maximum(near,d))
                near = np.minimum(near,d)
        joints = np.sqrt(far)-np.sqrt(near)
        h -= power*np.exp(-joints*.39)*np.clip(.69+.53*rough(47),0,1)
    for x0,y0,r in rng.uniform((0,0,.68),(n,n,4.5),(16400,3)):
        pts = np.int32([(x0+r*cos(a),y0+.7*r*sin(a)) for a in
                        (0,1.4,2.3,3.4,5.1)])
        cv2.fillConvexPoly(h,pts,rng.uniform(1.,3.5)+float(h[int(y0),int(x0)]))
    h = cv2.GaussianBlur(h,(3,3),.64)
    relief = .9*h+6.5*(np.roll(h,-1,0)+np.roll(h,-1,1)-2*h)
    return np.clip(relief,-51,36)


def ground(sun,fringe):
    m.group('Paths')
    rng = np.random.default_rng(31004)
    # Remap one continuous noise field at several scales, with small marks
    # representing the grass understorey and grit visible in the foreground.
    field = rng.standard_normal((1024,1024),dtype='f')
    shadow = cv2.GaussianBlur(shadows,(0,0),5.2)*.68+cv2.GaussianBlur(shadows,(0,0),1.25)*.32
    tex = np.empty((V[-1],U[-1],3),'u1')
    xs = np.interp(np.arange(U[-1])+.5,U,X).astype('f')
    ys = np.interp(np.arange(V[-1])+.5,V,Y).astype('f')
    strokes = _understory(rng)
    gravel = _gravel(rng)
    for low in range(0,V[-1],256):
        x,y = np.meshgrid(xs,ys[low:low+256])

        def sample(scale, src=field):
            return cv2.remap(src,x*scale+91,y*scale+97,cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP)

        wash = sample(.85)
        spots = sample(2.7)
        crack = sample(9)
        dust = sample(33)
        grit = sample(101)
        noise = wash+.46*spots+.22*crack+.14*dust
        # Road curves around the back of the stalls. A second path crosses
        # it just before the first pair of fences.
        t = np.clip((y-9)*.12,0,1)
        offset = .48+.28*t+.16*np.sin(y*.43) + np.clip((y-24)*.12,0,1)*.71*np.cos(.22*y)
        width = 1.15 + 1.14*(1-t)+.11*np.sin(y*1.1)
        offset += .51*np.exp(-((y-10.84)/1.31)**2)
        offset -= .61*np.clip((y-13)*.17,0,1)*np.clip((40-y)*.16,0,1)
        offset -= .34*np.exp(-((y-17.58)/4.14)**2)
        width += .34*np.exp(-((y-10.16)/1.62)**2)
        center = np.abs(x-offset)-width + np.clip((y-52)*.4,0,20)+np.clip((2-y)*1.5,0,30)
        bend = np.exp(-((x-4.01)/1.39)**2-((y-11.43)/1.31)**2)
        center -= bend*.29
        cross = np.abs(y-(8.2+.071*x+.097*np.cos(x*1.6)))-1.64 + np.clip((np.abs(x)-26)*.48,0,60)
        cross -= .36*np.exp(-((x-2.75)/1.17)**2)
        square = np.maximum(np.abs(x)-5.9,np.abs(y-40.6)-3.36)
        spur = np.abs(x+.38+(y-50)*.34) - 1.15 + np.clip((46-y)*2,0,100)+np.clip((y-70)*.8,0,100)
        boundary = np.minimum.reduce((center,cross,square,spur))
        worn = np.clip(.53 - boundary*.67 + noise*.22 + .055*dust,0,1)
        worn *= worn*(3.-2.*worn)
        # The verge returns at the southern edge of the cross-track.
        edge = np.interp(x,[-7,-4,-2.23,-1.45,-.68,0,.89,2,4,7],
                         [6.35,6.95,7.97,8.03,7.67,7.57,7.24,6.32,6.54,6.99]).astype('f')
        verge = np.clip(.47+(edge+.092*wash+.053*spots-y)*1.79,0,1)*np.clip((9-abs(x))*.42,0,1)
        worn *= 1.-verge
        regrowth = np.clip((y-17.39)*.117,0,1)*np.clip((37-y)*.46,0,1)
        mix = worn*(1-regrowth*np.clip(.57+.117*spots+.09*wash+.042*crack,.14,.91))
        # A broken, grass-filled strip between the shallow wheel marks.
        lane = x-offset+.17*wash
        furrow = np.exp(-((np.abs(lane)-.63)/.21)**2)
        mix += .27*(1.-mix)*furrow*regrowth
        # A grassy tongue breaks up the trodden patch at the well. Its
        # outer edge continues up the bank in the adjoining trail mesh.
        tongue = np.clip(1.43-.46*abs(x+1.19+.14*spots)-.168*abs(y-43.29),0,1)
        mix *= 1.-tongue*np.clip(.898+.12*wash+.051*crack,.53,.96)
        reclaimed = np.exp(-((y-12.82-.23*x)/.35)**2)*np.exp(-((x-.71)/1.83)**2)
        mix *= 1.-reclaimed*np.clip(.41+.16*spots+.07*dust,.03,.68)
        lichen = np.clip(.24+.44*sample(1.85)+.28*crack+.09*dust,0,1)**1.7
        pebbles = cv2.remap(gravel,187*x+101,83*y+479,cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP)
        patches = cv2.remap(field,19*x+237,9*y+154,cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP)
        earthmarks = 3.45*wash+3.1*spots+4.2*crack+5.4*patches+1.4*dust+grit
        earthmarks += pebbles*np.clip(1.11+.29*spots,.46,1.53)
        earthmarks += 3.6*sample(196)
        turf = 8*noise+3*dust+2*grit+sample(134,strokes)*np.clip(.41+.33*spots,.05,.88)
        turf *= 1-.69*np.clip((y-13)*.147,0,1)
        shade = cv2.remap(shadow,(x+light.ORIGIN[0])*25,(y+light.ORIGIN[1])*25,cv2.INTER_LINEAR)
        cast = cv2.remap(sun,(x+light.ORIGIN[0])*light.SCALE,(y+light.ORIGIN[1])*light.SCALE,cv2.INTER_LINEAR)
        hillside = np.clip(np.maximum(np.abs(x)-23,np.abs(y-20)-21)*.06,0,1)
        moss = np.clip(sample(.69)*.36+.14,0,1)
        # Grazing light catches the broken edges of the stones at the turn.
        ridge = np.exp(-((x-2.03)/2.31)**2-((y-7.46-.577*x)/1.42)**2)
        flakes = np.maximum(pebbles-2.7,0.)+np.maximum(dust*.87+patches-.38,0.)*5.4
        sheen = np.clip((x-1)*.16,0,1)*np.clip((11.-y)*.51,0,1)+.39*bend
        for i in range(3):
            earth = ([140,113,106][i]+earthmarks+lichen*[-10,-2,-24][i]+moss*[-5,0,-8][i]
                     +sheen*([12,12,12][i]+flakes*.43)+ridge*([14,16,15][i]+flakes*.59))
            green = [137,196,102][i]+turf+moss*[-16,-11,4][i]+hillside*[-27,-37,12][i]
            green += regrowth*[4,2,9][i]
            color = green+(earth-green)*mix
            color *= (1-shade*[.79,.66,.31][i])*(1-cast*[.51,.39,.13][i])
            color += cast*[0,1,8][i]
            tex[low:low+256,:,i] = np.clip(color,0,255)
        fringe(x,y,tex[low:low+256])
    m.paint('Meadow and clay',tex)
    for i,(a,b) in enumerate(zip(X,X[1:])):
        for j,(c,d) in enumerate(zip(Y,Y[1:])):
            lo,hi = max(a,cover.LEFT),min(b,cover.RIGHT)
            bottom,top = max(c,cover.FRONT),min(d,cover.BACK)
            p = np.array([(lo,bottom,0),(hi,bottom,0),(hi,top,0),(lo,top,0)])
            uv = np.column_stack((np.interp(p[:,0],X,U),np.interp(p[:,1],Y,V)))
            m.face(p,'ffffff','Meadow and clay',uv/[U[-1],V[-1]])
    return tex


def rock_map():
    rng = np.random.default_rng(727)
    y,x = np.mgrid[:768,:768].astype('f')
    warp = cv2.resize(rng.standard_normal((25,28),dtype='f'),(768,768),interpolation=2)
    img = np.full(x.shape,184,'f')
    broad = cv2.resize(rng.standard_normal((6,7),dtype='f'),(768,768),interpolation=2)
    detail = cv2.resize(rng.standard_normal((138,172),dtype='f'),(768,768),interpolation=2)
    for cell,power in [(150,27),(76,18),(30,11),(12,6)]:
        u = x+warp*6.8+10*broad+detail*2.4
        v = y*.86+warp*11+detail*1.3
        # Broken stone joints with a lighter upper lip.
        near = np.full_like(x,1e6)
        far = near.copy()
        for i in range(-1,2):
            for j in range(-1,2):
                xx = np.floor(u/cell)+i
                yy = np.floor(v/cell)+j
                d = np.hypot((xx+.5+.38*np.sin(xx*38+yy*28))*cell-u,
                             (yy+.5+.34*np.cos(xx*19+yy*61))*cell-v)
                far = np.minimum(far,np.maximum(d,near))
                near = np.minimum(near,d)
        f = np.minimum((far-near)/cell,.33)
        img += power*(f*2.7-.58+np.clip(np.gradient(f,axis=1)*cell,-1.,1.)*.92)
    img += 8*warp+6*detail+9*broad+6*rng.standard_normal(x.shape,dtype='f')
    m.paint('Outcrop',np.repeat(img[:,:,None],3,axis=2))


def terrace(x,y,z,rx,ry,seed,base=-.35):
    """Level crown, broken rock faces on the slopes, inset grassy rim."""
    rng = np.random.default_rng(seed)
    n = 83
    m.group('Bluffs')
    angles = np.arange(n)*tau/n
    rad = rng.uniform(.966,1.037,n)
    last = []
    profile = np.zeros((6,n,2))
    terraces.append((x,y,rx,ry,profile))
    # Cumulative arc length keeps the rock grain the same size around an ellipse.
    outline = np.stack([rx*np.cos(angles),ry*np.sin(angles)],axis=1)
    arc = np.cumsum(np.linalg.norm(outline-np.roll(outline,1,axis=0),axis=1))
    arc *= round(arc[-1]/5.)/arc[-1]
    drop = np.zeros(n)
    for j,(level,size) in enumerate([(0,1.18),(.31,1.13),(.66,1.06),(.9,1.03),(.988,1.005),(1,1)]):
        line = []
        for i,t in enumerate(angles):
            r = rad[i]*size
            h = base+(z-base)*level
            if j in [1,2,3]:
                r += rng.uniform(-.019,.019)
                h += rng.uniform(-.048,.044)*(z-base)
            if seed==439:
                h -= max(0.,-sin(t))**6*(.41+.11*sin(6*t))*level
            profile[j,i] = r,h
            line.append((x+rx*cos(t)*r,y+ry*sin(t)*r,h))
        if j:
            old = drop
            drop = old + np.linalg.norm(np.asarray(line)-np.asarray(last),axis=1)/5.
            for i,t in enumerate(angles):
                pts = [last[i-1],last[i],line[i],line[i-1]]
                k = 1+.11*cos(t)+.055*sin(t*6)+.051*sin(t*13)
                if j==5:
                    m.face(pts,'ffffff',cover.COVER,np.asarray(pts)[:,:2]/cover.PERIOD)
                else:
                    u0,u1 = arc[i-1] if i else 0.,arc[i]
                    c = m.rgb('8096c3')*k
                    m.face(pts,[c*(.69+.075*j)]*2+[c*(.77+.075*j)]*2,'Outcrop',
                           [(u0,-old[i-1]),(u1,-old[i]),(u1,-drop[i]),(u0,-drop[i-1])])
        last = line
    cover.cap((x,y,z),last)


# Elevations of the track through the rock terraces. All slopes, ledges and
# trail banks are part of a single continuous mesh.
BENDS = [43,46,49,51,53,55,57,58,59,61,63,64]
CENTER = [-.37,-.93,-2.04,-2.98,-3.91,-4.15,-3.83,-3.81,-4.63,-5.24,-4.1,-3.14]
ELEV = [-.04,.35,1.14,1.32,2.03,3.37,3.83,4.18,4.99,6.5,7.805,7.805]


def hillside(meadow,sun):
    def smooth(t):
        f = np.clip(t,0,1)
        return f*f*(3-2*f)

    def field(x,y):
        center = np.interp(y,BENDS,CENTER)
        h = np.interp(y,BENDS,ELEV)
        dist = abs(x-center)
        edge = .25*np.sin(2.4*x)+.28*np.sin(y*1.1)+.36*np.sin(.83*y+x)+.12*np.cos(5.1*x+1.1*y)
        face = smooth((y-48.8+edge)/3.1)*smooth((x+2.67+edge)/1.93)
        face += smooth((y-47.3+edge*.41)/5.9)*smooth((5.-abs(x+.32))/3.9)*(1.-face)
        east = face*smooth((21-x+edge)/4.3)*3.83
        west = smooth((y-55.5+edge)/2.8)*smooth((x+18+edge)/4)*smooth((-3-x)/2.6)*3.75
        lower = smooth((y-45.18+edge*.73)/3.31)*smooth((x+7.45+edge*.36)/1.43)*smooth((1.12-x+.4*edge)/1.87)*1.18
        peak = 7.805*smooth((y-56.11+edge*.63)/3.82)*smooth((14.5-x+edge)/5)
        peak *= smooth((x+7.72+.24*edge)/2.84)
        ledges = np.maximum.reduce([east,west,lower,peak])
        blend = smooth((dist-.83-.16*edge)/1.1)
        h = (ledges*blend+h*(1-blend))*smooth((y-43)/2)*smooth((83.5-y+edge)/5.7)
        h += .211*np.sin(x*3.11-y*1.17)*np.cos(x*2.2+y*3.4)*blend*4*face*(1-face)
        h += (1.18-h)*smooth((2.39-abs(x+4.445))/.59)*smooth((2.39-abs(y-49.78))/.59)
        h *= smooth((np.hypot(x+3.01,y-45.097)-.86)/.55)
        for p in m.profiles.values():
            if p.get('seed') not in (3,5,7,8,9,10,11,13):
                continue
            ox,oy,oz = p['origin']
            a = p['angle']
            u = abs((x-ox)*cos(a)+(y-oy)*sin(a))-p['width']*.5
            v = abs((y-oy)*cos(a)-(x-ox)*sin(a))-p['depth']*.5
            pad = .91 if p['seed']==13 else 1.46
            h += (oz-h)*smooth((pad-np.maximum(u,v))/(pad-.33))
        # The tree occupies the shoulder between the blue cottage and the
        # track. Continue the ledge under the roots and blend into the bank.
        h += (3.75-h)*smooth((1.23-np.hypot(x+5.71,y-57.41))/.76)
        # A narrow shoulder carries the path railing and the lamp string
        # below the mill's plinth, which remains level around its base.
        shelf = smooth((y-56.54+.34*edge)/1.81)*smooth((x+5.31+edge*.17)/1.76)
        shelf *= smooth((1.85-x)/1.01)*smooth((63.85-y)/2.19)
        h += (6.911-h)*shelf
        h += (7.805-h)*smooth((4.29-np.hypot(x-1.21,y-64.18))/.86)
        h += (7.805-h)*smooth((1.01-np.hypot(x-2.68,y-60.46))/.51)
        # Round the grassy toe of the rock at the entrance to the lane.
        bank = smooth((2.05-np.hypot((x+.24)*.78,y-47.66))/1.63)
        h += bank*(.356-h)*smooth((1.31-h)/.86)
        h *= 1.-smooth((2.26-abs(x-1.96))/.42)*smooth((2.01-abs(y-46.14))/.34)
        # Bury the skirt under the turf rather than stacking two flat faces.
        return h-.074*smooth(1-h/.16),dist

    m.group('Hill trail')
    rng = np.random.default_rng(11)
    rows,cols = 180,144
    ys,xs = np.meshgrid(np.linspace(43,85,rows+1),np.linspace(-19,22,cols+1),indexing='ij')
    zs,_ = field(xs,ys)
    h,w = 1920,1536
    y,x = np.meshgrid(43+(np.arange(h,dtype='f')+.5)*42/h,
                      -19+(np.arange(w,dtype='f')+.5)*41/w,indexing='ij')
    z,d = field(x,y)
    dy,dx = np.gradient(z)
    grade = np.hypot(dx,dy)*37
    rock = smooth((grade-.18)*3.2)
    path = smooth((1.01-d+.11*np.cos(y*2))*2.3)*smooth((55-y)*.31)
    road = smooth((1.17-d)*3)*smooth((64-y)*1.5)
    verge = smooth((48.76-y+.26*np.sin(4*x+y))/2.96)
    road *= 1.-.81*verge
    stone = cv2.imdecode(np.frombuffer(m.paints['Outcrop'][0],dtype='u1'),cv2.IMREAD_GRAYSCALE)
    # Blend three world projections on steep faces, including the reverse slopes.
    def face_grain(u,v):
        return cv2.remap(stone,(u*132).astype('f'),(v*132).astype('f'),
                         cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101).astype('f')
    nx,ny = (dx*(w/41))**4,(dy*(h/42))**4
    tex = (face_grain(x,y)+nx*face_grain(y,z)+ny*face_grain(x,z))/(1.+nx+ny)
    grain = cv2.resize(rng.standard_normal((114,93),dtype='f'),(w,h),interpolation=2)
    shade = .95-.22*np.clip(dx*18,-.49,.57)-.046*np.cos(y*1.4)+.032*grain
    noise = 7*grain+6*rng.standard_normal((h,w),dtype='f')
    shade -= .37*np.exp(-((np.hypot(x-1.21,y-64.18)-3)/.64)**2)
    # Read each footprint from its local frame so moved houses carry their
    # ambient shadow with them, even along the inclined edges of the bank.
    prints = [(-4.445,49.78,1.67,1.67,.04)]
    for p in m.profiles.values():
        if 'depth' in p and p['origin'][2]>0:
            prints.append((*p['origin'][:2],p['width']*.5+.11,p['depth']*.5+.11,p['angle']))
    for a,b,l,r,t in prints:
        u = ((x-a)*cos(t)+(y-b)*sin(t))/l
        v = ((y-b)*cos(t)-(x-a)*sin(t))/r
        shade -= .38*smooth((1.24-np.maximum(abs(u),abs(v)))*4.5)
    for a,b in [(.66,58.36),(-.05,52.43),(.58,52.43),(1.24,52.43),(1.67,52.43),
                (-1.56,59.52),(2.68,60.46),(-5.71,57.41)]:
        shade -= .29*np.exp(-((x-a+.08)**2+(y-b+.09)**2)*8)
    # Both meshes use the same clay and the same contact shadows where
    # the sloping track crosses the flat ground. The texture density of
    # the meadow varies along X and Y, hence the piecewise UV remap.
    pixels = cv2.remap(meadow, np.interp(x,X,U).astype('f')-.5, np.interp(y,Y,V).astype('f')-.5,
                       cv2.INTER_LINEAR)
    points = np.stack([x,y,z],axis=2).reshape(-1,3).astype('f')
    contact = light.shadow_amount(points,sun,light.SUN).reshape(h,w)
    contact = cv2.GaussianBlur(contact,(0,0),2.8)
    slope = smooth((z-.14)/.32)
    for k in range(3):
        grass = noise+[125,186,86][k]
        grass += ([71,114,92][k]+noise-grass)*smooth((y-54+grain*.81)*.15)
        trail = grass + ([133,111,93][k]-grass+noise)*path
        stoneface = tex*[.50,.575,.735][k]
        skirt = np.clip((.29+.12*grain-np.abs(z-3.73))/.41,0,1)
        stoneface += ([97,142,97][k]-stoneface)*skirt*.62
        trail += (stoneface*1.07-trail)*smooth((y-51+grain*.34)*.16)
        pasture = smooth((53.-y)*.41)*smooth((4.36-abs(x+1.91))*.68)
        pasture *= smooth((1.57+.073*grain-z)/.57)*smooth((.68-grade)/.42)
        grass += pasture*([21,11,-8][k]+4*grain)
        base = grass+(stoneface-grass)*rock*(1.-pasture*.83)
        color = (base+(trail-base)*road)*shade*(1.-contact*[.32,.25,.09][k])
        color += ([94,133,163][k]-color)*np.clip((y-39.)*.008,0,.37)
        pixels[:,:,k] = np.clip(pixels[:,:,k]*(1-slope)+color*slope,0,255)
    m.paint('Headland',pixels)
    for j in range(rows):
        for i in range(cols):
            ids = [(j,i),(j,i+1),(j+1,i+1),(j+1,i)]
            if max(zs[k] for k in ids)<0:
                continue
            m.face([(xs[k],ys[k],zs[k]) for k in ids],'ffffff','Headland',
                   [(col/cols,row/rows) for row,col in ids])
    for run in [[(-.36,48.32),(-1.21,48.84),(-2.04,49.38)],
                [(-4.18,52.49),(-5.15,53.21)]]:
        prev = None
        for x0,y0 in run:
            z0 = float(field(x0,y0)[0])
            m.rod((x0,y0,z0-.18),(x0,y0,z0+.62),.065,'53404a',6)
            if prev:
                for a in [.24,.48]:
                    m.rod((*prev[:2],prev[2]+a),(x0,y0,z0+a),.046,'62493f',6)
            prev = x0,y0,z0
    for a,b,y0,z0 in [(-3.67,-1.92,60.11,6.91),(2.88,7.48,60.8,7.805)]:
        for k in range(6):
            x0 = a+(b-a)*k/5
            m.rod((x0,y0,z0-.37),(x0,y0,z0+.505),.044,'434052',6)
        for dz in (.205,.445):
            m.rod((a,y0,z0+dz),(b,y0,z0+dz),.033,'48475a',6)
