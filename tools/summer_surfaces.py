"""Tileable yarn/wood detail and object-space sunlight for the summer set."""
import numpy as np
from math import cos, sin

def swatches(folder):
    from PIL import Image
    rng = np.random.default_rng(29)
    y,x = np.mgrid[:768,:768]/768
    a,b = 2*np.pi*64*x, 2*np.pi*64*y
    def noise(w,h):
        # Random-phase periodic bands, with a different aspect ratio per surface.
        return sum(np.sin(2*np.pi*(x*rng.integers(1,w)+y*rng.integers(-h,h+1)+rng.random()))
                   for _ in range(9))/3
    def tile(name,data):
        t = np.clip(data,0,255).astype('uint8')
        Image.fromarray(t).convert('RGB').save(folder/(name+'.jpg'),quality=96)
    speck = rng.normal(0,1,x.shape)
    warp = np.cos(a+.33*np.sin(b*.5))
    weft = np.sin(b+.33*np.cos(a*.5))
    pick = .5+.5*np.cos((a+b)*.5)
    tile('linen',246+7*(warp*pick+weft*(1-pick))+2.4*speck)
    tile('silk',250+3*np.sin(2*a+b)+2.1*np.sin(a-b)+1.5*speck)
    tile('rug',231+26*(warp*pick+weft*(1-pick))+10*np.cos(a*.5-b*.5)+
         4*noise(26,21)+9*speck+3*noise(72,2))
    tile('border',234+6*noise(9,6)+5*noise(55,52)+10*speck+5*np.cos(a+weft))
    tile('timber',242+3*speck+4*noise(85,2)+4*noise(31,1)+2*noise(140,3))
    tile('floor',248+2*speck+3*noise(4,82)+2*noise(2,16)-10*(np.mod(y*6,1)<.008))
    # Five-harness satin, floating warp and fine irregular weft. Mipmaps
    # suppress the individual yarns when the weave falls below pixel scale.
    threads = 150
    lift = ((np.floor(threads*x)-2*np.floor(threads*y)) % 5 == 0)
    crossing = np.where(lift,np.cos(threads*2*np.pi*y),np.cos(threads*2*np.pi*x))
    tile('satin',250+4.1*crossing+1.6*speck+1.9*noise(2,109)+1.3*noise(132,4))

def smooth(x):
    t = np.clip(x,0,1)
    return t*t*(3-2*t)

def daylight(x,y):
    # Right window and its two crossbars, projected on the floor plane.
    u = x+.069*y
    v = y-.094*x
    light = smooth((u-.175)/.24)*smooth((v+6.721)/.074)*smooth((-v-.47)/.08)
    light *= 1-.52*np.exp(-((v+5.36)/.049)**2)-.39*np.exp(-((u-2.53)/.045)**2)
    light *= 1-.46*np.exp(-((u-3.06)/.053)**2)-.33*np.exp(-((u-3.22)/.042)**2)
    return light

def floor_color(x,y,material):
    L = daylight(x,y)
    if material=='rug':
        c = [181,140,160]
        sun = [84,71,63]
    elif material=='border':
        c = [79,87,128]
        sun = [76,44,32]
    else:
        c = [192,167,165]
        sun = [64,43,18]
    color = c+L[:,None]*sun
    def tint(f,rgb):
        color[:] += f[:,None]*rgb
    def gauss(dx,dy,rx,ry):
        return np.exp(-((dx/rx)**2+(dy/ry)**2))
    tint(gauss(x+4,y+3,2,3),[-18,9,29])
    tint(gauss(x-3,y+2,2,4),[14,7,4])
    tint(gauss(x,y+2.6,2.5,3.4),[16,14,14])
    # Continuous distance field at the sofa contact, including its rounded wings.
    X=x-.019
    a=np.clip(X,-1.83,1.83)
    front=-2.202-.24*np.sin(a*np.pi/3.45)**2-.025*a
    back=-.77-.2*(a/2)**2
    h=(back-front)*.5
    dist=np.hypot((X-a)/.59,(y-(front+back)*.5)/h)-1
    shadow=.18*np.exp(-np.maximum(0,dist)*3.9)+.31*np.exp(-np.maximum(0,dist)*21)
    for cx,cy,r in [(-4.28,-.93,.226),(4.29,-.81,.226),(-2.762,-1.91,.27)]:
        d=np.maximum(0,np.hypot(x-cx,y-cy)-r)
        shadow+=.18*np.exp(-d*6)+.34*np.exp(-d*44)
        shadow+=.13*gauss(x-cx+.22,y-cy,.52,.3)
    u,v=x+2.865,y+3.043
    a,b=cos(.8533),sin(.8533)
    i,j=u*a+v*b,v*a-u*b
    shadow+=.41*gauss(i,j,.56,.356)+.34*gauss(i+.046,j+.488,.327,.138)
    shadow+=.35*gauss(abs(i)-.394,abs(j)-.239,.046,.046)
    shadow+=.38*np.exp(-np.hypot(np.maximum(abs(x)-2.095,0),np.maximum(abs(y+.367)-.231,0))*23)
    shadow+=.2*gauss(x-3.67,y+.98,.56,.25)
    shadow+=.12*gauss(x-3.33,y+.98,.69,.37)
    shadow+=.3*gauss(abs(x)-4.96,y+.85,.14,.78)
    shadow+=.12*np.exp(-abs(y)*7)+.1*np.exp(-abs(abs(x)-5.23)*6)
    if material=='floor':
        shadow+=.23*np.exp(-np.hypot(np.maximum(abs(x)-3.87,0),np.maximum(abs(y+5.01)-3.46,0))*35)
        tint(gauss(x+4.62,y+5.6,.9,1.98),[-4,19,33])
        tint(gauss(x+4.29,y+5.6,.23,2.12),[28,37,42])
        shadow+=.37*gauss(x+4.81,y+5.6,.38,2.46)
    return color*(1-np.minimum(.72,shadow[:,None]))

if __name__=='__main__':
    from pathlib import Path
    folder = Path(__file__).resolve().parents[1]/'.work/todo20'
    folder.mkdir(parents=True,exist_ok=True)
    swatches(folder)
