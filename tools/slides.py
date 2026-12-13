"""Keep the painted, segmented tube slides in scene 5 crisp from every angle."""
import numpy as np


SIDES = 20  # Number of panels around each closed tube.


def _rings(points, panels):
    """Add a small rolled lip and recessed join between consecutive modules."""
    centers = points.mean(axis=1, keepdims=True)
    radial = points - centers
    lengths = np.linalg.norm(np.diff(centers[:, 0], axis=0), axis=1)
    radius = np.linalg.norm(radial[0, 0])
    joints = np.flatnonzero(np.any(panels[1:] != panels[:-1], axis=1)) + 1

    # Interpolate towards the actual neighbouring sections, including on
    # sharp bends. Restrict each lip to a fifth of the available span.
    width = np.minimum(radius * .07, .2 * np.minimum(lengths[joints-1], lengths[joints]))
    repeats = np.ones(len(points), np.int32)
    repeats[joints] = 5
    source = np.repeat(np.arange(len(points)), repeats)
    rings = points[source].copy()
    light = np.ones(len(rings), np.float32)
    middle = joints + np.arange(len(joints))*4 + 2
    for side in (-1, 1):
        span = lengths[joints-1] if side < 0 else lengths[joints]
        offset = (points[joints+side] - points[joints]) * (width/span)[:,None,None]
        rings[middle+side*2] += offset
        rings[middle+side] += .37*offset + .022*radial[joints]
        light[middle+side] = 1.08
    light[middle] = .68
    source[middle-2] -= 1
    source[middle-1] -= 1
    return rings, light, panels[source[:-1]]


class Slides:
    def __init__(self, materials, groups):
        self.batch = groups[(len(materials), -1, False, True)]
        materials.append(dict(color=[1,1,1], strength=1., alpha=1., unlit=True,
                              surface=True, cutout=False, glow=1.))

    def add(self, obj, matrix):
        mesh = obj.data
        if (len(mesh.materials) < 6 or len(mesh.vertices) != len(mesh.polygons) + SIDES
                or not all(m and m.name.startswith('水滑道 / ') for m in mesh.materials)):
            return False
        points = np.empty(len(mesh.vertices)*3, np.float32)
        mesh.vertices.foreach_get('co', points)
        mx = np.array(matrix, np.float32)
        points = points.reshape(-1,3) @ mx[:3,:3].T + mx[:3,3]
        panels = np.empty(len(mesh.polygons), np.int32)
        mesh.polygons.foreach_get('material_index', panels)
        rings, light, panels = _rings(points.reshape(-1,SIDES,3), panels.reshape(-1,SIDES))

        # Match the original directional emission ramp on outward normals.
        normal = rings - rings.mean(axis=1, keepdims=True)
        normal /= np.linalg.norm(normal, axis=2, keepdims=True)
        sun = np.array([-.42,-.28,.862], np.float32)
        cosine = normal @ sun
        brightness = .83 + .17*cosine
        palette = np.array([m.diffuse_color[:3] for m in mesh.materials], np.float32)

        # The sequence of paints around one cross-section describes a whole
        # module. Soften only the circumferential transition into its shadow.
        patterns, panel_id = np.unique(panels, axis=0, return_inverse=True)
        paint = np.sqrt(palette[patterns])
        paint = (paint + np.roll(paint, 1, axis=1))*.5
        paint = (2*paint + np.roll(paint, 1, axis=1) + np.roll(paint, -1, axis=1))*.25
        # Split positions at joints so colour never bleeds between modules.
        a = np.arange(panels.size, dtype=np.int32).reshape(panels.shape)
        b = np.roll(a, -1, axis=1)
        faces = np.stack((a, a+SIDES, b+SIDES, b), axis=2)
        keys, remap = np.unique(faces*len(patterns) + panel_id.reshape(-1,1,1), return_inverse=True)
        vertex, slot = np.divmod(keys, len(patterns))
        rgb = paint[slot, vertex % SIDES]**2 * brightness.ravel()[vertex,None]
        rgb += .04 * np.maximum(cosine.ravel()[vertex,None], 0.)**10
        rgb *= light[vertex//SIDES,None]
        color = np.rint(np.clip(rgb, 0., 1.)*65535).astype(np.uint16)
        tri = remap.reshape(-1,4)[:,[0,1,2,2,3,0]].reshape(-1,3).astype(np.uint32)
        xyz = rings.reshape(-1,3)[vertex][:,[0,2,1]].copy()
        xyz[:,2] *= -1
        self.batch.append((xyz, tri, None, color, None, None))
        return True
