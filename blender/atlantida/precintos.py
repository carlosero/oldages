"""Los solares de los anillos y las manzanas de fuera, como modelos que se repiten.

Cada solar mide 100 × 140 metros, con la entrada hacia -y, igual que su piso en `solares.py`. Las manzanas miden lo
que dice `trazado.BLOCKS`. Al colocarlos se estiran un poco, así que no hay dos iguales.
"""

from math import cos, pi, radians, sin

import numpy as np

from comun import life
from comun.shapes import Part, srgb
from piezas import BLACK_ROCK, GOLD, RED_ROCK, WHITE_ROCK, column, crown, gable, leafy, lit, spire, tone
from trazado import BLOCKS

LEAF = [srgb(96, 116, 58), srgb(82, 104, 50), srgb(118, 126, 66), srgb(74, 94, 48)]
OLIVE, CYPRESS, HEDGE = srgb(132, 138, 98), srgb(58, 78, 46), srgb(66, 88, 42)
LIME, OCHRE, ROSE, STONE = srgb(238, 230, 212), srgb(218, 186, 138), srgb(206, 150, 120), srgb(202, 192, 172)
ROOFS = [srgb(178, 92, 60), srgb(162, 80, 54), srgb(190, 108, 72), srgb(148, 74, 52), srgb(172, 100, 72)]
TERRACE, SHADOW, WOOD = srgb(214, 198, 168), srgb(54, 46, 42), srgb(122, 86, 58)
CLOTH = [srgb(196, 60, 46), srgb(232, 222, 198), srgb(52, 92, 140), srgb(222, 164, 62), srgb(64, 122, 104)]
PALE = tuple(0.94 * np.array(WHITE_ROCK))
GILT = lit(GOLD, 0.30)


def side_quad(p, x, y, z, wide, high, face, color, off=0.16):
    """Un vano pintado en una pared: `face` es hacia dónde mira (0: -y, 1: +x, 2: +y, 3: -x)."""
    n = [(0, -1), (1, 0), (0, 1), (-1, 0)][face]
    t = (-n[1], n[0])
    x, y = x + n[0] * off, y + n[1] * off
    q = [(x - t[0] * wide / 2, y - t[1] * wide / 2, z), (x + t[0] * wide / 2, y + t[1] * wide / 2, z)]
    p.add([*q, (*q[1][:2], z + high), (*q[0][:2], z + high)], [(0, 1, 2, 3)], color)


def row(p, a, b, count, r, high, z=0.0, color=PALE, capital=None, ends=True, sides=4):
    """Fila de columnas entre dos puntos."""
    t = np.linspace(0, 1, count) if ends else (np.arange(count) + 0.5) / count
    for k in t:
        column(p, (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, z), r, high, color, sides, capital is not None, False, 0.86, capital)


def portico(p, at, size, high, roof, turn=0, back=True, columns=8, tint=LIME):
    """Galería: muro detrás, columnas delante (hacia -y antes de girar) y tejado."""
    l, d = size
    c, s = cos(radians(turn)), sin(radians(turn))
    out = lambda x, y: (at[0] + x * c - y * s, at[1] + x * s + y * c)  # noqa: E731
    if back:
        x, y = out(0, d / 2 - 0.5)
        p.box((x, y, at[2]), (l, 1.0, high), turn, 1, tint)
    row(p, out(-l / 2 + 1, -d / 2 + 0.8), out(l / 2 - 1, -d / 2 + 0.8), columns, 0.55, high, at[2])
    gable(p, (at[0], at[1], at[2] + high), (l, d), d * 0.24, turn, roof, tint)


def statue(p, at, high, color=GILT):
    """Figura de lejos: pedestal, manto y cabeza."""
    x, y, z = at
    p.box(at, (high * 0.42, high * 0.42, high * 0.32), 0, 0.9, BLACK_ROCK)
    p.lathe([(high * 0.13, high * 0.32), (high * 0.10, high * 0.62), (high * 0.14, high * 0.82), (high * 0.05, high * 0.88), (high * 0.06, high * 0.97), (0.0, high)], at, 5, color)


# --- Solares ---------------------------------------------------------------------------------------------
def arbol(p, at, high, r, color, seed=0):
    return leafy(p, at, high, r, color, seed, 5, 6)


def awning(p, x, y, half, deep, low, high, color):
    """Toldo en cuesta, con sus cuatro postes. Cada poste es una tira en diagonal, que se ve por los cuatro lados."""
    p.add([(x - half, y - deep, low), (x + half, y - deep, low), (x + half, y + deep, high), (x - half, y + deep, high)], [(0, 1, 2, 3)], color)
    for side in (-1, 1):
        for q, top in ((y - deep, low), (y + deep, high)):
            a, d = x + side * half * 0.96, 0.07
            p.add([(a - d, q - d, 0), (a + d, q + d, 0), (a + d, q + d, top), (a - d, q - d, top)], [(0, 1, 2, 3)], WOOD)


def hedge(p, x0, y0, x1, y1, wide=2.4, high=1.7, color=HEDGE):
    """Seto recortado en marco: la cara de fuera, la de arriba y la de dentro."""
    loop = lambda d, z: [(x0 + d, y0 + d, z), (x1 - d, y0 + d, z), (x1 - d, y1 - d, z), (x0 + d, y1 - d, z)]  # noqa: E731
    p.sheet([loop(0, 0), loop(0.1, high), loop(wide - 0.1, high), loop(wide, 0)], [[tone(color, 0.86)] * 4, [tone(color, 1.12)] * 4, [tone(color, 0.8)] * 4], closed=True)


def templo(kind=0):
    p = Part()
    roof = [ROOFS[0], srgb(94, 128, 112), srgb(196, 150, 70)][kind]
    body, trim = [(PALE, RED_ROCK), (srgb(208, 110, 84), PALE), (PALE, BLACK_ROCK)][kind]
    for x in (-49, 49):
        p.box((x, 1, 0), (1.4, 136, 3.4), 0, 1, PALE)
    p.box((0, 69, 0), (99, 1.4, 3.4), 0, 1, PALE)
    for x in (-29, 29):
        p.box((x, -67, 0), (40, 1.4, 3.4), 0, 1, PALE)
    for x in (-8, 8):  # entrada
        p.box((x, -67, 0), (5, 7, 11), 0, 0.92, body)
    p.box((0, -67, 8.4), (13, 4.4, 2.2), 0, 1, GILT, bottom=True)
    for k in range(3):
        p.box((0, 17, k * 1.1), (44 - 4 * k, 66 - 4 * k, 1.1), 0, 1, tone(PALE, 1 - 0.05 * k))
    z, h = 3.3, 12.5
    for x in (-15, 15):
        row(p, (x, -12), (x, 46), 10, 1.05, h, z, PALE, GILT if kind == 2 else trim)
    for y in (-12, 46):
        row(p, (-15, y), (15, y), 4, 1.05, h, z, PALE, trim, ends=False)
    p.box((0, 18, z), (20, 44, h), 0, 1, body)
    side_quad(p, 0, -4, z, 7, 10, 0, SHADOW)
    p.box((0, 17, z + h), (34, 62, 2.0), 0, 1, trim, bottom=True)
    gable(p, (0, 17, z + h + 2.0), (62, 34), 7.4, 90, roof, body)
    for y in (-15, 49):
        for x, up in ((-17, 0), (0, 7.4), (17, 0)):
            p.box((x, y, z + h + 1.6 + up), (1.4, 1.4, 3.2), 0, 0.3, GILT)
    p.box((0, -36, 0), (9, 5, 2.2), 0, 0.92, BLACK_ROCK)
    for x in (-43.5, 43.5):
        for k in range(6):
            spire(p, (x, -52 + 21 * k, 0), 13 + (k * 5) % 4, 2.3, CYPRESS, k, 4)
    for x in (-24, -8, 8, 24):
        spire(p, (x, 63, 0), 14, 2.4, CYPRESS, int(x) + 40)
    return p


def tolos():
    p = Part()
    n = 16
    for k in range(3):
        p.lathe([(24 - 2 * k, 1.1 * k), (24 - 2 * k, 1.1 * (k + 1))], (0, 0, 0), n, tone(PALE, 1 - 0.05 * k))
    z, h = 3.3, 11.0
    for k in range(14):
        a = 2 * pi * k / 14
        column(p, (16.5 * cos(a), 16.5 * sin(a), z), 1.0, h, PALE, 4, True, False, 0.86, GILT)
    p.lathe([(10.5, 0), (10.5, h)], (0, 0, z), 12, RED_ROCK)
    side_quad(p, 0, -10.6, z, 5, 8.5, 0, SHADOW)
    t = np.arange(n) / n * 2 * pi
    ring = lambda r, zz: np.c_[r * np.cos(t), r * np.sin(t), np.full(n, zz)]  # noqa: E731
    top = z + h
    p.sheet([ring(10, top), ring(18.4, top), ring(18.6, top + 2.2), ring(17.6, top + 2.4), ring(13.0, top + 7.2), ring(6.2, top + 10.4), ring(0.8, top + 11.6)],
            [[PALE] * n, [BLACK_ROCK] * n, [PALE] * n] + [[tone(srgb(206, 150, 66), 1.05 if j % 2 else 0.86) for j in range(n)]] * 3, closed=True)
    p.box((0, 0, top + 11.2), (1.3, 1.3, 5.0), 0, 0.15, lit(GOLD, 0.5))
    for k in range(4):
        for j in range(4):
            a = pi / 2 * k + pi / 4 + (j - 1.5) * 0.27
            r = 36.0
            p.box((r * cos(a), r * sin(a), 0), (8.8, 3.0, 2.0), 90 + 180 / pi * a, 0.92, HEDGE)
    for x, y in ((-34, -54), (34, -54), (-34, 54), (34, 54)):
        for j in range(2):
            arbol(p, (x + 5 * cos(2.6 * j + x), y + 5 * sin(2.6 * j + x), 0), 11 + 2 * j, 4.4, LEAF[j], int(x) + j)
    return p


def jardin():
    p = Part()
    for sx in (-1, 1):
        for y0, y1 in ((-66, -24), (-18, 18), (24, 52)):
            x0, x1 = sorted((sx * 7.5, sx * 47))
            hedge(p, x0, y0, x1, y1)
            arbol(p, ((x0 + x1) / 2, (y0 + y1) / 2, 0), 9.5, 4.4, LEAF[(int(y0) + sx) % 4], int(y0) + sx)
            for k, (x, y) in enumerate(((x0 + 7, y0 + 7), (x1 - 7, y1 - 7), (x1 - 7, y0 + 7), (x0 + 7, y1 - 7))):
                if k < 2 or y1 - y0 > 40:
                    spire(p, (x, y, 0), 9 + k, 1.7, CYPRESS, k + int(y0))
    p.lathe([(12.4, 0), (12.4, 0.9), (11.2, 0.9), (11.2, 0.2)], (0, 0, 0), 12, PALE)
    p.lathe([(3.0, 0), (2.4, 2.2), (4.2, 3.4), (0.7, 3.6), (0.6, 6.0), (1.9, 6.8)], (0, 0, 0), 6, PALE)
    portico(p, (0, 62, 0), (84, 10), 7.0, ROOFS[1], 0, True, 10)
    return p


def huerto():
    p = Part()
    for i, x in enumerate(np.arange(-38.5, 40, 11.0)):
        for j, y in enumerate(np.arange(-61, 62, 17.4)):
            if abs(y) < 5 or (i * 7 + j * 3) % 13 == 0:
                continue
            h = 5.4 + (i * j) % 3 * 0.7
            leafy(p, (x, y, 0), h, 3.1, OLIVE if i % 3 else LEAF[2], 11 * i + j, 4, 3, 0.18, srgb(112, 98, 80), 0.05)
    p.box((-38, -2, 0), (12, 8, 5), 0, 1, OCHRE)
    gable(p, (-38, -2, 5), (12, 8), 2.4, 0, ROOFS[2], OCHRE)
    return p


def gimnasio():
    p = Part()
    for x, y, l, turn, n in ((0, -29, 76, 180, 12), (0, 37, 76, 0, 12), (-33, 4, 57, 90, 9), (33, 4, 57, -90, 9)):
        portico(p, (x, y, 0), (l, 10.5), 7.6, ROOFS[(n + turn) % 5], turn, True, n)
    p.box((0, -36, 0), (15, 5, 11.5), 0, 0.96, PALE)
    gable(p, (0, -36, 11.5), (15, 5), 2.6, 0, ROOFS[1], PALE)
    side_quad(p, 0, -38.5, 0, 5.5, 8.5, 0, SHADOW)
    for x, y in ((-20, -16), (20, -16), (-20, 24), (20, 24)):
        statue(p, (x, y, 0), 5.0)
    for k in range(6):
        arbol(p, (-44 if k % 2 else 44, -62 + 19 * (k // 2), 0), 11, 4.4, LEAF[k % 4], k)
    return p


def caballos():
    p = Part()
    n = 20
    for r in (1.0, 0.72):
        t = np.arange(n + 1) / n * 2 * pi
        rail = lambda z: np.c_[42 * r * np.cos(t), 8 + 51 * r * np.sin(t), np.full(n + 1, z)]  # noqa: E731, B023
        p.sheet([rail(0.8), rail(1.25)], WOOD)
        p.sheet([rail(1.75), rail(2.2)], tone(WOOD, 1.15))
        for k in range(0, n, 2):
            x, y, _ = rail(0)[k]
            p.box((x, y, 0), (0.6, 0.6, 2.5), 0, 1, tone(WOOD, 0.8))
    for x in (-26, 26):
        p.box((x, -60, 0), (42, 12, 5.6), 0, 1, LIME)
        gable(p, (x, -60, 5.6), (42, 12), 3.2, 0, ROOFS[0], LIME)
        for k in range(6):
            side_quad(p, x - 17 + 6.8 * k, -54, 0.4, 3.6, 3.6, 2, SHADOW)
    for k in range(5):
        arbol(p, (-10 + 6 * k, 2 + 9 * (k % 3), 0), 10.5, 4.6, LEAF[(k + 2) % 4], k + 9)
    for x, y in ((-46, 64), (46, 64), (-46, -40), (46, -40)):
        arbol(p, (x, y, 0), 13, 5.0, LEAF[1], int(x + y))
    return p


def long_house(p, at, size, high, turn, roof, wall, doors=9, shields=True):
    l, d = size
    p.box(at, (l, d, high), turn, 1, wall)
    gable(p, (at[0], at[1], at[2] + high), (l, d), d * 0.27, turn, roof, wall)
    if turn % 180 == 0:
        for k in range(doors):
            x = at[0] - l / 2 + l * (k + 0.5) / doors
            for face, y in ((0, at[1] - d / 2), (2, at[1] + d / 2)):
                side_quad(p, x, y, at[2], 2.4, 3.6, face, SHADOW)
                if shields:
                    side_quad(p, x + l / doors / 2, y, at[2] + 3.0, 1.9, 1.9, face, CLOTH[k % 2 * 3] if k % 2 else GILT)


def cuartel():
    p = Part()
    for k, y in enumerate((-42, 8, 52)):
        long_house(p, (0, y, 0), (88, 15), 6.4, 0, ROOFS[k], LIME)
    p.box((0, 30, 0), (9, 5, 1.6), 0, 0.94, BLACK_ROCK)
    for x in (-40, 40):
        for y in (-17, 30):
            p.box((x, y, 0), (0.5, 0.5, 11), 0, 0.7, WOOD)
            p.add([(x, y, 6.2), (x + 4.4, y + 0.4, 6.4), (x + 4.4, y + 0.4, 10.2), (x, y, 10.6)], [(0, 1, 2, 3)], CLOTH[0])
    for x in (-9, 9):
        p.box((x, -65, 0), (6, 6, 11), 0, 0.93, RED_ROCK)
        p.box((x, -65, 11), (6.8, 6.8, 1.4), 0, 1, PALE, bottom=True)
    p.box((0, -65, 7.6), (12, 3.4, 2), 0, 1, PALE, bottom=True)
    for x in (-31, 31):
        p.box((x, -65, 0), (38, 1.3, 4), 0, 1, LIME)
    return p


def cuartel_patio():
    p = Part()
    long_house(p, (0, -56, 0), (76, 13), 7.0, 0, ROOFS[3], LIME, 7)
    long_house(p, (0, 53, 0), (76, 15), 9.5, 0, ROOFS[0], LIME, 7)
    for x in (-39, 39):
        p.box((x, -2, 0), (13, 95, 7.0), 0, 1, OCHRE)
        gable(p, (x, -2, 7.0), (95, 13), 3.4, 90, ROOFS[2], OCHRE)
        for k in range(8):
            side_quad(p, x - 6.5 * np.sign(x), -42 + 11.4 * k, 0, 2.6, 4, 1 if x < 0 else 3, SHADOW)
    for x in (-42, 42):
        for y in (-59, 57):
            p.box((x, y, 0), (13, 13, 15), 0, 0.94, PALE)
            p.box((x, y, 15), (13.4, 13.4, 1.5), 0, 1, RED_ROCK, bottom=True)
            p.box((x, y, 16.5), (9, 9, 5), 0, 0.15, ROOFS[1])
    statue(p, (0, -2, 0), 8.0)
    return p


def villa(p, x, y, seed):
    rng = np.random.default_rng(abs(int(seed)))
    wall, roof = [LIME, OCHRE, ROSE, PALE][seed % 4], ROOFS[seed % 5]
    h = rng.uniform(5.5, 7.5)
    turn = 0 if seed % 2 else 90
    p.box((x, y + 10, 0), (30, 9, h), 0, 1, wall)
    gable(p, (x, y + 10, h), (30, 9), 2.6, 0, roof, wall)
    sx = 1 if seed % 3 else -1
    p.box((x + 11 * sx, y - 4, 0), (8, 20, h - 1.5), 0, 1, wall)
    p.box((x + 11 * sx, y - 4, h - 1.5), (8.5, 20.5, 0.7), 0, 1, TERRACE)
    row(p, (x - 12, y + 3.5), (x + 6, y + 3.5), 5, 0.4, h - 2, 0, PALE)
    p.box((x - 3, y + 4.2, h - 2), (22, 2.6, 0.6), 0, 1, roof, bottom=True)
    for k in range(3):
        side_quad(p, x - 10 + 9 * k, y + 5.5, 0.2, 2.0, 3.4, 0, SHADOW)
    p.box((x, y - 17, 0), (38, 0.9, 2.2), 0, 1, wall)
    arbol(p, (x - 15 * sx, y - 11, 0), 8.5, 3.6, LEAF[seed % 4], seed)
    if turn:
        spire(p, (x + 17 * sx, y + 16, 0), 12, 1.9, CYPRESS, seed)


def casonas():
    p = Part()
    for k, (x, y) in enumerate(((-27, -44), (25, -44), (-27, 2), (25, 2), (-27, 46), (25, 46))):
        villa(p, x, y, k * 3 + 1)
    return p


def plaza():
    p = Part()
    portico(p, (0, 61, 0), (86, 14), 9.5, ROOFS[1], 0, True, 13)
    portico(p, (-43, 2, 0), (98, 11), 8.0, ROOFS[0], 90, True, 13, ROSE)
    portico(p, (43, 2, 0), (98, 11), 8.0, ROOFS[2], -90, True, 13, OCHRE)
    p.lathe([(11, 0), (11, 0.8), (9.8, 0.8), (9.8, 0.2)], (0, 4, 0), 12, PALE)
    p.box((0, 4, 0), (5, 5, 4), 0, 0.9, BLACK_ROCK)
    column(p, (0, 4, 4), 1.7, 20, RED_ROCK, 8, True, True, 0.86, GILT)
    p.lathe([(0.9, 24), (0.7, 26.2), (1.1, 27.6), (0.3, 28.2), (0.5, 29.0), (0, 29.6)], (0, 4, 0), 6, lit(GOLD, 0.5))
    rng = np.random.default_rng(3)
    for k in range(14):
        x, y = (-22 + 11 * (k % 5), (-42 if k < 5 else -30 if k < 10 else 34))
        c = CLOTH[rng.integers(5)]
        awning(p, x, y, 2.4, 1.8, 2.3, 3.2, c)
        p.box((x, y, 0), (3.6, 2.2, 1.0), 0, 1, WOOD)
    return p


def estanque():
    p = Part()
    p.lathe([(12, -0.5), (12, 1.2), (10.5, 1.2)], (0, 6, 0), 12, PALE)
    p.box((0, 6, 1.2), (12, 12, 0.6), 0, 1, RED_ROCK)
    for x in (-4.6, 4.6):
        for y in (1.4, 10.6):
            column(p, (x, y, 1.8), 0.6, 7.5, PALE, 4, True, False, 0.86, GILT)
    p.box((0, 6, 9.3), (12.4, 12.4, 1.1), 0, 1, PALE, bottom=True)
    p.box((0, 6, 10.4), (12, 12, 5.0), 0, 0.12, srgb(206, 150, 66))
    p.box((0, -28, 0.4), (5, 56, 0.8), 0, 1, PALE)
    for k in range(15):
        a = 2 * pi * (k + 0.5) / 15
        x, y = 47 * cos(a), 64 * sin(a)
        if abs(x) < 8:
            continue
        arbol(p, (x, y, 0), 11 + k % 4, 4.8, LEAF[k % 4], k) if k % 3 else spire(p, (x, y, 0), 14, 2.2, CYPRESS, k)
    return p


def bosquete():
    p = Part()
    rng = np.random.default_rng(8)
    done = []
    while len(done) < 20:
        x, y = rng.uniform(-45, 45), rng.uniform(-65, 65)
        if np.hypot(x - 4, y - 2) < 14 or abs(x + 2) < 8 or any(np.hypot(x - a, y - b) < 10.5 for a, b in done):
            continue
        done.append((x, y))
        arbol(p, (x, y, 0), rng.uniform(12, 19), rng.uniform(5.0, 7.6), LEAF[rng.integers(4)], len(done))
    p.box((4, 2, 0), (11, 11, 1), 0, 1, PALE)
    for x in (0, 8):
        for y in (-2, 6):
            column(p, (x, y, 1), 0.6, 6.5, PALE, 4, True, False)
    p.box((4, 2, 7.5), (11, 11, 3.6), 0, 0.1, ROOFS[1], bottom=True)
    return p


# --- Sitios de la ciudad de fuera -------------------------------------------------------------------------
def mercado():
    p = Part()
    for y in (-60, 60):
        portico(p, (0, y, 0), (92, 15), 9.0, ROOFS[0 if y < 0 else 3], 180 if y < 0 else 0, True, 11, OCHRE)
    p.lathe([(10, 0), (10, 0.9), (8.6, 0.9), (8.6, 0.2)], (0, 0, 0), 10, PALE)
    statue(p, (0, 0, 0), 9.0)
    rng = np.random.default_rng(12)
    for k in range(34):
        x, y = -42 + 10.5 * (k % 9) + rng.uniform(-1, 1), (-38, -22, 24, 40)[k // 9] + rng.uniform(-2, 2)
        c = CLOTH[rng.integers(5)]
        awning(p, x, y, 3.4, 2.8, 2.6, 4.0, c)
        p.box((x, y, 0), (5, 3, 1.3), 0, 1, WOOD)
    return p


def parque():
    p = Part()
    rng = np.random.default_rng(15)
    done = []
    while len(done) < 20:
        x, y = rng.uniform(-46, 46), rng.uniform(-66, 66)
        if np.hypot(x + 20, (y - 36) / 1.2) < 21 or abs(x) < 9 and y < 10 or abs(y - 4) < 9 or any(np.hypot(x - a, y - b) < 12 for a, b in done):
            continue
        done.append((x, y))
        arbol(p, (x, y, 0), rng.uniform(11, 18), rng.uniform(5, 8.5), LEAF[rng.integers(4)], len(done) + 50)
    p.box((-20, 62, 0), (30, 8, 7), 0, 1, PALE)
    gable(p, (-20, 62, 7), (30, 8), 3, 0, ROOFS[1], PALE)
    return p


def teatro():
    p = Part()
    n = 18
    t = np.linspace(0, pi, n + 1)
    for k in range(7):
        r, z = 20 + 4.3 * k, 1.6 + 2.0 * k
        g = [np.c_[a * np.cos(t), -14 + 1.32 * a * np.sin(t), np.full(n + 1, b)] for a, b in ((r, z - 2.0), (r, z), (r + 4.3, z))]
        p.sheet(g, [[tone(PALE, 0.86 if k % 2 else 1.0)] * n, [tone(PALE, 1.0 if (j + k) % 9 else 0.8) for j in range(n)]], flip=True)
    r, z = 20 + 4.3 * 7, 13.6
    p.sheet([np.c_[r * np.cos(t), -14 + 1.32 * r * np.sin(t), np.full(n + 1, b)] for b in (0, z + 2)], [[ROSE if j % 2 else PALE for j in range(n)]], flip=True)
    p.box((0, -52, 0), (88, 14, 13), 0, 1, PALE)
    gable(p, (0, -52, 13), (88, 14), 3.4, 0, ROOFS[0], PALE)
    row(p, (-38, -43.5), (38, -43.5), 12, 0.7, 9, 0, RED_ROCK, PALE)
    p.box((0, -43.5, 9), (80, 2.4, 1.2), 0, 1, PALE, bottom=True)
    return p


# --- Manzanas ------------------------------------------------------------------------------------------------
def house(p, x0, y0, x1, y1, h, rng, face, rich=False):
    """Una casa entre medianeras. `face` es el lado de la calle. La base baja tres metros, por si el suelo va en cuesta."""
    wall = [LIME, LIME, OCHRE, STONE, ROSE, LIME][rng.integers(6)]
    wall = tone(wall, rng.uniform(0.82, 1.04))
    cx, cy, w, d = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    p.box((cx, cy, -3), (w, d, h + 3), 0, 1, wall, top=False)
    if rng.random() < 0.68:
        roof = tone(ROOFS[rng.integers(5)], rng.uniform(0.84, 1.12))
        along = 0 if face in (0, 2) else 90
        size = (w, d) if along == 0 else (d, w)
        gable(p, (cx, cy, h), size, min(size) * rng.uniform(0.2, 0.27), along, roof, wall, 0.45)
    else:  # azotea con antepecho y, a veces, un cuarto arriba
        t = tone(TERRACE, rng.uniform(0.84, 1.04))
        p.add([(x0, y0, h), (x1, y0, h), (x1, y1, h), (x0, y1, h)], [(0, 1, 2, 3)], t)
        if rng.random() < 0.6 and w > 7 and d > 6:
            p.box((x0 + w * rng.uniform(0.3, 0.7), cy, h), (w * 0.42, d * 0.55, 2.8), 0, 1, wall)
    if rich:
        n = max(1, int((w if face in (0, 2) else d) // 4.5))
        if rich == "poco":  # a media distancia basta un portal ancho y oscuro, y una ventana arriba
            q = rng.uniform(-0.28, 0.28)
            for wide, z, high, at in ((2.6, 0.1, 3.0, q), (3.6, 4.4, 1.5, -q)):
                if z + high < h:
                    x, y = (cx + at * w, y0 if face == 0 else y1) if face in (0, 2) else (x1 if face == 1 else x0, cy + at * d)
                    side_quad(p, x, y, z, wide, high, face, SHADOW)
            return
        for floor in range(int(h // 3.2)):
            for k in range(n):
                q = -0.5 + (k + 0.5) / n
                x, y = (cx + q * w, y0 if face == 0 else y1) if face in (0, 2) else (x1 if face == 1 else x0, cy + q * d)
                side_quad(p, x, y, 3.2 * floor + (0.1 if floor == 0 else 1.0), 1.5, 2.4 if floor == 0 else 1.6, face, SHADOW)


def manzana(wide, deep, seed, rich=False, coarse=False):
    """Casas pegadas alrededor de un patio, de uno a cuatro pisos. `coarse` es la de la otra punta de la ciudad."""
    rng = np.random.default_rng(abs(int(seed)))
    p = Part()
    w, d = wide / 2, deep / 2
    if deep < 20:  # dos o tres casas sueltas, sin patio
        cuts = [-w, *(np.sort(rng.uniform(-w * 0.35, w * 0.35, 1))), w]
        for a, b in zip(cuts, cuts[1:]):
            house(p, a, -d, b, d * rng.uniform(0.7, 1.0), rng.uniform(4, 9.5), rng, 0, rich)
        return p
    band = min(11.0, deep * 0.3)
    for face, (length, start) in enumerate(((wide, -w), (deep - 2 * band, -d + band), (wide, -w), (deep - 2 * band, -d + band))):
        count = max(1, round(length / (rng.uniform(25, 33) if coarse else rng.uniform(13.5, 18))))
        cuts = np.linspace(0, length, count + 1)
        cuts[1:-1] += rng.uniform(-0.2, 0.2, count - 1) * length / count
        for a, b in zip(cuts, cuts[1:]):
            if count > 3 and rng.random() < 0.07:
                continue  # un solar vacío: por ahí se ve el patio
            deepness, h = band * rng.uniform(0.8, 1.12), 3.0 * rng.choice([1.5, 2, 2, 2.5, 3, 3.5], p=[0.16, 0.24, 0.2, 0.18, 0.14, 0.08]) + rng.uniform(-0.4, 0.6)
            box = [(start + a, -d, start + b, -d + deepness), (w - deepness, start + a, w, start + b), (start + a, d - deepness, start + b, d), (-w, start + a, -w + deepness, start + b)][face]
            house(p, *box, h, rng, face, rich)
    for k in range(int((wide - 2 * band) * (deep - 2 * band) / 420)):
        crown(p, (rng.uniform(-w + band + 5, w - band - 5), rng.uniform(-1, 1) * max(0.5, d - band - 5), 0), rng.uniform(7, 11), rng.uniform(2.8, 4.2), LEAF[k % 4], seed + k)
    return p


def almacen():
    """Tres naves con las puertas al agua."""
    p = Part()
    for k in range(3):
        x = -20.5 + 20.5 * k
        wall = [OCHRE, LIME, ROSE][k]
        p.box((x, 0, -3), (20, 24, 12.5), 0, 1, wall, top=False)
        gable(p, (x, 0, 9.5), (24, 20), 5.2, 90, ROOFS[k + 1], wall, 0.6)
        side_quad(p, x, -12, 0, 7.5, 6.5, 0, SHADOW)
        side_quad(p, x, -12, 9.6, 2.6, 2.6, 0, SHADOW)
        for s in (-7, 7):
            side_quad(p, x + s, -12, 3.6, 1.8, 2.2, 0, SHADOW)
    return p


def portico_puerto():
    p = Part()
    p.box((0, 3, -3), (54, 18, 13), 0, 1, LIME, top=False)
    portico(p, (0, -8, 0), (54, 8), 6.0, ROOFS[2], 0, False, 11)
    gable(p, (0, 3, 10), (54, 18), 4.6, 0, ROOFS[0], LIME)
    for k in range(9):
        side_quad(p, -22 + 5.5 * k, -6, 0.1, 2.4, 3.6, 0, SHADOW)
        side_quad(p, -22 + 5.5 * k, -6, 7.2, 1.6, 2.0, 0, SHADOW)
    return p


LOTS = {"tolos": tolos, "jardin": jardin, "huerto": huerto, "gimnasio": gimnasio, "caballos": caballos, "cuartel": cuartel, "cuartel-patio": cuartel_patio,
        "casonas": casonas, "plaza": plaza, "estanque": estanque, "bosquete": bosquete, "mercado": mercado, "parque": parque, "teatro": teatro}


def register():
    """Da de alta los modelos. Los nombres empiezan por `solar-` o `manzana-`: la página no los mueve."""
    for name, build in LOTS.items():
        life.add(f"solar-{name}", build)
    for k in range(3):
        life.add(f"solar-templo-{k}", lambda k=k: templo(k))
    for size, (wide, deep, count) in BLOCKS.items():
        for k in range(count):
            seed = 100 * (list(BLOCKS).index(size) + 1) + k
            life.add(f"manzana-{size}-{'abc'[k]}", lambda wide=wide, deep=deep, seed=seed: manzana(wide, deep, seed, "poco"))
            life.add(f"manzana-{size}-{'abc'[k]}-cerca", lambda wide=wide, deep=deep, seed=seed: manzana(wide, deep, seed, True))
            life.add(f"manzana-{size}-{'abc'[k]}-lejos", lambda wide=wide, deep=deep, seed=seed: manzana(wide, deep, seed, False, True))
    life.add("manzana-almacen", almacen)
    life.add("manzana-portico", portico_puerto)


def place(crowd, city):
    """Coloca los solares en los anillos, y las manzanas y los sitios en la ciudad de fuera."""
    for k, q in enumerate(city["lots"]):
        put_lot(crowd, q, "guardia" if q["kind"].startswith("cuartel") or q["kind"] == "casonas" else "jardines", k)
    for k, q in enumerate(city["places"]):
        put_lot(crowd, q, "casas", k)
    for q in city["blocks"]:
        r, b = np.hypot(q["x"], q["y"]), np.degrees(np.arctan2(q["x"], q["y"])) % 360
        near = (r < 2640 and abs((b - 172 + 180) % 360 - 180) < 52 or abs(q["x"]) < 260 and q["y"] < 0) and not q["kind"].startswith(("almacen", "portico"))
        far = abs((b + 180) % 360 - 180) < 100 and q["kind"].startswith(("grande", "mediana", "chica"))
        z = float(crowd.relief.height(q["x"], q["y"]))
        crowd.put(f"manzana-{q['kind']}{'-cerca' if near else '-lejos' if far else ''}", q["x"], q["y"], q["turn"], "casas", (q["sx"], q["sy"], q["sz"]), z, q["tint"])


def put_lot(crowd, q, piece, k):
    kind = f"solar-{q['kind']}" + (f"-{k % 3}" if q["kind"] == "templo" else "")
    z = float(crowd.relief.height(q["x"], q["y"]))
    crowd.put(kind, q["x"], q["y"], q["turn"], piece, (q["wide"] / 100 * (-1 if q["flip"] else 1), q["deep"] / 140, 1.0 if q["wide"] > 80 else 0.86), z, q["tint"])
