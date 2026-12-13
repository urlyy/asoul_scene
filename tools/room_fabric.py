"""Dedicated clothing, upholstery and print export for the bedroom (scene 6).

All light and contact gradients are evaluated in Blender world coordinates.
The original objects still participate in the room's Cycles shadow pass.
"""
import bpy
import numpy as np
from surface import get


def _sat(v):
    return np.clip(v, 0, 1)


def _spot(a, b):
    return np.exp(-(a*a + b*b))


def _uv(mesh, layer=None):
    # Each cloth pattern and photo plane has one UV per vertex. The two
    # sides of a Solidify modifier have separate vertices and identical UVs.
    source = mesh.uv_layers[layer] if layer else mesh.uv_layers.active
    ids = get(mesh.loops, 'vertex_index', 1, np.int32).ravel()
    uv = np.empty((len(mesh.vertices),2), np.float32)
    uv[ids] = get(source.data,'uv',2)
    return uv


def _fabric(collection, name, mesh, xyz, normals):
    """Return a linear-light scale and, for printed fabrics, a texture."""
    x,y,z = xyz.T
    nx,ny,nz = normals.T
    # Large warm key on the room side and broad cool fill from the window.
    key = _sat(.5 + .5*(.78*nz - .39*ny + (.47 if x.mean()<0 else -.47)*nx))
    light = .44 + .64*key
    gain = np.array([1.,.963,.93])
    if collection.startswith('03 '):
        # Distance from the crests darkens both walls of each curtain pleat.
        crest = _sat((-.039-y)*8.4)
        light = .58 + .20*crest + .12*abs(ny)
        light *= 1 - .23*_sat((.62-z)*2)
        gain = np.array([1.,.96,.94]) + _sat((z-1.85)*1.25)[:,None]*[-.18,.012,.20]
    elif collection.startswith('12 '):
        # Pale blue down with warm reflected light on the hanging side.
        top = _sat(.85*nz - .09*ny + .075*nx + .08)
        gain = np.array([1.,.89,.80]) + top[:,None]*[.21,.27,.29]
        light = .769 + .22*key + .081*_spot((x+1.8)/.58,(y+1.1)/.42)
        light -= .12*_sat((.32-z)*5)
        if name == '羽绒被身':
            light -= .16*np.exp(-((x+1.945)/.037)**2)
            light -= .085*_spot((x+1.136)/.024,(y+1.)/.65)
    elif collection.startswith(('10 ','11 ')):
        light += .012 + .075*_spot((x+2.79)/.28,(y+1.20)/.27)
        if name.startswith(('睡枕','白方枕')) and name.endswith('滚边'):
            # Keep the narrow cord close in tone to the adjacent cotton,
            # independent of the individual facets around its cross-section.
            light = .87 + .08*_sat((z-.48)*5.)
        elif name.startswith('睡枕'):
            light -= .44*_spot((x+2.70)/.105,(y+1.26)/.147)
            light -= .42*_spot((x+2.69)/.115,(y+.676)/.16)
            light -= .22*_sat((.53-z)*12.)
        elif name == '白方枕':
            light = .48 + .596*key - .19*_sat((.633-z)*11.)
            gain = np.array([1.,.996,.979])
        elif name.startswith('床头'):
            light -= .22*_sat((.79-z)*5.)
        elif name in ('软床垫','床笠包绳'):
            light -= .19*_sat((-1.01-x)*11.)
        else:
            light -= .22*_sat((.64-z)*10.)
    elif collection.startswith('14 '):
        # Keep the brushed pile variation of the orange and apricot panels
        # from the same vertex layer the Blender shaders use. The separate
        # piping has no pile and only needs the light along each seam.
        pile = mesh.color_attributes.get('橘绒')
        gain = np.array([1.,1.035,1.10])
        if pile is not None:
            gain = gain * get(pile.data,'color',4)[:,:3]**(1/2.2)
        light = .53 + .51*_sat(.5 + .5*(.72*nz - .68*ny - .09*nx))
        if name.startswith('橘瓣包缝'):
            light = .75 + .16*_sat((z-.04)*5.)
        light *= 1 - .32*np.exp(-np.maximum(0,z-.01)/.046)
        light *= 1 - .27*_sat((y+.58)*3.4)*_sat((.42-z)*5)
        light *= 1 - .20*_spot((x-.013)/.046,(z-.22)/.12)
        light *= 1 - .18*_spot((x-.411)/.046,(z-.178)/.095)
        light *= 1 - .15*_spot((x+.324)/.049,(z-.15)/.11)
        if name.startswith('软靠背'):
            light *= 1 - .16*np.exp(-((x-.042)/.064)**2)
    elif collection.startswith('玩偶｜'):
        height = .772 if '靠背' in collection else .435 if '坐垫' in collection else .009
        light = (.33 + .74*key)*(1 - .56*np.exp(-np.maximum(0,z-height)/.031))
        light *= 1 - .17*_sat((.125+height-z)*9.)
    elif collection.startswith('软装｜'):
        if name.startswith('鲸鲨地垫'):
            return np.ones_like(xyz), 'S_rug.jpg', _uv(mesh)
        if name.startswith(('奶油色沙发巾','沙发巾')):
            light = .78 + .23*_sat(.1+.65*nz-.31*nx-.29*ny)
            for a,b in ((1.79,-1.906),(1.72,-1.708),(1.81,-1.27),(1.79,-1.47),
                        (2.15,-1.074),(2.15,-1.319),(2.14,-1.839),(2.13,-1.571)):
                light -= .55*_spot((x-a)/.117,(y-b)/.114)*_spot((z-(.77 if a>2 else .44))/.13,0)
            light -= .16*_spot((x-1.96)/.13,(z-.44)/.1)
            light *= 1 - .24*_sat((.095-z)*12)
            return (gain*np.maximum(.08,light[:,None]))**2.2, 'S_quilt.png', _uv(mesh)
        light *= 1 - .19*_sat((.46-z)*9)
    elif name.startswith(('格子桌布','手织亚麻桌旗')):
        # Warm light on the top, weaker bounced light on the hanging sides.
        light = .69 + .16*key + .31*_sat(nz) + .064*_sat((z-.58)*2.3)
        light *= 1 - .22*_spot((x-1.71)/.20,(y+2.84)/.19)*_sat(nz)
        light *= 1 - .16*_spot((x-1.72)/.18,(y+3.48)/.16)*_sat(nz)
        gain = np.array([1., .933, .855])
        if name == '格子桌布':
            # The original shader adds two 20.5 rad/m woven bands in the
            # undraped pattern coordinates, so checks follow the folds.
            bands = _sat(np.sin(_uv(mesh)*20.5)*14 + .5).mean(axis=1)
            gain = gain*(1. - bands[:,None]*[.119,.142,.172])
        elif name == '手织亚麻桌旗':
            scale = (gain*light[:,None])**2.2
            return scale, 'runner.png', _uv(mesh)*59.
    return (gain*np.maximum(.08,light[:,None]))**2.2, None, None


def _runner(path):
    """Generate one period of the Blender runner's 118 checks/metre weave."""
    texture = bpy.data.images.new('Table runner',width=32,height=32,alpha=False)
    v,u = np.mgrid[:32,:32]
    cells = ((u//16 + v//16)%2)[:,:,None]
    rgb = np.where(cells, [169,156,145], [116,101,93])
    rgba = np.ones((32,32,4),np.float32)
    rgba[:,:,:3] = rgb/255.
    texture.pixels.foreach_set(rgba.ravel())
    texture.file_format = 'PNG'
    texture.save(filepath=str(path))
    bpy.data.images.remove(texture)


class RoomFabric:
    def __init__(self, folder, materials, groups):
        self.folder, self.materials, self.groups = folder, materials, groups
        self.slots = {}

    def _batch(self, xyz, triangles, linear, image=None, uv=None, *, smooth=True):
        key = (image, smooth)
        if key not in self.slots:
            self.slots[key] = len(self.materials)
            info = dict(color=[1,1,1], strength=1., alpha=1., unlit=True,
                        surface=image is None and smooth, cutout=False, glow=1.)
            if image:
                info['file'] = image
                # Keep the packed file byte-for-byte. Sending these relatively
                # small original prints through the bake atlas loses detail.
                if image == 'runner.png':
                    _runner(self.folder/image)
                else:
                    (self.folder/image).write_bytes(bpy.data.images[image].packed_file.data)
            self.materials.append(info)
        idx = self.slots[key]
        color = None
        if linear is not None:
            dtype = np.uint16 if self.materials[idx]['surface'] else np.uint8
            color = np.rint(_sat(linear)*np.iinfo(dtype).max).astype(dtype)
        if uv is not None:
            uv = uv.astype(np.float32)
            uv[:,1] = 1 - uv[:,1]
        pos = xyz[:,[0,2,1]]
        pos[:,2] *= -1
        self.groups[idx,-1,uv is not None,color is not None].append(
            (pos, triangles.astype(np.uint32), uv, color, None, None))

    def _print(self, obj, xyz, triangles):
        mesh = obj.data
        layers = [n.image for n in obj.material_slots[0].material.node_tree.nodes
                  if n.type == 'TEX_IMAGE' and n.image]
        for image in layers:
            tri = triangles
            layer = None
            if len(layers) == 2:
                # Use the full clear capture. The much smaller, oblique
                # night capture creates a visible seam at the top in WebGL.
                if image.name != 'P_dance.png':
                    continue
                layer = 'dance'
            margin = .5/np.asarray(image.size)
            uv = _uv(mesh,layer)
            if layer == 'dance':
                uv[:,1] *= .88
            uv = np.clip(uv,margin,1-margin)
            self._batch(xyz,tri,None,image.name,uv)

    def _pleated_lamp(self, obj, xyz, triangles, matrix):
        # Adjacent pleats have different inks and normals. Keep a hard edge
        # between them even when the room's vertex radiance is smoothed.
        mesh = obj.data
        normal = get(mesh.polygons,'normal',3) @ np.linalg.inv(matrix[:3,:3])
        normal /= np.maximum(1e-8,np.linalg.norm(normal,axis=1,keepdims=True))
        nx,ny,nz = normal.T
        key = _sat(-.84*nx - .23*ny + .49*nz)
        paper = np.array([s.material.diffuse_color[:3] for s in obj.material_slots])
        base = paper[get(mesh.polygons,'material_index',1,np.int32).ravel()]
        rgb = base*(.35 + .53*key)[:,None] + (key**24)[:,None]*[.058,.060,.076]
        face = get(mesh.loop_triangles,'polygon_index',1,np.int32).ravel()
        self._batch(xyz[triangles.ravel()],np.arange(triangles.size).reshape(-1,3),
                    np.repeat(rgb[face],3,axis=0))

    def _rug(self, xyz, triangles, uv):
        # The outline is a single n-gon with no vertices beneath the toys.
        # Give its long triangles enough samples for soft contact shadows.
        p = xyz[triangles]
        wide = np.max(np.ptp(p,axis=1),axis=1) > .12
        n = 12
        rows = [(i,j) for i in range(n+1) for j in range(n+1-i)]
        weights = np.array([(i,j,n-i-j) for i,j in rows],np.float32)/n
        index = {v:k for k,v in enumerate(rows)}
        faces = []
        for (i,j),a in index.items():
            if i+j < n:
                b,c = index[i+1,j],index[i,j+1]
                faces.append((a,b,c))
                if i+j+1 < n:
                    faces.append((c,b,index[i+1,j+1]))
        extra = np.arange(wide.sum())[:,None,None]*len(rows)+np.array(faces)+len(xyz)
        tri = np.vstack((triangles[~wide], extra.reshape(-1,3)))
        def split(field):
            return np.vstack((field,(weights @ field[triangles[wide]]).reshape(-1,field.shape[1])))
        pos = split(xyz)
        x,y,_ = pos.T
        ao = 1 - .67*_spot((x-1.056)/.18,(y+2.054)/.138) - .57*_spot((x-.97)/.225,(y+1.008)/.19)
        ao -= .24*_sat((x-1.263)*15)
        self._batch(pos,tri,np.repeat(ao[:,None]**2.2,3,axis=1),'S_rug.jpg',split(uv))

    def add(self, obj, world):
        name = obj.name.split('.')[0]
        collections = obj.original.users_collection
        group = collections[0].name if collections else ''
        photo = name in ('拼贴插图','画面','海报 · 舞台','海报 · 夏日','海报 · 舞房','相框 · 三人合影')
        crust = name == '炸鸡 · 琵琶腿' and '酥皮色' in obj.data.color_attributes
        if not (photo or crust or name == '手风琴褶灯罩' or group.startswith(('11 ','12 ','14 ','软装｜','玩偶｜'))
                or (group.startswith('10 ') and name.startswith(('床头','床笠','软床垫','布包扣')))
                or (group.startswith('03 ') and name in ('褶皱遮光帘','包边','帘脚包缝'))
                or name.startswith(('格子桌布','手织亚麻桌旗'))):
            return False
        mesh = obj.data
        mesh.calc_loop_triangles()
        tri = get(mesh.loop_triangles,'vertices',3,np.int32)
        matrix = np.asarray(world,np.float32)
        xyz = get(mesh.vertices,'co',3) @ matrix[:3,:3].T + matrix[:3,3]
        if name == '手风琴褶灯罩':
            self._pleated_lamp(obj,xyz,tri,matrix)
            return True
        if photo:
            self._print(obj,xyz,tri)
            return True
        normals = get(mesh.vertices,'normal',3) @ np.linalg.inv(matrix[:3,:3])
        normals /= np.maximum(1e-8,np.linalg.norm(normals,axis=1,keepdims=True))
        if crust:
            # Preserve the small variations of the modelled fried coating.
            # The lighter counter also fills in the shadow underneath it.
            dye = get(mesh.color_attributes['酥皮色'].data,'color',4)[:,:3]
            sun = _sat(normals @ [.56,-.36,.75])
            bounce = _sat(-normals[:,2]) * .115
            light = (.54 + .60*sun + bounce) * (1 - .50*np.exp(-np.maximum(0,xyz[:,2]-.761)/.008))
            self._batch(xyz,tri,dye*light[:,None],smooth=False)
            return True
        scale, image, uv = _fabric(group,name,mesh,xyz,normals)
        if image == 'S_rug.jpg':
            self._rug(xyz,tri,uv)
        elif image:
            self._batch(xyz,tri,scale,image,uv)
        else:
            for i,slot in enumerate(obj.material_slots):
                sub = tri
                if len(obj.material_slots) > 1:
                    sub = tri[get(mesh.loop_triangles,'material_index',1,np.int32).ravel()==i]
                self._batch(xyz,sub,scale*slot.material.diffuse_color[:3])
        return True
