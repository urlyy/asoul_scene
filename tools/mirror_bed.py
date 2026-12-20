"""Generate the seamless small stones visible at steep angles on the mirror lake."""
from pathlib import Path
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

def stones(size=1536):
    rng = np.random.default_rng(290)
    def field(scale):
        f = gaussian_filter(rng.standard_normal((size,size), dtype=np.float32), scale, mode='wrap')
        return f / f.std()

    # Perturb the cell boundaries before evaluating rounded, worn edges.
    rows = 76
    y, x = np.mgrid[:size,:size].astype('f') * (rows/size)
    for channel in (x, y):
        channel += .086*field(7) + .022*field(2) + .24*field(31)
    grid = np.mgrid[:rows,:rows].reshape(2,-1).T
    seeds = (grid + rng.uniform(.06,.94,grid.shape)) % rows
    dist, ids = cKDTree(seeds, boxsize=rows).query(np.stack([x,y],-1), k=3, workers=4)
    edge = np.minimum(dist[:,:,1]-dist[:,:,0], .76*(dist[:,:,2]-dist[:,:,0]))
    crown = (1.-np.exp(-edge*6)) * np.clip(1.2-dist[:,:,0]**2, 0, 1)
    sun = np.roll(crown,2,axis=0)-np.roll(crown,-2,axis=0)
    tint = rng.normal(size=(len(grid),3)) * [7,6,5]
    tone = rng.normal(size=len(grid))*14
    value = 95 + 31*crown - 27*sun + tone[ids[:,:,0]] + 6*field(3) + 5*field(1) + 9*field(26)
    rgb = value[:,:,None] + [10,7,48] + tint[ids[:,:,0]]
    return gaussian_filter(np.clip(rgb,26,236), (.94,.94,0), mode='wrap').astype('uint8')

if __name__ == '__main__':
    out = Path(__file__).resolve().parents[1]/'.work/mirror/bed.jpg'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(cv2.imencode('.jpg',stones()[:,:,::-1], [cv2.IMWRITE_JPEG_QUALITY,94])[1])
