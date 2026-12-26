"""World-space luminous volumes in 33. All positions refer to the fixtures."""
from math import pi,tau,sin,cos
from random import Random
import numpy as np
from scene33_street_parts import g,trans

def mist(points,colors):
    g.face(points,colors,'Lamp diffusion')


def halo(x,y,z,w,h,hue,power):
    # A rounded volumetric lens with smooth extinction at grazing angles.
    col=g.rgb(hue)
    last=None
    for radius,alpha in ((.009,.97),(.29,.68),(.62,.24),(1.,0.)):
        ring=[]
        for i in range(20):
            a=i*tau/20
            ring.append(((x+w*radius*cos(a),y+.052*radius**2,z+h*radius*sin(a)),
                         np.r_[col,power*alpha]))
        if last:
            for i in range(20):
                mist(*zip(last[i-1],ring[i-1],ring[i],last[i]))
        last=ring


def doorway(x,y,z,radius,seed):
    rng=Random(seed)
    g.group('33 门前光效 '+str(seed))
    with trans(x,y,z,0,radius):
        # A feathered circular floor ring, two shells of vertical blue haze,
        # and freestanding pieces of light at different depths.
        path=[(.001,.002,.77),(.74,.002,.93),(.91,.003,1.),(.98,.008,.995),
              (1,.061,.73),(.989,.155,.51),(1.012,.382,.145),(1.025,.69,0.)]
        def pos(i,p):
            d,h,v=path[p]
            a=i*tau/80
            return (d*cos(a),d*sin(a),h),[102+144*v,159+96*v,255,v]
        for j in range(1,len(path)):
            for k in range(80):
                mist(*zip(pos(k,j-1),pos(k+1,j-1),pos(k+1,j),pos(k,j)))
        for i in range(744 if seed==200 else 485):
            a=rng.random()*tau
            d=rng.uniform(.78,1.05)
            height=.031+1.181*rng.random()**2.5
            size=rng.uniform(.013,.041 if seed==200 else .033)*(1.09-.58*height)
            vertical=size*(rng.uniform(9,24) if i%19==0 else rng.uniform(.83,1.5))
            hue=g.rgb(rng.choice(('5c79ff','77f8ff','d5fbff','90bcff','b78bfd','4fe4ff')))
            v=rng.uniform(.48,.98)*(1-.313*height)
            dz=max(.008,height-vertical)
            def at(h,sz):return d*cos(a)-sz*sin(a),d*sin(a)+sz*cos(a),h
            mist([at(dz,-size),at(dz,size),at(height+vertical,size),at(height+vertical,-size)],
                 [np.r_[hue,v*(.1 if vertical>size*3 else .93)]]*2+[np.r_[hue,v]]*2)


def build():
    with trans(47.7,-28,.15):
        g.group('33 门楣灯光')
        for i in range(14):
            halo((i-6.5)*.476,-.629,2.603,.491,.253,'ff9053',.462)
            halo((i-6.5)*.476,-.596,2.602,.321,.112,'fff4d3',.573)
        for u in (-3.225,0,3.43):
            halo(u,-.142,1.877+(.07 if u>3 else .05),.123,.127,'fff1da',.21)
        doorway(-1.72,-.93,.041,.591,100)
    with trans(24.801,-39.536,.15,pi/2):
        doorway(-3.969,-1.331,.009,.747,200)
    with trans(8.203,-28.634,.15,-pi/2):
        doorway(.766,-1.814,.009,.646,300)
