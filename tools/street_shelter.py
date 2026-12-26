"""Secondary street furniture for scene 2, in Blender world coordinates."""

from math import cos, pi, sin


def rounded(w, h, r, steps=5):
    """CCW rim with short arcs and long straight runs in between."""
    for quadrant in range(4):
        cx = (w*.5-r) * (1 if quadrant in (0, 3) else -1)
        cy = (h*.5-r) * (1 if quadrant < 2 else -1)
        for j in range(steps+1):
            angle = (quadrant+j/steps)*pi*.5
            yield cx + r*cos(angle), cy + r*sin(angle)


def band(g, a, b, color):
    for i in range(len(a)):
        g.face([a[i-1], a[i], b[i], b[i-1]], color)


def lid(g, rim, color):
    for a, b in zip(rim[1:-1], rim[2:]):
        g.face([rim[0], a, b], color)


def tiers(g, x, y, width, depth, radius, section):
    """Shell profile from bottom to top. Each transition is a single shared edge."""
    last = None
    for z, inset, color in section:
        ring = [(x+u, y+v, z) for u,v in rounded(width-2*inset, depth-2*inset, radius-inset)]
        if last:
            band(g, last, ring, color)
        else:
            lid(g, ring[::-1], color)
        last = ring
    lid(g, last, '616478')


def support(g, x, y):
    tiers(g, x, y, .83, 2.28, .19, [
        (.11, .05, '201f28'), (.19, .05, '2d2b34'), (.225, 0, '35313d'),
        (.258, 0, 'a16b37'), (.296, 0, 'ffcd70'), (.307, .01, '997048'),
        (3.01, .01, '252431'), (3.025, 0, 'a47242'), (3.067, 0, 'ffce71'),
        (3.09, 0, 'ab7643'), (3.22, .014, '463c36'), (3.284, .03, '655044'),
        (3.315, 0, '272835')])
    for side in (-1, 1):
        previous = None
        # The smoked inset sits inside a continuous, chamfered gasket.
        for offset, inset, color in [
                (.408, 0, None), (.435, .022, '191c29'), (.445, .05, '50505b'),
                (.445, .112, '474752'), (.419, .152, '2e2e3b'), (.414, .17, '171826')]:
            rim = [(x+offset*side, y+u, 1.66+v)
                   for u,v in rounded(1.39-2*inset, 2.46-2*inset, .44-inset, steps=8)]
            if previous:
                band(g, previous, rim, color)
            previous = rim
        lid(g, rim, '212331')
        for sy in (-.42, .42):
            for z in (.54, 2.78):
                g.tube((x+.435*side, y+sy, z), (x+.451*side, y+sy, z),
                       .017, '727074', n=7)
    g.shadow(x, y, 1.8, 3.2, z=.117)


def bench(g, x, y):
    # Low laminated seat with pale stone ends and inset foot pads.
    g.shadow(x, y, 3.49, .91, z=.12)
    for d in (-1.37, 0, 1.37):
        for k in (-.196, .196):
            g.box((x+d, y+k, .135), (.164, .116, .05), '32333b')
            g.box((x+d, y+k, .306), (.147, .103, .313), 'b9ac95')
        g.box((x+d, y, .467), (.16, .496, .07), 'd8c9a9')
        for s in (-1, 1):
            g.tube((x+d, y+s*.197, .454), (x+d, y+s*.26, .454), .021, '918476', n=8)
    for k in (-.135, .135):
        g.box((x, y+k, .432), (2.59, .067, .068), '3e3639')
    for j, color in enumerate(('916a50', 'a27754', '977153', 'a17b57', '957051', 'b18862')):
        g.box((x, y+(j-2.5)*.083, .524), (2.589, .076, .063), color)
    for s in (-1, 1):
        g.box((x+1.37*s, y, .529), (.152, .502, .074), 'c7b699')


def shelter(g):
    g.group('候车亭 · 双舱端墙和雨棚')
    x, y = 30.52, -81.4
    for cx in (26.07, 30.53):
        support(g, cx, y)
    # Two-tone drip edge and a thin coping above the dark fascia.
    tiers(g, x, y, 11.13, 3.09, .48, [
        (3.302, .128, '3c4052'), (3.335, .054, '202130'), (3.395, .054, '262939'),
        (3.422, .012, '5d5f71'), (3.474, .012, '444758'), (3.52, 0, '777886'),
        (3.554, 0, '4b5061'), (3.645, 0, '8b8d98'), (3.686, .047, 'adb1bb'),
        (3.697, .112, '737782')])
    for yy in (-1.12, .96):
        g.box((x, y+yy, 3.261), (10.78, .112, .084), '2b2c3b')
        for dx in (-2.12, 2.79):
            g.box((x+dx, y+yy, 3.211), (3.68, .079, .019), 'cac8bc')
    for k in range(11):
        g.box((x+(k-5)*.957, y, 3.704), (.942, 2.518, .016), '666c7b')
    for xpos in (28.32, 33.31, 35.52):
        g.box((xpos,y-1.12,1.679), (.14,.12,3.138), '393a48')
        g.box((xpos,y-1.12,.178), (.252,.228,.132), '484754')
        g.box((xpos,y-1.12,3.15), (.19,.17,.172), '282734')
        g.box((xpos,y,3.276), (.114,2.58,.05), '313542')
    for a,b in ((26.52,30.07), (30.99,35.52)):
        for z in (.37, 1.29, 2.8):
            g.box(((a+b)*.5, y-1.12, z), (b-a,.074,.062), '363945')
        for j in range(2):
            px = (a+b)*.5+(j-.5)*(b-a)*.5
            g.box((px, y-1.127, 1.588), ((b-a)*.5-.032,.025,2.408), '383c4f')
            for h, color in ((1.46,'656571'), (1.54,'7e7c84')):
                g.box((px, y-1.106, h), ((b-a)*.5-.064,.012,.042), color)
        bench(g, (a+b)/2, y+.21)
    g.group('候车亭 · 外侧木座')
    bench(g, 33.63, -79.39)


def railing(g, start, end, y):
    n = round((end-start)/1.68)
    for j in range(n+1):
        x = start+(end-start)*j/n
        g.box((x,y,.165), (.144,.144,.11), '48434a')
        g.tube((x,y,.214), (x,y,1.104), .049, '242535', n=8)
        g.tube((x,y,1.083), (x,y,1.139), .057, '81766e', n=8, r2=.049)
        if j%3 == 0:
            g.tube((x,y,.886), (x,y,.946), .051, 'd2c8a5', n=8)
    for z, radius in ((.44,.026), (.739,.025), (1.016,.035)):
        g.tube((start,y,z), (end,y,z), radius, '32323b', n=8)


def build(g):
    from street_layout import anchor,frame,SHELTER,STOP_SCALE,LEVEL
    anchor(g,31.09,-81.4,*SHELTER,STOP_SCALE,z=LEVEL-.11*STOP_SCALE)
    shelter(g)
    for s in (-1,1):
        for x,y,length in [(23.64,-14.709,47),(46.15,-45.56,33)]:
            frame(g,x*s,y,z=LEVEL-.111,angle=s*pi/4)
            g.group('车道 · 分段护栏')
            railing(g,min(0,s*length),max(0,s*length),0)
    g.reset_frame()
