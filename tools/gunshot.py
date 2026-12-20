"""27. Generate with blender -b -P tools/gunshot.py."""
import bpy
import json
import sys
import numpy as np
from math import pi
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from export_scenes import camera_meta

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = '27'
scene.render.engine = 'CYCLES'
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.world = bpy.data.worlds.new('Midnight')
scene.world.color = (.005,.001,.018)
rng = np.random.default_rng(27)
width, height = 2.3, 4.45
stations = [-10,-7,-4.6,-2.05,2.7,5.8,8.9,12,15.1,18.2]
start, end = -12, 25

def surface(name, verts, faces):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    mat = bpy.data.materials.new(name)
    data.materials.append(mat)
    mat.use_nodes = True
    return data, mat

def mesh(name, verts, faces, rgb, power=1):
    data, mat = surface(name, verts, faces)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputMaterial')
    color = nodes.new('ShaderNodeVertexColor')
    color.layer_name = 'Light'
    attr = data.color_attributes.new(name='Light',type='FLOAT_COLOR',domain='POINT')
    rgba = np.ones((len(verts),4),np.float32)
    rgba[:,:3] = (np.clip(rgb,0,255)/255.)**2.2
    attr.data.foreach_set('color',rgba.ravel())
    links.new(color.outputs[0],out.inputs[0])
    if power > 1:
        mat['glow'] = power

# Sample the concrete and spill lighting in surface coordinates.
def panel(name,a,b,c,cols,rows):
    u,v = np.meshgrid(np.linspace(0,1,cols),np.linspace(0,1,rows))
    p = np.array(a)+u[...,None]*b+v[...,None]*c
    x,y,z = p.transpose(2,0,1)
    dist = np.min([abs(y-.48*x-t) for t in stations],axis=0)
    grain = rng.normal(0,2,u.shape)
    for step in [3,9,26]:
        grid = rng.normal(0,1.8,(rows//step+2,cols//step+2))
        s,t = u*(cols-1)/step,v*(rows-1)/step
        i,j = s.astype(int),t.astype(int)
        grain += sum(grid[j+l,i+k]*(1-abs(s-i-k))*(1-abs(t-j-l))
                     for k in range(2) for l in range(2))
    edge = np.minimum(width-abs(x),height-z)
    wash = np.exp(-dist*2.4)+.46*np.exp(-dist*12)
    blue = np.exp(-abs(y-.48*x-2.7)*2)
    light = (np.stack([82+20*z,3+2*z,144+21*z],axis=2)+grain[...,None]
             +wash[...,None]*[72,10,58]+blue[...,None]*[-87,45,48])
    light *= ((1-.29*np.exp(-edge*5))*(1-.4*np.exp(-z*3))
              *np.clip(1-(y-5)*.041,.14,1))[...,None]
    ids = np.arange(rows*cols).reshape(rows,cols)[:-1,:-1].ravel()
    faces = ids[:,None]+[0,1,cols+1,cols]
    mesh(name, p.reshape(-1,3).tolist(), faces.tolist(), light.reshape(-1,3))

for side in (-1,1):
    panel('Wall '+str(side),(side*width,start,0),(0,end-start,0),(0,0,height),961,97)
panel('Vault',(-width,start,height),(0,end-start,0),(2*width,0,0),961,121)
for y in [start,end]:
    mesh('Terminus', [(-width,y,0),(width,y,0),(width,y,height),(-width,y,height)],
         [(0,1,2,3)],np.array([18,3,36]))

# A single opaque plane. Cycles traces the actual portals and the album
# attaches a reflection camera to this same surface.
_, floor = surface('StageFloor', [(-width,start,0),(width,start,0),(width,end,0),(-width,end,0)],
                   [(0,1,2,3)])
finish = floor.node_tree.nodes.get('Principled BSDF')
finish.inputs['Base Color'].default_value = (.055,.016,.092,1)
finish.inputs['Metallic'].default_value = 1
finish.inputs['Roughness'].default_value = .045
finish.inputs['Emission Color'].default_value = (.061,.0007,.14,1)
finish.inputs['Emission Strength'].default_value = 1

def portal(idx, y):
    verts, faces = [], []
    def strip(x0, x1, z0, z1, depth=.014, *, open_bottom=False):
        first = len(verts)
        verts.extend((x,y+.48*x+d,z) for d in (-depth,depth)
                     for x,z in [(x0,z0),(x1,z0),(x1,z1),(x0,z1)])
        for face in [(0,1,2,3),(4,7,6,5),(1,5,6,2),(2,6,7,3),(3,7,4,0)]:
            faces.append(tuple(first+i for i in face))
        if not open_bottom:
            faces.append(tuple(first+i for i in (0,4,5,1)))
    w, h = width-.006, height-.006
    strip(-w, -w+.028, .095, h-.028)
    strip(w-.028, w, .095, h-.028)
    strip(-w, w, h-.028, h)
    # Keep the open lower rim clear of the floor even at grazing angles.
    strip(-w, w, .0005, .006, depth=.055, open_bottom=True)
    col = np.array([100,228,255] if y==2.7 else [255,107,248])
    mesh('Portal '+str(idx), verts, faces, col, 2.95)

for idx, y in enumerate(stations):
    portal(idx, y)

cam = bpy.data.cameras.new('Default')
scene.camera = bpy.data.objects.new('Default',cam)
scene.collection.objects.link(scene.camera)
cam.lens = 25
scene.camera.location = (1.21,-5.05,1.13)
scene.camera.rotation_euler = (pi/2-.035,0,.205)
bpy.context.view_layer.update()
(ROOT/'models/27.json').write_text(json.dumps(dict(camera=camera_meta(scene)),indent=2)+'\n')
bpy.ops.export_scene.gltf(filepath=str(ROOT/'models/27.glb'),export_format='GLB',
    export_extras=True,export_normals=False,export_vertex_color='MATERIAL')

# The web viewer reads HDR strengths from glTF extras. For the gallery
# render apply them to the actual emitters before tracing the reflection.
for mat in bpy.data.materials:
    if 'glow' not in mat:
        continue
    tree = mat.node_tree
    out = next(node for node in tree.nodes if node.type == 'OUTPUT_MATERIAL')
    bulb = tree.nodes.new('ShaderNodeEmission')
    bulb.inputs['Strength'].default_value = mat['glow']
    tree.links.new(out.inputs[0].links[0].from_socket, bulb.inputs['Color'])
    tree.links.new(bulb.outputs[0], out.inputs[0])
tree = bpy.data.node_groups.new('Neon', 'CompositorNodeTree')
scene.compositing_node_group = tree
tree.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
layers = tree.nodes.new('CompositorNodeRLayers')
glare = tree.nodes.new('CompositorNodeGlare')
for name, value in [('Type','Fog Glow'), ('Quality','High'), ('Threshold',.55),
                    ('Size',.36), ('Strength',1.5), ('Saturation',1.2)]:
    glare.inputs[name].default_value = value
out = tree.nodes.new('NodeGroupOutput')
layers.location.x, out.location.x = -300, 300
tree.links.new(layers.outputs['Image'], glare.inputs['Image'])
tree.links.new(glare.outputs['Image'], out.inputs['Image'])
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'blender/27.blend'),compress=True)
