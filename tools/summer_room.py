"""Room shell, drapery and the illuminated recess visible at 01:26."""
from math import pi
import numpy as np

def build(mesh,grid,box):
    def ceiling(u,v):
        x,y=10.52*u-5.26,.01-14.64*v
        c=[167,129,150]+np.exp(-((x-4)/2.7)**2-(y/3)**2)[:,None]*[50,23,13]
        c+=np.exp(-((x+4)/2.8)**2-((y+2)/2.5)**2)[:,None]*[-19,13,33]
        c-=np.exp(-abs(y)*3)[:,None]*[17,14,12]
        return (x,y,3.694+0*u),c
    grid('Ceiling',90,90,ceiling)
    # Rounded coves on the ceiling and left wall share a swept moulding.
    def outline(yc,w,h,r):
        curve=[]
        for i in range(4):
            a=np.linspace(i*pi/2,(i+1)*pi/2,27)
            offset=np.sign([np.cos(a[13]),np.sin(a[13])])*[w-r,h-r]
            for angle in a:
                n=np.array([np.cos(angle),np.sin(angle)])
                curve.append((offset+r*n+yc,n))
        return curve+[curve[0]]
    def surround(name,curve,profile,vertical):
        p,c,f=[],[],[]
        for depth,r,col in profile:
            for i,(q,n) in enumerate(curve):
                a,b=q+n*r
                p.append((depth,a,b) if vertical else (a,b,depth))
                c.append(np.array(col)*(1+.055*n[0]+.044*n[1]) if max(col)<220 else col)
                k=len(p)-1
                if i and k>=len(curve):
                    f.append((k-len(curve)-1,k-len(curve),k,k-1))
        mesh(name,p,f,c)
    surround('Cove',outline((0,-5.03),4.68,4.26,1.07),
             [(3.699,0,[162,123,137]),(3.56,0,[169,134,157]),(3.55,-.026,[205,158,163]),
              (3.55,-.155,[157,122,150]),(3.57,-.18,[124,108,138]),
              (3.696,-.18,[131,107,143])],False)
    for s in (-1,1):
        def side(u,v):
            y,z=-14.61*u,3.743*v-.025
            c=[92,73,99]+np.exp(-((z-1.8)/1.53)**2-((y+2)/4)**2)[:,None]*(
                [77,31,15] if s>0 else [14,36,48])
            return (0*u+s*5.22,y,z),c
        grid('Return wall',88,39,side)
        box('Skirting',(s*5.19,-7.3,.046),(.073,14.6,.139),[113,85,110])
        box('Return post',(s*5.116,-.661,1.839),(.205,1.337,3.72),[151,107,117])
        box('Post foot',(s*5.109,-.668,.05),(.213,1.349,.134),[125,91,115])
        def pole(u,v):
            a=u*2*pi
            return (s*4.989+.021*np.cos(a),-.002-2*v,3.652+.021*np.sin(a)),(
                [137,92,49]+(np.sin(a)+.4*np.cos(a))[:,None]*[52,47,40])
        grid('Curtain rod',24,2,pole)
        def button(u,v):
            r=.027*np.sin(v*pi)
            return (s*4.989+r*np.cos(u*pi*2),-2-.036*np.cos(v*pi),3.652+r*np.sin(u*2*pi)),(
                [135,93,61]+np.sin(2*pi*u)[:,None]*[48,42,38])
        grid('Finial',24,12,button)
        for y in (-.06,-1.90):
            box('Rod bracket',(s*4.989,y,3.674),(.021,.021,.052),[125,78,47])
        def drape(u,v):
            phase=u*16*pi+.4*np.sin(4*v+u*6)
            tuck=np.exp(-((v-.32)/.19)**2)
            x=s*(4.915+.032*np.sin(phase)+.01*np.cos(phase*2)+.048*tuck)
            x+=s*.072*np.exp(-32*(1-v))
            y=-.16-(1.23-.37*tuck)*u+.035*np.cos(phase)
            z=3.647*v-.017+.008*np.cos(phase)*np.exp(-24*(1-v))
            tint=[138,124,164] if s<0 else [170,126,147]
            c=tint+v[:,None]*[49,47,35]+np.cos(phase)[:,None]*[8,8,9]
            c+=np.exp(-((u-.93)/.21)**2)[:,None]*([-66,-17,18] if s<0 else [26,17,17])
            c-=np.exp(-v*5)[:,None]*[32,22,25]
            c-=np.exp(-(1-v)*24)[:,None]*[46,41,45]
            return (x,y,z),c,(3*u,9*v)
        grid('Gathered drapes',176,74,drape,'silk')
        for k in range(8):
            y=-.16-1.23*(k+.1)/8+.028
            def tab(u,v):
                r=.029
                return (s*4.989+r*np.cos(u*2*pi),y-.039*v,3.652+r*np.sin(u*2*pi)),(
                    tint_color+np.sin(u*2*pi)[:,None]*[17,21,17])
            tint_color=[151,137,172] if s<0 else [187,135,148]
            grid('Curtain loop',20,1,tab)
    box('Camera return',(0,-14.6,1.843),(10.45,.041,3.74),[114,89,115])
    box('Far skirting',(0,-14.56,.05),(10.45,.056,.14),[91,73,97])
    curve=outline((-5.60,1.823),2.245,1.568,.454)
    surround('Lit alcove',curve,[(-5.226,.083,[70,56,79]),(-4.35,.083,[89,76,97]),
        (-4.32,.067,[160,152,174]),(-4.311,.061,[222,235,248]),
        (-4.311,-.028,[244,248,255]),(-4.322,-.041,[127,119,130]),
        (-4.35,-.045,[82,71,94]),(-5.186,-.045,[66,54,75])],True)
    def inset(u,v):
        y,z=u*4.64-7.92,3.29*v+.18
        d=np.hypot(np.maximum(abs(y+5.60)-1.791,0),np.maximum(abs(z-1.823)-1.114,0))
        return (u*0-5.181,y,z),[165,132,144]-np.clip(d/.43,0,1)[:,None]*[36,29,28]
    grid('Alcove lining',72,56,inset)
    # The right wall is outside the recorded frustum. Use the spacing of
    # the window shadow on the rug for a frosted opening with mullions.
    def window(u,v):
        y=-1.61-u*5.36
        return (u*0+5.193,y,.144+3.4*v),[251,194,154]+v[:,None]*[-29,31,100]
    grid('Frosted glass',1,20,window)
    for y in [-1.61,-3.36,-5.26,-6.97]:
        box('Mullion',(5.144,y,1.847),(.128,.062,3.46),[157,109,86])
    for z in [.155,1.14,3.547]:
        box('Glazing rail',(5.132,-4.29,z),(.124,5.42,.054),[199,145,107])
