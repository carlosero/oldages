"""Suelo de una maqueta: las alturas preparadas, el terreno recortado en disco, su corte y el agua."""

from math import atan2, pi

import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

import plan as P
from comun.fields import inside
from comun.place import DATA
from comun.shapes import Part, to_object


class Relief:
    """Alturas ya preparadas por el programa de relieve. Cada cuadrícula guardada queda con su nombre: `z`, `shore`…"""

    def __init__(self, name):
        d = np.load(DATA / f"relief-{name}.npz")
        self.name = name
        self.__dict__.update({k: d[k] for k in d.files})
        self.n = self.z.shape[0]

    def sample(self, grid, x, y):
        s = (self.n - 1) / (2 * P.HALF)
        c = np.clip((np.asarray(x, float) - P.CENTER[0] + P.HALF) * s, 0, self.n - 1.001)
        r = np.clip((P.CENTER[1] + P.HALF - np.asarray(y, float)) * s, 0, self.n - 1.001)
        i, j = r.astype(int), c.astype(int)
        a, b = r - i, c - j
        return (grid[i, j] * (1 - a) * (1 - b) + grid[i, j + 1] * (1 - a) * b
                + grid[i + 1, j] * a * (1 - b) + grid[i + 1, j + 1] * a * b)

    def height(self, x, y):
        return self.sample(self.z, x, y)


def clip_disc(v, f):
    """Recorta los triángulos con el círculo del borde. Devuelve también los puntos del borde."""
    c = np.array(P.CENTER)
    r = np.hypot(v[:, 0] - c[0], v[:, 1] - c[1])
    within = r <= P.RADIUS
    verts, faces, cut = list(map(tuple, v)), [], {}

    def cross(a, b):
        key = (min(a, b), max(a, b))
        if key not in cut:
            p, q = v[a], v[b]
            d, e = q[:2] - p[:2], p[:2] - c
            A, B, C = d @ d, 2 * d @ e, e @ e - P.RADIUS**2
            s = max(B * B - 4 * A * C, 0) ** 0.5
            t = next((t for t in ((-B - s) / (2 * A), (-B + s) / (2 * A)) if -1e-9 <= t <= 1 + 1e-9), 0.5)
            cut[key] = len(verts)
            verts.append(tuple(p + (q - p) * t))
        return cut[key]

    for tri in f:
        n = within[tri].sum()
        if n == 3:
            faces.append(tuple(tri))
        elif n:
            ring = []
            for k in range(3):
                a, b = tri[k], tri[(k + 1) % 3]
                if within[a]:
                    ring.append(a)
                if within[a] != within[b]:
                    ring.append(cross(a, b))
            faces.append(tuple(ring))
    rim = [verts[i] for i in cut.values()]
    rim.sort(key=lambda p: atan2(p[1] - c[1], p[0] - c[0]))
    return np.array(verts), faces, np.array(rim)


def planar(points):
    return np.c_[(points[:, 0] - P.CENTER[0] + P.HALF) / (2 * P.HALF), (points[:, 1] - P.CENTER[1] + P.HALF) / (2 * P.HALF)]


def open_hole(v, points, sides, near=2.0):
    """Une otra vez los puntos del terreno siguiendo el contorno de un hueco, y lo deja abierto.

    `points` son las esquinas del contorno, con su altura, y `sides` los pares de esquinas que forman
    cada lado. Las paredes y el fondo son una obra aparte. Sirve para canteras, pozos y zanjas.
    """
    a, b = points[sides[:, 0], :2], points[sides[:, 1], :2]
    p = v[:, None, :2]
    t = np.clip(((p - a) * (b - a)).sum(2) / ((b - a) ** 2).sum(1), 0, 1)
    gap = np.linalg.norm(p - a - t[..., None] * (b - a), axis=2).min(1)
    v = np.vstack([points, v[gap > near]])  # los que casi tocan el borde solo darían astillas
    _, _, f, source, _, _ = delaunay_2d_cdt([Vector(q[:2]) for q in v], sides.tolist(), [], 0, 1e-4)
    v, f = v[[s[0] for s in source]], np.array(f)
    x, y = v[f][:, :, :2].mean(1).T[:, :, None]
    crossed = ((a[:, 1] > y) != (b[:, 1] > y)) & (x < a[:, 0] + (y - a[:, 1]) * (b[:, 0] - a[:, 0]) / np.where(a[:, 1] == b[:, 1], 1, b[:, 1] - a[:, 1]))
    return v, f[crossed.sum(1) % 2 == 0]


def terrain(name, piece, hole=None, parts=None):
    """Suelo con su corte. `name` es el del relieve y el de su imagen de color, `ground-<name>.png`.

    `hole` son los puntos y lados de `open_hole`. `parts` da trozos del suelo a otras piezas:
    `{"isla": anillo}`. Todas comparten la misma imagen de color y de luz.
    """
    d = np.load(DATA / f"ground-{name}.npz")
    v, f = d["v"].astype(float), d["f"]
    if hole is not None:
        v, f = open_hole(v, *hole)
    v, faces, rim = clip_disc(v, f)
    left, made = faces, []
    if parts:
        middle = np.array([v[list(q)].mean(0) for q in faces])
        owner = np.full(len(faces), "", object)
        for other, ring in parts.items():
            owner[inside(ring, middle[:, 0], middle[:, 1])] = other
        left = [q for q, o in zip(faces, owner) if not o]
        made = [(other, [q for q, o in zip(faces, owner) if o == other]) for other in parts]
    for who, some in [(piece, left), *made]:
        if some:
            to_object(Part().add(v, some), who, f"ground-{name}", who, smooth=True, uv=planar(v[np.concatenate([list(q) for q in some])]))
    side(rim, piece)


def side(rim, piece):
    """Corte del borde, con las capas del suelo a la vista."""
    c = P.CENTER
    a = np.arctan2(rim[:, 1] - c[1], rim[:, 0] - c[0])
    keep = np.r_[True, np.diff(a) > 1e-4]
    rim, a = rim[keep], a[keep]
    n = len(rim)
    v = np.vstack([rim, np.c_[rim[:, :2], np.full(n, P.FLOOR)]])
    f, uv = [], []
    for i in range(n):
        k = (i + 1) % n
        a0, a1 = a[i] / (2 * pi), (a[k] + (2 * pi if k == 0 else 0)) / (2 * pi)
        f.append((n + i, n + k, k, i))
        h = lambda z: (z - P.FLOOR) / (P.EDGE_TOP - P.FLOOR)  # noqa: E731
        uv += [(a0, 0), (a1, 0), (a1, h(rim[k][2])), (a0, h(rim[i][2]))]
    to_object(Part().add(v, f), "corte", "edge", piece, uv=np.array(uv))


def water(relief, piece, level=None):
    """Lámina de agua. Donde el suelo sobresale, la tapa: así sale la orilla. Puede haber varias a distinta altura."""
    level = P.WATER if level is None else level
    n = 160
    t = np.arange(n) / n * 2 * pi
    ring = np.c_[P.CENTER[0] + P.RADIUS * np.cos(t), P.CENTER[1] + P.RADIUS * np.sin(t), np.full(n, level)]
    ob = to_object(Part().add(ring, [tuple(range(n))]), piece, "water", piece)
    # Canto del agua en el corte: solo donde el borde del disco está inundado.
    m = 720
    t = np.arange(m + 1) / m * 2 * pi
    x, y = P.CENTER[0] + P.RADIUS * np.cos(t), P.CENTER[1] + P.RADIUS * np.sin(t)
    bed = np.minimum(relief.height(x, y), level)
    part = Part()
    for i in range(m):
        if max(level - bed[i], level - bed[i + 1]) > 0.02:
            part.add([(x[i], y[i], bed[i]), (x[i + 1], y[i + 1], bed[i + 1]), (x[i + 1], y[i + 1], level), (x[i], y[i], level)],
                     [(0, 1, 2, 3)])
    if part.count:  # un lago que no llega al borde no tiene canto
        to_object(part, f"canto-{piece}", "water-edge", piece)
    return ob
