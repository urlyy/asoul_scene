"""Generate 32 with system Python. Supply the local recording with --video."""
from pathlib import Path
from math import cos, sin, radians, pi, exp
import argparse
import json
import cv2
import numpy as np

from scene32_mesh import Model, rgb
from scene32_wood import timber
import scene32_floor
import scene32_shelves
import scene32_bin
import scene32_doors
import scene32_windows

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'models'


def chalk(m, video):
    """Recover the eraser streaks as a scalar relief field in the board's own UVs."""
    cap = cv2.VideoCapture(str(video))
    try:
        if int(cap.get(3)) != 1920 or int(cap.get(4)) != 1080 or abs(cap.get(5)-30) > .01:
            raise ValueError('Expected the 1920 × 1080, 30 fps recording for 32')
        cap.set(cv2.CAP_PROP_POS_FRAMES, 2766)
        ok, frame = cap.read()
        if not ok:
            raise ValueError('Missing frame 2766')
    finally:
        cap.release()
    # The board is unobstructed above the bottom lip in this view. Suppress
    # the cup, books and frame before measuring the local chalk contrast.
    w, h = 2560, 800
    src = np.float32([[563,100],[1394,87],[1384,358],[570,355]])
    dst = np.float32([[0,0],[w,0],[w,h],[0,h]])
    mat = cv2.getPerspectiveTransform(src, dst)
    field = cv2.warpPerspective(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), mat,
                                (w,h), flags=cv2.INTER_CUBIC).astype(np.float32)
    y, x = np.mgrid[0:h,0:w].astype('f')
    x /= w
    y /= h
    lip = np.where((x>.428)&(x<.497),.90,.946)
    mask = np.clip((lip-y)*32,0,1)
    mid = cv2.GaussianBlur(cv2.resize(field, (320,100)),(0,0),6)
    dust = (field-cv2.resize(mid,(w,h),interpolation=cv2.INTER_CUBIC))*mask
    dust *= np.clip(np.minimum(x,1-x)*160,0,1)*np.clip(y*75,0,1)
    rng = np.random.default_rng(3201)
    grit = rng.normal(size=(h,w)).astype('f')
    # Rebuild the enamel, oblique wipe and soft light from the windows
    # separately. Only the monochrome, high-frequency residue survives.
    def spot(u,v,s,t):
        return np.exp(-((x-u)/s)**2-((y-v)/t)**2)
    base = np.array([13,48,42],np.float32)
    surface = base + spot(.39,.48,.51,.48)[:,:,None]*(13,34,18)
    surface += spot(.84,.65,.19,.60)[:,:,None]*(28,17,5)
    surface += spot(.755,.73,.096,.375)[:,:,None]*(13,17,15)
    surface += spot(.709,.60,.17,.32)[:,:,None]*(6,7,1)
    surface += spot(.136,.48,.135,.26)[:,:,None]*(4,5,5)
    smear = np.exp(-((y+2.25*x-2.186)/.113)**2-((x-.744)/.174)**2)
    surface += (smear * 9)[:,:,None]*(1,.58,-.17)
    surface += (grit*1.17 + dust*(1.15+grit*.15))[:,:,None]*(1.14,.94,1.13)
    # Powder that collects at the bottom and casts at the frame rebate.
    surface += (spot(.46,.984,.42,.018)*1.75*grit)[:,:,None]
    rim = np.minimum(np.minimum(x,1-x)*3.2, np.minimum(y,1-y))
    surface *= (1-.27*np.exp(-rim*56))[:,:,None]
    return m.texture('Enamel and chalk', surface, 98)


def rail_uv(offset, vertical=False, wrap=False):
    # Keep the fibre scale constant on the facing, edges and rebates.
    def uv(x,y,z,nx,ny,nz):
        if wrap and abs(nx) > .5:
            return z*.5+offset, y+offset
        if vertical:
            x,y,nx,ny = y,x,ny,nx
        if abs(nx) > .5:
            return z*.5+offset, y+offset
        return (x*.5+offset, (z if abs(ny)>.5 else y)+offset)
    return uv


def notice(m, right):
    y,x = np.mgrid[0:512,0:600].astype('f')
    x /= 599
    y /= 511
    edge = np.minimum(np.minimum(x,1-x),np.minimum(y,1-y))
    light = np.exp(-((x-.77)/.72)**2-((y-.78)/.89)**2)
    ink = np.exp(-((y-.43+.085*x)/.301)**2)
    raw = np.array((98,81,54)) + ink[:,:,None]*np.array((1,-2,28))
    raw = raw + light[:,:,None]*np.array((16,18,6))
    if right:
        raw += (x*.33+.56+light*.27)[:,:,None]*(30,20,23)
    raw *= (1-.22*np.exp(-edge*33))[:,:,None]
    raw += np.random.default_rng(32).normal(0,1.7,(512,600,1))
    return m.texture('Pinboard',raw,97)


def boards(m, video, oak):
    # Moulded rails, separately recessed cork and blackboard panels.
    lo, hi = 1.058, 2.41
    def rail(x0,x1,y0,y1,z0,z1,col):
        uv = rail_uv(.37*(x0+y0), y1-y0 > x1-x0)
        m.box('Rails', ((x0+x1)/2,(y0+y1)/2,(z0+z1)/2), (x1-x0,y1-y0,z1-z0),
              col, tex=oak,uv=uv)
    # A dark spline closes the millimetre joints. White plaster must not
    # sparkle through the narrow gaps during a sideways camera move.
    for x in (-2.083,2.033):
        m.box('Frame spline',(x,(lo+hi)/2,.042),(.002,hi-lo,.074),'#352219')
    for i, (a,b,tex) in enumerate([(-3.568,-2.084,notice(m,False)),
                                  (-2.082,2.032, chalk(m,video)), (2.034,3.532,notice(m,True))]):
        # Each side slopes towards the facing, with a distinct inner lip.
        m.box('Board supports', ((a+b)/2,(lo+hi)/2,.030), (b-a,hi-lo,.06),'#3f2c21')
        for k,(inset,z1,z2,thick,c) in enumerate([
                (0,.060,.080,.053,'#513728'),(.003,.080,.089,.047,'#624631'),
                (.007,.089,.093,.032,'#69503b'),(.042,.089,.091,.005,'#392720')]):
            rail(a+inset,b-inset,hi-inset-thick,hi-inset,z1,z2,rgb(c)*.97)
            rail(a+inset,b-inset,lo+inset,lo+inset+thick,z1,z2,rgb(c)*1.06)
            for x in [a+inset,b-inset-thick]:
                rail(x,x+thick,lo+inset+thick,hi-inset-thick,z1,z2,c)
        x0,x1,y0,y1=a+.052,b-.052,lo+.052,hi-.052
        m.quad('Enamel' if i==1 else 'Bulletin',[(x0,y0,.062),(x1,y0,.062),
               (x1,y1,.062),(x0,y1,.062)],'#ffffff',tex=tex)
        for x in (a+.021,b-.021):
            for y in (lo+.029,hi-.029):
                m.cylinder('Screws',(x,y,.092),(x,y,.094),.0043,'#473729',10)


def shell(m, oak):
    rng = np.random.default_rng(32)
    # Plaster gradients are sampled on each wall in local metric coordinates.
    for back in (False,True):
        h,w = 768,1920
        Y,X = np.mgrid[0:h,0:w].astype('f')
        X=X/w*8-4
        Y=3.2-Y/h*3.2
        t = np.clip((X+3.65)/7.3,0,1)
        patch = np.exp(-((X-3.2)/1.43)**2-((Y-1.19)/1.65)**2)
        plaster = np.array((132,145,159)) + t[:,:,None]*np.array((-11,-6,-5))
        plaster += patch[:,:,None]*(47,37,30)
        intensity = .96 + .08*np.sin(Y*.98) - .145*np.exp(-np.abs(Y-.77)*48)
        intensity -= .13*np.exp(-abs(3.2-Y)*8) + .23*np.exp(-abs(abs(X)-3.65)*14)
        if not back:
            frame = np.maximum(abs(X+.018)-3.55, abs(Y-1.734)-.68)
            case = np.maximum(abs(X+3.27)-.269, Y-1.908)
            intensity -= .18*np.exp(-abs(frame)*42) + .22*np.exp(-abs(case)*18)
            intensity -= .26*np.exp(-abs(np.maximum(abs(X)-3,Y-1.1))*8)
        else:
            intensity -= .12*np.exp(-abs(np.maximum(abs(X)-2.36,abs(Y-1.66)-.68))*27)
        plaster = plaster*intensity[:,:,None]+rng.normal(0,.68,(h,w,1))
        tex = m.texture('Plaster',plaster,94)
        z,d = (12,-1) if back else (0,1)
        m.box('Wall', (0,1.6,z-d*.086),(8.30,3.2,.128),'#88929e')
        m.quad('Wall finish',[(-4,0,z),(4,0,z),(4,3.2,z),(-4,3.2,z)],'#ffffff',tex=tex)
        for height, thick, depth, tone in [(.68,.18,.035,'#aa7654'),(.768,.017,.041,'#bd8e66'),
                                          (.584,.016,.038,'#875c43'),(.026,.052,.014,'#757784')]:
            m.box('Chair rail', (0,height,z+d*depth/2),(7.30,thick,depth),tone,
                  tex=oak,uv=rail_uv(.19*d+height))
        for h0,h1,r,c in [(3.035,3.053,.078,'#777f92'),(3.053,3.072,.091,'#929aae'),
                          (3.072,3.2,.072,'#858fa1'),(3.021,3.035,.04,'#627087')]:
            m.box('Cornice', (0,(h0+h1)*.5,z+d*r/2),(7.3,h1-h0,r),c)
        for side in (-1,1):
            base = rgb('#808b99' if side==-1 else '#a4a7b2')
            cx,cz = 3.825*side,z+d*.17
            def shade(x,y,z,nx,ny,nz):
                rim = np.clip((abs(x)-3.65)/.35,0,1)
                ao = 1-.12*exp(-abs(y-.68)*12)-.15*exp(-abs(3.2-y)*5)-.12*exp(-y*11)
                if side < 0 and not back:
                    ao -= .14*exp(-rim*3.5) / (1+exp(14*(y-1.94)))
                return base*(.94+.06*rim+.04*side*nx)*ao + (1-rim)*np.array([3,4,7])
            # Shade over the height with extra rings around the waist.
            levels = [0,.04,.18,.39,.56,.77,.835,1.04,1.6,1.84,1.94,2.06,2.46,2.92,3.16,3.2]
            for a,b in zip(levels,levels[1:]):
                m.box('Piers', (cx,(a+b)/2,cz),(.35,b-a,.34),shade,shade=False)
            for a,b,w,color in [(.58,.594,.022,'#926248'),(.594,.754,.02,'#a67659'),
                                (.754,.77,.024,'#bb8663')]:
                m.box('Pier band', (cx,(a+b)/2,cz),(.35+w*2,b-a,.34+w*2),
                      rgb(color)*(1.12 if side>0 else .90),tex=oak,uv=rail_uv(.3*side,wrap=True))
    # Tile edges are a single filtered map with no coplanar joints.
    y,x = np.indices((512,1024))
    tile = rng.normal(242,1.5,y.shape)
    for k in [0,1,2,3,4,5]:
        tile[:,[k,-k-1]] -= (6-k)*7
        tile[[k,-k-1],:] -= (6-k)*7
    tex = m.texture('Acoustic tile',np.repeat(tile[:,:,None],3,axis=2))
    m.box('Ceiling core',(0,3.30,6),(8.3,.12,12.3),'#71757b')
    # Wide perimeter returns hide the air gap at the back of the finishes.
    for s in (-1,1):
        for y in (-.02,3.22):
            m.box('Edge beam', (s*4.092,y,6),(.116,.04,12.30),'#a6a5a6')
            m.box('Edge beam', (0,y,6+s*6.075),(8.068,.04,.15),'#a6a5a6')
        if s < 0:
            m.box('Wall return', (s*4.075,1.6,0.166),(.150,3.2,.348),'#a2a6ac')
        m.box('Wall return', (s*4.075,1.6,11.834),(.150,3.2,.348),'#a2a6ac')
    m.quad('Ceiling',[(-4,3.2,0),(4,3.2,0),(4,3.2,12),(-4,3.2,12)],
           ['#555f6d','#707380','#7c7982','#565764'],tex=tex,uv=[(0,0),(8,0),(8,24),(0,24)])
    # Keep the slab out of the parquet's multisample depth range at grazing angles.
    m.box('Floor base',(0,-.10,6),(8.30,.12,12.30),'#594130')
    # Extend the shell down to the courtyard when looking back from outside.
    m.box('Lower storeys',(0,-3.84,6),(8.26,7.36,12.26),'#c8b8ad')
    for y in (-.19,-3.86,-7.39):
        m.box('String course',(0,y,6),(8.45,.20,12.45),'#b6a9a5')
    for y in (-1.93,-5.57):
        for z in (2.045,5.945,9.845):
            m.box('Exterior recess',(4.15,y,z),(.04,2.21,3.37),'#716969')
            for i in range(4):
                u = z+(i-1.5)*.82
                m.box('Lower glazing',(4.18,y,u),(.02,2.09,.779),'#88a3b9')
                m.box('Lower rail',(4.20,y+.39,u),(.02,.05,.793),'#a2968d')
            m.box('Exterior sill',(4.19,y-1.11,z),(.215,.11,3.49),'#ece0d1')
    for x in (-2.4,0,2.4):
        for z in (2.85,6.05,9.25):
            m.box('Light housing',(x,3.159,z),(1.43,.082,.168),'#767d85')
            m.box('Reflector',(x,3.105,z),(1.388,.026,.155),'#c5c7cb')
            for dz in [-.039,.039]:
                m.cylinder('Tubes',(x-.671,3.091,z+dz),(x+.671,3.091,z+dz),
                           .0165,'#e0e1df',16,shade=False)
            for dx in [-.683,.683]:
                m.box('End caps',(x+dx,3.083,z),(.026,.044,.15),'#929798')


def screen(m):
    # The two rails face into the room, rotated about a fixed ceiling swivel.
    angle, x, z = .417, -2.471, 1.117
    def slat(dx,y,dz,w,h,d,tone):
        pos = (x+dx*cos(angle)+dz*sin(angle), y, z-dx*sin(angle)+dz*cos(angle))
        m.box('Suspended screen', pos,(w,h,d),tone,rot=angle)
    for bottom,top,r,col in [(3.149,3.2,.058,'#3b404d'),(2.944,3.15,.034,'#879ca3'),
                             (2.842,2.944,.031,'#333642'),(2.859,2.881,.039,'#525661'),
                             (2.813,2.843,.073,'#343743')]:
        m.cylinder('Swivel',(x,bottom,z),(x,top,z),r,col,32)
    slat(0,2.540,0,1.466,.48,.019,'#8b96a1')
    for dx in (-.732,.732):
        slat(dx,2.540,0,.007,.48,.022,'#676e77')
    for y in (2.299,2.780):
        slat(0,y,0,1.592,.078,.052,'#3e404f')
        slat(0,y+.016,.028,1.583,.024,.014,'#6d707b')
        slat(0,y-.014,.029,1.584,.029,.018,'#c98a69')
        slat(0,y-.008,.039,1.562,.007,.004,'#e6a273')
        for dx in (-.794,.794):
            slat(dx,y,0,.016,.079,.061,'#4e4751')


def reverse(m, oak):
    # Continue the same finishes around the unseen end of the room.
    m.box('Rear frame',(0,1.66,11.966),(4.72,1.36,.068),'#65432f',tex=oak,
          uv=rail_uv(.2))
    y,x = np.mgrid[0:600,0:2000].astype('f')
    tint = np.sin(x*pi/2000)*np.sin(y*pi/600)
    color = np.array([24,56,49]) + tint[:,:,None]*(9,25,14) + (x/2000)[:,:,None]*(9,7,2)
    color += np.random.default_rng(896).normal(0,1.1,(600,2000,1))
    tex = m.texture('Rear enamel',color,96)
    m.quad('Rear board',[(2.295,1.04,11.93),(-2.295,1.04,11.93),(-2.295,2.28,11.93),
                         (2.295,2.28,11.93)], '#ffffff',tex=tex)
    for x in (-2.329,2.329):
        m.box('Rear stile',(x,1.66,11.919),(.062,1.36,.026),'#694a36',
              tex=oak,uv=rail_uv(.12*x,True))
    for y in (1.01,2.31):
        m.box('Rear rail',(0,y,11.919),(4.596,.06,.026),'#6a4d37',tex=oak,uv=rail_uv(.4*y))
    m.box('Chalk tray',(0,.982,11.858),(4.655,.02,.148),'#8a614a',tex=oak,uv=rail_uv(.57))
    m.box('Tray lip',(0,.99,11.777),(4.656,.034,.014),'#765541',tex=oak,uv=rail_uv(.26))
    m.box('Felt',(1.35,1.009,11.841),(.158,.034,.077),'#413432')
    m.box('Eraser',(1.35,1.036,11.841),(.162,.02,.079),'#b18456',tex=oak,uv=rail_uv(.07))
    for x in (.92,1.04,1.17):
        m.cylinder('Chalk',(x,1,11.837),(x+.084,1,11.849),.008,'#ecddc0',12)


def build(video):
    m = Model()
    oak = timber(m)
    boards(m,video,oak)
    shell(m,oak)
    screen(m)
    reverse(m,oak)
    for part in (scene32_floor,scene32_doors,scene32_windows,scene32_bin):
        part.build(m)
    scene32_shelves.build(m, video)
    pitch, yaw = radians(-6.195745)/2, radians(.266)/2
    camera = dict(position=[.059,1.13117,8.14940],
                  quaternion=[sin(pitch)*cos(yaw),cos(pitch)*sin(yaw),
                              -sin(pitch)*sin(yaw),cos(pitch)*cos(yaw)], fov=39.90526)
    m.save(OUT/'32.glb')
    (OUT/'32.json').write_text(json.dumps(dict(camera=camera), indent=2)+'\n',encoding='utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--video',type=Path,required=True)
    build(parser.parse_args().video)
