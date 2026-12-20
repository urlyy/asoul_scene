"""28. From repo root run python tools/swing.py, then Blender -b -P tools/swing.py."""
from pathlib import Path
import json
import sys
from math import atan2, cos, exp, pi, sin, sqrt
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'tools'))
temp = root/'.work/swing'
temp.mkdir(exist_ok=True, parents=True)
import swing_coast
import swing_crown
import swing_cushions
import swing_surfaces

# Blender Z up. The four feet and the suspension spread were fitted jointly
# with the camera, keeping the two sides parallel in the front elevation.
foot, span = 1.352, 1.37
rope_x = .827
sun = np.array([-.187, -.667, 1.])
parts = []


def beam(name, a, b, width, depth):
    a, b = np.array(a, float), np.array(b, float)
    z = (b-a)/np.linalg.norm(b-a)
    x = np.cross([0, 1, 0] if abs(z[2]) > .8 else [0, 0, 1], z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    parts.append((name, a, b, width, depth, x, y, z))


for s in (-1, 1):
    for r in (-1, 1):
        swing_crown.trestle(beam, s, r, foot, span)
        beam('Strap', (s*rope_x, r*.443, .503),
             (s*rope_x, r*.037, 2.114), .085, .077)
    beam('Cheek', (s*rope_x, -.438, .586), (s*rope_x, .437, .586), .082, .081)
    beam('Joist', (s*.749, -.393, .573), (s*.749, .39, .573), .099, .065)
    beam('Lipping', (s*.749, -.409, .691), (s*.749, .355, .691), .053, .126)
    beam('Stile', (s*.749, .311, .594), (s*.749, .406, 1.19), .092, .083)
    beam('Yoke', (s*rope_x-.044, 0, 2.138), (s*rope_x+.044, 0, 2.138), .164, .059)
    beam('Block', (s*rope_x-.042, 0, 2.028), (s*rope_x+.042, 0, 2.028), .09, .169)
swing_crown.rail(beam)
for y in np.linspace(-.376, .296, 9):
    beam('Slat', (-.792, y, .618), (.792, y, .618), .0797, .024)
for i in range(6):
    y = .266+.014*i
    beam('Back', (-.754, y, .68+.091*i), (.754, y, .68+.091*i), .033, .073)

sprigs = swing_crown.canopy()
# Use a separate random stream so the seat retains its UV offsets.
rng = np.random.default_rng(280)
# Retain the existing planks' grain placement after replacing the old vines.
rng.bit_generator.advance(2568)
cap_rng = np.random.default_rng(283)

if 'bpy' not in sys.modules:
    swing_crown.veins(temp)
    swing_surfaces.generate(temp, parts, sprigs, sun, swing_coast.shore, rope_x, swing_crown.EYE)
    swing_cushions.generate(temp)
    swing_coast.generate(temp)
    sys.exit()

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from export_scenes import camera_meta

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = '28'
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.view_settings.view_transform = 'Standard'
mats = {}

def grid(name,a,b,fn,tex=''):
    data = [fn(i/a,j/b) for j in range(b+1) for i in range(a+1)]
    f = [(k,k+1,k+a+2,k+a+1) for j in range(b) for k in range(j*(a+1),j*(a+1)+a)]
    return make_mesh(name,[r[0] for r in data],f,[r[1] for r in data],tex,[r[-1] for r in data])


def make_mesh(name,points,faces,colors,tex='',uv=None):
    m = bpy.data.meshes.new(name)
    m.from_pydata(points,[],faces)
    sc.collection.objects.link(bpy.data.objects.new(name,m))
    if tex not in mats:
        mat = mats[tex] = bpy.data.materials.new(tex or 'Daylight')
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        nodes.clear()
        link = mat.node_tree.links.new
        col = nodes.new('ShaderNodeVertexColor')
        col.layer_name = 'Sun'
        src = col.outputs[0]
        if tex:
            img = nodes.new('ShaderNodeTexImage')
            img.image = bpy.data.images.load(str(temp/(tex+'.jpg')))
            if tex == 'sand':
                img.extension = 'EXTEND'
            img.image.pack()
            mix = nodes.new('ShaderNodeMixRGB')
            mix.blend_type = 'MULTIPLY'
            mix.inputs[0].default_value = 1
            link(src,mix.inputs[1])
            link(img.outputs[0],mix.inputs[2])
            src = mix.outputs[0]
        link(src,nodes.new('ShaderNodeOutputMaterial').inputs[0])
    m.materials.append(mats[tex])
    attr = m.color_attributes.new(name='Sun',type='FLOAT_COLOR',domain='POINT')
    rgba = np.ones((len(points),4),'f')
    rgba[:,:3] = np.clip(np.asarray(colors)/255,0,1)**2.2
    attr.data.foreach_set('color',rgba.ravel())
    if tex:
        layer = m.uv_layers.new()
        ids = np.empty(len(m.loops),'i')
        m.loops.foreach_get('vertex_index',ids)
        layer.data.foreach_set('uv',np.asarray(uv,'f')[ids].ravel())
    m.update()
    return m

# Cross sections use actual face lengths for grain scale, including the bevel.
# Board ends have a separate cut and planar UVs.
wood = []
def profile(w, h, radius, sub):
    points = []
    for k in range(4):
        angle = (k+.5)*pi/2
        cx, cy = np.sign(cos(angle))*(w/2-radius), np.sign(sin(angle))*(h/2-radius)
        for j in range(3):
            a = (k+j*.5)*pi/2
            i, l = cos(a), sin(a)
            points.append((cx+i*radius, cy+l*radius, i, l))
        for j in range(1, sub):
            u, v = cx+i*radius, cy+l*radius
            if k%2:
                v -= 2*cy*j/sub
            else:
                u -= 2*cx*j/sub
            points.append((u, v, i, l))
    points.append(points[0])
    steps = np.diff(np.array(points)[:,:2], axis=0)
    return points, np.r_[0, np.cumsum(np.linalg.norm(steps, axis=1))]


def board(name, w, h, length, path, steps, sub):
    section, arc = profile(w,h,.010 if name=='Crown' else min(.0032,.072*min(w,h)),sub)
    grain_rng = cap_rng if name == 'Capping' else rng
    grain_length = max(4.2, length/.94)
    first = grain_rng.uniform(.015,.98-arc[-1]/.85)
    base = grain_rng.uniform(.012,.98-length/grain_length)
    n = len(section)-1
    samples = [path(i/steps) for i in range(steps+1)]
    normals = []
    def side(u,v):
        p, x, y, z = samples[round(v*steps)]
        k = round(u*n)
        U,V,i,j = section[k]
        normals.append(i*x+j*y)
        return p+U*x+V*y, [255]*3, (first+arc[k]/.85,base+v*length/grain_length)
    mesh = grid(name,n,steps,side,'seat' if name == 'Slat' else 'ash')
    wood.append((mesh,normals,name))
    for t in (0,1):
        p,x,y,z = samples[t*steps]
        def end(u,v):
            U,V,_,_ = section[round(u*n)]
            return p+v*(U*x+V*y),[255]*3,(.5+v*U*3.4,.5+v*V*3.4)
        mesh = grid('Crosscut',n,1,end,'endcut')
        wood.append((mesh,[(2*t-1)*z]*len(mesh.vertices),name))


for name,a,b,w,h,x,y,z in parts:
    length = np.linalg.norm(b-a)
    spacing = .052 if name in ('Trestle','Crown') else .022
    sub = 10 if name == 'Crown' else 4
    if name == 'Slat':
        # Resolve the narrow shadow under the lower seam across the grain.
        sub = 9
        spacing = .014
    board(name,w,h,length,lambda t:(a+t*(b-a),x,y,z),max(5,int(length/spacing)),sub)

# A flat bent timber, tangent to the front post at its foot.
def arm(t):
    a = t*pi/2
    c, s = cos(a),sin(a)
    p = [sign*.75,.30-.677*c,.69+.423*s]
    z = np.array([0,.677*s,.423*c])
    z /= np.linalg.norm(z)
    x = np.array([1.,0,0])
    return p, x, np.cross(z,x), z


def tube(name,a,b,r,c,segments=28):
    a,b = np.array(a),np.array(b)
    d = Vector(b-a).normalized()
    x = d.orthogonal().normalized()
    y = np.array(d.cross(x))
    x = np.array(x)
    def sample(u,v):
        n = x*cos(u*2*pi)+y*sin(u*2*pi)
        edge = min(1., v*5, (1-v)*5)
        lit = .76+.20*max(n@sun,0)+.32*max(n@[-.3,-.87,.33],0)**18
        return a+(b-a)*np.clip(1.667*v-.3335,0,1)+r*edge*n, np.array(c)*lit
    grid(name,segments,5,sample)


for sign in (-1,1):
    board('Bent ash',.047,.061,.9,arm,64,5)
    X = rope_x*sign
    swing_crown.suspension(grid, tube, X)

swing_cushions.build(grid,rng)

# Bake the sun and contact shadows in object space from the final upholstery,
# armrests and individual boards. Smooth the sampling within each board face.
def daylight():
    points, polys = [], []
    upholstery = []
    for obj in sc.objects:
        m = obj.data
        if obj.name.startswith('Mint'):
            upholstery.append(BVHTree.FromPolygons(
                [v.co for v in m.vertices], [f.vertices[:] for f in m.polygons]))
        offset = len(points)
        points.extend(v.co[:] for v in m.vertices)
        polys.extend(tuple(offset+i for i in face.vertices) for face in m.polygons)
    tree = BVHTree.FromPolygons(points,polys)
    key = Vector(sun).normalized()
    rays = [(key+.068*(cos(t)*Vector((1,0,0))+sin(t)*Vector((0,.82,.54)))).normalized()
            for t in np.arange(8)*pi/4]
    fill = [Vector((cos(i*2.4)*sqrt(1-z*z),sin(i*2.4)*sqrt(1-z*z),z))
            for i,z in enumerate(np.linspace(-.96,.96,18))]
    for m,normals,name in wood:
        colors = np.ones((len(normals),4),'f')
        for i,(vertex,normal) in enumerate(zip(m.vertices,normals)):
            p, n = vertex.co, Vector(normal)
            dot = max(n.dot(key),0.)
            o = p+n*.0011
            lit = sum(tree.ray_cast(o,r,3.5)[3] is None for r in rays)/len(rays) if dot else 0.
            ao = 0
            for ray in fill:
                facing = ray.dot(n)
                if facing > 0:
                    dist = tree.ray_cast(o,ray,.23)[3]
                    if dist is not None:
                        ao += (1-dist/.23)*facing/4.5
            dark = min(1,ao)
            direct = min(1,dot*1.24)**.83*lit
            lum = (.638+.055*n.z+.382*direct)*(1-.38*dark)
            if name in ('Trestle','Strap') and p.y<0:
                lum *= 1.025
            # The seat touches the rolled hem. The backrest is screened
            # from skylight a little farther out along the pillow shoulders.
            seat_top = name == 'Slat' and n.z>.5
            behind_cloth = name == 'Back' and n.y<-.5
            if seat_top or behind_cloth:
                distances = (b.find_nearest(p,.16)[3] for b in upholstery)
                distance = min((d for d in distances if d is not None),default=.16)
            if behind_cloth:
                lum *= 1-.228*exp(-(distance/.066)**2)
            if seat_top:
                seat = exp(-(distance/.014)**2)
                lum = (.77+.068*n.z+.291*direct)*(1-.178*dark)
                lum *= 1.062-.69*seat
                lum *= 1-.16*exp(-((abs(p.x)-.715)/.038)**2)
            if name == 'Slat' and n.y < -.6:
                lum *= .91
            if name == 'Yoke':
                lum = .699+.21*n.z+.03*n.x
            if name == 'Bent ash':
                lum *= 1.08
            if name == 'Back':
                lum *= 1.07
            amber = exp(-max(0,p.z)*9.3)
            lum *= 1-(.24 if p.y>0 else .113)*amber
            tint = np.array([1.,.977-.106*amber,.98-.219*amber])
            if name in ('Back','Slat','Bent ash'):
                tint *= [1.04,1.015,1.06]
            if seat_top:
                tint *= 1-min(1.,dark+.45*seat)*np.array([.012,.115,.237])
            if name in ('Back','Stile','Bent ash','Lipping'):
                # The left post intercepts the sun over the shoulder of the arm.
                shade = exp(-((p.x+.716)/.099)**4)*min(1,max(0,(p.y+.29)*3.2))
                tint *= 1-shade*np.array([.285,.27,.198])
            if name == 'Back':
                tint *= 1-.21*exp(-((p.x-.66)/.054)**2)
            if name == 'Trestle' and p.y>0:
                tint *= [1.02,.964,.91]
            if name == 'Crown':
                rise = min(1., max(0., (p.z-swing_crown.SOFFIT)/.158))
                grain = .02*sin(p.x*13)+.012*sin(p.x*34)
                if n.z < -.6:
                    lum = .735+grain
                else:
                    lum = .657-.11*rise-.186*rise**6+grain
                    tint *= [1.015,.979,.928]
                lum *= 1-.31*dark
            if name == 'Capping':
                lum = .308+.046*sin(p.x*26)+.028*cos(p.x*9)
                tint *= [1.035,.90,.843]
            if name == 'Trestle':
                shade = min(1.,max(0., (p.z-2.69)/.44))
                lum = lum*(1-.75*shade)+.75*shade*(.717-.22*dark+.11*n.z)
                if p.y < 0:
                    lum *= 1-.22*exp(-((p.z-swing_crown.TOP-.118)/.124)**2)
            colors[i,:3] = np.clip(lum*tint,0,1)**2.2
        if m.name.startswith('Crosscut'):
            # A fan shares a single cut surface, including the occluded rim.
            colors[:,:3] = colors[len(colors)//2:,:3].mean(axis=0)
        m.color_attributes['Sun'].data.foreach_set('color',colors.ravel())
daylight()

swing_crown.foliage(make_mesh, sprigs)

swing_surfaces.beach(grid)

# Keep the original random orientations of the distant outcrops.
rng.bit_generator.advance(455)
swing_coast.build(grid,rng)
cam = bpy.data.cameras.new('Default')
sc.camera = bpy.data.objects.new('Default',cam)
sc.collection.objects.link(sc.camera)
cam.lens = 35.2
sc.camera.location = (.29,-5.924,.934)
sc.camera.rotation_euler = (pi/2-.0297,0,-.0128)
bpy.context.view_layer.update()
(root/'models/28.json').write_text(json.dumps(dict(camera=camera_meta(sc)),indent=2)+'\n')
bpy.ops.export_scene.gltf(filepath=str(root/'models/28.glb'),export_format='GLB',export_normals=False,export_vertex_color='ACTIVE')
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'blender/28.blend'),compress=True)
