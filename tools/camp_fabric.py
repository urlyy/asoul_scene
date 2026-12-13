"""Keep scene 13's original UV prints separate from the lighting of the campsite."""
import bmesh
import bpy
import numpy as np

from surface import configure_bake, denoise, get, proxy_material


PRINTS = {
    '纱线   /   草莓牛乳': 'picnic',
    '天幕   /   柠檬苏打': 'awning',
    '床品｜樱桃格': 'quilt',
    '棉布｜干燥玫瑰・白底波点': 'dots',
    '斜纹棉｜柠檬格': 'lemon',
    '棕榈叶｜夏日微风': 'palm',
    '柑橘与薄荷｜海滩丝印': 'rug',
}


SKY = '天穹   /   星夜渐变'


def bake_sky(scene, folder):
    """Bake the dome's emission on its full UVs, including the cloud masks."""
    dome, = (o for o in scene.objects if o.type == 'MESH' and not o.hide_render
             and o.active_material and o.active_material.name == SKY)
    tree = dome.active_material.node_tree
    previous = tree.nodes.active
    image = bpy.data.images.new('Camp sky', width=6144, height=1536, alpha=False)
    target = tree.nodes.new('ShaderNodeTexImage')
    try:
        target.image = image
        tree.nodes.active = target
        bpy.ops.object.select_all(action='DESELECT')
        dome.select_set(True)
        bpy.context.view_layer.objects.active = dome
        configure_bake(scene)
        scene.cycles.samples = 1  # Emission only, no light sampling.
        bpy.context.view_layer.update()
        result = bpy.ops.object.bake(type='EMIT', target='IMAGE_TEXTURES', margin=2,
                                     margin_type='EXTEND', use_clear=True, use_selected_to_active=False)
        if 'FINISHED' not in result:
            raise RuntimeError('Could not bake the camp sky')
        image.file_format='PNG'
        image.save(filepath=str(folder/'dome.png'))
    finally:
        tree.nodes.remove(target)
        tree.nodes.active = previous
        bpy.data.images.remove(image)


def _print_texture(mat, path):
    """Sample the Blender node pattern in textile space, independent of topology."""
    nodes = mat.node_tree.nodes
    image = next((n.image for n in nodes if n.type == 'TEX_IMAGE'), None)
    if image:
        path.write_bytes(image.packed_file.data)
        return
    ramp = next(n.color_ramp for n in nodes if n.type == 'VALTORGB')
    size = 1024
    t = (np.arange(size, dtype=np.float32)+.5)/size
    u, v = t[None,:], t[:,None]
    dots = next((n for n in nodes if n.type == 'TEX_VORONOI'), None)
    if dots:
        angle = next(n.inputs['Angle'].default_value for n in nodes if n.type == 'VECTOR_ROTATE')
        c, s = np.cos(angle), np.sin(angle)
        scale = dots.inputs['Scale'].default_value
        # Zero randomness places each dot at the centre of its Voronoi cell.
        q = np.hypot(((u*c-v*s)*scale)%1-.5, ((u*s+v*c)*scale)%1-.5)
    else:
        waves = [n for n in nodes if n.type == 'MATH' and n.operation in ('SINE','COSINE')]
        q = 0.
        for axis, wave in zip((u,v), waves, strict=True):
            op = wave.inputs[0].links[0].from_node
            a = axis * op.inputs[1].default_value
            value = (np.sin(a + op.inputs[2].default_value) if wave.operation == 'SINE'
                     else np.cos(a))
            q = q + .5*np.clip(.5+value/.08, 0., 1.)
    lut = np.array([ramp.evaluate(i/1024.)[:3] for i in range(1025)], np.float32)
    rgb = lut[np.rint(q*1024).astype(np.int32)]
    rgba = np.ones((size,size,4), np.float32)
    rgba[:,:,:3] = np.where(rgb < .0031308, rgb*12.92, 1.055*rgb**(1/2.4)-.055)
    texture = bpy.data.images.new(path.name,width=size,height=size,alpha=False)
    texture.pixels.foreach_set(rgba.ravel())
    texture.file_format = 'PNG'
    texture.save(filepath=str(path))
    bpy.data.images.remove(texture)


def _pool(x,y):
    return np.exp(-(x*x+y*y))


def _light(kind, xyz, normal):
    """Blue sky fill, warm pools and contact shade in the set's world coordinates."""
    x,y,z = xyz.T
    if kind == 'rug':
        # The patterned round mat lies at the edge of the ground spotlight.
        cosine = 1.29 / np.sqrt(1.29**2 + (x+.048)**2 + (y+1.1)**2)
        f = np.clip((cosine-np.cos(2.41/2))/(1-np.cos(2.41/2)),0.,1.)
        light = [.16,.21,.22] + (cosine**3 * f*f*(3-2*f))[:,None]*[1.13,.95,.52]
        light += _pool((x+1.09)/3,(y+3.21)/2)[:,None]*[.15,.104,.055]
        # The chest sits at an angle to the print. Project its footprint
        # onto the rug so the shadow is still visible around all four corners.
        u=.83*(x-1.634)+.56*(y+3.43)
        v=-.56*(x-1.634)+.83*(y+3.43)
        distance=np.hypot(np.maximum(abs(u)-.355,0),np.maximum(abs(v)-.268,0))
        shade=(1-.67*np.exp(-distance/.064))*(1-.34*_pool(u/.48,(v+.19)/.53))
        r=np.hypot(x-2.93,y+1.48)
        shade *= (1-.63*np.exp(-((r-.4)/.14)**2))*(1-.41*_pool((x-2.8)/.83,(y+1.53)/.74))
        shade *= 1-.47*_pool((x-2.47)/.14,(y+1.7)/.22)
        return light*shade[:,None]
    nx,ny,nz = normal.T
    if kind == 'awning':
        return np.array([.105,.16,.245])*(.68+.41*np.maximum(nz,0))[:,None]
    if kind == 'picnic':
        light = [.101,.144,.221] + _pool((x+.05)/1.36,(y+.65)/1.18)[:,None]*[.29,.18,.084]
        light += _pool((x-1.8)/1.4,(y-.35)/1.2)[:,None]*[.092,.072,.022]
        shade = 1-.36*_pool((x+2.16)/.64,(y-3.1)/1.15)
        # Ground the soft props with a broad penumbra, plus a darker
        # contact patch following the footprint of each cushion.
        for cx,cy,rx,ry in [(-.24,4.40,.36,.22),(1.56,3.21,.34,.31),
                             (1.99,3.05,.26,.31),(1.91,2.07,.32,.34),
                             (2.25,1.62,.23,.25),(2.28,.9,.23,.38)]:
            d=((x-cx)/rx)**2+((y-cy)/ry)**2
            shade *= (1-.62*np.exp(-d*.68))*(1-.88*np.exp(-d**2))
        shade *= 1-.45*_pool((x-2.42)/.18,(y-1.64)/1.36)
        return light*shade[:,None]
    # Pillow fronts face the cooler beach on the left and the lanterns at
    # the tent entrance on the right. Keep the shaded folds and lower seams.
    key = np.clip(.42-.23*nx-.18*ny+.48*nz,0.,1.)
    shade = (.13+.91*key)*(1-.81*np.exp(-np.maximum(z,0)/.108))
    light = [.068,.113,.17] + _pool((x-2.1)/1.34,(y-.77)/1.05)[:,None]*[.176,.12,.045]
    shade *= 1-.38*_pool((x-2.44)/.19,(y-1.58)/1.25)
    if kind == 'palm':
        shade *= 1-.32*_pool((x-2.22)/.17,(y-1.81)/.29)
    if kind == 'dots':
        shade *= 1-.41*_pool((x-2.23)/.34,(y-1.29)/.12)
    if kind == 'quilt':
        shade *= .24+.64*np.clip(1-(x-2.45)/1.21,0.,1.)
    if kind == 'lemon':
        shade *= .73
    return light*shade[:,None]


def _disc(xyz, tri, uv):
    # The printed rug is one 384-sided polygon. Add concentric rings to its
    # upper face so the light pool can fall across the centre of the print.
    top = xyz[:,2] > np.mean(xyz[:,2])
    idx = np.flatnonzero(top)
    centre = xyz[idx].mean(axis=0)
    tri = tri[~top[tri].all(axis=1)]
    k = np.arange(47,0,-1,dtype=np.float32)[:,None,None]/48
    rings = np.vstack((idx,len(xyz)+np.arange(47*len(idx)).reshape(47,-1)))
    xyz = np.vstack((xyz,(centre+(xyz[idx]-centre)*k).reshape(-1,3)))
    uv = np.vstack((uv,(.5+(uv[idx]-.5)*k).reshape(-1,2)))
    nxt = np.roll(rings,-1,axis=1)
    sides = np.stack((rings[:-1],nxt[:-1],nxt[1:],rings[:-1],nxt[1:],rings[1:]),axis=2)
    cap = np.column_stack((rings[-1],nxt[-1],np.full(len(idx),len(xyz))))
    return np.vstack((xyz,centre)), np.vstack((tri,sides.reshape(-1,3),cap)), np.vstack((uv,[.5,.5]))


def _porcelain_light(xyz, rgb):
    """Share diffuse light across the joins of the small ceramic reliefs."""
    # Sample all four pieces in the same 18 mm grid. Ignore vertices buried
    # inside the clay and give each occupied cell equal weight, regardless of
    # how densely the nose, curl or bow tie has been tessellated.
    p = (xyz - xyz.min(axis=0)) / .018 + 4
    shape = np.ceil(p.max(axis=0)).astype(int) + 5
    grid = np.zeros((*shape, 4), np.float32)
    exposed = rgb.max(axis=1) > .001
    cells = tuple(np.rint(p[exposed]).astype(int).T)
    np.add.at(grid, cells, np.column_stack((rgb[exposed], np.ones(exposed.sum(), np.float32))))
    grid /= np.maximum(grid[...,3:], 1)
    for axis in range(3):
        for _ in range(2):
            grid = (np.roll(grid, 1, axis) + 2*grid + np.roll(grid, -1, axis)) * .25
    base = p.astype(int)
    frac = p - base
    sample = np.zeros((len(p), 4), np.float32)
    for corner in np.ndindex(2, 2, 2):
        weight = np.prod(np.where(corner, frac, 1-frac), axis=1, keepdims=True)
        sample += weight * grid[tuple((base + corner).T)]
    fill = sample[:,:3] / np.maximum(sample[:,3:], 1e-6)
    # Keep the modelling of the lower body, with softer joins on the upper reliefs.
    detail = .33 + .45 * np.clip((.85 - xyz[:,2:3]) / .18, 0, 1)
    return fill + detail * np.clip(rgb-fill, -.52*fill, .6*fill)


def bake_porcelain(scene):
    pieces = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render
              and o.active_material and o.active_material.get('campStatue')]
    bpy.ops.object.select_all(action='DESELECT')
    layers = {}
    try:
        for obj in pieces:
            obj.select_set(True)
            attrs = obj.data.color_attributes
            layers[obj] = attrs.new(name='Ceramic light', type='FLOAT_COLOR', domain='POINT')
            attrs.active_color = layers[obj]
        bpy.context.view_layer.objects.active = pieces[0]
        bpy.context.view_layer.update()
        configure_bake(scene)
        scene.cycles.samples = max(scene.cycles.samples, 256)
        result = bpy.ops.object.bake(type='COMBINED', pass_filter={'DIFFUSE','COLOR','DIRECT','INDIRECT'},
                                     target='VERTEX_COLORS', use_clear=True, use_selected_to_active=False)
        if 'FINISHED' not in result:
            raise RuntimeError('Could not bake ceramic lighting')
        points, colors = [], []
        for obj in pieces:
            mx = np.array(obj.matrix_world, np.float32)
            points.append(get(obj.data.vertices, 'co', 3) @ mx[:3,:3].T + mx[:3,3])
            colors.append(get(layers[obj].data, 'color', 4)[:,:3])
        light = _porcelain_light(np.concatenate(points), np.concatenate(colors))
        parts = np.split(light, np.cumsum([len(p) for p in points[:-1]]))
        for obj, rgb, baked in zip(pieces, parts, colors):
            if obj.get('campBow'):
                # The knot and flared wings are the same porcelain as the chest.
                # Keep the folds at the knot and a soft shadow on the underside.
                rgb += .25 * np.clip(baked - rgb, -.4*rgb, .5*rgb)
                normal = get(obj.data.vertices, 'normal', 3)
                up = np.array(obj.matrix_world.to_3x3().inverted().col[2].normalized())
                rgb *= 1. + .29 * np.clip((normal @ up)[:,None], -1., .24)
        return {obj.name: rgb for obj, rgb in zip(pieces, parts)}
    finally:
        for obj, layer in layers.items():
            obj.data.color_attributes.remove(layer)


SAND = '海滩   /   弧形岸线'


def bake_sand(scene, folder, materials, groups):
    """Use a single continuous XY lightmap for the long, narrow beach faces."""
    beach = scene.objects[SAND]
    original = beach.data
    mesh = original.copy()
    width, height = 2048, 3072
    image = bpy.data.images.new('Beach light', width=width, height=height, float_buffer=True)
    mat = proxy_material(beach.active_material, image)
    try:
        # Concentrate texels around the camp. Split the flat sand at density
        # changes so both triangles on every strip interpolate the same UV.
        bm = bmesh.new()
        bm.from_mesh(mesh)
        for y in (-11., 18.):
            bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces],
                                   plane_co=(0., y, 0.), plane_no=(0., 1., 0.))
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        mesh.materials[0] = mat
        beach.data = mesh
        xyz = get(mesh.vertices, 'co', 3)
        uv = np.empty((len(xyz), 2), np.float32)
        uv[:, 0] = np.interp(xyz[:, 0], [xyz[:, 0].min(), -11., 9., xyz[:, 0].max()],
                             [.005, .07, .93, .995])
        uv[:, 1] = np.interp(xyz[:, 1], [xyz[:, 1].min(), -11., 18., xyz[:, 1].max()],
                             [.005, .06, .91, .995])
        layer = mesh.uv_layers.new(name='BeachUV', do_init=False)
        corners = get(mesh.loops, 'vertex_index', 1, np.int32).ravel()
        layer.data.foreach_set('uv', uv[corners].ravel())
        bpy.ops.object.select_all(action='DESELECT')
        beach.select_set(True)
        bpy.context.view_layer.objects.active = beach
        bpy.context.view_layer.update()
        configure_bake(scene)
        result = bpy.ops.object.bake(type='COMBINED', pass_filter={'DIFFUSE','DIRECT','INDIRECT','GLOSSY'},
                                     target='IMAGE_TEXTURES', margin=8, margin_type='EXTEND',
                                     use_clear=True, use_selected_to_active=False, uv_layer=layer.name)
        if 'FINISHED' not in result:
            raise RuntimeError('Could not bake beach lightmap')
        pixels = np.empty((height, width, 4), np.float32)
        image.pixels.foreach_get(pixels.ravel())
        denoise(pixels)
        image.pixels.foreach_set(pixels.ravel())
        settings = scene.render.image_settings
        settings.file_format = 'JPEG'
        settings.color_mode = 'RGB'
        settings.quality = 98
        image.save_render(filepath=str(folder/'beach.jpg'), scene=scene)
        mesh.calc_loop_triangles()
        faces = get(mesh.loop_triangles, 'vertices', 3, np.int32)
        xyz = xyz[:, [0, 2, 1]] * np.array([1, 1, -1], np.float32)
        uv[:, 1] = 1. - uv[:, 1]
        idx = len(materials)
        # With no adjacent UV islands, the browser can safely use mipmaps.
        materials.append(dict(file='beach.jpg', color=[1,1,1], strength=1., alpha=1.,
                              unlit=True, surface=False, cutout=False, glow=1.))
        groups[(idx,-1,True,False)].append((xyz, faces, uv, None, None, None))
    finally:
        beach.data = original
        bpy.data.meshes.remove(mesh)
        bpy.data.materials.remove(mat)
        bpy.data.images.remove(image)


def _balloon_clusters():
    # Use all neighbouring balloons, including those behind the arch, for
    # the soft contact band.
    from mathutils import Vector
    spheres = []
    for ob in bpy.context.scene.objects:
        if ob.type != 'MESH' or ob.hide_render or not ob.active_material:
            continue
        if ob.active_material.get('campBalloon'):
            center = ob.matrix_world @ Vector(np.mean(ob.bound_box,axis=0))
            spheres.append((np.array(center),np.mean(ob.dimensions)*.49))
    return spheres


def _balloon(xyz, normal, tint, finish, spheres):
    center = (xyz.min(axis=0)+xyz.max(axis=0))*.5
    r = np.max(np.ptp(xyz,axis=0))*.5
    occlusion = np.zeros(len(xyz))
    for c,radius in spheres:
        dist = np.linalg.norm(center-c)
        if dist < r*.36 or dist > r+radius*1.7:
            continue
        delta = xyz-c
        gap = np.maximum(np.linalg.norm(delta,axis=1)-radius,0.)
        facing = np.maximum(0.,-np.sum(normal*delta,axis=1)/radius)
        occlusion += facing*np.exp(-gap/(.32*radius))
    floor = 1.-.67*np.exp(-np.maximum(xyz[:,2],0)/.075)
    visibility = (.31+.69*np.exp(-occlusion*1.68))*floor
    if finish == 'satin':
        sky = np.clip(.45+normal@[-.3,-.16,.49],0.,1.)
        wrap = np.clip(.25+normal@[.54,-.29,.13],0.,1.)
        light = ([.041,.041,.072] + sky[:,None]*[.128,.133,.193]
                 + wrap[:,None]*[.093,.061,.035])
    else:
        sky = np.clip(.29+normal@[-.21,.09,.63],0.,1.)
        bounce = np.clip(.48+normal@[-.49,-.38,-.24],0.,1.)
        light = ([.024,.019,.025] + sky[:,None]*[.116,.146,.202]
                 + bounce[:,None]*[.164,.117,.058])
    return visibility[:,None]*(light*tint + [.0017,.0018,.003])


def _vehicle(xyz,normal,tint,finish):
    z = xyz[:,2:3]
    level = np.clip(z/1.25,0.,1.)
    sky = np.clip(.3+normal[:,2:3]*.7,0.,1.)
    side = np.clip(.32+normal@[-.52,.23,.21],0.,1.)[:,None]
    floor = 1.-.8*np.exp(-np.maximum(z,0.)/.13)
    # Separate the broad painted panels from the dark glazing and rubber.
    if finish == 'glass':
        return tint*(.092+.055*side+.04*level) + [.0009,.0005,.0004]
    if finish == 'paint':
        light = [.061,.122,.136]+side*[.085,.122,.121]+sky*[.041,.066,.104]
        return floor*(tint*light*[1.25,.49,.49]*(.83+.22*level)+[.004,.002,.003])
    if finish == 'cream':
        return tint*([.021,.024,.032]+side*[.048,.038,.024]+sky*[.042,.056,.088])
    if finish in ('tire','seal'):
        return floor*tint*(.125+.097*sky+.066*side)
    return tint*floor*(.027+.069*sky+.029*side)


class CampFabric:
    def __init__(self, folder, materials, groups, porcelain):
        self.folder, self.materials, self.groups = folder, materials, groups
        self.porcelain = porcelain
        self.slots = {}
        self.spheres = _balloon_clusters()

    def _batch(self, kind, xyz, tri, rgb, uv=None, mat=None, glow=1.):
        if kind not in self.slots:
            self.slots[kind] = len(self.materials)
            info = dict(color=[1,1,1], strength=1., alpha=1., unlit=True,
                        surface=uv is None, cutout=False, glow=glow)
            if uv is not None:
                info['file'] = kind+'.png'
                if kind != 'dome':
                    _print_texture(mat,self.folder/info['file'])
            self.materials.append(info)
        dtype = np.uint16 if uv is None else np.uint8
        color = np.rint(np.clip(rgb,0.,1.)*np.iinfo(dtype).max).astype(dtype)
        pos = xyz[:,[0,2,1]].astype(np.float32)
        pos[:,2] *= -1
        if uv is not None:
            uv = uv.astype(np.float32)
            uv[:,1] = 1.-uv[:,1]
        self.groups[self.slots[kind],-1,uv is not None,True].append(
            (pos,tri.astype(np.uint32),uv,color,None,None))

    def add(self, obj, matrix):
        mat = obj.active_material
        kind = PRINTS.get(mat.name) if mat else None
        statue = mat and mat.get('campStatue')
        balloon = mat and mat.get('campBalloon')
        van = mat and mat.get('campVan')
        lamp = obj.name.startswith(('车顶·灯箱','车顶·灯珠'))
        plush = mat and mat.name in ('靠枕｜香草绒','靠枕｜微粉绒')
        sky = mat and mat.name == SKY
        coast = mat and mat.get('campGlow')
        grain = obj.name.startswith('贝壳砂')
        string_light = obj.name.startswith('灯珠')
        cooler = obj.name.startswith(('折叠保温箱','保温箱·'))
        float_ring = obj.name.startswith('泳圈·')
        if not (kind or lamp or plush or sky or coast or grain or string_light or cooler or float_ring
                or statue or balloon or van):
            return False
        mesh = obj.data
        mesh.calc_loop_triangles()
        tri = get(mesh.loop_triangles,'vertices',3,np.int32)
        mx = np.array(matrix,np.float32)
        xyz = get(mesh.vertices,'co',3) @ mx[:3,:3].T + mx[:3,3]
        if sky:
            # Keep the two UVs on either side of the longitude seam.
            loops=get(mesh.loops,'vertex_index',1,np.int32).ravel()
            corners=get(mesh.loop_triangles,'loops',3,np.int32)
            uv=get(mesh.uv_layers.active.data,'uv',2)
            self._batch('dome',xyz[loops],corners,np.ones((len(loops),3)),uv,mat)
            return True
        if coast:
            tint=np.broadcast_to(mat.diffuse_color[:3],xyz.shape)
            self._batch('coast-'+str(coast),xyz,tri,tint,glow=coast)
            return True
        if grain:
            # At this size the sub-millimetre shell grains can land on
            # unrelated dark texels at the edge of a light atlas island.
            x,y,z=xyz.T
            d=((x+.048)**2+(y+1.1)**2)/1.29**2
            rgb=[.049,.06,.066]+(1/(1+d)**2.15)[:,None]*[.68,.438,.167]
            self._batch('shells',xyz,tri,rgb*(.57+.6*np.array(mat.diffuse_color[:3])))
            return True
        if statue:
            self._batch('ceramic',xyz,tri,self.porcelain[obj.name])
            return True
        normal = get(mesh.vertices,'normal',3) @ np.linalg.inv(mx[:3,:3])
        normal /= np.maximum(1e-8,np.linalg.norm(normal,axis=1,keepdims=True))
        if balloon:
            finish = 'satin' if balloon.startswith('arch-') else balloon
            slot = 'balloon-'+finish
            rgb = _balloon(xyz,normal,mat.diffuse_color[:3],finish,self.spheres)
            self._batch(slot,xyz,tri,rgb)
            self.materials[self.slots[slot]]['balloon'] = finish
            return True
        if van:
            slot = 'van-'+van
            # A split on the rim keeps the flat sheet from inheriting the
            # normals of the bevel, while retaining the bends in the chrome.
            indices = get(mesh.loops,'vertex_index',1,np.int32)
            corners = get(mesh.corner_normals,'vector',3)
            keys = np.column_stack((indices,np.rint(corners*10000).astype(np.int32)))
            _,first,remap = np.unique(keys,axis=0,return_index=True,return_inverse=True)
            tri = remap.ravel()[get(mesh.loop_triangles,'loops',3,np.int32)]
            xyz = xyz[indices.ravel()[first]]
            normal = corners[first] @ np.linalg.inv(mx[:3,:3])
            normal /= np.maximum(1e-8,np.linalg.norm(normal,axis=1,keepdims=True))
            self._batch(slot,xyz,tri,_vehicle(xyz,normal,np.array(mat.diffuse_color[:3]),van))
            if van not in ('seal','tire'):
                self.materials[self.slots[slot]]['van'] = van
            return True
        if string_light:
            rgb=(.92+.08*normal[:,2:3])*[1.,.69,.235]
            self._batch('string',xyz,tri,rgb,glow=2.98)
            return True
        if cooler:
            key=np.clip(.35+normal@[-.34,.56,.21],0.,1.)
            shade=(.29+.7*key)*(1-.51*np.exp(-np.maximum(xyz[:,2],0)/.087))
            if mat.name == '折叠密封垫':
                shade *= .59
            elif obj.name.startswith('保温箱·加强筋'):
                shade *= 1.15
            light=[.33,.268,.187]+key[:,None]*[.084,.058,.02]
            self._batch('cooler',xyz,tri,shade[:,None]*light)
            return True
        if float_ring:
            # Broad reflections of the canopy bulbs on the curved pink vinyl.
            x,y,z=xyz.T
            key=np.clip(.47+normal@[-.33,.21,.44],0.,1.)
            visibility=1-.82*np.exp(-np.maximum(z-.008,0.)/.068)
            if obj.name.startswith('泳圈·充气环'):
                visibility *= 1-.52*_pool((x-2.51)/.22,(y+1.69)/.26)
                visibility *= 1-.48*_pool((x-2.74)/.14,(y+1.16)/.16)
            if obj.name.startswith(('泳圈·翼尖','泳圈·上翘尾羽','泳圈·尾部折边')):
                visibility *= .83
            tint=np.array(mat.diffuse_color[:3])
            rgb=(.27+.73*key[:,None])*[.351,.225,.157]*tint
            lobe=np.maximum(normal@[-.806,.32,.498],0.)**25
            rgb+=lobe[:,None]*[.059,.033,.018]
            self._batch('float',xyz,tri,rgb*visibility[:,None])
            return True
        if lamp:
            # Preserve the dark backing between the three rows of bulbs.
            bulb = obj.name.startswith('车顶·灯珠')
            face = np.clip(.4+normal@[-.66,.75,.1],0,1)[:,None]
            rgb = ((.78+.22*face)*[1.,.62,.15] if bulb else (.56+.54*face)*[.22,.06,.021])
            self._batch('bulbs' if bulb else 'housing',xyz,tri,rgb,glow=1.54 if bulb else 1.)
            return True
        if plush:
            # The upright cloud cushion sits behind the others under the awning.
            shade = .29+.68*np.clip(.42+normal@[-.26,-.14,.46],0.,1.)
            shade *= 1-.59*np.exp(-xyz[:,2]/.16)
            shade *= 1-.37*_pool((xyz[:,0]-1.81)/.22,(xyz[:,2]-.19)/.20)
            rgb = shade[:,None] * [.092,.125,.18] * mat.diffuse_color[:3]
            self._batch('plush',xyz,tri,rgb)
            return True
        uv = np.empty((len(xyz),2),np.float32)
        uv[get(mesh.loops,'vertex_index',1,np.int32).ravel()] = get(mesh.uv_layers.active.data,'uv',2)
        if kind == 'rug':
            xyz, tri, uv = _disc(xyz,tri,uv)
        if kind == 'awning':
            front = get(mesh.loop_triangles,'material_index',1,np.int32).ravel() == 0
            tint = np.array(obj.material_slots[1].material.diffuse_color[:3])
            strength=.58+.28*np.clip(2.9-xyz[:,2],0.,1.)
            self._batch('lining',xyz,tri[~front],strength[:,None]*tint*[.31,.33,.36])
            tri = tri[front]
        self._batch(kind,xyz,tri,_light(kind,xyz,normal),uv,mat)
        return True
