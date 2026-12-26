"""Sculpted cat entrance, display horses and three-seat settee in scene 33."""
from math import sin,cos,tau,pi,exp
import numpy as np
import cv2 as cv
from scene33_street_parts import g,b,r,post,ball,trans,field,line,panel,contact,gradient
from scene33_jewels import sample,strip,ramp,silk


def portal():
    # A softly rolled opening flowing into a much fuller outside shell.
    # Follow both jambs to the pavement so no flat joint crosses the cheeks.
    p=sample([(1.015,.786),(.918,.56),(.858,.107),(.879,-.104),(.936,-.169),
              (1.025,-.155),(1.173,-.073),(1.343,.076),(1.478,.301),(1.558,.54),(1.583,.797)],4)
    h=np.linspace(0,1.072,24)[:-1]
    a=np.r_[h*0,np.linspace(0,pi,49),h*0+pi][:,None]
    z0=np.r_[h,np.full(49,1.072),h[::-1]][:,None]
    radius=p[None,:,0]*(1+.086*np.maximum(0,1.072-z0)**.712)
    x=radius*np.cos(a)
    # The opening is off-centre, with the deeper return on the right.
    x-=.257*np.clip((1.51-radius)/.48,0,1)
    z=z0+radius*np.sin(a)+.051*np.sin(a)**2+.21*np.maximum(0,np.sin(a))*(1-np.clip((radius-1.07)/.4,0,1))
    x*=1-.105*np.maximum(1-z/.99,0)**2
    y=p[None,:,1]+x*0-.068*np.sin(a)**2
    points=np.stack((x,y,z),-1)
    c=ramp([(0,'271d32'),(.237,'452e43'),(.337,'bd4d63'),(.441,'ff8786'),
            (.603,'fe8186'),(.87,'a94058'),(1,'752640')],np.linspace(0,1,len(p)))[None,:,:]
    light=np.clip((z-1.109)*.815-.198*x,.0,1.)[:,:,None]
    light=light*light*(3-2*light)
    col=c*light+(1-light)*np.array([46.,30,45])
    col*=np.clip(1.033-.071*x,.82,1.18)[:,:,None]
    col+=np.maximum(0,z-2.021)[:,:,None]*[18,36,23]
    col[:,:9]=c[:,:9]*(1.21-.42*np.sin(a))[:,:,None]
    # Terrazzo runs around the left reveal, fading towards the lintel.
    for k in range(len(a)-1):
        for j in range(9):
            p,q,r0,s=points[k,j],points[k+1,j],points[k+1,j+1],points[k,j+1]
            if x[k,j] < -.368:
                coords=[(.4*u+.74*v,1.-.574*w) for u,v,w in (p,q,r0,s)]
                mult=np.clip((1.05-.175*z[k,j]),.617,1.)
                g.face([p,q,r0,s],g.rgb('a7c7ff')*mult,'水磨石',coords)
            else:
                g.face([p,q,r0,s],[col[k,j],col[k+1,j],col[k+1,j+1],col[k,j+1]])
    strip(points[:,9:],col[:,9:],False)
    def wash(u,v):
        gain=exp(-((u-.133)/.592)**2-((v-1.251)/.921)**2)
        return np.array([63,36,55])+np.array([264,169,105])*gain
    field(-.12,.774,1.235,2.72,2.473,wash,25,33)
    # The stone wraps the inside shoulder and meets the back at a tangent.
    us=np.linspace(0,1,12)
    for j in range(28):
        z1,z2=2.467*j/28,2.467*(j+1)/28
        def reveal(i,z):
            t=us[i]
            a=-1.218+.568*t+.167*max(z-1.36,0)**2
            return (a,.755-.064*(1-t)**2,z)
        for k in range(11):
            v=[reveal(k,z1),reveal(k+1,z1),reveal(k+1,z2),reveal(k,z2)]
            colors=[]
            for u,d,z in v:
                w=np.clip(.814-.47*(z-1.023),.37,1.0)
                colors.append(np.array([112,149,209])*(1-w)+np.array([246,188,192])*w)
            g.face(v,colors,'水磨石',[(u*.62,1.1-z*.52) for u,d,z in v])
    field(-.167,.768,1.074,.012,2.15,lambda u,v:wash(u,v)*.875,1,16)
    for side in (-1,1):
        # Stretch concentric rings around a curved triangular ear, from
        # its concave interior through the polished lip to the outer backing.
        outline=sample([(.476,.168,2.168),(.747,.117,2.387),(1.045,.119,2.524),
                        (1.362,.189,2.614),(1.518,.221,2.607),(1.508,.264,2.316),
                        (1.436,.238,1.956),(1.252,.265,1.713),(.813,.243,1.962),
                        (.476,.168,2.168)],5)[:-1]
        center=np.array([1.101,.231,2.215])
        layers=[(.004,.203,'2c2036'),(.354,.139,'3c273f'),(.761,.011,'461c32'),
                (.932,-.027,'93394f'),(.98,-.036,'ec848a'),(1,0,'f58e92'),
                (.958,.062,'a0455c'),(.556,.198,'673549'),(.006,.294,'532e40')]
        pts=np.array([center+(outline-center)*s+[0,d,0] for s,d,c in layers])
        pts[:,:,0]*=side
        # Lipped triangular recesses project in front of the shoulder.
        pts[:,:,0]*=1.038
        pts[:,:,0]+=side*(pts[:,:,2]-2.24)*.157
        pts[:,:,1]-=.148-.492*(np.abs(pts[:,:,0])-1.08)
        pts[:,:,2]=2.226+(pts[:,:,2]-2.25)*.849
        pts[:,:,2]+=.027
        pts[:,:,0]-=.087*side*np.clip((2.249-pts[:,:,2])/.474,0,1)
        # Keep the recessed ear bowl entirely forward of the temple.
        shoulder=np.exp(-((np.abs(pts[:,:,0])-1.145)/.379)**4)
        pts[:6,:,1]-=.067+.317*shoulder[:6]*np.clip((2.567-pts[:6,:,2])/.327,0,1)
        pts[6,:,1]-=.032+.189*shoulder[6]*np.clip((2.567-pts[6,:,2])/.327,0,1)
        pts[:,:,1]+=.283*np.clip((.984-np.abs(pts[:,:,0]))/.433,0,1)
        pts[:,:,0]+=side*.028
        pts[:,:,2]-=.079*np.clip((2.515-pts[:,:,2])/.618,0,1)
        pts[:,:,1]+=.061*np.sin((pts[:,:,2]-1.75)*3.11)
        u=abs(pts[:,:,0])
        v=pts[:,:,2]
        if side<0:
            pts[:,:,0]=-(1.233+(u-1.18)*.859)+.02
            pts[:,:,1]=.215+(pts[:,:,1]+.011)*.488
            pts[:,:,0]-=.123*np.clip((2.477-v)*3,0,1)
            pts[:,:,0]-=.054*np.clip((v-2.29)*4,0,1)
            pts[:,:,2]+=.049*np.exp(-((u-1.33)/.385)**2)*np.clip((v-2.219)*4,0,1)
            # Round the return from the upper edge into the outer lip.
            for _ in range(5):
                pts[:,11:27,:]=.24*pts[:,10:26,:]+.52*pts[:,11:27,:]+.24*pts[:,12:28,:]
            pts[:,:,2]+=.047
        else:
            # The root of the right ear rolls over the crown.
            pts[:,:,1]-=.256*np.clip((1.23-u)*2.5,0,1)
            pts[:,:,0]+=.015+.328*np.clip((1.572-u)/.98,0,1)
            pts[:,:,2]+=(.181*np.clip((1.101-u)/.62,0,1)-.025*np.clip((1.531-u)/.246,0,1))*np.clip((v-1.8)*2.51,0,1)
            pts[:,:,2]-=.091*np.clip((2.235-v)/.48,0,1)
            pts[:,:,1]+=.149*np.clip((1.234-u)*2.4,0,1)
            pts[:,:,0]+=.174*np.clip((2.243-v)*2.4,0,1)*np.clip((1.474-u)*3.6,0,1)
            pts[:,:,1]+=.085*np.clip((2.211-v)*2.3,0,1)
            fillet=np.exp(-((np.abs(pts[:,:,0])-1.123)/.17)**2)*np.clip((v-2.27)*7,0,1)
            pts[:,:,1]+=.144*fillet
            pts[:,:,2]-=.032*fillet
            pts[:,:,2]+=.034*np.exp(-((np.abs(pts[:,:,0])-1.354)/.149)**2)
        colors=np.array([g.rgb(c) for _,_,c in layers])[:,None,:]*(.91+.561*(pts[:,:,2:]-2.16))
        outer=np.clip((np.abs(pts[:,:,0])-1.289)*9,0,1)
        depth=np.clip((2.33-v)*2.027,0,1)
        shade=(np.array([56.,29,47])+(np.array([191.,102,110])-np.array([56.,29,47]))*np.clip(1.50-1.71*depth[...,None],0,1))
        mix=np.clip((2.272-v)*6.6,0,1)*(1-outer*.73)
        colors=colors*(1-mix[...,None])+mix[...,None]*shade
        colors*=1-.47*np.clip((2.266-v)*1.6,0,1)[...,None]*outer[...,None]
        if side==1:
            # Roll the inner edge into the shell, matching the crown's falloff.
            w=np.clip((1.425-pts[:,:,0])/.239,0,1)*np.clip((2.426-v)/.221,0,1)
            w=w*w*(3-2*w)
            levels=np.array([1.78,1.963,2.102,2.261,2.438])
            root=np.stack([np.interp(v,levels,values) for values in
                           ([53,72,101,147,181],[31,38,49,66,83],[47,54,63,77,91])],-1)
            colors=colors*(1-w[...,None])+root*w[...,None]
        strip(pts,colors)
        # One smooth surface for the palm and toes. Interpolate the distance
        # field in the webbing so there are no intersecting spherical seams.
        az,el=np.meshgrid(np.arange(136)*tau/136,np.linspace(-1.568,1.568,58))
        ray=np.stack((np.cos(az)*np.cos(el),np.sin(az)*np.cos(el),np.sin(el)),-1)
        origin=np.array([1.285,-.266,.135])
        def surface(t):
            pos=origin+t[...,None]*ray
            d=np.linalg.norm((pos-[1.284,-.032,.269])/[.585,.524,.225],axis=2)-1
            for toe in (-1,0,1):
                delta=pos-[1.283+toe*.346,-.549+.131*abs(toe)-.054*toe,.159+.011*(1-toe)]
                toe_d=np.linalg.norm(delta/[.199,.374,.187],axis=2)-1
                k=.249
                d=np.minimum(d,toe_d)-np.square(np.maximum(0.,k-np.abs(d-toe_d)))/(.4e1*k)
            return np.maximum(d,-pos[:,:,2]*6)
        lo=np.zeros_like(el)
        hi=np.ones_like(el)
        for n in range(18):
            mid=(lo+hi)*.5
            mask=surface(mid)<0
            lo=np.where(mask,mid,lo)
            hi=np.where(mask,hi,mid)
        xyz=origin+ray*mid[...,None]
        t=np.clip((.115-xyz[:,:,1])/.443,0,1)
        gap=np.exp(-((np.abs(xyz[:,:,0]-1.283)-.173)/.101)**2)
        xyz[:,:,2]+=(.052*gap*t)*np.clip(1-xyz[:,:,2]/.219,0,1)
        xyz[:,:,2]*=1-.262*np.clip((xyz[:,:,1]*-1-.237)/.573,0,1)
        n=np.cross(np.roll(xyz,-1,axis=1)-np.roll(xyz,1,axis=1),np.gradient(xyz,axis=0))
        n/=np.maximum(1e-8,np.linalg.norm(n,axis=2,keepdims=True))
        xyz[:,:,0]=side*(xyz[:,:,0]-.125)
        t=np.clip((.12-xyz[:,:,1])/.739,0,1)
        xyz[:,:,2]+=t*gap*.012
        xyz[:,:,2]*=1.115+.131*(1-t)
        xyz[:,:,0]+=side*(.041-.136*t)
        xyz[:,:,1]-=.028*np.cos((xyz[:,:,0]-1.225*side)*12)*t
        xyz[:,:,1]-=.13
        shade=.85*n[:,:,2]-.27*n[:,:,1]-.32*n[:,:,0]*side
        hue=ramp([(-1,'341d36'),(-.24,'662f47'),(.19,'a94255'),(.61,'e86973'),(1.,'ff908c')],shade)
        hue*=np.clip(.407+(xyz[:,:,0]+1.1)*.425,.337,1.)[...,None]
        hue*=np.clip(.72+.914*xyz[:,:,2],.53,1.07)[...,None]
        strip(xyz,hue,seal=True)
        contact(side*1.27,-.25,.75,.932,depth=.62)
    contact(0,0,1.861,.914,depth=.38)


def _unit(v):
    return v/np.maximum(1.e-9,np.linalg.norm(v,axis=-1,keepdims=True))


def _coat(xyz,region='body'):
    """Diffuse peach fur, with the strongest spill on upturned surfaces."""
    n=_unit(np.cross(np.roll(xyz,-1,1)-np.roll(xyz,1,1),np.gradient(xyz,axis=0)))
    x,y,z=xyz.transpose(2,0,1)
    # Top light diffuses into the foreleg. Keep its soft join on the chest.
    diffuse=n[:,:,2]-.07*n[:,:,0]+.056*n[:,:,1]
    light=np.clip((diffuse-.058)*1.227,0,1)
    base=ramp([(0,'8d756d'),(.215,'977a73'),(.666,'ac8e84'),(.941,'b99b90'),
               (1.038,'cbb0a5'),(1.115,'fff5ec')],z)
    if region=='arm':
        light*=np.clip((np.abs(x)-.142)*18,0,1)
        light*=np.clip((z-.601)*10,0,1)
        light*=.92
    elif region=='body':
        # Light under the chin and a narrow rim on the haunches.
        light*=1.-.42*np.exp(-((z-.91)/.075)**2)
        light*=np.clip((z-.431)*5,.173,1.)
        light+=.185*np.exp(-((z-.384)/.138)**2)*np.clip((y-.078)*7,0,1)
    elif region=='leg':
        light*=.08
    elif region=='tail':
        light=light*.95+.204
    return base+np.minimum(1.,light)[...,None]*(g.rgb('fff4ed')-base)


def _plush_profile():
    # Body sections are measured from the turntable, y towards the tail.
    # Separate sections at the snout keep the little black nose turned up.
    return sample([(.046,.01,.061,.051),(.108,.016,.155,.149),(.215,.025,.216,.21),
        (.307,.014,.239,.23),(.388,-.008,.232,.231),(.475,-.033,.202,.208),
        (.559,-.056,.18,.18),(.652,-.06,.172,.165),(.727,-.051,.174,.167),
        (.847,-.037,.179,.165),(.935,-.029,.178,.168),(.987,-.023,.172,.161),
        (1.024,-.017,.158,.15),(1.049,-.014,.132,.137),(1.07,-.011,.092,.113),
        (1.08,-.007,.057,.077),(1.084,-.005,.009,.023)],3)


def _hide(profile,theta,h,d=0):
    def dim(i):return np.interp(h,profile[:,0],profile[:,i])
    x=(dim(2)+d)*np.sin(theta)
    y=dim(1)-(dim(3)+d)*np.cos(theta)
    y-=.063*np.exp(-((h-.989)/.048)**2-((x/.101)**2))*np.maximum(0,np.cos(theta))**2
    return np.stack(np.broadcast_arrays(x,y,h),-1)


def _shoulders(torso):
    # Leave real armholes in the chest. Each contour is shared with the
    # first section of the arm, so even a side view has no spherical seam.
    color=_coat(torso)
    bottom,top=15,25
    strip(torso[:bottom+1],color[:bottom+1],seal=False)
    strip(torso[top:],color[top:],seal=False)
    for j in (10,30):
        slots=np.arange(j+4,j+17)%40
        strip(torso[bottom:top+1,slots],color[bottom:top+1,slots],False)
    g.face(torso[0,::-1],color[0,::-1])
    g.face(torso[-1],color[-1])
    for side in (-1,1):
        border=([(k,14) for k in range(bottom,top)]+[(top,i) for i in range(14,6,-1)]+
                [(k,6) for k in range(top,bottom,-1)]+[(bottom,i) for i in range(6,14)])
        row,col=np.array(border).T
        ring=torso[row,side*col].copy()
        ring[:,0]*=side
        y,z=ring[:,1],ring[:,2]
        a=np.arctan2((z-.616)/.133,(y+.045)/.11)
        # The wing slopes forward. Keep a flat span at the top and taper
        # the underside towards an upturned russet stitch.
        sizes=sample([(.211,-.065,.603,.088,.109),(.25,-.079,.614,.079,.092),
                      (.303,-.13,.634,.059,.068),(.337,-.166,.66,.031,.036),
                      (.346,-.181,.677,.014,.012),(.357,-.192,.678,.006,.006)],2)
        arm=sizes[:,None,:]
        x=arm[:,:,0]+.17*arm[:,:,3]*np.cos(a)
        y=arm[:,:,1]+arm[:,:,3]*np.cos(a)
        z=arm[:,:,2]+arm[:,:,4]*np.sin(a)
        sweep=np.stack((x,y,z),-1)
        turn=ring*.55+sweep[0]*.45
        turn[:,0]=ring[:,0]*.8+sweep[0,:,0]*.2
        turn[:,1]=ring[:,1]*.68+sweep[0,:,1]*.32
        p=np.concatenate((ring[None,:,:],turn[None,:,:],sweep))
        c=_coat(p,'arm')
        c[0]=color[row,side*col]
        c[1]=c[0]*.65+c[2]*.35
        c[2]=c[1]*.29+c[2]*.46+c[3]*.25
        c[-3:]=ramp([(-1,'713337'),(0,'963d31'),(1,'cf6c50')],np.sin(a))
        p[:,:,0]*=side
        strip(p,c)
        g.face(p[-1],c[-1])


def _plush(profile,style):
    angle=np.arange(40)[None,:]*tau/40
    torso=_hide(profile,angle,profile[:,0:1])
    torso[0,:,2]+=.004*np.exp(-(torso[0,:,0]/.048)**2)
    _shoulders(torso)
    for side in (-1,1):
        # Short, soft feet taper into russet felt points at the bottom.
        legs=sample([(0,.089,.006,.002,.003),(.005,.089,.005,.006,.007),
                     (.018,.089,.005,.009,.011),(.028,.09,.005,.01,.012),
                     (.036,.091,.007,.022,.021),(.059,.09,.01,.04,.044),
                     (.106,.084,.013,.064,.108),(.168,.08,.015,.073,.105)],2)
        t=np.arange(14)[None,:]*tau/14
        x=side*legs[:,1:2]+legs[:,3:4]*np.sin(t)
        y=legs[:,2:3]-legs[:,4:5]*np.cos(t)-.003*side
        z=legs[:,0:1]+x*0
        p=np.stack((x,y,z),-1)
        colors=_coat(p,'leg')
        colors[:7]=g.rgb('8a413b')*(.88+.15*np.sin(t*2))[...,None]
        strip(p,colors,seal=True)
    # A single tapered tail with two soft, uneven tufts at the tip.
    t=np.arange(15)[None,:]*tau/15
    tail=sample([(.178,.296,.039,.019),(.248,.291,.049,.032),
                 (.322,.297,.056,.044),(.374,.294,.039,.036),
                 (.405,.293,.017,.019),(.411,.288,.004,.004)],3)
    x=-tail[:,2:3]*np.sin(t)
    z=tail[:,1:2]-tail[:,3:4]*np.cos(t)
    y=tail[:,0:1]+.012*np.cos(t*3+.4)*np.clip((tail[:,0:1]-.28)*12,0,1)
    p=np.stack([x,y,z],-1)
    strip(p,_coat(p,'tail'),seal=True)
    # The nose is a single downturned dark stitch, just above the muzzle.
    silk(sample([(-.012,-.220,1.017,.001),(-.006,-.221,1.016,.0049),
                 (0,-.223,1.015,.0052),(.006,-.221,1.016,.0049),
                 (.012,-.220,1.017,.001)],2),'321a20',7)
    for side in (-1,1):
        x=side*(.086 if style==0 else .084)
        y=_hide(profile,np.arcsin(x/.159),1.024)[1]
        path=sample([(x-.004*side,y-.002,1.008,.002),(x-.002*side,y-.003,1.015,.008),
                     (x,y,1.024,.0084),(x+.003*side,y+.003,1.032,.0015)],3)
        silk(path,'21151b',8,shine=5)
        if style in (0,3,4):continue
        # Rounded triangular ears with a shallow, inset salmon-coloured lining.
        t=np.arange(22)[None,:]*tau/22
        ear=sample([(1.004,.1,-.001,.041,.064),(1.035,.115,-.018,.057,.069),
                    (1.065,.131,-.012,.047,.054),(1.092,.147,-.007,.031,.037),
                    (1.104,.16,-.003,.017,.021),(1.108,.164,-.002,.004,.006)],3)
        x=ear[:,1:2]+ear[:,3:4]*np.sin(t)
        y=ear[:,2:3]-ear[:,4:5]*np.cos(t)
        h=ear[:,0:1]+0*x
        rim=.98*np.exp(-((h-1.061)/.025)**4)*np.clip((np.cos(t-1.193)-.817)*10,0,1)
        y+=.008*rim
        p=np.stack([x,y,h],-1)
        color=_coat(p)*(1-rim[...,None])+ramp([(0,'d58268'),(1,'b04e36')],rim)*rim[...,None]
        p[:,:,0]*=side
        strip(p,color,seal=True)


def _kerchief(profile):
    # Thin folded cloth with a diagonal tuck beneath the front knot.
    theta=np.arange(84)[None,:]*tau/84
    front=np.maximum(0,np.cos(theta))
    v=np.linspace(-1,1,24)[:,None]
    fold=.44*np.sin(theta-.33)+.23*np.sin(2*theta-.8)
    crease=v-fold
    z=.83-.114*front**1.71-.039*front**23-.015*np.sin(theta)**4
    z=z+(.035+.012*np.sin(theta)**2-.004*np.cos(theta*3))*v
    z+=.003*np.sin(5*theta+v-.2)-.006*np.sin(2*theta)*(1.-v*v)
    rip=.004*np.exp(-((crease+.212)/.24)**2)-.004*np.exp(-(crease/.128)**2)
    d=.013+rip+.003*v+.002*np.cos(4.6*v+2.11*np.sin(theta))
    p=_hide(profile,theta,z,d)
    shadow=.975-.179*np.exp(-(crease/.141)**2)+.061*np.exp(-((crease-.23)/.28)**2)
    shadow*=1.+.052*np.cos(5*v+np.sin(theta*2))-.043*np.sin(theta*3)
    c=ramp([(-1,'393e66'),(-.89,'505783'),(-.42,'555d8d'),(.45,'586092'),(.91,'565d8f'),(1,'5e6798')],v)
    c=c*shadow[...,None]
    strip(p,c)
    for k in (-1,0):
        trim=np.stack([p[k],_hide(profile,theta[0],z[k],-.003)])
        strip(trim,c[k]*.71)
    silk(sample([(0,-.255,.61,.014,.006),(-.004,-.249,.639,.042,.018),
                 (.004,-.241,.673,.049,.016),(.006,-.234,.7,.014,.008)],4),
         '626797',14,0,5)
    # A pair of flat pleated tails. Opposite twists let the fold remain
    # visible from the side as the display turns.
    for s in (-1,1):
        t=np.linspace(0,1,18)[:,None]
        u=np.linspace(-1,1,17)[None,:]
        angle=s*(.192+.491*t+.133*np.sin(t*pi))
        edge=u*(.019+.027*t+.006*np.sin(t*pi))
        fold=.0045*np.sin(u*5.6+.82*t)+.0017*np.sin(9.9*u-.12*t)
        x=s*(.009+.023*t)+.004*np.sin(pi*1.566*t)+np.cos(angle)*edge
        y=-.253-.038*np.sin(t*pi*.588)+.018*s-.012*t+np.sin(angle)*edge+fold
        z=.648-(.202 if s==1 else .283)*t+.003*np.sin(2*u+.4*t)+(.009*u*s+.004*np.sin(4*u))*t**4
        front=np.stack([x,y,z],-1)
        back=front+[0,.005,0]
        value=.877+.091*np.sin(5.6*u+.82*t)+.067*np.cos(3*u+1.67*t)
        color=g.rgb('596399')*value[...,None]
        strip(front,color,False)
        strip(back,color*.832,False)
        for k in (0,-1):
            strip(np.stack([front[:,k],back[:,k]]),color[:,k]*.83,False)
            strip(np.stack([front[k],back[k]]),color[k]*.92,False)


def _lock(knots,strength,depth=1.,turns=3,silver=False):
    # A flattened swept tuft. Frame each section against the curve of
    # the scalp, so both the width and the blade edge survive a side view.
    data=sample(knots,turns)
    path=data[:,:3]
    tangent=_unit(np.gradient(path,axis=0))
    rad=_unit((path-[0.,-.007,1.068])*[1.,1.,1.09])
    across=_unit(np.cross(rad,tangent))
    axis=np.cross(tangent,across)
    radius=np.maximum(.0004,data[:,None,3:4])
    if not silver:
        radius=radius*(.778+.222*np.clip((path[:,None,2:3]-.944)/.136,0,1))
    phase=np.arange(12)[None,:,None]*tau/12
    t=np.linspace(0,1,len(path))[:,None,None]
    a=phase+.24*np.cos(3.5*t)
    co=across[:,None,:]*np.sin(a)
    si=axis[:,None,:]*np.cos(a)
    thick=.49*depth
    pos=path[:,None,:]+radius*(co+si*thick)
    n=_unit(co*thick+si)
    light=np.maximum(0,n @ [-.19,-.28,.935])[...,None]
    line=np.clip((pos[:,:,2:]-1.006)/.202,0,1)
    width=np.maximum(0,np.cos(a-.11))
    if silver:
        crest=np.maximum(0,n[:,:,2:])**1.74
        ribbon=np.maximum(0,np.cos(a-.315+.41*t))**3
        edge=np.maximum(0,np.cos(a+1.02+.52*t))**7
        locus=np.exp(-((t-.568)/.249)**2)
        diff=np.clip((pos[:,:,2:]-.948)/.164,.16,1)
        shine=(.561*crest+.71*ribbon**2+.318*edge)*locus*diff*strength
        c=g.rgb('1d1939')+g.rgb('3a2c66')*(.54*light+.37*width)*diff
        c+=g.rgb('ebc9ff')*shine**1.22
        c+=g.rgb('f4e6ff')*width**6*diff*strength*np.exp(-((t-.677)/.177)**2)*.58
        c=np.clip(c,0,255)
    else:
        # Soft overhead key and two combed highlights follow the fibre bend.
        base=g.rgb('110f19')+line*[10.,10.,10.]
        ref=np.maximum(0,.8*light+.28*line)**2.3
        streak=.92+.126*np.cos(5*a+.371*t)+.065*np.cos(7*a-.516*t)
        lift=(.29*line+.12*width+1.486*ref)*streak*strength+.931*line**2*width**5
        c=base+lift*[40.,39.,33.]-np.minimum(1,t**4)*[5.,5.,5.]
        # Blend the crown into one rounded mass, leaving the narrow glints
        # and curls distinct only where the forehead breaks the silhouette.
        zone=np.clip((pos[:,:,2:]-1.042)/.095,0,1)
        smooth=_unit((pos-[0.,-.024,1.036])*[.96,.94,1.])
        gloss=np.maximum(0,smooth @ [-.24,-.236,.94])[...,None]
        crown=g.rgb('14131d')+gloss**2*[63.,61.,61.]
        c=c*(1-.61*zone)+crown*(.61*zone)
    strip(pos,c,seal=True)


def _parted_hair():
    # A continuous undercut extends down the back to the scarf. The height
    # above each temple is independent of the bangs which cover the brow.
    a=np.arange(48)[None,:]*tau/48
    u=np.linspace(0,1,19)[:,None]
    nape=np.clip(-np.cos(a),0,1)
    lo=1.118-.268*nape**.519-.139*np.sin(a)**4
    lo+=.012*np.sin(a)**6
    z=lo+(1.243-lo)*u
    rad=np.sqrt(np.maximum(.002,1-((z-1.047)/.201)**2))
    x=.213*rad*np.sin(a)
    y=-.021-.201*rad*np.cos(a)+.025*nape
    x-=.011*np.sin(a)*nape**2
    y+=.025*nape*(1-u)**2
    color=ramp([(.82,'100f19'),(1.093,'15131b'),(1.209,'38373e'),(1.24,'514f55')],z)
    cap=np.stack([x,y,z],-1)
    strip(cap,color)
    strip(np.array([cap[0],cap[0]*[.819,.809,1.]+[0.,-.008,.017]]),g.rgb('100e19'))
    # The part is offset slightly. Four thin tips curl across one eye, the
    # opposite side breaks into two broader waves and a short stray strand.
    # A smooth, dark nape is tucked inside the back of the scarf.
    a=np.linspace(1.811,tau-1.811,29)[None,:]
    h=np.linspace(.822,1.084,10)[:,None]
    f=np.clip(-np.cos(a),0.,1.)
    z=h+(.119*(1.-f**3)+.021*np.cos(a*3))*(1.-(h-.822)/.262)
    d=np.sqrt(np.clip(1-((z-1.047)/.244)**2,.01,1))
    x=.211*np.sin(a)*d
    y=-.009-.222*np.cos(a)*d
    strip(np.stack([x,y,z],-1),ramp([(.818,'12111a'),(1.1,'211e29')],z),False)
    for side in (-1,1):
        fine=side<0
        tips=([(.083,-.226,.951,.02),(.116,-.209,.965,.013),
               (.148,-.179,.964,.012),(.179,-.136,.958,.014),(.193,-.106,.99,.014),
               (.201,-.067,.964,.019)] if fine else
              [(.094,-.214,.975,.008),(.128,-.177,.951,.028),
               (.167,-.151,.976,.031),(.197,-.074,.968,.026),(.183,-.037,.99,.02)])
        for j,(endx,endy,endz,w) in enumerate(tips):
            v=j/(len(tips)-1)
            x0=-.004*(1.-v)
            c=.041+.026*v
            # End tangent reverses within the last centimetres of each curl.
            hook=(.031 if fine else -.023)+.016*sin(j*4.54)
            endz+=.017*sin(j*2.053+side*1.69)+.013*v
            endx+=.009*cos(3.92*j+side)
            if not fine and j in (2,3):hook=.033
            z0=1.096+.121*(1-(1-v)**2)
            path=[(x0,-.188+.164*v,z0,.021+.018*v),
                  (c+.041*v,-.201+.135*v,z0+.034-.022*v,.035+.018*v),
                  (.081+.102*v,-.211+.113*v,1.122+.058*v,.038-.005*v),
                  (.061+.132*v,-.223+.141*v,1.052+.007*v,w*1.34),
                  (endx-.88*hook,endy-.019,1.032-.004*cos(4*j),w*.91),
                  (endx-.501*hook,endy-.013,endz+.023,w*.489),
                  (endx,endy,endz,.0007)]
            # The close curl and the flyaway part at the forehead.
            if not fine and j==0:
                path[2:]=[(.062,-.215,1.105,.018),(.071,-.22,1.076,.008),
                          (.06,-.223,1.033,.0068),(.071,-.22,.998,.005),(.089,-.216,.979,.0007)]
            if fine and j==0:
                path=[(-.007,-.193,1.132,.015),(.027,-.227,1.153,.029),
                      (.062,-.239,1.124,.034),(.065,-.24,1.086,.029),
                      (.05,-.245,1.047,.022),(.038,-.246,1.012,.019),
                      (.052,-.239,.981,.013),(.095,-.222,.952,.0005)]
            if not fine and j==1:
                path[2:]=[(.081,-.215,1.113,.026),(.095,-.217,1.063,.026),
                          (.091,-.215,1.042,.023),(.10,-.201,.995,.014),(.111,-.178,.956,.0008)]
            if not fine and j==2:
                path[2:]=[(.113,-.187,1.136,.031),(.154,-.155,1.091,.035),
                          (.16,-.148,1.031,.03),(.17,-.133,.999,.017),(.145,-.139,.973,.0008)]
            if fine and j==1:
                path[4]=(.093,-.232,1.03,.015)
                path[5]=(.087,-.219,.995,.009)
            _lock([(x*side,y,z,r0) for x,y,z,r0 in path],.77+.11*cos(3*j),.925,5)
        for j in range(7):
            v=j/6
            path=[(-.004,-.221+.107*v,1.106+.124*v,.014),
                  (.031,-.227+.122*v,1.133+.114*v,.024),
                  (.072+.044*v,-.226+.122*v,1.128+.11*v,.028+.014*v),
                  (.11+.058*v,-.205+.125*v,1.111+.091*v,.031),
                  (.14+.053*v,-.168+.114*v,1.066+.086*v,.035),
                  (.165+.043*v,-.144+.106*v,1.025+.04*v,.017),
                  (.18+.008*v,-.122+.096*v,.978+.059*v,.002)]
            _lock([(x*side,y,z,r0) for x,y,z,r0 in path],.795+.243*cos(4*j),.704)
        # Layer the plump curls behind the temple over the shorter undercut.
        for j in range(8):
            v=j/7
            fan=1.731+1.278*v
            x,y=np.sin(fan),-np.cos(fan)
            dz=.023*cos(4.856*j+.42*side)
            high=.023*cos(2.606*j)
            controls=[(-.006,-.038+.156*v,1.225-.025*v,.011),
                      (.067*x+.024,-.048+.18*v,1.238-.024*v+high*.14,.047),
                      (.158*x+.016,-.042+.192*y,1.176+high*.53,.044),
                      (.222*x,-.017+.214*y,1.082+dz*.41,.043),
                      (.204*x+.01,-.014+.194*y,.976+dz*.31,.033),
                      (.181*x,-.011+.173*y,.936-.052*v+dz*.44,.003)]
            if j==0:
                controls[4:]=[(.212,-.014,.977,.023),(.184,-.041,.935,.001)]
            _lock([(x*side,y,z,r0) for x,y,z,r0 in controls],.711+.097*sin(j),.955)
        for j in range(4):
            v=j/3
            controls=[(.071,.021+.072*v,1.237-.022*v,.019),
                      (.114,.011+.091*v,1.215-.014*v,.029),
                      (.199-.068*v,.02+.105*v,1.151+.011*sin(6*j),.041),
                      (.218-.081*v,.051+.098*v,1.054+.016*cos(6*j),.031),
                      (.201-.104*v,.057+.061*v,.988-.074*v,.001)]
            _lock([(x*side,y,z,r0) for x,y,z,r0 in controls],.713,.713)


def _bow():
    # A pinched satin bow with two creases running to each raised corner.
    t=np.arange(16)[None,:]*tau/16
    for s in (-1,1):
        k=sample([(.001,.011,.011),(.021,.013,.016),(.046,.023,.018),
                  (.073,.037,.024),(.083,.036,.018),(.088,.029,.008),(.091,.012,.003)],2)
        x=k[:,0:1]+.058*k[:,1:2]*np.cos(t)
        h=.836+k[:,1:2]*np.cos(t)+.005*np.cos(k[:,0:1]*41)
        # Taper the satin creases to a convex elliptical end. The final
        # section is thinner than the folds in the middle of the bow.
        fold=.152*k[:,2:3]*np.sin(np.linspace(0,pi,len(k)))[:,None]
        y=-.214+k[:,2:3]*np.sin(t)+.169*x+fold*np.sin(5*t)
        lux=np.maximum(0.,np.cos(t+.45))**5
        sheen=(.67+.43*lux+.14*np.cos(5*t)+.083*np.cos(4*t))
        hue=g.rgb('756926')*sheen[:,:,None]+(lux*np.sin(x*42)**4)[:,:,None]*[68.,64.,43.]
        strip(np.stack((s*x,y,h),-1),hue,seal=True)
    silk(sample([(0,-.219,.818,.011,.011),(0,-.22,.838,.018,.016),(0,-.22,.857,.012,.01)],3),
         '82722c',10,.122,9)


def _toque():
    # Front-on, the chef's hat is a folded wedge with a triangular notch.
    # Its broad sides unfold into the flared ribbed shape during the turn.
    profile=sample([(1.056,.099,.111,-.005),(1.068,.105,.116,-.006),
                    (1.098,.1,.114,-.004),(1.148,.091,.11,.001),
                    (1.155,.089,.111,.002),(1.158,.086,.109,.003),
                    (1.17,.085,.114,.006),(1.243,.067,.126,.022),
                    (1.312,.049,.133,.033),(1.331,.042,.131,.035),
                    (1.337,.037,.123,.036),(1.34,.022,.092,.037),
                    (1.338,.002,.008,.038)],2)
    t=np.arange(96)[None,:]*tau/96
    u=profile[:,0:1]
    rib=np.clip((u-1.152)*72,0.,1.)
    folded=np.clip((u-1.263)/.071,0,1)
    a=t+.016*np.sin(3*t)*rib
    pleat=(.51+.49*np.cos(24*a))**3
    depth=1.-.027*pleat*rib
    x=profile[:,1:2]*np.sin(t)*depth
    x+=.002*np.sin(2*t)*rib
    y=profile[:,3:4]-profile[:,2:3]*np.cos(t)*depth
    h=u-.042*folded*(np.cos(t)**6)-.006*folded*np.maximum(.0,np.cos(t))-.011*folded
    h-=.022*folded*np.exp(-((x+.001)/.018)**2)
    h+=.004*np.sin(t*2)*np.clip((u-1.246)*14,0,1)
    # White ridges catch the light against a deep slate blue cloth. Keep
    # both sides of the band dark when the turntable faces away.
    diff=np.clip(-.48*np.cos(t)-.6*np.sin(t)+.18*folded,-1.,1.)
    hue=ramp([(-1,'1c2539'),(-.43,'202941'),(.24,'314058'),
              (.532,'50617e'),(.701,'798ba2'),(1,'b0acbb')],diff)
    light=.96+.069*np.sin(24*a)*rib-.215*(1.-rib)
    hue=hue*light[...,None]
    hue+=rib[...,None]*pleat[...,None]**2*[91.,86.,85.]
    hue+=np.exp(-((u-1.153)/.0035)**2)[...,None]*[49.,48.,55.]
    hue+=np.clip((u-1.322)*76,0,1)[...,None]*[48.,46.,45.]
    strip(np.stack((x,y,h),-1),np.clip(hue,0,255),seal=True)


def _apron(profile):
    # The bib narrows at the armholes and hangs free below the waist.
    axis=sample([(.112,1.41,.257),(.125,1.41,.257),(.248,1.421,.255),
                 (.373,1.357,.234),(.434,1.269,.213),(.468,1.127,.197),
                 (.51,1.027,.176),(.593,.89,.151),(.631,.864,.147)],3)
    t=np.linspace(-1,1,34)[None,:]
    h=axis[:,0:1]+.012*t*t
    theta=axis[:,1:2]*t
    p=_hide(profile,theta,h,.014)
    hang=np.clip((.473-h)*4.42,0,1)
    p[:,:,0]=np.where(h<.483,np.sign(t)*np.maximum(abs(p[:,:,0]),axis[:,2:3]*abs(np.sin(theta))),p[:,:,0])
    p[:,:,1]=np.minimum(p[:,:,1],-.252+.209*(1.-np.cos(theta))-.012*hang)
    p[:,:,1]+=.0035*np.sin(theta*9)*hang
    light=(1.-.268*abs(t)**2.9+.046*np.cos(theta*8)*hang-.052*hang)
    color=g.rgb('f7ebf0')*light[...,None]
    strip(p,color,False)
    # Shoulder straps are two-sided and join the bib at its upper corners.
    for side in (-1,1):
        curve=sample([(.134,-.185,.642,.011),(.153,-.166,.684,.015),(.178,-.121,.729,.014),
                      (.194,-.061,.75,.012),(.181,.007,.754,.011),
                      (.112,.089,.75,.007),(0,.126,.747,.005)],4)
        curve[:,0]*=side
        curve[0,:3]=p[-1,0 if side==-1 else -1,:]
        k=np.linspace(0,1,len(curve))
        normal=_unit(np.stack((curve[:,0],curve[:,1]+.049,.018*k),-1))
        across=_unit(np.cross(normal,np.gradient(curve[:,:3],axis=0)))
        phase=np.arange(8)[None,:,None]*tau/8
        pts=curve[:,None,:3]+np.sin(phase)*across[:,None,:]*curve[:,None,3:]+np.cos(phase)*normal[:,None,:]*.0037
        c=ramp([(0,'f3e8e7'),(.42,'f5edea'),(.72,'d9c5bb'),(.88,'675a64'),(1,'fff2ec')],k)[:,None,:]
        strip(pts,c*(.946+.103*np.cos(phase)),seal=True)
        silk(np.c_[p[:,0 if side==-1 else -1,:],np.full(len(p),.003)],'e5ced1',6)
    silk(np.c_[p[0],np.full(p.shape[1],.003)],'efe4e3',6)
    # A narrow band around the back, with a loop and two separate ties.
    t=np.linspace(1.116,tau-1.116,40)[None,:]
    h=np.array([.432,.436,.449,.453])[:,None]-.008*np.cos(t)
    web=_hide(profile,t,h,.012)
    web[:,:,1]-=.011*np.maximum(0,np.cos(t)*2)
    light=ramp([(-1.,'fff8f3'),(-.41,'eadddb'),(.129,'f6ede8'),(.495,'d4c6ce')],np.cos(t))
    strip(web,light,False)
    silk(sample([(-.018,.193,.452,.008),(-.045,.234,.402,.008),
                 (-.037,.256,.306,.006),(.018,.252,.285,.006),
                 (.03,.248,.318,.007),(.018,.219,.397,.008),(.003,.194,.449,.007)],3),'fff7f2',7)
    for s in (-1,1):
        silk(sample([(.006*s,.192,.452,.007),(.018*s,.228,.406,.008),
                     (.034*s,.255,.343,.008),(.048*s,.264,.248+.017*s,.007)],3),'fff0ec',6)


def _shades(profile):
    # A shallow wrap and radiused corners keep the reflections inside
    # the sunglass rims. The black arms disappear behind the ears.
    for side in (-1,1):
        theta=np.arange(20)[None,:]*tau/20
        x0=np.sign(np.cos(theta))*abs(np.cos(theta))**.51*.068
        z0=np.sign(np.sin(theta))*abs(np.sin(theta))**.64*.036
        for radius,offset,hue in (([.043,1.,1.,.87],[0,0,-.016,-.02],'211715'),
                                 ([.882,.554,.046],[-.019,-.026,-.031],'36292b')):
            r0=np.array(radius)[:,None]
            x=.091+r0*x0
            y=-.202+x*x*1.71+np.array(offset)[:,None]
            z=1.035+r0*z0+.024*x
            glint=np.exp(-((x+.175*(z-1.034)-(.047 if side>0 else .137))/.012)**2)
            c=g.rgb(hue)+glint[:,:,None]*[102,94,85]+np.clip(z-1.03,0,.04)[...,None]*[396,420,449]
            strip(np.stack([side*x,y,z],-1),c,seal=len(radius)==3)
        path=sample([(.156,-.163,1.045,.011),(.182,-.095,1.043,.01),
                     (.179,.004,1.033,.007),(.163,.067,1.009,.006),(.154,.079,.998,.005)])
        path[:,0]*=side
        silk(path,'241616',8)
    silk(sample([(-.028,-.215,1.046,.006),(0,-.216,1.052,.007),(.028,-.215,1.046,.006)]),'352625',7)
    # Linked gold loops slope from the nape to the centre of the chest.
    a=np.linspace(0,tau,80)
    h=.766-.17*np.maximum(0,np.cos(a))**2
    neck=_hide(profile,a,h,.021)
    silk(np.c_[neck,np.full(len(a),.006)],'ffc684',7,.48,12)
    for i,theta in enumerate(np.linspace(0,tau,49,endpoint=False)):
        h=.766-.17*max(0.,cos(theta))**2
        origin=_hide(profile,theta,h,.024)
        with trans(*origin,theta):
            t=np.arange(10)*tau/10
            path=np.c_[.014*np.cos(t),.003*np.sin(t)*(-1)**i,.009*np.sin(t)-.002,np.full(10,.0038)]
            silk(path,'ffe4b0',5,.38,9)


def _spikes():
    # The sweep starts over the brow, not at the back of the skull.
    # Cross sections fan out around the fore-aft axis in three overlapping
    # tiers, with a short fringe turning down over the ears.
    a=np.arange(40)[None,:]*tau/40
    u=np.linspace(0,1,14)[:,None]
    lo=.932+.088*np.cos(a)+.041*np.sin(a)**4
    h=lo+(1.208-lo)*u
    rad=np.sqrt(np.maximum(.001,1.-((h-1.047)/.196)**2))
    p=np.stack([.205*np.sin(a)*rad,-.02-.19*np.cos(a)*rad,h],-1)
    c=ramp([(.82,'1f1e39'),(1.043,'1b193a'),(1.19,'463560')],h)
    strip(p,c,seal=True)
    for j in range(23):
        t=(j+.23)*tau/23
        h=.932+.089*cos(t)+.035*sin(t)**6+.019*sin(9*t)
        path=[(.14*sin(t-.3),-.134*cos(t-.3),1.149,.034),
              (.204*sin(t-.18),-.195*cos(t-.18)-.02,1.076,.039),
              (.205*sin(t),-.183*cos(t)-.017,h+.071,.035),
              (.186*sin(t+.106),-.17*cos(t+.106)-.019,h-.014,.0009)]
        _lock(path,.086,.67,2,True)
    for k,(count,dy,radius) in enumerate(((13,.254,.184),(13,.17,.251),(12,.069,.264),(9,-.038,.239))):
        for j in range(count):
            q=(j-(count-1)*.5)*3.69/(count-1)+.103*sin(j*5+k*3)
            end=q+.184*sin(q*1.7+.6*k)+.083*sin(7.54*j-3.86*k)
            y=dy+.041*cos(q*5.2+1.5*k)+.017*sin(8.17*j-1.73*k)
            reach=radius+.026*sin(j*7+.48*k)+.019*cos(j*3.6+1.191*k)
            def section(a,d,h,w):
                return (d*sin(a),h,1.061+d*cos(a),w)
            # The shafts bulge midway then turn towards their own tips.
            path=[section(q*.42,.114,-.126,.015),
                  section(q*.738,.193-.011*k,y*.32-.121,.042),
                  section(q*.935,.216-.005*k,y*.56-.061,.043),
                  section(q,reach*.631+.076,y*.804-.011,.026),
                  section(end,reach*1.043,y+.036,.0005)]
            _lock(path,.906+.194*sin(j*1.917+k*3.141),.678,4,True)
    # Split the central ridge into a short lip above the brow and longer
    # flicks towards the rear. Their dark undersides separate the layers.
    for j in range(13):
        a=j*tau/13
        dx=.171*sin(a)+.032*sin(7*a)
        dy=.153*cos(a)
        back=max(0.,cos(a))
        dz=.042+.052*back+.039*sin(5*a)
        path=[(.024*sin(a),-.096,1.164,.017),
              (.053*sin(a),-.104+.04*cos(a),1.213,.034),
              (.58*dx,-.095+.47*dy,1.235+.49*dz,.036),
              (.799*dx,-.076+.73*dy,1.239+.77*dz,.023),
              (dx,-.044+dy,1.251+dz,.0006)]
        _lock(path,.973,.691,3,True)
    for j in range(14):
        t=(j-6.5)*.202+.036*sin(6.8*j+.31)
        h=1.006-.031*abs(sin(t))+.021*cos(10*t)+.009*sin(5.2*j)
        path=[(.015*sin(t),-.109,1.195,.014),(.092*sin(t),-.160,1.181,.033),
              (.178*sin(t),-.199*cos(t)-.027,1.132,.046),
              (.207*sin(t+.086),-.194*cos(t)-.055,1.055,.03),
              (.232*sin(t+.195+.074*sin(j*2.13)),-.195*cos(t+.16)-.046+.012*sin(j*4.3),h,.0006)]
        _lock(path,.761+.142*sin(j*3.6),.739,3,True)


def _boater():
    # A pale flat brim dips towards the tail. The band sits below a rolled
    # crown and curves continuously round the hat.
    profile=[(.065,1.027,'665437'),(.184,1.029,'ceab77'),(.261,1.029,'f0dfa3'),
             (.279,1.033,'ffeab1'),(.279,1.04,'f7db97'),(.269,1.045,'fff2bf'),
             (.171,1.049,'baa269'),(.168,1.057,'3b3230'),(.169,1.095,'252024'),
             (.164,1.103,'63574c'),(.162,1.154,'867f63'),(.158,1.166,'af9a67'),
             (.141,1.171,'fff6c8'),(.038,1.172,'fffbce')]
    theta=np.arange(36)[None,:]*tau/36
    rad=np.array([d for d,_,_ in profile])[:,None]
    z=np.array([h for _,h,_ in profile])[:,None]
    x=rad*np.sin(theta)
    y=-rad*np.cos(theta)+.286*(z-1.067)
    h=z-.307*(y-.286*(z-1.067))+.047*x
    light=.946-.275*np.cos(theta-.24)
    tint=np.array([g.rgb(k) for _,_,k in profile])[:,None,:]*light[...,None]
    tint[[5,12,13]]=np.array([255.,242.,195.])
    strip(np.stack((x,y-.023,h),-1),tint,seal=True)

def horse(style):
    profile=_plush_profile()
    _plush(profile,style)
    if style==0:
        _parted_hair()
        _kerchief(profile)
    elif style==1:
        _toque()
        _bow()
        _apron(profile)
    elif style==2:
        _shades(profile)
        _bow()
    elif style==3:
        _spikes()
    elif style==4:
        _boater()
        _bow()



def settee():
    # Pressed leather over one bent frame, with a turned-under front edge.
    profile=sample([(-1.026,.423),(-1.018,.76),(-1.062,.822),(-1.137,.805),(-1.174,.657),
        (-1.21,.509),(-1.278,.476),(-1.48,.491),(-1.556,.478),(-1.567,.451),
        (-1.551,.427),(-1.239,.421),(-1.05,.416),(-1.026,.423)],3)
    x=np.linspace(-.689,1.627,157)[:,None]
    y=profile[None,:,0]+x*0
    z=profile[None,:,1]+x*0
    u=np.sin((x+.689)/2.316*3*pi)**2
    y-=.018*u*np.clip((.83-z)/.362,0,1)
    seam=np.exp(-u/.007)
    z+=(.032*u-.014*seam)*np.clip((.763-z)/.21,0,1)
    z-=.015*u*np.exp(-((y+1.47)/.124)**2)
    z-=.028*np.sin((x+.689)/2.316*pi)**2*np.clip((.77-z)*4.3,0,1)
    y+=.002*seam*np.clip((z-.43)/.035,0,1)
    ends=np.clip((np.abs(x-.469)-1.089)/.069,0.,1.)
    z-=(.079*ends**2)*np.clip((z-.71)/.095,0,1)
    col=(.834+.18*u*np.clip((.86-z)/.32,0,1)+.512*np.exp(-((y+1.553)/.026)**2-((z-.503)/.037)**2)
         +.697*np.exp(-((z-.825)/.021)**2))[...,None]*g.rgb('24232d')
    col*=1-.219*seam[...,None]
    col*=.817
    col+=np.exp(-((z-.477)/.01)**2-((y+1.552)/.022)**2)[...,None]*[29,26,26]
    col+=np.exp(-((z-.82)/.006)**2)[...,None]*[28,27,19]
    col+=np.exp(-((z-.501)/.009)**2-((y+1.555)/.048)**2)[...,None]*[43,40,35]
    col+=np.exp(-((z-.482)/.012)**2-((y+1.556)/.02)**2)[...,None]*[17,14,13]
    col+=np.exp(-((y+1.548)/.024)**2-((z-.469+.023*np.sin((x+.689)*pi/2.316)**2-.017*u)/.01)**2)[...,None]*[31,30,27]
    strip(np.stack([x+y*0,y,z],-1),col,False)
    # Edge piping follows the actual rounded seat sections through both seams.
    i=np.argmax(z,axis=1)
    curve=np.c_[x,y[np.arange(len(x)),i]-.002,z[np.arange(len(x)),i]-.001,np.full(len(x),.004)]
    silk(curve[1:-1],'3c3841',7,0,7)
    for i,a in ((0,-.734),(-1,1.672)):
        g.face([(x[i,0],v,h) for v,h in zip(y[i,:-1],z[i,:-1])],'1f1e28')
        # Straight tubes with two quarter-circle elbows, sampled by angle
        # to avoid reversing a thin tube at a tight bend.
        theta=np.linspace(0,pi/2,10)
        path=np.array([(a,-1.524,.073),(a,-1.524,.455),
            *((a,-1.419-.105*cos(t),.645+.105*sin(t)) for t in theta),
            *((a,-1.201+.105*sin(t),.645+.105*cos(t)) for t in theta),
            (a,-1.096,.435),(a,-1.096,.001)])
        path[:,1]=np.maximum(-1.524,path[:,1])
        silk(np.c_[path,np.full(len(path),.025)],'573930',14,.436,37,reference=(1.,0.,0.))
        for h in (.435,):
            r((a,-1.53,h),(a,-1.077,h),.023,'392934')
    b(.469,-1.355,.414,2.408,.188,.022,'24222b')
    # Both bent steel side returns join a single low crossbar on the pavement.
    base=np.array([*((-.686-.048*cos(t),-1.524,.073-.048*sin(t)) for t in theta),
                   *((1.624+.048*sin(t),-1.524,.073-.048*cos(t)) for t in theta)])
    base[:,2]=np.maximum(.025,base[:,2])
    base[:,0]=np.clip(base[:,0],-.734,1.672)
    silk(np.c_[base,np.full(len(base),.025)],'372329',12,.197,12)
    for j in range(3):
        # Continuous bowed piping on the seat cushion's front edge.
        t=np.linspace(0,1,38)
        sx=-.689+2.316*(t+j)/3
        sz=.468+.025*np.sin(t*pi)-.029*np.sin((sx+.689)*pi/2.316)**2
        silk(np.c_[sx,-1.566-.018*np.sin(t*pi)**2,sz,np.full(len(t),.0041)],'87828d',8,0,10)
    contact(.469,-1.304,1.68,.581)


def lettering():
    # Preserve the four dog illustrations while relighting the metal sign.
    a=cv.imdecode(g.paints['宠物店招'][0],cv.IMREAD_UNCHANGED)[:,:,[2,1,0,3]].copy()
    g.paint('宠物店灯字',a,True)
    panel(.52,-.396,4.018,6.01,2.14,'宠物店灯字')
    for j in range(4):
        b(-.83,-.389,2.846+j*.062,10.528,.248,.056,'564047')
