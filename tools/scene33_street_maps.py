"""Surface textures & printed designs recovered for 33. All sources remain local."""
from math import sin, cos, tau
from pathlib import Path
from functools import lru_cache
import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import scene31_mesh as g

ROOT = Path(__file__).resolve().parents[1]
MAPS = ROOT/'.work/extend2/maps'
FILM = ROOT.parent/'scenes_todo/16/一镜到底！舞动吧，枝江！.mp4'
FONT = Path('C:/Windows/Fonts')
SEED = 332111


def cached(name, file, mask=False):
    if name not in g.paints:
        im = cv.imdecode(np.fromfile(str(file), 'u1'), cv.IMREAD_UNCHANGED)
        g.paint(name, cv.cvtColor(im, cv.COLOR_BGRA2RGBA if mask else cv.COLOR_BGR2RGB), mask)


def prints():
    # Only the ink inside each sign's four inner corners. Never use the
    # original frame as an environment, baked view, or surface outside the sign.
    cap = cv.VideoCapture(str(FILM))
    if not cap.isOpened():
        raise FileNotFoundError(FILM)
    def read(key, seconds, corners, w, h, strip=None):
        cap.set(cv.CAP_PROP_POS_FRAMES, round(seconds*30))
        ok, frame = cap.read()
        if not ok:
            raise RuntimeError(key)
        m = cv.getPerspectiveTransform(np.float32(corners), np.float32(
            [(0,0),(w,0),(w,h),(0,h)]))
        atlas = cv.warpPerspective(frame,m,(w,h),flags=cv.INTER_CUBIC,
                                   borderMode=cv.BORDER_REFLECT_101)
        if strip:
            # The upper edge of each large screen masks the top of the name.
            # Recover that strip from the unobstructed smaller sign on the kiosk.
            t,x0,y0,x1,y1,v,hiding=strip
            cap.set(cv.CAP_PROP_POS_FRAMES, round(t*30))
            ok,still=cap.read()
            if not ok: raise RuntimeError(t)
            capline=cv.resize(still[y0:y1,x0:x1],(w,v),interpolation=cv.INTER_CUBIC)
            alpha=np.linspace(0,1,4)[:,None,None]
            capline[-4:]=alpha*atlas[hiding-4:hiding]+(1-alpha)*capline[-4:]
            atlas=np.vstack((capline,atlas[hiding:]))
        g.paint(key,atlas[:,:,::-1])
    # Both signs are fully exposed in these two frames, right down to the
    # felt-tip writing on the cut-out characters. Keep their frames in 3D.
    read('宠物立牌',59.9,[(784,388),(989,387),(989,810),(784,806)],308,626)
    read('清仓甩卖',54,[(369,188),(805,188),(805,305),(369,305)],548,148)
    read('首饰彩牌',19.4, [(461,-6),(1234,23),(1235,253),(460,238)], 990,300)
    read('入口竖牌',4.8,[(161,405),(331,403),(328,689),(158,690)], 300,492)
    read('海报粉贝',33.52,[(236,106),(593,100),(602,564),(253,580)], 432,570)
    read('海报粉嘉',81.13,[(678,123),(950,123),(949,475),(686,475)], 384,500,(9.1,839,402,1078,438,57,35))
    read('海报粉乃',82.65,[(337,16),(748,32),(754,540),(348,542)], 450,561,(18.3,683,542,826,561,61,36))
    read('店门蓝贴',28,[(320,84),(514,85),(516,346),(325,346)],386,514)
    read('侧门图案',4,[(1692,405),(1818,402),(1818,571),(1694,573)],252,336)
    for j in range(4):
        cached('沿街海报'+str(j),MAPS/('flyer%d.jpg'%j))
    cap.release()


@lru_cache(maxsize=64)
def font(size, face='msyhbd.ttc'):
    return ImageFont.truetype(str(FONT/face),size)


def text(d, pt, label, size, color, face='msyhbd.ttc', stroke=0, edge=None):
    d.text(pt,label,font=font(size,face),fill=color,anchor='mm',
           stroke_width=stroke,stroke_fill=edge)


def board(w,h,background):
    im=Image.new('RGB',(w,h),background)
    return im,ImageDraw.Draw(im)


def signs():
    im,d=board(688,392,'#cdd5ea')
    for i,word in enumerate(('晃悠悠 智力+10%','季度限定 狐狸套装','呆毛已售罄')):
        text(d,(344,74+119*i),word,67,'#303447','simkai.ttf',1)
    g.paint('手写便签',np.array(im))
    for label in ('加碗面','拉面','A-SOUL'):
        im,d=board(156*len(label)+38,179,'#30293c')
        if label == 'A-SOUL':
            d.rectangle((0,0,im.width,im.height),fill='#4035c3')
            text(d,(im.width/2,79),label,131,'#e2d9fa','arialbd.ttf')
        else:
            edge='#6cecf4' if len(label)>2 else '#ffe384'
            text(d,(im.width/2,80),label,142,edge,stroke=7,edge='#fff6bf')
            p=np.asarray(im).astype(float)
            glow=cv.GaussianBlur(p,(0,0),10)
            g.paint(label,p+glow*.25)
            continue
        g.paint(label,np.array(im))
    im,d=board(1200,256,'#a6adbb')
    for j,name in enumerate(('狐狸耳朵','扫帚','蝴蝶结','呆毛','狐狸尾巴','玫瑰剑')):
        x,y=(j%4)*300,(j//4)*128
        d.rectangle((x+1,y+1,x+299,y+127),outline='#4a4552',width=7)
        text(d,(x+150,y+61),name,52,'#424559','simkai.ttf')
    g.paint('饰品铭牌',np.array(im))
    im,d=board(480,820,'#2b2431')
    for j,colors in enumerate(('#a1364e','#388692','#974941','#439484','#518e8f','#3372bc','#8193af','#b99870')):
        v=30+95*j
        d.rounded_rectangle((26,v,454,v+83),11,fill=colors)
        text(d,(240,v+35),('菜单','叉烧拉面 +1000MP','哈密瓜 +2000HP','加碗面 +1000HP','海鲜拉面 +500MP','火鸡面 +30%魔法攻击','螺蛳粉(不加辣) +30%物理攻击','乌冬面 +500MP')[j],(42 if j==0 else 23 if j==6 else 33),'#efe6d3')
    g.paint('餐牌',np.array(im))
    fireworks()
    pets()
    shop_cat()


def fireworks():
    rng=np.random.default_rng(SEED+1)
    img=np.zeros((512,896,3),np.uint8)
    for x,y,r in ((199,307,232),(739,289,238),(436,385,201),(526,176,136),(90,466,166)):
        for j in range(148):
            a=rng.random()*tau
            s=rng.uniform(.53,1)*r
            col=tuple(rng.uniform(.55,1)*np.array((244,rng.integers(64,200),53)))
            for i in range(13):
                t=(i+rng.random())/14
                p=(int(x+cos(a)*s*t),int(y+sin(a)*s*t+t**2*42))
                cv.circle(img,p,int(rng.integers(1,3)),col,-1,cv.LINE_AA)
    img=img.astype(float)
    glow=cv.GaussianBlur(img,(0,0),4)
    im=Image.fromarray(np.clip(img+glow*2.1+[27,12,20],0,255).astype('u1'))
    d=ImageDraw.Draw(im)
    text(d,(448,125),'New Year',152,'#fff5d9','timesbd.ttf',3,'#372617')
    g.paint('烟火',np.array(im))


def pets():
    # UVs for the printed dog silhouettes above the shop and the separate
    # bone-shaped backlight. At 49s the tree masks part of the lettering,
    # at 77s all four characters are clear but the top is out of frame.
    film=cv.VideoCapture(str(FILM))
    def sample(frame,points,dest):
        film.set(cv.CAP_PROP_POS_FRAMES,frame)
        ok,sheet=film.read()
        if not ok:raise RuntimeError(frame)
        mat=cv.getPerspectiveTransform(np.float32(points)*(1920/672),np.float32(dest))
        return cv.warpPerspective(sheet,mat,(1400,570),flags=cv.INTER_CUBIC)[:,:,::-1].copy(),mat
    head,m=sample(1476,[(312,223),(546,174),(546,278),(312,318)],[(56,188),(1344,188),(1344,565),(56,565)])
    art,_=sample(2310,[(277,25),(550,-18),(550,60),(277,92)],[(124,263),(1276,263),(1276,554),(124,554)])
    # The substrate has a curved edge independent of the artwork contour.
    mask=np.zeros((570,1400),'u1')
    for u in (191,1209):
        for v in (301,452):
            cv.ellipse(mask,(u,v),(134,116),0,0,360,255,-1,cv.LINE_AA)
    cv.rectangle(mask,(182,195),(1217,567),255,-1)
    outline=np.float32([(339,248),(340,230),(345,224),(344,218),(349,204),(353,202),
        (359,205),(366,199),(370,205),(373,193),(379,193),(386,186),(396,190),(401,183),
        (406,183),(412,190),(412,204),(419,213),(424,208),(422,186),(427,185),
        (435,193),(444,190),(450,179),(455,178),(457,196),(461,193),(457,176),(462,169),
        (465,169),(469,158),(474,157),(481,160),(487,154),(491,145),(499,140),
        (510,137),(521,142),(525,150),(522,161),(515,171),(506,173),(499,171),
        (504,206),(499,211),(469,218),(434,226),(395,230),(366,241),(346,248)])
    pts=cv.perspectiveTransform((outline*1920/672)[None],m)[0]
    # Keep every dog's position relative to its neighbour and seat the paws
    # on the top lip of the bone, independently of the crop height.
    dogs=np.zeros_like(mask)
    cv.fillPoly(dogs,[np.rint(pts).astype('i')],255,lineType=cv.LINE_AA)
    v,u=np.indices(mask.shape)
    ink=np.full_like(head,(218,207,200))
    lit=(v>201)&(u<1268)&(u>131)&(v<540)&(art.min(2)>148)&(art.max(2)-art.min(2)<66)
    ink[lit]=art[lit]
    ink[dogs>0]=head[dogs>0]
    film.release()
    g.paint('宠物店招',np.dstack((ink,np.maximum(dogs,mask))),True)


def shop_cat():
    # Separate drawings for the four stacked panels above the blocked lane.
    im,d=board(640,900,'#ebeaf1')
    edge,ivory='#322735','#fffbfa'
    d.polygon([(6,677),(103,441),(132,231),(227,299),(401,291),(494,238),
               (516,423),(550,541),(498,612),(432,652),(603,828),(6,896)],
              fill=ivory,outline=edge,width=11)
    for i in (172,460):
        d.polygon([(i,294),(i+23,317),(i-21,329)],fill='#e1bfbd')
    for x in (251,410):
        d.ellipse((x-36,412,x+36,487),fill='#4e3344')
        d.ellipse((x-10,419,x+11,446),fill=ivory)
        d.ellipse((x+8,451,x+25,468),fill=ivory)
        d.ellipse((x-47,502,x+38,516),fill='#f0bfba')
    d.arc((302,468,332,494),14,175,fill=edge,width=6)
    d.arc((330,469,362,495),24,165,fill=edge,width=6)
    d.polygon([(0,670),(184,486),(398,688),(30,819)],fill='#2b2331',outline=edge,width=5)
    for i,c in enumerate('枝江饰品'):
        x,y=88+i*124,775-i*30
        d.rounded_rectangle((x-57,y-59,x+57,y+59),22,fill='#cd3041',outline='#571b26',width=8)
        text(d,(x,y-5),c,86,ivory)
    g.paint('白猫灯箱',np.array(im))


def surfaces():
    rng=np.random.default_rng(SEED)
    n,w=1024,32
    y,x=np.indices((n,n))
    a,b=x%w,y%w
    grain=rng.normal(0,4,(n//w,n//w))[y//w,x//w]+rng.normal(0,2.5,x.shape)
    grain-=np.exp(-(np.minimum(a,b)/1.1)**2)*33
    grain+=np.exp(-((np.minimum(w-a,w-b)-2)/1.2)**2)*10
    g.paint('小方砖',grain[:,:,None]+[146,144,142])
    y,x=np.indices((320,800))
    weave=(x%3==0)*4+(y%3==1)*6+rng.normal(0,3,x.shape)
    weave-=21*np.exp(-np.minimum(np.minimum(x,800-x),np.minimum(y,320-y))/4)
    g.paint('暗红织毯',weave[:,:,None]+[111,49,53])
    y,x=np.indices((512,512))
    main=np.full((512,512,3),[144,128,121],dtype='u1')
    for j in range(280):
        p=rng.integers(0,512,size=2)
        cv.ellipse(main,tuple(p),(rng.integers(2,7),rng.integers(2,7)),rng.random()*180,0,360,
                   [(83,61,65),(68,57,51),(184,158,160),(82,78,98)][rng.integers(4)],-1,cv.LINE_AA)
    g.paint('水磨石',main)
    for name,key in [('asphalt','Asphalt'),('paintmark','街道标线'),('concrete','街道混凝土'),('live','灯杆横屏')]:
        cached(key,MAPS/(name+'.jpg'))
    for stem in ('bloom','leaf'):
        for j in range(3):
            key=stem+str(j)
            cached(key,MAPS/(key+'.png'),True)


def build():
    surfaces()
    signs()
    prints()
