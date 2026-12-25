"""Blender 5.3. Import the embedded materials, one camera and two depth layers."""
import json
from math import pi, radians, tan
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion

ROOT = Path(__file__).resolve().parents[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(ROOT / 'models/32.glb'), import_pack_images=True)
scene = bpy.context.scene
scene.name = '32'
scene.world = bpy.data.worlds.new('Sky')
scene.world.color = (.96, .91, .88)
scene.view_settings.view_transform = 'Standard'
scene.render.engine = 'CYCLES'
scene.cycles.samples = 16
scene.cycles.max_bounces = 1
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.resolution_percentage = 100

# Keep the full model editable in the active viewport. At render time a
# foreground mask is composited over the independently focused outdoor view.
inside = bpy.data.collections.new('Room')
outside = bpy.data.collections.new('Exterior')
for group in (inside, outside):
    scene.collection.children.link(group)
for obj in list(scene.objects):
    if obj.type != 'MESH':
        continue
    for group in list(obj.users_collection):
        group.objects.unlink(obj)
    group = outside if obj.get('exterior') else inside
    group.objects.link(obj)
    obj.visible_shadow = False
    obj.visible_diffuse = False
if not outside.objects or not inside.objects:
    raise ValueError('Missing render layer')
for mat in bpy.data.materials:
    if not mat.node_tree or not mat.users:
        continue
    tree = mat.node_tree
    obj = next((o for o in scene.objects if o.type=='MESH' and o.active_material==mat),None)
    if not obj:
        continue
    image = next((n.image for n in tree.nodes if n.type=='TEX_IMAGE'),None)
    tree.nodes.clear()
    def node(kind,x,y):
        n = tree.nodes.new('ShaderNode'+kind)
        n.location = x,y
        return n
    attr = node('VertexColor',-680,140)
    attr.layer_name = obj.data.color_attributes[0].name
    color = attr.outputs['Color']
    if image:
        tex = node('TexImage',-680,-80)
        tex.image = image
        mix = node('MixRGB',-325,105)
        mix.blend_type = 'MULTIPLY'
        mix.inputs[0].default_value = 1
        tree.links.new(tex.outputs['Color'],mix.inputs[1])
        tree.links.new(color,mix.inputs[2])
        color = mix.outputs[0]
    shader = node('Emission',-80,105)
    tree.links.new(color,shader.inputs['Color'])
    output = node('OutputMaterial',170,105)
    tree.links.new(shader.outputs[0],output.inputs['Surface'])
for image in bpy.data.images:
    if image.source=='FILE':
        if not image.packed_file:
            image.pack()
        # glTF gives embedded images no source filename. Assign a relative
        # name without asking Blender to reload it from an empty disk path.
        suffix = '.png' if image.packed_file.data.startswith(b'\x89PNG') else '.jpg'
        image.filepath_raw = '//'+image.name+suffix
        for packed in image.packed_files:
            packed.filepath = image.filepath_raw
        if not image.packed_file:
            raise ValueError('Missing pixels: '+image.name)

pose = json.loads((ROOT/'models/32.json').read_text(encoding='utf8'))['camera']
cam = bpy.data.cameras.new('Default')
scene.camera = bpy.data.objects.new(cam.name, cam)
scene.collection.objects.link(scene.camera)
cam.clip_start, cam.clip_end = .012, 150
cam.sensor_fit = 'HORIZONTAL'
cam.lens = cam.sensor_width * 9 / 32 / tan(radians(pose['fov']) / 2)
x,y,z,w = pose['quaternion']
scene.camera.matrix_world = (Matrix.Rotation(pi/2, 4, 'X') @ Matrix.Translation(pose['position'])
                             @ Quaternion((w,x,y,z)).to_matrix().to_4x4())

scene.render.film_transparent = True
scene.view_layers[0].name = '32'
scene.view_layers[0].use = False
comp = bpy.data.node_groups.new('32','CompositorNodeTree')
scene.compositing_node_group = comp
comp.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
def layer(group, exclude, y):
    view = scene.view_layers.new(group.name)
    view.layer_collection.children[exclude.name].exclude = True
    source = comp.nodes.new('CompositorNodeRLayers')
    source.layer = view.name
    source.location = -600, y
    return source.outputs['Image']

background = layer(outside, inside, 220)
foreground = layer(inside, outside, -190)
blur = comp.nodes.new('CompositorNodeBlur')
blur.inputs['Size'].default_value = (18,18)
blur.location = -350,220
comp.links.new(background,blur.inputs['Image'])
blend = comp.nodes.new('CompositorNodeAlphaOver')
blend.location = -80,80
comp.links.new(blur.outputs[0],blend.inputs['Background'])
comp.links.new(foreground,blend.inputs['Foreground'])
output = comp.nodes.new('NodeGroupOutput')
output.location = 180,80
comp.links.new(blend.outputs[0],output.inputs['Image'])

for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space = area.spaces.active
        space.clip_start, space.clip_end = .012, 150
        space.region_3d.view_perspective = 'CAMERA'
        space.overlay.show_overlays = False
        space.shading.type = 'MATERIAL'
bpy.ops.object.select_all(action='DESELECT')
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'blender/32.blend'),compress=True,relative_remap=False)
print('32', len(inside.objects),len(outside.objects),len(bpy.data.images))
