"""Scene 12. Keep the first three original mounting axes on the west wall."""
from math import pi, sin, cos, radians
from pathlib import Path

import bpy
from mathutils import Vector
import numpy as np


# Source pixel bounds, left and top inclusive. Each print has its own UV set.
# Do not distribute the three centres over the original four bays.
PICTURES = (
    ('嘉然', -15.12, 116, 406),
    ('贝拉', -13.11, 695, 985),
    ('乃琳', -11.20, 1248, 1538),
)


def prints():
    path = Path(__file__).resolve().parents[2] / 'scenes_todo' / '4重新训' / '图片.png'
    source = bpy.data.images.load(str(path), check_existing=False)
    try:
        width, height = source.size
        if (width, height) != (2560, 1439):
            raise ValueError('场景 12 的挂画需要原始尺寸 2560 × 1439 的参考图')
        pixels = np.empty(width * height * 4, dtype=np.float32)
        source.pixels.foreach_get(pixels)
        rows = pixels.reshape(height, width, 4)[height-648:height-274]
    finally:
        bpy.data.images.remove(source)

    # Keep the native pixel pitch. Correct only the broad band of light
    # that crosses from the window onto the lower half of the middle print.
    result = []
    for name, y, left, right in PICTURES:
        data = rows[:, left:right].copy()
        if name == '贝拉':
            u = np.arange(left, right)[None, :]
            v = np.arange(647, 273, -1)[:, None]
            soft = np.clip((v - 503 + (u - 950) * .098) / 18 + .5, 0., 1.)
            soft *= np.clip((u - 651 + (v - 559) * .75) / 19 + .5, 0., 1.)
            data[:, :, :3] *= 1 - soft[:, :, None] * [.13, .16, .09]
        image = bpy.data.images.new('12 · ' + name, width=data.shape[1], height=data.shape[0],
                                    alpha=False, float_buffer=False)
        image.colorspace_settings.name = 'sRGB'
        image.pixels.foreach_set(data.ravel())
        image.update()
        image.filepath_raw = '//12-' + name + '.png'
        image.file_format = 'PNG'
        image.pack()
        mat = bpy.data.materials.new('挂画 · ' + name)
        mat.use_nodes = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        nodes.clear()
        tex = nodes.new('ShaderNodeTexImage')
        tex.location = (-490, 0)
        tex.image = image
        tex.extension = 'EXTEND'
        emit = nodes.new('ShaderNodeEmission')
        emit.location = (-130, 0)
        emit.inputs['Strength'].default_value = .87
        output = nodes.new('ShaderNodeOutputMaterial')
        output.location = (110, 0)
        links.new(tex.outputs['Color'], emit.inputs['Color'])
        links.new(emit.outputs[0], output.inputs['Surface'])
        result.append((name, y, mat))
    return result


def material(name, rgb, metallic=0., glow=0.):
    mat = bpy.data.materials.new('挂画 · ' + name)
    mat.use_nodes = True
    mat.diffuse_color = (*rgb, 1.)
    shader = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value = (*rgb, 1.)
    shader.inputs['Metallic'].default_value = metallic
    shader.inputs['Roughness'].default_value = .32
    shader.inputs['Emission Color'].default_value = (*rgb, 1.)
    shader.inputs['Emission Strength'].default_value = glow
    return mat


def outline(r):
    # Parallel rounded rectangles with concentric corner radii.
    for quadrant, (cy, cz) in enumerate(((.462,.6095), (-.462,.6095),
                                         (-.462,-.6095), (.462,-.6095))):
        for i in range(13):
            a = (quadrant + i / 12) * pi / 2
            yield cy + r * cos(a), cz + r * sin(a)


def circle(r):
    for i in range(48):
        angle = i * pi / 24
        yield r * cos(angle), r * sin(angle)


def profile(group, name, centre, shape, sections, mats, faceset):
    vertices, faces, indices = [], [], []
    for row, (depth, radius) in enumerate(sections):
        vertices.extend((depth, y, z) if shape == outline else (y, -z, -depth)
                        for y, z in shape(radius))
        n = len(vertices) // (row + 1)
        if row == 0:
            faces.append(tuple(reversed(range(n))))
            indices.append(faceset[0])
            continue
        for i in range(n):
            k = (row-1)*n
            a, b = k+i, k+(i+1)%n
            faces.append((a,b,b+n,a+n))
            indices.append(faceset[row])
    faces.append(tuple(range(len(vertices)-n,len(vertices))))
    indices.append(faceset[-1])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    for m in mats:
        mesh.materials.append(m)
    for polygon, idx in zip(mesh.polygons, indices):
        polygon.material_index = idx
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    group.objects.link(obj)
    obj.location = centre


def artwork(group, name, y, mat):
    border = list(outline(.046))
    verts = [(0.,0.,0.)] + [(0.,u,v) for u,v in border]
    faces = [(0,1+i,1+(i+1)%len(border)) for i in range(len(border))]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    uv = mesh.uv_layers.new(name='UVMap')
    # A half-texel inset also protects the GLB sampler at the edges.
    for loop in mesh.loops:
        _,u,v = verts[loop.vertex_index]
        uv.data[loop.index].uv = (.5 + u / 1.019, .5 + v / 1.315)
    mesh.materials.append(mat)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (-6.455, y, 1.963)
    group.objects.link(obj)


def build():
    group = bpy.data.collections.new('12 · 挂画')
    bpy.context.scene.collection.children.link(group)
    inset = material('影缝', (.087,.081,.126), .20)
    edge = material('银灰铝合金', (.49,.52,.65), .31, .075)
    white = material('白瓷包边', (.87,.87,.96), .075, .38)
    lens = material('磨砂灯芯', (.95,.94,1.), .0, 1.65)
    for name, y, paint in prints():
        profile(group, name+' · 圆角框', (-6.51,y,1.963), outline,
                [(-.003,.031),(.009,.031),(.009,.064),(.015,.071),(.048,.073),
                 (.059,.072),(.063,.068),(.063,.052),(.060,.047),(.053,.045)],
                [inset,edge,white], [0,0,1,1,1,2,2,2,2,1,0])
        artwork(group, name+' · 画芯', y, paint)
        profile(group, name+' · 筒灯', (-5.84,y,3.306), circle,
                [(-.004,.077),(.008,.077),(.013,.073),(.013,.055),(.009,.048),(.007,.040)],
                [inset,edge,lens], [0,1,1,1,0,0,2])
        lamp = bpy.data.lights.new(name+' · 洗墙', 'SPOT')
        lamp.color = (.905,.952,1.)
        lamp.energy = 19.
        lamp.spot_size = radians(69)
        lamp.spot_blend = .67
        lamp.shadow_soft_size = .065
        obj = bpy.data.objects.new(lamp.name, lamp)
        group.objects.link(obj)
        obj.location = (-5.84,y,3.246)
        obj.rotation_euler = Vector((-.67,0.,-.91)).to_track_quat('-Z','Y').to_euler()
