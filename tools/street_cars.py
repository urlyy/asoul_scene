"""Parked vehicles in scene 2. Dimensions in metres, local +X is the nose."""
from math import cos, sin, pi, tau, exp
from street_mesh import rgb

# Lower panel, mid panel, crease, window sill, roof and upper pillar.
PAINT = {
    'silver': ('484440', '756d60', 'a89d87', 'c6bca6', 'b3b2af', 'b2ad9e'),
    'pewter': ('423e3c', '6a6156', '8e8371', 'ab9f89', '8a887d', '8f887b'),
    'red':    ('81091a', '9e0b1a', 'a50e1e', 'a91225', 'a8a29c', '2d2c33'),
    'gold':   ('624435', '95735b', 'b58c71', 'c7a683', 'ad8971', 'b19076'),
    'ivory':  ('66665b', '847f79', 'aaa596', 'b8b2a1', 'c7c0ae', '958d79'),
}
DARK = '20232e'
STEEL = '838594'
GLASS = ('242931', '2c3139', '343c46', '3b434c', '353c46')


def tint(a, b, t):
    return bytes(round(i+(j-i)*t) for i,j in zip(rgb(a), rgb(b))).hex()


def mix(p, q, f):
    return tuple(a + f * (b - a) for a, b in zip(p, q))


class Vehicle:
    def __init__(self, g, x, y, heading, paint, z=0):
        self.g = g
        self.origin = x, y, z
        self.direction = heading
        self.paint = paint
        self.coat = PAINT[paint]

    def at(self, p):
        x, y, z = self.origin
        return (x + p[0] * self.direction, y + p[1] * self.direction, z + p[2])

    def patch(self, pts, color):
        # Explicit face colours keep the two sides and their sky reflections in sync.
        self.g.face([self.at(p) for p in pts], color, shade=False)

    def box(self, p, size, color):
        self.g.box(self.at(p), size, color)

    def rod(self, a, b, radius, color, n=8):
        self.g.tube(self.at(a), self.at(b), radius, color, n=n)

    def wheel(self, x, side, width, radius):
        # The tyre sidewall rounds into a recessed alloy dish with five spokes.
        def polar(r, depth, theta):
            return (x + r * radius * cos(theta), side * (width + depth),
                    radius * (1 + r*sin(theta)))

        profile = [(-.244, .89), (-.219, 1), (-.064, 1), (-.032, .97),
                   (-.014, .86), (-.021, .65), (-.012, .615), (-.021, .54), (-.036, .51)]
        # Blend the sidewall into its bead. The upper rim picks up the sky,
        # while the tread itself is occluded by the wheel opening.
        colors = ['19191e','17191f','1e1e24','2c2d33','2b2c32',
                  '21222a','575557','807b73','3c393c']
        segments = 32
        for j in range(segments):
            a, b = j * tau / segments, (j + 1) * tau / segments
            def light(i, angle):
                t = (.5+.5*sin(angle+.27))**2
                if i <= 5:
                    return tint(colors[i],'14151b',.34*t)
                return tint(colors[i],'d2c4ab',(.19 if i==7 else .086)*t)
            for i, ((d0,r0),(d1,r1)) in enumerate(zip(profile,profile[1:])):
                self.patch([polar(r0,d0,a),polar(r0,d0,b),polar(r1,d1,b),polar(r1,d1,a)],
                           [light(i,a),light(i,b),light(i+1,b),light(i+1,a)])
            for depth, size, color in ((-.244, .89, '141720'), (-.036, .51, '323237')):
                self.patch([polar(0,depth,0),polar(size,depth,a),polar(size,depth,b)],color)
        if self.paint in ('silver', 'pewter', 'ivory'):
            # Embossed covers on the saloons and vans.
            for j in range(segments):
                a, b = j*tau/segments, (j+1)*tau/segments
                def rim(t):
                    return tint('514f50','898276',.5+.5*sin(t))
                self.patch([polar(0,-.015,0),polar(.53,-.007,a),polar(.53,-.007,b)],
                           ['716a61',rim(a),rim(b)])
            for i in range(8):
                a = i * tau / 8
                self.patch([polar(.34, -.004, a-.15), polar(.34, -.004, a+.15),
                            polar(.47, -.004, a+.16), polar(.47, -.004, a-.16)], ['322f33','322f33','454345','454345'])
            self.rod(polar(0, -.012, 0), polar(0, .003, 0), radius*.136, '706e6a', 8)
            return
        for i in range(5):
            a = i * tau / 5
            self.patch([polar(.14, -.006, a-.44), polar(.14, -.006, a+.44),
                        polar(.55, -.021, a+.16), polar(.55, -.021, a-.12)], ['74706e','968d81','a59b8d','807975'])
        self.rod(polar(0, -.039, 0), polar(0, 0, 0), radius*.193, '666977', 10)
        self.rod(polar(0, -.004, 0), polar(0, .005, 0), radius*.102, 'c1c0be')

    def hull(self, length, width, axles, radius, seams=()):
        """Sweep body panels along the wheel openings, including the rolled fender lip."""
        low, mid, crease, sill, roof, pillar = self.coat
        half = length / 2
        camper = width > .95
        belt = 1.01 if camper else .91
        base = .255 if camper else .209
        wheels = [(x, .278 if camper and x < 0 else radius) for x in axles]
        stations = [(-half, base), (-half + .14, base)]
        for axle, r in wheels:
            arch = r + (.051 if camper else .056)
            # Round off the inside of each arch and return to the rocker.
            # Maintain the same sill profile across every door station.
            if axle-arch-.025 > -half+.14:
                stations.append((axle-arch-.025,base))
            for i in range(17):
                angle = pi * (1 - i/16)
                stations.append((axle + arch * cos(angle), r + arch * sin(angle)))
            if axle+arch+.025 < half-.14:
                stations.append((axle+arch+.025,base))
        # Form the shut lines from the skin itself. Each narrow strip
        # shares the panel's bends all the way from sill to glass.
        for cut in seams:
            stations.extend([(cut-.0058,base),(cut+.0058,base)])
        stations += [(half - .14, base), (half, base)]
        # Keep a handful of short stations for the tight curvature at the bumpers.
        stations += [((half-k)*s,base) for s in (-1,1) for k in (.035,.085)]
        # Sample the broad doors between the arches so the reflection
        # fades across the paint instead of stopping at a shut line.
        stations.extend((u, base) for u in (-.93,-.74,-.52,-.2,0,.25,.48,.67,.88)
                        if all(abs(u-a)>r+.09 for a,r in wheels)
                        and all(abs(u-cut)>.02 for cut in seams))
        stations.sort()
        for side in (-1, 1):
            previous = None
            for x, z in stations:
                taper = max(0, 1 - (half - abs(x)) / (.229 if self.paint == 'red' else .38))
                y = width - .077 * taper**2
                top = belt - (.113 if x > 0 else .075) * taper**1.62
                if camper and x>1.17:
                    # The cab skin covers the upper wheel arch. Recess
                    # the chassis before adding the painted front door.
                    y -= .066
                    top=.836-.115*taper
                edges = [(x, side*(y-.272), z), (x, side*(y-.023), z),
                         (x, side*y, z+.023), (x, side*(y-.012), z+.048),
                         (x, side*(y-.005), z*.64+top*.36),
                         (x, side*y, z*.37+top*.63),
                         (x, side*(y-.004), max(top-.102, z*.19+top*.81)),
                         (x, side*(y-.015), max(top-.057, z*.11+top*.89)),
                         (x, side*(y-.032), max(top-.024, z*.05+top*.95)), (x, side*(y-.091), top),
                         (x, side*(y-.27), top+.011), (x, 0, top+.021)]
                # Warm metallic coat over a dark road reflection. The rolled
                # shoulder follows the actual wheel openings, but the broad
                # highlights on either quarter are independent of the lips.
                rear = exp(-((x-axles[0])/.54)**2)
                nose = exp(-((x-axles[1])/.462)**2)
                bright = {'gold':'fff4dd','red':'de3c47'}.get(self.paint,'fff6e3')
                gain = (.08 if camper else .17 if self.paint=='red' else .664)
                highlight = gain*(nose+(.83 if self.paint=='silver' else .49)*rear)
                cap = mid if self.paint=='red' else roof
                lip = tint(low, '17171c', .38+.37*max(nose,rear))
                lower = tint(low,mid,.36)
                colors = ['1b1a20', lip, lip, tint(low,mid,.06), lower, mid, crease,
                          tint(crease,sill,.62), sill, tint(sill,cap,.41),
                          cap, tint(cap,bright,.048)]
                for j,strength in enumerate((.13,.2,.53,.89,.88,.49,.23),5):
                    colors[j] = tint(colors[j],bright,highlight*strength)
                if previous:
                    is_seam = any(previous[0][0] < cut < x for cut in seams)
                    for j in range(len(edges)-1):
                        color = [prev_colors[j],prev_colors[j+1],colors[j+1],colors[j]]
                        if is_seam and 2 <= j <= 8:
                            color = [tint(c, '351523' if self.paint=='red' else '221e20', .69)
                                     for c in color]
                        self.patch([previous[j],previous[j+1],edges[j+1],edges[j]],color)
                if abs(x) == half:
                    for j in range(1,len(edges)-1):
                        self.patch([(x,0,base),edges[j],edges[j+1]],
                                   [low,colors[j],colors[j+1]])
                previous, prev_colors = edges, colors
            for axle,r in wheels:
                self.wheel(axle, side, width, r)
                self.rod((axle,side*(width-.262),r),(axle,side*(width-.246),r),r*.669,'292a31',14)
                # Dark back of the wheel well, just behind the tyre.
                arc = [(axle+(r+.065)*cos(pi*i/16), side*(width-.257),
                        r+(r+.065)*sin(pi*i/16)) for i in range(17)]
                hub = (axle,side*(width-.257),r)
                for p,q in zip(arc,arc[1:]):
                    self.patch([hub,p,q],'1a1820')
        for axle,r in wheels:
            self.box((axle,0,r+.117),(2*(r+.061),2*width-.584,.553),'1a1820')
        self.box((0, 0, base+.042), (length-.08, 2*width-.525, .121), '181c26')
        self.box((0, 0, base+.24), (length-.251, 2*width-.67, .364),'25232b')
        self.ends(half, width, belt)
        x, y, z = self.origin
        self.g.shadow(x+.046, y, length*1.18, 2.84*width, z=z+.008)
        self.g.shadow(x-.044, y-.013, length*.989, 2.385*width, z=z+.007)
        for axle in axles:
            for side in (-1,1):
                self.g.shadow(*self.at((axle,side*(width-.10),0))[:2],.92,.62,z=z+.009)

    def ends(self, half, width, belt):
        # Two rows of lenses and inset slats. All trim is supported on the body.
        for sign in (-1, 1):
            h = half * sign

            def panel(y, z, w, height, color, depth=.012):
                self.box((h+sign*depth, y, z), (.033, w, height), color)

            panel(0, .334, 2*width-.119, .172, '30323d', .044)
            panel(0, .395, 2*width-.155, .024, STEEL, .067)
            panel(0, .284, 2*width-.222, .045, DARK, .07)
            lamps = ('a33840', 'e98366') if sign < 0 else ('bed3e1', 'f5e6b4')
            z = belt-.272
            if sign > 0:
                panel(0, z-.038, 2*width-.92, .209, DARK)
                for v in range(4):
                    panel(0, z-.107+.048*v, 2*width-1.001, .015, '565865', .034)
            else:
                panel(0, z, 2*width-.309, .134, '36333c')
            for side in (-1, 1):
                y = side*(width-.272)
                if self.paint == 'red' and sign > 0:
                    self.rod((h-.04,y,.665), (h+.025,y,.709), .134, '333949', 12)
                    self.rod((h+.017,y,.704), (h+.031,y,.713), .106, '38404f', 16)
                    continue
                if self.paint=='gold' and sign>0:
                    panel(y, z, .337, .172, '292632', .029)
                    panel(y, z+.016, .293, .097, '39343b', .05)
                    panel(y, z-.046, .233, .023, '804832', .052)
                    continue
                panel(y, z, .328, .17, '272832', .029)
                panel(y, z+.019, .296, .083, lamps[0], .049)
                panel(y-side*.03, z-.037, .226, .028, lamps[1], .05)
                panel(y+side*.117, z-.035, .055, .027, 'df8049', .051)
                # The outer amber and tail lenses return along the fender
                # through the same stations as the folded bodywork.
            for side in (-1,1):
                if sign>0 and self.paint in ('red','ivory'):
                    continue
                def rim(t,h0,d):
                    r=.229 if self.paint=='red' else .38
                    return sign*(half-t),side*(width-.077*max(0.,1-t/r)**2+d),h0
                accent='b8313e' if sign<0 else ('786551' if self.paint=='gold' else 'aebdc6')
                for a,b in zip((0,.035,.085),(.035,.085,.14)):
                    for l,u,c,d in ((-.059,.065,'262632',.008),(-.033,.049,accent,.014),
                                    (-.054,-.034,'bc6040' if sign<0 else 'd98b4c',.017)):
                        self.patch([rim(t,z+v,d) for t,v in ((a,l),(b,l),(b,u),(a,u))],c)
            panel(0, .435, .434, .133, DARK, .074)
            panel(0, .435, .392, .101, '39516f', .087)
            panel(0, z, .095, .042, 'd7cbb4', .056)

    def glass(self, a, b, c, d, pillar, sky=GLASS, centre=None):
        # Use one watertight surface for the pillars, seals and curved
        # upper corners. No cutouts, pasted silhouettes or floating trim.
        side = abs(a[1]-b[1]) < .001
        rear = not side and a[0] < 0
        cols = (0,.033,.132,.27,.46,.655,.807,.917,.967,1)
        rows = (0,.039,.24,.48,.695,.855,.965,1)
        def point(i,j):
            u,v = cols[i],rows[j]
            if side and j==len(rows)-2:
                if i in (1,len(cols)-2):
                    v -= .101
                elif i in (2,len(cols)-3):
                    v -= .009
            return mix(mix(a,b,u),mix(d,c,u),v)
        def sky_color(i,j):
            u,v = cols[i],rows[j]
            k = min(3,max(0,j-1))
            base = tint(sky[k],sky[k+1],.8 if j==5 else 1. if j>=6 else 0.)
            # A broad sloping daylight reflection, bright on the rear
            # screen of the west saloon. Interior shapes stay indistinct.
            band = exp(-((u-.29-.22*v)/.33)**2)
            if self.paint=='silver' and rear:
                return tint(base,'fffdf1',.25+.44*band+.12*v)
            strength = .11 if self.paint=='ivory' else .095 if side else .16
            if self.paint=='silver' and side and centre==1:
                strength = .176
            return tint(base,'b4c2cc',strength*band*(.43+.57*v))
        for i in range(len(cols)-1):
            for j in range(len(rows)-1):
                corners = ((i,j),(i+1,j),(i+1,j+1),(i,j+1))
                if i in (0,len(cols)-2):
                    center_post = centre == (0 if i==0 else 1)
                    post = '282934' if center_post else pillar
                    color = [tint(post,'18191f',.18*(1-rows[l])) for k,l in corners]
                elif j in (0,len(rows)-2):
                    color = '272830'
                else:
                    color = [sky_color(k,l) for k,l in corners]
                self.patch([point(k,l) for k,l in corners],color)

    def mirrors(self, x, width, z):
        for s in (-1, 1):
            self.rod((x, s*(width-.142), z-.054),
                     (x-.045, s*(width+.037), z+.024), .023, DARK)
            self.g.ball(self.at((x-.05, s*(width+.085), z+.03)),
                        (.069, .116, .065), DARK, n=8, rings=4)
            self.box((x-.117, s*(width+.085), z+.03), (.014,.14,.062), '93a3af')

    def sedan(self, length, width, axles):
        compact = self.paint == 'red'
        coupe = self.paint == 'gold'
        radius = .301 if compact else .319
        seams = (-.421,.735) if compact else (-.65,.85) if coupe else (-.906,-.127,.914)
        self.hull(length, width, axles, radius, seams)
        low, mid, crease, sill, roof, pillar = self.coat
        if compact:
            back, front, tail, nose, height = -1.44, .916, -1.207, .507, 1.425
        elif coupe:
            back, front, tail, nose, height = -.685, 1.158, -.257, .534, 1.394
        else:
            back, front, tail, nose, height = -1.481, 1.199, -.897, .584, 1.418

        # Shared roof stations for quarter lights, doors, windscreen and roof rails.
        def cabin(x0, x1, side):
            return ((x0, side*(width-.093), .906), (x1, side*(width-.23), height-.068),
                    (x1, side*(width-.267), height-.033),
                    (x1, side*(width-.315), height-.012),
                    (x1, side*(width-.47), height+.001), (x1,0,height+.008))

        def cross(x0, x1):
            return [cabin(x0, x1, i) for i in (-1, 1)]

        rear = cross(back, tail)
        forward = cross(front, nose)
        self.glass(rear[0][0], rear[1][0], rear[1][1], rear[0][1], pillar)
        self.glass(forward[0][0], forward[1][0], forward[1][1], forward[0][1],
                   pillar, ('212a34','303b48','394858','445569','3c4d61'))
        for s, a, b in zip((-1, 1), rear, forward):
            stations = [a]
            if not coupe:
                stations.append(cabin(-.421, -.406, s) if compact else cabin(-.127, -.158, s))
            stations.append(b)
            for i, (left, right) in enumerate(zip(stations, stations[1:])):
                tone = GLASS
                if i==0 and not compact and not coupe:
                    tone=('333b43','404850','47545e','4b5964','414b52')
                if compact:
                    tone = ('242937','282f3e','293442','323b48','323946') if i==0 else (
                        '384452','3e4c57','44505b','4a5661','414e58')
                self.glass(left[0], right[0], right[1], left[1], pillar,
                           tone, None if coupe else 1-i)
            trim = roof if compact else sill
            top = (trim, tint(trim,roof,.32), tint(trim,roof,.68), roof, tint(roof,'e6e5dd',.08))
            for j in range(1,len(a)-1):
                self.patch([a[j],b[j],b[j+1],a[j+1]],
                           [top[j-1],top[j-1],top[j],top[j]])
            for end in (a,b):
                for j in range(1,len(end)-1):
                    self.patch([(end[1][0],0,end[1][2]),end[j],end[j+1]],
                               [pillar,top[j-1],top[j]])
            self.rod((back, s*(width-.084), .92), (front, s*(width-.084), .92), .013, sill)
            for x in ((-.302,) if compact or coupe else (-.736, .057)):
                self.box((x, s*width, .793), (.167, .029, .036), tint(low,mid,.35))
                self.box((x, s*(width+.016), .804), (.149, .019, .018), tint(sill,mid,.31))
            self.box((0, s*(width-.012), .261), (1.49 if compact else 1.84, .042, .042), DARK)
            if not compact and not coupe:
                self.box((0, s*width, .547), (1.858, .021, .022), '353139')
            if coupe:
                self.box((-1.461, s*.792, .929), (1.656,.051,.061), 'c5ad90')
        if coupe:
            self.box((-1.461,0,.915), (1.65,1.55,.048), '524641')
            self.box((-2.279,0,.928), (.041,1.601,.053), 'c5ad90')
        self.mirrors(front-.21, width, 1.0)

    def camper(self):
        self.hull(5.6, 1.006, (-1.105, 1.946), .327)
        # Survey B154 shows the warm shaded side and a thin, bright roof
        # return. Roll the roof onto the side, carrying the colour along
        # the extrusion instead of stacking full-height boxes.
        outline = [(0,.712,'444242'),(1.018,.712,'555350'),(1.038,.747,'69635c'),
                   (1.038,1.03,'706b65'),(1.038,1.46,'7b746e'),
                   (1.038,2.11,'827b76'),(1.038,2.615,'8f8880'),
                   (1.034,2.695,'aaa397'),(1.023,2.729,'ddd5c4'),
                   (.991,2.75,'f1e6d5'),(.92,2.761,'fff5de'),(0,2.765,'f2e9dd')]
        wall = [(-2.805,.86),(-2.731,.38),(-2.496,.14),(-1.71,.04),
                (-.89,.0),(-.26,.07),(.65,.04),(1.103,.21),(1.184,.58)]
        for side in (-1,1):
            def station(x,shade):
                return [((x,side*y,z),
                         tint(c,'49434a',(.26 if side<0 else .0)+.19*shade)
                         if z<2.7 else c) for y,z,c in outline]
            sections = [station(x,t) for x,t in wall]
            for a,b in zip(sections,sections[1:]):
                for i in range(1,len(outline)):
                    points,colors=zip(a[i-1],a[i],b[i],b[i-1])
                    self.patch(points,colors)
            for sec in (sections[0],sections[-1]):
                for a,b in zip(sec[1:],sec[2:]):
                    self.patch([sec[0][0],a[0],b[0]],[sec[0][1],a[1],b[1]])
        # Fibreglass brow and tapered cab. The front glass sits behind
        # thick A-pillars and the separate door quarterlight frames.
        self.glass((2.502,-.869,.988), (2.502,.869,.988),
                   (1.868,.805,1.891), (1.868,-.805,1.891), '948d76',
                   ('29303a','38414b','434c57','505563','3c404b'))
        overhang = [(1.181,1.887),(2.412,1.887),(2.487,1.904),(2.524,1.955),
                    (2.505,2.033),(2.359,2.316),(2.235,2.522),(2.161,2.61),
                    (2.047,2.676),(1.894,2.72),(1.588,2.747),(1.181,2.759)]
        brow = ['48403d','534c47','746b5f','8a8276','b3ab9e','cabeb3',
                'd4cbbd','dfd3c2','eadfce','f5e7d8','faf2de','f2e9dd']
        for i,(p,q) in enumerate(zip(overhang,overhang[1:])):
            self.patch([(p[0],-1.012,p[1]),(p[0],1.012,p[1]),
                        (q[0],1.012,q[1]),(q[0],-1.012,q[1])],
                       [brow[i],brow[i],brow[i+1],brow[i+1]])
        # Short chamfered bonnet slopes down to the front bumper.
        stations=[(2.463,1.066,.943),(2.592,1.025,.936),(2.696,.961,.913),
                  (2.775,.873,.904),(2.827,.755,.882),(2.851,.61,.851),(2.858,.494,.814)]
        for s in (-1,1):
            for i,((x,z,w),(xx,zz,ww)) in enumerate(zip(stations,stations[1:])):
                colors = ('e1d8c5','e7ddcb','e2d5c1','c3b69f','a89f91','8c8474','706b60')
                c,d = colors[i:i+2]
                self.patch([(x,0,z),(x,w*s,z-.054),(xx,ww*s,zz-.054),(xx,0,zz)],
                           [c,tint(c,'776e62',.17),tint(d,'776e62',.17),d])
                self.patch([(x,w*s,z-.054),(x,(w+.025)*s,.509),
                            (xx,(ww+.025)*s,.509),(xx,ww*s,zz-.054)],
                           [tint(c,'776e62',.17),'736e64','736e64',tint(d,'776e62',.17)])
            self.box((2.81,s*.946,.702),(.112,.087,.177),'b0643b')
            # Seat the lens proud of the amber housing. Coincident side
            # walls shimmer as the camera passes the cab.
            self.box((2.825,s*.953,.769),(.093,.087,.022),'f1b56e')
            self.box((2.774,s*.842,.412),(.211,.246,.178),'24252b')
        for s in (-1, 1):
            pane = [(x,s*1.012,z) for x,z in overhang]
            for j in range(1,len(pane)-1):
                tri = [pane[0],pane[j],pane[j+1]]
                self.patch(tri,[tint('716a61','a39b90',(z-1.887)/.88) for x,y,z in tri])
            self.box((1.718,s*1.024,2.363),(.924,.036,.362),'302f30')
            self.patch([(x,s*1.052,z) for x,z in ((1.309,2.223),(2.127,2.223),
                        (2.127,2.503),(1.309,2.503))],
                       ['343943','3c4550','454e56','48515b'])
            def door(x,z,extra=0):
                return (x,s*(1.012-.085*max(0,z-.883)+extra),z)
            # A continuous light-coloured cab with a recessed dark seal,
            # blue-tinted glazing and a genuine vertical divider.
            body=[(1.182,.598),(1.487,.633),(1.548,.73),(2.155,.732),
                  (2.723,.791),(2.49,1.065),(1.866,1.897),(1.182,1.897)]
            # The lower contour is concave at the wheel opening.
            # A fan from the bottom corner folds the first two triangles.
            for p,q in zip(body,body[1:]+body[:1]):
                tri=[(1.81,1.15),p,q]
                self.patch([door(*p) for p in tri],[
                    '81776a' if z<.77 else 'b5aa98' if z<1.5 else '938772' for x,z in tri])
            for a,b in zip(((2.502,.869,.988),(1.868,.805,1.891)),
                           ((2.49,1.065),(1.866,1.897))):
                self.rod((a[0],a[1]*s,a[2]),door(*b),.043,'918974',8)
            self.patch([(2.502,s*.869,.988),door(2.49,1.065),door(1.866,1.897),(1.868,s*.805,1.891)],'aaa18f')
            rim=[(1.305,1.15),(2.389,1.15),(2.327,1.264),(1.888,1.758),
                 (1.773,1.846),(1.335,1.846),(1.305,1.768)]
            def inset(p,scale,d):
                x,z=p
                return door(1.641+(x-1.641)*scale,1.431+(z-1.431)*scale,d)
            self.patch([inset(p,1,.034) for p in rim],'302f31')
            self.patch([inset(p,.911,.047) for p in rim],
                       ['3e444b','242731','353943','4a5059','4e545a','4a5054','454950'])
            self.rod(door(1.934,1.155,.062),door(1.887,1.731,.062),.022,'23252b',8)
            self.rod(door(1.227,.59,.019),door(1.227,1.859,.019),.012,'615a52',6)
            self.rod(door(2.342,1.003,.027),door(2.366,.681,.027),.011,'756c61',6)
            self.box((1.318,s*1.056,.953),(.09,.038,.116),'483732')
            self.box((1.319,s*1.078,.987),(.07,.019,.029),'887160')
            self.rod(door(2.191,1.042,.037),(2.302,s*1.204,1.312),.036,'292528')
            self.box((2.243,s*1.222,1.32),(.113,.124,.251),'1d1c21')
            self.box((2.185,s*1.224,1.345),(.016,.104,.164),'53575b')

            def detail(x, z, w, h, color, depth=.013):
                self.box((x, s*(1.038+depth), z), (w,.032,h), color)

            for x in (-2.748, 1.13):
                detail(x, 1.743, .048, 1.955, '88837b', .034)
            for v, c in enumerate(('405751','606f63','455e5a')):
                detail(-.81, .86+.073*v, 3.786, .052, c, .011)
            detail(-.81, 1.079, 3.786, .032, '92917c', .011)
            detail(.674, .728, .405, .633, '7c7a72', .052)
            detail(.674, .728, .346, .564, '969286', .074)
            # Door on the kerb side. Its rear window has a slanted
            # blind, while the other flank has a single dark window.
            entry = s < 0
            if entry:
                detail(-.814,1.4,.862,2.03,'615c57',.039)
                detail(-.814,1.4,.821,1.99,'817971',.058)
                detail(-.524,1.231,.07,.111,'474141',.076)
                detail(-.814,.375,.896,.087,'36353b',.086)
            panes = ((-.814,.54),(-2.04,.97)) if entry else ((.126,1.448),)
            for x,span in panes:
                z = 1.921
                d = .076 if span < .6 else .026
                detail(x,z,span+.082,.655,'5e5b59',d)
                detail(x,z,span+.046,.612,'333138',d+.019)
                def pane(u,v):
                    return x+span*(u-.5),s*(1.038+d+.05),z+.55*(v-.5)
                if entry and span>.9:
                    self.patch([pane(0,0),pane(1,0),pane(.48,1),pane(0,1)],
                               ['39373b','484349','36343e','37333a'])
                    self.patch([pane(1,0),pane(1,1),pane(.48,1)],
                               ['524e50','716863','665e5e'])
                else:
                    self.patch([pane(0,0),pane(1,0),pane(1,1),pane(0,1)],
                               ['22212a','222731','2e323c','262932'])
                    detail(x+span/2-.116,z-.204,.088,.047,'817d77',d+.046)
            for i in range(4):
                detail(-2.403, .86+i*.063, .224, .024, '66666c', .037)
            if not entry:
                for brace in (-2.292,-2.024):
                    detail(brace,.96,.057,.338,'aca69a',.054)
            self.box((-2.829,s*.807,1.063), (.068,.352,.154), '782b40')
            self.box((-2.864,s*.81,1.079), (.018,.31,.052), 'd46568')
            self.box((-2.827,s*.84,2.576), (.055,.143,.059), 'cf8754')
        self.patch([(-2.811,u,h) for u,h in ((-1.034,1.053),(1.034,1.053),
                                  (1.034,2.698),(-1.034,2.698))],
                   ['aaa399','a29b93','c7bfb1','c9c4ba'])
        self.box((-2.825,0,1.841),(.059,1.024,.751),'777477')
        self.patch([(-2.866,u,h) for u,h in ((-.471,1.51),(.471,1.51),(.471,2.172),(-.471,2.172))],
                   ['5c5c62','65656a','777881','797d84'])


def build(g):
    from street_layout import frame
    # Wheel contact points in the oblique parking bays are independent
    # constraints on scale (especially the van in B152 and B154).
    for x,y,turn,z in ((-13.048,-10.676,-1,0),(-19.27,-16.94,1,0)):
        frame(g,x,y,angle=pi/4 if turn<0 else .79,size=(.694,.759,.792),paint='paint.camper')
        g.group('停靠车辆 · 厢式房车')
        Vehicle(g,0,0,turn,'ivory',z).camper()
    frame(g,-17.12,-18.41,angle=.44,size=.83,paint='paint.silver')
    g.group('停靠车辆 · 双色轿车')
    Vehicle(g,0,0,1,'silver').sedan(4.486,.891,(-1.363,1.35))
    for name,tone,length,width,axles,a,b in (
        ('银灰轿车','pewter',4.486,.891,(-1.363,1.35),(13.75,-11.59),(42.18,-47.72)),
        ('白顶两厢车','red',3.42,.842,(-1.15,1.15),(17.055,-14.216),(44.775,-44.275)),
        ('金色长尾车','gold',4.926,.924,(-1.51,1.456),(20.40,-17.42),(47.566,-40.826)),
    ):
        for (x,y),turn in ((a,-1),(b,1)):
            frame(g,x,y,angle=turn*pi/4,size=(.841,.832,.856),paint='paint.'+tone)
            g.group('停靠车辆 · '+name)
            Vehicle(g,0,0,turn,tone).sedan(length,width,axles)
    g.reset_frame()
