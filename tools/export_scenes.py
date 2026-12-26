"""Blender 5.3 background export. Read evaluated static geometry without modifying sources."""
import sys
import json
import math
from mathutils import Matrix
from pathlib import Path
from collections import defaultdict
import numpy as np
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_scene import open_blend
from scene_catalog import ROOT, load_catalog, select_scenes
from materials import describe, projected_uv, procedural_colors, star_cores
from surface import Surface
import bunny
from room_fabric import RoomFabric


def camera_meta(scene):
    """Preserve the lens and sensor shift of the active Blender camera."""
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    camera=scene.camera.evaluated_get(graph)
    world=Matrix.Rotation(-math.pi/2,4,'X') @ camera.matrix_world.normalized()
    q=world.to_quaternion()
    render=scene.render
    w,h=render.resolution_x,render.resolution_y
    p=camera.calc_matrix_camera(graph, x=w, y=h,
        scale_x=render.pixel_aspect_x, scale_y=render.pixel_aspect_y)
    x,y=camera.data.shift_x,camera.data.shift_y
    assert abs(p[0][0]-p[1][1]*h/w)<2e-5
    assert abs(p[0][2]-2*x)<2e-5 and abs(p[1][2]-2*y*w/h)<2e-5
    return dict(position=list(world.translation), quaternion=[q.x,q.y,q.z,q.w],
                fov=math.degrees(2*math.atan(1/p[1][1])), shift=[x,y])


def array(items, attr, count, dtype=np.float32):
    out = np.empty(len(items) * count, dtype=dtype)
    items.foreach_get(attr, out)
    return out.reshape(-1, count) if count > 1 else out


def write_texture(image, path, mask, limit=2048, linear=False):
    # Use Blender's own image encoder, retaining alpha for leaf/decal cutouts.
    tex = image.copy()
    w, h = tex.size
    if max(w, h) > limit:
        factor = limit / max(w, h)
        tex.scale(max(1, round(w*factor)), max(1, round(h*factor)))
    if linear:
        # Scene 19's illuminated sign uses linear data, while glTF base colour is sRGB.
        rgba = np.empty(len(tex.pixels), np.float32)
        tex.pixels.foreach_get(rgba)
        rgb = rgba.reshape(-1,4)[:,:3]
        rgb[:] = np.where(rgb <= .0031308, 12.92*rgb, 1.055*rgb**(1/2.4)-.055)
        tex.pixels.foreach_set(rgba)
        tex.update()
    settings = bpy.context.scene.render.image_settings
    settings.file_format = 'PNG' if mask else 'JPEG'
    settings.color_mode = 'RGBA' if mask else 'RGB'
    settings.quality = 92
    tex.file_format = settings.file_format
    tex.save(filepath=str(path), quality=92)
    bpy.data.images.remove(tex)


def contact_mask(mat, path):
    # The bar uses a neutral Transparent BSDF driven by the local radius.
    # Store that ramp in alpha so ordinary glTF blending also reproduces it.
    ramp = next(n for n in mat.node_tree.nodes if n.type == 'MAP_RANGE')
    low, high, dark, light = (v.default_value for v in ramp.inputs[1:5])
    size = 256
    x = (np.arange(size,dtype=np.float32)+.5)*(2/size)-1
    r = np.hypot(x[:,None],x[None,:])
    t = np.clip((r-low)/(high-low),0,1)
    if ramp.interpolation_type == 'SMOOTHSTEP':
        t = t*t*(3-2*t)
    elif ramp.interpolation_type == 'SMOOTHERSTEP':
        t = t*t*t*(t*(t*6-15)+10)
    rgba = np.zeros((size,size,4),np.float32)
    rgba[:,:,3] = 1.-(dark+(light-dark)*t)
    image = bpy.data.images.new('Contact',width=size,height=size,alpha=True)
    try:
        image.pixels.foreach_set(rgba.ravel())
        image.update()
        image.file_format = 'PNG'
        image.save(filepath=str(path),save_copy=True)
    finally:
        bpy.data.images.remove(image)


def grid(mesh, name):
    # Regular surfaces in the originals use dense grids to interpolate paint.
    # Sample the same grid including its boundaries, preserving vertex colors.
    shapes = {
        '春空  |  连续积云天球 360°': (757, 3715, 4),
        '珊瑚砂　·　起伏的月牙海滩': (918, 839, 3),
        '海湾　·　浅水与深蓝水带': (747, 704, 3)
    }
    if name not in shapes:
        return None
    h, w, step = shapes[name]
    sky = h == 757
    if len(mesh.vertices) != h*w + (2 if sky else 0):
        return None
    x = np.unique(np.r_[np.arange(0, w, step), w-1, [786,2970] if sky else [0]]).astype(int)
    y = np.unique(np.r_[np.arange(0, h, step), h-1, [16,64,433,531,666] if sky else [0]]).astype(int)
    ids = (y[:, None]*w+x).ravel()
    local = np.arange(len(ids), dtype=np.int32).reshape(len(y),len(x))
    if sky:
        local = np.column_stack([local, local[:,0]])
    a, b, c, d = [v.ravel() for v in (local[:-1,:-1],local[1:,:-1],local[1:,1:],local[:-1,1:])]
    tri = np.column_stack((a,b,d,b,c,d)).reshape(-1,3)
    if sky:
        poles = len(ids) + np.arange(2)
        for row, pole in zip([local[0], local[-1]], poles):
            tri = np.vstack([tri, np.column_stack((row[:-1],row[1:],np.full(len(row)-1,pole)))])
        ids = np.r_[ids,h*w,h*w+1]
    return ids, tri


def split_instances(matrices, tints, parents):
    """Retain parent scale above rotated instances instead of decomposing shear."""
    basis = Matrix.Rotation(-math.pi/2,4,'X')
    if not any(parents):
        return [basis @ mx for mx in matrices], tints, []
    families = defaultdict(list)
    for i,parent in enumerate(parents):
        families[parent].append(i)
    transforms, colors, batches = [], [], []
    for parent, ids in families.items():
        world = parent if parent is not None else Matrix.Identity(4)
        inverse = world.inverted()
        transforms.extend(inverse @ matrices[i] for i in ids)
        colors.extend(tints[i] for i in ids)
        # glTF node matrices are column-major. Each node reuses the same mesh.
        batches.append(dict(matrix=np.asarray(basis @ world).T.ravel().tolist(),count=len(ids)))
    return transforms, colors, batches


def export_sky(scene, folder):
    # Scene 11 stores its clouds in a 360° by 48° atlas on the world node tree.
    # Export it directly so the horizon remains independent of the visitor's position.
    source, = [node.image for node in scene.world.node_tree.nodes
               if node.type == 'TEX_IMAGE' and node.image and node.image.name.startswith('Sky_Passage')]
    assert source.packed_file and tuple(source.size) == (11520, 1536)
    atlas = source.copy()
    atlas.scale(7680, 1024)
    options = scene.render.image_settings
    options.file_format = 'JPEG'
    options.color_mode = 'RGB'
    options.quality = 96
    atlas.save_render(filepath=str(folder / 'sky.jpg'), scene=scene)
    bpy.data.images.remove(atlas)


def convert(id_, stem):
    scene = open_blend(stem)
    extension = None
    if stem == '2':
        # Keep the UVs and vertex colours of the outer street out of the
        # alley light atlas. Export them directly from the saved meshes.
        import street
        extension = bpy.data.collections.get(street.COLLECTION)
        if extension:
            extension.hide_render = extension.hide_viewport = True
            bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    folder = ROOT / '.work' / 'surfaces' / id_
    folder.mkdir(parents=True, exist_ok=True)
    cam = camera_meta(scene)
    meta = {'far':float(scene.camera.data.clip_end), 'meshes':[], 'materials':[], 'camera':cam}
    if stem == '11':
        export_sky(scene, folder)
        meta['sky'] = 'sky.jpg'
    surface = Surface()
    objs = {}
    parents, instance_batches = defaultdict(list), {}
    plush = []
    groups = defaultdict(list)
    if stem == '5':
        from slides import Slides
        slides = Slides(meta['materials'], groups)
    if stem == '3':
        from asphalt import bake_grain
        bake_grain(scene, folder)
        deps = bpy.context.evaluated_depsgraph_get()
    if stem == '9':
        from classroom import prepare_classroom
        prepare_classroom(scene, folder, meta['materials'], groups)
        deps = bpy.context.evaluated_depsgraph_get()
    fabric = RoomFabric(folder, meta['materials'], groups) if stem == '6' else None
    if stem == '13':
        from camp_fabric import CampFabric, SAND, bake_porcelain, bake_sand, bake_sky
        from relight import light_rig, painted_part
        bake_sky(scene, folder)
        bake_sand(scene, folder, meta['materials'], groups)
        porcelain = bake_porcelain(scene)
        deps = bpy.context.evaluated_depsgraph_get()
        paint = {}
        meta['relight'] = light_rig(scene, [
            '晚灯   /   营地右侧', '月色', '车饰 · 营地暖光 2', '余晖   /   巴士旁',
            '巴士 · 微光 1', '巴士 · 微光 2',
        ], ambient=[.073, .096, .15])
        fabric = CampFabric(folder, meta['materials'], groups, porcelain)
    if stem == '14':
        from volcano import Volcano
        volcano = Volcano(scene, folder, meta['materials'], groups)
        deps = bpy.context.evaluated_depsgraph_get()
    for item in deps.object_instances:
        obj = item.object
        if not item.show_self or obj.type != 'MESH' or obj.hide_render or not obj.visible_camera:
            continue
        mesh = obj.data
        if not len(mesh.polygons):
            continue
        if stem == '13' and obj.name == SAND:
            continue
        # The van's board has sub-millimetre registration between layers.
        # Do not let the atlas split its paint into unrelated light samples.
        if stem == '13' and obj.name.startswith('冲浪板·'):
            painted_part(obj, item.matrix_world, paint, meta['materials'], groups)
            continue
        if stem == '5' and slides.add(obj, item.matrix_world):
            continue
        if stem == '17' and bunny.matches(obj):
            plush.append(bunny.part(obj, item.matrix_world))
            continue
        if fabric and fabric.add(obj, item.matrix_world):
            continue
        # Instances must share both evaluated topology and material bindings.
        key = (obj.original.data.as_pointer(), len(mesh.vertices),len(mesh.loops),tuple(s.material for s in obj.material_slots))
        if obj.original.modifiers:
            key += (obj.original.as_pointer(),)
        if key not in objs:
            objs[key] = (obj.name, mesh, [], [])
        objs[key][2].append(item.matrix_world.copy())
        objs[key][3].append(tuple(obj.color))
        if stem == '2':
            # A non-uniformly scaled trunk and rotated twigs need two TRS levels.
            parent = obj.parent if not item.matrix_world.to_3x3().is_orthogonal_axis_vectors else None
            parents[key].append(parent.matrix_world.copy().freeze() if parent else None)
    print('START',id_,len(objs),flush=True)
    mat_ids, images, descriptors = {}, {}, {}
    if plush:
        groups[(len(meta['materials']),-1,False,True)] = plush
        meta['materials'].append(dict(color=[1,1,1],strength=1.,alpha=1.,unlit=True,
                                      surface=True,cutout=False,glow=1.))
    if stem == '17':
        import sofa_prints
        sofa_ids = {}
        sofa_shadow = sofa_prints.contact_shadows(objs,plush)
    def stage_light(mat):
        return stem == '18' and mat and mat.name in (
            '中庭  |  舞美光色', '台面  /  冷白灯带', '台面  /  银蓝导光条')
    def material(mat):
        if mat in mat_ids:
            return mat_ids[mat], descriptors[mat]
        d = describe(mat)
        if stem == '6' and mat and mat.get('floorGlobe'):
            # Keep the closed emitter inside a separate see-through shell.
            # A diffuse bake would project the core onto the front surface.
            role = mat['floorGlobe']
            d.update(floorGlobe=role, unlit=True, strength=1.)
            if role == 'bulb':
                emitter = next(n for n in mat.node_tree.nodes if n.type == 'EMISSION')
                d.update(glow=emitter.inputs['Strength'].default_value * 2.**scene.view_settings.exposure,
                         color=list(emitter.inputs['Color'].default_value[:3]), alpha=1.)
            else:
                d.update(glow=1., color=list(mat.diffuse_color[:3]), alpha=mat.diffuse_color[3])
        if stem == '7' and mat and mat.name == '绘卷   |   暮霞':
            # Keep the sky's low-light gradients at 16 bits per channel.
            # An 8-bit linear ramp produces distinct bands above the eaves.
            d.update(vertex=True, surface=True, unlit=True)
        if stem=='3' and mat and '细石沥青' in mat.name:
            # Half-range detail tile times the original painted road gradient.
            d.update(file='asphalt.jpg', asphalt=True)
        if mat and mat.name in ('无色玻璃  |  可见光透射','玻璃 · 晴窗'):
            # The panes transmit different fractions of red, green and blue.
            # Supply an alpha fallback plus the exact RGB filter for WebGL.
            bsdf = next(n for n in mat.node_tree.nodes if n.type=='BSDF_TRANSPARENT')
            tint = list(bsdf.inputs['Color'].default_value[:3])
            d.update(unlit=True, color=[.0,.08,.16], alpha=1.-min(tint), transmittance=tint)
        if stem=='20' and mat and mat.name.startswith('阴影 |'):
            name = 'contact-' + str(len(mat_ids)) + '.png'
            contact_mask(mat,folder/name)
            d.update(unlit=True, color=[1.,1.,1.], alpha=1., contact=True, file=name)
        if stage_light(mat):
            # Pack linear emission into the range of scene 18's bloom pass.
            # The floor strips are constant HDR colours, the backdrop uses
            # the Tone attribute (linear emission at each face corner).
            d.update(vertex=mat.name == '中庭  |  舞美光色', surface=True, unlit=True, glow=2.25)
            d['color'] = [min(c * .78 / d['glow'], 1.) for c in d['color']]
        if stem == '21' and mat and mat.get('stagePaint'):
            # These painted surfaces already carry illumination. Preserve
            # the emitter's HDR gain separately for the lens glow pass.
            d.update(glow=d['strength'], strength=1., surface=d['vertex'])
        if stem == '19' and mat:
            # The glass BSDF multiplies light passing through several layers.
            # Use the authored viewport tint/opacity for source-over blending.
            if mat.get('夜景透色'):
                d['alpha'] = mat.diffuse_color[3]
            elif mat.name.startswith('大厦 / LED'):
                d.update(alpha=.78, glow=1.35)
        info = {k:v for k,v in d.items() if k not in ('image','uv')}
        image = d['image']
        if image:
            key = (image.name, d['cutout'])
            if key not in images:
                fname = str(len(images))+('.png' if d['cutout'] else '.jpg')
                images[key] = fname
            info['file'] = images[key]
        idx = mat_ids[mat] = len(meta['materials'])
        descriptors[mat] = d
        meta['materials'].append(info)
        return idx, d
    props={}
    def bakeable(mat):
        if stem == '6' and mat and mat.get('floorGlobe'):
            return False
        if stage_light(mat):
            # The bright face shares positions with the unlit housing.
            # The direct path splits corners where their colours differ.
            return False
        if stem == '21' and mat and mat.get('stagePaint'):
            return False
        if stem == '9' and mat and mat.name == '地台  /  哑光靛蓝漆':
            # The raised platform has a second gradient and clamped edge UVs.
            return True
        # View Distance and view-normal ramps evaluate to constants on
        # the receiver. Preserve painted sand and shade the glass in WebGL.
        # Split scene 5's alternating canopy panels so adjacent colours do not
        # average to plain pink when small triangles share baked vertices.
        if mat and ((stem=='5' and ('珊瑚粉与日照' in mat.name or '浅礁色带与波光' in mat.name
                                   or mat.name.endswith('帐篷 / 珊瑚格')))
                    or (stem=='15' and ('360° 天穹' in mat.name or '足球草毯' in mat.name))
                    or (stem=='3' and '细石沥青' in mat.name)
                    or (stem=='19' and mat.name.startswith('琥珀雾面球罩'))):
            return False
        if mat not in props:
            d=describe(mat)
            # Keep printed artwork at source resolution. Its UVs already
            # belong to the object and need no lighting atlas.
            direct=d['image'] and (stem in ('3','5') or (d['unlit'] and stem in ('2','4','6','7','8','9','12','17','20')))
            props[mat]=mat and mat.node_tree and d['alpha']>=.99 and not d['cutout'] and not direct
        return props[mat]
    for counter,(key,(obj_name,mesh,matrices,tints)) in enumerate(objs.items()):
        slots = key[3]
        sampled = grid(mesh, obj_name)
        points = array(mesh.vertices, 'co', 3)
        layer = mesh.color_attributes.active_color
        if layer is None and len(mesh.color_attributes):
            layer = mesh.color_attributes[0]
        colors = None
        if layer and len(layer.data):
            colors = array(layer.data,'color',4)[:,:3]
        points, colors = star_cores(mesh, points, colors)
        if sampled:
            selected, triangles = sampled
            points = points[selected]
            colors = colors[selected] if colors is not None else None
            mat_index = None
        else:
            mesh.calc_loop_triangles()
            triangles = array(mesh.loop_triangles,'vertices',3,np.int32)
            mat_index = array(mesh.loop_triangles,'material_index',1,np.int32) if len(slots)>1 else None
        if not len(triangles):
            continue
        instanced = len(matrices)>1 and (len(matrices)*len(triangles) >= 20000 or len(matrices)>=30)
        if stem=='10' and slots and slots[0] and slots[0].name.startswith('音箱 · '):
            # Bake the speaker cones' directional colour ramps. Sharing the
            # flat material swatch across instances loses the diaphragm relief.
            instanced = False
        if stem == '14':
            if volcano.add(slots,mesh,points,triangles,matrices):
                continue
            # The pavilion alloy pattern depends on absolute position.
            if slots and slots[0] and slots[0].name.startswith('亭 · '):
                instanced = False
        if not instanced and slots and '星核半径向量' not in mesh.attributes and all(bakeable(mat) for mat in slots):
            if stem == '17' and len(slots) == 1:
                sofa_prints.collect(folder,meta['materials'],groups,sofa_ids,obj_name,slots[0],
                                    mesh,points,triangles,matrices,sofa_shadow)
            surface.collect(mesh,points,triangles,mat_index,slots,matrices,tints,sampled)
            continue
        if instanced:
            transforms, tints, batches = split_instances(matrices, tints, parents.get(key, ()))
            if batches:
                instance_batches[counter] = batches
            inst = []
            for mx in transforms:
                t,q,s = mx.decompose()
                inst.append([*t,q.x,q.y,q.z,q.w,*s])
            inst = np.asarray(inst,dtype=np.float32)
        else:
            inst = None
        for m in (np.unique(mat_index) if mat_index is not None else (0,)):
            mat = slots[m] if m<len(slots) else None
            idx,d = material(mat)
            if d['alpha'] < .005 and not d.get('transmittance'):
                continue
            mask = (mat_index==m) if mat_index is not None else slice(None)
            tri = triangles[mask]
            if d['vertex'] and colors is None:
                colors = procedural_colors(mat,mesh)
            has_color = d['vertex'] and colors is not None
            per_corner = has_color and layer is not None and layer.domain=='CORNER'
            uv = None
            uv_layer = None
            if d['image'] and not sampled:
                uv_layer = mesh.uv_layers.get(d['uv']) or mesh.uv_layers.active
                if uv_layer:
                    uv = array(uv_layer.data,'uv',2)
            if uv is not None or per_corner:
                loops = array(mesh.loop_triangles,'loops',3,np.int32)[mask]
                # Split only vertices with different corner data.
                attributes = [tri.ravel().reshape(-1,1)]
                if uv is not None:
                    attributes.append(np.rint(uv[loops.ravel()]*1e5).astype(np.int32))
                if per_corner:
                    attributes.append(np.rint(colors[loops.ravel()]*4096).astype(np.int32))
                attrs = np.ascontiguousarray(np.concatenate(attributes,axis=1))
                _, keep, mapped = np.unique(attrs.view(np.dtype((np.void,attrs.strides[0]))).ravel(),return_index=True,return_inverse=True)
                indices = mapped.reshape(-1,3).astype(np.uint32)
                vertices = tri.ravel()[keep]
                loop_ids = loops.ravel()[keep]
                if uv is not None:
                    uv = uv[loop_ids]
            elif mat_index is not None:
                vertices, mapped = np.unique(tri.ravel(),return_inverse=True)
                indices = mapped.reshape(-1,3).astype(np.uint32)
            else:
                vertices = slice(None)
                indices = tri.astype(np.uint32)
            p = points[vertices]
            vc = colors[loop_ids if per_corner else vertices] if has_color else None
            if vc is not None:
                if d.get('asphalt'):
                    vc = vc * 2.
                if stage_light(mat):
                    # Compress hot cores gently so they retain their pink
                    # and blue tints even when the bloom is added back.
                    vc = vc / d['glow']
                    vc /= np.sqrt(np.maximum(1., vc.max(axis=1, keepdims=True)))
                bits = np.uint16 if d.get('surface') else np.uint8
                vc = np.rint(np.clip(vc,0,1)*np.iinfo(bits).max).astype(bits)
            for matrix in matrices[:1] if instanced else matrices:
                mx = np.array(matrix, dtype=np.float32)
                xyz = p @ mx[:3,:3].T + mx[:3,3]
                mapped_uv = projected_uv(mat, xyz) if d['image'] else None
                tex = mapped_uv if mapped_uv is not None else uv
                if d.get('contact'):
                    tex = .5 + .5*p[:,:2]
                if d.get('asphalt'):
                    tex = xyz[:,:2]*.5
                if tex is not None:
                    tex = np.array(tex, np.float32)
                    tex[:,1] = 1 - tex[:,1]
                if stem == '5' and sampled and '水深' in mesh.attributes:
                    # Scene 5's painted water grid uses .32 coverage at the tide line.
                    # Carry the paint mask and signed metres offshore in UV0.
                    depth = array(mesh.attributes['水深'].data,'value',1)[selected]
                    x = np.unique(p[:,0])
                    edge = np.array([np.interp(.32, row[::-1], x[::-1])
                                     for row in depth.reshape(-1,len(x))],np.float32)
                    tex = np.column_stack((depth, np.clip((edge[:,None]-x).ravel(),-4,4)))
                pos = p if instanced else xyz[:,[0,2,1]] * np.array([1,1,-1],np.float32)
                group = (idx, counter if instanced else -1, tex is not None, vc is not None)
                tint=np.array(tints,np.float32)[:,:3].copy() if instanced and d['objectTint'] else None
                if stem == '11' and instanced and 'sakura' in mesh.attributes:
                    # Tint entire sprays together, in world space. The canopy
                    # should read as patches of pink, not sparkling petals.
                    x, h, z = inst[:,:3].T
                    light = np.sin(x*2.42 + z*1.51 + np.sin(h*2.7))*0.53 + np.cos(h*2.88-x*1.66)*0.47
                    light = (light + np.clip((h-4.)*.139,-.38,.45))[:,None]
                    tint = np.asarray([1.,1.04,1.] + light * [.044,.37,.14],np.float32)
                groups[group].append((pos, indices, tex, vc, inst, tint))
    for (name,mask), fname in images.items():
        # Scene 4's small stars share the panoramic backdrop. Keep their soft cores
        # visible after mipmapping the wide cylinder in the browser.
        limit = 4096 if (stem == '4' and name == '夜空与松林') or stem == '21' or (
            stem == '12' and name in ('12 · 天穹','12 · 白蜡木甲板')) else 2048
        image = bpy.data.images[name]
        write_texture(image,folder/fname,mask,limit,linear=stem=='19' and image.colorspace_settings.name=='Non-Color')
    if surface.blocks:
        if stem == '14':
            volcano.capture_uv(surface)
        xyz,tri,mi,small,large,detail,tex=surface.bake(scene,folder)
        # Convert linear emitted radiance to the same display scale as the atlas.
        detail*=2.**scene.view_settings.exposure
        glow=np.array([describe(m)['glow'] for m in surface.materials])
        powers=np.where(glow>1.0, np.round(glow*2)/2, 1.)
        if stem == '14':
            volcano.rock_layers(surface,xyz,tri,mi,small,large,detail,tex,powers)
        if stem == '17':
            # Preserve the other receivers' atlas placement. The sofa has
            # its own soft lighting and unfiltered pillow prints.
            for mat in sofa_ids:
                powers[surface.materials[mat]] = -1.
        if stem=='2':
            # A separate batch for the wet ceramic tiles allows the specular
            # lobe to respond to the actual eye without altering the petals.
            for mat,slot in surface.materials.items():
                if mat.name.startswith('方砖  / '): powers[slot]=0.
        for power in np.unique(powers):
            if power < 0:
                continue
            for atlas in (False,True):
                which=large if atlas else small
                mask=powers[mi[which]]==power
                if not mask.any(): continue
                faces=tri[which[mask]]
                md=dict(color=[1,1,1],strength=1.,alpha=1.,unlit=True,
                        surface=True,cutout=False,glow=max(1.,float(power)),wet=bool(power==0))
                idx=len(meta['materials'])
                meta['materials'].append(md)
                if atlas:
                    md['file']='atlas.jpg'
                    points=xyz[faces.ravel()]
                    indices=np.arange(faces.size,dtype=np.uint32).reshape(-1,3)
                    uv=tex[mask].reshape(-1,2)
                    vc=None
                else:
                    used,remap=np.unique(faces.ravel(),return_inverse=True)
                    points=xyz[used]
                    indices=remap.astype(np.uint32).reshape(-1,3)
                    uv=None
                    vals=detail[mask]
                    weights=np.bincount(remap)
                    color=np.stack([np.bincount(remap,weights=np.repeat(channel,3))/weights for channel in vals.T],axis=1)
                    if power>1:
                        color/=np.maximum(1,color.max(axis=1,keepdims=True))
                    vc=np.rint(np.clip(color,0.,1.)*65535).astype(np.uint16)
                groups[(idx,-1,atlas,not atlas)].append((points,indices,uv,vc,None,None))
    with (folder/'geometry.bin').open('wb') as stream:
        def blob(a):
            stream.write(bytes(-stream.tell()%4))
            start = stream.tell()
            stream.write(a.tobytes(order='C'))
            return [start,a.nbytes]
        for (idx,instance,has_uv,has_col), batch in groups.items():
            index, offset = [],0
            for pos,tri,*_ in batch:
                index.append(tri+offset)
                offset += len(pos)
            out = {'material':idx,'positions':blob(np.concatenate([b[0] for b in batch])),
                   'indices':blob(np.concatenate(index))}
            if has_uv:
                out['uv'] = blob(np.concatenate([b[2] for b in batch]))
            if has_col:
                out['colors'] = blob(np.concatenate([b[3] for b in batch]))
            if meta['materials'][idx].get('relight'):
                out['normals'] = blob(np.concatenate([b[6] for b in batch]))
            if instance>=0:
                out['instances'] = blob(batch[0][4])
                if instance in instance_batches:
                    out['instanceBatches'] = instance_batches[instance]
                if batch[0][5] is not None: out['tints']=blob(batch[0][5])
            meta['meshes'].append(out)
    (folder/'scene.json').write_text(json.dumps(meta,ensure_ascii=False),encoding='utf-8')
    if extension:
        extension.hide_render = extension.hide_viewport = False
        bpy.context.view_layer.update()
        street.append(extension, folder)
    print('DONE', id_, len(groups),stream.name, flush=True)


if __name__ == '__main__':
    import traceback
    failed = []
    for entry in select_scenes(load_catalog(), surface_only=True):
        try:
            convert(entry['id'], entry['code'])
        except Exception:
            traceback.print_exc()
            failed.append(entry['id'])
    if failed:
        raise RuntimeError('Failed: ' + ', '.join(failed))
