"""Lo que da vida a la ciudad de Platón: torres y almenas, árboles, gente, animales, barcos, fuegos y humo.

Aquí están los modelos que faltan y el reparto de todas las copias. Va después de las obras: cada cosa se apoya en
lo que ya hay construido.
"""

from math import asin, cos, degrees, hypot, pi, radians, sin

import numpy as np

import acropolis as fustes
import barcos
import ciudad
import plan as P
from comun import life
from comun.shapes import Part, srgb
from piezas import BLACK_ROCK, BRONZE, GOLD, IVORY, ORICHALCUM, RED_ROCK, TIN, WHITE_ROCK, column, crown, leafy, lit, spire, sprigs, tone

LEAF = [srgb(96, 116, 58), srgb(82, 104, 50), srgb(118, 126, 66), srgb(74, 94, 48), srgb(134, 138, 74)]
CYPRESS, BARK = srgb(58, 78, 46), srgb(112, 90, 68)
SOOT = srgb(38, 34, 32)
RED, BLUE, CREAM, OCHRE, WHITE, AZURE = srgb(176, 52, 40), srgb(52, 88, 134), srgb(236, 224, 196), srgb(212, 158, 78), srgb(240, 238, 230), srgb(48, 92, 168)
SKIN = [srgb(170, 118, 84), srgb(148, 100, 70), srgb(186, 136, 100), srgb(120, 80, 56)]
HAIR = srgb(40, 30, 24)
METAL = {"bronce": BRONZE, "estano": TIN, "oricalco": ORICHALCUM}
BASE = {"bronce": P.LAND["fuera"], "estano": P.LAND["dentro"], "oricalco": P.LAND["isla"]}


# --- Torres y almenas de los muros ----------------------------------------------------------------------
def tower(name):
    """Torre del muro, forrada de chapas: bandas más claras y más oscuras, corona saliente y punta de oro."""
    p, color = Part(), lit(METAL[name], {"bronce": 0.05, "estano": 0.06, "oricalco": 0.14}[name])
    high = P.WALLS[name][1] + {"bronce": 9.0, "estano": 9.0, "oricalco": 12.0}[name]
    side = {"bronce": 13.0, "estano": 12.0, "oricalco": 12.0}[name]
    p.box((0, 0, -0.6), (side + 2.4, side + 2.4, 5.2), 0, 0.96, BLACK_ROCK)
    p.box((0, 0, 4.6), (side + 1.4, side + 1.4, 1.0), 0, 1.0, RED_ROCK)
    count = 5
    each = (high - 5.6) / count
    for k in range(count):
        a, b = 1 - 0.10 * k / count, 1 - 0.10 * (k + 1) / count
        p.box((0, 0, 5.6 + each * k), (side * a, side * a, each), 0, b / a, tone(color, [0.60, 0.84, 0.66, 0.90, 1.0][k]), top=False)
    for d in (-1, 1):  # saeteras hacia fuera y hacia dentro
        for z in (0.38, 0.80):
            p.add([(d * (side * 0.475 + 0.1), -0.7, high * z), (d * (side * 0.475 + 0.1), 0.7, high * z), (d * (side * 0.465 + 0.1), 0.7, high * z + 3.2), (d * (side * 0.465 + 0.1), -0.7, high * z + 3.2)], [(0, 1, 2, 3)], SOOT)
    for d in (-1, 1):  # escudo de oro
        t = np.arange(8) / 8 * 2 * pi
        far = d * (side * 0.485 + 0.12)
        p.add([*np.c_[np.full(8, far), 2.5 * np.cos(t), high * 0.62 + 2.5 * np.sin(t)], (far + d * 0.9, 0, high * 0.62)], [(i, (i + 1) % 8, 8) if d > 0 else ((i + 1) % 8, i, 8) for i in range(8)], lit(GOLD, 0.2))
    top = side * 0.9 + 3.0
    p.box((0, 0, high), (side * 0.9, side * 0.9, 1.6), 0, top / (side * 0.9), tone(color, 0.7), top=False)
    p.box((0, 0, high + 1.6), (top, top, 1.3), 0, 1.0, tone(color, 1.05))
    for a, b in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        p.box((a * (top / 2 - 1.3), b * (top / 2 - 1.3), high + 2.9), (2.6, 2.6, 2.8), 0, 0.72, tone(color, 1.08))
    for k in range(2):
        size = top * (0.62 - 0.22 * k)
        p.box((0, 0, high + 2.9 + 2.6 * k), (size, size, 2.6), 0, 0.84, tone(color, 0.96 - 0.1 * k))
    p.box((0, 0, high + 8.1), (1.5, 1.5, 5.2), 0, 0.1, lit(GOLD, 0.6))
    return p


ROWS = {"bronce": (6, 7.0), "estano": (5, 7.0), "oricalco": (3, 7.0)}


def merlons(name):
    """Tramo de almenas en escalón. Mira a +x."""
    p, (count, pitch) = Part(), ROWS[name]
    c = lit(METAL[name], {"bronce": 0.05, "estano": 0.06, "oricalco": 0.14}[name])
    for k in range(count):
        y = (k - (count - 1) / 2) * pitch
        p.box((0, y, 0), (1.3, 4.4, 2.7), 0, (0.8, 0.5), tone(c, 0.98 if k % 2 else 1.1))
    return p


def walls(crowd):
    for name, (r, high, pitch) in P.WALLS.items():
        count = round(2 * pi * r / pitch)
        for k in range(count):
            b = P.ROAD + 360 * (k + 0.5) / count
            if abs(radians((b - P.ROAD + 180) % 360 - 180)) * r > 38:
                crowd.put(f"torre-{name}", *P.polar(b, r), 90 - b, f"muro-{name}", 1.0, BASE[name], 1.0)
        n, pitch = ROWS[name]
        edge = r + P.WALL_WIDE / 2 - 0.65
        count = int(2 * pi * edge / (n * pitch))
        for k in range(count):
            b = P.ROAD + 360 * (k + 0.5) / count
            if abs(radians((b - P.ROAD + 180) % 360 - 180)) * r > 27.5 + n * pitch / 2:
                crowd.put(f"almena-{name}", *P.polar(b, edge), 90 - b, f"muro-{name}", (1.0, 2 * pi * edge / count / (n * pitch), 1.0), BASE[name] + high, 1.0)


# --- Columnas que se repiten ------------------------------------------------------------------------------
def silver_shaft():
    p = Part()
    fustes.shaft(p, p, (0.0, 0.0, 0.0), 2.45, 26.0)
    return p


def red_shaft():
    """Columna del palacio, de diez metros: roja y más ancha por arriba, como las cretenses."""
    p = Part()
    column(p, (0.0, 0.0, 0.0), 0.95, 10.0, RED_ROCK, 8, True, True, 1.12, WHITE_ROCK)
    return p


# --- Árboles ------------------------------------------------------------------------------------------------
def round_tree(seed):
    p = Part()
    leafy(p, (0, 0, 0), 11.0, 4.6, LEAF[seed % 5], seed, 5, 6)
    return p


def cypress(seed):
    p = Part()
    spire(p, (0, 0, 0), 14.0, 2.1, CYPRESS, seed, 5)
    return p


def giant(seed):
    """Árbol del bosque sagrado: hasta 45 metros, con tronco grueso y varias copas."""
    rng = np.random.default_rng(300 + seed)
    p, h = Part(), 38.0
    p.tube([(0, 0, -1), (0.4, 0.2, h * 0.22), (0, 0, h * 0.52)], [1.9, 1.2, 0.7], 5, BARK, caps=False)
    n = 5
    for k in range(5):
        a, far = 2 * pi * k / 4 + rng.normal(0, 0.25), (0 if k == 4 else 6.0)
        middle = np.array([far * cos(a), far * sin(a), h * (0.86 if k == 4 else rng.uniform(0.54, 0.70))])
        r, tall = rng.uniform(5.4, 7.4), rng.uniform(5.6, 7.8)
        c = np.array(LEAF[(seed + k) % 5][:3]) * rng.uniform(0.82, 1.12)
        t = np.arange(n) / n * 2 * pi + rng.uniform(0, 2)
        rings = []
        for share, dz in ((0.66, -0.74), (1.0, -0.06), (0.66, 0.62)):
            w = r * share * rng.uniform(0.78, 1.18, n)
            rings.append(np.c_[middle[0] + w * np.cos(t + 0.3 * dz), middle[1] + w * np.sin(t + 0.3 * dz), middle[2] + tall * dz + rng.uniform(-0.9, 0.9, n)])
        p.sheet(rings, [[tuple(c * s * rng.uniform(0.84, 1.12)) for _ in range(n)] for s in (0.50, 0.90)], closed=True)
        p.add([*rings[2], (*(middle[:2] + rng.normal(0, 0.8, 2)), middle[2] + tall)], [(i, (i + 1) % n, n) for i in range(n)], [tuple(c * rng.uniform(0.98, 1.24)) for _ in range(n)])
        sprigs(p, rng, middle, (r, r, tall), c, 17, 1.75)
    return p


def low_palm(seed):
    rng = np.random.default_rng(seed)
    p, h = Part(), 11.0
    p.tube([(0, 0, 0), (0.35, 0.1, h * 0.55), (0.1, 0.2, h)], [0.34, 0.24, 0.2], 4, srgb(140, 112, 80), caps=False)
    for k in range(10):
        a = 2 * pi * k / 10 + rng.normal(0, 0.12)
        c, s, far, drop = cos(a), sin(a), rng.uniform(3.4, 4.4), rng.uniform(0.6, 2.4)
        root, mid, tip = np.array([0.1, 0.2, h]), np.array([0.1 + 0.55 * far * c, 0.2 + 0.55 * far * s, h + 0.9]), np.array([0.1 + far * c, 0.2 + far * s, h - drop])
        w = np.array([-s, c, 0]) * 0.62
        green = tuple(np.array(srgb(104, 126, 58)) * rng.uniform(0.75, 1.2))
        p.add([root, mid + w, tip, mid - w], [(0, 1, 2, 3)], green)
    return p


# --- Animales ------------------------------------------------------------------------------------------------
def ring(x, w, h, z, n=6):
    t = np.arange(n) / n * 2 * pi + pi / n
    return np.c_[np.full(n, x), w * np.cos(t), z + h * np.sin(t)]


def horse(color, mane=SOOT):
    """Caballo ligero, de un metro y medio a la cruz: unos 90 triángulos."""
    p = Part()
    p.sheet([ring(-0.88, 0.13, 0.17, 1.10), ring(-0.62, 0.27, 0.30, 1.08), ring(0.0, 0.25, 0.28, 1.04), ring(0.52, 0.24, 0.31, 1.12), ring(0.78, 0.12, 0.2, 1.22)], color, closed=True)
    p.tube([(0.66, 0, 1.26), (1.02, 0, 1.78)], [0.20, 0.12], 4, color, caps=False)
    p.tube([(0.96, 0, 1.84), (1.42, 0, 1.54)], [0.13, 0.07], 4, color)
    p.add([(0.58, 0, 1.42), (0.92, 0, 1.96), (1.06, 0, 1.92), (0.82, 0, 1.44)], [(0, 1, 2, 3)], mane)
    p.add([(-0.86, 0, 1.24), (-1.12, 0.05, 0.62), (-1.10, -0.05, 0.62)], [(0, 1, 2)], mane)
    for x in (-0.62, 0.56):
        for y in (-0.15, 0.15):
            p.tube([(x, y, 1.0), (x + 0.02, y, 0.0)], [0.10, 0.055], 3, tone(color, 0.86), caps=False)
    return p


def figure(p, at, high, color, skin, hair=HAIR, arms=True, turn=0.0):
    """Figura con túnica larga en unos 40 triángulos, para jinetes, aurigas y estatuas."""
    x, y, z = at
    q, n = Part(), 6
    t = np.arange(n) / n * 2 * pi
    rg = lambda a, b, h: np.c_[a * high * np.cos(t), b * high * np.sin(t), np.full(n, h * high)]  # noqa: E731
    q.sheet([rg(0.13, 0.15, 0.0), rg(0.08, 0.10, 0.55), rg(0.075, 0.125, 0.78), rg(0.03, 0.045, 0.84)], color, closed=True)
    q.blob((0.01 * high, 0, 0.92 * high), (0.062 * high, 0.056 * high, 0.075 * high), 0, 1, skin, 2, 5)
    q.blob((-0.015 * high, 0, 0.945 * high), (0.066 * high, 0.062 * high, 0.066 * high), 0, 2, hair, 2, 5)
    if arms:
        for s in (-1, 1):
            q.tube([(0, s * 0.11 * high, 0.77 * high), (0.14 * high, s * 0.13 * high, 0.60 * high)], [0.032 * high, 0.022 * high], 3, color, caps=False)
    return p.join(q, (x, y, z), turn)


def rider(k):
    p = horse([srgb(128, 82, 52), srgb(196, 186, 170), srgb(74, 56, 46)][k])
    figure(p, (0.02, 0, 1.12), 1.15, [RED, WHITE, BLUE][k], SKIN[k])
    return p


def pair(k):
    """Dos caballos de tiro, uno al lado del otro."""
    p = Part()
    for y in (-0.62, 0.62):
        p.join(horse([srgb(206, 196, 180), srgb(112, 72, 48), srgb(70, 54, 46)][k]), (0, y, 0))
        p.box((0.32, y, 1.28), (0.16, 0.66, 0.16), 0, 1.0, lit(GOLD, 0.1))
    p.box((0.34, 0, 1.44), (0.12, 1.7, 0.10), 0, 1.0, srgb(150, 110, 70), bottom=True)
    return p


def car(k):
    """Carro ligero de dos ruedas con su auriga. Va detrás del tiro."""
    p, color = Part(), [RED, BLUE, OCHRE][k]
    t = np.linspace(-0.5 * pi, 0.5 * pi, 7)
    rim = lambda h: np.c_[0.1 + 0.62 * np.cos(t), 0.56 * np.sin(t), np.full(7, h)]  # noqa: E731
    p.sheet([rim(0.55), rim(1.25)], color)
    p.box((-0.15, 0, 0.5), (0.9, 1.1, 0.1), 0, 1.0, srgb(150, 110, 70), bottom=True)
    p.tube([(0.6, 0, 0.6), (3.1, 0, 1.25)], 0.05, 3, srgb(150, 110, 70), caps=False)
    for y in (-0.72, 0.72):
        a = np.arange(9) / 8 * 2 * pi
        hoop = lambda r, dy: np.c_[-0.1 + r * np.cos(a), np.full(9, y + dy), 0.5 + r * np.sin(a)]  # noqa: B023, E731
        p.sheet([hoop(0.38, 0), hoop(0.5, 0)], lit(BRONZE, 0.05))
        p.add([(-0.55, y, 0.46), (0.35, y, 0.46), (0.35, y, 0.54), (-0.55, y, 0.54)], [(0, 1, 2, 3)], lit(BRONZE, 0.05))
        p.add([(-0.14, y, 0.05), (-0.06, y, 0.05), (-0.06, y, 0.95), (-0.14, y, 0.95)], [(0, 1, 2, 3)], lit(BRONZE, 0.05))
    figure(p, (-0.12, 0, 0.6), 1.7, [WHITE, CREAM, WHITE][k], SKIN[k])
    return p


def elephant(baby=False):
    """Elefante de tres metros a la cruz."""
    p, skin = Part(), srgb(128, 118, 110)
    n = 8
    p.sheet([ring(-1.95, 0.30, 0.42, 2.05, n), ring(-1.6, 0.86, 0.95, 1.95, n), ring(-0.6, 1.10, 1.16, 1.92, n), ring(0.5, 1.02, 1.08, 2.02, n), ring(1.3, 0.72, 0.86, 2.22, n), ring(1.62, 0.44, 0.60, 2.36, n)],
            [[tone(skin, k) for k in (0.98, 1.08, 1.08, 0.98, 0.84, 0.7, 0.7, 0.84)]] * 5, closed=True)
    p.add(ring(-1.95, 0.30, 0.42, 2.05, n), [tuple(range(n))], skin)
    p.blob((2.05, 0, 2.62), (0.72, 0.52, 0.66), 0.04, 3, tone(skin, 1.06), 5, 8)
    p.tube([(2.5, 0, 2.5), (2.95, 0, 1.95), (3.05, 0, 1.2), (2.95, 0, 0.6), (3.2, 0, 0.28)], [0.34, 0.25, 0.18, 0.13, 0.09], 6, skin, caps=False)
    for s in (-1, 1):
        ear = [(1.85, s * 0.46, 3.05), (1.55, s * 1.12, 3.0), (1.32, s * 1.22, 2.3), (1.62, s * 0.86, 1.86), (1.95, s * 0.5, 2.24)]
        p.add(ear, [(0, 1, 2, 3, 4)], tone(skin, 0.94))
        if not baby:
            p.tube([(2.5, s * 0.26, 2.2), (2.95, s * 0.34, 1.86), (3.35, s * 0.32, 2.0)], [0.09, 0.07, 0.02], 4, IVORY, caps=False)
        for x in (-1.3, 0.95):
            p.tube([(x, s * 0.56, 1.7), (x + 0.03, s * 0.56, 0.0)], [0.36, 0.27], 6, tone(skin, 0.9), caps=False)
    p.tube([(-1.95, 0, 2.3), (-2.2, 0, 1.2)], [0.08, 0.04], 3, skin, caps=False)
    return p


def bull(pied=False):
    """Toro bravo, de metro y medio a la cruz, con morrillo y cuernos claros."""
    skin, dark = (srgb(224, 214, 198), srgb(120, 72, 46)) if pied else (srgb(92, 58, 42), srgb(56, 38, 32))
    p = Part()
    n = 7
    spots = [[skin if (i + j) % 3 or not pied else dark for j in range(n)] for i in range(5)]
    p.sheet([ring(-1.25, 0.20, 0.26, 1.12, n), ring(-0.95, 0.40, 0.42, 1.08, n), ring(-0.2, 0.42, 0.45, 1.02, n), ring(0.55, 0.44, 0.52, 1.10, n), ring(0.95, 0.30, 0.42, 1.20, n), ring(1.25, 0.20, 0.27, 1.16, n)], spots, closed=True)
    p.add(ring(-1.25, 0.20, 0.26, 1.12, n), [tuple(range(n))], skin)
    p.tube([(1.15, 0, 1.22), (1.52, 0, 1.12), (1.80, 0, 0.90)], [0.22, 0.19, 0.12], 5, dark)
    for s in (-1, 1):
        p.tube([(1.38, s * 0.14, 1.30), (1.46, s * 0.40, 1.38), (1.62, s * 0.46, 1.66)], [0.06, 0.05, 0.012], 3, srgb(232, 222, 200), caps=False)
        p.add([(1.34, s * 0.16, 1.26), (1.26, s * 0.40, 1.20), (1.40, s * 0.34, 1.12)], [(0, 1, 2)], dark)
        for x in (-0.95, 0.72):
            p.tube([(x, s * 0.24, 0.92), (x + 0.03, s * 0.24, 0.0)], [0.14, 0.07], 4, skin if pied else dark, caps=False)
    p.tube([(-1.28, 0, 1.30), (-1.42, 0, 0.5)], [0.04, 0.06], 3, dark, caps=False)
    return p


# --- Estatuas -------------------------------------------------------------------------------------------------
def king(queen=False):
    """Estatua de oro sobre un pedestal negro, de unos ocho metros con él."""
    p = Part()
    p.box((0, 0, 0), (3.0, 3.0, 2.2), 0, 0.9, BLACK_ROCK)
    p.box((0, 0, 2.2), (2.9, 2.9, 0.4), 0, 1.0, WHITE_ROCK, bottom=True)
    gold = lit(GOLD, 0.20)
    who = life.person("stand" if queen else "staff", "gown" if queen else "robe", 1, tone(gold, 1.05), tone(gold, 0.92), tone(gold, 0.72))
    p.join(who, (0, 0, 2.6), 0, 3.35)
    for a in range(6):  # corona
        p.box((0.06 + 0.40 * cos(1.047 * a), 0.36 * sin(1.047 * a), 8.35), (0.16, 0.16, 0.55 if queen else 0.8), 60 * a, 0.3, lit(GOLD, 0.45))
    return p


def nereid(k):
    """Nereida con vestido, sentada en un delfín que salta. De oro, de unos tres metros."""
    p, gold = Part(), lit(GOLD, 0.26)
    up = [0.0, 0.5, -0.3][k]
    p.tube([(-1.7, 0, 0.5), (-1.0, 0, 1.15 + up * 0.4), (0.1, 0, 1.4 + up * 0.4), (1.1, 0, 1.05), (1.75, 0, 0.55)], [0.08, 0.32, 0.44, 0.30, 0.07], 6, tone(gold, 0.88))
    p.add([(-1.65, 0, 0.5), (-2.2, 0.5, 0.25), (-2.0, 0, 0.45), (-2.2, -0.5, 0.25)], [(0, 1, 2, 3)], tone(gold, 0.8))
    p.add([(0.0, 0, 1.75), (-0.45, 0, 2.15), (-0.40, 0, 1.6)], [(0, 1, 2)], tone(gold, 0.8))
    who = life.person("sit", "gown", k, tone(gold, 1.06), tone(gold, 0.95), tone(gold, 0.72))
    p.join(who, (0.0, 0, 1.05 + up * 0.4), 0, 1.35)
    p.box((0, 0, -0.1), (1.4, 0.7, 1.0), 0, 0.5, tone(gold, 0.6), top=False)
    return p


# --- Cosas del hipódromo y de las calles ---------------------------------------------------------------------------
def stand(k):
    """Trozo de talud lleno de público: 22 metros de largo por 11 de fondo, y sube 3 hacia -x."""
    p, rng = Part(), np.random.default_rng(80 + k)
    for row in range(5):
        for j in range(17):
            if rng.random() < 0.48:
                barcos.speck(p, 5.0 - 2.4 * row + rng.uniform(-0.3, 0.3), -10.6 + 1.3 * j + rng.uniform(-0.35, 0.35), 0.55 * row - 0.2, int(rng.integers(40)), 1.3)
    return p


def banner(k):
    p, c = Part(), [RED, BLUE, OCHRE][k]
    p.tube([(0, 0, 0), (0, 0, 9.0)], [0.14, 0.08], 4, srgb(150, 112, 74), caps=False)
    g = [[(0.1 + 3.4 * u, 0.36 * sin(5.2 * u + k), 8.6 - 2.3 * v - 0.5 * u) for u in np.linspace(0, 1, 5)] for v in (0, 0.5, 1)]
    p.sheet(g, [[c] * 4, [tone(c, 0.86) if k else CREAM] * 4])
    p.box((0, 0, 9.0), (0.3, 0.3, 0.7), 0, 0.2, lit(GOLD, 0.4))
    return p


def goal():
    """Poste de oro del centro de la pista."""
    p = Part()
    p.box((0, 0, -0.4), (4.4, 4.4, 1.6), 0, 0.92, BLACK_ROCK)
    p.lathe([(1.2, 0), (0.95, 0.6), (0.62, 7.4), (1.1, 8.0), (0.4, 8.6), (0.62, 9.6), (0.0, 11.6)], (0, 0, 1.2), 7, lit(GOLD, 0.3))
    return p


def cart():
    """Carreta de carga tirada por un burro."""
    p = Part()
    wood = srgb(150, 112, 74)
    p.box((-0.9, 0, 0.75), (2.4, 1.3, 0.14), 0, 1.0, wood, bottom=True)
    for k in range(4):
        p.box((-1.6 + 0.75 * (k % 3), -0.28 + 0.5 * (k // 2), 0.88), (0.66, 0.56, 0.62), 8 * k, 0.9, [CREAM, OCHRE, RED, srgb(178, 108, 72)][k])
    for y in (-0.8, 0.8):
        a = np.arange(9) / 8 * 2 * pi
        p.sheet([np.c_[-0.9 + r * np.cos(a), np.full(9, y), 0.6 + r * np.sin(a)] for r in (0.12, 0.6)], tone(wood, 0.72))
        p.tube([(0.3, y * 0.62, 0.82), (2.6, y * 0.4, 0.95)], 0.05, 3, wood, caps=False)
    p.join(horse(srgb(142, 120, 100)), (2.2, 0, 0), 0, 0.8)
    figure(p, (0.0, 0, 0.88), 1.35, BLUE, SKIN[1])
    return p


def brazier():
    p = Part()
    p.lathe([(0.9, 0), (0.45, 0.5), (0.38, 2.4), (1.25, 3.2), (1.15, 3.4)], (0, 0, 0), 8, lit(BRONZE, 0.1))
    p.lathe([(1.0, 0), (0.55, 0.5), (0.0, 0.7)], (0, 0, 3.3), 7, (*srgb(255, 140, 50), 0.0))
    return p


def urn(k):
    """Maceta de piedra con flores, para romper las explanadas."""
    p = Part()
    p.lathe([(1.0, 0), (0.7, 0.5), (1.5, 1.7), (1.35, 1.75)], (0, 0, 0), 8, [WHITE_ROCK, RED_ROCK][k % 2])
    p.blob((0, 0, 2.3), (1.6, 1.6, 1.2), 0.25, k, [srgb(182, 84, 92), srgb(214, 172, 84), srgb(96, 118, 60)][k], 3, 7)
    return p


def blocks(k):
    """Bloques cortados, de una de las tres piedras."""
    p, rng = Part(), np.random.default_rng(90 + k)
    color = [BLACK_ROCK, RED_ROCK, WHITE_ROCK][k]
    for x, y, z in ((-1.9, 0, 0), (0.3, 0.3, 0), (2.4, -0.2, 0), (-0.9, 0.1, 1.15), (1.4, 0.1, 1.15), (0.4, -2.2, 0)):
        p.box((x, y, z), (1.95, 1.5, 1.1), rng.uniform(-5, 5), 1.0, tone(color, rng.uniform(0.84, 1.16)))
    return p


def barge():
    """Barca chata que carga piedra de los tres colores."""
    p = Part()
    p.box((0, 0, -0.6), (13.0, 4.6, 1.5), 0, 1.06, barcos.PLANK, bottom=True)
    p.box((7.2, 0, 0.1), (1.8, 4.2, 1.0), 0, 0.7, barcos.TAR)
    for k, color in enumerate((BLACK_ROCK, RED_ROCK, WHITE_ROCK)):
        p.box((-3.4 + 3.1 * k, 0.4, 0.9), (2.2, 1.6, 1.1), 4 * k, 1.0, color)
        p.box((-3.4 + 3.1 * k, -1.2, 0.9), (2.2, 1.4, 1.1), -3 * k, 1.0, tone(color, 0.86))
    barcos.peg(p, -5.6, 0.8, 0.9, 2)
    barcos.peg(p, 5.4, -0.6, 0.9, 5)
    return p


def register():
    for k, name in enumerate("abc"):
        life.add(f"bloques-{name}", lambda k=k: blocks(k), 2.6)
    life.add("boat-piedra", barge, 2.6)
    for name in P.WALLS:
        life.add(f"torre-{name}", lambda name=name: tower(name), 60.0, {"METAL": "0.42"})
        life.add(f"almena-{name}", lambda name=name: merlons(name), 4.0, {"METAL": "0.42"})
    for k, name in enumerate("abc"):
        life.add(f"tree-calle-{name}", lambda k=k: round_tree(k + 3), 12.5)
        life.add(f"tree-sagrado-{name}", lambda k=k: giant(k), 48.0)
        life.add(f"jinete-{name}", lambda k=k: rider(k), 3.0, {"TROT": ""})
        life.add(f"horse-tiro-{name}", lambda k=k: pair(k), 2.6)
        life.add(f"chariot-{name}", lambda k=k: car(k), 3.0)
        life.add(f"nereida-{name}", lambda k=k: nereid(k), 4.6, {"METAL": "0.32"})
        life.add(f"grada-{name}", lambda k=k: stand(k), 4.6)
        life.add(f"estandarte-{name}", lambda k=k: banner(k), 9.5)
        life.add(f"maceta-{name}", lambda k=k: urn(k), 3.8)
    for k, name in enumerate("ab"):
        life.add(f"tree-cipres-{name}", lambda k=k: cypress(k), 15.0)
        life.add(f"palm-puerto-{name}", lambda k=k: low_palm(k), 13.0)
        life.add(f"horse-suelto-{name}", lambda k=k: horse([srgb(134, 88, 58), srgb(204, 194, 178)][k]), 2.6)
    life.add("elefante", elephant, 4.2, {"TROT": ""})
    life.add("elefante-cria", lambda: elephant(True), 2.6, {"TROT": ""})
    life.add("toro", bull, 2.4, {"TROT": ""})
    life.add("toro-pinto", lambda: bull(True), 2.4, {"TROT": ""})
    life.add("estatua-rey", king, 9.8, {"METAL": "0.32"})
    life.add("estatua-reina", lambda: king(True), 9.8, {"METAL": "0.32"})
    life.add("meta", goal, 13.2, {"METAL": "0.32"})
    life.add("fuste-plata", silver_shaft, 14.0, {"METAL": "0.32"})
    life.add("fuste-rojo", red_shaft, 5.0)
    life.SKINS.update({"torre": ("metal", 6.0), "almena": ("metal", 6.0), "fuste-plata": ("metal", 6.0), "fuste-rojo": ("sillar", 8.0)})
    life.add("cart-carga", cart, 2.6)
    life.add("brasero", brazier, 4.8)
    life.folk("man-llano", ["stand", "walk", "carry", "work"], "tunic", SKIN, cloth=CREAM, hair=HAIR)
    life.folk("man-rojo", ["stand", "walk", "work"], "tunic", SKIN[1:], cloth=RED, hair=HAIR)
    life.folk("man-guardia", ["staff"], "tunic", SKIN, cloth=srgb(150, 44, 36), hair=lit(BRONZE, 0.1))
    life.folk("woman-azul", ["stand", "walk"], "gown", SKIN[2:], cloth=BLUE, hair=HAIR)
    life.folk("woman-ocre", ["walk", "carry"], "gown", SKIN, cloth=OCHRE, hair=HAIR)
    life.folk("robe-rey", ["stand"], "robe", SKIN, cloth=AZURE, hair=HAIR)


# --- Reparto --------------------------------------------------------------------------------------------------------
def road_height(r):
    """Altura del camino de los puentes a cada distancia del centro."""
    s, land = P.SHORES, P.LAND
    stairs = [(P.TOP, 300.0), *((P.HILL[3][1], 300.0),)]
    if r <= 300:
        return stairs[0][0] + 0.1
    levels = [*(z for _, z in P.HILL[::-1]), land["isla"]]
    for k, (edge, _) in enumerate(P.HILL[::-1]):
        far = P.HILL[::-1][k + 1][0] if k < 3 else s[0]
        if r <= far:
            return float(np.interp(r, [edge, edge + 19.0], [levels[k], levels[k + 1]]))
    for k, (a, b, _, _) in enumerate(ciudad.SPANS):
        high, size = ciudad.deck(k)
        if s[a] <= r <= s[b]:
            return high(r - s[a]) + 0.1
    if r < s[2]:
        return land["dentro"] + 0.1
    if r > s[5]:
        return land["costa"] + 0.1
    t0, t1 = P.TRACK
    return float(np.interp(r, [t0 - 46, t0, t1, t1 + 46], [land["fuera"] + 0.2, 17.6, 17.6, land["fuera"] + 0.2]))


def along(b0, b1, r, step=30.0):
    count = max(2, int(abs(radians(b1 - b0)) * r / step))
    return [P.polar(b, r) for b in np.linspace(b0, b1, count + 1)]


def flat_path(crowd, name, points, z, step=30.0):
    crowd.air(name, [(x, y, z) for x, y in points], step)


def trees(crowd, rng):
    """Alamedas por los muelles y las avenidas, jardines de los bancales y el bosque sagrado."""
    s = P.SHORES
    road = lambda b, r, half: abs(((b - P.ROAD + 180) % 360) - 180) < 90 and abs(r * sin(radians(b - P.ROAD))) < half  # noqa: E731
    kinds = ["tree-calle-a", "tree-calle-b", "tree-calle-c"]
    for r, step, z, piece, mix in ((s[1] + 17.5, 27, P.LAND["dentro"], "jardines", 0.25), (820.5, 25, P.LAND["dentro"], "jardines", 0.0), (835.5, 25, P.LAND["dentro"], "jardines", 0.0),
                                   (s[3] + 14.0, 30, P.LAND["fuera"], "jardines", 0.25), (1916.0, 42, P.LAND["fuera"], "jardines", 1.0), (s[5] + 21.0, 33, P.LAND["costa"], "casas", 0.1)):
        count = int(2 * pi * r / step)
        for k in range(count):
            b = 360 * (k + rng.uniform(-0.18, 0.18)) / count
            if road(b, r, 27) or (r > 2400 and abs(r * sin(radians(b - 180))) < 90 and abs(b - 180) < 90) or rng.random() < 0.14:
                continue
            if r > 2400 and abs((b + 180) % 360 - 180) < 100 and k % 2:  # en la otra punta, la mitad
                continue
            if r > 2400 and any(abs((b - m + 180) % 360 - 180) < 0.7 for m, _ in ciudad.MOLES):
                continue
            kind = rng.choice(["tree-cipres-a", "tree-cipres-b"]) if rng.random() < mix else rng.choice(kinds)
            if r > 2400 and rng.random() < 0.3:
                kind = rng.choice(["palm-puerto-a", "palm-puerto-b"])
            crowd.put(kind, *P.polar(b, r + rng.uniform(-0.8, 0.8)), None, piece, rng.uniform(0.72, 1.12), z - 0.1)
    # Bancales de la colina: árboles y setos altos, cada vez más arriba.
    levels = [P.LAND["isla"], *(z for _, z in P.HILL)]
    for k, (r, _) in enumerate(P.HILL):
        for b in np.arange(0, 360, 4.2 + 0.4 * k):
            q = b + rng.uniform(-1.2, 1.2)
            if any(abs((q - a + 180) % 360 - 180) < (4.5 if wide > 20 else 2.6) for a, wide in ((P.ROAD, 30), (50, 13), (232, 13), (318, 13))) or rng.random() < 0.18:
                continue
            kind = rng.choice(["tree-cipres-a", "tree-cipres-b", *kinds], p=[0.24, 0.2, 0.2, 0.18, 0.18])
            crowd.put(kind, *P.polar(q, r + rng.uniform(12, 25)), None, "colina", rng.uniform(0.55, 0.95), levels[k] - 0.1)
    # Bosque sagrado: el doble de alto que cualquier otro.
    done = []
    for _ in range(9000):
        if len(done) >= 104:
            break
        b, r = rng.uniform(*P.GROVE), rng.uniform(140, 286)
        x, y = P.polar(b, r)
        if x < 78 or y < 78 and 140 < x < 262 or any(hypot(x - u, y - v) < 13.5 for u, v in done):
            continue
        done.append((x, y))
        crowd.put(rng.choice(["tree-sagrado-a", "tree-sagrado-b", "tree-sagrado-c"]), x, y, None, "bosque", rng.uniform(0.66, 1.16), P.TOP - 0.3)
    for x, y in ((-160, 214), (-184, 190), (-210, 176), (-236, 152), (-256, 122), (-196, 206), (-230, 180), (150, -196), (176, -178), (200, -150), (222, -120), (190, -176), (228, -148), (156, -222), (120, 92), (128, 120)):
        crowd.put(rng.choice(kinds), x, y, None, "colina", rng.uniform(1.0, 1.4), P.TOP - 0.1)


def acropolis(crowd, rng):
    """Estatuas, gente y toros de la explanada."""
    (cx, cy), long, wide = P.TEMPLE["at"], P.TEMPLE["long"], P.TEMPLE["wide"]
    z = P.TOP
    k = 0
    for side in (-1, 1):  # reyes y reinas de oro a los dos lados del templo y delante
        for y in np.linspace(cy - long / 2 - 6, cy + long / 2 + 6, 15):
            crowd.put("estatua-rey" if k % 2 else "estatua-reina", cx + side * (wide / 2 + 21.5), y, 0 if side > 0 else 180, "estatuas", 1.0, z, 1.0)
            k += 1
        for x in np.linspace(33, 58, 3):
            crowd.put("estatua-rey" if k % 2 else "estatua-reina", cx + side * x, cy - long / 2 - 27, -90, "estatuas", 1.0, z, 1.0)
            k += 1
        for x in (12, 26):
            crowd.put("estatua-rey" if k % 2 else "estatua-reina", cx + side * x, cy + long / 2 + 22, 90, "estatuas", 1.0, z, 1.0)
            k += 1
    # Cien nereidas en delfines, en hileras alrededor del dios.
    floor = z + 6.4
    sx, sy = cx, cy - 40.0
    n = 0
    for row, (half, count) in enumerate(((17.6, 11), (21.4, 13))):
        for side in (-1, 1):
            for j in range(count):
                y = sy - 22 + 5.2 * j + 1.8 * row
                crowd.put(f"nereida-{'abc'[(j + row) % 3]}", sx + side * half, y, -90 + side * 14, "estatua", rng.uniform(0.92, 1.08), floor + 0.8 * row, 1.0)
                n += 1
    for j in range(100 - n):
        row, col = divmod(j, 13)
        crowd.put(f"nereida-{'abc'[(j + row) % 3]}", sx - 15.0 + 2.5 * col, sy + 20.0 + 4.6 * row, -90, "estatua", 1.0, floor + 1.4 * row, 1.0)
    for sx_ in (-1, 1):
        for x, y in ((25, cy - long / 2 - 19), (34, cy - long / 2 - 6), (20, 36), (50, 36)):
            crowd.put("brasero", cx + sx_ * x, y, 0, "templo", 1.0, None, 1.0)
            if x in (25, 20):
                crowd.emit("fire", (cx + sx_ * x, y, P.TOP + (6.6 if x == 25 else 3.4)), "templo", size=1.5, height=2.6, light=0)
    # Diez reyes alrededor de la columna de las leyes y los toros sueltos.
    x0, y0 = P.COLUMN
    for j in range(10):
        a = 2 * pi * (j + 0.5) / 10
        crowd.put("robe-rey-stand", x0 + 10.5 * cos(a), y0 + 10.5 * sin(a), degrees(a) + 180, "columna", 1.06, z + 0.02)
    for x, y, turn in ((-92, 24, 40), (-84, 36, 200), (-100, 44, 100), (-76, 18, 300), (-108, 26, 10), (-88, 60, 250)):
        crowd.put("toro-pinto" if x % 3 == 0 else "toro", x, y, turn, "columna", 1.12, z + 0.1)
    # Gente por la explanada.
    folk = ["man-llano-stand", "man-rojo-stand", "woman-azul-stand", "man-llano-walk", "woman-ocre-walk", "woman-ocre-carry"]
    for _ in range(64):
        a, r = rng.uniform(0, 2 * pi), rng.uniform(40, 235)
        x, y = r * cos(a), r * sin(a)
        if crowd.clear(x, y, 0.35) and not (abs(x) < 74 and y > 60) and not (90 < x and 70 < y):
            crowd.put(rng.choice(folk), x, y, None, "colina", rng.uniform(0.94, 1.06))
    for x, y in ((-18, 74), (-7, 71), (8, 72), (16, 75), (-26, 70), (28, 69), (3, 68), (-12, 66)):
        crowd.put(rng.choice(folk), x, y, None, "colina", 1.0)
    for sx_ in (-1, 1):
        for y in (-20.5, 20.5):
            crowd.put("man-guardia-staff", sx_ * 20.5, y, degrees(np.arctan2(y, sx_)), "guardia", 1.05)
    for k, (x, y) in enumerate(((-70, -60), (70, -60), (-70, -130), (70, -130), (110, -30), (-110, -80), (40, -200), (-40, -200), (140, 60), (150, -10), (258, 70), (158, 78))):
        crowd.put(f"maceta-{'abc'[k % 3]}", x, y, None, "colina", rng.uniform(0.9, 1.3), P.TOP)
    for j, (x, y) in enumerate(((176, 40), (200, 44), (226, 44), (248, 36), (212, 10), (184, 8), (240, 8), (202, 30))):
        crowd.put(folk[j % 6], x, y, None, "colina", 1.0)
    crowd.put("horse-suelto-a", 214, -28, 80, "jardines")
    crowd.put("horse-suelto-b", 228, -29, 110, "jardines")
    for kind, x, y, floor, wide, high in fustes.COLUMNS:
        crowd.put(kind, x, y, 0, "templo" if kind == "fuste-plata" else "palacio" if x < 0 else "fuentes", (wide, wide, high), floor, 1.0)


def gardens(crowd, city, rng):
    """Caballos, guardias y gente en los solares de los anillos."""
    for q in city["lots"]:
        c, s = cos(radians(q["turn"])), sin(radians(q["turn"]))
        fx, fy = q["wide"] / 100 * (-1 if q["flip"] else 1), q["deep"] / 140
        out = lambda x, y: (q["x"] + x * fx * c - y * fy * s, q["y"] + x * fx * s + y * fy * c)  # noqa: B023, E731
        z = float(crowd.relief.height(q["x"], q["y"]))
        near = abs((degrees(np.arctan2(q["x"], q["y"])) - 176 + 180) % 360 - 180) < 50
        if q["kind"] == "caballos":
            for k in range(4 if near else 2):
                a = rng.uniform(0, 2 * pi)
                crowd.put(rng.choice(["horse-suelto-a", "horse-suelto-b"]), *out(33 * cos(a), 8 + 42 * sin(a)), None, "jardines", 1.0, z)
        elif near and q["kind"].startswith("cuartel"):
            for k in range(7):
                crowd.put(rng.choice(["man-guardia-staff", "man-rojo-stand", "man-rojo-walk"]), *out(-24 + 8 * k + rng.uniform(-2, 2), rng.choice([-17, 30]) + rng.uniform(-3, 3)), None, "guardia", 1.0, z)
        elif near and q["kind"] in ("templo", "plaza", "gimnasio", "jardin", "tolos", "estanque"):
            spots = {"templo": [(-4, -50), (5, -46), (12, -30), (-14, -26)], "plaza": [(-20, -20), (-10, 26), (16, -34), (24, 20), (2, -52), (-26, 6)], "gimnasio": [(-10, 0), (6, 10), (14, -10), (-16, 14)],
                     "jardin": [(-5, -40), (5, 20), (14, 4)], "tolos": [(3, -30), (-4, -40), (29, 3)], "estanque": [(2, -60), (-3, -20), (4, 0)]}[q["kind"]]
            for x, y in spots:
                crowd.put(rng.choice(["man-llano-stand", "woman-azul-stand", "man-rojo-stand", "woman-ocre-walk", "man-llano-walk"]), *out(x + rng.uniform(-2, 2), y + rng.uniform(-2, 2)), None, "jardines", 1.0, z)
    # Elefantes en su jardín, con quien los cuida.
    b, r = P.ELEPHANTS
    x0, y0 = P.polar(b, r)
    z = P.LAND["dentro"]
    for k, (x, y, turn, size) in enumerate(((-34, 22, 30, 1.0), (-22, 34, 200, 1.06), (-8, 24, 320, 0.94), (6, 6, 260, 1.0), (27, 8, 250, 1.02), (34, -12, 190, 0.92), (-26, -18, 80, 0.98), (-2, -34, 120, 1.0), (22, -38, 60, 0.9), (44, 20, 220, 1.04))):
        crowd.put("elefante", x0 + x, y0 + y, turn, "elefantes", size * 1.1, z)
    for x, y, turn in ((-14, 16, 330), (1, -26, 100), (38, 8, 230)):
        crowd.put("elefante-cria", x0 + x, y0 + y, turn, "elefantes", 0.55, z)
    for x, y in ((-40, 8), (12, 30), (30, -28), (-12, -30), (50, 4)):
        crowd.put(rng.choice(["man-llano-stand", "man-llano-work", "man-rojo-stand"]), x0 + x, y0 + y, None, "elefantes", 1.0, z)
    flat_path(crowd, "paseo-elefantes", [(x0 + 58 * cos(a), y0 + 44 * sin(a)) for a in np.linspace(0, 2 * pi, 25)], z + 0.05, 12)
    crowd.move("elefante", "paseo-elefantes", 0, 0, 0.8, "elefantes", 0.0, 1.0)
    crowd.move("elefante", "paseo-elefantes", 12, 0.6, 0.8, "elefantes", 2.0, 0.95)
    crowd.move("elefante-cria", "paseo-elefantes", 20, -0.5, 0.8, "elefantes", 1.0, 1.05)


def racetrack(crowd, rng):
    t0, t1 = P.TRACK
    middle, z = (t0 + t1) / 2, P.BANK[3]
    count = 64
    for k in range(count):
        b = 360 * (k + 0.5) / count
        if abs(radians((b - P.ROAD + 180) % 360 - 180)) * middle > 34:
            crowd.put("meta" if k % 2 else "maceta-b", *P.polar(b, middle), 90 - b, "hipodromo", 1.0, z, 1.0)
    # Público en los taludes: mucho cerca de la vista de llegada, y grupos sueltos en el resto.
    spots = [(b, side) for b in np.arange(156, 192, 0.92) for side in (0, 1) if rng.random() < 0.82] + [(rng.uniform(195, 495), rng.integers(2)) for _ in range(9)]
    for b, side in spots:
        r = t1 + 6.6 if side else t0 - 6.6
        crowd.put(f"grada-{'abc'[rng.integers(3)]}", *P.polar(b, r), 90 - b + (180 if side else 0), "hipodromo", 1.0, 12.15, rng.uniform(0.9, 1.06))
    for k in range(104):
        b = 360 * k / 104
        if abs(radians((b - P.ROAD + 180) % 360 - 180)) * middle < 30:
            continue
        r = t1 + 13.2 if k % 2 else t0 - 13.2
        crowd.put(f"estandarte-{'abc'[k % 3]}", *P.polar(b, r), 90 - b + 90, "hipodromo", 1.0, 14.6, 1.0)
    for name, r in (("pista-a", t0 + 40), ("pista-b", t1 - 40)):
        flat_path(crowd, name, along(P.ROAD + 180, P.ROAD + 540, r, 64), z + 0.02, 64)
    size = 2 * pi * (t0 + 40)
    for pack in range(7):  # carreras: grupos de cuatro carros y de tres jinetes
        start = size * (pack / 7 + 0.055)
        for k in range(4):
            speed, side = 11.0 + 0.10 * k, -13.0 + 8.0 * k
            at = start - 9.0 * k - rng.uniform(0, 5)
            crowd.move(f"horse-tiro-{'abc'[(k + pack) % 3]}", "pista-a", at + 2.6, side, speed, "hipodromo", rng.uniform(0, 6), 1.0)
            crowd.move(f"chariot-{'abc'[(k + 2 * pack) % 3]}", "pista-a", at, side, speed, "hipodromo", 0.0, 1.0)
        for k in range(3):
            crowd.move(f"jinete-{'abc'[(k + pack) % 3]}", "pista-b", size * (pack / 7 + 0.02) + 7.0 * k, -10.0 + 9.0 * k, -8.6 - 0.2 * k, "hipodromo", rng.uniform(0, 6), 1.0)


def roads(crowd, rng):
    """Gente y carros por el camino de los puentes, los muelles y las avenidas."""
    r = np.arange(48, P.RADIUS - 14, 9.0)
    crowd.air("camino", [(*P.polar(P.ROAD, q), road_height(q)) for q in r], 17.0)
    folk = ["man-llano-walk", "man-rojo-walk", "woman-azul-walk", "woman-ocre-walk", "woman-ocre-carry", "man-llano-carry"]
    size = float(r[-1] - r[0])
    for _ in range(84):
        way = rng.choice([-1, 1])
        crowd.move(rng.choice(folk), "camino", rng.uniform(0, size), -way * rng.uniform(1.5, 12.5), way * rng.uniform(0.9, 1.3), "puentes", rng.uniform(0, 6.28), rng.uniform(0.9, 1.08))
    for k in range(10):
        way = 1 if k % 2 else -1
        crowd.move("cart-carga", "camino", rng.uniform(420, size), -way * rng.uniform(3, 8), way * 1.1, "puentes", rng.uniform(0, 6), 1.0)
    for name, radius, z, b0, b1, count, piece in (
            ("muelle-puerto", 2512.0, P.LAND["costa"], 146, 176.9, 30, "mercaderes"), ("muelle-puerto-o", 2512.0, P.LAND["costa"], 183.1, 226, 30, "mercaderes"),
            ("avenida-dentro", 828.0, P.LAND["dentro"], P.ROAD + 3, P.ROAD + 357, 34, "jardines"), ("ronda-fuera", 1921.0, P.LAND["fuera"], P.ROAD + 2, P.ROAD + 76, 24, "guardia"),
            ("muelle-dentro", P.SHORES[3] + 8.0, P.LAND["fuera"], P.ROAD + 2, P.ROAD + 80, 26, "jardines")):
        flat_path(crowd, name, along(b0, b1, radius), z + 0.05, 56.0)
        crowd.walkers(count, name, folk if piece != "guardia" else ["man-rojo-walk", "man-llano-walk"], piece, 1.05, (0.5, 4.5))
    for k in range(8):
        crowd.move("cart-carga", ("muelle-puerto", "muelle-puerto-o")[k % 2], 150.0 * k, 4.5 if k % 4 < 2 else -4.0, 1.0 if k % 4 < 2 else -1.0, "mercaderes", k, 1.0)


def harbour(crowd, rng):
    """El puerto mayor, lleno: mercantes en los espigones, trirremes en fila, barcas, grúas y mercancía."""
    s, land = P.SHORES, P.LAND
    folk = ["man-llano-stand", "man-llano-work", "man-rojo-stand", "woman-azul-stand", "man-llano-carry"]
    ships = ["ship-mercante-a", "ship-mercante-b", "ship-mercante-c", "ship-mercante-c"]
    boats = ["boat-menuda-a", "boat-menuda-b", "boat-menuda-c"]
    for b, size in ciudad.MOLES:
        ux, uy = P.polar(b + 180, 1.0)
        tx, ty = -uy, ux
        x0, y0 = P.polar(b, s[5])
        place = lambda d, t: (x0 + ux * d + tx * t, y0 + uy * d + ty * t)  # noqa: B023, E731
        turn = degrees(np.arctan2(uy, ux))
        top = land["costa"] - 3.4
        for side in (-1, 1):
            d = 20.0
            while d < size - 6:
                crowd.put(rng.choice(ships), *place(d, side * 13.4), turn + rng.choice([0, 180]) + rng.uniform(-2, 2), "mercaderes", rng.uniform(0.88, 1.06), 0.0)
                if rng.random() < 0.42:  # y otro abarloado
                    crowd.put(rng.choice(ships + boats), *place(d + rng.uniform(-3, 3), side * 23.0), turn + rng.choice([0, 180]) + rng.uniform(-4, 4), "mercaderes", rng.uniform(0.86, 1.02), 0.0)
                d += rng.uniform(29, 34)
        for d in np.arange(16, size - 12, 7.5):
            crowd.put(f"fardos-{'abcd'[rng.integers(4)]}", *place(d, rng.choice([-5.2, 5.2]) + rng.uniform(-0.6, 0.6)), turn + rng.uniform(-20, 20), "mercaderes", rng.uniform(0.9, 1.2), top)
            crowd.put(rng.choice(folk), *place(d + 3, rng.uniform(-4, 4)), None, "mercaderes", 1.0, top)
        for d in (30, 62):
            if d < size - 12:
                crowd.put("grua", *place(d, 4.6 * (-1) ** (d == 62)), turn + (90 if d == 62 else -90) * -1, "mercaderes", 1.0, top)
    # Pantalanes de madera con barcas, por toda la orilla del puerto y la de los otros dos anillos.
    jetties = [*np.arange(147, 157, 3.1), 161.3, 168.2, *np.arange(206, 238, 3.4)]
    for r, side, top, spots in ((s[5], -1, land["costa"], [*jetties, *np.arange(246, 494, 13.5)]), (s[3], -1, land["fuera"], np.arange(150, 498, 21.0)), (s[2], 1, land["dentro"], np.arange(164, 490, 27.0))):
        for b in spots:
            q = b + rng.uniform(-0.4, 0.4)
            if abs((q - P.ROAD + 180) % 360 - 180) * r < 57.3 * 95:
                continue
            x0, y0 = P.polar(q, r)
            ux, uy = P.polar(q, side)
            turn = degrees(np.arctan2(uy, ux))
            crowd.put("pantalan", x0, y0, turn, "mercaderes", (1.0, 1.0, 1.0), 0.0 if top < 9 else 0.0, 1.0)
            for d, t in ((14, 4.6), (24, -4.4), (31, 4.8), (15, -4.8), (27, 9.4)):
                if rng.random() < (0.70 if 146 < b < 240 else 0.52):
                    crowd.put(rng.choice(boats), x0 + ux * d - uy * t, y0 + uy * d + ux * t, turn + rng.choice([0, 180]) + rng.uniform(-9, 9), "mercaderes", rng.uniform(0.85, 1.2), 0.0)
    # Trirremes amarrados de popa entre los grupos de cocheras.
    groups = ciudad.sheds()
    r = s[4]
    gaps = [(144.4, groups[0][0]), *((a[1], b[0]) for a, b in zip(groups, groups[1:])), (groups[-1][1], 222.0)]
    for b0, b1 in gaps:
        width = radians(b1 - b0) * r
        count = min(9, int((width - 26) / 13.5))
        for k in range(count):
            b = (b0 + b1) / 2 + degrees((k - (count - 1) / 2) * 13.0 / r)
            if b < 145.5:
                continue
            crowd.put("trireme-quieto", *P.polar(b, r + 23.5 + rng.uniform(-1.5, 1.5)), 90 - b + rng.uniform(-1.5, 1.5), "trirremes", 1.0, 0.0, rng.uniform(0.92, 1.06))
    for a, b, middles in groups:  # proas en las cocheras
        for k, m in enumerate(middles):
            if rng.random() < 0.74:
                crowd.put(f"casco-proa-{'ab'[(k + int(a)) % 2]}", *P.polar(m, r - 21.5), 90 - m, "cocheras", 1.0, 1.25, 0.9, probe=(*P.polar(m, 27.0), 2.6))
    # Los que navegan: del océano al puerto, y vueltas al anillo.
    turn_ = np.linspace(0, 1, 9)
    ease = [((1 - t) ** 2 * 0 + 2 * t * (1 - t) * 0 + t * t * 260, (1 - t) ** 2 * -2470 + 2 * t * (1 - t) * -2240 + t * t * -2215) for t in turn_]
    ring_of = lambda r_, b0, b1: along(b0, b1, r_, 40)  # noqa: E731
    start = degrees(np.arctan2(260, -2215)) % 360
    crowd.path("ruta-este", [(0, -(P.RADIUS - 16)), (0, -2480), *ease[1:], *ring_of(hypot(260, 2215), start, start - 176)[1:]], 96, True, 4.0)
    west = [(-x, y) for x, y in ease[1:]]
    crowd.path("ruta-oeste", [(0, -(P.RADIUS - 16)), (0, -2480), *west, *ring_of(hypot(260, 2215), 360 - start, 360 - start + 176)[1:]], 96, True, 4.0)
    b2 = P.ROAD + degrees(asin(P.PASS_ASIDE / s[4]))
    ux, uy = P.polar(P.ROAD, 1.0)
    side = np.array(P.polar(b2, s[4])) - s[4] * cos(radians(b2 - P.ROAD)) * np.array([ux, uy])
    lane = [np.array([ux, uy]) * q + side for q in np.arange(2190, 540, -36.0)]
    crowd.path("ruta-pasos", [(0, -(P.RADIUS - 16)), (0, -2480), *ease[1:-1], *ring_of(2180, start, b2 + 2.2)[1:], *lane], 72, True, 4.0)
    crowd.path("ruta-dentro", [P.polar(b, 1200) for b in np.linspace(P.ROAD + 7, P.ROAD + 353, 90)], 96, True, 4.0)
    for k in range(9):
        way = 1 if k % 2 else -1
        crowd.move("trireme-remo" if k % 3 else "trireme-vela", ("ruta-este", "ruta-oeste")[k % 2], 260.0 + 720.0 * k, way * 26.0, way * 3.4, "trirremes", 0.7 * k, 1.0)
    for k in range(5):
        crowd.move("trireme-remo", "ruta-pasos", 300.0 + 430.0 * k, 0.0, 3.0, "trirremes", 1.3 * k, 1.0)
    for k in range(18):
        way = 1 if k % 3 else -1
        crowd.move(f"ship-mercante-{'ab'[k % 2]}", ("ruta-este", "ruta-oeste")[(k // 2) % 2], 60.0 + 395.0 * k, -way * rng.uniform(14, 28) if k < 4 else way * rng.uniform(60, 170), way * 2.2, "mercaderes", 0.9 * k, rng.uniform(0.92, 1.05))
    for k in range(34):
        way = 1 if k % 2 else -1
        path = ("ruta-este", "ruta-oeste", "ruta-dentro")[k % 3]
        crowd.move(boats[k % 3], path, rng.uniform(650, 5200), way * rng.uniform(40, 210) if k % 3 < 2 else way * rng.uniform(10, 120), way * rng.uniform(1.0, 1.7), "mercaderes", k, rng.uniform(0.9, 1.1))
    # Mercantes amarrados a lo largo del muelle, entre los espigones y los pantalanes.
    b = 146.2
    while b < 236:
        b += rng.uniform(30, 40) / s[5] * 57.3
        if abs(b - 180) < 3.4 or any(abs(b - m) < 1.0 for m, _ in ciudad.MOLES) or any(abs(b - m) < 1.05 for m in jetties) or rng.random() < 0.12:
            continue
        crowd.put(rng.choice(ships), *P.polar(b, s[5] - 7.6), -b + rng.choice([0, 180]) + rng.uniform(-1.5, 1.5), "mercaderes", rng.uniform(0.88, 1.08), 0.0)
        if rng.random() < 0.4:
            crowd.put(rng.choice([*ships, *boats]), *P.polar(b + rng.uniform(-0.1, 0.1), s[5] - 17.4), -b + rng.choice([0, 180]) + rng.uniform(-3, 3), "mercaderes", rng.uniform(0.86, 1.0), 0.0)
    # Barcos fondeados en medio, para que el puerto no se vea vacío.
    for k in range(82):
        b, q = rng.uniform(146, 236) if k < 68 else rng.uniform(236, 494), rng.choice([rng.uniform(2050, 2160), rng.uniform(2300, 2400)])
        if (abs(b - 180) < 2.4 and q > 2100) or any(abs(b - m) < 1.6 for m, _ in ciudad.MOLES) and q > 2340:
            continue
        crowd.put(rng.choice([*ships[:2], *boats, "trireme-quieto" if q < 2150 else "ship-mercante-c"]), *P.polar(b, q), rng.uniform(0, 360), "mercaderes", rng.uniform(0.9, 1.05), 0.0)
    # El muelle grande: puestos, corros, carga y palmeras.
    for k in range(120):
        b = rng.uniform(147, 226)
        if abs(b - 180) < 3.0 or any(abs(b - m) < 0.32 for m, _ in ciudad.MOLES):
            continue
        q = rng.choice([2503.5, 2505.0, 2522.0, 2523.5]) + rng.uniform(-0.8, 0.8)
        kind = rng.choice(["fardos-a", "fardos-b", "fardos-c", "fardos-d", "puesto-a", "puesto-b", "puesto-c", "puesto-d", "gentio-a", "gentio-b", "gentio-c"])
        crowd.put(kind, *P.polar(b, q), 90 - b + rng.uniform(-16, 16) + (90 if kind.startswith("puesto") else 0), "mercaderes", rng.uniform(0.9, 1.15), land["costa"])
    for k in range(70):
        b = rng.uniform(148, 224)
        if abs(b - 180) > 3.0:
            crowd.put(rng.choice(folk), *P.polar(b, rng.uniform(2502, 2526)), None, "mercaderes", 1.0, land["costa"])
    # Los dos muelles del canal, desde el mar hasta el puerto.
    z, c = land["costa"], P.CANAL_SIDE
    for sx in (-1, 1):
        for y in np.arange(-2560, -3000, -39.0):
            if rng.random() < 0.8:
                crowd.put(rng.choice([*ships, "boat-menuda-a"]), sx * (c - 7.4), y + rng.uniform(-4, 4), 90 + rng.choice([0, 180]) + rng.uniform(-1.5, 1.5), "mercaderes", rng.uniform(0.84, 0.98), 0.0)
        for y in np.arange(-2545, -3020, -24.0):
            kind = rng.choice(["fardos-a", "fardos-b", "fardos-c", "fardos-d", "puesto-a", "puesto-b", "puesto-c", "puesto-d", "gentio-a", "gentio-b", "gentio-c"])
            kind = kind.replace("gentio", "corro")  # este muelle se mira de cerca
            crowd.put(kind, sx * (c + rng.uniform(5, 9)), y + rng.uniform(-6, 6), 90 + 90 * sx + rng.uniform(-14, 14) + (90 if kind.startswith("puesto") else 0), "mercaderes", rng.uniform(0.95, 1.2), z)
            crowd.put(rng.choice(folk), sx * (c + rng.uniform(4, 26)), y + rng.uniform(-12, 12), None, "mercaderes", 1.0, z)
        for y in np.arange(-2600, -3000, -92.0):
            crowd.put("grua", sx * (c + 4.0), y, 90 + 90 * sx, "mercaderes", 1.0, z)
        for y in np.arange(-2556, -3016, -23.0):
            if rng.random() < 0.86:
                crowd.put(rng.choice(["palm-puerto-a", "palm-puerto-b", "tree-calle-b"]), sx * (c + 31.0), y + rng.uniform(-2, 2), None, "mercaderes", rng.uniform(0.8, 1.15), z - 0.1)
        flat_path(crowd, f"muelle-canal-{'ab'[sx > 0]}", [(sx * (c + 16), y) for y in (-2540, -2700, -2860, -3010)], z + 0.05, 40)
        crowd.walkers(18, f"muelle-canal-{'ab'[sx > 0]}", ["man-llano-walk", "man-rojo-walk", "woman-azul-walk", "woman-ocre-carry", "man-llano-carry"], "mercaderes", 1.05, (0.5, 8.5))
        for k in range(3):
            crowd.move("cart-carga", f"muelle-canal-{'ab'[sx > 0]}", 40.0 + 150 * k, 5.0 * (-1) ** k, 1.0 * (-1) ** k, "mercaderes", k, 1.0)
    for q in crowd_places(crowd, "mercado"):
        for k in range(7):
            crowd.put(f"gentio-{'abc'[k % 3]}", q[0] + rng.uniform(-26, 26), q[1] + rng.uniform(-18, 18), None, "casas", 1.0, land["costa"])


def quarry(crowd, rng):
    """Canteros, grúas, bloques de tres colores y las barcas que se los llevan."""
    s = P.SHORES[3]
    for k, (b, wide, steps) in enumerate(ciudad.quarry_steps()):
        shelf = [(steps[1] + 2.5, steps[0] - 2.5, ciudad.LAYERS[0][1]), (steps[2] + 2.0, steps[1] - 2.0, ciudad.LAYERS[1][1]), (-24, -6, P.LAND["fuera"])]
        for j, (near, far, z) in enumerate(shelf):
            if far - near < 3:
                continue
            for _ in range(2):
                kind = rng.choice([f"bloques-{'abc'[j]}", "man-llano-work", "man-rojo-work", "man-llano-carry", "man-rojo-work"], p=[0.42, 0.22, 0.14, 0.1, 0.12])
                crowd.put(kind, *P.polar(b + rng.uniform(-0.12, 0.12), s - rng.uniform(near, far)), None, "piedra", 1.0, z)
        if k in (3, 8, 13):
            crowd.put("grua", *P.polar(b, s - steps[0] + 3.0), -90 - b, "piedra", 1.0, ciudad.LAYERS[0][1])
            crowd.put("boat-piedra", *P.polar(b, s - steps[0] - 6.5), -b, "piedra", 1.0, 0.0)
        if k % 5 == 1:
            crowd.put("cart-carga", *P.polar(b, s + 16), -b + rng.uniform(-30, 30), "piedra", 1.0, P.LAND["fuera"])


def crowd_places(crowd, kind):
    return [(q["x"], q["y"]) for q in crowd.city["places"] if q["kind"] == kind]


def fires(crowd):
    """Fuegos de las torres del canal, humo de altares y hornos, vapor de la fuente caliente, gaviotas y brillos."""
    top = P.LAND["costa"] + 37.8
    for sx in (-1, 1):
        at = (sx * (P.CANAL_SIDE + 17.0), -(P.SHORES[5] + 20.0), top)
        crowd.emit("fire", at, "canal", size=3.4, height=6.0, light=0)
        crowd.halo((at[0], at[1], top + 2.5), 17, "#ffb060", "canal")
    ax, ay = P.ALTAR
    crowd.emit("fire", (ax, ay, P.TOP + 7.4), "templo", size=2.6, height=3.6, light=0)
    crowd.emit("smoke", (ax, ay, P.TOP + 10.0), "columna", size=2.4, height=95, wind=(0.35, 0.22), amount=0.7)
    hx, hy = P.SPRINGS["hot"]
    crowd.emit("steam", (hx, hy, P.TOP + 1.5), "fuentes", size=15, height=26, wind=(0.3, 0.2), amount=1.1)
    for (x, y), size in ((P.SPRINGS["cold"], 2.6), (P.SPRINGS["hot"], 2.0)):
        crowd.emit("spray", (x, y, P.TOP + 6.6), "fuentes", size=size, height=5.0)
    rng = np.random.default_rng(5)
    for k in range(9):  # hornos y cocinas de la ciudad
        b, r = rng.uniform(150, 510), rng.uniform(2600, 2900)
        if abs((b - 180 + 180) % 360 - 180) < 4:
            continue
        crowd.emit("smoke", (*P.polar(b, r), 18), "mercaderes", size=2.4, height=rng.uniform(70, 130), wind=(0.45, 0.28), amount=0.55)
    # Destellos donde el sol da de frente en los muros y en el templo. Pocos y pequeños: el metal ya brilla solo.
    for name, color, size, spots in (("oricalco", "#ff8a4a", 13, (188, 206)), ("bronce", "#ffc27a", 14, (184, 200)), ("estano", "#eaf2ff", 11, (193,))):
        r, high, _ = P.WALLS[name]
        for b in spots:
            crowd.halo((*P.polar(b, r + 4.5), BASE[name] + high * 0.9), size, color, f"muro-{name}")
    cx, cy = P.TEMPLE["at"]
    crowd.halo((cx, cy - P.TEMPLE["long"] / 2 - 2, P.TOP + P.TEMPLE["top"] + 7), 11, "#ffe0a0", "templo")


def gulls(crowd):
    life.add("gull-puerto", lambda: life.bird(1.9, (228, 228, 224), (206, 210, 212), 2), 0.6)
    for k, (cx, cy, rx, ry, z) in enumerate(((60, -2300, 150, 90, 34), (-460, -2200, 190, 110, 46), (700, -2150, 170, 120, 40))):
        t = np.linspace(0, 2 * pi, 40)
        crowd.air(f"gaviotas-{k}", [(cx + rx * cos(a), cy + ry * sin(a), z + 7 * sin(2 * a + k)) for a in t], 22)
        for j in range(6):
            crowd.move("gull-puerto", f"gaviotas-{k}", 71.0 * j + 20 * k, -14 + 6 * j, 7.4, "mercaderes", 1.1 * j, 1.0)


def fill(crowd, city):
    rng = np.random.default_rng(17)
    crowd.city = city
    walls(crowd)
    trees(crowd, rng)
    acropolis(crowd, rng)
    gardens(crowd, city, rng)
    racetrack(crowd, rng)
    roads(crowd, rng)
    harbour(crowd, rng)
    quarry(crowd, rng)
    fires(crowd)
    gulls(crowd)
