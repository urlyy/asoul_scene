"""Soft daylight through the street canyons. Evaluate on physical surfaces only."""
import numpy as np
import cv2
from scene31_light import _raster
import scene31_mesh as g


def sunlight():
    # Shared shadow depth pass in plan view. The projection points toward
    # the same side of the street as the foliage shadows.
    scale=25
    origin=np.array([78,101],dtype='f')
    direction=np.array([-.27,.19],dtype='f')
    depth=np.full((3800,3800),-1,dtype='f')
    masks={}
    draws=[]
    for (label,key), (verts,colors,uv,index) in g.groups.items():
        if label in ('33 Sky','33 Waterline','33 Bridge','33 Far shore'):
            continue
        p=np.asarray(verts,dtype='f')
        if label=='33 Coastal road' or label.startswith(('33 地面','33 车道')):
            draws.append((key,p,colors))
            continue
        if key not in masks:
            buf,cut=g.paints[key]
            image=cv2.imdecode(buf,cv2.IMREAD_UNCHANGED) if cut and buf is not None else None
            masks[key]=(image[:,:,3].copy() if image is not None and image.shape[-1]==4
                        else np.empty((0,0),'u1'))
        alpha=masks[key]
        tex=np.asarray(uv,dtype='f').reshape(-1,2)
        pos=p.copy()
        pos[:,:2]=(p[:,:2]+origin-p[:,2:3]*direction)*scale
        _raster(pos,np.asarray(index,dtype=np.int32),tex,alpha,depth)
    shade=cv2.GaussianBlur(np.clip((depth-.175)*6,0,1),(0,0),3.15)
    soft=cv2.GaussianBlur(shade,(0,0),9)
    for key,p,colors in draws:
        ij=((p[:,:2]+origin-p[:,2:3]*direction)*scale).astype('i')
        ok=np.logical_and(ij>=0,ij<len(shade)).all(axis=1)
        i,j=ij[ok].T
        cast=np.zeros(len(p))
        cast[ok]=shade[j,i]*.63+soft[j,i]*.37
        # Avoid a second canopy shadow over the local penumbra in the stop.
        area=(p[:,1]>5)&(p[:,0]>-33)&(p[:,0]<-14)
        cast[area]*=.30
        rim=np.clip((np.abs(p[:,0])-54)*.08,0.,1.)
        cast*=1-rim
        tint=np.array((.19,.158,.109))
        c=np.asarray(colors,dtype='f')
        c[:,:3]*=1-cast[:,None]*tint
        colors[:]=list(c)
