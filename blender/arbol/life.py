"""Modelos que se repiten en las maquetas del árbol: árboles de la copa y de la selva, gente, animales y frutos."""

import json

import numpy as np

import plan as P
from comun import life
from comun.life import MODELS, add  # noqa: F401
from comun.place import DATA
from comun.shapes import Part, srgb

# Color de cada clase de árbol, que se multiplica por la imagen de hojas. Del verde corriente al de hoja nueva.
LEAVES = [(122, 138, 121), (138, 148, 123), (156, 158, 127), (104, 126, 118), (168, 162, 125)]
LEAFY = ("crown", "bough", "grove")  # modelos que llevan esa imagen
for _name in LEAFY:
    life.SKINS[_name] = ("follaje", P.TILES["follaje"])
life.SKINS["crag"] = ("rock", 230.0)


def dome(seed, tone, sides=6, closed=False, tall=0.62):
    """Un árbol visto desde lejos, de un metro de ancho: copa redonda e irregular. Abierta por debajo, o cerrada si asoma de costado."""
    rng = np.random.default_rng(seed)
    p, n = Part(), sides
    t = (np.arange(n) + rng.uniform(0, 1)) / n * 2 * np.pi
    lean = rng.normal(0, 0.05, 2)
    rings = []
    for wide, z in ((0.42, -0.20), (0.50, 0.08), (0.40, 0.33)) if closed else ((0.50, -0.10), (0.41, 0.29)):
        r = wide * rng.uniform(0.80, 1.20, n)
        turn = t + (0.5 * len(rings)) * 2 * np.pi / n
        rings.append(np.c_[r * np.cos(turn) + lean[0] * (z > 0.2), r * np.sin(turn) + lean[1] * (z > 0.2), (z + rng.uniform(-0.06, 0.06, n)) * tall / 0.62])
    c = np.array(srgb(*tone))
    paint = lambda k: tuple(np.clip(c * k * rng.uniform(0.84, 1.16), 0, 1))  # noqa: E731
    levels = (0.62, 1.0, 1.12) if closed else (0.72, 1.12)
    for k in range(len(rings) - 1):  # las filas van giradas media cara: así no se ven anillos
        a, b = rings[k], rings[k + 1]
        for i in range(n):
            j = (i + 1) % n
            p.add([a[i], a[j], b[i]], [(0, 1, 2)], paint(levels[k]))
            p.add([a[j], b[j], b[i]], [(0, 1, 2)], paint((levels[k] + levels[k + 1]) / 2))
    top = np.array([*(rng.normal(0, 0.05, 2) + lean), tall * rng.uniform(0.74, 0.84)])
    last = rings[-1]
    for i in range(n):
        p.add([last[i], last[(i + 1) % n], top], [(0, 1, 2)], paint(1.18))
    if closed:
        low = np.array([0, 0, -0.34 * tall / 0.62])
        for i in range(n):
            p.add([rings[0][(i + 1) % n], rings[0][i], low], [(0, 1, 2)], paint(0.42))
    return p


CROWNS = [add(f"crown-{k}", lambda k=k: dome(200 + k, LEAVES[k]), reach=0.35) for k in range(5)]
def grove(seed, tone, sides=7):
    """Un árbol suelto en la sabana, de un metro de ancho: copa redonda de varios bultos, oscura por abajo."""
    rng = np.random.default_rng(seed)
    p, n = Part(), sides
    t = np.arange(n) / n * 2 * np.pi + rng.uniform(0, 1)
    lobes = 1 + 0.13 * np.sin(2 * t + rng.uniform(0, 6)) + rng.uniform(-0.09, 0.09, n)
    rows = [np.c_[r * lobes * np.cos(t + k * np.pi / n), r * lobes * np.sin(t + k * np.pi / n), z + rng.uniform(-0.035, 0.035, n)] for k, (r, z) in enumerate(((0.36, -0.06), (0.50, 0.17), (0.35, 0.44)))]
    c = np.array(srgb(*tone))
    paint = lambda k: tuple(np.clip(c * k * rng.uniform(0.92, 1.08), 0, 1))  # noqa: E731
    for k, (low, high) in enumerate(((0.50, 0.74), (0.96, 1.08))):
        a, b = rows[k], rows[k + 1]
        for i in range(n):
            j = (i + 1) % n
            p.add([a[i], a[j], b[i]], [(0, 1, 2)], paint(low))
            p.add([a[j], b[j], b[i]], [(0, 1, 2)], paint(high))
    for i in range(n):
        p.add([rows[2][i], rows[2][(i + 1) % n], (0.02, 0, 0.56)], [(0, 1, 2)], paint(1.2))
    return p


def crag(seed, sides=7):
    """Peñasco de la cima, de un metro de ancho: losa irregular, gastada, con una cornisa y la capa blanda comida por debajo."""
    rng = np.random.default_rng(seed)
    p, n = Part(), sides
    t = (np.arange(n) + rng.uniform(-0.36, 0.36, n)) / n * 2 * np.pi + rng.uniform(0, 6)
    out = rng.uniform(0.55, 1.18, n)
    flat, lean = np.array([1.0, rng.uniform(0.45, 0.85)]), rng.uniform(-0.05, 0.05, 2)
    rows = []
    for r, z in ((0.54, -0.12), (0.49, 0.055), (0.43, 0.085), (0.47, 0.13), (0.33, 0.20)):
        k = out ** (0.7 if r < 0.4 else 1) * rng.uniform(0.90, 1.10, n)
        q = np.c_[r * k * np.cos(t), r * k * np.sin(t)] * flat
        rows.append(np.c_[q, z + (q @ lean) * 2 * (z > 0) + rng.uniform(-0.014, 0.014, n)])
    pale, dark = np.array([0.52, 0.60, 0.70]), np.array([0.235, 0.27, 0.325])  # azulados: la imagen de la roca es rojiza
    for a, b, tone in ((0, 1, 0.62 * pale), (1, 2, 0.40 * pale), (2, 3, 0.66 * pale), (3, 4, 0.62 * pale + 0.38 * dark)):
        for i in range(n):
            j = (i + 1) % n
            p.add([rows[a][i], rows[a][j], rows[b][j], rows[b][i]], [(0, 1, 2, 3)], tuple(tone * rng.uniform(0.84, 1.12)))
    top = rows[-1].mean(0) + [rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), 0.022]
    for i in range(n):
        p.add([rows[-1][i], rows[-1][(i + 1) % n], top], [(0, 1, 2)], tuple(dark * rng.uniform(0.85, 1.25)))
    return p


CRAGS = [add(f"crag-{k}", lambda k=k: crag(470 + k), probe=0.30, reach=0.30) for k in range(3)]
GROVES = [add(f"grove-{k}", lambda k=k: grove(260 + k, LEAVES[(3, 0, 1, 3)[k]]), probe=0.72, reach=0.35) for k in range(4)]
SIDES = [add(f"bough-{k}", lambda k=k: dome(230 + k, LEAVES[k], closed=True), reach=0.35) for k in range(5)]
for _name in ("crown", "bough"):
    life.PROBE[_name] = 0.72


# --- Figuras esculpidas (`figuras.py`) --------------------------------------------------------------
_MADE = np.load(DATA / "figuras.npz") if (DATA / "figuras.npz").exists() else {}
_SITES = json.loads((DATA / "sitios.json").read_text()) if (DATA / "sitios.json").exists() else {}
INKS = ["skin", "hair", "cloth", "stone", "wood", "fur", "belly", "dark", "fruit", "lid"]
TONES = {"skin": srgb(142, 92, 62), "hair": srgb(30, 24, 22), "cloth": srgb(202, 176, 138), "stone": srgb(104, 106, 104), "wood": srgb(126, 94, 62),
         "fur": srgb(168, 92, 48), "belly": srgb(206, 158, 112), "dark": srgb(26, 20, 18), "fruit": srgb(228, 132, 40), "lid": srgb(226, 168, 150)}


def sculpted(name, **tones):
    """Una figura de `figuras.npz`, con sus colores."""
    look = {**TONES, **tones}
    p = Part()
    p.add(_MADE[f"{name}_v"], _MADE[f"{name}_f"].tolist(), [look[INKS[k]] for k in _MADE[f"{name}_ink"]])
    return p


def leaned(part, degrees):
    """Lo mismo, echado hacia su derecha: el bejuco por el que sube no está a plomo."""
    a = np.radians(degrees)
    v = np.vstack(part.v)
    return Part().add(np.c_[v[:, 0], v[:, 1] * np.cos(a) - v[:, 2] * np.sin(a), v[:, 1] * np.sin(a) + v[:, 2] * np.cos(a)], part.f, part.c)


def mirrored(part):
    """Lo mismo, visto en un espejo: la izquierda pasa a la derecha."""
    return Part().add(np.vstack(part.v) * [1, -1, 1], [tuple(reversed(q)) for q in part.f], part.c)


def grown(part, scale):
    """El mismo modelo a otro tamaño. Lo que sigue un recorrido no se puede agrandar al colocarlo."""
    return Part().join(part, scale=scale)


# Un gigante se mueve despacio: al ritmo de una persona parecería un muñeco.
SLOW = {"WORK": "", "PACE": "0.3"}
if _MADE:
    add("man-work-raise", lambda: sculpted("man-raise", skin=srgb(136, 86, 58), cloth=srgb(168, 74, 50)), probe=2.6, motion=SLOW, reach=1.4)
    add("man-work-strike", lambda: sculpted("man-strike", skin=srgb(150, 98, 66), cloth=srgb(206, 182, 146)), probe=2.4, motion=SLOW, reach=1.4)
    add("man-point", lambda: sculpted("man-point", skin=srgb(146, 94, 62), cloth=srgb(226, 210, 180)), probe=2.4, reach=1.4)
    add("man-basket", lambda: sculpted("man-carry", skin=srgb(132, 84, 58), cloth=srgb(196, 160, 112)).join(woven(0.21, 0.36), (0.36, 0, 0.98)), probe=2.4, reach=1.4)
    add("man-rest", lambda: sculpted("man-rest", skin=srgb(154, 102, 70), cloth=srgb(150, 62, 48)), probe=2.4, reach=1.4)
    add("agouti", lambda: sculpted("akuli", fur=srgb(156, 74, 42), belly=srgb(204, 156, 108)), probe=0.6, reach=0.35)
    add("squirrel", lambda: mirrored(leaned(sculpted("kali", fur=srgb(150, 84, 48), belly=srgb(222, 184, 138)), 38)), probe=0.6, reach=0.35)


# --- Frutos: cuelgan del origen hacia abajo ---------------------------------------------------------
def bananas(seed=0, tiers=5, hands=8):
    """Un racimo de un metro, con su flor morada al final."""
    rng = np.random.default_rng(seed)
    p = Part()
    p.tube([(0, 0, 0.02), (0.02, 0, -0.45), (0.0, 0, -0.86)], [0.034, 0.030, 0.018], 4, srgb(120, 128, 70), caps=False)
    for i in range(tiers):
        z = -0.17 - 0.135 * i
        r = 0.045 + 0.012 * i
        for j in range(hands):
            a = 2 * np.pi * (j + 0.5 * (i % 2)) / hands + rng.normal(0, 0.08)
            d, side = np.array([np.cos(a), np.sin(a), 0]), np.array([-np.sin(a), np.cos(a), 0])
            size = rng.uniform(0.92, 1.1) * (1 - 0.05 * i)
            tone = np.array(srgb(238, 196, 62)) * rng.uniform(0.86, 1.08)
            ring = []
            for along, up, w in ((0.0, -0.03, 0.016), (0.12, 0.00, 0.036), (0.205, 0.105, 0.030)):
                c = d * (r + along * size) + np.array([0, 0, z + up * size])
                ring.append([c + side * w, c + np.array([0, 0, w * 0.9]) - d * w * 0.3, c - side * w, c - np.array([0, 0, w]) + d * w * 0.5])
            tip = d * (r + 0.205 * size) + np.array([0, 0, z + 0.165 * size])
            p.sheet(ring, tuple(tone), closed=True)
            p.add([*ring[-1], tip], [(k, (k + 1) % 4, 4) for k in range(4)], srgb(120, 104, 52))
    p.lathe([(0.004, -1.12), (0.062, -1.02), (0.055, -0.93), (0.018, -0.84)], (0, 0, 0), 6, srgb(116, 44, 62))
    return p


def papaya(seed=0):
    p, n = Part(), 15
    rows = [(0.0, -1.0), (0.11, -0.98), (0.21, -0.91), (0.29, -0.78), (0.32, -0.62), (0.29, -0.45), (0.21, -0.28), (0.12, -0.14), (0.05, -0.07)]
    tones = [srgb(240, 146, 42), srgb(240, 150, 44), srgb(242, 156, 47), srgb(242, 163, 52), srgb(236, 171, 59), srgb(210, 171, 66), srgb(152, 155, 66), srgb(104, 134, 62)]
    t = np.arange(n) / n * 2 * np.pi
    g = [np.c_[r * np.cos(t) * (1 + 0.03 * np.cos(5 * t)), r * np.sin(t) * (1 + 0.03 * np.cos(5 * t)), np.full(n, z)] for r, z in rows]
    p.sheet(g, [[tones[i]] * n for i in range(8)], closed=True)
    p.tube([(0, 0, 0.02), (0, 0, -0.09)], 0.035, 4, srgb(96, 116, 60), caps=False)
    return p


def corn(seed=0):
    """Mazorca con las hojas abiertas hacia arriba."""
    rng = np.random.default_rng(seed)
    p, n = Part(), 14
    rows = [(0.015, -1.0), (0.075, -0.97), (0.115, -0.91), (0.140, -0.83), (0.156, -0.75), (0.165, -0.67), (0.170, -0.59), (0.172, -0.51), (0.172, -0.43), (0.168, -0.35), (0.158, -0.25), (0.140, -0.16)]
    t = np.arange(n) / n * 2 * np.pi
    g = [np.c_[r * np.cos(t + 0.3 * (i % 2)), r * np.sin(t + 0.3 * (i % 2)), np.full(n, z)] for i, (r, z) in enumerate(rows)]
    a, b = np.array(srgb(246, 196, 62)), np.array(srgb(222, 156, 40))
    p.sheet(g, [[tuple((a if (i + j) % 2 else b) * rng.uniform(0.92, 1.08)) for j in range(n)] for i in range(11)], closed=True)
    for k in range(6):
        c = 2 * np.pi * k / 6 + 0.2
        d, s = np.array([np.cos(c), np.sin(c), 0]), np.array([-np.sin(c), np.cos(c), 0])
        way = rng.uniform(0.7, 1.2)
        rib = [(0.03, 0.0, 0.03), (0.17, -0.16, 0.10), (0.22 * way + 0.02, -0.34, 0.11), (0.34 * way, -0.46 - 0.12 * way, 0.012)]
        green = tuple(np.array(srgb(164, 178, 92)) * rng.uniform(0.85, 1.12))
        p.sheet([[d * r + s * w + [0, 0, z], d * (r + 0.02) + [0, 0, z], d * r - s * w + [0, 0, z]] for r, z, w in rib], green)
    p.tube([(0, 0, 0.03), (0, 0, -0.14)], [0.03, 0.05], 5, srgb(146, 158, 84), caps=False)
    return p


def cashew(seed=0):
    """Merey: la parte carnosa, roja o amarilla, y la nuez colgando debajo."""
    p, n = Part(), 14
    red = seed % 2 == 0
    low, high = (srgb(214, 54, 36), srgb(238, 128, 50)) if red else (srgb(244, 188, 56), srgb(246, 206, 92))
    t = np.arange(n) / n * 2 * np.pi
    rows = [(0.05, -0.81), (0.17, -0.80), (0.26, -0.75), (0.305, -0.66), (0.31, -0.55), (0.28, -0.41), (0.23, -0.27), (0.17, -0.14), (0.10, -0.07), (0.03, -0.05)]
    g = [np.c_[r * np.cos(t), r * np.sin(t), np.full(n, z)] for r, z in rows]
    p.sheet(g, [[tuple(np.array(low) * (1 - i / 8) + np.array(high) * i / 8)] * n for i in range(9)], closed=True)
    p.tube([(-0.09, 0, -0.80), (-0.02, 0, -0.92), (0.08, 0, -0.96), (0.15, 0, -0.88)], [0.04, 0.085, 0.080, 0.035], 6, srgb(112, 104, 84))
    p.tube([(0, 0, 0.02), (0, 0, -0.08)], 0.025, 4, srgb(104, 112, 66), caps=False)
    return p


def orange(seed=0):
    p = Part()
    p.blob((0, 0, -0.56), 0.44, 0.012, seed, srgb(240, 134, 32), 10, 15)
    p.lathe([(0.10, -0.15), (0.05, -0.10), (0.03, 0.02)], (0, 0, 0), 5, srgb(92, 118, 56))
    for k in range(2):
        a = 2.6 * k + seed
        d, s = np.array([np.cos(a), np.sin(a), 0]), np.array([-np.sin(a), np.cos(a), 0])
        p.sheet([[d * r + s * w + [0, 0, z], d * r - s * w + [0, 0, z]] for r, z, w in ((0.03, -0.08, 0.02), (0.22, -0.02, 0.10), (0.42, -0.10, 0.09), (0.58, -0.26, 0.005))], srgb(72, 104, 48))
    return p


def lying(part):
    """El mismo fruto, tumbado en el suelo."""
    v = np.vstack(part.v)
    q = np.c_[-v[:, 2] - 0.5, v[:, 1], v[:, 0]]
    q[:, 2] -= q[:, 2].min()
    return Part().add(q, part.f, part.c)


HANG = {"SWAY": "0.04"}  # cuelgan: sin número, la página lo mediría hacia arriba
for _k in range(2):
    add(f"fruit-banana-{_k}", lambda k=_k: bananas(k), probe=0.25, motion=HANG, reach=0.5)
    add(f"fruit-cashew-{_k}", lambda k=_k: cashew(k), probe=0.25, motion=HANG, reach=0.5)
add("fruit-papaya", papaya, probe=0.25, motion=HANG, reach=0.5)
add("fruit-corn", corn, probe=0.25, motion=HANG, reach=0.5)
add("fruit-orange", orange, probe=0.25, motion=HANG, reach=0.5)
# Los mismos, en el suelo del hueco de Akúli.
add("food-corn", lambda: lying(corn()), probe=0.4, motion={}, reach=0.5)
add("food-papaya", lambda: lying(papaya()), probe=0.4, motion={}, reach=0.5)


# --- Animales pequeños --------------------------------------------------------------------------------
def parrot(green, wing, tip, face, tail=0.34, seed=0):
    """Loro de un metro de ala a ala, visto en vuelo. Mira hacia +X."""
    p, n = Part(), 7
    t = np.arange(n) / n * 2 * np.pi
    rows = [(-0.20, 0.018, 0.0), (-0.12, 0.058, 0.0), (0.0, 0.080, -0.006), (0.10, 0.068, 0.0), (0.165, 0.060, 0.014), (0.225, 0.054, 0.018), (0.262, 0.026, 0.012)]
    g = [np.c_[np.full(n, x), r * np.cos(t), z + r * 0.95 * np.sin(t)] for x, r, z in rows]
    g_tone = [green, green, green, green, face, face]
    p.sheet(g, [[k] * n for k in g_tone], closed=True, flip=True)
    p.add([(0.255, 0.024, 0.022), (0.255, -0.024, 0.022), (0.262, 0, -0.016), (0.312, 0, -0.022), (0.292, 0, 0.026)], [(0, 1, 4), (0, 4, 3), (1, 3, 4), (0, 3, 2), (1, 2, 3)], srgb(52, 46, 42))
    dark = tuple(np.array(green) * 0.62)
    p.add([(-0.16, 0.03, 0.01), (-0.16, -0.03, 0.01), (-0.16 - tail * 0.85, -0.055, 0), (-0.16 - tail, 0, 0), (-0.16 - tail * 0.85, 0.055, 0)], [(0, 1, 2, 3, 4)], dark)
    for s in (-1, 1):
        q = [(0.115, s * 0.05, 0.030), (-0.085, s * 0.05, 0.024), (0.145, s * 0.24, 0.060), (-0.075, s * 0.25, 0.046), (0.090, s * 0.40, 0.050), (-0.090, s * 0.40, 0.034), (-0.030, s * 0.50, 0.024)]
        f = [(0, 2, 3, 1), (2, 4, 5, 3), (4, 6, 5)]
        p.add(q, f if s > 0 else [tuple(reversed(k)) for k in f], [green, wing, tip])
    return p


LORO = lambda: parrot(srgb(66, 148, 58), srgb(214, 62, 44), srgb(38, 78, 150), srgb(244, 206, 70), 0.22)  # noqa: E731
PERICO = lambda: parrot(srgb(126, 190, 62), srgb(96, 170, 66), srgb(40, 110, 130), srgb(196, 214, 84), 0.40)  # noqa: E731
GUACO = lambda: parrot(srgb(210, 52, 40), srgb(240, 188, 52), srgb(40, 96, 176), srgb(214, 60, 44), 0.52)  # noqa: E731
BEAT = {"FLAP": "", "PACE": "0.32"}
for _name, _make, _size in (("bird-loro", LORO, 230.0), ("bird-perico", PERICO, 150.0), ("bird-guacamaya", GUACO, 270.0)):
    add(_name, lambda make=_make, size=_size: grown(make(), size), motion=BEAT, reach=60.0)


def wasp():
    """Avispa de un metro, con las patas colgando."""
    p = Part()
    black, yellow = srgb(40, 32, 28), srgb(236, 176, 48)
    n = 7
    t = np.arange(n) / n * 2 * np.pi
    rows = [(-0.52, 0.005, -0.10), (-0.42, 0.075, -0.07), (-0.30, 0.120, -0.03), (-0.18, 0.105, 0.0), (-0.09, 0.022, 0.01)]
    p.sheet([np.c_[np.full(n, x), r * np.cos(t), z + r * np.sin(t)] for x, r, z in rows], [[k] * n for k in (black, yellow, black, yellow)], closed=True, flip=True)
    p.blob((0.05, 0, 0.02), (0.15, 0.115, 0.115), 0, 1, srgb(70, 50, 36), 4, 7)
    p.blob((0.255, 0, 0.0), (0.070, 0.095, 0.085), 0, 2, yellow, 4, 6)
    for s in (-1, 1):
        p.blob((0.285, s * 0.062, 0.02), (0.035, 0.034, 0.05), 0, 3, black, 3, 5)
        p.add([(0.06, s * 0.05, 0.12), (0.02, s * 0.30, 0.26), (-0.10, s * 0.50, 0.24), (-0.16, s * 0.34, 0.17)], [(0, 1, 2, 3)], srgb(232, 222, 196))
        p.add([(0.00, s * 0.05, 0.11), (-0.14, s * 0.30, 0.15), (-0.30, s * 0.30, 0.10)], [(0, 1, 2)], srgb(214, 200, 170))
        p.tube([(0.30, s * 0.03, 0.06), (0.40, s * 0.09, 0.12), (0.47, s * 0.11, 0.05)], 0.010, 3, black, caps=False)
        for x in (-0.03, 0.05, 0.13):
            p.tube([(x, s * 0.08, -0.06), (x - 0.05, s * 0.22, -0.10), (x - 0.12, s * 0.20, -0.30)], [0.016, 0.012, 0.006], 3, yellow, caps=False)
    return p


add("wasp", wasp, probe=0.6, motion={"HOVER": "0.35", "PACE": "2.2"}, reach=0.5)


def fish(rows, back, side, belly, tail=0.20, fin=0.13, bend=0.10, teeth=False):
    """Pez de un metro que nada hacia +X. `rows` son (sitio a lo largo, medio alto, medio ancho, cuánto baja), de la cola a la boca."""
    p, n = Part(), 8
    t = np.arange(n) / n * 2 * np.pi + np.pi / 8
    sway = lambda x: bend * np.sin(2.6 * (x + 0.2)) * (0.5 - x)  # noqa: E731
    g = [np.c_[np.full(n, x), w * np.cos(t) + sway(x), z + h * np.sin(t)] for x, h, w, z in rows]
    tone = [side, back, back, side, side, belly, belly, side]
    p.sheet(g, [tone] * (len(rows) - 1), closed=True, flip=True)
    p.add(g[-1], [tuple(range(n))], srgb(70, 40, 38) if teeth else side)
    x0, h0 = rows[0][0], rows[0][1]
    c = lambda x, z: (x, sway(x), z)  # noqa: E731
    dark = tuple(np.array(back) * 0.85)
    p.add([c(x0 + 0.02, h0), c(x0 + 0.02, -h0), c(x0 - tail, tail * 0.95), c(x0 - tail * 0.62, 0), c(x0 - tail, -tail * 0.95)], [(0, 1, 3, 2), (1, 4, 3)], dark)
    high = max(r[1] for r in rows)
    p.add([c(0.10, high * 0.88), c(-0.14, high * 0.80), c(-0.13, high + fin), c(0.02, high + fin * 1.05)], [(0, 1, 2, 3)], dark)
    p.add([c(-0.16, -high * 0.70), c(-0.30, -high * 0.45), c(-0.28, -high * 0.75 - fin * 0.7)], [(0, 1, 2)], dark)
    x, h, w, z = rows[-3]
    for s in (-1, 1):
        y = sway(x) + s * w * 0.92
        p.add([(x - 0.02, y, z - h * 0.35), (x - 0.15, y + s * 0.10, z - h * 0.55), (x - 0.13, y + s * 0.07, z - h * 0.95)], [(0, 1, 2)], dark)
        x1, h1, w1, z1 = rows[-2]
        p.blob((x1, sway(x1) + s * w1 * 0.86, z1 + h1 * 0.42), (0.022, 0.012, 0.022), 0, 1, srgb(240, 226, 170), 3, 5)
    return p


def pitched(part, degrees):
    """Lo mismo, con el morro hacia abajo."""
    a = np.radians(degrees)
    q = Part()
    v = np.vstack(part.v)
    q.add(np.c_[v[:, 0] * np.cos(a) + v[:, 2] * np.sin(a), v[:, 1], -v[:, 0] * np.sin(a) + v[:, 2] * np.cos(a)], part.f, part.c)
    return q


# La traíra, larga y de boca grande; un pez de plata, alto y chato, y otro rojizo.
TRAIRA = lambda bend=0.10: fish([(-0.40, 0.035, 0.018, 0), (-0.26, 0.070, 0.045, 0), (-0.05, 0.098, 0.072, 0), (0.16, 0.100, 0.080, 0), (0.32, 0.082, 0.070, -0.004), (0.43, 0.056, 0.050, -0.010), (0.50, 0.030, 0.034, -0.016)],  # noqa: E731
                                srgb(74, 66, 48), srgb(122, 104, 70), srgb(206, 188, 146), 0.15, 0.09, bend, True)
SILVER = lambda bend=0.10: fish([(-0.36, 0.030, 0.012, 0), (-0.24, 0.085, 0.030, 0), (-0.06, 0.175, 0.050, -0.01), (0.12, 0.185, 0.055, -0.01), (0.28, 0.130, 0.046, 0), (0.39, 0.070, 0.032, 0.006), (0.45, 0.028, 0.018, 0.008)],  # noqa: E731
                                srgb(98, 118, 128), srgb(190, 200, 198), srgb(228, 224, 206), 0.18, 0.10, bend)
RUDDY = lambda bend=0.10: fish([(-0.38, 0.030, 0.014, 0), (-0.25, 0.070, 0.032, 0), (-0.05, 0.128, 0.056, 0), (0.14, 0.130, 0.060, 0), (0.30, 0.096, 0.050, 0), (0.41, 0.058, 0.036, 0), (0.47, 0.026, 0.020, 0)],  # noqa: E731
                               srgb(128, 70, 44), srgb(198, 118, 62), srgb(232, 190, 120), 0.18, 0.09, bend)
for _name, _make in (("traira", TRAIRA), ("silver", SILVER), ("ruddy", RUDDY)):
    add(f"fish-{_name}", lambda make=_make: pitched(make(), 58), probe=0.7, motion={"HOVER": "0.10", "PACE": "1.1"}, reach=0.4)
    add(f"leap-{_name}", lambda make=_make: grown(make(0.22), 190.0), motion={"TILT": ""}, reach=60.0)


# --- Plantas ----------------------------------------------------------------------------------------
def banana_plant(seed=0):
    """Mata de plátano de un metro de alto, con su racimo."""
    rng = np.random.default_rng(seed)
    p = Part()
    p.tube([(0, 0, -0.02), (0.01, 0, 0.30), (0.015, 0, 0.56)], [0.050, 0.040, 0.028], 6, srgb(134, 138, 82), caps=False)
    n = 9
    for k in range(n):
        a = 2.4 * k + rng.normal(0, 0.15)
        lift, size = rng.uniform(0.55, 1.15) * (1 - 0.45 * k / n) + 0.1, rng.uniform(0.42, 0.56)
        d, s = np.array([np.cos(a), np.sin(a), 0]), np.array([-np.sin(a), np.cos(a), 0])
        t = np.linspace(0, 1, 6)
        rib = [np.array([0.015, 0, 0.55]) + d * size * q + np.array([0, 0, size * (lift * q - 1.05 * q * q)]) for q in t]
        wide = np.array([0.012, 0.075, 0.098, 0.094, 0.070, 0.010])
        green = np.array(srgb(112, 158, 66)) * rng.uniform(0.78, 1.16)
        for z in (-1, 1):  # la hoja se dobla por el nervio
            edge = [q + s * z * w - np.array([0, 0, w * 0.42]) for q, w in zip(rib, wide)]
            p.sheet([rib, edge] if z > 0 else [edge, rib], tuple(green * (1.0 if z > 0 else 0.86)))
    p.tube([(0.02, 0, 0.55), (0.13, 0.02, 0.53), (0.17, 0.02, 0.40)], 0.012, 4, srgb(120, 130, 74), caps=False)
    p.lathe([(0.035, 0.16), (0.075, 0.24), (0.070, 0.38), (0.03, 0.42)], (0.17, 0.02, 0), 7, srgb(214, 186, 70))
    p.lathe([(0.002, 0.05), (0.026, 0.085), (0.012, 0.15)], (0.17, 0.02, 0), 5, srgb(116, 44, 62))
    return p


def moriche(seed=0, height=24.0):
    """Palma moriche: tronco recto y hojas en abanico."""
    rng = np.random.default_rng(seed)
    p = Part()
    p.tube([(0, 0, -1), (0.3, 0, height)], [0.42, 0.34], 4, srgb(128, 116, 98), caps=False)
    top = np.array([0.3, 0, height])
    for k in range(11):
        a, lift = 2.4 * k, rng.uniform(-0.5, 1.1)
        d = np.array([np.cos(a) * np.cos(lift * 0.8), np.sin(a) * np.cos(lift * 0.8), np.sin(lift * 0.8)])
        s = np.array([-np.sin(a), np.cos(a), 0])
        up = np.cross(d, s)
        c, r = top + d * 2.0, rng.uniform(2.4, 3.0)
        rim = [c + d * r * np.cos(q) + s * r * np.sin(q) + up * 0.5 * np.cos(2 * q) - np.array([0, 0, 0.5 * abs(q)]) for q in np.linspace(-1.75, 1.75, 6)]
        p.add([c - d * 0.4, *rim], [(0, i, i + 1) for i in range(1, 6)], tuple(np.array(srgb(98, 128, 70)) * rng.uniform(0.78, 1.18)))
    return p


for _k in range(2):
    add(f"plant-banana-{_k}", lambda k=_k: banana_plant(k), probe=0.9, motion={"SWAY": ""}, reach=0.5)
    add(f"palm-moriche-{_k}", lambda k=_k: moriche(k), probe=20.0, motion={"SWAY": ""}, reach=8.0)


# --- Cosas ------------------------------------------------------------------------------------------
def woven(wide, tall, n=16, rows=5):
    """Cesta tejida a cuadros, con el fondo en el origen."""
    p = Part()
    t = np.arange(n) / n * 2 * np.pi
    a, b = np.array(srgb(206, 168, 104)), np.array(srgb(142, 100, 58))
    k = np.linspace(0, 1, rows + 1)
    r = wide * (0.62 + 0.38 * np.sin(k * np.pi / 2 * 0.92) / np.sin(np.pi / 2 * 0.92))
    turned = lambda i: (r[i] + 0.024 * wide * ((i + np.arange(n)) % 2))[:, None]  # noqa: E731
    round_ = np.c_[np.cos(t), np.sin(t)]
    g = [np.c_[turned(i) * round_, np.full(n, tall * k[i])] for i in range(rows + 1)]
    p.sheet(g, [[tuple(a if (i + j) % 2 else b) for j in range(n)] for i in range(rows)], closed=True)
    p.sheet([np.c_[wide * w * round_, np.full(n, tall * z)] for w, z in ((0.93, 0.995), (0.80, 0.30), (0.05, 0.12))], tuple(b * 0.8), closed=True, flip=True)
    rim = np.linspace(0, 2 * np.pi, n + 1)
    p.tube(np.c_[0.98 * wide * np.cos(rim), 0.98 * wide * np.sin(rim), np.full(n + 1, tall)], 0.07 * wide, 4, tuple(a * 0.9), caps=False)
    return p


def basket(seed=0):
    """El cesto de Žigé: un metro de alto, recostado hacia atrás."""
    return pitched(woven(0.5, 0.94, 36, 13), -17)


def lid():
    """La tapa de cera del hueco, entreabierta: un disco grueso con la marca de las manos. Va ya girada para su sitio."""
    p, n = Part(), 26
    rng = np.random.default_rng(5)
    t = np.arange(n) / n * 2 * np.pi
    k = 1 + 0.035 * np.sin(3 * t + 1) + 0.025 * np.sin(7 * t) + rng.uniform(-0.015, 0.015, n)
    dent = lambda r: 5.0 * r * (np.sin(5 * t + 9 * r) + np.sin(3 * t - 14 * r)) * (r < 0.98)  # noqa: E731
    ring = lambda r, x: np.c_[x + dent(r), 150 * r * k * np.cos(t), 190 * r * k * np.sin(t)]  # noqa: E731
    wax = np.array(srgb(188, 142, 84))
    rows = [(0.22, -25), (0.46, -24), (0.70, -22), (0.90, -16), (1.0, -3), (0.99, 10), (0.90, 20), (0.70, 26), (0.46, 29), (0.22, 30)]
    tone = lambda j: tuple(wax * (0.94 + 0.05 * np.sin(4 * t[j] + 1)) * rng.uniform(0.97, 1.03))  # noqa: E731
    p.sheet([ring(r, x) for r, x in rows], [[tone(j) for j in range(n)] for _ in rows[1:]], closed=True)
    for (r, x), way in ((rows[0], 1), (rows[-1], -1)):
        rim = ring(r, x)
        p.add([*rim, rim.mean(0)], [((j, (j + 1) % n, n) if way < 0 else ((j + 1) % n, j, n)) for j in range(n)], tuple(wax * 0.95))
    hole = _SITES["hueco"]
    out, one, two = (np.array(hole[q]) for q in ("n", "one", "two"))
    a = np.radians(72)  # lo que está abierta: gira sobre el borde derecho del hueco
    across, face = one * np.cos(a) + out * np.sin(a), out * np.cos(a) - one * np.sin(a)
    v = np.vstack(p.v)
    q = Part()
    q.add(one * 158 + np.outer(v[:, 1] + 150, across) + np.outer(v[:, 2], two) + np.outer(v[:, 0], face) + out * 14, p.f, p.c)
    return q


def sticks():
    p = Part()
    rng = np.random.default_rng(8)
    for k in range(7):
        y, z = 0.10 * (k % 4) - 0.15 + 0.05 * (k > 3), 0.05 + 0.09 * (k > 3)
        turn = rng.normal(0, 0.12)
        p.tube([(-0.5, y - turn * 0.4, z), (0.5, y + turn * 0.4, z + rng.normal(0, 0.01))], [0.052, 0.040], 5, tuple(np.array(srgb(126, 96, 68)) * rng.uniform(0.7, 1.15)))
    return p


def chip(seed=0):
    """Astilla de un metro: clara, con una cara de corteza en el canto."""
    rng = np.random.default_rng(60 + seed)
    a = [(-0.5, -0.17, 0.0), (0.42, -0.21, 0.0), (0.5, 0.10, 0.0), (-0.36, 0.20, 0.0)]
    b = [(-0.44, -0.12, 0.05), (0.30, -0.15, 0.16), (0.34, 0.06, 0.17), (-0.30, 0.15, 0.06)]
    v = np.array(a + b) + rng.uniform(-0.035, 0.035, (8, 3))
    pale = np.array(srgb(206, 166, 112))
    return Part().add(v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], [tuple(pale * k) for k in (0.9, 0.82, 0.95, 0.86, 1.05)])


add("basket", basket, probe=1.3, reach=0.5)
add("wax", lid, probe=0.6, reach=0.4)
add("sticks", sticks, probe=0.4, reach=0.4)
for _k in range(3):
    add(f"chip-{_k}", lambda k=_k: chip(k), probe=0.35, reach=0.4)


def trimmed(build):
    """El mismo modelo con sus medidas en milésimas redondas (1/1024): no se nota, y pesa la mitad al descargarlo."""
    def made():
        part = build()
        part.v = [np.round(np.asarray(v, float) * 1024) / 1024 for v in part.v]
        return part
    return made


for _kind, _build in list(MODELS.items()):
    MODELS[_kind] = trimmed(_build)
