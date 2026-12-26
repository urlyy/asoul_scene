"""Regenerate 33 from the local references after running scene33_sources.py."""
from math import sin,cos
from zipfile import ZipFile
import scene33_street
import numpy as np
import scene31_mesh as g
import scene33_art as art
import scene33_stop as stop
import scene33_bus as bus
import scene33_coast as coast


def export():
    # Drop unused paint registrations and reject folded or missing UV charts.
    used=set()
    for (label,mat),(verts,colors,uv,indices) in g.groups.items():
        used.add(mat)
        pts=np.asarray(verts,dtype='f')
        idx=np.asarray(indices).reshape(-1,3)
        areas=np.cross(pts[idx[:,1]]-pts[idx[:,0]],pts[idx[:,2]]-pts[idx[:,0]])
        keep=(areas!=0).any(1)
        if not keep.all():
            indices[:]=idx[keep].ravel().tolist()
        if g.paints[mat][0] is not None:
            assert len(uv)==len(verts) and np.isfinite(uv).all(),(label,mat)
    for key in set(g.paints)-used:
        del g.paints[key]
    angle=.005
    camera=dict(position=[-23.46,1.81,3.5],quaternion=[sin(angle),0,0,cos(angle)],fov=46.2,shift=[0,0])
    from scene33_records import MATERIALS
    g.export(code='33',pose=camera,material_options=MATERIALS)
    # Keep the standalone artwork local. Use the same encoded bytes as the GLB.
    folder=g.ROOT/'.work'/'33'/'textures'
    folder.mkdir(exist_ok=True,parents=True)
    with ZipFile(folder.parent/'33-textures.zip','w') as archive:
        for name,(data,mask) in g.paints.items():
            if data is None:
                continue
            image=folder/(name+('.png' if mask else '.jpg'))
            image.write_bytes(data.tobytes())
            archive.write(image,image.name)
        print(len(archive.namelist()),'textures')


def main():
    art.make()
    coast.build()
    stop.build()
    bus.build()
    scene33_street.build()
    from scene33_light import sunlight
    sunlight()
    import scene33_diffusion
    scene33_diffusion.build()
    export()


if __name__=='__main__':
    main()
