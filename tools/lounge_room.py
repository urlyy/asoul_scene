"""Scene 12. East glazing, dance floor, west wall and open ceiling."""
from math import cos, sin, pi, atan2
import bpy
import numpy as np
from lounge_pictures import PICTURES

C = None

# The back of the room is outside the reference frame. Keep 3.25 m
# behind the wide view at -24.40, independent of the original camera.
BACK = -27.65
WELL = -12.87


def material(name, rgb, lit=.36, rough=.54):
    m = bpy.data.materials.new('12 · '+name)
    m.use_nodes = True
    m.diffuse_color = (*rgb, 1)
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Emission Color'].default_value = (*rgb, 1)
    b.inputs['Emission Strength'].default_value = lit
    b.inputs['Specular IOR Level'].default_value = .2
    return m


def painted(name, rgb):
    """One continuous local UV field, independent of the viewing direction."""
    h, w = rgb.shape[:2]
    rgba = np.ones((h,w,4),np.float32)
    rgba[:,:,:3] = np.clip(rgb,0,1)
    image = bpy.data.images.new('12 · '+name,w,h,alpha=False)
    image.colorspace_settings.name = 'sRGB'
    image.pixels.foreach_set(rgba.ravel())
    image.update()
    image.filepath_raw = '//12-'+name+'.png'
    image.file_format='PNG'
    image.pack()
    m = bpy.data.materials.new('12 · '+name)
    m.use_nodes = True
    tree = m.node_tree
    tree.nodes.clear()
    def node(kind,x,y):
        n = tree.nodes.new('ShaderNode'+kind)
        n.location=(x,y)
        return n
    t=node('TexImage',-500,0)
    t.image=image
    t.extension='EXTEND'
    e=node('Emission',-180,0)
    tree.links.new(t.outputs['Color'],e.inputs[0])
    out=node('OutputMaterial',320,0)
    m.cycles.emission_sampling='NONE'
    tree.links.new(e.outputs[0],out.inputs[0])
    return m


def mesh(name, verts, faces, mat, uv=None, bevel=0):
    d=bpy.data.meshes.new(name)
    d.from_pydata(verts,[],faces)
    d.materials.append(mat)
    if uv:
        layer=d.uv_layers.new()
        for loop in d.loops:
            layer.data[loop.index].uv = uv[loop.vertex_index]
    d.update()
    o=bpy.data.objects.new(name,d)
    C.objects.link(o)
    if bevel:
        md=o.modifiers.new('倒角','BEVEL')
        md.width=bevel
        md.segments=3
        md.harden_normals=True
    return o


def box(name, x, y, z, mat, bevel=0):
    pts=[(u,v,h) for h in z for v in y for u in x]
    return mesh(name,pts,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)],
                mat,bevel=bevel)


def rounded(cx,cy,w,h,r,n=12):
    return [(cx+dx*(w/2-r)+r*cos(a),cy+dy*(h/2-r)+r*sin(a))
            for q,(dx,dy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1)))
            for i in range(n+1) for a in [(q+i/n)*pi/2]]


def circle(x,y,r,n=96):
    return [(x+r*cos(2*pi*i/n), y+r*sin(2*pi*i/n)) for i in range(n)]


def loft(name, rings, mat, closed=False, caps=False):
    n=len(rings[0])
    assert all(len(r)==n for r in rings)
    faces=[]
    for k in range(len(rings) if closed else len(rings)-1):
        l=(k+1)%len(rings)
        for i in range(n):
            j=(i+1)%n
            faces.append((k*n+i,k*n+j,l*n+j,l*n+i))
    if caps:
        faces.extend([tuple(reversed(range(n))),tuple(range((len(rings)-1)*n,len(rings)*n))])
    return mesh(name,[v for ring in rings for v in ring],faces,mat)


def rim(name, outer, inner, lo, hi, mat):
    return loft(name,[[(x,y,z) for x,y in loop] for loop,z in
                      ((outer,lo),(outer,hi),(inner,hi),(inner,lo))],mat,True)


def lamp(x,y,z):
    for r,h,b,m in ((.058,.012,z-.01,metal),(.044,.007,z-.015,white)):
        loft('嵌灯',[[(u,v,t) for u,v in circle(x,y,r,24)] for t in (b,b+h)],m,caps=True)


def floor():
    # Keep the original front edge at y=-7.31. Its curved return runs inside
    # the marble surround, leaving a passage on each side.
    cx,cy,w,h,r=-.445,WELL,9.94,11.12,.40
    def edge(delta):
        return rounded(cx,cy,w+2*delta,h+2*delta,r+delta,24)
    # Clip the existing painted mesh to the perimeter. Keep the original
    # front samples and their material. Each clipped row terminates under
    # the light strip, with a chord error of less than its 33 mm overlap.
    plate=bpy.data.objects['舞台  |  散射地台']
    src=plate.data
    old=np.empty(len(src.vertices)*3,np.float32)
    src.vertices.foreach_get('co',old)
    old=old.reshape(350,242,3)
    paint=np.empty(350*242*4,np.float32)
    src.color_attributes[0].data.foreach_get('color',paint)
    paint=paint.reshape(350,242,4)
    ox=old[0,:,0]+plate.location.x
    oy=old[:,0,1]+plate.location.y
    verts,faces,colors=[],[],[]
    # Re-sample only the perimeter. More lines near the end of each fillet.
    yy=np.unique(np.r_[cy-h/2,cy+h/2,oy[(oy>cy-h/2)&(oy<cy+h/2)],
                   np.linspace(cy-h/2+.002,oy[0],65,endpoint=False),cy+h/2-.002])
    lo,hi=np.searchsorted(ox,[cx-w/2+.51,cx+w/2-.51])
    for i,y in enumerate(yy):
        v=max(0,abs(y-cy)-h/2+r)
        q=w/2-r+np.sqrt(max(0,r*r-v*v))
        xx=np.r_[np.linspace(cx-q,ox[lo],10,endpoint=False),ox[lo:hi],
                 np.linspace(ox[hi],cx+q,11)]
        j=min(348,max(0,np.searchsorted(oy,y)-1))
        f=np.clip((y-oy[j])/(oy[j+1]-oy[j]),0,1)
        row=(1-f)*paint[j]+f*paint[j+1]
        sampled=np.stack([np.interp(xx,ox,c) for c in row.T],axis=1)
        # Keep the original camera's cool blue foreground. Beyond it the
        # old mesh carries a horizontal strip of magenta light. Continue
        # the shaded blue instead, lit by the diffuse white overhead pool.
        # Coordinates in metres keep the light in place during navigation.
        t=np.clip((-y-9.66)/.99,0,1)
        t=t*t*(3-2*t)
        dx,dy=xx-cx,y+13.04
        radius=np.hypot(dx/3.43,dy/3.04)
        blur=np.clip((1.-radius)/.65,0,1)
        pool=blur*blur*(3-2*blur)
        soft=np.exp(-1.85*radius**2)
        ambient=.017*np.cos(dx*.71)+.013*dx-.02*np.maximum(0,-dy-2.3)
        # Ease into the front band without reintroducing the old horizontal ridge.
        front=np.clip((dy-1.68)/1.07,0,1)
        ambient*=1-.82*front*front*(3-2*front)
        # Low contrast penumbrae, kept below clipping at the centre.
        penumbra=.106*np.cos(4.91*dy+.44*dx)*np.cos(dx*2.28)+.072*np.sin(dx*4.22-dy)
        penumbra-=.108*np.exp(-((dy+.1*dx-.7)/.14)**2)
        penumbra-=.072*np.exp(-((dx-.22*dy+1.53)/.115)**2)
        light=.085*soft+.275*pool*(1+penumbra)
        cool=[.194,.256,.518]+ambient[:,None]*[.72,.8,.82]+light[:,None]*[.5,.532,.364]
        sampled[:,:3]+=(cool-sampled[:,:3])*t
        # The pale diffuser reflections also take the neutral skylight tint.
        excess=np.maximum(0,sampled[:,0]-sampled[:,1]+.012)
        sampled[:,0]-=.63*excess
        sampled[:,1]+=.37*excess
        # Add the same edge falloff only on the three newly exposed sides.
        dist=np.minimum(y-cy+h/2,q-np.abs(xx-cx))
        sampled[:,:3]+=np.exp(-np.maximum(0,dist[:,None])/.14)*[.13,.13,.15]
        colors.extend(sampled)
        n=len(xx)
        if i:
            k=len(verts)-n
            faces.extend((l,l+1,l+n+1,l+n) for l in range(k,k+n-1))
        verts.extend((x,y,-.0015) for x in xx)
    new=mesh(plate.name+' · 圆角',verts,faces,src.materials[0])
    attr=new.data.color_attributes.new(src.color_attributes[0].name,'FLOAT_COLOR','POINT')
    attr.data.foreach_set('color',np.asarray(colors,np.float32).ravel())
    bpy.data.objects.remove(plate,do_unlink=True)
    rim('舞台灯带',edge(.033),edge(-.033),-.012,.0045,led)
    box('地台基座',(-6.59,5.5),(BACK-.15,-7.312),(-.164,-.017),metal)
    # Give the surrounding stone its own coordinates to retain the veins at
    # grazing angles. The stone lies slightly below the inset lacquer.
    marble=bpy.data.objects['白色大理石  |  灰银脉纹'].copy()
    marble.data=marble.data.copy()
    C.objects.link(marble)
    marble.name='大理石 · 环边'
    # Bookmatch the two spans on a shared edge, without stretching one
    # slab across the entire extension or changing the original marble UV.
    start=-7.311
    length=(start-BACK+.111)/2
    marble.location.y=start-length/2
    marble.location.z=-.011
    marble.scale.y=length/7.493
    rear=marble.copy()
    rear.data=marble.data.copy()
    C.objects.link(rear)
    rear.name='大理石 · 后厅'
    rear.location.y=start-length*1.5
    for v in rear.data.vertices:
        v.co.y*=-1
    rear.data.flip_normals()
    rear.data.update()
    attr=rear.data.color_attributes[0]
    for v in rear.data.vertices:
        x=v.co.x+rear.location.x
        dist=v.co.y*rear.scale.y+rear.location.y-BACK
        # The return is shaded by the roof and softly lit from the glazing.
        t=max(0,min(1,(length-.111-dist)/2.4))
        shade=.73+.104*sin(x*.42)-.20*max(0,1-dist/.65)**2
        shade-=.038*sin(dist*4.21+x*.72)
        c=attr.data[v.index]
        c.color=(*(k*(1+(shade-1)*t*t*(3-2*t)) for k in c.color[:3]),1.)
    box('内衬',(-6.56,5.5),(BACK-.12,-7.314),(-.021,-.015),trim)


def wall():
    # The fourth bay is bare plaster. Light, short frame shadows and trim
    # are parameterised on the wall rather than projected from the camera.
    u=np.linspace(BACK-.01,-7.015,2048,dtype=np.float32)[None,:]
    v=np.linspace(0,3.32,700,dtype=np.float32)[:,None]
    base=np.array([.337,.384,.479],np.float32)
    field=.053*np.sin(v*.96)-.037*np.cos((u+17.12)*.62)-.092*np.exp(-(3.32-v)*4)
    field-=.12*np.exp(-v*5)
    field-=.085*np.exp(-(u-BACK)*2.9)
    for _,p,*_ in PICTURES:
        s=u-p
        top=2.97-.73*s*s-v
        glow=np.clip(.5+top*7,0,1)*np.exp(-s*s/.62-(v-2.87)**2/.66)
        field+=glow*.491
        a=np.abs(s-.028)-.47
        b=np.abs(v-1.929)-.612
        d=np.hypot(np.maximum(a,0),np.maximum(b,0))-.073
        field-=.153*np.exp(-np.maximum(d,0)*27)
    rgb=base+field[...,None]*[1.,1.,.945]
    prev=painted('挂画墙',rgb)
    o=mesh('挂画墙',[(-6.51,y,z) for y,z in ((BACK-.01,0),(-7.015,0),(-7.015,3.32),(BACK-.01,3.32))],
           [(0,1,2,3)],prev,[(0,0),(1,0),(1,1),(0,1)])
    o.visible_diffuse=False
    box('西侧围护',(-6.75,-6.517),(BACK-.17,-7.002),(-.114,3.53),plaster)
    box('压线',(-6.509,-6.502),(BACK,-7.016),(3.055,3.067),trim,.002)
    # Low continuous wave with a single rising shoulder in the vacant bay.
    ys=[BACK-.01,-10.58]+[-10.39+i*.026 for i in range(54)]+[-8.92,-7.02]
    def level(y):
        t=max(0,min(1,(y+10.39)/1.36))
        return .192+.99*t*t*(3-2*t)
    def strip(name,depths,heights,mat):
        verts=[(x,y,z(y)) for y in ys for x,z in zip(depths,heights)]
        faces=[(3,2,1,0)]
        for i in range(0,len(verts)-4,4):
            for j in range(4):
                k=i+(j+1)%4
                faces.append((i+j,k,k+4,i+j+4))
        faces.append(tuple(range(len(verts)-4,len(verts))))
        uv=[((y-BACK+.01)/(-7.01-BACK),z/1.3) for _,y,z in verts]
        mesh(name,verts,faces,mat,uv)
    base=np.linspace(0,1.3,256,dtype=np.float32)[:,None]
    p=np.linspace(BACK-.01,-7.02,1536,dtype=np.float32)[None,:]
    gradient=.046*base-.067*np.exp(-base*9)+.018*np.cos(p*2.3)
    apron=painted('弧线护墙',gradient[...,None]+[.457,.5,.567])
    strip('曲面护墙',[-6.515,-6.515,-6.441,-6.441],
          [lambda y:-.012,level,level,lambda y:-.012],apron)
    strip('曲面护墙 · 光带',[-6.46,-6.46,-6.435,-6.435],
          [lambda y:level(y)-.014,lambda y:level(y)+.006,
           lambda y:level(y)+.006,lambda y:level(y)-.014],led)
    # Cabinet return. The dark wall inset is edged with a rounded diffuser.
    box('转角墙体',(-6.558,-6.358),(-7.015,-.93),(.005,3.428),trim)
    # Continuous print behind a recessed diffuser. The radiused edge and
    # the light band share a UV sheet so that their grazing silhouettes
    # cannot alternate in front of each other at sub-pixel distances.
    u=np.linspace(-3.025,3.025,2048,dtype=np.float32)[None,:]
    v=np.linspace(-1.605,1.605,1088,dtype=np.float32)[:,None]
    a,b=np.abs(u)-2.655,np.abs(v)-1.219
    d=np.hypot(np.maximum(a,0),np.maximum(b,0))+np.minimum(np.maximum(a,b),0)-.26
    val=.045*np.cos(u*.85)+.037*np.cos(v*1.8)
    val+=.58*np.exp(-(d/.017)**4)+.135*np.exp(-np.abs(d)*24)
    panel=painted('壁龛扩散片',val[...,None]+[.248,.304,.417])
    mesh('轮廓灯',[(-6.35,y,z) for y,z in
                   ((-7.002,.084),(-.952,.084),(-.952,3.294),(-7.002,3.294))],
         [(0,1,2,3)],panel,[(0,0),(1,0),(1,1),(0,1)]).visible_diffuse=False
    box('壁龛下沿',(-6.34,-6.255),(-6.71,-1.24),(.046,.078),led,.008)


def ceiling():
    # A single UV field across both faces of a ceiling bay keeps long
    # diagonals and narrow radial sections out of the triangle light atlas.
    x=np.linspace(-6.78,5.94,768,dtype=np.float32)[None,:]
    y=np.linspace(BACK-.22,.40,1792,dtype=np.float32)[:,None]
    d=np.hypot(x+.445,y-WELL)
    k=.027*np.cos(.5*x)+.043*np.exp(-((d-3.2)/.9)**2)
    k-=.067*np.exp(-np.minimum(5.7-x,x+6.69)*3)
    k+=.018*np.sin(y*1.24)
    def finish(obj,base):
        obj.data.materials[0]=painted(obj.name,k[...,None]+base)
        uv=obj.data.uv_layers.new()
        for loop in obj.data.loops:
            p=obj.matrix_world @ obj.data.vertices[loop.vertex_index].co
            uv.data[loop.index].uv=((p.x+6.78)/12.72,(p.y-BACK+.22)/(.62-BACK))
        obj.visible_diffuse=False
    cover=bpy.data.objects['天花  |  背板']
    cover.scale.y=(7.42+.345)/13.85
    cover.location.y=(.345-7.42)/2
    bpy.context.view_layer.update()
    finish(cover,[.394,.429,.502])
    box('吊顶横梁',(-6.61,5.63),(-7.47,-6.846),(3.236,3.539),trim,.041)
    box('吊顶横梁 · 装饰条',(-6.48,5.46),(-7.47,-6.837),(3.223,3.24),plaster,.008)
    for x in (-5.2,-4,-2.8,-1.6,-.4,.8,2,3.2,4.4):
        lamp(x,-7.25,3.223)
    for d,h,m in ((.085,3.386,trim),(.025,3.375,led)):
        a=rounded(-.35,-3.88,10.6+d,5.54+d,.43+d/2)
        b=rounded(-.35,-3.88,10.6-d,5.54-d,.43-d/2)
        o=rim('暗藏灯槽',a,b,h,3.451 if d>.04 else 3.39,m)
        o.visible_shadow=False
    for x,y,w,h in ((-1.58,-3.52,2.54,1.18),(1.21,-3.52,2.54,1.18),(-.18,-4.98,2.38,1.34)):
        for d,z,m in ((.118,3.342,metal),(.081,3.323,white)):
            o=rim('方形顶灯',rounded(x,y,w+d,h+d,.054+d/2,4),
                  rounded(x,y,w-d,h-d,.054-d/2+.01,4),z,3.450 if d>.1 else 3.344,m)
            o.visible_shadow=False
            o.visible_diffuse=False
    # Exact radial intersection of the circular well and the rectangular slab.
    cx,cy=-.445,WELL
    r=3.05
    xl,xr,yl,yr=-6.776,5.66,BACK-.205,-7.411
    angles=sorted([2*pi*k/180 for k in range(180)]+
                  [atan2(y-cy,x-cx)%(2*pi) for x in (xl,xr) for y in (yl,yr)])
    outer=[]
    inner=[]
    for a in angles:
        x,y=cos(a),sin(a)
        t=min(((xr if x>0 else xl)-cx)/x if abs(x)>1e-6 else 1e5,
              ((yr if y>0 else yl)-cy)/y if abs(y)>1e-6 else 1e5)
        outer.append((cx+t*x,cy+t*y))
        inner.append((cx+r*x,cy+r*y))
    finish(rim('圆形中庭',outer,inner,3.306,3.57,plaster),[.437,.482,.56])
    for r1,r2,b,t,m in ((3.157,3.025,3.277,3.318,metal),(3.103,3.048,3.266,3.28,led),
                         (3.061,3.027,3.312,3.579,trim),(3.152,3.018,3.577,3.612,pale),
                         (3.124,3.072,4.509,4.56,metal)):
        rim('中庭环边',circle(cx,cy,r1,180),circle(cx,cy,r2,180),b,t,m)
    glass=bpy.data.materials['窗玻璃  |  淡蓝镀膜'].copy()
    next(n for n in glass.node_tree.nodes if n.type=='MIX_SHADER').inputs[0].default_value=.125
    for i in range(20):
        def point(k,rad=3.097):
            a=k*pi/10
            return cx+rad*cos(a),cy+rad*sin(a)
        x,y=point(i)
        loft('栏杆',[[(u,v,z) for u,v in circle(x,y,.017,12)] for z in (3.60,4.52)],metal,caps=True)
        mesh('弧形栏板',[(*point(i+k/10),z) for z in (3.63,4.49) for k in range(11)],
             [(k,k+1,k+12,k+11) for k in range(10)],glass)
    for x in (-6.347,5.364):
        box('窗帘槽',(x-.223,x+.223),(BACK-.09,-7.39),(3.173,3.311),trim,.018)
    box('后檐',(-6.55,5.52),(BACK-.095,BACK+.565),(3.138,3.36),trim,.027)
    for y in (-8.5,-10.4,-12.3,-14.2,-16.1,-18,-19.9,-21.8,-23.7,-25.6):
        lamp(4.858,y,3.306)
    for x in (-5.38,-3.62,-1.86,-.1,1.66,3.42,4.98):
        lamp(x,BACK+.23,3.138)
    for y in (-18.64,-21.82,-25):
        for x in (-4.8,-.45,3.9):
            lamp(x,y,3.306)
    # Roof above the TV and the visible part of the upper landing.
    box('楼板',(-6.78,5.673),(-7.41,.391),(3.55,3.676),plaster).visible_shadow=False
    for x in (-6.67,5.578):
        box('女儿墙',(x-.096,x+.096),(BACK-.19,.36),(3.49,3.92),plaster)
        box('压顶',(x-.123,x+.123),(BACK-.21,.38),(3.91,3.954),pale,.012)
    for y in (.281,BACK-.09):
        box('女儿墙',(-6.572,5.477),(y-.09,y+.09),(3.51,3.92),plaster)
        box('压顶',(-6.551,5.45),(y-.118,y+.118),(3.91,3.954),pale,.012)


def duplicate(root, x, y, z, yaw, scale):
    src=bpy.data.objects[root]
    obj=src.copy()
    C.objects.link(obj)
    obj.location=(x,y,z)
    obj.rotation_euler.z+=yaw
    obj.scale*=scale
    for old in src.children:
        child=old.copy()
        C.objects.link(child)
        child.parent=obj
        child.matrix_parent_inverse=old.matrix_parent_inverse.copy()


def windows():
    # A pair of folded panels still exposes the full two-panel doorway.
    glass=bpy.data.materials['窗玻璃  |  净面']
    mullions=[BACK+.014]+[-10.25-1.494*i for i in range(11,-1,-1)]
    for a,b in zip(mullions,mullions[1:]):
        box('窗框',(5.465,5.543),(a-.023,a+.023),(.006,3.206),metal,.004)
        mesh('落地玻璃',[(5.501,y,z) for y,z in ((a,.028),(b,.028),(b,3.18),(a,3.18))],
             [(0,1,2,3)],glass)
    for x in (5.459,5.536):
        box('导轨',(x-.013,x+.013),(BACK-.005,-7.19),(.002,.022),metal,.004)
    box('顶轨',(5.416,5.569),(BACK-.005,-7.19),(3.116,3.34),metal,.006)
    box('窗柱',(5.262,5.609),(-7.55,-7.064),(-.09,3.515),plaster,.016)
    for i in range(4):
        x,y=5.48,-10.25-.148*i
        # The two overlapping returns hide the hairline strip of sunlit
        # sky between adjacent jambs at grazing incidence.
        box('折扇 · 铰边',(x-.032,x+.032),(y-.023,y+.023),(.017,3.121),metal,.004)
        box('折扇 · 封边',(6.192,6.267),(y-.023,y+.023),(.017,3.121),metal,.004)
        for z in (.027,3.089):
            box('折扇 · 压条',(x+.024,6.205),(y-.019,y+.019),(z,z+.027),metal,.003)
        mesh('折扇 · 净面',[(u,y,v) for u,v in
                           ((x,.053),(6.221,.053),(6.221,3.09),(x,3.09))],[(0,1,2,3)],glass)
        if i:
            h=5.48 if i==2 else 6.229
            box('合页 · 胶条',(h-.009,h+.009),(y+.021,y+.127),(.033,3.098),metal,.003)
            for z in (.22,1.51,2.85):
                box('合页',(h-.018,h+.018),(y+.016,y+.132),(z,z+.125),trim,.005)
    # One uninterrupted plaster finish. A broad daylight gradient and
    # contact shadows meet the existing ceiling and skirting at the corners.
    box('后墙',(-6.766,5.615),(BACK-.184,BACK-.009),(-.145,3.524),plaster)
    box('后墙 · 踢脚',(-6.515,5.468),(BACK-.015,BACK+.048),(-.016,.109),trim,.006)
    x=np.linspace(-6.522,5.5,1536,dtype=np.float32)[None,:]
    z=np.linspace(-.016,3.324,432,dtype=np.float32)[:,None]
    glow=.051*np.sin(z*.96)+.075*np.sin((x+.55)*.29)
    glow+=.048*np.exp(-((x-3.8)/1.73)**2-((z-1.24)/1.19)**2)
    glow-=.074*np.exp(-(x+6.51)*2.8)+.067*np.exp(-(5.5-x)*3)
    glow-=.079*np.exp(-z*5)+.116*np.exp(-np.maximum(0,3.14-z)*4)
    finish=painted('后墙 · 灰蓝涂料',glow[...,None]+[.367,.412,.499])
    mesh('后墙 · 涂层',[(x,BACK,z) for x,z in
                      ((-6.522,-.016),(-6.522,3.324),(5.5,3.324),(5.5,-.016))],
         [(0,1,2,3)],finish,[(0,0),(0,1),(1,1),(1,0)]).visible_diffuse=False
    for x,y,a in ((-5.97,-7.093,.34),(5.013,-7.056,-1.25),(5.005,-7.768,-1.6),
                  (5.022,-17.72,-1.98),(5.022,BACK+.42,-1.98)):
        duplicate('右侧束帘  |  移动',x,y,.0,a,.965)
        box('帘盒',(x-.224,x+.22),(y-.202,y+.202),(3.147,3.32),trim,.011)
    duplicate('西侧 · 葵丛',-5.39,-6.483,0.,-.36,1.05)
    duplicate('西侧 · 葵丛',4.68,-6.60,0.,2.55,.92)


def deck():
    posts=(BACK+.025,-22.39,-17.135,-12.22,-7.33,-.138)
    lights=(-26.62,-21.37,-16.12,-11.12,-6.759,-1.152)
    end=BACK-.13
    box('露台基座',(5.483,9.08),(end-.005,.206),(-.21,-.047),trim)
    # One continuous deck UV with filtered plank seams, grain and local
    # contact shading. Its daylight cannot spill onto the original set.
    x=np.linspace(5.5,9.08,640,dtype=np.float32)[None,:]
    y=np.linspace(end,.18,4096,dtype=np.float32)[:,None]
    t=(y-end)/.205
    plank=np.floor(t)
    crevice=np.minimum(t-plank,1+plank-t)
    grain=np.sin(y*375+np.sin(x*6.13+plank*4.1)*2.21+np.sin(x*1.49+plank)*6.1)
    sun=.054*np.clip(x-6,0,1)+.026*np.cos(2*pi*(y+.087*x)/.196)
    light=sun+.015*np.sin(plank*12.5+plank**2*.1)+.006*grain
    light-=.153*np.exp(-crevice*52)+.12*np.exp(-(x-5.50)*7)
    chair=np.hypot(x-7.42,y+3.92)
    light-=.14*np.exp(-chair**2/.54)+.125*np.exp(-((chair-.658)/.069)**2)
    for py in posts:
        light-=.224*np.exp(-((x-8.963)**2+(y-py)**2)/.085)
    for py in lights:
        light-=.184*np.exp(-((x-8.84)**2+(y-py)**2)/.022)
    mat=painted('白蜡木甲板',light[...,None]+[.726,.741,.798])
    mesh('木板面',[(5.5,end,-.003),(9.079,end,-.003),(9.079,.18,-.003),(5.5,.18,-.003)],
         [(0,1,2,3)],mat,[(0,0),(1,0),(1,1),(0,1)]).visible_diffuse=False
    box('木板芯',(5.501,9.078),(end,.18),(-.049,-.009),trim)
    box('前沿压条',(9.076,9.103),(end-.014,.192),(-.139,-.008),trim,.004)
    for y in posts:
        box('檐柱',(8.89,9.036),(y-.071,y+.071),(-.005,3.142),trim,.01)
        box('柱脚',(8.87,9.056),(y-.092,y+.092),(-.006,.108),metal,.009)
        box('横梁',(5.528,9.055),(y-.09,y+.09),(2.982,3.144),pale,.009)
    for x in (5.649,8.957):
        box('纵梁',(x-.106,x+.106),(end-.031,.154),(3.125,3.265),trim,.009)
    for k in range(143):
        y=.068-.196*k
        box('百叶',(5.56,9.063),(y-.057,y+.057),(3.257,3.348),pale,.009)
    # A narrow step down to the garden between two columns.
    box('踏步',(9.095,9.401),(-10.14,-7.76),(-.139,-.062),pale,.011)
    for y in lights:
        box('步道灯',(8.779,8.903),(y-.066,y+.066),(-.004,.353),metal,.006)
        box('步道灯 · 透镜',(8.775,8.907),(y-.07,y+.07),(.346,.396),white,.006)
        box('步道灯 · 灯罩',(8.765,8.917),(y-.08,y+.08),(.393,.419),trim,.005)




def build():
    global C,plaster,trim,pale,metal,led,white
    C=bpy.data.collections.new('12 · 扩建')
    bpy.context.scene.collection.children.link(C)
    plaster=material('石膏',(.251,.301,.377),.64)
    trim=material('青灰',(.112,.148,.202),.51)
    pale=material('瓷白',(.649,.672,.797),.52)
    metal=material('深灰铝框',(.055,.057,.091),.46,.35)
    led=bpy.data.materials['舞台灯带  |  蓝紫']
    white=material('乳白灯罩',(.874,.897,1.),1.18)
    # No changes to the original camera, TV wall, bench or light rig.
    for cname in ('庭树与远山','露台与格栅雨篷'):
        collection=bpy.data.collections[cname]
        for obj in list(collection.objects):
            bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.collections.remove(collection)
    for obj in list(bpy.context.scene.objects):
        n=obj.name
        if n in ('舞台  |  底板','舞台  |  磨砂光带') or (n.startswith('窗扇  |') and int(n[-2:])>=6):
            bpy.data.objects.remove(obj,do_unlink=True)
        elif n.startswith('滑轨  |'):
            plane=obj.matrix_world.inverted()
            for v in obj.data.vertices:
                p=obj.matrix_world @ v.co
                if p.y < -7.19:
                    p.y=-7.19
                    v.co=plane @ p
    floor()
    wall()
    ceiling()
    windows()
    deck()
    for o in C.objects:
        o.visible_diffuse=False
    bpy.context.view_layer.update()
