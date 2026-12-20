"""Quayside elevations for scene 22, including the two vaulted halls."""
import math
import cv2
import numpy as np
from terrace_glass import ramp, rgb, mix

WATER = -34.6


def quayside(atlas, xyz, face, box):
    # Recessed glazing, projected coping and the return walls all share
    # a building footprint. Profiles are specified by roof level and setback.
    floor=WATER+1.2
    def office(l,r,level,d,colors,style='service',pitch=6,depth=4.3):
        x,_,z=xyz(l,level,d)
        end=xyz(r,level,d)[0]
        span=end-x
        height=abs(z-floor)*1415/d
        w,h=max(32,int((r-l)*2.3)),max(32,int(height*2.3))
        u,v=np.meshgrid(np.linspace(0,1,w,dtype='f'),np.linspace(0,1,h,dtype='f'))
        px=u*(r-l)
        py=v*height
        phase=(py+.5)%pitch
        def g(x): return np.exp(-x*x)
        img=ramp(py,colors)
        img+=(np.sin(10*u+v*2.1)*3+np.cos(16*u-v*3.8)*1.5)[...,None]
        img+=g((v-.83)/.4)[...,None]*rgb('100d14')
        if style in ('reflector','glass','cornice'):
            if style=='reflector':
                # One reflection continuous over several panes. The opaque
                # members below cut through both reflection and interior.
                first=2.7 if l==1042 else 0
                y=py-first
                if l==803:
                    y=y*.44
                else:
                    img+=g((u-.74)/.26)[...,None]*g((y-13)/18)[...,None]*rgb('2c1610')
                edge=.46+.014*np.clip(y,0,22)+.033*np.sin(y*.45)
                bright=np.clip((u-edge)*18,0,1)*np.clip((y+1)*2,0,1)
                bright*=np.clip((23-y+4*u)/6,0,1)
                color=mix(rgb('ffb879'),rgb('ffe69e'),g((y-5)/9))
                img+=g((u-.87)/.41)[...,None]*g((y-8)/17)[...,None]*rgb('3c2314')
                img=mix(img,color,bright*.94)
                img=mix(img,rgb('ffebb2'),g((u-.32)/.08)*g((y-4)/3)*.85)
                img+=g((u-.96)/.037)[...,None]*rgb('371e12')
            img=mix(img,rgb('594876'),.67*g((phase-1.45)/(.53 if l==1042 else .77)))
            img+=g((phase-2.56)/.58)[...,None]*rgb('281e27')
            img-=g(((px+2)%10-5)/.49)[...,None]*rgb('0c1012')
            if style=='cornice':
                img=mix(img,rgb('f6bcc1'),g((py-1.3)/.74)*.82)
        else:
            # Low solid walls and uprights on the shaded service boxes.
            img+=g((u-.06)/.034)[...,None]*rgb('0b0912')
            img-=g((u-.013)/.026)[...,None]*rgb('241927')
            img-=g((u-.96)/.027)[...,None]*rgb('0c090b')
            img-=g((py-2.2)/.82)[...,None]*rgb('110915')
            if style=='service':
                img-=np.clip((.13-u)*20,0,1)[...,None]*rgb('181224')
                img+=((u<.133)*g((phase-2.1)/.54))[...,None]*rgb('272135')
                img+=g((u-.142)/.012)[...,None]*rgb('15132a')
            if style=='plinth':
                img+=g((py-9)/7)[...,None]*rgb('140e13')
                img+=g((u-.38)/.14)[...,None]*rgb('060b0a')
                img-=g((py-height+6)/3.1)[...,None]*rgb('23131a')
                img-=g((u-.051)/.06)[...,None]*rgb('362340')
        uv=atlas.place(cv2.GaussianBlur(img,(5,5),.91))
        cap=[(x,d,z),(end,d,z),(end,d+depth,z),(x,d+depth,z)]
        face([(x,d,floor),(end,d,floor),cap[1],cap[0]],'ffffff',atlas.name,
             [uv(0,1),uv(1,1),uv(1,0),uv(0,0)])
        base=rgb(colors[0][1])
        for i in range(1,4):
            a,b=cap[i],cap[(i+1)%4]
            light=base*(.85 if i==3 else .95)
            face([(*a[:2],floor),(*b[:2],floor),b,a],[light*.92,light*.92,light,light])
        face(cap,base*1.09)
        box((x+end)/2,d+depth*.5,z+.042,span+.048,depth+.11,.11,base*.88,base*1.16)
        if style=='service':
            for k in range(3):
                box(x+span*(.18+.347*k),d+.23,z+.093,.31,.24,.1,'b3a3c5','e4cad2')
    gray=[(0,'79648e'),(18,'826e9a'),(38,'7972ac'),(90,'9282b1')]
    cool=[(0,'8177a3'),(32,'8d82b5'),(78,'6a609a')]
    office(650,760,670,247,gray,'glass',7.1)
    office(702,760,681,235,[(0,'a482a1'),(33,'856891'),(70,'c099ba')],'glass',4.4)
    office(741,761,683,234,[(0,'ffebcb'),(73,'b599af')],'plinth')
    office(750,846,652,260,gray,'reflector',5.4)
    office(803,904,565,263,[(0,'846491'),(18,'644c80'),(95,'85639b'),(140,'a286ad')],
           'reflector',13.8,11)
    office(909,980,582,266,[(0,'786199'),(37,'70558d'),(86,'8879a3')],'glass',14)
    office(971,1037,636,255,gray,'glass',8.5)
    office(1044,1116,639,268,cool,'cornice',7.2)
    office(1042,1127,655,252,gray,'reflector',4.45)
    office(1133,1181,672,254,cool)
    office(1176,1223,660,249,cool)
    office(1190,1227,625,273,gray,'cornice',7.25)
    office(1227,1288,642,258,[(0,'8274a1'),(24,'9080af'),(56,'9680ae')])
    office(1243,1293,665,247,cool)
    office(1309,1341,691,246,[(0,'b4a2c4'),(32,'927ea8')],'plinth',depth=2.9)
    office(1339,1408,702,253,[(0,'9686a4'),(29,'7c678e')],'plinth',depth=7.4)
    office(1394,1422,692,244,cool,'plinth')
    # L-shaped podium around the foot of the angled red towers.
    office(1279,1398,710,239,[(0,'ac8daa'),(20,'af8f9c'),(42,'886782')],'plinth',depth=5.8)
    office(1412,1484,645,309,[(0,'958fc9'),(29,'877bb6')],'glass',8)
    office(1461,1526,644,299,[(0,'aaa2d7'),(32,'9287bc')],'service')
    # Setback behind the masts. It conceals the service road across the bay.
    office(1620,1755,612,323,[(0,'8975a3'),(44,'7c6a98'),(92,'987eaa')],'glass',10.2)
    office(1656,1748,669,289,[(0,'987eac'),(34,'735480')],'service')
    for n in range(8):
        a,d,h=xyz(1285+14.45*n,710,238.94)
        box(a,d,h-1.32,2.11,.082,1.68,'765978','c7a49f')
        box(a,d-.08,h-.35,2.32,.21,.18,'ffd49f')
        box(a,d-.045,h-2,.12,.13,3.62,'c79ea6')
    # Low curb along the pavement with small posts and a rounded lit return.
    for l,r,d in [(1278,1396,238),(1414,1472,247),(1482,1689,259)]:
        start,_,_=xyz(l,0,d)
        end,_,_=xyz(r,0,d)
        box((start+end)/2,d,floor+.56,end-start,.51,.57,'825e72','e3a892')
        for i in range(int((end-start)/2.85)):
            box(start+.32+i*2.85,d,floor+.87,.119,.09,1.38,'8d6173','ffe69b')
    office(1407,1436,659,249,gray)
    office(1435,1509,677,255,[(0,'a88fbb'),(26,'9983ac'),(40,'886f9c')],'plinth')
    office(1474,1506,667,260,[(0,'afa2cd'),(49,'927da9')])
    office(1508,1663,680,261,[(0,'dcafcb'),(28,'cba4c6'),(57,'a588a9')],'plinth')
    office(1734,1761,674,272,gray,'plinth')
    office(1798,1886,667,272,[(0,'cf8c96'),(36,'7f4b69')],'plinth')
    x,y,z=xyz(1842,667,272)
    box(x,y-.27,z-.24,16.12,.36,.44,'f29d95','ffb991')
    for i in range(7):
        box(x+(i-3)*2.29,y-.17,z-3.1,.79,.4,5.8,'ffbc98','ffd4aa')

    # Short hall in the shade and long glazed platform around the bend.
    # Elevations are continuous through the breaks between roof segments.
    def hall(left,right,levels,depths,sun):
        x0,d0,z0=xyz(left,levels[0],depths[0])
        x1,d1,z1=xyz(right,levels[1],depths[1])
        def pos(t,inset,down):
            return (x0+t*(x1-x0),d0+t*(d1-d0)+inset,z0+t*(z1-z0)-down)
        def panel(t0,t1,off,a,b,colors):
            face([pos(t0,off,a),pos(t1,off,a),pos(t1,off,b),pos(t0,off,b)],colors)
        bays=8 if sun else 6
        cuts=[0,.41,.745,1] if sun else [0,.37,.82,1]
        arch=[(3.12+3.12*math.cos(k*math.pi/14),1.85*(1-math.sin(k*math.pi/14)))
              for k in range(15)]
        for p,q in zip(cuts,cuts[1:]):
            for k,((a,b),(c,e)) in enumerate(zip(arch,arch[1:])):
                def paint(i):
                    return rgb('aeb5d2' if sun else '9892b2')*(.79+.24*math.sin(i*math.pi/14)+.055*math.cos(i*math.pi/14))
                face([pos(p,a,b),pos(q,a,b),pos(q,c,e),pos(p,c,e)],
                     [paint(k)*.94,paint(k),paint(k+1),paint(k+1)*.94])
                if q<1:
                    face([pos(q-.007,a,b-.025),pos(q+.007,a,b-.025),
                          pos(q+.007,c,e-.025),pos(q-.007,c,e-.025)],'716383')
        for t in [0,1]:
            face([pos(t,a,b) for a,b in arch],'847693')
            face([pos(t,0,1.85),pos(t,6.24,1.85),pos(t,6.24,10),pos(t,0,10)],'775d7b')
        panel(0,1,6.24,1.85,10,'80657e')
        panel(0,1,0,1.85,10,['a37995','f8b498','bc859e','8f6b8a'])
        for i in range(bays):
            p,q=(i+.04)/bays,(i+.96)/bays
            if sun:
                panel(p,q,-.048,1.89,2.7,'63495f' if i%3 else '775567')
                panel(p,q,-.083,2.48,2.7,['90586a','995568','be7471','b67575'])
                panel(p,q,-.061,5.04,8.85,'976585' if i%3 else '93677e')
                panel(p,q,-.119,5.03,5.57,['a06c82','bf7c77','a06372','9b6579'])
                for k in range(3):
                    j=p+(q-p)*(k+.45)/3
                    panel(j-.005,j+.005,-.15,5.1,6.36 if k==0 else 5.81,'ffbe96')
            else:
                panel(p,q,-.06,2.02,8.42,'71516f' if i%3 else '88687e')
                for k in range(1,4):
                    j=p+(q-p)*k/4
                    panel(j-.0017,j+.0017,-.086,2.02,7.64,'a88192')
        if sun:
            # Sunlit upper fascia, two separate apricot rails and recessed
            # transom lights. The eastern few bays catch the setting sun.
            for top,foot,l,r in [(2.72,3.14,'e1a0a6','fff3ba'),(3.14,3.61,'ae6f88','ffa78a'),
                                 (3.61,4.1,'f7ad99','ffe0ab'),(4.1,4.49,'dc8690','ffc390'),
                                 (4.49,4.93,'eb958c','ffda98')]:
                panel(0,1,-.125,top,foot,[l,r,r,l])
            panel(.06,.23,-.141,3.19,3.62,'754c68')
            panel(.35,.43,-.141,3.19,3.62,'a95e67')
            panel(.61,.67,-.141,3.19,3.62,'e7917e')
            panel(.03,.26,-.13,4.61,5.21,'975e72')
            for p in [.09,.405,.7,.83]:
                panel(p,p+.003,-.159,2.91,4.44,'fbc9a2')
        else:
            for k in range(4):
                panel(0,1,-.101,2.26+k*1.29,2.68+k*1.29,['986c86','ffc1b2','ee97ab','9c7583'])
        for i in range(bays+1):
            p=i/bays
            panel(p-.005,p+.005,-.136,1.86,2.71,'ffc295' if i>4 else 'dc9499')
            panel(p-.009,p+.009,-.156,4.96 if sun else 2.57,9,'ad7990')
    hall(897,1065,(671,672),(237,235),False)
    hall(1065,1314,(690,684),(234,245),True)
