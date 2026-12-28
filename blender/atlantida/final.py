"""La última parada del mar: lo que queda cuando la isla ya no está. Bajíos de barro con la forma de los anillos,
que no dejan pasar los barcos (Timeo 25d), y restos que flotan.

Todo esto existe solo con el agua en lo más alto. El barro son obras puestas a esa altura, así que en Blender
quedarían volando sobre la ciudad: no dan sombra ni se ven en las fotos, salvo que se pida con ATL_FINAL=1.
"""

import os
from math import cos, pi, sin

import numpy as np

import barcos
import plan as P
from comun import life
from comun.shapes import Part, srgb, to_object
from piezas import means, tone

LEVEL = 112.0  # el mar en la última parada, sobre el de la primera
MUD = [srgb(152, 139, 118), srgb(118, 109, 94), srgb(46, 62, 64), srgb(26, 52, 64)]  # del lomo al agua


def waves(rng, count, high):
    """Ruido suave que se cierra al dar la vuelta: suma de unas cuantas ondas."""
    k = rng.integers(*high, count)
    a, f = rng.uniform(0.5, 1.0, count) / np.sqrt(k), rng.uniform(0, 2 * pi, count)
    scale = np.sqrt((a**2).sum() / 2)
    return lambda t: (a * np.sin(np.outer(t, k) + f)).sum(1) / scale


def shoal(rng, bearing, r, long, wide):
    """Bajío alargado que sigue la curva de un anillo hundido. Devuelve puntos, caras y color de cada punto."""
    n = max(24, int(long / 10))
    t = np.arange(n) / n * 2 * pi
    edge = np.clip(1 + 0.22 * waves(rng, 5, (2, 5))(t) + 0.05 * waves(rng, 5, (6, 10))(t), 0.45, 1.6)
    bend, high = rng.uniform(-0.25, 0.25) * wide, rng.uniform(0.7, 1.5)
    v, c = [], []
    for d, z, color in ((0.34, high, MUD[0]), (0.72, 0.62 * high, MUD[1]), (1.0, 0.04, MUD[2]), (1.16, -0.9, MUD[3])):
        k = d * edge if d > 0.5 else d * (0.5 + 0.5 * edge)
        u, w = long / 2 * k * np.cos(t), wide / 2 * k * np.sin(t)
        a, q = np.radians(bearing) + u / r, r + w + bend * np.cos(2 * pi * u / long)
        bump = 1 + 0.22 * waves(rng, 4, (2, 6))(t) if d < 1 else np.ones(n)
        v += list(np.c_[q * np.sin(a), q * np.cos(a), np.full(n, LEVEL) + z * bump])
        c += [np.array(color) * rng.uniform(0.95, 1.05) for _ in range(n)]
    ring = [(m * n + i, m * n + (i + 1) % n, (m + 1) * n + (i + 1) % n, (m + 1) * n + i) for m in range(3) for i in range(n)]
    return np.array(v), [tuple(range(n))[::-1], *ring], np.array(c)


def mud():
    """Los bajíos, en un solo objeto. Va después de repartir las copias, para que ninguna se apoye en ellos."""
    rng = np.random.default_rng(23)
    part, colors = Part(), []
    where = [(q, 832.0, 60, 60) for q in np.arange(10, 360, 52)] + [(q, 1665.0, 110, 85) for q in np.arange(0, 360, 31)] + [(q, 2690.0, 90, 70) for q in np.arange(14, 360, 37)] + [(q, 240.0, 90, 50) for q in (40, 160, 285)]
    for b, r, drift, wide in where:
        if rng.random() < 0.16:
            continue
        v, f, c = shoal(rng, b + rng.normal(0, 9), r + rng.uniform(-drift, drift), rng.uniform(1.8, 6.0) * wide, wide * rng.uniform(0.6, 1.5))
        part.add(v, f)
        colors.append(c)
    corner = np.concatenate(colors)[np.concatenate(part.f)]
    v = np.vstack(part.v)
    ob = to_object(part, "barro", "rock", "barro", smooth=True, uv=v[np.concatenate(part.f)][:, :2] / P.TILES["rock"], density=0.4)
    ob.data.color_attributes["Color"].data.foreach_set("color", np.c_[np.clip(corner / means("rock"), 0, 1), np.ones(len(corner))].astype(np.float32).ravel())
    for how in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission"):
        setattr(ob, how, False)
    return ob


def debris(seed):
    """Restos a flote: tablas de cubierta, un mástil con su vela medio hundida y algún cajón."""
    rng = np.random.default_rng(60 + seed)
    p = Part()
    for k in range(5):
        a, long = rng.uniform(0, 180), rng.uniform(1.6, 4.2)
        p.box((rng.uniform(-3, 3), rng.uniform(-2, 2), -0.10), (long, rng.uniform(0.3, 0.6), 0.22), a, 1, tone(barcos.PLANK, rng.uniform(0.6, 1.15)))
    if seed == 0:
        p.tube([(-4.5, -0.6, 0.0), (3.8, 0.7, 0.16)], [0.17, 0.10], 5, barcos.TAR)
        cloth = [[(-1.6 + 1.1 * i, 0.4 + 0.8 * j, 0.10 - 0.09 * j + 0.05 * (i % 2)) for i in range(4)] for j in range(4)]
        p.sheet(cloth, tone(barcos.CREAM, 0.8), flip=True)
    elif seed == 1:
        p.box((1.4, 0.8, -0.3), (1.1, 0.9, 0.8), 24, 1, tone(barcos.OCHRE, 0.7))
        p.lathe([(0.10, 0), (0.24, 0.3), (0.10, 0.75)], (-1.7, 1.2, -0.25), 6, barcos.CLAY)
    else:  # una cuaderna con su tablazón
        for x in (-0.9, 0.0, 0.9):
            p.tube([(x, -1.1, 0.9), (x, -0.5, 0.1), (x, 0.5, -0.1), (x, 1.2, 0.5)], 0.09, 4, tone(barcos.PLANK, 0.7))
        p.box((0, -0.85, 0.32), (2.6, 0.10, 0.34), 0, 1, barcos.PLANK)
    return p


def wreck(crowd):
    """Restos a flote, gaviotas y niebla sobre lo que fue la ciudad. Los restos se ponen con el mar abajo y suben con él."""
    rng = np.random.default_rng(29)
    for k, name in enumerate("abc"):
        life.add(f"boat-restos-{name}", lambda k=k: debris(k), 1.2)
    for k in range(96):
        r = rng.choice([rng.uniform(480, 630), rng.uniform(1035, 1370), rng.uniform(1960, 2480)], p=[0.2, 0.35, 0.45])
        crowd.put(f"boat-restos-{'abc'[k % 3]}", *P.polar(rng.uniform(95, 265) if k % 3 else rng.uniform(0, 360), r), rng.uniform(0, 360), "barro", rng.uniform(0.9, 1.7), 0.0, 1.0)
    life.add("gull-final", lambda: life.bird(2.2, (228, 228, 224), (206, 210, 212), 4), 0.6)
    for k, (b, r, wide, high) in enumerate(((165, 1665, 190, 26), (196, 1700, 230, 38), (178, 830, 170, 30), (150, 2350, 210, 34), (205, 2500, 190, 24))):
        x, y = P.polar(b, r)
        t = np.linspace(0, 2 * pi, 30)
        crowd.air(f"vuelo-final-{k}", [(x + wide * cos(a), y + 0.7 * wide * sin(a), LEVEL + high + 6 * sin(2 * a + k)) for a in t], 34)
        for j in range(5):
            crowd.move("gull-final", f"vuelo-final-{k}", 83.0 * j + 31 * k, -16 + 8 * j, 7.8, "barro", 1.3 * j, 1.0)
    for b, r, size in ((0, 0, 330), (120, 1665, 380), (200, 1700, 420), (285, 1650, 400), (35, 1690, 400), (170, 832, 260)):
        crowd.emit("mist", (*P.polar(b, r), LEVEL + 7), "barro", size=size, height=16, amount=0.55, color="#e8d9c4")

