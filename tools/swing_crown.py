"""Crossed trestles, doubled rope slings and ivy for the 28 overhead rail."""
from math import sin, cos, pi, sqrt
import numpy as np

SOFFIT = 3.141
TOP = SOFFIT + .197
END = 1.584
EYE = SOFFIT - .041
YOKE = 2.163


def trestle(beam, s, r, foot, span):
    # The near foot slopes past the far foot. Offset the two timber axes
    # laterally by the board width at the lap, leaving the beam in the fork.
    tip = 3.655 if r > 0 else 3.588
    beam('Trestle', (s*foot, r*(span+.020), -.043),
         (s*(1.296 if r>0 else 1.45), r*(span-.476*tip), tip), .129, .116)


def rail(beam):
    beam('Crown', (-END,0,SOFFIT+.079), (END,0,SOFFIT+.079), .192,.158)
    beam('Capping', (-END+.02,0,TOP-.020), (END-.02,0,TOP-.020), .181,.042)


def suspension(grid,tube,X):
    # A bronze eye lies in the YZ plane. The pale twist passes through the
    # aperture, bends over its lower edge and returns to the same seat cap.
    bronze = np.array([142,98,75])
    tube('Eye stud',(X,0,EYE+.018),(X,0,SOFFIT+.01),.011,bronze)
    tube('Bearing washer',(X,0,SOFFIT-.006),(X,0,SOFFIT+.002),.022,bronze)
    def eye(u,v):
        a,b = u*2*pi,v*2*pi
        n = np.array([cos(b),sin(b)*cos(a),sin(b)*sin(a)])
        c = np.array([X,.026*cos(a),EYE+.026*sin(a)])
        return c+.008*n,bronze*(.70+.28*max(0,n[2]-n[1])+.63*max(0,n@[-.35,-.9,.26])**14)
    grid('Bronze eye',36,10,eye)

    # Two lengths converge very slightly toward the small square shoe.
    radius,base = .032,.0165
    apex = EYE-.006
    height = apex-radius-YOKE
    leg = sqrt(height**2+(radius-base)**2)
    total = 2*leg+pi*radius
    def section(t):
        if leg <= t < total-leg:
            a = (t-leg)/radius
            return np.array([X-radius*cos(a),0.,apex-radius+radius*sin(a)]), np.array([-cos(a),0.,sin(a)])
        side = -1 if t < leg else 1
        h = (t if side == -1 else total-t)/leg
        return np.array([X+side*(base+(radius-base)*h),0.,YOKE+h*height]), np.array([side*height/leg,0.,-(radius-base)/leg])
    # Each continuous length is made up of three helical lays. Keep sampling
    # fixed in metres along the turn so the weave never flattens at the eye.
    for j in range(3):
        def strand(u,v):
            t = total*v
            center,across = section(t)
            a = 2*pi*(t/.062+j/3)
            b = u*2*pi
            out = across*cos(a)+np.array([0.,sin(a),0.])
            tangent = across*sin(a)-np.array([0.,cos(a),0.])
            n = out*cos(b)+tangent*sin(b)
            pos = center+.00625*out+.0060*n
            lum = .69+.19*cos(b)+.32*max(0.,n@[-.28,-.84,.46])
            lum *= 1-.25*max(0.,(pos[2]-2.86)/.25)**2
            return pos,np.array([168,197,216])*lum
        grid('Twisted sling',8,416,strand)
    for s in (-1,1):
        x = X+s*base
        tube('Rope socket',(x,0,YOKE-.003),(x,0,YOKE+.009),.015,[185,147,96],20)


def canopy():
    # Stems follow shallow arches on the rail. Individual lobed leaves form
    # the silhouette, including the open trailing shoots beyond either end.
    rng = np.random.default_rng(8128)
    sprigs = []
    def shoot(a,b,lift,count,size,matched=False):
        phase = rng.uniform(0,2*pi)
        axis = b-a
        p = a
        for i in range(count):
            t = (i+1)/count
            if matched and i<count-1: t += .32*sin(phase+4*i)/count
            q = a+axis*t+sin(pi*t)*np.array([.019*sin(phase+4*t),.024*cos(phase+4*t),lift])
            leaves = []
            for side in (-1,1):
                turn = phase+(i*.51 if not matched else i*.29)+pi*(side>0)+rng.uniform(-.38,.38)
                tilt = rng.uniform(-.45,1.10) if not matched else rng.uniform(-1.13,.43)
                length = rng.uniform(.76,1.17)*size*(1-.21*t)
                d = np.array([cos(turn)*cos(tilt),sin(turn)*cos(tilt),sin(tilt)])
                twist = rng.uniform(-1.25,1.25)
                right = np.array([-sin(turn),cos(turn),0.])
                w = right*cos(twist)+np.cross(d,right)*sin(twist)
                leaves.append((q,d*length,w*length*rng.uniform(.36,.57)))
            sprigs.append((p,q,leaves))
            p = q

    for i in range(145):
        x = rng.uniform(-1.58,1.58)
        y = rng.uniform(-.081,.081)
        p = np.array([x,y,TOP-.018])
        q = p+[rng.uniform(-.145,.145),rng.uniform(-.146,.146),rng.uniform(.094,.238)]
        shoot(p,q,rng.uniform(.0,.079),rng.integers(6,10),rng.uniform(.049,.092))
    for s in (-1,1):
        for i in range(11):
            p = np.array([s*rng.uniform(1.40,1.55),rng.uniform(-.073,.073),TOP-.012])
            q = p+[s*rng.uniform(.17,.39),rng.uniform(-.17,.17),rng.uniform(-.14,.18)]
            shoot(p,q,.12,10,rng.uniform(.06,.096),True)
    # Fill the gaps just above the lip. The ends curl around the uprights.
    for x in np.linspace(-1.49,1.49,59):
        a = np.array([x, rng.uniform(-.08,.074), TOP-.014])
        lateral = rng.choice([-1,1])
        b = a+[lateral*rng.uniform(.045,.19),rng.uniform(-.125,.08),rng.uniform(.04,.155)]
        shoot(a,b,.074,6,rng.uniform(.066,.088))
    for sign in (-1,1):
        for h in range(7):
            x = sign*(1.31+rng.uniform(-.11,.12))
            a = np.array([x,-.052,TOP-.02])
            b = np.array([sign*1.31,-.29-rng.uniform(.067,.14),TOP+rng.uniform(.04,.194)])
            # Climb the exposed outer edge before turning over the post.
            joint = np.array([sign*1.438,-.27,TOP+rng.uniform(.05,.114)])
            shoot(a,joint,.09,6,.063)
            shoot(joint,b,.037,7,rng.uniform(.052,.079))
            if h%3==0:
                shoot(b,b+[-sign*.091,-.023,-.097],.026,4,.057,True)
    for x,side,drop in [(-1.075,-1,.088),(-.83,-1,.059),(-.596,-1,.123),
                        (-1.210,1,.232),(-.32,1,.161),(.295,1,.172),(.587,1,.222),(1.11,1,.129)]:
        a = np.array([x,.084*side,TOP-.007])
        knee = a+[.032,.125*side,.05]
        shoot(a,knee,.055,5,.063)
        dx = rng.uniform(-.105,.115)
        if side > 0:
            dx += .09*np.sign(dx)
        shoot(knee,knee+[dx,side*.022,-drop-.044],.03,8,rng.uniform(.048,.064),True)
    # Stagger a low, finer layer in the centre of the foliage.
    for x in np.linspace(-1.18,1.18,36):
        p = np.array([x, rng.uniform(-.074,.069), TOP-.013])
        q = p+[rng.uniform(-.153,.153),rng.uniform(-.093,.093),rng.uniform(.153,.214)]
        shoot(p,q,.046,7,rng.uniform(.054,.079))
    return sprigs


def foliage(make_mesh,sprigs):
    vertices,faces,colors,uv = [],[],[],[]
    rng = np.random.default_rng(163)
    for a,b,leaves in sprigs:
        k = len(vertices)
        # Triangular stem avoids an edge-on flat strip disappearing in side view.
        for p in (a,b):
            for j in range(3):
                angle = j*2*pi/3
                vertices.append(p+.0028*np.array([cos(angle),sin(angle),sin(angle+.9)]))
                colors.append([69,80,32])
                uv.append((0.,0.))
        for j in range(3):
            h = (j+1)%3
            faces.append((k+j,k+h,k+h+3,k+j+3))
        for p,d,w in leaves:
            k = len(vertices)
            n = np.cross(d,w)
            n /= np.linalg.norm(n)
            if n[2]<0: n = -n
            exposed = np.clip((p[2]-TOP)*4.8+abs(p[1])*2.3+max(0,abs(p[0])-1.52)*4.7,.07,1.)
            light = .45+.26*exposed+.47*max(0.,n@[-.18,-.62,.73])
            light *= rng.uniform(.58,1.14)
            tint = np.array([rng.uniform(38,83),rng.uniform(105,157),rng.uniform(27,59)])*light
            if p[2]<TOP: tint *= 1.22
            # Small basal lobes, notched sides and a curled pointed tip.
            for j,(t,width) in enumerate([(0,.07),(.15,.74),(.36,.96),(.47,.55),(.61,.69),(.79,.33),(1.,.012)]):
                for side in (-1,0,1):
                    bend = (.003-.007*abs(side))*sin(pi*t)-.013*t*t
                    vertices.append(p+t*d+width*side*w+bend*n)
                    colors.append(tint*(.65+.37*t+.11*side+.16*(side==0)))
                    uv.append((.5+.48*side*width,.01+.98*t))
                if j:
                    for i in (0,1):
                        r = k+(j-1)*3+i
                        faces.append((r,r+1,r+4,r+3))
    make_mesh('Ivy',vertices,faces,colors,'veins',uv)


def veins(temp):
    import cv2
    rng = np.random.default_rng(771)
    y,x = np.indices((256,256),dtype='f')/255.
    dist = abs(x-.5)
    shade = 221+32*np.exp(-(dist/.012)**2)
    for t in (.13,.26,.41,.56,.69,.8):
        shade += 21*np.exp(-((y-t-.46*dist-.6*dist**2)/.008)**2)
    shade += cv2.resize(rng.standard_normal((24,24),dtype='f'),(256,256))*9
    shade += rng.standard_normal(x.shape,dtype='f')*4
    img = np.uint8(np.clip(shade,0,255))
    cv2.imencode('.jpg',img,[1,95])[1].tofile(str(temp/'veins.jpg'))
