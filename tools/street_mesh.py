"""Batched geometry for the extension to scene 2, in Blender metres."""
from collections import defaultdict
from functools import lru_cache
from math import cos, sin, pi, tau, sqrt
import numpy as np


@lru_cache(None)
def rgb(code):
    return tuple(bytes.fromhex(code.lstrip('#')))


@lru_cache(None)
def ring(n):
    return [(cos(tau*i/n),sin(tau*i/n)) for i in range(n)]


def unit(x,y,z):
    f = 1 / max(1e-8, sqrt(x*x+y*y+z*z))
    return (x*f, y*f, z*f)


class Builder:
    def __init__(self, output):
        self.output = output
        self.name = None
        self.batches = defaultdict(list)
        self.reset_frame()

    def reset_frame(self, origin=(0,0,0), angle=0., scale=1., paint='paint'):
        """Compose a piece in its own coordinates and keep its materials intact."""
        self.group(None)
        c,s=cos(angle),sin(angle)
        self.origin = np.array(origin,np.float32)
        self.basis = np.asarray([[c,s,0],[-s,c,0],[0,0,1]],np.float32)*np.broadcast_to(scale,3)[:,None]
        self.paint = paint

    def group(self, name):
        for mat, rows in self.batches.items():
            # Vertices are split at colour and UV seams, including the returns
            # of the curved screens. Quads stay editable in the Blender source.
            pts, data, sizes, smooth = [], [], [], []
            for points, colors, shade in rows:
                pts.extend(points)
                sizes.append(len(points))
                data.extend(colors)
                smooth.append(shade)
            p = np.asarray(pts, np.float32)
            sizes = np.asarray(sizes, np.int32)
            starts = np.cumsum(sizes)-sizes
            v = np.asarray(data, np.float32)
            if mat == 'paint':
                # Broad skylight and warm glancing light. Keep sign faces,
                # hand-painted glass and small emissive trims at authored gain.
                normals = np.cross(p[starts+1]-p[starts], p[starts+2]-p[starts])
                normals /= np.maximum(1e-9, np.linalg.norm(normals,axis=1,keepdims=True))
                x,y,z = normals.T
                k = .83-.17*y+.08*x+.295*z+.035*z*z
                k = np.repeat(k.clip(.48,1.18), sizes)
                k *= .72+.28*np.minimum(1,np.maximum(0,p[:,2]-.08)*1.75)
                v *= np.where(np.repeat(smooth,sizes),k,1)[:,None]
                v = (v/255).clip(0,1)
                v = np.where(v<.04045,v/12.92,((v+.055)/1.055)**2.4)
                mat = self.paint
            p = p @ self.basis + self.origin
            if mat.startswith('paint.'):
                from street_light import finish
                finish(mat,p,v)
            self.output(self.name, mat, p, v, starts.astype(np.int32))
        self.name = name
        self.batches.clear()

    def face(self, pts, color, shade=True):
        if isinstance(color,str):
            colors = [rgb(color)]*len(pts)
        else:
            colors = [rgb(c) for c in color]
        # Split broad close-up panes, brickwork and soffits so a narrow
        # compressor or canopy casts a local shadow on the wall.
        if (len(pts)==4 and self.paint=='paint' and self.name and
                self.name.startswith(('东侧 · 白','东侧 · 后退','西楼 · 红雨','东侧 · 长柱'))):
            from math import dist
            a,b=dist(pts[0],pts[1]),dist(pts[0],pts[3])
            if a*b>.29 and max(a,b)<25 and min(a,b)>.119:
                n,m=min(24,round(a/.27)+1),min(24,round(b/.27)+1)
                def grid(c):
                    u,v=np.meshgrid(np.linspace(0,1,n+1),np.linspace(0,1,m+1))
                    w=np.stack(((1-u)*(1-v),u*(1-v),u*v,(1-u)*v),axis=-1)
                    t=w@np.asarray(c)
                    return np.stack((t[:-1,:-1],t[:-1,1:],t[1:,1:],t[1:,:-1]),axis=2).reshape(-1,4,3).tolist()
                self.batches['paint'].extend((p,c,shade) for p,c in zip(grid(pts),grid(colors)))
                return
        self.batches['paint'].append((pts,colors,shade))

    def panel(self, pts, mat, u0=0, u1=1, v0=0, v1=1):
        self.uv(pts,mat,[(u0,v0),(u1,v0),(u1,v1),(u0,v1)])

    def uv(self, pts, mat, coords):
        self.batches[mat].append((pts,coords,False))

    def shadow(self,x,y,length,width,z=.008,angle=0):
        c, s = cos(angle)*.5, sin(angle)*.5
        self.panel([(x+c*u-s*v,y+s*u+c*v,z) for u,v in
            ((-length,-width),(length,-width),(length,width),(-length,width))], 'shadow')

    def box(self, center, size, color, angle=0):
        x,y,z = center
        w,d,h = [abs(a)/2 for a in size]
        c,s = cos(angle),sin(angle)
        points = [(x+c*u-s*v,y+s*u+c*v,z+t) for t in (-h,h)
                  for u,v in ((-w,-d),(w,-d),(w,d),(-w,d))]
        for face in ((0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7),(3,2,1,0)):
            self.face([points[i] for i in face],color)

    def tube(self, p0, p1, r, color, n=10, r2=None):
        if r2 is None:
            r2 = r
        a,b,c = unit(*(v-u for u,v in zip(p0,p1)))
        i,j,_ = unit(-b,a,0) if abs(a)+abs(b)>1e-6 else (1,0,0)
        axis = [(i*u-c*j*v, j*u+c*i*v, (a*j-b*i)*v) for u,v in ring(n)]
        base,tip = [[(x+t*dx,y+t*dy,z+t*dz) for dx,dy,dz in axis]
                    for (x,y,z),t in ((p0,r),(p1,r2))]
        for k in range(n):
            self.face([base[k-1],base[k],tip[k],tip[k-1]],color)
        self.face(base[::-1],color)
        self.face(tip,color)

    def ball(self, center, radii, color, n=10, rings=6):
        x,y,z = center
        a,b,c = (radii,)*3 if isinstance(radii,(float,int)) else radii
        for i in range(1,rings):
            t = pi*i/rings
            row = [(x+a*u*sin(t),y+b*v*sin(t),z-c*cos(t)) for u,v in ring(n)]
            for k in range(n):
                if i==1:
                    self.face([(x,y,z-c),row[k],row[k-1]],color)
                else:
                    self.face([last[k-1],last[k],row[k],row[k-1]],color)
                if i==rings-1:
                    self.face([row[k-1],row[k],(x,y,z+c)],color)
            last=row
