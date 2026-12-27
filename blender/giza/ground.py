"""Suelo de la maqueta: el terreno recortado en disco, su corte lateral, el agua y la cantera."""

from math import atan2, pi
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

import plan as P
from shapes import Part, to_object

DATA = Path(__file__).resolve().parents[2] / "data/giza"


def clip_disc(v, f):
    """Recorta los triángulos con el círculo del borde. Devuelve también los puntos del borde."""
    c = np.array(P.CENTER)
    r = np.hypot(v[:, 0] - c[0], v[:, 1] - c[1])
    inside = r <= P.RADIUS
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
        n = inside[tri].sum()
        if n == 3:
            faces.append(tuple(tri))
        elif n:
            ring = []
            for k in range(3):
                a, b = tri[k], tri[(k + 1) % 3]
                if inside[a]:
                    ring.append(a)
                if inside[a] != inside[b]:
                    ring.append(cross(a, b))
            faces.append(tuple(ring))
    rim = [verts[i] for i in cut.values()]
    rim.sort(key=lambda p: atan2(p[1] - c[1], p[0] - c[0]))
    return np.array(verts), faces, np.array(rim)


def planar(points):
    return np.c_[(points[:, 0] - P.CENTER[0] + P.HALF) / (2 * P.HALF), (points[:, 1] - P.CENTER[1] + P.HALF) / (2 * P.HALF)]


def pit_sides(pit):
    """Contorno de la cantera: las esquinas que dan al terreno y los lados que las unen."""
    level = np.pad(pit["level"], 1, constant_values=np.nan)
    sides = []
    for i, j in zip(*np.nonzero(~np.isnan(pit["level"]))):
        ring = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
        for k, (di, dj) in enumerate(((-1, 0), (0, 1), (1, 0), (0, -1))):
            if np.isnan(level[i + 1 + di, j + 1 + dj]):
                sides.append((ring[k], ring[(k + 1) % 4]))
    index = {c: n for n, c in enumerate(sorted({c for side in sides for c in side}))}
    return np.array([(pit["x"][c], pit["y"][c], pit["rim"][c]) for c in index]), np.array([(index[a], index[b]) for a, b in sides])


def open_pit(v, points, sides):
    """Une otra vez los puntos del terreno siguiendo el contorno de la cantera, y deja abierto el hueco."""
    a, b = points[sides[:, 0], :2], points[sides[:, 1], :2]
    p = v[:, None, :2]
    t = np.clip(((p - a) * (b - a)).sum(2) / ((b - a) ** 2).sum(1), 0, 1)
    gap = np.linalg.norm(p - a - t[..., None] * (b - a), axis=2).min(1)
    v = np.vstack([points, v[gap > 2]])  # los que casi tocan el borde solo darían astillas
    _, _, f, source, _, _ = delaunay_2d_cdt([Vector(q[:2]) for q in v], sides.tolist(), [], 0, 1e-4)
    v, f = v[[s[0] for s in source]], np.array(f)
    x, y = v[f][:, :, :2].mean(1).T[:, :, None]
    crossed = ((a[:, 1] > y) != (b[:, 1] > y)) & (x < a[:, 0] + (y - a[:, 1]) * (b[:, 0] - a[:, 0]) / np.where(a[:, 1] == b[:, 1], 1, b[:, 1] - a[:, 1]))
    return v, f[crossed.sum(1) % 2 == 0]


def terrain(name, pit=None):
    d = np.load(DATA / f"ground-{name}.npz")
    v, f = d["v"].astype(float), d["f"]
    if pit is not None:
        v, f = open_pit(v, *pit_sides(pit))
    v, faces, rim = clip_disc(v, f)
    part = Part().add(v, faces)
    ob = to_object(part, "meseta", f"ground-{name}", "meseta", smooth=True, uv=planar(v[np.concatenate([list(f) for f in faces])]))
    side(rim)
    return ob


def side(rim):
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
        h = lambda z: (z - P.FLOOR) / (90 - P.FLOOR)  # noqa: E731
        uv += [(a0, 0), (a1, 0), (a1, h(rim[k][2])), (a0, h(rim[i][2]))]
    to_object(Part().add(v, f), "corte", "edge", "meseta", uv=np.array(uv))


def water(relief):
    """Lámina de agua. Donde el suelo sobresale, la tapa: así sale la orilla."""
    n = 160
    t = np.arange(n) / n * 2 * pi
    ring = np.c_[P.CENTER[0] + P.RADIUS * np.cos(t), P.CENTER[1] + P.RADIUS * np.sin(t), np.full(n, P.FLOOD)]
    ob = to_object(Part().add(ring, [tuple(range(n))]), "agua", "water", "agua")
    # Canto del agua en el corte: solo donde el borde del disco está inundado.
    m = 720
    t = np.arange(m + 1) / m * 2 * pi
    x, y = P.CENTER[0] + P.RADIUS * np.cos(t), P.CENTER[1] + P.RADIUS * np.sin(t)
    bed = np.minimum(relief.height(x, y), P.FLOOD)
    part = Part()
    for i in range(m):
        if max(P.FLOOD - bed[i], P.FLOOD - bed[i + 1]) > 0.02:
            part.add([(x[i], y[i], bed[i]), (x[i + 1], y[i + 1], bed[i + 1]), (x[i + 1], y[i + 1], P.FLOOD), (x[i], y[i], P.FLOOD)],
                     [(0, 1, 2, 3)])
    to_object(part, "canto-agua", "water-edge", "agua")
    return ob


def quarry(pit):
    """Cantera en bancales. Devuelve los bloques a medio sacar, que se reparten como copias."""
    x, y, level, rim = pit["x"], pit["y"], pit["level"], pit["rim"]
    rng = np.random.default_rng(5)
    rock, half = Part(), []
    rows, cols = level.shape
    tint = lambda: tuple(np.array([1.0, 0.97, 0.92]) * rng.uniform(0.86, 1.08))  # noqa: E731

    def z(i, j):
        return level[i, j] if 0 <= i < rows and 0 <= j < cols else np.nan

    for i in range(rows):
        for j in range(cols):
            a = level[i, j]
            if np.isnan(a):
                continue
            corner = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            p = [np.array([x[c], y[c]]) for c in corner]
            tilt = rng.uniform(-0.25, 0.25, 4)
            rock.add([(*q, a + 0 * t) for q, t in zip(p, tilt)], [(0, 1, 2, 3)], tint())
            for k, (di, dj) in enumerate(((-1, 0), (0, 1), (1, 0), (0, -1))):
                q0, q1 = p[k], p[(k + 1) % 4]
                b = z(i + di, j + dj)
                if np.isnan(b):
                    # Borde: la pared sube hasta el terreno, que se corta justo ahí.
                    h0, h1 = rim[corner[k]], rim[corner[(k + 1) % 4]]
                    rock.add([(*q0, min(a, h0)), (*q1, min(a, h1)), (*q1, h1), (*q0, h0)], [(3, 2, 1, 0)], tint())
                elif b > a:
                    # La pared la pone la casilla baja, en dos lienzos algo desplomados.
                    rock.add([(*q0, a), (*q1, a), (*q1, b), (*q0, b)], [(3, 2, 1, 0)], tint())
            # Bloques marcados con zanjas, en algunos bancales.
            if rng.random() < 0.30 and a < np.nanmax(level) - 3:
                u, w = (p[1] - p[0]) / 3, (p[3] - p[0]) / 3
                for r in range(3):
                    for s in range(3):
                        if rng.random() < 0.25:
                            continue
                        o = p[0] + u * (s + 0.5) + w * (r + 0.5)
                        size = (np.linalg.norm(u) * 0.74 / 1.45, np.linalg.norm(w) * 0.72 / 1.15, rng.uniform(1.0, 1.5))
                        half.append((*o, a - 0.05, np.degrees(atan2(u[1], u[0])), size))
    to_object(rock, "cantera", "rock", "cantera")
    return half
