"""Scene 32. The five separate cases use the same joinery and different contents."""
from math import sin, cos
import cv2
import numpy as np

import scene32_shelves_notebook
from scene32_wood import grain, timber

# Work in metres, Y up. These are the heights of the *upper* faces.
LEVELS = (.229, .519, .809, 1.1)
THICK = .025
MORTISE = (-3.485, 1.006, -3.417, 1.161)


def _door_grain(m, video):
    """Measure the broad cathedral figure in door space, excluding the fittings."""
    views = [(486, 211, 124, 305, 124, 339, 505, 246, 505),
             (2766, 231, 199, 320, 199, 342, 573, 256, 572),
             (3486, 112, 214, 207, 215, 232, 586, 134, 586),
             (5526, 269, 238, 355, 238, 373, 582, 286, 582),
             (6006, 79, 213, 180, 213, 206, 612, 102, 612)]
    target = np.float32(((0, 0), (200, 0), (200, 800), (0, 800)))
    measurements = []
    cap = cv2.VideoCapture(str(video))
    try:
        for frame, *corners in views:
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame)
            ok, im = cap.read()
            if not ok:
                raise ValueError(f'32: missing frame {frame}')
            matrix = cv2.getPerspectiveTransform(np.float32(corners).reshape(4, 2), target)
            luma = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
            measurements.append(cv2.warpPerspective(luma, matrix, (200, 800)))
    finally:
        cap.release()
    y, x = np.indices((800, 200), dtype='f')
    usable = ((x > 10) & (x < 190) & (y > 15) & (y < 785) &
              ((x > 43) | (y < 293) | (y > 494))).astype('f')
    value = np.median(measurements, axis=0).astype('f')
    # Remove the light falloff at the stiles and on the shaded lower half.
    # Use a single scalar relief field, with the colour and light from the mesh.
    blur = lambda a: cv2.GaussianBlur(a, (0, 0), 32, sigmaY=70)
    local = blur(value * usable) / blur(usable)
    weight = np.clip(cv2.distanceTransform(usable.astype('uint8'), cv2.DIST_L2, 5) / 19, 0, 1)
    weight *= weight * (3. - 2. * weight)
    figure = cv2.GaussianBlur((value - local) * weight, (0, 0), 1.3)
    figure = cv2.resize(figure.clip(-9, 7), (512, 2048), interpolation=cv2.INTER_CUBIC)
    y, x = np.indices(figure.shape, dtype='f')
    fibres = grain(.05 + y * (.908 / 2048), .28 + x * (.447 / 512))
    detail = fibres - cv2.GaussianBlur(fibres, (0, 0), 6)
    tint = 1 + figure[:, :, None] * np.float32([.014, .021, .030]) + .74 * detail
    return m.texture('32 · Cabinet door', tint * 215, quality=96)


def _spines(m):
    # Wrap a small family of labels around the actual bound edges. Marks
    # too small to read in the footage are represented by geometric motifs.
    ink = np.full((8, 384, 768, 3), 245, np.uint8)
    for i, base in enumerate([(49, 25, 44), (21, 76, 104), (39, 23, 39),
                              (112, 30, 73), (139, 138, 133), (64, 38, 48),
                              (105, 95, 78), (62, 92, 103)]):
        page = ink[i]
        page[:] = base
        light = (203, 194, 172) if i != 4 else (43, 65, 56)
        if i == 6:
            for x, y in [(24, 12), (682, 355)]:
                for radius, c in [(90, (47, 48, 60)), (80, (142, 144, 150)),
                                  (69, (85, 81, 95)), (62, (167, 150, 129))]:
                    cv2.circle(page, (x, y), radius, c, -1, cv2.LINE_AA)
            cv2.rectangle(page, (198, 163), (218, 191), (47, 45, 41), -1)
            for j in range(3):
                cv2.line(page, (254, 156 + 20 * j), (531, 156 + 20 * j),
                         (147, 133, 111), 4, cv2.LINE_AA)
            continue
        cv2.rectangle(page, (0, 30), (767, 40), light, -1)
        cv2.rectangle(page, (0, 333), (767, 356), (43, 68, 62) if i == 4 else light, -1)
        if i == 0:
            cv2.rectangle(page, (480, 57), (655, 311), (43, 82, 66), -1)
            for j in range(3):
                cv2.line(page, (485 + j * 55, 275), (529 + j * 55, 98), light, 12)
        elif i == 3:
            cv2.ellipse(page, (110, 58), (615, 144), 15, 0, 180, (35, 61, 107), 36)
            for r in [43, 64]:
                cv2.circle(page, (635, 156), r, light, 7)
        elif i in (1, 7):
            for x in [68, 83, 687, 702]:
                cv2.line(page, (x, 20), (x, 365), light, 6)
        else:
            cv2.circle(page, (109, 187), 39, light, 7, cv2.LINE_AA)
            cv2.circle(page, (649, 187), 20, light, -1, cv2.LINE_AA)
            for k, h in enumerate([57, 38, 23, 64, 49, 52, 36, 30, 58, 41, 25]):
                x = 263 + k * 25
                cv2.rectangle(page, (x, 191 - h), (x + 14, 228), light, -1)
        # The little gilt marks are dull on the shaded spines. Keep the
        # print legible up close without sparkling on distant books.
        if i in (0, 1, 2, 3, 7):
            strength = .48 if i == 2 else .68
            page[:] = np.array(base)+(page.astype('f')-base)*strength + (7,5,8)
        # Round spines turn away from the light at either edge.
        page[:] = page * (.74 + .255 * np.sin(np.linspace(0, np.pi, 384)))[:, None, None]
    return m.texture('32 · Bindings', ink.reshape(-1, 768, 3), quality=95)


def _occlusion(x, z, footprints):
    shade = 1.
    for cx, cz, w, d in footprints:
        dx = np.maximum(abs(x - cx) - w / 2, 0)
        dz = np.maximum(abs(z - cz) - d / 2, 0)
        shade *= 1 - .52 * np.exp(-26 * np.hypot(dx, dz))
    return shade


def _timber(m, tex, name, bounds, tint, axis, kind, start, footprints=()):
    """A small rolled edge, with surface-space gradients for the recessed panels."""
    lo, hi = np.array(bounds[:3]), np.array(bounds[3:])
    size = hi - lo
    b = min(.00045 if kind == 'panel' else .003, min(size) * .15)
    axes = []
    for i, length in enumerate(size):
        cuts = [0, b, length - b, length]
        if length > .06:
            cuts.extend([.018, length - .018])
            cuts.extend(np.linspace(.035, length - .035, max(3, int(length / .102))))
        if kind == 'door' and i < 2:
            low, high = MORTISE[i] - lo[i], MORTISE[i + 2] - lo[i]
            cuts = [v for v in cuts if not low < v < high]
            cuts.extend([low, high])
        if (kind == 'shelf' and i == 1) or (kind == 'upright' and i == 0):
            cuts.extend([.006, length - .006])
        if footprints and i != 1:
            for fp in footprints:
                c, r = fp[i // 2] - lo[i], fp[2 + i // 2] / 2
                for offset in [-.041, -.008, .008, .041]:
                    cuts.extend([c + r + offset, c - r + offset])
        axes.append(np.unique(np.round([v for v in cuts if 0 <= v <= length], 7)))
    faces, verts, colors, uv = [], [], [], []
    for a in range(3):
        j, k = (a + 1) % 3, (a + 2) % 3
        xx, yy = np.meshgrid(axes[j], axes[k])
        for side in (-1, 1):
            p = np.zeros((xx.size, 3))
            p[:, j], p[:, k], p[:, a] = xx.ravel(), yy.ravel(), (side + 1) * .5 * size[a]
            inner = np.clip(p, b, size - b)
            normal = p - inner
            normal /= np.linalg.norm(normal, axis=1)[:, None]
            xyz = lo + inner + b * normal
            x, y, z = xyz.T
            nx, ny, nz = normal.T
            d = np.minimum(p, size - p)
            # Warm bounced light from the window at the right end.
            window = np.clip((x + 3) / 6, 0, 1) ** 2
            light = .94 + .23 * window
            stain = np.array(tint) + window[:, None] * np.array([18., 17., 16.])
            edge = np.minimum(d[:, j], d[:, k])
            if kind == 'panel':
                # The open ends of each compartment shadow the shared backboard.
                dy = np.min(abs(y[:, None] - np.array(LEVELS)), axis=1)
                dx = np.minimum(d[:, 0], abs(p[:, 0] - size[0] / 2))
                light *= 1 - .30 * np.exp(-np.minimum(dx, dy) * 33)
            elif kind == 'foot':
                light *= 1 - .23 * np.exp(-edge * 37)
                light *= (.91 + .11 * (p[:, 1] / size[1])) * (1.02 - .07 * window)
            elif kind == 'upright':
                light *= (.82 + .20 * np.clip(y, 0, 1)) * (1 - .083 * window)
                if a == 0:
                    dy = np.min(abs(y[:, None] - np.array(LEVELS)), axis=1)
                    light *= (.51 + .31 * (p[:, 2] / size[2]) ** 2)
                    light *= 1 - .25 * np.exp(-np.minimum(d[:, 2], dy) * 36)
                elif a == 1:
                    light *= .73
                elif side == 1:
                    light *= np.interp(p[:, 0], [0, b, .006, size[0] - .006,
                                                  size[0] - b, size[0]],
                                       [.75, .83, .95, 1., 1.11, 1.02])
            elif kind == 'shelf':
                if a == 1:
                    top = hi[1] > 1.09
                    light *= (.84 + .32 * (p[:, 2] / size[2])) if top else (
                        .54 + .39 * (p[:, 2] / size[2]))
                    if not top:
                        light *= 1 - .4 * np.exp(-d[:, 0] * 45)
                    light *= .67 + .33 * (side > 0)
                    if side > 0:
                        light *= _occlusion(x, z, footprints)
                elif a == 0:
                    light *= .74
                elif side == 1:
                    # The narrow rolled top edge catches a line of light above
                    # the darker, nearly vertical face of each shelf.
                    light *= np.interp(p[:, 1], [0, b, .006, size[1] - .006,
                                                  size[1] - b, size[1]],
                                       [.78, .74, .79, .85, 1.13, 1.06])
            else:
                light *= 1 - .24 * np.exp(-edge * 24)
                light *= 1 + .1 * nx + .09 * ny
                if kind == 'case' and a == 0 and side == 1:
                    light *= .63 + .40 * np.clip((y - 1.03) / .57, 0, 1)
                if kind == 'door':
                    light *= .965 + .12 * (p[:, 0] / size[0]) * np.clip(y - .67, 0, 1)
                    light *= 1 - .19 * np.exp(-.5 * ((x + 3.46) / .044)**2
                                                -.5 * ((y - .99) / .161)**2)
            light *= 1 + .24 * (normal[:, a] * side < .95) * (nx + ny + .20)
            light *= .82 if a == 2 and side == -1 else 1.
            offset = len(verts)
            verts.extend(xyz.tolist())
            mean = 215 if kind == 'door' else np.array([233, 230, 226])
            colors.extend((light[:, None] * stain * 255 / mean).tolist())
            if kind == 'door':
                sx, sy = (p[:, 0] / size[0]), (p[:, 1] / size[1])
                # Continue the grain around both rolled edges.
                if a == 0:
                    sx = sx - side * (size[2] - p[:, 2]) / size[0]
                if a == 1:
                    sy = sy - side * (size[2] - p[:, 2]) / size[1]
                uv.extend(np.stack((.005 + .99 * sx, .999 - .998 * sy), axis=1).tolist())
            else:
                u = axis if a != axis else j
                v = j + k - u
                uv.extend(np.stack((start + p[:, u] * .50,
                                    3.71 * start + p[:, v]), axis=1).tolist())
            n = xx.shape[1]
            for row in range(xx.shape[0] - 1):
                for col in range(n - 1):
                    if kind == 'door' and a == 2 and side == 1:
                        cx = lo[0] + .5 * (axes[0][col] + axes[0][col + 1])
                        cy = lo[1] + .5 * (axes[1][row] + axes[1][row + 1])
                        if MORTISE[0] < cx < MORTISE[2] and MORTISE[1] < cy < MORTISE[3]:
                            continue
                    q = offset + row * n + col
                    face = (q, q + 1, q + n + 1, q + n)
                    faces.append(face if side == 1 else face[::-1])
    m.mesh(name, verts, faces, colors, tex=tex, uv=uv, double=False)


def _pull(m, name, oak, front):
    left, bottom, right, top = MORTISE
    # The four sides of the shallow recess meet the cut in the panel exactly.
    points, colors, uv, faces = [], [], [], []
    for i, (d, z, shades) in enumerate([
            (0., 0., [.92, 1.58, 1.60, .98]),
            (.003, -.003, [.64, .96, .86, .65]),
            (.003, -.013, [.58, .68, .62, .54]),
            (.009, -.013, [.91, 1.03, 1.05, .91])]):
        corners = [(left+d, bottom+d), (right-d, bottom+d),
                   (right-d, top-d), (left+d, top-d)]
        for k, (x, y) in enumerate(corners):
            points.append((x, y, front + z))
            colors.append(np.array([72, 42, 22]) * shades[k])
            uv.append((.5 * (y + z), x + 3.491 + z))
            if i:
                p, q = 4 * (i-1) + k, 4 * (i-1) + (k+1) % 4
                faces.append((p, q, q+4, p+4))
    faces.append((12, 13, 14, 15))
    m.mesh(name, points, faces, colors, tex=oak, uv=uv, double=False)

    # Dark backing plate and one continuous bent metal grip with returned ends.
    x = -3.452
    def metal(_, y, z, nx, ny, nz):
        return np.array([43, 38, 41]) + np.array([31, 27, 23]) * ((y - .813) / .188)**2
    m.box(name, (x, .907, front + .0018), (.041, .188, .005), metal)
    bend = [(.832 - .011*cos(t), .001 + .011*sin(t))
            for t in np.linspace(0, np.pi / 2, 9)]
    spine = bend + [(.907 + .075*t, .012 + .008*(1-t*t))
                    for t in np.linspace(-1, 1, 25)[1:-1]]
    spine += [(1.814-y, z) for y, z in reversed(bend)]
    tangents = np.gradient(np.array(spine), axis=0)
    tangents /= np.linalg.norm(tangents, axis=1)[:, None]
    points, colors, faces = [], [], []
    n = 24
    for i, ((y, z), (dy, dz)) in enumerate(zip(spine, tangents)):
        for k in range(n):
            t = k * 2 * np.pi / n
            nx, ny, nz = cos(t), -dz*sin(t), dy*sin(t)
            points.append((x + .0066*nx, y + .0066*ny, front + z + .0066*nz))
            gleam = max(0, .58*nx + .13*ny + .804*nz)**16
            glow = 1. - .28 * ((y - .907) / .088)**2
            colors.append((np.array([59, 56, 60]) * (1 + .23*nx + .39*ny)
                           + np.array([99, 96, 91])*gleam) * glow)
            if i:
                p, q = (i-1)*n + k, (i-1)*n + (k+1) % n
                faces.append((p, p+n, q+n, q))
    m.mesh(name, points, faces, colors, double=False)


def _cupboards(m, door, rng):
    oak, varnish = timber(m), timber(m, 'varnish')
    def piece(extent, color, axis, kind='trim', ao=()):
        tex = door if kind == 'door' else varnish if kind == 'panel' else oak
        _timber(m, tex, name, extent, color, axis, kind, rng.uniform(0., 1.), ao)

    name = '32 · Tall cabinet'
    piece((-3.53, .005, .10, -3.005, 1.898, .472), (109, 66, 35), 1, 'case')
    piece((-3.491, .062, .472, -3.044, 1.845, .504), (109, 58, 27), 1, 'door')
    for x in (-3.529, -3.043):
        piece((x, 0., .472, x + .037, 1.848, .523), (147, 101, 56), 1)
    piece((-3.53, 1.848, .472, -3.005, 1.908, .526), (104, 69, 38), 0)
    piece((-3.49, .001, .472, -3.045, .061, .518), (72, 43, 24), 0)
    _pull(m, name, oak, .504)

    shadows = {(1, 2): [(-2.279, .36, .165, .198)],
               (2, 1): [(-1.635, .354, .223, .206)],
               (2, 0): [(-1.45, .339, .289, .179)],
               (3, 1): [(-.936, .332, .299, .21)],
               (4, 2): [(-.307, .35, .342, .238)],
               (6, 1): [(.733, .35, .15, .215)],
               (8, 1): [(1.93, .35, .153, .212)],
               (9, 2): [(2.698, .344, .35, .234)]}
    top = [[(-2.564, .33, .48, .225), (-1.755, .314, .464, .224)], [(-1.755, .314, .464, .224)],
           [(0, .367, .36, .248), (.33, .30, .34, .23)], [],
           [(2.665, .325, .309, .19)]]

    for case in range(5):
        name = f'32 · Case {case + 1}'
        x = 1.2 * case - 3
        l, r = x + .031, x + 1.169
        piece((l, .008, .105, r, 1.075, .129), (69, 42, 26), 1, 'panel')
        piece((l, .001, .443, r, .204, .494), (104, 66, 44), 1, 'foot')
        for side in (x + .001, r):
            piece((side, 0., .105, side + .030, 1.075, .505), (133, 87, 56), 1, 'upright')
        piece((x + .001, 1.075, .105, x + 1.199, 1.1, .504),
              (106, 72, 49), 0, 'shelf', top[case])
        for row, h in enumerate(LEVELS[:3]):
            # Full-width horizontal shelves, a short stile in each opening.
            ao = shadows.get((2 * case, row), []) + shadows.get((2 * case + 1, row), [])
            piece((l, h - THICK, .129, r, h, .500), (111, 67, 45), 0, 'shelf', ao)
            piece((x + .586, h, .129, x + .614, LEVELS[row + 1] - THICK, .503),
                  (143, 92, 61), 1, 'upright')

# Solid covers and a shorter, inset page block. The bound edge is either
# vertical (leaning groups) or horizontal (flat stacks).
COVER = [(52, 30, 47), (18, 60, 86), (42, 23, 37), (90, 30, 61),
         (70, 83, 71), (50, 27, 42), (91, 79, 63), (39, 67, 74)]


def _book(m, tex, name, center, width, height, depth, tag, rot, lean=0, light=1.,
          open_edge=False):
    cs, sn = cos(rot), sin(rot)
    a, b = cos(lean), sin(lean)
    mat = np.array([[cs*a, -b, sn*a], [cs*b, a, sn*b], [-sn, 0., cs]])
    center = np.array(center)
    color = np.array(COVER[tag]) * light
    lip = .00165 if height < .025 else .00215
    edge = .003

    def block(size, offset, col, spine=False):
        w, h, d = np.array(size) / 2
        vertices = np.array([[-w, -h, d], [w, -h, d], [w, h, d], [-w, h, d],
                             [-w, -h, -d], [w, -h, -d], [w, h, -d], [-w, h, -d]])
        points = (vertices + np.array(offset)) @ mat.T + center
        faces = [(0, 1, 2, 3), (1, 5, 6, 2), (5, 4, 7, 6),
                 (4, 0, 3, 7), (7, 6, 2, 3), (4, 5, 1, 0)]
        verts, colors, cells = [], [], []
        for j, face in enumerate(faces):
            p = points[list(face)]
            if spine and j == 0:
                uv = [(0, (tag + .99) / 8), (1, (tag + .99) / 8),
                      (1, (tag + .01) / 8), (0, (tag + .01) / 8)]
                m.quad(name, p.tolist(), (np.full(3, 229.) * light).tolist(),
                       tex=tex, uv=uv, double=False)
                continue
            factor = (1., 1.07, .76, .69, 1.1, .68)[j]
            q = len(verts)
            verts.extend(p.tolist())
            colors.extend([(col * factor).tolist()] * 4)
            cells.append((q, q + 1, q + 2, q + 3))
        m.mesh(name, verts, cells, colors, double=False)

    for side in (-1, 1):
        block((width, lip, depth), (0, side * (height - lip) / 2, 0), color)
    sign = -1 if open_edge else 1
    block((width, height - 2*lip, edge), (0, 0, sign * (depth-edge)/2), color, not open_edge)
    paper = [154, 144, 124] if open_edge else [108, 96, 84]
    block((width - 2*edge, height - 2*lip, depth - 2*edge), (0, 0, 0),
          np.array(paper) * light)


def _books(m, tex):
    name = '32 · Bound volumes'
    for x, row, light, seq in [
            (-2.386, 2, .89, [(0,.024,.221),(1,.042,.243),(1,.038,.243),(0,.064,.217)]),
            (-1.769, 1, .97, [(2,.029,.215)]*5 + [(3,.052,.245), (3,.023,.247)]),
            (.631, 1, 1.01, [(3,.024,.238),(1,.041,.248),(7,.03,.245),
                             (2,.019,.207),(4,.04,.232)]),
            (1.831, 1, 1.06, [(4,.033,.238),(3,.025,.244),(2,.021,.226),
                               (4,.035,.238),(4,.033,.238)])]:
        slope = .102 if x < 0 else .062
        a, b = cos(slope), sin(slope)
        x += seq[0][2] * b
        for index, (tag, thickness, length) in enumerate(seq):
            pos = (x + (thickness*a - length*b) / 2,
                   LEVELS[row] + (length*a + thickness*b) / 2, .349 + .004 * (index % 3))
            _book(m, tex, name, pos, length, thickness, .207, tag, 0, np.pi/2 + slope, light)
            x += thickness / a + .00065

    for x, z, y, light, seq in [
            (-.307, .35, LEVELS[2], .86, [4, 3, 2, 2, 4]),
            (2.698, .344, LEVELS[2], 1., [4, 4, 3, 2, 2]),
            (-.936, .332, LEVELS[1], .92, [6, 6]),
            (-2.564, .33, 1.1, .91, [7, 3, 1]),
            (-1.755, .314, 1.1, 1., [1, 3, 7])]:
        for i, tag in enumerate(seq):
            thin = y >= 1.1
            w, h, d = (.46, .016, .219) if thin else (
                (.301, .112, .21) if tag == 6 else (.342 if tag == 4 else .308, .04, .231))
            xoff = [0., .017, -.014, .019, -.004][i]
            rotation = [.026, -.113, .087, -.071, .043][i]
            _book(m, tex, name, (x + xoff, y + h / 2, z), w, h, d, tag, rotation,
                  light=light * (.96 if i < len(seq)-1 else 1.), open_edge=thin)
            y += h


def _tins(m):
    for x, y, z, light in [(-1.45, LEVELS[0], .339, .75), (2.665, 1.1, .325, 1.23)]:
        # Stamped rounded lid, with a narrow dark inset below the rolled rim.
        rings = [(0., .007, .66), (.004, .003, .88), (.063, .003, 1.),
                 (.065, .006, .61), (.069, .006, .44), (.069, .001, 1.19),
                 (.074, .001, 1.), (.087, .001, .96), (.091, .005, 1.18),
                 (.092, .01, 1.)]
        corners = []
        for i in range(4):
            for t in np.linspace(0, np.pi/2, 7):
                a = t + i * np.pi/2
                corners.append((.135 * (1 if i in (0, 3) else -1),
                                .081 * (1 if i < 2 else -1), cos(a), sin(a)))
        n = len(corners)
        colors, points, faces = [], [], [tuple(range(n))]
        for j, (h, inset, tone) in enumerate(rings):
            for k, (cx, cz, nx, nz) in enumerate(corners):
                points.append((x + cx + (.016 - inset)*nx, y+h, z+cz+(.016 - inset)*nz))
                # Keep the flat cap's fan uniform. The curved rim alone
                # carries the narrow highlight from the window.
                reflection = .94 + .16*nx + .07*nz + .22*max(0, nx)**12
                value = tone * light * (1. if j in (0, len(rings)-1) else reflection)
                colors.append((127*value, 118*value, 89*value))
                if j:
                    p, q = (j-1)*n + k, (j-1)*n + (k+1) % n
                    faces.append((p, p+n, q+n, q))
        faces.append(tuple(range(len(points)-1, len(points)-n-1, -1)))
        m.mesh('32 · Tins', points, faces, colors, double=False)


def build(m, video):
    rng = np.random.default_rng(3205)
    _cupboards(m, _door_grain(m, video), rng)
    _books(m, _spines(m))
    _tins(m)
    scene32_shelves_notebook.build(m)
