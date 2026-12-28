"""Modelos propios de Akrotiri que se repiten: ventanas y puertas, vasijas, muebles, gente, barcos, animales y plantas.

    Blender -b --factory-startup -P blender/comun/muestrario.py -- ventana-a pithos-a ship-flota --place blender/santorini --out data/santorini/modelos.png

Cada uno tiene la base en el origen y mira hacia +X. La ropa, los barcos y las vasijas siguen las pinturas y los
hallazgos [D16]; las medidas que allí no vienen son elección nuestra.
"""

from math import cos, pi, sin

import numpy as np

from comun import life
from comun.life import limb, person, ring, vec
from comun.shapes import Part, glowing, srgb

TUFF, WOOD, DARK = srgb(218, 204, 176), srgb(124, 90, 60), srgb(38, 30, 26)
CLAY, PALE, REED, ROPE = srgb(184, 124, 84), srgb(212, 184, 142), srgb(186, 160, 106), srgb(168, 144, 102)
WHITE, BLUE, OCHRE, RED = srgb(236, 230, 214), srgb(70, 106, 146), srgb(206, 154, 68), srgb(166, 64, 46)
SAFFRON = srgb(232, 176, 52)
SKIN_M, SKIN_W = srgb(150, 92, 62), srgb(214, 168, 132)
add = life.add


# --- Ventanas, puertas y vigas ------------------------------------------------------------------------
def plate(p, x, y0, y1, z0, z1, color):
    """Cara plana que mira hacia +X."""
    p.add([(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], [(0, 1, 2, 3)], color)


def bar(p, y0, y1, z0, z1, x0, x1, color, faces="flrt"):
    """Listón pegado al muro. `faces` dice qué caras lleva: frente, izquierda, derecha y encima."""
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    all_of = {"f": (4, 6, 7, 5), "l": (0, 4, 5, 1), "r": (6, 2, 3, 7), "t": (5, 7, 3, 1), "b": (0, 2, 6, 4)}
    p.add(v, [all_of[k] for k in faces], color)


def window(wide=0.95, high=1.12, lights=1, cross=True, seed=0):
    p = Part()
    rng = np.random.default_rng(seed)
    tone = lambda c: tuple(np.array(c) * rng.uniform(0.9, 1.06))  # noqa: E731
    w = wide / 2
    plate(p, 0.012, -w, w, 0, high, DARK)
    for s in (-1, 1):
        bar(p, s * w - 0.15 * (s < 0), s * w + 0.15 * (s > 0), 0, high, 0, 0.07, tone(TUFF), "fr" if s < 0 else "fl")
    bar(p, -w - 0.26, w + 0.26, high, high + 0.18, 0, 0.09, tone(TUFF), "ft")
    bar(p, -w - 0.22, w + 0.22, -0.13, 0, 0, 0.12, tone(TUFF), "ft")
    for k in range(1, lights):
        y = -w + wide * k / lights
        bar(p, y - 0.06, y + 0.06, 0, high, 0, 0.06, WOOD, "f")
    if cross:
        for k in range(lights):
            y = -w + wide * (k + 0.5) / lights
            bar(p, y - 0.025, y + 0.025, 0, high, 0, 0.035, WOOD, "f")
        bar(p, -w, w, high * 0.55, high * 0.55 + 0.05, 0, 0.032, WOOD, "f")
    return p


def door(open_=True, tone=WOOD):
    p = Part()
    plate(p, 0.012, -0.5, 0.5, 0, 2.02, DARK)
    for s in (-1, 1):
        bar(p, s * 0.5 - 0.17 * (s < 0), s * 0.5 + 0.17 * (s > 0), 0, 2.02, 0, 0.08, TUFF, "flr")
    bar(p, -0.8, 0.8, 2.02, 2.24, 0, 0.11, TUFF, "flrt")
    bar(p, -0.72, 0.72, -0.1, 0.07, 0, 0.3, srgb(176, 162, 140), "flrt")
    c, s = (0.5, 0.86) if open_ else (1.0, 0.0)
    for k in range(5):  # hoja de tablas, entreabierta
        a, b = 0.98 * k / 5, 0.98 * (k + 1) / 5 - 0.012
        q = [(0.03 + 0.4 * r * s, 0.49 - r * c, z) for r, z in ((a, 0.08), (b, 0.08), (b, 1.98), (a, 1.98))]
        p.add(q, [(3, 2, 1, 0)], tuple(np.array(tone) * (0.86 + 0.1 * (k % 3))))
    return p


def beams():
    p = Part()
    for k in range(4):
        y = -1.05 + 0.7 * k
        bar(p, y - 0.08, y + 0.08, 0, 0.17, 0, 0.27, tuple(np.array(WOOD) * (0.85 + 0.12 * (k % 3))), "flr")
    return p


for _k, _n in enumerate("ab"):
    add(f"puerta-{_n}", lambda k=_k: door(k == 0, WOOD if k == 0 else srgb(104, 72, 50)), 1.4)
add("ventana-a", lambda: window(0.92, 1.12, 1, True, 1), 1.2)
add("ventana-b", lambda: window(1.7, 1.15, 2, True, 2), 1.2)
add("ventana-c", lambda: window(0.55, 0.5, 1, False, 3), 0.7)
add("vigas", beams, 0.1)


# --- Vasijas y cosas de casa -----------------------------------------------------------------------------
def pithos(tall=1.25, tone=CLAY, sides=10, lid=False, bands=True, fine=False):
    """Tinaja con cordones en relieve y, a veces, su tapa de piedra. `fine` es para las que se ven de cerca."""
    p = Part()
    if fine:
        z = np.array([0, 0.10, 0.24, 0.38, 0.42, 0.46, 0.58, 0.68, 0.76, 0.80, 0.84, 0.92, 0.955, 1.0])
        r = np.interp(z, [0, 0.12, 0.30, 0.45, 0.58, 0.70, 0.80, 0.90, 0.95, 1.0], [0.20, 0.285, 0.372, 0.428, 0.45, 0.436, 0.40, 0.315, 0.272, 0.33])
        cord = [4, 9] if bands else []
        r[cord] += 0.016
        t = np.arange(sides) / sides * 2 * pi
        rows = [[tuple(np.array(tone) * (0.66 if i in cord or i + 1 in cord else 0.94) * (1 + 0.03 * sin(3 * u))) for u in t] for i in range(len(z) - 1)]
        p.sheet([np.c_[a * tall * np.cos(t), a * tall * np.sin(t), np.full(sides, h * tall)] for h, a in zip(z, r)], rows, closed=True)
        if lid:
            p.lathe([(0.35 * tall, tall), (0.36 * tall, tall + 0.03), (0.33 * tall, tall + 0.055)], (0, 0, 0), sides, srgb(150, 144, 136))
        else:
            inner = [np.c_[a * tall * np.cos(t), a * tall * np.sin(t), np.full(sides, h * tall)] for a, h in ((0.33, 1.0), (0.295, 0.995), (0.25, 0.90))]
            p.sheet(inner, tone, closed=True)
            p.add(inner[-1], [tuple(range(sides))], tuple(np.array(tone) * 0.16))
        return p
    shape = [(0.20, 0), (0.37, 0.30), (0.45, 0.58), (0.41, 0.79), (0.27, 0.94), (0.33, 1.0)]
    k = tall
    colors = [[tuple(np.array(tone) * (0.92 + 0.02 * ((i * 3 + j) % 4) if not (bands and i in (1, 3)) else np.array(tone) * 0.62)) for j in range(sides)] for i in range(len(shape) - 1)]
    t = np.arange(sides) / sides * 2 * pi
    p.sheet([np.c_[r * k * np.cos(t), r * k * np.sin(t), np.full(sides, z * k)] for r, z in shape], colors, closed=True)
    inner = [np.c_[r * k * np.cos(t), r * k * np.sin(t), np.full(sides, z * k)] for r, z in ((0.33, 1.0), (0.24, 0.92))]
    if lid:
        p.lathe([(0.35 * k, k), (0.35 * k, k + 0.05)], (0, 0, 0), sides, srgb(150, 144, 136))
    else:
        p.sheet(inner, tone, closed=True)
        p.add(inner[-1], [tuple(range(sides))], tuple(np.array(tone) * 0.18))
    return p


def pot(p, at, r, h, tone, kind=0, sides=6, turn=0.0):
    """Vasija pequeña: jarra, cuenco o taza."""
    shapes = [[(0.5, 0), (0.95, 0.42), (0.4, 0.82), (0.5, 1.0)], [(0.35, 0), (0.75, 0.45), (1.0, 1.0)], [(0.55, 0), (0.72, 0.5), (0.78, 1.0)]]
    t = np.arange(sides) / sides * 2 * pi + turn
    p.sheet([np.c_[at[0] + a * r * np.cos(t), at[1] + a * r * np.sin(t), np.full(sides, at[2] + z * h)] for a, z in shapes[kind]],
            tone, closed=True)
    a, z = shapes[kind][-1]
    p.add(np.c_[at[0] + a * r * np.cos(t), at[1] + a * r * np.sin(t), np.full(sides, at[2] + z * h - 0.01)], [tuple(range(sides))], tuple(np.array(tone) * 0.3))


def crockery(seed=0, shelf=True):
    """Vasijas sin usar, ordenadas por clases, en el suelo y en una balda."""
    p, rng = Part(), np.random.default_rng(seed)
    tones = [PALE, CLAY, srgb(222, 200, 164), srgb(196, 142, 98)]
    if shelf:
        for z in (0.55, 1.02):
            p.box((0, 0, z), (0.42, 2.0, 0.05), 0, 1, WOOD)
        for y in (-0.94, 0.94):
            p.box((0, y, 0), (0.36, 0.07, 1.05), 0, 1, tuple(np.array(WOOD) * 0.8))
    for level, (z, n, r, h) in enumerate([(0, 6, 0.13, 0.30), (0.60, 8, 0.09, 0.2), (1.07, 8, 0.085, 0.14)] if shelf else [(0, 7, 0.13, 0.3)]):
        kind, tone = [(0, 1, 2)[(seed + level) % 3], tones[(seed + level) % 4]]
        for row in (-0.1, 0.1):
            for k in range(n):
                pot(p, (row + rng.normal(0, 0.008), -0.86 + 1.72 * (k + 0.5) / n, z), r * rng.uniform(0.92, 1.05), h, tuple(np.array(tone) * rng.uniform(0.88, 1.08)), kind, 5)
    return p


def tripods(seed=0):
    """Montón de ollas de tres patas."""
    p, rng = Part(), np.random.default_rng(seed)
    for k in range(11):
        a, far = rng.uniform(0, 2 * pi), 0.72 * rng.uniform(0, 1) ** 0.6
        x, y, z = far * cos(a), far * sin(a) * 1.1, 0.34 * max(0, 1 - far / 0.6) * (k % 2)
        r, tone = rng.uniform(0.15, 0.21), tuple(np.array(srgb(142, 92, 66)) * rng.uniform(0.7, 1.15))
        for j in range(3):
            b = 2 * pi * j / 3 + a
            limb(p, vec(x + r * 0.85 * cos(b), y + r * 0.85 * sin(b), z), vec(x + r * 0.75 * cos(b), y + r * 0.75 * sin(b), z + 0.18), 0.025, 0.035, tone, 3)
        pot(p, (x, y, z + 0.13), r, 0.24, tone, 1, 7, a)
    return p


def bronzes():
    """Jarra, cuencos y sartén de bronce."""
    p, tone = Part(), srgb(188, 132, 62)
    pot(p, (0, 0, 0), 0.17, 0.42, tone, 0, 9)
    pot(p, (0.38, 0.12, 0), 0.22, 0.14, tuple(np.array(tone) * 1.1), 1, 9)
    pot(p, (0.1, -0.42, 0), 0.19, 0.12, tuple(np.array(tone) * 0.85), 1, 9)
    pot(p, (-0.3, 0.3, 0), 0.13, 0.3, tuple(np.array(tone) * 0.95), 0, 8)
    return p


def loom():
    """Telar de pesas: la tela cuelga y las pesas de barro tensan los hilos."""
    p = Part()
    for y in (-0.75, 0.75):
        limb(p, vec(0.18, y, 0), vec(-0.12, y, 1.95), 0.045, 0.04, WOOD, 5)
    p.tube([(-0.1, -0.9, 1.9), (-0.1, 0.9, 1.9)], 0.05, 6, WOOD)
    g = lambda s: (0.1 - 0.2 * s, 0.35 + 1.52 * s)  # noqa: E731
    bands = [WHITE, BLUE, WHITE, RED, OCHRE, WHITE]
    for k in range(6):
        (x0, z0), (x1, z1) = g(0.42 + 0.095 * k), g(0.42 + 0.095 * (k + 1))
        q = [(x0, -0.62, z0), (x0, 0.62, z0), (x1, 0.62, z1), (x1, -0.62, z1)]
        p.add(q, [(0, 1, 2, 3), (3, 2, 1, 0)], bands[k])
    for k in range(9):
        y, (x0, z0), (x1, z1) = -0.58 + 0.145 * k, g(0.0), g(0.42)
        p.add([(x0, y - 0.012, z0), (x0, y + 0.012, z0), (x1, y + 0.03, z1), (x1, y - 0.03, z1)], [(0, 1, 2, 3), (3, 2, 1, 0)], PALE)
        p.box((x0, y, z0 - 0.1), (0.05, 0.1, 0.11), 0, 0.85, CLAY)
    return p


def bed():
    p = Part()
    for x in (-0.82, 0.82):
        for y in (-0.36, 0.36):
            p.box((x, y, 0), (0.08, 0.08, 0.42), 0, 1, WOOD)
    p.box((0, 0, 0.3), (1.72, 0.8, 0.08), 0, 1, tuple(np.array(WOOD) * 1.2))
    p.box((0, 0, 0.38), (1.6, 0.68, 0.05), 0, 0.96, srgb(206, 178, 134))
    return p


def basket(seed=0, load=None):
    p = Part()
    p.lathe([(0.17, 0), (0.26, 0.18), (0.27, 0.32)], (0, 0, 0), 7, REED)
    p.blob((0, 0, 0.29), (0.24, 0.24, 0.11), 0.2, seed, load or srgb(116, 82, 104), 2, 7)
    return p


def drying(seed=0):
    """Estera en el techo con higos o grano puestos a secar."""
    p, rng = Part(), np.random.default_rng(seed)
    p.box((0, 0, 0), (2.2, 1.5, 0.035), 0, 1, (REED, srgb(200, 178, 126))[seed % 2])
    tone = (srgb(98, 62, 66), srgb(222, 184, 104))[seed % 2]
    if seed % 2:
        p.blob((0, 0, 0.03), (0.85, 0.5, 0.13), 0.2, seed, tone, 3, 9)
    else:
        for k in range(24):
            x, y, r = rng.uniform(-0.95, 0.95), rng.uniform(-0.6, 0.6), rng.uniform(0.045, 0.07)
            p.add([(x - r, y, 0.035), (x, y - r, 0.035), (x + r, y, 0.035), (x, y + r, 0.035), (x, y, 0.035 + 1.3 * r)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], tuple(np.array(tone) * rng.uniform(0.7, 1.4)))
    return p


def pergola(seed=0):
    """Sombra de cañas sobre cuatro palos."""
    p, rng = Part(), np.random.default_rng(seed)
    for x in (-1.4, 1.4):
        for y in (-1.0, 1.0):
            limb(p, vec(x, y, 0), vec(x, y, 2.15), 0.055, 0.05, WOOD, 4)
        p.tube([(x, -1.3, 2.15), (x, 1.3, 2.15)], 0.045, 3, WOOD, caps=False)
    for k in range(11):
        y = -1.2 + 2.4 * k / 10
        p.box((rng.normal(0, 0.05), y, 2.2 + rng.uniform(0, 0.03)), (3.3, 0.205, 0.03), rng.normal(0, 1.0), 1, tuple(np.array(REED) * rng.uniform(0.75, 1.15)), bottom=True)
    return p


def ladder():
    p = Part()
    for y in (-0.22, 0.22):
        limb(p, vec(0.65, y, 0), vec(0, y, 2.6), 0.035, 0.03, WOOD, 4)
    for k in range(8):
        s = (k + 0.6) / 8.4
        p.tube([(0.65 * (1 - s), -0.25, 2.6 * s), (0.65 * (1 - s), 0.25, 2.6 * s)], 0.022, 3, WOOD)
    return p


def bench():
    p = Part()
    p.box((0, 0, 0), (0.42, 1.6, 0.42), 0, 0.98, srgb(190, 178, 156))
    return p


def firewood(seed=0):
    p, rng = Part(), np.random.default_rng(seed)
    for level, n in enumerate((4, 3, 2)):
        for k in range(n):
            y, z = (k - (n - 1) / 2) * 0.22, 0.1 + 0.185 * level
            p.tube([(-0.5 + rng.normal(0, 0.04), y, z), (0.5 + rng.normal(0, 0.04), y, z)], 0.105, 5, tuple(np.array(srgb(138, 108, 80)) * rng.uniform(0.7, 1.1)))
    return p


def ingots():
    """Lingotes de cobre con las cuatro puntas salidas."""
    p = Part()
    for k in range(5):
        a = 0.1 * (-1) ** k
        q = [(-0.32, -0.24), (0, -0.15), (0.32, -0.24), (0.32, 0.24), (0, 0.15), (-0.32, 0.24)]
        p.prism([(x * cos(a) - y * sin(a), x * sin(a) + y * cos(a)) for x, y in q], 0.05 * k, 0.05 * k + 0.042, tuple(np.array(srgb(176, 104, 66)) * (0.85 + 0.08 * (k % 3))))
    return p


def nets():
    """Redes puestas a secar en una vara."""
    p = Part()
    for y in (-1.6, 1.6):
        limb(p, vec(0, y, 0), vec(0, y, 1.6), 0.05, 0.04, WOOD, 4)
    p.tube([(0, -1.8, 1.55), (0, 1.8, 1.55)], 0.035, 4, WOOD)
    g = [[(s * (0.05 + 0.28 * v) + 0.03 * sin(u * 9), u * 1.5, 1.56 - 1.15 * v + 0.10 * sin(u * 5 + s)) for u in np.linspace(-1, 1, 9)] for s, v in ((-1, 1), (-1, 0.5), (0, 0), (1, 0.5), (1, 1))]
    tones = [[tuple(np.array(srgb(140, 126, 96)) * (0.7 + 0.35 * ((i + j) % 2))) for j in range(8)] for i in range(4)]
    p.sheet(g, tones)
    p.sheet(np.array(g) - [0, 0, 0.01], srgb(110, 98, 76), flip=True)
    return p


def swatch(tone=WHITE, wide=1.6):
    """Tela o toldo que sale de un muro, sostenido por dos palos."""
    p = Part()
    g = [[(0.02 + 1.75 * s, u * wide, 2.35 - 0.42 * s - 0.10 * (1 - u * u) * sin(pi * s)) for u in np.linspace(-1, 1, 7)] for s in np.linspace(0, 1, 5)]
    stripes = [[tone if j % 2 else tuple(np.array(tone) * 0.5 + np.array(WHITE) * 0.5) for j in range(6)] for _ in range(4)]
    p.sheet(g, stripes)
    p.sheet(np.array(g) - [0, 0, 0.02], tuple(np.array(tone) * 0.6), flip=True)
    for y in (-wide * 0.96, wide * 0.96):
        limb(p, vec(1.72, y, 0), vec(1.72, y, 1.95), 0.04, 0.035, WOOD, 4)
    return p


def washing(seed=0):
    """Telas recién teñidas, puestas a secar en una cuerda."""
    p, rng = Part(), np.random.default_rng(seed)
    for y in (-1.7, 1.7):
        limb(p, vec(0, y, 0), vec(0, y, 1.95), 0.045, 0.035, WOOD, 4)
    drop = lambda y: 1.9 - 0.10 * cos(y / 1.7 * pi / 2)  # noqa: E731
    p.tube([(0, y, drop(y)) for y in np.linspace(-1.7, 1.7, 7)], 0.012, 3, ROPE, caps=False)
    tones = [(SAFFRON, WHITE, RED), (BLUE, SAFFRON, WHITE), (RED, BLUE, PALE)][seed % 3]
    for k, y in enumerate((-1.08, 0.02, 1.1)):
        w, tall, bow = rng.uniform(0.42, 0.52), rng.uniform(1.0, 1.35), rng.uniform(-0.12, 0.12)
        g = [[(bow * v * v + 0.05 * v * sin(9 * u + k), y + u * w, drop(y + u * w) - tall * v) for u in (-1, -0.34, 0.34, 1)] for v in (0, 0.5, 1)]
        shades = [[tuple(np.array(tones[k]) * (1.0, 0.86, 0.95)[(j + k) % 3]) for j in range(3)] for i in range(2)]
        p.sheet(g, shades)
        p.sheet(np.array(g) - [0.012, 0, 0], shades, flip=True)
    return p


add("pithos-a", pithos, 1.5)
add("tinaja-a", lambda: pithos(1.25, CLAY, 18, fine=True), 1.5)
add("tinaja-b", lambda: pithos(0.95, PALE, 16, True, fine=True), 1.2)
add("tinaja-c", lambda: pithos(1.1, srgb(196, 146, 100), 18, False, False, True), 1.35)
add("pithos-b", lambda: pithos(0.95, PALE, 9, True), 1.2)
add("pithos-c", lambda: pithos(1.1, srgb(196, 146, 100), 9, False, False), 1.35)
for _k in range(3):
    add(f"vasijas-{'abc'[_k]}", lambda k=_k: crockery(k), 1.5)
add("vasijas-suelo", lambda: crockery(5, False), 0.6)
add("ollas", tripods, 0.9)
add("bronces", bronzes, 0.7)
add("telar", loom, 1.5)
add("cama", bed, 0.8)
add("canasto-a", basket, 0.6)
add("canasto-b", lambda: basket(1, srgb(206, 176, 104)), 0.6)
add("estera-a", lambda: drying(0), 0.4)
add("estera-b", lambda: drying(1), 0.4)
add("pergola", pergola, 2.6)
add("escala", ladder, 1.4)
add("poyo", bench, 0.8)
add("lenero", firewood, 0.8)
add("lingotes", ingots, 0.5)
add("redes", nets, 1.8)
for _k in range(3):
    add(f"tendido-{'abc'[_k]}", lambda k=_k: washing(k), 2.0)
add("lona-a", lambda: swatch(BLUE), 2.6)
add("lona-b", lambda: swatch(OCHRE, 1.35), 2.6)
add("lona-c", lambda: swatch(RED, 1.35), 2.6)


# --- Gente ------------------------------------------------------------------------------------------------
def lady(pose="walk", tones=(BLUE, WHITE, OCHRE), bodice=WHITE, seed=0, load=None):
    """Mujer con vestido largo y cerrado, falda de volantes y el pelo recogido, como en las pinturas."""
    p = person(pose, "gown", seed, SKIN_W, bodice, srgb(30, 24, 24), load)
    if pose in ("walk", "stand", "carry", "dance"):
        for k, (z, r) in enumerate(((0.08, 0.265), (0.33, 0.235), (0.57, 0.205))):
            p.sheet([ring(vec(0, 0, z), r, r * 0.95, 8), ring(vec(0, 0, z + 0.25), r - 0.062, r * 0.95 - 0.062, 8)], tones[k % len(tones)], closed=True)
        p.sheet([ring(vec(0, 0, 0.93), 0.158, 0.178, 8), ring(vec(0.005, 0, 1.0), 0.152, 0.175, 8)], RED, closed=True)
    limb(p, vec(-0.09, 0, 1.62), vec(-0.17, 0.02, 1.18), 0.055, 0.02, srgb(30, 24, 24), 4)  # trenza
    return p


def rower(p, at, side, seed):
    """Quien rema con pala: solo lo que asoma por la borda."""
    x, y, z = at
    skin = tuple(np.array(SKIN_M) * (0.85 + 0.1 * (seed % 4)))
    hip, chest = vec(x, y, z), vec(x + 0.14, y + side * 0.10, z + 0.44)
    p.sheet([ring(hip, 0.14, 0.15, 5), ring(hip + vec(0.02, 0, 0.12), 0.13, 0.14, 5)], WHITE, closed=True)
    p.sheet([ring(hip + vec(0.02, 0, 0.1), 0.115, 0.14, 5), ring(chest, 0.11, 0.18, 5), ring(chest + vec(0.02, 0, 0.13), 0.04, 0.06, 5)], skin, closed=True)
    head = chest + vec(0.06, side * 0.02, 0.25)
    p.blob(head, (0.10, 0.09, 0.12), 0, 1, skin, 3, 5)
    p.blob(head + vec(-0.02, 0, 0.03), (0.11, 0.105, 0.115), 0, 2, srgb(34, 27, 24), 3, 5)
    grip, blade = chest + vec(0.20, side * 0.10, 0.06), vec(x + 0.44, y + side * 0.78, -0.18)
    for a in (-0.1, 0.12):
        limb(p, chest + vec(0.02, a, 0.05), grip + (blade - grip) * (0.02 if a < 0 else 0.22), 0.04, 0.03, skin, 3)
    p.tube([grip + (grip - blade) * 0.08, blade], 0.022, 3, WOOD, caps=False)
    d = (blade - grip) / np.linalg.norm(blade - grip)
    q = [blade - d * 0.05 + vec(0, 0, 0), blade + d * 0.18 + vec(0.09, 0, 0), blade + d * 0.46, blade + d * 0.18 - vec(0.09, 0, 0)]
    p.add(q, [(0, 1, 2, 3), (3, 2, 1, 0)], WOOD)


def child(seed=0):
    p = Part()
    p.join(person("walk", "tunic", seed, SKIN_M if seed % 2 else SKIN_W, (srgb(226, 214, 188), OCHRE)[seed % 2]), scale=0.68)
    return p


life.folk("man-lino", ["walk", "stand", "carry", "pull", "staff"], "kilt", [SKIN_M, srgb(138, 84, 56), srgb(162, 104, 72)], cloth=WHITE)
life.folk("man-azul", ["walk", "stand"], "kilt", SKIN_M, cloth=BLUE)
life.folk("man-ocre", ["walk", "stand", "carry"], "kilt", srgb(142, 88, 60), cloth=OCHRE)
life.folk("man-bata", ["walk", "stand"], "robe", SKIN_M, cloth=srgb(242, 238, 226))
add("man-work-a", lambda: person("work", "kilt", 0, SKIN_M, WHITE), 2.1)
add("man-work-b", lambda: person("work", "tunic", 1, srgb(142, 88, 60), srgb(206, 190, 158)), 2.1)
add("man-sit", lambda: person("sit", "robe", 1, SKIN_M, WHITE), 1.6)
add("woman-azul-walk", lambda: lady("walk", (BLUE, WHITE, OCHRE), WHITE, 0), 2.2)
add("woman-roja-walk", lambda: lady("walk", (RED, WHITE, BLUE), srgb(232, 206, 150), 1), 2.2)
add("woman-ocre-stand", lambda: lady("stand", (OCHRE, RED, WHITE), srgb(214, 222, 226), 2), 2.2)
add("woman-azul-stand", lambda: lady("stand", (WHITE, BLUE, WHITE), srgb(236, 214, 170), 1), 2.2)
add("woman-carga", lambda: lady("carry", (OCHRE, WHITE, BLUE), WHITE, 2), 2.7)
add("woman-cesta", lambda: lady("carry", (BLUE, OCHRE, WHITE), srgb(236, 214, 170), 1), 2.7)
add("woman-sit", lambda: lady("sit", (), srgb(224, 190, 128), 1), 1.6)
add("child-a", lambda: child(0), 1.5)
add("child-b", lambda: child(1), 1.5)


# --- Barcos -----------------------------------------------------------------------------------------------
def stripe(p, rim, drop, high, tone, sign=False):
    """Banda pintada a lo largo de la borda."""
    for side in (-1, 1):
        g = [[(x, side * (h + 0.035), z - drop - high) for x, h, z in rim], [(x, side * (h + 0.045), z - drop) for x, h, z in rim]]
        n = len(rim) - 1
        tones = [[tone if not sign or j % 2 else WHITE for j in range(n)]]
        p.sheet(g, tones, flip=side > 0)


def fleet(length=22.0, beam=3.9, pairs=17, sail=False, seed=0):
    """Barco largo del friso de la flota: remeros con pala, toldo con pasajeros, cabina en la popa y guirnaldas."""
    tone = srgb(176, 132, 86)
    p, rim = life.hull(length, beam, 2.1, 0.95, 19, 9, tone, 0.75)
    at = lambda x, k: float(np.interp(x, [q[0] for q in rim], [q[k] for q in rim]))  # noqa: E731
    stripe(p, rim[1:-1], 0.10, 0.30, (BLUE, OCHRE)[seed % 2], True)
    stripe(p, rim[1:-1], 0.42, 0.10, RED)
    # Proa muy larga y adorno en la punta.
    tip = rim[-1]
    p.tube([(tip[0] - 0.5, 0, tip[2] - 0.35), (tip[0] + 1.1, 0, tip[2] + 0.55), (tip[0] + 2.5, 0, tip[2] + 1.6)], [0.16, 0.10, 0.05], 5, tone)
    p.blob((tip[0] + 2.5, 0, tip[2] + 1.65), 0.2, 0.1, 1, OCHRE, 3, 6)
    deck = 0.62
    if not sail:
        for k in range(pairs):
            x = -length * 0.27 + length * 0.60 * k / (pairs - 1)
            for side in (-1, 1):
                rower(p, (x, side * (at(x, 1) - 0.22), deck + 0.12), side, k + (side > 0))
    # Toldo en medio, sobre postes, con pasajeros sentados.
    x0, x1, wide, top = -length * 0.17, length * 0.20, beam * 0.27, deck + 2.05
    if not sail:
        for x in np.linspace(x0, x1, 5):
            for side in (-1, 1):
                p.tube([(x, side * wide, deck), (x, side * wide, top)], 0.035, 4, WOOD, caps=False)
        g = [[(x, y * wide * 1.15, top + 0.14 - 0.16 * y * y) for x in np.linspace(x0 - 0.3, x1 + 0.3, 9)] for y in np.linspace(-1, 1, 4)]
        cloth = [[(WHITE, (BLUE, RED)[seed % 2])[j % 2] for j in range(8)] for _ in range(3)]
        p.sheet(g, cloth, flip=True)
        p.sheet(np.array(g) - [0, 0, 0.03], srgb(196, 178, 146))
        for k in range(6):
            p.join(person("sit", "robe", k, SKIN_M, (WHITE, srgb(224, 206, 170))[k % 2]), (x0 + 0.9 + 1.2 * k, 0.22 * (-1) ** k, deck - 0.12), 180 * (k % 2))
    # Cabina de la popa: biombo de pieles con quien manda dentro.
    x = -length * 0.36
    z = at(x, 2) - 0.25
    for a, b in (((-0.55, -0.6), (-0.55, 0.6)), ((-0.55, -0.6), (0.5, -0.6)), ((-0.55, 0.6), (0.5, 0.6))):
        q = [(x + a[0], a[1], z), (x + b[0], b[1], z), (x + b[0], b[1], z + 1.15), (x + a[0], a[1], z + 1.15)]
        p.add(q, [(0, 1, 2, 3), (3, 2, 1, 0)], (srgb(204, 186, 158), srgb(150, 96, 66))[a[1] != b[1] and 1 or 0])
    p.join(person("stand", "robe", 0, SKIN_M, WHITE), (x, 0, z))
    x = -length * 0.44
    p.join(person("stand", "kilt", 1, SKIN_M, WHITE), (x + 0.1, 0.25, at(x, 2) - 0.45))
    p.tube([(x + 0.5, 0.4, at(x, 2) + 0.75), (x - 1.3, 1.15, -0.5)], 0.05, 4, WOOD, caps=False)
    # Mástil, con vela o con guirnaldas.
    x, tall = length * 0.02, length * (0.42 if sail else 0.32)
    p.tube([(x, 0, deck), (x, 0, deck + tall)], [0.13, 0.07], 6, WOOD)
    if sail:
        w, low, high = beam * 1.25, deck + tall * 0.18, deck + tall * 0.94
        g = [[(x + 0.15 + 0.95 * sin(pi * min(v * 0.8 + 0.1, 1)) * cos(u * pi / 2), u * w, low + (high - low) * v) for u in np.linspace(-1, 1, 9)] for v in np.linspace(0, 1, 7)]
        cloth = [[tuple(np.array(srgb(226, 208, 170)) * (0.93 + 0.08 * (j % 2))) for j in range(8)] for _ in range(6)]
        p.sheet(g, cloth)
        p.sheet(np.array(g) - [0.07, 0, 0], srgb(200, 180, 142), flip=True)
        for z in (low, high):
            p.tube([(x + 0.12, -w * 1.05, z), (x + 0.12, w * 1.05, z)], 0.06, 5, WOOD)
        for k in range(3):
            p.join(person("stand", "kilt", k, SKIN_M, WHITE), (length * (0.12 + 0.09 * k), 0.4 * (-1) ** k, deck - 0.1), 90 * k)
    for end in (-0.47, 0.49):
        a, b = vec(x, 0, deck + tall * 0.97), vec(length * end, 0, at(length * end, 2) + 0.1)
        p.tube([a, b], 0.018, 3, ROPE, caps=False)
        for k in range(1, 9) if not sail else ():
            q = a + (b - a) * k / 9
            p.blob(q - vec(0, 0, 0.08), 0.13, 0.1, k, (RED, OCHRE, BLUE)[k % 3], 2, 4)
    return p


def fishing(seed=0, people=True):
    """Barca pequeña con su pescador, o vacía en la arena."""
    tone = (srgb(168, 124, 82), srgb(120, 88, 62))[seed % 2]
    p, rim = life.hull(6.6, 1.7, 0.75, 0.5, 11, 7, tone, 0.35)
    stripe(p, rim[1:-1], 0.06, 0.14, (BLUE, RED)[seed % 2])
    for x in (-1.5, 0.1, 1.6):
        p.box((x, 0, 0.18), (0.24, 1.35, 0.06), 0, 1, WOOD, bottom=True)
    if people:
        p.join(person("row", "kilt", 1, SKIN_M, WHITE), (-0.3, 0, -0.28), 180)
        p.join(person("stand", "kilt", 0, SKIN_M, WHITE), (1.9, 0, 0.12), 0)
        for side in (-1, 1):
            p.tube([(-0.9, side * 0.3, 0.75), (-0.75, side * 0.85, 0.66), (-1.1, side * 2.5, -0.15)], 0.03, 3, WOOD, caps=False)
    else:
        p.tube([(-2.0, 0.3, 0.34), (1.8, -0.2, 0.34)], 0.03, 4, WOOD)
        p.blob((-2.1, 0, 0.3), (0.5, 0.4, 0.2), 0.2, 3, srgb(150, 136, 104), 3, 7)
    return p


add("ship-flota-a", lambda: fleet(seed=0), 6.5)
add("ship-flota-b", lambda: fleet(seed=1), 6.5)
add("ship-vela", lambda: fleet(17.0, 4.0, 0, True, 1), 8.0)
add("varado-largo", lambda: tipped(beached(), 5.4), 3.6)
add("boat-pesca-a", lambda: fishing(0), 2.6)
add("boat-pesca-b", lambda: fishing(1), 2.6)
add("varada-a", lambda: tipped(fishing(0, False), 5.4, 11), 1.5)
add("varada-b", lambda: tipped(fishing(1, False), 5.4, -13), 1.5)


def tipped(part, pitch, roll=0.0):
    """Inclina un modelo: la proa hacia abajo y un poco de lado, como queda un barco en la arena."""
    a, b = np.radians(pitch), np.radians(roll)
    v = np.vstack(part.v)
    v = np.c_[v[:, 0], v[:, 1] * cos(b) - v[:, 2] * sin(b), v[:, 1] * sin(b) + v[:, 2] * cos(b)]
    part.v = [np.c_[v[:, 0] * cos(a) + v[:, 2] * sin(a), v[:, 1], -v[:, 0] * sin(a) + v[:, 2] * cos(a)]]
    return part


def beached():
    """Barco largo sacado a la arena, sin mástil y sobre rodillos."""
    p, rim = life.hull(22.0, 3.9, 2.1, 0.95, 19, 9, srgb(156, 114, 76), 0.75)
    stripe(p, rim[1:-1], 0.10, 0.30, OCHRE, True)
    tip = rim[-1]
    p.tube([(tip[0] - 0.5, 0, tip[2] - 0.35), (tip[0] + 1.1, 0, tip[2] + 0.55), (tip[0] + 2.5, 0, tip[2] + 1.6)], [0.16, 0.10, 0.05], 5, srgb(156, 114, 76))
    for x in np.linspace(-6, 6, 7):
        p.box((x, 0, 0.55), (0.24, 3.4 * (1 - (abs(x) / 11) ** 2.7), 0.07), 0, 1, WOOD, bottom=True)
        for side in (-1, 1):
            limb(p, vec(x, side * 1.9, 0.9), vec(x + 0.2, side * 3.0, -0.75), 0.07, 0.07, WOOD, 4)
    p.tube([(-5, 0.6, 0.72), (6.0, 0.4, 0.72)], [0.12, 0.08], 5, WOOD)
    return p


def sprig(p, c, out, size, tone, rng, leaves=3, wide=0.4):
    """Ramo de hojas abiertas que mira hacia `out`. Con muchos se hace una mata que no parece una piedra."""
    out = out / np.linalg.norm(out)
    side = np.cross(out, vec(0.02, 0.01, 1))
    side /= np.linalg.norm(side)
    rise, spin = np.cross(side, out), rng.uniform(0, 2 * pi)
    for q in range(leaves):
        b = spin + 2 * pi * q / leaves
        tip, wing = side * cos(b) + rise * sin(b), side * -sin(b) + rise * cos(b)
        p.add([c + out * 0.1 * size, c + tip * size * 0.6 + wing * size * wide + out * 0.06 * size, c + tip * size * 1.15 - out * 0.14 * size, c + tip * size * 0.6 - wing * size * wide],
              [(0, 1, 2, 3)], tuple(np.array(tone) * rng.uniform(0.72, 1.18)))


def bush(seed, size, tone, sprigs=16, low=0.55, leaf=0.42):
    """Mata baja: un corazón oscuro y ramos de hojas alrededor."""
    p, rng, tone = Part(), np.random.default_rng(seed), np.array(srgb(*tone))
    p.blob((0, 0, 0.30 * size), (0.42 * size, 0.42 * size, 0.30 * size), 0.15, seed, tuple(tone * 0.34), 2, 5)
    for j in range(sprigs):
        a, up = 2.39996 * j + rng.normal(0, 0.2), 1 - 1.05 * (j + 0.4) / sprigs
        r = np.sqrt(max(0.0, 1 - up * up))
        c = vec(0.62 * size * r * cos(a), 0.62 * size * r * sin(a), size * (0.24 + low * up)) * rng.uniform(0.82, 1.12)
        sprig(p, c, vec(cos(a) * r, sin(a) * r, up + 0.35), leaf * size * rng.uniform(0.8, 1.2), tone * (0.74 + 0.3 * max(up, 0)), rng)
    return p


def leafy(seed, size, tone, bark, bole=2.0, crowns=6, sprigs=22, leaf=0.5, wide=0.26):
    """Árbol de hoja menuda: tronco torcido, ramas a la vista y copa en nubes de ramos."""
    p, rng, tone = Part(), np.random.default_rng(seed), np.array(srgb(*tone))
    bark, h = srgb(*bark), bole * size
    p.tube([(0, 0, -0.1), (0.16 * size, 0.08 * size, h * 0.5), (0.02, -0.1 * size, h * 0.95)], [0.36 * size, 0.27 * size, 0.2 * size], 6, bark, caps=False)
    for k in range(crowns):
        a, out = 2 * pi * k / (crowns - 1) + rng.normal(0, 0.25), (1.75 if k else 0.1) * size
        c = vec(out * cos(a), out * sin(a), h + (1.15 if k else 2.25) * size + rng.normal(0, 0.22) * size)
        r = size * rng.uniform(1.05, 1.4) * vec(1, 1, 0.8)
        limb(p, vec(0.02, -0.1 * size, h * 0.9), c - vec(0, 0, 0.3 * size), 0.13 * size, 0.05 * size, bark, 4)
        shade = tone * rng.uniform(0.85, 1.12)
        p.blob(c, r * 0.72, 0.18, seed * 7 + k, tuple(shade * 0.36), 3, 6)
        for j in range(sprigs):
            b, up = 2.39996 * j + k, 1 - 1.72 * (j + 0.5) / sprigs
            q = np.sqrt(max(0.0, 1 - up * up))
            d = vec(cos(b) * q, sin(b) * q, up)
            sprig(p, c + d * r * rng.uniform(0.84, 1.08), d + vec(0, 0, 0.3), leaf * size * rng.uniform(0.75, 1.25), shade * (0.72 + 0.3 * max(up, -0.2)), rng, 3, wide)
    return p


def fig(seed=0, tall=3.3):
    """Higuera: tronco gris que se abre desde abajo y copa ancha, hecha de ramos de hojas grandes."""
    p, rng = Part(), np.random.default_rng(seed)
    bark, k = srgb(146, 138, 124), tall / 3.3
    for j in range(4):
        a = 2 * pi * j / 4 + rng.normal(0, 0.25)
        limb(p, vec(0.1 * cos(a), 0.1 * sin(a), 0), vec(0.95 * k * cos(a), 0.95 * k * sin(a), 1.75 * k), 0.13 * k, 0.06 * k, bark, 4)
    leaf = np.array(srgb(84, 104, 58))
    for j in range(46):  # cada ramo son tres hojas abiertas que miran hacia fuera
        a, up = 2.39996 * j, 1 - 1.55 * (j + 0.5) / 46
        r = np.sqrt(max(0, 1 - up * up)) if up > 0 else 1.0
        c = vec(1.5 * k * r * cos(a), 1.5 * k * r * sin(a), (2.1 + 1.15 * up) * k) * vec(*rng.uniform(0.86, 1.08, 3))
        out = vec(cos(a) * r, sin(a) * r, max(up, -0.2) + 0.35)
        out /= np.linalg.norm(out)
        side = np.cross(out, vec(0, 0, 1)) + 1e-6
        side /= np.linalg.norm(side)
        rise, size = np.cross(side, out), 0.52 * k * rng.uniform(0.8, 1.15)
        spin = rng.uniform(0, 2 * pi)
        for q in range(3):
            b = spin + 2 * pi * q / 3
            tip, wing = side * cos(b) + rise * sin(b), side * -sin(b) + rise * cos(b)
            tone = tuple(leaf * rng.uniform(0.62, 1.2) * (0.82 + 0.22 * max(up, 0)))
            p.add([c + out * 0.10 * k, c + tip * size * 0.62 + wing * size * 0.46, c + tip * size * 1.15 - out * 0.12 * k, c + tip * size * 0.62 - wing * size * 0.46], [(0, 1, 2, 3)], tone)
    return p


def dolphin():
    """Delfín listado, como los que nadan junto a los barcos en el friso."""
    p = Part()
    back, belly = srgb(58, 78, 104), srgb(206, 202, 188)
    line = [(-1.0, 0.02, 0.05), (-0.75, 0.05, 0.08), (-0.35, 0.10, 0.17), (0.1, 0.12, 0.22), (0.5, 0.08, 0.19), (0.78, 0.0, 0.12), (0.92, -0.04, 0.05), (1.12, -0.06, 0.03)]
    t = np.arange(7) / 7 * 2 * pi + pi / 2
    rings = [[(x, r * 0.92 * cos(b), z + r * sin(b)) for b in t] for x, z, r in line]
    p.sheet(rings, [[belly if sin(t[j] + pi / 7) < -0.3 else back for j in range(7)] for _ in range(len(line) - 1)], closed=True)
    for tri in (((0.0, 0, 0.28), (-0.32, 0, 0.62), (-0.36, 0, 0.26)), ((-0.95, 0, 0.03), (-1.28, 0.32, 0.0), (-1.12, 0, 0.03)), ((-0.95, 0, 0.03), (-1.12, 0, 0.03), (-1.28, -0.32, 0.0)),
                ((0.35, 0.16, 0.0), (0.05, 0.46, -0.12), (0.12, 0.17, -0.02)), ((0.35, -0.16, 0.0), (0.12, -0.17, -0.02), (0.05, -0.46, -0.12))):
        p.add(tri, [(0, 1, 2), (2, 1, 0)], back)
    return p


# --- Animales y plantas ------------------------------------------------------------------------------------
add("cerdo", lambda: life.beast(1.15, 0.72, 0.56, srgb(178, 138, 116), srgb(150, 112, 92), (0.40, 0.02), 0.55, ears=0.12, tail=0.2), 1.2, {"TROT": ""})
add("goat-clara", lambda: life.beast(1.0, 0.82, 0.40, srgb(206, 190, 160), srgb(170, 150, 122), (0.36, 0.34), 0.38, horns=0.20))
add("goat-parda", lambda: life.beast(1.0, 0.82, 0.40, srgb(124, 84, 58), None, (0.36, 0.34), 0.38, horns=0.22))
add("sheep-parda", lambda: life.beast(1.02, 0.78, 0.50, srgb(150, 118, 88), srgb(96, 72, 56), (0.36, 0.22), 0.40, horns=0.16))
add("delfin", dolphin, 1.2, {"TILT": ""})
add("gull", lambda: life.bird(1.35, (240, 240, 238), (206, 212, 216)))
for _k, _n in enumerate("ab"):
    add(f"tree-olivo-{_n}", lambda k=_k: leafy(11 + k, 0.92 - 0.13 * k, (134, 142, 104), (118, 104, 86), 1.6), 5.4)
    add(f"tree-higuera-{_n}", lambda k=_k: fig(21 + k, 3.3 - 0.5 * k), 4.2)
    add(f"vine-{_n}", lambda k=_k: bush(31 + k, 0.78, (106, 128, 60), 9, 0.42, 0.5), 1.0)
    add(f"shrub-tomillo-{_n}", lambda k=_k: bush(41 + k, 0.62, (146, 138, 110), 13, 0.5, 0.34), 0.9)
    add(f"shrub-lentisco-{_n}", lambda k=_k: bush(51 + k, 1.45 - 0.35 * k, (88, 104, 60), 19, 0.62, 0.36), 1.7)
    add(f"grass-seca-{_n}", lambda k=_k: life.grass(61 + k, 0.5, 11, (190, 168, 112)), 0.7)
add("tree-almendro", lambda: leafy(25, 0.78, (134, 146, 80), (96, 76, 62), 1.5, 5, 18), 4.2)
add("tree-roble", lambda: leafy(27, 1.4, (78, 100, 52), (96, 78, 60), 1.7, 7, 28, 0.42, 0.34), 8.5)


# --- La erupción ---------------------------------------------------------------------------------------------
def bomb(size, seed):
    """Bloque que sale disparado: roca oscura con grietas al rojo y una cola de humo."""
    p, rng = Part(), np.random.default_rng(seed)
    p.blob((0, 0, 0), size / 2, 0.22, seed, srgb(66, 56, 52), 5, 8)
    for k in range(len(p.c)):
        if rng.random() < 0.22:
            p.c[k] = glowing(255, 112, 36, own=0.85)
    for j in range(1, 6):
        p.blob((-size * 0.62 * j, rng.normal(0, 0.05) * size, 0), size * (0.42 - 0.055 * j), 0.25, seed + j, tuple(np.array(srgb(118, 106, 98)) * (1 - 0.08 * j)), 3, 6)
    return p


def breaker(length, high, seed):
    """Frente de una ola que llega rota a la costa: un lomo de agua oscura, cubierto y seguido por manchas de espuma."""
    p, rng = Part(), np.random.default_rng(seed)
    # Por detrás baja despacio hasta perderse en el mar; por delante, de golpe.
    x = np.array([-26.0, -18, -12, -8, -5, -2.8, -1.1, 0.2, 1.4, 2.6, 4.2, 6.5, 9.5])
    swell = np.array([-0.5, 0.03, 0.12, 0.28, 0.50, 0.76, 0.95, 1.0, 0.80, 0.45, 0.15, 0.02, -1.0])
    n = int(length / 4)
    u = np.linspace(-1, 1, n)

    def ripple(metres, k):  # vaivén suave a lo largo de la cresta
        few = max(3, int(length / metres))
        q = np.interp(np.arange(n), np.linspace(0, n - 1, few), np.random.default_rng(97 * seed + k).normal(0, 1, few))
        return np.convolve(np.pad(q, 2, mode="edge"), np.ones(5) / 5, mode="valid")

    ends = np.clip(1 - u * u, 0, 1) ** 0.7 * np.clip(0.80 + 0.18 * ripple(34, 1) + 0.12 * ripple(14, 2), 0.3, 1.15)
    bow = -0.05 * length * u * u + 3.4 * ripple(46, 3) + 1.3 * ripple(16, 4)
    loose, wander = np.r_[1.0, 1.0, 0.7, 0.35, np.zeros(len(x) - 4)], 2.6 * ripple(22, 5) + 1.4 * ripple(9, 6)  # el pie de atrás no es una línea
    rows = [np.c_[x * (0.75 + 0.25 * k) + b + loose * w, np.full(len(x), -v * length / 2), np.where(swell > 0, swell * high * k, swell * 0.8) - 1.0 * (1 - min(1, 3 * k))] for v, k, b, w in zip(u, ends, bow, wander)]
    tone = [[srgb(*(np.array((100, 130, 136)) + np.array((36, 32, 28)) * max(0, swell[q])))] * 1 for q in range(len(x) - 1)]
    p.sheet(rows, [[t[0] for t in tone] for _ in range(n - 1)], flip=True)

    def face(e, v):
        """Altura del lomo a `e` metros de la cresta."""
        k, b = np.interp(v, u, ends), np.interp(v, u, bow)
        return max(0.0, float(np.interp((e - b) / (0.75 + 0.25 * k), x, swell))) * high * k - (0.0 if k > 0.33 else 1.0 - 3 * k)

    # La cresta, blanca y de bordes rotos.
    m = int(length / 1.5)
    ragged = rng.normal(0, 1, (m, 2)) + 0.7 * rng.normal(0, 1, (m, 1))
    band = []
    for v, (left, right) in zip(np.linspace(-0.93, 0.93, m), ragged):
        k, b = np.interp(v, u, ends), np.interp(v, u, bow)
        lo, hi = -max(0.25, (2.8 + 1.7 * left) * k), max(0.25, (3.0 + 1.6 * right) * k)
        band.append([(b + q, -v * length / 2, face(b + q, v) + (0.16 if t in (1, 2) else -0.06)) for t, q in enumerate((lo, lo * 0.35, hi * 0.4, hi))])
    p.sheet(band, [[tuple(np.array(srgb(238, 241, 239)) * f * rng.uniform(0.93, 1.0)) for f in (0.90, 1.0, 0.94)] for _ in range(m - 1)], flip=True)
    for k in range(int(length * 2.0)):
        v, share = rng.uniform(-0.96, 0.96), rng.random()
        e = rng.normal(-0.4, 2.2) if share < 0.34 else 2.0 + rng.exponential(2.0) if share < 0.62 else -3.0 - min(19.0, rng.exponential(8.0))
        crest = share < 0.62
        size = rng.uniform(0.35, 1.05) if crest else rng.uniform(0.5, 1.7)
        e += float(np.interp(v, u, bow))
        t = np.sort(rng.uniform(0, 2 * pi, 6))
        far = size * rng.uniform(0.65, 1.25, 6)
        ring = [(e + r * 0.65 * cos(a), -v * length / 2 + r * 1.6 * sin(a)) for r, a in zip(far, t)]
        lift = size * rng.uniform(0.22, 0.42) if crest else 0.16
        points = [(a, b, face(a, -2 * b / length) - (0.25 if crest else 0.05)) for a, b in ring]
        points.append((e, -v * length / 2, face(e, v) + lift))
        p.add(points, [(q, (q + 1) % 6, 6) for q in range(6)], tuple(np.array(srgb(238, 241, 239)) * rng.uniform(0.86, 1.0)))
    return p


for _k, (_n, _s) in enumerate((("a", 26), ("b", 34), ("c", 42))):
    add(f"bloque-{_n}", lambda k=_k, s=_s: bomb(s, 61 + 10 * k), 0.0, {"TILT": ""})
add("ola-a", lambda: breaker(340, 4.0, 1), 10.0)
add("ola-b", lambda: breaker(250, 3.2, 2), 8.0)
add("olivo-ceniza-a", lambda: leafy(11, 0.92, (158, 150, 138), (112, 102, 92), 1.6, 5, 9, 0.7), 5.4)
add("olivo-ceniza-b", lambda: leafy(12, 0.78, (144, 136, 122), (104, 96, 88), 1.6, 5, 9, 0.7), 5.0)
