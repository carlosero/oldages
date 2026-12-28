"""La gente de la isla, solo en `posible`: tres campamentos, uno por cada altura del mar, la pesca, las canoas y la marcha.

Todo es una suposición y lo dicen los textos. Las chozas siguen la planta de la de La Garma: 5 metros cuadrados, unos
2,5 metros de ancho por dentro y un anillo de piedras al pie.
"""

from math import atan2, cos, degrees, hypot, pi, radians, sin

import numpy as np

import plan as P
from comun import life, light
from comun.shapes import Part, srgb, to_object
from piezas import tone, wear

SKIN = [srgb(120, 80, 56), srgb(98, 64, 46), srgb(140, 96, 68), srgb(108, 72, 50)]
HAIR = srgb(34, 26, 24)
HIDES = [srgb(178, 146, 112), srgb(148, 114, 84), srgb(198, 172, 138), srgb(122, 94, 72), srgb(164, 130, 98)]
WOOD, STRAW, DARK = srgb(120, 90, 64), srgb(176, 146, 92), srgb(38, 28, 24)
CHILD = 0.68  # el tamaño de los niños, que usan las mismas figuras
FISH = srgb(186, 182, 172)


def spot(camp, dx, dy):
    x, y, *_ = P.CAMPS[camp]
    return x + dx, y + dy


def toward(a, b):
    """Giro para mirar desde `a` hacia `b`."""
    return degrees(atan2(b[1] - a[1], b[0] - a[0]))


# --- Chozas ----------------------------------------------------------------------------------------
def hut(skins, sticks, stones, at, turn, seed, r=1.5, high=2.25):
    """Choza de palos y pieles: la cubierta se hunde entre palo y palo, y la puerta mira hacia `turn`."""
    rng = np.random.default_rng(seed)
    poles = 9
    n = 2 * poles
    t0 = radians(turn)
    t = t0 + (np.arange(n) - 0.5) / n * 2 * pi  # la puerta cae entre las columnas 0 y 1
    oval, lean = rng.uniform(0.92, 1.10), rng.normal(0, 0.05, 2) * high
    wave = 1 + 0.05 * np.sin(2 * t + rng.uniform(0, 6))
    rows = []
    for k, (w, z) in enumerate(((1.0, -0.06), (0.96, 0.16), (0.84, 0.36), (0.62, 0.62), (0.36, 0.83), (0.13, 0.985))):
        sag = 1 - 0.085 * sin(pi * min(1, z + 0.1)) * (np.arange(n) % 2)
        rad = r * w * sag * wave * rng.uniform(0.985, 1.015, n)
        rows.append(np.c_[at[0] + lean[0] * z + rad * np.cos(t) * oval, at[1] + lean[1] * z + rad * np.sin(t) / oval, at[2] + high * z + rng.normal(0, 0.012, n)])
    own = tone(HIDES[seed % 5], rng.uniform(0.9, 1.08))
    streak = 1 + 0.10 * np.sin(1.3 * np.arange(n) + rng.uniform(0, 6))
    for k in range(5):
        for i in range(n):
            j = (i + 1) % n
            if i == 0 and k < 3:
                continue  # la puerta
            c = tone(own, streak[i] * (0.70, 0.90, 1.0, 1.06, 0.86)[k])  # sucia abajo y ahumada arriba
            q = [rows[k][i], rows[k][j], rows[k + 1][j], rows[k + 1][i]]
            skins.add(q, [(0, 1, 2, 3)], c)
            skins.add([(p - [at[0], at[1], 0]) * [0.96, 0.96, 1] + [at[0], at[1], -0.02] for p in q][::-1], [(0, 1, 2, 3)], tone(DARK, 1.2))
    # La piel que cierra la puerta, recogida a un lado.
    a, b = rows[2][1], rows[2][2] + 0.10 * np.array([cos(t[2]), sin(t[2]), 0])
    out = np.array([cos(t0 + 0.35), sin(t0 + 0.35), 0])
    skins.add([rows[3][1], a, a + 0.42 * out + [0, 0, -0.10], rows[3][1] + 0.25 * out], [(0, 1, 2, 3), (3, 2, 1, 0)], tone(HIDES[1], 0.9))
    skins.add([a, rows[0][1] + [0, 0, 0.25], rows[0][1] + 0.62 * out + [0, 0, 0.32], a + 0.42 * out + [0, 0, -0.10]], [(0, 1, 2, 3), (3, 2, 1, 0)], tone(HIDES[1], 0.8))
    top = np.array([at[0] + lean[0], at[1] + lean[1], at[2] + high * 0.93])
    for k in range(poles):  # las puntas de los palos, cruzadas arriba
        g = t[2 * k] + 0.05
        way = np.array([cos(g), sin(g), 0])
        up = high * rng.uniform(0.17, 0.30)
        sticks.tube([tuple(top + 0.17 * way), tuple(top - 0.30 * way * rng.uniform(0.7, 1.2) + [0, 0, up])], [0.032, 0.022], 3, tone(WOOD, rng.uniform(0.7, 1.1)))
    for k in range(13):  # anillo de piedras
        g = t0 + 0.42 + (2 * pi - 0.84) * k / 12
        size = rng.uniform(0.15, 0.27)
        stones.blob((at[0] + (r + 0.10) * cos(g) * oval, at[1] + (r + 0.10) * sin(g) / oval, at[2] + 0.05), (size * 1.2, size, size * 0.8), 0.18, seed * 20 + k, tone(srgb(160, 150, 132), rng.uniform(0.7, 1.1)), 3, 6)


def shelter(skins, sticks, at, turn, seed, wide=3.4):
    """Paravientos: dos horquillas, un travesaño y una piel tendida hasta el suelo por la espalda."""
    rng = np.random.default_rng(seed)
    c, s = cos(radians(turn)), sin(radians(turn))
    put = lambda x, y, z: (at[0] + x * c - y * s, at[1] + x * s + y * c, at[2] + z)  # noqa: E731
    for y in (-wide / 2, wide / 2):
        sticks.tube([put(0.5, y, -0.2), put(0.45, y * 0.98, 1.75)], 0.045, 4, WOOD)
    sticks.tube([put(0.45, -wide / 2 - 0.25, 1.66), put(0.45, wide / 2 + 0.25, 1.70)], 0.04, 4, tone(WOOD, 0.9))
    grid = [[put(0.45 - 1.9 * u, wide * (v - 0.5) * (1 + 0.08 * u), 1.68 * (1 - u) ** 1.15 - 0.12 * sin(pi * v) * sin(pi * u) + 0.02) for v in np.linspace(0, 1, 6)] for u in np.linspace(0, 1, 5)]
    colors = [[tone(HIDES[rng.integers(5)], rng.uniform(0.85, 1.05)) for _ in range(5)] for _ in range(4)]
    skins.sheet(grid, colors)
    skins.sheet(np.array(grid) - [0, 0, 0.025], tone(HIDES[3], 0.55), flip=True)


def pit(part, at, r=1.7, seed=0):
    """Mancha de ceniza y carbón alrededor del fuego, un dedo por encima del suelo."""
    rng = np.random.default_rng(seed)
    n = 14
    t = np.arange(n) / n * 2 * pi
    v = [(at[0], at[1], at[2] + 0.07)]
    for w, z in ((0.45, 0.06), (0.8, 0.045), (1.0, -0.10)):
        v += [(at[0] + r * w * k * cos(a), at[1] + r * w * k * sin(a), at[2] + z) for a, k in zip(t, rng.uniform(0.85, 1.15, n))]
    q = lambda i: (i + 1) % n  # noqa: E731
    faces = [(0, 1 + i, 1 + q(i)) for i in range(n)] + [(1 + m * n + i, 1 + (m + 1) * n + i, 1 + (m + 1) * n + q(i), 1 + m * n + q(i)) for m in range(2) for i in range(n)]
    part.add(v, faces, [tone(srgb(70, 60, 56), rng.uniform(0.7, 1.2)) for _ in range(n)] + [tone(srgb(112, 98, 86), rng.uniform(0.8, 1.1)) for _ in range(n)] + [tone(srgb(160, 138, 112), rng.uniform(0.9, 1.05)) for _ in range(n)])


# --- Enseres ---------------------------------------------------------------------------------------
def rack(seed):
    """Secadero: dos trípodes, dos varas y tiras de pescado."""
    rng = np.random.default_rng(seed)
    p = Part()
    for x in (-1.3, 1.3):
        for dy, dx in ((-0.45, 0.1), (0.45, 0.1), (0.0, -0.35 * np.sign(x))):
            p.tube([(x - dx, dy, -0.1), (x, 0, 1.62)], [0.034, 0.024], 3, tone(WOOD, rng.uniform(0.75, 1.1)), caps=False)
    for y, z in ((0.05, 1.52), (-0.06, 1.05)):
        p.tube([(-1.55, y, z), (0, y, z - 0.04), (1.55, y, z)], 0.022, 3, tone(WOOD, 0.9), caps=False)
        for k in range(12):
            x, w, h = -1.15 + 2.3 * k / 11 + rng.normal(0, 0.03), rng.uniform(0.05, 0.08), rng.uniform(0.24, 0.38)
            v = [(x - w, y, z), (x + w, y, z), (x + 0.6 * w, y + 0.02, z - h), (x - 0.6 * w, y + 0.02, z - h)]
            p.add(v, [(0, 1, 2, 3), (3, 2, 1, 0)], tone(FISH if k % 3 else srgb(168, 118, 92), rng.uniform(0.75, 1.05)))
    return p


def frame(seed):
    """Bastidor con una piel tensada, para rasparla."""
    p = Part()
    for x in (-0.85, 0.85):
        p.tube([(x, 0, -0.1), (x * 0.96, -0.35, 1.75)], 0.035, 4, WOOD, caps=False)
        p.tube([(x * 0.9, -0.95, -0.1), (x * 0.95, -0.33, 1.6)], 0.025, 3, tone(WOOD, 0.8), caps=False)
    for z, y in ((0.22, -0.07), (1.68, -0.335)):
        p.tube([(-1.05, y, z), (1.05, y, z)], 0.03, 4, tone(WOOD, 0.9), caps=False)
    edge = [(-0.62, 0.36), (-0.22, 0.30), (0.0, 0.42), (0.22, 0.30), (0.62, 0.36), (0.58, 0.72), (0.70, 1.12), (0.60, 1.54), (0.2, 1.50), (0.0, 1.60), (-0.2, 1.50), (-0.60, 1.54), (-0.70, 1.12), (-0.58, 0.72)]
    v = [(x, -0.09 - 0.185 * (z - 0.3) + 0.02, z) for x, z in edge]
    p.add(v, [tuple(range(len(v))), tuple(range(len(v)))[::-1]], srgb(206, 172, 134))
    for x, z in (edge[0], edge[4], edge[7], edge[11], edge[6], edge[12]):
        p.tube([(x, -0.09 - 0.185 * (z - 0.3) + 0.02, z), (x * 1.35, -0.05 - 0.19 * (z - 0.3), z * 1.04)], 0.008, 3, STRAW, caps=False)
    return p


def basket(part, x, y, s, fill, seed):
    part.lathe([(0.17 * s, 0), (0.27 * s, 0.17 * s), (0.25 * s, 0.32 * s), (0.22 * s, 0.32 * s), (0.20 * s, 0.24 * s)], (x, y, 0), 8, tone(STRAW, 0.85 + 0.1 * (seed % 3)))
    part.lathe([(0.21 * s, 0.24 * s), (0.10 * s, 0.31 * s), (0.0, 0.33 * s)], (x, y, 0), 8, fill)


def acorns(seed=0):
    """Cestos de bellotas y piñones, y una losa con su mano para partirlos."""
    p = Part()
    nut, pine = srgb(120, 78, 44), srgb(78, 52, 38)
    for x, y, s, fill in ((-0.75, 0.15, 1.15, nut), (-0.45, 0.72, 0.95, pine), (-1.05, 0.75, 0.85, nut), (0.95, 0.65, 1.0, nut)):
        basket(p, x, y, s, fill, int(10 * x))
    p.box((0.25, -0.10, -0.02), (0.72, 0.46, 0.15), 14, 0.92, srgb(178, 170, 154))
    p.blob((0.28, -0.08, 0.17), (0.13, 0.075, 0.055), 0.08, 2, srgb(140, 132, 122), 3, 6)
    rng = np.random.default_rng(seed)
    for _ in range(26):  # cáscaras por el suelo
        x, y = rng.normal(0.25, 0.5), rng.normal(0.1, 0.42)
        p.add([(x, y, 0.02), (x + 0.05, y + 0.01, 0.02), (x + 0.02, y + 0.05, 0.045)], [(0, 1, 2)], tone(nut, rng.uniform(0.9, 1.7)))
    return p


def firewood(seed=0):
    rng = np.random.default_rng(seed)
    p = Part()
    for k in range(17):
        row = 0 if k < 7 else 1 if k < 13 else 2
        y = (k - (0, 7, 13)[row]) * 0.17 - (0.55, 0.45, 0.28)[row]
        long, a = rng.uniform(0.6, 0.95), rng.normal(0, 0.10)
        p.tube([(-long, y - a, 0.08 + 0.15 * row), (long, y + a, 0.09 + 0.15 * row + rng.normal(0, 0.02))], rng.uniform(0.04, 0.08), 4, tone(srgb(146, 116, 88), rng.uniform(0.65, 1.15)))
    return p


def shells(seed=0):
    """Montón de conchas, de medio metro de alto, con carbón y huesos entre ellas."""
    rng = np.random.default_rng(seed)
    p = Part()
    n, rows = 22, []
    t = np.arange(n) / n * 2 * pi
    for w, z in ((1.0, -0.08), (0.88, 0.12), (0.70, 0.27), (0.46, 0.40), (0.22, 0.48)):
        rows.append(np.c_[2.1 * w * np.cos(t) * rng.uniform(0.9, 1.1, n), 1.5 * w * np.sin(t) * rng.uniform(0.9, 1.1, n), np.full(n, z) + rng.normal(0, 0.022, n)])
    under = srgb(172, 160, 144)
    p.sheet(rows, [[tone(under, rng.uniform(0.88, 1.10)) for _ in range(n)] for _ in range(4)], closed=True)
    p.add([*rows[4], (0, 0, 0.53)], [(i, (i + 1) % n, n) for i in range(n)], [tone(under, rng.uniform(0.9, 1.1)) for _ in range(n)])
    for _ in range(560):
        a, d = rng.uniform(0, 2 * pi), rng.uniform(0, 1) ** 0.6 * 1.25
        x, y = 2.1 * d * cos(a), 1.5 * d * sin(a)
        z = 0.05 + (0.53 * (1 - d**1.7) if d < 1 else 0.0)
        s, b = rng.uniform(0.045, 0.10), rng.uniform(0, 2 * pi)
        c = [srgb(236, 230, 216), srgb(228, 206, 180), srgb(112, 104, 112), srgb(206, 196, 184), srgb(240, 236, 226)][rng.integers(5)]
        p.add([(x + s * cos(b + g), y + s * sin(b + g), z + rng.uniform(-0.01, 0.045)) for g in (0, 2.1, 4.2)], [(0, 1, 2)], tone(c, rng.uniform(0.85, 1.05)))
    return p


def bundle(seed=0):
    """Pieles enrolladas y un cesto, listos para irse."""
    p = Part()
    p.tube([(-0.5, 0, 0.17), (0.5, 0.04, 0.17)], 0.17, 6, HIDES[1])
    p.tube([(-0.42, 0.30, 0.15), (0.45, 0.36, 0.15)], 0.15, 6, HIDES[3])
    p.tube([(-0.4, 0.14, 0.42), (0.42, 0.18, 0.42)], 0.14, 6, HIDES[4])
    basket(p, 0.85, 0.2, 1.0, srgb(120, 78, 44), 1)
    return p


def hearth(seed=0):
    """Hogar: piedras tiznadas en corro, brasas y ramas con la punta dentro."""
    rng = np.random.default_rng(seed)
    p = Part()
    for k in range(9):
        a, d = 2 * pi * k / 9 + rng.normal(0, 0.12), rng.uniform(0.56, 0.68)
        p.blob((d * cos(a), d * sin(a), 0.04), (rng.uniform(0.13, 0.20), rng.uniform(0.11, 0.17), rng.uniform(0.09, 0.14)), 0.2, k, (*tone(srgb(118, 110, 102), rng.uniform(0.5, 1.05)), 1.0), 3, 6)
    p.lathe([(0.50, 0.0), (0.34, 0.06), (0.0, 0.10)], (0, 0, 0), 9, (*srgb(255, 104, 34), 0.35))
    for k in range(6):
        a = 2 * pi * k / 6 + rng.normal(0, 0.25)
        far = rng.uniform(0.55, 0.85)
        p.tube([(far * cos(a), far * sin(a), 0.10 + 0.06 * (k % 2)), (0.05 * cos(a), 0.05 * sin(a), 0.20)], [0.05, 0.035], 4, (*tone(srgb(66, 48, 38), rng.uniform(0.7, 1.3)), 1.0))
    return p


# --- Gente ------------------------------------------------------------------------------------------
def person(pose, dress, seed):
    return life.person(pose, dress, seed, SKIN[seed % 4], HIDES[(seed * 2 + 1) % 5] if dress == "tunic" else tone(HIDES[(seed + 3) % 5], 0.8), HAIR)


def seated(dress, seed):
    """Alguien sentado en una piedra."""
    p = Part().blob((-0.06, 0, 0.22), (0.27, 0.31, 0.24), 0.14, seed, srgb(150, 144, 130), 3, 6)
    p.join(person("sit", dress, seed), (0, 0, 0.0))
    return p


def spear(dress, seed):
    """De pie en el agua, con la lanza preparada."""
    p = person("stand", dress, seed)
    p.tube([(-0.55, -0.24, 1.75), (1.15, -0.30, 0.35)], [0.016, 0.012], 3, WOOD, caps=False)
    return p


def gatherer(seed):
    """Agachada, con un cesto al lado: marisquea."""
    p = person("work", "tunic", seed)
    basket(p, 0.45, 0.42, 0.9, srgb(66, 62, 78), 2)
    return p


def dugout(crew=2, load=0, seed=0):
    """Canoa de un tronco: seis metros por setenta centímetros, con la línea de agua en el cero."""
    p = Part()
    long, half, sections, n = 6.0, 0.36, 9, 7
    outer, inner = [], []
    for s in np.linspace(-1, 1, sections):
        k = max(0.0, 1 - abs(s) ** 3.2) ** 0.6
        t = np.linspace(-pi / 2, pi / 2, n)
        w, up, deep = half * (0.16 + 0.84 * k), 0.30 + 0.16 * abs(s) ** 3, 0.20 * k + 0.02
        outer.append(np.c_[np.full(n, s * long / 2), w * np.sin(t), up - (up + deep) * np.cos(t) ** 0.7])
        inner.append(np.c_[np.full(n, s * long / 2 * 0.95), 0.82 * w * np.sin(t), up - (up + 0.4 * deep) * np.cos(t) ** 0.7 * 0.86])
    rng = np.random.default_rng(seed)
    bark = srgb(116, 82, 58)
    p.sheet(outer, [[tone(bark, rng.uniform(0.82, 1.08)) for _ in range(n - 1)] for _ in range(sections - 1)])
    p.sheet(inner, tone(bark, 0.52), flip=True)
    for end in (0, -1):  # la proa y la popa, cerradas
        p.add(outer[end], [tuple(range(n)), tuple(range(n))[::-1]], tone(bark, 0.92))
    for side in (0, n - 1):  # el canto de la borda
        a, b = np.array([r[side] for r in outer]), np.array([r[side] for r in inner])
        p.sheet([a, b], tone(bark, 1.35), flip=side == 0)
    for k in range(crew):
        x = -1.9 + 3.8 * k / max(1, crew - 1) if crew > 1 else -1.6
        p.join(person("row", "tunic" if k % 2 else "hide", seed + k), (x, 0, -0.30), 0)
        side = -1 if k % 2 else 1
        p.tube([(x + 0.50, -side * 0.06, 0.98), (x + 0.62, side * 0.52, -0.18)], 0.018, 3, tone(WOOD, 1.2), caps=False)
        p.box((x + 0.62, side * 0.56, -0.36), (0.03, 0.16, 0.38), 0, 1, tone(WOOD, 1.1))
    for k in range(load):
        x = -0.6 + 1.2 * k
        p.blob((x, 0, 0.26), (0.46, 0.27, 0.22), 0.15, seed + k, HIDES[(seed + k) % 5], 3, 6)
    return p


def tilted(part, rise):
    """La misma pieza, con la proa más alta: `rise` son metros que sube por cada metro de largo."""
    part.v = [v + np.c_[np.zeros((len(v), 2)), v[:, 0] * rise] for v in part.v]
    return part


def register():
    for dress, name in (("hide", "man"), ("tunic", "woman")):
        for k, pose in enumerate(("stand", "walk", "work", "carry", "staff")):
            for j in range(2):
                load = "wood" if name == "man" else "basket"
                life.add(f"{name}-isla-{pose}-{j}", lambda pose=pose, dress=dress, s=k + 5 * j + (name == "woman"), load=load:
                         life.person(pose, dress, s, SKIN[s % 4], HIDES[(s * 2 + 1) % 5] if dress == "tunic" else tone(HIDES[(s + 3) % 5], 0.8), HAIR, load), 2.7 if pose == "carry" else 2.1, life.ACTS.get(pose))
    for k in range(4):
        life.add(f"sentado-{k}", lambda k=k: seated("tunic" if k % 2 else "hide", k), 1.7, {})
    life.add("child-isla-0", lambda: person("walk", "tunic", 6), 2.0)
    life.add("child-isla-1", lambda: person("walk", "tunic", 3), 2.0)
    life.add("nino-sentado-0", lambda: seated("tunic", 2), 1.7, {})
    life.add("nino-sentado-1", lambda: seated("tunic", 5), 1.7, {})
    for k in range(3):
        life.add(f"pescador-{k}", lambda k=k: spear("hide", k), 2.1, {"SHORE": "0.15, 0.95"})
        life.add(f"marisca-{k}", lambda k=k: gatherer(k + 1), 1.8, {"WORK": "", "SHORE": "-0.55, 0.3"})
    life.add("secadero-0", lambda: rack(1), 2.0, {})
    life.add("secadero-1", lambda: rack(2), 2.0, {})
    life.add("bastidor", lambda: frame(1), 2.0, {})
    life.add("bellotas", acorns, 0.8, {})
    life.add("lena", firewood, 0.9, {})
    life.add("conchas", shells, 0.9, {})
    life.add("fardo", bundle, 0.9, {})
    life.add("hogar", hearth, 0.9, {})
    for k in range(2):
        life.add(f"canoe-isla-{k}", lambda k=k: dugout(2 + k, 1 - k, 4 + 3 * k), 1.6)
        life.add(f"canoe-marcha-{k}", lambda k=k: dugout(3, 2, 8 + 3 * k), 1.6)


# --- Levantarlo ---------------------------------------------------------------------------------------
HUTS = {  # corrimiento desde el centro, tamaño y pieza
    "playa": [(-13.5, -6.0, 1.52, 2.3), (-7.5, -12.5, 1.60, 2.4), (1.0, -15.0, 1.48, 2.2), (9.5, -12.0, 1.62, 2.45), (15.0, -5.0, 1.50, 2.25), (-16.5, 3.5, 1.42, 2.1)],
    "ladera": [(-9.0, -3.5, 1.5, 2.25), (-3.0, -9.0, 1.55, 2.35), (5.0, -8.5, 1.46, 2.2), (10.0, -2.0, 1.52, 2.3)],
}
OWNER = {"playa": "chozas", "ladera": "segundo-campamento", "alto": "ultimo-fuego"}


def unseen(ob):
    """Lo que llega cuando el mar ya ha subido no tapa el suelo al calcular la luz: su mancha negra se veía antes de que estuviera."""
    for how in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission"):
        setattr(ob, how, False)


def works(relief):
    """Chozas, paravientos y ceniza. Va antes que las copias, para que se apoyen encima."""
    for camp, huts in HUTS.items():
        skins, sticks, stones = Part(), Part(), Part()
        for k, (dx, dy, r, high) in enumerate(huts):
            x, y = spot(camp, dx, dy)
            hut(skins, sticks, stones, (x, y, float(relief.height(x, y)) + 0.02), toward((dx, dy), (1.5, 5.0)) + 9 * (-1) ** k, 31 * k + len(camp), r, high)
        who = OWNER[camp]
        made = [to_object(wear(skins, "piel"), f"pieles-{camp}", "piel", who, density=6.0),
                to_object(sticks, f"palos-{camp}", "plain", who, density=2.0),
                to_object(wear(stones, "roca"), f"corros-{camp}", "roca", who, density=3.0)]
        if camp != "playa":
            for ob in made:
                unseen(ob)
    skins, sticks = Part(), Part()
    for dx, dy, turn, k in ((-5.5, -3.5, 40, 1), (4.5, -5.5, 95, 2)):
        x, y = spot("alto", dx, dy)
        shelter(skins, sticks, (x, y, float(relief.height(x, y))), turn, k)
    unseen(to_object(wear(skins, "piel"), "pieles-alto", "piel", "ultimo-fuego", density=6.0))
    unseen(to_object(sticks, "palos-alto", "plain", "ultimo-fuego", density=2.0))
    for camp, who, r in (("ladera", "segundo-campamento", 1.7), ("alto", "ultimo-fuego", 2.1)):
        ash = Part()
        x, y = spot(camp, 0, 0)
        pit(ash, (x, y, float(relief.height(x, y))), r, len(camp))
        unseen(to_object(ash, f"ceniza-{camp}", "plain", who, density=2.0))


def blaze(crowd, x, y, piece, size=0.9, glow=14.0, smoke=20.0, baked=0.0):
    z = crowd.floor(x, y)
    crowd.put("hogar", x, y, 20, piece, size * 1.25, z)
    crowd.emit("fire", (x, y, z + 0.12), piece, size=0.75 * size, height=1.35 * size, light=glow)
    crowd.emit("smoke", (x, y, z + 1.1), piece, size=0.8 * size, height=smoke, wind=(0.55, -0.10), amount=0.55, color="#cfc6bd")
    crowd.halo((x, y, z + 0.6), 5.0 * size, "#ff9a4a", piece)
    if baked:
        light.bulb((x, y, z + 1.15), baked, (1.0, 0.44, 0.14), 0.35, piece)


def round_fire(crowd, x, y, piece, who, r=2.3, start=0.0, arc=360.0):
    """Gente en corro, mirando al fuego."""
    for k, kind in enumerate(who):
        a = radians(start + arc * k / max(1, len(who) - (arc < 360)))
        d = r * crowd.rng.uniform(0.92, 1.12)
        px, py = x + d * cos(a), y + d * sin(a)
        crowd.put(kind, px, py, degrees(a) + 180 + crowd.rng.normal(0, 10), piece, CHILD if "nino" in kind else 1.0, crowd.floor(px, py))


def beach(crowd):
    """El primer campamento, junto a la bahía."""
    rng = crowd.rng
    at = lambda dx, dy: spot("playa", dx, dy)  # noqa: E731
    blaze(crowd, *at(0, 0), "campamento", 1.15, 20, 26, 900.0)
    round_fire(crowd, *at(0, 0), "campamento", ["sentado-0", "sentado-1", "nino-sentado-1", "sentado-2", "sentado-3"], 2.5, 150, 240)
    for kind, dx, dy, look in (("man-isla-stand-0", 2.6, 2.4, (0, 0)), ("woman-isla-stand-1", 3.4, 1.7, (0, 0)), ("woman-isla-stand-0", -10.4, -4.0, (0, 2)), ("man-isla-staff-1", 11.5, 4.5, (6, 30))):
        crowd.put(kind, *at(dx, dy), toward((dx, dy), look), "campamento")
    # Una historia junto al segundo fuego.
    blaze(crowd, *at(-9.5, 4.5), "memoria", 0.8, 11, 14, 380.0)
    crowd.put("man-isla-staff-0", *at(-11.3, 5.7), -35, "memoria")
    round_fire(crowd, *at(-9.5, 4.5), "memoria", ["nino-sentado-0", "nino-sentado-1", "nino-sentado-0", "nino-sentado-1"], 1.95, -95, 150)
    crowd.put("sentado-3", *at(-7.6, 6.4), 215, "memoria")
    # Bellotas al fuego.
    blaze(crowd, *at(8.0, 0.5), "bellotas", 0.6, 7, 10, 210.0)
    crowd.put("bellotas", *at(9.6, 2.1), 200, "bellotas", 1.1)
    crowd.put("woman-isla-work-0", *at(10.4, 0.9), 170, "bellotas")
    crowd.put("woman-isla-work-1", *at(8.6, 3.2), 250, "bellotas")
    crowd.put("nino-sentado-1", *at(6.6, 1.7), -40, "bellotas", CHILD)
    # Enseres.
    for kind, dx, dy, turn in (("secadero-0", 16.8, 1.8, 74), ("secadero-1", 14.8, 6.2, 62), ("bastidor", -14.6, -1.4, 28), ("lena", -4.6, -6.4, 20), ("lena", 5.6, -7.4, -35), ("fardo", -10.8, -9.2, 50), ("fardo", 12.4, -8.8, 130)):
        crowd.put(kind, *at(dx, dy), turn, "campamento", rng.uniform(0.95, 1.1))
    crowd.put("man-isla-work-0", *at(-14.0, -0.2), 208, "campamento")
    crowd.put("conchas", *at(19.5, 9.5), 30, "conchero", 1.15)
    crowd.put("woman-isla-stand-0", *at(17.4, 8.2), 30, "conchero")
    # Idas y venidas: a la playa y a por leña.
    crowd.path("a-la-playa", [at(3, 3), at(6, 9), at(5, 16), at(1, 21)], 2.5)
    crowd.path("a-las-canoas", [at(-3, 3), at(-7, 10), at(-13, 14), at(-18, 16)], 2.5)
    crowd.walkers(4, "a-la-playa", ["woman-isla-carry-0", "woman-isla-walk-0", "man-isla-walk-1", "woman-isla-carry-1"], "campamento", 0.8, (0.2, 1.2))
    crowd.walkers(2, "a-las-canoas", ["man-isla-walk-0", "woman-isla-walk-1"], "campamento", 0.8, (0.2, 1.0))
    t = np.linspace(0, 2 * pi, 22)
    crowd.path("juego", [at(4.5 + 6.5 * cos(a), 11.5 + 2.6 * sin(a)) for a in t], 1.5)
    for k in range(4):
        crowd.move(f"child-isla-{k % 2}", "juego", 3.1 * k + rng.uniform(0, 1.5), rng.uniform(-0.5, 0.5), 1.9, "campamento", k, 1.0)


def shore(crowd, land):
    """Pesca, marisqueo y canoas. Siguen a la orilla mientras sube."""
    rng = crowd.rng
    line = lambda x, level: next((y for y in np.arange(-370.0, -640.0, -0.5) if land.at("z", x, y) > level), None)  # noqa: E731
    for level, xs in ((-101.0, (1247, 1254, 1268, 1279, 1290)), (-96.0, (1236, 1249, 1262, 1277, 1291))):
        for k, x in enumerate(xs):
            y = line(x, level)
            if y is None:
                continue
            deep, high = line(x, level - 0.55), y - 0.6
            if deep is not None:
                crowd.put(f"pescador-{k % 3}", x, deep, rng.uniform(40, 130), "pesca", z=crowd.floor(x, deep))
            crowd.put(f"marisca-{k % 3}", x + 4.0, line(x + 4.0, level + 0.1) or high, rng.uniform(0, 360), "pesca")
    for k, (dx, dy, turn) in enumerate(((-19, 14.5, 66), (-16.5, 16.0, 78), (-13.2, 17.4, 84))):
        # Varadas: descansan en la arena con su misma cuesta. Derechas, la arena les asomaba por dentro.
        x, y = spot("playa", dx, dy)
        c, s = cos(radians(turn)), sin(radians(turn))
        ends = [crowd.floor(x + d * c, y + d * s) for d in (-2.6, 2.6)]
        rise = (ends[1] - ends[0]) / 5.2
        life.add(f"canoa-varada-{k}", lambda rise=rise: tilted(dugout(0, 0, 3), rise), 0.9, {})
        crowd.put(f"canoa-varada-{k}", x, y, turn, "canoas", 1.0, max(crowd.floor(x, y), sum(ends) / 2) + 0.19)
    crowd.path("faena", [(1235, -372), (1262, -366), (1295, -362), (1330, -352), (1372, -338), (1430, -330)], 9.0, water=True)
    crowd.path("vuelta", [(1450, -300), (1390, -318), (1330, -334), (1285, -352), (1240, -356), (1200, -352)], 9.0, water=True)
    for k, (name, start) in enumerate((("faena", 38), ("faena", 150), ("vuelta", 120))):
        crowd.move(f"canoe-isla-{k % 2}", name, start, 0.0, 0.75, "canoas", 1.7 * k, 1.0)


def hillside(crowd):
    """El segundo campamento, ocho metros más arriba."""
    at = lambda dx, dy: spot("ladera", dx, dy)  # noqa: E731
    who = "segundo-campamento"
    blaze(crowd, *at(0, 0), who, 1.1, 18, 24)
    round_fire(crowd, *at(0, 0), who, ["sentado-1", "sentado-2", "nino-sentado-0", "sentado-3"], 2.4, 160, 210)
    for kind, dx, dy, look in (("man-isla-stand-1", 2.4, 2.6, (0, 0)), ("woman-isla-stand-0", 5.5, 4.0, (6, 40)), ("man-isla-staff-0", -5.5, 5.5, (0, 40)), ("woman-isla-work-0", 6.6, -1.4, (5.4, -2.0)), ("child-isla-0", -3.2, 4.6, (8, 5))):
        crowd.put(kind, *at(dx, dy), toward((dx, dy), look), who, CHILD if "child" in kind else 1.0)
    for kind, dx, dy, turn in (("secadero-0", 10.6, 4.6, 70), ("lena", -5.6, -4.4, 20), ("bellotas", 5.2, -2.4, 200), ("fardo", -9.4, 2.6, 60)):
        crowd.put(kind, *at(dx, dy), turn, who)


def summit(crowd):
    """El último fuego, en lo alto del cabo, con gente que mira al mar."""
    at = lambda dx, dy: spot("alto", dx, dy)  # noqa: E731
    who = "ultimo-fuego"
    blaze(crowd, *at(0, 0), who, 1.7, 26, 40)
    for kind, dx, dy, look in (("man-isla-stand-0", 3.4, 1.4, (30, 60)), ("woman-isla-stand-1", 4.4, 0.4, (30, 60)), ("child-isla-1", 5.0, 1.1, (30, 60)), ("man-isla-staff-1", 6.4, 4.2, (40, 60)), ("sentado-3", -2.6, 0.6, (0, 0)), ("sentado-0", -1.6, -2.4, (0, 0)), ("woman-isla-stand-0", 1.2, 4.6, (20, 60)), ("man-isla-work-1", -0.4, 3.0, (0, 0))):
        crowd.put(kind, *at(dx, dy), toward((dx, dy), look), who, CHILD if "child" in kind else 1.0)
    for kind, dx, dy, turn in (("lena", 4.2, -2.2, 60), ("fardo", 6.6, -0.6, 20), ("fardo", 7.4, 1.8, 75)):
        crowd.put(kind, *at(dx, dy), turn, who)


def people(crowd):
    """Quienes suben y bajan por el sendero: están mientras quede cabo."""
    top = [spot("ladera", 9, 9), spot("ladera", 14.5, 1), spot("ladera", 14, -8), (1262, -512), (1257, -534), spot("alto", 9, 9), spot("alto", 9, -4)]
    crowd.path("sendero", top, 4.0)
    crowd.walkers(5, "sendero", ["man-isla-carry-0", "man-isla-walk-1", "man-isla-carry-1", "woman-isla-walk-0"], "gente", 0.75, (0.2, 0.8))
    for kind, dx, dy, look in (("man-isla-staff-0", 9.5, 7.5, (40, 60)), ("woman-isla-stand-1", 10.6, 6.6, (40, 60))):
        crowd.put(kind, *spot("alto", dx, dy), toward((dx, dy), look), "gente")


def leaving(crowd):
    """Cuatro canoas cargadas salen hacia la costa de África."""
    crowd.path("marcha", [(1236, -492), (1262, -478), (1290, -452), (1330, -430), (1385, -420), (1450, -432), (1490, -450)], 14.0, water=True)
    for k in range(4):
        crowd.move(f"canoe-marcha-{k % 2}", "marcha", 26 + 69 * k, (-3.5, 3.0, -2.0, 4.0)[k], 0.85, "partida", 1.9 * k, 1.0)


def fill(crowd, land):
    register()
    beach(crowd)
    shore(crowd, land)
    hillside(crowd)
    summit(crowd)
    people(crowd)
    leaving(crowd)
