"""Blender 5.3 batch script. Rebuild the editable moon court from its GLB."""
import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion

root = Path(__file__).resolve().parents[1]
meta = json.loads((root/'models/25.json').read_text())['camera']
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(root/'models/25.glb'), import_pack_images=True)
scene = bpy.context.scene
scene.name = '25'
scene.world = bpy.data.worlds.new('暮色')
scene.world.color = (.52,.23,.9)
scene.render.engine = 'CYCLES'
scene.cycles.samples = 16
scene.cycles.max_bounces = 3
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x,scene.render.resolution_y = 2560,1440
scene.render.resolution_percentage = 100
camera = bpy.data.cameras.new('Default')
camera.clip_start, camera.clip_end = .015,360
camera.sensor_fit = 'HORIZONTAL'
camera.lens = camera.sensor_width*9/32/math.tan(math.radians(meta['fov'])/2)
scene.camera = bpy.data.objects.new(camera.name, camera)
scene.collection.objects.link(scene.camera)
x,y,z,w = meta['quaternion']
scene.camera.matrix_world = (Matrix.Rotation(math.pi/2,4,'X') @ Matrix.Translation(meta['position'])
                             @ Quaternion((w,x,y,z)).to_matrix().to_4x4())

# Retain the painted lighting in the mesh. Give Cycles its own planar
# reflections and subtle ripples for editing and offline stills.
for mat in bpy.data.materials:
    user = next((o for o in scene.objects if o.type=='MESH' and o.active_material==mat),None)
    if not user:
        continue
    nt = mat.node_tree
    image = next((n.image for n in nt.nodes if n.type=='TEX_IMAGE'),None)
    nt.nodes.clear()
    link = nt.links.new
    def new(kind,x,y):
        node = nt.nodes.new('ShaderNode'+kind)
        node.location = (x,y)
        return node
    if image:
        source = new('TexImage',-830,260)
        source.image = image
    else:
        source = new('VertexColor',-830,260)
        source.layer_name = user.data.color_attributes[0].name
    emission = new('Emission',-400,260)
    link(source.outputs[0],emission.inputs[0])
    emission.inputs[1].default_value = mat.get('glow',1.)
    if mat.name=='foliage':
        # Match the light scattered through the far crowns in the web view.
        emission.inputs[1].default_value = 1.045
    surface = emission.outputs[0]
    if mat.name in ('poolGlow','lanternGlow','mountains','ribbon'):
        transparent = new('BsdfTransparent',-380,-50)
        mixer = new('MixShader',-60,125)
        if mat.name in ('mountains','ribbon'):
            mixer.inputs[0].default_value = .58 if mat.name=='mountains' else .83
        else:
            link(source.outputs['Alpha'],mixer.inputs[0])
        if mat.name=='lanternGlow':
            radiance = new('AddShader',-180,275)
            link(transparent.outputs[0],radiance.inputs[0])
            link(surface,radiance.inputs[1])
            surface = radiance.outputs[0]
        link(transparent.outputs[0],mixer.inputs[1])
        link(surface,mixer.inputs[2])
        surface = mixer.outputs[0]
    if mat.name in ('enamel','pond'):
        gloss = new('BsdfAnisotropic',-400,-50)
        gloss.inputs['Roughness'].default_value = .019 if mat.name=='enamel' else .082
        if mat.name=='pond':
            noise = new('TexNoise',-1070,-110)
            noise.inputs['Scale'].default_value = 121
            noise.inputs['Detail'].default_value = 2.3
            noise.inputs['Distortion'].default_value = .35
            bump = new('Bump',-725,-96)
            bump.inputs['Strength'].default_value = .183
            bump.inputs['Distance'].default_value = .018
            link(noise.outputs[0],bump.inputs['Height'])
            link(bump.outputs[0],gloss.inputs['Normal'])
        mixer = new('MixShader',-60,125)
        mixer.inputs[0].default_value = .24 if mat.name=='enamel' else .39
        link(surface,mixer.inputs[1])
        link(gloss.outputs[0],mixer.inputs[2])
        surface = mixer.outputs[0]
    link(surface,new('OutputMaterial',168,190).inputs[0])

for obj in scene.objects:
    if obj.type=='MESH':
        obj.visible_diffuse = False
        obj.visible_shadow = False
        obj.visible_glossy = obj.active_material.name not in ('petalRim','pollen','ripple')
for image in bpy.data.images:
    if image.type=='IMAGE' and not image.packed_file:
        image.pack()
comp = bpy.data.node_groups.new('灯芯光晕','CompositorNodeTree')
scene.compositing_node_group = comp
comp.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
layers = comp.nodes.new('CompositorNodeRLayers')
layers.location = (-360,0)
glare = comp.nodes.new('CompositorNodeGlare')
for key,value in [('Type','Fog Glow'),('Quality','High'),('Threshold',1.01),('Size',.42),('Strength',.43)]:
    glare.inputs[key].default_value = value
out = comp.nodes.new('NodeGroupOutput')
out.location = (310,0)
comp.links.new(layers.outputs['Image'],glare.inputs['Image'])
comp.links.new(glare.outputs['Image'],out.inputs['Image'])
bpy.ops.object.select_all(action='DESELECT')
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space = area.spaces.active
        space.clip_start,space.clip_end = .015,360
        space.region_3d.view_perspective = 'CAMERA'
        space.overlay.show_overlays = False
        space.shading.color_type = 'VERTEX'
        space.shading.light = 'FLAT'
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'blender/25.blend'),compress=True)
print('25 saved', len(scene.objects),'objects')
