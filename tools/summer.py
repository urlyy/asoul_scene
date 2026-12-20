"""30. Run summer_surfaces.py and summer_screen.py, then blender -b -P tools/summer.py."""
from pathlib import Path
import sys
from math import pi
import json

import bpy
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools'))
from export_scenes import camera_meta
from summer_surfaces import floor_color, smooth

folder = root/'.work/todo20'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = '30'
sc.render.resolution_x, sc.render.resolution_y = 1920,1080
sc.view_settings.view_transform = 'Standard'
mats = {}

def material(tex):
    if tex in mats:
        return mats[tex]
    mat = mats[tex] = bpy.data.materials.new(tex or 'Afternoon')
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    link = mat.node_tree.links.new
    col = nodes.new('ShaderNodeVertexColor')
    col.layer_name = 'Daylight'
    src = col.outputs[0]
    if tex:
        img = nodes.new('ShaderNodeTexImage')
        source = folder/(tex+('.png' if tex=='screen-atlas' else '.jpg'))
        if tex=='photo':
            # Supplied 2000-square print. Keep the original PNG in the project.
            source = root/'tools/summer_portrait.png'
        img.image = bpy.data.images.load(str(source))
        img.image.pack()
        mix = nodes.new('ShaderNodeMixRGB')
        mix.blend_type = 'MULTIPLY'
        mix.inputs[0].default_value = 1
        link(src,mix.inputs[1])
        link(img.outputs[0],mix.inputs[2])
        src = mix.outputs[0]
    link(src,nodes.new('ShaderNodeOutputMaterial').inputs[0])
    return mat

def mesh(name,verts,faces,colors,tex='',uv=None):
    m = bpy.data.meshes.new(name)
    m.from_pydata(np.asarray(verts).tolist(),[],faces.tolist() if isinstance(faces,np.ndarray) else faces)
    sc.collection.objects.link(bpy.data.objects.new(name,m))
    m.materials.append(material(tex))
    attr = m.color_attributes.new(name='Daylight',type='FLOAT_COLOR',domain='POINT')
    rgba = np.ones((len(verts),4),'f')
    rgb = np.clip(np.asarray(colors)/255,0,1)
    rgba[:,:3] = np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
    attr.data.foreach_set('color',rgba.ravel())
    if tex:
        layer = m.uv_layers.new()
        ids = np.empty(len(m.loops),'i')
        m.loops.foreach_get('vertex_index',ids)
        layer.data.foreach_set('uv',np.asarray(uv,'f')[ids].ravel())
    m.update()
    return m

def grid(name,a,b,fn,tex=''):
    u,v=np.meshgrid(np.linspace(0,1,a+1),np.linspace(0,1,b+1))
    k=np.arange(u.size).reshape(u.shape)[:-1,:-1].ravel()
    xyz,c,*uv=fn(u.ravel(),v.ravel())
    mesh(name,np.column_stack(xyz),np.column_stack((k,k+1,k+a+2,k+a+1)),c,tex,
         np.column_stack(uv[0]) if uv else None)

def box(name,center,size,color):
    # Split hard edges, including hidden faces for free inspection.
    p=np.array(center)
    verts,faces,colors=[],[],[]
    for k in range(3):
        for s in (-1,1):
            i=len(verts)
            for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                d=np.roll([s,a,b*s],k)*size/2
                verts.append(p+d)
                colors.append(np.array(color)*([.79,1,.67][k] if s<0 else [.88,.86,1.16][k]))
            faces.append((i,i+1,i+2,i+3))
    mesh(name,verts,faces,colors)

def gauss(x,y,w,h):
    return np.exp(-((x/w)**2+(y/h)**2))

def floor():
    # One continuous coordinate system for sunlight across parquet and rug.
    def sheet(tex,x0,x1,y0,y1,z,pitch,tile):
        def sample(u,v):
            x,y=x0+u*(x1-x0),y0+v*(y1-y0)
            return (x,y,z+0*u),floor_color(x,y,tex),(x/tile,y/tile)
        grid(tex,round(abs(x1-x0)/pitch),round((y1-y0)/pitch),sample,tex)
    sheet('floor',-5.25,5.25,-14.6,.02,-.018,.054,1.48)
    sheet('rug',-3.1,3.1,-7.43,-2.07,0,.025,.645)
    for s in (-1,1):
        sheet('border',s*3.1,s*3.87,-7.43,-2.07,0,.025,.52)
        # A single vertical hem shares the top perimeter. A closed strip
        # with a horizontal upper face would overlap the woven border.
        grid('Bound edge',1,1,lambda u,v:((0*u+s*3.87,-8.47+6.92*u,-.018*v),[65,60,99]))
    for y0,y1 in [(-8.47,-7.43),(-2.07,-1.55)]:
        sheet('border',-3.87,3.87,y0,y1,0,.02,.52)
        edge = y0 if y0<-7 else y1
        grid('Bound edge',1,1,lambda u,v:((7.74*u-3.87,0*u+edge,-.018*v),[65,60,99]))

def ribbon(x):
    # Straight run and two tangent circular shoulders on each side.
    a=np.clip((abs(x)-2.196)/1.023,0,1)
    t=.214
    b=np.minimum(a,1-a)
    slope=np.where(b<t,b*b/(2*t),b-t/2)/(1-t)
    return .507+.852*np.where(a<.5,slope,1-slope)

def backdrop():
    def paint(u,v):
        x,z=u*10.5-5.25,v*3.751-.02
        c=[102,84,113]+gauss(x+.27,z-1.8,3.9,1.92)[:,None]*[40,31,20]
        c+=gauss(x-3.54,z-1.8,1.74,1.56)[:,None]*[54,28,18]
        c+=gauss(x-2.82,z-1.87,.89,.94)[:,None]*[13,2,-1]
        c+=gauss(x+4.7,z-1.15,1.2,1.42)[:,None]*[-16,4,19]
        c+=gauss(x,z-2.25,1.4,.28)[:,None]*[0,7,16]
        c+=gauss(x-3.32,z-1.34,.48,.17)[:,None]*[31,17,9]
        c-=np.exp(-np.maximum(0,3.69-z)*6)[:,None]*[34,25,23]
        c-=np.exp(-abs(abs(x)-4.025)*9)[:,None]*[17,15,13]
        c-=np.exp(-abs(z-3.10)*46)[:,None]*[21,20,16]
        for pos in [2.22,2.34,2.46]:
            c-=np.exp(-abs(x-pos)*36)[:,None]*[24,22,17]
        # Distance from the actual cabinet on the wall, with the window
        # casting a second softer shadow slightly below and to the left.
        def footprint(dx,dz):
            return np.hypot(np.maximum(abs(x+.036+dx)-1.684,0),
                            np.maximum(abs(z-1.557+dz)-.727,0))
        shade=.24*np.exp(-footprint(0,0)*29)+.116*np.exp(-footprint(.043,.039)*16)
        c+=gauss(x+.036,z-1.56,1.85,.90)[:,None]*[-5,4,11]
        return (x,0*x,z),c*(1-shade[:,None])
    grid('Plaster',396,174,paint)
    box('Shadow reveal',(0,-.006,3.103),(8.62,.012,.024),[96,72,92])
    for x in [2.22,2.34,2.46]:
        box('Fluting',(x,-.013,1.845),(.021,.026,3.705),[139,107,122])
    def lower(u,v):
        x=(u-.5)*8.22
        z=v*(ribbon(x)+.02)-.02
        c=[121,87,114]+gauss(x-3.3,z-1.35,.97,.86)[:,None]*[43,20,9]
        c+=gauss(x+3.85,z-1.28,1.25,1.06)[:,None]*[-21,6,21]
        c+=gauss(x-3.28,z-1.365,.25,.14)[:,None]*[44,36,28]
        c-=np.exp(-abs(z)*7)[:,None]*[26,24,20]
        c-=gauss(x,z-.1,2.36,.59)[:,None]*[34,24,24]
        return (x,-.105+0*x,z),c
    grid('Mauve wainscot',320,38,lower)
    grid('Cap',320,1,lambda u,v:(((u-.5)*8.22,-.105*v,ribbon((u-.5)*8.22)),[154,119,126]))
    def strip(u,v):
        x=(u-.5)*8.22
        light=smooth((3.34-abs(x))/.21)
        r=v*2*pi
        c=[144,108,125]+light[:,None]*[110,131,100]+np.cos(r)[:,None]*[3,5,6]
        return (x,-.106-.009*np.cos(r),ribbon(x)+.009*np.sin(r)),c
    grid('Warm inlay',320,10,strip)
    for s in (-1,1):
        for p,w in [(4.105,.161),(4.338,.225),(4.68,.364)]:
            def batten(u,v):
                x=s*(p+w*(u-.5))
                z=v*3.723-.02
                c=[120,101,84]+gauss(x+4.13,z-1.5,1.42,1.43)[:,None]*[1,6,21]
                c+=gauss(x-4.32,z-1.8,1,1.96)[:,None]*[56,19,2]
                c-=np.exp(-np.minimum(u,1-u)*18)[:,None]*[16,11,14]
                c+=gauss(x-2.82,z-1.87,.89,.94)[:,None]*[13,2,-1]
                c-=gauss(abs(x)-4.3,z-1.14,.41,.82)[:,None]*[23,19,11]
                c-=np.exp(-abs(3.69-z)*7)[:,None]*[26,18,19]
                c+=gauss(x+4.76,z-1.77,.61,1.83)[:,None]*[-19,3,0]
                return (x,-.175+0*u,z),c
            grid('Bronze fascia',16,40,batten)
            box('Pier',(s*p,-.086,1.84),(w,.176,3.718),[96,72,68])
            box('Chamfer',(s*(p-w/2),-.175,1.84),(.012,.009,3.716),[164,122,93])
    import summer_tv
    summer_tv.build(mesh,grid,box)

def furniture():
    box('Low console',(0,-.367,.207),(4.19,.462,.431),[117,79,82])
    box('Console top',(0,-.367,.4355),(4.27,.5,.023),[168,123,109])
    def maple(u,v):
        x,y=(u-.5)*4.27,-.367+.5*(v-.5)
        d=np.hypot(np.maximum(abs(x+1.716)-.108,0),np.maximum(abs(y+.48)-.021,0))
        shadow=.45*np.exp(-d*44)+.15*np.exp(-d*9)
        r=np.maximum(0,np.hypot(x-1.805,y+.36)-.046)
        shadow+=.4*np.exp(-r*36)+.14*np.exp(-r*10)+.15*np.exp(-v*4)
        shadow+=.1*np.exp(-(1-v)*5)
        col=(1-shadow[:,None])*[163,119,106]
        return (x,y,.448+0*u),col,(y*1.8,x*.85)
    grid('Maple veneer',300,44,maple,'timber')
    # Square, mitred frame with a two-step inner reveal. Keep the print
    # below the lip; its own UV runs corner to corner without mirroring.
    x,z=-1.716,.557
    box('Picture back',(x,-.478,z),(.216,.044,.216),[162,135,127])
    section=[(.108,-.485,.64),(.109,-.502,.78),(.108,-.508,.96),
             (.106,-.511,1.1),(.101,-.512,1.08),(.093,-.511,1.01),
             (.089,-.506,.85),(.087,-.503,.68),(.084,-.503,.76),
             (.082,-.507,1.08),(.079,-.508,1.09),(.076,-.507,.95),
             (.073,-.503,.63),(.073,-.501,.61)]
    for j in range(4):
        coords,colors,faces=[],[],[]
        for i,(radius,depth,factor) in enumerate(section):
            for side in [-1,1]:
                a,b=[(side,1),(1,-side),(-side,-1),(-1,side)][j]
                coords.append((x+a*radius,depth,z+b*radius))
                lum=factor*(1+.046*a+.055*b)
                if i in (5,6,7,11,12):
                    lum*=[.85,.92,1.13,1.07][j]
                colors.append(lum*np.array([192,161,152]))
            if i:
                k=2*i
                faces.append((k-2,k-1,k+1,k))
        mesh('Champagne moulding',coords,faces,colors)
    def print_uv(u,v):
        d=np.minimum.reduce([u,1-u,v,1-v])
        shade=1-.18*np.exp(-d*48)-.04*(1-u)
        return (x+.1462*(u-.5),0*u-.5015,z+.1462*(v-.5)),shade[:,None]*[252,231,224],(u,v)
    grid('Framed print',40,40,print_uv,'photo')

floor()
backdrop()
furniture()
import summer_room, summer_table, summer_sofa, summer_ottoman, summer_palms
summer_room.build(mesh,grid,box)
for part in (summer_table,summer_sofa,summer_ottoman,summer_palms):
    print(part.__name__,flush=True)
    part.build(mesh)

cam = bpy.data.cameras.new('Default')
sc.camera = bpy.data.objects.new('Default',cam)
sc.collection.objects.link(sc.camera)
cam.lens = 2100*36/1920
cam.shift_y = -130/1920
sc.camera.location = (0,-12.444,1.6)
sc.camera.rotation_euler = (pi/2,0,0)
bpy.context.view_layer.update()
(root/'models/30.json').write_text(json.dumps(dict(camera=camera_meta(sc)),indent=2)+'\n')
bpy.ops.export_scene.gltf(filepath=str(root/'models/30.glb'),export_format='GLB',
                          export_normals=False,export_vertex_color='ACTIVE')
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'blender/30.blend'),compress=True)
