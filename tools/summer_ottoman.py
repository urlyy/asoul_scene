"""Summer lounge, stitched pouf and folded silk throw. Coordinates fitted to 00:15."""
from math import cos, sin, pi
import numpy as np

CENTER = (-2.865, -3.043, 0)
ANGLE = .8533
T = np.array([[cos(ANGLE), sin(ANGLE), 0], [-sin(ANGLE), cos(ANGLE), 0], [0,0,1]])
W, D = .488, .333


def seat_height(x, y):
    r = np.maximum(abs(x)/(W-.083), abs(y)/(D-.083))
    return .546+.009*(1-r*r)


def build(mesh):
    def emit(name, p, c, tex='', uv=None, reverse=False):
        n, m, _ = p.shape
        i = np.arange(m*n).reshape(n,m)[:-1,:-1].ravel()
        tris = np.stack((i,i+1,i+m+1,i+m), axis=1)
        if reverse:
            tris = tris[:,::-1]
        mesh('Pouf '+name, (p.reshape(-1,3)@T+CENTER).tolist(), tris.tolist(),
             np.clip(c.reshape(-1,3),0,255).tolist(),tex,
             None if uv is None else (3*uv.reshape(-1,2)).tolist())

    def perimeter(w,d,r):
        data=[]
        for i in range(4):
            a = pi*.5*i
            x,y = np.sign([cos(a+pi*.25), sin(a+pi*.25)]) * [w-r,d-r]
            for b in np.linspace(a,a+pi*.5,10):
                data.append((x+r*cos(b),y+r*sin(b),cos(b),sin(b)))
            for t in np.linspace(0,1,24)[1:-1]:
                data.append((x*(1-2*t*(1-i%2))+r*cos(b),
                             y*(1-2*t*(i%2))+r*sin(b),cos(b),sin(b)))
        return np.asarray(data+[data[0]])

    def cover_shadow(x,y):
        # Carry the throw's cast shadow continuously over the curved lip.
        left = -.391+.021*np.cos(y*5+1)
        right = .171+.07*y
        falloff = np.maximum(np.maximum(left-x,x-right),y-.212)
        return .33*np.exp(-np.maximum(falloff,0)/.027)

    def body():
        # Continuous side-wall UV follows the seam. The top is a separate cloth cut.
        rows = [(.148,.041,0,.50),(.157,.019,0,.68),(.166,.009,0,.8),
                (.176,.003,0,.92),(.195,0,0,.94),(.24,-.001,0,.98),
                (.32,-.003,0,1),(.40,-.002,0,1),(.46,0,.01,1),(.47,.001,.04,.97),
                (.475,.003,.05,.89),(.479,.001,.06,.96),(.49,.002,.19,1),
                (.506,.007,.35,1),(.522,.019,.62,1),(.532,.035,.8,1),
                (.541,.057,.92,1),(.546,.083,1,1)]
        pts, colors, uv = [], [], []
        for z,k,t,ao in rows:
            x,y,nx,ny = perimeter(W-k,D-k,.045-k*.13).T
            p = np.stack((x,y,z+0*x),axis=-1)
            ramp = (z-.18)/.31
            sun = ((1+.96*nx-.12*ny)/2).clip(0,1)
            base = (np.array([91,85,103])+ramp*np.array([49,60,57]) +
                    sun[:,None]*np.array([72,52,21]))
            c = base*(1-t)+t*(np.array([239,223,207])+nx[:,None]*np.array([19,5,-9]))
            shadow = np.exp(-((x+.143)/.252)**8)*np.clip(-ny,0,1)
            contact = cover_shadow(x,y)
            c *= ao*(1-((1-t)*.22*shadow+t*contact)[:,None])
            pts.append(p)
            colors.append(c)
            arc = np.r_[0,np.linalg.norm(np.diff(p,axis=0),axis=1).cumsum()]
            uv.append(np.stack((arc,0*x+z),axis=1))
        emit('linen boxing', np.array(pts),np.array(colors),'linen',np.array(uv))
        x,y,nx,ny = perimeter(W-.083,D-.083,.045-.083*.13).T
        s = np.linspace(1,.0001,20)[:,None]
        X,Y=x*s,y*s
        Z=.546+.009*(1-s*s)+0*x
        p=np.stack((X,Y,Z),axis=2)
        c=np.array([239,223,207])+(nx*s)[:,:,None]*np.array([19,5,-9])
        c*=1-cover_shadow(X,Y)[:,:,None]
        c*=1-.10*np.exp(-((X-.18)/.108)**2-((Y+.06)/.155)**2)[:,:,None]
        emit('seat',p,c,'linen',p[:,:,:2])
        x,y,*_ = perimeter(W-.041,D-.041,.045-.041*.13).T
        p=np.stack((x*s,y*s,.148+s*0+x*0),axis=2)
        emit('underside',p,p*0+[54,41,48],reverse=True)
        for height, base in [(.475,[145,123,119]),(.172,[111,90,83])]:
            x,y,nx,ny = perimeter(W-.002,D-.002,.045).T
            a = np.linspace(0,2*pi,9)[:,None]
            p = np.stack((x+.003*nx*np.cos(a),y+.003*ny*np.cos(a),height+.003*np.sin(a)+0*x),axis=2)
            col=(.78+.23*np.sin(a)+.17*nx)[:,:,None]*base
            emit('welting',p,col)

    def legs():
        a=np.linspace(0,2*pi,25)
        z,r=np.array([(0,.0001),(0,.011),(.012,.012),(.053,.014),(.125,.025),
                      (.144,.031),(.147,.033),(.150,.033)]).T[:,:,None]
        c=(.76+.13*np.sin(2*a)+.27*np.cos(a+.5)+.50*np.exp(-((a-5.91)/.3)**2))*(.68+z*3)
        c[-3:]*=.73
        for x in (-.394,.394):
            for y in (-.239,.239):
                p=np.stack((x+r*np.cos(a),y+r*np.sin(a),z+0*a),axis=2)
                emit('tapered foot',p,c[:,:,None]*[104,79,69])

    def smooth(a,b,v):
        f=np.clip((v-a)/(b-a),0,1)
        return f*f*(3-2*f)

    def bell(x,scale):
        return np.exp(-(x/scale)**2)

    def dye(p, flap=False):
        # The broad diffuse skylight and the narrow satin lobe both follow
        # the surface normal. The lower folds receive pink bounce from the rug.
        n=np.cross(np.gradient(p,axis=0),np.gradient(p,axis=1))
        n/=np.linalg.norm(n,axis=-1,keepdims=True).clip(1e-8)
        x,y,z=p.transpose(2,0,1)
        nx,ny,nz=n.transpose(2,0,1)
        high=smooth(.16,.505,z)
        pool=smooth(.21,.115,z)
        floor=smooth(.088,.016,z)
        top=smooth(.495,.565,z)
        key=np.clip(.58*nx-.51*ny+.64*nz,0,1)
        sheen=np.clip(.47*nx-.857*ny+.227*nz,0,1)**9
        edge=np.clip(-.52*nx-.81*ny+.27*nz,0,1)**12
        peak=np.clip(.33*nx-.89*ny+.34*nz,0,1)**30
        fill=np.clip(.12*nx-.89*ny+.43*nz,0,1)**4
        glint=(sheen+.64*peak+.6*edge)*(.67+.27*high)
        # Narrow returns in the pooled fabric are sheltered from the key.
        ambient=high**1.55*.55+.064*pool
        diffuse=(.42*key+.25*fill+.35*glint)
        light=(ambient+diffuse*(1-.39*high))*(1-.46*floor)
        light=np.minimum(light,.93)+.22*np.maximum(light-.93,0)
        ink=np.array([104,77,134])
        c=ink+light[:,:,None]*[162,146,111]+high[:,:,None]*[5,7,5]
        c-=bell(z-.235,.093)[:,:,None]*[18,15,21]
        c+=bell(z-.094,.041)[:,:,None]*[18,23,23]
        c+=pool[:,:,None]*[9,5,-4]-floor[:,:,None]*[22,15,22]
        c+=glint[:,:,None]*[5,8,10]
        c+=(bell(z-.24,.153)*(.54-diffuse))[:,:,None]*[19,16,21]
        # The cool reflection occupies the left crest of the turned edge.
        blue=smooth(-.105,-.33,x)*top*np.maximum(nz,0)
        c+=blue[:,:,None]*[-29,14,27]
        c+=np.maximum(nz,0)[:,:,None]*top[:,:,None]*[1,17,17]
        c=np.minimum(c,239)+.31*np.maximum(c-239,0)
        if not flap:
            c*=1-.155*bell(y-.168,.12)[:,:,None]
        return c

    def rolled_edge(path, reverse=False):
        # Woven selvedge, slightly compressing as it turns over the front.
        direc=np.gradient(path,axis=0)
        direc/=np.linalg.norm(direc,axis=1,keepdims=True).clip(1.e-8)
        a=np.linspace(0,2*pi,9)[:,None,None]
        n=np.cross(direc,[1.,0,0])
        n/=np.linalg.norm(n,axis=-1,keepdims=True).clip(1.e-8)
        v=np.cross(n,direc)
        p=path[None,:,:]+.0021*(np.cos(a)*n+np.sin(a)*v)
        c=np.clip(.81+.22*np.sin(a)+.11*np.cos(a),.57,1.0)*[199,167,212]
        c=c*(.69+.31*smooth(.01,.35,p[:,:,2,None]))
        emit('rolled selvedge',p,c,reverse=reverse)

    def fringe(path, upper):
        rng=np.random.default_rng(296)
        a=np.linspace(0,2*pi,6)[None,:]
        b=np.linspace(0,1,14)
        t=b[:,None]
        # Bundles are anchored by pairs. The arches split and fall back onto
        # the cloth at the top or trail across the rug at the hem.
        tubes, color = [], []
        arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
        arc/=arc[-1]
        for k in range(120):
            u=(k+rng.uniform(.09,.91))/120
            start=np.array([np.interp(u,arc,col) for col in path.T])
            drift=(rng.uniform(-.016,.016)*b**1.6+.006*np.sin(10*b+k)*b+
                   .004*np.sin(b*11+u*36)*np.sin(pi*b))
            w=rng.uniform(.064,.103)
            if upper:
                x=start[0]+b*w*(.72+.24*np.sin(u*29))+drift
                y=start[1]-w*b
                contact=seat_height(x,y)+.011-.008*smooth(.11,.188,x)
                z=contact+(start[2]-contact)*(1-b)**1.94
                z+=rng.uniform(.002,.012)*np.sin(pi*b)+.002*np.sin(10*b+k)*b
            else:
                x=start[0]+(.016+.014*np.sin(u*24))*b+drift
                y=start[1]-w*b*(.65-.42*smooth(.30,.15,u))+.008*np.sin(11*b+k)*b
                z=.00138+(start[2]-.00138)*(1-b)**1.9
                z+=rng.uniform(.002,.009)*np.sin(pi*b)**2*(.56+.44*np.sin(7*b+k))
            verts=np.stack((x,y,z),axis=-1)
            tangent=np.gradient(verts,axis=0)
            tangent/=np.linalg.norm(tangent,axis=1,keepdims=True)
            e=np.cross(tangent,[0,0,1])
            e/=np.linalg.norm(e,axis=1,keepdims=True)
            f=np.cross(tangent,e)
            tubes.append(verts[:,None,:]+.00132*(np.cos(a[:,:,None])*e[:,None,:]+np.sin(a[:,:,None])*f[:,None,:]))
            lum=(.9+.27*np.sin(a+7*pi*t)+.14*np.sin(2*a))*rng.uniform(.69,1.25)
            color.append(lum[:,:,None]*([125,111,155] if upper else [112,86,116]))
        p=np.array(tubes)
        j=np.arange(np.prod(p.shape[:3])).reshape(p.shape[:3])[:,:-1,:-1].ravel()
        mesh('Pouf fringe', (p.reshape(-1,3)@T+CENTER).tolist(),
             np.stack((j,j+1,j+7,j+6),axis=1).tolist(), np.array(color).reshape(-1,3).tolist())

    def throw():
        # Narrow, slanted flutes near the front turn become deep box folds
        # below the stitching. Each crest has its own line of tension.
        u=np.sort(np.r_[np.linspace(0,1,111), [i/110+off for i in (51,64)
                                           for off in (-.004,-.0016,.0016,.004)]])[None,:]
        t=np.linspace(0,1,141)[:,None]
        s=smooth(.36,.88,t)
        drop=np.clip((t-.48)/.40,0,1)
        gather=smooth(.72,.97,t)
        q=np.clip((t-.38)/.14,0,1)*pi/2
        def pleat(pos, width, amount, slope):
            drift=.033*np.sin(6*drop+pos*11)+.017*np.cos(12*drop+3*pos)
            return amount*bell(u-pos-(drop-.46)*slope-drift,width)
        folds=(pleat(.16,.086,.034,.24)-pleat(.29,.10,.021,.16)
               +pleat(.378,.072,.019,.11)+pleat(.46,.046,.010,-.09)
               -pleat(.556,.106,.023,.09)+pleat(.66,.077,.031,.09)
               -pleat(.779,.062,.021,.07)+pleat(.867,.075,.016,-.19))
        folds+=.004*np.sin(14*pi*u-7*drop)*np.sin(pi*drop)
        folds+=.005*bell(drop-.39,.275)*np.sin(9*pi*u-11*drop)
        wave=.0043*np.sin(7*pi*u+5*t)+folds*smooth(.35,.57,t)
        X=-.413+.59*u+.016*np.cos(5*t)+.068*t-.151*t**.63*u+.014*np.sin(13*t)*np.sin(5*u)
        X+=s*(.032-.042*u)+.009*s*np.sin(10*t+2*u)-.026*u*smooth(.3,.55,t)
        X+=.009*np.sin(u*13+2*t)*gather+.042*bell(u-.2,.18)*gather
        X+=.027*bell(u-.87,.23)*bell(t-.726,.102)
        X+=.016*np.sin(9*t+2)*s+.027*bell(u-.55,.16)*bell(t-.876,.06)
        X+=.022*bell(u-.5,.34)*bell(t-.894,.04)+.029*bell(u,.18)*smooth(.935,1,t)
        Y=.222-.462*np.minimum(t/.38,1)-.13*np.sin(q)
        Y=Y-.015*s-wave*np.sin(q)-.042*gather*(.7+u)
        Y-=.061*smooth(.917,1,t)*(.36+.86*u)
        Y-=.03*bell(t-.85-.021*np.sin(11*u),.043)*(.85+.36*np.cos(14*u))
        Y+=.021*bell(t-.92+.023*np.cos(6*u),.034)
        Y-=.032*bell(t-.927-.029*np.sin(13*u),.042)*bell(u-.11,.19)
        Y+=.014*bell(t-.772,.115)*np.cos(7*pi*u-4*t)
        Z=.565-.099*(1-np.cos(q))-.350*np.clip((t-.52)/.334,0,1)
        Z=Z+(seat_height(X,Y)-.5634+.43*(.009+wave))*np.cos(q)**3
        Z-=.0024*smooth(.09,.0,u)*smooth(.39,.32,t)
        Z+=.003*bell(t-.405,.036)
        Z+=.007*bell(t-.375,.089)*np.sin(14*u-21*t)**2
        Z-=.106*np.clip((t-.854)/.146,0,1)
        Z+=.011*bell(t-.90+.011*np.cos(14*u),.029)*np.cos(9*u+1)
        Z+=.014*smooth(.845,.995,t)*np.tanh((u-.2)*8)
        Z+=.012*bell(t-.943,.032)*np.cos(13*u+.62)
        Z+=.007*smooth(.905,1,t)*np.sin(19*u+1.5)
        Z=np.maximum(Z,.003)
        p=np.stack((X,Y,Z),axis=-1)
        c=dye(p)
        c*=1-.12*(bell(u-.53,.076)*bell(t-.75,.094))[:,:,None]
        c*=(1-.39*(np.minimum(abs(u-51/110),abs(u-64/110))<.0018))[:,:,None]
        c*=(1-.148*bell(Y+.001,.095))[:,:,None]
        uv=np.stack((u*.55+0*t,t*1.25+0*u),axis=-1)
        emit('silk drape',p,c,'satin',uv,True)
        rolled_edge(p[:,0])
        rolled_edge(p[:,-1],True)
        fringe(p[-1],False)
        # Return the back edge of the fabric onto the seat using a rolled fold.
        t=np.linspace(0,1,55)[:,None]
        q=np.minimum(t/.22,1)*pi
        s=np.clip((t-.22)/.78,0,1)
        X=p[0,:,0]+s*(.174-.106*u+.009*np.sin(9*u))
        Y=p[0,:,1]+.015*np.sin(q)-s*(.286-.152*u+.034*np.sin(10*u))
        Z=p[0,:,2]+.011*(1-np.cos(q))+s*(.025+.018*np.sin(13*u+3*t)+.012*np.sin(27*u-t*3)+.024*u)
        Z+=.009*np.sin(pi*s)*np.cos(19*u)
        Z+=.021*bell(s-.44,.115)*bell(u,.16)
        fall=smooth(.178,.243,X)
        Z=np.where(t>=.22,np.maximum(Z,seat_height(X,Y)+.013),Z)
        Z=Z*(1-fall)+(seat_height(X,Y)+.003)*fall
        p=np.stack((X,Y,Z),axis=-1)
        uv=np.stack((u*.55+0*t,t*.31+0*u),axis=-1)
        c=dye(p,True)
        emit('silk return',p,c,'satin',uv,True)
        rolled_edge(p[:,0])
        rolled_edge(p[:,-1],True)
        fringe(p[-1],True)
    body()
    legs()
    throw()
