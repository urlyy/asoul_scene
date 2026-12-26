"""Scene 2. Small linked, solid flowering twigs shared by the nine outer trees.

The local Z axis runs along the shoot. Every flower grows on a lateral or at
its tip. The off-axis petals have individual rims and share a shaded throat.
"""
from math import cos, sin, tau, sqrt
from random import Random
from collections import defaultdict
import numpy as np


def prototype(index):
    from mathutils import Vector
    rng = Random(91703 + 1709 * index)
    rand = rng.uniform
    points, faces, colors = [], [], []

    def vertex(p, rgb):
        points.append(tuple(p))
        colors.append(rgb)
        return len(points)-1

    def axes(normal):
        u = normal.orthogonal().normalized()
        return u, normal.cross(u)

    def stem(p, q, r, tip):
        d = (q-p).normalized()
        u, v = axes(d)
        a, b = [], []
        for k in range(3):
            t = tau*k/3
            side = u*cos(t)+v*sin(t)
            a.append(vertex(p+side*r, (118, 64, 97) if r<.002 else (80, 44, 63)))
            b.append(vertex(q+side*tip, (135, 68, 110) if r<.002 else (104, 55, 87)))
        for j in range(3):
            faces.append((a[j-1], a[j], b[j], b[j-1]))

    def flower(base, axis, radius, energy):
        # Five slightly cupped petals. The outer tips sit at different heights
        # so a side view still shows colour and gaps between the lobes.
        u, v = axes(axis)
        roll = rand(0, tau)
        cup = rand(.16, .46)
        def colour(light):
            h = max(light-.98,0.)
            return (153*light+25*h, 77*light+57*h, 130*light+19*h)
        foot = vertex(base, colour(energy*.82))
        for j in range(5):
            t = roll + j*tau/5 + rand(-.075,.075)
            length = radius*rand(.82, 1.16)
            mid = (u*cos(t)+v*sin(t))*length
            side = (v*cos(t)-u*sin(t))*length
            lift = axis*(cup+rand(-.16,.17))*length
            peak = base+mid+lift
            light = energy*(1.087+.048*cos(t)+rand(-.03,.04))
            width = rand(.351,.462)
            a = vertex(base+mid*.54-side*width+lift*.33, colour(light*.91))
            b = vertex(peak-mid*.14-side*width*.85, colour(light*.98))
            arc = vertex(peak-mid*.035-side*width*.54, colour(light))
            lip = vertex(peak-mid*.16+lift*.17, colour(light*.963))
            c = vertex(peak-mid*.018+side*width*.44, colour(light*1.025))
            curl = vertex(peak-mid*.18+side*width*.94, colour(light*.985))
            d = vertex(base+mid*.62+side*width+lift*.46, colour(light*.93))
            faces.append((foot, a, b, arc, lip, c, curl, d))
        heart = base+axis*radius*.195
        edge = [vertex(heart+radius*.098*(cos(ang)*u+sin(ang)*v),(207,130,128))
                for ang in (0, tau/3, 2*tau/3)]
        for j in range(3):
            faces.append((foot,edge[j-1],edge[j]))
        faces.append(tuple(edge))

    z = Vector((0,0,1))
    base = Vector((0,0,0))
    elbow = Vector((rand(-.068,.068),rand(-.04,.04),.273))
    end = Vector((rand(-.068,.068),rand(-.054,.054),rand(.56,.73)))
    stem(base,elbow,.0068,.0049)
    stem(elbow,end,.0049,.0025)
    phase = rand(0,tau)
    # Longer individual stems separate neighbouring blooms. Keep some
    # short, full spurs among the open ones inside each crown.
    arms = (5, 6, 6, 7)[index%4] if index<12 else 5
    flowers = (5, 4, 5, 5)[index%4] if index<12 else 4
    for k in range(arms):
        angle = phase+k*2.39996+rand(-.29,.29)
        side = Vector((cos(angle),sin(angle),0))
        across = z.cross(side)
        t = (k+rand(.08,.98))/arms
        hub = elbow.lerp(end,t)
        r = rand(.23,.442)*(1-.73*t**4)
        tip = hub + side*r + z*rand(.12,.245)
        bend = hub.lerp(tip,.51)+across*rand(-.051,.051)
        stem(hub,bend,.0031,.0023)
        stem(bend,tip,.0023,.001)
        energy = rand(.946,1.046)+.071*(t-.4)
        if rng.random()<.058:
            energy += .212
        for j in range(flowers):
            a = angle + j*2.39 + rand(-.5,.5)
            # Two short flowering sections per shoot, divided by bare wood.
            q = (.28 if j<2 else .81) + rand(-.172,.164)
            at = hub.lerp(bend,q*2) if q<.5 else bend.lerp(tip,2*q-1)
            direction = (side*.4+across*cos(a)+z*(sin(a)+.12)).normalized()
            axis = (direction+Vector((rand(-.9,.9),rand(-.9,.9),rand(-.9,.9)))).normalized()
            blossom = at+direction*rand(.069,.165)
            stem(at,blossom,.00142,.0009)
            light = energy*rand(.966,1.073)
            if rng.random()<.014:
                light += .214
            flower(blossom,axis,rand(.06,.088) if j in (1,3) else rand(.041,.068),light)
    c = np.clip(np.asarray(colors, np.float32)/255.,0.,1.)
    c = np.where(c<.04045,c/12.92,((c+.055)/1.055)**2.4)
    return points, faces, c


def populate(collection, shoots, mat, tag, layer):
    import bpy
    from mathutils import Matrix
    from mathutils.bvhtree import BVHTree
    # The corridor lights have long curved arms. Prune only the offending
    # shoots rather than shearing an artificial flat plane into the crown.
    fixtures = []
    for o in collection.objects:
        if o.name.startswith(('街口 · 椭圆灯头','街巷 · 树间弯臂','街巷 · 内街灯壳','候车亭 · 双舱端墙')):
            fixtures.append(BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],
                                                [tuple(p.vertices) for p in o.data.polygons]))
    variants = {}
    shapes = {}
    kept = 0
    for name, index, transform, tint in shoots:
        if index not in variants:
            mesh = bpy.data.meshes.new(f'樱花 · 花梗与花冠 {index+1:02}')
            points, faces, c = prototype(index)
            mesh.from_pydata(points, [], faces)
            attr = mesh.color_attributes.new(name=layer, type='FLOAT_COLOR', domain='POINT')
            rgba = np.ones((len(points),4),np.float32)
            rgba[:,:3] = c
            attr.data.foreach_set('color',rgba.ravel())
            mesh.color_attributes.active_color = attr
            mesh.materials.append(mat)
            mesh.update()
            variants[index] = mesh
            shapes[index] = (np.asarray(points),faces)
        points,faces=shapes[index]
        twig = BVHTree.FromPolygons((points@transform[:3,:3].T+transform[:3,3]).tolist(),faces)
        if any(twig.overlap(fixture) for fixture in fixtures):
            continue
        kept += 1
        ob = bpy.data.objects.new(name,variants[index])
        collection.objects.link(ob)
        ob[tag] = 'floret'
        ob.visible_diffuse = ob.visible_shadow = ob.visible_glossy = False
        ob.matrix_world = Matrix(transform.tolist())
        ob.color = (*tint,1.)
    print('2 flowering shoots',kept,'shared meshes',len(variants),flush=True)


def export(flowers, meta, array, blob, layer):
    """Write the same editable Blender geometry and object colours as GPU instances."""
    import math
    from mathutils import Matrix
    batches = defaultdict(list)
    basis = Matrix.Rotation(-math.pi/2,4,'X')
    for ob in flowers:
        batches[ob.data].append(ob)
    if not batches:
        return
    mat = len(meta['materials'])
    meta['materials'].append(dict(name='街口 · 立体樱花', color=[1,1,1], strength=1,
                                  alpha=1, surface=True, unlit=True, street='floret'))
    for mesh, objects in batches.items():
        coords = []
        for ob in objects:
            t, q, s = (basis @ ob.matrix_world).decompose()
            coords.append([*t,q.x,q.y,q.z,q.w,*s])
        mesh.calc_loop_triangles()
        c = array(mesh.color_attributes[layer].data,'color',4)[:,:3]
        meta['meshes'].append(dict(
            material=mat, positions=blob(array(mesh.vertices,'co',3)),
            indices=blob(array(mesh.loop_triangles,'vertices',3,np.int32)),
            colors=blob(np.rint(c.clip(0,1)*65535).astype(np.uint16)),
            instances=blob(np.asarray(coords,np.float32)),
            tints=blob(np.asarray([ob.color[:3] for ob in objects],np.float32))))


def shoot(g, root, angle, rise, size, tone, open_edge=False):
    # Keep the twig base at its actual attachment, with a continuous cone of
    # different inclinations around it. Do not compress flowers to a plane.
    f,s = cos(angle),sin(angle)
    run = sqrt(1-rise*rise)
    spin = 13.41*angle+root[0]*5.3-root[2]*1.72
    which = int(abs(spin*159.31))%12
    if open_edge:
        which=12+which%5
    x = np.array([-s,f,0.])
    y = np.array([-rise*f,-rise*s,run])
    along = np.array([run*f,run*s,rise])
    transform = np.eye(4)
    transform[:3,3] = root @ g.basis + g.origin
    scale = np.linalg.norm(g.basis,axis=1)
    ortho = g.basis / scale[:,None]
    rotation = np.stack([x*cos(spin)+y*sin(spin), y*cos(spin)-x*sin(spin), along])
    shape = (1.,.98,1.026) if open_edge else (1.,.94,1.)
    transform[:3,:3] = (rotation @ ortho).T*(scale*size*shape)
    value = (.902,1.06,1.205)[tone] * (1+.082*sin(spin*3.94))
    rim = open_edge and root[1]<-14.55
    if rim:
        value *= 1.14
    if -10<root[1]<-8 and root[2]<4.48:
        value *= .79
    # Broad planes of reflected pink across branches, without white noise
    # on individual petals. Adjacent blossoms share the same light.
    cx,cy,cz=transform[:3,3]
    value *= 1+.169*sin(4.46*cx+3.7*cz)*cos(3.3*cy-.9*cz)
    # Light catches whole sprays where they turn outwards. Keep the
    # shaded side of the crown quiet even at a high viewing angle.
    glint = (spin*16.403 + root[1]*7.812) % 1.
    if rim or (rise>.03 and root[2]>4.66):
        reach = .28 if rim else .061
        if glint<reach:
            value *= (2.24 if rim else 1.59)+.44*(1-glint/reach)
    tint = (value, value*(.964+.048*sin(spin)), value*(1.01+.032*cos(spin)))
    g.shoots.append((g.name.split(' · ')[0]+' · 枝端樱花',which,transform,tint))
