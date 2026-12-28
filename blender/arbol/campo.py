"""Superficies hechas con campos de distancia: se suman formas en una cuadrícula de cubos y se saca la piel que las envuelve.

Corre con el Python del proyecto. Un campo vale menos de 0 dentro de la forma y, fuera, los metros que faltan hasta ella.
"""

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree


class Box:
    """Cuadrícula de cubos de `step` metros. `field` es el campo; `x`, `y` y `z`, los metros de cada fila."""

    def __init__(self, low, high, step):
        self.low, self.step = np.array(low, float), float(step)
        self.shape = tuple(int(np.ceil((b - a) / step)) + 1 for a, b in zip(low, high))
        self.x, self.y, self.z = (self.low[k] + step * np.arange(self.shape[k]) for k in range(3))
        self.field = np.full(self.shape, 9e3, np.float32)

    def cut(self, low, high):
        """El trozo de la cuadrícula entre dos esquinas, con los metros de cada punto."""
        a = np.clip(np.floor((np.array(low) - self.low) / self.step).astype(int), 0, np.array(self.shape) - 1)
        b = np.clip(np.ceil((np.array(high) - self.low) / self.step).astype(int) + 1, a + 1, self.shape)
        part = tuple(slice(i, j) for i, j in zip(a, b))
        return part, np.meshgrid(self.x[part[0]], self.y[part[1]], self.z[part[2]], indexing="ij", sparse=True)

    def at(self, points, grid=None):
        """Lo que vale el campo en unos puntos sueltos."""
        where = ((np.asarray(points, float) - self.low) / self.step).T
        return ndi.map_coordinates(self.field if grid is None else grid, where, order=1, mode="nearest")


def blend(a, b, k):
    """Lo menor de dos campos, con la junta redondeada en `k` metros."""
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k / 4


def cone(X, Y, Z, a, b, ra, rb):
    """Distancia a un tramo de rama que va de `a` a `b` y cambia de grueso."""
    d = np.subtract(b, a)
    t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1] + (Z - a[2]) * d[2]) / max(d @ d, 1e-6), 0, 1)
    return np.sqrt((X - a[0] - t * d[0]) ** 2 + (Y - a[1] - t * d[1]) ** 2 + (Z - a[2] - t * d[2]) ** 2) - (ra + (rb - ra) * t)


def skin(box, field=None):
    """La piel del campo en cuadros casi iguales («surface nets»): un punto por cubo que la toca. Devuelve puntos y triángulos."""
    f = box.field if field is None else field
    inside = f < 0
    count = np.zeros(tuple(n - 1 for n in f.shape), np.uint8)
    corners = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    for i, j, k in corners:
        count += inside[i:f.shape[0] - 1 + i, j:f.shape[1] - 1 + j, k:f.shape[2] - 1 + k]
    cells = np.argwhere((count > 0) & (count < 8))
    ident = np.full(count.shape, -1, np.int64)
    ident[tuple(cells.T)] = np.arange(len(cells))
    value = np.stack([f[tuple((cells + c).T)] for c in corners], 1).astype(float)
    total, hits = np.zeros((len(cells), 3)), np.zeros(len(cells))
    for a, p in enumerate(corners):
        for b, q in enumerate(corners):
            if b > a and sum(abs(u - v) for u, v in zip(p, q)) == 1:
                va, vb = value[:, a], value[:, b]
                hit = (va < 0) != (vb < 0)
                t = np.where(hit, va / np.where(hit, va - vb, 1), 0)
                total += hit[:, None] * (np.array(p) + t[:, None] * (np.array(q) - np.array(p)))
                hits += hit
    points = box.low + box.step * (cells + total / hits[:, None])
    quads = []
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        ahead = [slice(None)] * 3
        back = [slice(None)] * 3
        ahead[axis], back[axis] = slice(1, None), slice(None, -1)
        first, second = inside[tuple(back)], inside[tuple(ahead)]
        edges = np.argwhere(first != second)
        edges = edges[(edges[:, u] > 0) & (edges[:, v] > 0) & (edges[:, u] < count.shape[u]) & (edges[:, v] < count.shape[v])]
        ring = []
        for du, dv in ((1, 1), (0, 1), (0, 0), (1, 0)):
            c = edges.copy()
            c[:, u] -= du
            c[:, v] -= dv
            ring.append(ident[tuple(c.T)])
        q = np.stack(ring, 1)
        out = first[tuple(edges.T)]
        quads.append(np.where(out[:, None], q, q[:, ::-1]))
    q = np.concatenate(quads)
    q = q[(q >= 0).all(1)]
    # Cada cuadro se parte por su diagonal más corta.
    short = np.linalg.norm(points[q[:, 0]] - points[q[:, 2]], axis=1) <= np.linalg.norm(points[q[:, 1]] - points[q[:, 3]], axis=1)
    a = np.where(short[:, None, None], q[:, [[0, 1, 2], [0, 2, 3]]], q[:, [[0, 1, 3], [1, 2, 3]]])
    return points, a.reshape(-1, 3)


# --- Mallas ---------------------------------------------------------------------------------------
def normals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    out = np.stack([np.bincount(f.ravel(), np.repeat(n[:, k], 3), len(v)) for k in range(3)], 1)
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)


def relax(v, f, times=2, share=0.5):
    """Alisa la malla: cada punto se acerca a la media de sus vecinos."""
    a, b = np.r_[f[:, 0], f[:, 1], f[:, 2]], np.r_[f[:, 1], f[:, 2], f[:, 0]]
    n = np.maximum(np.bincount(a, minlength=len(v)), 1)
    for _ in range(times):
        mean = np.stack([np.bincount(a, v[b, k], len(v)) for k in range(3)], 1) / n[:, None]
        v = np.where((np.bincount(a, minlength=len(v)) > 0)[:, None], v + share * (mean - v), v)
    return v


def spread(values, f, size, times):
    """Alisa un valor por punto a lo largo de la malla."""
    a, b = np.r_[f[:, 0], f[:, 1], f[:, 2]], np.r_[f[:, 1], f[:, 2], f[:, 0]]
    n = np.maximum(np.bincount(a, minlength=size), 1)
    for _ in range(times):
        values = 0.5 * values + 0.5 * np.bincount(a, values[b], size) / n
    return values


def only(v, f, keep, *more):
    """Se queda con unas caras y quita los puntos que sobran."""
    f = f[keep]
    used, f = np.unique(f, return_inverse=True)
    return v[used], f.reshape(-1, 3), *(m[used] for m in more)


def pieces(f, size):
    """Número de trozo suelto al que pertenece cada punto."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    a, b = np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]]
    return connected_components(coo_matrix((np.ones(len(a), bool), (a, b)), (size, size)), directed=False)[1]


# --- Ruido ----------------------------------------------------------------------------------------
class Noise:
    """Ruido suave en el espacio, entre -1 y 1. Se repite cada 64 casillas, que son `64 * metres` metros."""

    def __init__(self, seed):
        rng = np.random.default_rng(seed)
        a = ndi.gaussian_filter(rng.standard_normal((64, 64, 64)), 0.75, mode="wrap")
        self.grid = np.clip(a / a.std() / 2, -1.3, 1.3).astype(np.float32)

    def __call__(self, points, metres, octaves=1, fall=0.5):
        p, total, power, whole = np.asarray(points, float) / metres, 0.0, 1.0, 0.0
        for k in range(octaves):
            total = total + power * ndi.map_coordinates(self.grid, (p * 2**k + 17.3 * k).T % 64, order=1, mode="grid-wrap")
            whole, power = whole + power, power * fall
        return total / whole**0.5


def scatter(points, gap, seed, tries=None, near=None):
    """Elige puntos separados al menos `gap` metros (uno por punto, o el mismo para todos). Devuelve sus números."""
    rng = np.random.default_rng(seed)
    gap = np.broadcast_to(np.asarray(gap, float), len(points))
    size = float(gap.max())
    cells, chosen = {}, []
    order = rng.permutation(len(points))[:tries]
    where = np.floor(points / size).astype(int)
    for i in order:
        c = where[i]
        free = True
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for j in cells.get((c[0] + dx, c[1] + dy, c[2] + dz), ()):
                        d = points[i] - points[j]
                        if d @ d < (0.5 * (gap[i] + gap[j])) ** 2:
                            free = False
                            break
                    if not free:
                        break
                if not free:
                    break
            if not free:
                break
        if free:
            cells.setdefault(tuple(c), []).append(i)
            chosen.append(i)
    return np.array(chosen, int)


def plates(points, along, wide, seeds, long=4.0, many=28):
    """Placas de corteza: a cada punto, su placa, lo cerca que está de la grieta (0) y del centro.

    `along` es hacia dónde corre la madera en cada punto, y `wide`, lo ancha que es ahí una placa. Las placas son
    `long` veces más largas que anchas.
    """
    tree = cKDTree(points[seeds])
    _, near = tree.query(points, k=min(many, len(seeds)))
    d = points[seeds][near] - points[:, None]
    run = (d * along[:, None]).sum(2)
    side = np.sqrt(np.maximum((d**2).sum(2) - run**2, 0))
    far = np.hypot(side, run / long) / wide[:, None]
    order = np.argsort(far, 1)[:, :2]
    first, second = (np.take_along_axis(far, order[:, [k]], 1)[:, 0] for k in (0, 1))
    return np.take_along_axis(near, order[:, :1], 1)[:, 0], second - first, first
