"""Night planting for 26. Local coordinates of the two crowns are relative
to each tree pit. Every flower centre lies on its own three-dimensional twig.
"""
from math import cos, sin, sqrt, tau
from random import Random


def plus(a, b):
    return (a[0]+b[0], a[1]+b[1], a[2]+b[2])


def scale(p, k):
    return (p[0]*k, p[1]*k, p[2]*k)


def mix(a, b, k):
    return plus(scale(a, 1-k), scale(b, k))


def unit(p):
    return scale(p, 1/sqrt(sum(t*t for t in p)))


def frame(axis):
    x, y, z = unit(axis)
    u, v, _ = unit((-y, x, 0)) if x or y else (1, 0, 0)
    return (u, v, 0), (-z*v, z*u, x*v-y*u)


def bark(g, origin, path, n=10):
    """Sweep curved, tapered wood with a mild green bounce near the bollard."""
    base = len(g.points)
    for j, (x, y, z, r) in enumerate(path):
        p = plus((x, y, z), origin)
        a, b = path[max(0, j-1)], path[min(j+1, len(path)-1)]
        normal = unit(plus(b, scale(a, -1)))
        # Parallel projection of the previous meridian keeps the bark continuous.
        if not j:
            u, v = frame(normal)
        else:
            u = unit(plus(u, scale(normal, -sum(t*s for t, s in zip(u, normal)))))
            i, k, l = normal
            v = (k*u[2]-l*u[1], l*u[0]-i*u[2], i*u[1]-k*u[0])
        for i in range(n):
            q = tau*i/n
            vec = plus(scale(u, cos(q)), scale(v, sin(q)))
            g.points.append(plus(p, scale(vec, r*(1+.04*sin(5*q+z)))))
            if j:
                lo = base+(j-1)*n
                a, b = lo+(i-1)%n, lo+i
                green = max(0, 1.2-z)*max(0, .55-.45*vec[0]) if p[0] > 0 else 0
                c = (24, 22+10*green, 26+green)
                shade = .93+.08*vec[2]-.08*vec[1]-.09*vec[0]+.035*sin(7*q-z)
                g.face((a, b, b+n, a+n), scale(c, shade), False)
    g.face(tuple(range(base,base+n))[::-1], '17161a', False)
    g.face(tuple(range(len(g.points)-n,len(g.points))), '1b191e', False)


def stem(g, a, b, r, c):
    u, v = frame(plus(b, scale(a, -1)))
    k = len(g.points)
    for p, size in ((a, r), (b, r*.42)):
        for i in range(3):
            g.points.append(plus(p, plus(scale(u, size*cos(i*tau/3)), scale(v, size*sin(i*tau/3)))))
    for i in range(3):
        m, n = k+i, k+(i+1)%3
        g.face((m, n, n+3, m+3), c, False)


def direction(rand):
    a, z = rand(0, tau), rand(-1, 1)
    r = sqrt(1-z*z)
    return (r*cos(a), r*sin(a), z)


def flower(g, rand, p, color):
    axis = direction(rand)
    u, v = frame(axis)
    radius, phase = rand(.017, .038), rand(0, tau)
    c = scale(color, rand(.83, 1.18))
    k = len(g.points)
    g.points.append(p)
    for i in range(10):
        a = phase+i*tau/10
        r = radius*(.79 if i%2 else 1)
        vec = plus(scale(u, cos(a)), scale(v, sin(a)))
        g.points.append(plus(p, plus(scale(vec, r), scale(axis, r*(.26 if i%2 else .43)))))
    for i in range(5):
        # One folded quad per lobe. Each meets its neighbours at the receptacle.
        m = k+2*i
        g.face((k, m if i else k+10, m+1, m+2), c, False)


def cluster(g, rand, start, end, radius):
    """Fork each guide branch into sprays, keeping the airy spaces between them."""
    stem(g, start, end, .009, '392134')
    for k in range(6):
        base = mix(start, end, 1-k*.09)
        tip = plus(base, scale(direction(rand), radius*rand(.38,.77)))
        stem(g, base, tip, .004, '5e3051')
        color = scale((121, 62, 106), rand(.88,1.11))
        for j in range(5):
            a = mix(base, tip, 1-j*.15)
            b = plus(a, scale(direction(rand), rand(.13,.27)))
            stem(g, a, b, .002, '6c365d')
            for i in range(11):
                flower(g, rand, mix(a, b, (i+1)/11), color)


# The fork of the eastern tree is visible in the wide view at 00:54. Keep
# its connecting limbs exposed between the two lower lobes of the crown.
EAST = [
    [(0,0,-.04,.111),(.006,0,.15,.102),(-.008,.015,.48,.088),(.005,.01,.72,.084),
     (.086,.015,1.08,.076),(.11,.04,1.33,.07),(.158,.03,1.52,.075),(.302,0,1.74,.08),
     (.345,-.02,1.96,.08),(.41,-.02,2.14,.084),(.56,-.04,2.27,.062),(.8,-.09,2.32,.057),
     (.97,-.15,2.39,.053),(1.16,-.14,2.61,.037),(1.34,-.1,2.68,.022),(1.5,-.03,2.88,.011)],
    [(.408,-.02,2.14,.063),(.46,.07,2.36,.052),(.6,.11,2.51,.043),(.82,.12,2.56,.039),
     (1.08,.1,2.65,.023),(1.23,.1,2.87,.012)],
    [(.81,.12,2.56,.038),(.7,.18,2.79,.026),(.67,.21,3.05,.019),(.88,.21,3.33,.015)],
    [(.7,.18,2.79,.02),(.54,.2,3.01,.015),(.29,.23,3.2,.009)],
    [(.44,.07,2.34,.037),(.27,.11,2.65,.03),(.2,.17,2.91,.024),(-.03,.24,3.25,.017)],
    [(.41,-.02,2.14,.036),(.35,-.2,2.3,.023),(.28,-.35,2.58,.011)],
    [(.8,-.09,2.32,.024),(.79,-.23,2.55,.017),(.67,-.48,2.96,.008)],
    [(.96,-.14,2.39,.019),(1.23,-.06,2.35,.014),(1.37,-.02,2.28,.008)],
]

EAST_CROWN = [
    (0,(1.55,.06,3.16)), (0,(1.66,-.26,2.96)), (0,(1.77,.18,3.56)),
    (1,(1.52,.55,3.1)), (1,(1.25,.08,3.32)), (1,(1.53,-.28,3.68)),
    (2,(1.14,.08,3.98)), (2,(1.22,.46,3.92)), (2,(.87,-.05,4.24)),
    (2,(.71,.1,3.74)), (2,(.73,.53,3.49)), (2,(1.55,.02,4.21)),
    (3,(.02,.48,3.46)), (3,(.32,-.04,3.49)), (3,(.15,.59,3.82)),
    (4,(-.46,.22,3.24)), (4,(-.5,-.23,3.03)), (4,(-.04,-.31,3.45)),
    (4,(-.08,.36,3.02)), (4,(-.24,.08,3.62)),
    (5,(.28,-.54,2.47)), (5,(.13,-.57,2.88)), (5,(.26,-.39,2.32)),
    (6,(.48,-.75,3.35)), (6,(.86,-.6,3.62)), (6,(1.28,-.51,3.34)),
    (7,(1.25,-.12,2.48)), (7,(1.4,.24,2.64)),
    (5,(.37,-.72,2.94)), (1,(1.13,-.24,3.08)), (2,(.52,.29,3.3)),
    (4,(-.54,.46,3.37)), (3,(.06,-.24,3.02)),
]

WEST = [
    [(0,0,-.035,.086),(.008,0,.23,.076),(.02,.02,.55,.067),(.044,.03,.85,.064),
     (.02,.01,1.09,.063),(-.04,.04,1.39,.058),(-.046,.03,1.62,.059),(-.006,0,1.82,.046),
     (.08,-.02,2.04,.034),(.15,-.07,2.31,.023),(.16,-.09,2.63,.012)],
    [(-.046,.03,1.62,.043),(-.15,.13,1.94,.036),(-.2,.15,2.15,.028),(-.38,.14,2.31,.019),
     (-.46,.06,2.56,.013)],
    [(-.006,0,1.82,.036),(.17,.09,1.93,.024),(.42,.08,2.12,.011)],
    [(-.15,.13,1.94,.027),(-.39,.17,2.03,.021),(-.58,.15,2.19,.013)],
    [(.08,-.02,2.04,.022),(-.08,-.24,2.27,.016),(-.15,-.46,2.48,.009)],
]
WEST_CROWN = [
    (0,(.45,-.18,2.89)), (0,(.1,.16,3.13)), (0,(.24,.12,2.68)),
    (0,(.12,-.45,2.95)), (0,(.15,.57,2.91)),
    (1,(-.56,.38,2.87)), (1,(-.9,.26,2.8)), (1,(-.87,-.08,2.57)),
    (1,(-.45,-.1,3.13)), (1,(-.29,.36,3.2)), (1,(-.6,-.48,2.79)),
    (2,(.47,.02,1.97)), (2,(.65,-.16,2.4)), (2,(.6,.42,2.53)), (2,(.39,.27,2.21)),
    (3,(-.81,.04,2.1)), (3,(-.62,-.1,1.94)), (3,(-.91,.49,2.31)),
    (4,(-.16,-.51,2.61)), (4,(.17,-.57,2.54)), (4,(-.4,-.59,2.2)),
    (2,(.32,.21,1.9)), (1,(-.26,.28,2.31)), (3,(-.54,.09,2.19)),
]


def hedge(g, rand):
    for x, height in ((4.81,.4), (5.15,.31), (5.5,.46), (5.81,.39)):
        for j in range(105):
            r = sqrt(rand(0,1))
            t = j*2.4
            a = (x+.16*r*cos(t),-1.38+.12*r*sin(t),0)
            b = (x+.31*r*cos(t),-1.38+.25*r*sin(t),height*sqrt(1-r*r)+rand(.02,.13))
            stem(g,a,b,.008,'19221c')
            for i in range(13):
                p = mix(a,b,1-i/14)
                u,v,_ = direction(rand)
                mid = plus(p,(.04*u,.04*v,rand(-.01,.055)))
                side = (-.023*v,.023*u,.004)
                tip = plus(mid,(.05*u,.05*v,.018))
                c = scale((25,43,30),rand(.72,1.21)*(.73+.72*p[2]))
                g.quad((p,plus(mid,side),tip,plus(mid,scale(side,-1))),c)


def build(g):
    rand = Random(26054).uniform
    g.group('路边树木')
    for label, x, paths, crown in [('东',2.72,EAST,EAST_CROWN), ('西',-4.85,WEST,WEST_CROWN)]:
        origin = (x,-1.38,0)
        if paths is EAST:
            # Leave the wall light visible just inside the crook of the trunk.
            def bend(u,v,h,*r):
                return (u+.235*max(0,min(1,(h-.46)/1.4,(3.4-h)/1.23)),v,h,*r)
            paths = [[bend(*p) for p in limb] for limb in paths]
            crown = [(i,bend(*p)) for i,p in crown]
        for path in paths:
            bark(g, origin, path)
        g.finish(label+'侧樱花树干')
        for j, end in crown:
            cluster(g, rand, plus(origin,paths[j][-1]), plus(origin,end), .36)
        g.finish(label+'侧樱花枝簇')
    hedge(g,rand)
    g.finish('路缘灌木')
