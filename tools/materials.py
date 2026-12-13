"""Read the scene collection's Blender shaders without modifying source data.

The browser has one colour, one optional texture and one lighting mode per
surface. For procedural shaders the artists' viewport swatches represent the
base colour better than an unconnected socket on a linked shader.
"""

import numpy as np


def _source(socket):
    return socket.links[0].from_node if socket is not None and socket.is_linked else None


def _constant(node, name, default):
    socket = node.inputs.get(name)
    return socket.default_value if socket and not socket.is_linked else default


def _texture(nodes):
    textures = [n for n in nodes if n.type == 'TEX_IMAGE' and n.image]
    if not textures:
        return None
    if len(textures) > 1:
        # Prefer the main painting to its vignette or secondary UV overlay.
        for tex in textures:
            if tex.image.name in ('Calcite.png', 'P_dance.png'):
                return tex
        # The night dome composites small clouds over a dark gradient.
        # Applying a single patch to the whole dome would obscure the sky.
        if any(t.image.name == 'cirrus.png' for t in textures):
            return None
    return textures[0]


def _tint(socket):
    """Collect constant colour filters in front of an image (e.g. stained glass)."""
    tint = [1.] * 3
    node = _source(socket)
    while node and node.type == 'MIX_RGB' and node.blend_type == 'MULTIPLY':
        factor, image, filter_color = node.inputs[:3]
        if not factor.is_linked and not filter_color.is_linked:
            tint = [a * (1 + factor.default_value * (b - 1))
                    for a, b in zip(tint, filter_color.default_value)]
        node = _source(image)
    return tint


def projected_uv(mat, world_xyz):
    """Return Blender-oriented UVs for world projections, else use mesh UVs."""
    if not mat or not mat.node_tree:
        return None
    tex = _texture(mat.node_tree.nodes)
    vector = _source(tex.inputs[0]) if tex else None
    if not vector:
        return None
    xyz = np.asarray(world_xyz, dtype=np.float32)
    if vector.type == 'COMBXYZ':
        # Classroom walls, bulletin boards and floor each project two world
        # axes, with independent affine transforms stored in Math nodes.
        components = []
        for socket in vector.inputs[:2]:
            op = _source(socket)
            if not op or op.type != 'MATH' or op.operation != 'MULTIPLY_ADD':
                return None
            source = _source(op.inputs[0])
            if not source or source.type != 'SEPXYZ':
                return None
            axis = 'XYZ'.index(op.inputs[0].links[0].from_socket.name)
            components.append(xyz[..., axis] * op.inputs[1].default_value + op.inputs[2].default_value)
        return np.stack(components, axis=-1)
    if vector.type == 'VECT_MATH' and vector.operation == 'MULTIPLY_ADD':
        source = _source(vector.inputs[0])
        if source and source.type == 'NEW_GEOMETRY':
            scale, offset = [np.array(s.default_value[:2], dtype=np.float32)
                             for s in vector.inputs[1:3]]
            return xyz[..., :2] * scale + offset
    if tex.image.name == 'grass3.png':
        # Preserve grass scale without the procedural noise displacement.
        return xyz[..., :2] * .66
    return None


def _opacity(surface):
    if not surface or surface.type in ('BSDF_TRANSPARENT', 'PRINCIPLED_VOLUME'):
        return 0.0
    if surface.type == 'BSDF_PRINCIPLED':
        transmission = _constant(surface, 'Transmission Weight', 0.)
        return _constant(surface, 'Alpha', 1.) * (1. - .88 * transmission)
    if surface.type == 'MIX_SHADER':
        factor, first, second = surface.inputs[:3]
        a, b = _opacity(_source(first)), _opacity(_source(second))
        if not factor.is_linked:
            return a + factor.default_value * (b - a)
        if _source(factor).type == 'LAYER_WEIGHT':
            return .12
        return max(a, b)
    if surface.type == 'ADD_SHADER':
        children = [_source(s) for s in surface.inputs]
        if any(n and n.type == 'BSDF_TRANSPARENT' for n in children):
            return .5
    return 1.


def _ramp_colors(ramp, values):
    # Interpolate Blender's actual ramp, including non-linear interpolation.
    lut = np.array([ramp.evaluate(i / 512.)[:3] for i in range(513)], dtype=np.float32)
    return lut[np.rint(np.clip(values, 0., 1.) * 512.).astype(np.int32)]


def _paint_kind(name):
    if '花底 · 重瓣' in name:
        return 'sakura'
    if name.startswith('夜窗 '):
        return 'window'
    if name.startswith(('方砖  / ', '缘石  / ', '车道  / ')):
        return 'paving'
    if any(pattern in name for pattern in ('柠檬苏打', '草莓牛乳', '樱桃格', '柠檬格', '白底波点')):
        return 'cloth'
    return None


def procedural_colors(mat, mesh):
    """Return linear RGB per mesh point for the collection's procedural paints."""
    if not mat or not mat.node_tree or not mesh.vertices:
        return None
    kind = _paint_kind(mat.name)
    if not kind:
        return None
    nodes = mat.node_tree.nodes
    ramps = [n.color_ramp for n in nodes if n.type == 'VALTORGB']
    if not ramps:
        return None
    count = len(mesh.vertices)
    if kind == 'sakura':
        # The pond blossoms use a FLOAT point attribute instead of RGB.
        # The procedural noise is centred at .5 and the branch height and
        # distance terms add a small amount to the petal brightness.
        layer = mesh.attributes.get('sakura')
        if not layer or layer.domain != 'POINT' or layer.data_type != 'FLOAT':
            return None
        factor = np.empty(count, np.float32)
        layer.data.foreach_get('value', factor)
        return _ramp_colors(ramps[-1], factor * .68 + .16)
    if kind in ('window', 'paving'):
        xyz = np.empty(3 * count, np.float32)
        mesh.vertices.foreach_get('co', xyz)
        x, y, z = xyz.reshape(count, 3).T
        if kind == 'window':
            factor = (z - z.min()) / max(np.ptp(z), 1e-6)
        else:
            # Slowly varying patches of blue glaze, shared across tile joints.
            factor = .49 + .06 * np.sin(2.1 * x + np.sin(4. * y)) * np.cos(2.8 * y)
        return _ramp_colors(ramps[0], factor)
    if not mesh.uv_layers.active:
        return None
    indices = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get('vertex_index', indices)
    corners = np.empty(2 * len(indices), np.float32)
    mesh.uv_layers.active.data.foreach_get('uv', corners)
    uv = np.zeros((count, 2), np.float32)
    uv[indices] = corners.reshape(-1, 2)
    if '白底波点' in mat.name:
        x, y = uv.T
        c, s = np.cos(.3), np.sin(.3)
        factor = np.hypot(((x * c - y * s) * 33.) % 1. - .5, ((x * s + y * c) * 33.) % 1. - .5)
    else:
        waves = [n for n in nodes if n.type == 'MATH' and n.operation in ('MULTIPLY', 'MULTIPLY_ADD')]
        if len(waves) < 2:
            return None
        factor = np.zeros(count, np.float32)
        for axis, wave in enumerate(waves[:2]):
            phase = uv[:, axis] * wave.inputs[1].default_value
            if wave.operation == 'MULTIPLY_ADD':
                value = np.sin(phase + wave.inputs[2].default_value)
            else:
                value = np.cos(phase)
            factor += .5 * np.clip(.5 + value / .08, 0., 1.)
    return _ramp_colors(ramps[0], factor)


def star_cores(mesh, points, colors):
    """Shrink the moon scene's additive light volumes into small luminous cores.

    Each star in this mesh consists of 12 consecutive icosahedron vertices.
    Its painted radial vector is measured in Gaussian standard deviations.
    Keep that physical scale and the existing topology for free-flight shots.
    """
    layer = mesh.attributes.get('星核半径向量')
    if not layer or layer.domain != 'POINT' or len(points) % 12 or not len(points):
        return points, colors
    vectors = np.empty(points.size, np.float32)
    layer.data.foreach_get('vector', vectors)
    radii = np.linalg.norm(vectors.reshape(-1, 12, 3), axis=2).mean(axis=1)
    shell = points.reshape(-1, 12, 3)
    center = shell.mean(axis=1, keepdims=True)
    # The large cyan star already has an intense HDR core. Limit its size
    # and keep the dim dust slightly wider to survive subpixel sampling.
    scale = np.where(radii < 18., .4, np.where(radii > 24., .75, 1.35))
    cores = center + (shell - center) * (scale / np.maximum(radii, 1.))[:, None, None]
    if colors is not None:
        # Preserve hue before the exporter quantizes RGB into normalized bytes.
        colors = colors / np.maximum(colors.max(axis=1, keepdims=True), 1.)
    return cores.reshape(points.shape).astype(np.float32), colors


def _object_tint(nodes):
    # Use the Color output only. Other Object Info outputs (e.g. Random)
    # are independent of the per-instance RGB value.
    for n in nodes:
        if n.type != 'OBJECT_INFO':
            continue
        for link in n.outputs['Color'].links:
            op = link.to_node
            if ((op.type == 'VECT_MATH' and op.operation == 'MULTIPLY')
                    or (op.type in ('MIX_RGB', 'MIX') and op.blend_type == 'MULTIPLY')):
                return True
    return False


def _glow(result):
    """HDR multiplier for bright emitters after the LDR base colour is clamped."""
    name = result['name']
    if result['alpha'] < .95 or any(word in name for word in (
            '天穹', '夜空', '天球', '星云', '晴空', '云层', '落日', '天空', '天幕', '叶影', '反光')):
        return 1.
    # Some original stage lights and floodlight covers have their HDR
    # intensity stored in a vertex channel or a separate AOV pass.
    if name.startswith('灯罩 / ') and ('菱形' in name or '短灯' in name):
        return 2.4
    if name.startswith('霓虹 / '):
        return 3.5
    if '透光罩  |  暖白' in name:
        return 2.2
    if name.startswith('琥珀雾面球罩'):
        return 1.35
    if '径向柔光' in name:
        return 3.6 if '蓝色主星' in name else 2.6 if '星芒' in name else 1.9
    if result['image'] or result['vertex'] or not result['unlit']:
        return 1.
    peak = max(result['color']) * result['strength']
    if peak <= 1.1:
        return 1.
    # Roll off very bright bulbs, retaining separation from ordinary
    # emissive paints and keeping the highest source below 5x white.
    return min(4.8, 1. + .85 * (peak - 1.) ** .7)


def describe(mat):
    """Approximate a material in linear RGB. Vertex colour replaces the swatch."""
    result = dict(color=[.8] * 3, image=None, alpha=1., cutout=False,
                  unlit=False, vertex=False, uv='', strength=1.,
                  name=mat.name if mat else '', objectTint=False, glow=1.)
    if not mat:
        return result
    result.update(color=list(mat.diffuse_color[:3]), alpha=mat.diffuse_color[3])
    if not mat.node_tree:
        return result
    nodes = mat.node_tree.nodes
    output = next((n for n in nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None)
    if not output:
        return result
    surface = _source(output.inputs['Surface'])
    result['alpha'] = _opacity(surface)
    if not surface or result['alpha'] <= 0:
        return result
    result['vertex'] = bool(_paint_kind(mat.name)) or any(
        n.type == 'VERTEX_COLOR' or (n.type == 'ATTRIBUTE' and
            n.attribute_name in ('光泽', '星色', 'Lumen', 'Wash', 'Dusk', 'DeepButtons', 'sakura'))
        for n in nodes)
    result['objectTint'] = result['vertex'] and _object_tint(nodes)

    tex = _texture(nodes)
    if tex:
        src = _source(tex.inputs[0])
        result.update(image=tex.image, color=[1.] * 3,
                      uv=src.uv_map if src and src.type == 'UVMAP' else '')
        # Some projected rock paintings use alpha to blend two opaque
        # materials. Only treat alpha as a hole where transparency is wired.
        result['cutout'] = any(
            link.to_node.type in ('BSDF_PRINCIPLED', 'MIX_SHADER')
            for link in tex.outputs['Alpha'].links)
    emission = next((n for n in nodes if n.type == 'EMISSION'), None)
    if surface.type == 'BSDF_PRINCIPLED':
        base = _constant(surface, 'Base Color', None)
        glow = _constant(surface, 'Emission Color', None)
        power = _constant(surface, 'Emission Strength', 0.)
        if not tex and not result['vertex']:
            if glow is not None and power > 0 and max(glow[:3]) * power > max(result['color']) * .85:
                result.update(color=list(glow[:3]), strength=power, unlit=True)
            elif (base is not None and power == 0 and not surface.inputs['Emission Strength'].is_linked
                  and any(abs(v - .8) > 1e-5 for v in base[:3])):
                # An untouched grey Principled input on the cherry branches
                # coexists with a deliberately painted viewport swatch.
                result['color'] = list(base[:3])
        elif tex:
            if power >= .65:
                result.update(unlit=True, strength=max(1., power),
                              color=_tint(surface.inputs['Emission Color']))
            else:
                result['color'] = _tint(surface.inputs['Base Color'])
    elif emission:
        if surface.type == 'EMISSION':
            emission = surface
        color = _constant(emission, 'Color', None)
        if color is not None and not tex and not result['vertex']:
            result['color'] = list(color[:3])
        strength = _constant(emission, 'Strength', 1.)
        # Directional light, AO and toon ramps drive many of these emission
        # shaders. Keep real-time shading for them to recover surface relief.
        procedural = emission.inputs['Strength'].is_linked or any(
            n.type in ('GROUP', 'VECT_TRANSFORM') for n in nodes)
        result.update(strength=strength, unlit=(
            (surface.type == 'EMISSION' and not procedural)
            or bool(tex) or strength > 1.1 or surface.type == 'ADD_SHADER'))

    if '冰晶凝结' in mat.name:
        # Most of the window is clear. Its procedural frosted edge only
        # covers a thin band along the bottom.
        result.update(alpha=.03, color=[.09, .08, .14])
    elif mat.name.startswith('琥珀雾面球罩'):
        # Baking the incoming-ray Fresnel term along the normal turns the
        # entire shell white. Retain the amber glass and shade it at runtime.
        result.update(color=[.92, .57, .155], unlit=False)
    elif '炽斑' in mat.name:
        # Bloom around the actual lava emitters replaces these large shells.
        result.update(alpha=0., unlit=True)
    elif '径向柔光' in mat.name:
        # The small mesh produced by star_cores carries the star colour.
        # Screen-space bloom provides the outward falloff.
        result.update(alpha=1., unlit=True)
    result['glow'] = _glow(result)
    return result
