"""Scene 12. Low coastal planting along the outside edge of the deck."""
from math import cos, sin, tau, sqrt
from random import Random

import bpy
import numpy as np
from mathutils import Vector


SAND = -.105
UP = Vector((0, 0, 1))


def radial(a):
    return Vector((cos(a), sin(a), 0))


class Patch:
    """Put small elements in shared meshes, with individual colour at each point."""
    def __init__(self):
        self.points = []
        self.colours = []
        self.faces = []

    def put(self, pos, colour):
        self.points.append(tuple(pos))
        self.colours.append((*colour, 1.))
        return len(self.points) - 1

    def finish(self, collection, name, translucency):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.points, [], self.faces)
        mesh.polygons.foreach_set('use_smooth', np.ones(len(self.faces), dtype=bool))
        attr = mesh.color_attributes.new('Paint', 'FLOAT_COLOR', 'POINT')
        attr.data.foreach_set('color', np.array(self.colours, np.float32).ravel())
        mesh.update()
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        tree = mat.node_tree
        shader = tree.nodes.get('Principled BSDF')
        shader.inputs['Specular IOR Level'].default_value = .09
        shader.inputs['Roughness'].default_value = .88
        colour = tree.nodes.new('ShaderNodeVertexColor')
        colour.location = (-480, 280)
        colour.layer_name = 'Paint'
        tree.links.new(colour.outputs[0], shader.inputs['Base Color'])
        # Retain some of the sky light in the backs of thin blades after baking.
        if translucency:
            tree.links.new(colour.outputs[0], shader.inputs['Emission Color'])
            shader.inputs['Emission Strength'].default_value = translucency
        mesh.materials.append(mat)
        collection.objects.link(bpy.data.objects.new(name, mesh))

    def shoot(self, start, tip, width, colour):
        axis = (tip - start).normalized()
        side = axis.orthogonal().normalized() * width
        cross = axis.cross(side)
        n = len(self.points)
        for k in range(3):
            a = tau * k / 3
            r = side * cos(a) + cross * sin(a)
            self.put(start + r, colour * .65)
            self.put(tip + .42*r, colour)
        for k in range(3):
            i, j = n + 2*k, n + 2*((k+1) % 3)
            self.faces.append((i, j, j+1, i+1))

    def leaf(self, root, direction, radius, colour, curl):
        """A folded leaf with a shallow central crease. Also used for petals."""
        across = UP.cross(direction).normalized() * radius
        rise = direction.cross(across).normalized() * curl
        mid = root + direction * .46
        n = self.put(root, colour * .60)
        self.put(mid - across, colour * .83)
        self.put(mid + .42*rise, colour)
        self.put(mid + across, colour * .90)
        self.put(root + .83*direction - .65*across + .42*rise, colour * 1.04)
        self.put(root + .83*direction + .65*across + .42*rise, colour * 1.09)
        self.put(root + direction + rise, colour * 1.12)
        self.faces.extend(((n, n+1, n+2), (n, n+2, n+3),
                           (n+1, n+4, n+2), (n+2, n+4, n+6),
                           (n+2, n+6, n+5), (n+2, n+5, n+3)))


def grasses(patch, rng, start=-25.7, end=7.75, count=4950):
    u = rng.uniform
    # A drifting bank, broken into patches on its seaward edge. Keep the
    # approach to the beach entirely clear, including overhanging blades.
    for _ in range(count):
        y = u(start, end)
        if -10.46 < y < -7.44:
            continue
        inner = 9.38 + .08*sin(2.7*y) + .069*(1+sin(y*.98))**2
        width = 1.54 + .31*sin(y*1.53) + .18*cos(y*3.5)
        x = inner + width * rng.random()**1.24
        patch_light = sin(2.42*x - 1.1*y) * .5 + sin(x*5 + y*3.1) * .3
        colour = Vector((.24+.093*patch_light, .61+.09*patch_light,
                         .114-.025*patch_light)) * u(.76, 1.13)
        height = u(.115, .29) * (1 + .18*patch_light)
        if y > -2.8 or y < -15.2:
            height *= 1.22
        for i in range(rng.randint(7, 11)):
            a = i * 2.4 + u(-.4, .4)
            out = radial(a)
            foot = Vector((x, y, SAND-.014)) + out*u(.001, .047)
            h = height*u(.58, 1.14)
            drift = out*h*u(.10, .66) + Vector((-.09*h, .07*h, 0))
            # Keep the full blade clear of the deck's metal facing at 9.103.
            drift.x = max(drift.x, 9.125 - foot.x)
            side = radial(a + tau/4 + u(-.59, .59)) * u(.009, .018)
            mid = foot + .31*drift + UP*(h*.53)
            c = colour * u(.86, 1.1)
            n = patch.put(foot - .75*side, c*.29)
            patch.put(foot + .75*side, c*.29)
            patch.put(mid - side, c*.81)
            patch.put(mid + side, c*.91)
            patch.put(foot + drift + UP*h, c*1.29 + Vector((.075, .08, .052)))
            patch.faces.extend(((n, n+2, n+3, n+1), (n+2, n+4, n+3)))


def shrubs(patch, rng):
    u = rng.uniform
    positions = [(10.2, -24, .61), (10.7, -23.25, .42), (10.4, -19.4, .46),
                 (9.95, -18.7, .82), (10.47, -17.8, .64), (10.32, -16.8, .36),
                 (10.7, -13.7, .29), (10.5, -2.5, .33), (9.88, -1.48, .49),
                 (10.2, -.75, .74), (10.53, .11, .85), (10.21, 1.03, .57),
                 (10.67, 3.93, .51), (10, 4.86, .81), (10.47, 6.2, .39)]
    for x, y, size in positions:
        origin = Vector((x, y, SAND-.018))
        tint = Vector((u(.094, .155), u(.41, .56), u(.072, .126)))
        for i in range(11):
            a = i*2.4 + u(-.35, .35)
            spread = sqrt((i+.1)/11)
            length = size * u(.88, 1.1)
            fork = origin + length * (.50*spread*radial(a) + UP*(.66-.32*spread))
            patch.shoot(origin, fork, .016*size, Vector((.18, .118, .05)))
            for j in range(5):
                angle = a + u(-1.63, 1.63)
                tip = fork + length * (radial(angle)*u(.125, .36) + UP*u(.18, .50))
                patch.shoot(fork, tip, .007*size, Vector((.146, .245, .064)))
                for k in range(10):
                    pivot = fork.lerp(tip, .2 + k*.088)
                    axis = radial(angle + 2.4*k) + UP*u(-.19, .60)
                    blade = (.052+.067*size)*u(.82, 1.3)
                    c = tint*u(.72, 1.11) * (.56 + .69*(pivot.z-SAND)/size)
                    patch.leaf(pivot, blade*axis, .36*blade, c, blade*u(-.38, -.03))


def flowers(patch, rng):
    u = rng.uniform
    green = Vector((.14, .35, .06))
    for y in (-21.5, -17.06, -15., -13.25, -10.94, -6.76, -5.97, -3.35, -1.84, 1.6, 5.67):
        x = u(9.58, 10.67)
        hue = Vector(rng.choice(((.92, .21, .23), (.88, .36, .16), (.92, .83, .70))))
        for _ in range(rng.randint(5, 10)):
            p = Vector((x + u(-.23, .23), y + u(-.36, .36), SAND-.018))
            tip = p + Vector((u(-.061, .061), u(-.061, .061), u(.24, .43)))
            patch.shoot(p, tip, .004, green)
            for j in range(4):
                axis = radial(j*2.4) + UP*u(.4, .8)
                patch.leaf(p.lerp(tip, .31+.13*j), axis*.067, .015, green, -.015)
            side = radial(u(0, tau))
            forward = (UP + side*u(.22, 1.)).normalized()
            across = UP.cross(side)
            r = u(.024, .045)
            center = patch.put(tip+forward*(.19*r), Vector((.92, .58, .052)))
            for j in range(6):
                a = tau*j/6
                axis = forward.cross(across)*cos(a) + across*sin(a)
                patch.put(tip+.28*r*axis, Vector((1., .38, .016)))
            for j in range(6):
                a = tau*j/6
                axis = forward.cross(across)*cos(a) + across*sin(a)
                patch.faces.append((center, center+1+(j+1)%6, center+1+j))
                patch.leaf(tip, r*(axis+.32*forward), r*.42, hue*u(.85, 1.), .11*r)


def pebbles(patch, rng):
    u = rng.uniform
    for y in (-21., -17.8, -14.45, -10.85, -7.12, -5.2, -.7, 1.4, 4.7):
        x = u(10.92, 11.54)
        for _ in range(6):
            p = Vector((x+u(-.38, .38), y+u(-.38, .38), SAND-.009))
            r = u(.04, .175)
            c = Vector(rng.choice(((.56, .48, .36), (.32, .32, .36), (.67, .605, .53))))
            turn = u(0, tau)
            for k in range(3):
                n = len(patch.points)
                for i in range(8):
                    a = tau*i/8
                    pos = p + r*((.9, 1., .65)[k]*u(.84, 1.15)*(
                        cos(a)*radial(turn) + .68*sin(a)*radial(turn+tau/4))
                        + UP*((-.13, .24, .53)[k]+u(-.07, .07)))
                    patch.put(pos, c*(.48+.24*k))
                if k:
                    for i in range(8):
                        a, b = n+i, n+(i+1)%8
                        patch.faces.append((a-8, b-8, b, a))
            top = patch.put(p + UP*(.66*r), c)
            for i in range(8):
                patch.faces.append((n+i, n+(i+1)%8, top))


def build():
    collection = bpy.data.collections.new('12 · 植被')
    bpy.context.scene.collection.children.link(collection)
    rng = Random(120077)
    for fn, name, amount in ((grasses, '沙草', .43), (shrubs, '滨海灌木', .32),
                             (flowers, '海滨花丛', .37), (pebbles, '砾石', 0.)):
        patch = Patch()
        fn(patch, rng)
        if fn is grasses:
            # The existing bank already ran past the previous terrace. Grow
            # only its missing end without reseeding the plants by the door.
            grasses(patch, Random(120078), -30.92, -25.7, 580)
        patch.finish(collection, name, amount)
