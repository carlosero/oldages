"""Cuentas sobre cuadrículas que comparten el relieve, las texturas y Blender."""

import numpy as np


def smoothstep(a, b, x):
    """Paso suave de 0 a 1 entre `a` y `b`. Si `a` es mayor que `b`, baja en vez de subir."""
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def inside(ring, x, y):
    """Qué puntos caen dentro de un polígono. `x` e `y` son números o listas del mismo tamaño."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    hit = np.zeros(np.broadcast(x, y).shape, bool)
    for (x0, y0), (x1, y1) in zip(ring, list(ring[1:]) + [ring[0]]):
        cross = (y < y0) != (y < y1)
        with np.errstate(divide="ignore", invalid="ignore"):
            hit ^= cross & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return hit


def polyline(E, Y, points, closed=False):
    """Distancia de cada punto a una línea quebrada, y por dónde de la línea (de 0 a 1) queda lo más cercano."""
    kind = E.dtype
    pts = [np.array(p[:2], kind) for p in points] + ([np.array(points[0][:2], kind)] if closed else [])
    total = sum(np.linalg.norm(b - a) for a, b in zip(pts, pts[1:]))
    best, where, run = np.full(E.shape, 1e9, kind), np.zeros(E.shape, kind), 0.0
    for a, b in zip(pts, pts[1:]):
        d = b - a
        size = np.linalg.norm(d)
        t = np.clip(((E - a[0]) * d[0] + (Y - a[1]) * d[1]) / size**2, 0, 1)
        dist = np.hypot(E - a[0] - t * d[0], Y - a[1] - t * d[1])
        hit = dist < best
        best[hit], where[hit] = dist[hit], (run + t[hit] * size) / total
        run += size
    return best, where
