"""Small indexed, unlit GLB writer for scene 32. Coordinates are metres, Y up."""
from math import cos, sin, tau
import json
import struct
import cv2
import numpy as np


def rgb(c):
    if isinstance(c, str):
        return np.array(list(bytes.fromhex(c.lstrip('#'))), float)
    return np.asarray(c, dtype=float)


class Model:
    def __init__(self):
        self.batches = {}
        self.images = []
        self.exterior = set()

    def texture(self, name, rgb, quality=95):
        pixels = np.clip(rgb, 0, 255).astype('uint8')
        mask = pixels.shape[-1] == 4
        png = quality == 100 or mask
        ok, data = cv2.imencode('.png' if png else '.jpg',
                                cv2.cvtColor(pixels, cv2.COLOR_RGBA2BGRA if mask else cv2.COLOR_RGB2BGR),
                                [cv2.IMWRITE_PNG_COMPRESSION, 5] if png else [cv2.IMWRITE_JPEG_QUALITY, quality])
        if not ok:
            raise ValueError(name)
        self.images.append((name, 'image/png' if png else 'image/jpeg', data.tobytes(), mask))
        return len(self.images)-1

    def mesh(self, name, verts, faces, color, *, tex=None, uv=None, double=True):
        verts = np.asarray(verts, dtype=float)
        if not len(verts):
            return
        faces = list(faces)
        if callable(color) or callable(uv):
            for f in faces:
                points = verts[list(f)]
                n = np.cross(points[1]-points[0], points[2]-points[0])
                n /= max(np.linalg.norm(n), 1.e-12)
                cs = [color(*p, *n) for p in points] if callable(color) else color
                coords = [uv(*p, *n) for p in points] if callable(uv) else (
                    [uv[i] for i in f] if uv is not None else None)
                self.mesh(name, points, [range(len(f))], cs, tex=tex, uv=coords, double=double)
            return
        v, c, t, ind = self.batches.setdefault((name, tex, double), ([], [], [], []))
        start = len(v)
        v.extend(verts)
        if not isinstance(color, str) and isinstance(color[0], str):
            color = [rgb(col) for col in color]
        c.extend(np.broadcast_to(rgb(color), verts.shape))
        if tex is not None:
            if uv is None or len(uv) != len(verts):
                raise ValueError(f'Missing UV coordinates on {name}')
            t.extend(uv)
        for f in faces:
            for i in range(1, len(f)-1):
                ind.extend([start+f[0], start+f[i], start+f[i+1]])

    def quad(self, name, points, color, *, tex=None, uv=None, double=True):
        if uv is None:
            uv = [(0,1), (1,1), (1,0), (0,0)]
        self.mesh(name, points, [(0,1,2,3)], color, tex=tex, uv=uv, double=double)

    def box(self, name, center, size, color, *, tex=None, uv=None, rot=0, shade=True):
        x, y, z = np.asarray(size) * .5
        v = np.array([(-x,-y,z), (x,-y,z), (x,y,z), (-x,y,z),
                      (-x,-y,-z), (x,-y,-z), (x,y,-z), (-x,y,-z)])
        v = v @ np.array([(cos(rot),0,-sin(rot)), (0,1,0), (sin(rot),0,cos(rot))]) + center
        for face, light in [([0,1,2,3],1), ([5,4,7,6],.84), ([3,2,6,7],1.11),
                            ([4,5,1,0],.65), ([1,5,6,2],1.06), ([4,0,3,7],.8)]:
            tint = color
            if shade:
                tint = (lambda *args: rgb(color(*args))*light) if callable(color) else rgb(color)*light
            self.quad(name, v[face], tint, tex=tex, uv=uv, double=False)

    def cylinder(self, name, a, b, r, color, n=20, *, shade=True):
        a, b = np.asarray(a, float), np.asarray(b, float)
        axis = (b-a)/np.linalg.norm(b-a)
        tangent = np.cross(axis, (1,0,0) if abs(axis[0])<.85 else (0,1,0))
        tangent /= np.linalg.norm(tangent)
        bitangent = np.cross(axis, tangent)
        angles = np.arange(n)[:,None] * tau/n
        normals = np.cos(angles)*tangent + np.sin(angles)*bitangent
        v = np.vstack([a+normals*r, b+normals*r])
        def paint(p, normal):
            c = rgb(color(*p,*normal) if callable(color) else color)
            return c*(.87 + np.dot(normal,(.16,.24,.09))) if shade else c
        cs = [paint(p,normals[i%n]) for i,p in enumerate(v)]
        self.mesh(name, v, [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)], cs, double=False)
        self.mesh(name, v, [range(n-1,-1,-1),range(n,n*2)],
                  [paint(a,-axis)]*n+[paint(b,axis)]*n, double=False)

    def save(self, path):
        doc = dict(asset=dict(version='2.0', generator='32'), scene=0, scenes=[dict(name='32',nodes=[])],
                   extensionsUsed=['KHR_materials_unlit'], nodes=[], meshes=[], materials=[],
                   images=[], textures=[], accessors=[], bufferViews=[])
        buf = bytearray()
        def view(blob):
            doc['bufferViews'].append(dict(buffer=0, byteOffset=len(buf), byteLength=len(blob)))
            buf.extend(blob)
            buf.extend(bytes(-len(buf)%4))
            return len(doc['bufferViews'])-1

        def acc(arr, kind, component=5126, **extras):
            data = np.asarray(arr, dtype={5126:'<f4',5125:'<u4',5123:'<u2'}[component])
            if not np.isfinite(data).all():
                raise ValueError('Non-finite attribute')
            if kind == 'VEC3':
                extras.update(min=data.min(0).tolist(), max=data.max(0).tolist())
            doc['accessors'].append(dict(bufferView=view(data.tobytes()), componentType=component,
                                         type=kind, count=len(data), **extras))
            return len(doc['accessors'])-1

        for i,(name, mime, data, _) in enumerate(self.images):
            doc['images'].append(dict(name=name, mimeType=mime, bufferView=view(data)))
            doc['textures'].append(dict(source=i))
        mats = {}
        triangles = 0
        for (name, tex, double), (v, c, uv, idx) in self.batches.items():
            if (tex, double) not in mats:
                pbr = dict(metallicFactor=0., roughnessFactor=1.)
                mat = dict(name='Paint', doubleSided=double, pbrMetallicRoughness=pbr,
                           extensions=dict(KHR_materials_unlit={}))
                if tex is not None:
                    mat['name'] = self.images[tex][0]
                    pbr['baseColorTexture'] = dict(index=tex)
                    if self.images[tex][3]:
                        mat.update(alphaMode='MASK',alphaCutoff=.5)
                mats[tex,double] = len(doc['materials'])
                doc['materials'].append(mat)
            srgb = np.clip(np.asarray(c)/255.,0,1)
            linear = np.where(srgb <= .04045, srgb/12.92, ((srgb+.055)/1.055)**2.4)
            rgba = np.rint(np.c_[linear, np.ones(len(c))]*65535)
            attrs = dict(POSITION=acc(v,'VEC3'),COLOR_0=acc(rgba,'VEC4',5123,normalized=True))
            if uv:
                attrs['TEXCOORD_0'] = acc(uv,'VEC2')
            if min(idx) < 0 or max(idx) >= len(v):
                raise IndexError(name)
            triangles += len(idx)//3
            prim = dict(attributes=attrs, material=mats[tex,double],
                        indices=acc(idx,'SCALAR',5123 if len(v)<65536 else 5125))
            doc['scenes'][0]['nodes'].append(len(doc['nodes']))
            node = dict(name=name,mesh=len(doc['meshes']))
            if (name,tex,double) in self.exterior:
                node['extras'] = dict(exterior=True)
            doc['nodes'].append(node)
            doc['meshes'].append(dict(name=name,primitives=[prim]))
        doc['buffers'] = [dict(byteLength=len(buf))]
        header = json.dumps(doc,separators=(',',':')).encode()
        header += b' '*(-len(header)%4)
        with path.open('wb') as f:
            f.write(struct.pack('<4sIIII', b'glTF', 2, len(header)+len(buf)+28, len(header), 0x4e4f534a))
            f.write(header)
            f.write(struct.pack('<II', len(buf), 0x004e4942))
            f.write(buf)
        print(len(doc['meshes']), 'meshes,', triangles,'triangles,',len(buf), 'bytes')
