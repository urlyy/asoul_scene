"""28 | Surface maps for the beach and ash. World units in metres."""
import numpy as np


# A single UV grid covers both the swing and the outlying strand. Keep
# the original texel size around the seat, stretching only the far field.
SAND_SIZE = 3072
PIXELS_PER_METRE = 2560 / 12


def sand_axis(extent):
    half = SAND_SIZE / (2 * PIXELS_PER_METRE)
    x = np.linspace(-half, half, 97)
    outer = np.maximum(0, (abs(x)-4.2)/(half-4.2))
    return x + np.sign(x)*(extent-half)*outer**5


def beach(grid):
    x, y = sand_axis(57), sand_axis(49)
    def point(u, v):
        return (x[round(u*(len(x)-1))], y[round(v*(len(y)-1))], 0), [255]*3, (u,1-v)
    grid('Beach', len(x)-1, len(y)-1, point, 'sand')


def generate(temp, parts, sprigs, sun, shore, rope_x, eye):
    import cv2
    rng = np.random.default_rng(2828)

    def save(name, rgb, quality):
        bgr = np.uint8(np.clip(rgb, 0, 255))[:, :, ::-1]
        cv2.imencode('.jpg', bgr, [cv2.IMWRITE_JPEG_QUALITY, quality])[1].tofile(str(temp/(name+'.jpg')))

    def noise(rows, cols):
        return cv2.resize(rng.standard_normal((rows, cols), dtype='f'), (w, h), interpolation=cv2.INTER_CUBIC)

    # Long cut fibres, sparse pores, and a fine wandering latewood line.
    # The UVs never wrap during the length of a post.
    w, h = 1024, 3072
    y, x = np.indices((h, w), dtype='f')
    t = x + noise(6, 4)*5 + noise(29, 26)*1.35 + noise(6, 39)*3
    rings = np.sin(t*.51 + noise(4, 18))
    grain = noise(15, 235)*7 + noise(32, 315)*5 + noise(7, 77)*4
    grain += noise(94, 411)*4 + noise(h, w)*3.4
    grain -= np.maximum(noise(250, 362)-1.44, 0)*19
    grain = cv2.remap(grain, t, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    grain += 3.7*rings - np.maximum(rings-.72, 0)*27
    save('ash', [250,231,191]+grain[:,:,None]*np.float32([1.,1.08,1.15]), 94)
    # Same cuts and UVs, brighter fibres where sunlight falls on the seat.
    save('seat', [254,242,207]+grain[:,:,None]*np.float32([.72,.87,.96]), 94)
    w, h = 512, 512
    y, x = np.indices((h, w), dtype='f')
    radius = np.hypot(x-198, y-1600)+noise(8,6)*2.5
    end = noise(h,w)*5+noise(100,125)*6+np.sin(radius*.71)*10
    save('endcut', [234,206,162]+end[:,:,None], 94)

    # Project the cross-section of each beam, including the gaps in the seat
    # and the different heights of the upper foliage, then blur in ground units.
    w = h = SAND_SIZE
    def project(points):
        q = np.array(points)
        xy = q[..., :2]+q[..., 2:]*-sun[:2]
        return np.int32(np.rint(xy*PIXELS_PER_METRE+(w-1)*.5))
    shadow = np.zeros((h,w), 'f')
    leaves_mask = np.zeros_like(shadow)
    def hull(dst, points):
        cv2.fillConvexPoly(dst, cv2.convexHull(project(points)), 1.)
    for name,a,b,W,D,X,Y,_ in parts:
        # A short strip of light enters through the rear seat joint. Use
        # the flat portion of the two bevels here, before softening the cast.
        if name == 'Slat' and a[1] > .2:
            W, D = .057, .014
        hull(shadow, [p+X*u*W+Y*v*D for p in (a,b) for u in (-.5,.5) for v in (-.5,.5)])
    for a,b,leaves in sprigs:
        for p,axis,cross in leaves:
            hull(leaves_mask, [p,p+axis,p+.45*axis+cross,p+.45*axis-cross])
    for s in (-1,1):
        for side in (-1, 1):
            sling = [[s*rope_x+side*.0165,0,2.163],[s*rope_x+side*.032,0,eye]]
            cv2.line(shadow,*project(sling),1.,5)
        for arc in np.linspace(0,1,40):
            point = [.75*s,.30-.694*np.cos(arc*1.571),.687+.426*np.sin(arc*1.571)]
            cv2.circle(shadow,project(point),9,1.,-1)
    hull(shadow,[[-.4,0,.63],[.70,.08,.63],[.66,.26,1.12],[-.3,.24,1.12]])
    # Light filtered through the high foliage reaches a wider band than
    # the low seat. Sample the projected leaf silhouettes across the penumbra.
    leaves_mask = cv2.GaussianBlur(leaves_mask,(0,0),3.8)
    foliage = .69*leaves_mask + .18*np.roll(leaves_mask, 21, axis=0)
    foliage += .36*np.roll(leaves_mask, -40, axis=0)
    shadow = cv2.GaussianBlur(shadow,(0,0),4.75)
    shadow += (1-shadow)*np.minimum(foliage,1.)
    # Match the interpolation used by the exported mesh, including where
    # it crosses the wet-sand line. There is no separate outer base colour.
    def axis_pixels(extent):
        a = sand_axis(extent)
        return np.interp(np.arange(w)+.5, np.linspace(0,w,len(a)), a).astype('f')
    x, y = axis_pixels(57)[None,:], axis_pixels(49)[:,None]
    # Shallow ripples run diagonally across the view. Use a different
    # frequency for the brighter slope so they break up at grazing angles.
    coord = y+.81*x + noise(5,6)*.095 + noise(26,22)*.052 + noise(84,81)*.0068
    phase = coord*68 + noise(42,38)*1.15
    streak = np.sin(phase)+.42*np.sin(phase*1.93+noise(12,9))
    field = -np.maximum(streak-.47, 0)**1.55*13 + 2.3*np.cos(phase)
    field *= np.clip(.62+.31*noise(6,9),.12,1.42)
    field += np.maximum(0, np.cos(phase+.85)-.51)**1.3*(7+24*shadow)
    # Attenuate the short waves before they become smaller than two
    # texels. Long, shallow variations continue across the whole beach.
    radius = np.hypot(x,y)+.34*noise(8,8)
    fade = np.clip((7.2-radius)/3.8,0,1)
    field *= fade*fade*(3-2*fade)
    field += noise(h,w)*(1.3*fade+.65) + .86*noise(11,9) + noise(3,2)*1.3
    wet = np.exp(-np.maximum(0,shore(x)-y)*1.15)
    shadow = np.clip(shadow+noise(460,470)*.027*shadow*(1-shadow),0,1)
    # A planted foot cuts off the penumbra on the sunny side of the post.
    for s in (-1,1):
        for r in (-1,1):
            foot = np.clip((.16-abs(x-s*1.352))*11,0,1)
            shadow *= 1-foot*np.exp(-((y-r*1.37+.092)/.056)**2)
    for i, (sunlit, dark, wash) in enumerate(zip([239,212,196],[96,103,131],[220,198,196])):
        layer = sunlit+wet*(wash-sunlit)
        layer += shadow*(dark-layer)+field*(1-.16*shadow)
        for s in (-1,1):
            for r in (-1,1):
                dist = ((x-s*1.352)**2+(y-r*1.37)**2)
                layer -= (1-.8*shadow)*(16*np.exp(-62*dist) + 39*np.exp(-176*dist))
        if i==0:
            sand = np.empty((h,w,3),'f')
        sand[:,:,i] = layer
    save('sand', sand, 95)
