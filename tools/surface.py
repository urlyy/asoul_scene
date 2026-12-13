"""Build one world-space proxy for a Cycles surface bake. No viewer or source
camera is used for shading. Large triangles get private padded UV islands.
On dense details one texel per triangle is accumulated into vertex colors.
"""
from pathlib import Path
import time, math, os
import numpy as np
import bpy

from blender_scene import configure_cycles

WIDTH = int(os.getenv('ATLAS_WIDTH', '4096'))
HEIGHT = int(os.getenv('ATLAS_HEIGHT', '4096'))
PAD = 3
# The night sets need more samples than the mostly painted or emissive sets.
QUALITY = {'2':64,'3':32,'6':48,'9':16,'11':32,'12':24,'13':64,'14':32,'17':48,'19':48,'20':48}
def log(*args):
    print('SURFACE', round(time.perf_counter(),2), *args, flush=True)

def get(items, name, n, dtype=np.float32):
    a = np.empty(len(items)*n,dtype=dtype)
    items.foreach_get(name,a)
    return a.reshape(-1,n)

def length(x):
    return np.sqrt(np.einsum('ij,ij->i',x,x))

def islands(xyz, tri, focus, priority):
    """Map the longest edge to the base of a triangle. Distribute texels by
    surface area and distance from the navigable part of the set, including
    surfaces on the backs of objects. No visibility or frustum rejection."""
    n = len(tri)
    base = np.empty(n,np.int32)
    shape = np.empty((n,3),np.float32)
    for i in range(0,n,250000):
        j=min(n,i+250000)
        v=xyz[tri[i:j]]
        d=np.roll(v,-1,axis=1)-v
        side=np.einsum('ijk,ijk->ij',d,d)
        k=base[i:j]=np.argmax(side,axis=1)
        row=np.arange(len(k))
        u=d[row,k]
        w=-d[row,(k+2)%3]
        a=np.sqrt(np.maximum(1e-14,side[row,k]))
        b=length(np.cross(u,w))/a
        f=np.einsum('ij,ij->i',u,w)/(a*a)
        # A wall close to the navigation volume needs finer sampling than
        # the sky dome. Sampling density is independent of camera orientation.
        extent=np.maximum(0,np.maximum(v.min(axis=1)-focus,focus-v.max(axis=1)))
        scale=1/np.maximum(3., length(extent))
        shape[i:j,0]=np.minimum(a*scale,2.4)
        shape[i:j,1]=np.minimum(b*scale,2.4)
        shape[i:j,2]=np.clip(f,0.,1.)
    shape[:,:2]*=priority[:,None]
    area=shape[:,0]*shape[:,1]
    room=(HEIGHT-math.ceil(n/WIDTH)-16)*WIDTH
    if room<=0: raise RuntimeError('Too many faces for atlas')
    lo,hi=0.,1500.
    for _ in range(15):
        density=(lo+hi)*.5
        test=shape[:,:2]*density
        mask=(area*density*density>50)&(test[:,1]>1.75)
        cost=np.prod(np.ceil(test[mask])+2*PAD+1,axis=1).sum()
        if cost < room*.84: lo=density
        else: hi=density
    density=lo
    for _ in range(12):
        large=np.flatnonzero((area*density*density>50)&(shape[:,1]*density>1.75))
        dims=np.ceil(shape[large,:2]*density).astype(np.int32)+2*PAD+1
        order=np.argsort(-dims[:,1],kind='stable')
        origin=np.zeros((len(dims),2),np.float32)
        x=y=h=0
        for q in order:
            w0,h0=dims[q]
            if x+w0>WIDTH:
                y+=h
                x=h=0
            if x==0: h=h0
            origin[q,0]=x
            origin[q,1]=y
            x+=w0
        if y+h+2*PAD+math.ceil((n-len(large))/WIDTH)<=HEIGHT: break
        density*=.915
    else: raise RuntimeError('Could not fit UV islands')
    height=max(16,int(y+h+PAD))
    flags=np.ones(n,bool)
    flags[large]=False
    small=np.flatnonzero(flags)
    uv=np.empty((n,3,2),np.float32)
    r=np.arange(len(small))
    uv[small]=np.stack([r%WIDTH,r//WIDTH+height+PAD],axis=1)[:,None]+np.array(
        [[.03,.22],[.97,.22],[.50,.99]],np.float32)
    k=base[large]
    start=origin+PAD+.5
    size=dims-2*PAD-1
    uv[large,k]=start
    uv[large,(k+1)%3]=start+size*[1,0]
    uv[large,(k+2)%3]=start+size*np.stack([shape[large,2],np.ones(len(k))],axis=1)
    uv/=np.array([WIDTH,HEIGHT],np.float32)
    log('atlas',WIDTH,HEIGHT,'detail',len(small),'islands',len(large),'rows',height,'density',round(density))
    return uv,small,large,height

def proxy_material(material, image):
    mat=material.copy()
    if not mat.node_tree:
        mat.use_nodes=True
    tree=mat.node_tree
    def rewire(socket, name, output='Vector'):
        if not socket.is_linked: return
        attr=tree.nodes.new('ShaderNodeAttribute')
        attr.attribute_name=name
        for link in list(socket.links):
            tree.links.new(attr.outputs[output], link.to_socket)
    for node in list(tree.nodes):
        node.select=False
        if node.type=='TEX_COORD':
            rewire(node.outputs['Generated'],'OriginalBounds')
            if not node.object: rewire(node.outputs['Object'],'OriginalPosition')
        elif node.type=='OBJECT_INFO':
            rewire(node.outputs['Color'],'OriginalTint','Color')
        elif node.type=='VERTEX_COLOR':
            node.layer_name='Paint'
        elif node.type=='UVMAP':
            node.uv_map='OriginalUV'
        elif node.type=='ATTRIBUTE' and node.attribute_type=='GEOMETRY':
            if node.attribute_name in ('光泽','星色','Lumen','Wash','Dusk','DeepButtons'):
                node.attribute_name='Paint'
    target=tree.nodes.new('ShaderNodeTexImage')
    target.image=image
    target.select=True
    tree.nodes.active=target
    return mat

def configure_bake(scene):
    configure_cycles(scene)
    code=Path(bpy.data.filepath).stem
    scene.cycles.samples=int(os.getenv('SURFACE_SAMPLES',QUALITY.get(code,12)))
    scene.cycles.sample_clamp_indirect=2.
    scene.cycles.max_bounces=3
    scene.cycles.use_denoising=False
    scene.cycles.use_adaptive_sampling=False
    scene.render.bake.use_clear=True


class Surface:
    def __init__(self):
        self.blocks=[]
        self.materials={}
        self.count=0

    def collect(self,mesh,points,triangles,mat_index,slots,matrices,tints,sampled):
        """Copy evaluated geometry and procedural shader inputs before the
        dependency graph is released. Original objects still trace shadows."""
        idx=np.array([self.materials.setdefault(mat,len(self.materials)) for mat in slots],np.int32)
        if mat_index is None:
            mi=np.full(len(triangles),idx[0],np.int32)
        else:
            mi=idx[mat_index]
        active=mesh.uv_layers.active
        loops=None if sampled else get(mesh.loop_triangles,'loops',3,np.int32)
        orig_uv=get(active.data,'uv',2)[loops] if active and not sampled else None
        smooth=get(mesh.loop_triangles,'use_smooth',1,bool).ravel() if not sampled else np.ones(len(triangles),bool)
        paint=None
        source_vertices=None
        color=mesh.color_attributes.active_color
        if color is None and len(mesh.color_attributes): color=mesh.color_attributes[0]
        if color and len(color.data):
            c=get(color.data,'color',4)
            if color.domain=='POINT':
                paint=c[sampled[0]] if sampled else c
            elif loops is not None:
                paint=np.ones((len(points),4),np.float32)
                ids=triangles.ravel()
                corners=c[loops.ravel()]
                paint[ids]=corners
                if not np.array_equal(paint[ids],corners):
                    # Adjacent panels can share a vertex but have distinct
                    # paint and illumination. Keep those seams both in the
                    # bake proxy and when aggregating small faces for glTF.
                    keys=np.column_stack((ids,corners.view(np.int32)))
                    _,first,remap=np.unique(keys,axis=0,return_index=True,return_inverse=True)
                    source_vertices=ids[first]
                    points=points[source_vertices]
                    paint=corners[first]
                    triangles=remap.astype(np.int32).reshape(-1,3)
        attrs={}
        for attr in mesh.attributes:
            if attr.domain=='POINT' and attr.data_type in ('FLOAT','FLOAT_VECTOR') and attr.name in ('sakura','水深','星核半径向量','WaveTime','Diffusion'):
                values=get(attr.data,'value',1) if attr.data_type=='FLOAT' else get(attr.data,'vector',3)
                if source_vertices is not None:
                    values=values[source_vertices]
                attrs[attr.name]=values[sampled[0]] if sampled else values
        for matrix,tint in zip(matrices,tints):
            mx=np.asarray(matrix,np.float32)
            xyz=points @ mx[:3,:3].T+mx[:3,3]
            flip=np.linalg.det(mx[:3,:3])<0
            tri=triangles[:,::-1] if flip else triangles
            tex=orig_uv[:,::-1] if flip and orig_uv is not None else orig_uv
            self.blocks.append((xyz,tri+self.count,mi,smooth,points,tex,paint,tint,attrs))
            self.count+=len(points)

    def bake(self,scene,folder):
        log('proxy',self.count,'vertices',len(self.blocks),'objects',len(self.materials),'materials')
        def col(index): return np.concatenate([b[index] for b in self.blocks])
        xyz,tri,mi=col(0),col(1),col(2)
        mesh=bpy.data.meshes.new('Surface samples')
        mesh.vertices.add(len(xyz))
        mesh.vertices.foreach_set('co',xyz.ravel())
        mesh.loops.add(tri.size)
        mesh.loops.foreach_set('vertex_index',tri.ravel())
        mesh.polygons.add(len(tri))
        mesh.polygons.foreach_set('loop_start',np.arange(0,tri.size,3,dtype=np.int32))
        mesh.polygons.foreach_set('use_smooth',col(3))
        mesh.update(calc_edges=True)
        image=bpy.data.images.new('Cycles atlas',width=WIDTH,height=HEIGHT,float_buffer=True,alpha=True)
        for mat in self.materials:
            mesh.materials.append(proxy_material(mat,image))
        mesh.polygons.foreach_set('material_index',mi)
        def attribute(name,a):
            kind,key={1:('FLOAT','value'),3:('FLOAT_VECTOR','vector'),4:('FLOAT_COLOR','color')}[a.shape[1]]
            attr=mesh.attributes.new(name,kind,'POINT')
            attr.data.foreach_set(key,np.ascontiguousarray(a,np.float32).ravel())
        attribute('OriginalPosition',col(4))
        def bounds(p):
            mn=p.min(axis=0)
            return (p-mn)/np.maximum(1e-7,p.max(axis=0)-mn)
        attribute('OriginalBounds',np.concatenate([bounds(b[4]) for b in self.blocks]))
        attribute('OriginalTint',np.concatenate([np.broadcast_to(b[7],(len(b[0]),4)) for b in self.blocks]))
        if any(b[6] is not None for b in self.blocks):
            attribute('Paint',np.concatenate([b[6] if b[6] is not None else np.ones((len(b[0]),4),np.float32) for b in self.blocks]))
        extra={key:a.shape[1] for b in self.blocks for key,a in b[8].items()}
        for key,n in extra.items():
            attribute(key,np.concatenate([b[8][key] if key in b[8] else np.zeros((len(b[0]),n),np.float32) for b in self.blocks]))
        data=np.concatenate([b[5] if b[5] is not None else np.zeros((len(b[1]),3,2),np.float32) for b in self.blocks])
        self.blocks.clear()
        orig=mesh.uv_layers.new(name='OriginalUV',do_init=False)
        orig.data.foreach_set('uv',data.ravel())
        del data
        focus=np.array(scene.camera.matrix_world.translation,np.float32)
        # A dense, gently curved sheet still needs a continuous pattern at
        # close range. Prioritise those faces over featureless background.
        priority=np.array([4.5 if any(tag in m.name for tag in ('柠檬苏打','草莓牛乳','蓝灰石材｜正面')) else 1.
                           for m in self.materials],np.float32)
        if Path(bpy.data.filepath).stem == '9':
            # The lectern is 14 m from the opening camera. Resolve its fine
            # vertical veneer and the narrow painted lip of the blue dais.
            for mat, slot in self.materials.items():
                if mat.name.startswith('讲桌 | '):
                    priority[slot] = 12.
                elif mat.name == '地台  /  哑光靛蓝漆':
                    priority[slot] = 3.
        uv,small,large,rows=islands(xyz,tri,focus,priority[mi])
        layer=mesh.uv_layers.new(name='Lightmap',do_init=False)
        layer.data.foreach_set('uv',uv.ravel())
        mesh.uv_layers['OriginalUV'].active_render=True
        mesh.uv_layers.active_index=1
        mesh.update()
        obj=bpy.data.objects.new('Atlas receiver',mesh)
        scene.collection.objects.link(obj)
        for key in ('diffuse','glossy','shadow','volume_scatter','transmission'):
            setattr(obj,'visible_'+key,False)
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active=obj
        bpy.context.view_layer.update()
        configure_bake(scene)
        code=Path(bpy.data.filepath).stem
        log('bake start',scene.cycles.samples,scene.view_settings.view_transform,scene.view_settings.exposure)
        result=bpy.ops.object.bake(type='COMBINED',pass_filter={'DIFFUSE','EMIT','DIRECT','INDIRECT','GLOSSY'},
                                   target='IMAGE_TEXTURES',margin=PAD,margin_type='EXTEND',use_clear=True,
                                   use_selected_to_active=False,uv_layer='Lightmap')
        if 'FINISHED' not in result: raise RuntimeError('Cycles did not finish')
        log('bake done')
        pixels=np.empty(WIDTH*HEIGHT*4,np.float32)
        image.pixels.foreach_get(pixels)
        pixels=pixels.reshape(HEIGHT,WIDTH,4)
        detail=pixels[rows+PAD:].reshape(-1,4)[:len(small),:3].copy()
        log('detail linear',np.percentile(detail.max(axis=1),[0,10,50,90,99,100]))
        if not np.isfinite(detail).all(): np.nan_to_num(detail,copy=False)
        settings=scene.render.image_settings
        settings.file_format='JPEG'
        settings.quality=98
        settings.color_mode='RGB'
        settings.color_depth='8'
        chart=bpy.data.images.new('Web surface',width=WIDTH,height=rows,float_buffer=True,alpha=False)
        if os.getenv('SURFACE_DENOISE','1' if code in {'2', '6', '11', '12', '13', '14', '17', '19', '20'} else '0')=='1':
            denoise(pixels[:rows])
        if folder.name=='stage':
            rgb=pixels[:rows,:,:3]
            rgb/=np.maximum(1.,rgb.max(axis=2,keepdims=True))
        chart.pixels.foreach_set(pixels[:rows].ravel())
        chart.save_render(filepath=str(folder/'atlas.jpg'),scene=scene)
        log('saved atlas')
        xyz=xyz[:,[0,2,1]]*np.array([1,1,-1],np.float32)
        tex=uv[large].copy()
        tex[:,:,1]=1-tex[:,:,1]*HEIGHT/rows
        return xyz,tri,mi,small,large,detail,tex

def denoise(pixels):
    """Use Blender's bundled Open Image Denoise on UV islands only.
    Separate vertex samples have no spatial neighbourhood in this image."""
    import ctypes as ct
    library=Path(bpy.app.binary_path).parent/'blender.shared'/'OpenImageDenoise.dll'
    if not library.exists(): return
    api=ct.CDLL(str(library))
    ptr,size=ct.c_void_p,ct.c_size_t
    def bind(method,restype,*args):
        func=getattr(api,'oidn'+method)
        func.argtypes=args
        func.restype=restype
        return func
    # CPU device accepts the host array directly, without a GPU buffer copy.
    device=bind('NewDevice',ptr,ct.c_int)(1)
    if not device: return
    bind('CommitDevice',None,ptr)(device)
    filt=bind('NewFilter',ptr,ptr,ct.c_char_p)(device,b'RT')
    if filt:
        height,width,_=pixels.shape
        setimage=bind('SetSharedFilterImage',None,ptr,ct.c_char_p,ptr,ct.c_int,size,size,size,size,size)
        for key in [b'color',b'output']:
            setimage(filt,key,pixels.ctypes.data,3,width,height,0,16,width*16)
        bind('SetFilterBool',None,ptr,ct.c_char_p,ct.c_bool)(filt,b'hdr',True)
        bind('CommitFilter',None,ptr)(filt)
        bind('ExecuteFilter',None,ptr)(filt)
        bind('ReleaseFilter',None,ptr)(filt)
    error=ct.c_char_p()
    err=bind('GetDeviceError',ct.c_int,ptr,ct.POINTER(ct.c_char_p))(device,ct.byref(error))
    if err: log('OIDN unavailable',error.value)
    else: log('filtered atlas')
    bind('ReleaseDevice',None,ptr)(device)
