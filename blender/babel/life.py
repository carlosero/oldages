"""Modelos que solo hay en Babel: barcas redondas, hornos, pilas de ladrillo, escalas de mano, tiendas y su gente.

Al importarlo quedan dados de alta en el taller (`comun/life.py`). Todos miran hacia +X.
"""

from math import cos, pi, radians, sin

import numpy as np

from mathutils import Vector
from mathutils.geometry import tessellate_polygon

from comun import life
from comun.life import DARK_WOOD, REED, WOOD, limb, vec
from comun.shapes import Part, srgb

PITCH = srgb(46, 40, 37)  # betún
RAW = srgb(188, 166, 132)  # ladrillo secándose
WET = srgb(120, 94, 68)  # recién salido del molde
FIRED = srgb(190, 138, 98)
SKINS = [srgb(164, 114, 80), srgb(140, 94, 64), srgb(184, 134, 96)]
DYES = {"rojo": srgb(150, 84, 66), "ocre": srgb(192, 152, 98), "crudo": srgb(222, 212, 190), "azul": srgb(92, 102, 124), "pardo": srgb(128, 98, 74)}
HAIR = srgb(30, 25, 23)


def tint(color, k):
    return tuple(np.array(color[:3]) * k)


# --- Gente de los relatos -------------------------------------------------------------------------------
def crew():
    """Ropa de lana teñida, sin tomarla de ninguna época: el texto no dice cómo vestían."""
    for name, dye in (("rojo", "rojo"), ("ocre", "ocre"), ("crudo", "crudo")):
        life.folk(f"man-{name}", ["walk", "work"], "tunic", SKINS, cloth=DYES[dye], hair=HAIR)
    life.folk("man-ladrillo", ["carry"], "tunic", SKINS[1], cloth=DYES["pardo"], hair=HAIR, load="bricks")
    life.add("man-ladrillo-b", lambda: life.person("carry", "kilt", 0, SKINS[0], DYES["crudo"], HAIR, "bricks"), 2.7)
    life.add("man-cesto", lambda: life.person("carry", "tunic", 1, SKINS[2], DYES["ocre"], HAIR, "basket"), 2.7)
    life.add("man-cesto-b", lambda: life.person("carry", "kilt", 1, SKINS[1], DYES["rojo"], HAIR, "basket"), 2.7)
    life.add("man-cana", lambda: reed_bearer(), 2.7)
    life.add("man-capataz", lambda: life.person("staff", "robe", 2, SKINS[2], DYES["azul"], HAIR), 2.1)
    life.add("man-peon", lambda: life.person("work", "kilt", 1, SKINS[1], DYES["pardo"], HAIR), 2.1, {"WORK": ""})
    life.add("man-pala", shoveller, 2.1, {"WORK": ""})
    life.add("man-quieto", lambda: life.person("stand", "tunic", 0, SKINS[0], DYES["azul"], HAIR), 2.1)
    life.add("man-quieto-b", lambda: life.person("stand", "robe", 1, SKINS[1], DYES["crudo"], HAIR), 2.1)
    life.add("man-quieto-c", lambda: life.person("stand", "kilt", 2, SKINS[2], DYES["rojo"], HAIR), 2.1)
    life.add("man-sentado", lambda: life.person("sit", "robe", 1, SKINS[1], DYES["pardo"], HAIR), 1.6)
    life.add("woman-agua", lambda: life.person("carry", "gown", 0, SKINS[0], DYES["azul"], HAIR, "jar"), 2.7)
    life.add("woman-agua-b", lambda: life.person("carry", "gown", 1, SKINS[2], DYES["crudo"], HAIR, "jar"), 2.7)
    life.add("woman-agua-c", lambda: life.person("carry", "gown", 2, SKINS[1], DYES["ocre"], HAIR, "jar"), 2.7)
    life.add("woman-anda", lambda: life.person("walk", "gown", 2, SKINS[2], DYES["rojo"], HAIR), 2.2)
    life.add("woman-sentada", lambda: life.person("sit", "gown", 0, SKINS[2], DYES["ocre"], HAIR), 1.6)


def reed_bearer():
    """Peón con un haz de cañas al hombro."""
    p = life.person("walk", "tunic", 2, SKINS[1], DYES["pardo"], HAIR)
    for k, y in enumerate((-0.05, 0.06, 0.0)):
        z = 0.07 * (k == 2)
        p.tube([(-1.5, 0.24 + y, 1.28 + z), (0.1, 0.24 + y, 1.52 + z), (1.7, 0.24 + y, 1.72 + z)], [0.09, 0.075, 0.04], 4, tint(REED, 0.9 + 0.1 * k))
    return p


def shoveller():
    """Peón que cava con una azada, de pie y echado hacia delante."""
    p = life.person("push", "kilt", 2, SKINS[0], DYES["crudo"], HAIR)
    p.tube([(0.56, 0, 1.45), (1.08, 0, 0.08)], 0.022, 3, DARK_WOOD, caps=False)
    p.box((1.08, 0, -0.04), (0.05, 0.22, 0.20), 0, 1, srgb(96, 84, 74))
    return p


# --- Barcas -----------------------------------------------------------------------------------------------
def guffa(radius=2.2, cargo="betun", crew=2, dress="tunic", cloth=("rojo", "crudo"), skin=SKINS):
    """Barca redonda de costillas de sauce y pez, como las que siguieron navegando en Irak hasta hace poco."""
    p, n = Part(), 14
    out = [(radius * 0.52, -0.42), (radius * 0.84, -0.22), (radius * 1.0, 0.18), (radius * 1.02, 0.55), (radius * 0.94, 0.86)]
    t = np.arange(n) / n * 2 * pi
    ring = lambda r, z: [(r * cos(a), r * sin(a), z) for a in t]  # noqa: E731
    p.sheet([ring(r, z) for r, z in out], [[tint(PITCH, 0.9 + 0.25 * ((j + i) % 2)) for j in range(n)] for i in range(len(out) - 1)], closed=True)
    rim = [(radius * 0.94, 0.86), (radius * 0.97, 0.96), (radius * 0.87, 0.95), (radius * 0.86, 0.82)]
    p.sheet([ring(r, z) for r, z in rim], srgb(150, 118, 78), closed=True)
    inner = [(radius * 0.86, 0.82), (radius * 0.92, 0.45), (radius * 0.76, -0.02)]
    p.sheet([ring(r, z) for r, z in inner], [[tint(srgb(132, 104, 70), 0.8 + 0.4 * (j % 2)) for j in range(n)] for _ in range(2)], closed=True)
    p.add(ring(radius * 0.76, -0.02), [tuple(range(n))], srgb(104, 82, 58))
    if cargo == "betun":
        for k in range(5):
            a = 2.4 * k
            p.blob((0.62 * cos(a) - 0.2, 0.62 * sin(a), 0.28), (0.46, 0.42, 0.36), 0.22, k, tint(PITCH, 0.8 + 0.12 * k), 3, 6)
    elif cargo == "cana":
        for k in range(5):
            y = -0.8 + 0.4 * k
            p.tube([(-radius * 1.25, y, 0.72 + 0.12 * (k % 2)), (radius * 1.2, y * 0.9, 0.84 + 0.14 * (k % 2))], [0.20, 0.14], 5, tint(REED, 0.85 + 0.08 * k))
    elif cargo == "tinajas":
        for k in range(6):
            a = 1.05 * k
            p.lathe([(0.10, 0), (0.25, 0.32), (0.19, 0.66), (0.08, 0.80)], (0.75 * cos(a), 0.75 * sin(a), 0.0), 6, tint(srgb(176, 116, 80), 0.88 + 0.05 * k))
    for k in range(crew):
        x = radius * (0.56 if k == 0 else -0.56)
        who = life.person("work" if k == 0 else "stand", dress, k, skin[k % len(skin)], DYES[cloth[k % len(cloth)]] if isinstance(cloth[0], str) else cloth[k % len(cloth)], HAIR)
        p.join(who, (x, 0.15 * (-1) ** k, 0.02), 180 * k)
        grip = vec(x + 0.35 * (-1) ** k, 0.05, 1.15)
        tip = vec(x + 1.45 * (-1) ** k, 0.5 * (-1) ** k, -0.45)
        p.tube([grip, tip], 0.03, 3, WOOD, caps=False)
        p.box(tip - vec(0, 0, 0.1), (0.05, 0.26, 0.5), 0, 1, WOOD)
    return p


def reed_boat():
    """Barco largo cargado de haces de caña."""
    p = life.boat(11.0, 2.9, 0.9, 0.5, 0, None, 2, srgb(112, 88, 62), "tunic", SKINS[1], DYES["ocre"])
    for k in range(9):
        y, z = (-0.9 + 0.45 * (k % 5), 0.42 + 0.34 * (k // 5))
        p.tube([(-3.1, y, z), (2.9, y + 0.05, z + 0.06)], [0.25, 0.21], 5, tint(REED, 0.80 + 0.05 * ((k * 3) % 7)))
    for x in (-1.6, 1.4):
        p.tube([(x, -1.25, 0.35), (x, -0.8, 1.05), (x, 0.8, 1.05), (x, 1.25, 0.35)], 0.05, 3, tint(DARK_WOOD, 0.9), caps=False)
    return p


# --- La obra -------------------------------------------------------------------------------------------------
def ladder(high=10.2, wide=0.62, lean=0.24):
    """Escala de mano: dos palos y sus travesaños. El pie está en el origen y se apoya hacia +X."""
    p = Part()
    n = int(high / 0.42)
    for y in (-wide / 2, wide / 2):
        limb(p, vec(0, y, -0.05), vec(high * lean, y * 0.9, high), 0.065, 0.05, WOOD, 4)
    for k in range(1, n):
        z = high * k / n
        x = z * lean
        p.add([(x - 0.03, -wide / 2, z), (x + 0.03, -wide / 2, z), (x + 0.03, wide / 2, z), (x - 0.03, wide / 2, z)], [(0, 1, 2, 3)], tint(WOOD, 1.1))
        p.add([(x - 0.03, -wide / 2, z - 0.05), (x - 0.03, wide / 2, z - 0.05), (x - 0.03, wide / 2, z), (x - 0.03, -wide / 2, z)], [(3, 2, 1, 0), (0, 1, 2, 3)], tint(WOOD, 0.8))
    return p


def stack(tone, seed=0, size=(1.7, 1.0), layers=9, course=0.115):
    """Pila de ladrillos por hiladas, con los de arriba a medio poner."""
    rng, p = np.random.default_rng(seed), Part()
    w, d = size
    for k in range(layers):
        z, k0 = k * course, tone if k % 2 else tint(tone, 0.9)
        if k >= layers - 2:
            w0 = w * rng.uniform(0.45, 0.8)
            p.box((-(w - w0) / 2, 0, z), (w0, d, course * 0.94), 0, 1, tint(k0, rng.uniform(0.92, 1.08)))
        else:
            p.box((rng.normal(0, 0.012), rng.normal(0, 0.012), z), (w, d, course * 0.94), 0, 1, tint(k0, rng.uniform(0.9, 1.08)), top=k >= layers - 3)
    # Juntas de canto, para que se lean los ladrillos sueltos.
    for s in np.arange(-w / 2 + 0.33, w / 2 - 0.1, 0.33):
        for y in (-d / 2 - 0.008, d / 2 + 0.008):
            p.box((s, y, 0.0), (0.025, 0.012, course * (layers - 2)), 0, 1, tint(tone, 0.5), top=False)
    return p


def reeds_pile(seed=0):
    """Montón de haces de caña atados."""
    rng, p = np.random.default_rng(seed), Part()
    for k in range(9):
        row = 0 if k < 4 else 1 if k < 7 else 2
        y = (k - [1.5, 5.0, 7.5][row]) * 0.52
        z = 0.22 + row * 0.40
        a = rng.normal(0, 0.10)
        p.tube([(-1.9, y - a, z), (1.9 + rng.uniform(0, 0.5), y + a, z + 0.04)], [0.27, 0.19], 5, tint(REED, rng.uniform(0.78, 1.1)))
    return p


def brush(seed=0):
    """Montón de leña menuda para los hornos: ramas cruzadas sobre un bulto de broza."""
    rng, p = np.random.default_rng(seed), Part()
    n = 11
    rings = [(1.75, 0.0), (1.55, 0.34), (1.12, 0.72), (0.55, 1.0), (0.06, 1.08)]
    g = [[((r * w) * cos(a), 0.74 * (r * w) * sin(a), z * h) for a, w, h in ((2 * pi * j / n, 1 + 0.14 * rng.normal(), 1 + 0.10 * rng.normal()) for j in range(n))] for r, z in rings]
    p.sheet(g, [[tint(srgb(112, 88, 62), rng.uniform(0.55, 1.15)) for _ in range(n)] for _ in range(4)], closed=True)
    for _ in range(46):
        a, r = rng.uniform(0, 2 * pi), 1.7 * rng.uniform(0, 1) ** 0.6
        z = float(np.interp(r, [0, 0.55, 1.12, 1.55, 1.75], [1.12, 1.02, 0.76, 0.40, 0.12]))
        way, long = rng.uniform(0, 2 * pi), rng.uniform(0.5, 1.15)
        q, d = vec(r * cos(a), 0.74 * r * sin(a), z), vec(cos(way), sin(way), rng.uniform(-0.22, 0.12)) * long
        side = vec(-sin(way), cos(way), 0) * rng.uniform(0.03, 0.055)
        c = tint(srgb(126, 98, 68), rng.uniform(0.6, 1.35))
        p.add([q - d - side, q + d - side * 0.4, q + d + side * 0.4, q - d + side], [(0, 1, 2, 3)], c)
        p.add([q - d - [0, 0, 0.05], q - d + [0, 0, 0.05], q + d + [0, 0, 0.02], q + d - [0, 0, 0.02]], [(0, 1, 2, 3), (3, 2, 1, 0)], tint(c, 0.8))
    return p


def mats():
    """Rollos de estera y alguna extendida."""
    p = Part()
    for k, (y, z) in enumerate(((-0.42, 0.21), (0.0, 0.21), (0.42, 0.21), (-0.21, 0.56), (0.21, 0.56))):
        p.tube([(-1.0, y, z), (1.0, y, z)], 0.205, 7, tint(srgb(206, 182, 130), 0.88 + 0.05 * k))
    return p


def cauldron():
    """Caldero de betún sobre piedras, con su fuego."""
    p = Part()
    for k in range(3):
        a = 2 * pi * k / 3 + 0.4
        p.blob((0.62 * cos(a), 0.62 * sin(a), 0.16), 0.24, 0.2, k, srgb(126, 98, 74), 3, 6)
    p.lathe([(0.34, 0.34), (0.70, 0.52), (0.84, 0.86), (0.80, 1.12), (0.86, 1.18)], (0, 0, 0), 10, srgb(74, 62, 54))
    p.add([(0.79 * cos(a), 0.79 * sin(a), 1.10) for a in np.arange(10) / 10 * 2 * pi], [tuple(range(10))], srgb(22, 19, 18))
    p.lathe([(0.46, 0.02), (0.30, 0.16), (0.04, 0.26)], (0, 0, 0), 7, (*srgb(255, 120, 44), 0.2))
    p.tube([(0.3, 0.1, 1.02), (1.05, 0.5, 2.0)], 0.035, 3, WOOD, caps=False)
    return p


def fresh(seed=0):
    """Paño de ladrillos recién moldeados, tumbados sobre arena."""
    rng, p = np.random.default_rng(seed), Part()
    for i in range(7):
        for j in range(4):
            t = tint(WET, 1.0 + 0.10 * i + rng.uniform(-0.04, 0.04))
            p.box((-1.35 + 0.45 * i + rng.normal(0, 0.012), -0.68 + 0.45 * j, 0), (0.34, 0.34, 0.10), rng.normal(0, 2), 1, t)
    return p


def shade(seed=0):
    """Sombrajo de cañas sobre cuatro palos."""
    p = Part()
    for x, y in ((-2, -1.5), (2, -1.5), (2, 1.5), (-2, 1.5)):
        limb(p, vec(x, y, 0), vec(x * 0.98, y * 0.98, 2.25), 0.07, 0.055, DARK_WOOD, 4)
    n = 8
    for k in range(n):
        y0, y1 = -1.9 + 3.8 * k / n, -1.9 + 3.8 * (k + 1) / n
        z = 2.30 + 0.05 * (k % 2)
        t = tint(REED, 0.82 + 0.10 * ((k * 5 + seed) % 4))
        p.add([(-2.5, y0, z), (2.5, y0, z + 0.03), (2.5, y1, z + 0.02), (-2.5, y1, z)], [(0, 1, 2, 3)], t)
        p.add([(-2.5, y0, z - 0.03), (2.5, y0, z), (2.5, y1, z - 0.01), (-2.5, y1, z - 0.03)], [(3, 2, 1, 0)], tint(t, 0.6))
    return p


def cloth(p, g, tones, under=0.55, gap=0.06):
    """Una tela con su revés. Las dos caras se parten por la misma diagonal: si no, el revés asoma donde la tela cuelga."""
    g = np.asarray(g, float)
    for i in range(len(g) - 1):
        for j in range(g.shape[1] - 1):
            q = np.array([g[i, j], g[i, j + 1], g[i + 1, j + 1], g[i + 1, j]])
            p.add(q, [(0, 1, 2), (0, 2, 3)], tones[i][j])
            p.add(q - [0, 0, gap], [(2, 1, 0), (3, 2, 0)], tint(tones[i][j], under))


def tent(seed=0, tone=(74, 62, 54), size=(7.4, 4.4, 2.35)):
    """Tienda de pelo de cabra: paños anchos sobre tres filas de palos, abierta por el lado largo (+X)."""
    rng, p = np.random.default_rng(seed), Part()
    long, deep, high = size
    xs = np.array([-0.54, -0.47, -0.24, 0.02, 0.27, 0.50]) * deep
    zs = np.array([0.03, 0.56, 0.86, 1.0, 0.92, 0.80]) * high
    ys = np.linspace(-long / 2, long / 2, 7)  # palos en 0, 2, 4 y 6; entre ellos el paño cuelga
    g = np.empty((len(xs), len(ys), 3))
    for i, (x, z) in enumerate(zip(xs, zs)):
        for j, y in enumerate(ys):
            sag = 0.0 if i == 0 else (0.10 if j % 2 else -0.05) * high * (0.6 if i == 1 else 1.0)
            ends = 0.90 if j in (0, 6) and i > 0 else 1.0
            g[i, j] = (x + 0.05 * rng.normal(), y * (1.03 if i == 0 else 1.0), max(z * ends - sag + 0.02 * rng.normal(), 0.02))
    bands = [1.0, 0.74, 1.28, 0.80, 1.12]  # cada paño salió de un telar distinto
    tones = [[tint(srgb(*tone), 1.12 * bands[i] * rng.uniform(0.95, 1.05)) for _ in range(6)] for i in range(5)]
    cloth(p, g, tones)
    for j, k in ((0, -1), (6, 1)):  # los lados cortos bajan hasta el suelo
        rim = g[:, j]
        foot = np.array([(q[0], q[1] + 0.32 * k * (i > 0), 0.0) for i, q in enumerate(rim)])
        p.sheet([foot, rim], tint(srgb(*tone), 0.95), flip=k > 0)
        p.sheet([foot - [0, 0.05 * k, 0], rim - [0, 0.05 * k, 0.03]], tint(srgb(*tone), 0.55), flip=k < 0)
    for j in (0, 2, 4, 6):  # palos de delante y vientos
        x, y, z = g[5, j]
        p.tube([(x - 0.05, y, 0.0), (x - 0.03, y, z + 0.10)], 0.045, 4, DARK_WOOD, caps=False)
        p.tube([(x, y, z), (x + 1.9, y * 1.12, 0.0)], 0.018, 3, life.ROPE, caps=False)
        x, y, z = g[1, j]
        p.tube([(x, y, z), (x - 1.5, y * 1.12, 0.0)], 0.018, 3, life.ROPE, caps=False)
    red = [srgb(134, 62, 48), srgb(168, 128, 78), srgb(96, 72, 92)][seed % 3]
    p.box((0.05 * deep, -0.16 * long, 0.03), (0.66 * deep, 0.44 * long, 0.03), 0, 1, red)  # alfombra
    p.box((-0.30 * deep, 0.26 * long, 0.22), (0.7, 1.5, 0.44), 6, 1, srgb(150, 118, 82))  # sacos
    p.box((-0.27 * deep, 0.22 * long, 0.56), (0.6, 0.8, 0.26), -14, 1, srgb(178, 150, 108))
    return p


def hut():
    """Choza de cañas curvadas, como las que aún se hacen en las marismas del sur de Irak."""
    p = Part()
    t = np.linspace(0, pi, 8)
    xs = (-2.8, -1.4, 0.0, 1.4, 2.8)
    g = [[(x, 1.75 * cos(a), 2.55 * sin(a) ** 0.85) for a in t] for x in xs]
    straw = srgb(186, 160, 122)
    p.sheet(g, [[tint(straw, (0.80 if (i + j) % 2 else 0.95) * (0.82 if j in (0, 6) else 1.0)) for j in range(7)] for i in range(4)], flip=True)
    for x in xs:
        p.tube([(x, 1.80 * cos(a), 2.62 * sin(a) ** 0.85) for a in t], 0.11, 4, tint(straw, 0.72), caps=False)
    for a in (0.62, 1.24, 1.9, 2.52):  # varas a lo largo, que sujetan las esteras
        p.tube([(-2.85, 1.79 * cos(a), 2.60 * sin(a) ** 0.85), (2.85, 1.79 * cos(a), 2.60 * sin(a) ** 0.85)], 0.045, 3, tint(straw, 0.62), caps=False)
    back = [(-2.7, 1.75 * cos(a), 2.5 * sin(a) ** 0.85) for a in t]
    p.add(back, [tuple(range(8)), tuple(reversed(range(8)))], tint(straw, 0.72))
    front = [(2.6, 1.75 * cos(a), 2.5 * sin(a) ** 0.85) for a in t]
    p.add(front, [tuple(range(8)), tuple(reversed(range(8)))], tint(straw, 0.60))
    for y in np.linspace(-1.35, 1.35, 7):  # el frente, de haces de caña de pie
        p.tube([(2.64, y, 0.0), (2.64, y, 2.45 * (1 - (y / 1.78) ** 2) ** 0.5)], 0.05, 3, tint(straw, 0.78), caps=False)
    p.box((2.66, 0, 0), (0.06, 0.95, 1.65), 0, 1, srgb(34, 28, 24))
    return p


def straw(seed=0):
    """Montón de paja para mezclar con el barro: aplastado, con las puntas sueltas al pie."""
    rng, p = np.random.default_rng(seed), Part()
    n, bumps = 15, rng.uniform(0, 6.28, 4)
    rings = [(2.75, 0.01), (2.05, 0.16), (1.72, 0.66), (1.28, 1.12), (0.72, 1.48), (0.24, 1.66)]
    g = np.empty((len(rings), n, 3))
    for i, (r, z) in enumerate(rings):
        for j in range(n):
            a = 2 * pi * j / n
            w = 1 + 0.09 * sin(2 * a + bumps[0]) + 0.05 * sin(5 * a + bumps[1] + i) + 0.03 * rng.normal()
            w *= rng.uniform(0.86, 1.16) if i == 0 else 1.0
            g[i, j] = (r * w * cos(a), r * w * sin(a), z * (1 + 0.05 * sin(3 * a + bumps[2])))
    shades = [[tint(srgb(184, 154, 94), (0.72, 0.86, 0.92, 0.96, 1.0)[i] * rng.uniform(0.90, 1.05)) for _ in range(n)] for i in range(len(rings) - 1)]
    p.sheet(g, shades, closed=True)
    p.add([*g[-1], (0, 0, 1.72)], [(j, (j + 1) % n, n) for j in range(n)], srgb(188, 160, 100))
    # Gavillas sueltas por encima: tapan las caras lisas y dejan el borde deshilachado.
    rr, zz = np.array([0.0, 0.24, 0.72, 1.28, 1.72, 2.05, 2.75, 3.3]), np.array([1.74, 1.67, 1.50, 1.14, 0.68, 0.19, 0.03, 0.02])
    for _ in range(170):
        a, r = rng.uniform(0, 2 * pi), 2.9 * rng.uniform(0.02, 1) ** 0.62
        long, way = rng.uniform(0.35, 0.85), a + rng.normal(0, 0.75)
        far = min(r + long * max(cos(way - a), 0.1), 3.3)
        q = vec(r * cos(a), r * sin(a), float(np.interp(r, rr, zz)) + 0.05)
        tip = vec(q[0] + long * cos(way), q[1] + long * sin(way), float(np.interp(far, rr, zz)) + 0.07)
        side = vec(-sin(way), cos(way), 0) * rng.uniform(0.03, 0.085)
        p.add([q - side, tip, q + side], [(0, 1, 2)], tint(srgb(218, 188, 122), rng.uniform(0.62, 1.16)))
    return p


def splash(seed, tone, size=1.0, rim=None, drops=6, flat=0.72):
    """Mancha plana en el suelo: betún derramado, un charco, ceniza o barro, con sus salpicaduras."""
    rng, p = np.random.default_rng(seed), Part()
    n = 16
    t = np.arange(n) / n * 2 * pi
    a, b = rng.uniform(0, 6.28, 2)
    w = 1 + 0.24 * np.sin(2 * t + a) + 0.13 * np.sin(3 * t + b) + 0.07 * rng.normal(size=n)
    ring = lambda k, z: np.c_[size * k * w * np.cos(t), size * flat * k * w * np.sin(t), np.full(n, z)]  # noqa: E731
    if rim:
        q = 1.32 + 0.12 * rng.normal(size=n)
        p.sheet([ring(q, 0.012), ring(0.98, 0.030)], rim, closed=True)
    p.add(ring(1.0, 0.034), [tuple(range(n))], tone)
    for _ in range(drops):
        r, h = size * rng.uniform(0.05, 0.16), rng.uniform(0, 6.28)
        c, far = vec(cos(h), flat * sin(h), 0), size * rng.uniform(1.25, 1.9)
        p.add([c * far + vec(r * cos(k), r * 0.8 * sin(k), 0.03) for k in np.arange(6) / 6 * 2 * pi], [tuple(range(6))], tone)
    return p


def strewn(seed=0, count=46, reach=1.7):
    """Paja caída por el suelo."""
    rng, p = np.random.default_rng(seed), Part()
    for _ in range(count):
        a, r, way = rng.uniform(0, 2 * pi), reach * rng.uniform(0, 1) ** 0.7, rng.uniform(0, pi)
        q, d = vec(r * cos(a), r * sin(a), 0.03), vec(cos(way), sin(way), 0) * rng.uniform(0.12, 0.34)
        side = vec(-sin(way), cos(way), 0) * 0.022
        p.add([q - d - side, q + d - side, q + d + side, q - d + side], [(0, 1, 2, 3)], tint(srgb(220, 192, 126), rng.uniform(0.75, 1.1)))
    return p


def rubble(seed=0, count=13, reach=1.5):
    """Ladrillos rotos y enteros caídos por el suelo."""
    rng, p = np.random.default_rng(seed), Part()
    for _ in range(count):
        a, r = rng.uniform(0, 2 * pi), reach * rng.uniform(0, 1) ** 0.7
        whole = rng.random() < 0.3
        w, d = (0.33, 0.33) if whole else (rng.uniform(0.10, 0.24), rng.uniform(0.09, 0.2))
        p.box((r * cos(a), r * sin(a), 0.045), (w, d, 0.09), rng.uniform(0, 90), 1, tint(FIRED if rng.random() < 0.8 else RAW, rng.uniform(0.72, 1.1)))
    return p


def baskets(seed=0):
    """Cestos vacíos, metidos unos en otros o tirados."""
    rng, p = np.random.default_rng(seed), Part()
    for k in range(5):
        x, y = rng.uniform(-0.8, 0.8, 2)
        c = tint(srgb(178, 142, 88), rng.uniform(0.75, 1.1))
        for j in range(1 + (k == 0) * 2):
            z = 0.13 * j
            p.lathe([(0.20, z), (0.30, z + 0.30), (0.26, z + 0.30), (0.17, z + 0.06)], (x, y, 0), 7, c)
    return p


COATS = [((226, 216, 196), (196, 180, 154), (120, 104, 88)), ((150, 88, 54), (178, 122, 82), (96, 58, 40)), ((74, 58, 48), (104, 82, 64), (44, 36, 32)), ((168, 118, 78), (204, 168, 126), (112, 78, 54))]


def bull(coat=0):
    """Toro del cortejo, con giba, papada, morro y cuernos abiertos. `coat` es el pelaje."""
    p, (back, belly, dark) = Part(), [np.array(srgb(*c)) for c in COATS[coat]]
    n, turn = 10, np.arange(10) / 10 * 2 * pi + pi / 10

    def body(rings, tones):
        """Un cuerpo por anillos: (x, alto del centro, medio ancho, lo que sube, lo que baja). Más claro por debajo."""
        grid = [[(x, w * cos(t), z + (up if sin(t) > 0 else down) * sin(t)) for t in turn] for x, z, w, up, down in rings]
        table = [[tuple((a * (1 - k) + b * k) * (0.96 + 0.08 * ((i + j) % 2))) for j in range(n) for k in [min(1.0, max(0.0, 0.35 - 0.9 * sin(turn[j] + pi / n)))]] for i, (a, b) in enumerate(tones)]
        p.sheet(grid, table, closed=True)
        p.add(grid[0], [tuple(range(n))], tuple(tones[0][0]))
        p.add(grid[-1], [tuple(reversed(range(n)))], tuple(tones[-1][0]))

    trunk = [(-1.08, 1.10, 0.13, 0.16, 0.20), (-0.98, 1.06, 0.29, 0.27, 0.34), (-0.66, 1.03, 0.35, 0.32, 0.36), (-0.15, 0.99, 0.38, 0.32, 0.35), (0.32, 0.99, 0.36, 0.36, 0.35),
             (0.62, 1.03, 0.32, 0.46, 0.38), (0.90, 1.10, 0.24, 0.36, 0.44), (1.16, 1.22, 0.17, 0.24, 0.38), (1.40, 1.36, 0.13, 0.13, 0.20)]
    body(trunk, [(back, belly)] * 5 + [(back * 0.92, belly * 0.95)] * 4)
    # La cabeza baja hacia delante.
    a, d = vec(1.34, 0, 1.42), vec(0.84, 0, -0.54)
    up = vec(0.54, 0, 0.84)
    grid = [[a + d * s + up * h * sin(t) + vec(0, w * cos(t), 0) for t in np.arange(6) / 6 * 2 * pi + pi / 6] for s, w, h in ((-0.04, 0.12, 0.12), (0.16, 0.155, 0.15), (0.38, 0.105, 0.115), (0.52, 0.10, 0.09), (0.58, 0.07, 0.06))]
    tones = [back, back * 0.96, belly * 0.95, dark]
    p.sheet(grid, [[tuple(c)] * 6 for c in tones], closed=True)
    p.add(grid[-1], [tuple(reversed(range(6)))], tuple(dark * 0.7))
    for q in (-1, 1):
        p.tube([a + vec(0.03, q * 0.10, 0.10), a + vec(0.05, q * 0.27, 0.16), a + vec(0.12, q * 0.33, 0.32), a + vec(0.19, q * 0.29, 0.44)], [0.045, 0.038, 0.024, 0.006], 5, srgb(206, 194, 166), caps=False)
        p.add([a + vec(-0.02, q * 0.11, 0.05), a + vec(-0.10, q * 0.32, 0.04), a + vec(-0.05, q * 0.24, -0.08)], [(0, 1, 2), (2, 1, 0)], tuple(back * 0.8))
        p.add([a + d * 0.22 + up * 0.075 + vec(0, q * 0.145, 0), a + d * 0.29 + up * 0.075 + vec(0, q * 0.132, 0), a + d * 0.25 + up * 0.03 + vec(0, q * 0.155, 0)], [(0, 1, 2), (2, 1, 0)], srgb(26, 20, 18))
        for path, thick in (([(0.62, 0.19, 0.92), (0.70, 0.20, 0.62), (0.66, 0.185, 0.36), (0.68, 0.18, 0.07)], [0.155, 0.095, 0.062, 0.058]),
                            ([(-0.72, 0.19, 1.00), (-0.70, 0.21, 0.72), (-0.90, 0.19, 0.44), (-0.82, 0.18, 0.07)], [0.215, 0.140, 0.070, 0.060])):
            leg = [vec(x, q * y, z) for x, y, z in path]
            p.tube(leg, thick, 6, tuple(back * 0.9), caps=False)
            p.tube([leg[-1] + vec(0, 0, 0.02), vec(leg[-1][0] + 0.025, q * 0.18, 0.0)], [0.062, 0.078], 6, tuple(dark * 0.6), caps=False)
    p.tube([(-1.06, 0, 1.22), (-1.17, 0, 1.02), (-1.15, 0, 0.66)], [0.045, 0.026, 0.020], 4, tuple(back * 0.9), caps=False)
    p.tube([(-1.15, 0, 0.72), (-1.15, 0, 0.60), (-1.14, 0, 0.46)], [0.022, 0.055, 0.008], 4, tuple(dark * 0.8), caps=False)
    return p


def cart():
    """Carro de dos ruedas macizas tirado por un buey, cargado de ladrillos."""
    p = Part()
    p.join(bull(3), (1.9, 0, 0))
    p.box((-0.9, 0, 0.72), (2.3, 1.25, 0.10), 0, 1, WOOD, bottom=True)
    p.tube([(-0.4, 0, 0.74), (2.4, 0, 1.18)], 0.05, 4, DARK_WOOD, caps=False)
    for y in (-0.76, 0.76):
        for s, f in ((-1, 1), (1, -1)):
            q = [(-0.9 + 0.62 * cos(a), y + 0.05 * s, 0.62 + 0.62 * sin(a)) for a in np.arange(12) / 12 * 2 * pi]
            p.add(q, [tuple(range(12)) if f < 0 else tuple(reversed(range(12)))], tint(DARK_WOOD, 1.15))
        a = np.arange(13) / 12 * 2 * pi
        p.sheet([[(-0.9 + 0.62 * cos(b), y + e, 0.62 + 0.62 * sin(b)) for b in a] for e in (-0.05, 0.05)], tint(DARK_WOOD, 0.8))
    for k in range(4):
        p.box((-0.9 + 0.03 * (k % 2), 0, 0.82 + 0.12 * k), (2.0 - 0.18 * k, 1.05 - 0.1 * k, 0.11), 0, 1, tint(FIRED, 0.88 + 0.08 * (k % 3)))
    return p


# --- Plantas -----------------------------------------------------------------------------------------------------
def reeds(seed=0, high=3.4, blades=20):
    """Mata de cañas del río, con sus penachos."""
    rng, p = np.random.default_rng(seed), Part()
    for k in range(blades):
        a, r = rng.uniform(0, 2 * pi), rng.uniform(0.1, 1.15)
        foot = vec(r * cos(a), r * sin(a), -0.5)
        lean = vec(rng.normal(0.12, 0.16), rng.normal(0, 0.16), 0) * high
        tip = foot * vec(1.15, 1.15, 0) + lean + vec(0, 0, high * rng.uniform(0.7, 1.05))
        side = vec(-sin(a * 3), cos(a * 3), 0) * rng.uniform(0.075, 0.13)
        tone = np.array(srgb(112, 126, 62)) * rng.uniform(0.75, 1.25)
        p.add([foot - side, foot + side, tip], [(0, 1, 2)], tuple(tone))
        if k % 3 == 0:
            p.add([tip - vec(0, 0, 0.55) - side * 1.5, tip - vec(0, 0, 0.55) + side * 1.5, tip + vec(0.12, 0, 0.12)], [(0, 1, 2)], tint(srgb(178, 156, 112), rng.uniform(0.85, 1.1)))
        else:
            mid = foot * 0.45 + tip * 0.55
            out = mid + vec(cos(a * 5), sin(a * 5), 0) * 0.55 + vec(0, 0, -0.15)
            p.add([mid - side * 0.7, mid + side * 0.7, out], [(0, 1, 2)], tuple(tone * 1.12))
    return p


# --- Babilonia -----------------------------------------------------------------------------------------------
DAUB = np.array((0.512, 0.356, 0.192))  # tono medio de la imagen del revoque
PLOT = 15.0  # lado del solar con que se dibujan las casas y los huertos: al colocarlos se estiran al suyo
GAP_DARK = (0.10, 0.075, 0.06)


def face(p, a, b, z0, z1, tone):
    """Un paño de pared, visto por la derecha de quien va de `a` a `b`."""
    p.add([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], [(0, 1, 2, 3)], tone)


def slab(p, rings, z, tone):
    """Un suelo plano, con huecos."""
    flat_ = [q for r in rings for q in r]
    for f in tessellate_polygon([[Vector((*q, 0.0)) for q in r] for r in rings]):
        (ax, ay), (bx, by), (cx, cy) = (flat_[i] for i in f)
        f = f if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else f[::-1]
        p.add([(*flat_[i], z) for i in f], [(0, 1, 2)], tone)


def oblong(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def ringed(p, ring, z0, z1, tone, inward=False):
    q = ring[::-1] if inward else ring
    for a, b in zip(q, q[1:] + q[:1]):
        face(p, a, b, z0, z1, tone)


def far_house(seed):
    """La misma casa, con menos caras, para los barrios que se ven de lejos."""
    rng, p, half = np.random.default_rng(930 + seed), Part(), PLOT / 2
    hue = [(1.0, 0.97, 0.92), (0.95, 0.90, 0.83), (1.05, 1.03, 0.99), (0.98, 0.92, 0.84)][seed % 4]
    tone = lambda k=1.0: tuple(np.array(hue) * k * rng.uniform(0.95, 1.05))  # noqa: E731
    roof, out = 4.0 + 0.4 * rng.random(), oblong(-half, -half, half, half)
    ringed(p, out, -1.6, roof + 0.6, tone(0.96))
    inner = oblong(-half + 0.6, -half + 0.6, half - 0.6, half - 0.6)
    slab(p, [out, inner[::-1]], roof + 0.6, tone(1.05))
    ringed(p, inner, roof, roof + 0.6, tone(0.9), True)
    cx, cy, w, d = rng.uniform(-1.6, 1.6), rng.uniform(0.4, 1.8), rng.uniform(4.8, 6.4), rng.uniform(4.6, 6.0)
    court = oblong(cx - w / 2, cy - d / 2, cx + w / 2, cy + d / 2)
    slab(p, [inner, court[::-1]], roof, tone(1.02))
    ringed(p, court, 0.1, roof, tone(0.88), True)
    slab(p, [court], 0.1, tone(0.84))
    side = 1 if seed % 2 else -1
    x0, x1 = sorted((side * (half - 1.0), side * (half - 4.2)))
    for r, high in ((oblong(x0, half - 4.6, x1, half - 0.9), 2.1), (oblong(-half + 0.9, -half + 0.9, half - (0.9 if seed % 4 == 1 else 6.4), court[0][1] - 0.4), 2.8))[:1 + seed % 3 % 2]:
        ringed(p, r, roof, roof + high, tone())
        slab(p, [r], roof + high, tone(1.05))
    return p


def house(seed):
    """Casa con patio, como las de Merkes: fachada en dientes, sin ventanas, azotea con pretil y un cuarto arriba."""
    rng, p, half = np.random.default_rng(900 + seed), Part(), PLOT / 2
    hue = [(1.0, 0.97, 0.92), (0.95, 0.90, 0.83), (1.06, 1.04, 1.0), (0.98, 0.92, 0.84), (1.02, 0.96, 0.88), (0.92, 0.88, 0.82)][seed % 6]
    tone = lambda k=1.0: tuple(np.array(hue) * k * rng.uniform(0.95, 1.05))  # noqa: E731
    roof, lip = 3.9 + 0.5 * rng.random(), 0.65
    # Contorno: la fachada del sur y la del este van en dientes de sierra.
    n, cut = int(rng.integers(3, 6)), 0.42
    out = []
    for k in range(n):
        a, b = -half + PLOT * k / n, -half + PLOT * (k + 1) / n
        out += [(a, -half + cut), (b, -half)]
    m = 3
    for k in range(m):
        a, b = -half + PLOT * k / m, -half + PLOT * (k + 1) / m
        out += [(half, a), (half - cut, b)] if k else [(half - cut, b)]
    out += [(-half, half)]
    ringed(p, out, -1.6, roof + lip, tone(0.96))
    inner = oblong(-half + 0.5, -half + 0.9, half - 0.9, half - 0.5)
    slab(p, [out, inner[::-1]], roof + lip, tone(1.05))
    ringed(p, inner, roof, roof + lip, tone(0.9), True)
    # El patio, con la sala grande al sur, a la sombra.
    w, d = rng.uniform(4.6, 6.2), rng.uniform(4.4, 5.8)
    cx, cy = rng.uniform(-1.6, 1.6), rng.uniform(0.6, 1.9)
    court = oblong(cx - w / 2, cy - d / 2, cx + w / 2, cy + d / 2)
    edge = oblong(cx - w / 2 - 0.35, cy - d / 2 - 0.35, cx + w / 2 + 0.35, cy + d / 2 + 0.35)
    slab(p, [inner, edge[::-1]], roof, tone(1.02))
    ringed(p, edge, roof, roof + 0.4, tone(0.95))
    slab(p, [edge, court[::-1]], roof + 0.4, tone(1.04))
    ringed(p, court, 0.12, roof + 0.4, tone(0.9), True)
    slab(p, [court], 0.12, tone(0.86))
    for (a, b), wide, high in (((court[1], court[0]), 1.7, 2.6), ((court[0], court[3]), 1.0, 2.0), ((court[3], court[2]), 1.0, 2.0)):  # puertas
        a, b = np.array(a), np.array(b)
        u = (b - a) / np.linalg.norm(b - a)
        c, o = a + (b - a) * rng.uniform(0.35, 0.65), np.array([u[1], -u[0]]) * 0.03
        face(p, tuple(c - u * wide / 2 + o), tuple(c + u * wide / 2 + o), 0.14, high, GAP_DARK)
    a, b = np.array(out[2 * (n // 2)]), np.array(out[2 * (n // 2) + 1])  # la de la calle
    u, c = (b - a) / np.linalg.norm(b - a), (a + b) / 2
    o = np.array([u[1], -u[0]])
    face(p, tuple(c - u * 0.95 + o * 0.03), tuple(c + u * 0.95 + o * 0.03), -0.4, 2.5, tone(1.12))
    face(p, tuple(c - u * 0.6 + o * 0.06), tuple(c + u * 0.6 + o * 0.06), -0.4, 2.1, GAP_DARK)

    def room(x0, y0, x1, y1, high, rim):
        r = oblong(x0, y0, x1, y1)
        if not rim:
            ringed(p, r, roof - 0.05, roof + high, tone())
            slab(p, [r], roof + high, tone(1.05))
            return
        ringed(p, r, roof - 0.05, roof + high + rim, tone())
        i = oblong(x0 + 0.4, y0 + 0.4, x1 - 0.4, y1 - 0.4)
        slab(p, [r, i[::-1]], roof + high + rim, tone(1.05))
        ringed(p, i, roof + high, roof + high + rim, tone(0.9), True)
        slab(p, [i], roof + high, tone(1.02))

    # Arriba: el hueco de la escalera, un cuarto o medio piso, según la casa.
    side = 1 if rng.random() < 0.5 else -1
    x0, x1 = sorted((side * (half - 1.4), side * (half - 1.4 - rng.uniform(2.6, 3.4))))
    room(x0, edge[2][1] - 1.0, x1, half - 0.9, 2.1, 0)
    o = -side
    q = x0 if o < 0 else x1
    a, b = (q + o * 0.03, half - 2.4), (q + o * 0.03, half - 3.4)
    face(p, *((a, b) if o < 0 else (b, a)), roof, roof + 1.8, GAP_DARK)
    if seed % 3 == 1:
        room(-half + 0.9, -half + 1.2, half - (1.4 if seed % 2 else 6.2), edge[0][1] - 0.5, 2.9, 0.5)
    elif seed % 3 == 2:
        room(side * -1 * (half - 3.0) - 1.9, -half + 1.3, side * -1 * (half - 3.0) + 1.9, edge[0][1] - 0.4, 2.4, 0)
    # Lo que hay en la azotea: esteras con dátiles o ropa al sol, un toldo de caña y un horno.
    for k in range(2):
        x, y = side * rng.uniform(1.5, 4.5) * (1 if k else -1), rng.uniform(-half + 1.9, edge[0][1] - 1.9) if seed % 3 == 0 else half - 1.9
        a, b = rng.uniform(0.7, 1.2), rng.uniform(0.6, 1.0)
        if abs(x) < half - 2.6:
            slab(p, [oblong(x - a, y - b, x + a, y + b)], roof + 0.05, [(1.0, 0.72, 0.46), (0.72, 0.5, 0.34), (1.18, 1.16, 1.1), (0.78, 0.62, 0.6)][int(rng.integers(4))])
    if seed % 2 == 0:  # toldo sobre un lado del patio
        x0, x1, y0 = court[0][0], court[1][0], court[2][1]
        p.add([(x0, y0 - 2.2, roof - 0.3), (x1, y0 - 2.2, roof - 0.5), (x1, y0, roof + 0.3), (x0, y0, roof + 0.3)], [(0, 1, 2, 3)], (0.92, 0.76, 0.5))
    return p


def plot(seed, rows=2):
    """Huerto con tapias de barro y bancales sembrados en hileras. `rows` son las hileras de cada bancal: una basta de lejos.

    Lleva la imagen del revoque, como las casas: los verdes van divididos entre su tono medio.
    """
    rng, p, half = np.random.default_rng(950 + seed), Part(), PLOT / 2
    mud = np.array([(1.0, 0.95, 0.88), (0.94, 0.89, 0.82), (1.0, 0.97, 0.92)][seed % 3])
    paint = lambda *c: np.array(srgb(*c)) / DAUB  # noqa: E731
    out, i = oblong(-half, -half, half, half), oblong(-half + 0.4, -half + 0.4, half - 0.4, half - 0.4)
    high = rng.uniform(1.3, 1.8)
    ringed(p, out, -1.2, high, tuple(mud * 0.97))
    slab(p, [out, i[::-1]], high, tuple(mud * 1.05))
    ringed(p, i, -0.2, high, tuple(mud * 0.9), True)
    slab(p, [i], 0.06, tuple(paint(122, 98, 70)))
    greens = [(96, 118, 56), (116, 130, 66), (78, 104, 52), (150, 146, 82), (128, 118, 66)]
    n = 4 + seed % 3
    for k in range(n):
        a, b = -half + 0.9 + (PLOT - 1.8) * k / n, -half + 0.9 + (PLOT - 1.8) * (k + 1) / n - 0.45
        cut = rng.uniform(-3, 3)
        for y0, y1 in ((-half + 0.9, cut - 0.3), (cut + 0.3, half - 0.9)):
            c, tall = paint(*greens[int(rng.integers(len(greens)))]) * rng.uniform(0.85, 1.15), rng.uniform(0.3, 0.75)
            for r in range(rows):  # cada hilera, un lomo de hojas: una cara mira al sol y la otra no
                x0, x1 = a + (b - a) * r / rows, a + (b - a) * (r + 1) / rows - 0.12
                y = np.linspace(y0, y1, rows + 1)
                ridge = [((x0 + x1) / 2 + rng.normal(0, 0.10), q, tall * rng.uniform(0.7, 1.2)) for q in y]
                for j in range(rows):
                    shade_ = rng.uniform(0.82, 1.18)
                    p.add([(x0, y[j], 0.07), (x0, y[j + 1], 0.07), ridge[j + 1], ridge[j]], [(3, 2, 1, 0)], tuple(c * shade_))
                    p.add([(x1, y[j], 0.07), (x1, y[j + 1], 0.07), ridge[j + 1], ridge[j]], [(0, 1, 2, 3)], tuple(c * shade_ * 1.06))
    return p


def far_palm(seed, height=9.0):
    """Palmera con pocas hojas, para poner muchas."""
    rng, p = np.random.default_rng(970 + seed), Part()
    bend = rng.uniform(0.2, 1.1)
    top = vec(bend, 0.1, height)
    p.tube([(0, 0, -0.3), (bend * 0.3, 0.05, height * 0.55), top], [0.32, 0.22, 0.24], 3, srgb(120, 95, 68), caps=False)
    n = 9
    for k in range(n):
        a = 2 * pi * k / n * 2 + rng.normal(0, 0.15)
        lift = rng.uniform(0.25, 0.95) if k < 7 else rng.uniform(-0.3, 0.0)
        size = rng.uniform(3.4, 4.4) * (1 if k < 7 else 0.8)
        d, side = vec(cos(a), sin(a), 0), vec(-sin(a), cos(a), 0)
        rib = [top + d * size * s * (1 - 0.1 * s) + vec(0, 0, size * (lift * s - (0.62 + 0.3 * lift) * s * s)) for s in (0.0, 0.5, 1.0)]
        tone = np.array(srgb(94, 114, 58) if k < 7 else srgb(134, 122, 74)) * rng.uniform(0.78, 1.18)
        wide = np.array([0.3, 1.0, 0.12]) * size * 0.19
        for s in range(2):
            for z in (-1, 1):
                o0, o1 = (rib[s + j] + side * z * wide[s + j] + vec(0, 0, -wide[s + j] * 0.55) for j in (0, 1))
                p.add([rib[s], rib[s + 1], o1, o0], [(0, 1, 2, 3) if z < 0 else (3, 2, 1, 0)], tuple(tone * (1.06 if z > 0 else 0.92) * (0.9 + 0.12 * s)))
    return p


def merlon(tone, stepped=True):
    """Almena, casi siempre escalonada."""
    p = Part()
    if not stepped:
        p.box((0, 0, 0), (1.5, 0.6, 1.2), 0, (0.62, 1.0), tone)
        return p
    p.box((0, 0, 0), (1.45, 0.58, 0.66), 0, 1, tone)
    p.box((0, 0, 0.66), (0.68, 0.58, 0.62), 0, 1, tuple(np.array(tone) * 1.06))
    return p


def dressed(pose, seed, cloth, over=None, load=None, beard=True, bald=False):
    """Como los describe Heródoto: túnica larga, manto corto encima, pelo largo y, a menudo, bastón."""
    skin = SKINS[seed % 3]
    p = life.person(pose, "robe" if pose != "work" else "tunic", seed, skin, cloth, skin if bald else HAIR, load)
    if pose in ("work", "sit"):
        return p
    lean = 0.03 if pose == "carry" else 0.02
    if over is not None:  # manto sobre un hombro
        q = lambda x, y, z: vec(x + lean * z, y, z)  # noqa: E731
        p.sheet([[q(0.17, -0.20, 0.78), q(0.20, 0.02, 0.86), q(0.12, 0.22, 1.0)], [q(0.10, -0.12, 1.42), q(0.12, 0.06, 1.46), q(0.06, 0.20, 1.44)]], over)
        p.sheet([[q(-0.12, 0.23, 0.86), q(-0.20, 0.02, 0.80), q(-0.16, -0.21, 0.74)], [q(-0.08, 0.20, 1.44), q(-0.11, 0.04, 1.47), q(-0.08, -0.13, 1.43)]], over)
    if not bald:
        p.box((-0.07, 0, 1.40), (0.08, 0.17, 0.20), 0, 0.9, HAIR)
        if beard and pose != "carry":
            p.box((0.13, 0, 1.44), (0.05, 0.09, 0.13), 0, 1, HAIR, bottom=True)
    return p


def litter():
    """La estatua del dios en andas, bajo un dosel, con ocho cargadores. Es nuestra: no se sabe cómo la llevaban."""
    p = Part()
    gold, red, white = srgb(206, 158, 72), srgb(150, 62, 48), srgb(226, 218, 200)
    for y in (-0.62, 0.62):
        p.tube([(-3.0, y, 1.42), (3.0, y, 1.42)], 0.05, 4, DARK_WOOD)
    p.box((0, 0, 1.44), (2.3, 1.5, 0.14), 0, 1, srgb(128, 88, 54), bottom=True)
    p.box((0, 0, 1.58), (2.1, 1.3, 0.22), 0, 1, red)
    p.box((-0.35, 0, 1.80), (0.8, 0.8, 0.55), 0, 1, gold)  # trono
    p.box((-0.68, 0, 2.35), (0.14, 0.8, 0.8), 0, 1, gold)
    p.sheet([[(0.35 * cos(a) - 0.1, 0.3 * sin(a), 1.82) for a in np.linspace(0, 2 * pi, 7)[:-1]], [(0.24 * cos(a) - 0.28, 0.24 * sin(a), 2.62) for a in np.linspace(0, 2 * pi, 7)[:-1]], [(0.26 * cos(a) - 0.3, 0.3 * sin(a), 2.95) for a in np.linspace(0, 2 * pi, 7)[:-1]]], srgb(66, 88, 130), closed=True)
    p.blob((-0.28, 0, 3.12), (0.15, 0.14, 0.19), 0, 1, srgb(150, 104, 70), 3, 6)
    p.lathe([(0.17, 0), (0.15, 0.30), (0.10, 0.36)], (-0.3, 0, 3.18), 6, gold)
    for x in (-0.95, 0.95):
        for y in (-0.6, 0.6):
            p.tube([(x, y, 1.6), (x, y, 3.85)], 0.035, 4, gold, caps=False)
    p.box((0, 0, 3.85), (2.3, 1.55, 0.10), 0, 1, white, bottom=True)
    p.box((0, 0, 3.70), (2.34, 1.59, 0.16), 0, 1, red)
    for x in (-2.6, -1.75, 1.75, 2.6):
        for y in (-0.62, 0.62):
            q = life.person("walk", "robe", int(x * 10) % 3, SKINS[int(abs(x * 7)) % 3], white, SKINS[0])
            p.join(q, vec(x, y * 1.0, 0))
    return p


def standard(seed):
    """Quien lleva una insignia: el dragón o la azada de Marduk en lo alto de una vara."""
    p = dressed("walk", seed, srgb(222, 214, 196), srgb(150, 62, 48))
    p.tube([(0.30, 0.16, 0.7), (0.30, 0.16, 3.1)], 0.025, 3, DARK_WOOD, caps=False)
    gold = srgb(206, 158, 72)
    if seed % 2:
        p.add([(0.30, 0.16, 3.65), (0.30, -0.05, 3.1), (0.30, 0.37, 3.1)], [(0, 1, 2), (2, 1, 0)], gold)
    else:
        p.lathe([(0.02, 0), (0.17, 0.10), (0.17, 0.16), (0.02, 0.26)], (0.30, 0.16, 3.08), 6, gold)
    return p


def drummer(seed):
    p = dressed("walk", seed, srgb(196, 160, 110), None, bald=True)
    p.lathe([(0.02, 0), (0.20, 0.02), (0.20, 0.30), (0.02, 0.32)], (0.34, 0, 0.86), 7, srgb(142, 74, 50))
    return p


def spearman(seed):
    p = life.person("walk", "tunic", seed, SKINS[seed % 3], srgb(168, 128, 86), HAIR)
    p.tube([(0.16, -0.32, 0.25), (0.16, -0.32, 2.35)], 0.018, 3, DARK_WOOD, caps=False)
    p.lathe([(0.10, 0), (0.13, 0.05), (0.02, 0.26)], (0.03, 0, 1.70), 6, srgb(150, 118, 70))
    p.add([(0.16, -0.32, 2.62), (0.16, -0.38, 2.34), (0.16, -0.26, 2.34)], [(0, 1, 2), (2, 1, 0)], srgb(150, 146, 140))
    disc = [(0.26 * cos(a), 0.40, 1.12 + 0.34 * sin(a)) for a in np.linspace(0, 2 * pi, 9)[:-1]]
    p.add(disc, [tuple(range(8)), tuple(range(7, -1, -1))], srgb(158, 88, 60))
    return p


def stall(seed):
    """Puesto de calle: un toldo sobre cuatro palos, con tinajas y cestos."""
    p, rng = Part(), np.random.default_rng(980 + seed)
    tone = [srgb(176, 92, 62), srgb(196, 160, 104), srgb(112, 116, 128), srgb(208, 194, 164)][seed % 4]
    for x in (-1.5, 1.5):
        for y in (-1.1, 1.1):
            p.tube([(x, y, -0.2), (x, y, 2.2 if y < 0 else 1.9)], 0.04, 3, DARK_WOOD, caps=False)
    g = [[(-1.7 + 3.4 * i / 4, -1.4 + 2.8 * j / 2, 2.3 - 0.17 * j - 0.10 * (i % 2)) for i in range(5)] for j in range(3)]
    p.sheet(g, [[tuple(np.array(tone) * rng.uniform(0.9, 1.08)) for _ in range(4)] for _ in range(2)])
    p.sheet([[(x, y, z - 0.03) for x, y, z in r] for r in g], tuple(np.array(tone) * 0.55), flip=True)
    p.box((0, -0.3, 0), (2.4, 0.9, 0.42), 0, 0.95, srgb(150, 122, 88))
    for k in range(5):
        x = -0.95 + 0.47 * k
        p.lathe([(0.14, 0), (0.19, 0.12), (0.12, 0.20)], (x, -0.3 + rng.normal(0, 0.08), 0.42), 5, [srgb(168, 104, 70), REED, srgb(150, 60, 40), srgb(196, 150, 66), srgb(104, 120, 60)][k])
    for x in (-1.2, 1.25):
        p.lathe([(0.10, 0), (0.24, 0.30), (0.20, 0.58), (0.09, 0.70), (0.12, 0.78)], (x, 0.7, 0), 6, srgb(172, 112, 78))
    return p


def city():
    """Alta de lo que solo sale en `real`."""
    for k in range(12):
        life.add(f"casa-{k}", lambda k=k: house(k), 6.8, reach=5.0)
    for k in range(8):
        life.add(f"casa-l{k}", lambda k=k: far_house(k), 6.8, reach=5.0)
    life.SKINS["casa"] = ("revoque", 9.0)
    for k in range(3):
        life.add(f"huerto-{k}", lambda k=k: plot(k), 2.4)
        life.add(f"huerto-l{k}", lambda k=k: plot(k, 1), 2.4)
    life.SKINS["huerto"] = ("revoque", 9.0)
    for k in range(4):
        life.add(f"palm-l{k}", lambda k=k: far_palm(k, 7.6 + 1.1 * k), 13.0)
    # Las almenas llevan la misma imagen que su muro, así que su color solo la matiza.
    for name, stone, metres, tone, stepped in (("adobe", "adobe", 8.0, (0.98, 0.93, 0.85), False), ("revoque", "revoque", 10.0, (1.0, 0.96, 0.9), False), ("cal", "cal", 10.0, (1.0, 0.99, 0.96), True),
                                               ("ladrillo", "ladrillo", 8.0, (1.02, 0.96, 0.9), False), ("azul", "azul", 4.0, (1.0, 1.0, 1.0), True)):
        life.add(f"almena-{name}", lambda tone=tone, stepped=stepped: merlon(tone, stepped), 2.0)
        life.SKINS[f"almena-{name}"] = (stone, metres)
    for k in range(len(COATS)):
        life.add(f"cow-toro-{k}", lambda k=k: bull(k), 1.9)
    linen, white, wool = srgb(214, 202, 176), srgb(230, 224, 208), srgb(190, 158, 118)
    for k, (cloth, over) in enumerate(((linen, white), (DYES["rojo"], white), (wool, None), (DYES["azul"], linen), (DYES["ocre"], white), (DYES["pardo"], linen))):
        life.add(f"man-ciudad-{k}", lambda k=k, cloth=cloth, over=over: dressed("staff" if k % 2 == 0 else "walk", k, cloth, over), 2.1)
        life.add(f"man-parado-{k}", lambda k=k, cloth=cloth, over=over: dressed("staff" if k % 3 == 0 else "stand", k + 1, cloth, over), 2.1)
    for k, dye in enumerate(("azul", "crudo", "ocre", "rojo")):
        life.add(f"woman-ciudad-{k}", lambda k=k, dye=dye: life.person("walk", "gown", k, SKINS[k % 3], DYES[dye], HAIR), 2.2)
        life.add(f"woman-parada-{k}", lambda k=k, dye=dye: life.person("stand", "gown", k + 1, SKINS[(k + 1) % 3], DYES[dye], HAIR), 2.2)
    for k in range(3):
        life.add(f"man-sacerdote-{k}", lambda k=k: dressed("walk", k, white, None if k else srgb(150, 62, 48), bald=True), 2.1)
        life.add(f"man-lancero-{k}", lambda k=k: spearman(k), 2.7)
    life.add("man-insignia-0", lambda: standard(0), 3.8)
    life.add("man-insignia-1", lambda: standard(1), 3.8)
    life.add("man-tambor", lambda: drummer(1), 2.1)
    life.add("man-tambor-b", lambda: drummer(2), 2.1)
    life.add("man-andas", litter, 4.2)
    for k in range(4):
        life.add(f"puesto-{k}", lambda k=k: stall(k), 2.8)


def register():
    crew()
    city()
    life.add("boat-guffa", lambda: guffa(2.2, "betun"), 2.6)
    life.add("boat-guffa-b", lambda: guffa(1.9, "cana", cloth=("ocre", "pardo")), 2.6)
    life.add("boat-guffa-c", lambda: guffa(2.0, "tinajas", cloth=("azul", "crudo")), 2.6)
    life.add("boat-cana", reed_boat, 3.2)
    life.add("escala", lambda: ladder(10.4), 11.0)
    life.add("escala-corta", lambda: ladder(4.6), 5.0)
    life.add("pila-cocida", lambda: stack(FIRED, 1), 1.4)
    life.add("pila-cruda", lambda: stack(RAW, 2, (2.4, 0.9), 8), 1.4)
    life.add("canas", reeds_pile, 1.6)
    life.add("broza", brush, 1.9)
    life.add("esteras", mats, 1.1)
    life.add("caldero", cauldron, 2.0)
    life.add("frescos", fresh, 0.5)
    life.add("choza", hut, 3.0)
    life.add("paja", straw, 2.2)
    for k, name in enumerate("abc"):
        life.add(f"mancha-{name}", lambda k=k: splash(20 + k, (0.022, 0.017, 0.014), 1.0, drops=7), 0.4)
        life.add(f"charco-{name}", lambda k=k: splash(30 + k, srgb(122, 128, 130), 1.0, srgb(98, 74, 52), 0, 0.62), 0.4)
    life.add("ceniza", lambda: splash(41, srgb(150, 138, 122), 1.1, None, 9), 0.4)
    life.add("paja-suelta", strewn, 0.4)
    life.add("cascotes", lambda: rubble(1), 0.5)
    life.add("cascotes-b", lambda: rubble(2, 9, 0.9), 0.5)
    life.add("cestos", baskets, 0.8)
    life.add("sombrajo", shade, 2.9)
    life.add("tienda-a", lambda: tent(1, (112, 86, 68)), 3.0)
    life.add("tienda-b", lambda: tent(2, (158, 122, 88), (6.0, 4.0, 2.2)), 2.8)
    life.add("tienda-c", lambda: tent(3, (196, 170, 136), (8.6, 4.8, 2.6)), 3.2)
    life.add("cart-ladrillo", cart, 2.4)
    life.add("reed-a", lambda: reeds(1), 3.6)
    life.add("reed-b", lambda: reeds(2, 2.6, 16), 2.9)


register()
