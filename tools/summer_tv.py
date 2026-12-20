"""30. Display cross-section inferred from 01:26, 06:10 and 12:10."""
import numpy as np


CX, CZ = -.036, 1.557
WIDTH, HEIGHT = 3.334, 1.420
RADIUS = .005


def _outline():
    # Four quarter circles, joined by straight runs. Every layer shares
    # the same tangency points, even on the millimetre-wide glass chamfer.
    extent = np.array([WIDTH, HEIGHT]) * .5 - RADIUS
    centres, normals = [], []
    for k, steps in enumerate((60, 26, 60, 26)):
        angles = (np.linspace(0., 1., 9) + k) * np.pi / 2
        arc = np.column_stack((np.cos(angles), np.sin(angles)))
        end = np.sign(arc[4]) * extent
        neighbour = end.copy()
        neighbour[k % 2] *= -1
        centres.extend([end] * len(arc))
        normals.extend(arc)
        centres.extend(np.linspace(end, neighbour, steps+1)[1:-1])
        normals.extend([arc[-1]] * (steps-1))
    return np.asarray(centres), np.asarray(normals)


def build(mesh, grid, box):
    centres, normals = _outline()
    n = len(centres)
    ids = np.arange(n)
    nxt = np.roll(ids, -1)

    def ring(offset, depth):
        x, z = (centres + (RADIUS + offset) * normals).T
        return np.column_stack((x + CX, np.full(n, -depth), z + CZ))

    def bridge(k):
        return np.column_stack((ids, ids+n, nxt+n, nxt)) + k*n

    # Recess the emitting panel inside a continuous dark gasket. The
    # falloff belongs to the glass, independent of the picture and camera.
    # Keep the original display rectangle in the top third of the atlas.
    glass = np.vstack((ring(-.003, .075), ring(0., .075), [CX, -.075, CZ]))
    uv = (glass[:, (0, 2)] - [CX, CZ]) / [WIDTH, HEIGHT] + .5
    uv[:, 1] = (uv[:, 1] + 2.) / 3.
    colour = np.full_like(glass, 255.)
    colour[n:2*n] = [207, 216, 225]
    faces = bridge(0).tolist()
    faces.extend(np.column_stack((np.full(n, 2*n), ids, nxt)).tolist())
    mesh('Broadcast', glass, faces, colour, 'screen-atlas', uv)

    # Offset outward from the active picture and depth from the wall, in mm.
    # Top rail is champagne in the source. Its lower lip catches the blue
    # screen, while the outer edge and right corner pick up warmer daylight.
    profile = [
        # Glass bevel and gasket
        ( 0.0, 75.0, [103, 155, 173], .18),
        ( 1.2, 74.3, [166, 198, 203], .22),
        ( 1.6, 74.1, [ 69,  75,  87], .10),
        ( 4.2, 74.1, [ 50,  49,  59], .10),
        ( 4.2, 75.9, [ 86,  78,  81], .26),
        # Brushed front rail and rolled outside corner
        ( 5.4, 77.4, [198, 170, 141], .78),
        ( 6.3, 77.9, [223, 198, 169], .94),
        ( 7.3, 78.0, [162, 138, 115], .91),
        (13.3, 78.0, [143, 118, 100], .91),
        (14.8, 77.8, [172, 145, 120], .98),
        (16.3, 76.8, [207, 175, 146], .84),
        (17.0, 75.1, [140, 113,  96], .88),
        (17.0, 60.3, [108,  83,  76], .82),
        (16.5, 58.9, [ 73,  58,  59], .65),
        # Gasket seam and stepped rear cover
        (15.2, 58.3, [ 48,  41,  50], .23),
        (15.2, 56.1, [ 43,  36,  44], .19),
        (16.0, 55.3, [ 80,  63,  68], .46),
        (16.0, 46.0, [ 69,  55,  62], .39),
        (14.1, 41.1, [ 63,  48,  56], .30),
        ( 9.5, 33.0, [ 51,  40,  49], .22),
        ( 4.1, 26.0, [ 44,  37,  46], .15),
        ( 1.0, 24.0, [ 39,  32,  42], .10),
    ]
    x, z = centres.T
    nx, nz = normals.T
    # Broad gradients attached to the metal avoid isolated sparkling points.
    light = (.085*nz + .064*nx + .074*x + .045*z
             + .18*np.exp(-((x-1.26)/.34)**2)
             - .09*np.exp(-((x-.56)/.28)**2))
    cool = np.exp(-((x+1.37)/.58)**2)
    tint = light[:, None] * [136, 111, 84] + cool[:, None] * [-6, 10, 25]
    pts = np.vstack([ring(r*.001, y*.001) for r, y, _, _ in profile])
    colors = np.vstack([base + response*tint for _, _, base, response in profile])
    colors -= .73*np.maximum(colors-238, 0)
    faces = np.vstack([bridge(k) for k in range(len(profile)-1)]).tolist()
    end = n * (len(profile)-1)
    faces.extend(np.column_stack((np.full(n, len(pts)), end+nxt, end+ids)).tolist())
    mesh('Display surround', np.vstack((pts, [CX, -.024, CZ])), faces,
         np.vstack((colors, [26, 22, 28])))
    box('Wall plate', (CX, -.0045, CZ), (1.12, .009, .37), [50, 39, 48])
    for side in (-1, 1):
        box('Display hanger', (CX+side*.407, -.0165, CZ),
            (.068, .016, .49), [57, 48, 54])
