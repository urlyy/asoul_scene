"""Articulated roof profiles at the western approach of scene 2."""
from math import cos,sin,tau
from random import Random


def skyline(g):
    from street_blocks import Front
    rng=Random(531)
    g.group('西景 · 两栋塔楼与阶梯机房')
    # The western face has short recessed slots, not continuous vertical mullions.
    x,y=-96.15,4.4
    g.box((x,y,20.265),(11.,14.1,40.53),'23293a')
    for f,w,d in ((Front(g,rng,x+5.5,y,1),14.1,11.),(Front(g,rng,x,y-7.05),11.,14.1)):
        bias=.021 if w>13 else 0.
        f.box(0,-.09,40.52+bias,w+.39,.37,.25,'494855')
        for j in range(17):
            z=1.83+j*2.32+bias
            f.box(0,-.076,z,w+.114,.177,.131,'3c4151')
            for i in range(11):
                u=(i-5)*w/11
                f.strip(u,-.106,z+.938,w/11-.062,1.546,rng.choice(('292f3e','252a38','282d3b')))
                f.strip(u,-.129,z+1.44,w/11-.11,.399,'1c2334')
            if w>13:
                f.box(2.83,-.188,z+.919,5.42,.424,2.31,'191f2e')
                f.strip(1.59,-.414,z+.985,2.53,.503,'0c121f')
                f.strip(1.59,-.416,z+.713,2.61,.051,'4a505f')
    g.box((x-1.05,y-3.54,42.76),(7.81,5.38,4.64),'373546')
    g.box((x-1.05,y-3.54,45.13),(8.05,5.59,.277),'474552')
    g.box((x+3.29,y-3.45,42.18),(1.14,4.87,3.72),'403e48')
    for j in range(6):
        g.box((x+4.19,y-4,40.94+j*.148),(.088,3.86,.082),'161d31')
    # Narrow, stepped glass tower. The stripes return round the corner as a
    # continuous floor slab. Setbacks rise above the projecting service core.
    x,y=-92.9,46.43
    for z0,levels,w,d in ((0,24,10.21,12.61),(48.24,5,8.176,9.997),(58.29,2,6.76,8.12)):
        step=2.01
        g.box((x,y,z0+levels*step/2),(w,d,step*levels),'142044')
        for j in range(levels):
            z=z0+step*j
            g.box((x,y,z+.175),(w+.45,d+.46,.264),'626785')
            g.box((x,y,z+.374),(w+.32,d+.39,.088),'333756')
            for f,span in ((Front(g,rng,x+w/2,y,1),d),(Front(g,rng,x,y-d/2),w)):
                f.gradient(0,-.02,z+1.197,span,1.56,'192349','0c133a')
                for i in range(1,8):
                    f.strip(span*(i/8-.5),-.036,z+1.195,.057,1.59,'272e4a')
    g.box((x-4.75,y-4.64,22.31),(2.83,6.03,44.65),'2c3550')
    for i in range(22):
        g.box((x-4.75,y-4.64,.49+2.01*i),(3.02,6.3,.192),'4d5771')
    g.box((x+4.47,y+3.16,7.95),(3.33,6.84,15.93),'313a54')
    g.box((x+4.47,y+3.16,15.98),(3.53,7.05,.264),'53586b')


def blue_return(g):
    from street_blocks import Front
    rng=Random(741)
    g.group('广场西侧 · 机房管道和西墙')
    f=Front(g,rng,-32.41,-109.85,1)
    f.box(0,5.69,7.49,13.98,11.33,14.98,'66697b')
    f.box(0,5.7,2.04,14.094,11.49,4.06,'223944')
    f.box(0,5.671,15.125,14.31,11.76,.536,'343944')
    f.box(3.22,-.098,9.27,2.13,.395,6.57,'303745')
    for i in range(17):
        f.strip(3.22,-.308,6.44+i*.334,2.051,.06,'394051')
    f.windows(-2.12,0,13.44,7.51,1.09,9,(2,5),True)
    for i in range(3):
        h=(17.33,18.35,17.59)[i]
        u=3.247+.644*i
        f.pipe((u,.62,14.78),(u,.62,h),.134,'232c3a')
        f.pipe((u,.62,h-.276),(u,.62,h-.16),.162,'34384b')
    for i in range(4):
        f.box(5.49,2.61,15.522-i*.14,.106,3.86,.094,'232b35')
    for i in range(3):
        u=4.64+.722*i
        f.pipe((u,-.06,15.376),(u,-1.402,15.641),.034,'272934')
        f.box(u,-1.37,15.63,.467,.17,.093,'312f37')


def roof_service(f):
    # Two visible fan motors and the much shallower adjacent louvre box.
    g=f.g
    f.box(-.944,-.572,11.805,2.52,1.038,6.69,'212c3c')
    for j in range(12):
        f.box(-.944,-1.135,8.882+.533*j,2.29,.181,.128,'3e4856')
        f.strip(-.944,-1.24,8.791+.533*j,2.28,.044,'1e2331')
    for z in (16.03,17.76,19.49):
        f.box(-.944,-.984,z,2.26,1.41,1.684,'303948')
        for depth,r,color in ((1.726,.672,'1b2130'),(1.749,.579,'131b2b'),(1.787,.157,'424450')):
            f.pipe((-.944,-depth+.071,z),(-.944,-depth,z),r,color)
        for k in range(7):
            a=k*tau/7
            f.plane(-1.769,[(-.944+r*cos(a+b),z+r*sin(a+b)) for r,b in
                     ((.139,0),(.516,.22),(.534,.57),(.156,.43))],'292e39')
        for u in (-1.798,-.093):
            f.strip(u,-1.706,z,.057,1.476,'4c4f5a')
    f.box(1.48,-.827,16.39,2.21,1.12,1.99,'252a3e')
    f.box(1.451,-1.415,16.39,1.78,.117,1.52,'48515a')
    for j in range(12):
        f.strip(1.45,-1.495,15.737+.115*j,1.674,.066,'333b47')
    for j in range(3):
        f.box(2.44,-1.478,15.59+.72*j,.132,.144,.104,'69656a')
    for x in (-4.57,-3.72):
        f.pipe((x,.43,17.24),(x,.43,23.94),.124,'52586b')
    for h in (11.08,14.88,18.68):
        f.pipe((3.006,-.22,h),(3.006,-1.023,h-.293),.025,'232737')
        f.box(3.006,-1.02,h-.29,.242,.169,.116,'303044')
    for i in range(7):
        z=13.18+i*1.17
        f.pipe((-6.48,-.45,z),(-5.96,-.45,z+.572),.031,'1b1c24')
        f.pipe((-5.96,-.45,z+.572),(-6.48,-.45,z+1.17),.031,'1b1c24')
    for u in (-6.48,-5.96):
        f.box(u,-.44,17.17,.091,.134,8.4,'1f2029')
    f.box(-6.56,1.318,17.26,.118,3.63,8.39,'343337')
    for h in (13.61,19.66):
        f.box(-5.96,.02,h,1.31,1.06,.113,'303044')
        f.box(-5.96,2.88,h,1.31,.16,.113,'303044')
        f.pipe((-6.49,-.39,h),(-5.282,.579,h+.469),.054,'272630')



def east_service(g):
    from street_blocks import Front
    from street_layout import frame
    g.group('东景 · 圆筒机房与检修风管')
    x,y=91.5,-2.68
    angle=-.817
    frame(g,x,y,angle=angle)
    g.group('东景 · 圆筒机房')
    g.tube((0,0,.02),(0,0,32),2.88,'5a5660',48)
    for lo,hi,r,c in ((15.47,16.28,3.113,'393742'),(16.29,16.709,3.013,'82797b'),
                      (16.68,17.48,3.14,'3d3842'),(17.453,17.547,3.03,'746f79'),
                      (7.15,7.32,2.934,'413f4d'),(24.32,24.48,2.914,'77727a')):
        g.tube((0,0,lo),(0,0,hi),r,c,48)
    f=Front(g,Random(321),0,-2.876)
    for h,w,d in [(18.55,1.75,.71),(7.4,1.46,2.1)]:
        f.box(-.66,.025,h,w,.227,d,'474350')
        f.strip(-.66,-.112,h,w-.13,d-.104,'979198')
        for j in range(3):
            f.strip(-.66,-.125,h+.113*j-.032,w-.397,.045,'726c77')
    # Access cabinet on the round tower, visible above the parked cars.
    f.box(.76,-.012,3.114,1.38,.304,1.57,'787579')
    for offset in (-.321,.321):
        f.box(.76+offset,-.164,3.123,.615,.073,1.411,'9b989b')
        f.box(.76+offset*.34,-.212,3.309,.046,.058,.221,'544d53')
    f.pipe((.627,-.203,2.324),(.627,-.203,1.965),.036,'605e64')
    # The corner roof and support fan behind the gold car are separate
    # from the full height service shaft. B145 sees the west elevation.
    frame(g,90.54,-7.016,angle=-1.384)
    g.group('东景 · 转角门廊与上层暖窗')
    f=Front(g,Random(316),0,0)
    f.box(0,.928,4.871,4.485,2.12,9.763,'30394d')
    for z in (1.812,4.194,6.87,8.942):
        f.windows(0,-.146,z,4.052,1.763,6,(1,4,5) if z==6.87 else (),True,True)
    f.box(0,-.63,4.876,5.987,2.329,.244,'383b4b')
    for i in range(6):
        f.box(0,-.571,5.045+i*.111,5.945-i*.174,2.344-i*.118,.107,'494a56')
    for i in (-1,1):
        f.pipe((i*.476,-1.434,.148),(i*.476,-1.434,4.923),.062,'777477')
        for h in (.92,1.74):
            f.pipe((i*.476,-1.434,2.4),(i*h,-1.434,4.802),.041,'434f62')
    f.box(0,-1.42,.076,2.952,.943,.172,'494b56')
    f.pipe((-.875,-1.851,.134),(-.875,-1.851,9.81),.069,'716868')
    f.pipe((-.875,-1.851,9.81),(-1.584,-1.851,10.53),.057,'766b6a')
    f.box(-1.73,-1.851,10.54,.69,.22,.124,'837577')
    f.box(-1.73,-1.851,10.461,.61,.188,.047,'cfbfb4')
    f.box(0,.866,9.844,4.694,2.38,.163,'676574')
    frame(g,90,3.48,angle=angle)
    g.group('东景 · 检修风管')
    f=Front(g,Random(322),0,0)
    f.box(0,1.855,3.218,4.012,5.25,6.435,'434753')
    f.box(0,2.322,8.334,3.56,3.216,6.461,'333848')
    f.box(0,1.91,5.921,4.121,5.434,.323,'636273')
    f.windows(0,-.796,1.734,3.623,1.987,4,(),True,True)
    f.gradient(0,-.804,4.245,3.625,1.306,'535970','393850')
    f.box(0,-.838,3.588,3.866,.203,.117,'7f8791')
    for i in range(6):
        f.box(0,-.827,5.37+i*.154,3.918,.161,.118,'595e6b')
    # The silver U bend occupies the right portion of the podium. Leave
    # the glazed offices at left visible from both intersecting streets.
    f.box(0,1.12,9.337,3.754,3.745,6.087,'353a4c')
    for k,h in enumerate((7.56,9.485,11.435)):
        f.windows(-.713,-.787,h,2.123,1.63,3,(0,1,2) if k==1 else (2,),True)
        f.corner(-1.89,1.223,-1).windows(0,0,h,3.348,1.643,4,(0,1) if k else (),True)
    f.box(1.207,-.54,11.65,1.69,.922,6.13,'444655')
    f.box(1.207,-.52,14.732,1.814,1.037,.174,'71737e')
    for i in range(9):
        f.box(1.192,-1.047,9.96+i*.166,1.324,.132,.086,'636774')
    for s in (-1,1):
        f.pipe((1.163+s*.542,-.54,14.813),(1.163+s*.542,-.54,18.14),.292,'89858a')
        for h in (14.96,15.88,17.96):
            f.pipe((1.163+s*.542,-.54,h),(1.163+s*.542,-.54,h+.112),.326,'5a5965')
    # Joined duct with a rounded return.
    from street_mesh import ring
    prev=None
    for i in range(21):
        a=tau*i/40
        row=[(1.163+(.542+.292*c)*cos(a),-.54+.292*s,18.14+(.542+.292*c)*sin(a)) for c,s in ring(12)]
        if prev:
            for j in range(12):
                g.face((prev[j-1],prev[j],row[j],row[j-1]),'95949b')
        prev=row
    frame(g,91.8,6.35,angle=angle)
    g.group('东景 · 面街窗带')
    f=Front(g,Random(381),0,0)
    f.box(0,2.6,14.33,4.32,5.24,28.66,'4d505e')
    for j in range(9):
        h=3.3+3.05*j
        f.box(0,-.107,h,4.44,.394,2.64,'454759')
        f.windows(0,-.345,h,3.57,1.53,4,(0,1,2,3) if j in (2,4,6) else (1,),True)
    frame(g)
