"""Buildings beyond the eastern end of terrace 22."""
from math import cos, sin, pi
import numpy as np


def east_bank(face, box, rod, ground):
    # Window openings and their reveals follow each turn of the brick facade.
    def curtain(a, b, height, cols, pitch, masonry, pane, depth, gap):
        delta = np.subtract(b, a)
        normal = np.array([delta[1], -delta[0]]) / np.linalg.norm(delta)
        def pt(t, z, setback=0):
            return (*((a + t*delta) - normal*setback), z)
        def band(t0, t1, z0, z1, c0, c1):
            face([pt(t0,z0),pt(t1,z0),pt(t1,z1),pt(t0,z1)], [c0,c0,c1,c1])

        stone = np.array(list(bytes.fromhex(masonry)), float)
        glass = np.array(list(bytes.fromhex(pane)), float)
        z = height
        while z > ground + pitch:
            shade = np.clip((2-z)/24, 0, 1)
            tint = np.array([28,25,46])*shade
            color = stone + tint
            low, high = z-pitch*(1-gap*.47), z-pitch*gap*.53
            band(0, 1, high, z, color*.97, color)
            band(0, 1, z-pitch, low, color, color*1.08)
            for j in range(cols):
                l, r = (j+gap*.5)/cols, (j+1-gap*.5)/cols
                band((j-gap*.5)/cols if j else 0, l, low, high, color, color*.97)
                if j==cols-1:
                    band(r, 1, low, high, color, color*.97)
                edges = [(l,low),(r,low),(r,high),(l,high)]
                frame = [pt(*p) for p in edges]
                inside = [pt(*p,depth) for p in edges]
                for k,v in enumerate((1.35,.83,.68,1.09)):
                    n = (k+1)%4
                    face([frame[k],frame[n],inside[n],inside[k]],color*v)
                light = glass*(1 + .028*cos(j*1.7+z*.21)) + tint
                face(inside, [light,light,light*.88,light*.88])
            z -= pitch
        band(0,1,ground,z,stone,stone+[28,25,46])

    def roof(outline, center, low, high, colors):
        for i, a in enumerate(outline):
            b = outline[(i+1)%len(outline)]
            face([(*a,low),(*b,low),(*b,high),(*a,high)],colors[i])
            face([(*a,high),(*b,high),(*center,high)],'b97668')

    wing = [(112.1,111.35),(119.1,85.36),(128.58,86.37),(129.75,80.84),
            (136.38,74.19),(152.71,74.36),(152.71,111.35)]
    clay = ['68374b','61364a','744050','834855','98595b','955159','844d56']
    panes = ['493982','483675','604283','563674','906486']
    # A shallow parapet and a set-back stair core break the roofline.
    roof(wing, (141,99), 15.45,16.5,clay)
    for i,n in enumerate([10,3,2,3,4]):
        curtain(wing[i],wing[i+1],15.45,n,2.71,clay[i],panes[i],.125,.265)
    for i in [5,6]:
        a,b = wing[i],wing[(i+1)%7]
        face([(*a,ground),(*b,ground),(*b,15.45),(*a,15.45)],clay[i],'Grid',
             [(0,2),(1,2),(1,0),(0,0)])
    wall = [(113.25,110.3),(119.91,85.58),(122.58,85.88),(115.96,110.3)]
    roof(wall,(118,98),16.35,19.58,['794154','744056','894b55','8b4652'])
    box(136.82,85.51,19.46,12.5,13.6,6.27,'b36c60','d88568')
    for i in range(3):
        box(124.4+i*1.47,88,16.68,.43,.57,.67,'794755')

    # Place the copper office on dry land at the east end of the near bank.
    ring = [(238.26+11.781*cos(i*pi/4+pi/8),96.36+11.781*sin(i*pi/4+pi/8)) for i in range(8)]
    copper = ['c58780','b88079','b27976','af7678','a66b6d','ac706f','ca8676','bd796e']
    roof(ring,(238.26,96.36),48.45,53.73,copper)
    for i,a in enumerate(ring):
        b = ring[(i+1)%8]
        if i in (3,4,5):
            curtain(a,b,48.45,5,2.125,copper[i],['c58d87','d79596','ffdbc8'][i-3],.08,.19)
        else:
            face([(*a,ground),(*b,ground),(*b,48.45),(*a,48.45)],copper[i],'Grid',
                 [(0,3),(.5,3),(.5,0),(0,0)])
    box(231.66,88.5,(ground+22.71)/2,15.18,12.4,22.71-ground,'c58783','f6c6aa')
    curtain((224,94.7),(224,82.17),22.71,7,2.30,'bb7475','d39490',.049,.22)
    curtain((224,82.17),(239.25,82.17),22.71,8,2.30,'c6817c','ffd5bd',.049,.22)
    box(171,58,(ground-.34)/2,17,62,-.34-ground,'945d67','bd8273')
    box(171,58,-.26,17.4,62.12,.63,'734851','bc8679')
    for y in range(28,90,3):
        rod((162.5,y,0),(162.5,y,2.55),.061,'643d4d',5)
    for z in (.81,1.68,2.51):
        rod((162.5,28,z),(162.5,88,z),.055,'5c3a4b',6)
