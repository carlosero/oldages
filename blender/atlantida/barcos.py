"""Barcos de la ciudad de Platón y lo que hay en sus muelles. Modelos ligeros: se repiten decenas de veces.

El trirreme sigue las medidas de Olympias, la réplica moderna: 36,9 metros de largo y 5,5 de ancho.
"""

from math import cos, pi, sin

import numpy as np

from comun import life
from comun.shapes import Part, srgb
from piezas import BRONZE, GOLD, lit, tone

TAR, PLANK, DECK, ROPE = srgb(58, 46, 40), srgb(158, 112, 70), srgb(196, 160, 112), srgb(170, 146, 104)
RED, BLUE, CREAM, OCHRE, WHITE, GREEN = srgb(176, 52, 40), srgb(44, 84, 128), srgb(236, 224, 196), srgb(214, 158, 74), srgb(240, 238, 230), srgb(72, 120, 100)
CLOTH = [CREAM, RED, WHITE, BLUE, OCHRE, CREAM, GREEN]
SKIN = [srgb(168, 116, 82), srgb(146, 98, 68), srgb(184, 134, 98)]
CLAY = srgb(178, 108, 72)


def peg(p, x, y, z, k=0, high=1.72):
    """Persona de lejos: un cuerpo con manto y una cabeza, en 16 triángulos."""
    a = k * 1.7
    t = np.array([0, pi / 2, pi, 3 * pi / 2]) + a
    low = [(x + 0.27 * cos(b), y + 0.27 * sin(b), z) for b in t]
    top = [(x + 0.19 * cos(b), y + 0.19 * sin(b), z + high * 0.82) for b in t]
    p.add([*low, *top], [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], CLOTH[k % len(CLOTH)])
    c = [(x + 0.13 * cos(b), y + 0.13 * sin(b), z + high * 0.90) for b in t]
    p.add([*c, (x, y, z + high * 0.80), (x, y, z + high)], [(i, (i + 1) % 4, 5) for i in range(4)] + [((i + 1) % 4, i, 4) for i in range(4)], [srgb(44, 34, 28)] * 4 + [SKIN[k % 3]] * 4)


def speck(p, x, y, z, k=0, high=1.72):
    """Persona del público, todavía más ligera: 10 triángulos."""
    t = np.array([0, 2 * pi / 3, 4 * pi / 3]) + k * 1.7
    low = [(x + 0.30 * cos(b), y + 0.30 * sin(b), z) for b in t]
    top = [(x + 0.20 * cos(b), y + 0.20 * sin(b), z + high * 0.82) for b in t]
    p.add([*low, *top], [(i, (i + 1) % 3, 3 + (i + 1) % 3, 3 + i) for i in range(3)], CLOTH[k % len(CLOTH)])
    c = [(x + 0.15 * cos(b), y + 0.15 * sin(b), z + high * 0.84) for b in t]
    p.add([*c, (x, y, z + high)], [(0, 1, 3), (1, 2, 3), (2, 0, 3), (2, 1, 0)], [srgb(44, 34, 28)] * 2 + [SKIN[k % 3]] * 2)


def folk(p, x, y, z, turn, k=0, high=1.72):
    """Persona para verla a unos 30 metros: túnica con cintura y hombros, cabeza, brazos y pies, en 38 triángulos."""
    c, s = cos(turn), sin(turn)
    out = lambda q: [(x + (a * c - b * s) * high, y + (a * s + b * c) * high, z + h * high) for a, b, h in q]  # noqa: E731
    ring = lambda a, b, h: [(a, 0, h), (0, b, h), (-a, 0, h), (0, -b, h)]  # noqa: E731
    cloth, skin = CLOTH[k % len(CLOTH)], SKIN[k % 3]
    rows = [*ring(0.085, 0.105, 0.07), *ring(0.058, 0.078, 0.56), *ring(0.062, 0.125, 0.79), *ring(0.028, 0.034, 0.86)]
    p.add(out(rows), [(4 * r + i, 4 * r + (i + 1) % 4, 4 * r + 4 + (i + 1) % 4, 4 * r + 4 + i) for r in range(3) for i in range(4)], [tone(cloth, 0.84)] * 4 + [cloth] * 4 + [tone(cloth, 1.1)] * 4)
    p.add(out([*ring(0.050, 0.046, 0.93), (0.008, 0, 0.862), (0, 0, 1.0)]), [(i, (i + 1) % 4, 5) for i in range(4)] + [((i + 1) % 4, i, 4) for i in range(4)], [srgb(44, 34, 28)] * 4 + [skin] * 4)
    for side in (-1, 1):
        way = (0.02, 0.13, -0.05)[(k + side) % 3]  # adónde lleva la mano
        p.add(out([(-0.02, side * 0.115, 0.80), (0.03, side * 0.135, 0.77), (way + 0.02, side * 0.155, 0.48 + way), (way - 0.02, side * 0.135, 0.48 + way)]), [(0, 1, 2, 3)], skin)
        p.add(out([(-0.02, side * 0.035, 0.09), (0.0, side * 0.065, 0.0), (0.10, side * 0.05, 0.0)]), [(0, 1, 2)], skin)


def shell(p, length, half, gun, keel, rise, sections, bands, tail=2.6, s0=-1.0, s1=1.0):
    """Casco por secciones. `bands` son (parte del ancho, parte del alto, color de la franja que baja hasta ahí)."""
    rows, rim = [], []
    for s in np.linspace(s0, s1, sections):
        a = abs(s)
        w = half * max(1 - a**tail, 0.0) ** 0.62 + 0.12
        top = gun + rise * a**3.0
        low = keel + (top - keel) * 0.55 * a**4
        x = s * length / 2
        side = [(w * k, top + (low - top) * d) for k, d, _ in bands]
        rows.append([(x, -y, z) for y, z in side] + [(x, y, z) for y, z in side[-2::-1]])
        rim.append((x, w, top))
    colors = [c for _, _, c in bands[1:]]
    p.sheet(rows, [[*colors, *colors[::-1]] for _ in range(sections - 1)])
    return rim


def curve(p, points, radii, color, sides=4):
    p.tube(points, radii, sides, color, caps=False)


def warship(p, s0=-1.0, sections=9, stripe=RED):
    """Casco de trirreme con espolón, ojos y remates. Con `s0` cerca de cero sale solo la proa."""
    rim = shell(p, 35.0, 2.05, 2.3, -1.0, 0.7, sections, [(1.0, 0.0, TAR), (1.02, 0.22, stripe), (0.97, 0.52, PLANK), (0.66, 0.84, TAR), (0.0, 1.0, TAR)], 3.0, s0)
    p.sheet([[(x, -w, z - 0.12), (x, w, z - 0.12)] for x, w, z in rim], DECK, flip=True)
    bow = 17.5
    p.add([(bow - 1.6, -0.55, -0.55), (bow - 1.6, 0.55, -0.55), (bow - 1.6, 0.4, 0.55), (bow - 1.6, -0.4, 0.55), (bow + 2.3, 0, 0.05)], [(0, 4, 3), (4, 1, 2), (3, 4, 2), (0, 1, 4)], lit(BRONZE, 0.12))
    curve(p, [(bow - 0.7, 0, 0.6), (bow + 0.1, 0, 2.6), (bow - 0.5, 0, 4.2), (bow - 1.5, 0, 4.6)], [0.30, 0.24, 0.18, 0.06], stripe)
    for side in (-1, 1):  # los ojos de la proa
        y = lambda x: side * (np.interp(x, [q[0] for q in rim], [q[1] for q in rim]) + 0.09)  # noqa: B023, E731
        for size, color, off in ((0.62, WHITE, 0.0), (0.26, TAR, 0.05)):
            p.add([(14.2 - size, y(14.2 - size) + side * off, 1.35), (14.2, y(14.2) + side * off, 1.35 - size * 0.62), (14.2 + size, y(14.2 + size) + side * off, 1.35), (14.2, y(14.2) + side * off, 1.35 + size * 0.62)], [(0, 1, 2, 3)], color)
        # Bancada que vuela sobre el agua.
        x0 = max(-12.4, s0 * 17.0)
        p.box(((x0 + 12.0) / 2, side * 2.36, 1.45), (12.0 - x0, 0.8, 0.85), 0, 1.0, tone(PLANK, 1.1), bottom=True)
    return rim


def stern(p, stripe):
    """Abanico curvo de la popa."""
    for k, y in enumerate((-0.35, 0.0, 0.35)):
        curve(p, [(-16.4, y * 0.5, 2.4), (-17.7, y, 4.2), (-17.2, y * 1.6, 6.0), (-15.6, y * 2.2, 6.7 - 0.2 * k)], [0.22, 0.18, 0.13, 0.05], stripe, 3)
    p.box((-14.2, 0, 2.4), (3.0, 2.6, 1.5), 0, 0.92, stripe)


def trireme(oars=True, sail=None, stripe=RED, crew=8):
    p = Part()
    warship(p, stripe=stripe)
    stern(p, stripe)
    if oars:
        for side in (-1, 1):
            for row, (y0, z0, reach) in enumerate(((2.5, 1.9, 6.4), (2.3, 1.25, 5.9), (2.0, 0.72, 5.4))):
                for k in range(13):
                    x = -11.6 + 1.78 * k + 0.45 * row
                    a, b = (x, side * y0, z0), (x - 1.1, side * reach, -0.18)
                    p.add([(a[0] - 0.05, a[1], a[2]), (a[0] + 0.05, a[1], a[2]), (b[0] + 0.12, b[1], b[2]), (b[0] - 0.12, b[1], b[2])], [(0, 1, 2, 3)], tone(DECK, 1.08 - 0.1 * row))
    if sail is not None:
        curve(p, [(1.0, 0, 2.2), (1.0, 0, 14.6)], [0.20, 0.11], PLANK)
        square_sail(p, 1.2, 4.4, 13.6, 5.0, sail)
    else:
        curve(p, [(-9.0, 0.4, 3.0), (9.0, 0.4, 3.5)], [0.16, 0.16], PLANK, 3)
    for k in range(crew):
        peg(p, -13.0 + 25.0 * k / max(1, crew - 1), 0.9 * (-1) ** k, 2.25, k + (stripe is RED))
    return p


def moored():
    """Amarrado: remos dentro, palo bajado, toldo a rayas y escudos en la borda."""
    p = trireme(False, None, BLUE, 3)
    for k in range(6):
        x = -10.6 + 2.6 * k
        p.add([(x, -1.9, 4.0), (x + 2.6, -1.9, 4.0), (x + 2.6, 0, 4.6), (x, 0, 4.6)], [(0, 1, 2, 3)], CREAM if k % 2 else RED)
        p.add([(x, 0, 4.6), (x + 2.6, 0, 4.6), (x + 2.6, 1.9, 4.0), (x, 1.9, 4.0)], [(0, 1, 2, 3)], CREAM if k % 2 else RED)
    for side in (-1, 1):
        for k in range(7):
            x = -9.6 + 3.1 * k
            p.add([(x - 0.42, side * 2.79, 2.0), (x, side * 2.79, 1.55), (x + 0.42, side * 2.79, 2.0), (x, side * 2.79, 2.45)], [(0, 1, 2, 3)], lit(BRONZE, 0.1) if k % 2 else WHITE)
    return p


def prow(stripe=RED):
    """Proa de un trirreme dentro de su cochera: solo se ve la parte de delante."""
    p = Part()
    warship(p, -0.05, 6, stripe)
    return p


def square_sail(p, x, low, high, half, colors, columns=6, rows=3):
    """Vela cuadrada hinchada, a franjas."""
    g = [[(x + 0.24 * (high - low) * sin(pi * min(0.12 + v * 0.80, 1)) * cos(u * pi / 2.3), u * half * (1 - 0.10 * v), low + (high - low) * v) for u in np.linspace(-1, 1, columns + 1)] for v in np.linspace(0, 1, rows + 1)]
    p.sheet(g, [[tone(colors[j % len(colors)], 0.92 + 0.06 * (i % 2)) for j in range(columns)] for i in range(rows)])
    curve(p, [(x, -half * 0.96, high + 0.1), (x, half * 0.96, high + 0.1)], [0.12, 0.12], PLANK, 3)


def merchant(kind=0):
    """Mercante panzudo: 26 metros por 8, con la carga en cubierta."""
    p = Part()
    band = [RED, BLUE, OCHRE][kind]
    rim = shell(p, 26.0, 3.9, 2.7, -1.7, 1.9, 8, [(1.0, 0.0, TAR), (1.03, 0.16, band), (1.0, 0.40, PLANK), (0.72, 0.78, tone(PLANK, 0.7)), (0.0, 1.0, TAR)], 2.4)
    p.sheet([[(x, -w * 0.94, z - 0.55), (x, w * 0.94, z - 0.55)] for x, w, z in rim], DECK, flip=True)
    curve(p, [(-12.6, 0, 4.0), (-13.8, 0, 6.2), (-12.9, 0, 7.4), (-11.9, 0, 6.9)], [0.34, 0.26, 0.18, 0.12], band)
    curve(p, [(12.4, 0, 4.0), (13.7, 0, 6.1)], [0.34, 0.12], band)
    p.box((-8.6, 0, 2.4), (4.4, 4.4, 2.3), 0, 0.95, tone(PLANK, 1.15))
    p.box((-8.6, 0, 4.7), (4.9, 4.9, 0.25), 0, 1.0, CREAM)
    curve(p, [(1.0, 0, 2.0), (1.0, 0, 16.4)], [0.24, 0.12], PLANK)
    if kind < 2:
        square_sail(p, 1.3, 5.0, 15.0, 6.6, [[CREAM, RED], [WHITE, WHITE, BLUE]][kind], 6, 3)
    else:  # vela recogida y más carga
        curve(p, [(1.2, -6.2, 14.6), (1.2, 0, 14.2), (1.2, 6.2, 14.6)], [0.22, 0.42, 0.22], CREAM)
    for k in range(4 + kind):
        x, y = -4.2 + 2.5 * (k % 5), (-1.3, 1.3)[k % 2]
        p.box((x, y, 2.2), (1.9, 1.9, 1.0 + 0.5 * (k % 3)), 12 * k, 0.94, [CLAY, OCHRE, CREAM, tone(PLANK, 1.2)][k % 4])
    for k in range(4):
        peg(p, (-10.8, 6.0, 8.4, -5.6)[k], (0.8, -1.0, 0.7, 2.0)[k], 2.3, k + kind * 3)
    for end in (-11.8, 11.8):
        p.add([(1.0, -0.03, 16.2), (1.0, 0.03, 16.2), (end, 0.03, 4.3), (end, -0.03, 4.3)], [(0, 1, 2, 3)], ROPE)
    return p


def rowing(kind=0):
    """Barca de trabajo: dos personas, remos o una vela pequeña."""
    p = Part()
    rim = shell(p, 8.6, 1.25, 0.75, -0.5, 0.75, 6, [(1.0, 0.0, TAR), (1.02, 0.42, [RED, OCHRE, BLUE][kind]), (0.0, 1.0, PLANK)], 2.4)
    p.sheet([[(x, -w * 0.9, 0.28), (x, w * 0.9, 0.28)] for x, w, z in rim], tone(DECK, 0.8), flip=True)
    speck(p, -1.6, 0, 0.2, kind, 1.45)
    speck(p, 1.4, 0.1, 0.25, kind + 2)
    if kind == 1:
        curve(p, [(0.8, 0, 0.3), (0.8, 0, 6.4)], [0.09, 0.05], PLANK, 3)
        square_sail(p, 0.95, 1.7, 5.9, 2.2, [OCHRE, CREAM], 3, 2)
    else:
        for side in (-1, 1):
            p.add([(-1.0, side * 0.9, 0.95), (-0.9, side * 0.9, 0.95), (-1.6, side * 3.2, -0.12), (-1.9, side * 3.2, -0.12)], [(0, 1, 2, 3)], DECK)
        p.box((-3.0, 0, 0.3), (1.2, 1.2, 0.7), 20, 0.9, CLAY if kind else CREAM)
    return p


# --- Muelles ---------------------------------------------------------------------------------------------
def jetty():
    """Pantalán de madera de 34 metros, con la rampa que sube al muelle por -x."""
    p = Part()
    p.box((17, 0, 1.25), (34, 4.4, 0.35), 0, 1.0, DECK, bottom=True)
    for k in range(6):
        for side in (-1, 1):
            curve(p, [(2.5 + 6.0 * k, side * 1.9, -3.0), (2.5 + 6.0 * k, side * 1.9, 2.5)], [0.22, 0.2], tone(PLANK, 0.72), 3)
    p.add([(-0.4, -2.2, 6.6), (-0.4, 2.2, 6.6), (11.5, 2.2, 1.6), (11.5, -2.2, 1.6)], [(0, 3, 2, 1)], tone(DECK, 0.92))
    for side in (-1, 1):
        p.add([(-0.4, side * 2.2, 6.6), (-0.4, side * 2.2, 1.4), (11.5, side * 2.2, 1.6)], [(0, 1, 2)], tone(PLANK, 0.8))
    return p


def jar(p, x, y, s=1.0, color=CLAY):
    t = np.arange(5) / 5 * 2 * pi
    ring = lambda r, z: np.c_[x + r * s * np.cos(t), y + r * s * np.sin(t), np.full(5, z * s)]  # noqa: E731
    p.sheet([ring(0.10, 0.0), ring(0.30, 0.5), ring(0.12, 1.0)], color, closed=True)


def goods(kind=0):
    """Montón de carga: ánforas, fardos, maderos o lingotes."""
    p = Part()
    rng = np.random.default_rng(40 + kind)
    if kind == 0:
        for k in range(9):
            jar(p, 0.75 * (k % 3) - 0.8, 0.75 * (k // 3) - 0.8, rng.uniform(1.0, 1.25), tone(CLAY, rng.uniform(0.8, 1.15)))
        p.box((2.3, 0, 0), (1.5, 1.7, 1.1), 14, 0.96, tone(PLANK, 1.2))
    elif kind == 1:
        for k in range(7):
            x, y, z = (k % 3) * 1.45 - 1.4, (k // 3) * 1.3 - 1.0, 0 if k < 6 else 0.95
            p.box((x, y, z), (1.3, 1.1, 0.95), rng.uniform(-8, 8), 0.9, [CREAM, OCHRE, RED, tone(PLANK, 1.2)][rng.integers(4)])
    elif kind == 2:
        for k in range(8):
            p.box((0, -1.4 + 0.5 * (k % 5) + 0.25 * (k // 5), 0.42 * (k // 5)), (6.0, 0.42, 0.42), 0, 1.0, tone(PLANK, rng.uniform(0.85, 1.3)))
    else:
        for k in range(10):
            p.box((0.9 * (k % 4) - 1.2, 0.7 * ((k // 4) % 2) - 0.3, 0.3 * (k // 8)), (0.8, 0.55, 0.28), 0, 0.8, lit([BRONZE, GOLD][k % 5 == 0], 0.1))
        p.box((2.2, 0.2, 0), (1.3, 2.2, 0.8), 5, 1.0, tone(PLANK, 0.9))
    return p


def crane():
    """Grúa de madera con una carga colgando sobre el agua (hacia +x)."""
    p = Part()
    p.box((0, 0, 0), (3.6, 3.6, 0.7), 0, 1.0, tone(PLANK, 0.8))
    for y in (-1.3, 1.3):
        curve(p, [(-1.4, y, 0.6), (0.4, 0, 9.2)], [0.2, 0.15], PLANK, 3)
    curve(p, [(1.6, 0, 0.6), (0.4, 0, 9.2)], [0.2, 0.15], PLANK, 3)
    curve(p, [(-3.6, 0, 6.6), (7.4, 0, 11.4)], [0.2, 0.13], tone(PLANK, 1.15), 4)
    p.add([(7.3, -0.04, 11.3), (7.3, 0.04, 11.3), (7.3, 0.04, 5.0), (7.3, -0.04, 5.0)], [(0, 1, 2, 3)], ROPE)
    p.box((7.3, 0, 3.6), (1.6, 1.6, 1.4), 20, 0.95, OCHRE)
    return p


def stall(kind=0):
    """Puesto con toldo de color y mercancía delante."""
    p = Part()
    c = [RED, OCHRE, BLUE, CREAM][kind]
    for x in (-2.2, 2.2):
        for y in (-1.6, 1.6):
            curve(p, [(x, y, 0), (x, y, 2.4 if y < 0 else 3.1)], [0.07, 0.06], PLANK, 3)
    for k in range(4):
        x = -2.6 + 1.3 * k
        p.add([(x, -2.2, 2.25), (x + 1.3, -2.2, 2.25), (x + 1.3, 1.9, 3.2), (x, 1.9, 3.2)], [(0, 1, 2, 3)], c if k % 2 else CREAM)
    p.box((0, -1.2, 0), (4.4, 1.1, 0.95), 0, 1.0, tone(PLANK, 1.1))
    rng = np.random.default_rng(kind)
    for k in range(5):
        p.box((-1.7 + 0.85 * k, -1.2, 0.95), (0.6, 0.7, 0.35), 0, 0.7, [RED, OCHRE, GREEN, CREAM, CLAY][rng.integers(5)])
    peg(p, 0.6, 0.2, 0, kind + 1)
    return p


def gathering(count, spread, seed):
    """Corro de gente que habla en un muelle, para verlo de cerca: cada cual mira al centro."""
    p, rng, done = Part(), np.random.default_rng(seed), []
    while len(done) < count:
        x, y = rng.normal(0, spread, 2)
        if all((x - a) ** 2 + (y - b) ** 2 > 0.8 for a, b in done):
            done.append((x, y))
            folk(p, x, y, 0, np.arctan2(-y, -x) + rng.normal(0, 0.5), int(rng.integers(40)), rng.uniform(1.55, 1.8))
    return p


def crowd_of(count, spread, seed):
    """Corro de gente vista de lejos."""
    p, rng, done = Part(), np.random.default_rng(seed), []
    while len(done) < count:
        x, y = rng.normal(0, spread, 2)
        if all((x - a) ** 2 + (y - b) ** 2 > 0.64 for a, b in done):
            done.append((x, y))
            (peg if len(done) % 2 else speck)(p, x, y, 0, int(rng.integers(40)), rng.uniform(1.55, 1.8))
    return p


def register():
    life.add("trireme-remo", lambda: trireme(True, None, RED), 5.5, {"FLOAT": "", "ROW": "2.75"})
    life.add("trireme-vela", lambda: trireme(True, [CREAM, CREAM, RED], RED), 16.0, {"FLOAT": "", "ROW": "2.75"})
    life.add("trireme-quieto", moored, 6.0)
    life.add("casco-proa-a", lambda: prow(RED), 3.4)
    life.add("casco-proa-b", lambda: prow(BLUE), 3.4)
    for k, name in enumerate("abc"):
        life.add(f"ship-mercante-{name}", lambda k=k: merchant(k), 17.0)
        life.add(f"boat-menuda-{name}", lambda k=k: rowing(k), 3.0 if k != 1 else 7.0)
        life.add(f"gentio-{name}", lambda k=k: crowd_of(13, 2.6, 60 + k), 2.2)
        life.add(f"corro-{name}", lambda k=k: gathering(9, 1.9, 90 + k), 2.2)
    life.add("pantalan", jetty, 7.4)
    for k, name in enumerate("abcd"):
        life.add(f"fardos-{name}", lambda k=k: goods(k), 2.0)
        life.add(f"puesto-{name}", lambda k=k: stall(k), 3.8)
    life.add("grua", crane, 12.0)
