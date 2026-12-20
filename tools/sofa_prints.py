"""Scene 17's upholstered sofa, soft toy, pillow prints and shelf photos."""
import numpy as np
from mathutils.kdtree import KDTree
from surface import get


PRINTS = {'织锦 | 格纹红':'red', '织锦 | 冬青绿':'green', '布艺 | 插画印花':'art'}
# Linear light on the two prints, sampled from the original room lighting.
PHOTO_LIGHT = {'藏书 | 桌上相片 1': [.64, .51, .44], '藏书 | 桌上相片 2': [.69, .53, .43]}
SOFA = {'奶杏皮革', '压缝 · 奶杏线', '深摩卡 · 哑光皮革', '暖灰 · 拉丝合金',
        '布艺 | 草莓绒', '布艺 | 草莓籽', '布艺 | 草莓缝线', '布艺 | 叶绿色呢'}


def _fade(value):
    u = np.clip(value, 0., 1.)
    return u*u*(3-2*u)


def _bell(value):
    return np.exp(-value*value)


def _point_tree(samples):
    tree = KDTree(sum(map(len,samples)))
    for i,p in enumerate(np.concatenate(samples)):
        tree.insert(p,i)
    tree.balance()
    return tree


def contact_shadows(objects, plush):
    """Build a distance field from the evaluated throws and stuffed toys.
    Include the rabbit's shoes and hanging limbs in their actual positions.
    """
    samples = [p[:,[0,2,1]]*[1,-1,1] for p,*_ in plush]
    hems = []
    for key,(name,mesh,matrices,_) in objects.items():
        if name.startswith('窗边') or len(key[3]) != 1:
            continue
        mat = key[3][0]
        if not mat or (mat.name not in PRINTS and mat.name != '布艺 | 草莓绒'):
            continue
        points = get(mesh.vertices,'co',3)
        for matrix in matrices:
            mx = np.asarray(matrix,np.float32)
            xyz = points @ mx[:3,:3].T + mx[:3,3]
            samples.append(xyz)
            if PRINTS.get(mat.name) == 'red' and name.startswith('格纹腰枕'):
                hems.append(xyz[xyz[:,2] < .565])
    tree = _point_tree(samples)
    hem_tree = _point_tree(hems) if hems else None
    def shadow(xyz, seat_top):
        x,y,z = xyz.T
        near = (z>.35) & (y>.11) & (abs(x)<1.88)
        distance = np.full(len(x),1.,np.float32)
        distance[near] = [tree.find(p)[2] for p in xyz[near]]
        shade = .53*np.exp(-distance/.037)
        # The two low bolsters block the light along their rolled fronts.
        # Follow the actual footprint, including the lifted end corners.
        if seat_top and hem_tree is not None:
            seat = near & (y > .28)
            gap = np.array([hem_tree.find(p)[2] for p in xyz[seat]])
            shade[seat] += .42*_bell(gap/.049)
        return shade
    return shadow


def _leather(name, xyz, normal, shadow):
    """Softbox falloff in the sofa's coordinates. The broad warm highlight
    on the rounded nose and the cool, filled contact shadows are visible
    from the front at 00:03 and from above at 03:37.5 and 03:52.5.
    """
    x,y,z = xyz.T
    nx,ny,nz = normal.T
    front = np.maximum(0., -ny)
    top = np.maximum(0., nz)
    key = _bell((x-.29)/1.28)
    if name.startswith('座垫'):
        # Rounded seam along the lower edge and a shallow pressed upper
        # welt. Following the mesh avoids thread/skin depth collisions.
        u = (abs(x-.013)-.872)/.867
        face = 161 + 485*(z-.345)
        face -= (27*_bell((z-.307)/.004) + 15*_bell((z-.4+.003*u*u)/.005))*front
        crown = 197 - 44*y
        light = face + (crown-face)*_fade(top)
        light += 23*key + 9*front*_bell((nz-.55)/.39)
        light *= 1 - .37*nx**2 - .24*np.maximum(ny,0) - .26*np.maximum(-nz,0)
        # Cushions settle against one another, the arms and the toys.
        contact = .26*np.exp(-abs(x-.013)/.027)
        contact += .54*np.exp(-np.maximum(0.,1.745-abs(x-.013))/.037)
        contact += .085*_fade((y-.32)/.3)
        contact += .39*_bell((x+1.59)/.185)*_bell((y-.56)/.146)
        contact += .29*_bell((x-1.42)/.254)*_bell((y-.4)/.161)
    elif name.startswith('侧扶手'):
        outer = _fade((abs(x)-1.734)/.25)
        light = 183 - 62*outer + 39*(z-.54)
        light += (182-light)*top + 23*front*_bell((nz-.51)/.46)
        light -= 17*y + 43*np.maximum(-nz,0) + 32*np.maximum(0,nx*np.sign(x))
        inner = _fade((1.76-abs(x))/.042)
        # Keep the horizontal crease soft even on its nearly vertical lip.
        light += inner*(10*_bell((z-.604)/.011) - 7*_bell((z-.618)/.006))
        contact = .19*np.exp(-np.maximum(z-.276,0)/.013)
        contact += inner*((.16+.28*_fade(y/.3))*_bell((z-.459)/.052)
                          + .11*_bell((y-.57)/.21)*_bell((z-.62)/.18))
        contact += .22*_fade((y-.74)/.16)
    else:
        # The long backrest is tucked behind four cushions and two toys.
        light = 185 + 16*key + 95*(z-.68) - 6*top - 53*np.maximum(ny,0.)
        light -= 8*_bell((z-.614)/.008)
        light -= 12*(_bell(x/.027) + _bell((abs(x)-.93)/.029))
        height = .71 + .14*_fade((.74-abs(x))/.16) + .11*_fade((abs(x)-1.3)/.2)
        contact = .14*_fade((height+.045-z)/.145) + .24*_fade((abs(x)-1.56)/.2)
    shade = np.clip(contact + shadow(xyz,name.startswith('座垫')),0,.84)
    rgb = np.stack([light,.757*light-6,.575*light-1],axis=1)
    return rgb*(1-shade[:,None]) + shade[:,None]*[52,36,49]


def _soft_toy(material, xyz, normal):
    x,y,z = xyz.T
    nx,ny,nz = normal.T
    if material == '布艺 | 叶绿色呢':
        key = .40*nx - .55*ny + .73*nz
        # The leaf tips are only a few millimetres thick. Wrap the light
        # around their edge, where opposite normals meet at grazing angles.
        green = .90 + _fade((z-.807)/.043)*(.35*_fade(.35+.63*key)-.25)
        return np.array([148,174,65])*green[:,None]
    # Follow the bent centreline of the six sewn panels. A soft wrap
    # across their joins avoids dark pinholes around the embroidered seeds.
    h = z-.47
    a, b, c = x+1.48+.137*h, y-.568-.06*h, .77*(h-.232)
    ray = (.39*a-.69*b+.61*c)/np.maximum(1e-7,np.sqrt(a*a+b*b+c*c))
    light = _fade((ray+.53)/1.62)
    light *= 1 - .16*_fade((.095-h)/.095) - .39*_fade((-a-.085)/.074)
    if material == '布艺 | 草莓籽':
        return np.array([166,68,39])*(.52+.48*light[:,None])
    join = 1 - np.cos(6*(np.arctan2(a,-b/.93)-.19))
    light -= .034*np.exp(-join*65)
    return np.array([102,46,32]) + light[:,None]*[150,75,46]


def _upholstery(name, material, xyz, normal, shadow):
    if material == '奶杏皮革':
        rgb = _leather(name,xyz,normal,shadow)
    elif material == '深摩卡 · 哑光皮革':
        x,y,z = xyz.T
        nx,ny,nz = normal.T
        # The narrow warm reflection follows the actual bevel on the rail.
        edge = _bell((z-.261)/.008)*_fade((.023-y)/.040)
        key = 1 - .28*np.maximum(0,ny) - .21*abs(nx) + .18*nz
        key += .35*_fade((z-.11)/.16)*_fade((.44-z)/.18)
        key -= .47*_fade((z-.266)/.008)*_fade((.4-z)/.1)
        rgb = key[:,None]*[43,25,22] + edge[:,None]*[54,42,27]
    elif material == '暖灰 · 拉丝合金':
        nx,ny,nz = normal.T
        key = np.maximum(0,.5*nx-.866*ny)
        rgb = np.array([71,52,47]) + (key*.5+key**10*.5)[:,None]*[97,74,51]
    else:
        rgb = _soft_toy(material,xyz,normal)
    # Swatches above are display RGB. glTF vertex colours are linear.
    srgb = np.clip(rgb/255.,0.,1.)
    linear = np.where(srgb<=.04045,srgb/12.92,((srgb+.055)/1.055)**2.4)
    return np.rint(linear*65535).astype(np.uint16)


def _cloth_light(kind, xyz, normal):
    # The illustration already includes some shading. Let the shape of the
    # cushion contribute more strongly to the two repeating plaid fabrics.
    x,y,z = xyz.T
    nx,ny,nz = normal.T
    window = x.mean() < -3.
    front = nx if window else -ny
    key = np.clip(.78*front + .62*nz, -1., 1.)
    direct = .5 + .5*key*(1.24 - .24*key**2)
    if kind == 'art':
        tint = np.array([1.,.994,.973])
        light = .53 + .49*direct
    else:
        tint = np.array([1.,.945,.855])
        light = .405 + (.565 if kind=='green' else .525)*direct
    # Contact with the seat, neighbouring pillows and the two stuffed toys.
    if kind == 'red' and not window:
        # Use the crown of the seat under the two bolsters. Light rolls
        # off across the last plaid stripe and into the underside.
        h = np.maximum(0.,z-.492)
        light *= 1 - .55*_bell(h/.044) - .075*_bell(h/.089)
    else:
        bottom = .005 if window else .451
        light *= 1 - .45*np.exp(-np.maximum(0,z-bottom)/.056)
    if window:
        light *= .76
    else:
        light *= 1 - .30*np.clip((y-.61)*5,0,1)
        if kind == 'red':
            light *= 1 - .33*np.exp(-((abs(x)-1.39)/.087)**2)
            light *= 1 - .26*np.exp(-((abs(x)-.65)/.068)**2)
    return np.rint(np.clip((tint*light[:,None])**2.2,0.,1.)*255).astype(np.uint8)


def collect(folder, materials, groups, ids, name, mat, mesh, points, triangles, matrices, shadow):
    if mat.name in PHOTO_LIGHT:
        # The atlas assigns only a handful of pixels to each small frame.
        # Keep both packed PNGs and the original UVs, including at close range.
        image = next(n.image for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image)
        if mat not in ids:
            (folder/image.name).write_bytes(image.packed_file.data)
            ids[mat] = len(materials)
            materials.append(dict(color=PHOTO_LIGHT[mat.name], file=image.name,
                                  strength=1., alpha=1., unlit=True, cutout=False, glow=1.))
        uv = np.empty((len(points),2),np.float32)
        uv[get(mesh.loops,'vertex_index',1,np.int32).ravel()] = get(mesh.uv_layers.active.data,'uv',2)
        uv[:,1] = 1-uv[:,1]
        margin = .5/np.asarray(image.size)
        np.clip(uv,margin,1-margin,out=uv)
        for matrix in matrices:
            mx = np.asarray(matrix,np.float32)
            xyz = points @ mx[:3,:3].T + mx[:3,3]
            pos = xyz[:,[0,2,1]]
            pos[:,2] *= -1
            groups[ids[mat],-1,True,False].append((pos,triangles.astype(np.uint32),uv,None,None,None))
        return
    kind = PRINTS.get(mat.name)
    if not kind and mat.name not in SOFA:
        return
    if not kind:
        if mat not in ids:
            idx = next((i for m,i in ids.items() if m.name in SOFA),len(materials))
            if idx == len(materials):
                materials.append(dict(color=[1,1,1],strength=1.,alpha=1.,unlit=True,
                                      surface=True,cutout=False,glow=1.))
            ids[mat] = idx
        # These sub-millimetre curves cross the skin repeatedly. The cushion
        # and fruit geometry already model the folds under the stitching.
        if name.startswith(('座垫前缘双线','扶手内侧压线','果实合缝')):
            return
    elif mat not in ids:
        image = next(n.image for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image)
        file = 'pillow-'+kind+'.png'
        (folder/file).write_bytes(image.packed_file.data)
        ids[mat] = len(materials)
        materials.append(dict(color=[1,1,1], file=file, strength=1., alpha=1.,
                              unlit=True, surface=False, cutout=False, glow=1.))
    uv = None
    if kind:
        uv = np.empty((len(points),2),np.float32)
        uv[get(mesh.loops,'vertex_index',1,np.int32).ravel()] = get(mesh.uv_layers['织纹 UV'].data,'uv',2)
        uv[:,1] = 1-uv[:,1]
    normals = get(mesh.vertices,'normal',3)
    for matrix in matrices:
        mx = np.asarray(matrix,np.float32)
        xyz = points @ mx[:3,:3].T + mx[:3,3]
        normal = normals @ np.linalg.inv(mx[:3,:3])
        normal /= np.maximum(1e-8,np.linalg.norm(normal,axis=1,keepdims=True))
        colors = _cloth_light(kind,xyz,normal) if kind else _upholstery(name,mat.name,xyz,normal,shadow)
        pos = xyz[:,[0,2,1]]
        pos[:,2] *= -1
        groups[ids[mat],-1,uv is not None,True].append((pos,triangles.astype(np.uint32),uv,colors,None,None))
