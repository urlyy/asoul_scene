"""Scene 32. Moulded bin, recessed swing flap and surface-printed marks."""
from math import cos, pi, sin

import cv2
import numpy as np


def _print(m):
    # White is neutral. Ink tints multiply the local colour of the plastic.
    atlas = np.full((768, 512, 3), 255, np.uint8)
    ink = (163, 181, 141)

    def line(path, weight):
        cv2.polylines(atlas, [np.int32(path)], False, ink, weight, cv2.LINE_AA)

    cv2.circle(atlas, (352, 90), 29, ink, -1, cv2.LINE_AA)
    cv2.rectangle(atlas, (314, 139), (389, 277), ink, -1, cv2.LINE_AA)
    line([(192, 228), (262, 203), (287, 149), (411, 149), (411, 283)], 21)
    for x in (327, 375):
        line([(x, 267), (x, 422)], 23)
    line([(101, 283), (120, 430), (211, 430), (229, 283)], 12)
    for x, y, r in [(175, 263, 8), (188, 301, 7), (155, 342, 7), (168, 395, 8)]:
        cv2.circle(atlas, (x, y), r, ink, -1, cv2.LINE_AA)
    # The inner flap is a dark olive panel bearing a pale downward arrow.
    atlas[512:] = (62, 63, 39)
    arrow = [(234, 561), (278, 561), (278, 638), (326, 603), (353, 629),
             (256, 720), (159, 629), (186, 603), (234, 638)]
    cv2.fillPoly(atlas, [np.int32(arrow)], (154, 150, 129), cv2.LINE_AA)
    return m.texture('Bin print', atlas, quality=100)


def build(m):
    tex = _print(m)
    cx, cz = 3.256, .276
    name = 'Bin'
    # Height, half-width, half-depth, corner radius and lit face colour.
    # Closely spaced rows model the rolled edge and its shadow on the body.
    profile = [
        (0,    .160, .114, .021, (64, 62, 43)),
        (.003, .167, .118, .024, (77, 77, 52)),
        (.011, .170, .120, .026, (81, 86, 60)),
        (.04,  .172, .122, .026, (86, 97, 65)),
        (.10,  .176, .126, .026, (96, 112, 75)),
        (.19,  .183, .132, .027, (101, 118, 79)),
        (.31,  .192, .141, .028, (104, 122, 79)),
        (.49,  .205, .154, .029, (107, 124, 80)),
        (.62,  .215, .162, .029, (105, 122, 79)),
        (.66,  .218, .165, .029, (102, 118, 78)),
        (.681, .220, .167, .030, (82, 92, 62)),
        (.683, .232, .177, .030, (73, 79, 59)),
        (.687, .238, .182, .031, (86, 93, 74)),
        (.693, .240, .184, .033, (111, 120, 100)),
        (.717, .240, .184, .033, (111, 118, 101)),
        (.724, .239, .183, .032, (123, 131, 112)),
        (.728, .234, .178, .031, (103, 113, 94)),
        (.730, .217, .163, .030, (76, 86, 69)),
        (.732, .214, .162, .030, (66, 81, 54)),
        (.743, .212, .161, .030, (77, 100, 70)),
        (.760, .207, .158, .031, (90, 111, 78)),
        (.772, .203, .156, .032, (94, 119, 84)),
        (.909, .163, .132, .033, (93, 118, 83)),
        (.927, .155, .125, .033, (87, 110, 79)),
        (.940, .145, .116, .033, (88, 111, 81)),
        (.949, .132, .106, .030, (90, 112, 83)),
        (.953, .117, .092, .021, (94, 114, 86)),
    ]
    # Front subdivisions line up with the jambs of the opening in the hood.
    verts, colours, faces, print_faces = [], [], [], []
    jamb = .088
    last = None
    for row, (y, w, d, r, rgb) in enumerate(profile):
        start = len(verts)
        points = [(-w+r, d, 1), (-jamb, d, 1), (0, d, 1), (jamb, d, 1)]
        for k in range(4):
            for i in range(9 if k < 3 else 8):
                a = (k+i/8)*pi/2
                x = (w-r)*(1 if k < 2 else -1) + r*sin(a)
                z = (d-r)*(1 if k in (0, 3) else -1) + r*cos(a)
                side = max(0, sin(a)) + .62*max(0, -sin(a))
                light = .79 + .21*cos(a) + (.20 if k < 2 else -.21)*side
                points.append((x, z, light))
        for x, z, light in points:
            # Dark shelving on the left, cool fill from the window on the right.
            attenuation = 1 - .18*max(0, -x/w)**4 - .08*max(0, -z/d)
            warm = max(0, min(1, (.69-y)*8, y*5))
            tint = np.array(rgb) - warm*max(0, x/w)*np.array([17, 9, 1])
            # The crown turns upward, so its flat top receives a uniform
            # skylight fill even where the sides are in shadow.
            fill = max(0., (y-.909)/.044)
            colours.append(tint * ((1-fill)*light*attenuation + fill))
            verts.append((cx+x, y, cz+z))
        n = len(points)
        if row:
            for i in range(n):
                if y == .909 and i in (1, 2):
                    continue
                j = (i+1) % n
                group = print_faces if i < 4 and .31 <= y <= .62 else faces
                group.append((last+i, last+j, start+j, start+i))
        last = start
    # A centre vertex avoids zero-area triangles at collinear front splits.
    for base, top in [(0, False), (last, True)]:
        y = profile[-1 if top else 0][0]
        anchor = len(verts)
        verts.append((cx, y, cz))
        colours.append((94, 114, 86) if top else (51, 53, 39))
        for i in range(n):
            tri = (base+i, base+(i+1)%n, anchor)
            faces.append(tri if top else tri[::-1])
    m.mesh(name, verts, faces, colours)
    # Split the UV seam at the tangent to the rounded side. The print
    # stays the same width on every ring of the tapered front.
    for face in print_faces:
        corners = [verts[i] for i in face]
        uv = [(np.clip(.5+(x-cx)/.34, .035, .965), np.clip((.605-y)/.51, .03, .65))
              for x, y, z in corners]
        m.quad(name, corners, [colours[i] for i in face], tex=tex, uv=uv)

    # Chamfered recess, then the flap behind it. Keep its edges joined to
    # the shell so a sideways view cannot see through to the wall.
    def loop(w, y0, y1, z0, z1):
        return [(cx+x, y, cz+z) for y, z, sign in [(y0, z0, 1), (y1, z1, -1)]
                for x in (-sign*w, 0, sign*w)]

    outer = loop(jamb, .772, .909, .156, .132)
    inner = loop(.069, .788, .891, .134, .116)
    flap = loop(.069, .788, .891, .126, .107)
    for i, light in enumerate([.94, .94, .73, .50, .50, .77]):
        j = (i+1) % 6
        m.quad(name, [outer[i], outer[j], inner[j], inner[i]],
               np.array([(96, 116, 78)]*2+[(68, 85, 57)]*2)*light)
        m.quad(name, [inner[i], inner[j], flap[j], flap[i]], (40, 44, 27))
    m.mesh(name, flap, [(0, 1, 4, 5), (1, 2, 3, 4)], (255, 255, 255), tex=tex,
           uv=[(.02, .98), (.5, .98), (.98, .98), (.98, .69), (.5, .69), (.02, .69)])
