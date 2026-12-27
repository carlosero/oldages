"""Escultura con volúmenes: se funden formas redondeadas y se saca la piel. Sirve para la Esfinge."""

import numpy as np
import openvdb

from comun.shapes import Part, srgb

STONE = srgb(206, 180, 138)
OCHRE = srgb(172, 100, 68)
GOLD = srgb(222, 172, 82)
BLUE = srgb(36, 70, 128)
RED = srgb(158, 62, 46)


class Clay:
    """Distancias a una superficie, guardadas en una cuadrícula."""

    def __init__(self, low, high, step):
        self.low, self.step = np.array(low, float), step
        axes = [np.arange(a, b + step, step, dtype=np.float32) for a, b in zip(low, high)]
        self.p = np.stack(np.meshgrid(*axes, indexing="ij"), -1)
        self.d = np.full(self.p.shape[:3], 50.0, np.float32)

    def join(self, d, soft):
        h = np.clip(0.5 + 0.5 * (self.d - d) / soft, 0, 1)
        self.d = self.d * (1 - h) + d * h - soft * h * (1 - h)

    def cut(self, d, soft):
        h = np.clip(0.5 - 0.5 * (self.d + d) / soft, 0, 1)
        self.d = self.d * (1 - h) - d * h + soft * h * (1 - h)

    def ball(self, at, size):
        q = self.p - np.array(at, np.float32)
        r = np.broadcast_to(np.array(size, np.float32), 3)
        a = np.linalg.norm(q / r, axis=-1)
        return a * (a - 1) / np.maximum(np.linalg.norm(q / r**2, axis=-1), 1e-6)

    def bone(self, a, b, ra, rb=None, flat=1.0):
        """Cápsula de `a` a `b`. `flat` la aplasta hacia los lados."""
        rb = ra if rb is None else rb
        k = np.array([1, 1 / flat, 1], np.float32)
        a, b, p = np.array(a, np.float32) * k, np.array(b, np.float32) * k, self.p * k
        v = b - a
        t = np.clip(((p - a) @ v) / (v @ v), 0, 1)
        return (np.linalg.norm(p - a - t[..., None] * v, axis=-1) - (ra + (rb - ra) * t)) * min(flat, 1)

    def slab(self, at, half, edge):
        q = np.abs(self.p - np.array(at, np.float32)) - (np.array(half, np.float32) - edge)
        return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - edge

    def skin(self, detail=0.25):
        grid = openvdb.FloatGrid(background=3.0)
        grid.copyFromArray(np.clip(self.d, -3, 3))
        points, triangles, quads = grid.convertToPolygons(isovalue=0.0, adaptivity=detail)
        v = np.asarray(points, float) * self.step + self.low
        faces = [tuple(int(i) for i in f) for f in list(triangles) + list(quads)]
        # Todas las caras hacia fuera: se compara la normal con el lado por donde crece la distancia.
        out = []
        n = np.array(self.d.shape) - 2
        for f in faces:
            q = v[list(f)]
            normal = np.cross(q[1] - q[0], q[2] - q[0])
            i = np.clip(np.round((q.mean(0) - self.low) / self.step).astype(int), 1, n)
            slope = [self.d[tuple(i + e)] - self.d[tuple(i - e)] for e in np.eye(3, dtype=int)]
            out.append(f if normal @ slope > 0 else tuple(reversed(f)))
        return v, out


def sphinx():
    """León echado con cabeza humana: 73,5 m de largo y 20 de alto. Mira hacia +X."""
    part = Part()
    body = Clay((-39, -13, -1.5), (39, 13, 15), 0.62)
    body.join(body.bone((-26, 0, 6.0), (10, 0, 6.4), 5.6), 0.1)
    body.join(body.slab((-7, 0, 2.6), (25, 6.0, 3.0), 1.6), 2.5)
    body.join(body.ball((13, 0, 7.2), (6.4, 5.4, 6.6)), 3.0)
    for s in (-1, 1):
        body.join(body.ball((-22.5, s * 5.6, 5.0), (9.6, 3.9, 5.8)), 1.6)
        body.join(body.bone((-24, s * 8.4, 1.2), (-9, s * 8.8, 1.1), 1.5, 1.35), 1.0)
        body.join(body.ball((11, s * 4.9, 5.0), (6.8, 2.8, 5.4)), 1.8)
        body.join(body.bone((12, s * 5.0, 1.9), (33.4, s * 5.0, 1.7), 2.1, 1.9), 1.2)
        body.join(body.ball((34.2, s * 5.0, 1.6), (3.0, 2.5, 1.8)), 0.8)
        for k in (-1, 0, 1):
            body.cut(body.bone((34.2, s * 5.0 + k * 1.15, 2.7), (37.6, s * 5.0 + k * 1.15, 0.6), 0.26), 0.25)
    body.join(body.bone((-32, 1.0, 2.0), (-20, 9.9, 1.0), 0.75), 0.5)  # cola
    v, f = body.skin(0.12)
    mid = np.array([v[list(q)].mean(0) for q in f])
    seam = np.sin(mid[:, 2] * 4.1 + 0.4 * np.sin(mid[:, 0] * 0.3)) * 0.05
    part.add(v, f, [tuple(np.array(STONE) * (1 + a)) for a in seam])
    collar(part, body)

    head = Clay((7, -7, 8.0), (21.0, 7, 21.4), 0.2)
    head.join(head.bone((12.4, 0, 9.0), (13.9, 0, 14), 3.3, 3.0), 0.1)
    head.join(head.ball((14.6, 0, 16.3), (3.7, 3.2, 4.0)), 1.0)
    # Tocado: se abre a los lados de la cara y baja por delante de los hombros.
    head.join(head.ball((12.9, 0, 16.2), (3.6, 5.1, 4.3)), 0.8)
    for s in (-1, 1):
        head.join(head.bone((13.6, s * 4.0, 15.2), (15.7, s * 3.2, 9.4), 1.35, 1.2, 1.15), 0.5)
    head.join(head.bone((10.4, 0, 15.6), (8.6, 0, 9.5), 1.7, 1.3), 0.8)
    # Cara: óvalo, pómulos, cejas, ojos, nariz, labios y mentón.
    head.join(head.ball((16.2, 0, 15.55), (2.75, 2.35, 3.45)), 0.35)
    head.join(head.ball((18.25, 0, 12.95), (0.85, 0.95, 0.65)), 0.7)
    for s in (-1, 1):
        head.join(head.ball((17.55, s * 1.25, 14.75), (1.0, 0.95, 1.15)), 0.7)
        head.cut(head.ball((18.95, s * 1.04, 15.98), (0.50, 0.80, 0.42)), 0.35)
        head.join(head.ball((18.10, s * 1.04, 15.95), (0.55, 0.74, 0.36)), 0.12)
        head.join(head.bone((18.72, s * 0.42, 16.72), (17.95, s * 1.80, 16.72), 0.26, 0.20), 0.35)
        head.join(head.ball((15.6, s * 3.10, 15.8), (0.75, 0.42, 1.05)), 0.2)
        head.join(head.ball((18.98, s * 0.40, 14.86), (0.40, 0.32, 0.27)), 0.2)
    head.join(head.bone((18.70, 0, 16.5), (19.30, 0, 14.98), 0.24, 0.44), 0.35)
    head.join(head.ball((18.62, 0, 14.10), (0.42, 0.78, 0.17)), 0.12)
    head.join(head.ball((18.58, 0, 13.76), (0.42, 0.66, 0.19)), 0.12)
    head.join(head.bone((18.1, 0, 12.3), (17.7, 0, 8.6), 0.62, 0.88), 0.2)  # barba postiza
    head.join(head.bone((17.85, 0, 18.0), (18.55, 0, 19.5), 0.28, 0.32), 0.25)  # cobra de la frente
    v, f = head.skin(0.0)
    part.add(v, f, [paint(*v[list(q)].mean(0)) for q in f])
    return part


def paint(x, y, z):
    """Colores de la cabeza según el sitio, como los restos de pintura que se ven en estatuas de la época."""
    a = abs(y)
    dark = srgb(30, 26, 30)
    eye = ((a - 1.04) / 0.62) ** 2 + ((z - 15.95) / 0.25) ** 2
    brow = 16.62 + 0.30 * (1 - ((a - 1.0) / 1.1) ** 2)
    if x > 16.4 and a < 0.95 and z < 12.5:
        c = BLUE if int(z / 0.45) % 2 else GOLD
    elif x > 17.3 and a < 0.5 and z > 17.75:
        c = GOLD
    elif x > 17.3 and eye < 1:
        c = dark if (a - 1.04) ** 2 + (z - 15.95) ** 2 < 0.055 else srgb(234, 228, 214)
    elif x > 17.0 and (eye < 1.9 or (1.5 < a < 2.35 and abs(z - 15.95) < 0.13)):
        c = dark
    elif x > 17.0 and 0.30 < a < 2.0 and abs(z - brow) < 0.13:
        c = dark
    elif x > 18.1 and a < 0.74 and 13.56 < z < 14.28:
        c = srgb(134, 68, 52)
    elif 17.45 < z < 18.1 and x > 14.3 and a < 3.3:
        c = GOLD
    elif x > 15.4 and z < 17.6 and ((a / 2.62) ** 2 + ((z - 15.3) / 3.1) ** 2) < 1:
        c = OCHRE
    elif 2.9 < a < 3.65 and x > 15.0 and 14.7 < z < 16.9:
        c = OCHRE
    else:
        c = GOLD if int(np.floor((z + 0.30 * a - 0.25 * x) / 0.66)) % 2 else BLUE
    return tuple(np.array(c) * (1 + 0.04 * np.sin(z * 9)))


def collar(part, body):
    """Collar ancho pegado al pecho, en cuatro bandas de color."""
    axis = [np.arange(n) * body.step + low for n, low in zip(body.d.shape, body.low)]
    bands = (GOLD, BLUE, GOLD, RED)
    turn = np.radians(np.linspace(-82, 82, 25))

    def front(y, z):
        j, k = np.argmin(abs(axis[1] - y)), np.argmin(abs(axis[2] - z))
        inside = np.nonzero(body.d[:, j, k] < 0)[0]
        if not len(inside) or axis[0][inside[-1]] < 13.5:
            return None  # ahí ya no hay pecho donde apoyarlo
        i = inside[-1]
        a, b = body.d[i, j, k], body.d[i + 1, j, k]
        return axis[0][i] + body.step * a / (a - b)

    for n, color in enumerate(bands):
        rows = [[], []]
        for t in turn:
            at = [(r * np.sin(t), 12.4 - r * np.cos(t)) for r in (2.9 + 0.72 * n, 2.9 + 0.72 * (n + 1))]
            x = [front(*q) for q in at]
            if None not in x:
                for row, q, depth in zip(rows, at, x):
                    row.append((depth + 0.16, *q))
        part.sheet(rows, color, flip=True)
