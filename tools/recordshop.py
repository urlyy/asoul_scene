"""26. Run record_art.py and record_sign.py before Blender.
World units in metres, Z up, facade at y=0. Only printed artwork uses image UVs.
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

rng=Random(2605)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.name='26'
scene.render.resolution_x,scene.render.resolution_y=1920,1080
scene.render.resolution_percentage=100
scene.view_settings.view_transform='Standard'
scene.render.engine='CYCLES'
scene.cycles.samples=4
scene.world=bpy.data.worlds.new('夜空')
scene.world.color=(.0097,.0168,.0382)

def paint(name,tex=None):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    tree=mat.node_tree
    tree.nodes.clear()
    out=tree.nodes.new('ShaderNodeOutputMaterial')
    if tex:
        base=tree.nodes.new('ShaderNodeTexImage')
        base.image=bpy.data.images.load(str(ROOT/'.work/record'/tex))
        base.image.pack()
        base.image.filepath='//'+tex
    else:
        base=tree.nodes.new('ShaderNodeVertexColor')
        base.layer_name='Light'
    base.location=(-350,0)
    tree.links.new(base.outputs['Color'],out.inputs['Surface'])
    return mat
surface=paint('Shop')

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

# Batch small hardware while keeping the major assemblies editable.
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

def glow(name, amount):
    m=paint(name)
    m['glow']=amount
    return m

def transparent(name,opacity):
    m=paint(name)
    m.surface_render_method='BLENDED'
    tree=m.node_tree
    base=next(n for n in tree.nodes if n.type=='VERTEX_COLOR')
    out=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL')
    mix=tree.nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value=opacity
    tree.links.new(tree.nodes.new('ShaderNodeBsdfTransparent').outputs[0],mix.inputs[1])
    tree.links.new(base.outputs['Color'],mix.inputs[2])
    tree.links.new(mix.outputs[0],out.inputs[0])
    return m

amber=glow('Marquee',3)
mint=glow('Jade',1.79)
opal=glow('Ceramic',1.52)
porcelain=glow('Sconce',2.6)
glass=transparent('Smoke glass',.58)
acrylic=transparent('Perspex',.18)
steel='191c26'
ebony='10151c'
rim='536176'

def plane(x,y,z,w,h,c):
    a,b=w/2,h/2
    quad([(x-a,y,z-b),(x+a,y,z-b),(x+a,y,z+b),(x-a,y,z+b)],c)

def print_face(name,x,y,z,w,h,rad=0,ext='.png'):
    # A single decal on the actual face of a frame, including its corner radii.
    outline=rounded(w/2,h/2,rad)
    points.extend([(x+a,y,z+b) for a,b in outline])
    faces.append(tuple(range(len(points))))
    uv.extend([(.5+a/w,.5+b/h) for a,b in outline])
    finish(name,paint(name,name+ext))

def blend(a,b,f):
    f=min(1,max(0,f))
    return tuple(u+(v-u)*f for u,v in zip(rgb(a),rgb(b)))

def add(a,b,f):
    return tuple(u+v*f for u,v in zip(rgb(a),rgb(b)))

def field(x1,x2,y,z1,z2,fn,nx,nz):
    # Shared samples for both triangles, including across panel boundaries.
    start=len(points)
    samples=[]
    for j in range(nz+1):
        z=z1+(z2-z1)*j/nz
        for i in range(nx+1):
            x=x1+(x2-x1)*i/nx
            points.append((x,y,z))
            samples.append(rgb(fn(x,z)))
            if i and j:
                n=len(samples)-1
                f=(n-nx-2,n-nx-1,n,n-1)
                faces.append(tuple(start+k for k in f))
                colors.extend(samples[k] for k in f)

def disc(x,y,z,r,c,depth=.004,n=48):
    rod((x,y+depth,z),(x,y,z),r,c,n)

def screw(x,y,z,r=.006):
    disc(x,y,z,r,'7c7981',.006,10)
    disc(x-.001,y-.001,z+.001,r*.65,'e6deda',.001,10)

def entrance():
    group('01 | 入口 · 铝框及夹色玻璃')
    # The footage only resolves dark tones behind the glazing. Keep it empty.
    box(-1.69,2.36,1.52,3.05,.12,3.1,'152035')
    box(-1.69,1.18,0,3.05,2.35,.04,'1d2a3a')
    for x in [-3.073,-.32]:
        box(x,1.2,1.2,.08,2.37,2.4,'1d2b40')
    box(-1.69,1.24,2.43,2.8,2.43,.12,steel)
    finish('入口内侧 · 暗墙与地面')
    # The print stays aligned with the right sliding pane even at 02:21.
    print_face('door',-1.406,-.037,1.398,.553,.767)
    for x in [-3.04,-2.39,-1.08,-.415]:
        box(x,-.022,1.17,.077,.135,2.34,'171b24',.007)
    box(-1.735,-.02,.94,.062,.14,1.85,'151c25',.005)
    for z,h in [(.056,.095),(1.86,.093),(2.325,.105)]:
        box(-1.725,-.024,z,2.71,.14,h,steel,.008,0)
    box(-1.772,-.103,.956,.038,.044,.194,'171c27',.008)
    box(-1.725,-.092,.11,2.69,.006,.009,'52545e')
    finish('四扇门窗 · 上亮与拉手')
    for x1,x2 in [(-3.04,-2.39),(-2.39,-1.735),(-1.735,-1.08),(-1.08,-.415)]:
        def tint(x,z):
            base=blend('233043','1c233c',z*.52)
            base=add(base,(12,13,14),exp(-((z-.667)/.399)**2))
            return add(base,'2c3248',
                       .42*exp(-((x+3.06)/.335)**2)+.34*exp(-((x+.38)/.34)**2))
        field(x1,x2,-.04,.065,2.31,tint,14,24)
    finish('蓝灰色玻璃',glass)

def carpet():
    group('02 | 脚垫 · 织面及压边')
    box(-1.725,-.607,.014,2.78,1.027,.027,'141822',.027)
    box(-1.725,-.602,.028,2.738,.982,.005,'252630',.021)
    for j in range(100):
        y=-1.05+j*.0089
        for i in range(48):
            x=-3.035+i*.0546
            k=.86+.16*exp(-((x+3.)/.36)**2)+.09*cos(x*3)+rng.uniform(-.04,.04)
            quad([(x,y,.031),(x+.0546,y,.031),(x+.0546,y+.0089,.031),(x,y+.0089,.031)],tone('3c2225',k))
    finish('暗红迎宾毯')

def facade():
    group('03 | 石材幕墙与壁灯')
    lights=[-3.215,0,3.38]
    def wall(x,z):
        c=blend('23343e','2b3943',z*.54)
        c=add(c,(30,6,3),exp(-((z-2.52)/.52)**2))
        for u in lights:
            d=2.0-z
            s=abs(x-u)
            a=exp(-(s/(.105+.42*max(0,d)))**2)
            strength=exp(-abs(d)*3.48)*min(1,max(0,1+d*12))
            c=add(c,(320,254,175),a*strength)
            c=add(c,(218,224,206),exp(-(s/.089)**2-((d-.142)/.129)**2))
            c=add(c,(29,20,18),exp(-(s/.46)**2-((d-.42)/.73)**2))
        return c
    for i,(x1,x2,z1,z2) in enumerate([
        (-3.36,-3.08,0,2.61),(-3.08,-.375,2.37,2.61),(-.375,.347,0,2.61),
        (.347,3.2,0,.754),(.347,3.2,2.23,2.61),(3.2,3.565,0,2.61)]):
        box((x1+x2)/2,.187,(z1+z2)/2,x2-x1,.37,z2-z1,'273341')
        field(x1,x2,0,z1,z2,wall,int((x2-x1)*56)+2,int((z2-z1)*52)+2)
    for x in lights:
        field(x-.005,x+.005,-.003,.21,1.96,lambda x,z:tone(wall(x,z),.81),1,52)
    for z in [.038,.098,.158,.214]:
        box(1.595,-.016,z,3.94,.058,.053,'172435',.008,0)
        box(1.595,-.046,z+.017,3.94,.004,.009,'546277')
    box(1.775,-.014,.349,2.88,.032,.031,'111c26')
    box(1.775,-.031,.337,2.88,.004,.011,'938675')
    finish('墙板 · 壁灯光斑及踢脚线')
    for x in lights:
        box(x,-.018,2.03,.177,.05,.211,'323743',.02,1)
        rod((x-.109,-.061,2.035),(x+.109,-.061,2.035),.093,'3f475a',24)
        box(x,-.08,2.0,.213,.14,.079,'363a49',.02)
    finish('三盏下照壁灯 · 烤漆罩')
    for x in lights:
        pole(x,-.092,1.912,1.967,.068,'fff6ca',24,.08)
        pole(x,-.092,1.896,1.912,.052,'fff4cb',24,.068)
    finish('磨砂灯芯',porcelain)

def vinyl(x,y,z,r,i,upper):
    # Fine alternating groove rings and a paper label cut from the sleeve art.
    disc(x,y,z,r,'10111b',.007,72)
    for j in range(6):
        t=r*(.95-j*.088)
        disc(x,y-.00035*(j+1),z,t,['1b1925','171620'][j%2] if upper else ['151723','12141e'][j%2],.00035,64)
    disc(x,y-.0026,z,.43*r,'827484',.0006)
    disc(x,y-.004,z,.064*r,ebony,.001,12)
    finish('黑胶 · '+str(i+1))
    for j in range(40):
        a=j*tau/40
        points.append((x+.406*r*cos(a),y-.003,z+.406*r*sin(a)))
        uv.append((.5+.426*cos(a),.5+.426*sin(a)))
    faces.append(tuple(range(40)))
    finish('圆心纸标',bpy.data.materials[('upper' if upper else 'lower')+str(i)])

def cabinet():
    group('04 | 双层唱片橱窗 · 灯槽')
    left,right=.347,3.2
    mid=(left+right)/2
    for x in [left+.02,right-.02]:
        box(x,.107,1.492,.043,.306,1.473,'232229')
        box(x,-.051,1.49,.043,.011,1.48,'302b2e')
        box(x,-.059,1.49,.005,.004,1.47,'7f7470')
    for z,h in [(.78,.064),(1.476,.084),(2.204,.061)]:
        box(mid,.112,z,2.86,.351,h,'191921',.006,0)
        box(mid,-.065,z+.5*h-.004,2.85,.006,.01,'908c8c')
        box(mid,-.066,z-.5*h+.005,2.85,.006,.006,'0e1119')
    finish('黑钛包边与层板')
    for high in [0,1]:
        floor,top=(1.515,2.175) if high else (.81,1.44)
        def wash(x,z):
            h=(top-z)/(top-floor)
            c=blend('fffde6','ffe0ce',h*3.3)
            c=blend(c,'706874' if high else '81777b',h**(.83 if high else 1.17))
            k=(1-.31*exp(-min(x-left,right-x)/.06))*(1-.13*exp(-(z-floor)/.014))
            return tone(c,k)
        field(left+.038,right-.038,.24,floor,top,wash,74,36)
        for j in range(7):
            x=mid+.415*(j-3)
            for dx,k in [(-.01,1.05),(-.005,.76),(0,.93),(.005,1.045)]:
                field(x+dx,x+dx+.005,.237,floor,top,lambda a,b:tone(wash(a,b),k),1,12)
        for x in [left+.052,right-.052]:
            box(x,.12,(floor+top)/2,.024,.24,top-floor,'8e8081')
            box(x,.018,(floor+top)/2,.027,.006,top-floor,'c5b8b1')
        finish('暖光分格背板 · '+str(high+1))
        box(mid,.128,top-.009,2.71,.135,.015,'fff2cc',.005)
        finish('嵌入式顶灯',opal)
    lower=[.78,1.23,2.155,2.61]
    for x in lower:
        box(x+.07,.067,.819,.396,.19,.017,'352e30',.014)
        box(x+.07,.06,.829,.361,.153,.008,'897354',.012)
    finish('底部灯槽')
    for x in lower:
        box(x+.07,.06,.835,.308,.127,.005,'ffe2aa',.009)
    finish('底部暖灯',opal)
    group('05 | 八张专辑与黑胶唱片')
    for i,x in enumerate([.78,1.462,2.107,2.753]):
        box(x,.215,1.938,.235,.037,.234,'231c24',.007,1)
        box(x,.194,1.938,.225,.007,.225,'302833')
        field(x-.113,x+.113,.228,1.548,1.774,lambda a,b:tone(wash(a,b),.84),2,8)
        for z in [1.661,1.938]:
            for u in [-.101,.101]:
                for v in [-.101,.101]:
                    screw(x+u,.184 if z>1.8 else .206,z+v)
        finish('上层 · 铝框与定位钉')
        print_face('upper'+str(i),x,.189,1.938,.193,.193)
        vinyl(x,.209,1.661,.095,i,True)
    for i,x in enumerate(lower):
        box(x,.109,1.003,.252,.018,.252,'312533',.002,1)
        box(x-.119,.136,.868,.009,.078,.064,'665358')
        box(x+.11,.136,.868,.009,.078,.064,'665358')
        finish('下层 · 封套和支架')
        print_face('lower'+str(i),x,.098,1.003,.249,.249)
        vinyl(x+.166,.127,1.003,.125,i,False)
    for x in [1.083,2.465]:
        for u in [-.478,.478]:
            rod((x+u,.08,.971),(x+u,.23,.971),.009,'796976')
            screw(x+u,.072,.971,.012)
        finish('不锈钢固定柱')
        plane(x,.078,.95,1.057,.154,'263559')
        finish('透明挡片',acrylic)

def marquee():
    group('06 | 枝江音像店 · 雨篷与灯箱')
    # Recessed wall, return and a fourteen-bay cornice as in scene 33,
    # fitted to this shop's existing pillars and the original store sign.
    box(.1,.192,3.315,6.93,.37,1.442,'201e29')
    field(-3.36,3.565,-.002,2.741,3.991,
          lambda x,z:add('251f2a',(45,22,16),exp(-6.81*(z-2.74))),6,24)
    box(.086,-.158,2.691,6.8,.663,.103,'271f27',.014)
    field(-3.302,3.474,-.493,2.655,2.733,
          lambda x,z:blend('6b4439','32212a',(z-2.655)/.078),6,2)
    for i in range(14):
        x=-3.035+.461*i
        box(x,-.285,2.641,.436,.445,.048,'553329',.019)
        # Front and back lips, and closed metal returns on both sides.
        box(x,-.505,2.616,.411,.012,.023,'cc8153',.003)
        box(x,-.23,2.604,.398,.014,.041,'a85736',.003)
        for a in (-1,1):
            quad([(x+a*.205,-.511,2.606),(x+a*.198,-.23,2.583),
                  (x+a*.198,-.23,2.624),(x+a*.205,-.502,2.624)],'bb724b')
    finish('门楣与十四道灯框')
    for i in range(14):
        x=-3.035+.461*i
        # Continuous tilted diffusers, with warm, narrower front edges.
        quad([(x-.205,-.511,2.606),(x-.198,-.23,2.583),
              (x+.198,-.23,2.583),(x+.205,-.511,2.606)],'ffbd9b')
        quad([(x-.205,-.512,2.606),(x+.205,-.512,2.606),
              (x+.205,-.512,2.615),(x-.205,-.512,2.615)],'ffa663')
    finish('琥珀灯排',amber)
    box(-.012,-.174,3.454,3.996,.364,1.31,'211c26',.02,1)
    box(-.012,-.371,3.4,3.814,.076,1.166,'433840',.024,1)
    box(-.012,-.404,3.4,3.766,.042,1.141,'725850',.021,1)
    box(-.012,-.416,2.823,3.751,.014,.009,'f6d7ae',.002)
    for i in range(4):
        x=-1.197+i*.79
        pole(x,-.211,4.095,4.326,.027,ebony)
        rod((x,-.211,4.326),(x*1.037,-.516,4.414),.023,'383a47')
        rod((x*1.037,-.516,4.414),(x*1.037,-.472,4.298),.053,steel,16,.066)
        rod((x*1.037,-.472,4.298),(x*1.037,-.469,4.291),.056,'e4dcc4',16)
    finish('灯箱 · 上沿射灯')
    print_face('shop',-.012,-.429,3.4,3.752,1.126,.018)
    # The whole print sits behind the lamp stems, without stretching or
    # baking those stems into its artwork. Three braced mounts support the case.
    u,w=-.012,6.2
    h=w*893/2188
    z=4.063+h/2
    box(.102,.508,5.343,6.928,.253,2.808,'1b2231')
    box(.102,1.448,6.512,6.93,1.757,.428,'191f2e')
    box(.102,1.364,6.759,6.969,1.988,.071,'272d40',.015)
    for k in (-.41,0,.41):
        x=u+k*w
        for side in (-1,1):
            box(x,.266,z+side*h*.35,.099,.305,.096,'576076')
            rod((x,.398,z+side*h*.14),(x,.145,z+side*h*.35),.036,'444858')
    box(u,.072,z,6.474,.212,h+.269,'1c1d2b',.027,1)
    box(u,-.049,z,6.306,.045,h+.108,'414251',.011,1)
    box(u,-.072,z,6.235,.018,h+.038,'1f2639',.007,1)
    for side in (-1,1):
        box(u+side*3.279,.121,z,.102,.29,h+.197,'442c32')
        for i in range(29):
            box(u+side*3.284,-.033,z+(i-14)*.092,.1,.028,.068,'563039',.007,0)
    finish('二楼广告框')
    print_face('music',u,-.085,z,w,h,ext='.jpg')

def street():
    group('07 | 路面、侧石及树池')
    box(0,-.884,-.105,35,1.815,.197,'1e2934')
    for i in range(-109,109):
        x=.082*i
        for j in range(20):
            y=-.041-.082*j
            def spot(u,v,r,s):
                return exp(-((x-u)/r)**2-((y-v)/s)**2)
            c=blend('202d3b','3c424b',.68*exp(y*.98))
            c=add(c,(9,20,35),(.5+.4*sin(6*x+5*y))*rng.uniform(.05,.95))
            c=add(c,(40,30,22),.51*spot(1.815,0,1.673,.56))
            c=add(c,(217,179,122),rng.uniform(.16,1.04)*spot(-3.388,-.578,.155,.626))
            for u in [2.344,-3.146]:
                c=add(c,(2,44,34),spot(u,-1.434,.193,.168))
                c=tone(c,1-.63*spot(u,-1.38,.159,.126))
            c=tone(c,rng.uniform(.89,1.04)*(1-.46*exp(y*12)))
            box(x,y,-.004,.079,.079,.008,c)
    finish('釉面方砖 · 逐砖反光')
    for i in range(-26,26):
        x=i*.625
        box(x,-1.711,-.062,.623,.143,.129,tone('2b3b50',rng.uniform(.83,1.04)),.015,0)
    for x,w in [(-4.85,.48),(2.72,.48),(5.31,1.86)]:
        box(x,-1.38,.015,w,.502,.036,'3d5068',.037)
        box(x,-1.38,.034,w-.064,.438,.008,'182621',.03)
    for i in range(6):
        x=4.59+i*.292
        pole(x,-1.124,0,.452,.018,'333945')
    rod((4.56,-1.124,.45),(6.082,-1.124,.45),.019,'515160')
    finish('路缘石与树池')
    box(0,-13,-.179,42,26,.09,'141b22')
    finish('路基')
    # Subtle sky fill and curb shadow on the road.
    samples=[]
    for j in range(76):
        y=-1.68-j*.155
        for i in range(161):
            x=(80-i)*.145
            c=blend('141b22','1d222b',exp((y+1.68)*.48))
            k=1-.34*exp(-((y+1.8)/.154)**2)+.038*cos(4*x+6*y)+rng.uniform(-.042,.042)
            points.append((x,y,-.122))
            samples.append(tone(c,k))
            if i and j:
                n=len(points)-1
                f=(n-162,n-161,n,n-1)
                faces.append(f)
                colors.extend(samples[k] for k in f)
    finish('路面反射夜空')
    box(0,-3.06,-.121,42,.128,.003,'32445a')
    for x in [-4.62,6.05]:
        box(x,-2.046,-.117,.482,.411,.013,ebony,.025)
        box(x,-2.046,-.106,.443,.383,.015,'324253',.022)
        for k in range(11):
            box(x-.181+.036*k,-2.046,-.094,.014,.312,.012,'17212b',.005)
    finish('沥青街道 · 标线与排水井盖')

def bollards():
    group('08 | 脚灯与海报站牌')
    for x in [-3.14,2.346]:
        box(x,-1.386,.323,.157,.151,.636,'111923',.022)
        for z,w,h in [(.038,.194,.074),(.09,.177,.044),(.625,.176,.047),(.665,.192,.036)]:
            box(x,-1.386,z,w,w,h,'121a21',.018)
        box(x,-1.466,.335,.101,.024,.47,'123431',.01,1)
        for side in [-1,1]:
            box(x+.078*side,-1.386,.49,.006,.068,.097,'163d4a')
            box(x+.082*side,-1.386,.479,.004,.034,.073,'215967')
            box(x+.085*side,-1.386,.46,.003,.009,.046,ebony)
        finish('铸铁路桩')
        def strip(w,y,c):
            quad([(x-w,y,.144),(x+w,y,.23),(x+w,y,.54),(x-w,y,.54)],c)
        strip(.034,-1.48,'36ff9b')
        strip(.023,-1.481,'a3ffd3')
        finish('绿光灯带',mint)
    box(-3.296,-1.232,.933,.112,.118,1.866,ebony,.012)
    box(-3.858,-1.236,1.844,1.251,.091,.048,'121720',.012)
    for x in [-4.171,-3.62]:
        pole(x,-1.236,1.706,1.848,.009,'26262b')
    box(-3.853,-1.236,1.094,.981,.101,1.481,ebony,.057,1)
    box(-3.218,-1.257,1.41,.19,.114,.408,ebony,.036,1)
    finish('人行道灯箱支架')
    print_face('poster',-3.853,-1.288,1.094,.914,1.408,.043)
    print_face('indicator',-3.218,-1.316,1.41,.107,.321)
    bpy.data.materials['indicator']['glow']=1.45

def neighbors():
    group('09 | 两侧相邻门面与街巷')
    box(-5.594,2.32,3.359,4.462,4.51,6.8,'171b28')
    box(6.45,2.32,3.359,5.755,4.51,6.8,'1e2535')
    for x in [-6.985,-5.525,-4.065]:
        box(x,.032,1.385,1.399,.104,2.455,'171b27')
        box(x,-.031,1.647,1.307,.028,1.705,'182132')
        box(x,-.02,.412,1.28,.053,.619,'262434',.018)
        box(x,-.062,.63,1.275,.043,.08,'35303a')
    for x in [3.727,4.984,6.26,7.519]:
        box(x,-.052,1.16,.282,.37,2.32,'23354c',.016)
        box(x,-.24,1.455,.28,.009,.01,'6a7381')
        box(x,.038,3.9,.285,.3,3.18,'1b2d41')
        box(x+.632,-.01,1.129,.982,.119,2.233,'192236')
        box(x+.632,-.06,.054,.985,.382,.098,'334159')
    for i in range(27):
        box(6.214,-.116,2.164+.096*i,5.249,.134,.084,'1d2c40',.016,0)
        box(6.214,-.184,2.179+.096*i,5.244,.005,.01,'364154')
    box(4.34,-.106,1.43,.795,.056,1.18,'121b26')
    finish('邻铺卷帘和立柱')
    print_face('side',4.34,-.136,1.43,.725,1.13)
    # Close off the shell behind the shop, leaving a short street on either side.
    box(0,3.835,3.17,7.14,2.84,6.36,'171f2e')
    box(.104,1.415,4.718,6.936,2.062,3.273,'181f2c')
    box(.104,1.395,2.72,6.936,2.131,.72,'1d2233')
    for i in range(-5,6):
        x=i*2.571
        h=rng.uniform(7,17)
        box(x,9,h/2,2.569,3.92,h,'1c2739')
        for k in range(3,int(h)):
            for j in range(4):
                box(x-.936+.625*j,7.019,k,.462,.057,.693,rng.choice(['344356','222c3f','293348','655457']))
    finish('街区剪影')

def gallery_lighting():
    # Match the GLB's HDR emitter values after exporting its portable base colours.
    for m in bpy.data.materials:
        if 'glow' not in m: continue
        tree=m.node_tree
        out=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL')
        emission=tree.nodes.new('ShaderNodeEmission')
        emission.inputs['Strength'].default_value=m['glow']
        emission.location=(-108,0)
        tree.links.new(out.inputs[0].links[0].from_socket,emission.inputs['Color'])
        tree.links.new(emission.outputs[0],out.inputs[0])
    tree=bpy.data.node_groups.new('夜间灯晕','CompositorNodeTree')
    scene.compositing_node_group=tree
    tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    layers=tree.nodes.new('CompositorNodeRLayers')
    layers.location=(-355,0)
    glare=tree.nodes.new('CompositorNodeGlare')
    for key,value in [('Type','Fog Glow'),('Quality','High'),('Threshold',.96),('Size',.37),
                      ('Strength',1.47),('Saturation',1.4)]:
        glare.inputs[key].default_value=value
    out=tree.nodes.new('NodeGroupOutput')
    out.location=(335,0)
    tree.links.new(layers.outputs['Image'],glare.inputs['Image'])
    tree.links.new(glare.outputs['Image'],out.inputs['Image'])

def export():
    group('10 | 主机位')
    cam=bpy.data.cameras.new('Default')
    cam.lens,cam.sensor_width=40.7,36
    cam.clip_start,cam.clip_end=.015,180
    scene.camera=link(cam.name,cam)
    scene.camera.location=(-.205,-12.93,.842)
    scene.camera.rotation_euler.x=pi/2+atan(1.007/12.93)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view=area.spaces.active
            view.region_3d.view_perspective='CAMERA'
            view.overlay.show_overlays=False
            view.clip_end=180
            view.shading.type='MATERIAL'
    bpy.context.view_layer.update()
    meta={'camera':camera_meta(scene)}
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.export_scene.gltf(filepath=str(ROOT/'models/26.glb'),export_format='GLB',
        export_extras=True,export_normals=False,export_vertex_color='MATERIAL')
    gallery_lighting()
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'blender/26.blend'),compress=True)
    (ROOT/'models/26.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf8')

if __name__=='__main__':
    import record_trees
    entrance()
    carpet()
    facade()
    cabinet()
    marquee()
    street()
    bollards()
    neighbors()
    record_trees.build(sys.modules[__name__])
    export()
