"""Seamless sea-level sky for scene 12, generated in Blender with NumPy."""
from math import cos, pi, sin, tau

import numpy as np


# Give most of the map to the band visible through the doors. At either
# pole a solid cap continues the nearest constant-colour row.
LOW, HIGH = -.08, 1.25


def _noise(rng, width, height, step):
    """Smooth noise, closed horizontally at every octave."""
    count = width // step
    knots = rng.standard_normal((height // step + 2, count)).astype('f')

    def interpolate(samples, length, period):
        index = np.arange(length) // period
        t = (np.arange(length, dtype='f') % period) / period
        w = t*t*(3 - 2*t)
        return samples[:, index] * (1-w) + samples[:, (index+1) % samples.shape[1]] * w

    return interpolate(interpolate(knots, width, step).T, height, step).T


def _map():
    rng = np.random.default_rng(12076)
    width, height = 4096, 896
    az = (np.arange(width, dtype='f')[None, :] + .5) * tau / width - pi
    el = np.linspace(LOW, HIGH, height, dtype='f')[:, None]
    sky = np.empty((height, width, 3), dtype='f')
    glow = (.5 + .5*np.cos(az + .72)) ** 5 * np.exp(-np.abs(el)*4.2)
    glow *= np.clip((el + .046) / .046, 0, 1) * np.clip((1.2-el)*5, 0, 1)
    for i, stops in enumerate(((156, 92, 53, 35, 35), (212, 169, 122, 91, 91),
                               (239, 226, 203, 171, 171))):
        sky[..., i] = np.interp(el, (0, .13, .42, .92, HIGH), stops) + glow*(13, 10, 5)[i]

    # Combine distant, flat cloud banks with larger and nearer cumulus.
    # Each cell is the union of individually shaded billows above a shelf.
    def roughness():
        return sum(_noise(rng, width, height, step) * weight for step, weight in
                   ((32, .52), (16, .39), (8, .27), (4, .17), (2, .10), (1, .05)))

    warp_x, warp_y = roughness(), roughness()
    for count, base, size, opacity in ((56, .034, .044, .56), (24, .11, .096, .9),
                                       (16, .32, .124, .86), (11, .61, .10, .57)):
        for i in range(count):
            angle = tau * (i + rng.uniform(-.39, .39)) / count
            level = base * rng.uniform(.58, 1.38)
            radius = size * rng.uniform(.45, 1.34)
            if count == 24 and i in (0, 1, 23):
                angle, level, radius = {0: (.066, .106, .056), 1: (.408, .084, .127),
                                        23: (-.326, .082, .11)}[i]
            if count == 16 and i == 0:
                angle, level, radius = -.265, .345, .144
            centre = (angle + pi) * width / tau
            span = radius * width / tau * 2.6
            cols = np.arange(int(centre-span), int(centre+span))
            rows = slice(*np.searchsorted(el[:, 0], [level-radius*.8, level+radius*2]))
            patch = (rows, cols % width)
            x = ((cols[None, :].astype('f')+.5-centre)*tau/width)/radius + .133*warp_x[patch]
            y = (el[rows]-level)/radius + .102*warp_y[patch]
            field = .174 - np.hypot(x*.116, y)
            light = .43 + .87*y
            for j in range(24):
                dx = rng.uniform(-1.65, 1.65)
                scale = 1 - .41*abs(dx)
                dy = rng.uniform(.04, .89)*scale
                r = rng.uniform(.18, .57)*scale
                a, b = x - dx, y - dy
                lobe = r - np.hypot(a, b)
                sun = .56 + .3*dy + (.31*b - .14*a)/r
                light = np.where(lobe > field, sun, light)
                field = np.maximum(field, lobe)
            cover = np.clip(.56 + field * 9.2, 0, 1) * opacity * np.clip(el[rows]*91, 0, 1)
            lum = np.clip(light + .09*warp_x[patch] + .065*warp_y[patch], 0, 1)
            for k in range(3):
                channel = sky[..., k]
                white = (139, 176, 214)[k] + (116, 78, 41)[k]*lum
                channel[patch] += (white-channel[patch])*cover
    return np.clip(sky, 0, 255) / 255


def build():
    import bpy
    scene = bpy.context.scene
    name = '12 · 天穹'
    rgb = _map()
    h, w = rgb.shape[:2]
    image = bpy.data.images.new(name, width=w, height=h, alpha=False)
    pixels = np.ones((h, w, 4), dtype='f')
    # Byte-backed Blender images take display values, unlike float buffers.
    pixels[:, :, :3] = rgb
    image.pixels.foreach_set(pixels.ravel())
    image.update()
    image.file_format = 'PNG'
    image.filepath_raw = '//12-sky.png'
    image.pack()

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    tex = tree.nodes.new('ShaderNodeTexImage')
    tex.image = image
    tex.location = (-540, 0)
    emit = tree.nodes.new('ShaderNodeEmission')
    emit.location = (-200, 0)
    output = tree.nodes.new('ShaderNodeOutputMaterial')
    tree.links.new(tex.outputs['Color'], emit.inputs['Color'])
    tree.links.new(emit.outputs[0], output.inputs['Surface'])

    n, rings = 192, 96
    verts, faces, uv = [(0, -8, -155)], [], []
    for j in range(1, rings):
        el = pi * (j/rings - .5)
        for i in range(n):
            az = tau*i/n - pi
            verts.append((155*cos(el)*cos(az), -8+155*cos(el)*sin(az), 155*sin(el)))
    verts.append((0, -8, 155))

    def v(j):
        return min(.981, max(.019, (pi*(j/rings - .5)-LOW)/(HIGH-LOW)))

    # A shared column at the meridian carries separate U=0 and U=1 loops.
    for j in range(rings):
        for i in range(n):
            a, b = 1+(j-1)*n+i, 1+(j-1)*n+(i+1) % n
            row, texcoords = [], []
            if j:
                row.extend([b, a])
                texcoords.extend([((i+1)/n, v(j)), (i/n, v(j))])
            else:
                row.append(0)
                texcoords.append(((i+.5)/n, v(0)))
            if j+1 < rings:
                row.extend([a+n, b+n])
                texcoords.extend([(i/n, v(j+1)), ((i+1)/n, v(j+1))])
            else:
                row.append(len(verts)-1)
                texcoords.append(((i+.5)/n, v(rings)))
            faces.append(row)
            uv.extend(texcoords)

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    layer = mesh.uv_layers.new()
    layer.data.foreach_set('uv', np.asarray(uv, dtype='f').ravel())
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow = obj.visible_diffuse = obj.visible_volume_scatter = False
    scene.collection.objects.link(obj)
    return obj
