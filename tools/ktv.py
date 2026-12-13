"""Recreate the walkable set in scene 21 from measurements of the local KTV video.

Run node tools/ktv_screen.mjs first, then Blender 5.3 in background mode
with -P tools/ktv.py. All dimensions are metres. Surface colours live in
mesh attributes or packed UV maps. No reference frame is part of the set.
"""
from math import cos, sin, pi, exp, atan, sqrt, tau
from pathlib import Path
from random import Random

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
rng = Random(27)
noise = np.random.default_rng(80)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = '21'
scene.render.engine = 'CYCLES'
scene.cycles.samples = 16
scene.cycles.max_bounces = 1
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'Standard'
scene.world = bpy.data.worlds.new('夜场')
scene.world.color = (.003, .0035, .009)


def collection(name):
    global group
    group = bpy.data.collections.new(name)
    scene.collection.children.link(group)


def link(name, data):
    ob = bpy.data.objects.new(name, data)
    group.objects.link(ob)
    return ob


def srgb(value):
    a = np.clip(np.asarray(value, np.float32) / 255, 0, 1)
    return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)


def paint(name, color=None, gain=1., image=None):
    mat = bpy.data.materials.new(name)
    mat['stagePaint'] = True
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    out = tree.nodes.new('ShaderNodeOutputMaterial')
    out.location = (340, 0)
    light = tree.nodes.new('ShaderNodeEmission')
    light.inputs['Strength'].default_value = gain
    tree.links.new(light.outputs[0], out.inputs['Surface'])
    if image:
        tex = tree.nodes.new('ShaderNodeTexImage')
        tex.image = image
        tex.location = (-320, 0)
        tree.links.new(tex.outputs['Color'], light.inputs['Color'])
    elif color is None:
        attr = tree.nodes.new('ShaderNodeVertexColor')
        attr.layer_name = 'Lumen'
        attr.location = (-310, 0)
        tree.links.new(attr.outputs['Color'], light.inputs['Color'])
    else:
        mat.diffuse_color = (*srgb(color), 1.)
        light.inputs['Color'].default_value = mat.diffuse_color
    return mat


def packed(name, rgb):
    h, w, _ = rgb.shape
    image = bpy.data.images.new(name, width=w, height=h, alpha=False)
    rgba = np.ones((h, w, 4), np.float32)
    rgba[:, :, :3] = np.clip(rgb / 255., 0., 1.)
    image.pixels.foreach_set(rgba.ravel())
    image.update()
    image.pack()
    return paint(name, image=image)


satin = paint('漆面 · 光照')
neon = paint('霓虹 · 渐变灯管', gain=2.95)
gold = paint('星星灯 · 蜂蜜黄', gain=1.69)
ice = paint('冷白灯罩', (249, 247, 255), 1.4)
blue = paint('音箱 · 青色光环', (12, 169, 255), 2.45)
uv_blue = paint('侧墙 · 信号蓝', (25, 102, 255), 2.7)
slot = paint('舞台收边 · 暗槽', (12, 14, 24))
lip = paint('舞台收边 · 内倒角', (47, 51, 74))


def mesh(name, points, faces, mat, colors=None, uv=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(points, [], faces)
    data.materials.append(mat)
    if colors is not None:
        attr = data.color_attributes.new(name='Lumen', type='FLOAT_COLOR', domain='POINT')
        values = np.ones((len(points), 4), np.float32)
        values[:, :3] = srgb(colors)
        attr.data.foreach_set('color', values.ravel())
    if uv is not None:
        layer = data.uv_layers.new(name='Surface')
        ids = np.empty(len(data.loops), np.int32)
        data.loops.foreach_get('vertex_index', ids)
        layer.data.foreach_set('uv', np.asarray(uv, np.float32)[ids].ravel())
    data.update()
    return link(name, data)


def panel(name, corners, mat):
    return mesh(name, corners, [(0, 1, 2, 3)], mat, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


def box(name, at, size, color, bevel=0., rot=(0., 0., 0.)):
    points = [(x * size[0]/2, y * size[1]/2, z * size[2]/2)
              for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)]
    faces = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4),
             (2, 6, 7, 3), (1, 3, 7, 5), (0, 4, 6, 2)]
    colors = [np.array(color) * (.71 + .055 * i) for i in range(8)]
    ob = mesh(name, points, faces, satin, colors)
    ob.location, ob.rotation_euler = at, rot
    if bevel:
        mod = ob.modifiers.new('收边', 'BEVEL')
        mod.segments = 3
        mod.width = bevel
    return ob


def strip(name, path, radius, mat, tint=None, sides=12):
    points, faces, colors = [], [], []
    path = [Vector(p) for p in path]
    axis = None
    for i, p in enumerate(path):
        t = (path[min(len(path)-1, i+1)] - path[max(0, i-1)]).normalized()
        if axis is None:
            axis = Vector((0, 0, 1)) if abs(t.z) < .94 else Vector((0, -1, 0))
        v = t.cross(axis).normalized()
        axis = v.cross(t).normalized()
        for j in range(sides):
            a = j * tau / sides
            norm = axis*cos(a) + v*sin(a)
            points.append(p + norm*radius)
            if tint:
                colors.append(tint(p, norm, i/(len(path)-1)))
            if i:
                k = i*sides+j
                m = i*sides+(j+1)%sides
                faces.append((k-sides, m-sides, m, k))
    faces.extend([tuple(reversed(range(sides))), tuple(range(len(points)-sides, len(points)))])
    return mesh(name, points, faces, mat, colors if tint else None)


def sample(n, fn):
    return [fn(i/n) for i in range(n+1)]


def neon_mix(k):
    return (245 - 234*k, 5 + 211*k, 255 - 10*(1-k))


def stripe(p, n, t):
    return neon_mix(.5 + .5*cos(3*pi*(t-.5)))


def wall_y(x):
    return 4.65 + .465 * (1 - (x/4.35)**2)


# Curved rear video wall, 12:53, with tiny elongated points under the spill
# from the frame. Local coordinates keep every point fixed to the panel.
def backdrop():
    w, h = 3072, 1280
    x = np.linspace(-5.98, 5.98, w, dtype=np.float32)[None, :]
    z = np.linspace(0, 4.55, h, dtype=np.float32)[:, None]
    top = np.abs(z - 3.83)
    edge = np.abs(np.abs(x) - 4.35)
    sky = np.zeros((h, w, 3), np.float32)
    sky[:] = (9, 9, 15)
    def spill(amount, color):
        for i, c in enumerate(color):
            sky[:, :, i] += amount * c
    spill(np.exp(-.45*top**2 - .042*x*x), (6, 9, 26))
    spill(np.exp(-top*.94 - .18*x*x), (4, 38, 63))
    spill(np.exp(-top*1.55 - .14*(abs(x)-3.9)**2), (60, 0, 74))
    spill(np.exp(-.82*edge) * (.25 + .75*z/4.55), (60, 5, 77))
    spill(np.exp(-2.1*edge - .74*(z-.9)**2), (1, 34, 73))
    for xc, power in [(-4.28, 1), (4.3, .75)]:
        spill(power*np.exp(-.79*(x-xc)**2 - .8*(z-.3)**2), (49, 37, 18))
    for i in range(910):
        u, v = rng.randrange(12, w-12), rng.randrange(12, h-12)
        scale = rng.random()**3
        a, b = np.ogrid[-10:11, -10:11]
        radial = ((a/1.65)**2+b*b)/(1.+scale*1.4)
        star = np.exp(-radial) + scale*.16*np.exp(-radial*.10)
        sky[v-10:v+11, u-10:u+11] += star[:, :, None]*(.15+.8*scale)*[134, 167, 198]
    mat = packed('星幕 · 弧面点阵', sky)
    columns = 120
    points, faces, uv = [], [], []
    for i in range(columns+1):
        x = (i/columns-.5) * 11.96
        for j in (0, 1):
            points.append((x, wall_y(x)+.07, 4.55*j))
            uv.append((i/columns, j))
        if i:
            k = i*2
            faces.append((k-2, k, k+1, k-1))
    mesh('弧形星幕', points, faces, mat, uv=uv)
    strip('门楣 · 霓虹弧', sample(220, lambda t: ((t-.5)*8.7, wall_y((t-.5)*8.7), 3.83)),
          .019, neon, lambda p, n, t: neon_mix(.5-.5*cos(t*tau)))
    for side in (-1, 1):
        x = 4.35*side
        strip('霓虹立柱', sample(104, lambda t: (x, 4.65, .023+3.812*t)),
              .026, neon, lambda p, n, t: neon_mix(.5+.5*cos(t*pi)))
        strip('吊杆', [(x, 4.65, 3.83), (x, 4.65, 4.39)], .013, neon, lambda *a: (213, 62, 249))
        box('立柱脚座', (x, 4.65, .022), (.117, .115, .044), (80, 137, 193), .012)


# Centre position, outer radius and thickness. The two banks differ in
# both their number of lamps and spacing at their bases.
stars = [(-4.12, 4.08, .474, .16), (-4.54, 3.54, .191, .087),
         (-3.52, 4.17, .113, .062), (3.93, 4.49, .185, .087),
         (3.96, 4.12, .108, .057), (4.47, 4.26, .20, .093),
         (4.78, 3.48, .117, .060)]


def lamp(x, y, r, depth):
    # Round the five tips and five inside corners with quadratic fillets.
    outline = [Vector((sin(i*pi/5), cos(i*pi/5))) * (.57 if i%2 else 1) for i in range(10)]
    profile = []
    for i, p in enumerate(outline):
        k = .17 if i%2 else .23
        a = p.lerp(outline[i-1], k)
        b = p.lerp(outline[(i+1)%10], k)
        profile += sample(7, lambda t: a*(1-t)**2 + p*2*t*(1-t) + b*t*t)
    height = -min(v.y for v in profile)*r+.003
    rings = [(.22, .60, (255, 241, 171)), (.72, .56, (255, 226, 125)),
             (.91, .49, (255, 206, 69)), (.98, .34, (247, 176, 31)),
             (1., .18, (237, 143, 26)), (1., 0., (183, 95, 20))]
    rows = rings + [(a, -b, c) for a, b, c in reversed(rings[:-1])]
    points, faces, colors = [], [], []
    count = len(profile)
    for i, (scale, offset, color) in enumerate(rows):
        for j, v in enumerate(profile):
            points.append((v.x*r*scale, offset*depth, v.y*r*scale))
            colors.append(np.array(color)*(1+.044*v.y*scale))
            if i:
                k, m = i*count+j, i*count+(j+1)%count
                faces.append((k-count, m-count, m, k))
    for i in (0, len(rows)-1):
        center = len(points)
        points.append((0., rows[i][1]*depth, 0.))
        colors.append((255, 238, 168))
        for j in range(count):
            face = (center, i*count+j, i*count+(j+1)%count)
            faces.append(face if i == 0 else face[::-1])
    ob = mesh('落地星灯 · 磨砂灯罩', points, faces, gold, colors)
    ob.location = x, y, height
    ob.rotation_euler.z = -.22 if x < 0 else .22


def stone():
    # Concrete and the broad, overlapping pools of overhead light, in metres.
    w, h = 2560, 3584
    x = np.linspace(-6, 6, w, dtype=np.float32)[None, :]
    y = np.linspace(-11, 5.5, h, dtype=np.float32)[:, None]
    rough = np.zeros((h, w), np.float32)
    for n, strength in [(17, 2.9), (44, 3.3), (110, 3.9), (235, 3.5), (600, 2.9), (1340, 2.)]:
        def coords(dim, count):
            pos = np.arange(dim, dtype=np.float32) * (count / dim)
            frac = pos % 1
            return pos.astype(np.int32), frac * frac * (3. - 2.*frac)
        grid = noise.standard_normal((int(n*1.4)+2, n+1), dtype=np.float32)
        i, t = coords(w, n)
        j, s = coords(h, int(n*1.4))
        blend = grid[:, i] * (1-t) + grid[:, i+1] * t
        rough += strength * (blend[j] * (1-s[:, None]) + blend[j+1] * s[:, None])
    rough += noise.normal(0, 1.65, (h, w)).astype(np.float32)
    center = np.exp(-.033*x*x-.058*(y+1.32)**2)
    light = np.exp(-.22*x*x-.46*(y-.27)**2)
    rgb = np.zeros((h, w, 3), np.float32)
    for i, floor in enumerate([15, 17, 28]):
        rgb[:, :, i] = (floor + (.22+center*.76)*rough + center*(40+6*i)
                        + light*(11+2*i) + (3+i*5)*np.exp(-.2*(np.abs(x)-5)**2))
    for px, py, r, _ in stars:
        dist = (x-px)**2+(y-py)**2
        energy = 68*np.exp(-dist/(r*1.8)**2)+35*np.exp(-dist/(r*4.)**2)
        for i, amount in enumerate([1., .7, .29]):
            rgb[:, :, i] += energy*amount
            rgb[:, :, i] -= 47*np.exp(-((x-px)/(.85*r))**2-((y-py)/(.28*r))**2)
    mat = packed('水泥地 · 冷光与暖光', rgb)
    panel('演出区 · 细石地面', [(-6, -11, 0), (6, -11, 0), (6, 5.5, 0), (-6, 5.5, 0)], mat)
    box('地基', (0, -2.75, -.111), (12, 16.5, .22), (21, 22, 31))


def stage():
    stone()
    cy = -2.57
    def line(name, r, a, b, width, mat, segments=120):
        verts, faces = [], []
        for i in range(segments+1):
            t = a+(b-a)*i/segments
            for d in (r-width/2, r+width/2):
                verts.append((d*sin(t), cy+d*cos(t), .0016))
            k = 2*i
            if i:
                faces.append((k-2, k, k+1, k-1))
        mesh(name, verts, faces, mat)
    for radius in (1.48, 2.69):
        line('环形嵌缝', radius, 0, tau, .046, slot, 384)
        line('金属倒边', radius+.03, 0, tau, .014, lip, 384)
    for i in range(8):
        t = i*tau/8 + .19
        line('扇形板 · 弧边', 2.59, t+.04, t+.62, .007, lip, 46)
        angle = t+.04
        strip('扇形板 · 拼缝', [(r*sin(angle), cy+r*cos(angle), .001) for r in (1.54, 2.59)],
              .0047, lip, sides=6)
    strip('检修板', [(.90, .18, .001), (.90, .35, .001), (.23, .35, .001), (.23, .18, .001)],
          .006, lip, sides=6)


def oval(name, at, size, mat, tint=None, count=24, rows=16, pear=0.):
    verts, faces, colors = [], [], []
    for i in range(rows+1):
        a = pi*(i/rows-.5)
        scale = 1+pear*sin(a)
        for j in range(count):
            b = j*tau/count
            unit = Vector((cos(b)*cos(a), sin(b)*cos(a), sin(a)))
            verts.append((size[0]*unit.x*scale, size[1]*unit.y*scale, size[2]*unit.z))
            if tint:
                colors.append(tint(unit))
            if i:
                m = count*i+(j+1)%count
                k = count*i+j
                faces.append((k-count, m-count, m, k))
    ob = mesh(name, verts, faces, mat, colors if tint else None)
    ob.location = at
    return ob


def speaker(side):
    # Corner speakers have two independent recessed drivers per enclosure.
    a = -side * .94
    def local(x, y, z):
        return (side*5.52 + cos(a)*x - sin(a)*y, 3.11 + sin(a)*x + cos(a)*y, z)
    box('音箱 · 吊挂箱体', local(0, 0, 2.27), (1.19, .68, 2.84),
        (23, 23, 57), .066, (0, 0, a))
    box('音箱 · 前障板', local(0, -.339, 2.27), (1.105, .044, 2.75),
        (12, 13, 34), .02, (0, 0, a))
    for z in (1.55, 2.95):
        def circle(d, radius):
            return sample(80, lambda t: local(radius*sin(tau*t), d, z+radius*cos(t*tau)))
        strip('音箱 · 防护框', circle(-.38, .386), .039, satin,
              lambda p, n, t: (24+n.z*6, 37+n.z*9, 85+n.z*12))
        strip('音箱 · 青色光圈', circle(-.403, .329), .041, uv_blue)
        strip('音箱 · 内垫圈', circle(-.385, .283), .018, satin, lambda *a: (26, 79, 174))
        cone = oval('音箱 · 振膜', local(0, -.374, z), (.228, .023, .228), blue, count=48)
        cone.rotation_euler.z = a
        for sign in (-1, 1):
            zs = z + (.59 if z > 2 else -.59)
            oval('音箱 · 状态灯', local(.302*sign, -.367, zs), (.033, .033, .033), uv_blue)
            oval('音箱 · 固定件', local(.464*sign, -.365, z), (.021, .021, .021), lip)
    for k in (-.41, .41):
        strip('音箱吊索', [local(k, 0, 3.6), local(k, 0, 4.5)], .028, slot)
    strip('边架 · 立杆', [(side*4.98, 3.91, .32), (side*4.98, 3.91, 4.45)], .041, satin,
          lambda p, n, t: np.array((34, 30, 49)) + np.array((54, 34, 22))*exp(-t*6))
    for z in (.67, .84, 3.82):
        box('边架 · 管夹', (side*4.98, 3.91, z), (.194, .159, .077), (65, 56, 68), .013)
    box('边架 · 底座', (side*5.12, 3.95, .31), (.39, .46, .62), (53, 44, 61), .024)


def boundaries(side, screen):
    x = side*5.94
    box('侧墙', (x+side*.052, -3.18, 2.23), (.1, 15.58, 4.46), (19, 20, 42))
    for i in range(9):
        box('吸音墙板', (x, 3.55-i*1.658, 2.1), (.055, 1.646, 4.2), (24, 23, 44), .022)
    for z in (.175, 4.17):
        box('侧墙收边', (x-side*.052, -3.18, z), (.133, 15.5, .33), (17, 17, 33), .026)
    # A short cyan bar just before the lateral karaoke displays.
    strip('水平指示灯', [(side*5.85, 1.74, .73), (side*5.85, 2.51, .73)], .021, uv_blue)
    strip('灯槽 · 垂直短条', [(side*5.85, 2.51, .73), (side*5.85, 2.51, .752)], .02, blue)
    box('点歌台 · 嵌入式边框', (side*5.811, -1.3, 1.75), (.175, 4.40, 2.535),
        (10, 11, 21), .028)
    # Screen right points toward the stage on the room's left wall.
    panel('点歌屏', [(side*5.718, -1.3 - side*v, 1.75+z) for v, z in
                  [(-2.144, -1.206), (2.144, -1.206), (2.144, 1.206), (-2.144, 1.206)]], screen)
    for z in (.37, 3.125):
        box('屏幕下挂槽', (side*5.89, -1.3, z), (.1, 4.42, .062), (9, 10, 25), .012)
    for i, (start, end) in enumerate([(3.86, 2.41), (2.05, -.63), (-.96, -3.53), (-3.83, -7.83)]):
        strip('吊顶 · 侧灯', sample(78, lambda t: (side*5.66, start+(end-start)*t, 4.05)),
              .024, neon, lambda p, n, t: neon_mix(.16+.16*cos(t*tau)))
    # Physical bent track, with a small step beside the screens.
    corners = [(4.35, 4.65), (4.82, 4.2), (4.82, 1.41), (4.99, 1.28),
               (4.99, -3.56), (4.82, -3.7), (4.82, -7.33), (4.64, -7.48), (4.64, -10.79)]
    path = []
    for (x0, y0), (x1, y1) in zip(corners, corners[1:]):
        path.extend(sample(42, lambda t: (side*(x0+(x1-x0)*t), y0+(y1-y0)*t, .021))[:-1])
    path.append((side*4.64, -10.79, .021))
    strip('地灯 · 铝槽', [(x, y, .004) for x, y, z in path], .024, lip)
    strip('地灯 · 彩色灯带', path, .015, neon,
          lambda p, n, t: neon_mix(.5+.5*cos((p.y-5.04)*1.54)))
    speaker(side)


def ceiling():
    box('屋顶', (0, -2.8, 4.58), (12., 16.72, .24), (14, 14, 31))
    for i in range(9):
        box('暗顶 · 面板', (0, 3.84-i*1.698, 4.435), (11.77, 1.678, .06), (23, 20, 41), .014)
    for y, z in [(4.28, 4.01), (3.13, 4.24)]:
        box('横梁 · 灯槽', (0, y+.045, z), (10.96, .074, .086), (51, 35, 83), .015)
        strip('横梁 · 渐变灯条', sample(196, lambda t: (10.9*t-5.45, y, z)), .026, neon, stripe)
    for y in (2.31, -.2, -3.04, -5.29):
        for s in (-1, 1):
            x = s*4.68
            strip('筒灯 · 灯筒', [(x, y, 4.40), (x, y, 4.2)], .128, slot, sides=28)
            oval('筒灯 · 乳白面罩', (x, y, 4.195), (.091, .091, .046), ice)
    for y in (2.31, -2.1, -5.3, -8.73):
        box('顶棚 · 横撑', (0, y, 4.379), (11.92, .12, .084), (21, 18, 34), .008)


def decorations(side):
    x = side*5.75
    for z, curve in [(.27, 1.03), (4.22, -.77)]:
        strip('弧形壁灯', sample(116, lambda t: (x, -4.53-5.76*t, z+curve*4*t*(1-t))),
              .021, ice)
    box('返听音箱 · 楔形箱体', (side*4.63, -6.28, .18), (.62, .78, .35),
        (17, 16, 30), .061, (0, side*-.31, .14*side))
    for i in range(12):
        box('返听音箱 · 格栅', (side*(4.375+.038*i), -6.28, .287+.0122*i),
            (.014, .66, .012), (29, 28, 43), .003, (0, -side*.31, 0))
    for i in range(2):
        y0 = -10.3+3.0*i
        def chord(t):
            return (side*(5.42-.16*sin(t*pi)), y0+3.*t, 4.29-.54*sin(t*pi))
        strip('彩球系绳', sample(64, chord), .006, lip, sides=6)
        for j in range(12):
            px, py, pz = chord((j+.5)/12)
            px += rng.uniform(-.12, .12)
            pz += rng.uniform(-.06, .06)
            tint = [(73, 162, 178), (228, 101, 152), (227, 87, 74)][(j+i)%3]
            def latex(n):
                key = max(0, n.dot(Vector((-.6*side, .48, .63))))
                light = .83 + .1*n.z + .08*key + .21*(1.-abs(n.x))**6
                return np.array(tint)*light + 166*key**54 + 74*max(0, n.y)**24
            r = rng.uniform(.13, .163)
            oval('彩球', (px, py, pz), (r, r, r*1.23), satin, latex, pear=.13)
            oval('彩球 · 绳结', (px, py, pz-1.28*r), (.015, .015, .022), satin, latex, 8, 6)
    for k in (0, 1, 2):
        y = -5.91+.26*k
        z = 3.64-.23*k
        strip('星饰 · 吊索', [(x, y, 4.4), (x, y, z)], .004, lip, sides=5)
        lamp(x, y, .072, .038)
        charm = group.objects[-1]
        charm.location.z = z
        charm.rotation_euler.z = -side*pi/2


def reverse_wall():
    box('背墙', (0, -10.87, 2.23), (12, .16, 4.46), (18, 17, 26))
    box('顶框', (0, -10.0, 4.3), (11.94, 1.7, .28), (32, 31, 36), .04)
    # The reverse camera at 06:43 shows a white rhythm bar above a low banquette.
    for i in range(62):
        x = -4.25+8.5*i/61
        length = (.26+.42*sqrt(max(0., 1-(x/4.27)**4)))*rng.uniform(.65, 1.03)
        z = 3.35-.18*(x/4.25)**4
        r = rng.uniform(.022, .046)
        strip('灯阵 · 乳白灯管', [(x, -10.71, z-length/2), (x, -10.71, z+length/2)], r, ice)
        for sign in (-1, 1):
            oval('灯阵 · 端帽', (x, -10.71, z+sign*length/2), (r, r, r*.77), ice, count=12, rows=6)
    for i in range(5):
        x = (i-2)*1.12
        box('软包长椅 · 靠背', (x, -10.51, .57), (1.119, .235, .68), (32, 35, 46),
            .065, (-.095, 0, 0))
        box('软包长椅 · 座垫', (x, -10.09, .335), (1.119, .75, .169), (32, 36, 52), .065)
        box('软包长椅 · 底座', (x, -10.13, .132), (1.12, .753, .26), (17, 20, 33), .023)
        for z in (.311, .375):
            strip('座垫 · 嵌线', [(x-.505, -9.714, z), (x+.505, -9.714, z)], .004, lip, sides=6)
    for s in (-1, 1):
        x = s*3.67
        box('边几', (x, -10.16, .215), (.64, .64, .43), (17, 19, 31), .038)
        strip('氛围灯 · 立柱', [(x, -10.16, .43), (x, -10.16, 1.39)], .032, lip)
        for j in range(7):
            oval('氛围灯 · 彩珠', (x, -10.16, .71+.092*j), (.037, .037, .041), neon,
                 lambda p: [(213, 129, 255), (255, 229, 133), (125, 255, 176)][j%3])
        for j in range(56):
            a, u = rng.random()*tau, rng.uniform(-1., 1.)
            point = (x+.2*sqrt(1-u*u)*sin(a), -10.16+.2*sqrt(1-u*u)*cos(a), 1.61+.2*u)
            oval('氛围灯 · 球形灯芯', point, (.009, .009, .009), ice, count=7, rows=4)


def camera_and_lens():
    collection('07 ｜ 主机位')
    cam = bpy.data.cameras.new('正面 · 12′53″')
    cam.lens, cam.sensor_width = 32.8125, 36
    cam.clip_start, cam.clip_end = .02, 200
    scene.camera = link(cam.name, cam)
    scene.camera.location = (.125, -5.35, 1.31)
    scene.camera.rotation_euler.x = pi/2 - atan(.046)
    comp = bpy.data.node_groups.new('柔光', 'CompositorNodeTree')
    scene.compositing_node_group = comp
    comp.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    src = comp.nodes.new('CompositorNodeRLayers')
    src.location = (-530, 0)
    for i, (size, power) in enumerate([(.10, 1.12), (.23, 1.24)]):
        glow = comp.nodes.new('CompositorNodeGlare')
        glow.location = (-230 + 260*i, 0)
        for key, value in [('Type', 'Fog Glow'), ('Quality', 'High'), ('Threshold', .31),
                           ('Size', size), ('Strength', power)]:
            glow.inputs[key].default_value = value
        comp.links.new(src.outputs['Image'], glow.inputs['Image'])
        src = glow
    out = comp.nodes.new('NodeGroupOutput')
    out.location = (330, 0)
    comp.links.new(src.outputs['Image'], out.inputs['Image'])
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.region_3d.view_perspective = 'CAMERA'
            area.spaces.active.overlay.show_overlays = False


def main():
    display = bpy.data.images.load(str(ROOT/'.work/ktv-screen.png'))
    display.pack()
    display.filepath = '//ktv-screen.png'
    screen = paint('点歌屏 · 菜单', image=display)
    collection('01 ｜ 曲面星幕')
    backdrop()
    collection('02 ｜ 星星灯')
    for values in stars:
        lamp(*values)
    collection('03 ｜ 环形舞台')
    stage()
    collection('04 ｜ 音箱与侧墙')
    for side in (-1, 1):
        boundaries(side, screen)
    collection('05 ｜ 顶灯与彩球')
    ceiling()
    for side in (-1, 1):
        decorations(side)
    collection('06 ｜ 休息区')
    reverse_wall()
    camera_and_lens()
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'blender/21.blend'), compress=True)


if __name__ == '__main__':
    main()
