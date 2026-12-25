"""Freestanding hanging chair for scene 12. Blender coordinates, Z up."""
from math import cos, sin, sqrt, pi, tau, exp, copysign

import bpy
import numpy as np
from mathutils import Vector
from lounge_room import painted


def circle(n):
    return [tau * i / n for i in range(n)]


def signed(x, power):
    return copysign(abs(x)**power, x)


def frame(path, closed):
    # Parallel transport avoids twists at the inflections of the bent post.
    normal = None
    for i, center in enumerate(path):
        prev = path[i-1] if i or closed else center
        nxt = path[(i+1) % len(path)] if i+1 < len(path) or closed else center
        tangent = (nxt-prev).normalized()
        if normal is None:
            normal = Vector((0, 0, 1) if abs(tangent.z) < .85 else (1, 0, 0))
        normal = (normal - tangent*normal.dot(tangent)).normalized()
        yield center, normal, tangent.cross(normal)


class Part:
    def __init__(self):
        self.xyz, self.faces = [], []

    def rings(self, rows, close=False):
        offset, n = len(self.xyz), len(rows[0])
        for row in rows:
            self.xyz.extend(row)
        for i in range(len(rows) if close else len(rows)-1):
            a = offset + i*n
            b = offset + (i+1) % len(rows)*n
            for j in range(n):
                k = (j+1) % n
                self.faces.append((a+j, a+k, b+k, b+j))
        if not close:
            self.faces.extend((tuple(reversed(range(offset, offset+n))),
                               tuple(range(len(self.xyz)-n, len(self.xyz)))))

    def tube(self, path, r, sides=10, close=False):
        basis = frame(list(map(Vector, path)), close)
        angles = [(cos(a)*r, sin(a)*r) for a in circle(sides)]
        self.rings([[p + u*x + v*y for x, y in angles] for p,u,v in basis], close)

    def finish(self, collection, name, color, roughness=.48, metallic=0., cloth=None):
        label = '吊椅  |  ' + name
        mesh = bpy.data.meshes.new(label)
        mesh.from_pydata(self.xyz, [], self.faces)
        mesh.polygons.foreach_set('use_smooth', [True]*len(mesh.polygons))
        mesh.update()
        if cloth:
            m, coords, equator = cloth
            layer = mesh.uv_layers.new()
            for face in mesh.polygons:
                front = min(face.vertices) >= equator
                for k in face.loop_indices:
                    x,y = coords[mesh.loops[k].vertex_index]
                    layer.data[k].uv = (.25+.24*x+(.5 if front else 0), .5+.48*y)
        else:
            m = bpy.data.materials.new(label)
            m.use_nodes = True
            m.diffuse_color = (*color, 1)
            shader = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            shader.inputs['Base Color'].default_value = (*color, 1)
            shader.inputs['Roughness'].default_value = roughness
            shader.inputs['Metallic'].default_value = metallic
            shader.inputs['Emission Color'].default_value = (*color, 1)
            shader.inputs['Emission Strength'].default_value = .19 if not metallic else .04
            m.cycles.emission_sampling = 'NONE'
        mesh.materials.append(m)
        obj = bpy.data.objects.new(label, mesh)
        collection.objects.link(obj)
        obj.location = (7.42, -3.92, -.003)
        obj.rotation_euler.z = -1.26


def stand(collection):
    wood, metal, rubber = Part(), Part(), Part()
    wood.tube([(.583*cos(t), .656*sin(t), .048) for t in circle(100)], .032, 16, True)
    for t in (.83, pi-.83, pi+.83, tau-.83):
        x, y = .583*cos(t), .656*sin(t)
        rubber.tube([(x,y,0), (x,y,.026)], .032, 12)
    # Round post follows the back of the basket and curls over its eye.
    wood.tube([(0,.656+.082*sin(pi*i/72),.045+1.43*i/72) for i in range(37)] +
              [(0,.012+.726*cos(t),1.475+.64*sin(t))
               for t in [i*pi/80 for i in range(1,42)]], .034, 20)
    for sign in (-1, 1):
        wood.tube([(sign*.422*(1-t)**1.45, .656*sin(.762)+.241*(t**.62),
                    .048+.41*t) for t in [i/24 for i in range(25)]], .018)
    for z in (.135,.169,.45,.477):
        y = .656+.082*sin(pi*(z-.045)/2.86)
        metal.tube([(.034*cos(t), y+.034*sin(t), z) for t in circle(28)], .005, 6, True)
    # Alternating steel links threaded between the eyelets, with a spring.
    for k in range(4):
        height = (2.065, 1.985, 1.704, 1.624)[k]
        metal.tube([(.032*cos(a)*(k%2), .012+.032*cos(a)*(1-k%2),
                     height+.054*sin(a)) for a in circle(30)], .007, 8, True)
    metal.tube([(0,.012,1.727),(0,.012,1.964)], .009, 10)
    for z in (1.743, 1.945):
        metal.tube([(0,.012,z-.006),(0,.012,z+.006)], .027, 16)
    metal.tube([(.022*cos(t),.012+.022*sin(t),1.744+.2*t/(12*tau))
                for t in [i*tau/16 for i in range(193)]], .0053, 7)
    wood.finish(collection, '弯木与底圈', (.338,.142,.067))
    metal.finish(collection, '铜扣与弹簧', (.38,.258,.158), .32, .56)
    rubber.finish(collection, '脚垫', (.039,.028,.03))


def shell(x, z, lift=0):
    # Equal-area disk to hemisphere, then taper the crown and tilt the rim.
    r2 = x*x + z*z
    w = sqrt(2-r2)
    a, b, c = x*w, 1-r2, z*w
    return Vector((a*(.577-.077*c+lift), -.15+.162*c+(.682+lift)*b,
                   .971+.621*(c+.12*c*c-.12)+lift*c))


def basket(collection):
    rim, binding = Part(), Part()
    ring = [shell(cos(t),sin(t)) for t in circle(128)]
    rim.tube(ring, .027, 14, True)
    for k in (-1, 1):
        binding.tube([p + k*.025*(u*cos(32*t) + v*sin(32*t))
                      for (p,u,v),t in zip(frame([shell(cos(t),sin(t))
                        for t in circle(384)], True), circle(384))], .005, 6, True)
    # Each pair of diagonal canes alternates over and under its neighbours.
    count = 10
    for family in (1, -1):
        wicker = Part()
        for i in range(1-count, count):
            anchor = i/count
            limit = sqrt(1-anchor*anchor)
            n = int(2*limit*count*4)+1
            strand = []
            for j in range(n+1):
                v = limit*(2*j/n-1)
                x = (anchor+v)/sqrt(2)
                z = family*(anchor-v)/sqrt(2)
                strand.append(shell(x,z, family*.007*cos(pi*(i+v*count))))
            wicker.tube(strand, .0072, 7)
        if family == 1:
            wicker.finish(collection, '藤编经条', (.418,.189,.087))
        else:
            wicker.finish(collection, '藤编纬条', (.352,.147,.066))
    rim.finish(collection, '藤筐外缘', (.357,.156,.064))
    binding.finish(collection, '绕藤', (.475,.234,.119))


def fabric(name, upright):
    # Two local UV panels for the faces of the cushion. Avoid gathering
    # unrelated irradiance samples around a single pole of the mesh.
    y,x = (np.indices((512,512),dtype=np.float32)-255.5)/245.76
    power = 2/(.59 if upright else .94)
    r = (abs(x)**power+abs(y)**power)**(1/power)
    t = np.arctan2(np.sign(y)*abs(y)**(power/2),np.sign(x)*abs(x)**(power/2))
    folds = (.031*np.sin(23*t+3*r)+.018*np.cos(37*t-6*r))*np.exp(-((r-.91)/.088)**2)
    for i in (-.43,.43):
        for j in (-.43,.43):
            d = np.exp(-((x-i)**2+(y-j)**2)*43)
            folds += d*(-.099-1.04*(y-j)+.33*(x-i))
    rng = np.random.default_rng(124)
    weave = .007*np.cos(x*422)*np.sin(y*454)+rng.normal(0,.008,x.shape)
    shade = .995-.17*np.minimum(1,r)**5 + folds + weave
    if upright:
        shade += .064*y - .032*x - .175*np.exp(-((y+1)/.19)**2)
        color = (.724,.886,.438)
    else:
        shade -= .032*x+.063*y+.31*np.exp(-((x+.107)/.62)**4-((y-.74)/.265)**2)
        color = (.941,.911,.842)
    rgb = np.concatenate([shade*(.80 if upright else .65),shade],axis=1)[...,None]*color
    return painted('吊椅'+name,rgb)


def cushion(collection, upright):
    coords = []
    def shape(t, a, uv=False):
        u = signed(cos(t), .59 if upright else .94)
        v = signed(sin(t), .59 if upright else .94)
        r = signed(cos(a), .69)
        x,y = r*u, r*v
        if uv:
            coords.append((x,y))
        # Draw the cloth inward at each tuft and gather it by the piping.
        dents = sum(exp(-((x-i)**2+(y-j)**2)*42)
                    for i in (-.43,.43) for j in (-.43,.43))
        gathers = (sin(t*23+3*r)+.55*cos(37*t-6*r)) * exp(-((r-.915)/.096)**2)
        p = signed(sin(a), .69)*(1-.204*dents+.047*gathers)
        if upright:
            return (-.052+.286*x+.023*y, .308+.115*y-.102*p,
                    .879+.262*y+.033*p-.023*x)
        return (.45*x, -.098+.372*y, .487+.097*p+.116*x*x+.149*max(0,y)**2)

    pillow, cord = Part(), Part()
    angles = circle(100)
    pillow.rings([[shape(t, (i/40-.5)*(pi-.002), True) for t in angles] for i in range(41)])
    cord.tube([shape(t,0) for t in angles], .004, 6, True)
    color = (.465,.704,.21) if upright else (.754,.739,.611)
    name = '靠枕' if upright else '坐垫'
    pillow.finish(collection, name, color, cloth=(fabric(name,upright),coords,20*len(angles)))
    cord.finish(collection, name+'滚边', tuple(.67*c for c in color), .78)


def build():
    collection = bpy.data.collections.new('12 · 吊椅')
    bpy.context.scene.collection.children.link(collection)
    stand(collection)
    basket(collection)
    cushion(collection, False)
    cushion(collection, True)
