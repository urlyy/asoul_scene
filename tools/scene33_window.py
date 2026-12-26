"""Metric layout of the pet window in scene 33. Positive Y points into the shop."""
from math import sin,cos,exp,pi
import numpy as np
from scene33_street_parts import b,r,g,ball,field,gradient,post,panel,board,contact,trans,line


def glass():
    # Recessed, painted sheets, service door and the vertical case dividers.
    g.group('33 宠物 · 展窗背板与门扇')
    def pink(u,z):
        left=1-.65*exp(-((u+1.25)/.816)**2)
        spill=(.66*exp(-((u-.998)/1.937)**2)+.57*exp(-((u-4.1)/1.661)**2))
        down=exp(-((z-1.97)/1.257)**2)
        val=np.array([76,38,50])+np.array([145,97,89])*spill*down
        return val*(.55+.45*left)*(1-.19*exp(-((z-.421)/.116)**2)) + np.array([9,14,21])*(1-left)
    field(2.112,1.459,1.583,6.996,2.43,pink,70,31)
    for i in range(6):
        x=-.802+1.216*i
        field(x,1.448,1.578,.009,2.397,lambda u,z:pink(u,z)*.79,1,10)
    for z in (1.977,.747):
        field(2.112,1.445,z,6.99,.005,lambda u,z:pink(u,z)*.866,31,1)
    # Blue recess in the fourth bay.
    gradient(4.125,1.439,1.59,1.108,2.396,'314263','173250')
    b(4.125,1.446,1.595,1.148,.008,2.402,'2b2c3b')
    for s in (-1,1):
        b(4.125+.572*s,1.417,1.596,.026,.079,2.413,'322736')
    b(-1.392,.703,1.455,.063,1.481,2.88,'3d232f')
    field(-1.126,1.393,1.486,.491,2.514,lambda u,z:[63,35,46],2,4)
    b(5.613,.721,1.455,.057,1.473,2.881,'73434b')
    # Warm reflected light on the short wall behind the straw hat.
    g.face([(5.581,d,z) for d,z in ((-.011,.396),(1.451,.396),(1.451,2.771),(-.011,2.771))],
           ['62374a','7f4049','ae6d69','915460'])
    b(-.659,1.406,1.256,.914,.095,1.879,'302638')
    def steel(u,z):
        k=exp(-((z-1.342)/.873)**2-((u+.461)/.618)**2)
        return np.array([35,36,53])+np.array([111,112,111])*k+[8,11,14]
    field(-.658,1.337,1.267,.852,1.809,steel,19,32)
    for edge in (-1.103,-.212):
        b(edge,1.349,1.261,.052,.110,1.883,'282635')
        gradient(edge+.019,1.291,1.269,.006,1.863,'464347','54505a')
    b(-.661,1.343,2.184,.949,.132,.054,'262634')
    for z in (.598,1.812):
        post(-1.069,1.308,z,.169,.014,'2a2635',10)
        for f in (.004,.07,.141):
            post(-1.069,1.308,z+f,.01,.018,'817687',10)
    b(-.302,1.307,1.237,.073,.075,.099,'292531')
    r((-.302,1.289,1.238),(-.302,1.21,1.238),.016,'37323a',10)
    r((-.29,1.21,1.238),(-.447,1.21,1.238),.014,'2c2939',12)
    r((-.294,1.208,1.249),(-.445,1.208,1.249),.004,'6b6a7c',8)
    # Light pools are attached to the inside of the canopy and fade towards the side jambs.
    b(2.116,.573,2.807,7.012,1.828,.044,'34242c')
    for j in range(6):
        x=-.806+j*1.164
        xs=np.linspace(x-.581,x+.581,11)
        ys=np.linspace(-.063,1.448,15)
        def ceiling(x0,y):
            v=(.574+.41*cos(1.997*x0-1.329))*exp(-((y-.799)/.606)**2)
            return g.rgb('4f4046')+np.array([149,151,153])*v+np.array([9,13,12])*(1-y*.45)
        for a,A in zip(xs,xs[1:]):
            for d,D in zip(ys,ys[1:]):
                pts=[(a,d,2.778),(a,D,2.778),(A,D,2.778),(A,d,2.778)]
                g.face(pts,[ceiling(u,v) for u,v,z in pts])
    b(2.109,-.089,2.823,7.014,.211,.083,'3f1f2d')
    gradient(2.107,-.202,2.806,7.01,.023,'48212f','6f2c39')
    for j in range(6):
        x=(-1.386,-.136,1.114,2.337,3.414,4.486)[j]
        b(x,.021,1.477,.028,.047,2.735,'211d2b')
        gradient(x-.01,-.004,1.476,.005,2.718,'30303b','484047')
        b(x,.016,.357,.049,.086,.063,'292533')
    # This label sits on the front pane. Its parallax against the door is large in the film.
    board(-.537,-.009,1.065,.652,.164,'清仓甩卖',.01,.037,'ded9df')
    for x in (-.743,-.354):
        b(x,.007,1.065,.036,.033,.132,'483f51')
    # The low continuous display plinth is shared by all five rotating figurines.
    b(2.113,.679,.18,6.98,1.436,.373,'383241')
    gradient(2.111,-.048,.223,6.972,.161,'184659','14606b')
    gradient(2.111,-.055,.109,6.969,.033,'80a4b2','adc7c7')
    b(2.117,.644,.374,6.967,1.449,.042,'148584')
    gradient(2.112,-.089,.362,6.961,.048,'125765','22717a')
    gradient(2.112,-.091,.386,6.956,.008,'42c1ad','2ac4b4')


def garland():
    g.group('33 宠物 · 彩旗和弦灯')
    palette=('bb2b42','ebc61d','6fb08a','dcc540','b32a44','cfb961','419557','f7ece3','c32133','f9c349','5dac66')
    def y(u):return .721+.061*sin(u*1.61)
    def h(u):return 2.241+.048*sin(2.482*u-.21)
    flags=[]
    for j in range(27):
        x=-1.331+.264*j
        z=h(x)
        flags.append((x,y(x),z))
        if j==26:continue
        col=g.rgb(palette[j%len(palette)])*(.84+.13*sin(x-1.083))
        a=(x,y(x),z);d=(x+.148,y(x+.148),h(x+.148))
        tip=(x+.093+.021*sin(j*1.67),y(x)-.026,z-.143-.022*sin(j*.639))
        mid=(x+.086,y(x)-.012,z-.051)
        for l,k in ((a,d),(d,tip),(tip,a)):
            g.face([l,k,mid],[col,col,col*.95])
    line(flags,.0025,'603c43',5)
    def strand(t,j):
        return (-1.371+6.917*t,.457+.089*j+.062*cos(5.32*t),
            1.847+.044*(t-.47)+(.889,.613,.963)[j]*(t-.384)**2
            +(.143,-.113,.041)[j]*cos(6.91*t+.298)+.017*cos(10.823*t+.638*j))
    for k in (0,1,2):
        path=[]
        for i in range(65):
            p=strand((i+.19*sin(41.61*i+.37*k))/64 if 0<i<64 else i/64,k);path.append(p)
            if i%7==k or (k==2 and i%3):continue
            tint='fff2ba' if i%5 else 'ffe2a0'
            rr=.015+.0035*sin(i*17.22-k*.794)
            ball(*p,rr,.012,rr,tint,8,5)
            ball(p[0],p[1]-.008,p[2]+.002,.009,.006,.009,'fffacf',6,4)
        line(path,.0027,'604140',5)
        for p in (path[0],path[-1]):
            r(p,(p[0]-.039 if p[0]<0 else 5.61,p[1],p[2]),.007,'423643',6)
    for i in range(15):
        x=-5.293+.254*i
        g.face([(x,-.047,2.749),(x+.148,-.047,2.749),(x+.083,-.049,2.598)],
               ('7b3b4a','806444','42513b','704155')[i%4])
    r((-5.37,-.054,2.749),(-1.433,-.054,2.749),.004,'816e74',6)


def build(details):
    glass()
    garland()
    g.group('33 宠物 · 立牌与长椅')
    b(-1.572,-.677,.666,.707,.156,1.341,'501d2e')
    b(-1.572,-.681,.016,.717,.205,.034,'522030')
    panel(-1.572,-.759,.667,.601,1.253,'宠物立牌','f6f1f4')
    contact(-1.572,-.712,.521,.148)
    with trans(.056,-1.007,-.001,scale=1.008,width=.642,height=.79):
        details.settee()
    for i,(x,s) in enumerate(zip((.427,1.752,2.953,4.058,5.143),(.832,.869,.879,.836,.915))):
        g.group('33 Pony '+str(i))
        with trans(x,.471,.395,0,s):
            details.horse(i)
    g.group('33 宠物 · 展窗和彩旗')
