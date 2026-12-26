"""33: shelter profiles, illuminated signs, seating and vending machine. Z up."""
from math import sin, cos, pi
import numpy as np
import scene31_mesh as g
from scene31_mesh import face, rod, box, ball, group, rgb
from scene33_art import UV


def panel(x,y,z,w,h,key,color='ffffff',back=False):
    a,b=x-w/2,x+w/2
    low,high=z-h/2,z+h/2
    if back:
        a,b=b,a
    face([(a,y,low),(b,y,low),(b,y,high),(a,y,high)],color,key,UV)


def skin(a,b,y0,y1,color):
    face([(a[0],y0,a[1]),(b[0],y0,b[1]),(b[0],y1,b[1]),(a[0],y1,a[1])],color)


def section(a,b,y0,y1,col, top=None):
    # a,b describe the bottom and top at the ends of a single extruded span.
    x,z,t=a
    X,Z,T=b
    c=rgb(col)
    skin((x,z),(X,Z),y0,y1,c*.66)
    skin((x,t),(X,T),y0,y1,rgb(top) if top else c*1.22)
    for y,k in ((y0,1),(y1,.84)):
        face([(x,y,z),(X,y,Z),(X,y,T),(x,y,t)],[c*k*.92]*2+[c*k*1.08]*2)


def end_sign(x,y,z,w,h,r,depth,upper):
    """Both faces of each sign sit inside the same radiused moulding."""
    def ring(d,inset):
        a,b=w/2-r,h/2-r
        rad=r-inset
        return [(x+d,y+sy*a+rad*cos(t),z+sz*b+rad*sin(t))
                for i,(sy,sz) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1)))
                for t in [(i+j/8)*pi/2 for j in range(9)]]
    seam=ring(0,0)
    for s in (-1,1):
        old=seam
        for d,inset,tint in [(depth-.014,0,'47414a'),(depth,.013,'63606c'),
                             (depth,.029,'1a1822'),(depth-.009,.033,'37343e')]:
            new=ring(s*d,inset)
            for j in range(len(new)):
                face([old[j-1],old[j],new[j],new[j-1]],tint)
            old=new
        # Lower blade only carries the Chinese line on dark enamel.
        uv=[]
        for _,u,v in old:
            U,V=s*(u-y)/(w-.066),(v-z)/(h-.066)
            uv.append((.5+U,.5-V) if upper else (.5+.68*U,.39-.64*V))
        face(old,'e8e4ef' if upper else 'c2c4dd','Flag' if upper else 'Destination',uv)


def column(x,y,h,w,d):
    # Square section, eased corners and a dark boot with a narrow shoulder.
    prev=None
    for z,pad,col in [(.002,.009,'201d28'),(.239,.009,'272431'),(.251,.002,'373441'),
                      (.254,0,'4d4953'),(h-.046,0,'69616a'),(h,.012,'443f49')]:
        a,b=w/2+pad,d/2+pad
        c=.009
        ring=[(x+u,y+v,z) for u,v in ((-a+c,-b),(a-c,-b),(a,-b+c),(a,b-c),
                                       (a-c,b),(-a+c,b),(-a,b-c),(-a,-b+c))]
        if prev:
            for i,k in enumerate((.83,.9,1.12,1.08,1.07,.95,.84,.77)):
                face([prev[i-1],prev[i],ring[i],ring[i-1]],[pc*k]*2+[rgb(col)*k]*2)
        else:
            face(ring,'1f1d25')
        prev,pc=ring,rgb(col)
    face(prev,pc)


def dome(x,y,h):
    # The mounting flange is under the return, with the tinted hemisphere
    # hanging clear of the ceiling battens.
    rod((x,y,h-.068),(x,y,h-.009),.139,'565058',28,.93)
    rod((x,y,h-.077),(x,y,h-.063),.135,'24212b',28)
    ball(x,y,h-.074,.123,.123,.119,'20212c',24,14)
    rod((x,y-.075,h-.124),(x,y-.107,h-.141),.042,'10121a',20)
    ball(x-.014,y-.111,h-.136,.012,.005,.008,'828797',9,6)


def canopy():
    group('33 Canopy')
    # Section steps down near the centre. Smooth curved joints at each end.
    path=[(-7.37,3.323,3.58),(-1.96,3.323,3.58)]
    for j in range(1,25):
        u=j/24
        t=.5-.5*cos(u*pi)
        path.append((-1.96+u*.75,3.323-.325*t,3.58))
    path.extend([(1.15,2.998,3.58),(1.33,2.998,3.58)])
    for j in range(1,25):
        u=j/24
        path.append((1.33+.81*u,2.998,3.58-.32*(.5-.5*cos(pi*u))))
    path.append((7.48,2.998,3.26))
    for a,b in zip(path,path[1:]):
        x,l,h=a
        u,L,H=b
        section(a,b,-1.39,1.14,'45434b','aea69a')
        section((x,l+.09,h-.059),(u,L+.09,H-.059),-1.413,-1.386,'26222c')
        section((x,h-.045,h+.009),(u,H-.045,H+.009),-1.43,1.16,'918a86','bdb5a4')
        section((x,l+.04,l+.072),(u,L+.04,L+.072),-1.433,-1.386,'736d79')
        if u<=-1.21 or x>=1.33:
            face([(x,-1.417,l+.12),(u,-1.417,L+.12),(u,-1.417,H-.072),(x,-1.417,h-.072)],
                 'f5f3fa','候车亭深灰饰面',[(x/8,.98),(u/8,.98),(u/8,.01),(x/8,.01)])
        for y in (-1.19,-1.02,-.87,-.7,-.51,-.3,-.08,.15,.39,.65,.9):
            section((x,l-.045,l+.013),(u,L-.045,L+.013),y,y+.035,'23242b')
    skin((7.48,2.998),(7.48,3.26),-1.39,1.14,'665e5e')
    for y in (-.89,.3):
        for x,l,z in [(-4.64,4.53,3.257),(3.76,4.9,2.935)]:
            box(x,y,z+.025,l,.07,.09,'787781')
            box(x,y,z-.026,l-.12,.052,.022,'bbd4da')
    box(-.05,-1.43,3.28,2.756,.047,.48,'211f28')
    panel(-.05,-1.459,3.28,2.746,.47,'Destination')
    # The screen header is set back under the shallower overhang.
    box(3.206,.778,2.883,5.242,.342,.247,'45414d')
    box(-4.134,.786,3.155,5.414,.351,.345,'423f49')
    box(-1.001,.778,2.992,.839,.345,.063,'403c47')
    # Left return is continuous with the top. Construct a constant-width
    # curved rim and a separate recessed sidewall behind the advert.
    cross=[((-8.71,0),(-9.16,0)),((-7.942,2.91),(-8.18,3.005))]
    for j in range(1,21):
        a=1.25*(1-j/20)
        cross.append(((-7.37-.603*sin(a),2.72+.603*cos(a)),
                      (-7.37-.86*sin(a),2.72+.86*cos(a))))
    for k,((a,b),(c,d)) in enumerate(zip(cross,cross[1:])):
        skin(a,c,-1.39,1.13,'393641')
        skin(b,d,-1.39,1.13,'989394')
        for y in (-1.39,1.13):
            pts=[(x,y,z) for x,z in (a,c,d,b)]
            face(pts,'514d54')
            if y<0:
                def at(s,t):
                    return tuple(np.array(s)*.85+np.array(t)*.15)
                run=0 if not k else 2.9+.05*(k-1)
                end=2.9+.05*k
                face([(x,y-.009,z) for x,z in (at(a,b),at(c,d),at(d,c),at(b,a))],
                     'ededf8','候车亭深灰饰面',[(run/3.5,1),(end/3.5,1),(end/3.5,0),(run/3.5,0)])
    # White folded inlay on the sloping black cheek. Each leg has its
    # own mitre so the stripe stays flush along the entire inset.
    edges=[]
    for u,v in ((.78,.0),(.10,.023),(.895,.159),(.10,.488),(.895,.677),(.10,.906)):
        inner,outer=(np.array(a)*(1-v)+np.array(b)*v for a,b in zip(*cross[:2]))
        edges.append([((1-t)*inner+t*outer).tolist() for t in (.15+.7*u-.034,.15+.7*u+.034)])
    for a,b in zip(edges,edges[1:]):
        face([(x,-1.406,z) for x,z in (a[0],a[1],b[1],b[0])],'d7d9e4')
    for y in [.68,1.138]:
        face([(-8.72,y,0),(-5.65,y,0),(-5.65,y,3.305),(-7.40,y,3.317),(-7.95,y,2.929)],
             ['4c4752','34313a','2b2934','36333e','44404a'])
    skin((-5.65,0),(-5.65,3.02),.68,1.138,'39353f')
    def side(u,z,reveal=0.):
        # The black glass is on the splayed wall connecting the front
        # return to the back, facing the left end of the bench.
        return (-8.71+.768*z/2.91+.46*(u+1.39)-reveal,u,z)
    def inset(scale,reveal):
        pts=[]
        for i,(u,v) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            for j in range(6):
                a=(i+j/5)*pi/2
                z=.716*v+.133*sin(a)
                pts.append(side(-.336+(.54*u+.122*cos(a))*scale,1.278+z*scale,reveal))
        return pts
    frame=inset(1.051,0)
    inner=inset(1,.042)
    # Tessellate up to the rounded opening to leave a true reveal.
    outline=[side(.68,3.317),side(-1.39,3.317),side(-1.39,0),side(.68,0)]
    for k in range(len(frame)):
        a,b=frame[k-1],frame[k]
        face([a,b,inner[k],inner[k-1]],'958e92' if min(a[2],b[2])<.55 else '4c4b55')
        if k%6==0:
            face([a,b,outline[k//6],outline[k//6-1]],'433f47')
        else:
            face([a,b,outline[k//6]],'433f47')
    face(inner,['111219' if z>1 else '181822' for x,y,z in inner])
    column(6.47,-.91,3.006,.171,.192)
    column(6.394,.85,3.006,.298,.313)
    column(-5.768,.494,3.026,.174,.184)
    # Both signs are visible at 221.5 s. Only the small suspended one
    # is in view in the tighter shot under the overhang at 188.5 s.
    end_sign(6.438,-.10,3.482,1.83,.509,.153,.10,True)
    end_sign(6.438,-.07,2.719,1.259,.28,.061,.065,False)
    for y in (-.536,.396):
        box(6.438,y,2.924,.075,.05,.156,'272431')
    dome(-6.43,-.64,3.323)
    dome(6.14,-.776,2.998)


def displays():
    for s in (-1,1):
        x=s*3.866
        group('33 Display case')
        box(x,.82,1.8,3.87,.25,1.69,'38353c')
        box(x,.678,1.797,3.79,.06,1.635,'16151e')
        panel(x,.643,1.797,3.71,1.515,'Trio','f8f9ff')
        # Separate rear frame, bolts, insulated back and cable chases.
        box(x,.958,1.79,3.65,.034,1.5,'4a4650')
        for i in (-1,1):
            for j in (-1,1):
                rod((x+i*1.76,.97,1.79+j*.68),(x+i*1.76,.989,1.79+j*.68),.014,'b9b2ad')
        for i in range(9):
            box(x-1.18, .98,1.4+.027*i,.81,.018,.011,'282632')
        box(x,.77,2.70,3.884,.28,.23,'3a363e')
        if s<0:
            box(x,.77,2.918,3.86,.22,.215,'39363c')
            box(1.296*s,.72,2.91,1.39,.286,.245,'45414a')
        box(x,.622,2.70,3.72,.023,.149,'1b1820')
        for z in (2.58,2.832):
            box(x,.613,z,3.85,.078,.035,'697783')
            box(x,.571,z,3.83,.01,.018,'bbdfec')
        for xx,h in [(s*5.751,2.88),(s*2.006,2.86)]:
            box(xx,.823,h/2+.031,.098,.272,h-.062,'443f47')
            box(xx,.823,.1115,.118,.296,.225,'28252f')
        # U-shaped frame. The window directly under each portrait is open.
        x=1.296*s
        box(x,.72,.1685,1.4,.32,.339,'524d53')
        for i in (-1,1):
            box(x+i*.586,.72,.6005,.222,.318,.535,'4e4950')
            for j in range(12):
                a,b=j*pi/24,(j+1)*pi/24
                def pt(t):
                    return x+i*(.215+.26*sin(t)),.598-.26*cos(t)
                p,q=pt(a),pt(b)
                skin(p,q,.561,.879,'69636a')
                for y in (.56,.88):
                    face([(p[0],y,p[1]),(q[0],y,q[1]),(x+i*.475,y,.338)],'514c53')
        h=2.761 if s>0 else 2.79
        box(x,.72,(.863+h)/2,1.4,.32,h-.863,'4c474e')
        box(x,.531,1.774,1.012,.06,1.698,'1c1921')
        box(x,.491,1.774,.894,.033,1.585,'13131a')
        group('33 Carousel')
        panel(x,.47,1.774,.839,1.493,'Bella')
        folded_seat(s*3.77)


def folded_seat(x):
    """A continuous pressed panel with two broad, splayed ends."""
    group('33 Seat')
    # Sweep the entire cross section through the bend. No separate legs
    # or overlapping strip meshes. Distances are in metres.
    profile=[]
    for side in (-1,1):
        arc=[]
        for a in np.linspace(.94,0.,13):
            arc.append((side*(.899+.078*sin(a)),.32+.078*cos(a),side*sin(a),cos(a)))
        profile+=arc if side<0 else arc[::-1]
    # Slice the sloping sections off horizontally at pavement level.
    def vertex(k,y,d):
        if k in (-1,len(profile)):
            side=-1 if k<0 else 1
            return x+side*(.899+(.078+d)/sin(.94)+.3207*cos(.94)/sin(.94)),y,-.0007
        u,v,n,m=profile[k]
        return x+u+d*n,y,v+d*m
    # Light stripe down the middle of the bent sheet, and a second
    # continuous inlay wrapped into each narrow fascia.
    section=[(-.36,-.04,'4e4c58'),(-.365,-.035,'353343'),(-.365,-.014,'a1a3b7'),
             (-.365,.013,'393844'),(-.365,.034,'888897'),(-.358,.04,'514f5a'),
             (-.145,.04,'bcbecb'),(-.105,.04,'575560'),(.108,.04,'878595'),
             (.115,.034,'393844'),(.115,.013,'a1a3b7'),(.115,-.014,'363441'),
             (.115,-.035,'494853'),(.11,-.04,'373540')]
    for k in range(-1,len(profile)):
        for j,(y,d,c) in enumerate(section):
            Y,D,_=section[(j+1)%len(section)]
            def shade(i):
                return rgb(c)*(.94+.14*(profile[min(len(profile)-1,max(0,i))][3]-.6))
            face([vertex(k,y,d),vertex(k,Y,D),vertex(k+1,Y,D),vertex(k+1,y,d)],
                 [shade(k)]*2+[shade(k+1)]*2)
    for k in (-1,len(profile)):
        face([vertex(k,y,d) for y,d,c in section],'28262e')


def vending():
    group('33 Vending')
    x=-6.683
    for dx in (-.42,.42):
        for dy in (-.171,.543):
            box(x+dx,dy,.026,.102,.103,.052,'201e2b')
    box(x,.185,1.049,1.085,.883,2.078,'615a61')
    box(x,-.26,1.05,1.048,.032,2.061,'858598')
    box(x-.109,-.29,1.285,.775,.034,1.465,'242333')
    # Red collection bay, a black square flap recessed behind the bezel
    # and the two yellow hand symbols seen through the opening.
    u=x-.109
    box(u,-.305,.282,.759,.05,.484,'943524')
    box(u,-.342,.293,.443,.03,.246,'4c2522')
    box(u,-.361,.295,.406,.012,.213,'17151b')
    box(u,-.352,.453,.364,.013,.043,'af6550')
    for dx in (-.086,.086):
        a=u+dx
        face([(a+b,-.372,.295+c) for b,c in
              ((-.013,-.034),(.015,-.034),(.031,.002),(.024,.016),
               (-.019,.016),(-.039,.003))],'bba54f')
        for j in range(4):
            box(a-.018+j*.012,-.372,.314,.008,.006,.025-.006*abs(1-j),'d1be73')
    box(x+.392,-.29,1.285,.186,.037,1.46,'858399')
    box(x+.396,-.314,1.809,.151,.022,.233,'232536')
    box(x+.396,-.33,1.849,.111,.011,.043,'8aabbb')
    box(x+.396,-.325,1.226,.149,.042,.871,'895132')
    for j,c in enumerate(('bba68c','a57349','c1ada4','86764a','7b576e')):
        box(x+.396,-.352,.976+.104*j,.12,.016,.083,c)
    box(x+.396,-.352,.854,.114,.017,.067,'291e24')
    rod((x+.389,-.353,1.54),(x+.389,-.369,1.54),.043,'232433',16)
    box(x+.397,-.315,.183,.127,.033,.111,'241922')
    box(x+.397,-.318,.293,.084,.017,.037,'747588')
    panel(x-.109,-.322,2.004,.384,.092,'Drinks')
    # Recessed payment block, coin return, product flap and two hinges.
    for dx in (-.192,.152):
        rod((u+dx,-.36,.402),(u+dx+.04,-.36,.402),.009,'796963',10)
    box(u,-.365,.184,.422,.021,.012,'372c32')
    for j in range(3):
        box(x+.396,-.354,1.471-.039*j,.096,.028,.013,'393741')
    rod((x+.389,-.363,1.54),(x+.389,-.379,1.54),.032,'9392a4',18)
    box(x+.389,-.381,1.54,.009,.005,.048,'272936')
    # Six tightly spaced shelves, flush smooth sides. Keep the cans
    # behind the sales buttons.
    hues=['3f7249','5e543f','854a37','484899','54639f','413878','637c88',
          '81716a','915745','89426a','785585','724996','549453','6b7d91','7386ac',
          '636f9e','68789d','8594ae']
    for i in range(6):
        z=.565+i*.233
        box(x-.109,-.339,z,.762,.114,.04,'797789')
        for j in range(9):
            X=x-.44+j*.082
            c=hues[i*3+j//3]
            r=.0295
            rod((X,-.346,z+.019),(X,-.346,z+.174),r,c,12)
            rod((X,-.346,z+.066),(X,-.346,z+.081),r+.002,'868594',12)
            rod((X,-.346,z+.173),(X,-.346,z+.19),r,rgb(c)*1.16,12,.61)
            rod((X,-.346,z+.189),(X,-.346,z+.206),.019,'9992a0',10)
            box(X,-.399,z,.046,.01,.019,'847d96')
            rod((X,-.401,z),(X,-.411,z),.008,'343244',10)
    for i in (-1,1):
        box(x-.109+.402*i,-.342,1.282,.032,.11,1.47,'9c979c')


def build():
    # Ratio of the outer canopy and poster widths to the station height,
    # calibrated jointly across the approach and the final pull-back.
    with g.transform(-23,9.6,.15,height=.967):
        canopy()
        displays()
        with g.transform(-2.033,.114,0,scale=.748,width=.909,height=1.275):
            vending()
