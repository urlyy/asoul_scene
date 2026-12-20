"""Rebuild the hand-authored undersea set with Blender in background mode.
Coordinates below are in metres, Y up as in the viewer. No footage is bundled.
"""
import json
import random
import numpy as np
from math import exp, sin, cos, pi, radians, tan, sqrt
from pathlib import Path
import bpy
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

root = Path(__file__).resolve().parents[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = '23'
rng = random.Random(2309)
rand = rng.uniform
tau = 2*pi
up = V((0, 1, 0))
right = V((1, 0, 0))
front = V((0, 0, 1))


def polar(a, r=1, h=0):
    return V((r*sin(radians(a)), h, -r*cos(radians(a))))


def linear(s):
    return V(tuple((c/255/12.92 if c <= 10 else ((c/255+.055)/1.055)**2.4)
                   for c in bytes.fromhex(s)))


def color(c):
    return linear(c) if isinstance(c, str) else c


def mix(a, b, t):
    return color(a).lerp(color(b), min(1, max(0, t)))


def blender(p):
    return p[0], -p[2], p[1]


materials = {}
class Mesh:
    def __init__(self):
        self.v, self.colors, self.f, self.smooth = [], [], [], []

    def point(self, p, c):
        self.v.append(blender(p))
        self.colors.append((*color(c), 1))
        return len(self.v)-1

    def face(self, ids, smooth=False):
        self.f.append(ids)
        self.smooth.append(smooth)

    def bridge(self, a, b, smooth=False, closed=True):
        for i in range(0 if closed else 1, len(a)):
            self.face((a[i-1], a[i], b[i], b[i-1]), smooth)

    def tube(self, path, radii, colors, n=10, smooth=True, axis=None, phase=0):
        # Parallel transport keeps the sides of a crooked branch continuous.
        last = None
        for j, (p, r) in enumerate(zip(path, radii)):
            d = (path[min(j+1,len(path)-1)] - path[max(0,j-1)]).normalized()
            if axis is None:
                axis = front if abs(d.z) < .98 else right
            x = (axis - d*axis.dot(d)).normalized()
            z = d.cross(x)
            axis = x
            rx, rz = r if isinstance(r, tuple) else (r, r)
            c = colors[j] if isinstance(colors, list) else colors
            ring = [self.point(p + x*(rx*cos(phase+tau*i/n)) + z*(rz*sin(phase+tau*i/n)), c)
                    for i in range(n)]
            if last is None:
                self.face(ring[::-1])
            else:
                self.bridge(last, ring, smooth)
            last = ring
        self.face(last)

    def lathe(self, p, profile, c, n=24, smooth=True, axis=None):
        self.tube([p+up*h for h,r in profile], [r for h,r in profile], c, n, smooth, axis)

    def oval(self, p, size, c, n=16, axis=right, smooth=True, rings=10):
        a, b, d = size
        profile = []
        for j in range(rings+1):
            t = (j/rings-.5)*3.125
            profile.append((b*sin(t), (a*cos(t), d*cos(t))))
        self.lathe(p, profile, c, n, smooth, axis)

    def finish(self, name, kind):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.v, [], self.f)
        mesh.update()
        mesh.polygons.foreach_set('use_smooth', self.smooth)
        attr = mesh.color_attributes.new(name='Tint', type='FLOAT_COLOR', domain='POINT')
        attr.data.foreach_set('color', [k for col in self.colors for k in col])
        mesh.color_attributes.active_color = attr
        if kind not in materials:
            mat = bpy.data.materials.new(kind)
            mat.use_nodes = True
            mat.use_backface_culling = False
            nt = mat.node_tree
            vc = nt.nodes.new('ShaderNodeVertexColor')
            vc.layer_name = 'Tint'
            vc.location = (-480, 240)
            bs = nt.nodes.get('Principled BSDF')
            nt.links.new(vc.outputs[0], bs.inputs['Base Color'])
            bs.inputs['Roughness'].default_value = .68
            materials[kind] = mat
        mesh.materials.append(materials[kind])
        ob = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(ob)
        return ob


def arc(m, a, b, r, width, low, high, c, bevel=.018):
    count = int((b-a)/2)+1
    last = None
    lip = min(.047,(b-a)*.09)
    for t in [a,a+lip]+[a+(b-a)*i/count for i in range(1,count)]+[b-lip,b]:
        h = high(t) if callable(high) else high
        w, e = width/2, bevel
        seam = (t==a or t==b) and low>2.42
        if seam:
            w-=.004
        ring = [m.point(polar(t,r+x,y),color(c)*v*(.73 if seam else 1)) for x,y,v in [
            (-w+e,low,.60),(-w,low+e,.84),(-w,h-e,1),(-w+e,h,1.18),
            (w-e,h,1.18),(w,h-e,1),(w,low+e,.84),(w-e,low,.60)]]
        if last is None:
            m.face(ring)
        else:
            m.bridge(ring,last)
        last = ring
    m.face(last[::-1])


# Each drum has a narrow double bevel and a straight cylindrical field.
# The guard rings and their flared straps are independent of the stone core.
marble = 'cad9f4'
shadows = []
def column(stone, copper, a, base, top):
    p = polar(a,7.75)
    shadows.append((p,.63))
    axis = polar(a+45)
    seat, neck = base+.135, top-.135
    for y,f in [(seat,-1),(neck,1)]:
        profile=[(.000,.349,'e7f1ff'),(.008,.364,'f5faff'),(.031,.364,'c2d1eb'),
                 (.036,.351,'91a3c7'),(.042,.351,'b1c2e0'),(.092,.351,marble),
                 (.096,.341,'92a7ca'),(.101,.353,'d7e7ff'),(.130,.353,marble),
                 (.137,.344,'a1b6d4')]
        if f<0:
            profile.reverse()
        stone.lathe(p,[(y+f*d,r) for d,r,c in profile],
                    [color(c)*(.72 if f<0 and d>=.13 else 1) for d,r,c in profile],4,False,axis)
    bottom, lid = seat+.25,neck-.291
    step = (lid-bottom)/6
    shaft = [(seat,.168,'8398b9'),(seat+.075,.168,'b2c6e4'),(bottom-.044,.168,'b2c6e4'),
             (bottom-.02,.169,'8194b1'),(bottom-.012,.197,'879cbe')]
    for i in range(6):
        h = bottom+i*step
        r = .198+.002*sin(i*pi/5)
        shaft.extend([(h,r-.004,'8199be'),(h+.003,r-.001,'f7ffff'),(h+.005,r,'e8f6ff'),
                      (h+.008,r,'b5c9ea' if i==0 else marble),(h+.043,r,marble),
                      (h+step-.069,r,marble),(h+step-.007,r,'99aecf' if i==5 else marble),
                      (h+step-.004,r,'a0b8db'),(h+step-.002,r-.001,'7b92b5')])
    shaft.extend([(lid,.194,'93a6c3'),(lid+.02,.168,'899fc1'),(lid+.07,.168,marble),
                  (neck-.074,.168,'a4b8d7'),(neck,.168,'6e86a9')])
    stone.lathe(p,[(h,r) for h,r,c in shaft],[c for h,r,c in shaft],80)
    for h,length in [(seat,.25),(lid,.291)]:
        for j in [h,h+length-.063]:
            profile=[(0,.245,'764535'),(.004,.258,'9b5d47'),(.011,.264,'ae7559'),
                     (.019,.265,'bc8464'),(.044,.265,'b8795d'),(.056,.259,'d9a17e'),
                     (.062,.252,'e8b9a1'),(.063,.238,'ab7356')]
            copper.lathe(p,[(j+dy,r) for dy,r,c in profile],[c for dy,r,c in profile],80)
        for i in range(6):
            spoke=polar(60*i+a+(27 if a>0 else 41))
            tangent=spoke.cross(up)
            last=None
            # Slightly convex rectangular straps with a narrowed waist.
            for k in range(21):
                u=k/20
                bell=abs(2*u-1)**2
                w=.033+.017*bell
                center=p+up*(h+.035+u*(length-.07))+spoke*(.211+.014*bell)
                ring=[]
                for j in range(24):
                    t=tau*j/24
                    def corner(x):
                        return (1 if x>=0 else -1)*abs(x)**.47
                    q=center+tangent*(w*corner(cos(t)))+spoke*((.029+.006*bell)*corner(sin(t)))
                    ring.append(copper.point(q,mix('b57c60','885541',bell*1.5)))
                if last is None:
                    copper.face(ring[::-1])
                else:
                    copper.bridge(last,ring,True)
                last=ring
            copper.face(last)


for a,b,cols,base,top in [(-43,-23,[-38.72,-28.5],.052,2.46),(23.5,76,[26.55,37.14,59,70],.263,2.538),
                           (142,175,[149,166],.04,2.56),(228,252,[233,247],.04,2.56)]:
    m,stone,copper=Mesh(),Mesh(),Mesh()
    def dais(t):
        return base+(.082*min(1.,max(0.,(t+36.4)/5.65)) if a<0 else 0.)
    for t in cols:
        column(stone,copper,t,dais(t),top)
    stone.finish('Stone drums '+str(a),'Alabaster')
    copper.finish('Cast bronze collars '+str(a),'Bronze')
    arc(m,a,b,7.75,.694,-.21,dais,'d1e2fa',.012)
    # A single fascia with narrow projecting lips. The sloping broken
    # end and the stepped recess are modelled into the silhouette.
    arc(m,a if a>0 else a-.22,b if a>0 else -32.64,7.75,.564,top,top+.031,'edf5ff',.005)
    if a<0:
        arc(m,a,-32.91,7.75,.515,top+.031,
            lambda u: top+.053+.414*min(1,(-32.91-u)/4.64)**.88,'cbdcf3',.005)
        arc(m,a-.16,-37.66,7.75,.54,top+.459,top+.487,'e7f1ff',.005)
        arc(m,-30.3,-26.45,7.75,.513,top,top+.067,'d4e4fa',.008)
    else:
        mid=48 if a==23.5 else (a+b)/2
        def rim(t):
            delta=abs(t-mid)
            return top+(.289 if delta<1.45 else .338 if delta<2.55 else .386 if delta<3.56 else .438)
        stops=[a,mid-3.56,mid-2.55,mid-1.45,mid+1.45,mid+2.55,mid+3.56,b]
        if a==23.5:
            stops=sorted(stops+[32.12,39.6,56.4,63.88])
        for start,end in zip(stops,stops[1:]):
            y=rim((start+end)/2)
            arc(m,start,end,7.75,.518,top+.031,y,'b9c9e9',.005)
            arc(m,start,end,7.75,.544,y,y+.025,'e6f4ff',.005)
    m.finish('Portico '+str(a),'Porcelain')

for kind,roughness,metallic in [('Alabaster',.52,0),('Bronze',.265,.77),('Porcelain',.46,0)]:
    bs=materials[kind].node_tree.nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value=roughness
    bs.inputs['Metallic'].default_value=metallic

# Round sand shelf with a deeper seabed below.
m=Mesh()
m.lathe(V(),[(-1.7,7.7),(-.54,8.46),(-.17,8.36),(-.025,8.08),(0,7.95)],
        ['314676','3b5086','6086b7','6dcde5','9beaff'],192)
m.finish('Dance floor','Sand')
m=Mesh()
m.lathe(V(),[(-6,65),(-2.75,64)],'355b96',90)
m.finish('Deep water shelf','Reef')

# Sloping stone beds under thin shelves. Each outline is shared by all
# bevels so the folded undersides stay closed at grazing angles.
def rock(m,p,a,w,h,deep,style='slab'):
    ridge=style=='ridge'
    axis=polar(a+90)
    offsets=[rand(-1,1) for i in range(9)]
    relief=[[rand(-1,1) for i in range(9)] for k in range(5)]
    # Cut slabs along unequal fractures. Interpolate straight sections,
    # rounding just the corners, and leave their upper faces gently pitched.
    sides = 9
    corners = []
    for k in range(sides):
        t=(k+.25*relief[0][k])*tau/sides
        radius=1+.22*offsets[k]+.085*cos(3*t)
        corners.append(V((cos(t)*radius,sin(t)*radius)))
    def outline(t):
        u=t*sides/tau
        k=int(u)
        u-=k
        a,b,c=corners[k-1],corners[k],corners[(k+1)%sides]
        if u<.12:
            return b+(a-b)*(.12-u)**2/.48+(c-b)*(.12+u)**2/.48
        if u>.88:
            return c+(b-c)*(1.12-u)**2/.48+(corners[(k+2)%sides]-c)*(u-.88)**2/.48
        return b.lerp(c,u)
    # The two feet rest on a short level patch in the middle of this stone.
    seat = a==48 and not ridge and abs(p.dot(axis))<.12 and p.y>.08
    def curve(row,t):
        z=9*t/tau
        j=int(z)%9
        u=z-int(z)
        return row[j]+(row[(j+1)%9]-row[j])*u*u*(3-2*u)
    profile=([(-.12,.89,'253874'),(.05,.99,'314380'),(.27,1,'4b69a2'),
              (.55,.90,'40578e'),(.73,.77,'455d99'),(.88,.58,'5484b1'),
              (.96,.36,'6195bd'),(.99,.18,'619bc3'),(1,.01,'65a3ce')]
             if ridge else [(-.14,.59,'253669'),(.04,.72,'283971'),(.18,.77,'304180'),
              (.68,.945,'364a85'),(.82,.985,'394d8c'),(.915,1,'445b94'),
              (.975,.981,'6283b6'),(1,.934,'658abd'),(1,.84,'6186b8'),
              (1,.72,'5c81b7'),(1,.58,'6089bf'),(1,.42,'6082b4'),(1,.23,'6083b6'),(1,.015,'6287bc')])
    rings=[]
    for j,(y,r,c) in enumerate(profile):
        ring=[]
        samples=60 if ridge else 54
        for i in range(samples):
            t=i*tau/samples
            irregular=curve(offsets,t)
            grain=curve(relief[min(4,j//2)],t)
            if ridge:
                size=r*(1+.126*irregular+.052*cos(3*t))
                x,z=cos(t)*size,sin(t)*size
                tilt=.16*irregular+.081*grain+.116*cos(2*t)
            else:
                overhang=(.145*curve(relief[1],t)+.085*relief[2][0])*(1-y)
                x,z=outline(t)*r*(1+overhang)
                tilt=.17*irregular+.12*curve(relief[3],t)+.21*relief[1][0]*cos(t)+.14*sin(t+.5)
                if seat:
                    tilt*=max(0.,(r-.74)/.26)
            loc=axis*(w*(x+(.19 if ridge else .046)*y))+polar(a)*(deep*z)
            tint=color(c)*(1+r*(.22*grain+.15*irregular))
            point=p+loc
            if a==48 and ridge:
                # Keep the outcrop within the curved back wall of the dais.
                point-=polar(a)*max(0,point.dot(polar(a))-7.76)
                # The left outcrop turns back before reaching the statue's foot.
                if p.dot(axis)<-.5:
                    point-=axis*.61*max(0,point.dot(axis)+.512)
            ring.append((*point+up*(h*(y+tilt*r)),*tint))
        rings.append(ring)
    if ridge and a==48:
        # Refine the broad shoulders before sampling occlusion. Varying ring
        # spacing here otherwise lets a single sample span most of a shadow.
        rings=np.asarray(rings)
        for _ in range(2):
            pairs=np.stack([.75*rings[:-1]+.25*rings[1:],.25*rings[:-1]+.75*rings[1:]],1)
            rings=np.concatenate([rings[:1],pairs.reshape((-1,samples,6)),rings[-1:]])
        rings=.6*rings+.2*(np.roll(rings,1,1)+np.roll(rings,-1,1))
    last=None
    for row in rings:
        ring=[m.point(V(v[:3]),V(v[3:])) for v in row]
        if last is None:
            m.face(ring[::-1])
        else:
            m.bridge(last,ring,True)
        last=ring
    m.face(last,True)


def rock_shadows(m):
    # Bake near-field occlusion onto the vertices, including the undersides
    # of the overhangs. These are Blender coordinates with Z pointing up.
    tree=BVHTree.FromPolygons(m.v,m.f)
    rays=[]
    for z,n in [(.94,5),(.68,8),(.32,11)]:
        for k in range(n):
            t=(k+z)*tau/n
            rays.append(V((sqrt(1-z*z)*cos(t),sqrt(1-z*z)*sin(t),z)))
    occlusion=np.zeros(len(m.v))
    for i,pt in enumerate(m.v):
        origin=V(pt)+V((0,0,.004))
        shade=0
        for d in rays:
            hit=tree.ray_cast(origin,d,.33)[3]
            if hit is not None:
                shade+=exp(-hit*6.)
        occlusion[i]=shade/len(rays)
    # Filter the visibility term on the connected surface before applying
    # the pigments. A buried sample must not darken a lone exposed triangle.
    edges=np.array([(f[j-1],f[j]) for f in m.f for j in range(len(f))])
    a,b=edges.T
    count=np.bincount(a,minlength=len(m.v))
    for _ in range(5):
        occlusion=.28*occlusion+.72*np.bincount(a,weights=occlusion[b])/count
    for i,shade in enumerate(occlusion):
        strength=1-.93*shade
        r,g,b,_=m.colors[i]
        m.colors[i]=(r*strength,g*strength,b*(.1+.9*strength),1)


m=Mesh()
for a in [48,94,119,130,186,201,217,262,274,340]:
    p=polar(a,7.26)
    if a==340:
        rock(m,polar(-20,7.78,-.062),a,1.04,.19,.37)
        continue
    if a==48:
        # Local +X is towards the fork, +Z towards the audience.
        def shelf(x,z,y,w,h,d,style='slab'):
            q=polar(a,6.95-z,y)+polar(a+90,x)
            rock(m,q,a,w,h,d,style)
            shadows.append((q,.68*w))
        shelf(.105,-.397,-.12,1.30,.483,.395,'ridge')
        for x,z,y,w,h,d,kind in [
             (-.715,-.011,-.11,.701,.537,.44,'ridge'),
             (.96,-.227,-.13,.672,.474,.50,'ridge'),
             (-.11,.13,-.06,1.52,.188,.61,'slab'),
             (-.863,.38,.054,.555,.153,.246,'slab'),
             (.02,.2,.089,.576,.122,.372,'slab'),
             (.68,.24,.092,.51,.182,.289,'slab'),
             (.857,.02,.193,.415,.158,.176,'slab')]:
            # Independent small offsets keep the ledges from stacking on axis.
            vals=[rand(-1,1) for i in range(6)]
            shelf(x+vals[0]*.025,z+vals[1]*.023,y+.002*vals[4],w*(1+vals[2]*.025),h+.002*vals[5],d*(1+vals[3]*.049),kind)
        saved=rng.getstate()
        shelf(-.48,.68,-.058,.63,.125,.223)
        shelf(.59,.60,-.044,.673,.16,.274)
        shelf(-1.22,.185,-.04,.46,.117,.33)
        shelf(1.39,.25,-.036,.48,.18,.33)
        rng.setstate(saved)
        continue
    rock(m,p-up*.155,a,1.61,.66,.89,'ridge')
    for j in range(7):
        q=polar(a+rand(-8,8),rand(6.34,7.65),rand(-.093,-.048))
        rock(m,q,a,rand(.31,.85),rand(.15,.32),rand(.25,.64))
        shadows.append((q,.53))
rock_shadows(m)
m.finish('Lapis ledges','Lapis')
materials['Lapis'].node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.58


def spline(rows, steps=6):
    """Interpolating cubic sections. Duplicate end points only for tangents."""
    values = [np.array(row) for row in rows]
    result = []
    for j in range(len(rows)-1):
        a,b,c,d = [values[max(0,min(j+i,len(rows)-1))] for i in (-1,0,1,2)]
        for k in range(steps):
            t = k/steps
            result.append(b+.5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(3*(b-c)+d-a))))
    return result+[values[-1]]


def sweep(mesh, rows, tint, axis, n=36, steps=6):
    sections = spline(rows, steps)
    mesh.tube([V(s[:3]) for s in sections],
              [(max(.00005,u),max(.00005,v)) for x,y,z,u,v in sections],
              tint,n,True,axis)


def casting():
    m, trim = Mesh(), Mesh()
    p=polar(48,6.95,.21)
    X,Z=polar(138),-polar(48)

    def loc(x,y,z):
        return p+X*x+up*y+Z*z

    def cast(mesh, rows, tint, axis=X, n=36):
        sweep(mesh,[(*loc(x,y,z),u,v) for x,y,z,u,v in rows],tint,axis,n)

    snow, gold = 'f8fbff','e4b16e'
    # Continuous porcelain from the ears to the rounded underside.
    # Let the surface normals shade the belly without a painted crease.
    rows=[(.088,.003,.003),(.096,.133,.115),(.127,.31,.253),(.184,.421,.336),
          (.264,.473,.374),(.348,.477,.375),(.512,.439,.351),(.79,.366,.306),
          (1.01,.314,.261),(1.17,.307,.255),(1.36,.304,.254),(1.427,.302,.251),
          (1.458,.3,.25),(1.486,.299,.249),(1.535,.298,.247),(1.615,.288,.238),
          (1.699,.254,.21),(1.738,.187,.16),(1.747,.104,.09),(1.75,.002,.002)]
    last=None
    for y,w,d in spline(rows,7):
        ring=[]
        for i in range(156):
            a=-tau*i/156
            x,z=w*cos(a),d*sin(a)
            ear=exp(-((y-1.694)/.068)**2-(sin(a)/.36)**2)*min(1.,w/.225)**3
            x*=1+.273*ear
            h=y+.128*ear
            face=max(0,sin(a))**4
            lip=y-1.455-1.42*x*x
            nose=exp(-(x/.135)**4-((lip-.051)/.078)**2)
            smile=exp(-((x/.123)**2+(lip/.039)**2)**4)
            z+=face*.123*nose*(.65+.35*np.tanh((lip-.003)/.018))
            tint=color(snow)*(1-face*(.48*smile+.45*exp(-((y-1.155)/.056)**2)))
            ring.append(m.point(loc(x,h,z),tint))
        if last is not None:
            m.bridge(last,ring,True)
        else:
            m.face(ring[::-1],True)
        last=ring
    m.face(last,True)
    # Rounded pearl knot and both folded loops of the bow.
    for s in [-1,1]:
        cast(m,[(.004*s,1.168,.271,.032,.014),(.048*s,1.173,.274,.043,.022),
                (.114*s,1.176,.277,.071,.038),(.139*s,1.176,.276,.067,.033),
                (.153*s,1.176,.271,.041,.024),(.157*s,1.176,.267,.002,.002)],
             'dfe7f6',up)
        cast(m,[(s*.19,-.019,.095,.016,.019),(s*.19,.003,.093,.027,.029),
                (s*.217,.061,.084,.051,.061),(s*.257,.126,.058,.092,.101),
                (s*.271,.22,.021,.102,.123)],snow)
        for j in range(4):
            y=.50+j*.218
            x=.378-.041*j
            cast(trim,[(s*(x-.20),y+.082,-.112,.017,.022),
                       (s*(x-.121),y+.057,-.182,.097,.064),
                       (s*x,y,-.17,.092,.057),(s*(x+.10),y-.043,-.169,.035,.026),
                       (s*(x+.142),y-.052,-.161,.002,.002)],gold,up,24)
    m.oval(loc(0,1.171,.304),(.043,.043,.032),snow,40,X)
    cast(m,[(.212,1.031,0,.163,.141),(.309,1.048,.024,.13,.117),
            (.418,1.09,.06,.071,.074),(.51,1.112,.111,.03,.033),
            (.542,1.114,.112,.002,.002)],snow,up)
    cast(m,[(-.19,1.05,.022,.139,.125),(-.297,1.013,.098,.128,.124),
            (-.354,.991,.163,.109,.105),(-.341,1.011,.216,.087,.079),
            (-.25,1.063,.281,.055,.048)],snow,up)
    trim.oval(loc(-.237,1.066,.294),(.066,.061,.056),gold,38,X)
    for j in [-1,0,1]:
        cast(trim,[(-.236+j*.036,1.092,.306,.019,.017),
                   (-.236+j*.045,1.144-.012*abs(j),.311,.012,.012),
                   (-.235+j*.056,1.19-.021*abs(j),.324,.001,.001)],gold,n=20)
    trim.oval(loc(0,1.733,0),(.159,.061,.143),'f6cb80',56,X,rings=28)
    # Turned gold shaft, collars and swept outer prongs.
    trim.lathe(loc(.525,0,.11),[(-.035,.014),(.027,.018),(1.26,.015),(1.295,.019),
               (1.317,.034),(1.346,.035),(1.368,.019),(1.725,.018),
               (1.751,.024),(1.775,.022),(1.814,.001)],gold,44,True,X)
    for s in [-1,1]:
        cast(trim,[(.525+s*x,y,.11,r,r) for x,y,r in [
            (0,1.364,.022),(.092,1.375,.02),(.135,1.384,.019),(.149,1.405,.018),
            (.15,1.487,.016),(.15,1.614,.015),(.15,1.644,.017),
            (.15,1.655,.029),(.15,1.672,.022),(.15,1.72,.001)]],gold,Z,32)
    m.finish('Porcelain guardian','Guardian')
    trim.finish('Gold crest and trident','Gilt')
    for key,rough,metal in [('Guardian',.27,0),('Gilt',.235,.83)]:
        bs=materials[key].node_tree.nodes.get('Principled BSDF')
        bs.inputs['Roughness'].default_value=rough
        bs.inputs['Metallic'].default_value=metal


casting()


# Tall red sea bamboo, folded ribbon kelp and branching tubular corals.
def ribbon(m,p,h,w,phase,lean,twist):
    last=None
    # A continuous cupped blade. The crest of a twist catches light across
    # its full width before turning edge-on.
    for j in range(37):
        t=j/36
        center=p+up*(h*t)+right*(lean*t+.14*(sin(t*6.2+phase)-sin(phase))*t**.62)
        center+=front*(.11*t*cos(phase+t*7))
        angle=90+.81*twist*t+phase*9+11*sin(t*6.7+phase)
        lateral=polar(angle)
        facing=polar(angle+90)
        width=w*(.70+.39*sin(pi*t))*(1-.12*t-.875*t**6)
        c=mix('285a99','23b9da',t**1.36)
        ring=[]
        for k in range(7):
            u=(k-3)/3
            crest=(1-u*u)*width*.26
            pos=center+lateral*(u*width)+facing*crest
            tint=c*(.86+.16*(1-u*u)+.19*exp(-(u*7)**2))
            ring.append(m.point(pos,tint))
        if last:
            m.bridge(last,ring,True,False)
        last=ring


def bamboo(m,p,h,angle,lean,lower):
    axis=polar(angle)
    def stalk(y):
        t=y/h
        return p+up*y+lean*t+axis*(.038*sin(6*t)*t)
    def pink(y):
        return mix('d4c5e8','a45265',min(1,y/2.48)**1.37)
    m.tube([stalk(h*j/24) for j in range(25)],
           [.041*(1-.44*j/24) for j in range(25)],[pink(h*j/24) for j in range(25)],16)
    leaves=lower+[(h*(.67+j*.044),(-1)**j*rand(.25,.74),rand(.26,.8),rand(.04,.083),
                    rand(-67,67)) for j in range(7)]
    for i,(y,reach,rise,width,azimuth) in enumerate(leaves):
        f=polar(angle+azimuth)
        d=f.cross(up)
        span=f*reach+up*rise
        lateral=(f*rise-up*reach).normalized()
        last=None
        for k in range(19):
            q=k/18
            th=.125*(1-q)+.004+.94*sin(pi*q)**.93
            pos=stalk(y)+span*q+(up*(.113*abs(reach))+d*.064)*sin(pi*q)
            turn=.26+.69*q+.21*sin(q*5+i)
            vec=lateral*1.1+d*turn
            c=pink(y+q*rise)
            # Warm translucent margins, a faint rib, and a cool rolled edge.
            rim=mix('f3e6fa','fcafa1',min(1,y/2.2))
            ring=[]
            for j in range(7):
                u=(j-3)/3
                roll=(.38*(1-u*u)+.085*exp(-u*u*51))*width*th
                v=pos+vec*(u*width*th)+d*roll
                highlight=(.043*abs(u)**4+.028*exp(-u*u*41)+.049*q*q)
                if i%4==2:
                    highlight+=.29*q*sin(pi*q)
                tint=mix(c,rim,highlight)*(.96+.055*u+.032*cos(i*8.7+2*q))
                ring.append(m.point(v,tint))
            if last:
                m.bridge(last,ring,True,False)
            last=ring


# Each clump has its own silhouette. The sparse lower stalks leave the stone
# pedestal and bronze cuffs visible between the leaves in the side views.
rose=[
 (-33.6,7.12,4.16,-.06,[(.78,.64,.65,.025,-9),(1.2,-.61,.84,.058,-5),
 (1.24,.52,.97,.081,27),(1.69,.26,1.23,.049,-27),(2.37,-.99,.14,.08,-9),
 (1.85,.87,.38,.058,6),(2.24,.51,1.07,.068,36),(2.51,.77,.87,.073,-18),
 (2.19,.77,.37,.055,21),(2.51,.66,.59,.05,-34)]),
 (-28.2,7.08,4.61,.054,[(.82,-.10,1.36,.125,20),(.89,.54,1.02,.104,48),
 (1.42,-.49,.86,.068,28),(1.58,.84,.44,.032,-22),
 (1.89,-.68,.53,.052,-37),(2.21,.41,.91,.072,21),(2.54,.32,.77,.076,-35),
 (1.53,-.42,.98,.063,-29),(2.13,-.62,.91,.038,32),(1.11,.14,.94,.07,8)]),
 (17.6,7.18,4.28,-.114,[(.74,.83,.56,.021,7),(1.15,-.81,.83,.042,31),
 (1.31,.69,.98,.061,23),(1.56,-.77,.44,.064,-17),(1.92,.44,.83,.047,12),
 (2.39,-.89,.08,.07,-5),(2.58,.62,.75,.045,3),(1.78,.85,.51,.042,35)]),
 (24.5,7.08,4.64,-.016,[(.83,.92,.93,.023,-24),(1.19,-1.03,.94,.027,17),
 (1.29,-.25,1.23,.098,24),(1.61,.62,.86,.069,35),(1.97,-.88,.44,.037,-29),
 (2.14,.78,.49,.069,-41),(2.25,.34,.86,.047,26),
 (1.42,-.92,.98,.041,-5),(2.52,-.78,.96,.052,-22),(1.78,.63,.69,.068,35)]),
 (30.4,7.25,4.41,.27,[(.88,.70,.9,.047,15),(1.19,-.69,.86,.06,26),
 (1.25,.51,.70,.059,20),(1.82,-.61,.36,.046,-21),(2.09,.55,.57,.035,33),
 (2.35,-.23,.91,.06,26),(1.93,-.52,1.16,.087,31),
 (2.12,-.71,.82,.067,6),(1.04,-.73,.55,.029,-11),(2.63,-1.07,.65,.079,3)])]
for i,(a,r,h,lean,leaves) in enumerate(rose):
    m=Mesh()
    p=polar(a,r,-.018)
    bamboo(m,p,h,90,V((lean,0,.13)),leaves)
    m.finish('Rose fan %02d'%i,'Bamboo')
    shadows.append((p,.17))
for i,a in enumerate([64,69,124,150,174,211,229,249,269]):
    m=Mesh()
    p=polar(a,rand(6.23,6.79),-.02)
    bamboo(m,p,rand(3.56,4.75),a+90,polar(a,.35),
           [(.8+.24*j,(-1)**j*rand(.41,.94),rand(.48,.97),rand(.026,.082),rand(-55,55))
            for j in range(8)])
    m.finish('Rose bamboo %02d'%i,'Bamboo')
    shadows.append((p,.19))

# Tufts follow the contour of the sand. Leave the centre and stone steps open.
for i,(a,r,heights) in enumerate([
    (-44.6,6.37,[1.53,.84,.69,1.45,1.74,1.25]),(-36.2,7,[1.54,1.46,1.88]),
    (-19.6,7.11,[.72,1.44,.87,2.14,2.06,.63,.48,.38]),
    (28.4,6.78,[.69,1.27,2.17,1.88,2.13,1.31,1.79,2.24,1.63]),
    *[(a,6.68,[rand(.6,2.14) for _ in range(6)]) for a in [62,69,118,130,160,176,214,251,275,267]]]):
    m=Mesh()
    for j,h in enumerate(heights):
        p=polar(a+(j-(len(heights)-1)/2)*.8,r+rand(-.19,.16),-.034)
        width,phase,lean,twist=rand(.036,.079),rand(-pi,pi),rand(-.23,.22),rand(100,310)
        if i==3 and j==4:
            width,phase,lean,twist=.085,1.62,.156,156
        if i==2 and j==3:
            width,twist=.059,127
        ribbon(m,p,h,width,phase,lean,twist)
        shadows.append((p,.14))
    m.finish('Ribbon kelp %02d'%i,'Kelp')

palettes=[('263d7c','15c8d5'),('1f3372','3b73c9'),('264485','1ec5c3'),('3a468b','dc5cab')]
def branch(m,p,d,w,c,level):
    end=p+d
    axis=polar(rand(0,360))
    def tint(y):
        return mix(*c,.035+.89*min(1,y/.56))
    path=[p.lerp(end,k/6)+axis*(d.length*.116*sin(pi*k/6)) for k in range(7)]
    m.tube(path+[end+d.normalized()*w*.23],[w*(1-.23*k/6) for k in range(7)]+[w*.63],
           [tint(v.y) for v in path]+[mix(tint(end.y),'99ecff',.57)],12,True)
    if level:
        for s in [-1,1]:
            # Root the offshoot on the actual curved parent centreline.
            along=rand(.55,.79)*6
            k=int(along)
            origin=path[k].lerp(path[k+1],along-k)
            branch(m,origin,(axis*(s*rand(.22,.46))+up*rand(.27,.61))*d.length,w*.64,c,level-1)


def sponge(m,q,d,w,palette):
    # Open mouth with a bright rolled rim and shaded interior.
    v=d.normalized()
    a=v.cross(right).normalized()
    b=v.cross(a)
    base,tip=palette
    lip=mix(tip,'bbf6ff',.46)
    path=[(0,.68,base),(.36,.81,mix(base,tip,.21)),(.78,.965,mix(base,tip,.71)),
          (.96,1,tip),(1,.925,lip),(1,.743,lip),(.96,.664,mix(base,tip,.43)),
          (.84,.625,base),(.48,.41,'122e53')]
    last=None
    for y,r,c in path:
        ring=[]
        for j in range(16):
            t=tau*j/16
            pos=q+d*y+(a*cos(t)+b*sin(t))*w*r+v*(.049*w*sin(3*t)*y)
            ring.append(m.point(pos,color(c)*(.965+.065*cos(t*4))))
        if last is not None:
            m.bridge(last,ring,True)
        else:
            m.face(ring[::-1])
        last=ring
    m.face(last)


# Hand placed fork corals and sponge tubes, including the small pink and navy
# pair revealed when the dancer steps away at 03:44.
for i,(a,r,h,idx) in enumerate([
    (-38,6.98,.46,0),(-30,7.07,.126,2),(-28.1,7.02,.34,0),(-26,7.16,.135,2),
    (-24.7,7.18,.76,0),(-23.6,7.11,.46,2),(-15.7,7.43,.31,2),(-14,7.41,.63,1),
    (-12.6,7.51,.18,0),(7.3,7.35,.56,3),(10.5,7.32,.63,1),(10.75,7,.22,0),
    (13.8,7.34,.71,0),(14.5,7.43,.98,1),(16.4,7.24,.7,1),(18.7,7.08,.33,0),
    (22.4,7.1,.195,1),(30.4,6.75,.094,2),(31,6.7,.204,0),(34.5,6.67,.267,0),(35.45,6.7,.119,2)]):
    m=Mesh()
    p=polar(a,r,-.022)
    if h>.47:
        for j in range(3):
            q=p+polar(j*120,.08)
            d=up*h*([.83,.44,.32][j])+polar(j*120+32,.12)
            branch(m,q,d,.051 if idx!=3 else .032,palettes[idx],2 if j==0 else 1)
    else:
        for j in range(6):
            q=p+polar(j*60,.066)
            d=polar(j*60,rand(.018,.081),h*(1 if j==0 else rand(.42,.92)))
            w=min(h*.27,.048)*rand(.64,1.1)
            sponge(m,q,d,w,palettes[idx])
    shadows.append((p,.23))
    m.finish('Lagoon coral %02d'%i,'Reef')

for i,a in enumerate([58,63,73,79,95,101,106,119,129,136,151,170,179,192,212,228,238,246,259,266,273,279]):
    m=Mesh()
    offset=.58 if a in [95,101,119,129,259] else .21 if a==58 else 0
    p=polar(a,rand(5.91,6.28)-offset,-.028)
    idx={9:3,13:1,16:0,20:0,-15:1,36:0,101:3}.get(a,rng.choice([0,0,1,2]))
    for j in range(rng.randint(4,8)):
        q=p+polar(rand(0,360),rand(.018,.24))
        height=rand(.19,.56) if a in [-23,-15,9,13,16,79,95,101,129,170,259] else rand(.067,.245)
        branch(m,q,polar(rand(0,360),height*rand(.13,.56),height),rand(.03,.063),
               palettes[idx],2 if height>.36 else 0)
        shadows.append((q,.14))
    m.finish('Coral %02d'%i,'Reef')

# Larger paired fans in the side view beyond the shrine.
m=Mesh()
saved=rng.getstate()
for a,h,idx in [(88,.73,2),(91,.43,3)]:
    for j in range(3):
        p=polar(a,5.58,-.03)+polar(j*120,.073)
        branch(m,p,up*h*(1-.23*j)+polar(j*106,.16),.048,palettes[idx],2)
        shadows.append((p,.21))
rng.setstate(saved)
m.finish('Sea fans','Reef')

# Distant cliffs, weathered pillars and fallen lintels beyond the shelf.
m=Mesh()
for j in range(69):
    a=rand(0,360)
    r=rand(18,36)
    p=polar(a,r,-2.9)
    h=rand(3.1,11.4)
    w=rand(1.5,5)
    m.lathe(p,[(0,w*1.3),(h*.42,w),(h*.82,w*.72),(h,w*.15)],'264573',7,False)
for a in [86,129,226,273]:
    for i in range(4):
        h=5.25 if i in [0,3] else rand(1.9,4.65)
        m.lathe(polar(a+6*i,15.9,-2.85),[(0,.68),(.36,.54),(h,.47),(h+.16,.6)],'284778',9,False)
    arc(m,a-3,a+21,15.9,1.05,2.53,2.96,'34507b')
# A distant outcrop framed by the broken lintel in the wide left view.
m.lathe(polar(-39,15.5,-2.91),
        [(0,3.84),(2.17,2.61),(3.13,1.77),(5.22,.77),(7.87,1.52),(10.31,2.81)],
        '1c3865',8,False)
# Low, staggered ruins behind the opening, below the top of the coral.
for a in [-23,-7,12,28]:
    for i in range(4):
        m.lathe(polar(a+4*i,16.4,-2.8),[(0,.39),(2.46,.36)],'264673',8,False)
    arc(m,a-1,a+13,16.4,1.17,-.36,-.14,'325789')
m.finish('Sunken skyline','Distance')


# Generate a single continuous UV field for the floor, including contact shade.
def sand_map():
    size=1536
    axis=np.linspace(-8.52,8.52,size,dtype=np.float32)
    x,z=axis[None,:],-axis[:,None]
    a=np.arctan2(x,-z)
    r=np.sqrt(x*x+z*z)
    # Layer non-periodic sand grain at six scales. The light patch is anchored
    # on the shelf, so it still reads as a pool of light from the other side.
    gen=np.random.default_rng(2323)
    def grain(n):
        u=(np.arange(size,dtype=np.float32)+.5)*n/size
        i=np.floor(u).astype(int)
        t=u-i
        t=(t*t*(3-2*t)).astype(np.float32)
        g=gen.normal(size=(n+1,n+1)).astype(np.float32)
        rows=g[:,i]*(1-t)+g[:,i+1]*t
        return rows[i]*(1-t[:,None])+rows[i+1]*t[:,None]
    noise=.54*grain(29)+.28*grain(64)+.16*grain(120)+.11*grain(256)+.078*grain(496)+.053*grain(820)
    def ramp(v):
        return np.clip(v,0,1)[:,:,None]
    def col(s):
        return np.array(linear(s),dtype=np.float32)[None,None,:]
    field=np.exp(-.132*(x-.73)**2-.052*(z+.6)**2)
    c=col('879dc7')+(col('cee1f6')-col('879dc7'))*ramp(field*1.165)
    c*=1+.081*noise[:,:,None]+.015*grain(771)[:,:,None]
    reef=col('62d8ff')*(1+.166*noise[:,:,None]-.53*ramp((r-5.012)*.36))
    reef*=1-np.array([.32,.23,.15])*ramp((-x-1.03)*.45)
    reef+=np.array([.017,.013,.118])*ramp((r-5.9)*.82)
    edge=r+.178*noise+.19*np.sin(9*a)+.062*grain(712)
    c+=(reef-c)*ramp((edge-4.42)*4.3)
    # Asymmetric arrow and split band inlaid in the pale centre of the stage.
    angle=np.abs((a+.013)%(pi/4)-pi/8)
    stroke=r+.19*ramp((angle-.159)*17)[:,:,0]
    stripe=(np.abs(stroke-4.24)<.128)|(np.abs(stroke-4.47)<.041)
    motif=stripe & (angle<.221) & ((a>1.09)|(a< -1.57))
    hook=z+3.515-.45*np.abs(x+2.12)
    motif|=(np.abs(x+2.12)<.506)&((np.abs(hook)<.111)|(np.abs(hook-.205)<.034))
    line=z+3.82-.126*np.abs(x-2.39)
    motif|=(x>1.03)&(x<4.33)&((np.abs(line)<.185)|(np.abs(line-.32)<.061))
    c+=(col('93efff')-c)*motif[:,:,None]*.54
    shadow=np.ones((size,size),np.float32)
    for p,w in shadows:
        u,v=int((p.x+8.52)*size/17.04),int((8.52-p.z)*size/17.04)
        k=int(w*size/8.52)+1
        i,j=slice(max(0,v-k),v+k+1),slice(max(0,u-k),u+k+1)
        d=((x[:,j]-p.x)**2+(z[i,:]-p.z)**2)/(w*w)
        shadow[i,j]*=1-.63*np.exp(-1.68*d)
    c*=np.maximum(shadow,.29)[:,:,None]
    image=bpy.data.images.new('Sand inlay',width=size,height=size,alpha=False)
    rgb=np.clip(c,0,1)**(1/2.2)
    image.pixels.foreach_set(np.concatenate([rgb,np.ones_like(rgb[:,:,:1])],axis=-1).flatten())
    image.pack()
    ob=bpy.data.objects['Dance floor']
    mesh=ob.data
    uv=mesh.uv_layers.new()
    for k,loop in enumerate(mesh.loops):
        co=mesh.vertices[loop.vertex_index].co
        uv.data[k].uv=(co.x/17.04+.5, co.y/17.04+.5)
    mesh.color_attributes.remove(mesh.color_attributes['Tint'])
    nt=materials['Sand'].node_tree
    tex=nt.nodes.new('ShaderNodeTexImage')
    tex.image=image
    tex.location=(-470,-50)
    nt.links.new(tex.outputs['Color'],nt.nodes.get('Principled BSDF').inputs['Base Color'])
sand_map()

def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)


def blend(a,b,w):
    def rgb(c):
        return np.frombuffer(bytes.fromhex(c),dtype='uint8').astype('f')/255 if isinstance(c,str) else c
    return rgb(a)+(rgb(b)-rgb(a))*smooth(w)[...,None]


def noise(x,y):
    return (.37*np.sin(x*4.73+np.sin(y*3.3))+.24*np.sin(y*6.8+x*2.93+np.cos(x*5.4))
            +.21*np.sin(13*x+7.7*y+np.cos(12*y))+.11*np.sin(y*25-21*x)+.07*np.cos(x*42+y*29))


class Painted(Mesh):
    """Local UV charts for the moving parts. Unmapped trim uses a white swatch."""
    def __init__(self):
        super().__init__()
        self.uv={}

    def chart(self,start,f):
        for i in range(start,len(self.v)):
            x,z,y=self.v[i]
            self.uv[i]=f(x,y,-z)

    def bake(self,name,kind,albedo,roughness):
        ob=self.finish(name,kind)
        me=ob.data
        uv=me.uv_layers.new()
        for i,loop in enumerate(me.loops):
            uv.data[i].uv=self.uv.get(loop.vertex_index,(.013,.013))
        h,w=albedo.shape[:2]
        albedo[:int(h*.033),:int(w*.033)]=1
        image=bpy.data.images.new(kind+' markings',width=w,height=h,alpha=False)
        rgba=np.ones((h,w,4),np.float32)
        rgba[:,:,:3]=np.clip(albedo,0,1)
        image.pixels.foreach_set(rgba.ravel())
        image.pack()
        nt=materials[kind].node_tree
        tex=nt.nodes.new('ShaderNodeTexImage')
        tex.location=(-810,-110)
        tex.image=image
        vc=next(n for n in nt.nodes if n.type=='VERTEX_COLOR')
        vc.location=(-800,220)
        mul=nt.nodes.new('ShaderNodeMixRGB')
        mul.blend_type='MULTIPLY'
        mul.inputs[0].default_value=1
        mul.location=(-450,205)
        nt.links.new(tex.outputs[0],mul.inputs[1])
        nt.links.new(vc.outputs[0],mul.inputs[2])
        bs=nt.nodes.get('Principled BSDF')
        nt.links.new(mul.outputs[0],bs.inputs['Base Color'])
        bs.inputs['Roughness'].default_value=roughness
        return ob


def butterfly_map():
    # The dark blue bar is at the eye, the red-edged fan and ocellus aft.
    x,y=np.meshgrid(np.linspace(-.18,.18,1024,dtype='f'),np.linspace(-.115,.115,640,dtype='f'))
    w=x+.16*y-.86*y*y+.0011*noise(x*37,y*37)
    c=blend('ef9a29','ffc74e',(w+.093)*32)
    c=blend(c,'42404b',(w+.062)*157)
    c=blend(c,'867484',(w+.039)*64)
    c=blend(c,'ffe6e0',(w+.02)*58)
    c=blend(c,'138d92',(w-.002)*48)
    c=blend(c,'075570',(w-.024)*96)
    c=blend(c,'90e0d7',(w-.033)*58)
    c=blend(c,'f2ffff',(w-.052)*61)
    c=blend(c,'10263c',(w-.076)*320)
    c=blend(c,'fffbe2',(w-.091)*266)
    # Overlapping scale rows, fine pink rays and a pale turquoise belly.
    u=(x+.09*y)*182
    v=y*227
    scale=np.cos(tau*(u+.11*np.cos(tau*v)+.5*(np.floor(v)%2)))
    ribs=np.cos(w*1140+np.sin(y*37))**8
    c*=1+(.052*scale+.035*noise(x*71,y*71)-.15*ribs*np.exp(-((w+.006)/.024)**2))[...,None]
    c=blend(c,'c2eeee',(-y-.019)*17)
    c=blend(c,'fff6c2',(np.abs(y)-.069)*105)
    spot=np.sqrt(((x+.093)/.0088)**2+(y/.0096)**2)
    c=blend(c,'ffe193',(1.51-spot)*2)
    return blend(c,'41241b',(1.11-spot)*5)


def butterfly():
    m=Painted()
    # Rounded disc body and fine, forward projecting snout. Lofted cross
    # sections keep depth through the cheek and taper quickly at the tail.
    sections=spline([(-.108,.005,.002,0),(-.106,.015,.004,.001),(-.097,.031,.008,.002),
        (-.094,.049,.01,.004),(-.088,.062,.013,.004),(-.068,.076,.019,.004),(-.025,.082,.029,.004),
        (.009,.08,.033,.004),(.039,.071,.029,.006),(.063,.053,.021,.004),
        (.079,.035,.015,0),(.09,.019,.011,-.003),(.107,.009,.006,-.003),
        (.124,.005,.004,-.001),(.126,.0004,.0004,0)],5)
    # Keep the loft planes parallel along the body. Tilting the small end
    # rings with the centreline makes the marked tail fold into itself.
    last=None
    for x,h,w,y in sections:
        ring=[m.point(V((x,y+h*cos(tau*i/56),w*sin(tau*i/56))),'ffffff') for i in range(56)]
        if last is not None:
            m.bridge(last,ring,True)
        else:
            m.face(ring[::-1],True)
        last=ring
    m.face(last,True)
    m.chart(0,lambda x,y,z:(.5+x/.36,.5+y/.23))
    # Tail membrane. The dark red border curves around the rays.
    last=None
    for j in range(27):
        t=j/26
        ring=[]
        for i in range(48):
            a=i*tau/48
            u=cos(a)
            y=u*(.009+.033*t)
            x=-.096-t*(.043-.008*u*u)
            c=mix('d37937','ffda79',t*1.33)
            c=mix(c,'943425',(t-.81)*7)
            c*=.91+.09*cos(36*u)
            ring.append(m.point(V((x,y,-sin(a)*(.0036-.00335*t))),c))
        if last:
            m.bridge(last,ring,True)
        last=ring
    m.face(last,True)
    for s in [-1,1]:
        for z,rx,ry,rz,c in [(.014,.0066,.0076,.0036,'baa364'),
                              (.015,.0054,.0062,.0039,'09101d')]:
            m.oval(V((.079,.006,s*z)),(rx,ry,rz),c,24)
        m.oval(V((.081,.008,s*.0188)),(.0013,.0012,.00062),'ffffff',16)
        # Fan-shaped pectoral, tapered leading edge and fine radial ridges.
        last=None
        for j in range(23):
            t=j/22
            ring=[]
            for i in range(32):
                a=tau*i/32
                u=cos(a)
                width=.004*(1-t)+.021*sqrt(max(.0001,sin(pi*t)))
                x=.055-t*(.079-.014*u*u*(1-t*t))
                y=-.0008-.016*t+width*u
                z=.019+.024*t+.009*sin(pi*t)-s*sin(a)*(.0034-.0026*t)
                c=mix('bedcdc','f1ffff',t)
                c*=.94+.06*cos(u*26)
                ring.append(m.point(V((x,y,s*z)),c))
            if last:
                m.bridge(last,ring,True)
            last=ring
        m.face(last,True)
        sweep(m,[(.027,-.045,s*.012,.005,.002),(.01,-.067,s*.014,.008,.0024),
                 (-.022,-.084,s*.015,.0004,.0002)],'bce1ea',up,14,4)
    sweep(m,[(.126,-.001,-.001,.0006,.0006),(.126,-.001,.002,.0006,.0006),
             (.114,-.003,.006,.00025,.00025)],'835a43',up,10,3)
    ob=m.bake('Reef butterflyfish','Fish',butterfly_map(),.34)
    ob.location=blender((3.7,1.42,-4.6))


butterfly()


def plates(x,z):
    # Five vertebral shields flanked by paired costals, with a ring of
    # small marginal plates. The relief and the pigment use the same seams.
    u=x+.022*noise(3.2*x,2.5*z)
    v=np.abs(z)+.021*noise(2.6*z,3.1*x)
    d1=np.full_like(x,100.)
    d2=d1.copy()
    index=np.zeros_like(x)
    for i,(cx,cz) in enumerate([(-.72,0),(-.365,0),(.006,0),(.367,0),(.714,0),
                                (-.57,.46),(-.207,.548),(.204,.546),(.57,.462)]):
        d=(u-cx)**2+.68*(v-cz)**2
        index=np.where(d<d1,i,index)
        d2=np.minimum(d2,np.maximum(d,d1))
        d1=np.minimum(d,d1)
    gap=(np.sqrt(d2)-np.sqrt(d1))*.5
    a=np.arctan2(z,x)
    r=np.hypot(x,z)
    border=r-.854+.013*np.cos(12*a)+.007*noise(3*x,2*z)
    rim=np.abs(np.sin(12*a+.16*np.sin(6*a)))/12
    return np.minimum(abs(border),np.where(border>0,rim,gap)),np.sqrt(d1),border,index


def turtle_map():
    w,h=1536,1024
    def field(width,height):
        return np.meshgrid(np.linspace(-1,1,width,dtype='f'),np.linspace(-1,1,height,dtype='f'))
    x,z=field(w,h)
    x*=1.1
    z*=1.1
    gap,d,border,idx=plates(x,z)
    grain=noise(x*12,z*11)
    rings=np.sin(d*185+grain*4+.57*np.sin(x*51))
    body=blend('394551','758480',.51+.33*noise(x*2,z*2)+.18*np.cos(idx*3.72))
    body=blend(body,'94a59c',.36+grain*.38+.13*rings)
    body=blend(body,'8c9f99',border*14)
    body=blend(body,'b9b99f',(.033-gap)*35)
    body=blend(body,'273b4d',(.016-gap)*83)
    body*=1+(.082*grain+.031*rings+.049*noise(x*43,z*31))[...,None]
    body=blend(body,'d9d4b3',(np.hypot(x,z)-.966)*41)
    # Mottling on the face, neck and foreflippers comes from rounded, uneven
    # scales. Keep the narrow pale interstices visible from a grazing angle.
    u,v=field(960,768)
    a=13.7*u+.42*np.sin(9*v)+.23*noise(5*u,6*v)
    b=10.6*v+.37*np.cos(8*u)+.22*noise(8*v,5*u)
    d1=np.full_like(a,100.)
    d2=d1.copy()
    identity=d1.copy()
    for i in [-1,0,1]:
        for j in [-1,0,1]:
            k,l=np.floor(a)+i,np.floor(b)+j
            phase=7.57*k+31.972*l
            dist=(a-k-.5+.41*np.sin(phase*4.3))**2+(b-l-.5+.42*np.cos(phase*1.37))**2
            identity=np.where(dist<d1,phase,identity)
            d2=np.minimum(d2,np.maximum(dist,d1))
            d1=np.minimum(d1,dist)
    line=np.sqrt(d2)-np.sqrt(d1)
    patch=blend('214a63','91b5b9',.59+.44*np.cos(identity)+.15*noise(u*19,v*19))
    skin=blend('c4dcdc',patch,(line-.097-.57*d1)*3.3)
    skin*=1+(.11*noise(u*15,v*15)+.071*noise(u*48,v*49))[...,None]
    skin=blend('e8e5d0',skin,(v+.67)*2.74)
    # Pale segmented plastron.
    a,b=field(576,768)
    seam=np.minimum(abs(b),abs(np.sin((a+.15*b*b*np.sin(a*3))*10))*.1)
    belly=blend('b8bdaf','e4e1d1',seam*71)
    belly*=1+(.076*noise(a*6,b*6)+.042*noise(a*33,b*26))[...,None]
    return np.vstack([body,np.hstack([skin,belly])])


def turtle():
    m=Painted()
    # One cambered carapace with a scalloped, rolled rim and recessed seams.
    nr,na=94,228
    rho,t=np.meshgrid(np.linspace(.001,1,nr),np.arange(na)*tau/na,indexing='ij')
    u,v=rho*np.cos(t),rho*np.sin(t)
    gap,dist,border,idx=plates(u,v)
    height=.004+.142*(1-rho**2)**1.38
    height+=.011*smooth(gap/.04)+.006*np.exp(-(v/.126)**2)
    height+=.007*np.exp(-((rho-.93)/.05)**2)
    height-=.004*np.exp(-(gap/.011)**2)
    last=None
    for j in range(nr+3):
        ring=[]
        row=min(j,nr-1)
        for i in range(na):
            a,b=u[row,i],v[row,i]
            edge=1-.014*abs(sin(12*t[row,i]))**8*rho[row,i]**8
            f=edge*[1,.995,.968,.82][j-row]
            y=height[row,i] if j==row else [-.002,-.011,-.046][j-row-1]
            k=m.point(V((.543*a*f,y,.389*b*f*(1+.115*a))),'ffffff')
            m.uv[k]=(.5+a/2.2,(.5+b/2.2)*4/7)
            ring.append(k)
        if last is None:
            m.face(ring[::-1],True)
        else:
            m.bridge(last,ring,True)
        last=ring
    m.face(last,True)
    i=len(m.v)
    m.oval(V((-.003,-.029,0)),(.512,.116,.359),'ffffff',104,rings=40)
    # The hidden upper skin of the belly must stay below recessed scutes,
    # including the narrower rear of the carapace.
    for k in range(i,len(m.v)):
        x,z,y=m.v[k]
        m.v[k]=(x,z*(1+.115*x/.543),min(y,-.029)+.21*max(0,y+.029))
    m.chart(i,lambda x,y,z:(.8125+x*.329,.786+z*.516))
    # Long, low neck, domed crown and a short curved beak.
    rows=[(.323,-.063,.079,.101),(.466,-.068,.066,.091),(.532,-.061,.061,.071),
          (.558,-.043,.066,.068),
          (.602,-.023,.072,.074),(.65,-.003,.089,.086),(.702,.011,.087,.086),
          (.757,.009,.068,.07),(.782,.004,.049,.046),(.793,-.005,.022,.02),
          (.791,-.016,.002,.002)]
    last=None
    for x,y,h,w in spline(rows,8):
        ring=[]
        for k in range(88):
            a=k*tau/88
            top=cos(a)
            ridge=.002*sin(192*x+top*2)*exp(-((x-.542)/.052)**2)
            p=V((x,y+(h+ridge)*top,(w+ridge)*sin(a)))
            q=m.point(p,'ffffff')
            m.uv[q]=(.136+(x-.32)*.583,.632+.237*(.5+np.arcsin(top)/pi))
            ring.append(q)
        if last:
            m.bridge(last,ring,True)
        else:
            m.face(ring[::-1],True)
        last=ring
    m.face(last,True)
    for s in [-1,1]:
        for z,rx,ry,rz,c in [(.077,.024,.023,.012,'436572'),(.084,.018,.017,.009,'b5a678'),
                              (.088,.015,.015,.008,'0c1924')]:
            m.oval(V((.723,.025,s*z)),(rx,ry,rz),c,32)
        m.oval(V((.728,.031,s*.095)),(.0036,.0036,.0019),'f8ffff',18)
        m.oval(V((.779,.034,s*.023)),(.004,.003,.005),'304551',18)
        sweep(m,[(.695,-.024,s*.076,.0006,.0007),(.736,-.034,s*.074,.003,.002),
                 (.768,-.032,s*.054,.003,.0025),(.787,-.027,s*.024,.002,.002),
                 (.791,-.024,0,.001,.001)],'344652',up,12)
        # Front hydrofoils sweep back at the tips. The smaller rear paddles
        # are distinct meshes within the same indexed primitive.
        for fore in [True,False]:
            rows=([( .334,-.047,.166,.069,.053),(.365,-.052,.286,.108,.047),
                   (.392,-.055,.413,.121,.036),(.36,-.062,.574,.114,.029),
                   (.276,-.067,.754,.091,.02),(.168,-.065,.918,.053,.012),
                   (.103,-.054,.972,.017,.005),(.087,-.05,.981,.001,.001)]
                  if fore else [(-.317,-.057,.118,.074,.032),(-.426,-.06,.21,.085,.028),
                                (-.539,-.057,.263,.085,.019),(-.612,-.052,.296,.048,.011),
                                (-.645,-.049,.307,.001,.001)])
            start=len(m.v)
            sweep(m,[(x,y,z*s,w,h) for x,y,z,w,h in rows],'ffffff',right,40,8)
            for i in range(start,len(m.v)):
                x,z,y=m.v[i]
                z=abs(z)
                m.uv[i]=(.045+z*.552,.595+(x+.018 if fore else x+.72)*.61)
    sweep(m,[(-.411,-.042,0,.035,.033),(-.52,-.052,0,.018,.018),(-.604,-.055,0,.0005,.0006)],
          '8aaba7',up,22)
    ob=m.bake('Spotted sea turtle','Turtle',turtle_map(),.375)
    ob.location=blender((-2.17,2.05,-8.87))


turtle()



# One authoring camera, matching the vertical field of view of the album.
fov=32
pitch=-.075
camera=bpy.data.cameras.new('Default')
camera.lens=18/(16/9*tan(radians(fov)/2))
cam=bpy.data.objects.new('Default',camera)
scene.collection.objects.link(cam)
cam.location=blender((0,1.055,4.2))
cam.rotation_euler=(pi/2+pitch,0,0)
scene.camera=cam
scene.render.resolution_x=2560
scene.render.resolution_y=1440
scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('Lagoon')
scene.world.color=(.37,.52,.84)
scene.view_settings.view_transform='Standard'
scene.render.engine='CYCLES'
scene.cycles.samples=16
sun=bpy.data.lights.new('Filtered sunlight','SUN')
sun.energy=1.85
sun.angle=.22
ob=bpy.data.objects.new('Filtered sunlight',sun)
scene.collection.objects.link(ob)
ob.rotation_euler=(.39,-.35,-.29)
bpy.context.preferences.filepaths.save_version=0
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.shading.color_type='VERTEX'
        area.spaces.active.overlay.show_overlays=False
bpy.ops.wm.save_as_mainfile(filepath=str(root/'blender/23.blend'),compress=True)
bpy.ops.export_scene.gltf(filepath=str(root/'models/23.glb'),export_format='GLB',
                         export_vertex_color='ACTIVE',export_animations=False,
                         export_cameras=False,export_lights=False,export_yup=True)
pose={'position':[0,1.055,4.2],'quaternion':[sin(pitch/2),0,0,cos(pitch/2)],'fov':fov}
(root/'models/23.json').write_text(json.dumps({'camera':pose},indent=2)+'\n', encoding='utf8')
