"""Smooth, view-independent cloth shading for the embroidered rabbit in scene 17."""
import numpy as np


def matches(obj):
    return (obj.parent and obj.parent.name == '桃桃兔 • 刺绣玩偶'
            and len(obj.material_slots) == 1 and obj.material_slots[0].material
            and obj.material_slots[0].material.name.startswith('布艺 | '))


def _shade(name, swatch, point, normal):
    """Shade in the toy's local coordinates, with +Z up and -Y forward.

    Broad, wrapped light keeps the stuffed forms round even in shadow. Use
    the source's dyed fabric colors, including the individual thread colors.
    """
    x, y, z = point.T
    nx, ny, nz = normal.T
    key = np.clip(.08*nx - .835*ny + .545*nz, -1., 1.)
    light = .5 + .5*key*(1.24 - .24*key**2)
    tint = np.array([.326, .244, .234]) + light[:,None]*[.624, .625, .565]
    tint += np.maximum(0, .11*nx - .95*ny + .29*nz)[:,None]**9 * [.012,.018,.021]
    # Gentle contact shadows. Positions are in metres relative to the toy
    # root, so the occlusion stays attached to the stitching from all sides.
    def spot(a, b):
        return np.exp(-(a*a + b*b))
    ao = np.ones_like(x)
    if name == '圆脸':
        front = np.clip(-y*25, 0, 1)
        ao -= front*(.27*spot((abs(x)-.077)/.022,(z-.530)/.028)
                    +.33*spot(x/.016,(z-.517)/.012)
                    +.18*spot(x/.028,(z-.492)/.010))
        ao -= .29*spot(x/.095,(z-.353)/.041)
        ao -= .20*spot((abs(x-.022)-.060)/.046,(y-.104)/.039)*(z>.60)
    elif name in ('长耳朵','内耳贴布','贴布滚边'):
        ao -= .31*np.exp(-np.maximum(0,z-.633)/.048)
        if name != '长耳朵':
            tint *= [1.03,.93,.90]
        if name == '贴布滚边':
            ao *= .77
    elif name == '绣眼外沿':
        ao *= .76
    elif name == '手臂':
        ao -= .38*spot((abs(x)-.073)/.054,y/.11)
        ao *= 1 - .29*np.clip(y*14+.58,0,1) - .40*np.maximum(0,-nz)
    elif name == '小腿':
        # The legs are under the skirt, behind the shoes.
        ao *= .19 + .10*np.clip((-y-.15)*15,0,1)
    elif name == '橘色软鞋':
        tint *= [1.02,.91,.80]
        ao -= .58*np.exp(-np.maximum(0,z-.021)/.040)
        ao *= 1 - .37*np.clip((y+.244)*14,0,1)
        ao *= 1 - .19*spot(x/.046,(z-.092)/.068)
    elif name == '桃色连衣裙':
        tint *= [1.03,.94,.92]
        ao -= .31*np.exp(-np.maximum(0,.374-z)/.038)
        ao -= .43*spot((abs(x)-.125)/.050,(y+.012)/.080)
        ao -= .20*spot(x/.055,(z-.311)/.014)*np.clip(-y*22,0,1)
    elif name in ('弧摆纱裙','弧摆纱沿'):
        tint *= [1.,.95,.90]
        ao -= .33*spot((abs(x)-.090)/.062,(z-.128)/.042)*np.clip(-y*15,0,1)
        ao -= .33*spot((abs(x)-.173)/.059,(z-.273)/.061)
        ao -= .14*np.exp(-np.maximum(0,.278-z)/.010)
        ao *= 1 - .27*np.clip((.19-z)/.11,0,1)
    elif name in ('珠绣','花边领','花边领 • 蕾丝'):
        ao *= .76 if name == '花边领' else .92
    # The backrest and right arm of the sofa enclose the lower body.
    if z.max() < .43:
        ao *= 1 - .32*np.clip(6*y+.36,0,1) - .24*np.clip(12*(x-.143),0,1)
    rgb = np.asarray(swatch[:3]) * (tint * ao[:,None])**2.2
    return np.rint(np.clip(rgb,0,1)*65535).astype(np.uint16)


def part(obj, matrix):
    """Keep the evaluated geometry, including converted Bézier stitching."""
    mesh = obj.data
    mesh.calc_loop_triangles()
    points = np.empty((len(mesh.vertices),3),np.float32)
    normals = np.empty_like(points)
    indices = np.empty((len(mesh.loop_triangles),3),np.int32)
    mesh.vertices.foreach_get('co',points.ravel())
    mesh.vertices.foreach_get('normal',normals.ravel())
    mesh.loop_triangles.foreach_get('vertices',indices.ravel())
    local = np.asarray(obj.parent.matrix_world.inverted() @ matrix, dtype=np.float32)
    xyz = points @ local[:3,:3].T + local[:3,3]
    normals = normals @ np.linalg.inv(local[:3,:3])
    normals /= np.maximum(1e-8,np.linalg.norm(normals,axis=1,keepdims=True))
    colors = _shade(obj.name.split('.')[0],obj.material_slots[0].material.diffuse_color,xyz,normals)
    world = np.asarray(matrix,dtype=np.float32)
    pos = (points @ world[:3,:3].T + world[:3,3])[:,[0,2,1]]
    pos[:,2] *= -1
    return pos,indices.astype(np.uint32),None,colors,None,None
