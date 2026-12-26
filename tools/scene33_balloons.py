"""Foil stars above the freestanding sign at the pet shop in scene 33."""
from math import sin, cos, pi, tau
import numpy as np

from scene33_street_parts import g, r, trans, post
from scene33_jewels import strip, norm, ramp


# Offsets from the tie bracket frame. The yellow and green pair
# face outwards. The pink stars at the sides and the upper left green one
# show folded edges at 51, 62, 66 and 79 seconds.
# colour / offset / tip radius / yaw, pitch and in-plane turn / exposure
STARS = (
    ('gold', (-0.1253, -0.0969, -0.1859), 0.2255, ( 0.340,  0.563,  0.894),  .96),
    ('lime', ( 0.1479,  0.0924, -0.1599), 0.2170, ( 0.027, -0.431, -0.123),  .92),
    ('gold', ( 0.0529,  0.0904,  0.1305), 0.2184, ( 0.265, -0.321,  0.492), 1.00),
    ('pink', (-0.1580, -0.1522,  0.1123), 0.2011, (-0.739,  0.246,  0.116),  .95),
    ('lime', (-0.3391,  0.1287,  0.0492), 0.2008, (-0.463,  1.159,  0.189),  .96),
    ('pink', ( 0.3345,  0.1048,  0.0704), 0.1922, ( 1.298, -0.378,  0.879),  .91),
    ('pink', (-0.0872,  0.3449,  0.2101), 0.2060, (-0.038,  0.502, -0.341), 1.03),
    ('gold', ( 0.2408,  0.3030, -0.2399), 0.2079, ( 0.498, -0.111, -0.181),  .64),
    ('plum', (-0.0152,  0.1743, -0.3462), 0.2146, ( 0.974,  0.014,  0.575),  .81),
    ('pink', (-0.3391,  0.1150, -0.1910), 0.1978, (-1.367,  0.268, -0.423),  .88),
    ('lime', (-0.1549,  0.4140, -0.3077), 0.2034, ( 0.179,  0.072, -0.015),  .72),
    ('pink', ( 0.0439,  0.3894, -0.0918), 0.2111, ( 0.254, -0.261, -0.397),  .76),
)

# Dark reflected window, warm horizon, lamp and ceiling in the foil.
PALETTE = {
    'gold': ('251e2b','31302a','655132','c18a42','ffce68','ffdb98'),
    'lime': ('181824','142d24','264832','82b248','b2e465','ddf491'),
    'pink': ('201932','28203b','49263b','c84a68','fa788e','ffafab'),
    'plum': ('282038','30213d','492d47','743257','924661','c06d87'),
}


def rotation(yaw, pitch, roll):
    a,b,c,d,e,f=cos(yaw),sin(yaw),cos(pitch),sin(pitch),cos(roll),sin(roll)
    return np.array(((a,-b,0),(b,a,0),(0,0,1))) @ \
        np.array(((1,0,0),(0,c,-d),(0,d,c))) @ \
        np.array(((e,0,-f),(0,1,0),(f,0,e)))


def foil(index):
    hue,offset,size,angles,gain=STARS[index]
    basis=rotation(*angles)
    # A curved cut pattern for each of the five lobes. The softer
    # transition into the valleys is separate from the near-flat tips.
    a=tau*np.arange(80)[None,:]/80
    k=np.arccos(np.clip(np.cos(5*a),-1,1))/pi
    edge=.675+.354*(1.-np.sqrt(k*k+.086**2))**2
    edge+=.022*np.cos(2*a+index)+.013*np.cos(3*a-2*index)
    # The central membrane is almost spherical. Only the outer rings
    # form the points. Pinch both skins together just before the weld.
    v=np.r_[np.linspace(-pi/2+.003,-.253,13),-.166,-.098,-.057,-.028,0,
            .028,.057,.098,.166,np.linspace(.253,pi/2-.003,13)][:,None]
    q=np.cos(v)
    seam=np.exp(-(v/.046)**2)
    pinch=np.exp(-((abs(v)-.104)/.041)**2)
    radius=q*(.674+(edge-.674)*q**3.25)+.003*seam
    t=a+.033*np.sin(5*a)*q**4
    depth=np.sin(v)*(.474-.136*q**5*(1-k)**1.34)
    depth*=1.-.103*pinch
    # Fine pressure wrinkles splay out from the lobes on both skins.
    crease=np.cos(25*a+index+.72*np.sin(3*a)+1.4*v)
    depth+=.0039*crease*np.sin(7*v)*q**17
    x=radius*np.sin(t)
    z=radius*np.cos(t)
    depth+=.037*x*z+.052*(x*x-z*z)*sin(1.69*index)
    pts=np.stack((x,depth,z),-1)@basis.T
    n=norm(np.cross(np.roll(pts,1,axis=1)-np.roll(pts,-1,axis=1),np.gradient(pts,axis=0)))
    n*=np.sign(np.sum(n*pts,axis=-1,keepdims=True))
    # The reflected horizon bisects the inflated face in the film.
    bright=.491*n[:,:,2]+.738*pts[:,:,2]-.173*n[:,:,0]
    bright+=(-.102,-.116,-.028,-.078,.023,-.072,.029,.109,.076,-.023,.014,.0)[index]
    bright+=.044*np.sin(4*pts[:,:,0]+index)+.024*crease*q**14
    color=ramp(list(zip((-1.,-.45,-.089,.132,.47,.96),PALETTE[hue])),bright)
    color*=gain*(1.-.082*pinch+.047*seam)[:,:,None]
    # Shop light reflected in the two shells, stretched by their curvature.
    light=norm(np.array([-.299,-.79,.507]))
    glint=np.maximum(0,n@light)**106
    glint*=.12 if hue=='lime' else .52
    side=np.maximum(0,n@norm(np.array([.944,-.325,-.11])))**112
    color+=(glint*115+side*103)[:,:,None]*[1.,.91,.9]
    color+=seam[:,:,None]*(.31+.65*np.maximum(0,n[:,:,2:]))*[33,30,34]
    # Narrow reflections track across the high convex part of each skin.
    # The centre pair have a stretched strip light, the side stars show
    # a small point of light next to the folded over corner.
    hx=pts@np.array([.978,.207,0.])
    hz=pts@np.array([-.027,.128,.991])
    facing=np.clip((n@np.array([.2,-.97,-.14])+.18)*1.8,0.,1.)
    if index==0:
        streak=.51+.244*hx+.57*hx*hx
        spec=0.79*np.exp(-((hz-streak)/.047)**2)*np.exp(-((hx+.172)/.51)**4)
    elif index==2:
        spec=np.exp(-((hx+.562-.46*hz+.08*hz**2)/.081)**2-((hz-.273)/.189)**2)
    elif index==3:
        spec=1.14*np.exp(-((hx+.075)/.104)**2-((hz-.429)/.121)**2)
        spec+=0.86*np.exp(-((hx-.194)/.243)**2-((hz-.345+.155*hx)/.043)**2)
    elif index==5:
        spec=np.exp(-((hx+.075)/.126)**2-((hz-.178-.398*hx)/.063)**2)
    elif index==8:
        spec=.48*np.exp(-((hx-.516)/.066)**2-((hz+.207)/.065)**2)
    elif index==9:
        spec=1.22*np.exp(-((hx-.253)/.083)**2-((hz-.398)/.107)**2)
    else:
        spec=0.
    color+=np.asarray(spec*facing)[:,:,None]*[171,158,165]
    # Thin soft reflections along the peripheral seal catch the shop
    # lamps, broken into short flashes by pressure folds on the two skins.
    shoulder=np.exp(-((np.abs(v)-.32)/.112)**2)
    rim_light=shoulder*(.48+.52*crease)*np.maximum(0,n[:,:,2]+.23)
    edge_light=np.maximum(0,n@norm(np.array([.799,-.52,.2])))**92
    color+=(rim_light*48+edge_light*68)[:,:,None]*[1.,.93,.89]
    return np.array(offset)+size*pts,color


def build():
    g.group('33 宠物 · 星形铝膜气球与束绳')
    with trans(-1.172,-.729,2.492):
        anchor=np.array([-.011,.279,-1.027])
        r(anchor,anchor+[0,.136,0],.009,'623843',8)
        post(anchor[0],anchor[1]+.069,anchor[2]-.04,.048,.012,'473139',9)
        post(*anchor,.024,.013,'80545c',9)
        for i in range(len(STARS)):
            pts,color=foil(i)
            strip(pts,color,seal=True)
            # Converging thin threads leave each balloon at its own
            # lower seam and meet the hook behind the sign. The upper
            # and outer stars use a side tab to clear their neighbours.
            rim=pts[len(pts)//2]
            tip=rim[(52,33,50,51,47,48,39,32,48,32,33,35)[i]]
            end=anchor+[.009*cos(tau*i/12),.009*sin(tau*i/12),.012]
            direction=norm(end-tip)
            neck=tip+.017*direction
            r(tip-.006*direction,neck,.0055,'493540',6,.46)
            r(neck-.0014*direction,neck+.009*direction,.0024,'563741',6,2.38)
            # The upper cords pass around the underside of the cluster.
            bend={2:(-.015,-.105,0.),3:(-.011,-.016,0.),6:(-.060,-.075,0.)}.get(i)
            if bend:
                t=np.linspace(0,1,15)[:,None]
                wire=neck*(1-t)+end*t+4*t*(1-t)*np.array(bend)
                for start,finish in zip(wire,wire[1:]):
                    r(start,finish,.00055,'654454',5)
            else:
                r(neck,end,.00055,'654454',5)
