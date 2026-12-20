"""Import the procedural GLB as a self-contained Blender 5.3 source for the album."""
from pathlib import Path
import json
import math
import bpy

root = Path(__file__).resolve().parents[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(root/'models/22.glb'), import_pack_images=True)
scene = bpy.context.scene
scene.name = '22'
scene.render.engine = 'CYCLES'
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'Standard'
scene.cycles.samples = 16
scene.cycles.max_bounces = 3
scene.world = bpy.data.worlds.new('晴空')
scene.world.color = (.38,.54,.83)
for obj in scene.objects:
    if obj.type == 'MESH':
        obj.visible_shadow = False
        obj.visible_diffuse = False
        obj.visible_glossy = True
for mat in bpy.data.materials:
    if not mat.node_tree:
        continue
    tree = mat.node_tree
    image = next((n.image for n in tree.nodes if n.type=='TEX_IMAGE'),None)
    tree.nodes.clear()
    def node(kind,x,y):
        n=tree.nodes.new('ShaderNode'+kind)
        n.location=x,y
        return n
    attr=node('VertexColor',-740,130)
    attr.layer_name = next(obj.data.color_attributes[0].name for obj in scene.objects
                           if obj.type=='MESH' and obj.active_material==mat)
    color=attr.outputs[0]
    if image:
        tex=node('TexImage',-740,-125)
        tex.image=image
        tint=node('MixRGB',-400,120)
        tint.blend_type='MULTIPLY'
        tint.inputs[0].default_value=1
        tree.links.new(tex.outputs[0],tint.inputs[1])
        tree.links.new(color,tint.inputs[2])
        color=tint.outputs[0]
    source=node('Emission',-175,100)
    tree.links.new(color,source.inputs[0])
    if mat.name=='Solar glass':
        source.inputs['Strength'].default_value=2.55
    shader=source.outputs[0]
    if mat.name=='Glitter':
        source.inputs['Strength'].default_value=2.05
    if mat.name in ('Clear glass','Fountain spray','Wake'):
        clear=node('BsdfTransparent',-170,-80)
        mix=node('MixShader',100,100)
        if mat.name=='Fountain spray':
            tree.links.new(tex.outputs['Alpha'],mix.inputs[0])
        else:
            mix.inputs[0].default_value=.032 if mat.name=='Clear glass' else .39
        tree.links.new(clear.outputs[0],mix.inputs[1])
        tree.links.new(shader,mix.inputs[2])
        shader=mix.outputs[0]
    if mat.name=='Travertine':
        # The rough polished finish reflects real building geometry in Cycles.
        glossy=node('BsdfAnisotropic',-170,-170)
        glossy.inputs['Roughness'].default_value=.078
        glossy.inputs['Color'].default_value=(1,.85,.78,1)
        fresnel=node('Fresnel',-530,380)
        fresnel.inputs[0].default_value=1.49
        strength=node('Math',-205,380)
        strength.operation='MULTIPLY_ADD'
        strength.inputs[1].default_value=.23
        strength.inputs[2].default_value=.018
        tree.links.new(fresnel.outputs[0],strength.inputs[0])
        mix=node('MixShader',120,100)
        tree.links.new(strength.outputs[0],mix.inputs[0])
        tree.links.new(shader,mix.inputs[1])
        tree.links.new(glossy.outputs[0],mix.inputs[2])
        shader=mix.outputs[0]
    out=node('OutputMaterial',380,100)
    tree.links.new(shader,out.inputs[0])
    print(mat.name,attr.layer_name, image.name if image else '-')
for image in bpy.data.images:
    if image.source=='FILE' and image.has_data:
        if not image.packed_file:
            image.pack()
        image.filepath='//'+image.name
pose=json.loads((root/'models/22.json').read_text(encoding='utf8'))['camera']
cam=bpy.data.cameras.new('Default')
camera=bpy.data.objects.new('Default',cam)
scene.collection.objects.link(camera)
scene.camera=camera
cam.clip_start=.015
cam.clip_end=2500
cam.sensor_fit='HORIZONTAL'
cam.lens=cam.sensor_width*.5*9/16/math.tan(math.radians(pose['fov'])*.5)
camera.location=(0,0,pose['position'][1])
camera.rotation_euler=(math.pi/2,0,0)
comp=bpy.data.node_groups.new('幕墙高光','CompositorNodeTree')
scene.compositing_node_group=comp
comp.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
layers=comp.nodes.new('CompositorNodeRLayers')
layers.location=(-340,0)
glow=comp.nodes.new('CompositorNodeGlare')
for key,value in [('Type','Fog Glow'),('Quality','High'),('Threshold',.95),('Size',.39),('Strength',1.45)]:
    glow.inputs[key].default_value=value
output=comp.nodes.new('NodeGroupOutput')
output.location=(300,0)
comp.links.new(layers.outputs['Image'],glow.inputs['Image'])
comp.links.new(glow.outputs['Image'],output.inputs['Image'])
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.clip_end=2500
        space.clip_start=.015
        space.region_3d.view_perspective='CAMERA'
        space.overlay.show_overlays=False
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'blender/22.blend'),compress=True)
