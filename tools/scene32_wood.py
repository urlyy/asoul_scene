"""Scene 32. Quarter- and flat-sawn lengths, before the colour of the finish.

The repeat spans two metres along the fibres (u) and one metre across (v).
Sample the same field on adjacent facets, including the edges of the rebates.
"""
from functools import lru_cache
import cv2
import numpy as np

_W, _H = 2048, 1024
_AMPLITUDE = {'oak': 1., 'varnish': .68, 'paint': .29}


@lru_cache(maxsize=1)
def _figure():
    rng = np.random.default_rng(32346)
    y, x = np.indices((_H, _W),dtype=np.float32)
    u, v = x/_W, y/_H

    def noise(a,b,t=v):
        # Periodic stochastic bands. Sample in the warped coordinates so
        # pores and fine rays follow the grain even next to a knot.
        field = rng.standard_normal((b,a),dtype='f')
        return cv2.remap(field, u*a, t*b, cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP)

    t = v + .0055*noise(4,6) + .0014*noise(9,23) + .00041*noise(19,59)
    hearts = np.zeros_like(u)
    for cx,cy,rx,ry in [(.27,.12,.135,.059),(.79,.64,.162,.076),
                        (.528,.389,.102,.042),(.081,.81,.062,.031)]:
        a = ((u-cx+.5)%1-.5)/rx
        b = ((t-cy+.5)%1-.5)/ry
        d = a*a+b*b
        whorl = np.exp(-d*1.3)
        t -= ry * b * whorl * .84
        kernel = np.sqrt(2.15*a*a + .76*b*b)
        hearts += np.exp(-kernel*kernel*4)*np.cos(kernel*49)*.038 - .135*np.exp(-d*39)
    bands = noise(5,64,t)
    # Vary the slope between sawn faces. Uneven latewood spacing avoids a
    # regular comb of stripes; the diffused stain is a lower frequency field.
    axis = np.sin(np.pi*4*t) + .075*noise(4,7)
    width = np.sqrt(axis*axis + .038 + .017*noise(6,4))
    rings = 13.3*width + .133*bands + .3*noise(5,21,t)
    dark = np.exp(-((rings%1-.48)/.166)**2)
    pore = noise(48,846,t)
    values = (.034*noise(4,28,t) + .017*noise(11,43,t)
              + .016*noise(9,124,t) + .017*noise(11,318,t)
              + .010*noise(14,685,t) + .007*noise(170,992,t)
              + .009*rng.standard_normal(u.shape,dtype='f')
              - .041*dark + .008*pore - .048*np.maximum(pore-1.,0) + hearts)
    values -= values.mean()
    return values.astype('f')


def grain(u, v, finish='oak'):
    """Multiplicative RGB tint for a curved, painted or custom-shaded part."""
    u,v = np.broadcast_arrays(np.asarray(u,dtype='f'),np.asarray(v,dtype='f'))
    sampled = cv2.remap(_figure(), u*_W, v*_H, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    return 1 + (_AMPLITUDE[finish]*sampled[:,:,None])*np.array([.91,1.06,1.18],dtype='f')


def timber(m, finish='oak'):
    if not hasattr(m, 'wood_maps'):
        m.wood_maps = {}
    if finish not in m.wood_maps:
        tint = _figure()[:,:,None]*np.array([.91,1.06,1.18],dtype='f')
        image = (1+_AMPLITUDE[finish]*tint)*np.array([233,230,226],dtype='f')
        m.wood_maps[finish] = m.texture('Timber '+finish, image, 96)
    return m.wood_maps[finish]
