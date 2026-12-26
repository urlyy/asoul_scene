"""Depth registration of the avenue's main screen using the original camera as pivot."""
import numpy as np

FACTOR = 2.71
PIVOT = np.array((0., 0., 1.68))
TAG = 'avenue_depth'


def at_back(o):
    return o.type == 'MESH' and (o.name in ('正厅 · 主体', '远空') or
        any(c.name.startswith(('04   中央横屏','中心塔楼')) for c in o.users_collection))


def lower_roof(scene):
    """A3/4/6 place the front parapet at 62 m. Keep the opening
    frustum, display, and lower floors below 35 m in their exact positions.
    """
    if scene.get('street_roof') == 62:
        return
    for ob in scene.objects:
        if not at_back(ob) or ob.name=='远空': continue
        matrix = ob.matrix_world
        if max((matrix @ v.co).z for v in ob.data.vertices) <= 35.: continue
        if ob.data.users>1:
            ob.data=ob.data.copy()
        inv=matrix.inverted()
        for v in ob.data.vertices:
            p=matrix @ v.co
            if p.z>35.:
                p.z=35.+(p.z-35.)*.622
                v.co=inv @ p
        ob.data.update()
    scene['street_roof']=62


def register(scene):
    import bpy
    from mathutils import Matrix, Vector
    if abs(scene.get(TAG,1.)-FACTOR)<1e-5:
        lower_roof(scene)
        return
    bpy.context.view_layer.update()
    ratio = FACTOR / scene.get(TAG,1.)
    t = Matrix.Translation(Vector(PIVOT))
    transform = t @ Matrix.Scale(ratio,4) @ t.inverted()
    matrices = [(o,transform @ o.matrix_world) for o in scene.objects if at_back(o)]
    for ob,m in matrices:
        ob.matrix_world = m
    bpy.context.view_layer.update()
    for ob,m in matrices:
        assert np.max(np.abs(np.array(ob.matrix_world)-np.array(m)))<.0002,ob.name
    scene[TAG]=FACTOR
    lower_roof(scene)


def sync(meta,mem):
    """Remap the existing UV-split atlas vertices once, before appending streets.
    A fresh full export already contains the evaluated coordinates.
    """
    import bpy
    scene=bpy.context.scene
    target=scene.get(TAG,1.)
    if target == 1.: return
    meta['far']=float(scene.camera.data.clip_end) if scene.camera else 420.
    o=next(o for o in scene.objects if o.type=='MESH' and o.name.startswith('原图画面 · 04'))
    assert abs((o.matrix_world @ o.data.vertices[0].co).y-target*45.74)<.001
    def pts(mesh):
        start,size=mesh['positions']
        return np.frombuffer(mem,dtype='<f4',offset=start,count=size//4).reshape(-1,3)
    # Locate the original screen stream by its geometry and texture.
    screen=next(m for m in meta['meshes'] if 'instances' not in m and
                '冬日奇迹' in meta['materials'][m['material']]['name'] and
                np.ptp(pts(m)[:,2])<.001 and pts(m)[0,2]<-44)
    if abs(pts(screen)[0,2]+target*45.74)<.001:
        # A re-export from Blender already has the adjusted roof. For the
        # original atlas, apply the identical mapping to split UV vertices.
        if scene.get('street_roof')==62:
            pieces=[]
            for m in meta['meshes']:
                if 'instances' in m:continue
                a=pts(m)
                ids=(a[:,2]<-123.)&(a[:,2]>-144.5)&(np.abs(a[:,0])<36.)&(a[:,1]>35.)
                if ids.any(): pieces.append((a,ids))
            if pieces and max(a[ids,1].max() for a,ids in pieces)>72.:
                for a,ids in pieces:
                    a[ids,1]=35.+(a[ids,1]-35.)*.622
        return
    prior=-float(pts(screen)[0,2])/45.74
    ratio=target/prior
    deps=bpy.context.evaluated_depsgraph_get()
    v=[]
    for ob in scene.objects:
        if not at_back(ob): continue
        obj=ob.evaluated_get(deps)
        a=np.empty((len(obj.data.vertices),3),np.float32)
        obj.data.vertices.foreach_get('co',a.ravel())
        m=np.asarray(obj.matrix_world)
        p=PIVOT+(a@m[:3,:3].T+m[:3,3]-PIVOT)/ratio
        v.append(p[:,(0,2,1)]*(1,1,-1))
    points=np.vstack(v)
    def key(x,shift):
        a=np.floor(x.astype('float64')*1000+shift).astype(np.int64)
        return (a[:,0]<<40)+(a[:,1]<<20)+a[:,2]
    hashes=[(s,np.unique(key(points,s))) for s in (0.,.25,.5,.75)]
    for mesh in meta['meshes']:
        if 'instances' in mesh: continue
        a=pts(mesh)
        ids=np.flatnonzero(a[:,2]<-42)
        if not len(ids):continue
        hit=np.zeros(len(a),bool)
        for shift,batch in hashes:
            hit[ids]|=np.isin(key(a[ids],shift),batch,kind='sort')
        if not np.any(hit):continue
        start,size=mesh['indices']
        tri=np.frombuffer(mem,dtype='<u4',offset=start,count=size//4).reshape(-1,3)
        assert not np.any(np.ptp(hit[tri].astype(np.int8),axis=1)),'incomplete hall geometry'
        center=np.array([0,1.68,0])
        a[hit]=(a[hit]-center)*ratio+center
    assert abs(pts(screen)[0,2]+target*45.74)<.001


def concourse(g):
    """Return walls join both existing poster housings to the central hall."""
    g.group('中央广场 · 弧面导向灯')
    for s in (-1,1):
        g.box((s*2.586,43.598,2.361),(.699,.219,.103),'413441')
        def trim(t,d,h):
            return s*(2.219+2.251*t),43.393+1.754*t*t+d,2.43+h
        for i in range(16):
            a,b=i/16,(i+1)/16
            def band(v,w,c):
                g.face([trim(a,*v),trim(b,*v),trim(b,*w),trim(a,*w)],c,False)
            band((.231,.071),(.028,.077),'524353')
            band((.028,.077),(0,.042),'b68566')
            band((0,.042),(-.009,-.028),['ffab63' if i<2 else 'fff2c5',
                 'fff9df','ffcb8a','ffb46c' if i<4 else 'ffe3aa'])
            band((-.009,-.028),(.012,-.065),'e97843')
            band((.012,-.065),(.236,-.064),'46323a')
            band((.236,-.064),(.231,.071),'373039')
        for t in (.26,.61,.87):
            g.tube(trim(t,.15,-.021),(s*(2.219+2.251*t),45.046,2.409),.042,'302b35',8)
    g.group('中央广场 · 窗廊与台基')
    y0,y1=45.955,46.2*FACTOR
    z0,z1=2.186,1.68+(.532*FACTOR)
    w0,w1=6.052,6.083*FACTOR
    def p(s,t,h=0,offset=0):
        return s*(w0+(w1-w0)*t+offset),y0+t*(y1-y0),z0+t*(z1-z0)+h
    for j in range(25):
        a,b=j/25,(j+1)/25
        def floor_colour(t):
            return '%02x%02x%02x'%tuple(round(v-9*t) for v in (55,58,80))
        g.face([p(-1,a),p(1,a),p(1,b),p(-1,b)],
               [floor_colour(t) for t in (a,a,b,b)],False)
        for s in (-1,1):
            def wall(t,h,offset):
                return p(s,t,h*slope(t),offset)
            def slope(t):
                return 1+(FACTOR-1)*t
            def panel(lo,hi,d,col):
                g.face([wall(a,lo,d),wall(b,lo,d),wall(b,hi,d),wall(a,hi,d)],col,False)
            panel(0,7,0,'202338')
            panel(.14,.33,-.034,'414157')
            panel(1.24,6.14,-.072,('1b2035','1f263b','343652','30334e'))
            panel(6.24,6.72,-.063,'482834')
            panel(7.01,7.14,-.041,'605567')
            g.face([wall(a,7,0),wall(b,7,0),wall(b,7,15),wall(a,7,15)],'31374e')
            g.face([wall(a,0,15),wall(a,7,15),wall(b,7,15),wall(b,0,15)],'333b57')
            g.tube(wall(a,-.12,-.09),wall(a,7.12,-.09),.132,'453846',8)
    for s in (-1,1):
        g.box((s*13.72,47.98,4.49),(14.94,3.91,9.35),'333850')
    g.box((0,85.21,.82),(67,78.41,2.526),'292c41')
    g.face([p(-1,0),p(1,0),p(1,0,-2.25),p(-1,0,-2.25)],'36384b')
