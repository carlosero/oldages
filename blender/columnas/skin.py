"""Cada superficie lleva su propio reparto de la imagen de luz.

Recortado por ángulos, un tallo de seis lados acaba en seis tiras sueltas, cada una de un solo tono: se ven las
caras y cada punto se guarda dos veces. Aquí los tubos, los bultos y las láminas se desenrollan enteros.

Al importarlo, `Part` apunta en `light` dónde cae cada cara, en metros. `works.wrap` lo pasa al objeto.
"""

import numpy as np

from comun.shapes import WHITE, Part

plain_sheet, plain_join = Part.sheet, Part.join


def spots(part):
    """La lista de sitios de una pieza, con un hueco por cada cara que aún no lo tiene."""
    part.light = getattr(part, "light", [])
    part.light += [None] * (len(part.f) - len(part.light))
    return part.light


def sheet(self, grid, color=WHITE, closed=False, flip=False):
    spots(self)
    plain_sheet(self, grid, color, closed, flip)
    g = np.asarray(grid, float)
    m, n = g.shape[:2]
    ring = np.concatenate([g, g[:, :1]], 1) if closed else g
    across = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ring, axis=1), axis=2).mean(0))]
    along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(g, axis=0), axis=2).mean(1))]
    for i in range(m - 1):
        for j in range(n if closed else n - 1):
            q = [(across[j], along[i]), (across[j + 1], along[i]), (across[j + 1], along[i + 1]), (across[j], along[i + 1])]
            self.light.append(np.array(q[::-1] if flip else q))
    return self


def join(self, other, at=(0, 0, 0), turn=0.0, scale=1.0, color=None):
    mine, his = spots(self), spots(other)
    plain_join(self, other, at, turn, scale, color)
    mine += [None if q is None else q * np.mean(scale) for q in his]
    return self


def alone(points, k):
    """Una cara suelta, aplastada en su propio plano y apartada de sus vecinas.

    Se guarda con tamaño uno: Blender la escala después según lo que mide de verdad. Así las caras de una
    décima de milímetro no pierden su forma al redondear.
    """
    n = len(points)
    p = points - points.mean(0)
    size = np.abs(p).max()
    if size > 0:
        p = p / size
        normal = np.cross(p, np.roll(p, -1, 0)).sum(0) / 2
        area = np.linalg.norm(normal)
        if area > 0.02:
            a = np.cross(normal, np.eye(3)[np.abs(normal).argmin()])
            a /= np.linalg.norm(a)
            return np.c_[p @ a, p @ np.cross(normal / area, a)] + [3.0 * (k % 31), 3.0 * (k // 31 % 31)]
    t = np.arange(n) / n * 2 * np.pi  # una astilla: da igual cómo se pinte
    return np.c_[np.cos(t), np.sin(t)] + [3.0 * (k % 31), 3.0 * (k // 31 % 31)]


def layout(part):
    """Sitio de todas las caras, una fila por esquina."""
    v = np.vstack(part.v)
    return np.vstack([alone(v[f], k) if q is None else q for k, (f, q) in enumerate(zip(part.f, spots(part)))])


Part.sheet, Part.join = sheet, join
