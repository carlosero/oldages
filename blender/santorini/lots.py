"""Reparte las casas supuestas de la ciudad: parte cada trozo de `P.BLOCKS` con callejones y paredes medianeras.

Es solo geometría en planta, así que lo leen igual el relieve, las texturas y Blender. Siempre sale lo mismo.
"""

from functools import lru_cache

import numpy as np

import plan as P
from comun.fields import inside, smoothstep

ALLEY = 700.0  # un trozo mayor que esto se parte con un callejón; uno menor, con una pared
HOUSE = 118.0  # metros cuadrados de una casa corriente


def area(ring):
    x, y = np.asarray(ring, float).T
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def clip(ring, p, n):
    """Parte de un polígono convexo que queda del lado de `n` de la recta que pasa por `p`."""
    out = []
    for a, b in zip(ring, np.roll(ring, -1, 0)):
        u, v = float(np.dot(a - p, n)), float(np.dot(b - p, n))
        if u >= 0:
            out.append(a)
        if u * v < 0:
            out.append(a + (b - a) * u / (u - v))
    return np.array(out).reshape(-1, 2)


def shrink(ring, d):
    """Polígono convexo con todos sus lados metidos `d` metros. Gira en sentido contrario al reloj."""
    out = np.asarray(ring, float)
    for a, b in zip(ring, np.roll(ring, -1, 0)):
        t = (b - a) / np.linalg.norm(b - a)
        out = clip(out, a + d * np.array([-t[1], t[0]]), np.array([-t[1], t[0]]))
    return out


def tidy(ring, short=0.8):
    """Quita los puntos que están pegados al siguiente."""
    keep = [q for q, r in zip(ring, np.roll(ring, -1, 0)) if np.linalg.norm(r - q) > short]
    return np.array(keep)


def cut(ring, rng, house):
    """Divide un trozo en casas. Los primeros cortes dejan paso; los últimos, no."""
    size = area(ring)
    if size < house * rng.uniform(1.15, 1.9):
        return [ring]
    sides = np.roll(ring, -1, 0) - ring
    t = sides[np.argmax(np.linalg.norm(sides, axis=1))]
    t = t / np.linalg.norm(t)
    n = np.array([-t[1], t[0]])
    if np.ptp(ring @ t) < np.ptp(ring @ n):
        t = n
    a = rng.normal(0, 0.06)
    t = np.array([t[0] * np.cos(a) - t[1] * np.sin(a), t[0] * np.sin(a) + t[1] * np.cos(a)])
    along = ring @ t
    at = along.min() + np.ptp(along) * rng.uniform(0.42, 0.58)
    gap = rng.uniform(1.7, 2.4) / 2 if size > ALLEY else 0.0
    out = []
    for way in (1, -1):
        part = tidy(clip(ring, t * (at + way * gap), t * way))
        if len(part) >= 3 and area(part) > 18:
            out += cut(part, rng, house)
    return out


def overlaps(ring, others):
    """Si un polígono pisa alguno de otros, mirando sus esquinas, sus lados y su centro."""
    pts = np.vstack([np.vstack([a + (b - a) * k / 6 for k in range(6)]) for a, b in zip(ring, np.roll(ring, -1, 0))] + [ring.mean(0)])
    for o in others:
        o = np.asarray(o, float)
        if inside(o, pts[:, 0], pts[:, 1]).any() or inside(ring, o[:, 0], o[:, 1]).any():
            return True
    return False


def found():
    """Contornos de lo excavado: edificios, plazas y calles."""
    out = [np.array(r, float) for r in P.MAP["edificios"].values()] + [np.array(q["ring"], float) for q in P.SQUARES.values()]
    return out + [np.array(q["line"], float)[:, :2] for q in P.STREETS.values()]


def away(points):
    """Metros desde cada punto hasta lo excavado más cercano."""
    q = np.asarray(points, float)
    best = np.full(len(q), 1e9)
    for ring in found():
        a, b = ring, np.roll(ring, -1, 0)
        for p0, p1 in zip(a, b):
            d = p1 - p0
            t = np.clip(((q - p0) @ d) / (d @ d), 0, 1)
            best = np.minimum(best, np.linalg.norm(q - p0 - t[:, None] * d, axis=1))
    return best


def bend(points):
    """Tuerce la ciudad con ondas largas, para que las calles no salgan rectas. Junto a lo excavado no mueve nada."""
    q = np.asarray(points, float)
    rng = np.random.default_rng(7)
    out = np.zeros_like(q)
    for long, size in ((150, 5.0), (96, 3.6), (66, 2.4), (48, 1.5)):
        for _ in range(2):
            a, side, phase = rng.uniform(0, 2 * np.pi), rng.uniform(0, 2 * np.pi), rng.uniform(0, 2 * np.pi)
            wave = np.sin((q @ [np.cos(a), np.sin(a)]) * 2 * np.pi / long + phase)
            out += size * wave[:, None] * [np.cos(side), np.sin(side)]
    return q + out * smoothstep(1.5, 34, away(q))[:, None]


@lru_cache(maxsize=1)
def lots():
    """Todas las casas supuestas: `ring` (contorno), `street` (qué lados dan a la calle), `block` y `seed`."""
    out = []
    c, s = np.cos(np.radians(P.FORGE["turn"])), np.sin(np.radians(P.FORGE["turn"]))
    w, d = P.FORGE["size"][0] / 2 + 1.2, P.FORGE["size"][1] / 2 + 1.2
    taken = [[(P.FORGE["at"][0] + x * c - y * s, P.FORGE["at"][1] + x * s + y * c) for x, y in ((-w, -d), (w, -d), (w, d), (-w, d))]]
    for k, (name, ring) in enumerate(P.BLOCKS.items()):
        rng = np.random.default_rng(100 + k)
        ring = np.array(ring, float)
        ring = ring if area(ring) > 0 else ring[::-1]
        far = name in ("norte-m", "norte-p", "norte-i", "norte-l", "norte-e", "oeste-g", "oeste-f", "norte-d")
        rings = cut(ring, rng, HOUSE * (1.35 if far else 1.0))
        for i, r in enumerate(rings):
            if len(r) < 3 or area(r) < 26 or overlaps(r, taken):
                continue
            if max(np.hypot(*(q - np.array(P.VERSIONS["evidencia"]["CENTER"]))) for q in r) > 263:
                continue
            street = []
            for a, b in zip(r, np.roll(r, -1, 0)):
                t = (b - a) / np.linalg.norm(b - a)
                m = (a + b) / 2 + 0.7 * np.array([t[1], -t[0]])
                street.append(not any(inside(q, *m) for j, q in enumerate(rings) if j != i))
            out.append({"ring": bend(r), "street": street, "block": name, "far": far, "seed": 1000 * (k + 1) + i})
    return out
