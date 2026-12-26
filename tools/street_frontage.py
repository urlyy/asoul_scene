"""Surface maps for the west shop, in local wall space. Generate with system Python."""
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1] / '.work/extend2/maps'


class Sheet:
    def __init__(self, width, height, seed):
        self.rng = np.random.default_rng(seed)
        self.size = width, height
        self.x = (np.arange(width, dtype=np.float32)[None, :] + .5) / width
        self.y = 1 - (np.arange(height, dtype=np.float32)[:, None] + .5) / height

    def noise(self, w, h):
        return cv2.resize(self.rng.standard_normal((h, w), dtype=np.float32), self.size,
                          interpolation=cv2.INTER_CUBIC)

    def save(self, name, rgb):
        data = np.clip(np.rint(rgb), 0, 255).astype(np.uint8)
        buf = cv2.imencode('.jpg', data[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 96])[1]
        (ROOT / (name+'.jpg')).write_bytes(buf.tobytes())


def bell(a):
    return np.exp(-a*a)


def brick():
    s = Sheet(2304, 704, 882)
    x, z = s.x * 10.35, s.y * 3.01
    # Fired tile, staggered by half a tile on alternating courses. The top
    # and bottom lips receive different amounts of reflected skylight.
    v = z / .113 + .012*s.noise(24, 15)
    u = x / .285 + .5*(np.floor(v) % 2) + .014*s.noise(68, 6)
    tone = s.rng.standard_normal((32, 48), dtype=np.float32)[np.floor(v).astype(int), np.floor(u).astype(int)]
    du, dv = ((a+.5) % 1 - .5 for a in (u,v))
    joint = np.maximum(bell(du/.021), bell(dv/.056))
    d = 3.5*tone + 2.6*s.noise(11, 7) + 2*s.noise(122, 40) + 3.6*s.noise(*s.size)
    d += -18*joint + 8*bell((dv+.083)/.049) - 4*bell((dv-.071)/.045) + 3*bell((du-.031)/.012)
    d -= (19+3*s.noise(133, 3))*np.exp(-5*(3.01-z)) + 17*np.exp(-5*z)
    # Gently darken the reveal and soft shadow below the rain hood.
    d -= 9*bell((x-8.44)/1.93)*bell((z-2.38)/.67)
    base = np.array([83, 67, 60], np.float32) + d[:,:,None]
    base[:,:,0] += 1.7*tone
    s.save('westBrick', base)


def glazing():
    s = Sheet(896, 768, 521)
    x,y = s.x,s.y
    # Smoked plate glass, with a rough reflection of the sill, opposite
    # parapets and street trees. The door leaves share the same horizon.
    haze = .62*s.noise(5, 4) + .26*s.noise(19, 7) + .12*s.noise(51, 25)
    band = .5 + .5*np.tanh((y-.491-.055*x+.009*haze)/.027)
    light = 7.9*band + 3.2*haze + 1.04*s.noise(155, 13) + 1.4*s.noise(*s.size)
    light += 4*bell((y-.41+.071*x)/.073) - 12*bell((y-1)/.144)
    light += 3.4*bell((x+.56*y-.74)/.12) - 9*bell(y/.13)
    for t in (.122,.156,.426,.633,.693,.902):
        light -= 3.2*bell((x-t+.014*y)/.009)*bell((y-.508)/.279)
    base = np.array([46, 43, 52],np.float32) + light[:,:,None]
    s.save('westWindow', base)
    for lo,hi,col in [(0,.199,(31,53,86)),(.293,.344,(20,39,74)),(.331,.35,(36,65,101))]:
        mask = np.clip(np.minimum(y-lo, hi-y)*310+.5, 0, 1)[:,:,None]
        base = base*(1-mask) + (np.float32(col)+.71*light[:,:,None])*mask
    s.save('westDoor', base)


def ribbing():
    s = Sheet(2048, 352, 7247)
    u,v = s.x,s.y
    h = (v*16) % 1
    base = np.where(((v>=.3125)&(v<.625))[:,:,None],
                    np.float32([89,27,27]), np.float32([37,62,79]))
    d = -23*bell(h/.142) - 12*bell((1-h)/.147) + 8*bell((h-.741)/.175)
    d = d + 2*s.noise(77, 5) + 1.25*s.noise(377, 6) + 1.9*s.noise(*s.size)
    d += 2.2*s.noise(9, 4) - 12*bell((v-1)/.137) - 5*bell(v/.116)
    s.save('westRib',base+d[:,:,None])


def awning():
    s = Sheet(1024, 320, 7248)
    u,v = s.x,s.y
    # Each panel catches a different portion of the reflected sign. Keep
    # the highlight below the rolled rim and carry it across the bend.
    t = (3*u)%1
    d = -13*bell((v-1)/.18) + 4*bell((v-.36)/.26) - 10*bell(v/.11)
    d = d + 1.25*s.noise(30, 11) + 1.2*s.noise(*s.size) - 9*bell((t-.5)/.59)**12
    d -= 10*bell(np.minimum(t,1-t)/.04)
    d += 135*u*bell((t-.96)/.055)*bell((v-.582)/.15)
    peak = bell((v-.586-.012*s.noise(10, 1))/.126)
    light = (7 + 252*u**2) * (.069 + .931*bell((t-.481)/.241))
    base = np.float32([82,23,19])+d[:,:,None]
    base += (peak*light)[:,:,None]*np.float32([1.,.88,.76])
    s.save('westEnamel',base)


if __name__ == '__main__':
    ROOT.mkdir(parents=True, exist_ok=True)
    brick()
    glazing()
    ribbing()
    awning()
