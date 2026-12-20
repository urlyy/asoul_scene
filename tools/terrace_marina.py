"""The two river banks, apartment blocks, moorings and fountain for 22."""
from math import sin, cos, pi, tau
from random import Random
import numpy as np
import cv2
from terrace_quay import WATER

LAND = WATER + 1.5


def water_surface(face, paint):
    # Tangential streaks and a broad band of sun glitter on the river.
    # Its coordinates are fixed in the horizontal water plane.
    h, w = 1536, 4096
    gen = np.random.default_rng(131)
    def noise(a, b):
        return cv2.resize(gen.standard_normal((a,b),dtype='f'),(w,h),interpolation=cv2.INTER_CUBIC)
    x = np.linspace(-63,257,w,dtype='f')[None,:]
    y = np.linspace(277,101,h,dtype='f')[:,None]
    wave = .64*noise(255,119)+.54*noise(578,326)+.59*noise(1081,720)+.36*noise(h,w)
    scatter = np.exp(-((x-.713*y)/18.4)**2-((y-221)/32)**2)
    bloom = np.exp(-((x-.711*y)/11)**2-((y-221)/21)**2)
    glint = np.maximum(0,wave-1.97+scatter*.96)**2
    tint = np.exp(-((y-211)/76)**2-((x-115)/137)**2)
    img = np.empty((h,w,3),dtype='uint8')
    for k in range(3):
        c = [132,129,158][k]+[26,14,12][k]*tint
        c += wave*3.1 + glint*(42+scatter*120)
        c += scatter*[48,48,45][k]+bloom*[31,32,32][k]
        img[:,:,k] = np.clip(c,0,255)
    paint('Water',img)
    face([(-950,-950,WATER),(950,-950,WATER),(950,950,WATER),(-950,950,WATER)],
         'ffffff','Water',[((x+63)/320,(277-y)/176) for x,y in
                          [(-950,-950),(950,-950),(950,950),(-950,950)]])
    # The distant edge of the sun path catches individual ripples.
    rng = Random(127)
    placed=[]
    for _ in range(590):
        y=rng.gauss(222,10.7)
        x=.697*y+rng.gauss(-3,10.6)
        if not 199<y<250 or not 130<x<183:
            continue
        l=rng.uniform(.10,.82)
        b=rng.uniform(.045,.29)
        # Only one fleck may occupy a given ripple.
        if any(abs(x-x0)<l+l0 and abs(y-y0+.48*(x-x0))<b+b0 for x0,y0,l0,b0 in placed):
            continue
        placed.append((x,y,l,b))
        z=WATER+.038
        face([(x-l,y+l*.48,z),(x,y+b,z),(x+l,y-l*.48,z),(x,y-b,z)],
             ['ebd5ee','fff9dd','f8e7fc','fffaff'],'Glitter')


def banks(face, box, rod, tree):
    # A continuous embankment. The small bend by the western shopping arcade
    # is tangent to the waterside walk. Both apartment footprints are inland.
    near=[(-915,126.5),(-50,126.5)]
    for i in range(1,35):
        t=i/34
        near.append((-50+36*t,123+3.5*cos(pi*t)))
    near.append((915,119.5))
    far=[(-915,223),(49,223),(155,261),(915,261)]
    for path,landward in [(near,-1),(far,1)]:
        for (a,y),(b,v) in zip(path,path[1:]):
            def strip(l,r,z1,z2,c):
                face([(a,y+l*landward,z1),(b,v+l*landward,z1),
                      (b,v+r*landward,z2),(a,y+r*landward,z2)],c)
            back=-876 if landward<0 else 910
            face([(a,y,LAND),(b,v,LAND),(b,back,LAND),(a,back,LAND)],'b38a89')
            strip(0,0,WATER-1,LAND,['744e65','744e65','aa7581','aa7581'])
            strip(-.028,-.028,LAND-.26,LAND+.09,'d89483')
            strip(-.028,.53,LAND+.09,LAND+.09,'ffceaa')
            strip(.53,.53,LAND,LAND+.09,'966e7e')
            strip(.56,3.54,LAND+.024,LAND+.024,'cf9386')
            strip(3.54,3.82,LAND+.039,LAND+.039,'e8ad95')
            strip(3.82,7.81,LAND+.035,LAND+.035,'896877')
            strip(7.81,8,LAND+.043,LAND+.043,'e5ad92')
    # Move trees along the pavement, away from the water and the rooflines.
    near_rng=Random(441)
    for x in range(-176,189,8):
        y=123+3.5*cos(pi*np.clip((x+50)/36,0,1))
        tree(x+near_rng.uniform(-1.05,1.05),y-2.15)
    # A short planted return on the arcade roof follows the round corner
    # seen from the west. It is fully supported, well inside the embankment.
    cx,cy,rad,z=-20.8,103.1,6.19,-17.96
    outline=[(cx+rad*cos(t),cy+rad*sin(t)) for t in np.linspace(-pi/2,pi/2,27)]
    outline.extend([(-27.5,cy+rad),(-27.5,cy-rad)])
    for i,(x,y) in enumerate(outline):
        u,v=outline[i-1]
        face([(cx,cy,z),(x,y,z),(u,v,z)],'b9857f')
        face([(x,y,LAND-.2),(u,v,LAND-.2),(u,v,z),(x,y,z)],['965968','995c67','c07a70','c68170'])
        rod((x,y,z),(u,v,z),.116,'efb68e',6)
    for a in (-1.35,-.61,.28,1.17):
        tree(cx+4.51*cos(a),cy+4.51*sin(a),z,.51)

    for x in range(-170,191,9):
        v=x+near_rng.uniform(-1.5,1.2)
        y=223+38*np.clip((v-49)/106,0,1)
        tree(v,y+1.96)
    for x in (74,94,128):
        tree(x,225.5+38*(x-49)/106)
    for x in range(-190,191,7):
        y=123+3.5*cos(pi*np.clip((x+50)/36,0,1))
        dy=3.5*pi/36*sin(pi*(x+50)/36) if -50<x<-14 else 0
        rod((x-1,y-5.8+dy,LAND+.05),(x+1,y-5.8-dy,LAND+.05),.047,'f2c1a7',5)


def apartments(face, box):
    # The west ends step in beneath the parapet. The lower floors line the
    # inland street; only the upper storeys clear the terrace balustrade.
    for front,y,w,d,top in [(True,88.85,6.84,8.58,-13.08),
                            (False,100.83,7.11,8.69,-12.60)]:
        x=29.94 if front else 29.2
        end=x+w
        cut=.62
        outline=[(x,y),(end,y),(end,y+d),(x-cut,y+d),
                 (x-cut,y+d*.73),(x-.34,y+d*.73),(x-.34,y+d*.31),(x,y+d*.31)]
        def wall(a,b,lo,hi,colors):
            face([(*a,lo),(*b,lo),(*b,hi),(*a,hi)],colors)
        for i,a in enumerate(outline):
            b=outline[(i+1)%len(outline)]
            col='af6a62' if i==0 else 'c17c6e' if i<3 else 'a55e5d'
            wall(a,b,LAND-.08,top-.29,['895563','91555f',col,col])
            wall(a,b,top-.29,top-.11,'884c50')
            wall(a,b,top-.11,top,'d48b75')
            if i in (3,5,7):
                # Independent non-overlapping rectangles tile the stepped roof.
                face([(*a,top),(*b,top),(end,b[1],top),(end,a[1],top)],'efb38a')
            if i in (3,5,7):
                for level in range(10):
                    lo=top-1.96-level*1.79
                    for s in [.27,.65]:
                        xx=a[0]-.029
                        yy=a[1]+(b[1]-a[1])*s
                        wall((xx,yy),(xx,yy-.34),lo,lo+.88,
                             ['a1615e','9e5a59','874755','91585d'])
                    box(a[0]-.02,(a[1]+b[1])*.5,lo-.17,.06,abs(b[1]-a[1])-.075,.053,'b57368')
        box(end-w*.467,y-.109,top-8.77,w*.782,.236,14.44,'ad665f','edaf88','be7867')
        box(end-w*.467,y-.168,top-1.5,w*.805,.35,.12,'955753','ffc28e')
        for level in range(8):
            z=top-3-level*1.74
            box(end-w*.467,y-.236,z,w*.76,.037,.038,'985860','cb806d')
            box(x+.286,y-.037,z+.14,.208,.12,.71,'955554')
        box(x+.49*w,y+d*.47,LAND+.38,w+.13,d+.26,.83,'8d5460','cd8775')


def fleet(face,box,rod):
    # Two separate berths. Scale, heading and cloth colour vary from boat to boat.
    for i,(x,y,mast,col) in enumerate([
        (116.8,241.5,8.6,'b48896'),(119.6,239.8,8.1,'c99599'),
        (123.8,243.6,11.3,'a87687'),(127.6,244.9,11.46,'ffeec1'),
        (131.3,244,11.84,'b58288'),(135.0,246.6,11.55,'fff3c7'),
        (138.5,246,10.87,'ffefbe'),(142.3,248.2,8.47,'b67d80'),
        (155.4,254.1,7.24,'af7e89'),(158.4,253.4,7.7,'c79996'),
        (161.85,254.5,6.83,'b98991'),(164.9,253.7,7.4,'bf8f99'),
        (168.2,254.85,7.2,'ab808c'),(171.1,253.78,6.8,'b1858b')]):
        large=i<8
        scale=1 if large else .81
        yaw=.108*sin(i*3.77)-.1
        def pt(a,b,z):
            return (x+scale*(cos(yaw)*a-sin(yaw)*b),y+scale*(sin(yaw)*a+cos(yaw)*b),WATER+z)
        # Continuous dark keel, gunwale and a bright trim above the waterline.
        plan=[(0,-3.9),(.77,-2.1),(1.03,.25),(.84,2.6),(.59,3.24),
              (-.59,3.24),(-.84,2.6),(-1.03,.25),(-.77,-2.1)]
        for k,(a,b) in enumerate(plan):
            c,d=plan[k-1]
            for lo,hi,s,t,tint in [(-.26,.31,.7,.97,'76485c'),(.31,.52,.97,1,'a3646e'),(.52,.65,1,1,'e0aaa0')]:
                face([pt(a*s,b*s,lo),pt(c*s,d*s,lo),pt(c*t,d*t,hi),pt(a*t,b*t,hi)],tint)
        face([pt(a,b,.65) for a,b in plan],'b97b7c')
        box(x,y+.44,WATER+.803,1.16*scale,2.15*scale,.33,'a5707c','f8ccac')
        line='b28889' if i not in (3,5,6) else 'ca9e96'
        rod(pt(0,0,.58),pt(0,0,mast+.24),.079,line,7,.78)
        rod(pt(0,0,mast-.1),pt(0,-3.79,.69),.04,'b88f91',6)
        # The stitched fabric follows a curved foot beneath a tapered luff.
        for j in range(2):
            reach=(2.95 if j==0 else -3.37)
            wind=(.69 if j==0 else -.21)+.3*cos(i)
            tint=np.array(list(bytes.fromhex(col)),float)
            if j and i!=5:
                tint=np.array(list(bytes.fromhex('fff1cf' if i==1 else 'b68689')),float)
            def sail(t,s):
                offset=(1-t)*s
                return pt(-wind*offset-.33*sin(pi*s)*(1-t),reach*offset,
                          1.45+(mast-1.45-j*1.69)*t+.52*offset)
            for k in range(6):
                l,r=k/6,(k+1)/6
                a=tint*(1.11-.26*l)
                b=tint*(1.11-.26*r)
                face([sail(0,l),sail(0,r),sail(1,0)],[a,b,tint*1.1])
            rod(sail(0,1),sail(1,0),.045,'c49b90' if i in (3,5,6) else 'ae858a',6)
            rod(sail(0,0),sail(0,1),.05,'c9978e',4)
        # Short, broken hull reflections.
        for j in range(4):
            b=-3.85-.41*j
            face([pt(-.87,b,.024),pt(.12,b-.13,.024),pt(.95,b,.024),pt(0,b+.17,.024)],
                 ['a06a7f','b9828e','9f778d','af8596'][j],'Wake')
    # The little tender by the inside end of the marina.
    for x,y in [(110.4,240.9),(113.8,239.4)]:
        box(x,y,WATER+.23,2.36,3.96,.66,'ab747f','df9c96')
        box(x,y,WATER+.79,1.84,1.95,.54,'9b7585','e3b19f')
        rod((x,y,WATER+1),(x,y,WATER+1.91),.069,'784c66',4)


def fountain(face, box, rod, paint):
    # The low copper rim is separate from the offset centre plinth.
    def rim(cx,cy,r,width,top):
        def p(a,rad,z):return (cx+rad*cos(a),cy+rad*sin(a),WATER+z)
        for i in range(112):
            a,b=tau*i/112,tau*(i+1)/112
            shade=.95+.12*cos(a-.58)
            for q,s,z,t,c in [(r,r,-.18,top-.12,'784a63'),(r,r-.16,top-.12,top,'b8857f'),
                             (r-.16,r-width,top,top,'d09a87'),(r-width,r-width,top,-.08,'956479')]:
                face([p(a,q,z),p(b,q,z),p(b,s,t),p(a,s,t)],np.array(list(bytes.fromhex(c)))*shade)
            if width>r*.5:
                face([p(a,r-width,top),p(b,r-width,top),p(0,0,top)],'b78384')
    rim(121.7,191.2,16.18,1.49,.61)
    rim(120.22,194.18,5.28,4.51,.67)
    box(126.51,197.14,WATER+.24,7.44,1.02,.56,'87556d','c89487')
    # A feathery stream profile, with a luminous crown and transparent base.
    # Two perpendicular layers per nozzle retain their width at oblique angles.
    gen=np.random.default_rng(104)
    u,v=np.meshgrid(np.linspace(-1,1,96),np.linspace(0,1,400))
    spray=cv2.resize(gen.normal(size=(126,19)),(96,400),interpolation=cv2.INTER_CUBIC)
    centre=cv2.resize(gen.normal(size=(62,1)),(96,400),interpolation=cv2.INTER_CUBIC)*.026
    alpha=(.46+.37*np.exp(-((v-.048)/.085)**2)-v*.31)*np.exp(-((u-centre)/(.15+.165*v))**2)
    alpha+=.29*np.exp(-(u/.41)**2-((v-.065)/.057)**2)+.095*np.exp(-(u/.6)**2)
    alpha*=np.clip((v-.002)*52,0,1)*np.clip((1-v)*25,0,1)*np.clip(1+.27*spray,0,1.48)
    paint('Fountain spray',np.dstack((np.full_like(alpha,255),np.full_like(alpha,248),
          np.full_like(alpha,254),np.clip(alpha*255,0,255))),opacity=.90,png=True)
    def jet(x,y,h,w):
        rod((x,y,WATER-.05),(x,y,WATER+.43),.11,'b98680',6,.83)
        for a in (-.49,1.08):
            dx,dy=w*cos(a),w*sin(a)
            face([(x-dx,y-dy,WATER+.32),(x+dx,y+dy,WATER+.32),
                  (x+dx,y+dy,WATER+h),(x-dx,y-dy,WATER+h)],
                 'ffffff','Fountain spray',[(0,1),(1,1),(1,0),(0,0)])
    for i in range(18):
        a=tau*i/18
        x,y=121.7+13.1*cos(a),191.2+13.1*sin(a)
        h=6.03 if i in (8,9,10) else 15.42+sin(i*5.4)*1.32
        jet(x,y,h,.54 if h<8 else .66)
    jet(123.22,182.1,32.52,.92)
