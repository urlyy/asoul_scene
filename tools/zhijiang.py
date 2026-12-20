"""Scene 24. Run zhijiang_sign.py then blender -b -P tools/zhijiang.py.
Metres, Z up. The origin is below the reference lens. Water is at z=0.
The baked colours are per surface corner, with a shared palette for both exports.
"""
from pathlib import Path
from math import pi, tau, cos, sin, atan, exp, sqrt
from random import Random
import json
import sys

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from export_scenes import camera_meta

rng=Random(924)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.name='24'
scene.render.resolution_x,scene.render.resolution_y=1920,1080
scene.render.resolution_percentage=100
scene.view_settings.view_transform='Standard'
scene.render.engine='CYCLES'
scene.cycles.samples=4
scene.world=bpy.data.worlds.new('海天')
scene.world.color=(.28,.57,.89)

def paint(name,tex=None):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    tree=mat.node_tree
    tree.nodes.clear()
    out=tree.nodes.new('ShaderNodeOutputMaterial')
    if tex:
        base=tree.nodes.new('ShaderNodeTexImage')
        base.image=bpy.data.images.load(str(ROOT/'.work/zhijiang'/tex))
        base.image.pack()
        base.image.filepath='//'+tex
    else:
        base=tree.nodes.new('ShaderNodeVertexColor')
        base.layer_name='Light'
    base.location=(-350,0)
    tree.links.new(base.outputs['Color'],out.inputs['Surface'])
    return mat

surface=paint('Station')
steel=paint('CastSteel')
cedar=paint('Cedar','cedar.jpg')
zinc=paint('Zinc','zinc.jpg')
concrete=paint('Bollard','bollard.jpg')
sleeve=paint('Sleeve','sleeve.jpg')
label=paint('Enamel','board.png')
water=paint('Tide')
sky=paint('Horizon')
lamp=paint('Opal')
lamp['glow']=1.32

def rgb(c):
    return tuple(bytes.fromhex(c)) if isinstance(c,str) else c

def tone(c,k):
    return tuple(v*k for v in rgb(c))

def group(name):
    global collection
    collection=bpy.data.collections.new(name)
    scene.collection.children.link(collection)

def link(name,data):
    ob=bpy.data.objects.new(name,data)
    collection.objects.link(ob)
    return ob

# Keep the major components independently editable, batching bolts, leaves and sleepers.
points,faces,colors,uv=[],[],[],[]
def finish(name,mat=surface):
    data=bpy.data.meshes.new(name)
    data.from_pydata(points,[],faces)
    data.materials.append(mat)
    if uv:
        layer=data.uv_layers.new(name='Surface UV')
        layer.data.foreach_set('uv',np.array(uv,np.float32).ravel())
    else:
        attr=data.color_attributes.new(name='Light',type='FLOAT_COLOR',domain='CORNER')
        color=np.clip(np.asarray(colors,dtype=np.float32)/255.,0.,1.)
        rgba=np.ones((len(color),4),np.float32)
        rgba[:,:3]=np.where(color<.04045,color/12.92,((color+.055)/1.055)**2.4)
        attr.data.foreach_set('color',rgba.ravel())
    data.update()
    ob=link(name,data)
    for arr in [points,faces,colors,uv]: arr.clear()
    return ob

def face(ids,c,shade=True):
    faces.append(ids)
    if c is None: return
    if shade:
        a,b,d=(Vector(points[i]) for i in ids[:3])
        n=(b-a).cross(d-a).normalized()
        c=tone(c,.82+.21*n.z+.13*n.x-.105*n.y+.12*max(0,n.dot(Vector((.55,-.42,.72))))**12)
    colors.extend([rgb(c)]*len(ids))

def quad(ps,c):
    i=len(points)
    points.extend(ps)
    face((i,i+1,i+2,i+3),c,False)

def loft(rows,c,cap=True):
    n=len(rows[0])
    i=len(points)
    for row in rows: points.extend(row)
    if cap: face(tuple(range(i+n-1,i-1,-1)),c)
    for j in range(len(rows)-1):
        for k in range(n):
            a,b=i+k,i+(k+1)%n
            face((a,b,b+n,a+n),c)
        i+=n
    if cap: face(tuple(range(i,i+n)),c)

def rounded(a,b,r):
    if not r: return [(-a,-b),(a,-b),(a,b),(-a,b)]
    r=min(r,a*.99,b*.99)
    return [(x*(a-r)+r*cos((i+j/3)*pi/2),y*(b-r)+r*sin((i+j/3)*pi/2))
            for i,(x,y) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]) for j in range(4)]

def box(x,y,z,w,d,h,c,r=0,axis=2):
    # Round in the cross-section normal to the extrusion.
    a,b,t=[(d,h,w),(h,w,d),(w,d,h)][axis]
    section=rounded(a/2,b/2,r)
    def xyz(u,v,s):
        p,q,l=((s,u,v),(v,s,u),(u,v,s))[axis]
        return (x+p,y+q,z+l)
    loft([[xyz(u,v,s) for u,v in section] for s in (-t/2,t/2)],c)

def rod(a,b,r,c,n=10,r2=None):
    a,b=Vector(a),Vector(b)
    w=(b-a).normalized()
    u=w.orthogonal().normalized()
    v=w.cross(u)
    rim=[u*cos(i*tau/n)+v*sin(i*tau/n) for i in range(n)]
    loft([[p+e*radius for e in rim] for p,radius in [(a,r),(b,r if r2 is None else r2)]],c)

def pole(x,y,z1,z2,r,c,n=12,r2=None):
    rod((x,y,z1),(x,y,z2),r,c,n,r2)

def beam(a,b,w,d,c):
    # Rectangular beam in the vertical XZ plane.
    a,b=Vector(a),Vector(b)
    u=Vector((0,d/2,0))
    v=(b-a).normalized().cross(Vector((0,1,0)))*w/2
    loft([[p-u-v,p+u-v,p+u+v,p-u+v] for p in (a,b)],c)

def cable(a,b,sag,r,c,n=24):
    a,b=Vector(a),Vector(b)
    prev=a
    for k in range(1,n+1):
        t=k/n
        end=a.lerp(b,t)-Vector((0,0,4*t*(1-t)*sag))
        rod(prev,end,r,c,6)
        prev=end

iron='505865'
dark='263342'
silver='adb4ba'
bolt='83909d'
yellow='d4a72b'
black='101b28'

def grid(xs,ys,z,fn):
    # Shared vertices and a continuous colour field across the entire deck.
    base=len(points)
    width=len(xs)
    palette=[]
    for y in ys:
        for x in xs:
            points.append((x,y,z))
            palette.append(fn(x,y))
    for j in range(len(ys)-1):
        for k in range(width-1):
            i=j*width+k
            ids=(i,i+1,i+1+width,i+width)
            faces.append(tuple(base+a for a in ids))
            colors.extend([palette[a] for a in ids])

def timber_plank(cx,cy,cz,index,depth,height,tilt=0):
    # UVs follow the section around its rolled edges. Keep both faces usable from behind.
    start=len(points)
    section=rounded(depth*.5,height*.5,.008)
    n=len(section)
    for end in (-1,1):
        for d,h in section:
            points.append((cx+end*.947,cy+d*cos(tilt)+h*sin(tilt),cz+h*cos(tilt)-d*sin(tilt)))
    def tex(u,t):
        return (.009+.982*u,1-(index+.138+.724*t)/12)
    for i,(d,h) in enumerate(section):
        j=(i+1)%n
        d2,h2=section[j]
        face((start+i,start+j,start+n+j,start+n+i),None)
        if abs(d-d2)>abs(h-h2):
            a,b=d/depth+.5,d2/depth+.5
        else:
            a,b=.5-h/height,.5-h2/height
        uv.extend((tex(0,a),tex(0,b),tex(1,b),tex(1,a)))
    for k in (0,1):
        ids=list(range(n))
        if not k: ids.reverse()
        face(tuple(start+k*n+i for i in ids),None)
        uv.extend(tex(k*.96+.02+section[i][0]*.12,.5-section[i][1]/height) for i in ids)


def arm_curve(x,controls,r,c):
    a,b,d,e=[Vector((x,y,z)) for y,z in controls]
    sections=[]
    for i in range(29):
        t=i/28
        p=a*(1-t)**3+b*(3*t*(1-t)**2)+d*(3*t*t*(1-t))+e*t**3
        tangent=((b-a)*(1-t)**2+2*t*(1-t)*(d-b)+(e-d)*t*t).normalized()
        v=tangent.cross(Vector((1,0,0)))
        sections.append([p+v*h+Vector((w,0,0)) for w,h in rounded(r,.69*r,.012)])
    loft(sections,c)


def armrest(a,side):
    # Short rounded palm rest, flared socket, and a single collared upright.
    # The open space under the grip is clear through to the other side.
    x=a-side*.014
    rows=[]
    for y,z,w,h in [
            (18.831,1.483,.008,.006),(18.836,1.483,.024,.018),
            (18.846,1.482,.036,.025),(18.859,1.482,.043,.028),
            (18.888,1.484,.046,.029),(18.923,1.484,.046,.033),
            (18.964,1.481,.045,.038),(19.015,1.476,.043,.042),
            (19.06,1.471,.042,.042),(19.101,1.464,.04,.041),
            (19.157,1.455,.038,.039),(19.195,1.449,.034,.035),
            (19.221,1.445,.028,.023),(19.228,1.444,.021,.01)]:
        rows.append([(x+u,y,z+v) for u,v in reversed(rounded(w,h,.018))])
    for i,(row,nxt) in enumerate(zip(rows,rows[1:])):
        loft([row,nxt],['a19c98','928d8a','77737a','6e6971'][min(3,i)],False)
    for row,c in [(rows[0][::-1],'a39b95'),(rows[-1],'575867')]:
        start=len(points)
        points.extend(row)
        face(tuple(range(start,len(points))),c,False)
    # Turned beads on the slim front leg and the small web under the cap.
    y=18.908
    for z1,z2,r1,r2,c in [
            (1.327,1.37,.019,.02,'7b7b85'),(1.37,1.38,.02,.029,'62626f'),
            (1.38,1.394,.03,.03,'a6a4ab'),(1.394,1.403,.029,.021,'797580'),
            (1.403,1.428,.021,.026,'625e6e'),(1.428,1.47,.026,.041,'575868')]:
        pole(x,y,z1,z2,r1,c,20,r2)
    arm_curve(x,[(y,1.411),(y+.012,1.474),(y+.107,1.447),(y+.169,1.439)],.032,'545565')
    arm_curve(x,[(y,1.338),(y,1.273),(18.97,1.269),(19.041,1.269)],.019,'84818a')
    arm_curve(x,[(19.041,1.269),(19.125,1.269),(19.174,1.274),(19.174,1.354)],.019,'746e79')
    arm_curve(x,[(19.174,1.354),(19.174,1.395),(19.158,1.42),(19.204,1.445)],.022,'646473')
    rod((x,19.186,1.444),(a,19.247,1.438),.032,'515365',14)


def bench(x):
    charcoal='404658'
    for side in (-1,1):
        a=x+side*.951
        # Splayed feet and the cast side frame carry both seat and armrest.
        for sy in (-1,1):
            b=18.965+sy*.214
            rod((a,b,.769),(a,18.965+sy*.141,1.147),.021,charcoal,12,.035)
            box(a,b,.778,.067,.093,.031,'303848',.012)
            pole(a,b,.777,.834,.026,iron,12,.023)
        arm_curve(a,[(18.802,1.153),(18.914,1.127),(19.208,1.079),(19.255,1.342)],.032,'475061')
        arm_curve(a,[(19.147,1.115),(19.182,1.307),(19.324,1.671),(19.317,1.822)],.027,'596074')
        armrest(a,side)
        # Rounded metal edge follows the two front boards down to the side rail.
        box(a,18.984,1.2,.054,.388,.135,'686875',.026,0)
        cap=[(18.706,1.172),(18.718,1.154),(18.751,1.149),
             (18.851,1.149),(18.862,1.194),(18.853,1.255),
             (18.822,1.276),(18.784,1.281),(18.755,1.277),
             (18.734,1.265),(18.719,1.245),(18.711,1.217)]
        loft([[(u,d,z) for d,z in cap] for u in (a-.028,a+.028)],'807e80')
        arm_curve(a,[(18.714,1.178),(18.705,1.243),(18.738,1.281),
                     (18.801,1.277)],.025,'898888')
        for y,z in [(18.766,1.163),(19.19,1.185),(19.243,1.423),(19.301,1.779)]:
            rod((a-side*.035,y,z),(a+side*.044,y,z),.024,'373e4b',12)
            rod((a+side*.044,y,z),(a+side*.051,y,z),.013,'89919a',8)
        for j in range(7):
            y,z=19.173+.021*j,1.299+.08*j
            box(a,y+.022,z,.041,.065,.035,'535968',.008)
            rod((a,y+.038,z),(a,y-.019,z),.009,'414856',8)
            rod((a,y-.019,z),(a,y-.025,z),.007,'a09b8f',8)
        box(a-side*.021,18.994,1.165,.053,.35,.03,'444958',.011,0)
    rod((x-.95,19.13,1.147),(x+.95,19.13,1.147),.014,'353d48')
    finish('长椅 · 弧形扶手与铸脚',steel)
    for j in range(7):
        timber_plank(x,19.173+.021*j,1.299+.080*j,
                     6-j,.044,.064,.207)
    for j in range(5):
        timber_plank(x,18.767+.096*j,1.255-.018*sin(j*pi/4),7+j,.091,.046,-.022+j*.012)
    timber_plank(x,18.748,1.194,11,.048,.075,.035)
    finish('长椅 · 七根靠背木条与弧面座板',cedar)


def platform():
    group('01 ｜ 岛式站台')
    box(-3.25,19.17,.29,12.2,4.10,.87,'99896f',.04)
    # Leave the top open for the shaded grid to avoid grazing-angle depth conflicts.
    box(-3.25,19.17,.734,12.24,4.14,.054,'c5ae88',.025)
    top_face=faces.pop()
    del colors[-len(top_face):]
    for y in (17.107,21.233):
        box(-3.25,y,.54,12.19,.018,.018,'6e6455')
        box(-3.25,y,.679,12.21,.021,.03,'bda886')
    for side in (-1,1):
        x=-3.25+side*6.1
        end=x+side*1.48
        profile=[(x,.76),(end,.13),(end,-.15),(x,-.15)]
        if side>0: profile.reverse()
        loft([[(a,y,z) for a,z in profile] for y in (21.21,17.13)],'ad997b')
        for y in (17.18,21.15):
            beam((x,y,.765),(end,y,.138),.024,.065,'e4c99a')
    finish('坡道与站台侧墙')
    def shade(x,y):
        glow=exp(-((x+4.5)/4.8)**6-((y-18.6)/1.95)**2)
        col=(150+50*glow,139+39*glow,126+19*glow)
        occlusion=0
        for a in (-4.79,-2.54):
            occlusion+=.36*exp(-((x-a)/1.1)**4-((y-18.95)/.65)**2)
            for s in (-.951,.951):
                occlusion+=.44*exp(-((x-a-s)/.104)**2-((y-18.96)/.41)**2)
        for a in (-7.434,-6.98,-6.5,-1.04):
            occlusion+=.38*exp(-((x-a)/.38)**2-((y-18.89)/.46)**2)
        return tone(col,1-occlusion+rng.uniform(-.004,.004))
    grid(np.linspace(-9.37,2.87,184),np.linspace(17.10,21.24,63),.761,shade)
    for y in (17.29,21.05):
        box(-3.25,y,.764,12.15,.066,.004,'e3c990')
    finish('站台表面 · 灯光与接触阴影')
    for x in (-.25,.55,1.35,2.15,2.78):
        pole(x,20.91,.76,1.84,.024,iron)
        box(x,20.91,.78,.125,.125,.05,bolt)
    for h in (1.02,1.29,1.56,1.83):
        rod((-.28,20.91,h),(2.8,20.91,h),.018 if h<1.8 else .027,iron)
    # The short section behind the first bench crosses the pilot in the
    # low-angle view. Its last post is visible through the legs of the seat.
    for x in (-8.061,-7.258,-5.503):
        pole(x,20.91,.762,1.843,.014,'38424b',10)
        box(x,20.91,.777,.093,.095,.03,'555763',.01)
    for h in (1.02,1.29,1.56,1.83):
        rod((-8.081,20.91,h),(-5.483,20.91,h),.011 if h<1.8 else .014,'37444c',10)
    finish('临海栏杆')
    for x in (-4.79,-2.54):
        bench(x)
    # Preserve the original sleeper tints and the petal layout after moving
    # the shelter to a separate, independently seeded generator.
    rng.getrandbits(3066*32)


def board():
    group('03 ｜ 枝江站搪瓷站牌')
    x,y=1.946,14.58
    for s in (-1,1):
        a=x+s*.987
        pole(a,y,-.15,2.46,.033,'58666c',24)
        pole(a,y,.013,.066,.036,'46565d',20)
        pole(a,y,1.183,1.245,.036,iron,20)
        # Each clip wraps across the tube and overlaps the folded edge of the sign.
        box(a-s*.046,y,1.845,.117,.076,.045,iron,.009,1)
        for k in (-1,1):
            rod((a-s*.074,y+k*.037,1.845),(a-s*.074,y+k*.046,1.845),.011,bolt,10)
        bend=[]
        for k in range(11):
            t=k*pi/20
            row=[]
            for j in range(24):
                phi=s*j*tau/24
                r=.082+.033*cos(phi)
                row.append((x+s*(.905+r*cos(t)),y+.033*sin(phi),2.46+r*sin(t)))
            bend.append(row)
        loft(bend,'626b6e',False)
    rod((x-.906,y,2.542),(x+.906,y,2.542),.033,'656e6e',24)
    rod((x-.987,y,1.21),(x+.987,y,1.21),.024,'5e6867',20)
    for u in (-.58,0,.64):
        for z,top in ((2.51,1),(1.238,-1)):
            a=x+u
            rod((a-.026,y,z+.031*top),(a+.026,y,z+.031*top),.038,'54595c',18)
            box(a,y,z,.048,.089,.092,'555860',.011,1)
            for k in (-1,1):
                rod((a,y+.044*k,z-.026*top),(a,y+.051*k,z-.026*top),.011,'89918f',12)
    finish('站牌 · 氧化弯管与八个卡扣',steel)
    box(x,y,1.864,1.861,.035,1.223,'919b9e',.011,1)
    box(x,y,2.474,1.832,.039,.009,'f0eeeb',.003,0)
    finish('站牌 · 搪瓷卷边')
    for s in (-1,1):
        quad([(x-u*s*.926,y+s*.0196,1.864+v*.604) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]],None)
        uv.extend([(0,0),(1,0),(1,1),(0,1)])
    finish('枝江站 · 双面搪瓷',label)


def track_light(x):
    # Diffuse pools beneath the two lamps, separated by the canopy shadow.
    return .045+.955*(exp(-((x+6.68)/2.45)**2)+exp(-((x-2.54)/2.87)**2))


RAIL_FOOT=.080


def running_rail(y):
    # One rolled section from foot to crown. The wheel tread runs at z=.265.
    # Each row stores the half-width, height and the unlit / lit steel colours.
    section=[
        (.073,RAIL_FOOT,'74798c','cfc0bc'),(.076,.083,'73768a','cdbdb9'),
        (.074,.085,'717387','cab9b6'),(.034,.094,'696d7f','c5b4b1'),
        (.020,.105,'626779','b8aba9'),(.016,.117,'5b6174','afa29e'),
        (.016,.165,'474f61','8e8483'),(.016,.209,'3e4558','6e6a6b'),
        (.019,.228,'404559','6e6b6e'),(.037,.237,'42465a','726e70'),
        (.041,.243,'42475a','726d70'),(.041,.254,'4e5263','80797b'),
        (.039,.260,'6f707e','a79a98'),(.034,.264,'858590','b7a9a5'),
        (0,.265,'858690','b7aba7')]
    ring=section+[(-w,h,a,b) for w,h,a,b in reversed(section[:-1])]
    n=len(ring)
    for j,x in enumerate([-85.75,*np.arange(-14,10.25,.375),64.25]):
        i=len(points)
        t=track_light(x)
        shade=[]
        for w,z,a,b in ring:
            points.append((x,y+w,z))
            bounce=4*t*(1-t)*exp(-((z-.127)/.05)**2)
            shade.append(tuple(u+t*(v-u)+lift*bounce
                               for u,v,lift in zip(rgb(a),rgb(b),(10,7,4))))
        if not j:
            face(tuple(range(i+n-1,i-1,-1)),'5c5660',False)
        else:
            for k in range(n):
                l=(k+1)%n
                faces.append((i-n+k,i-n+l,i+l,i+k))
                colors.extend((prev[k],prev[l],shade[l],shade[k]))
        prev=shade
    face(tuple(range(i,i+n)),'5c5660',False)


def sleeper(x,y,clearance,variation):
    # Extrude one side outline so the vertical steps share edges with the
    # ramps and a single flat seat carries both rails. Keep the underside flat.
    left,right=-clearance,1.335
    inner_left,inner_right=min(left+.215,-.84),right-.215
    tip,peak,base=.009,.099,-.004
    profile=[(left,base),(right,base),(right,tip),(inner_right,peak),
             (inner_right,RAIL_FOOT),(inner_left,RAIL_FOOT),
             (inner_left,peak),(left,tip)]
    t=track_light(x)
    mid=4*t*(1-t)
    warm=tone((119+91*t+21*mid,106+82*t+16*mid,111+57*t+12*mid),variation)
    cool=tone((55+35*t+58*t**4,63+33*t+31*t**4,76+27*t+14*t**4),variation)
    i,n=len(points),len(profile)
    for u in (-.125,.125):
        points.extend((x+u,y+d,z) for d,z in profile)
    face(tuple(reversed(range(i,i+n))),cool,False)
    face(tuple(range(i+n,i+2*n)),cool,False)
    end=tone(cool,.86)
    for j,c in enumerate(['293345',end,warm,cool,tone(warm,.965),cool,warm,end]):
        a,b=i+j,i+(j+1)%n
        face((a,b,b+n,a+n),c,False)


def tracks():
    group('04 ｜ 铁路与道口')
    rolled=paint('RailSteel')
    cast=paint('Sleeper')
    for y in (15.76,23.34):
        for s in (-1,1):
            running_rail(y+s*.72)
        finish('钢轨 · 轨底、轨腰和踏面',rolled)
        centers=[k*.695-(.016 if y==15.76 and k==4 else 0.) for k in range(-122,92)]
        for x in centers:
            limit=1.335
            if y==15.76:
                # Stop short of the concrete footings and clear the sign tube.
                if any(abs(x-a)<.374 for a in (-53,-39,-25,-7.69,3.32,17.6,32,46)):
                    limit=1.012
                if abs(x-4.05)<.534: limit=1.011
            sleeper(x,y,limit,rng.uniform(.979,1.021))
        finish('轨枕 · 双斜端与平底座',cast)
    # Break the planking at each flangeway. Its supports fit between sleepers.
    for first,last in ((0,1),(3,20),(23,25),(27,27)):
        lo,hi=15.77+.319*first-.156,15.77+.319*last+.156
        for k in range(6,15):
            box((k+.5)*.695,(lo+hi)*.5,.018,.168,hi-lo,.162,'4e4c53')
        for i in range(first,last+1):
            box(7.51,15.77+.319*i,.165,6.19,.312,.132,tone('887e77',rng.uniform(.9,1.04)))
    finish('平交道铺板')


def post(x,y,top):
    # Map the chipped zinc continuously around a slightly tapered shaft.
    vtop=(top-.674)/6.36
    for i in range(40):
        def side(u,h):
            a=(u-.5)*tau
            r=.078-.026*h
            return (x+r*sin(a),y-r*cos(a),.674+h*6.36)
        u,v=i/40,(i+1)/40
        quad([side(u,0),side(v,0),side(v,vtop),side(u,vtop)],None)
        uv.extend([(u,0),(v,0),(v,vtop),(u,vtop)])
    finish('圆锥杆身 · 旧漆',zinc)
    def corners(r,z):
        return [(x+a*r,y+b*r,z) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    lo,hi=corners(.246,-.017),corners(.206,.419)
    for i in range(4):
        quad([lo[i-1],lo[i],hi[i],hi[i-1]],None)
        uv.extend([(0,0),(1,0),(1,1),(0,1)])
    finish('道口杆基 · 斜纹混凝土',concrete)
    box(x,y,.417,.414,.414,.017,'9d9b99',.006)
    pole(x,y,.425,.459,.138,'595d68',28,.134)
    pole(x,y,.457,.776,.131,'71737b',28,.107)
    for z,r,c in [(.44,.137,'9a9999'),(.471,.13,'8d8c92'),(.728,.117,'84878f'),(.768,.111,'a2a2a1')]:
        pole(x,y,z,z+.014,r,c,28,r-.004)
    pole(x,y,.778,.791,.107,'aeaaa4',28,.081)
    for a in range(4):
        pole(x+.116*sin(a*pi/2),y+.116*cos(a*pi/2),.424,.462,.017,'626367',6)
    pole(x,y,top-.002,top+.029,.057,'49515e',20,.037)
    finish('套筒、座圈与锚栓',steel)


def bogie(x,y):
    box(x,y,1.151,3.15,2.08,.29,'293841',.094,1)
    pole(x,y,1.274,1.42,.692,'22313c',24)
    box(x,y,1.333,2.86,1.32,.11,'202b39')
    for side in (-1,1):
        for dx in (-.83,.83):
            b=y+side*.97
            pole(x+dx,b,1.271,1.391,.176,'202a31')
            pole(x+dx,b,1.302,1.344,.184,'515e6a')
            box(x+dx,b,1.372,.528,.422,.065,'405061',.02)
        rod((x-1.46,y+side*1.208,1.214),(x+1.46,y+side*1.208,1.214),.021,'83919a')
    for k in (-1.03,1.03):
        a=x+k
        rod((a,y-1.11,.745),(a,y+1.11,.745),.125,iron)
        for s in (-1,1):
            for b,d,r,c in [(.592,.059,.523,'222c36'),(.642,.166,.482,'696f75'),(.811,.028,.435,'293540'),(.843,.029,.342,'3d4858'),(.874,.136,.189,'566679'),(1.168,.064,.13,'75808d')]:
                rod((a,y+s*b,.745),(a,y+s*(b+d),.745),r,c,24)
            box(a,y+s*1.078,.783,.469,.23,.354,'465668',.064,1)
            for dx in (-.146,.146):
                rod((a+dx,y+s*1.19,.82),(a+dx,y+s*1.223,.82),.032,'91a0ae',6)
            for dx in (-.408,.408):
                pole(a+dx,y+s*1.068,.721,1.164,.089,dark)
                for z in range(6):
                    pole(a+dx,y+s*1.068,.753+.064*z,.786+.064*z,.117,'637385')
                beam((a,y+s*1.068,.649),(a+dx,y+s*1.068,.714),.085,.162,iron)
    for s in (-1,1):
        box(x,y+s*1.05,1.184,3.21,.29,.216,'566574',.052,1)
        for dx in (-.75,.75):
            beam((x+dx,y+s*1.21,1.196),(x+dx+.344,y+s*1.21,.78),.092,.089,bolt)
    finish('客车转向架')

def coaches():
    y=23.34
    for i,(front,length) in enumerate([(-25.34,14.28),(-40.06,14.28)],1):
        x=front-length/2
        group('0%d ｜ 客车'%(6+i))
        for s in (-1,1):
            bogie(x+s*(length/2-3.31),y)
        box(x,y,1.531,length-.109,2.674,.331,'21353e',.057)
        box(x,y,1.097,4.36,1.951,.702,'35434c',.09,0)
        for s in (-1,1):
            rod((x-2.17,y+s*1.13,1.22),(x+2.17,y+s*1.13,1.22),.193,'435766',16)
            for k in (-1.62,1.62):
                rod((x+k,y+s*1.13,1.22),(x+k+.076,y+s*1.13,1.22),.21,iron,16)
            a=x+s*length/2
            box(a,y,1.184,.65,.39,.255,iron,.042)
            for t in (-1,1):
                rod((a-s*.27,y+t*.894,1.47),(a+s*.251,y+t*.894,1.47),.112,iron)
                box(a+s*.246,y+t*.894,1.47,.115,.442,.281,'374656',.059,0)
                cable((a,y+t*.508,1.4),(a+s*.184,y+t*.236,1.109),.399,.041,'3e3031',12)
        finish('车钩、风管与底架')
        green='276657'
        cream='889b9e'
        # Rounded end caps, stepped livery bands and a curved roof.
        def hull(z,w,offset=0):
            return [(x+u,y+v,z) for u,v in rounded(length/2-offset,w,.171)]
        steps=[(1.625,1.452,0,'213f3c'),(1.737,1.50,0,green),(2.313,1.5,0,green),
               (2.352,1.503,0,'a2b1ac'),(2.431,1.5,0,green),(2.574,1.5,0,cream),
               (2.636,1.502,0,'adc0bd'),(3.79,1.5,0,cream),(3.887,1.492,.008,green),
               (4.02,1.46,.066,green),(4.18,1.388,.124,'326a5b'),
               (4.31,1.238,.211,'336d5e'),(4.418,.989,.279,'386d5f'),(4.476,.593,.347,'366358')]
        for a,b in zip(steps,steps[1:]):
            loft([hull(*a[:3]),hull(*b[:3])],b[-1],False)
        for cap in (list(reversed(hull(*steps[0][:3]))),hull(*steps[-1][:3])):
            start=len(points)
            points.extend(cap)
            face(tuple(range(start,len(points))),green)
        for t in (-1,1):
            for z in (1.927,1.989,2.048,2.687,2.737,2.787):
                box(x,y+t*1.503,z,length-.845,.024,.023,'4b796c' if z<2.2 else '99abaa')
        for a in (-3.6,0,3.6):
            box(x+a,y,steps[-1][0]+.064,1.165,1.006,.143,'334a4c',.116)
            for k in range(10):
                box(x+a-.47+k*.105,y,steps[-1][0]+.142,.046,.826,.021,bolt)
        finish('车身 · 绿白分色与弧顶')
        for s in (-1,1):
            b=y+s*1.507
            for k in range(10):
                a=x+(k-4.5)*1.126
                bottom=2.768
                h=.897
                box(a,b,bottom+h/2,.902,.046,h,'a5b2ad',.084,1)
                box(a,b+s*.026,bottom+h/2,.799,.034,h-.083,'334853',.061,1)
                box(a,b+s*.047,bottom+h/2,.745,.014,h-.147,'465f75',.042,1)
                box(a,b+s*.06,bottom+.702*h,.748,.021,.034,'9da7ae')
                box(a,b+s*.058,bottom+.807*h,.681,.015,.093,'628092')
                if k%3!=2: box(a-.129,b+s*.056,bottom+.4*h,.022,.012,.48,iron)
            for t in (-1,1):
                a=x+t*(length/2-.91)
                box(a,b+s*.023,2.776,.845,.055,2.227,'36474c',.04,1)
                box(a,b+s*.056,2.78,.774,.024,2.145,'456b62',.032,1)
                box(a,b+s*.077,3.276,.492,.039,.697,'364858',.049,1)
                for k in (-.436,.436):
                    pole(a+k,b+s*.108,1.641,2.837,.019,silver)
                for k in (-.359,.359):
                    box(a+k,b-s*.071,1.339,.044,.068,.672,iron)
                    box(a+k,b+s*.091,1.635,.065,.202,.055,silver)
                    box(a+k,b+s*.091,2.826,.174,.21,.043,iron)
                for k in range(3): box(a,b+s*.027,1.045+k*.236,.799,.261,.051,bolt)
            finish('车窗、舱门与百叶格栅')
        for s in (-1,1):
            a=x+s*length/2
            box(a,y,2.666,.114,1.24,2.241,dark,.082,0)
            box(a+s*.067,y,2.598,.07,1.029,2.046,'566569',.029,0)
            box(a+s*.11,y,3.022,.039,.668,.762,'273949',.025,0)
            finish('端门')
        for k in range(7):
            box(front+.032+k*.064,y,2.686,.051,1.506,2.353,'2d373c' if k%2 else iron,.159,0)
        finish('风挡连接')

def sea():
    group('09 ｜ 海面、天幕与花瓣')
    def ocean(x,y):
        g=exp(-((y-14.46)/3.12)**2)
        t=track_light(x)
        return (27+(55+47*t)*g,79+(94+77*t)*g,133+(66+56*t)*g)
    grid([-970.,*np.arange(-14,10.5,.5),970.],[-970.,0.,*np.linspace(5,24,88),50.,970.],0.,ocean)
    finish('Tide',water)
    for k in range(56):
        a,b=[-.3+1.87*(k+i)/56 for i in (0,1)]
        def ring(t):
            return [(1220*sin(i*tau/80)*cos(t),1220*cos(i*tau/80)*cos(t),1220*sin(t)) for i in range(80)]
        lo,hi=ring(a),ring(b)
        def color(t):
            return tone('96cffb',.19+.81*exp(-(max(t,0)/.254)**2.15))
        for j in range(80):
            i=len(points)
            points.extend((lo[j-1],lo[j],hi[j],hi[j-1]))
            faces.append((i,i+1,i+2,i+3))
            colors.extend([color(a)]*2+[color(b)]*2)
    finish('Horizon',sky)
    for x,y,rx,ry,count in [(-.752,8.01,.404,.852,66),(.801,8.84,.38,.58,59),(.03,7.42,.61,.49,32),
                             (1.134,13.12,.94,.56,44),(-.904,12.486,.69,.47,22)]:
        for j in range(count):
            a,b=rng.gauss(x,rx),rng.gauss(y,ry)
            t=rng.uniform(0,tau)
            r=rng.uniform(.023,.058)
            z=rng.uniform(.006,.014)
            shape=[(0,-1),(.57,-.27),(.62,.51),(.31,.94),(0,.71),(-.32,.95),(-.64,.46),(-.54,-.33)]
            start=len(points)
            for u,v in shape:
                points.append((a+r*(cos(t)*u-sin(t)*v),b+r*(sin(t)*u+cos(t)*v),z+.002*v))
            face(tuple(range(start,start+8)),rng.choice(['fa5b99','eb4786','ff8eb4','f6498b','d95088']),False)
    finish('水上落樱')

def cycles_water():
    # Keep the portable fallback in glTF, add rippled ray-traced reflections in Blender.
    tree=water.node_tree
    def node(kind,x,y):
        n=tree.nodes.new('ShaderNode'+kind)
        n.location=(x,y)
        return n
    link=tree.links.new
    out=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL')
    base=next(n for n in tree.nodes if n.type=='VERTEX_COLOR')
    out.location=(710,0)
    light=node('Emission',105,185)
    link(base.outputs['Color'],light.inputs['Color'])
    mix=node('MixShader',480,0)
    mix.inputs[0].default_value=.205
    link(light.outputs[0],mix.inputs[1])
    gloss=node('BsdfAnisotropic',120,-90)
    gloss.inputs['Roughness'].default_value=.093
    gloss.inputs['Color'].default_value=(.79,.89,1,1)
    link(gloss.outputs[0],mix.inputs[2])
    link(mix.outputs[0],out.inputs['Surface'])
    coords=node('TexCoord',-1180,-215)
    scale=node('VectorMath',-975,-215)
    scale.operation='MULTIPLY'
    scale.inputs[1].default_value=(1.36,3.22,1.)
    link(coords.outputs['Object'],scale.inputs[0])
    texture=node('TexNoise',-741,-217)
    texture.inputs['Scale'].default_value=1.32
    texture.inputs['Detail'].default_value=2.2
    link(scale.outputs[0],texture.inputs['Vector'])
    bump=node('Bump',-212,-223)
    bump.inputs['Strength'].default_value=.235
    bump.inputs['Distance'].default_value=.019
    link(texture.outputs['Fac'],bump.inputs['Height'])
    link(bump.outputs[0],gloss.inputs['Normal'])

def export():
    group('10 ｜ 02′33″ 主机位')
    cam=bpy.data.cameras.new('Default')
    cam.lens,cam.sensor_width=36,36
    cam.clip_start,cam.clip_end=.02,1800
    scene.camera=link(cam.name,cam)
    scene.camera.location=(0,0,1.55)
    scene.camera.rotation_euler.x=pi/2-atan(130/1920)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view=area.spaces.active
            view.region_3d.view_perspective='CAMERA'
            view.overlay.show_overlays=False
            view.clip_end=1800
            view.shading.type='MATERIAL'
    bpy.context.view_layer.update()
    meta={'camera':camera_meta(scene)}
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.export_scene.gltf(filepath=str(ROOT/'models/24.glb'),export_format='GLB',
        export_extras=True,export_normals=False,export_vertex_color='MATERIAL')
    cycles_water()
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'blender/24.blend'),compress=True)
    (ROOT/'models/24.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':
    import zhijiang_shelter, zhijiang_crossing, zhijiang_locomotive
    g=sys.modules[__name__]
    platform()
    zhijiang_shelter.build(g)
    board()
    tracks()
    zhijiang_crossing.build(g)
    zhijiang_locomotive.build(g)
    coaches()
    sea()
    export()
