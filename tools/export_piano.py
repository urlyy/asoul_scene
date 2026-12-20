"""Blender 5.3: blender -b --factory-startup -P tools/export_piano.py

Prepare the supplied piano room for a real-time viewer. Only changes in-memory
data. The original .blend, its scripts and textures are never written to.
"""
import json
import math
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_scene import configure_cycles, open_blend
from scene_catalog import ROOT

MODEL = ROOT / 'models' / '1.glb'


def camera_data(scene):
    cam = scene.camera
    # Blender Z up -> glTF Y up. Both cameras look down their local -Z.
    matrix = Matrix.Rotation(-math.pi / 2, 4, 'X') @ cam.matrix_world
    q = matrix.to_quaternion()
    aspect = scene.render.resolution_x / scene.render.resolution_y
    half_fov = math.atan(cam.data.sensor_width / (2 * cam.data.lens * aspect))
    return {
        'position': list(matrix.translation),
        'quaternion': [q.x, q.y, q.z, q.w],
        'fov': math.degrees(2 * half_fov),
        'shift': [cam.data.shift_x, cam.data.shift_y],
    }


def prepare_cycles(scene):
    configure_cycles(scene, allow_cpu=True)
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    scene.render.use_compositing = False
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 96
    scene.render.resolution_percentage = 100


def bake_surface(scene, folder, ceiling):
    # The floor and ceiling multiply two UV textures and use Cycles AO.
    # Capture each one just above the surface, preserving the furniture
    # contact shadows while keeping all furniture as true 3D geometry.
    name = 'ceiling' if ceiling else 'floor'
    z = 3.056640625 if ceiling else 0
    direction = -1 if ceiling else 1
    camera = scene.camera
    camera.rotation_euler = (math.pi if ceiling else 0, 0, 0)
    camera.location = (0, -4.5, z + direction * 0.001)
    lens = camera.data
    lens.type, lens.ortho_scale = 'ORTHO', 10
    lens.shift_x = lens.shift_y = 0
    lens.clip_start = .0001
    scale = 768 if ceiling else 1024
    scene.render.resolution_x = 3 * scale
    scene.render.resolution_y = 4 * scale
    scene.render.filepath = str(folder / (name + '.jpg'))
    masks = ('吸顶座', 'T形龙骨', '龙骨反光条', '收口') if ceiling else ()
    hidden = [obj for obj in bpy.context.visible_objects if obj.name.startswith(masks)]
    for obj in hidden:
        obj.visible_camera = False
    bpy.ops.render.render(write_still=True)
    for obj in hidden:
        obj.visible_camera = True
    return bpy.data.images.load(scene.render.filepath)


def surface_mesh(scene, ceiling):
    # The two baked surfaces use the same 7.5 m x 10 m projection.
    name = '穿孔吸音板' if ceiling else '拼花木地板｜缎光'
    x0, x1, length, z = ((-3.391, 3.44, 9.27, 3.056640625) if ceiling
                         else (-3.417, 3.475, 9.228, 0))
    positions = [(x0, -length, z), (x1, -length, z), (x1, 0, z), (x0, 0, z)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(positions, [], [(3, 2, 1, 0) if ceiling else (0, 1, 2, 3)])
    uv = mesh.uv_layers.new()
    for loop in mesh.loops:
        x, y, _ = positions[loop.vertex_index]
        uv.data[loop.index].uv = (.5 + x / 7.5, .5 + (-1 if ceiling else 1) * (y + 4.5) / 10)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    mesh.materials.append(bpy.data.materials[name])
    return obj


def lacquer_texture(obj, material):
    # Preserve the hand-authored stripes reflected in the piano lid. The
    # original node tree projects the piano's local coordinates onto a ramp.
    nodes = material.node_tree.nodes
    root = next(n for n in nodes if n.type == 'TEX_COORD').object
    axis = next(n for n in nodes if n.type == 'VECT_MATH' and n.operation == 'DOT_PRODUCT')
    ramp = next(n for n in nodes if n.type == 'VALTORGB').color_ramp
    width, height = 512, 16
    profile = np.array([ramp.evaluate(x) for x in np.linspace(0, 1, width)])
    fade = np.linspace(0, 1, height)[:, None, None] if '琴盖' in material.name else 0
    pixels = np.broadcast_to(profile * (1 - fade) + fade * profile[0], (height, width, 4))
    image = bpy.data.images.new(material.name, width, height, alpha=False, float_buffer=True)
    image.pixels.foreach_set(pixels.astype('f').flatten())
    mesh = obj.data
    uv = mesh.uv_layers.active or mesh.uv_layers.new()
    basis = root.matrix_world.inverted() @ obj.matrix_world
    for loop in mesh.loops:
        xyz = basis @ mesh.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = (xyz.dot(axis.inputs[1].default_value), (xyz.z - 1.45) / .27)
    return image


def make_material(mat, image):
    tree = mat.node_tree
    tree.nodes.clear()
    node = lambda kind: tree.nodes.new('ShaderNode' + kind)
    out = node('OutputMaterial').inputs['Surface']
    name = mat.name
    if image:
        # Image-based materials already contain painted light and gradients.
        # Color -> Surface is exported as KHR_materials_unlit.
        tex = node('TexImage')
        tex.image, tex.extension = image, 'EXTEND'
        if name.startswith('窗外面'):
            bs = node('BsdfPrincipled')
            bs.inputs['Alpha'].default_value = .65
            bs.inputs['Emission Strength'].default_value = .34
            tree.links.new(tex.outputs[0], bs.inputs['Emission Color'])
            tree.links.new(bs.outputs[0], out)
            mat.surface_render_method = 'BLENDED'
            out = bs.inputs['Base Color']
        tree.links.new(tex.outputs[0], out)
    elif name.startswith(('叶片', '陶盆')):
        color = node('VertexColor')
        color.layer_name = '色泽'
        tree.links.new(color.outputs[0], out)
    else:
        bs = node('BsdfPrincipled')
        tree.links.new(bs.outputs[0], out)
        color = mat.diffuse_color
        fill = 1 if name.startswith(('灯管', '叶影')) else .48
        bs.inputs['Base Color'].default_value = [v * (1 - fill) for v in color[:3]] + [1]
        bs.inputs['Roughness'].default_value = .48 if '钢' in name else .62
        bs.inputs['Specular IOR Level'].default_value = .1
        bs.inputs['Emission Color'].default_value = color
        bs.inputs['Emission Strength'].default_value = 1.68 if name.startswith('灯管') else fill
        if '薄玻璃' in name:
            bs.inputs['Alpha'].default_value = .18
            mat.surface_render_method = 'BLENDED'


def recess_window_rails(group):
    # These bevelled parts are centred on local origins and axis-aligned.
    # Set only the overlapping faces back 0.49 mm on either side. Moving
    # each bevel as a unit preserves its profile, normals and original UVs.
    posts = [obj for obj in group if obj.name.startswith('立梃')]
    for rail in group:
        if not rail.name.startswith('横梃'):
            continue
        axes = set()
        for post in posts:
            delta = rail.matrix_world.translation - post.matrix_world.translation
            span = (rail.dimensions + post.dimensions) * .5
            if any(abs(delta[i]) >= span[i] for i in range(3)):
                continue
            for i in (0, 1):
                edge = abs(rail.dimensions[i] - post.dimensions[i]) * .5
                if abs(abs(delta[i]) - edge) < 1e-6:
                    axes.add(i)
        for axis in axes:
            for v in rail.data.vertices:
                v.co[axis] -= math.copysign(1 / 2048, v.co[axis])


def merge_room(scene, floor, ceiling):
    surfaces = {'穿孔吸音板': ceiling, '拼花木地板｜缎光': floor}
    # Realize modifiers and text before joining each material into one draw.
    bpy.ops.object.select_all(action='DESELECT')
    for obj in bpy.context.visible_objects:
        if obj.type not in {'MESH', 'CURVE', 'FONT'}:
            continue
        mat = obj.material_slots[0].material
        if mat.name in surfaces:
            continue
        if mat.name.startswith(('陶盆', '叶片', '三角琴 · 金箔')):
            mod = obj.modifiers.new('Web', 'DECIMATE')
            mod.ratio = .26 if mat.name.startswith('陶盆') else .55
        obj.select_set(True)
    bpy.context.view_layer.objects.active = bpy.context.selected_objects[0]
    bpy.ops.object.convert(target='MESH')
    objects = list(bpy.context.selected_objects)
    objects.extend(surface_mesh(scene, top) for top in (False, True))
    groups = defaultdict(list)
    for obj in objects:
        groups[obj.material_slots[0].material].append(obj)

    merged = []
    bpy.ops.object.select_all(action='DESELECT')
    for mat, group in groups.items():
        image = surfaces.get(mat.name)
        if image is None:
            image = next((n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE'), None)
        if '窗影' in mat.name:
            image = lacquer_texture(group[0], mat)
        if mat.name == '窗框｜红胡桃':
            recess_window_rails(group)
        make_material(mat, image)
        for obj in group:
            obj.select_set(True)
        obj = group[0]
        bpy.context.view_layer.objects.active = obj
        if len(group) > 1:
            bpy.ops.object.join()
        obj.name = mat.name
        obj.select_set(False)
        merged.append(obj)
    for obj in merged:
        obj.select_set(True)
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')


def export():
    scene = open_blend('1')
    scene.name = '1'
    model_camera = camera_data(scene)
    prepare_cycles(scene)
    MODEL.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        folder = Path(work)
        floor = bake_surface(scene, folder, False)
        ceiling = bake_surface(scene, folder, True)
        merge_room(scene, floor, ceiling)
        bpy.ops.export_scene.gltf(
            filepath=str(MODEL), export_format='GLB', use_selection=True,
            export_animations=False, export_cameras=False, export_lights=False,
            export_image_format='JPEG', export_jpeg_quality=95, export_yup=True,
        )
    MODEL.with_suffix('.json').write_text(
        json.dumps({'camera': model_camera}, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    export()
