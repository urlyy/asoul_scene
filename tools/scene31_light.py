"""Static skylight and sun visibility for 31, in metres in Blender space."""
import cv2
import numpy as np
from numba import njit
import scene31_mesh as m


# An orthographic light map stores the height of the first surface hit per
# light ray. Subtracting the oblique light direction means that at Z=0 the
# shadow map and the ground share the same coordinates in every direction.
SUN = (.84, .51)
SCALE = 32.
ORIGIN = (76., 50.)
EXTENT = (176, 144)


@njit
def _raster(p, index, uv, alpha, target):
    rows,cols = target.shape
    for i in range(0,len(index),3):
        a,b,c = index[i],index[i+1],index[i+2]
        x,y,z = p[a]
        dx,dy,dz = p[b,0]-x,p[b,1]-y,p[b,2]-z
        ex,ey,ez = p[c,0]-x,p[c,1]-y,p[c,2]-z
        det = dx*ey-dy*ex
        if abs(det)<1e-6:
            continue
        x0 = max(0,int(np.ceil(x+min(0.,dx,ex))))
        x1 = min(cols,int(np.floor(x+max(0.,dx,ex)))+1)
        y0 = max(0,int(np.ceil(y+min(0.,dy,ey))))
        y1 = min(rows,int(np.floor(y+max(0.,dy,ey)))+1)
        for r in range(y0,y1):
            for s in range(x0,x1):
                u = ((s-x)*ey-(r-y)*ex)/det
                v = (dx*(r-y)-dy*(s-x))/det
                if u<0. or v<0. or u+v>1.:
                    continue
                h = z+u*dz+v*ez
                if h<=target[r,s]:
                    continue
                if alpha.size:
                    tu = (1-u-v)*uv[a,0]+u*uv[b,0]+v*uv[c,0]
                    tv = (1-u-v)*uv[a,1]+u*uv[b,1]+v*uv[c,1]
                    if alpha[int(tv*len(alpha))%len(alpha),int(tu*len(alpha))%len(alpha)]<115:
                        continue
                target[r,s] = h


def _light_map(casters,direction):
    depth = np.full(tuple(int(n*SCALE) for n in EXTENT),-1.,'f')
    for xyz,index,uv,alpha in casters:
        p = xyz.copy()
        p[:,:2] = (p[:,:2]+ORIGIN-p[:,2:3]*direction)*SCALE
        _raster(p,index,uv,alpha,depth)
    return depth


@njit
def shadow_amount(xyz, depth, direction):
    """Soft edge from multiple depth comparisons, with a contact bias."""
    amount = np.zeros(len(xyz),np.float32)
    for i in range(len(xyz)):
        x,y,z = xyz[i]
        a = (x+ORIGIN[0]-direction[0]*z)*SCALE
        b = (y+ORIGIN[1]-direction[1]*z)*SCALE
        u,v = int(a),int(b)
        if u<2 or v<2 or u>depth.shape[1]-4 or v>depth.shape[0]-4:
            continue
        occlusion = 0.
        for row in range(v-1,v+3):
            for col in range(u-1,u+3):
                weight = (2-abs(col-a))*(2-abs(row-b))
                dz = depth[row,col]-z
                occlusion += weight*min(1.,max(0.,(dz-.053)*8.))
        amount[i] = occlusion/16.
    return amount


def _shade(label,mat,xyz,tint,shadow,sky):
    x,y,z = xyz.T
    # The paintings already contain diffuse shape shading. Modulate them
    # only where another surface blocks the sun or a part of the sky.
    dark = shadow[:,None]
    overhang = sky[:,None]
    profile = m.profiles.get(label,{})
    hero = profile.get('lit') is True
    if label in ('Trees','Shrubs'):
        if mat!='Paint':
            tint *= 1.-dark*[.026,.018,.008]
    elif label in ('31 Meadow','31 Wheat','31 Wildflowers'):
        tint *= 1.-dark*[.16,.092,.047]
    elif label=='31 Canvas stands':
        cloth = mat=='S31 Linen'
        tint *= 1.-dark*[.19,.17,.12]-overhang*[.13,.10,.07]
        if not cloth:
            goods = np.clip((1.79-z+.85*(y>51))*2,0,1)[:,None]
            tint *= 1.-goods*[.31,.22,.09]
            tint += goods*[3,9,12]
            tint += np.clip(tint-64,0,190)[:,1:2]*[-.07,-.02,.09]
        # The rear pitches are shaded by the trees and the bank.
        mist = np.clip((y-41.)*.094,0,.37)[:,None]
        tint += mist*([73.,114.,134.]-tint)
    elif label=='31 Timber stand':
        # Shop interior receives cool skylight through the front. A low
        # amber lamp on the back wall and the coloured glass cast local pools.
        ox,oy,oz = profile['origin']
        a,k = profile['angle'],profile['scale']
        u = ((x-ox)*np.cos(a)+(y-oy)*np.sin(a))/(k*profile['width'])
        v = ((y-oy)*np.cos(a)-(x-ox)*np.sin(a))/k
        h = (z-oz)/(k*profile['height'])
        inside = np.clip((1.94-h)*5,0,1)[:,None]
        tint *= 1.-dark*[.123,.11,.062]-overhang*[.14,.105,.075]
        tint *= 1.-inside*[.121,.084,.022]
        tint += inside*[4,6,11]
        warm = np.exp(-((u-1.295)**2+1.12*(v-.81)**2+1.1*(h-1.236)**2)*1.93)
        tint += warm[:,None]*[54,30,6]
        soft = np.exp(-((u+.20)**2+(v-.58)**2+(h-1.41)**2)*2.68)
        tint += soft[:,None]*[31,16,7]
        for cx,cy,cz in ((.373,-.75,.697),(-.381,-1.246,.818)):
            d = ((u-cx)**2+(v-cy)**2+(h-cz)**2*19)/.016
            tint *= 1.-.56*np.exp(-d)[:,None]
        glaze = ((u-.421)**2+(v+.847)**2+(h-.884)**2*1.37)/.0019
        tint += np.exp(-glaze)[:,None]*[76,106,86]
        if mat=='S31 Plank':
            # Short contact pools on the actual tabletop under the pots.
            for i in range(5):
                for cx,cy,cz,rad in ((.061+.311*i,-.45,.697,.129),
                                     (-1.287+.446*i,.508,.641,.141)):
                    d = ((u-cx)**2+(v-cy)**2+(h-cz)**2*23)/rad**2
                    tint *= 1.-.49*np.exp(-.91*d)[:,None]
            d = ((u+.46)**2+(v+.46)**2+(h-.697)**2*11)/.062
            tint *= 1.-.52*np.exp(-d)[:,None]
        glint = np.exp(-((u+.98)**2*3.7+(v+1.26)**2*8+(h-1.976)**2*112))
        tint += glint[:,None]*[105,82,67]
        for i in range(7):
            d = (u+1.82-.316*i)**2+(v+1.10)**2+(h-1.65)**2
            tint += np.exp(-d*8.)[:,None]*[11,7,3]
    elif label.startswith('House '):
        if mat=='H.Slates':
            tint *= 1.-dark*[.107,.085,.057]-overhang*[.066,.054,.042]
        elif mat=='H.Leadlight':
            tint *= 1.-overhang*[.112,.075,.023]
        elif mat=='H.Render':
            tint *= 1.-dark*[.044,.039,.028]-overhang*[.052,.042,.034]
        else:
            tint *= 1.-dark*[.122,.089,.068]-overhang*[.126,.086,.055]
        if profile.get('seed')==8 and mat!='H.Slates':
            tint = tint*[.41,.43,.51]+[9,10,14]
        if hero:
            ox,oy,oz = profile['origin']
            a = profile['angle']
            s = (y-oy)*np.cos(a)-(x-ox)*np.sin(a)
            t = (x-ox)*np.cos(a)+(y-oy)*np.sin(a)
            if mat=='H.Render':
                # Warm, broken bounce on the south-east limewash, including
                # dappled light grazing the timber rail under the windows.
                mask = (t>profile['width']*.5-.044)&(z<oz+profile['eave']+.001)
                k = s-1.1*z+.13*np.cos(z*4+s*3.2)
                dapples = .62+.25*np.sin(5.4*k+1.5*np.cos(z*5.7+s))+.16*np.cos(8.*k+z*6.8)
                dapples += .16*np.sin(25.*s+z*18.)+.09*np.cos(39.*k)
                amount = np.clip(1.3-(z-2.30)*1.35,0,1)*np.clip(dapples,.12,1.1)
                amount *= .58+.42*np.cos(s*1.72+.55)**2
                tint[mask] = [110,112,126]+amount[mask,None]*[85,59,41]
                tint[mask] *= 1.-overhang[mask]*[.074,.071,.063]
            if mat=='H.Siding':
                tint += [10,10,10]
            if mat=='Paint':
                tint += np.clip(1.-abs(z-2.30)*1.29,0,1)[:,None]*[6,4,2]
        if hero or profile.get('lit')=='gable':
            for point,r in m.lamps:
                if abs(x[0]-point[0])>22:
                    continue
                # Only nearby receivers are affected by each small glass lamp.
                d = np.sum((xyz-point)**2,axis=1)/(13.*r*r)
                tint += np.exp(-d)[:,None]*[34,19,6]
    elif label=='Field rails':
        tint *= 1.-dark*[.19,.135,.07]-overhang*[.103,.084,.045]
        tint += [4,5,7]
    elif label=='Bluffs':
        tint *= 1.-dark*[.17,.14,.09]-overhang*[.065,.06,.036]
    # Blue fill increases across successive layers of the village. In the
    # moving camera this stays with the actual surfaces, just like skylight.
    if label not in ('31 Meadow','31 Wheat','31 Wildflowers','Field rails'):
        air = np.clip((y-32)*.0052,0,.26)[:,None]
        if label in ('Mill','Sails','Trees','Shrubs') or hero:
            air *= .42
        tint += air*([93,132,157]-tint)


def bake():
    """Return the incident sunlight map for the meadow and the upper ledges."""
    casters = []
    receivers = {}
    masks = {}
    empty = np.empty((0,0),'u1')
    for key,(vertices,colors,uv,index) in m.groups.items():
        label,mat = key
        if label in ('Clouds','Horizon') or mat in ('Lamp diffusion','Opal'):
            continue
        p = np.asarray(vertices,dtype='f')
        if label!='Sails':
            if m.paints[mat][1] and mat not in masks:
                image = cv2.imdecode(m.paints[mat][0],cv2.IMREAD_UNCHANGED)
                masks[mat] = image[:,:,3].copy()
            casters.append((p,np.asarray(index,dtype='i'),np.asarray(uv,dtype='f').reshape(-1,2),
                            masks.get(mat,empty)))
        if mat!='31 Ground cover':
            receivers[key] = (p,np.zeros(len(p),'f'))
    sun = _light_map(casters,SUN)
    for direction in [(-.78,.63),(-.49,-.86),(.73,-.61),(.34,.36)]:
        sky = _light_map(casters,direction)
        for key,(p,occlusion) in receivers.items():
            if key[0] in ('Mill','Sails','Trees','Shrubs','31 Meadow','31 Wheat','31 Wildflowers'):
                continue
            occlusion += .25*shadow_amount(p,sky,direction)
    for key,(p,occlusion) in receivers.items():
        verts,colors,uv,index = m.groups[key]
        tint = np.asarray(colors,dtype='f')
        _shade(*key,p,tint,shadow_amount(p,sun,SUN),occlusion)
        m.groups[key] = p,tint,uv,index
    return sun


def meadow_shadows(sun):
    # Short, well-defined contact under the rails, longer penumbra from roofs
    # and canopies. Combine bands without introducing a hard ring at a height.
    near = np.clip((sun-.045)*2.1,0,1)
    far = np.clip((sun-.35)*.66,0,1)
    return (cv2.GaussianBlur((near-far)*.39,(0,0),1.82)
            +cv2.GaussianBlur(far,(0,0),3.7))
