"""Build terrace 22. Run with Python (numpy, opencv) then Blender -b -P tools/terrace_blend.py.
Coordinates in tile units: X right, Y towards river, Z up. Procedural maps only.
"""
from pathlib import Path
from math import pi, tau, atan, degrees, cos, sin, exp, sqrt
from random import Random
import math
import struct
import json
import numpy as np
import cv2

root = Path(__file__).resolve().parents[1]
out = root / 'models'
rng = Random(411)
noise = np.random.default_rng(22)
eye, focal, edge = .79, 1415., 6.4
ground = -43.
doc = dict(asset=dict(version='2.0', generator='Terrace'), scene=0, scenes=[dict(name='22', nodes=[])],
           nodes=[], meshes=[], accessors=[], bufferViews=[], materials=[], textures=[], images=[],
           extensionsUsed=['KHR_materials_unlit'])
binary = bytearray()
materials = {}
batches = {}
group = 'Quay'


def view(blob):
    doc['bufferViews'].append(dict(buffer=0, byteOffset=len(binary), byteLength=len(blob)))
    binary.extend(blob)
    binary.extend(bytes(-len(binary) % 4))
    return len(doc['bufferViews'])-1


def rgb(c):
    if isinstance(c, str):
        return np.array(list(bytes.fromhex(c)), dtype=float)
    return np.asarray(c, dtype=float)


def paint(name, texture=None, opacity=1., png=False):
    pbr = dict(baseColorFactor=[1, 1, 1, opacity], metallicFactor=0., roughnessFactor=1.)
    if texture is not None:
        pixels = np.clip(texture, 0, 255).astype('uint8')
        data = cv2.imencode('.png' if png else '.jpg', (cv2.cvtColor(pixels,cv2.COLOR_RGBA2BGRA)
                             if pixels.shape[-1]==4 else pixels[:, :, ::-1]),
                            [cv2.IMWRITE_PNG_COMPRESSION, 6] if png else [cv2.IMWRITE_JPEG_QUALITY, 96])[1]
        idx = len(doc['images'])
        doc['images'].append(dict(bufferView=view(data.tobytes()), name=name,
                                  mimeType='image/png' if png else 'image/jpeg'))
        doc['textures'].append(dict(source=idx))
        pbr['baseColorTexture'] = dict(index=idx)
    materials[name] = len(doc['materials'])
    doc['materials'].append(dict(name=name, doubleSided=True, pbrMetallicRoughness=pbr,
                                 alphaMode='BLEND' if opacity < 1 else 'OPAQUE',
                                 extensions=dict(KHR_materials_unlit={})))


def accessor(data, kind, tp):
    a = np.asarray(data, {5126:'<f4', 5125:'<u4', 5123:'<u2'}[tp])
    item = dict(bufferView=view(a.tobytes()), componentType=tp, type=kind, count=len(a))
    if kind == 'VEC3':
        item.update(min=a.min(0).tolist(), max=a.max(0).tolist())
    if kind == 'VEC4':
        item.update(normalized=True)
    doc['accessors'].append(item)
    return len(doc['accessors'])-1


def finish():
    for (name, mat), (verts, colors, uv, index) in batches.items():
        xyz = np.asarray(verts)[:, [0, 2, 1]] * (1, 1, -1)
        c = np.clip(np.asarray(colors)/255., 0, 1)
        c = np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
        attr = dict(POSITION=accessor(xyz, 'VEC3', 5126),
                    COLOR_0=accessor(np.rint(np.c_[c, np.ones(len(c))]*65535), 'VEC4', 5123))
        if uv:
            attr['TEXCOORD_0'] = accessor(uv, 'VEC2', 5126)
        prim = dict(attributes=attr, indices=accessor(index, 'SCALAR', 5125), material=materials[mat])
        doc['scenes'][0]['nodes'].append(len(doc['nodes']))
        doc['nodes'].append(dict(name=name+' '+mat, mesh=len(doc['meshes'])))
        doc['meshes'].append(dict(primitives=[prim]))
    doc['buffers'] = [dict(byteLength=len(binary))]
    head = json.dumps(doc, separators=(',', ':')).encode()
    head += b' '*(-len(head) % 4)
    with (out/'22.glb').open('wb') as f:
        f.write(struct.pack('<4sIIII', b'glTF', 2, len(head)+len(binary)+28, len(head), 0x4e4f534a))
        f.write(head)
        f.write(struct.pack('<II', len(binary), 0x004e4942))
        f.write(binary)
    camera = dict(position=[0, eye, 0], quaternion=[0, 0, 0, 1],
                  fov=degrees(2*atan(540/focal)), shift=[0, 0])
    (out/'22.json').write_text(json.dumps(dict(camera=camera), indent=2)+'\n', encoding='utf8')
    print(len(doc['meshes']), 'meshes', len(binary), 'bytes')


def face(points, color, mat='Paint', uv=None):
    verts, cs, coords, idx = batches.setdefault((group, mat), ([], [], [], []))
    start = len(verts)
    verts.extend(points)
    cs.extend([rgb(c) for c in color] if isinstance(color, list) else [rgb(color)]*len(points))
    if uv is not None:
        coords.extend(uv)
    for i in range(1, len(points)-1):
        idx.extend((start, start+i, start+i+1))


def box(x, y, z, w, d, h, col, top=None, side=None):
    c = rgb(col)
    a, b, l, r = x-w/2, x+w/2, y-d/2, y+d/2
    z1, z2 = z-h/2, z+h/2
    base = [(a,l,z1), (b,l,z1), (b,r,z1), (a,r,z1)]
    cap = [(p,q,z2) for p,q,_ in base]
    face(cap, top if top is not None else c*1.13)
    face(base[::-1], c*.7)
    for i,k in enumerate((1,1.1,.9,.76)):
        j = (i+1)%4
        col = rgb(side) if i==1 and side is not None else c*k
        face([base[i],base[j],cap[j],cap[i]], [col*.89,col*.89,col,col])


def rod(p, q, radius, color, n=8, taper=1):
    p, q = np.array(p), np.array(q)
    v = (q-p)/np.linalg.norm(q-p)
    a = np.cross(v, (1,0,0) if abs(v[0]) < .8 else (0,1,0))
    a /= np.linalg.norm(a)
    b = np.cross(v,a)
    ring = [radius*(a*cos(i*tau/n)+b*sin(i*tau/n)) for i in range(n)]
    face([q+r*taper for r in ring], rgb(color)*1.18)
    for i,r in enumerate(ring):
        s = ring[i-1]
        face([p+s,p+r,q+r*taper,q+s*taper], rgb(color)*(.92+.22*cos(i*tau/n)))


def field(h, w, rows, cols):
    base = noise.normal(size=(rows,cols)).astype('float32')
    return cv2.resize(base, (w,h), interpolation=cv2.INTER_CUBIC)


def sky():
    global group
    group = 'Sky'
    h, w = 1024, 6144
    u = (np.arange(w, dtype='f')/w-.5)*tau
    alt = np.linspace(.78,-.32,h,dtype='f')[:,None]
    hot = np.exp(-((u-.83)/.75)**2)
    cool = np.clip((alt+.02)*2.9,0,1)
    bands = sum(field(h,w,23*2**i,32*2**i)*.56**i for i in range(7))
    wisps=sum(field(h,w,41*2**i,48*2**i)*.6**i for i in range(6))
    banks = .7*bands+.79*wisps + .58*np.sin(alt*48-8*u+1) + .34*np.cos(u*14+alt*58)
    clouds = np.clip((banks+.25 + .7*np.cos(u*5-2+alt*6) - alt*2)*.78,0,1)
    clouds *= np.exp(-((alt-.166-.065*np.sin(u*4))/.143)**2)
    clouds *= 1-.77*np.exp(-((u+.26)/.28)**2-((alt-.2)/.09)**2)
    clouds += .31*np.exp(-((alt-.1-.105*u)/.064)**2)*np.clip(wisps+.57,0,1)
    clouds = np.clip(clouds,0,1)
    img = np.empty((h,w,3),'f')
    for k in range(3):
        upper = [92,206,246][k]+hot*[86,20,5][k]
        value = (1-cool)*[255,236,250][k]+cool*upper
        value += np.clip(alt-.4,0,.4)*[-110,-145,-12][k]
        value += hot*np.exp(-((alt-.11)/.18)**2)*[30,17,1][k]
        tint = [238,221,247][k] + np.clip(banks-.85,-1,1)*[12,23,7][k]
        value += clouds*(tint-value)*.95 + [8,3,0][k] * np.exp(-((u-.55)/.34)**2-((alt-.13)/.12)**2)
        value += np.exp(-((u-.46)/.358)**2-((alt-.18)/.135)**2)*[20,1,2][k]
        value += np.exp(-((u+.29)/.4)**2-((alt-.19)/.08)**2)*[-7,5,6][k]
        value += np.exp(-((u-.06)/.15)**2-((alt-.28)/.07)**2)*[-10,14,9][k]
        value += [7,1,0][k]*np.exp(-((u+.4)/.2)**2-((alt-.11)/.1)**2)
        value += [11,5,1][k]*np.exp(-((u-.56)/.2)**2-((alt-.12)/.08)**2)
        value += bands*np.clip(alt*6,0,1)*[3,2,1][k]
        dist = (u-1.262)**2+(alt-.075)**2
        img[:,:,k] = value*.979 + np.exp(-dist/.018)*[65,34,5][k]+np.exp(-dist/.0005)*100
    # Broken cumulus against the higher cirrus. Wrap the banks on the
    # sky cylinder so their shape stays fixed when walking along the rail.
    detail = .6*wisps+.5*bands
    def bank(az,el,rx,ry,slope,color,density):
        dx=u-az
        hgt=alt-el-slope*dx
        depth=1.45-(dx/rx)**2-(hgt/ry)**2+.42*detail
        alpha=np.clip(depth,0,1)*density
        for j in range(3):
            tint=color[j]+np.clip(detail,-1,1)*[6,9,3][j]
            img[:,:,j] += (tint-img[:,:,j])*alpha
    bank(.148,.265,.186,.082,-.075,[123,236,252],.82)
    bank(.30,.26,.143,.027,.24,[236,219,245],.87)
    bank(.50,.229,.189,.079,.18,[255,249,247],.7)
    bank(-.255,.187,.108,.04,.29,[249,233,252],.55)
    bank(-.408,.16,.074,.033,-.12,[240,226,249],.7)
    bank(-.315,.119,.138,.026,-.16,[217,230,251],.83)
    bank(.276,.21,.085,.017,.04,[255,247,250],.84)
    bank(.38,.245,.103,.011,.18,[229,216,242],.86)
    bank(.16,.29,.1,.013,-.15,[184,206,231],.77)
    bank(.146,.239,.083,.009,.16,[238,225,245],.74)
    bank(.49,.19,.138,.052,-.06,[253,249,246],.93)
    bank(.036,.343,.284,.079,-.04,[128,214,247],.84)
    from terrace_glass import sky_light
    img += sky_light(u, alt)
    # High cloud fragments gather along the edge of warm air over the bay.
    rim = (.62*wisps+.54*bands) * np.exp(-((alt-.21-.075*np.sin(6*u))/.088)**2)
    weight = np.exp(-((u-.31)/.254)**2)+.72*np.exp(-((u+.37)/.2)**2)
    img += (np.clip(rim,-1.6,1.8)*weight)[:,:,None]*np.array([10.,7.5,2.1])
    bank(.217,.232,.031,.012,-.14,[255,238,250],.58)
    bank(.294,.291,.048,.008,-.29,[251,223,245],.72)
    bank(.368,.252,.031,.018,.33,[247,226,251],.78)
    bank(.169,.226,.067,.006,.11,[239,218,250],.63)
    bank(-.261,.204,.052,.015,-.31,[246,240,253],.51)
    for i in range(120):
        t = i/120
        img[:,i] = img[:,i]*t+img[:,-1]*(1-t)
    paint('Cirrus',img)
    for i in range(192):
        a,b = (i/192-.5)*tau, ((i+1)/192-.5)*tau
        def pos(t,z):
            return (1400*sin(t),1400*cos(t),z*1400)
        face([pos(a,-.32),pos(b,-.32),pos(b,.78),pos(a,.78)], 'ffffff','Cirrus',
             [(i/192,1-.0006),((i+1)/192,1-.0006),((i+1)/192,.0006),(i/192,.0006)])
        face([pos(a,.78),pos(b,.78),(0,0,1580)],'ffffff','Cirrus',
             [(i/192,.001),((i+1)/192,.001),(.5,.001)])


def pavement():
    global group
    group = 'Deck'
    w = 3072
    h = 2304
    x = np.linspace(-9,9,w,dtype='f')[None,:]
    y = np.linspace(6.5,-7,h,dtype='f')[:,None]
    grain = sum(field(h,w,18*2**i,24*2**i)*.72**i for i in range(7))
    seam = np.minimum(abs(x-np.floor(x)-.5),abs(y+.035-np.round(y+.035)))
    grout = np.exp(-(seam/.0035)**2)
    shade = np.zeros_like(grain)
    for side in [-1,1]:
        for row in [-4.55,4.7]:
            # Low afternoon sun. Contact shadows are attached to the paving.
            west=side<0 and row>0
            dx,dy=x-side*(7.02 if west else 6.68),y-row+(.28 if west else 0)
            shade += .84*np.exp(-((dx+.76)/(1.88 if west else 1.54))**6-((dy+.39)/.46)**2)
            shade += .78*np.exp(-(dx/(1.32 if west else .96))**8-(dy/.21)**2)
            shade += .32*np.exp(-((dx+side*0.02)/2.3)**8-((dy-.98)/.81)**4)
    shade += .42*np.exp(-((y+6.1)/1.62)**4-(x/4.7)**8)
    shade += .25*np.exp(-((y-6.34)/.06)**2)
    shade += .09*np.exp(-((abs(x)-8.86)/.1)**2)
    img=np.empty((h,w,3),'f')
    for k in range(3):
        img[:,:,k] = [228,162,134][k]+grain*2.25+5*np.sin(x*.25+y*.39) - grout*[55,63,39][k]-shade*[127,106,53][k]
    paint('Travertine',img)
    face([(-9,-7,0),(9,-7,0),(9,6.5,0),(-9,6.5,0)],'ffffff','Travertine',[(0,1),(1,1),(1,0),(0,0)])
    box(0,-.25,-.195,18,13.5,.38,'a57266')
    box(0,-.25,-.425,18.15,13.65,.12,'b88776','f3c294')
    for i in range(14):
        z = -1.99-3*i
        box(0,-.25,z,17.65,13.18,2.965,'816c96','ecc397','f1aa8c')
        box(0,-.25,z-1.45,17.83,13.3,.14,'c89383','ffc69a')
    for x in np.arange(-8.6,8.7,1.075):
        for y in [-6.86,6.36]:
            box(x,y,-21.65,.055,.075,42.4,'d9a48a')
    for y in np.arange(-6.6,6.4,1.1):
        for x in [-8.83,8.83]:
            box(x,y,-21.65,.065,.065,42.4,'d9a48a')

def glazing():
    # Repeatable curtain walls with individually tinted panes, reveals and spandrels.
    h = w = 768
    for name, cols, rows in [('Grid',12,15),('Stripe',8,16),('Fin',16,8),('Tint',9,9),('Mirror',7,7),('Copper',10,16)]:
        u = np.arange(w,dtype='f')[None,:]*cols/w
        v = np.arange(h,dtype='f')[:,None]*rows/h
        x,y = u%1, v%1
        panes = cv2.resize(noise.uniform(-1,1,(rows,cols)).astype('f'),(w,h),interpolation=0)
        ripple = field(h,w,12,4)*.013 + field(h,w,5,10)*.019
        m = .975 + ripple + .029*panes
        if name=='Grid':
            m += .045*y
            m -= .35*((x<.075)|(y<.109))
            m += .13*((x>.95)|(y>.93))
        elif name=='Stripe':
            m -= .22*(y<.29)+.12*(x<.047)
            m += .14*(y>.87)+y*.054
        elif name=='Fin':
            m -= .24*(x<.37)+.045*(y<.05)
            m += .18*(x>.86)
        elif name=='Tint':
            m -= .11*(x<.05)+.068*(y<.06)
        elif name=='Mirror':
            m = 1.035+.42*ripple+.012*panes-.14*(x<.046)-.057*(y<.021)
        else:
            m += .075*np.cos((u-v*.51)*tau)+.052*np.cos((v+.25*u)*tau)
        mapped = np.stack([m,m,m],axis=-1)*240
        if name=='Grid':
            mapped += ((x<.075)|(y<.109))[:,:,None]*np.array([13.,0.,7.])
        paint(name,mapped)


def block(x,y,w,d,top,front,side,style='Tint',pitch=2.6,roof=True):
    # Build complete facades with UVs in local metres, including the return walls.
    base = [(x-w/2,y),(x+w/2,y),(x+w/2,y+d),(x-w/2,y+d)]
    floor = ground-.4
    cap = [(u,v,top) for u,v in base]
    haze = rgb('b398c3') if y>190 else rgb('856b99')
    for i, tint in enumerate([front,side,rgb(front)*.87,rgb(front)*.75]):
        j = (i+1)%4
        a,b = base[i], base[j]
        c = rgb(tint)
        low = c*.44+haze*.56
        if style=='Grid' and y<125:
            low = c*.9+rgb('819ae2')*.1
        cols,rows = {'Grid':(12,15),'Stripe':(8,16),'Fin':(16,8),'Tint':(9,9),
                     'Mirror':(7,7),'Copper':(10,16)}[style]
        repeat = max(2,round((d if i%2 else w)/pitch))/cols
        def glass(z):
            t = (z-floor)/(top-floor)
            base = low*(1-t)+c*t
            if y>105:
                t0 = .48+.14*sin(x*.22)
                glow = exp(-((t-t0)/.115)**2)
                base += glow*rgb('131329')
                if style=='Mirror' and front in ('fff0ce','fff4d6','ffeec8'):
                    base = (rgb('ffe6d7') + rgb('030a0e')*t
                            - (t<.67)*rgb('354f49')*(.72+.24*cos(19*t)))
                    if x>100:
                        base -= rgb('0c0a15')
                if abs(x)>45 and x>0:
                    base += rgb('1d0c0b')*(.4+.4*t)
            return base
        levels = [(floor+(top-floor)*f,glass(floor+(top-floor)*f)) for f in
                  ([0,.21,.36,.48,.63,.79,.93,1] if group=='Harbor skyline' else [0,.48,1])]
        for (z0,c0),(z1,c1) in zip(levels,levels[1:]):
            v0,v1 = ((top-z)/(pitch*.87*rows) for z in [z0,z1])
            face([(*a,z0),(*b,z0),(*b,z1),(*a,z1)],
                 [c0*.95,c0*1.025,c1*1.055,c1*.965],style,
                 [(0,v0),(repeat,v0),(repeat,v1),(0,v1)])
    face(cap, rgb(side)*1.12)
    if roof:
        box(x, y+d*.5,top+.52,w*.56,d*.69,1.04,rgb(front)*.91,rgb(side)*1.03)
        box(x-w*.15,y+d*.55,top+1.3,w*.09,d*.22,.53,rgb(front)*.8)


def city():
    global group
    glazing()
    group='Outer city'
    palette=['a395c3','cc9dba','7a76ad','9584b7','b395c6','8378b3','8075a9']
    styles=['Stripe','Fin','Tint','Mirror','Grid']
    for r,n in [(790,132),(635,110),(460,83),(310,63),(173,39),(97,22)]:
        for i in range(n):
            a=(i+.26)*tau/n
            dist=r+rng.uniform(-8,8)
            x,y=sin(a)*dist,cos(a)*dist
            if abs(a-pi)>pi-1.03 and (r<600 or x<0):
                continue
            if r<300 and y>0 and abs(x)<115:
                continue
            w,d=rng.uniform(16,29),rng.uniform(12,24)
            h=rng.uniform(-15,23) if r>550 else rng.uniform(-19,49)
            if -1.49<math.atan2(x,y)<-.77:
                h=min(h,-11.5+1.7*math.cos(a*23))
            if .775<math.atan2(x,y)<1.54:
                h=min(h,(-22 if r<300 else -6)+3*sin(a*80))
            # Reserve the full canal width, including at the city limits.
            if y+d>111 and y<271 and abs(x)>220:
                y=106-d-(r%11) if y<183 else 274+(i%9)*12.4
            block(x,y,w,d,h,rng.choice(palette),rng.choice(['f3afad','ffd7b3','a98caf']),
                  rng.choice(styles),rng.uniform(2,4.6))
    from terrace_glass import GlassAtlas
    atlas=GlassAtlas()
    group='Harbor skyline'

    def xyz(px,py,depth):
        return ((px-960)*depth/focal,depth,eye+(540-py)*depth/focal)

    def stops(s):
        return [(float(t),c) for t,c in zip(*[iter(s.split())]*2)]

    def wall(a,b,style,profile,pitch=12,detail=2.5):
        px=[960+focal*p[0]/p[1] for p in (a,b)]
        depth=(a[1]+b[1])*.5
        top=540-focal*((a[2]+b[2])*.5-eye)/depth
        foot=540+focal*(eye-ground)/depth
        uv=atlas.pane(abs(px[1]-px[0]),top,foot,style,stops(profile),pitch,detail)
        face([(*a[:2],ground),(*b[:2],ground),b,a],'ffffff',atlas.name,
             [uv(0,1),uv(1,1),uv(1,0),uv(0,0)])

    def shell(cap,skip,base='726490',roof='e6adc1'):
        for i,a in enumerate(cap):
            if i in skip:
                continue
            b=cap[(i+1)%len(cap)]
            w=max(1.0,math.dist(a[:2],b[:2])/19)
            h=(a[2]-ground)/23
            face([(*a[:2],ground),(*b[:2],ground),b,a],
                 ['9786b8','827caa',base,base],'Grid',[(0,h),(w,h),(w,0),(0,0)])
        if roof:
            face(cap,roof)

    def tower(lo,hi,py,d,kind,profile,pitch=12,corner=None,detail=2.5):
        # Two visible walls meet at the nearest vertical edge. The other
        # two edges recede to give a true return when looking down the quay.
        if corner:
            mid,da,dc,style,light,step=corner
            b=xyz(mid,py,d)
            a=(*xyz(lo,py,d+da)[:2],b[2])
            c=(*xyz(hi,py,d+dc)[:2],b[2])
            back=(a[0]+c[0]-b[0],a[1]+c[1]-b[1],b[2])
            wall(a,b,kind,profile,pitch,detail)
            wall(b,c,style,light,step,detail)
            shell([a,b,c,back],{0,1})
        else:
            a,b=xyz(lo,py,d),xyz(hi,py,d)
            dep=min(16,(b[0]-a[0])*.79)
            if lo>=1800 and py>520:
                dep=1.7
            wall(a,b,kind,profile,pitch,detail)
            if d>505 and py>440:
                # Scattered light fills narrow return walls in the far haze.
                shell([a,b,(b[0],d+dep,b[2]),(a[0],d+dep,a[2])],{0},'f4c6c0')
            else:
                shell([a,b,(b[0],d+dep,b[2]),(a[0],d+dep,a[2])],{0})

    # Adjust the western block depths while preserving their individual
    # facade UVs, the relative roof angles and the overlaps in the skyline.
    from terrace_west import west_bank
    group='West offices'
    west_bank(atlas,xyz,shell,face,box,block,ground)
    group='Harbor skyline'
    tower(264,424,401,102,'violet','395 856eab 466 8673ac 590 8966a7 700 8f6cb5 870 735793',16.4,
          (407,2,6,'shadow','404 8d6a9a 670 9472aa',12))
    for i in range(2):
        x,y,z=xyz(327+i*41,399,103)
        box(x,y+2,z+.19,2.81,3.9,1.22,'7765a4','ab80a3')

    # The spire tapers with a folded blue face and a separate sun-facing facet.
    group='Spire'
    a,b,c=xyz(1058,140,531),xyz(1125,127,515),xyz(1171,141,536)
    aa,bb,cc=xyz(1074,660,531),xyz(1165,660,515),xyz(1158,660,536)
    for left,right,lowleft,lowright,style,profile in [
        (a,b,aa,bb,'summit','130 a37597 166 b687a6 198 996d9f 236 695392 288 625392 344 6b599d 560 8272a6'),
        (b,c,bb,cc,'sun','130 e1bdbe 226 c4a8b7 289 a493ab 345 9085aa 551 7c7497')]:
        uv=atlas.pane(68,134,660,style,stops(profile),detail=3)
        face([(*lowleft[:2],ground),(*lowright[:2],ground),right,left],
             'ffffff','Solar glass' if style=='sun' else atlas.name,[uv(0,1),uv(1,1),uv(1,0),uv(0,0)])
    back=(56,553,144)
    face([a,b,c,back],'d59fb2')
    for start,end,e,f in [(c,back,cc,back),(back,a,back,aa)]:
        face([(*e[:2],ground),(*f[:2],ground),end,start],['77659f','7f6998','9880b1','807baa'])
    x,y=56.9,530
    rod((x,y,149),(x,y,159.8),8.3,'785d85',24,.97)
    for i in range(32):
        a=tau*i/32
        rod((x+8.25*cos(a),y+8.25*sin(a),151),
            (x+8.12*cos(a),y+8.12*sin(a),159.6),.112,'ad88a1' if i%3 else '57466c',5)
    rod((x,y,159.2),(x,y,160.2),8.32,'a493ad',24)
    for i in range(24):
        k=tau*i/24
        rod((x+7.9*cos(k),y+7.9*sin(k),159.4),(x+7.2*cos(k+.26),y+7.2*sin(k+.26),165),.105,'5b567b',5)
        rod((x+7.9*cos(k),y+7.9*sin(k),159.4),(x+7.4*cos(k),y+7.4*sin(k),165.6),.136,'7d7599',5)
    for j in range(4):
        k=j*pi*.5
        rod((x+6*cos(k),y+6*sin(k),162),(x,y,184),.122,'646082',5)
    for z,z2,r in [(161,175,1.41),(175,185,.89),(185,197,.58),(197,212,.38)]:
        rod((x,y,z),(x,y,z2),r,'645684',9,.73)
    for z in range(163,204,5):
        rod((x,y,z),(x,y,z+.41),1.51 if z<184 else .9,'453b61')

    group='Twin towers'
    # Blue return beyond the sunlit edge, visible between the mirror towers.
    tower(1151,1192,325,552,'shadow','325 8587bf 380 9496ce 426 c1afdf 455 f3b7c6 509 bb90bb 591 8076a9',16)
    tower(1045,1168,337.5,374,'indigo','333 97779e 362 856698 408 654889 483 534583 602 5e5599 685 887ab9',12,
          (1093,16,11,'prism','338 fff9ec 373 fde8e2 422 f5ccd9 442 c694bb 468 f8dfdc 510 f8dfd7 556 f3cbd0 600 8a74ab',13),3.4)
    tower(1181,1301,339,386,'crystal','341 9e80ae 375 785c98 449 675391 493 5b4889 596 625390 680 7b70ab',12,
          (1230,15,11,'opal','340 fffdf7 409 fffde9 453 f9ead6 487 fffadf 566 fdf9e8 585 f2cdcd 656 9176a1',12),3.4)
    tower(1213,1246,277,558,'shadow','275 687dc4 302 606fbe 317 789adb 337 738cdb 393 8f83cb',14)
    tower(1236,1244,264,561,'shadow','264 7785c9 385 8380c8',9)

    group='Canary sail'
    # The front curves in plan. The crown rolls over to a rounded point.
    uv=atlas.pane(92,367,721,'sail',stops('365 9d999c 424 869699 510 6f829e 576 6e6e9d 670 8174a2 722 a382a3'),detail=4)
    crest=[]
    for i in range(37):
        t=i/36
        py=367+73*(1-t)**1.86
        depth=361+8*(2*t-1)**2
        p=xyz(1767+t*90,py,depth)
        crest.append(p)
        if i:
            a=crest[-2]
            q=t-1/36
            face([(*a[:2],ground),(*p[:2],ground),p,a],'ffffff','Solar glass',
                 [uv(q,1),uv(t,1),uv(t,(py-367)/354),uv(q,73*(1-q)**1.86/354)])
    rear=[(x+5.24,y+11,z-7.4) for x,y,z in reversed(crest)]
    for i in range(36):
        face([crest[i],crest[i+1],rear[-i-2],rear[-i-1]],'998780')
    shell(crest+rear,set(range(36)),base='695986',roof=None)

    # Cladding on the two mechanical levels follows the bow of the facade.
    for level in [432,566]:
        for i,(a,b) in enumerate(zip(crest,crest[1:])):
            if level==432 and i<15:
                continue
            def band(p,delta):
                return (p[0],p[1]-.085,eye+(540-level+delta)*p[1]/focal)
            face([band(a,-1),band(b,-1),band(b,1),band(a,1)],
                 'be826c' if i>22 else '825877')
    group='Harbor skyline'
    # The projected roof levels below are calibration measurements. Glass
    # colours describe different towers at different setbacks along the bank.
    dark='477 635684 548 51447d 590 675687 633 8270a5 698 9c8ac6'
    lilac='429 c893bc 527 a378ad 600 a181b6 690 9787bd'
    bronze='388 dfa9ac 497 dc9bb7 555 c78ca7 641 916ca1 688 a181b0'
    ink='470 494272 535 49417a 615 615697 678 7f75b2'
    silver='544 6a598b 579 695488 646 7969a1 709 9a8db9'
    mist='513 868acc 560 8f95df 627 c2a6ce'
    for args in [
        (220,261,439,322,'fins',bronze,11),
        (424,501,490,452,'ribbon',dark,15.55,(485,1,12,'ribbon',lilac,15.55)),
        (490,524,515,533,'shadow',mist,17),(558,582,523,538,'shadow',mist,15),
        (486,565,551,363,'fins','544 b487a1 612 956e9f 670 745594',5.1,(542,0,13,'lime','542 fff9e9 600 f8e4ce 685 bca2be',8)),
        (564,667,556,337,'shadow','551 7a649f 629 7763a2 702 998bc4',21,(622,4,12,'lime','552 f59dae 606 e892a7 655 a06e92',12)),
        (608,637,497,510,'shadow','493 697fc6 635 9696cf',8),
        (669,754,452,472,'fins','453 b690ae 591 b893b3',7.1),
        (740,795,461,508,'shadow','460 7f84c1 486 a39bd9 504 6a72a6 554 a794c0',17),
        (789,846,469,489,'ribbon','467 e9999f 503 906593 579 7675b5',12,(812,2,2,'ribbon',bronze,12)),
        (632,713,480,415,'ribbon','480 826197 503 52407b 562 62508a 638 7764a3 684 9b86ae',16.7,(703,2,12,'ribbon','480 f4bcbc 526 8d6d8f',16.7)),
        (697,753,523,389,'shadow','522 675584 615 6b588b',14),
        (744,841,502,365,'ribbon',ink,15.6,(769,9,0,'ribbon','503 6862a1 548 4e4a83 620 7168a2 700 8a83b9',15.6)),
        (855,912,509,522,'shadow',mist,19),
        (900,1042,461,421,'blinds',lilac,9.6),
        (874,941,533,372,'ribbon',ink,14),
        (926,1068,489,347,'fins','489 cfa6be 551 c98db6 598 c69ac2 648 9384b8',9.85),
        (932,1067,551,329,'fins','552 d491af 618 e9b0c3 680 7e7099',4.12),
        (1301,1364,504,495,'shadow','501 8061a0 654 9475ae',19),
        (1327,1442,455,452,'shadow','452 6a4f8a 554 6a4984 654 8775b2',15),
        (1364,1450,427,483,'shadow','419 586391 471 8780b3',12,
            (1411,23,6,'lime','418 74508c 477 8762ad',16)),
        (1451,1528,421,430,'shadow','421 715784 537 634d8b 672 6f70b6',22,
            (1476,11,9,'lilac','422 fffadd 465 fbf3dc 502 e9b1c2 527 b888bf 634 948dc4 695 ae9bcc',13)),
        (1538,1606,444,451,'shadow','435 765791 495 5a407a 616 8268ac',23,
            (1591,13,4,'lime','441 ffe0b6 516 f9ccaa 621 cc9fa7',11)),
        (1629,1752,434,434,'shadow','429 926da0 486 624980 601 78659e 670 9586bb',19,
            (1692,10,13,'blinds',bronze,12.34)),
        (1737,1811,389,481,'blinds',lilac,10,(1789,15,7,'blinds',lilac,10)),
        (1858,1915,407,489,'blinds',lilac,8.5,(1895,4,6,'lime','405 fffeeb 522 fdf1dd 618 cf98b2',9)),
        (1905,1944,488,378,'blinds',lilac,9),
        (1612,1626,464,537,'shadow',mist,14),
        (1500,1551,444,479,'lime',bronze,11),
        (1435,1455,425,486,'lime','425 fff8d8 519 fce9c7',12),
        (1300,1371,533,440,'shadow',dark,22),
        (1373,1427,540,359,'blinds',lilac,8),
        (1427,1440,528,346,'fins',lilac,4),
        (490,537,512,544,'lime','511 ffede1 549 e5abc4',8),
        (678,723,545,348,'office',ink,7),


        (1360,1438,458,397,'blinds','451 ba88be 494 c997d1 574 b487b7 669 9470ae',7.46,(1434,0,9,'lime',bronze,10)),
        (1498,1580,506,351,'blinds','507 b887bc 567 c990bb 640 956c9b 675 ad91c2',8,
            (1513,10,2,'blinds',lilac,6.55)),
        (1597,1655,534,284,'office',ink,7.3,(1604,4,0,'office',ink,7.3)),
        (467,555,597,251,'office',silver,7.1),
        (697,774,580,267,'office',ink,7.05),


        (1102,1190,556,291,'ribbon','551 67578f 610 7364a6 665 978acc',10.8),
        (1273,1341,561,320,'shadow',silver,11,(1301,15,3,'ribbed','557 ffd191 610 f18d81 683 f89680 726 816494',7)),
        (1341,1395,561,298,'fins',dark,3.5,(1357,0,3,'ribbed','559 ffd086 611 f9ad90 644 9c688d 689 634874',6)),
        (1541,1609,589,282,'fins',dark,3.6,(1571,6,0,'ribbed','588 ffd485 630 fdb484 660 99688e 702 72568d',7)),
        (1729,1784,577,288,'shadow','572 715f89 616 89719c 677 695886',16,(1776,0,3,'lime',bronze,13)),
        (1846,1918,577,289,'shadow','568 6b5882 603 816699 683 77649b',18),
        (412,509,635,103,'shadow','629 956276 691 805984',15,(438,1,4,'yellow','634 ffdd6e 671 ffff96 717 eecb6e',10)),
        (514,586,679,100,'shadow','677 9d5271 732 9b7f65',8,(521,1,4,'yellow','677 ffff9a 716 ffce86',7)),
        (577,665,627,107,'shadow','623 81557b 708 8b6483',12,(605,1,4,'yellow','623 ffe884 663 fffca1 707 ffc969',10)),
        (-462,-308,519,321,'fins','510 bb99b5 564 d5aab7 630 9b80b5',23),
        (1938,2046,505,355,'blinds',lilac,10),

    ]:
        tower(*args)
    # Stepped distant service cores and parapets break up the roof line.
    for px,py,d,width,col in [(1383,427,486,2,'9697bc'), (1791,388,480,2,'e7b998')]:
        x,y,z=xyz(px,py,d)
        box(x,y,z-2,width*d/focal,2.6,4,col,'fbc6ad')
        box(x,y,z+.15,.22,.32,.56,col)
    # Light between the towers. Recessed mechanical floors, sunlit louvres,
    # window strips and copings are solid and visible around their ends.
    for left,right,top,depth,col in [
            (441,499,590,290,'e8a9a1'),(595,622,551,354,'9c719b'),
            (1191,1225,623,283,'796198'),(982,1032,633,270,'9889b9'),
            (1525,1541,444,447,'edac9b'),
            (1468,1495,666,269,'ac9acb'),
            (1742,1768,676,281,'9380aa')]:
        x,y,z=xyz((left+right)/2,top,depth)
        w=(right-left)*depth/focal
        block(x,y,w,2.5,z,col,'cea6b9','Tint',1.2,False)
        box(x,y+1.14,z,w+.09,2.53,.22,'c19bb6','f3c8b8')
        for n in range(4):
            box(x-w*.21,y-.07,z-.38-1.24*n,.57*w,.13,.13,
                'ffd092' if left==441 else 'b9a0bd')
    for x0,x1,py,d in [(511,533,528,527),(556,589,534,526),(1610,1626,472,517)]:
        x,y,z=xyz((x0+x1)*.5,py,d)
        width=(x1-x0)*d/focal
        block(x,y-1.25,width,2.5,z,'9896c6','f3c0b4','Tint',1.74,False)
        for k in range(4):
            box(x,y,z+.48+k*.96,width*(1-.135*k),2.5-.16*k,.96,'a097c0','c9b2ca','f2c1b9')
        for offset in (-1,1):
            rod((x+offset,y,z+3),(x+offset,y,z+5),.08,'b6abd1',5)
    group='Rooflines'
    from terrace_quay import quayside, WATER
    quayside(atlas,xyz,face,box)
    paint(atlas.name,atlas.pixels)
    materials['Solar glass']=len(doc['materials'])
    doc['materials'].append(dict(doc['materials'][-1],name='Solar glass',extras=dict(glow=2.55)))

    # Stepped base and horizontal setbacks under the sloped roof.
    for i in range(4):
        x,y,z=xyz(2155+i*9,496+i*8,277-i*2)
        block(x,y,8.2,7,z,'554465','aa7979','Stripe',2,False)
        box(x,y+3,z+.06,8.44,6.52,.19,'7d5e71','966770')
    # Bevelled crown on the narrow tower east of the sailing basin.
    cap=[xyz(2070,237,294),xyz(2115,237,285),xyz(2190,303,284),
         xyz(2196,303,297),xyz(2116,246,305)]
    shell(cap,{0,1},roof='564276')
    for i in (0,1):
        a,b=cap[i],cap[i+1]
        face([(*a[:2],ground),(*b[:2],ground),b,a],['70516c','69465e','513b60','4d385e'],
             'Grid',[(0,3),(.95,3),(.95,0),(0,0)])
        rod(a,(*a[:2],ground),.11,'865f71',5)
    for k in range(21):
        z=-19+2.31*k
        rod((cap[1][0],284.93,z),(cap[2][0],283.93,z),.082,'966574',5)

    from terrace_east import east_bank
    group='East quay'
    east_bank(face, box, rod, ground)
    group='Secondary waterfront'
    # Set the secondary blocks behind the riverside walk.
    for direction in (-1,1):
        for k in range(18):
            y=(272 if direction==1 else 256)+(k%3)*44
            x=direction*(y*.83+16*(k//3))
            if direction==1 and abs(x-213)<19:
                continue
            z=-22+7.8*cos(k*12.4)+4.2*sin(k*2)
            block(x,y,14.3,17,z,'9b82a5','edac9a',['Grid','Stripe','Fin'][k%3],2.23)
            for a in range(3):
                box(x-4.65+a*3.2,y+6.3,z+.63,1.63,2.3,1.54,'987484','f0ac94')
    for n in range(7):
        box(0,285+n*34,WATER+1.58,480,7,.09,'987992','967a93')
    for n in range(18):
        box(-235+n*28,379,WATER+1.65,4.3,210,.05,'917894','897795')



def greenery(x,y,z,r,h,dense=False):
    # Irregular, overlapping foliage clusters with sunlit rims.
    n = 24 if dense else 9
    levels = 12 if dense else 5
    def pt(i,j):
        a,b = tau*i/n,pi*(j/levels-.5)
        s = 1+rng.uniform(-.08,.08)
        return np.array([s*cos(a)*cos(b),s*sin(a)*cos(b),s*sin(b)])
    points = [[pt(i,j) for i in range(n)] for j in range(levels+1)]
    def world(p):
        return np.array([x,y,z])+p*(r,r,h)
    def tint(p):
        light = np.clip(np.dot(p,[.65,.35,.65])*.68+.49,0,1)
        if dense:
            return (rgb('2c241d')*(1-light)+rgb('8f8620')*light+rgb('6e6816')*light**6)*rng.uniform(.78,1.1)
        return rgb('564561')*(1-light)+rgb('b69376')*light
    for j in range(levels):
        for i in range(n):
            quad = [points[j][i-1],points[j][i],points[j+1][i],points[j+1][i-1]]
            face([world(p) for p in quad],[tint(p) for p in quad])
    if not dense:
        return
    for _ in range(2150):
        a,b=rng.uniform(0,tau),rng.uniform(-1,1)
        p=np.array([cos(a)*sqrt(1-b*b),sin(a)*sqrt(1-b*b),b])
        pos=world(p*rng.uniform(.97,1.12))
        ang=rng.uniform(0,tau)
        tip=np.array([cos(ang),sin(ang),rng.uniform(-.3,1.35)])*rng.uniform(.024,.058)
        axis=np.array([-sin(ang),cos(ang),.46])*.014
        c=tint(p)*rng.uniform(.41,1.61)
        face([pos,pos+tip*.45+axis,pos+tip,pos+tip*.45-axis],[c*.65,c,c*1.2,c*.86])


def marina():
    global group
    from terrace_quay import WATER as ground
    from terrace_marina import apartments, banks, fleet, fountain, water_surface
    group='River'
    paint('Glitter')
    doc['materials'][-1]['extras']=dict(glow=2.05)
    paint('Wake',opacity=.39)
    water_surface(face, paint)
    group='Waterfront blocks'
    apartments(face,box)
    group='River streets'
    # Two parallel streets on the inland side of the promenade.
    for y in [23.5,60.5,80]:
        box(0,y,ground+1.562,391,4,.104,'a38091','7e6d7e')
    for x in range(-139,156,24):
        if x==-43:
            continue
        box(x,44,ground+1.522,2.7,79,.091,'937688','877081')
        for y in range(9,84,8):
            if min(abs(y-yy) for yy in (23.5,60.5,80))>3.55:
                box(x,y,ground+1.59,.071,2.5,.03,'f7c397')
    for i in range(18):
        for j in range(2):
            if i%5==2 or (i==6 and j==1):
                continue
            block(-109+12*i,26+40*j,9,9,ground+5+(i*7+j*4)%14,'9f7384','e8a687',
                  ['Grid','Stripe','Fin'][i%3],1.75)
    # One solid building in this lot. A second front face at y=66 used to
    # compete with its glazing when viewed from the western end of the terrace.
    block(-34,66,16,11.6,-22,'b77b74','ffb896','Tint',2,False)
    for x,y,w,h in [(-11,91,10,7),(7,92,13,9),(19,89,8,7),(54,92,9,7),
                     (68,89,11,7),(84,95,8,9),(95,87,9,7)]:
        block(x,y,w,8,ground+h,'a76967','df9377','Grid',1.9)
    for x in [-9,7,20,52,65,83,96]:
        box(x,106,ground+1.548,11,8,.07,'998375','81765d')
        for dx in [-3,0,3]:
            greenery(x+dx,106,ground+2.36,1.42,1.15)
    # Fine, branching crowns in front of the low station catch reflected
    # light from the water. A separate seed keeps the garden unchanged.
    leaves=Random(317)
    def street_tree(x,y,base=ground+1.5,scale=1.):
        radius=leaves.uniform(.86,1.38)*scale
        top=base+leaves.uniform(1.85,2.61)*scale
        rod((x,y,base),(x,y,top),.092,'684756',6,.58)
        for branch in range(6):
            theta=branch*2.4
            xx=x+.64*radius*cos(theta)
            yy=y+.6*radius*sin(theta)
            zz=top+leaves.uniform(-.5,.94)*scale
            rod((x,y,top-1.13),(xx,yy,zz),.035,'674559',4,.5)
            for _ in range(18):
                a,el=leaves.random()*tau,leaves.uniform(-1,1)
                dx,dy=cos(a)*sqrt(1-el*el),sin(a)*sqrt(1-el*el)
                pt=np.array([xx+dx*radius*.59,yy+dy*radius*.6,zz+el*.92*scale])
                span=leaves.uniform(.12,.47)*scale
                q=np.array([cos(a),sin(a),.28])*span
                r=np.array([-sin(a),cos(a),1.7])*span
                lit=np.clip(.32*el+.28*dx+.12*dy+.35,0,1)
                c=rgb('583956')+rgb('775538')*lit
                if leaves.random()<lit*.32:
                    c+=rgb('95774d')*lit
                face([pt-q,pt+r,pt+q,pt-r],[c*.84,c*1.21,c*1.09,c*.63])
        for n in range(3):
            a=radius*(1.39-n*.38)
            face([(x-1.3*a,y,base+.056+n*.017),(x,y-a*.43,base+.056+n*.017),
                  (x+.6*a,y,base+.056+n*.017),(x,y+a*.43,base+.056+n*.017)],
                 ['b48883','997583','895f74'][n])
    group='Embankments'
    banks(face,box,rod,street_tree)
    group='Sailing boats'
    fleet(face,box,rod)
    group='Water garden'
    fountain(face,box,rod,paint)


def terrace():
    global group
    group='Guard rail'
    paint('Clear glass',opacity=.032)
    for x,y,w,d,n in [(-.37,6.4,18.1,0,11),(0,-6.9,17.8,0,11),(-8.9,-.25,0,13.3,8),(8.9,-.25,0,13.3,8)]:
        box(0 if w else x,y,.022,18 if w else .2,d-.2 if d else .2,.044,'77465a','f2b588')
        def post(j):
            if w and j in (0,n):
                return (-8.9 if j==0 else 8.9,y)
            return (np.clip(x+w*(j/n-.5),-8.9,8.9),y+d*(j/n-.5))
        for i in range(n):
            a,b=post(i),post(i+1)
            face([(*a,.045),(*b,.045),(*b,.851),(*a,.851)],'f7d8fb','Clear glass')
            if w or i:
                box(*a,.449,.012,.012,.81,'81586c','ffdc9a','ffd485')
                box(*a,.053,.062,.059,.016,'b97f72','ffdfa4')
        if w:
            box(*post(n),.449,.012,.012,.81,'81586c','ffdc9a','ffd485')
    turf=field(384,1024,64,192)*3.5+field(384,1024,384,1024)*5
    tx=np.linspace(-2.13,2.13,1024)[None,:]
    ty=np.linspace(.68,-.68,384)[:,None]
    contact=np.exp(-((tx-.95)/1.22)**6-((ty-.03)/.51)**4)
    paint('Turf',rgb('f4f8c2')+turf[:,:,None]-contact[:,:,None]*rgb('828856'))
    for sign in (-1,1):
        for row in (4.7,-4.55):
            cx=sign*6.68
            group=('West' if sign<0 else 'East')+(' garden' if row>0 else ' return')
            box(cx,row+.9,.017,4.26,1.36,.034,'72702a')
            face([(cx-2.13,row+.22,.036),(cx+2.13,row+.22,.036),
                  (cx+2.13,row+1.58,.036),(cx-2.13,row+1.58,.036)],
                 'c2c438' if sign<0 else 'ffe444','Turf',
                 [(0,1),(1,1),(1,0),(0,0)] if sign>0 else [(1,1),(0,1),(0,0),(1,0)])
            west=sign<0 and row>0
            if west:
                for xx,yy,r in [(-8.23,4.11,.53),(-8.46,3.64,.41),(-8.23,3.25,.36)]:
                    greenery(xx,yy,.88*r,r,r*1.36,True)
            for k in range(6):
                xx=cx+sign*(.3+.32*k)
                r=rng.uniform(.26,.43)
                greenery(xx,row+.98+rng.uniform(-.27,.25),r*.74,r,r*1.25,True)
            if west:
                cx,row=-7.02,4.42
            box(cx,row,.042,2.34 if west else 1.69,.38,.084,'787490','b9a2a4','f6ce9c')
            box(cx,row,.135,2 if west else 1.4,.234,.12,'785169')
            for offset in (-.139,.139):
                profile=[(-1.05,.17),(1.05,.17),(1.095,.198),(1.14,.384),(1.118,.42),(-1.118,.42),(-1.14,.384),(-1.095,.198)]
                if west:
                    profile=[(a*1.34,c*1.055) for a,c in profile]
                ends=[[(cx+a,row+offset+b,c) for a,c in profile] for b in (-.117,.117)]
                # Both ends of each horizontal band share the same radiance.
                # A fan across the whole octagon causes a long diagonal seam.
                for end in ends:
                    reds=['7e2940','922f3f','af3d3e','cb5342']
                    for i in range(3):
                        face([end[-i],end[1+i],end[2+i],end[-1-i]],
                             [reds[i],reds[i],reds[i+1],reds[i+1]])
                for i in range(8):
                    j=(i+1)%8
                    face([ends[0][i],ends[1][i],ends[1][j],ends[0][j]],
                         ['6b3040','e56741','ff9955','ffe58a','fff1a7' if sign==1 else 'f18056',
                          'fb8050','9d4140','83303a'][i])
    group='Pavilion'
    box(0,-6.32,1.55,7.6,1.19,3.1,'bd806d','ebac89')
    box(0,-5.68,1.52,6.9,.06,2.94,'77617e')
    for i in range(8):
        x=(i-3.5)*.846
        face([(x-.4,-5.63,.07),(x+.4,-5.63,.07),(x+.4,-5.63,2.92),(x-.4,-5.63,2.92)],
             ['855e73','a4787e','a392b3','7280ab'])
        box(x-.415,-5.6,1.5,.037,.09,2.97,'f7b475')
        if i in (3,4):
            box((i-3.5)*.25,-5.551,1.14,.045,.13,.44,'f6c684')
    box(0,-5.88,3.14,8.24,2.48,.19,'a45750','ffd392')
    for i in range(38):
        box((i-18.5)*.21,-5.02,3.02,.092,.73,.06,'efb078')


if __name__=='__main__':
    paint('Paint')
    sky()
    pavement()
    city()
    marina()
    terrace()
    finish()
