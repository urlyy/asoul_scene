"""West end of the cross street in 33. Dimensions in metres, Z up."""
from math import pi, sin, cos
from contextlib import contextmanager
from scene33_street_parts import g, b, r, line, post, trans, gradient, Front


class Riser(Front):
    """The cat lightboxes sit on a flush bronze shaft without a projecting canopy."""
    def entry(self, u, z, w, trim):
        self.box(u, -.08, z+1.664, w+.263, .194, 3.339, '242331')


def skyline_height(x, y, h, w, d):
    """Keep the roofline open behind the short white tower, retaining the lots."""
    if x < -63 and y < -84 and (-52-y-d*.5) < .56*(-x+w*.5):
        return min(h, 7.9+2.81*(.5+.5*sin(x*.419+y*.177)))
    return h


def volume(x, y, w, d, h, sides, low=.06):
    corners=[(x+w*s*.5,y+d*t*.5) for s,t in ((-1,-1),(1,-1),(1,1),(-1,1))]
    for j,(u,v) in enumerate(corners):
        a,f=corners[(j+1)%4]
        c=g.rgb(sides[j])
        base=c*.83+g.rgb('272e40')*.145
        g.face([(u,v,low),(a,f,low),(a,f,h),(u,v,h)],[base,base,c,c])
    g.face([(u,v,h) for u,v in corners],sides[2])
    g.face([(u,v,low) for u,v in reversed(corners)],sides[3])


@contextmanager
def raked_bays(slope, datum, offset=0.):
    # Rake the mullions through the storeys without tilting the floors.
    with trans(offset-slope*datum, 0, 0):
        basis, _ = g.frame
        basis[:,2] += basis[:,0]*slope
        yield


def landmark():
    # The leading edge is the surveyed top-right corner of the pale head.
    # The east elevation has two unequal bays. Its glazed return is wider
    # than the east elevation and ends at a shorter, offset stair tower.
    g.group('33 横街 · 蓝塔双开间及退台')
    with trans(-81,-51.07,0,pi/2-.533), raked_bays(.049,34.35,-.062):
        volume(-1.447,2.761,2.894,5.522,32.592,('263959','263d63','334769','293e5b'))
        for j in range(36):
            z=32.537-j*.896
            # Light-catching exposed slab edge and a dark spandrel beneath.
            reflect=.91+.08*cos(.482*j)+.058*sin(1.91*j)
            b(-1.451,-.021,z,2.978,.127,.116+.022*cos(1.63*j),g.rgb('a4b3c7')*reflect)
            b(-1.445,-.014,z-.096,2.868,.063,.067,'586885')
            b(.008,2.745,z-.031,.089,5.529,.12+.021*sin(.829*j),g.rgb('405778')*reflect)
            b(-1.476,5.514,z-.022,2.914,.094,.121,'657393')
            b(-2.905,2.744,z-.017,.091,5.514,.122,'5d7392')
            for a,w in ((-2.324,.942),(-.821,1.463)):
                lo=g.rgb('304464')*(1+.056*sin(j*2.4+a))
                hi=g.rgb('22334e')*(1+.132*cos(j*.86))
                if j>21:
                    lo=lo+g.rgb('1c2025')*(j-21)/14
                    hi=hi+g.rgb('16191e')*(j-21)/14
                gradient(a,-.024,z-.478,w,.624,lo,hi)
        for i,x in enumerate((-2.842,-1.681,-.012)):
            b(x,-.085,16.331,.133 if i!=1 else .171,.156,32.581,'adbcd2')
        for x in (-2.291,-.824):
            b(x,-.071,16.322,.051,.049,32.46,'455376')
        b(.021,2.501,16.241,.064,.087,32.407,'293e67')
        # Deep box over the left recess. The right bay has a rooftop
        # enclosure with five individually recessed louvres along the return.
        b(-2.269,.639,32.774,1.203,1.321,.406,'1d2d47')
        b(-2.367,.68,32.981,1.576,1.804,.136,'9aa7b8')
        b(-2.327,-.174,32.937,1.589,.128,.049,'dadeeb')
        b(-2.846,-.054,32.758,.105,.144,.422,'a7b7cf')
        b(-.831,2.617,33.431,1.687,5.279,1.838,'8e96a8')
        gradient(-.827,-.062,33.477,1.523,1.689,'8c95aa','c6c4c7')
        b(.024,2.64,33.429,.093,5.268,1.769,'465674')
        for j in range(5):
            v=.517+.946*j
            b(.076,v,33.434,.077,.585,.986,'242e47')
            b(.128,v+.234,33.427,.051,.089,.872,'767f92')
        for a in (-1.62,-.034):
            post(a,.026,34.319,1.254,.029,'465469',8)
        # Offset companion tower; its front edge projects beyond the return.
    with trans(-81,-51.07,0,pi/2-.533), raked_bays(.025,31.752,-.125):
        volume(.325,5.668,3.331,1.310,31.215,('2c4169','202f50','31405b','354360'))
        for j in range(36):
            z=31.131-j*.843
            glint=.72+.14*cos(.49*j)+.087*sin(1.61*j)
            b(.327,4.996,z,3.432,.123,.081+.015*sin(1.55*j),g.rgb('667b99')*glint)
            b(1.992,5.677,z-.007,.087,1.354,.084,g.rgb('445877')*glint)
            if j<9:
                b(1.163,4.924,z+.009,1.271,.067,.087-.003*j,
                  g.rgb('afbed0')*(.95-.049*j))
            b(.32,6.321,z-.041,3.343,.1,.113,'536483')
            b(-1.348,5.67,z-.028,.084,1.317,.094,'455879')
        for a in (.159,1.916):
            b(a,4.947,15.606,.116,.12,31.169,'495b7e')
        b(.323,5.644,31.461,3.384,1.441,.582,'9ca4b5')
        b(2.031,5.671,31.251,.125,1.359,.827,'394867')


def office(x,y,w,d,h,pitch,angle,frame,glass,cap,rooftop,divisions=2):
    # Four independently shaded curtain walls and exposed slab returns.
    with trans(x,y,0,pi/2+angle):
        c=g.rgb(glass)
        s=g.rgb(frame)
        volume(0,0,w,d,h,(c,c*.695,c*.811,c*.752))
        for j in range(int(h/pitch)):
            z=h-.062-j*pitch
            b(0,-d/2-.012,z,w+.101,.106,pitch*.16,s)
            b(0,d/2+.013,z-.013,w+.087,.099,pitch*.137,s*.82)
            for side in (-1,1):
                b(side*(w/2+.009),0,z+.011*side,.097,d+.033,pitch*.157,s*.765)
        for j in range(divisions+1):
            a=w*(j/divisions-.5)
            b(a,-d/2-.053,h*.5,.117,.12,h+.011,s*.961)
        for sign in (-1,1):
            b(sign*w/2,d/2,h*.5,.131,.132,h+.061,s*.786)
        b(0,0,h+rooftop*.5,w+.041,d+.046,rooftop,cap)
        b(-w*.186,.15,h+rooftop+.096,w*.359,d*.661,.226,g.rgb(cap)*.89)


def neighbours():
    g.group('33 横街 · 白色双翼楼与弧面住宅')
    # White slab to the left with two returns and dark horizontal glazing.
    office(-108.421,-72.576,3.517,4.946,20.537,.558,-.456,
           'e2e9e4','30445c','bab5aa',.448,2)
    office(-111.441,-71.353,2.141,3.227,20.039,.559,-.393,
           'd9dee2','455570','cfc4b5',.637,1)
    with trans(-108.421,-72.576,0,pi/2-.456):
        # The parapet falls along the glazed return. Its soffit meets the
        # narrow projecting piers on either side of the paired windows.
        x0,x1=-1.807,1.814
        cap=[(x0,-2.536,22.557),(x1,-2.536,22.331),
             (x1,2.549,21.217),(x0,2.549,21.443)]
        g.face(cap,'e4dac7')
        for i,(x,y,h) in enumerate(cap):
            u,v,k=cap[(i+1)%4]
            g.face([(x,y,20.896),(u,v,20.896),(u,v,k),(x,y,h)],
                   ('d6c8ae','b5a995','837e7c','c2beb6')[i])
        b(-.103,-2.574,21.755,1.679,.127,.316,'a0988b')
        for i in (-1,1):
            b(i*1.743,-2.517,10.639,.172,.362,21.302,'e0e0d9')
            b(i*1.793,1.854,10.437,.126,.134,20.897,'c3cbd1')
        for j in range(36):
            b(1.861,.092,20.49-j*.558,.088,4.964,.089,'c8c5b7')
    # The smaller cream residential building has a rounded parapet, a
    # notch at the front and deep balcony slabs on the nearer half.
    # Three successively smaller roof sections behind the round parapet.
    office(-101.261,-63.206,2.668,3.414,13.989,.513,-.31,
           '8992a6','364462','434d63',.267,1)
    with trans(-101.261,-63.206,0,pi/2-.31):
        b(.201,-.07,14.956,2.031,2.634,1.574,'303e5a')
        b(.522,-.165,15.862,1.433,1.966,.381,'3a455c')
        for i in range(4):
            b(.188,-1.416,14.342+i*.426,2.102,.097,.069,'7d8392')
            b(1.245,-.051,14.337+i*.426,.086,2.659,.064,'585f74')
        b(.451,.054,16.126,1.039,1.507,.24,'30394c')
        post(.312,-.168,16.192,.587,.04,'626c78')
    with trans(-96.293,-60.927,0,1.07):
        def ring(t,rad,z):
            return rad*cos(t),rad*sin(t),z
        for i in range(24):
            a,t=i*pi/12,(i+1)*pi/12
            sun=.826+.166*cos(a+pi/2)
            def strip(r0,r1,h0,h1,col):
                g.face([ring(a,r0,h0),ring(t,r0,h0),ring(t,r1,h1),ring(a,r1,h1)],
                       g.rgb(col)*sun)
            strip(2.491,2.491,.033,11.107,'3d4f69')
            for j in range(16):
                h=11.103-.623*j
                rad=2.619+(.135 if 13<=i<20 else 0)
                strip(2.489,rad,h-.178,h-.153,'8991a1')
                strip(rad,rad,h-.153,h,'e6dcca' if 13<=i<20 else 'a9abb4')
                strip(rad,2.489,h,h+.007,'b7b7bd')
            strip(2.587,2.587,11.073,12.952,'e2d2bc' if i>=15 else '777c91')
            g.face([(0,0,12.952),ring(a,2.587,12.952),ring(t,2.587,12.952)],'d8cabb')
        b(.079,-2.607,5.627,.233,.296,11.118,'dbd3bd')
        b(.119,.059,13.196,1.184,1.314,.494,'484959')
        post(.202,.203,13.32,1.257,.038,'4c505e')
    office(-111.267,-56.867,5.012,4.248,11.094,1.31,-.336,'9ba4ae','5d748b','868698',.719,1)
    office(-93.172,-55.392,2.029,2.966,11.294,.891,-.178,'b1a7a4','a49996','867884',.372,1)
    b(-92.76,-55.328,11.887,1.243,1.467,.583,'525564')
    # Tall slate neighbour and second, more distant setback tower on the right.
    office(-104.071,-44.381,3.328,3.728,20.872,.561,-.347,'78859f','323f59','414b62',.757,1)
    office(-108.734,-42.161,3.217,4.318,18.343,.63,-.333,'68728a','354862','434d60',.472,1)
    b(-102.9,-44.072,21.772,.971,.888,.594,'7f8290')
    post(-103.127,-43.987,21.941,.653,.106,'d4cebd',8)
    office(-90.84,-34.941,3.157,4.738,27.116,.918,-.448,'9cabc2','354764','9fabb8',1.351,2)
    # Several warm, narrow uprights and a stepped plant room in the west.
    office(-94.886,-71.995,3.343,3.226,13.189,.601,-.294,'a7a3a2','827e80','968c86',.286,3)
    for j in range(4):
        b(-92.773,-72.65+.619*j,7.167,.279,.229,14.333-.315*j,'eadec3')
    # The low gold finial and three ribs are in front of the taller white slab.
    with trans(-92.406,-71.661,0,pi/2-.284):
        for j in (-1,1):
            b(j*.657,-.177,6.877,.152,.368,13.852,'f1dda9')
            b(j*.431,-.243,7.133,.088,.167,14.245,'d8bf8e')
        b(0,-.069,13.497,1.172,.726,1.215,'b79d78')
        g.ball(0,-.281,14.028,.576,.457,.816,'cfb882',18,11)
        g.ball(.052,-.496,13.905,.439,.331,.681,'748082',14,9)
        b(0,-.695,13.048,.117,.176,1.536,'e0cca4')
    office(-91.382,-85.692,4.162,6.773,22.336,1.849,-.261,'b3b3ba','5c6577','c2bdb6',1.373,3)
    b(-90.134,-85.467,23.831,3.364,2.782,2.592,'9d9992')
    b(-88.332,-85.301,23.739,.328,1.834,2.378,'545765')
    # The ridge slabs form one continuous skin. Each cross-section is
    # shared with the next cell, including the seam below the green crest.
    def ridge(x, width, y, spacing, heights, rock, grass, thickness):
        left,right=x-width*.5,x+width*.5
        def profile(i):
            t=y+i*spacing
            h=heights[i]
            return [(left,t,-.07),(right,t,-.07),
                    (right,t,h-thickness),(right,t,h+thickness),
                    (left,t,h+thickness),(left,t,h-thickness)]
        p=profile(0)
        for i in range(len(heights)):
            if i:
                q=profile(i)
                c=rock[(i-1)%len(rock)]
                for j,shade in enumerate((c,c,grass,grass,grass,c)):
                    k=(j+1)%6
                    g.face([p[j],p[k],q[k],q[j]],shade)
                p=q
            if i==0 or i==len(heights)-1:
                for ids,shade in (((0,1,2,5),rock[0]),((5,2,3,4),grass)):
                    g.face([p[j] for j in (ids if not i else ids[::-1])],shade)
    ridge(-121.562,2.537,-80.966,.452,
          [15.314+.216*sin((i-.5)*.49)-.112*abs(i-10.5) for i in range(28)],
          ('81888e','888e92','888e92'),'5b7460',.226)
    ridge(-133.712,6.859,-89.905,1.81,
          [12.923-.187*abs(j-5.5) for j in range(12)],('797f86',),'5f7664',.164)


def yard():
    g.group('33 横街 · 暗仓弧檐和施工挡墙')
    # Ribbed wall across the service yard, with conduit and junction boxes.
    b(-30.582,-53,1.483,.966,20.347,3.011,'343543')
    b(-30.547,-53,3.029,1.109,20.402,.114,'4a4b58')
    with trans(-30.095,-53,0,pi/2):
        for i in range(35):
            b(0,-.019,.113+i*.081,19.851,.034,.016,'3c3d4b')
        def pipe(points):
            line([(a,-.126,h) for a,h in points],.036,'6c6c76',8)
        pipe([(-6.5,2.218),(-1.956,2.218),(-1.828,2.117),(-1.783,1.697),
              (-1.677,1.566),(2.846,1.566),(2.987,1.464),(3.024,.211)])
        pipe([(.952,1.535),(.98,1.803),(1.108,1.916),(4.148,1.916),(4.27,2.031),(4.35,2.711)])
        b(4.362,-.132,2.734,.378,.264,.451,'585a65')
        for k in range(4):
            b(4.154+.15*k,-.117,.67,.109,.19,.297,'242733')
    # A cluster of narrow vent lines at the right hand end of the barrier.
    for j in range(4):
        post(-29.754,-48.302+j*.221,.095,.826,.042,'595f65')
        b(-29.75,-48.302+j*.221,.946,.171,.165,.121,'282832')
    # Rounded shed end at screen left. Its curved roof is fully closed.
    with trans(-24.622,-62.478,0,pi/2):
        b(-2.971,.216,2.154,6.779,7.766,4.341,'1b2a3a')
        def pt(a,v):
            return .412+2.48*sin(a),v,4.289+2.411*cos(a)
        for j in range(16):
            a,t=j*pi/32,(j+1)*pi/32
            g.face([pt(a,-3.634),pt(t,-3.634),pt(t,4.068),pt(a,4.068)],'202e3c')
            for v in (-3.634,4.068):
                g.face([(.39,v,4.234),pt(a,v),pt(t,v)],'1a2938')
        b(1.635,.218,2.123,2.514,7.71,4.298,'1b2938')
        b(-2.962,.216,5.451,6.754,7.729,2.495,'1b293a')
    b(-25.791,-42.994,2.697,6.995,9.501,5.402,'283042')
    b(-25.76,-42.86,5.445,7.047,9.541,.139,'454b58')
    for x in (-23.17,-26.134,-28.019):
        b(x,-47.719,2.634,.192,.18,5.169,'232b3e')
    for x in (-25.66,-24.29,-22.86):
        b(x,-47.848,2.611,.83,.187,.361,'3d4658')
        gradient(x,-47.957,2.605,.764,.296,'242735','1d2433')


def return_wall():
    # Six full rows of narrow punched windows continue around the corner
    # carrying the four feline signs. A deeper solid core masks the canopy.
    g.group('33 横街 · 暗色高窗楼')
    with trans(-15.636,-61.044,0,pi+.0985,width=1.568,height=1.138):
        b(.012,1.203,8.972,17.887,2.517,17.963,'1d2739')
        b(.073,1.198,18.014,17.909,2.577,.186,'242c40')
        b(5.916,6.852,8.921,6.056,9.85,17.872,'1d293a')
        for j in range(7):
            a=-7.593+j*2.498
            b(a,-.079,8.941,1.281,.101,17.613,'1b2436')
            for i in range(6):
                z=1.683+i*2.802
                light=(12*i+7*j)%17
                b(a,-.147,z,1.146,.087,2.416,'162032')
                for h in (-1,1):
                    x=a+h*.251
                    lo,hi=('253447','49536a') if h<0 else ('212d45','3b465e')
                    if light in (2,4,14) and h==1:
                        lo,hi='a0878b','f9deca'
                    if light==8 or light==6 and h<0:
                        lo,hi='51465d','a494b0'
                    gradient(x,-.198,z,.434,2.226,lo,hi)
                b(a,-.238,z+.569,1.066,.086,.062,'242b3d')
                b(a,-.236,z+.161,.058,.085,2.034,'1c2737')
            b(a+1.037,-.123,8.94,.139,.199,17.751,'182135')
        # Slender edge trim and a recessed bronze return.
        b(-8.834,-.129,8.863,.163,.197,17.698,'161a28')
    with trans(-10.518,-59.548,0,pi):
        b(-8.598,.273,10.055,.628,1.022,20.126,'1c2334')
        b(-10.667,.542,15.102,3.921,1.131,8.861,'37252e')
        b(-10.876,-.079,14.079,3.446,.194,.132,'251c26')
        b(-10.921,-.069,16.046,2.041,.159,2.342,'242031')
        gradient(-10.921,-.151,16.046,1.882,2.169,'3c3947','615a68')
        for i in range(3):
            a=-11.083+.551*i
            b(a,-.168,12.154+.189*i,.273,.216,.126,'49424d')


def vista():
    landmark()
    neighbours()
    yard()
    return_wall()
