"""Extend scene 2 without resampling its existing light atlas or moving the camera.

Run street_surfaces.py, street_leaves.py, street_signs.py, street_frontage.py and street_portrait.py with system
Python, then Blender -b --factory-startup -P tools/street.py. This stages
.work/extend2/2.blend and updates the standard export cache. Assemble with
node tools/assemble.mjs 2 and verify before promoting to blender/2.blend.
After manual edits in the street collection, use -- export to refresh just
that part of the cache. A full export uses the same append() path.
"""
import json
import sys
from pathlib import Path
from collections import defaultdict
import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scene_catalog import ROOT
from street_mesh import Builder
from street_light import bake, GAIN

WORK = ROOT / '.work/extend2'
MAPS = WORK / 'maps'
CACHE = ROOT / '.work/surfaces/street'
SOURCE = ROOT / 'blender/2.blend'
ORIGINAL = {'winter': '冬日奇迹_四周年.png',
            'sideA':'嘉然_签名.png', 'sideB':'乃琳_签名.png',
            'trafficA':'嘉然_签名.png', 'trafficB':'冬日奇迹_四周年.png'}
TAG = 'street_extension'
COLLECTION = '11   街口与广场'
VTX = '色彩'


def painted(key):
    return key=='paint' or key.startswith('paint.')


def shader(key):
    mat = bpy.data.materials.new('街口 · ' + key)
    mat[TAG] = key
    if not mat.node_tree:
        mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    def node(kind, x, y):
        n = tree.nodes.new('ShaderNode'+kind)
        n.location = x,y
        return n
    def join(a, out, b, inp):
        tree.links.new(a.outputs[out], b.inputs[inp])
    out = node('OutputMaterial',520,0)
    light = node('Emission',0,0)
    light.inputs['Strength'].default_value = GAIN.get(key,1.)
    result = light
    if key=='floret':
        pigment = node('VertexColor',-675,80)
        pigment.layer_name = VTX
        tint = node('ObjectInfo',-675,-125)
        source = node('MixRGB',-285,0)
        source.blend_type = 'MULTIPLY'
        source.inputs[0].default_value = 1.
        join(pigment,'Color',source,1)
        join(tint,'Color',source,2)
    elif painted(key):
        source = node('VertexColor',-280,0)
        source.layer_name = VTX
    else:
        source = node('TexImage',-420,0)
        if key in ORIGINAL:
            im = bpy.data.images[ORIGINAL[key]]
        else:
            path = next(MAPS.glob(key+'.*'))
            im = bpy.data.images.load(str(path),check_existing=False)
            im.name = '街口 · '+path.name
            im.pack()
            im.filepath = '//'+path.name
            mat['texture'] = path.name
        source.image = im
        if key.startswith(('leaf','bloom','shadow')):
            transparent = node('BsdfTransparent',0,-150)
            result = node('MixShader',265,0)
            join(source,'Alpha', result,0)
            join(transparent,0,result,1)
            join(light,0,result,2)
    join(source,'Color',light,'Color')
    join(result,0,out,'Surface')
    return mat


def generate(scene, modules):
    old = bpy.data.collections.get(COLLECTION)
    if old:
        for ob in list(old.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.collections.remove(old)
        bpy.data.orphans_purge(do_recursive=True)
    extension = bpy.data.collections.new(COLLECTION)
    scene.collection.children.link(extension)
    materials = {}
    def write(name, key, points, data, starts):
        mesh = bpy.data.meshes.new(name)
        ob = bpy.data.objects.new(name,mesh)
        extension.objects.link(ob)
        ob[TAG] = key
        # All shading is painted onto this set. Keep the indirect illumination
        # of the original alley intact in the offline renderer as well.
        ob.visible_diffuse = ob.visible_shadow = False
        ob.visible_glossy = False
        if key not in materials:
            materials[key] = shader(key)
        mesh.materials.append(materials[key])
        n = len(points)
        mesh.vertices.add(n)
        mesh.vertices.foreach_set('co',points.ravel())
        mesh.loops.add(n)
        mesh.loops.foreach_set('vertex_index',np.arange(n,dtype=np.int32))
        mesh.polygons.add(len(starts))
        mesh.polygons.foreach_set('loop_start',starts)
        mesh.update(calc_edges=True)
        if painted(key):
            col = mesh.color_attributes.new(name=VTX,type='FLOAT_COLOR',domain='POINT')
            rgba = np.ones((n,4),np.float32)
            rgba[:,:3] = data
            col.data.foreach_set('color',rgba.ravel())
            mesh.color_attributes.active_color = col
        else:
            uv = mesh.uv_layers.new(name='UVMap')
            uv.data.foreach_set('uv',data.ravel())
        mesh.update()
    g = Builder(write)
    g.shoots = []
    for mod in modules:
        before = len(extension.objects)
        __import__('street_'+mod).build(g)
        g.group(None)
        if mod=='blocks':
            from street_hall import PIVOT,FACTOR
            for ob in list(extension.objects)[before:]:
                if not ob.name.startswith('街区 · 远处写字楼与屋顶'): continue
                verts=ob.data.vertices
                p=np.empty((len(verts),3),np.float32)
                verts.foreach_get('co',p.ravel())
                at_end=p[:,1]>48.
                p[at_end]=(p[at_end]-PIVOT)*FACTOR+PIVOT
                verts.foreach_set('co',p.ravel())
                ob.data.update()
        if mod=='beacon':
            # Registration from the two views. The gondola clears the
            # original camera frustum and sits just over the lamps.
            for ob in list(extension.objects)[before:]:
                ob.location = (0,50.13,-8.632)
                ob.scale = (1.63,1.63,2.02)
                # A6 fixes the top of the envelope. B44 and B88 expose
                # the small metallic globes just above the two stays.
                if ob.name.startswith('两翼'):
                    ob.location.z -= 1.54
                elif ob.name.startswith('球囊'):
                    ob.location.z += .94
        print('2',mod,len(extension.objects),flush=True)
    if g.shoots:
        from street_florets import populate
        populate(extension,g.shoots,shader('floret'),TAG,VTX)
    bpy.context.view_layer.update()
    bake(extension.objects,TAG,VTX)
    return extension


def sync_cherry_colors(meta, mem):
    """Refresh the alley's instance tints on a partial street export.

    The cache batches shared sprays by mesh and parent transform, not by
    object name. Match their origins in world space before copying colour.
    """
    name = '夜樱 • 樱瓣'
    meshes = [m for m in meta['meshes'] if 'tints' in m and
              meta['materials'][m['material']].get('name') == name]
    if not meshes:
        return
    sprays = [ob for ob in bpy.context.scene.objects
              if ob.type == 'MESH' and name in ob.data.materials and not ob.hide_render]
    origins = np.array([(ob.matrix_world[0][3], ob.matrix_world[2][3], -ob.matrix_world[1][3])
                        for ob in sprays])
    colors = np.array([ob.color[:3] for ob in sprays], dtype='<f4')
    seen = set()
    for mesh in meshes:
        offset, size = mesh['instances']
        local = np.frombuffer(mem, '<f4', size//4, offset).reshape(-1, 10)[:, :3]
        offset, size = mesh['tints']
        target = np.frombuffer(mem, '<f4', size//4, offset).reshape(-1, 3)
        first = 0
        for batch in mesh.get('instanceBatches') or [{'count':len(local)}]:
            end = first + batch['count']
            world = local[first:end]
            if 'matrix' in batch:
                mat = np.array(batch['matrix']).reshape(4, 4).T
                world = world @ mat[:3,:3].T + mat[:3,3]
            distances = np.linalg.norm(world[:,None,:] - origins[None,:,:], axis=2)
            ids = distances.argmin(axis=1)
            if np.any(distances.min(axis=1) > .0001):
                raise ValueError('场景 2 的花枝位置已改变，请重新导出完整场景。')
            target[first:end] = colors[ids]
            seen.update(ids)
            first = end
    if len(seen) != len(sprays) or sum(m['tints'][1]//12 for m in meshes) != len(sprays):
        raise ValueError('场景 2 的花枝实例有增删或重合，请重新导出完整场景。')


def append(extension, folder):
    """Append from the actual Blender mesh, also supporting later manual edits."""
    path = folder/'scene.json'
    meta = json.loads(path.read_text(encoding='utf-8'))
    geometry = folder/'geometry.bin'
    base = meta.setdefault(TAG, [len(meta['meshes']),len(meta['materials']),geometry.stat().st_size])
    del meta['meshes'][base[0]:]
    del meta['materials'][base[1]:]
    mem = bytearray(geometry.read_bytes()[:base[2]])
    # Mirror the height edit in the old light cache, including all UV splits.
    for mesh in meta['meshes']:
        if 'instances' in mesh:
            continue
        offset, size = mesh['positions']
        p = np.frombuffer(mem,dtype='<f4',offset=offset,count=size//4).reshape(-1,3)
        top = (np.abs(p[:,0])==67.5) & (p[:,1]==50) & (np.abs(p[:,2]+64)<.7)
        p[top,1] = 21.
        # Retract the original side blockers behind the new 45° facades.
        end=(np.isclose(np.abs(p[:,0]),24.5)|np.isclose(np.abs(p[:,0]),27.5)) & np.isclose(p[:,2],35.5)
        p[end,2]=24.8
        walk=(np.isclose(np.abs(p[:,0]),18)|np.isclose(np.abs(p[:,0]),28)) & np.isclose(p[:,2],36)
        p[walk,2]=8.
        del p
    from street_hall import sync
    sync(meta,mem)
    sync_cherry_colors(meta,mem)
    def blob(a):
        mem.extend(bytes(-len(mem)%4))
        off = len(mem)
        mem.extend(a.tobytes(order='C'))
        return [off,a.nbytes]
    def array(items, attr, width, dtype=np.float32):
        values = np.empty(len(items)*width,dtype)
        items.foreach_get(attr,values)
        return values.reshape(-1,width)
    batches = defaultdict(list)
    flowers = []
    for ob in extension.objects:
        if ob.type!='MESH' or ob.hide_render:
            continue
        mesh = ob.data
        mat = mesh.materials[0]
        key = mat[TAG]
        if key=='floret':
            flowers.append(ob)
            continue
        points = array(mesh.vertices,'co',3)
        world = np.asarray(ob.matrix_world,np.float32)
        points = (points@world[:3,:3].T + world[:3,3])[:,(0,2,1)]
        points[:,2] *= -1.
        mesh.calc_loop_triangles()
        if painted(key):
            indices = array(mesh.loop_triangles,'vertices',3,np.int32)
            colors = array(mesh.color_attributes[VTX].data,'color',4)[:,:3]
            if key.startswith('paint.'):
                n = array(mesh.vertex_normals,'vector',3)
                n = (n@np.linalg.inv(world[:3,:3]))[:,(0,2,1)]
                n[:,2] *= -1
                length = np.linalg.norm(n,axis=1)
                n[length<1e-5] = (0.,1.,0.)
                n /= np.linalg.norm(n,axis=1,keepdims=True)
            data = np.rint(colors.clip(0,1)*65535).astype(np.uint16)
        else:
            indices = array(mesh.loop_triangles,'loops',3,np.int32)
            data = array(mesh.uv_layers.active.data,'uv',2)
            data[:,1] = 1-data[:,1]
            points = points[array(mesh.loops,'vertex_index',1,np.int32).ravel()]
        batches[mat].append((points,indices,data,n if key.startswith('paint.') else None))
    for mat, parts in batches.items():
        key = mat[TAG]
        if key in ORIGINAL:
            src = next(i for i,m in enumerate(meta['materials']) if Path(ORIGINAL[key]).stem in m.get('name',''))
            idx = len(meta['materials'])
            meta['materials'].append(dict(meta['materials'][src],street=key,glow=GAIN.get(key,1.)))
        else:
            idx = len(meta['materials'])
            info = dict(name=mat.name, color=[1,1,1], strength=1, alpha=.84 if key=='shadow' else 1,
                        surface=painted(key), unlit=True, glow=GAIN.get(key,1.), wet=key in ('wetbrick','sandstone'),
                        street=key, cutout=key.startswith(('leaf','bloom')))
            if not painted(key):
                file = mat['texture']
                image = next(n.image for n in mat.node_tree.nodes if n.type=='TEX_IMAGE')
                info['file'] = 'street_'+file
                (folder/info['file']).write_bytes(image.packed_file.data)
            meta['materials'].append(info)
        verts, tris, values = [], [], []
        offset = 0
        for p,tri,v,normals in parts:
            verts.append(p)
            tris.append(tri+offset)
            offset += len(p)
            values.append(v)
        mesh = dict(material=idx, positions=blob(np.vstack(verts)),indices=blob(np.vstack(tris).astype(np.uint32)))
        mesh['colors' if painted(key) else 'uv'] = blob(np.vstack(values))
        if parts[0][3] is not None:
            mesh['normals']=blob(np.vstack([part[3] for part in parts]))
        meta['meshes'].append(mesh)
    from street_florets import export as export_flowers
    export_flowers(flowers,meta,array,blob,VTX)
    geometry.write_bytes(mem)
    path.write_text(json.dumps(meta,ensure_ascii=False),encoding='utf8')


if __name__=='__main__':
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    assert scene.name=='2'
    mods = 'road plants west east cars blocks shelter beacon'.split()
    if '--' in sys.argv:
        mods = sys.argv[sys.argv.index('--')+1:]
    if mods==['export']:
        ext = bpy.data.collections[COLLECTION]
    else:
        # The long crossing extends beyond the original cameras' visible
        # range. Match only their far plane to the scene 2 catalogue.
        for ob in scene.objects:
            if ob.type=='CAMERA' and ob.data.clip_end==220.:
                ob.data.clip_end=420.
        # Lower the old rectangular sky blocker behind the end wall.
        # At street level it remains behind the low buildings.
        back = bpy.data.objects.get('远空')
        if back and back.dimensions.z > 50:
            back.dimensions.z = 25
            back.location.z -= 14.5
        for ob in bpy.data.objects:
            if ob.name.startswith('楼群 · 远界') and ob.dimensions.y>80:
                ob.dimensions.y -= 10.7
                ob.location.y += 5.35
            if ob.name.startswith('外街 · 水平延伸地面') and ob.dimensions.y>80:
                ob.dimensions.y -= 28
                ob.location.y += 14
        from street_hall import register
        register(scene)
        ext = generate(scene,mods)
    append(ext,CACHE)
    if mods!=['export']:
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(WORK/'2.blend'),compress=True,relative_remap=False)
