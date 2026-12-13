"""Carry a local Blender light rig and unbaked Principled surfaces into the viewer."""
import math

import numpy as np
from mathutils import Vector

from surface import get


def _web(v):
    return [v[0], v[2], -v[1]]


def light_rig(scene, lamps, ambient):
    """The first emitter is the key used for the receiver's soft shadow field."""
    lights = []
    for name in lamps:
        source = scene.objects[name]
        lamp = source.data
        if lamp.type not in ('AREA', 'SUN', 'POINT') or source.hide_render:
            raise ValueError(f'Expected a visible area, sun or point light: {name}')
        axis = source.matrix_world.to_quaternion() @ Vector((0, 0, 1))
        if lamp.type == 'SUN':
            radius, power = math.tan(lamp.angle / 2), lamp.energy
        elif lamp.type == 'AREA':
            radius, power = lamp.size / 2, lamp.energy / math.pi
        else:
            radius, power = lamp.shadow_soft_size, lamp.energy / (4 * math.pi)
        lights.append(dict(position=_web(source.matrix_world.translation), axis=_web(axis),
                           type=lamp.type, radius=radius, flux=[c * power for c in lamp.color]))
    return dict(lights=lights, ambient=ambient)


def painted_part(obj, matrix, slots, materials, groups):
    """Batch by paint. Keep flat faces, split normals and curved bevels intact."""
    mesh = obj.data
    mat = obj.active_material
    if len(obj.material_slots) != 1:
        raise ValueError(f'Expected a single painted surface on {obj.name}')
    if mat.name not in slots:
        bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        inputs = bsdf.inputs
        ior = inputs['IOR'].default_value
        spec = inputs['Specular IOR Level'].default_value
        finish = dict(roughness=inputs['Roughness'].default_value,
                      metalness=inputs['Metallic'].default_value,
                      f0=2 * spec * ((ior - 1) / (ior + 1))**2)
        slots[mat.name] = len(materials)
        materials.append(dict(color=list(inputs['Base Color'].default_value[:3]),
                              strength=1., alpha=1., unlit=True, surface=False, relight=finish))

    mesh.calc_loop_triangles()
    vertices = get(mesh.loops, 'vertex_index', 1, np.int32).ravel()
    corners = get(mesh.corner_normals, 'vector', 3)
    keys = np.column_stack((vertices, np.rint(corners * 10000).astype(np.int32)))
    _, first, remap = np.unique(keys, axis=0, return_index=True, return_inverse=True)
    tri = remap.ravel()[get(mesh.loop_triangles, 'loops', 3, np.int32)]
    mx = np.array(matrix, np.float32)
    pos = get(mesh.vertices, 'co', 3)[vertices[first]] @ mx[:3, :3].T + mx[:3, 3]
    normal = corners[first] @ np.linalg.inv(mx[:3, :3])
    normal /= np.maximum(1e-8, np.linalg.norm(normal, axis=1, keepdims=True))
    pos, normal = pos[:, [0, 2, 1]], normal[:, [0, 2, 1]]
    pos[:, 2] *= -1
    normal[:, 2] *= -1
    groups[slots[mat.name], -1, False, False].append(
        (pos, tri.astype(np.uint32), None, None, None, None, normal))
