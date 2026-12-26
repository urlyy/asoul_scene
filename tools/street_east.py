"""Scene 2. Street-facing shop bays, display brackets and the east return."""
from math import atan2, cos, exp, hypot, pi, sin, tanh


class Wall:
    """Use metres along the wall, into the wall and up, in that order."""

    def __init__(self, g, start, end):
        self.g = g
        self.start = start
        a, b = end[0] - start[0], end[1] - start[1]
        self.length = hypot(a, b)
        self.angle = atan2(b, a)
        self.dx, self.dy = a / self.length, b / self.length

    def p(self, u, d, z):
        return (self.start[0] + self.dx*u - self.dy*d,
                self.start[1] + self.dy*u + self.dx*d, z)

    def box(self, x, d, z, w, depth, h, color):
        self.g.box(self.p(x, d, z), (w, depth, h), color, self.angle)

    def pipe(self, points, radius, color, n=8):
        for a, b in zip(points, points[1:]):
            self.g.tube(self.p(*a), self.p(*b), radius, color, n)

    def plane(self, x, d, z, w, h, color):
        self.g.face([self.p(x+dx*w, d, z+dz*h) for dx, dz in
                     ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))], color)

    def fade(self, x, d, z, w, h, lower, upper):
        self.plane(x, d, z, w, h, [lower, lower, upper, upper])


def tint(color, gain):
    return bytes(max(0, min(255, round(k*gain))) for k in bytes.fromhex(color)).hex()


def enamel(f, x, d, z, w, h, color, nx, ny, light):
    """A single surface with shared colour samples; no transparent overlays."""
    grid = []
    for j in range(ny+1):
        v = j/ny
        row = []
        for i in range(nx+1):
            u = i/nx
            row.append((f.p(x+w*(u-.5), d, z+h*(v-.5)), tint(color, light(u,v))))
        if j:
            for i in range(nx):
                pts, rgb = zip(grid[i], grid[i+1], row[i+1], row[i])
                f.g.face(list(pts), list(rgb))
        grid = row


def compressor(f, x, z, twin=False, back=-.22):
    # Slightly dished enamel panel with a dark inset fan, as in B17.
    b = f.box
    b(x, back-.16, z, 1.20, .37, .89, '474247')
    enamel(f, x, back-.355, z, 1.185, .873, '635e60', 8, 6,
           lambda u,v: .93+.09*sin(pi*u)*sin(pi*v)+.09*v-.042*cos(9*u+3*v))
    b(x, back-.19, z-.462, 1.24, .425, .05, '302c32')
    for dx in (-.445, .445):
        b(x+dx, back-.17, z-.52, .052, .39, .07, '484247')
        for dz in (-.345,.345):
            f.plane(x+dx*1.15, back-.365, z+dz, .023, .022, '8c8281')
    if twin:
        b(x-.34, back-.368, z, .325, .026, .735, '26242a')
        for i in range(8):
            b(x-.48+.04*i, back-.389, z, .014, .02, .73, '504c50')
    for dz in ((-.205, .205) if twin else (0,)):
        u, h, r = x+(.138 if twin else .098), z+dz, (.177 if twin else .301)
        for d, radius, color in ((.373, r, '2b262c'), (.386, r*.89, '18171d'),
                                 (.423, r*.26, '615d5e')):
            f.pipe([(u, back-d+.045, h), (u, back-d, h)], radius, color, 24)
        for i in range(10):
            a = i*2*pi/10
            f.g.face([f.p(u+r*s*cos(a+t), back-.398, h+r*s*sin(a+t))
                      for s, t in ((.17, 0), (.69, .2), (.89, .47), (.22, .44))],
                     ['241f26','29262a','1c1a1f','222026'])
        for i in (-3,-2,2,3):
            y = .209*i
            span = r * (.77-y*y)**.5
            b(u, back-.407, h+r*y, 2*span, .01, .009, '201f23')


def awning(f, x, width, color):
    # Sample the glancing light on the arc so it continues across each rib.
    arc = []
    for i in range(15):
        t = pi*i/28
        d, z = -.14-.565*sin(t), 2.758+.532*cos(t)
        highlight = exp(-((t-1.04)/.185)**2)
        gain = .86+.13*sin(2*t)+.28*highlight-.09*(i==14)
        arc.append((d,z,tint(color,gain)))
    for i in range(3):
        a, b = x + width*(i/3-.5), x + width*((i+1)/3-.5)
        for (d,z,c),(dd,zz,cc) in zip(arc,arc[1:]):
            f.g.face([f.p(a,d,z), f.p(a,dd,zz), f.p(b,dd,zz), f.p(b,d,z)], [c,cc,cc,c])
    for i in range(4):
        u = x+width*(i/3-.5)
        f.pipe([(u,d,z) for d,z,_ in arc], .019, '5e5549', 8)
        f.box(u, -.41, 2.73, .036, .58, .04, '3b3536')
    f.box(x, -.686, 2.733, width+.035, .068, .065, '262129')
    for u in (x-width/2, x+width/2):
        for (d,z,_),(dd,zz,_) in zip(arc,arc[1:]):
            f.g.face([f.p(u,-.14,2.758),f.p(u,d,z),f.p(u,dd,zz)], tint(color,.64))


def sticker(f, x, d, z, flyer):
    # The red and white notice on the third window is the lower right
    # decal from the opposite shop, visible in B145 and B146.
    w, h = (.431, .603) if flyer==1 else (.361, .502)
    f.plane(x,d,z,w,h,'59633f' if flyer==1 else '2c2529')
    f.g.panel([f.p(x+u*(w-.016),d-.009,z+v*(h-.017)) for u,v in
               ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))],
              'flyer'+str(flyer),.03,.97,.03,.97)


def glazing(f, x, d, z, w, h, color, glint, skylight=False):
    # Broad sky return under the transom, a small reflected light at
    # the head of selected panes, and a darker lower reflection.
    def response(u, v):
        spot = glint*exp(-((u-.692)/.22)**2-((v-.913)/.061)**2)
        horizon = .048*tanh(28*(v-.585))
        sky = .047*cos(6.3*u+1.35*v+x*3.2)+.035*sin(8*v+u*1.2)
        if skylight:
            sky += .118*exp(-((v-.911)/.094)**4)
        return .95+horizon+sky+spot-.145*exp(-v*9)
    enamel(f,x,d,z,w,h,color,7,14,response)


def storefront(f, x, width, entrance, canopy, color_decal):
    """The glass, metal frame, header and tile returns have distinct depths."""
    b = f.box
    w = width-.5
    if entrance:
        b(x, -.035, 1.405, w, .09, 2.59, '302b2d')
        for i in range(4):
            u = x+w*(i/4-.375)
            d = -.115 if i in (1,2) else -.097
            glazing(f,u,d,1.158,w/4-.066,1.986,('54505a','504c54','57535a','534f56')[i],.033,True)
            if i in (1, 2):
                off = (1 if i == 1 else -1)*(w/8-.076)
                b(u+off, d-.042, 1.10, .023, .074, .324, '29242b')
                b(u+off, d-.087, 1.10, .02, .016, .32, '65616a')
            if canopy and i in (0, 2):
                sticker(f, u, d-.02, 1.25+i*.071, int(i==2))
        b(x, -.112, 2.424, w, .078, .436, '51443a' if canopy else '353034')
        if not canopy:
            sticker(f,x-.37*w,-.125,.864,0)
            sticker(f,x-.37*w,-.126,1.414,1)
        for i in range(8):
            u = x+w*(i/8-.4375)
            enamel(f,u,-.163,2.423,w/8-.021,.336,('343444','38394a','383849')[i%3],5,6,
                   lambda a,b: .88+.12*b+(.44 if i in (1,3,7) else .08)
                   *exp(-((a-.64)/.30)**2-((b-.784)/.235)**2))
        for i in (2,6):
            b(x+w*(i/8-.5),-.172,2.424,.063,.038,.408,'433935' if canopy else '2d292e')
        b(x, -.11, .133, w+.01, .14, .048, '857975')
    else:
        b(x, -.033, 1.41, w, .082, 2.58, '6a666c')
        for i in range(3):
            u = x+w*(i/3-1/3)
            glazing(f,u,-.089,1.504,w/3-.058,1.932,('3b383e','343447','383947')[i],
                    (.053,.414,.237)[i])
        b(x, -.081, .333, w, .105, .446, '423e43')
        b(x, -.095, .192, w-.022, .132, .125, '35313b')
        b(x, -.096, 2.623, w+.025, .077, .219, '36323a')
        b(x, -.135, .556, w+.012, .086, .054, '787477')
    if canopy and not entrance and color_decal:
        sticker(f, x-.39*w, -.106, 1.26, 3)
    if canopy:
        awning(f, x, w+.027, canopy)


def tiled(f, u, w, start):
    # Header and reveals use the same glaze and horizontal bed joints.
    # A recessed continuous mortar bed avoids crossed coplanar grid lines.
    n = max(1,round(w/.148))
    h = .132*(24-start)
    base = .108+.132*start
    f.box(u,-.046,base+h/2,w,.151,h,'514c54')
    for i in range(n):
        x = u + w*((i+.5)/n-.5)
        for j in range(start,24):
            shade = .99+.029*sin(82*x+23.4*j)+.021*sin(4*x-.81*j)
            if j < 3:
                shade -= .047*(3-j)
            color = tint('6a6670',shade)
            f.fade(x,-.132,.174+j*.132,w/n-.007,.123,tint(color,.97),tint(color,1.034))


def fascia(f, x, step, color, gold):
    b = f.box
    b(x,-.108,5.153,step-.015,.245,1.381,'716968')
    enamel(f,x,-.242,5.153,step-.134,1.248,color,12,5,
           lambda u,v: .92+.036*cos(4*u+3*v)+.034*sin(9*u-2*v)-.05*v)
    for u in (x-step*.364,x+step*.364):
        b(u,-.149,4.447,.114,.164,.15,'544b4b')
    b(x,-.087,3.84,step-.014,.14,1.216,'22202a')
    for k in range(12):
        c = ('704912' if gold else '611e24') if 4 <= k < 8 else '214054'
        z = 3.285+k*.101
        b(x,-.174,z,step-.003,.075,.095,tint(c,.82))
        f.fade(x,-.22,z+.002,step-.004,.086,tint(c,.87),tint(c,1.08))


def shops(f, colors, offset=0):
    b, l = f.box, f.length
    count = len(colors)
    # The shop wraps around the corner. Two narrower signboards share
    # the return above the blue awning, before the first white vent.
    cuts = [0, 4.10, 7.88, 11.55, 15.64, l] if count==5 else [0, l*.52, l]
    for i in range(count+1):
        u, w = cuts[i], .50
        if i in (0, count):
            u += .125 if i == 0 else -.125
            w = .25
        tiled(f,u,w,0)
        b(u, -.106, .164, w+.004, .133, .096, '555159')
    for i in range(count):
        j = i+offset
        step = cuts[i+1]-cuts[i]
        x = cuts[i]+step*.5
        tiled(f,x,step-.5,20)
        storefront(f,x,step,j in (1,4),{1:'29462d',3:'602228',6:'25345b'}.get(j),j==3)
        fascia(f,x,step,colors[i],j==1)
    b(l/2,-.103,4.462,l-.01,.194,.042,'342d31')
    for j in ((0,1,2,4) if count>2 else (1,)):
        step = cuts[j+1]-cuts[j]
        x = cuts[j]+(.974 if j==0 else .781)
        compressor(f,x,3.864,j==1 and count>2)
        if j in (0,2) and count>2:
            b(x+1.165,-.357,3.82,.52,.367,.649,'514b4d')
            b(x+1.237,-.548,3.83,.261,.039,.563,'231f26')
            for k in range(9):
                b(x+1.129+.027*k,-.574,3.83,.012,.024,.529,'373539')
            for k in range(5):
                b(x+1.237,-.588,3.63+.096*k,.244,.016,.014,'353236')
            for k in range(3):
                z=2.915+k*.043
                a=x+.638+.044*k
                end=cuts[j+1]-.315-.044*k
                r=.217-.034*k
                path=[(a,-.284,3.454)]
                for m in range(8):
                    t=pi*m/14
                    path.append((a+r*(1-cos(t)),-.284,z+r*(1-sin(t))))
                for m in range(8):
                    t=pi*m/14
                    path.append((end-r*(1-sin(t)),-.284,z+r*(1-cos(t))))
                f.pipe(path+[(end,-.284,3.308)],.018,'24212a',8)
            f.pipe([(x+1.35+t*.75/17,-.305,2.937-.122*sin(t*pi/17)**2)
                    for t in range(18)],.011,'211e25')
            for u in (x+.986,cuts[j+1]-.714):
                b(u,-.274,2.961,.072,.135,.145,'5c555b')
            for u in (x+.68,cuts[j+1]-.36):
                b(u,-.265,3.256,.166,.104,.043,'443b40')


def display(g, kind, low, high, x0, x1, y0, y1):
    """Octagonal steel frame. The display sits in a bevelled rebate."""
    f = Wall(g, (x0, y0), (x1, y1))
    w, b = f.length, f.box
    live = kind == 'live'
    h = high-low

    def outline(m, radius, d):
        a, r, z, t = -m, w+m, low-m, high+m
        return [f.p(x, d, y) for x,y in
                ((a+radius,z), (r-radius,z), (r,z+radius), (r,t-radius),
                 (r-radius,t), (a+radius,t), (a,t-radius), (a,z+radius))]

    def belt(a, b, color):
        for i in range(8):
            g.face([a[i-1], b[i-1], b[i], a[i]], color)

    back = outline(.42, .32, .55)
    apron = outline(.42, .32, -.047)
    lip = outline(.354, .27, -.114)
    edge = outline(.009, .22, -.114)
    glass = outline(0, .208, 0)
    belt(edge, lip, '211d20')
    belt(lip, apron, '3b3333')
    belt(apron, back, '25212a')
    belt(glass, edge, '11111b')
    for i in range(8):
        g.face([back[i], back[i-1], f.p(w/2, .55, low+h/2)], '21202a')

    # A black inset covers the four corners of the flat panel.
    for x, side in ((0, 1), (w, -1)):
        for z, sign in ((low,1), (high,-1)):
            g.face([f.p(x, -.012, z), f.p(x+side*.209, -.012, z),
                    f.p(x, -.012, z+.209*sign)], '121118')
    g.panel([f.p(0, 0, low), f.p(w, 0, low), f.p(w, 0, high), f.p(0, 0, high)], kind)

    # Set the wall shoes individually so neither frame floats at the splayed end.
    for u in (.82, w/2, w-.82):
        x, y, _ = f.p(u, .52, low)
        for z in ((low+.12, high-.18) if live else (low+.16, low+h/2, high-.24)):
            g.box((x, -.079, z), (.43,.185,1.22), '393235')
            g.box((x, (y-.1)/2, z), (.24, -.1-y, .24), '28232a')
            g.tube((x, -.135, z-.54), (x, y, z-.056), .092, '27232c', 6)
    b(w/2, .02, low-1.087, w+.16, .714, .147, '25202b')
    b(w/2, -.337, low-1.029, w+.204, .041, .047, '60595b')
    for u, sign in ((.42, 1), (w-.42, -1)):
        f.pipe([(u,.192,low-.32),(u+sign*.55,.192,low-1.081)], .156, '211d28', 6)
        for z in (low+.575, high-.575):
            for delta in (-.045, .045):
                b(u-sign*.622, -.123, z+delta, .055, .036, .039, '75685e')
    if live:
        for u in (-.518, w+.518):
            b(u, .232, low+1.415, .411, .471, 1.11, '8a827a')
            b(u, .203, low+1.427, .37, .494, 1.008, 'b0a89a')
            b(u, .16, high-.061, .35, .353, .523, '453c37')
        for u, sign in ((1.26, 1), (w-1.26, -1)):
            f.pipe([(u,.146,high+.29),(u+sign*.64,.146,high+1.19),
                    (u+sign*.81,.146,high+1.26)], .155, '30282b')
        b(w/2, .123, high+1.245, w-4.064, .384, .368, '272327')
        b(w/2, -.075, high+1.265, w-4.33, .056, .204, '10221b')
        f.plane(w/2, -.117, high+1.31, w-4.79, .071, '84ff94')
        f.plane(w/2, -.122, high+1.219, w-4.815, .035, '65d56b')


def side_columns(f, count):
    """The blue awning and the two signs turn the corner in A11/A124."""
    b, l = f.box, f.length
    w = l/count
    end_shop = w*1.50
    shops(Wall(f.g,f.p(0,0,0)[:2],f.p(end_shop,0,0)[:2]),('754717','67232a'),5)
    for i in range(count):
        u = w*(i+.5)
        start = max(w*i,end_shop)
        bay = (i+1)*w-start
        low = 5.862 if i<2 else 2.886
        b(u,-.045,(14.298+low)/2,w-.018,.116,14.298-low,'645d5b')
        b(u,-.232,(14.096+low)/2,w-.2,.333,14.056-low,'575454')
        f.fade(u,-.411,12.823,w-.211,2.504,'575454','423d39')
        if bay>0:
            m = start+bay*.5
            if i==1:
                b(m,-.232,4.351,bay-.19,.333,3.05,'525051')
            b(m,-.346,1.478,bay-.123,.595,2.747,'a19a91')
            b(m,-.436,2.848,bay-.128,.246,.415,'b7ab9e')
            slots = round(8*bay/w)
            for j in range(slots):
                s = m+((j+.5)/slots-.5)*(bay-.32)
                b(s,-.648,1.32,.189,.027,2.18,'382f30')
                b(s,-.65,2.438,.118,.028,.065,'695954')
                b(s-.103,-.665,1.332,.032,.024,2.128,'c0b9ac')
            b(m,-.625,.192,bay-.08,.126,.169,'71675f')
            b(m,-.505,2.73,bay-.107,.356,.077,'978a80')
        x = i*w+.033
        foot = 5.849 if i<2 else .099
        b(x,-.254,(14.799+foot)/2,.467,1.202,14.799-foot,'685956' if i==0 else '8a7e73')
        for z in (3.005,6.167,9.337,12.507):
            if z>foot:
                b(x,-.858,z,.466,.025,.024,'655950')
        for z in (6.67,9.74,12.71):
            a = x+.282
            b(a,-.716,z,.122,.542,.159,'60504e')
            b(a+.068,-.998,z,.468,.203,.316,'a38b6e')
            f.fade(a+.068,-1.112,z,.424,.247,'af9478','e9d6ac')
        if i:
            a = x+.181
            bottom = 5.864 if i<2 else 3.351
            f.pipe([(a,-.784,bottom),(a,-.865,bottom+.131),(a,-.865,12.602),
                    (a,-.84,12.692),(a,-.354,12.713)],.044,'945434')
            for z in (3.795,7.338,11.922):
                if z>bottom:
                    b(a,-.822,z,.116,.158,.054,'634937')
    for z in (3.332,3.796,4.26):
        f.pipe([(end_shop,-.566,z),(l,-.566,z)],.041,'9e5b37')
    # Slender illuminated projecting panels in front of the larger
    # vertical display. Their edge is visible from across the crossing.
    end = l-.116
    for h in (6.44,10.0,13.63):
        b(end-.05,-.577,h,.16,.68,.115,'353343')
    b(end,-1.588,10.04,.267,1.763,8.253,'292333')
    for i,(base,bar,accent) in enumerate((('fcfa65','c3d2b4','f2fdd8'),
                                        ('423557','b4357c','4f72a5'),
                                        ('faf762','f25399','88ac58'))):
        z = 7.35+i*2.684
        for face in (-1,1):
            q=end+face*.146
            b(q,-1.613,z,.021,1.618,2.273,base)
            b(q+face*.014,-2.209,z,.009,.372,2.264,bar)
            b(q+face*.026,-1.605,z-.621,.013,1.615,.494,accent)
            if i==1:
                f.g.panel([f.p(q+face*.041,-1.60+face*t,z+v) for t,v in
                           ((-.696,-.767),(.696,-.767),(.696,1.074),(-.696,1.074))],
                          'portrait',.162,.745,.224,.919)
            elif i==0:
                b(q+face*.039,-1.611,z+.803,.012,1.613,.668,'674498')
                b(q+face*.039,-1.611,z+.104,.012,1.613,.203,'fffcde')
    b(l/2,-.458,15.415,l+.16,1.459,1.87,'5d4d43')
    b(l*.318,-1.24,15.38,.257,.17,.544,'625749')
    b(l*.318,-1.421,15.51,1.16,.335,.151,'3b3431')
    b(l/2,-.31,16.586,l-.12,.71,.50,'3e3742')
    b(l/2, -.887, 16.673, l+.178, 1.016, .12, '292328')
    for i in range(4):
        z = 16.826+i*6.486
        b(l/2, -.099, z+.942, l-.02, .726, 1.894, '292328')
        f.g.panel([f.p(x,-.535,z+h) for x,h in ((.087,.049),(l-.087,.049),
                      (l-.087,1.841),(.087,1.841))],'louvers')
        b(l/2, -.28, z+4.02, l-.069, 1.74, 4.292, '493d39')
        b(l/2, -.912, z+6.132, l+.039, 1.228, .476, '302a2f')
        b(l/2, -.985, z+6.41, l-.044, 1.186, .108, '736459')


def lit_windows(f, start, stop, floors, count, seed, height=1.47):
    """Recessed ribbon glazing with occasional lit blinds and lamp reflections."""
    b = f.box
    w = (stop-start)/count
    for j, z in enumerate(floors):
        b((start+stop)/2, -.055, z, stop-start, .144, height+.14, '27242e')
        for i in range(count):
            u = start+(i+.5)*w
            t = (j*7+i*13+seed)%27
            glass = ('42465b','363d54','3e465c','4b4552','5c4d53')[t%5]
            lit = t < 3 or t == 12
            f.fade(u, -.137, z, w-.035, height, '9d7160' if lit else glass,
                   '705351' if lit else '25283b')
            if lit:
                for k in range(3):
                    f.fade(u+(k-1)*w*.312, -.151, z-.051, w*.269, height*.86,
                           ('c9896a','e6b68a','976858')[(k+t)%3], '594044')
                f.plane(u-.086, -.164, z+height*.295, w*.504, .052, 'ffe2b2')
            elif t >= 18:
                f.fade(u, -.148, z+height*.247, w-.057, height*.416, '4c4a5b','313347')
        b((start+stop)/2, -.103, z-height/2-.095, stop-start+.062, .332, .114, '29252a')



def alley(g):
    """The due-south wall is recessed behind the chamfered tiled store.
    Crossing the square reveals a fraction of a character or two full
    characters without changing the sign or cutting its geometry.
    """
    from street_layout import frame
    frame(g,4.87,4.54)
    g.group('东侧 · 后退的便利店、灰砖和蓝玻璃')
    g.box((3.42,2.18,10.98),(6.84,4.36,21.88),'413f48')
    f=Wall(g,(0,0),(6.84,0))
    b=f.box
    for i in range(21):
        for k in range(9):
            u=.30*k+(.13 if i%2 else 0.)
            f.plane(u+.124,-.012,.123+i*.128,.293,.119,('41414f','41424f','43424c')[(k+i*5)%3])
    b(3.42,-.056,2.812,6.874,.153,.265,'601928')
    b(.547,-.073,12.41,1.074,.171,18.99,'5c1d29')
    b(1.44,-.044,12.44,.69,.087,18.98,'5d5964')
    for j in range(7):
        z=4.25+2.69*j
        for x in (2.32,4.98,6.17):
            b(x,-.069,z,.776,.089,1.113,'787580')
            f.fade(x,-.125,z,.675,.982,'252837','3d4663')
            f.fade(x,-.13,z+.277,.648,.35,'484962','292e45')
        for x in (2.15,2.72,4.68,5.24):
            b(x,-.063,z+.965,.549,.083,.322,'76777d')
            f.plane(x,-.112,z+.965,.516,.262,'34364b')
        b(3.42,-.095,z+1.287,6.871,.236,.201,'622028')
    b(1.684,-.208,10.55,.246,.278,15.02,'1b1929')
    b(1.683,-.357,10.546,.132,.021,14.896,'274968')
    for z in (5.36,8.05,10.74,13.43,16.12):
        b(1.682,-.381,z,.169,.025,.087,'201c2a')
    b(1.21,-.114,2.375,.85,.204,.664,'5d5b65')
    b(1.21,-.132,2.041,.887,.217,.035,'232532')
    for r,d,c in ((.214,.221,'282631'),(.192,.231,'1c1e26'),(.062,.253,'55525c')):
        f.pipe([(1.29,-d+.016,2.37),(1.29,-d,2.37)],r,c,20)
    for j in range(9):
        f.plane(1.018,-.226,2.26+j*.044,.156,.009,'343540')
    f.pipe([(.436,-.089,1.035),(.436,-.089,1.202),(.489,-.089,1.255),
            (.593,-.089,1.289),(2.311,-.089,1.289),(2.448,-.089,1.378),
            (2.486,-.089,1.492),(2.486,-.089,2.694)],.037,'595862')
    for a in (.79,2.066):
        b(a,-.085,1.289,.069,.115,.111,'353443')
    b(.436,-.064,1.016,.095,.133,.153,'15382f')
    f.pipe([(.335,-.547,.08),(.335,-.547,.472),(.386,-.547,.573),(.462,-.547,.601),
            (1.172,-.547,.601),(1.272,-.547,.568),(1.318,-.547,.48),(1.318,-.547,.08)],.03,'84511d')
    f.pipe([(.335,-.547,.39),(1.318,-.547,.39)],.022,'845325')
    for a in (.335,1.318):
        b(a,-.547,.097,.122,.138,.032,'434250')
        g.shadow(a,-.547,.34,.22,z=.085)
    u=4.00
    b(u,-.086,1.028,2.121,.16,1.88,'181b2b')
    for j in range(4):
        glazing(f,u+(j-1.5)*.513,-.18,1.032,.498,1.863,'282c3c',.057)
    for z in (.603,.809):
        b(u,-.196,z,2.04,.033,.103,'661728')
    b(u,-.265,1.012,.028,.16,.48,'706650')
    f.plane(3.223,-.204,1.526,.326,.416,'1d1a2a')
    sticker(f,3.228,-.211,1.134,1)
    u=3.817
    b(u,-.686,2.372,2.179,.209,.673,'15332f')
    for bias in (-.797,.799):
        b(u+bias,-.345,2.315,.092,.674,.142,'272938')
    b(u,-.698,2.031,2.202,.227,.057,'797477')
    g.panel([f.p(u+du,-.806,z) for du,z in
             ((-1.042,2.055),(1.05,2.055),(1.034,2.692),(-1.058,2.692))],'store')
    f=Wall(g,(0,4.36),(0,0))
    for i in range(2):
        u=(i+.5)*2.155
        f.box(u,-.062,1.406,2.075,.116,2.592,'2e2a31')
        f.fade(u,-.128,1.429,1.947,2.417,'282d3b','48546a')
        f.box(u,-.146,1.409,.071,.066,2.377,'484047')
        for j in range(7):
            z=4.25+2.69*j
            f.box(u,-.126,z,1.94,.231,1.37,'23232b')
            f.fade(u,-.255,z,1.856,1.247,'303144','455265')
        f.box(u,-.111,2.812,2.159,.234,.275,'601928')
    g.shadow(3.96,-.318,3.45,.786,z=.083)
    from street_layout import anchor
    anchor(g,39.71,-28.84,39.4,5.94,-pi/4)
    blue_tower(g)
    g.reset_frame()


def blue_tower(g):
    g.group('东侧 · 玻璃楼与竖灯箱')
    g.box((36.658,-18.453,18.035),(6.104,20.774,36.018),'212632')
    a, b, c = (33.61,-28.84), (39.71,-28.84), (39.71,-8.066)
    f = Wall(g, a, b)
    lit_windows(f,.104,6.019, [5.48+3.039*j for j in range(10)],6,17,1.251)
    f.box(3.056,-.161,1.952,6.062,.391,3.742,'263040')
    for i in range(5):
        f.box(.625+i*1.213,-.363,1.658,1.162,.05,2.861,'242a3d')
    f.box(3.041,-.396,3.499,6.063,.735,.355,'353645')
    f.box(.183,-.14,18.34,.443,.526,35.611,'93909b')
    f.box(4.886,-.343,18.028,2.401,.541,18.4,'c9c6cc')
    for i in range(4):
        x = 4.886
        z = 9.045+4.521*i
        g.panel([f.p(x+u,-.624,z+v) for u,v in
                 ((-1.152,.01),(1.152,0),(1.152,4.398),(-1.152,4.398))], ('sideB','sideA','portrait','sideB')[i])
    f.box(1.20,-.412,10.05,1.492,.698,8.288,'332731')
    for j, color in enumerate(('ebe04d','b0366f','f6e552')):
        z = 7.441+j*2.551
        f.plane(1.201,-.778,z,1.36,2.197,color)
        f.plane(1.531,-.795,z,.293,2.183,('fff8bd','6649a2','f19669')[j])
        f.plane(1.2,-.818,z+.096,1.336,.142,'fff7ac')
    f = Wall(g,b,c)
    lit_windows(f,.175,20.496, [5.474+j*3.039 for j in range(10)],13,27,1.262)
    f = Wall(g,c,(33.61,-8.066))
    lit_windows(f,.175,6.02, [5.474+j*3.039 for j in range(10)],5,13,1.262)
    g.box((36.8,-17,36.979),(4.818,10.7,1.976),'41404b')


def build(g):
    from street_layout import frame, EAST
    alley(g)
    # The two display rails are parallel to the first row of AC compressors.
    frame(g,EAST[0]+.087,EAST[1]+.111,angle=EAST[2])
    g.group('东侧 · 斜向商厦与幕墙')
    l=19.24
    outline=[(0,0),(l,0),(l,28.3),(10.8,28.3),(0,5.29)]
    for a,b in zip(outline,outline[1:]+outline[:1]):
        g.face([(*a,.039),(*b,.039),(*b,43.812),(*a,43.812)],'61595a')
        f=Wall(g,a,b)
        f.box(f.length/2,0,43.874,f.length,.324,.218,'32303a')
    g.face([(*p,43.812) for p in outline],'504b4e')
    g.box((14.3,14.2,45.318),(9.74,11.8,3.122),'393f48')
    f=Wall(g,(0,0),(l,0))
    g.group('东侧 · 白釉砖商铺与空调机组')
    shops(f,('523523','652226','711e24','774713','631e22'))
    # Close the mitred edge between the two perpendicular shop fronts.
    f.box(l+.057,-.057,1.67,.136,.136,3.128,'635f64')
    f.box(l+.108,-.108,5.15,.244,.244,1.385,'6e6564')
    for k in range(12):
        f.box(l+.103,-.103,3.285+k*.101,.223,.223,.094,
              '562126' if 4<=k<8 else '203849')
    for z in (7.38,10.574,13.771,16.966,20.161,23.355,26.55,29.74,32.935,36.13,39.325):
        f.plane(l/2,-.012,z,l,.022,'42393b')
    lit_windows(f,17.54,19.208,[11.31,14.31,16.69,29.84,33.15,36.46,39.51],3,12,.87)
    for z in (8.52,19.843):
        f.fade(9.86,-.026,z-.35,18.21,.921,'61595a','302934')
    short=Wall(g,outline[-1],outline[0])
    for z in (1.65,4.31,7.26,11.23,16.15,20.91):
        lit_windows(short,.145,4.74,[z],4,3,1.31)
    g.group('东侧 · 长柱廊与深色百叶')
    side_columns(Wall(g,outline[1],(l,30.14)),6)
    back=Wall(g,outline[2],outline[3])
    lit_windows(back,.35,9.95,[3.24+3.125*j for j in range(13)],7,3)
    flank=Wall(g,outline[3],outline[4])
    lit_windows(flank,.41,flank.length-.41,[18.23+j*3.248 for j in range(8)],15,13)
    g.group('东侧 · 双层显示屏与后托架')
    display(g,'live',9.81,15.84,1.07,18.63,-1.822,-1.93)
    display(g,'portrait',21.47,41.15,1.13,18.67,-1.91,-2.04)
    g.reset_frame()
