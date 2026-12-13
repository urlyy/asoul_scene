"""Bake the two aggregate scales in scene 3 independently of the long road."""
import bpy
import numpy as np


def periodic(pixels, width):
    # Crossfade the overscan along both axes for a seamless two-metre repeat.
    result = pixels.copy()
    for axis in (0, 1):
        p = result.swapaxes(axis, 0)
        extra = len(p) - width
        t = (np.arange(extra, dtype=np.float32)[:, None] + .5) / extra
        fade = t*t*(3-2*t)
        p[:extra] = p[:extra]*fade + p[width:]*(1.-fade)
        result = p[:width].swapaxes(axis, 0)
    return result


def bake_grain(scene, folder):
    mat = next(m for m in bpy.data.materials if '细石沥青' in m.name).copy()
    tree = mat.node_tree
    grain = next(n for n in tree.nodes if n.type == 'MIX_RGB' and
                 all(s.is_linked and s.links[0].from_node.type == 'VALTORGB'
                     for s in list(n.inputs)[1:3]))
    emission = tree.nodes.new('ShaderNodeEmission')
    out = next(n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
    tree.links.new(grain.outputs[0], emission.inputs[0])
    tree.links.new(emission.outputs[0], out.inputs['Surface'])
    width, size = 1024, 1152
    tile = bpy.data.images.new('Asphalt grain', width=size, height=size, float_buffer=True)
    sample = tree.nodes.new('ShaderNodeTexImage')
    sample.image = tile
    tree.nodes.active = sample
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.mesh.primitive_plane_add(size=2.*size/width, location=(0,0,0))
    plane = bpy.context.object
    plane.data.materials.append(mat)
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 1
    try:
        result = bpy.ops.object.bake(type='EMIT', target='IMAGE_TEXTURES', margin=0,
                                     use_clear=True, use_selected_to_active=False)
        if 'FINISHED' not in result:
            raise RuntimeError('Could not bake asphalt grain')
        pixels = np.empty((size,size,4),np.float32)
        tile.pixels.foreach_get(pixels.ravel())
        grain = periodic(pixels[:,:,0],width)
        if grain.std() < .01:
            raise ValueError('Asphalt bake unexpectedly flat')
        # Fit the light flecks into sRGB and restore the gain on the vertices.
        rgb = np.clip(.5*grain/grain.mean(),.004,1.)
        packed = np.ones((width,width,4),np.float32)
        packed[:,:,:3] = (1.055*rgb**(1/2.4)-.055)[:,:,None]
        tex = bpy.data.images.new('Aggregate',width=width,height=width,alpha=False)
        tex.pixels.foreach_set(packed.ravel())
        tex.update()
        tex.file_format = 'JPEG'
        tex.save(filepath=str(folder/'asphalt.jpg'),quality=97,save_copy=True)
        bpy.data.images.remove(tex)
    finally:
        bpy.data.objects.remove(plane,do_unlink=True)
        bpy.data.materials.remove(mat)
        bpy.data.images.remove(tile)
