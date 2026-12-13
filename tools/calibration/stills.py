"""Render the three additional cameras without saving changes to Blender files."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from render_stills import open_scene

folder, *codes = sys.argv[sys.argv.index('--') + 1:]
out = Path(folder)
poses = json.loads((out / 'views.json').read_text(encoding='utf8'))
to_blender = Matrix.Rotation(math.pi / 2, 4, 'X')
w, h = 960, 540

for code in codes:
    scene = open_scene(code)
    # Copy the authored camera and prevent constraints or timeline cuts
    # (scene 9) from replacing our exact WebGL poses at render time.
    cam = scene.camera.copy()
    cam.data = scene.camera.data.copy()
    cam.data.animation_data_clear()
    cam.animation_data_clear()
    cam.parent = None
    cam.constraints.clear()
    scene.collection.objects.link(cam)
    for marker in scene.timeline_markers:
        marker.camera = None
    scene.camera = cam
    cam.data.sensor_fit = 'HORIZONTAL'
    cam.data.dof.use_dof = False
    scene.render.use_persistent_data = True
    scene.render.resolution_x, scene.render.resolution_y = w, h
    for i in range(1, 4):
        view = f'{code}-{i}'
        pose = poses[view]
        x, y, z, t = pose['quaternion']
        matrix = (to_blender @ Matrix.Translation(Vector(pose['position']))
                  @ Quaternion((t, x, y, z)).to_matrix().to_4x4())
        cam.matrix_world = matrix
        focal = 1 / math.tan(math.radians(pose['fov'] / 2))
        cam.data.lens = cam.data.sensor_width * h * focal / (2 * w)
        dx, dy = pose.get('shift', [0, 0])
        cam.data.shift_x, cam.data.shift_y = dx, dy
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        actual = cam.evaluated_get(graph)
        proj = actual.calc_matrix_camera(graph, x=w, y=h)
        assert max(abs(e) for row in actual.matrix_world - matrix for e in row) < 1e-5
        assert abs(proj[0][2] - 2*dx) < 1e-5 and abs(proj[1][2] - 2*dy*w/h) < 1e-5
        assert abs(proj[1][1] - focal) < 1e-5
        scene.render.filepath = str(out / (view + '-blender.jpg'))
        bpy.ops.render.render(write_still=True)
        assert scene.camera == cam
    scene.render.use_persistent_data = False
