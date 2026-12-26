"""Roofline and the balcony returns above the cat shop, in scene 33."""
from math import pi, exp
import numpy as np
from scene33_street_parts import (g,b,post,trans,field,gradient,condenser,Bay,P)


def over_pet():
    g.group('33 宠物 · 窄阳台和双风口')
    bottom,top=5.26,17.924
    for ox,oy,angle,width in ((24.747,-39.5565,pi/2,10.611),(16.4785,-34.251,pi,16.537)):
        with trans(ox,oy,0,angle):
            def wash(x,z):
                shade=.78+.16*((z-bottom)/(top-bottom))+.081*np.sin(.71*x+.453*z)
                return g.rgb('3c4152')*shade
            field(0,-.017,(top+bottom)/2,width-.005,top-bottom-.064,wash,11,24)
            b(0,-.041,bottom+.101,width+.082,.321,.238,'494b5b')
            b(0,-.054,top-.117,width+.157,.259,.082,'858291')
            for j in range(6):
                z=5.744+j*1.945
                x=1.826 if angle==pi/2 else -6.41
                w=2.963 if angle==pi/2 else 3.667
                # Sliding blue panes inside the balcony, perpendicular reveals at the end.
                x0=-.425 if angle==pi/2 else -5.076
                for i in range(4):
                    v=x0+(i-1.5)*1.527
                    b(v,-.059,z+.848,1.526,.139,1.883,'222837')
                    gradient(v,-.139,z+.862,1.449,1.766,'262e43','1b2133')
                    gradient(v-.623,-.146,z+.834,.089,1.654,'2e3950','222b3c')
                b(x,-.378,z,w,.753,.135,'4f4d54')
                b(x,-.749,z+.411,w-.014,.149,.758,'3d3c4b')
                gradient(x,-.837,z+.42,w-.144,.643,'3a3744','474653')
                b(x,-.808,z+.824,w+.037,.162,.071,'161624')
                b(x,-.824,z+.098,w+.021,.147,.018,'928480')
                for d in (-1,1):
                    b(x+d*(w*.5-.045),-.387,z+.433,.107,.731,.737,'353544')
                if angle==pi/2 and j in (1,3):
                    scale=1.085
                    with trans(4.023,0,z+.929,0,scale):
                        previous=P.tint
                        P.tint=np.array([.664,.69,.724])
                        try:
                            condenser(Bay(P,(-1,0),(1,0)),1,0,.108)
                            if j==1:
                                condenser(Bay(P,(-1,0),(1,0)),1,.929,.107)
                        finally:
                            P.tint=previous
                    b(4.672,-.309,z+.793,.354,.607,.478,'585668')
            if angle==pi/2:
                post(4.871,-.218,5.742,11.893,.112,'2b3141',12)
                for z in (6.907,8.708,9.203,13.363,15.162):
                    post(4.871,-.218,z,.087,.141,'6b6670',12)
                b(3.977,-.21,7.249,1.043,.448,1.786,'252c3f')
                gradient(3.983,-.451,7.256,.938,1.742,'23293e','41475a')
                for k in range(4):
                    b(3.992,-.461,7.968-.163*k,.816,.033,.068,'495366')
            else:
                for i in range(3):
                    for j in range(4):
                        x=.826+i*2.853
                        z=6.931+j*2.734
                        b(x,-.119,z,2.117,.287,1.546,'232b3f')
                        for k in (-1,1):
                            gradient(x+k*.488,-.273,z,.937,1.461,'2c3449','1e2336')
    g.group('33 内街 · 住宅及商店')
