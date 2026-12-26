"""33. Quay, water, promenade, bridge and city in world coordinates."""
from math import cos,sin,pi,tau,exp,atan
from random import Random
import numpy as np
import cv2
from scene31_mesh import face,rod,box,ball,group,rgb
import scene31_mesh as g
from scene31_sky import _sky_map
import street_plants as plants
from scene33_art import UV
from scene33_bus import CENTER as BUS, CURBSIDE


def bend(x):
    # The near curve starts just beyond the stop. The same centreline
    # drives both kerbs, every stripe, beach, trees and service lamps.
    def arc(a,b):
        return .5-.5*cos(pi*min(1,max(0,(-x-a)/(b-a))))
    return (1.03*arc(29,39)-1.03*arc(39,47)+8.5*arc(46,68)
            -6.8*arc(68,102)+34*arc(151,222)
            +11*(1-cos(pi*min(1,max(0,(x-58)/138)))))


def cloth():
    rng=np.random.default_rng(9833)
    def wave(w,h,m,n):
        grid=rng.standard_normal((n,m)).astype('f')
        a,b=np.mgrid[:h,:w].astype('f')
        return cv2.remap(grid,b*m/w,a*n/h,cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP)
    noise=wave(1024,1024,30,30)
    sand=noise*.7+wave(1024,1024,9,11)*3+rng.normal(0,3,(1024,1024))
    g.paint('Sand',np.array((245,237,218))+sand[...,None])
    hill=wave(1024,1024,12,16)*10+wave(1024,1024,63,90)*6+rng.normal(0,7,(1024,1024))
    g.paint('Dune',np.array((109,133,72))+hill[...,None])
    n=wave(1024,1024,19,125)+.53*wave(1024,1024,48,252)+.64*wave(1024,1024,8,55)
    spec=np.clip((n-2.65)*.9,0,1)**3
    g.paint('Water',np.clip(222+10*n+32*spec,168,255)[...,None]*np.array((1.,1.,1.)))
    g.paint('Grain',np.array((237,234,228))+rng.normal(0,6,(512,512,1)))
    # Smooth blue gradient with irregular layered cloud banks.
    bank=_sky_map()
    el=np.linspace(.66,-.12,len(bank),dtype='f')[:,None]
    az=np.linspace(0,tau,bank.shape[1],dtype='f')[None,:]
    sky=np.array((150,203,219))+np.clip((el-.02)/.39,0,1)[...,None]**.73*(-109,-82,-37)
    weight=np.clip((.972-np.cos(az+.10))*10,0,1)*np.clip((.285-el)*17,0,1)
    g.paint('Atmosphere',sky+(bank-sky)*weight[...,None])
    group('33 Sky')
    for i in range(256):
        u,v=i/256,(i+1)/256
        def P(u,h):
            return 390*sin(tau*u),390*cos(tau*u),h
        a,b,c,d=P(u,-45),P(v,-45),P(v,244),P(u,244)
        face([a,b,c,d],'edfbff','Atmosphere',[(u,.997),(v,.997),(v,.003),(u,.003)])
        face([d,c,(0,0,430)],'edfbff','Atmosphere',[(u,.003),(v,.003),((u+v)/2,.003)])
        face([a,b,(0,0,-160)],'528aa8')


def coast():
    group('33 Waterline')
    rng=Random(33)
    xs=np.arange(-280,281,2)
    last=None
    # The sea itself is continuous right up to the sloping beach. All
    # shoreline colours are keyed to distance from that physical waterline.
    for x in xs:
        y0=bend(x)
        width=12+6*cos(x*.065+2)+2.2*sin(.14*x)+1.8*cos(.21*x)
        # Narrow sand band behind the stop. The low shelf drops
        # below the line of sight through the opening between the signs.
        width*=1-.73*exp(-((x+24)/19)**4)
        # At the bend the foreshore projects into the bay, with a wider
        # grass bank before thinning out behind the shelter.
        width+=5.2*exp(-((x+59)/8.)**2)-3.1*exp(-((x+45)/5.5)**2)
        y1=y0+15.86+width
        line=width*.107+12.77+y0+7.6*exp(-((x+61)/12.)**2)
        strips=[(y0+11.5,.094,'879160'),(y0+12.5,.056,'b5b38e'),(line,.027,'fffef9'),
                (line+.78,-.02,'fffbea'),(y1-.64,-1.12,'f8eef0'),(y1,-1.23,'e8e1de'),
                (y1+.65,-1.23,'a9fcf6'),(y1+1.74,-1.23,'55ebef'),(y1+3.27,-1.23,'38c9e0'),
                (y1+6.9,-1.23,'367fba'),(y1+18,-1.23,'304e85'),(y1+33,-1.23,'263a67'),
                (y1+64,-1.23,'496597'),(y1+110,-1.23,'556c93'),(y1+165,-1.23,'5e76a0'),(324,-1.23,'6384a4')]
        row=[]
        for j,(y,z,c) in enumerate(strips):
            # A shallow fall beyond the shipping channel, visible in
            # the narrow gap under the bridge. Keep the near bay level.
            if 10<=j<=13:
                # Cool blue reflected light around the piers. Blend back to
                # the original sea outside the channel on both sides.
                w=exp(-((x+57)/119)**4)
                c=rgb(c)+np.array([(14,19,15),(13,12,9),(5,6,9),(2,2,2)][j-10])*w
            if j>10:
                z-=.026*max(0,y-.254*x-201)
            if j in (1,2,3,4):
                z+=rng.uniform(-.035,.035)
            row.append(((x,y,z),rgb(c)*rng.uniform(.98,1.015)))
        if last:
            for j in range(1,len(row)):
                pts,cs=zip(last[j-1],row[j-1],row[j],last[j])
                if j==1:
                    key='Dune'
                    cs=['e9e6de','e9e6de','ffffff','ffffff']
                elif j<=5:
                    key='Sand'
                    if j==2: cs=['89904a','89904a','f7f7da','f7f7da']
                else:
                    key='Water'
                face(pts,cs,key,[(a/9,-b/9) for a,b,_ in pts])
        last=row


def ao(x,y,cx,cy,w,d,r):
    return exp(-(max(0,abs(x-cx)-w)**2+max(0,abs(y-cy)-d)**2)/r**2)


TURN_TREE=-37.41
TREE_X=(-113,-99,-88,-77,TURN_TREE,-12,29,40,51,64,77,92)


def tree_y(x):
    return 6.018 if x==TURN_TREE else 6.17


def streets():
    group('33 Coastal road')
    def surface(xs,ys,z,mat,scale,shade):
        prev=None
        for x in xs:
            col=[]
            for y in ys:
                h=y+bend(x)
                col.append(((x,h,z),shade(x,y),(x/scale,-h/scale)))
            if prev:
                for i in range(len(col)-1):
                    pts,cs,uv=zip(prev[i],col[i],col[i+1],prev[i+1])
                    face(pts,cs,mat,uv)
            prev=col
    def road(x,y):
        # Shade the two curbs, with a gap for the entrance to the inland road.
        wall=0 if abs(x)<=5 else .22*exp(-abs(y+5)*3)
        shadow=ao(x,y,BUS,CURBSIDE,4.98,1.07,.5)
        k=1-wall-.19*exp(-abs(y-5)*5)-.45*shadow
        for tire in (BUS-3.85,BUS+3.56):
            k-=.34*ao(x,y,tire,CURBSIDE-1.12,.24,.13,.43)+.35*ao(x,y,tire,CURBSIDE+1.12,.24,.13,.43)
        return np.array([247,248,255])*k if y>-5 else 'ffffff'
    xs=np.unique(np.r_[np.arange(-231,-114,2.),np.arange(-114,-46,.5),np.arange(-46,24,.217),np.arange(24,231,2.),-54,-5,5,54])
    surface(xs,[-5,-4.82,-4.46,-3.8,-2,0,.6,1,1.3,1.64,2,2.22,2.47,3.1,3.7,4.1,4.44,4.6,4.89,5],0,'Asphalt',6,road)
    for i,(x,X) in enumerate(zip(xs,xs[1:])):
        b,B=bend(x),bend(X)
        stripes=[(-4.65,.15,'e3dfd7'),(4.65,.15,'e3dfd7')]
        if x>=-19.5 or x<-34.0:
            stripes.extend([(-.11,.105,'ecc341'),(.11,.105,'ecc341')])
        for y,w,c in stripes:
            if (y<-4 and abs(x)<5.1) or (-26.5<x<-19.5): continue
            face([(x,y+b-w/2,.006),(X,y+B-w/2,.006),(X,y+B+w/2,.006),(x,y+b+w/2,.006)],c)
    for j in range(9):
        box(-23,-4.232+.976*j,.005,4.793,.492,.009,'e7e3db')
    for x in (-25.73,-20.27):
        box(x,0,.005,.135,9.34,.008,'e7e3db')
    # Ground shadow at the waiting area and a darker contact band below
    # the canopy. Evaluated in local surface space for reverse views too.
    def paving(x,y):
        x+=23
        k=1-.31*ao(x,y,-.37,9.09,7.47,1.34,.135)
        k-=.08*ao(x,y,0,9.4,7.8,1.08,.8)
        for s in (-1,1):
            k-=.16*ao(x,y,s*3.77,9.4,1.12,.2,.24)
            k-=.13*ao(x,y,s*1.31,10.29,.61,.145,.16)
            k-=.22*ao(x,y,s*7.34+.12,5.98,1.26,.52,.28)
        k-=.25*ao(x,y,-6.67,9.8,.48,.42,.22)
        for world_x in TREE_X:
            if abs(x-23-world_x)<4.7:
                k-=.20*ao(x,y,world_x+23,tree_y(world_x),.46,.45,.44)
                if abs(world_x)>54:
                    k-=.16*ao(x,y,world_x+21.5,tree_y(world_x)+.92,.66,.49,1.18)
        k-=.2*ao(x,y,-8.86,9.6,.29,1.32,.17)
        k-=.21*ao(x,y,6.47,8.7,.11,.11,.17)
        return np.array((247*k,248*k,255*k))+np.array((0,0,10))*(1-k)
    near=np.unique(np.r_[np.arange(-231,-50,1.),np.arange(-50,28,.135),np.arange(28,231,1.)])
    ys=np.unique(np.r_[5.28,5.51,5.72,6,6.3,6.6,6.94,7.22,7.53,7.7,7.8,7.89,
                        8.15,8.5,8.68,8.86,9.06,9.24,9.43,9.69,10,10.23,10.45,10.66,10.88,11.24])
    surface(near,ys,.15,'Promenade',2.71,paving)
    for j,(x,X) in enumerate(zip(near,near[1:])):
        for y,Y,z,Z,c in [(5,5,0,.129,'988476'),(5,5.023,.129,.15,'dbcbb4'),
                         (5.023,5.28,.15,.15,'ecdbc0'),(11.24,11.5,.15,.15,'eddfc8'),(11.5,11.5,.15,.02,'ad9b8b')]:
            a,A,b,B=y+bend(x),y+bend(X),Y+bend(x),Y+bend(X)
            pts=[(x,a,z),(X,A,z),(X,B,Z),(x,b,Z)]
            face(pts,c,'Grain',[(t/1.6,u/1.6+h) for t,u,h in pts])
        if -53<x<53 and j%6==0:
            box(x,5.139,.149,.009,.278,.006,'80766d')
    for s in (-1,1):
        for j in range(5,54):
            x,X=j*s,(j+1)*s
            p,q=bend(x)-5,bend(X)-5
            face([(x,p,-.01),(X,q,-.01),(X,q,.15),(x,p,.15)],'958c87','Grain',UV)
            if s<0 and j>=29:
                face([(x,-5,.15),(X,-5,.15),(X,q,.15),(x,p,.15)],'d5d4dc','Promenade',
                     [(x/2.71,5/2.71),(X/2.71,5/2.71),(X,-q/2.71),(x,-p/2.71)])
    # Extensions meet the occupied street block exactly at ±54.
    for side in (-1,1):
        for u in range(54,230):
            x,X=u*side,(u+1)*side
            b,B=bend(x),bend(X)
            face([(x,b-5,0),(X,B-5,0),(X,B-5,.15),(x,b-5,.15)],'9a8c80')
            if side==1 and u<62:
                # The side street occupies this return. Its pavers run up
                # to this kerb, with no second sheet below the roadway.
                if u>=58:
                    face([(x,-5,.15),(X,-5,.15),(X,B-5,.15),(x,b-5,.15)],'dad9d6',
                         'Promenade',[(x/2.22,5/2.22),(X/2.22,5/2.22),(X/2.22,(5-B)/2.22),(x/2.22,(5-b)/2.22)])
                face([(x,-48,.148),(X,-48,.148),(X,-205,-.155),(x,-205,-.155)],'6a6a6d')
                continue
            p=[(x,b-5,.15),(X,B-5,.15),(X,B-9,.15),(x,b-9,.15)]
            face(p,'dad9d6','Promenade',[(a/2.22,-t/2.22) for a,t,_ in p])
            face([(x,b-9,.149),(X,B-9,.149),(X,-205,-.155),(x,-205,-.155)],'6a6a6d')
    face([(-54,-205,-.153),(54,-205,-.153),(54,-82,.0),(-54,-82,.0)],'6d6a64')
    face([(-250,-295,-3),(250,-295,-3),(250,105,-3),(-250,105,-3)],'646461')


class PlantAdapter:
    def __init__(self,leaf='ffffe4'):
        self.leaf=leaf
    def face(self,p,c):
        face(p,c)
    def panel(self,pts,mat):
        if isinstance(self.leaf,tuple) and mat in g.paints:
            # The source foliage is in shade. Apply the sunlit grade to
            # its RGB samples, keeping the original cutout alpha intact.
            key=('海岸叶片 ' if self.leaf[2]<200 else '海岸灌丛 ')+mat
            if key not in g.paints:
                source=cv2.imdecode(g.paints[mat][0],cv2.IMREAD_UNCHANGED)
                rgba=cv2.cvtColor(source,cv2.COLOR_BGRA2RGBA).astype('f')
                rgba[:,:,:3]*=np.asarray(self.leaf)/255
                g.paint(key,rgba,True)
            face(pts,'ffffff',key,UV)
        else:
            face(pts,self.leaf,mat,UV)
    def shadow(self,*args,**kwargs):
        pass
    def box(self,center,size,c):
        box(*center,*size,c)
    def tube(self,a,b,r,c,n,t):
        rod(a,b,r,c,n,t)


def greenery():
    rng=Random(333)
    p=PlantAdapter()
    group('33 Planters')
    for x in (-30.22,-15.54):
        with g.transform(x,5.99,.035):
            plants.hedge(PlantAdapter((313,304,253)),rng,0,0,True)
    with g.transform(-51.27,bend(-51.27)+6.843,.041,angle=1.18):
        plants.hedge(PlantAdapter((313,304,253)),Random(524),0,0,True)
    # The crown on the seaward shoulder is tall and narrow with sunlit
    # yellow-green leaves. One low marker stands to its right.
    def marker(x,y):
        box(x,y,.211,.196,.205,.122,'273338')
        box(x,y,.638,.145,.15,.831,'31463e')
        box(x,y,1.051,.161,.172,.046,'2b3738')
        for s in (-1,1):
            face([(x+u,y+s*.078,z) for u,z in ((-.039,.421),(.039,.535),(.039,.973),(-.039,.973))],'93e1cf')
            face([(x+s*.076,y+u,z) for u,z in ((-.027,.469),(.027,.548),(.027,.975),(-.027,.975))],'5fa193')
    marker(-48.23,bend(-48.23)+6.05)
    for j,x in enumerate(TREE_X):
        if not j%5:
            group('33 Promenade trees '+str(j))
        y=bend(x)+tree_y(x)
        if x==TURN_TREE:
            with g.transform(x,y,.026,scale=.869,height=1.284):
                tree=PlantAdapter((381,314,183))
                detail=Random(23)
                plants.tree(tree,detail,0,0,False)
                # The seaward crown splits into two clusters, with the upper
                # leader offset to the right and the pavement side lower.
                for side in (-1,1):
                    base=(0.,0.,2.68)
                    elbow=(.354*side,.156,3.54)
                    joint=(.847*side,.239,4.559+.387*side)
                    end=(1.107*side,.52*side,5.337+.513*side)
                    plants.branch(tree,[base,elbow,joint,end],[.086,.069,.041,.016],'392b2a',10)
                    for j in range(8):
                        center=tuple(.076*(7-j)*v+(1-.076*(7-j))*w for v,w in zip(joint,end))
                        az=j*2.405
                        tip=(center[0]+.354*cos(az),center[1]+.371*sin(az),center[2]+.454)
                        plants.branch(tree,[center,tip],[.025,.008],'40302e',6)
                        for k in range(5):
                            plants.spray(tree,tip,detail.uniform(.536,1.016),az+k*2.411,
                                         detail.uniform(.32,.96),'leaf'+str((k+j)%3))
                for i in range(89):
                    a=2.39996*i
                    z=detail.uniform(3.113,6.36)
                    r=detail.uniform(.44,1.127)*(1-.315*abs(z-4.87))
                    plants.spray(tree,(r*cos(a),r*sin(a),z),detail.uniform(.648,1.018),
                                 a,detail.uniform(.42,.93),'leaf'+str(2 if z>5.32 else 1))
            marker(x+.626,y-.129)
            continue
        with g.transform(x,y,.041):
            plants.tree(p,rng,0,0,False)
        for i in (-1,1):
            box(x+.65*i,y,.535,.13,.144,.77,'384540')
            box(x+.65*i,y-.074,.626,.075,.008,.434,'84eccb')
    group('33 Lamps')
    for s in (-1,1):
        for j in range(-10,11):
            x=j*16+(1 if s<0 else 8)
            if -37<x<-10 or abs(x)<9: continue
            if s>0 and x in (-40,24): continue
            y=bend(x)+s*5.64
            rod((x,y,.147),(x,y,5.54),.072,'9296a3',12,.64)
            rod((x,y,.147),(x,y,.38),.11,'383a47',12,.74)
            for k in range(9):
                def loc(i):
                    return x,y-s*.68*(1-cos(i*pi/18)),5.54+.68*sin(i*pi/18)
                rod(loc(k),loc(k+1),.048,'a1a4b1',10)
            rod((x,y-s*.663,6.219),(x,y-s*1.735,6.443),.044,'9a9cab',10)
            with g.transform(x,y-s*1.759,6.449):
                ball(0,0,0,.118,.493,.083,'8a8790',16,8)
                ball(0,0,-.038,.093,.434,.063,'fffae4',14,7)


def distant_crown(x,y,z,r,seed):
    # Silhouette clusters around a solid core remain visible at low mip levels.
    leaves=PlantAdapter()
    rng=Random(seed)
    for i in range(24):
        a=i*2.399
        s=rng.uniform(.21,.83)
        p=x+r*s*cos(a),y+r*s*sin(a),z+r*(.71-s)+rng.uniform(-.56,.27)
        plants.spray(leaves,p,r*rng.uniform(.81,1.42),a,rng.uniform(.13,.97),
                     'leaf'+str((1 if i%3 else 2) if p[2]>z else 0))


def bridge():
    from scene33_bridge import viaduct
    viaduct()
    # Landfalls and layered foliage on the horizon.
    group('33 Far shore')
    rng=Random(724)
    for side in (-1,1):
        # The western breakwater ends behind the last tower. An open
        # span of bridge, without a wooded bank, continues out to sea.
        box(188 if side>0 else -248,193 if side>0 else 182,-1.53,128 if side>0 else 37,58,2.4,'aba897')
        for j in range(138):
            x,y=side*rng.uniform(125 if side>0 else 231,246),rng.uniform(165,187)
            h=rng.uniform(2.3,5.51)
            rod((x,y,0),(x,y,h),.191,'5e676c',5)
            ball(x,y,h,1.69,1.88,1.54,rng.choice(['638779','5c817e','648686','709381']),7,4)
            if j%2:
                distant_crown(x,y,h,2.2,j+side*418)
    # The eastern shore turns back towards the end of the bridge.
    # The roof rises behind the trees in the final wide view.
    bank=Random(6124)
    for j in range(31):
        x=54+j*5.86
        y=93.88-18.7*sin(.078*j)-.802*j
        box(x,y,-.594,5.86,9.44,1.391+.041*sin(j),'697b73')
        box(x,y-4.751,-.316,5.845,.291,.842,'727879')
        for k in (-1,1):
            z=bank.uniform(3.64,6.42)+.54*sin(.96*j)
            cx=x+1.54*k
            rod((cx,y-2,0),(cx,y-2,z),.169,'455560',7,.61)
            ball(cx,y-2,z,2.399,2.044,1.926,'486460',9,6)
            distant_crown(cx,y-2,z,2.539,499+2*j+k)
        if j>=6 and j%2==0:
            h=bank.uniform(9.4,20.14)+3.57*sin(1.056*j)
            dx=bank.uniform(5.795,9.744)
            box(x,y+.382,h/2,dx,4.943,h,('536075','616774','47586c','566579')[(j//2)%4])
            if j%6:
                height=.82+1.14*abs(sin(j))
                box(x+.47,y+.73,h+height/2,dx*.718,3.055,height,'546175')
                box(x+.47,y+.73,h+height+.071,dx*.782,3.371,.138,'8391a1')
                if j%4:rod((x,y,h+height),(x,y,h+height+2.54),.045,'526072',6)
            box(x+.61,y+.316,h+.493,dx*.55,3.51,.989,'626b7b')
            for level in np.arange(3.216,h-.339,1.518):
                box(x,y-2.11,level,dx-.104,.105,.923,'354e62')
                box(x,y-2.15,level+.51,dx+.029,.231,.073,'8992a2')
            for k in range(3):
                box(x+dx*(k-1)*.286,y-2.175,h/2+.91,.138,.051,h-1.874,'758293')
    # White bow roof visible at the right edge in the last wide view.
    for x,y,r in [(76,118,22.5)]:
        box(x,y,-.71,2*r+9,2*r+9,2.04,'879896')
        for i in range(16):
            a,b=i*pi/32,(i+1)*pi/32
            for j in range(72):
                u,v=j*tau/72,(j+1)*tau/72
                def at(t,p):
                    return x+r*cos(t)*cos(p),y+r*cos(t)*sin(p),.24+r*.57*sin(t)
                c=rgb('879ca5')*(.85+.19*sin(u))+np.array([74,71,74])*sin(a)
                pts=[at(a,u),at(a,v),at(b,v)]
                if i!=15: pts.append(at(b,u))
                face(pts,c)
                rod(pts[0],pts[1],.042,'c3c8c7',4)
                if j%2==0: rod(pts[1],pts[2],.039,'b6c6d0',4)


def skyline():
    group('33 City')
    rng=Random(33301)
    # Procedural elevations repeat on integer bay boundaries.
    for j,c in enumerate([(136,157,183),(170,166,176),(97,133,168),(188,190,192),(177,159,154),(126,130,148)]):
        a=np.zeros((384,512,3),'uint8')
        c=np.array(c)
        a[:]=c
        for r in range(6):
            for k in range(8):
                tone=rng.uniform(.68,.88)
                x,y=k*64,r*64
                color=tuple(int(v) for v in (c*tone+[0,3,13]))
                if rng.random()<.07:
                    color=(215,187,160)
                if j in (1,4) and k%3==0:
                    cv2.rectangle(a,(x,y),(x+63,y+63),tuple(int(v*.89) for v in c),-1)
                    continue
                cv2.rectangle(a,(x+3,y+5),(x+62,y+50),color,-1)
                cv2.rectangle(a,(x+4,y+7),(x+61,y+9),tuple(int(v*.85) for v in color),-1)
                if j%2:
                    cv2.line(a,(x+33,y),(x+33,y+53),tuple(map(int,c)),3)
                if j%3==0:
                    cv2.line(a,(x,y+54),(x+64,y+54),(184,183,185),6)
        g.paint('Tower '+str(j),a)
    def tower(x,y,h,w,d,z=-.26,front=False):
        from scene33_west import skyline_height
        h=skyline_height(x,y,h,w,d)
        style=rng.randrange(6)
        key='Tower '+str(style)
        ring=[(x-w/2,y-d/2),(x+w/2,y-d/2),(x+w/2,y+d/2),(x-w/2,y+d/2)]
        for i,(X,Y) in enumerate(ring):
            A,B=ring[i-1]
            u,v=round((d if i%2==0 else w)/1.81)/8,round(h/2.67)/6
            tint=rgb(['aebdd8','dae0e7','ccd0e8','9caacb'][i])
            face([(A,B,z),(X,Y,z),(X,Y,h),(A,B,h)],[tint*.86]*2+[tint]*2,key,[(0,v),(u,v),(u,0),(0,0)])
        box(x,y,h+.07,w+.18,d+.18,.18,'a9aebe')
        box(x+w*.1,y,h+.73,w*.58,d*.54,1.29,'9299a9')
        if style in [1,5] or h>32:
            for lvl in range(6,int(h),10 if style==1 else 6):
                box(x,y,lvl,w+.17,d+.18,.173,'8992a4')
            for dx in (-w*.5,w*.5):
                for dy in (-d*.5,d*.5):
                    box(x+dx,y+dy,h*.5,.23,.23,h,'9096a4')
        if h>38:
            rod((x,y,h),(x,y,h+5.12),.15,'7c849a',6)
            box(x,y,h+1,w*.6,d*.68,1.94,'787e95')
        if front:
            # Storeys tied to the tangent of the street rather than to a
            # single flat skyline plane.
            box(x,y+d*.5+.061,1.92,w-.02,.18,3.91,'46485a')
            box(x,y+d*.5+.17,3.92,w+.14,.55,.275,'828088')
            for k in range(5):
                xx=x+w*(k-2)*.195
                box(xx,y+d*.5+.17,1.712,w*.182,.085,2.94,'39485c')
                box(xx,y+d*.5+.223,2.83,w*.174,.029,.47,'657181')
                box(xx,y+d*.5+.243,1.621,.085,.066,2.85,'535460')
                box(xx,y+d*.5+.295,3.74,w*.124,.38,.062,'d5bd9a')
            if style in (1,2,4):
                for hh in np.arange(5,h-1,2.71):
                    box(x,y+d*.5+.23,hh,w*.86,.86,.68,'646678')
                    box(x,y+d*.5+.27,hh+.36,w*.91,.99,.079,'979292')
    for s in [-1,1]:
        for j in range(14):
            x=(63+j*13)*s
            theta=atan((bend(x+1)-bend(x-1))*.5)
            with g.transform(x,bend(x)-18.25,0,theta):
                h=rng.uniform(8,15)
                if x in (-167,-180): h=8.1
                tower(0,0,h,rng.uniform(10.5,12.82),15.91,front=True)
        for j in range(47):
            x=(76+(j%7)*19+rng.uniform(-1.5,1.5))*s
            y=bend(x)-38-(j//7)*20
            if s==-1 and ((-87<y<-19) or (abs(x)<145 and y>-17)):continue
            tower(x,y,rng.uniform(17,56),rng.uniform(9,16),rng.uniform(10,17))
    # Distant waterfront blocks behind the bridge landings.
    for k in range(12):
        x=124.+k*10
        tower(x,175+(k%3)*7,7+3.5*sin(1.92*k)+k*.7,8.4,10,-.38)
    rng.randrange(6)
    rng.randrange(6)
    for j in range(24):
        tower(-135+j*11.61,rng.uniform(-130,-96),rng.uniform(18,53),11.46,rng.uniform(9,16))
    # Individual roofs on the western headland, ordered from the
    # observation tower to the bridge. The intermediate silhouettes
    # are visible in the opening around the bend at 158–164 seconds.
    group('33 Headland')
    def block(x,y,w,d,h,style,tone,roof):
        q=rgb(tone)
        bevel=.12*min(w,d)
        plan=[(-w/2+bevel,-d/2),(w/2-bevel,-d/2),(w/2,-d/2+bevel),
              (w/2,d/2-bevel),(w/2-bevel,d/2),(-w/2+bevel,d/2),
              (-w/2,d/2-bevel),(-w/2,-d/2+bevel)]
        def ring(z,k=1):
            return [(x+k*a,y+k*b,z) for a,b in plan]
        def sides(bottom,top,shade,glazing=False):
            for i in range(8):
                a,b=bottom[i-1],bottom[i]
                col=shade*(.83,.73,.82,1.,.96,.91,.76,.72)[i]
                pts=[a,b,top[i],top[i-1]]
                if glazing:
                    u=max(1,round(((a[0]-b[0])**2+(a[1]-b[1])**2)**.5/.812))/8
                    v=round(h/1.02)/6
                    face(pts,[col*.82,col*.82,col,col],'Tower '+str(style),[(0,v),(u,v),(u,0),(0,0)])
                else:
                    face(pts,col)
        sides(ring(8.18 if y<0 else -1.47),ring(h),q,True)
        sides(ring(h),ring(h+.18),q*.72)
        face(ring(h+.18),q*.75)
        if roof=='spire':
            sides(ring(h+.18),ring(h+3.63,.18),rgb('8a98ac'))
            face(ring(h+3.63,.18),'b5bac0')
            for i in (0,2,4,6):
                rod(ring(h+.18)[i],ring(h+3.63,.18)[i],.073,'ced0ce',6)
            rod((x,y,h+3.6),(x,y,h+5.83),.103,'566686',7,.36)
        elif roof=='steps':
            for j,k in enumerate((.82,.66,.49)):
                sides(ring(h+.18+j*.574,k),ring(h+.754+j*.574,k),q*(.56+.056*j))
                face(ring(h+.754+j*.574,k),q*.71)
        elif roof=='bands':
            for z in np.arange(1.65,h-.41,1.09):
                sides(ring(z,1.013),ring(z+.18,1.013),rgb('a5aec6'))
            box(x,y,h+.53,w*.7,d*.62,.73,'646c86')
        else:
            box(x,y,h+.39,w*.77,d*.65,.47,'808499')
    # The three slender towers at the inland edge lead to the darker
    # rectangular block with a small red rooftop sign.
    for args in [
        (-167,-11.88,5.61,5.74,31.88,1,'ecf0ff','flat'),
        (-180,-2.65,5.41,5.7,28.65,2,'9cadd9','bands'),
        (-139,15.88,5.25,4.64,19.64,3,'c0c2df','flat'),
        (-182,32.13,6.63,6.88,15.86,4,'ccd0ed','steps'),
        (-192,39.27,5.62,5.57,13.9,1,'e6d7e2','flat'),
        (-170,35.99,4.58,5.25,10.7,3,'c6c6db','flat'),
        (-209,63.33,11.69,9.62,15.36,1,'d6cddf','steps'),
        (-177,55.62,7.84,7.21,10.62,0,'c5c5df','steps'),
        (-201,72.94,7.18,6.87,12.62,4,'dddcea','steps'),
        (-187,72.41,6.04,5.46,14.1,0,'c4c8dd','spire'),
        (-177,75.68,5.78,6.05,9.38,2,'8390ac','bands'),
        (-201,89.43,5.41,5.6,13.94,3,'afb7c9','flat'),
        (-182,84.75,5.12,4.42,10.13,1,'c0c1d5','flat'),
        (-191,92.26,6.04,6.68,9.57,5,'e1d4de','bands'),
        (-209,109.65,5.68,6.42,8.36,0,'cbc4cf','flat'),
        (-206,116.94,5.42,5.11,6.97,1,'b8bed4','steps')]:
        block(*args)
    box(-180,46,10.052,12.3,10.54,20.104,'3d4e73')
    for j in range(1,7):
        box(-180,46,20.104*j/7,12.42,10.66,.124,'7786a2')
    box(-180,46,20.792,2.19,1.72,1.395,'844858')
    box(-196,86.1,-1.72,59,77.2,4.3,'a6a293')
    box(-182,42,-1.73,30.81,12.1,4.38,'879789')
    box(-176.82,32.54,-1.74,19.12,8.24,4.27,'8f9888')
    box(-139,16.12,-.83,7.52,6.04,2.38,'798374')
    for i in range(117):
        x,y=-168.+rng.uniform(-1,1),52.+i*.576
        ball(x,y,-.81,rng.uniform(1.2,3),2.02,rng.uniform(1.4,2.14),rng.choice(['898e84','7f9081','959584']),8,4)
        if i%4==0:
            h=rng.uniform(2.1,5.2)
            rod((x-2,y,0),(x-2,y,h),.14,'67565c',6)
            distant_crown(x-2,y,h+.43,2.53,700+i)
            for k in range(5):
                ball(x-2+cos(k*2),y+sin(k*2),h+k*.18,1.06,1.14,1.08,rng.choice(['4b7755','4c6b60','4c7964','67815e']),7,4)
    x,y=-155.786,23.77
    # Rocky outcrop on the outside of the curve. Its southern edge must
    # remain beyond both the roadway and the continuous promenade.
    box(x,y,-1.29,17,12,3.5,'949b95')
    for j in range(40):
        u=cos(pi*j/39)
        v=sin(pi*j/39)
        ball(x+8.35*u,y+6.8*v,-.38,2.32,2.18,1.52,'7d897c',8,4)
        if not j%3:
            rod((x+7.86*u,y+6*v,0),(x+7.86*u,y+6*v,2.63),.112,'695952',6)
            ball(x+7.86*u,y+6*v,2.76,1.71,1.54,1.58,'487462',9,5)
            distant_crown(x+7.86*u,y+6*v,2.81,2.35,380+j)
    box(x,y,.503,13,10.917,.518,'809179')
    # Stagger small stands on the grass beyond the pavement. The gaps
    # expose grass and low branches instead of an even fence of trunks.
    grove=Random(612)
    for j in range(32):
        a=-66.9-j*2.61+grove.uniform(-.79,.79)
        b=bend(a)+grove.uniform(11.98,15.41)
        if -144<a<-133: continue
        h=grove.uniform(1.84,3.214)
        r=grove.uniform(1.48,2.06)
        rod((a,b,-.05),(a,b,h),grove.uniform(.074,.118),'534e48',7,.61)
        distant_crown(a,b,h,r,509+j)
        for s in (-1,1):
            end=(a+s*.823,b+grove.uniform(-.78,.74),h+.51)
            rod((a,b,h*.57),end,.066,'4e5049',5,.41)
            ball(*end,.956,.832,.984,grove.choice(('527664','457258','647f62')),7,4)
    for z,t,r,R,c in [(0,32,1.5,1.1,'a0a6b6'),(32,36,1.1,3.9,'8f9db3'),(36,38,4,4,'596578'),
                      (38,38.6,4.5,4.5,'ced1d6'),(38.6,41,3.75,2.65,'616780'),(41,41.5,3.5,3.4,'d3d5dd'),
                      (41.5,44,2.74,.82,'617185'),(44,49,.26,.15,'89909a')]:
        rod((x,y,z*.61+(5.74 if z else 0)),(x,y,t*.61+5.74),r*.623,c,32,R/r)
    for a in range(10):
        u,v=cos(tau*a/10),sin(tau*a/10)
        rod((x+u*.99,y+v*.99,.21),(x+u*.74,y+v*.74,25.60),.073,'c0bfc3',6)
    for j in range(36):
        a,b=j*tau/36,(j+1)*tau/36
        for z in (28.58,28.86):
            rod((x+3.45*cos(a),y+3.45*sin(a),z),(x+3.45*cos(b),y+3.45*sin(b),z),.043,'323b4c',6)
        if j%3==0:rod((x+2.58*cos(a),y+2.58*sin(a),28.58),(x+3.45*cos(a),y+3.45*sin(a),28.86),.064,'383e4e',5)


def build():
    cloth()
    coast()
    streets()
    bridge()
    skyline()
    greenery()
