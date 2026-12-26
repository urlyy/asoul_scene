"""Transfer the two selected lower-shelf displays from scene 26."""
import json
import struct
import numpy as np
import scene31_mesh as g

MATERIALS={}


def display_records():
    # This is the Blender glTF export of 26, in metres with no node transforms.
    # Find the parts by their names and positions, independent of mesh ordering.
    source=(g.ROOT/'models/26.glb').read_bytes()
    n=struct.unpack_from('<I',source,12)[0]
    doc=json.loads(source[20:20+n])
    def buffer(i):
        view=doc['bufferViews'][i]
        start=n+28+view.get('byteOffset',0)
        return memoryview(source)[start:start+view['byteLength']]
    def read(i):
        attr=doc['accessors'][i]
        typ={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[attr['componentType']]
        size={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[attr['type']]
        a=np.frombuffer(buffer(attr['bufferView']),typ,attr['count']*size,attr.get('byteOffset',0))
        return a.reshape(-1,size)
    def locate(prefix,x):
        for node in doc['nodes']:
            if 'mesh' not in node or not node['name'].startswith(prefix):continue
            p=doc['meshes'][node['mesh']]['primitives'][0]
            bounds=doc['accessors'][p['attributes']['POSITION']]
            if bounds['min'][0]<=x<=bounds['max'][0] and .8<=bounds['min'][1]<1.1:
                assert not any(k in node for k in ('rotation','translation','matrix','scale'))
                return p
        raise LookupError((prefix,x))
    def parts(p,mat='Paint',bounds=None):
        attr=p['attributes']
        points=read(attr['POSITION'])[:,[0,2,1]]*[1,-1,1]
        indices=read(p['indices']).reshape(-1,3)
        if bounds:
            left,right=bounds
            x=points[indices,0]
            indices=indices[((x>left)&(x<right)).all(1)]
        assert len(indices)
        keep,remap=np.unique(indices.ravel(),return_inverse=True)
        world=points[keep]
        world=world@g.frame[0].T+g.frame[1]
        xyz,col,tex,idx=g.groups.setdefault((g.name,mat),([],[],[],[]))
        idx.extend((remap+len(xyz)).tolist())
        xyz.extend(world)
        if 'TEXCOORD_0' in attr:
            tex.extend(read(attr['TEXCOORD_0'])[keep])
            col.extend([(255,255,255)]*len(keep))
        else:
            src=doc['materials'][p['material']]
            c=read(attr['COLOR_0'])[keep,:3].astype(float)
            if 'glow' in src.get('extras',{}):
                MATERIALS[mat]={'extras':{'glow':src['extras']['glow']}}
            c=np.where(c<=.0031308,12.92*c,1.055*c**(1/2.4)-.055)
            col.extend(c*255)
        return len(indices)

    scale=1.40
    centers=(2.064,2.734)
    y=.135-scale*.067
    z=.810-scale*.8105
    for i,x,cx,desc in [(0,.78,centers[0],'粉发'),(2,2.155,centers[1],'眼镜')]:
        name='唱片封面 · '+desc
        cover=locate('lower'+str(i),x)
        src=doc['materials'][cover['material']]['pbrMetallicRoughness']
        im=doc['images'][doc['textures'][src['baseColorTexture']['index']]['source']]
        assert im['mimeType']=='image/png'
        g.paints[name]=(np.frombuffer(buffer(im['bufferView']),dtype='u1'),True)
        MATERIALS[name]={'alphaMode':'OPAQUE'}
        g.paint('唱片暖灯')
        with g.transform(cx-scale*(x+.07),y,z,scale=scale):
            g.group('33 橱窗 · '+desc+'唱片')
            count=parts(cover,name)
            count+=parts(locate('圆心纸标',x+.166),name)
            count+=parts(locate('下层 · 封套和支架',x))
            count+=parts(locate('黑胶 ·',x+.166))
            for key in ['底部灯槽','底部暖灯']:
                mat='唱片暖灯' if key=='底部暖灯' else 'Paint'
                count+=parts(locate(key,x+.07),mat,bounds=(x-.13,x+.27))
            if count!=2332:raise ValueError((desc,count))
            # The outer foot falls beyond the raised inlay. Seat it on
            # the dark tray without changing the original bracket.
            g.group('33 橱窗 · 唱片固定件')
            g.box(x-.119,.121,.8315,.0088,.041,.0095,'665358')
