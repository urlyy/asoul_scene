"""Procedural pavement, crosswalk paint and cloud maps for scene 2."""
from pathlib import Path
import cv2
import numpy as np

OUT = Path(__file__).resolve().parents[1]/'.work/extend2/maps'
OUT.mkdir(parents=True,exist_ok=True)
rand = np.random.default_rng(429)
def save(name,data,q=95):
    pixels = np.clip(data,0,255).astype(np.uint8)
    if pixels.shape[2]==3:
        image = cv2.cvtColor(pixels,cv2.COLOR_RGB2BGR)
        cv2.imencode('.jpg',image,[cv2.IMWRITE_JPEG_QUALITY,q])[1].tofile(str(OUT/(name+'.jpg')))
    else:
        cv2.imencode('.png',cv2.cvtColor(pixels,cv2.COLOR_RGBA2BGRA))[1].tofile(str(OUT/(name+'.png')))

def noise(w,h,n,m=None,rng=rand):
    grid = rng.standard_normal((m or n,n),dtype=np.float32)
    u,v = np.meshgrid(np.arange(w,dtype=np.float32)*n/w,np.arange(h,dtype=np.float32)*len(grid)/h)
    return cv2.remap(grid,u,v,cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP)

# Keep the exposed aggregate continuous through the crosswalk and lane maps.
ASPHALT = np.array([97,92,86],np.float32)
PAINT = np.array([212,208,205],np.float32)

def paint_wear(w,h,rng):
    # Scuffed thermoplastic. Broad rubbed patches on the rails remain
    # visible in the mip chain, even when individual chips disappear.
    rub=noise(w,h,9,12,rng)+.46*noise(w,h,22,30,rng)
    grain=noise(w,h,84,112,rng)
    pits=np.maximum(0,grain+.58*rub-1.24)
    return 5.5*rub+3.25*grain-14.5*pits

def paving():
    # Independent stream for the extra detail. Keep the cloud and tile seeds.
    detail=np.random.default_rng(4758)
    for name,base,gain in [('asphalt',ASPHALT,.93),('concrete',[134,130,130],1.04),
                           ('paintmark',PAINT,1),('slate',[114,109,115],.83)]:
        n=1024
        light = sum(noise(n,n,i)*k for i,k in [(5,2.4),(14,1.35),(42,1.1),(125,.92),(512,1.62)])
        light += rand.normal(0,1.4,(n,n))
        if name=='concrete':
            y,x=np.mgrid[:n,:n].astype('f')/n
            # The finishing strokes run from NW to SE in A6/A68. V runs
            # down the bitmap. Vary their widths and break up the edges.
            warp=noise(n,n,5,rng=detail)
            axis=x-y+.009*warp+.002*noise(n,n,25,rng=detail)
            sweep=np.exp(-(np.sin(np.pi*axis)/.32)**2)
            grit=noise(n,n,11,rng=detail)
            light=.704*light+(7.86+1.7*grit)*sweep
            light+=(1.44+.35*warp)*np.sin(axis*14*np.pi)+.84*np.sin(axis*26*np.pi)
        elif name=='paintmark':
            light=.62*light+paint_wear(n,n,detail)
        elif name=='asphalt':
            light+=1.35*noise(n,n,4,18,detail)+.93*noise(n,n,42,13,detail)
        if name=='slate':
            y,x=np.mgrid[:n,:n].astype('f')/n
            d=np.minimum(np.abs((x*48+.5)%1-.5),np.abs((y*48+.5)%1-.5))
            light+=15-12*np.exp(-(d/.056)**2)
        light -= np.maximum(rand.normal(0,1,(n,n))-1.72,0)*(11 if name=='concrete' else 29)
        save(name,base+gain*light[:,:,None],91)
    for name,base,num,w in [('sandstone',[193,169,146],48,40),('wetbrick',[46,49,67],40,32)]:
        n = num*w
        j,i = np.indices((n,n),np.float32)
        u,v = i%w, j%w
        d = np.minimum(np.minimum(u,w-u),np.minimum(v,w-v))
        tone = rand.normal(0,3.3,(num,num))
        light = np.repeat(np.repeat(tone,w,0),w,1)
        light += noise(n,n,8)*3.4 + noise(n,n,60)*1.7 + rand.normal(0,2.1,(n,n))
        if name=='sandstone':
            # Cloudy pink-white patches settle a tile at a time, interrupted
            # by soft warm grout. 48 courses span 4.92 survey units.
            fleck=noise(num,num,6)*.223+noise(num,num,12)*.197+noise(num,num,23)*.174+tone*.025
            pale=np.clip(fleck-.166,0,.735)
            pale=np.repeat(np.repeat(pale,w,0),w,1)
            # Worn edges pick up a little of the stone colour. Preserve
            # the narrower cross joints and the actual tile repeat.
            wear=noise(n,n,174,rng=detail)
            light=.755*light+.96*wear
            du,dv=np.minimum(u,w-u),np.minimum(v,w-v)
            width=np.clip(1.+.064*wear,.84,1.15)
            joint=np.maximum(39*np.exp(-(du/(3.55*width))**2),
                             26*np.exp(-(dv/(2.74*width))**2))
            light-=joint*(1.+.052*noise(n,n,57,rng=detail))
            light+=4*np.exp(-((u-4.7)/2.3)**2)+4*np.exp(-((v-4.4)/2.3)**2)
            pixels=base+light[:,:,None]+pale[:,:,None]*[40,45,52]
            save(name,pixels,95)
            continue
        else:
            # A single UV strip with the full 52 tile courses across the
            # lane. Fade the daylight to the bake at the original Y=-8 seam.
            w,h=1536,1872
            y,x=np.mgrid[:h,:w].astype('f')
            x=(x+.5)/w*7.6-3.8
            y=(y+.5)/h*9.257
            a=np.abs(x)
            dx=np.abs((x+.07)%.14-.07)
            dy=np.abs((y+.09)%.14-.07)
            seed=rand.standard_normal((71,56),dtype='f')
            mottling=noise(w,h,7,9)*2.6+noise(w,h,34,43)*2.1
            stone=seed[((y+.02)/.14).astype('i'),((x+3.92)/.14).astype('i')]
            light=stone*3+mottling+rand.standard_normal((h,w),dtype='f')*.88
            light-=11*np.exp(-(np.minimum(dx,dy)/.007)**2)
            light+=5.5*np.exp(-((dy-.011)/.005)**2)
            # Leaf-filtered sunlight and the soft wash reflected from pink crowns.
            dapple=noise(w,h,9,11)+noise(w,h,25,31)*.49+noise(w,h,57,70)*.184
            shade=np.exp(-((y-7.54+.37*x)/1.13)**2)*np.exp(-((a-2.45)/2.19)**2)
            leaves=np.clip(.53+.32*dapple,.06,1.)
            sun=np.clip(1.47*y/9,0,1)*(1.-.62*leaves*shade)
            sun*=.96+.125*np.clip(dapple,-1.25,1.4)
            soft=np.exp(-((y-6.2)/1.8)**2)*np.exp(-(a/.92)**1.6)
            spray=np.exp(-((a-2.72)/.8)**2)*np.clip(noise(w,h,6,7)*.6+.11,0,.94)
            pixels=[30,36,53]+light[:,:,None]+sun[:,:,None]*[103,97,87]
            spray*=.4+.6*leaves
            pixels+=soft[:,:,None]*[29,28,19]+spray[:,:,None]*[55,14,28]
            fade=np.clip((y-.12)/2.3,0,1)
            near=[30,36,53]+(.66*stone+.36*mottling)[:,:,None]+np.maximum(0,stone-.56)[:,:,None]*[2,8,17]
            pixels=near+((fade*fade*(3.-2.*fade))[:,:,None])*(pixels-near)
            # Flower scatter is sampled with the wet street itself.
            scatter=np.random.default_rng(5816)
            for k in range(14640):
                X,Y=scatter.uniform(-3.8,3.8),scatter.uniform(0,9.257)
                ridge=.71+.31*np.cos(1.61*Y)+.14*np.sin(2.18*Y+X*2.11)
                if 3.8-abs(X)>ridge*scatter.uniform(.16,2.2): continue
                a,b=round((X+3.8)*w/7.6),round(Y*h/9.257)
                r=scatter.integers(3,8)
                tint=scatter.choice([[175.,107.,131.],[209.,131.,167.],[135.,84.,102.],[156.,91.,116.]])
                cv2.ellipse(pixels,(a,b),(int(r),int(r*.48)),scatter.uniform(0,180),0,360,tint.tolist(),-1)
            save(name,pixels,94)
            continue
        save(name,base+light[:,:,None],95)
    y,x = np.mgrid[-1:1:192j,-1:1:192j]
    shadow = np.zeros((192,192,4))
    shadow[:,:,:3]=[19,15,19]
    shadow[:,:,3]=np.clip((1-np.maximum(abs(y),abs(x)))*2.7,0,1)*245*np.maximum(0,1-.29*(x*x+y*y))
    save('shadow',shadow)


def wire():
    """Fine illuminated lattice on a continuous emissive sheet."""
    side=1024
    # 3.4 by 3.1 metre region. Pre-filter each illuminated rail and keep its
    # dark backing in the same texture to preserve coverage at intersections.
    panel=np.empty((side,side,3),np.uint8)
    panel[:]=[35,32,47]
    def p(u,v):
        x=(u-.5)*(1.62+1.112*v)-.307*np.sin(np.pi*v)
        z=2.128*v+(.44+.107*v)*np.sin(np.pi*u)
        return (round(side*(x/3.4+.5)),round(side*(1-(.2+z)/3.1)))
    for j in range(11):
        pts=np.array([p(j/10,k/64) for k in range(65)])
        cv2.polylines(panel,[pts],False,(145,166,166),9,cv2.LINE_AA)
    for j in range(6):
        pts=np.array([p(k/64,j/5) for k in range(65)])
        cv2.polylines(panel,[pts],False,(168,178,179),10,cv2.LINE_AA)
    save('wire',cv2.resize(panel,(512,512),interpolation=cv2.INTER_AREA),97)


def crossing():
    """Bake the white road paint with the asphalt visible between bands.

    One continuous sheet gives the mipmap generator an actual sample of
    the neighbouring lane, including when several bands fall in one pixel.
    Eight periods fit the image height, with no seam between repeats.
    """
    w,h=512,768
    y,x=np.mgrid[:h,:w].astype('f')
    side=np.minimum(x+.5,w-.5-x)/w
    inside=np.minimum(.2825-np.abs((y+.5)/(h/8)%1-.5), (side-.061)*5)
    # The mesh trims the outside of each rail. Cover the last texel fully.
    rail=(.042-side)*5
    rng=np.random.default_rng(29177)
    grain=rng.normal(0,3.4,(h,w,1))
    road=ASPHALT+grain+noise(w,h,7,10,rng)[:,:,None]*2.65
    paint=PAINT+grain+paint_wear(w,h,rng)[:,:,None]
    edge=.005*noise(w,h,80,120,rng)
    def stripe(name,distance):
        amount=np.clip(.5+(distance+edge)*23,0,1)[:,:,None]
        save(name,road+amount*(paint-road),96)
    stripe('crossing',np.maximum(inside,rail))
    band=np.minimum(.226-np.abs((y+.5)/(h/8)%1-.5), (side-.063)*5)
    stripe('cross_side',np.maximum(band,rail))
    # Filter the upper bronze louvers as a single surface when each
    # repeated fin projects to less than a sample in a distant view.
    t=np.arange(112,dtype='f')[:,None,None]/16
    a=np.interp(t%1,[0,.08,.26,.47,.55,.79,1],[0,.97,.82,.69,.14,.035,0])
    save('louvers',np.ones((1,16,1))*([41,35,40]+a*[132,120,92]),99)
    line=np.clip(.5+(.127-abs((x+.5)/w-.5))*42,0,1)
    save('lane',road+line[:,:,None]*(paint-road),95)


def sky():
    w,h = 3584,896
    # Periodic around the skyline. A cap of cool blue fades to pearl near the horizon.
    y = np.linspace(1,0,h,dtype=np.float32)[:,None]
    air = np.clip((y-.03)*2.79,0,1)**.59
    a = np.array([135,184,226],np.float32)
    b = np.array([13,81,157],np.float32)
    sky = a+(b-a)*air[:,:,None]
    field = sum(noise(w,h,4*i,i)*k for i,k in
                [(5,.61),(10,.33),(20,.21),(40,.108),(80,.061),(160,.034),(320,.025)])
    density = field+(1.1-abs(y-.133)*10.45)-1.18
    # A narrow, broken layer of low cloud above the remote western ridge.
    u=np.arange(w,dtype=np.float32)[None,:]/w
    west=np.exp(-((u-.872)/.063)**4)
    layer=.464*field+.68-abs(y-(.092+(u-.873)*.84))*13.35
    density=density*(1-west)+west*layer
    # Two smaller, broken cloud banks on either side of the shop roofs.
    for a in (.938,.064):
        density+=1.17*np.exp(-((u-a)/.028)**2-((y-.149)/.063)**2)
    cover = cv2.GaussianBlur(np.clip(density*3.8,0,1),(7,7),1.32)
    shade = np.clip(.59 + density*.49 + field*.21 - np.clip((.26-y)*3.6,0,.46),0,1)
    c = np.array([160,194,225],np.float32)
    clouds = c+shade[:,:,None]*([249,251,255]-c)
    save('horizon',sky+(clouds-sky)*cover[:,:,None],94)

if __name__=='__main__':
    paving()
    crossing()
    wire()
    sky()
