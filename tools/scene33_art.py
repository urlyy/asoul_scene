"""Surface maps for 33. All coordinates below refer to a printed object, never the camera."""
from pathlib import Path
from math import sin, cos, pi
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import scene31_mesh as g

WORK = g.ROOT/'.work'/'33'
MAPS = g.ROOT/'.work'/'extend2'/'maps'
INPUT = WORK/'sources'
UV = [(0,1),(1,1),(1,0),(0,0)]


def bitmap(path):
    return np.asarray(Image.open(path).convert("RGB"))


def font(n, bold=True):
    return ImageFont.truetype('msyhbd.ttc' if bold else 'msyh.ttc', n)


def letters(d, s, x, y, size, color, space=0, bold=True):
    f = font(size,bold)
    width = sum(f.getlength(c) for c in s) + (len(s)-1)*space
    x -= width/2
    for c in s:
        d.text((x,y),c,font=f,anchor='lm',fill=color)
        x += f.getlength(c)+space


def signatures(video):
    # Sample the exposed print at the left of the opening, 01:06.8. The
    # existing copy in 2 has a foreground obstruction across its centre.
    cap = cv2.VideoCapture(str(video))
    cap.set(cv2.CAP_PROP_POS_FRAMES,2004)
    ok,img = cap.read()
    cap.release()
    if not ok or img.shape[:2]!=(1080,1920):
        raise RuntimeError("Expected 1080p reference for 33")
    quad = np.float32([(1116,168),(1418,117),(1429,731),(1121,743)])
    to = np.float32([(0,0),(559,0),(559,995),(0,995)])
    uv = cv2.getPerspectiveTransform(quad,to)
    bella = cv2.warpPerspective(img[:,:,::-1],uv,(560,996),flags=cv2.INTER_CUBIC)
    for name in ('Bella','Diana','Eileen'):
        g.paint(name,bella if name=='Bella' else bitmap(INPUT/(name+'.png')))
    # Dual screen sizes share the original artwork. Last title stroke at
    # row 889, event credit starts at 898. Confine the extra width to the
    # ice and stave margins so that faces keep their original proportions.
    group = bitmap(INPUT/'Winter.png')[:893]
    g.paint('Winter',group)
    y,x = np.mgrid[:893,:2188].astype('f')
    u = abs(x-1093.5)
    q = np.maximum(u-575.,0.)/518.5
    distance = u - 246.*q**1.65
    trio = cv2.remap(group,847.5+np.sign(x-1093.5)*distance,y,cv2.INTER_CUBIC,
                     borderMode=cv2.BORDER_REPLICATE)
    g.paint('Trio',trio)
    # Use only the central group for the vinyl over the two body panels.
    # The coachwork and window show through the unprinted margins.
    fade=np.clip((1020-u)/358,0,1)*np.clip((847-y)/186,0,1)*np.clip((y+4)/85,0,1)
    fade=fade*fade*(3-2*fade)
    shade=np.clip((trio.astype('f').max(2)-31)/96,0,1)
    rgba=np.dstack((trio,255*fade*(.12+.88*shade)))
    g.paint('车身三人贴绘',rgba,'BLEND')


def signs():
    im=Image.new('RGB',(1792,316),'#211f28')
    d=ImageDraw.Draw(im)
    letters(d,'跨海大桥候车亭',896,128,133,'#edeaed',14)
    letters(d,'KUAHAIDAQIAO HOUCHETING',896,244,44,'#dad8df',18)
    g.paint('Destination',np.array(im))
    im=Image.new('RGB',(1152,252),'#cbc6bc')
    d=ImageDraw.Draw(im)
    letters(d,'跨海大桥候车亭',576,120,126,'#332e39',11)
    g.paint('Flag',np.array(im))

    # Dark folded trim in the three-member version, continuous across corners.
    h,w=192,1024
    y,x=np.mgrid[:h,:w].astype('f')
    v=y/(h-1)
    wash=16+10*v+3.8*np.cos(2*np.pi*x/w)
    wash+=13*np.exp(-((v-.036)/.03)**2)+9*np.exp(-((v-.923)/.014)**2)
    g.paint('候车亭深灰饰面',wash[...,None]+[6.,5.,10.])
    im=Image.new('RGB',(450,112),'#3b373a')
    letters(ImageDraw.Draw(im),'饮品',225,51,58,'#f5eddb',16)
    g.paint('Drinks',np.array(im))


def tiles():
    # A tileable herringbone bond. Long edges of each brick meet two short
    # edges. Build chamfers in metric units so oblique views still read.
    N=1536
    y,x=np.mgrid[:N,:N].astype('f')/128.
    dx,dy=np.floor(x),np.floor(y)
    k=(dx+dy)%4
    side=k<2
    a=np.where(side,x%1+k,y%1+k-2)
    b=np.where(side,y%1,x%1)
    seed=((dx-np.where(side,k,0))%12+12*((dy-np.where(side,0,k-2))%12)).astype(int)
    rng=np.random.default_rng(331)
    dist=np.minimum(np.minimum(a,2-a),np.minimum(b,1-b))
    edge=np.clip((dist-.018)*46,0,1)
    detail=rng.normal(size=(N,N)).astype('f')*2.2
    for n,amp in [(16,2.1),(40,1.9),(150,1.6),(480,1.2)]:
        flow=rng.normal(size=(n,n)).astype('f')
        detail+=amp*cv2.resize(flow,(N,N),interpolation=cv2.INTER_CUBIC)
    val=rng.normal(0,4,144)[seed]+detail
    bevel=np.exp(-((dist-.034)*73)**2)*np.where((a<.05)|(b>.95),12,-18)
    tint=np.array([213,202,183],dtype='f')+(val+bevel)[...,None]
    mix=np.array([59,52,49])+detail[...,None]*1.5
    g.paint('Promenade',mix+(tint-mix)*edge[...,None])
    g.paint('Asphalt',bitmap(MAPS/'asphalt.jpg'))
    for i in range(3):
        leaf=np.asarray(Image.open(MAPS/f'leaf{i}.png').convert('RGBA'))
        g.paint('leaf'+str(i),leaf,True)


def make():
    movie=next((g.ROOT.parent/'scenes_todo'/'16').glob('A-SOUL*.mp4'))
    signatures(movie)
    signs()
    tiles()
