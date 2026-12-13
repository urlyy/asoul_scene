"""Export scene 9's five-strip parquet with the authored blade colours and grain."""
import bpy
import numpy as np

from blender_scene import configure_cycles


def prepare_classroom(scene, folder, materials, groups):
    # The planks have 2 mm gaps. Rasterising them as separate meshes creates
    # dashed lines in the distance. Sample the actual wood and recessed seams
    # into one continuous, mipmapped floor texture in XY surface coordinates.
    # No furniture, walls, or ceiling may appear in the colour pass.
    planks = [obj for obj in scene.objects if obj.name.startswith('拼花地板  / ')]
    base = scene.objects['木地板 · 底层']
    if not planks:
        raise ValueError('Missing classroom parquet')
    # The 6.6 mm cross joints in the original are mostly hidden by the sides
    # of the planks at eye level. Use the 2 mm long joint width in the
    # top-down pass too. Each board is a box with eight consecutive vertices.
    for row in planks:
        vertices = row.data.vertices
        xyz = np.empty(len(vertices)*3, np.float32)
        vertices.foreach_get('co', xyz)
        y = xyz.reshape(-1,8,3)[:,:,1]
        y += .0023 * np.sign(y - y.mean(axis=1, keepdims=True))
        vertices.foreach_set('co', xyz)
        row.data.update()
    hidden = [obj for obj in scene.objects if obj.type in {'MESH', 'CURVE'}
              and obj.visible_camera and obj not in planks and obj != base]
    original = scene.camera
    data = bpy.data.cameras.new('Parquet XY')
    data.type = 'ORTHO'
    data.ortho_scale = 12.03
    data.sensor_fit = 'VERTICAL'
    camera = bpy.data.objects.new('Parquet XY', data)
    scene.collection.objects.link(camera)
    camera.location = (0, -5.985, 1.)
    # This file binds each frame to a named camera. Temporarily suspend the
    # bindings so evaluating frame 1 cannot switch the bake to the front view.
    bindings = [(marker, marker.camera) for marker in scene.timeline_markers if marker.camera]
    for marker, _ in bindings:
        marker.camera = None
    scene.camera = camera
    try:
        for obj in hidden:
            obj.visible_camera = False
        configure_cycles(scene)
        render = scene.render
        render.resolution_x, render.resolution_y = 3200, 4010
        render.resolution_percentage = 100
        render.pixel_aspect_x = render.pixel_aspect_y = 1
        render.use_compositing = render.use_stamp = render.use_border = False
        scene.cycles.samples = 16
        scene.cycles.use_denoising = scene.cycles.use_adaptive_sampling = False
        scene.cycles.filter_width = 1.15
        render.image_settings.file_format = 'JPEG'
        render.image_settings.color_mode = 'RGB'
        render.image_settings.quality = 97
        render.filepath = str(folder / 'parquet.jpg')
        if 'FINISHED' not in bpy.ops.render.render(write_still=True) or scene.camera != camera:
            raise RuntimeError('Could not sample the classroom floor')
    finally:
        scene.camera = original
        for marker, bound in bindings:
            marker.camera = bound
        bpy.data.objects.remove(camera, do_unlink=True)
        bpy.data.cameras.remove(data)
        for obj in hidden:
            obj.visible_camera = True

    # Keep the base and all of the stage geometry. Only the plank tops are
    # combined, at the same height and with their original physical extent.
    for obj in planks:
        obj.visible_camera = False
    points = np.array([[-4.8,0,12], [4.8,0,12], [4.8,0,-.03], [-4.8,0,-.03]], np.float32)
    indices = np.array([[0,1,2],[0,2,3]], np.uint32)
    uv = np.array([[0,1],[1,1],[1,0],[0,0]], np.float32)
    groups[(len(materials), -1, True, False)].append((points,indices,uv,None,None,None))
    materials.append(dict(color=[1,1,1],strength=1.,alpha=1.,unlit=True,
                          cutout=False,glow=1.,file='parquet.jpg'))

    # The original compositor spreads less light than WebGL bloom. Keep the
    # warm-white tubes luminous without washing out their metal end caps.
    lamps = bpy.data.materials['荧光灯管  /  暖白']
    for node in lamps.node_tree.nodes:
        if node.type == 'EMISSION':
            node.inputs['Strength'].default_value = 1.20
    bpy.context.view_layer.update()
