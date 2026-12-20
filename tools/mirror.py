"""29. Generate mirror_sky.py and mirror_bed.py with Python first.
Then run Blender -b --factory-startup --python-exit-code 1 -P tools/mirror.py.
"""
import json
import sys
from math import pi
from pathlib import Path
import bpy
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'tools'))
from export_scenes import camera_meta
from mirror_details import geometry

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = '29'
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.engine = 'CYCLES'
scene.view_settings.view_transform = 'Standard'
scene.world = bpy.data.worlds.new('Haze')
scene.world.color = (.68,.85,.96)


def mesh(name, vertices, faces, mat, uv=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.materials.append(mat)
    if uv is not None:
        ids = np.empty(len(data.loops), 'i')
        data.loops.foreach_get('vertex_index', ids)
        data.uv_layers.new().data.foreach_set('uv', np.asarray(uv, 'f')[ids].ravel())
    data.update()
    scene.collection.objects.link(bpy.data.objects.new(name, data))
    return data


def material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    return mat, tree.nodes.new, tree.links.new, tree.nodes.new('ShaderNodeOutputMaterial').inputs[0]


def texture(node, name):
    tex = node('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(str(root/'.work/mirror'/(name+'.jpg')))
    tex.image.pack()
    if name == 'sky':
        tex.extension = 'EXTEND'
    return tex.outputs[0]


def dome():
    # One inward-facing hemisphere, with a narrow fog skirt below the horizon.
    mat, node, link, out = material('SummerSky')
    link(texture(node, 'sky'), out)
    n, m = 256, 65
    v, u = np.mgrid[-1:m, 0:n+1]
    az, el = (u/n-.5)*2*pi, v*pi/(2*(m-1))
    xyz = np.stack([np.cos(el)*np.sin(az), np.cos(el)*np.cos(az), np.sin(el)], -1)
    uv = np.stack([u/n, .5+el/pi], -1)
    faces = []
    for j in range(m):
        for i in range(n):
            a = (n+1)*j+i
            faces.append((a,a+1,a+n+2,a+n+1) if j<m-1 else (a,a+1,a+n+1))
    mesh('Sky', (xyz*10000).reshape(-1,3), faces, mat, uv.reshape(-1,2))


dome()
props, new, connect, output = material('Reed and timber')
sun = new('ShaderNodeVertexColor')
sun.layer_name = 'Sun'
connect(sun.outputs[0], output)
for name, points, faces, colors in geometry():
    data = mesh(name, points[:,[0,2,1]]*[1,-1,1], faces, props)
    attr = data.color_attributes.new(name='Sun', type='FLOAT_COLOR', domain='POINT')
    rgba = np.ones((len(points),4),'f')
    rgba[:,:3] = np.where(colors <= .04045, colors/12.92, ((colors+.055)/1.055)**2.4)
    attr.data.foreach_set('color', rgba.ravel())

# The shallow bottom is pigment on the same plane, never a second mesh.
lake, node, link, out = material('MirrorLake')
bed = texture(node, 'bed')
pbr = node('ShaderNodeBsdfPrincipled')
link(bed, pbr.inputs['Base Color'])
pbr.inputs['Metallic'].default_value = .78
pbr.inputs['Roughness'].default_value = .085
link(pbr.outputs[0], out)
corners = np.array([[-1,-1,0],[1,-1,0],[1,1,0],[-1,1,0]])*9600
mesh('Lake', corners, [(0,1,2,3)], lake, corners[:,:2]/3.6)

cam = bpy.data.cameras.new('Default')
scene.camera = bpy.data.objects.new('Default', cam)
scene.collection.objects.link(scene.camera)
cam.clip_start, cam.clip_end = .01, 12000
# User's 1715 x 1271 view, fitted against the cloud contours and five reeds.
# Undo the viewer's narrow-window crop for the 16:9 album camera.
cam.lens = 27.82733
scene.camera.location = (-19.732,6.363,3.377)
scene.camera.rotation_euler = (pi/2-.009442,0,-.762318)
bpy.context.view_layer.update()
(root/'models/29.json').write_text(json.dumps(dict(camera=camera_meta(scene)),indent=2)+'\n')
bpy.ops.export_scene.gltf(filepath=str(root/'models/29.glb'),export_format='GLB',
                          export_vertex_color='ACTIVE',export_normals=True)

# Cycles traces the very same sky, post and leaves above the water.
# Apply atmospheric extinction on the path to the real or reflected eye.
fog = new('ShaderNodeMapRange')
connect(new('ShaderNodeLightPath').outputs['Ray Length'], fog.inputs[0])
for i, value in enumerate((0,250,0,.19),1):
    fog.inputs[i].default_value = value
haze = new('ShaderNodeMixRGB')
connect(fog.outputs[0], haze.inputs[0])
connect(sun.outputs[0], haze.inputs[1])
haze.inputs[2].default_value = (.67,.855,.96,1)
connect(haze.outputs[0], output)

lake.node_tree.nodes.remove(pbr)
coord = node('ShaderNodeNewGeometry')
waves = node('ShaderNodeTexNoise')
waves.inputs['Scale'].default_value = 9
waves.inputs['Detail'].default_value = 2.5
link(coord.outputs['Position'], waves.inputs['Vector'])
bump = node('ShaderNodeBump')
bump.inputs['Distance'].default_value = .00049
link(waves.outputs[0], bump.inputs['Height'])
gloss = node('ShaderNodeBsdfAnisotropic')
gloss.inputs['Roughness'].default_value = .009
gloss.inputs['Color'].default_value = (1,1,1,1)
link(bump.outputs[0], gloss.inputs['Normal'])
bottom = node('ShaderNodeEmission')
link(bed, bottom.inputs['Color'])
cosine = node('ShaderNodeVectorMath')
cosine.operation = 'DOT_PRODUCT'
link(coord.outputs['Incoming'], cosine.inputs[0])
link(coord.outputs['Normal'], cosine.inputs[1])
weight = node('ShaderNodeMapRange')
link(cosine.outputs['Value'],weight.inputs[0])
for i, value in enumerate((.13,.69,0,.37),1):
    weight.inputs[i].default_value = value
mix = node('ShaderNodeMixShader')
link(weight.outputs[0], mix.inputs[0])
link(gloss.outputs[0], mix.inputs[1])
link(bottom.outputs[0], mix.inputs[2])
# Broad fill scattered back through the shallows. Keep the horizon free
# of that fill so the mirrored sky meets the real sky without a line.
fill = node('ShaderNodeEmission')
fill.inputs['Color'].default_value = (.107,.099,.085,1)
strength = node('ShaderNodeMapRange')
link(cosine.outputs['Value'], strength.inputs[0])
for i, value in enumerate((.0,.37,0,1),1):
    strength.inputs[i].default_value = value
link(strength.outputs[0], fill.inputs['Strength'])
add = node('ShaderNodeAddShader')
link(mix.outputs[0], add.inputs[0])
link(fill.outputs[0], add.inputs[1])
link(add.outputs[0], out)

# Organise the editable graphs by connection depth.
for mat in (lake, props, bpy.data.materials['SummerSky']):
    levels = {}
    def layout(n, depth):
        if n in levels and levels[n] >= depth:
            return
        levels[n] = depth
        for socket in n.inputs:
            for edge in socket.links:
                layout(edge.from_node, depth+1)
    layout(next(n for n in mat.node_tree.nodes if n.type=='OUTPUT_MATERIAL'),0)
    rows = {}
    for n, level in levels.items():
        n.location = (-310*level, rows.get(level,0))
        rows[level] = n.location.y-480
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'blender/29.blend'),compress=True)
