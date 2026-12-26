"""33. Helpers for local facades, three-dimensional props and scene 2 components."""
from math import cos, sin, pi, tau, exp
from random import Random
import numpy as np
import scene31_mesh as g
import street_plants
from scene33_cherry import blossom
from street_mesh import Builder
from street_west import Bay, condenser, shell
from street_blocks import Front
from scene33_street_props import lamp

b, r, ball, trans = g.box, g.rod, g.ball, g.transform
uv = [(0,1),(1,1),(1,0),(0,0)]


class Parts(Builder):
    """Adapt scene 2's native metric primitives to 33's surface generator."""
    def __init__(self):
        super().__init__(None)
        self.tint = np.array([1.,1.,1.])
        self.alias = dict(group='海报粉嘉',portrait='海报粉乃',winter='Eileen',live='灯杆横屏',
                        flyer0='沿街海报0',flyer1='沿街海报1',flyer2='沿街海报2',flyer3='沿街海报3')

    def box(self, center, size, color, angle=0):
        c=g.rgb(color)*self.tint
        if not angle:
            b(*center,*size,c)
        else:
            with trans(*center,angle):
                b(0,0,0,*size,c)

    def face(self, pts, color, shade=True):
        c=g.rgb(color) if isinstance(color,str) else np.array([g.rgb(k) for k in color])
        if shade:
            x,y,z=pts[0]
            a,d,e=pts[1][0]-x,pts[1][1]-y,pts[1][2]-z
            f,h,i=pts[2][0]-x,pts[2][1]-y,pts[2][2]-z
            nx,ny,nz=d*i-e*h,e*f-a*i,a*h-d*f
            c=c*(.91+(.102*nx-.12*ny+.21*nz)/max(1.e-9,(nx*nx+ny*ny+nz*nz)**.5))
        g.face(pts,c*self.tint)

    def uv(self, pts, mat, coords):
        g.face(pts,self.tint*255,self.alias.get(mat,mat),[(u,1-v) for u,v in coords])

    def shadow(self,*args,**kwargs):
        # Ground contacts are painted into the continuous sidewalk field.
        pass

    def tube(self,p0,p1,radius,color,n=10,r2=None):
        r(p0,p1,radius,g.rgb(color)*self.tint,n,r2/radius if r2 is not None else 1)

    def ball(self, center, radii, color, n=10, rings=6):
        dims=(radii,)*3 if isinstance(radii,(float,int)) else radii
        ball(*center,*dims,g.rgb(color)*self.tint,n,rings)


P=Parts()
rng=Random(566965)
trees=[]
contacts=[]


def post(x,y,z,h,rad,col,n=12):
    r((x,y,z),(x,y,z+h),rad,col,n)


def line(points,rad,col,n=8):
    for a,end in zip(points,points[1:]):
        r(a,end,rad,col,n)


def field(x,d,z,w,h,fn,nx,nz):
    last=None
    for j in range(nz+1):
        row=[]
        for i in range(nx+1):
            a,c=x+w*(i/nx-.5),z+h*(j/nz-.5)
            row.append(((a,d,c),fn(a,c)))
            if i and j:
                g.face(*zip(last[i-1],last[i],row[i],row[i-1]))
        last=row


def panel(x,y,z,w,h,mat=None,c='ffffff',tex=uv):
    g.face([(x+a*w/2,y,z+d*h/2) for a,d in ((-1,-1),(1,-1),(1,1),(-1,1))],
           c,mat or 'Paint',tex if mat else None)


def gradient(x,y,z,w,h,lo,hi):
    panel(x,y,z,w,h,c=[lo,lo,hi,hi])


def board(x,y,z,w,h,mat,trim=.05,depth=.16,c='ffffff',print_aspect=None):
    b(x,y+depth*.5,z,w+trim*2.2,depth,h+trim*2.2,'1d1924')
    b(x,y-.01,z,w+trim*.85,.03,h+trim*.85,'413f47')
    # Fit a full portrait within the existing case without stretching it.
    if print_aspect:
        w,h=min(w,h*print_aspect),min(h,w/print_aspect)
    panel(x,y-.036,z,w,h,mat,c)


def billboard(x,y,z,w,h,mat='Winter',overhang=.85,*,print_aspect=None,arms=True):
    for i in (-.41,0,.41):
        u=x+i*w
        for s in (-1,1):
            b(u,y-overhang*.42,z+s*h*.35,.099,overhang,.096,'67697d')
            r((u,y,z+s*h*.14),(u,y-overhang*.78,z+s*h*.35),.049,'4a4b55')
    board(x,y-overhang,z,w,h,mat,.14,.33,print_aspect=print_aspect)
    if not arms:return
    for i in range(4):
        u=x+w*(i-1.5)*.236
        r((u,y-overhang+.133,z-h*.5-.061),(u,y-overhang-1.15,z-h*.5-.19),.032,'3e4451')
        b(u,y-overhang-1.15,z-h*.5-.156,.36,.21,.122,'55505a')
        b(u,y-overhang-1.15,z-h*.5-.09,.289,.18,.02,'f4f1d4')


def plant(x,y,pink=True,angle=0,scale=1):
    # Place crowns in local coordinates so their inward clipping margin in
    # the original asset never clips an entire off-centre tree.
    # The two low crowns beside the projecting balconies spread out across
    # the storefront, well below the condensers on the upper floors.
    trees.append((x,y,scale))
    hscale=scale
    if pink:
        scale*=.638 if abs(x)<8 else .749 if x==26.154 else .747 if x==27.354 else .534
    with trans(x,y,.15-hscale*.11,angle,scale,height=hscale/scale):
        with trans(-4.95,0,0):
            P.tint=np.array([.994,.969,1.032]) if pink else np.array([1.32,1.22,1.21])
            if pink:
                street_plants.tree_base(P,4.95,0)
                blossom(P,rng,4.95,0)
            else:
                street_plants.tree(P,rng,4.95,0,False)
            P.tint=np.ones(3)


def hedge(x,y,angle=0,scale=1):
    contact(x,y,.8,1.5,angle)
    with trans(x,y,.15-scale*.11,angle,scale,height=.799 if 26.8<x<26.91 else 1):
        P.tint=np.array([1.24,1.15,1.22])
        street_plants.hedge(P,rng,0,0)
        P.tint=np.ones(3)


def contact(x,y,w,d,angle=0,depth=.5):
    if g.frame:
        m,off=g.frame
        x,y,_=m @ np.array([x,y,0])+off
        angle+=np.arctan2(m[1,0],m[0,0])
        w,d=w*m[2,2],d*m[2,2]
    contacts.append((x,y,w,d,angle,depth))


def rail(x,y,angle=0,length=1.7,color='454753',height=.76):
    with trans(x,y,.15,angle):
        path=[(-length/2,0,0)]
        for s in (-1,1):
            for i in range(7):
                t=pi*.5*(i/6 if s==-1 else 1-i/6)
                path.append((s*(length/2-.165+.165*cos(t)),0,height-.165+.165*sin(t)))
        path.append((length/2,0,0))
        line(path,.037,color)
        for i in (-1,1):
            post(i*length/2,0,0,.035,.077,'43404b')
            contact(i*length/2,0,.19,.135)


def doll(x,y,z,h,style=0,angle=0):
    """Plush toys have shaped snouts, seams, stitched eyes and separate hats."""
    with trans(x,y,z,angle,h):
        milk='edc9b2'
        ball(0,0,.337,.26,.203,.342,milk,16,10)
        ball(0,-.037,.665,.228,.212,.236,milk,16,10)
        ball(0,-.216,.637,.122,.089,.087,'f7d4bd')
        ball(0,-.298,.658,.031,.019,.018,'815455')
        for s in (-1,1):
            ball(.156*s,-.05,.86,.064,.065,.104,milk)
            ball(.156*s,-.108,.875,.036,.019,.068,'d69889')
            ball(.114*s,-.21,.695,.019,.017,.021,'563940')
            ball(.128*s,-.066,.062,.097,.109,.068,'d9a894')
            with trans(.209*s,-.064,.393,pi*.38*s):
                r((0,0,0),(0,-.17,.064),.085,milk,12,.6)
                ball(0,-.17,.064,.052,.052,.055,milk)
        if style==0:
            ball(0,-.01,.806,.254,.226,.166,'241e2d',16)
            for k in range(12):
                a=k*tau/12
                px,py=.205*sin(a),-.23*cos(a)
                r((.69*px,.68*py,.904),(px-.07,py,.669+.06*sin(a*3)),.074,'28222f',9,.11)
            post(0,0,.5,.083,.25,'505a89')
            b(-.148,-.204,.365,.096,.056,.348,'626997')
        elif style==1:
            post(0,-.032,.809,.125,.224,'484453')
            post(0,-.032,.929,.012,.233,'e3e1df')
            ball(0,-.032,.997,.24,.222,.152,'6f7482')
            ball(0,-.201,.475,.053,.054,.056,'b58854')
            for s in (-1,1):
                ball(s*.055,-.195,.471,.058,.047,.041,'82934c')
        elif style==2:
            for sign in (-1,1):
                ball(sign*.101,-.238,.697,.093,.029,.077,'2d2231')
            b(0,-.257,.708,.043,.026,.023,'26232d')
        elif style==3:
            for j in range(25):
                a=j*2.4
                k=(1.-j/26)**.5
                r((0,-.04,.727),(.34*cos(a)*k,.33*sin(a)*k-.033,1.06-.15*k),.079,'503b68',7,0)
        else:
            post(0,-.022,.812,.032,.31,'43303b')
            post(0,-.022,.838,.158,.208,'42333e')
            post(0,-.022,.855,.046,.217,'e7bc79')
