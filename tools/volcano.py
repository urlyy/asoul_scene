"""Scene 14's rock finishes, volume shells and transparent emission.

Retain the Blender UVs and world-space mesh transforms. No screenshot,
billboard, camera texture or projection matrix is used.
"""
import bpy
import numpy as np

from blender_scene import configure_cycles
from surface import get


def bake_floor(scene, folder, obj):
    """The two highly tessellated sheets have their own non-overlapping UVs.
    Bake the original procedural chain there instead of one sample per face.
    """
    mat = obj.active_material
    src = next(n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE')
    width, height = (2304, 1660) if src.size[0] > src.size[1] else (960, 2926)
    name = src.name.split()[0] + '-rock.jpg'
    target = bpy.data.images.new(name, width=width, height=height, float_buffer=True, alpha=False)
    tree = mat.node_tree
    sample = tree.nodes.new('ShaderNodeTexImage')
    sample.image = target
    tree.nodes.active = sample
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    configure_cycles(scene)
    scene.cycles.samples = 12
    scene.cycles.max_bounces = 2
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.sample_clamp_indirect = 2.
    result = bpy.ops.object.bake(type='COMBINED', pass_filter={'EMIT','DIRECT','INDIRECT','GLOSSY'},
                                 target='IMAGE_TEXTURES', margin=3, use_clear=True,
                                 use_selected_to_active=False, uv_layer=obj.data.uv_layers.active.name)
    if 'FINISHED' not in result:
        raise RuntimeError('Cannot bake ' + obj.name)
    settings = scene.render.image_settings
    settings.file_format = 'JPEG'
    settings.quality = 96
    settings.color_mode = 'RGB'
    target.save_render(filepath=str(folder / name), scene=scene)
    tree.nodes.remove(sample)
    bpy.data.images.remove(target)
    return name


class Volcano:
    def __init__(self, scene, folder, materials, groups):
        self.folder, self.materials, self.groups = folder, materials, groups
        self.ids = {}
        self.floors = {}
        for obj in scene.objects:
            mat = obj.active_material
            if mat and mat.name.startswith('熔斑流纹岩 · '):
                self.floors[mat.name] = bake_floor(scene, folder, obj)

    def index(self, key, **props):
        if key not in self.ids:
            info = dict(color=[1,1,1], strength=1., unlit=True, cutout=False,
                        surface=False, glow=1., alpha=1.)
            info.update(props)
            self.ids[key] = len(self.materials)
            self.materials.append(info)
        return self.ids[key]

    def add(self, slots, mesh, points, triangles, matrices):
        if len(slots) != 1 or not slots[0]:
            return False
        mat = slots[0]
        colors = None
        if mat.name in self.floors:
            idx = self.index(mat.name, file=self.floors[mat.name])
            uv = np.zeros((len(points),2),np.float32)
            uv[get(mesh.loops,'vertex_index',1,np.int32).ravel()] = get(mesh.uv_layers.active.data,'uv',2)
            uv[:,1] = 1. - uv[:,1]
        elif mat.name.startswith('炽斑 · '):
            # Layer-weight emitters keep their individual intensity and colour.
            # A single mesh batch still draws all 120 original closed shells.
            nodes = mat.node_tree.nodes
            emission = next(n for n in nodes if n.type == 'EMISSION')
            mult = emission.inputs['Strength'].links[0].from_node
            exponent = mult.inputs[0].links[0].from_node.inputs[1].default_value
            uv = np.tile(np.float32([mult.inputs[1].default_value, exponent]),(len(points),1))
            rgb = np.asarray(emission.inputs['Color'].default_value[:3])
            colors = np.tile(np.rint(255*rgb).astype(np.uint8),(len(points),1))
            idx = self.index('halo', alpha=.01, volcano={'type':'halo'})
        elif mat.name.startswith('硫烟 · '):
            node = next(n for n in mat.node_tree.nodes if n.type == 'PRINCIPLED_VOLUME')
            rgb = node.inputs['Emission Color'].default_value[:3]
            strength = node.inputs['Emission Strength'].links[0].from_node.inputs[1].default_value
            density = node.inputs['Density'].links[0].from_node.inputs[1].default_value
            tint = [v*strength/density for v in rgb]
            uv = np.tile(np.float32([np.ptp(points[:,2])*.5, density]), (len(points),1))
            idx = self.index('smoke', alpha=.08, color=tint, volcano={'type':'smoke'})
        else:
            return False
        for m in matrices:
            mx = np.asarray(m,np.float32)
            xyz = points @ mx[:3,:3].T + mx[:3,3]
            xyz = xyz[:,[0,2,1]] * np.float32([1,1,-1])
            self.groups[(idx,-1,True,colors is not None)].append(
                (xyz,triangles.astype(np.uint32),uv,colors,None,None))
        return True

    def capture_uv(self, surface):
        # Each of these objects has one continuous paint coordinate per vertex.
        self.paint_uv = np.zeros((surface.count,2),np.float32)
        for _,faces,_,_,_,tex,*_ in surface.blocks:
            if tex is not None:
                self.paint_uv[faces] = tex
        self.paint_uv[:,1] = 1. - self.paint_uv[:,1]

    def rock_layers(self, surface, xyz, tri, mi, small, large, detail, tex, powers):
        """Retain the original three masked mineral layers. The Cycles base
        still provides light, shadow and tone on all faces, including backs.
        """
        layers = {}
        for mat, slot in surface.materials.items():
            nodes = mat.node_tree.nodes
            src = next((n.image for n in nodes if n.type=='TEX_IMAGE' and n.extension=='CLIP'),None)
            if not src or not src.packed_file:
                continue
            mix = next(n for n in nodes if n.type=='MIX_SHADER')
            weight = mix.inputs[0].links[0].from_node.inputs[1].default_value
            strength = mix.inputs[2].links[0].from_node.inputs[1].default_value
            layers.setdefault((src, weight, strength),[]).append(slot)
        if not layers:
            return
        radiance = np.empty((len(tri),3),np.float32)
        radiance[small] = detail
        atlas = bpy.data.images['Web surface']
        width,height = atlas.size
        samples = np.empty(len(atlas.pixels),np.float32)
        atlas.pixels.foreach_get(samples)
        coords = tex.mean(axis=1)
        x = np.clip((coords[:,0]*width).astype(int),0,width-1)
        y = np.clip(((1-coords[:,1])*height).astype(int),0,height-1)
        radiance[large] = samples.reshape(height,width,4)[y,x,:3]
        del samples
        for (image,weight,strength),slots in layers.items():
            filename = image.name.split()[0] + '-mineral.png'
            (self.folder / filename).write_bytes(image.packed_file.data)
            finish = dict(type='stone',weight=weight,strength=strength)
            idx = self.index(filename, file=filename, volcano=finish)
            mask = np.isin(mi,slots)
            used,remap = np.unique(tri[mask].ravel(),return_inverse=True)
            count = np.bincount(remap)
            color = np.stack([np.bincount(remap,weights=np.repeat(c,3))/count
                              for c in radiance[mask].T],axis=1)
            rgb = np.rint(np.clip(color,0.,1.)*255).astype(np.uint8)
            self.groups[(idx,-1,True,True)].append(
                (xyz[used],remap.astype(np.uint32).reshape(-1,3),self.paint_uv[used],rgb,None,None))
            powers[slots] = -1.
