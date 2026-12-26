"""Blender 5.3: import the generated GLB and the album camera for scene 33."""
import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion


ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / 'models'


def set_camera(scene):
    pose = json.loads((MODELS / '33.json').read_text(encoding='utf-8'))['camera']
    camera = bpy.data.cameras.new('Default')
    camera.clip_start, camera.clip_end = .12, 720
    camera.sensor_fit = 'HORIZONTAL'
    camera.lens = camera.sensor_width * 9 / 32 / math.tan(math.radians(pose['fov']) / 2)
    camera.shift_x, camera.shift_y = pose.get('shift', (0, 0))
    scene.camera = bpy.data.objects.new(camera.name, camera)
    scene.collection.objects.link(scene.camera)
    x, y, z, w = pose['quaternion']
    scene.camera.matrix_world = (
        Matrix.Rotation(math.pi / 2, 4, 'X')
        @ Matrix.Translation(pose['position'])
        @ Quaternion((w, x, y, z)).to_matrix().to_4x4()
    )
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            space = area.spaces.active
            space.clip_start, space.clip_end = camera.clip_start, camera.clip_end
            space.region_3d.view_perspective = 'CAMERA'
            space.overlay.show_overlays = False


def check_materials(scene):
    # Blender 5.3 imports KHR_materials_unlit as camera-only emission and
    # preserves texture × vertex colour, UVs and the GLB alpha cutoff.
    materials = set()
    for obj in scene.objects:
        if obj.type != 'MESH':
            continue
        if not obj.data.color_attributes:
            raise ValueError('Missing vertex colours on ' + obj.name)
        materials.update(obj.data.materials)

    images = set()
    for material in materials:
        nodes = material.node_tree.nodes
        if not any(node.type == 'EMISSION' for node in nodes):
            raise ValueError('Expected an unlit material on ' + material.name)
        if material.name=='唱片暖灯':
            for node in nodes:
                if node.type=='EMISSION':
                    node.inputs['Strength'].default_value=material.get('glow',1.52)
        material.cycles.emission_sampling = 'NONE'
        material.use_backface_culling = False
        images.update(node.image for node in nodes if node.type == 'TEX_IMAGE')

    for image in images:
        if not image or not all(image.size):
            raise ValueError('Missing image in scene 33')
        if not image.packed_file:
            image.pack()
        if not image.packed_file:
            raise ValueError('Could not pack ' + image.name)
        # Keep RGB independent of coverage at cutout boundaries.
        image.alpha_mode = 'CHANNEL_PACKED'
        ext = '.jpg' if image.file_format == 'JPEG' else '.png'
        name = bpy.path.clean_name(image.name)
        image.filepath_raw = '//' + bpy.path.ensure_ext(name, ext)
        for packed in image.packed_files:
            packed.filepath = image.filepath_raw
    print('33:', len(materials), 'materials,', len(images), 'packed images')


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    result = bpy.ops.import_scene.gltf(filepath=str(MODELS / '33.glb'), import_pack_images=True)
    if 'FINISHED' not in result:
        raise RuntimeError('Failed to import 33.glb')

    scene = bpy.context.scene
    scene.name = '33'
    scene.render.engine = 'CYCLES'
    scene.render.resolution_x, scene.render.resolution_y = 2560, 1440
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = 'Standard'
    scene.cycles.samples = 16
    scene.cycles.max_bounces = 2
    # Grazing rays through fields can cross many masked leaves before
    # reaching the ground. Sample each cutout at subpixel positions.
    scene.cycles.transparent_max_bounces = 512
    scene.cycles.use_adaptive_sampling = False
    scene.world = bpy.data.worlds.new('33')
    scene.world.color = (.2, .48, .8)
    check_materials(scene)
    set_camera(scene)
    import sys
    sys.path.insert(0,str(ROOT/'tools'))
    from scene33_animation import tracks
    tracks(scene)
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.preferences.filepaths.save_version = 0
    target = ROOT / 'blender' / '33.blend'
    target.parent.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)


if __name__ == '__main__':
    main()
