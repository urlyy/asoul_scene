"""Mesh batches in metres, X right, Y forwards, Z up. All paints are sRGB."""
from contextlib import contextmanager
from math import cos, sin, tau, pi, atan, degrees
from pathlib import Path
import json
import struct
import numpy as np
import cv2

ROOT = Path(__file__).resolve().parents[1]
groups = {}
profiles = {}
paints = {}
name = '31'
frame = None
lamps = []
step = 0.


def group(label, **profile):
    global name, step
    name = label
    if profile:
        profiles[label] = profile
    step = {'31 Timber stand':.088, '31 Canvas stands':.16,
            'Field rails':.18}.get(label, .132 if profile.get('lit') is True
                                   else .255 if label.startswith('House ') else 0.)


def rgb(c):
    if isinstance(c, str):
        return np.frombuffer(bytes.fromhex(c.lstrip('#')), 'u1').astype(float)
    return np.asarray(c, dtype=float)


@contextmanager
def transform(x, y, z, angle=0, scale=1, width=1, height=1):
    global frame
    old = frame
    a, b = scale*cos(angle), scale*sin(angle)
    matrix = np.array(((a*width, -b, 0), (b*width, a, 0), (0, 0, scale*height)))
    offset = np.array((x, y, z))
    if old is not None:
        matrix, offset = old[0] @ matrix, old[0] @ offset + old[1]
    frame = matrix, offset
    try:
        yield
    finally:
        frame = old


def paint(key, texture=None, mask=False):
    if key in paints:
        return
    data = None
    if texture is not None:
        image = np.clip(texture, 0, 255).astype(np.uint8)
        if mask:
            image = cv2.cvtColor(image, cv2.COLOR_RGBA2BGRA)
            data = cv2.imencode('.png', image, [cv2.IMWRITE_PNG_COMPRESSION, 4])[1]
        else:
            data = cv2.imencode('.jpg', image[:, :, 2::-1], [cv2.IMWRITE_JPEG_QUALITY, 95])[1]
    paints[key] = data, mask


paint('Paint')
paint('Opal')
paint('Lamp diffusion')


def _patch(xyz, colors, uvlist, idx, points, color, uv, nx, ny):
    """Bilinear sampling keeps shadow detail continuous across plank diagonals."""
    s,t = np.meshgrid(np.linspace(0,1,nx+1), np.linspace(0,1,ny+1))
    s,t = s.ravel(), t.ravel()
    weights = np.column_stack(((1-s)*(1-t),s*(1-t),s*t,(1-s)*t))
    base = len(xyz)
    xyz.extend(weights @ points)
    colors.extend(weights @ color)
    if uv is not None:
        uvlist.extend(weights @ uv)
    starts = base + np.arange(len(t)).reshape(ny+1,nx+1)[:-1,:-1].ravel()
    idx.extend((starts[:,None]+np.array([0,1,nx+2,0,nx+2,nx+1])).ravel())


def face(points, color, mat='Paint', uv=None):
    xyz, colors, uvlist, idx = groups.setdefault((name, mat), ([], [], [], []))
    if frame is not None:
        points = np.asarray(points) @ frame[0].T + frame[1]
    start = len(xyz)
    count = len(points)
    if isinstance(color, str):
        tint = [rgb(color)]*count
    elif isinstance(color[0], (list, tuple, np.ndarray, str)):
        tint = list(map(rgb, color))
    else:
        tint = [color]*count
    if step and count == 4 and mat not in ('Opal','Lamp diffusion'):
        p = np.asarray(points)
        edges = np.sum((p-p[[1,2,3,0]])**2,axis=1)
        # Long planks, cloth, plaster and tiles receive spatially sampled light.
        if edges.max() > (step*1.48)**2:
            nx,ny = np.maximum(1,np.rint(np.sqrt(np.maximum(edges[:2],edges[2:]))/step)).astype(int)
            return _patch(xyz,colors,uvlist,idx,p,tint,uv,nx,ny)
    xyz.extend(points)
    colors.extend(tint)
    if uv is not None:
        uvlist.extend(uv)
    for i in range(1, count-1):
        idx.extend((start, start+i, start+i+1))


def box(x, y, z, w, d, h, col):
    c = rgb(col)
    low = [(x+a*w/2, y+b*d/2, z-h/2) for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))]
    high = [(x0,y0,z+h/2) for x0,y0,_ in low]
    face(high, c*1.14)
    face(low[::-1], c*.69)
    for i,k in enumerate((1,1.07,.96,.82)):
        j = (i+1)%4
        face([low[i],low[j],high[j],high[i]], [c*(k-.065)]*2+[c*k]*2)


def rod(p, q, radius, color, n=8, taper=1):
    p, q, c = np.array(p), np.array(q), rgb(color)
    v = (q-p)/np.linalg.norm(q-p)
    u = np.cross(v, (1,0,0) if abs(v[0]) < .8 else (0,1,0))
    u /= np.linalg.norm(u)
    w = np.cross(v, u)
    ring = [radius*(u*cos(i*tau/n)+w*sin(i*tau/n)) for i in range(n)]
    face([p+r for r in reversed(ring)], c*.84)
    if taper:
        face([q+r*taper for r in ring], c*1.12)
    for i,r in enumerate(ring):
        s = ring[i-1]
        side = [p+s,p+r,q+r*taper]
        if taper:
            side.append(q+s*taper)
        face(side, c*(.94+.19*cos(i*tau/n)))


def ball(x, y, z, rx, ry, rz, color, n=10, rings=6, flat=False, mat='Paint'):
    c = rgb(color)
    last = []
    for j in range(rings+1):
        lat = pi*(j/rings-.5)
        points, tints = [], []
        for i in range(n):
            a,b,h = cos(i*tau/n)*cos(lat),sin(i*tau/n)*cos(lat),sin(lat)
            points.append((x+rx*a,y+ry*b,z+rz*h))
            tints.append(c if flat else c*(.92+.21*h+.105*a+.05*b))
        if last:
            for i in range(n):
                poly = [(last[i-1],lc[i-1]), (last[i],lc[i]), (points[i],tints[i]), (points[i-1],tints[i-1])]
                if j == 1:
                    poly.pop(0)
                if j == rings:
                    poly.pop()
                face(*zip(*poly),mat)
        last, lc = points, tints


def _globe(point,r,scale,n,rings,opacity):
    """Shared vertices keep the rounded glass and fading scatter bands small."""
    mat = 'Opal' if opacity is None else 'Lamp diffusion'
    xyz,colors,_,idx = groups.setdefault((name,mat),([],[],[],[]))
    first = len(xyz)
    def vertex(a,b,h):
        xyz.append(point+scale*r*np.array([a,b,1.04*h]))
        colors.append((255,249-12*h*h,208-21*h*h) if opacity is None
                      else (255,217,141,opacity))
    vertex(0,0,-1)
    for j in range(1,rings):
        lat = pi*(j/rings-.5)
        for i in range(n):
            t = i*tau/n + .45*scale
            vertex(cos(t)*cos(lat),sin(t)*cos(lat),sin(lat))
    top = len(xyz)
    vertex(0,0,1)
    for i in range(n):
        a,b = first+1+i,first+1+(i+1)%n
        idx.extend((first,b,a))
        for _ in range(rings-2):
            idx.extend((a,b,b+n,a,b+n,a+n))
            a,b = a+n,b+n
        idx.extend((a,b,top))


def bulb(x,y,z,r):
    """Opaque glass, socket collar and a faint radial falloff around each light."""
    point = np.array([x,y,z])
    if frame is not None:
        point = frame[0] @ point + frame[1]
    lamps.append((point,r))
    rod((x,y,z+.69*r),(x,y,z+1.11*r),.55*r,'bf8a58',n=9,taper=.69)
    _globe(point,r,1.,24,14,None)
    # Nested translucent shells, fixed in space. No camera-facing sprites,
    # and no full-screen glow that could soften bright leaves or rail edges.
    for k in range(13):
        scale = 1.083+.091*k+.0086*k*k
        _globe(point,r,scale,16,10,.016*np.exp(-k*.193))


def export(focal=2850, horizon=337, height=1.72, *, code='31', pose=None, material_options=None):
    """Pack embedded textures and per-surface colours in one glTF binary."""
    scene = dict(name=code, nodes=[])
    doc = dict(asset=dict(version='2.0'), scene=0, scenes=[scene], nodes=[], meshes=[],
               accessors=[], bufferViews=[], materials=[], textures=[], images=[],
               extensionsUsed=['KHR_materials_unlit'])
    binary = bytearray()

    def view(blob):
        doc['bufferViews'].append(dict(buffer=0, byteOffset=len(binary), byteLength=len(blob)))
        binary.extend(blob)
        binary.extend(bytes(-len(binary)%4))
        return len(doc['bufferViews'])-1

    def accessor(a, kind, tp):
        item = dict(bufferView=view(a.tobytes()), componentType=tp, type=kind, count=len(a))
        if kind == 'VEC3':
            item.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        if kind == 'VEC4':
            item.update(normalized=True)
        doc['accessors'].append(item)
        return len(doc['accessors'])-1

    ids = {}
    for key, (data, mask) in paints.items():
        ids[key] = len(doc['materials'])
        pbr = dict(metallicFactor=0, roughnessFactor=1)
        mat = dict(name=key, doubleSided=True, pbrMetallicRoughness=pbr, extensions=dict(KHR_materials_unlit={}))
        if key == 'Lamp diffusion' or mask == 'BLEND':
            mat.update(alphaMode='BLEND')
        elif mask:
            mat.update(alphaMode='MASK', alphaCutoff=.45)
        if data is not None:
            k = len(doc['images'])
            doc['images'].append(dict(name=key, bufferView=view(data.tobytes()),
                                      mimeType='image/png' if mask else 'image/jpeg'))
            doc['textures'].append(dict(source=k))
            pbr['baseColorTexture'] = dict(index=k)
        if material_options and key in material_options:
            mat.update(material_options[key])
            if mat.get('alphaMode')!='MASK':
                mat.pop('alphaCutoff',None)
        doc['materials'].append(mat)
    triangles = 0
    for (label, mat), (verts, colors, uv, idx) in groups.items():
        xyz = np.asarray(verts, dtype='<f4')[:, [0,2,1]]
        xyz[:,2] *= -1
        colors = np.asarray(colors,dtype='f')
        alpha = colors[:,3] if colors.shape[1]==4 else np.ones(len(colors))
        c = np.clip(colors[:,:3]/255., 0, 1)
        assert len(verts)==len(c) and len(uv) in [0,len(c)] and np.isfinite(xyz).all() and np.isfinite(c).all(), label
        linear = np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
        rgba = np.rint(np.c_[linear, alpha]*65535).astype('<u2')
        attr = dict(POSITION=accessor(xyz, 'VEC3', 5126), COLOR_0=accessor(rgba,'VEC4',5123))
        if uv:
            attr['TEXCOORD_0'] = accessor(np.asarray(uv, dtype='<f4'), 'VEC2', 5126)
        small = len(verts)<65536
        indices = accessor(np.asarray(idx, dtype='<u2' if small else '<u4'), 'SCALAR', 5123 if small else 5125)
        scene['nodes'].append(len(doc['nodes']))
        doc['nodes'].append(dict(name=f'{label} {mat}',mesh=len(doc['meshes'])))
        doc['meshes'].append(dict(primitives=[dict(attributes=attr,indices=indices,material=ids[mat])]))
        triangles += len(idx)//3
    doc['buffers'] = [dict(byteLength=len(binary))]
    head = json.dumps(doc,separators=(',', ':')).encode()
    head += b' '*(-len(head)%4)
    out = ROOT/'models'
    with (out/f'{code}.glb').open('wb') as f:
        f.write(struct.pack('<4sIIII',b'glTF',2,len(head)+len(binary)+28,len(head),0x4e4f534a))
        f.write(head)
        f.write(struct.pack('<II',len(binary),0x004e4942))
        f.write(binary)
    a = atan((horizon-540)/focal)/2
    camera = dict(position=[0,height,0], quaternion=[sin(a),0,0,cos(a)],
                  fov=degrees(2*atan(540/focal)),shift=[0,0])
    (out/f'{code}.json').write_text(json.dumps(dict(camera=pose or camera),indent=2)+'\n',encoding='utf8')
    print(len(groups),'batches,',triangles,'triangles,',len(binary),'bytes')
