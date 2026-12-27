"""Casas sencillas de barro o piedra, para poblar una maqueta. Cada una es una `Part` con la imagen que se quiera."""

from math import cos, radians, sin

import numpy as np

from comun.shapes import shade

LIMEWASH = (1.28, 1.26, 1.2)
DARK = (0.17, 0.13, 0.10)


def house(part, rng, x, y, z, w, d, h, turn, white=0.15):
    """Casa de techo plano con pretil, a veces con un cuarto en la azotea. `white` es cuántas salen encaladas."""
    tone = shade(rng, 0.9, 1.12)
    if rng.random() < white:
        tone = tuple(np.array(LIMEWASH) * rng.uniform(0.95, 1.05))
    c, s = cos(radians(turn)), sin(radians(turn))
    put = lambda a, b: (x + a * c - b * s, y + a * s + b * c)  # noqa: E731
    part.box((x, y, z - 0.8), (w, d, h + 0.8), turn, 0.985, tone, top=False)
    lip = 0.45
    q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    outer = [(*put(a * w / 2 * 0.985, b * d / 2 * 0.985), z + h) for a, b in q]
    rim = [(*put(a * (w / 2 - lip), b * (d / 2 - lip)), z + h) for a, b in q]
    deep = [(px, py, z + h - 0.75) for px, py, _ in rim]
    part.add(outer + rim, [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)], tone)
    part.add(rim + deep, [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)], tuple(np.array(tone) * 0.9))
    part.add(deep, [(0, 1, 2, 3)], tuple(np.array(tone) * rng.uniform(0.86, 1.0)))
    if rng.random() < 0.35 and min(w, d) > 6:
        part.box((*put(w * 0.22, d * 0.2), z + h - 0.75), (w * 0.4, d * 0.42, 2.7), turn, 0.98, tone)
    # Puerta en sombra.
    side = rng.choice([-1, 1])
    a = put(rng.uniform(-0.25, 0.25) * w, side * (d / 2 + 0.03))
    part.box((*a, z - 0.1), (1.0, 0.12, 1.95), turn, 1.0, DARK)


def yard(part, rng, x, y, z, w, d, h, turn, tone):
    """Cerca con una entrada."""
    c, s = cos(radians(turn)), sin(radians(turn))
    put = lambda a, b: (x + a * c - b * s, y + a * s + b * c)  # noqa: E731
    for a, b, sx, sy in ((0, d / 2, w, 0.7), (-w / 2, 0, 0.7, d), (w / 2, 0, 0.7, d), (-w * 0.28, -d / 2, w * 0.44, 0.7), (w * 0.3, -d / 2, w * 0.4, 0.7)):
        part.box((*put(a, b), z - 0.6), (sx, sy, h + 0.6), turn, 1.0, tone)
