"""West bank of scene 22. Metres in the terrace coordinate system, Z up."""
import math
import numpy as np
import cv2
from terrace_glass import rgb, mix, ramp


def west_bank(atlas, xyz, shell, face, box, block, ground):
    def surface(a, b, base, roof, img):
        uv=atlas.place(img)
        face([(*a,base),(*b,base),(*b,roof),(*a,roof)],'ffffff',atlas.name,
             [uv(0,1),uv(1,1),uv(1,0),uv(0,0)])

    # Reflection colour is graded in local metres. The double-height strip
    # has its own glass tint; the two staggered wings have separate parapets.
    blue=[(-245,'789abe'),(-28,'8496c4'),(18,'a798ba'),(66,'e2afa8'),
          (170,'d9a7ab'),(270,'c29db3'),(313,'ae93b3'),(352,'8195bb'),
          (460,'839dc2'),(511,'ab9cb7'),(543,'ce9eb4'),(587,'d6a3b5'),
          (649,'b999b6'),(676,'aca3bd'),(725,'80bcc3'),(830,'7285af'),(1200,'a06e86')]
    amber=[(-280,'a795be'),(-40,'e6c2c8'),(215,'e7bdbf'),(307,'eac3bf'),
           (398,'f3d4a7'),(480,'fbd994'),(671,'f5d49e'),(722,'f4c593'),
           (829,'c69887'),(1110,'8c6a8e')]
    def curtain(a,b,z,cols,sunny,short):
        width=math.dist(a,b)
        w=max(88,round(32*width))
        h=round((z-ground)*23)
        u,v=np.meshgrid(np.linspace(0,1,w,dtype='f'),np.linspace(0,1,h,dtype='f'))
        x=u*width
        level=v*(z-ground)
        tint=540-(z-level-.79)*1415/(79 if short else 84)
        def g(q):
            return np.exp(-q*q)
        def phase(t,period):
            return (t+period*.5)%period-.5*period
        dx=phase(x,width/cols)
        dy=phase(level,1.046 if short else 1.032)
        if sunny:
            img=ramp(tint,amber)
            if short:
                img=mix(img,rgb('ad9dc9'),.45*g((tint-175)/113))
            light=g((tint-517)/158)*g((u-.46)/.72)
            img+=light[...,None]*rgb('111a22')
            # Raised brass, a dark interior reveal and a narrow lit bevel.
            dark=np.maximum(g((dx-.091)/.096),g((dy-.07)/.061))
            img=mix(img,rgb('744259'),dark*(.93-.34*light))
            spec=np.maximum(g((dx+.084)/.052),g((dy+.068)/.042))
            # Sharp yellow glints occur only on selected pane edges.
            reflection=.5+.5*np.sin(np.floor(level/1.05)*3.9+np.floor(x*2.7)*1.46)
            img+=(spec*(.56+1.24*reflection))[...,None]*rgb('44351b')
            img+=(g(dx/.21)*reflection*g((tint-465)/185))[...,None]*rgb('271f0d')
            img+=(g(dx/.125)*g((dy+.14)/.13))[...,None]*rgb('54451d')
            img+=g(x/.34)[...,None]*rgb('3e2f22')
        else:
            img=ramp(tint+39*g((u-.35)/.18)*g((tint-515)/53)-45*g(u/.45)*g((tint-368)/90),blue)
            img+=g((u-.32)/.15)[...,None]*rgb('030d0b')
            if not short:
                img=mix(img,rgb('604b6c'),.74*np.clip((tint-861+147*u)/14,0,1))
            joint=np.maximum(np.clip((.102-abs(dx))/.064,0,1),
                             np.clip((.098-abs(dy))/.052,0,1))
            img=mix(img,rgb('523247'),joint*.96)
            img+=g((dx-.133)/.031)[...,None]*rgb('392615')
            img+=g((dy-.108)/.026)[...,None]*rgb('171027')
        img+=(np.sin(np.floor(x*cols/width)*4.4+np.floor(level/1.1)*1.72)*1.65)[...,None]
        surface(a,b,ground,z,cv2.GaussianBlur(img,(3,3),.49))
    for short,left,mid,end,depth,return_d,top in [
            (False,-124,92,232,84,16.2,-201),(True,-294,-82,-30,79,3.99,22)]:
        right,front,z=xyz(mid,top,depth)
        west=xyz(left,top,depth)[0]
        east=xyz(end,top,depth+return_d)[0]
        a,b,c=(west,front),(right,front),(east,front+return_d)
        curb=.61
        curtain(a,b,z-curb,6 if short else 7,False,short)
        curtain(b,c,z-curb,2 if short else 8,True,short)
        back=(west+east-right,front+return_d)
        shell([(*p,z) for p in (a,b,c,back)],{0,1},'9275a1','bd979f')
        face([(*a,z-curb),(*b,z-curb),(*b,z),(*a,z)],'754859')
        face([(*b,z-curb),(*c,z-curb),(*c,z),(*b,z)],'ffd47c')
        box(right,front-.026,z-curb*.5,.14,.13,curb+.035,'8c5847','ffd888','fedda8')
        # Solid corner trims; the window rows above are shared within the
        # island, so a moving view cannot uncover a gap between panes.
        box(west,front,(z+ground)/2,.116,.115,z-ground,'68465d')
        box(right,front,(z+ground)/2,.129,.119,z-ground,'694059','ffecae','ffdb79')

    # Yellow-framed office. The upper storeys are cantilevered over a
    # recessed bronze spandrel and a separate band of illuminated windows.
    x=-85.6
    end=55.3
    start=17.3
    depth=23
    eave=8.55
    roof=eave+28.
    def frame_wall(a,b,bottom,top,cols,rows,light):
        length=math.dist(a,b)
        nx,ny=(b[1]-a[1])/length,(a[0]-b[0])/length
        def at(t,z,offset=0):
            return (a[0]+(b[0]-a[0])*t+nx*offset,a[1]+(b[1]-a[1])*t+ny*offset,z)
        def quad(l,r,lo,hi,c,offset):
            face([at(l,lo,offset),at(r,lo,offset),at(r,hi,offset),at(l,hi,offset)],c)
        for j in range(rows):
            for i in range(cols):
                k=.012*math.sin(i*3.4+j*1.86)
                tint=rgb('ffe5af' if light else 'b5cadd')*(1+k)
                if not light:
                    tint+=rgb('100711')*(.25+.65*math.sin(i*.27+j*.4))
                    tint-=rgb('191d0c')*(j/rows)
                lo=bottom+(top-bottom)*j/rows
                hi=bottom+(top-bottom)*(j+1)/rows
                quad(i/cols,(i+1)/cols,lo,hi,[tint*1.008,tint,tint*.98,tint*.986],0)
        # Bars return down to the glass. No two coloured faces are coplanar.
        for i in range(cols+1):
            l=max(0,(i-.09)/cols)
            r=min(1,(i+.09)/cols)
            for t in [l,r]:
                face([at(t,bottom),at(t,bottom,.102),at(t,top,.102),at(t,top)],
                     '91594a' if t==r else 'ffe594')
            quad(l,r,bottom,top,['c58c5f','d7915d','efb871','ffc768'] if light else
                 ['e69651','efa854','ffca71','fad16a'],.102)
        for j in range(rows+1):
            low=max(bottom,bottom+(top-bottom)*(j-.092)/rows)
            high=min(top,bottom+(top-bottom)*(j+.092)/rows)
            face([at(0,low),at(1,low),at(1,low,.118),at(0,low,.118)],'895045')
            face([at(0,high),at(1,high),at(1,high,.118),at(0,high,.118)],'ffe5a5')
            quad(0,1,low,high,['cb8657','df9152','ffc77c','ffdb8c'] if light else
                 ['df9047','e59341','ffd16d','ffcc62'],.118)
    corners=[(x-depth,start),(x,start),(x,end),(x-depth,end)]
    shell([(*p,roof) for p in corners],{0,1,2,3},roof='dba167')
    for i,a in enumerate(corners):
        b=corners[(i+1)%4]
        frame_wall(a,b,eave,roof,19 if i%2 else 12,14,False)
    box(x-depth/2,(start+end)/2,eave-.155,depth+.22,end-start+.22,.32,'8f5031','f5be64','af632f')
    cx,cy=x-depth*.5,(start+end)*.5
    box(cx,cy,(ground+eave-.31)*.5,depth-2.52,end-start-2.42,eave-.31-ground,
        'ab6950','bf8b6b','b16e38')
    for z1,z2,t1,t2 in [(-3.35,-.38,'d49a74','c48c73'),(-.38,eave-.72,'c5863c','ac6a34'),
                         (eave-.72,eave-.31,'95522a','6f3831')]:
        face([(x-1.25,start+1.21,z1),(x-1.25,end-1.21,z1),
              (x-1.25,end-1.21,z2),(x-1.25,start+1.21,z2)],[t1,t2,t2,t1])
    frame_wall((x-.096,start),(x-.096,end),-37.35,-3.35,19,17,True)
    box(cx,cy,-3.49,depth+.14,end-start+.14,.32,'bf8756','f4c178','efb272')
    box(cx,cy,-37.49,depth,end-start,.31,'ae784b')

    # A band of two-storey shops hides the foot of the luminous towers.
    a,b=xyz(103,795,86),xyz(670,749,91)
    for i in range(22):
        def point(k,drop,offset=0):
            t=k/22
            return (a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t+offset,
                    a[2]+(b[2]-a[2])*t-drop)
        def strip(l,r,hi,lo,shift,color):
            face([point(l,hi,shift),point(r,hi,shift),point(r,lo,shift),point(l,lo,shift)],color)
        strip(i,i+1,0,21,0,'d9a585')
        strip(i,i+1,0,2,-.094,'eeb38a')
        for level in [2.22,5.03,7.84]:
            for j in range(3):
                start=i+.07+j*.297
                strip(start,start+.266,level,level+2.12,-.071,'a687b0' if (j+i)%4 else '9983ab')
        face([point(i,0),point(i+1,0),point(i+1,0,7),point(i,0,7)],'e8ad90')
        strip(i,i+1,0,21,7,'bc8e8d')
    for i in [0,22]:
        face([point(i,0),point(i,0,7),point(i,21,7),point(i,21)],'c49080')
    # Mint-green tower in the gap. Its left return catches the cool shadow
    # of the northern block. Its roof stays below the sky on all three cuts.
    a,b,c=xyz(-963,447,303),xyz(-877,447,284),xyz(-668,447,302)
    a=(*a[:2],b[2])
    c=(*c[:2],b[2])
    for p,q,shadow in [(a,b,True),(b,c,False)]:
        u,v=np.meshgrid(np.linspace(0,1,240,dtype='f'),np.linspace(0,1,768,dtype='f'))
        base=ramp(v,[(0,'e9e5bb'),(.28,'cbdec0'),(.5,'c1bfbd'),(.81,'9c899f'),(1,'a09ba8')])
        if shadow:
            base=mix(base,rgb('a59691'),.38)
        else:
            base+=np.exp(-((u-1)/.54)**2-(v/.215)**2)[...,None]*rgb('302724')
            base-=np.exp(-((u-.18)/.51)**2-(v/.23)**2)[...,None]*rgb('1d0a04')
        bars=np.cos(u*np.pi*(4 if shadow else 10))**16
        floors=np.cos((v-.068)*np.pi*16)**14
        base-=bars[...,None]*rgb('312325')*.48+floors[...,None]*rgb('3b2639')*.42
        base+=np.exp(-((u-.92)/.14)**2)[...,None]*rgb('120e0c')
        surface(p[:2],q[:2],ground,p[2],cv2.GaussianBlur(base,(9,9),2.1))
    shell([a,b,c,(a[0]+c[0]-b[0],a[1]+c[1]-b[1],b[2])],{0,1})
    for px,width,top,d,col in [(-1100,145,598,351,'cec6e0'),(-1025,103,601,332,'e1d4df'),
                               (-554,122,573,283,'bbaaca'),(-478,124,594,253,'8d7bb0'),
                               (-419,65,562,341,'937a9d'),(-396,112,648,255,'aea4bf')]:
        xx,yy,zz=xyz(px,top,d)
        block(xx,yy,width*d/1415,14,zz,col,'ffddb2','Stripe',2.4,False)
