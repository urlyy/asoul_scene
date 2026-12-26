"""The long low viaduct in the turn to the coast at 163 to 166 seconds."""
from math import cos, sin, pi, atan2, exp
import numpy as np
from scipy.interpolate import CubicSpline
import scene31_mesh as g


def viaduct():
    g.group('33 Bridge')
    # Stations 0–8 follow the pier centres across the bay. The approaches
    # curve back to the actual two headlands beyond the long visible span.
    route=CubicSpline([-5,-4,-2,-1,0,3,7,9,12,15,18],
        [(-171,59),(-151,57),(-118,52),(-105,57.8),(-94.8,67.8),
         (-61.9,101),(-18.4,145.1),(3.2,166.7),(42,188),(87,198),(134,200)])
    def profile(t):
        # The ends descend onto the banks. Preserve the narrow view of
        # sky between the bottom flange and the open water.
        top=4.10-.077*t+.31*exp(-(t/3.1)**2)
        approach=max(0,-1.2-t,t-14)/3.8
        # West bank elevation is .43 m, east bank -.33 m.
        landing=.964 if t<0 else .208
        return top-min(1,approach**1.63)*(top-landing)
    def at(t,d=0,h=0):
        x,y=route(t);u,v=route(t,1)
        f=d/(u*u+v*v)**.5
        return (x-v*f,y+u*f,profile(t)+h)
    def haze(c,t):
        a=np.clip((t+2)/20,0,1)
        return g.rgb(c)*(1-a*.21)+g.rgb('8cacc3')*(a*.21)

    # Box girder, tapered soffit and continuous parapet with a rounded lip.
    # The soft patches on the fascia are part of the vertex illumination.
    profile2=[(0,-1.46,'414958'),(2.81,-1.46,'484f61'),(3.93,-1.38,'53586a'),
              (4.48,-1.29,'666777'),(4.54,-1.23,'737180'),(4.54,-1.02,'6d6c7a'),
              (4.54,-.82,'6b6976'),(4.54,-.61,'676975'),(4.54,-.47,'636472'),
              (4.545,-.443,'5a5b68'),(4.538,-.4,'676979'),(4.53,-.06,'696b77'),
              (4.5,0,'797b87'),(4.32,0,'858894'),(4.26,-.055,'666e7a'),
              (4.19,-.452,'565c70'),(4.04,-.452,'777f8e'),(4.04,-.52,'4b5360'),
              (0,-.52,'555c69')]
    for s in (-1,1):
        prev=None
        for t in np.linspace(-5,18,23*20+1):
            pts=[];colors=[]
            for d,h,c in profile2:
                shade=haze(c,t)
                if d>=4.48 and h<-.47:
                    light=exp(-(((t-.46)%1-.5)/.174)**2-((h+.962)/.32)**2)
                    shade+=np.array([37,33,31])*light
                pts.append(at(t,d*s,h))
                colors.append(shade)
            if prev:
                old,col=prev
                for k in range(1,len(pts)):
                    g.face([old[k-1],old[k],pts[k],pts[k-1]],
                           [col[k-1],col[k],colors[k],colors[k-1]])
            prev=pts,colors
        for t in (-5,18):
            # Close the two ends of the recessed central slab and match
            # the falling parapet to its raised lip.
            cap=[at(t,d*s,h) for d,h,_ in profile2]
            g.face([cap[0],cap[1],cap[2],cap[3],cap[4],cap[5],cap[6],cap[7],cap[8],cap[17],cap[18]],'666777')
            g.face([cap[8],*cap[9:17],cap[17]],'666777')
    # Narrow piers with softened corners. The shade beneath the cantilever
    # deepens gradually, and reflected blue light returns near the tide line.
    for j in range(-4,18):
        x,y=route(j);u,v=route(j,1);z=profile(j)
        with g.transform(x,y,0,atan2(v,u)):
            if z>1.55:
                last=None
                for level,rx,ry,color in [(-1.82,0.94,1.21,'425a7e'),(-1.21,0.94,1.21,'49608b'),
                      (-.87,0.94,1.21,'465e84'),(-.24,0.94,1.21,'41536f'),
                      (z-2.04,0.94,1.21,'3c485d'),(z-1.68,0.96,1.25,'384459'),
                      (z-1.525,1.02,1.48,'384358'),(z-1.42,1.02,1.48,'394557')]:
                    if last and level<=last[0][0][2]:continue
                    # The first two piers stand in shallower water. Match
                    # their last metre to the local sea colour.
                    weight=max(0,min(1,1-j*.47))*min(1,max(0,(.25-level)/.98))
                    color=g.rgb(color)*(1-weight)+g.rgb('42577e')*weight
                    row=[];shades=[]
                    for k in range(16):
                        a=(k+.5)*pi/8
                        p,q=cos(a),sin(a)
                        row.append((rx*np.sign(p)*abs(p)**.47,ry*np.sign(q)*abs(q)**.47,level))
                        shades.append(haze(color,j)*(.954+.046*p-.022*q))
                    if last:
                        old,col=last
                        for k in range(16):
                            g.face([old[k-1],old[k],row[k],row[k-1]],
                                   [col[k-1],col[k],shades[k],shades[k-1]])
                    last=row,shades
        # Opposed swan-neck standards, alternating sides of the deck.
        for s in (-1,1):
            t=j+.525-.116*s*max(.06,1-j*.084)
            if 4<=j<8 or -4<=j<=-2:continue
            x,y=route(t);u,v=route(t,1)
            with g.transform(x,y,profile(t),atan2(v,u)):
                base=3.937*s
                lamp=haze('465968' if s==1 else '71848f',t)
                if j>7:lamp=.24*lamp+.76*g.rgb('88bdcd')
                g.rod((0,base,-.53),(0,base,-.198),.099,lamp,10,.74)
                g.rod((0,base,-.202),(0,base,3.342),.058,lamp,10,.845)
                old=(0,base,3.342)
                for k in range(1,7):
                    a=k*1.215/6
                    point=(0,base-s*.689*(1-cos(a)),3.34+.689*sin(a))
                    g.rod(old,point,.049,lamp,8)
                    old=point
                g.rod(old,(0,base-.876*s,4.144),.047,lamp,8)
                g.rod((0,base-.79*s,4.11),(0,base-1.532*s,4.312),.089,lamp,10,.806)
                g.rod((0,base-.904*s,4.064),(0,base-1.45*s,4.219),.05,haze('97abb1',t),8,.74)
    # Western end tower with a recessed crown and deep steel fins.
    g.box(-171,122.2,-1.45,14.7,12.6,3.16,'84879a')
    g.box(-171,122.2,6.485,9.8,8.9,12.8,'646d86')
    g.box(-171,122.2,13.02,10.12,9.22,.358,'898ba1')
    g.box(-170.8,122.14,14.68,5.22,5.86,3.036,'848599')
    for i in range(-3,4):
        g.box(-171+i*1.44,117.61,6.74,.384,.434,12.08,'83859b')
        g.box(-166.011,122+i*1.237,6.017,.393,.403,11.83,'9494a8')
    for i in range(6):
        g.box(-170.95,117.73,4.6+1.32*i,9.4,.255,.56,'535e79')
    for i in range(5):
        g.box(-165.91,122+i*1.442-2.88,6.19,.17,.401,11.924,'6b7489')
    # The far ferry pier, canopy, mast and low shore beyond the deck.
    g.box(51,216,-1.27,93,12,2.38,'859196')
    g.box(14.32,208.3,-.216,17.3,4.73,1.43,'717e89')
    g.box(9,207,1.84,8.8,3.94,3.326,'756971')
    g.box(9,207,3.91,7.65,3.64,.89,'555366')
    g.box(9,207,4.628,8.642,4.192,.539,'916164')
    g.box(9,207,4.964,7.813,3.85,.201,'685a68')
    for j in range(-3,4):
        g.box(9+j*1.15,205.112,3.918,.116,.22,.881,'8b7d7d')
    g.rod((13.39,206.24,.32),(13.39,206.24,8.76),.087,'617386',9,.61)
    for x,r,h,col in [(33,6.6,3.38,'989b92'),(42,5.31,4.62,'646571')]:
        g.box(x,213,h*.375,1.83*r,6,h*.785,'6c7581')
        g.ball(x,213,h*.79,r,3.78,h*.37,col,20,9)
    from random import Random
    canopy=Random(622)
    for i in range(39):
        x,y=18+i*2.07,canopy.uniform(212,218)
        h=canopy.uniform(1.13,2.071) if i<18 else canopy.uniform(2.74,5.96)
        g.rod((x,y,-.32),(x,y,h),.141,'5c676b',7)
        for k in range(5):
            a=k*2.4
            tint=canopy.choice(['60807e','678585','5d7b83','557677'])
            g.ball(x+cos(a),y+sin(a),h+.72*sin(a+.6),1.117,1.26,1.19,tint,8,5)
        g.ball(x,210.21,-.42,2.12,1.451,1.11,canopy.choice(['879593','92999b','77848d']),7,4)
    # Abutments under the ends, beyond the last water pier.
    for t in (-4.7,17.72):
        x,y=route(t);u,v=route(t,1)
        with g.transform(x,y,0,atan2(v,u)):
            g.box(0,0,-1.318,10.5,9.26,1.93,'616778')
