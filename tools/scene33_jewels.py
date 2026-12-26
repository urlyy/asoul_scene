"""Scene 33, 枝江饰品. Case sections and jewellery in the shop's own coordinates."""
from math import pi,tau,sin,cos,exp
import cv2 as cv
import numpy as np
from scene33_street_parts import g,b,r,ball,post,line,trans,field,panel,gradient,board,contact,uv
from scene33_records import display_records
from scene33_street_maps import FILM,ROOT,cached

# Local y is depth into the recess. The eight models can be inspected from
# either side of the window and retain their separate origins on each shelf.
def sample(points,n=4):
    """Interpolate a sequence of centre, width, depth and material controls."""
    p=np.asarray(points,float)
    p=np.vstack((2*p[0]-p[1],p,2*p[-1]-p[-2]))
    a,b0,c,d=(p[j:j+len(points)-1,None,:] for j in range(4))
    t=np.linspace(0,1,n,endpoint=False)[None,:,None]
    q=b0+.5*t*(c-a+t*(2*a-5*b0+4*c-d+t*(-a+3*b0-3*c+d)))
    return np.vstack((q.reshape((-1,p.shape[1])),p[-2]))


def strip(points,colors,wrap=True,seal=False):
    rows,cols=points.shape[:2]
    p=points.reshape((-1,3))
    colors=np.broadcast_to(colors,points.shape).reshape((-1,3))
    if g.frame is not None:
        p=p@g.frame[0].T+g.frame[1]
    xyz,tint,_,idx=g.groups.setdefault((g.name,'Paint'),([],[],[],[]))
    first=len(xyz)
    xyz.extend(p)
    tint.extend(colors)
    k=np.arange(rows*cols).reshape(rows,cols)+first
    l=k[:-1] if wrap else k[:-1,:-1]
    m=np.roll(k[:-1],-1,axis=1) if wrap else k[:-1,1:]
    idx.extend(np.stack((l,m,m+cols,l,m+cols,l+cols),axis=-1).ravel())
    if seal:
        for cap in (k[0,::-1],k[-1]):
            idx.extend(np.stack((np.full(cols-2,cap[0]),cap[1:-1],cap[2:]),axis=-1).ravel())


def norm(x):
    return x / np.maximum(1e-9,np.linalg.norm(x,axis=-1,keepdims=True))


def ramp(stops,t):
    w,c=zip(*stops)
    return np.stack([np.interp(t,w,channel) for channel in np.stack([g.rgb(col) for col in c]).T],-1)


def silk(path,col,m=14,metal=0,shine=0,taper=0,reference=(0,-1.,0)):
    """Variable elliptical cross sections with local streaks and a soft key."""
    path=np.asarray(path)
    o=path[:,:3]
    tangent=norm(np.gradient(o,axis=0))
    across=norm(np.cross(tangent,reference))
    front=np.cross(across,tangent)
    if path.shape[1]>5:
        a=path[:,5:6]
        across,front=across*np.cos(a)+front*np.sin(a),front*np.cos(a)-across*np.sin(a)
    k=tau*np.arange(m)[None,:,None]/m
    dx=across[:,None,:]*np.cos(k)
    dy=front[:,None,:]*np.sin(k)
    w=np.maximum(.00025,path[:,None,3:4])
    h=np.maximum(.00025,path[:,None,4:5]) if path.shape[1]>4 else w
    n=norm(dx*h+dy*w)
    t=np.linspace(0,1,len(path))[:,None,None]
    base=g.rgb(col) if isinstance(col,str) else ramp(col,t[:,:,0])
    gloss=np.maximum(0,n @ np.array([-.391,-.746,.539]))[:,:,None]
    diffuse=(n @ np.array([-.21,-.32,.90]))[:,:,None]
    falloff=np.clip((.69+.44*diffuse+.053*np.cos(2*k)),.246,1.21)
    c=base*falloff
    if metal:
        spec=.47+.27*np.cos(4*k+.71)+.193*np.cos(7*k-.32)
        c=c*(1-metal)+metal*(base*(spec+.265*diffuse)+np.array([163,159,149])*gloss**8)
    if shine:
        streak=.83*gloss**8+.37*np.exp(-((np.cos(k+.362))/.14)**2)
        c+=streak*np.array([1.04,.89,1.16])*shine
    if taper:
        c+=taper*np.sin(6*k+.86*np.sin(6*t))*np.array([1,.85,.7])
    strip(o[:,None,:]+dx*w+dy*h,c,seal=True)


def twine(points,radius,col='f1d887',m=8):
    pts=sample(points,3)
    silk(np.column_stack((pts,np.full(len(pts),radius))),col,m,.73)


def leaf(a,b0,c,width,col='daba6a',angle=0,shine=26):
    p=sample((a,b0,c),5)
    t=np.linspace(0,1,len(p))
    w=width*(np.sin(t*pi)**.73)
    silk(np.column_stack((p,w,w*.294,t*.67+angle)),col,8,.48,shine)


def tails():
    g.group('33 橱窗 · 狐狸尾巴')
    # Split ends run in different arcs. Sculpted silhouette under the
    # shorter guard hairs leaves the ivory roots and the red tips visible.
    main=[(-.338,.148,.054,.007,.009),(-.302,.146,.057,.027,.024),
          (-.224,.146,.062,.048,.045),(-.131,.153,.086,.067,.063),
          (-.038,.168,.125,.073,.064),(.046,.182,.145,.071,.056),
          (.117,.187,.136,.061,.046),(.202,.188,.114,.046,.036),
          (.276,.175,.074,.033,.023),(.322,.153,.035,.014,.013),(.345,.134,.003,.001,.001)]
    colors=[(0,'998f9a'),(.22,'c6acb7'),(.46,'ba7a93'),(.61,'e65f76'),(.79,'c13054'),(1,'6d2137')]
    main=np.array(main)
    main[3:8,0]+=.024
    main[3:8,2]+=.012
    silk(sample(main,5),colors,20,0,13,3)
    q=np.array(main[4:])
    q[:,2]+=[.014,.019,.031,.038,.042,.053,.062]
    q[:,0]-=np.linspace(0,.012,len(q))
    q[:,3:5]*=.591
    silk(sample(q),[(0,'e67080'),(.72,'8b2b42'),(1,'af455b')],12,0,14)
    sm=[(-.336,.136,.063,.004,.005),(-.258,.100,.046,.032,.026),(-.163,.098,.051,.044,.037),
        (-.055,.09,.084,.067,.058),(.031,.092,.111,.067,.058),(.103,.103,.084,.053,.047),
        (.175,.107,.052,.035,.027),(.221,.107,.049,.017,.021),(.277,.117,.038,.001,.001)]
    col=[(0,'938b9e'),(.225,'514960'),(.46,'372846'),(.6,'302338'),(.883,'47263b'),(1,'612039')]
    sm=np.array(sm)
    sm[2:6,0]-=.031
    sm[2:6,2]+=.009
    silk(sample(sm,6),col,18,0,16,3)
    upper=[(-.311,.112,.053,.005,.006),(-.209,.087,.054,.03,.03),
           (-.104,.082,.1,.039,.03),(.001,.079,.14,.048,.042),
           (.074,.072,.132,.031,.024),(.122,.071,.108,.019,.015),
           (.171,.073,.101,.008,.005),(.203,.079,.115,.0003,.0003)]
    upper=np.array(upper)
    upper[1:5,0]-=.029
    upper[1:5,2]+=.006
    silk(sample(upper),[(0,'938d9b'),(.37,'46425a'),(.685,'532940'),(1,'e46a81')],14,0,17)
    for j in range(2):
        p=np.array([(-.049,.092,.099,.028,.019),(.012,.076,.098,.046,.036),
           (.086,.066,.074,.037,.025),(.162,.067,.063,.022,.019),(.225,.071,.076,.001,.001)])
        if j:
            p[:,2]-=[.034,.036,.038,.033,.043]
            p[:,0]-=[0,0,0,.032,.078]
            p[:,1]+=.017
            p[:,3:5]*=.711
        silk(sample(p),[(0,'44223d'),(.63,'5b1e35'),(1,'b34d68')],10,0,12)
    # Tapered guard hairs edge the fork between the two red locks.
    for j in range(5):
        q=sample([(.032,.12,.163,.004),(.103,.110,.165-.008*j,.008),
                  (.208,.117,.106-.009*j,.016-.001*j),(.269+.012*j,.139,.082-.011*j,.0003)],5)
        q[:,2]+=.017*np.sin(np.linspace(0,pi,len(q)))
        silk(q,[(0,'b76277'),(.52,'3d1c33'),(1,'b3475c')],12,0,6)
    q=sample([(-.274,.124,.082,.008,.007),(-.197,.119,.106,.022,.014),
              (-.140,.099,.156,.025,.019),(-.059,.11,.182,.015,.012),
              (.024,.127,.189,.001,.001)],7)
    silk(q,[(0,'ada0ab'),(.354,'ead1d4'),(.674,'bf8c99'),(1,'ed607c')],14,0,14)
    for s in (-1,1):
        r((-.25,.147+.038*s,-.003),(-.239,.143+.038*s,.029),.005,'796777')


def ears():
    g.group('33 橱窗 · 狐狸耳朵')
    for s in (-1,1):
        path=sample([(.063,.153,.014,.020,.018),(.082,.154,.041,.048,.032),
                     (.102,.153,.080,.044,.029),(.138,.144,.117,.023,.026),
                     (.165,.133,.145,.009,.011),(.171,.134,.158,.001,.001)])
        path[:,0]*=s
        if s<0:
            path[:,0]+=.008*np.sin(np.linspace(0,pi,len(path)))
            path[:,3]*=1.072
        silk(path,[(0,'7c345c'),(.51,'452039'),(1,'251627')],14,0,9)
        tip=[(.027,.137,.067,.006),(.052,.122,.088,.012),(.121,.113,.128,.009),(.159,.124,.143,.004),(.171,.134,.158,.0002)]
        p=sample(tip)
        p[:,0]*=s
        if s>0:p[:,3]*=1.35
        silk(p,[(0,'928797'),(.242,'c1b9d0'),(.57,'dbd1e2'),(.968,'eee7f0'),(1,'eee5ec')],12,0,27)
        # The lining curves down into the ear rather than cutting across
        # the velvet cup in straight strips.
        if s<0:
            lining=sample([(-.153,.123,.134,.001,.001),(-.121,.115,.093,.016,.006),
                           (-.094,.114,.059,.032,.009),(-.084,.117,.032,.029,.006),
                           (-.079,.123,.013,.013,.002)],6)
            silk(lining,[(0,'342031'),(.49,'57263d'),(.86,'99556b'),(1,'c58a94')],16)
        if s<0:
            # Short red-brown fibres from the pale lining to the outer cup.
            for k in range(7):
                u=.006*k
                q=sample([(-.134+.46*u,.136,.114-u,.001,.001),
                          (-.121+.54*u,.108,.096-u,.009,.003),
                          (-.088+.35*u,.102,.077-u,.006,.001),
                          (-.041-.072*u,.119,.053-u*.72,.0003,.0004)],4)
                silk(q,[(0,'7b455d'),(.42,'ac5060' if k%2 else '973a56'),(.84,'4f253e'),(1,'614058')],8,0,9)
        for j in range(0 if s<0 else 5):
            z=.018+.01*j+.007*sin(5*j)
            p=sample([(.046+.006*j,.127,z+.038,.003),(.079+.009*j,.125,z+.01+.012*sin(j*2),.012-.0019*j),
                      (.112+.007*j,.117+.009*cos(j),z-.007,.0004)])
            p[:,0]*=s
            if s<0:p[:,0]+=.013
            silk(p,[(0,'916177'),(.63,'7d3d5f'),(1,'a86f8e')],9,0,13)
        # Pale wisps extend below the darker velvet edge.
        for j in range(4):
            p=sample([(.104,.120,.047,.002),(.096-.008*j,.114,.021,.011),
                      (.085-.008*j,.12,.0005+.001*j,.0003)])
            p[:,0]*=s
            if s<0:
                p[:,1]-=.011
                p[:,3]*=.675
                p[:,0]+=.011*sin(j*2.4)*np.linspace(0,1,len(p))**2
            silk(p,'b890a0' if s<0 else 'c0a6b7',8,0,10)
    silk(sample([(-.077,.16,.033,.018),(0,.181,.015,.014),(.077,.16,.033,.018)]),'312130',9)



def sceptre():
    g.group('33 橱窗 · 玫瑰剑')
    # Split polished blade below the short quillon.
    silver,gold='eae6e8','ebd185'
    for sign in (-1,1):
        u=sign*.017
        g.face([(0,.131,-.003),(u,.142,.041),(u,.142,.367),(0,.128,.368)],
               ['eedca7','f6f5f4','fff5e2','ded8dc'] if sign<0 else
               ['554032','251723','17131e','3e333b'])
        r((u,.142,.046),(u,.142,.366),.0028,'eac891',7)
    b(0,.152,.191,.027,.014,.354,'574250')
    silk(np.array([(0,.142,z,rr) for z,rr in ((.339,.009),(.352,.018),(.372,.022),
        (.384,.015),(.393,.018),(.399,.014),(.43,.009),(.464,.010),(.496,.0126),(.525,.016),
        (.545,.013),(.564,.009),(.575,.007),(.591,.012),(.594,.014))]),gold,16,1)
    for s in (-1,1):
        leaf((0,.14,.443),(.012*s,.14,.494),(.036*s,.142,.515),.006,'f4ce74')
        silk(sample([(0,.141,.360,.011),(.091*s,.14,.361,.006),(.15*s,.136,.362,.005),
                     (.166*s,.139,.354 if s<0 else .368,.002)]),'e6c489' if s<0 else silver,10,.93)
        leaf((.021*s,.145,.357),(.083*s,.143,.372),(.108*s,.149,.389),.005)
    # A broad flattened gold ribbon crosses the lower third once. On the
    # other side it splits, follows the fuller and meets a spray of leaves.
    ribbon=sample([(.009,.144,.018,.0019,.001,.6),(.035,.116,.059,.002,.001,.4),
        (-.013,.099,.092,.005,.001,.18),(-.022,.102,.105,.005,.0014,.35),
        (.012,.105,.127,.006,.0017,.55),(.046,.121,.146,.006,.0016,.08),
        (.041,.148,.156,.003,.0013,-.23),(.006,.172,.164,.003,.001,-.51),
        (-.048,.169,.187,.003,.001,-.25),(-.063,.133,.216,.005,.002,.21),
        (-.048,.111,.252,.004,.002,.6),(-.03,.117,.294,.002,.001,.3)],4)
    silk(ribbon,'ffe7a0',10,.75,49)
    twine([(.008,.147,.035),(.034,.132,.095),(.044,.118,.131),(.045,.134,.151)],.0016)
    twine([(-.021,.112,.31),(-.057,.113,.244),(-.052,.136,.168),(-.017,.162,.129)],.003)
    for j in range(5):
        u=.219+.012*j
        dx=.019*(-1)**j
        leaf((-.056,.119,u-.02),(-.054+dx,.108,u),(-.052+dx,.12,u+.024),.007,'f5d187',.33*j)
    twine([(0,.135,.34),(.063,.152,.395),(.113,.144,.444),(.127,.151,.51),(.108,.15,.562),(.127,.153,.592)],.0049)
    twine([(.076,.144,.411),(.081,.138,.475),(.095,.147,.53),(.119,.151,.544)],.0035)
    for a,d,e in [((.094,.15,.418),(.124,.148,.445),(.169,.132,.467)),
                  ((.092,.146,.462),(.096,.14,.498),(.074,.134,.518)),
                  ((.11,.149,.538),(.151,.129,.55),(.186,.122,.541)),
                  ((.113,.148,.566),(.124,.136,.582),(.147,.141,.584)),
                  ((-.058,.121,.234),(-.059,.106,.190),(-.034,.109,.172)),
                  ((-.048,.12,.298),(-.068,.117,.273),(-.078,.111,.229))]:
        leaf(a,d,e,.0054)
    for j in range(3):
        t=np.linspace(0,1,29)
        a=2*pi*t+j*.67
        silk(np.c_[.099+.021*np.sin(a),.149+.025*np.cos(a),.371+.072*j+.072*t,
                   .0024-.0013*t],gold,7,.65,24)
    # Two spun pearlescent ribbon loops and a trail behind the cream rose.
    for j in range(3):
        q=sample([(.001,.118,.341,.007,.005,0),(.052,.089,.343,.014,.004,.5),
                  (.085,.081,.366,.021,.005,1.282),(.114,.103,.396,.017,.004,2.068),
                  (.177,.137,.411,.006,.003,2.36),(.174,.137,.414,.001,.001,2.55)])
        if j==1:
            q[:,2]=.717-q[:,2]-(q[:,0]**1.3)*.384
            q[:,0]*=.654
        if j==2:
            q[:,2]-=.127*q[:,0]
            q[:,0]*=.665
            q[:,1]+=.029
        silk(q,'f8f0f5',12,.216,42)
    for j in range(3):
        n=[6,5,4][j]
        rr=[.055,.041,.023][j]
        for k in range(n):
            theta=tau*k/n+.416*j
            a,t=np.meshgrid(np.linspace(-3.95/n,3.95/n,8),np.linspace(.02,1,5))
            w=a+theta+.707*t
            p=rr*(.072+t*(.696+.244*np.cos(a*n*.654)))
            x=-.044+p*np.cos(w)
            z=.288+p*.807*np.sin(w)
            y=.096-.012*j-.039*t+.011*np.cos(a*n*.87)
            c=(.252+.969*t+.269*np.sin(w)+.222*np.cos(a*n*.76))[...,None]*g.rgb('ffdfd0')
            strip(np.stack((x,y,z),-1),c,False)
    # Two smaller ivory sprays branch out from the guard behind the central bloom.
    for side in (-1,1):
        u=.058*side+.016
        z=.351+.012*side
        twine([(0,.138,.354),(.55*u,.111,z-.015),(u,.086,z)],.0042)
        for j in range(7):
            a=tau*j/7+side*.413
            tx,tz=(.018 if side<0 else .034)*cos(a),(.014 if side<0 else .026)*sin(a)
            q=sample([(u,.088,z,.002,.001,a),(u+.47*tx,.078,z+.52*tz,.011,.004,a+.23),
                      (u+.84*tx,.061,z+.86*tz,.013,.005,a+.73),(u+tx,.063,z+tz,.002,.002,a+.91)])
            silk(q,'fff7f2' if j%2 else 'f6e5e6',9,.175,46)
        ball(u,.079,z,.011,.013,.01,'f0d8c1',10,6)
    for k in (-1,1):
        u=sample([(.025,.097,.349,.002,.001),(.067,.067,.358,.012,.005),
                  (.103,.061,.362+.023*k,.009,.003),(.118,.078,.352+.022*k,.005,.002),
                  (.093,.093,.350,.002,.001)])
        silk(u,[(0,'d3ccd7'),(.57,'f8f5f6'),(1,'cbc0c3')],12,.293,48)
    # The small five-petal blossoms catch the high white shelf light.
    for j,(u,v,z,rad) in enumerate(((.033,.056,.337,.021),(.068,.049,.326,.018),
            (.091,.052,.367,.022),(.127,.084,.393,.018),(.019,.077,.376,.015),
            (-.078,.084,.326,.014),(-.023,.067,.246,.014))):
        twine([(0,.14,.358),(.68*u,.107,.357+.54*(z-.358)),(u,v,z)],.0017,'d6c4ae')
        for k in range(5):
            a=k*tau/5+.58*j
            dx,dz=rad*cos(a),rad*sin(a)
            q=sample([(u,v,z,.001,.001,0),(u+.47*dx,v-.004,z+.47*dz,.32*rad,.003,.17),
                (u+.84*dx,v-.008,z+.84*dz,.43*rad,.003,-.17),(u+dx,v-.005,z+dz,.001,.001,.28)],2)
            silk(q,'fffbf8',8,0,36)
        ball(u,v-.004,z,.0035,.004,.0035,'f8d691',8,4)
    ball(-.045,.047,.288,.009,.009,.009,'b69c86',10,5)
    for j in range(5):
        a=j*tau/5
        ball(-.045+.011*cos(a),.047,.288+.010*sin(a),.0036,.004,.0036,'a17754',8,5)


def broom():
    g.group('33 橱窗 · 扫帚')
    # The broom leans out to meet the front lip, clear of the diffuser.
    silk(sample([(-.017,.148,.223,.010),(.068,.137,.291,.007),
                 (.142,.114,.392,.006),(.205,.079,.475,.006),
                 (.261,.028,.548,.006),(.307,-.039,.630,.006),
                 (.320,-.057,.654,.005)],6),
         [(0,'693929'),(.45,'453336'),(.754,'4d2722'),(1,'391d23')],12,0,9)
    knots=[(-.046,.143,.192,.019,.016),(-.065,.139,.174,.027,.022),(-.135,.135,.119,.046,.038),
           (-.191,.124,.053,.035,.033),(-.222,.118,.021,.014,.021),(-.241,.119,.002,.003,.009)]
    core=sample(knots)
    core[:,0]-=np.linspace(0,.023,len(core))**1.01
    core[:,3]*=1.057
    silk(core,[(0,'53262a'),(.55,'653439'),(1,'48282f')],20,0,4,2)
    for k in range(29):
        p=core.copy()
        t=np.linspace(0,1,len(p))
        loose=np.clip((t-.43)/.57,0,1)**1.37
        a=tau*k/29+.23*np.sin(5*t+.716*k)
        p[:,0]-=.633*p[:,3]*np.cos(a)
        p[:,1]+=.912*p[:,4]*np.sin(a)+loose*.026*cos(3.62*k)
        p[:,2]+=.651*p[:,3]*np.cos(a)
        p[:,0]+=loose*(.019+.03*sin(5.7*k))
        p[:,2]+=loose*(.004+.008*cos(7.62*k))
        p[:,2]=np.maximum(-.001,p[:,2])
        p[:,3]=.001+.0049*np.sin(pi*t)**.82+.0018*loose
        p[:,4]=p[:,3]*.87
        p[-1,3:5]=.00034
        silk(p,('653337','603135','71383b','633238')[k%4],7)
    sleeve=np.array(((-.071,.138,.166,.034),(-.066,.139,.171,.035),
                     (-.058,.14,.179,.032),(-.008,.149,.229,.024),(-.003,.15,.234,.023)))
    silk(sleeve,'744735',18,.65)
    for j in range(3):
        x=-.062+j*.023
        w=.029-.003*j
        silk(np.array([(x+u,.151+x*.167,.237+x+u,w+d) for u,d in
                       ((0,.002),(.003,.004),(.008,.004),(.012,.001))]),'a37443',24,.94,39)
        # Reflected strip lights run across the raised brass ribs.
        q=sample([(x-.014,.151+x*.167-.734*w,.237+x+.017,.001),
                  (x-.004,.151+x*.167-.893*w,.237+x+.014,.005),
                  (x+.006,.151+x*.167-.963*w,.237+x+.008,.001)])
        silk(q,'ffebbe',7,.09,16)


def bow():
    g.group('33 橱窗 · 红结发箍')
    # Thin resilient ends of the headband point towards the small metal cradle.
    for s in (-1,1):
        p=sample([(.143,.136,.090,.001),(.146,.137,.151,.005),(.128,.139,.229,.009),
                  (.081,.139,.288,.012),(0,.142,.312,.011)],6)
        p[:,0]*=s
        silk(p,[(0,'170f17'),(.663,'811331' if s<0 else '291523'),(1,'581626')],12,0,5)
        q=sample([(.002,.143,.321,.009,.009),(.028,.139,.336,.019,.014),
                  (.060,.138,.355,.027,.018),(.092,.132,.362,.022,.015),
                  (.126,.129,.387,.0004,.0004)],6)
        q[:,0]*=s
        if s>0:
            q[:,2]+=.087*q[:,0]
            q[:,0]*=.787
            q[2:19,3]+=.007*np.sin(np.linspace(0,pi,17))
        else:
            q[:,2]+=np.linspace(-.005,.003,len(q))
        silk(q,'681e27' if s<0 else '4f1214',18,0,9)
        q[:,1]-=.015
        q[:,2]-=.017*np.sin(np.linspace(0,pi,len(q)))
        q[:,0]*=.895
        q[:,3:5]*=.42
        silk(q,'46121c',10)
        edge=q[4:-1].copy()
        edge[:,2]+=.012*np.sin(np.linspace(0,pi,len(edge)))
        edge[:,3:5]*=.41
        silk(edge,'6f1f2c' if s<0 else '47151e',8)
        r((s*.146,.145,-.002),(s*.143,.141,.112),.0016,'8c8086',6)
    ball(0,.13,.321,.016,.014,.014,'671424',10,6)


def tuft():
    g.group('33 橱窗 · 呆毛')
    p=sample([(-.002,.162,.157,.0003,.0003,-.2),(-.021,.148,.218,.021,.007,-.04),
              (-.02,.138,.276,.027,.014,.11),(.002,.127,.315,.016,.015,.3),
              (.040,.122,.339,.012,.008,.72),(.086,.124,.341,.025,.009,.81),
              (.116,.146,.331,.016,.005,.59),(.145,.155,.314,.0005,.0005,1)],6)
    silk(p,[(0,'cd8e77'),(.32,'fbb888'),(.63,'f7ad79'),(.78,'bf654b'),(1,'8e4b35')],14,0,12)
    q=p[3:-2].copy()
    q[:,1]-=.006
    q[:,0]+=.007*np.sin(np.linspace(0,pi,len(q)))
    q[:,3:5]*=.56
    silk(q,[(0,'f0a873'),(.55,'ffbd8d'),(.88,'ca7358'),(1,'b65e47')],10,0,5)
    post(.001,.163,-.001,.172,.00167,'978787',5)



def fittings():
    for i,(x,model) in enumerate(((.716,ears),(1.380,broom),(2.044,bow),(2.727,tuft),
                                   (.737,tails),(1.385,sceptre))):
        z=1.519 if i<4 else .81
        g.group('33 橱窗 · 台座与铭牌')
        desk=.631 if i==4 else .521
        b(x,.132,z+.004,desk,.228,.008,'2e2a31')
        # Shade the top surface itself, keeping the darker contact under
        # each exhibit. Bevel the perimeter down into the bottom plate.
        w=(.10,.113,.153,.052,.221,.062)[i]
        cx=x+(0,-.168,0,0,-.066,0)[i]
        u,v=np.meshgrid(x+np.linspace(-.5,.5,24)*(desk-.017),np.linspace(.0255,.2385,14))
        shade=1.117-.596*np.exp(-((u-cx)/w)**2-((v-.137)/.058)**2)
        c=g.rgb('41393e')*shade[...,None]
        raised=np.stack([u,v,u*0+z+.0105],-1)
        strip(raised,c,False)
        for edge in (raised[0],raised[-1],raised[:,0],raised[:,-1]):
            rim=edge.copy()
            rim[:,:2]=[x,.132]+(edge[:,:2]-[x,.132])*[1.011,1.038]
            rim[:,2]=z+.007
            strip(np.stack((rim,edge)),g.rgb('423940'),False)
        if i>=4:
            for side in (-1,1):
                b(x+side*.182,.042,z+.011,.101,.029,.003,'5f504a')
                gradient(x+side*.182,.025,z+.011,.097,.005,'c6a573','ffeac3')
                b(x+side*.182,.043,z+.012,.096,.026,.004,'ffefb6')
        # Labels are small, tilted enamel tablets. The caption is offset from
        # the product as on the reference, leaving the blade unobscured.
        u,v=(i%4)/4,(i//4)/2
        a=x+(.056,.041,.033,-.019,.062,.062)[i]
        b(a,-.016,z+.007,.223,.064,.012,'262432')
        g.face([(a+j*.11,-.041+.024*k,z+.011+.057*k) for j,k in ((-1,0),(1,0),(1,1),(-1,1))],
               ['c3cada','b4b8c9','c2c9dc','cfd6ef'],'饰品铭牌',[(u,v+.498),(u+.249,v+.498),(u+.249,v),(u,v)])
        b(a,-.017,z+.067,.221,.008,.007,'272533')
        with trans(x,0,z+.01,height=(1.042,1.032,1.004,.993,.972,.986)[i]):
            model()
            if i==5:
                # The gold, brass and lacquer sit in the shadow of the shelf lip.
                colors=g.groups[g.name,'Paint'][1]
                colors[:]=list(np.asarray(colors)*.866)


def case():
    g.group('33 橱窗 · 暖光分格与镜面镶条')
    for x in (.343,3.194):
        b(x,.179,1.494,.032,.473,1.478,'31313c')
        b(x,-.058,1.494,.013,.012,1.472,'635960')
    # Lacquered rail, rolled steel lip and the return just above it.
    b(1.768,-.038,2.255,2.902,.071,.042,'353e4a')
    gradient(1.768,-.076,2.257,2.901,.036,'54505b','2f3b47')
    gradient(1.768,-.078,2.274,2.901,.006,'434552','76808d')
    for z,h in ((.774,.072),(1.474,.09),(2.217,.048)):
        b(1.768,.168,z,2.872,.465,h,'15131c')
        gradient(1.768,-.067,z,2.875,h-.009,'171723','281f28')
        def chrome(x,z):
            glow=exp(-((x-3.087)/.087)**2)+(.115 if z>1 else .88)*exp(-((x-2.112)/.469)**2)
            return np.array([69,65,74])+glow*np.array([223,228,231])
        if z<2:
            field(1.768,-.069,z+h*.5-.005,2.852,.011,chrome,86,1)
    for high,(floor,top) in enumerate(((.81,1.429),(1.519,2.193))):
        # The top compartment fades to cool grey much sooner than the
        # bottom one. These are profiles down each physical panel.
        tones=([(0,'f8efe7'),(.10,'edd9cc'),(.225,'d9beb5'),(.36,'bba19e'),
                (.51,'9f8b8c'),(.74,'81757c'),(.96,'756c76'),(1,'645d68')] if high else
               [(0,'e7dbd0'),(.077,'f5ede0'),(.17,'f4e6d9'),(.29,'e8d0c6'),
                (.46,'c9b3ad'),(.69,'a59396'),(.9,'877c83'),(1,'6f6770')])
        side=[(0,'b59f9b'),(.11,'a59191'),(.42,'8b7b80'),(.75,'786d76'),(1,'645e69')]
        def wash(x,z):
            f=(top-z)/(top-floor)
            d=min(x-.357,3.183-x)
            bright=ramp(tones,f)*(1-.17*exp(-d/.072))
            bright+=np.array([8,6,4])*exp(-((x-1.123)/1.98)**2-f*22)
            bright+=np.array([22,20,19])*exp(-d/.054-f*15)
            return bright
        field(1.769,.390,(floor+top)*.5,2.822,top-floor,wash,60,30)
        for j in range(7):
            x=1.733+.440*(j-3)
            for dx,k in ((-.009,.821),(.001,1.044)):
                field(x+dx,.387,(floor+top)*.5,.007,top-floor,lambda a,c:wash(a,c)*k,1,15)
        for x in (.364,3.174):
            # Full-depth returns and a small pool of light on the rebate.
            y,t=np.meshgrid(np.linspace(-.055,.390,23),np.linspace(floor,top,26))
            f=(top-t)/(top-floor)
            c=ramp(side,f)
            c*=(1-.167*np.exp(-((y+.055)/.044)**2)-.055*np.exp(-((y-.39)/.03)**2))[...,None]
            c+=np.exp(-((y-.299)/.054)**2-f*10)[...,None]*([31,32,30] if high else [81,79,68])
            strip(np.stack((x+0*y,y,t),-1),c,False)
            b(x,.344,(floor+top)*.5,.006,.009,top-floor,'7c7078')
        b(1.768,.168,top-.003,2.82,.432,.007,'928280')
        gradient(1.768,-.052,top-.006,2.813,.006,'928585','857b7e')
        # Recessed satin reflector. Its last few centimetres darken
        # with the vertical flanks, removing a white wedge at the mitre.
        x,y=np.meshgrid(np.linspace(.363,3.175,80),np.linspace(-.059,.389,18))
        d=np.minimum(x-.363,3.175-x)
        s=np.clip((y+.059)/.448,0,1)
        ceiling=np.array([244,233,224])+.5*np.cos(2*pi*s)[...,None]*np.array([12,8,7])
        dark=np.exp(-np.maximum(0,d)/.116)
        ceiling-=dark[...,None]*np.array([69,77,74])
        ceiling+=np.exp(-((y-.327)/.05)**2)[...,None]*np.array([8,6,2])
        joint=np.abs(((x-1.733+.22)%.44)-.22)
        ceiling-=np.exp(-(joint/.018)**2)[...,None]*np.array([11,10,9])
        strip(np.stack((x,y,0*x+top-.008),-1),ceiling,False)
        if not high:
            b(1.768,.033,top-.012,2.786,.055,.014,'39313b')
            b(1.768,.033,top-.019,2.761,.049,.004,'fff7ed')
            gradient(1.768,.004,top-.018,2.763,.004,'fbe8cb','f3ece0')
    fittings()
    display_records()



def door():
    g.group('33 饰品店 · 蓝灰玻璃与暗红脚垫')
    b(-1.726,.163,1.192,2.736,.198,2.382,'191c29')
    edges=(-3.044,-2.392,-1.737,-1.081,-.412)
    # Moving centre leaves run on the outer track. The two fixed lights
    # sit one frame depth farther back, with a recessed rubber gasket.
    for i,(a,d) in enumerate(zip(edges,edges[1:])):
        y=.018 if i in (0,3) else -.047
        def reflection(x,z):
            c=np.array([32,39,59.])
            c+=np.array([14,19,12])*exp(-((z-.63)/.86)**2)
            c+=np.array([7,8,11])*exp(-((x-.29*z+1.391)/.344)**2)
            c+=np.array([16,17,20])*exp(-((x+3.031)/.212)**2)
            c+=np.array([8,14,18])*exp(-((x+1.81)/.634)**2-((z-.305)/.342)**2)
            # Low horizon and an opposite roof reflected across the upper pane.
            top=1.616-.475*(x+.722)
            c+=np.array([3,4,6])*exp(-((z-.882)/.021)**2)
            c-=np.array([4,5,7])*min(1,max(0,(top-z)*37))*min(1,max(0,(-x-.648)*42))
            c+=np.array([11,13,16])*exp(-((x+.438)/.202)**2)
            c+=np.array([5,5,7])*exp(-((x+.62)/.024)**2)
            return c*(1-.22*exp(-(1.826-z)/.05))
        field((a+d)*.5,y,.951,d-a-.049,1.739,reflection,21,46)
        for u in (a+.035,d-.035):
            b(u,y-.006,.952,.013,.026,1.708,'222738')
    for a,d in ((-3.044,-2.392),(-2.392,-1.081),(-1.081,-.412)):
        def transom(x,z):
            glow=exp(-((z-2.123)/.062)**2-((x+1.254)/.815)**2)
            return g.rgb('222a40')+np.array([13,15,19])*glow+[3,3,4]
        field((a+d)*.5,.024,2.096,d-a-.052,.364,transom,11,10)
    for x in edges:
        center=x==edges[2]
        b(x,-.025,.943 if center else 1.172,.073,.162,1.834 if center else 2.344,'171c29')
        gradient(x-.031,-.109,.951,.006,1.694,'282e3c','1d2435')
    for z in (.056,1.864,2.32):
        b(-1.728,-.033,z,2.705,.146,.102,'181d28')
    gradient(-1.728,-.111,.108,2.692,.018,'373846','666465')
    b(-1.773,-.118,.946,.04,.041,.215,'141b24')
    # Blackened metal lever, with narrow cold highlights on its turned lip.
    for z in (.866,1.026):
        r((-1.773,-.125,z),(-1.773,-.168,z),.012,'1d2836',10)
    silk(np.array([(-1.773,-.166,z,w) for z,w in ((.85,.009),(.853,.013),(.866,.013),
        (.88,.011),(1.012,.011),(1.029,.014),(1.042,.014),(1.045,.009))]),'27374b',16,.21,15)
    panel(-1.406,-.055,1.397,.563,.771,'店门蓝贴','edf3fd')
    b(-1.695,-.9075,.012,2.71,1.685,.024,'22212a')
    b(-1.695,-.907,.024,2.702,1.669,.008,'423d40')
    for y in (-1.735,-.074):
        b(-1.695,y,.028,2.675,.012,.006,'827669')
    for x in (-3.034,-.356):
        b(x,-.907,.028,.013,1.632,.006,'968879')
    g.face([(-2.978,-1.695,.032),(-.412,-1.695,.032),(-.412,-.129,.032),(-2.978,-.129,.032)],
           ['fddac3','f3e4d9','c9b7ac','fff6dd'],'暗红织毯',uv)
    contact(-1.695,-.898,1.738,1.498,depth=.21)


def stand():
    g.group('33 饰品店 · 轮播立牌')
    x,y,z=-.008,-.198,.531
    w,h=.704,.929
    def outline(width,height,corner):
        return [(x+s*width*.5-s*dx*corner,z+t*height*.5-t*dz*corner)
                for s,t,dx,dz in ((-1,-1,1,0),(1,-1,1,0),(1,-1,0,1),(1,1,0,1),
                                  (1,1,1,0),(-1,1,1,0),(-1,1,0,1),(-1,-1,0,1))]
    layers=[(outline(w+.052,h+.055,.016),.093,'171824'),
            (outline(w+.052,h+.055,.016),.012,'0e111b'),
            (outline(w+.046,h+.049,.016),.001,'1d1a26'),
            (outline(w+.015,h+.017,.016),.001,'0b0c16'),
            (outline(w,h,.014),.004,'38303c')]
    for (p,a,c),(q,d,e) in zip(layers,layers[1:]):
        for i in range(8):
            g.face([(v[0],y+j,v[1]) for v,j in ((p[i-1],a),(p[i],a),(q[i],d),(q[i-1],d))],[c,c,e,e])
    p=layers[0][0]
    g.face([(u,y+.093,v) for u,v in p],'22202b')
    p=layers[-1][0]
    g.group('33 Boutique slide')
    g.face([(u,y+.004,v) for u,v in p],'ffffff','海报粉贝',[(.5+(u-x)/w,.5-(v-z)/h) for u,v in p])
    g.group('33 饰品店 · 轮播立牌')
    for j in (-1,1):
        b(x+j*.338,y+.052,1.021,.081,.071,.041,'181521')
        line([(x+j*.324,y+.048,.057),(x+j*.273,y+.054,.014),(x+j*.267,y+.13,.014)],.013,'211c28')
    line([(x-.289,y+.048,1.013),(x-.254,y+.045,1.058),(x-.239,y+.044,1.062),
          (x+.234,y+.044,1.062),(x+.253,y+.045,1.058),(x+.287,y+.048,1.013)],.009,'14141c',10)
    r((x-.178,y+.038,1.067),(x+.177,y+.038,1.067),.003,'7f796c',7)
    b(x,y+.081,.008,.683,.157,.016,'211e29')
    contact(x,y,.576,.184,depth=.49)


def lighting():
    g.group('33 饰品店 · 磨砂壁灯与手写便签')
    # The unobstructed paper is visible between the sliding door and the case.
    film=cv.VideoCapture(str(FILM))
    film.set(cv.CAP_PROP_POS_FRAMES,round(43.55*30))
    ok,frame=film.read()
    film.release()
    if not ok: raise RuntimeError('饰品店便签')
    g.paint('橱窗便签',frame[60:236,794:1089,::-1].copy())
    panel(.003,-.012,1.491,.655,.391,'橱窗便签')
    def glow(a,h):
        d=1.904-h+(.07 if a>3 else .05)
        s=min(abs(x-a) for x in (-3.225,0,3.43))
        m=1-.072*exp(-s/.009)*min(1,max(0,(d-.047)*17))
        radius=.074+.811*max(0,d)
        cone=exp(-(s/radius)**2.5)*exp(-abs(d)*4.01)*min(1,max(0,1+20*d))
        base=np.array([44.,54.,69.])
        base+=np.array([32.,12.,14.])*exp(-((h-2.588)/.361)**2)
        base+=(np.array([259,235,206])*cone+np.array([117,113,101])*exp(-(s/.101)**2-((d-.066)/.116)**2))*m
        base+=np.array([59,45,36])*exp(-(s/.387)**2-((d-.48)/.742)**2)
        base+=np.array([72,60,51])*exp(-((a-3.22)/.62)**2-((h-.871)/.948)**2)
        base+=np.array([42,24,14])*exp(-((h-2.578)/.181)**2)
        return base
    for a,d,lo,hi in ((-3.65,-3.079,0,2.606),(-3.079,-.377,2.361,2.606),(-.377,.333,0,2.606),
                      (.333,3.201,2.226,2.606),(3.201,3.65,0,2.606)):
        mid,span=(a+d)/2,d-a
        b(mid,.193,(hi+lo)*.5,span,.381,hi-lo,'293841')
        field(mid,-.005,(hi+lo)*.5,span,hi-lo,glow,35,97 if lo==0 else 6)
    for x in (-3.225,0,3.43):
        z0=1.907+(.07 if x>3 else .05)
        # A curved wall-mounted downlight. The diffuser is recessed into
        # the hood and the warm return continues into the illuminated wall.
        arc=np.linspace(-pi/2,pi/2,41)[None,:]
        v=np.linspace(0,1,30)[:,None]
        rad=.115-.023*np.clip((v-.858)/.142,0,1)**2
        X=x+rad*np.sin(arc)
        Y=.003-.844*rad*np.cos(arc)
        Z=z0-.023+.254*v+.025*(1-v)**4*np.cos(arc)**2
        shade=g.rgb('3e485d')*(.746+.216*v+.097*np.cos(arc-.87)**7)[...,None]
        shade+=np.array([23,27,31])*np.exp(-((v-.93)/.037)**2)[...,None]
        lip=np.exp(-(v/.237)**2-np.abs(np.sin(arc)/.872)**2.6)
        shade+=np.array([189,176,156])*lip[...,None]
        strip(np.stack([X,Y,Z],-1),shade,False)
        for i in range(len(arc[0])-1):
            g.face([(x,.003,Z[-1,20]),(X[-1,i],Y[-1,i],Z[-1,i]),
                    (X[-1,i+1],Y[-1,i+1],Z[-1,i+1])],'475062')
        k=np.linspace(.004,1,10)[:,None]
        led=np.stack([x+k*(X[:1]-x),.003+k*(Y[:1]-.003),z0+.012+k*(Z[:1]-z0-.012)],-1)
        edge=shade[:1]+np.array([28,28,32])
        strip(led,np.array([255,250,238])*(1-k**3)[...,None]+edge*(k**3)[...,None],False)
    b(1.771,.131,.377,2.884,.275,.754,'584e53')
    def basecoat(x,h):
        d=.75-h
        t=1-exp(-((x-1.049)/.995)**4-(d/.421)**2)
        return np.array([42.,58.,67.])+np.array([70,48,35])*t+np.array([15,11,8])*d
    field(1.771,-.009,.485,2.858,.521,basecoat,39,18)
    gradient(1.771,-.014,.341,2.849,.02,'94806b','1c1a24')
    gradient(1.771,-.017,.329,2.849,.009,'c4b392','f5ddbf')
    for j in range(4):
        z=.036+.057*j
        b(1.595,-.032,z,3.94,.078,.055,'212331')
        gradient(1.595,-.074,z,3.934,.046,'575464','928d96')
        gradient(1.595,-.075,z+.019,3.933,.008,'c3bcbf','aaa4b2')


def marquee():
    g.group('33 饰品店 · 粉色店招及十四格檐灯')
    b(0,.121,3.355,7.294,.349,1.551,'302832')
    def upperlit(x,z):
        c=exp(-max(0,z-2.73)*6.81)
        return [43+63*c,35+26*c,45+18*c]
    field(0,-.058,3.405,7.286,1.441,upperlit,8,16)
    b(0,-.184,2.691,7.31,.635,.103,'271f27')
    gradient(0,-.508,2.712,7.294,.062,'6b4439','32212a')
    for j in range(14):
        x=(j-6.5)*.476
        b(x,-.291,2.649,.422,.465,.051,'553329')
        # Each fixture has one sloping opal lens with a narrow recessed return.
        for depth,height,width,c in ((-.527,2.622,.191,'ffd7ae'),(-.299,2.588,.183,'ffe4cc')):
            b(x,depth,height+.009,2*width,.006,.016,c)
        g.face([(x+a*w,d,h) for a,w,d,h in [(-1,.19,-.527,2.622),(1,.19,-.527,2.622),
                (1,.183,-.299,2.588),(-1,.183,-.299,2.588)]],'fff7e7')
        for a in (-1,1):
            g.face([(x+a*.19,-.527,2.622),(x+a*.183,-.299,2.588),
                    (x+a*.183,-.299,2.63),(x+a*.19,-.527,2.63)],'cc8153')
    board(-.012,-.414,3.4,3.803,1.137,'首饰彩牌',.093,.355)
    b(-.012,-.454,2.829,3.807,.024,.012,'ffedd0')
    for x in (-1.197,-.407,.383,1.173):
        post(x,-.211,4.038,.166,.027,'212331')
        r((x,-.211,4.204),(x*1.037,-.483,4.245),.021,'383a47')
        r((x*1.037,-.483,4.245),(x*1.037,-.447,4.146),.053,'424450',12,1.113)


def bollards():
    g.group('33 饰品店 · 双侧脚灯')
    for x in (-2.77,2.44):
        with trans(0,0,0,height=.882):
            bollard(x)


def bollard(x):
    y=-1.958 if x<0 else -2.32
    b(x,y,.37,.165,.157,.679,'10171f')
    for z,w,h in ((.037,.208,.074),(.09,.189,.039),(.685,.189,.047),(.727,.212,.031)):
        b(x,y,z,w,w,h,'131b21')
    for i in range(4):
        with trans(x,y,0,i*pi/2):
            g.face([(-.108,-.108,.741),(.108,-.108,.741),(.087,-.087,.774),(-.087,-.087,.774)],
                   ['1e262c','19262c','253137','222c30'])
    b(x,y,.774,.174,.174,.007,'252d32')
    def spot(u,h):
        q=abs(x-u)
        d=max(0,q-.021)
        e=max(0,h-.591)
        k=max(0,.191+(u-x)*1.757-h)
        return np.array([14.,22.,27.])+np.array([17,84,67])*exp(-(d/.032)**1.56-(e/.076)**2-(k/.073)**2)
    field(x,y-.082,.393,.163,.552,spot,14,39)
    for w,ew,d,c in ((.023,.004,.084,'81f1d0'),(.019,0,.086,'c0ffed')):
        g.face([(x-w,y-d,.159-ew),(x+w,y-d,.211-ew),(x+w,y-d,.599+ew),(x-w,y-d,.599+ew)],c)
    for s in (-1,1):
        with trans(x,y,0,s*pi/2):
            b(0,-.083,.563,.111,.011,.139,'28323e')
            b(0,-.09,.563,.101,.006,.124,'0c1722')
            gradient(0,-.095,.563,.086,.112,'0e324a','3274a5')
            for j in (-1,1):
                b(.048*j,-.097,.563,.003,.005,.121,'48545c')
                b(0,-.098,.563+j*.06,.101,.005,.004,'424955')
            for radius,color,depth in ((.023,'0e2c42',-.096),(.016,'184f6b',-.1)):
                r((0,depth,.566),(0,depth-.005,.566),radius,color,18)
            for a in (-1,1):
                r((0,-.107,.546),(.019*a,-.107,.561),.003,'72d3ca',7)
                ball(.011*a,-.108,.571,.005,.002,.004,'88cadf',8,6)
            for u,z,v,h in ((-.056,.661,-.056,.372),(-.056,.372,.029,.293),(.029,.293,.029,.132)):
                r((u,-.0835,z),(v,-.0835,h),.0035,'83cbd1',8)
    contact(x,y,.246,.211,depth=.46)




def kiosk():
    g.group('33 饰品店 · 门侧灯箱')
    cached('灯箱提示',ROOT/'.work/record/indicator.png')
    x,y=-4.063,-1.41
    b(x+.644,y,1.019,.126,.134,2.037,'171c28')
    b(x,y,2.019,1.41,.122,.071,'161820')
    for a in (-.399,.36):
        post(x+a,y,1.894,.116,.015,'393947')
    board(x,y-.07,1.122,.949,1.551,'入口竖牌',.038,.142)
    b(x+.713,y-.028,1.577,.148,.072,.311,'15171c')
    panel(x+.713,y-.072,1.577,.109,.274,'灯箱提示')
    contact(x+.644,y,.26,.239,depth=.49)


def build():
    g.group('33 饰品店 · 店墙')
    b(0,.726,2.115,7.3,.628,4.23,'283240')
    door()
    lighting()
    case()
    stand()
    marquee()
    bollards()
    kiosk()
