"""33. Street fittings with the original dimensions, colour ramps and flyer UVs."""
from math import cos, pi, sin
from street_east import Wall


def compressor(f, x, z, twin=False, back=-.22):
    """The deep vent rims are separate from the condenser housing."""
    b = f.box
    b(x, back-.16, z, 1.20, .37, .89, '645f60')
    b(x, back-.19, z-.462, 1.24, .425, .05, '302c32')
    for dx in (-.445, .445):
        b(x+dx, back-.17, z-.52, .052, .39, .07, '484247')
    if twin:
        b(x-.34, back-.353, z, .325, .02, .735, '302d34')
        for i in range(6):
            b(x-.478+.055*i, back-.367, z, .017, .02, .73, '605457')
    for dz in ((-.205, .205) if twin else (0,)):
        u, h, r = x+(.138 if twin else .045), z+dz, (.177 if twin else .315)
        for d, radius, color in ((.37, r, '373339'), (.382, r*.84, '211e27'),
                                 (.406, r*.26, '625b5d')):
            f.pipe([(u, back-d+.045, h), (u, back-d, h)], radius, color, 20)
        for i in range(7):
            a = i*2*pi/7
            f.g.face([f.p(u+r*s*cos(a+t), back-.39, h+r*s*sin(a+t))
                      for s, t in ((.17, 0), (.69, .32), (.8, .58), (.22, .41))],
                     '332f36')
        for i in range(5):
            y = .238*(i-2)
            span = r * (.7-y*y)**.5
            b(u, back-.415, h+r*y, 2*span, .011, .012, '29252a')


def awning(f, x, width, colors):
    # The three curved glass panels fit between four tubular ribs.
    arc = [(x, -.14-.565*sin(i*pi/14), 2.758+.532*cos(i*pi/14)) for i in range(8)]
    for i in range(3):
        a, b = x + width*(i/3-.5), x + width*((i+1)/3-.5)
        for j, ((_, d, z), (_, dd, zz)) in enumerate(zip(arc, arc[1:])):
            f.g.face([f.p(a, d, z), f.p(a, dd, zz), f.p(b, dd, zz), f.p(b, d, z)],
                     colors[j//2])
    for i in range(4):
        u = x+width*(i/3-.5)
        f.pipe([(u, d, z) for _, d, z in arc], .02, '867663', 6)
        f.box(u, -.41, 2.73, .036, .58, .04, '3b3536')
    f.box(x, -.686, 2.733, width+.035, .068, .065, '302c32')
    for u in (x-width/2, x+width/2):
        for (_, d, z), (_, dd, zz) in zip(arc, arc[1:]):
            f.g.face([f.p(u, -.14, 2.758), f.p(u, d, z), f.p(u, dd, zz)], colors[-1])


def sticker(f, x, d, z, green):
    # Same paper artwork as the two upper notices across the street.
    # Both are visible face-on in the second clip at 02:25 and 01:45.
    w, h = (.431, .603) if green else (.361, .502)
    f.plane(x,d,z,w,h,'59633f' if green else '2c2529')
    f.g.panel([f.p(x+u*(w-.016),d-.009,z+v*(h-.017)) for u,v in
               ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))],
              'flyer1' if green else 'flyer0',.03,.97,.03,.97)


def storefront(f, x, width, entrance, canopy):
    """The glass, metal frame, header and tile returns have distinct depths."""
    b = f.box
    w = width-.5
    if entrance:
        b(x, -.035, 1.485, w, .09, 2.75, '2d292b')
        for i in range(4):
            u = x+w*(i/4-.375)
            d = -.103 if i in (1,2) else -.088
            f.fade(u, d, 1.113, w/4-.081, 1.89, '45424b', ('696670','625e66','69656a','6a6367')[i])
            f.plane(u, d-.003, 1.927, w/4-.083, .262, '635e68')
            if i in (1, 2):
                off = (1 if i == 1 else -1)*(w/8-.076)
                b(u+off, d-.042, 1.10, .023, .074, .324, '29242b')
                b(u+off, d-.087, 1.10, .02, .016, .32, '65616a')
            if canopy and i in (0, 2):
                sticker(f, u, d-.011, 1.25+i*.071, i == 2)
        b(x, -.112, 2.424, w, .078, .436, '756555')
        if not canopy:
            sticker(f, x-.37*w, -.125, .864, False)
            sticker(f, x-.37*w, -.126, 1.414, True)
        for i in range(8):
            u = x+w*(i/8-.4375)
            f.fade(u, -.157, 2.423, w/8-.024, .328, ('343447', '3e3d4e', '37384a')[i%3],
                   '666172' if i in (1,6) else '333242')
        b(x, -.11, .133, w+.01, .14, .048, '857975')
    else:
        b(x, -.033, 1.41, w, .082, 2.58, '756f73')
        for i in range(3):
            u = x+w*(i/3-1/3)
            f.fade(u, -.078, 1.485, w/3-.073, 1.94, '282632',
                   ('38343d', '3a3947','454455')[i])
            f.fade(u, -.082, 2.394, w/3-.048, .109, '454451', '363441')
            f.plane(u, -.084, .628, w/3-.048, .206, '2a2831')
        b(x, -.081, .333, w, .105, .446, '443f44')
        b(x, -.095, .192, w-.022, .132, .125, '35313b')
        b(x, -.096, 2.654, w+.025, .077, .224, '36323a')
        b(x, -.135, .556, w+.012, .086, .054, '787477')
    if canopy and not entrance:
        sticker(f, x-.39*w, -.106, 1.26, False)
        f.plane(x-.39*w, -.12, 1.4, .24, .062, '782a31')
    if canopy:
        awning(f, x, w+.027, canopy)


def lamp(g,x,y,dx,dy):
    g.shadow(x+.06,y-.03,.71,.45,.115)
    def pt(offset,z):
        return (x+dx*offset,y+dy*offset,z)
    for r,lo,hi,col in [(.106,.11,.18,'434555'),(.084,.18,.34,'75717a'),(.062,.34,4.89,'5b555e')]:
        g.tube(pt(0,lo),pt(0,hi),r,col,12)
    p=pt(0,4.89)
    for l,z in [(.032,5.09),(.12,5.24),(.26,5.35),(.46,5.43),(1.43,5.73)]:
        q=pt(l,z)
        g.tube(p,q,.051,'716976',10)
        p=q
    # A tapered metal housing with a recessed opal lower half.
    for i in range(2):
        prev=None
        for t,w in [(1.27,.049),(1.48,.133),(1.82,.167),(2.06,.093),(2.17,.011)]:
            points=[]
            for k in range(8):
                u=pi*(i+k/7)
                v=sin(u)*w*(.74 if not i else .53)
                points.append((x+dx*(t-v*.3)-dy*w*cos(u),y+dy*(t-v*.3)+dx*w*cos(u),5.683+(t-1.27)*.31+v))
            if prev:
                for j in range(7):
                    g.face([prev[j],points[j],points[j+1],prev[j+1]],
                        ('55424b','ae8d80','f3c6a7','fff0dd','d99e84','866b64','55434b')[j] if not i else ('827989','686574','514654','413942','474049','605764','b2aeb3')[j],False)
            prev=points
