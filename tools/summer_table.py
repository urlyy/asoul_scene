"""30. Turned bronze side table, cut flowers and chilled lime drink.
Reference: P1 录播 上 at 00:15, 00:33, 00:41 and 12:10.
Local +Z is up. All illumination is attached to surfaces, including soft
contact shadows on the round top and the blue and gold window reflections.
"""
from math import cos, sin, exp, pi
import numpy as np

TABLE = np.array([-2.762, -1.91, 0.])
TOP = .737
VASE = np.array([-.043, .101, TOP])
GLASS = np.array([.176, .042, TOP])
UP = np.array([0., 0., 1.])


def unit(v):
    return v / np.linalg.norm(v)


def tangent_axes(n):
    u = unit(np.cross(n, UP if abs(n[2]) < .97 else [0., -1., 0.]))
    return u, np.cross(n, u)


def build(mesh):
    rng = np.random.default_rng(2945)
    verts, faces, colors = [], [], []

    def group(name, repeat=False):
        mesh(name, np.array(verts)+TABLE, faces.copy(), np.clip(colors, 0, 255))
        if repeat:
            # A second arrangement behind the right end of the backrest (07:40).
            other = np.array([1.805, -.36, .448]) + (np.array(verts)-VASE)*(.59/.55101619)
            mesh(name+' by screen', other, faces.copy(), np.clip(colors, 0, 255))
        verts.clear()
        faces.clear()
        colors.clear()

    def turn(profile, light, loc=(0, 0, 0), n=72, axis=UP):
        """Spin the whole section including beveled rims and inside walls."""
        ex, ey = tangent_axes(axis)
        ring = []
        for j, (radius, z, *extra) in enumerate(profile):
            last, ring = ring, []
            for k in range(n if radius else 1):
                t = k*(2*pi/n)
                u, v = cos(t), sin(t)
                ring.append(len(verts))
                verts.append(loc+radius*(u*ex+v*ey)+z*axis)
                colors.append(light(radius, z, u, v, *extra))
            if j:
                for k in range(n):
                    a, b = k, (k+1) % n
                    if len(last) == 1:
                        faces.append((last[0], ring[b], ring[a]))
                    elif len(ring) == 1:
                        faces.append((last[a], last[b], ring[0]))
                    else:
                        faces.append((last[a], last[b], ring[b], ring[a]))

    # Reference silhouette, measured from waist to foot in the 12:10 view.
    def bronze(r, z, u, v, facet='body'):
        if facet == 'tray':
            a, b = (r*u-VASE[0])**2+(r*v-VASE[1])**2, (r*u-GLASS[0])**2+(r*v-GLASS[1])**2
            occlusion = .28*exp(-a/.004)+.22*exp(-b/.004)
            wash = (1-.26*r*r-occlusion-.14*exp(-a/.021)-.09*exp(-b/.018))
            return np.array([141,120,121])*wash+r*u*np.array([52,31,13])+exp(-b/.011)*np.array([19,18,5])
        right = max(0., .88*u-.47*v)**5
        left = max(0., -.58*u-.81*v)**26
        if facet == 'lip':
            return np.array([102,87,89])+right*np.array([53,37,27])+left*np.array([32,98,133])+max(0.,.45*u-.89*v)**4*np.array([128,126,118])
        if facet == 'ring':
            return np.array([104,77,60])+max(0.,.83*u-.55*v)**9*np.array([153,146,118])+left*np.array([62,71,86])
        if z < .37:
            col = np.array([90,71,74])+right*np.array([31,33,49])+left*np.array([10,20,30])
            return col*(.66+.3*exp(-((z-.102)/.116)**2))
        lum = .96-.29*exp(-((z-.394)/.115)**2)-.22*exp(-((z-.71)/.018)**2)
        return lum*np.array([116,85,77])+right*np.array([65,34,36])+left*np.array([-3,8,16])

    section = [(0.,0.),(.265,0.),(.27,.004),(.270,.006,'ring'),(.266,.009)]
    for t in np.linspace(0.,1.,29):
        section.append((.076+.182*(1-t)**2.5,.012+.352*t))
    section.extend([(.077,.366),(.081,.369,'ring'),(.081,.376,'ring'),(.077,.379)])
    for t in np.linspace(0.,1.,35):
        # Cubic: vertical tangent at the lower end, almost flat under the lip.
        r = .077+.013*t+.27*t*t
        z = .381+.576*t-.24*t*t
        section.append((r,z))
    section.extend([(.368,.721),(.376,.725),(.378,.73,'lip'),(.377,.734,'lip'),(.373,.737,'lip')])
    section.extend([(r,TOP,'tray') for r in np.linspace(.368,0.,28)])
    turn(section, bronze, n=104)
    group('Tulip pedestal')

    def vessel(r, z, u, v, value):
        shine = max(0.,.69*u-.723*v)**9
        a = np.array(value, float)
        if z < .032:
            vein = sin(24*u+26*v+124*z+sin(318*z))
            return a*(1+.13*u-.19*max(0.,vein)**13)+shine*38
        return a+.8*u*np.array([21,10,5])+shine*np.array([11,4,1])

    # Small stone collar below the satin ceramic.
    turn([(0,0,(63,48,51)),(.038,0,(85,71,76)),(.042,.004,(136,126,140)),
          (.045,.029,(183,166,173)),(.0455,.031,(194,184,187)),(.046,.032,(143,108,85)),
          (.050,.046,(144,110,85)),(.057,.08,(156,125,102)),(.0635,.12,(177,148,128)),
          (.066,.148,(191,162,137)),(.065,.160,(196,169,145)),(.062,.17,(206,179,153)),
          (.057,.178,(218,195,171)),(.052,.184,(226,204,183)),(.046,.188,(236,215,192)),
          (.041,.190,(242,224,205)),(.032,.190,(219,200,182)),(.029,.186,(139,86,79)),
          (.033,.177,(74,37,45)),(.039,.151,(53,24,36)),(0.,.136,(36,14,26))], vessel, VASE)
    group('Stone foot and porcelain', repeat=True)

    def juice(r, z, u, v, value):
        edge = abs(.963*u+.268*v)**10
        white = max(0.,.946*u-.325*v)**46
        return np.array(value)+(white+.61*edge)*np.array([36,28,112])+v*np.array([9,14,27])

    turn([(0,0,(135,106,64)),(.031,0,(189,163,126)),(.037,.001,(244,219,189)),
          (.041,.004,(254,248,230)),(.044,.008,(241,230,165)),(.051,.016,(247,235,86)),
          (.057,.025,(249,235,70)),(.061,.035,(253,241,86)),(.062,.046,(255,246,96)),
          (.061,.057,(255,250,120)),(.059,.074,(255,250,130)),(.052,.117,(255,252,96)),
          (.048,.139,(253,255,115)),(.047,.142,(253,255,228)),(.043,.143,(249,242,206)),
          (.038,.14,(252,244,137)),(0.,.139,(243,222,110))], juice, GLASS)
    # Open glass rim and two narrow specular highlights.
    def glass(r, z, u, v, value):
        return np.array(value)+max(0,.956*u-.294*v)**25*47+max(0,-.735*u-.68*v)**19*37
    turn([(.047,.141,(240,236,209)),(.043,.163,(182,193,214)),(.042,.164,(244,245,253)),
          (.040,.164,(234,237,252)),(.039,.163,(161,192,221)),(.043,.141,(211,217,219))], glass, GLASS)

    # Drinking straw, with a real hollow.
    turn([(0.,0,(71,112,155)),(.005,0,(85,154,178)),(.005,.071,(77,184,206)),
          (.004,.072,(194,231,245)),(.003,.071,(47,123,161)),(.003,.064,(33,75,103)),
          (0.,.061,(28,65,100))],glass, GLASS+(.019,.006,.131),24,unit(np.array([.055,.03,1.])))

    def lime(r,z,u,v,value):
        return np.array(value)*(1+.14*u+.1*v)
    axis = unit(np.array([.875,-.465,.138]))
    loc = GLASS+(-.001,-.042,.164)
    turn([(0.,-.006,(179,216,85)),(.026,-.006,(210,228,114)),(.0285,-.006,(218,231,130)),
          (.03,-.005,(93,157,42)),(.03,.004,(88,176,40)),(.029,.006,(130,182,58)),
          (.026,.006,(225,237,140)),(.024,.006,(199,222,124)),(0,.006,(202,226,95))],
         lime,loc,54,axis)
    u,v=tangent_axes(axis)
    for k in range(9):
        j = len(verts)
        for a,r in [(0,.003),(.029,.024),(.31,.025),(.608,.024)]:
            a+=k*pi*2/9
            verts.append(loc+r*(cos(a)*u+sin(a)*v)+.0064*axis)
            colors.append((158+12*cos(5*a),206+8*sin(a),70))
        faces.append((j,j+1,j+2,j+3))
    group('Lime juice')

    def branch(a,b,r):
        def twig(radius,z,u,v,rgb):
            return np.array(rgb)*(1+.12*v+.13*u)
        turn([(r,0.,(55,13,28)),(.48*r,np.linalg.norm(b-a),(86,20,50))],twig,a,5,unit(b-a))

    def blossom(center, diameter, color):
        n = unit(rng.normal(size=3))
        u,v = tangent_axes(n)
        j = len(verts)
        verts.append(center)
        colors.append(color*.65)
        for i in range(10):
            a = i*pi/5
            ray = cos(a)*u+sin(a)*v
            verts.append(center+diameter*((.51 if i%2 else .31)*ray+.26*n))
            colors.append(color*(1+.15*ray[2]+.10*ray[0]))
            faces.append((j,j+1+i,j+1+(i+1)%10))

    # Separate arching stems, each carrying alternating sprays.
    for i in range(21):
        a = i*2.39996
        direction = np.array([cos(a),sin(a),0.])
        base = VASE+.014*direction+.156*UP
        spread = (.216 if i<10 else .138 if i<17 else .052)*rng.uniform(.75,1.05)
        height = (.42-.79*spread)+rng.uniform(-.035,.043)
        def stem(t):
            return base+direction*spread*t**1.65+UP*height*(1.29*t-.29*t*t)
        for k in range(8):
            branch(stem(k/8),stem((k+1)/8),.0038-.00034*k)
        for j in range(8):
            t = .26+.09*j
            ang = a+j*2.4
            p = stem(t)
            ray = unit(np.array([cos(ang),sin(ang),1.1])+direction*.64)
            arm = (.067-.047*t)*ray
            branch(p,p+arm,.00155)
            for f in range(6):
                center = p+arm*(.17+f*.16)+rng.normal(size=3)*.0034
                col = np.array([155.,31.,87.])*rng.uniform(.7,1.26)*(.78+.24*t)
                blossom(center,rng.uniform(.010,.019),col)
    group('Plum sprays', repeat=True)
