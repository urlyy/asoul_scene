"""Bake UV maps for scene 24 from measured colours. No footage is used as texture."""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

folder = Path(__file__).resolve().parents[1] / '.work' / 'zhijiang'
folder.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(24)


def field(w,h,n,m):
    v = rng.standard_normal((m,n), dtype=np.float32)
    return cv2.resize(v, (w,h), interpolation=cv2.INTER_CUBIC)


def write(name,values):
    im = Image.fromarray(np.clip(values,0,255).astype('uint8'))
    im.save(folder/name, quality=96, subsampling=0)


def board():
    w,h = 2048,1344
    # The two halves of the panel catch different colours of the evening sky.
    y,x = np.mgrid[:h,:w].astype('f')
    u,v = x/w,y/h
    paint = np.stack([119+48*u-15*v-15*u*v,132+34*u+2*v-15*u*v,142+22*u+11*v-20*u*v],2)
    rust = np.stack([81+25*u,36+7*u,50-6*u+4*u*u],2)
    rough = field(w,h,153,132)+.53*field(w,h,437,359)+.24*field(w,h,1012,804)
    # Most of the abrasion follows the top edge of the red strip.
    lip = 1036 + 2.4*field(w,h,28,2) + 1.2*rough
    for center,radius,depth in [(131,21,14),(304,30,9),(988,35,17),(1070,22,10),(1626,42,13),(1861,25,8)]:
        lip += depth*np.exp(-((x-center)/radius)**2)*(1+.29*rough)
    paint = np.where((y>lip)[:,:,None],rust,paint)
    region = np.exp(-abs(y-lip)/13)
    patina = 1.85*field(w,h,22,12)+.86*rough+1.5*field(w,h,w,h)
    patina += region*(12*rough+7)
    for cx,cy,rx,ry in [(137,1020,22,21),(280,1008,48,38),(967,357,19,22),(973,695,8,32),
                        (1192,734,12,28),(1409,696,13,22),(123,744,14,31),(1656,564,15,26)]:
        q=((x-cx)/rx)**2+((y-cy)/ry)**2
        patina -= np.exp(-q)*np.clip(26+13*rough,0,65)
    # Contact shadows where the clips overlap the face.
    for u0 in (.182,.5,.849):
        patina -= 29*np.exp(-((u-u0)/.022)**2)*(np.exp(-y/38)+np.exp((y-h)/37))
    patina -= 17*np.exp(-x/13) + 14*np.exp((y-h)/9)
    paint += patina[:,:,None]
    mask=Image.new('L',(w,h))
    draw=ImageDraw.Draw(mask)
    def text(word,font,size,x,y,step):
        f=ImageFont.truetype(font,size)
        for i,c in enumerate(word):
            draw.text((x+(i-(len(word)-1)/2)*step,y),c,font=f,fill=255,anchor='mm')
    text('枝江站','simhei.ttf',365,1078,459,388)
    for center,word in [(627,'ZHI'),(1051,'JIANG'),(1518,'ZHAN')]:
        text(word,'simhei.ttf',120,center,789,70)
    for s in (-1,1):
        draw.polygon([(1024+s*a,b) for a,b in [(74,950),(413,950),(413,925),
            (681,956),(413,984),(413,961),(74,961)]],255)
    alpha=np.asarray(mask,dtype='f')/255
    alpha*=np.clip(1-.017*rough,.85,1)
    mask=alpha[:,:,None]
    paint=paint*(1-mask)+(np.array([20,25,30])+patina[:,:,None]*.4)*mask
    # Folded rim, including a narrow light-catching upper bevel.
    paint[:10] += np.linspace(91,19,10)[:,None,None]
    paint[:,:8] += np.linspace(40,8,8)[None,:,None]
    paint[:,-7:] -= 32
    paint[-9:] -= 26
    write('board.png',paint)


def timber():
    # One UV strip per plank. The grain follows the rounded edge of each board.
    w,h=1536,96
    y,x=np.mgrid[:h,:w].astype('f')
    u,v=x/w,y/h
    planks=[]
    for j,base in enumerate([(145,110,102),(150,115,105),(155,119,105),(154,119,104),
                             (149,114,99),(143,108,97),(133,103,94),(157,119,106),
                             (153,115,102),(149,112,97),(141,108,96),(136,103,93)]):
        wave=1.8*field(w,h,5,3)+.36*field(w,h,16,5)
        fiber=field(w,h,8,71)
        if j in (1,3,6,8,10):
            r=((x-rng.uniform(195,1341))/62)**2+((y-44)/13)**2
            wave+=8*np.exp(-r)*np.sign(y-44)
            fiber-=3.3*np.exp(-r*3)
        line=np.sin((y+wave)*1.54+.54*field(w,h,9,14))
        grain=2.5*field(w,h,8,11)+1.65*field(w,h,53,84)+1.95*fiber+1.8*line
        grain+=.88*field(w,h,w,h)+1.55*field(w,h,57,34)
        # A soft pool from the shelter and darkening where the iron cheeks touch.
        shade=.843+.175*np.exp(-((u-.587)/.424)**2)
        shade-=.17*(np.exp(-u/.030)+np.exp((u-1)/.030))
        shade-=.115*np.exp(-((v-.172)/.074)**2)+.075*np.exp(-((v-.85)/.08)**2)
        shade+=.057*np.exp(-((v-.237)/.058)**2)
        planks.append(np.array(base)*shade[:,:,None]+grain[:,:,None]*[1.21,.96,.85]+[1,1,5])
    write('cedar.jpg',np.vstack(planks))


def metal():
    # Front centre is u=.5. The post wraps in a single UV island with its seam at the back.
    w,h=320,3584
    y,x=np.mgrid[:h,:w].astype('f')
    u,v=x/w,1-y/h
    z=.674+v*6.36
    a=(u-.5)*np.pi*2
    small=field(w,h,171,1994)
    cloud=field(w,h,28,364)
    scale=field(w,h,91,1031)+.52*small
    n=field(w,h,w,h)
    chips=1.25*cloud+.87*field(w,h,43,623)+.52*scale
    for u0,z0,uw,zh in [(.558,1.566,.06,.096),(.464,.914,.026,.022),(.441,2.153,.014,.029),
                        (.519,2.034,.019,.048),(.441,3.198,.052,.081),(.485,4.278,.035,.038)]:
        q=((u-u0)/uw)**2+((z-z0)/zh)**2
        chips+=4.9*np.exp(-q*.94)+2.1*np.exp(-((q-.63)/.39)**2)
    wear=np.clip((chips-3.13)*.84,0,1)
    light=.777+.145*np.cos(a-.52)+.11*np.exp(-((a-1.08)/.38)**2)+.06*np.cos(2*a-.2)
    tint=np.clip((z-1.2)/4.5,0,1)
    post=np.array([100,102,116])*light[:,:,None]+tint[:,:,None]*[42,31,23]
    post+=(n*2.66+scale*1.96+cloud*1.28+field(w,h,27,62)*1.88)[:,:,None]
    post=post*(1-wear[:,:,None]*.66)+wear[:,:,None]*[8,8,12]
    write('zinc.jpg',post)
    # Old paint on the tapered concrete foot. Fine aggregate is darker along the waterline.
    w,h=768,768
    y,x=np.mgrid[:h,:w].astype('f')
    u,v=x/w,y/h
    scale=field(w,h,50,54)+.48*field(w,h,176,154)
    chips=field(w,h,26,27)+.72*scale
    stripe=np.mod((u-.89*v+.028*np.sin(v*7)+.0023*scale)*3.39+.12,1.)<.436
    c=np.where(stripe[:,:,None],[100.,28.,43.],[137.,150.,155.])
    c*=((.98-.22*v+.046*u)-.27*np.exp(-u/.056)-.12*np.exp(-v/.068))[:,:,None]
    c+=((3.27*scale+3.3*field(w,h,w,h))+1.36*field(w,h,16,13))[:,:,None]
    wear=np.clip((chips-2.28)*.83,0,1)[:,:,None]
    write('bollard.jpg',c*(1-wear)+[65,68,72]*wear)
    # One wrap avoids two very close cylindrical surfaces at the distant poles.
    t=(u-.5)*2*np.pi
    stripe=np.mod((.727*v-.066-.062*np.sin(t+.3))/.154,1.)<.51
    c=np.where(stripe[:,:,None],[193.,147.,48.],[26.,32.,43.])
    c*=((.76+.23*np.cos(t-.76))[:,:,None])
    write('sleeve.jpg',c*(1-.59*wear)+scale[:,:,None]*2.8)


if __name__=='__main__':
    board()
    timber()
    metal()
