"""The strand and shallow shelf in scene 12. Distances are in Blender metres."""

import bpy
import numpy as np


SIZE = 2048
# Keep most of the texture in the walkable strip. The distant rings continue
# beyond the sky sphere, so high camera positions cannot reveal a cut edge.
COAST_Y = [-176, -55, -29, -19, 2, 13, 39, 160]
Y_KEYS = [0, .055, .155, .31, .69, .845, .945, 1]
SAND_X = [-176, -23, -8, 7.8, 12.2, 1., 1.6]
SAND_KEYS = [0, .06, .18, .52, .68, .96, 1]
WATER_D = [-.55, .1, 1.55, 6., 14., 29., 61., 172.]
WATER_KEYS = [0, .05, .21, .44, .64, .80, .93, 1]


def _mix(a, b, t):
    return a + (b - a) * t


def _smooth(a, b, x):
    k = np.clip((x - a) / (b - a), 0., 1.)
    return k*k*(3. - 2.*k)


def _shore(y):
    return 20.8 + 1.09*np.sin(.26*y + .7) + .47*np.sin(.64*y - .4) + .15*np.cos(1.21*y)


def _coords(u, v, sea):
    y = np.interp(v, Y_KEYS, COAST_Y).astype('f')
    if sea:
        d = np.interp(u, WATER_KEYS, WATER_D).astype('f')
        x = d + _shore(y)
        z = np.full_like(x, -.45)
    else:
        # The last two knots are fractions of the local beach width. The
        # line x=12.2 is fixed so that all roots meet a level surface.
        x0 = np.interp(u, SAND_KEYS[:5], SAND_X[:5]).astype('f')
        t = np.interp(u, SAND_KEYS[4:], [0, *SAND_X[5:]]).astype('f')
        x = x0 + t*(_shore(y) - 12.2)
        z = -.105 - .345*t**1.35 + .012*np.sin(y*1.55 + x)*np.sin(t*np.pi)**2
    return x, np.broadcast_to(y, x.shape), z


def _field(rng, h, w):
    """Smooth random values at a given scale in UV space, no repeated tiles."""
    table = rng.standard_normal((h+1, w+1), dtype=np.float32)
    def indices(n):
        s = np.arange(SIZE, dtype='f')*(n/SIZE)
        i = s.astype(np.int32)
        f = s - i.astype('f')
        return i, f*f*(3 - 2*f)
    j, fy = indices(h)
    i, fx = indices(w)
    rows = _mix(table[j], table[j+1], fy[:, None])
    return _mix(rows[:, i], rows[:, i+1], fx)


def _sand(x, y, rng):
    broad = _field(rng, 34, 26)
    fine = _field(rng, 227, 162)
    wash = x - _shore(y) + .064*broad + .018*fine
    damp = .31*_smooth(-1.48, -1.04, wash) + .69*_smooth(-.94, -.45, wash)
    # Warm sand in sun, shifting to a darker, sky-tinted strip at low tide.
    grain = rng.standard_normal(x.shape, dtype=np.float32)
    flecks = 2.5*broad + 1.35*fine + 4.2*grain - 31.*_smooth(1.88, 2.44, -grain)
    flecks += 1.05*np.sin(x*27. + 4.*np.sin(y*1.3) + broad*1.6)
    wet = _smooth(-.42, .18, wash)
    # Contact shade at the terrace step and at the perimeter foundation.
    dx = np.maximum(np.maximum(-6.75 - x, x - 9.08), 0.)
    dy = np.maximum(np.maximum(-27.65 - y, y - .35), 0.)
    edge = np.hypot(dx, dy)
    occlusion = .46*np.exp(-edge*9.) + .09*np.exp(-edge*1.55)
    meadow = _smooth(9., 9.36, x+.04*fine)*_smooth(12.13, 11.52, x+.11*broad)
    meadow *= _smooth(8.14, 7.24, y)*_smooth(-31.24, -30.56, y)
    meadow *= 1 - _smooth(-10.58, -10.1, y)*_smooth(-7.44, -7.87, y)
    shade = np.clip(.2 + .06*fine + .055*broad, .065, .47)*meadow
    out = np.empty((*x.shape, 4), 'f')
    for k, (sun, low, water, grass) in enumerate(zip(
            (249, 234, 211), (205, 184, 171), (185, 204, 215), (104, 138, 79))):
        value = _mix(_mix(sun, low, damp), water, wet) + flecks*(1 - .56*damp)
        value = _mix(value, grass, shade*1.92)
        out[..., k] = value*(1 - occlusion*(1. - .09*k))
    return out


def _water(x, y, rng):
    d = x - _shore(y)
    drift = _field(rng, 47, 38)
    broken = _field(rng, 203, 255)
    grain = _field(rng, 610, 720)
    swell = .38*drift + .13*broken + .045*grain
    # Shoaling waves follow the curved coastline. The wavefronts flatten
    # farther out and overlap smaller wind ripples at an oblique angle.
    phase = (d + _smooth(.2, 11., d)*(_shore(y)-20.8)) + .26*swell
    crest = np.sin(phase*5.3 + .8*np.sin(y*1.21) + .45*drift)
    ripple = _field(rng, 109, 537) + .55*_field(rng, 194, 1056)
    ripple += .45*crest + .49*np.cos(phase*16.2 + 1.9*drift + .58*y)
    sheen = _smooth(1.43, 2.66, ripple + .18*grain)
    foam = _smooth(.38, .025, d + .21*swell + .04*grain)
    for pos, width, strength in ((.6, .092, .8), (1.85, .11, .5), (4.61, .12, .28)):
        gap = d - pos + .39*swell + .085*np.sin(3.*y + pos)
        foam += strength*np.exp(-(gap/width)**2)*_smooth(-1.1, 1.1, broken+.66*grain+.56*drift)
    foam = np.clip(foam, 0., 1.)
    depth = np.clip(d + .86*swell*_smooth(.1, 1.6, d), 0., None)
    far = _smooth(34., 130., d)
    wave = (8.9*ripple + 4.2*drift + 3.6*broken + 1.9*grain + 65.*sheen)*(1. - .88*far)
    surf = _smooth(.04, 1.5, depth)
    out = np.empty((*d.shape, 4), 'f')
    for k, (rim, aqua, blue, deep, haze, lace) in enumerate(zip(
            (182, 218, 222), (83, 196, 213), (49, 146, 199), (41, 111, 172),
            (77, 147, 194), (241, 250, 252))):
        base = _mix(rim, aqua, surf)
        base = _mix(base, blue, _smooth(.3, 6.9, depth))
        base = _mix(base, deep, _smooth(4., 21., depth))
        base = _mix(base, haze, far)
        out[..., k] = _mix(base + wave*(1. - .14*k), lace, foam)
    return out


def _paint(name, sea):
    s = (np.arange(SIZE, dtype='f')+.5) / SIZE
    x, y, _ = _coords(s[None, :], s[:, None], sea)
    rgba = (_water if sea else _sand)(x, y, np.random.default_rng(1204))
    rgba[..., 3] = 255.
    rgba = np.clip(rgba / 255., 0., 1.)
    image = bpy.data.images.new(name, width=SIZE, height=SIZE, alpha=False)
    image.colorspace_settings.name = 'sRGB'
    image.pixels.foreach_set(rgba.ravel())
    image.update()
    image.pack()
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    tex = nodes.new('ShaderNodeTexImage')
    tex.image = image
    tex.extension = 'EXTEND'
    tex.location = (-540, 0)
    emit = nodes.new('ShaderNodeEmission')
    emit.location = (-195, 0)
    dest = nodes.new('ShaderNodeOutputMaterial')
    mat.node_tree.links.new(tex.outputs['Color'], emit.inputs['Color'])
    mat.node_tree.links.new(emit.outputs[0], dest.inputs['Surface'])
    mat.cycles.emission_sampling = 'NONE'
    return mat


def _axis(keys, counts):
    return np.concatenate([np.linspace(a, b, n, endpoint=False)
                           for a, b, n in zip(keys, keys[1:], counts)] + [[1.]])


def build():
    collection = bpy.data.collections.new('12 · 海岸')
    bpy.context.scene.collection.children.link(collection)
    for sea, name in ((False, '12 · 沙地'), (True, '12 · 海面')):
        u = (_axis(WATER_KEYS, [2, 4, 6, 5, 3, 2, 2]) if sea
             else _axis(SAND_KEYS, [1, 1, 2, 1, 26, 3]))
        v = _axis(Y_KEYS, [35, 72, 54, 116, 54, 72, 35])
        x, y, z = _coords(u[None, :], v[:, None], sea)
        points = np.stack((x, y, z), axis=-1).reshape(-1, 3)
        n = len(u)
        cells = np.arange(len(points)).reshape(x.shape)[:-1, :-1].ravel()
        faces = cells[:, None] + np.array([0, 1, n+1, n])
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(points.tolist(), [], faces.tolist())
        uv = mesh.uv_layers.new()
        coords = np.stack(np.meshgrid(u, v), axis=-1).reshape(-1, 2)
        coords = .001 + .998*coords
        uv.data.foreach_set('uv', coords[faces.ravel()].astype('f').ravel())
        mesh.update()
        mesh.materials.append(_paint(name, sea))
        obj = bpy.data.objects.new(name, mesh)
        collection.objects.link(obj)
        obj.visible_diffuse = obj.visible_shadow = False
