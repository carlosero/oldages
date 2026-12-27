"""Lo que solo hay en Giza: trineos, barcos de carga, bloques y lo que inventa el relato.

La gente, los animales y las plantas son los de `comun/life.py`. Aquí se dan de alta los demás.
"""

from math import cos, pi, sin

import numpy as np

from comun import life
from comun.life import DARK_WOOD, REED, ROPE, WOOD, hull, person, vec
from comun.shapes import Part, glowing, srgb

TURA = srgb(236, 228, 210)
LOCAL = srgb(204, 180, 140)
COPPER = srgb(206, 118, 62)
BRONZE = srgb(178, 128, 66)


def prongs(part, at, stem, top, gap, thick):
    """Horquilla de cobre y bronce: un mango y dos brazos, como un diapasón."""
    x, y, z = at
    part.tube([(x, y, z), (x, y, z + stem)], thick, 5, BRONZE)
    bend = [(x, y + gap * sin(t), z + stem + gap - gap * cos(t)) for t in np.linspace(-pi / 2, pi / 2, 7)]
    part.tube([(x, y - gap, z + top), *bend, (x, y + gap, z + top)], thick, 5, COPPER)
    for side in (-1, 1):
        part.box((x, y + side * gap, z + top - thick), (thick * 2.6, thick * 2.6, thick * 3), 0, 1, glowing(255, 206, 160, own=0.55))


def sledge(load=True):
    """Trineo de madera, con un bloque de caliza atado."""
    p = Part()
    for y in (-0.62, 0.62):
        p.tube([(-2.1, y, 0.12), (1.5, y, 0.12), (2.05, y, 0.26), (2.35, y, 0.52)], 0.12, 4, WOOD)
    for x in (-1.6, -0.8, 0, 0.8, 1.5):
        p.box((x, 0, 0.20), (0.16, 1.5, 0.12), 0, 1, DARK_WOOD)
    if load:
        p.box((-0.25, 0, 0.32), (2.3, 1.35, 1.12), 0, 0.985, TURA)
        for x in (-0.9, 0.4):
            p.box((x, 0, 0.32), (0.07, 1.38, 1.15), 0, 0.99, ROPE)
    return p


def rope(length):
    p = Part()
    n = 6
    p.tube([(-length + length * k / n, 0, 0.55 + 0.35 * min(1, k / 1.5)) for k in range(n + 1)], 0.035, 3, ROPE, caps=False)
    return p


# --- Barcos -----------------------------------------------------------------------------------
def cargo_boat(kind="moored"):
    """Barco de carga de unos 27 m. Lleva bloques, camarote de caña y remos de timón."""
    rng = np.random.default_rng(len(kind))
    p, rim = hull(27, 7.6, 2.7, 1.05)
    for k in range(3, 12):
        x, h, z = rim[k]
        p.box((x, 0, z - 0.34), (0.26, 2 * h + 0.5, 0.24), 0, 1, DARK_WOOD)
    for x, y, w, d, t in ((-2.6, -1.1, 2.3, 1.5, 1.2), (-2.5, 1.0, 2.1, 1.6, 1.1), (0.4, -0.95, 2.4, 1.4, 1.25), (0.5, 1.05, 2.2, 1.5, 1.05), (3.2, 0, 2.2, 1.6, 1.15)):
        p.box((x, y, 0.86), (w, d, t), rng.uniform(-3, 3), 0.98, tuple(np.array(TURA) * rng.uniform(0.92, 1.03)))
    # Camarote abovedado de caña, a popa.
    arch = [[(x, 1.5 * cos(t), 0.95 + 1.85 * sin(t) ** 0.8) for t in np.linspace(0.001, pi - 0.001, 7)] for x in (-9.0, -5.9)]
    p.sheet(arch, REED, flip=True)
    for x, turn in ((-9.0, 0), (-5.9, 1)):
        ring = [(x, 1.5 * cos(t), 0.95 + 1.85 * sin(t) ** 0.8) for t in np.linspace(0.001, pi - 0.001, 7)]
        p.add(ring, [tuple(range(7)) if turn else tuple(reversed(range(7)))], tuple(np.array(REED) * 0.72))
    for side in (-1, 1):  # remos de timón
        p.tube([(-10.2, side * 1.5, 3.3), (-14.4, side * 2.3, -0.9)], 0.09, 4, DARK_WOOD)
        p.box((-14.0, side * 2.2, -1.3), (1.5, 0.10, 1.4), 0, 1, WOOD)
    if kind == "sail":
        for side in (-1, 1):
            p.tube([(4.6, side * 1.7, 0.9), (4.4, side * 0.12, 14.2)], [0.17, 0.11], 5, DARK_WOOD)
        for z in (3.2, 5.6, 8.0, 10.4):
            w = 1.7 * (1 - (z - 0.9) / 14)
            p.tube([(4.55, -w, z), (4.55, w, z)], 0.06, 3, DARK_WOOD, caps=False)
        g = []
        for r in range(7):
            v = r / 6
            half = 4.3 - 1.0 * v
            g.append([(5.0 + 1.5 * sin(pi * min(v * 0.9 + 0.08, 1)) * cos(u * pi / 2), u * half, 2.5 + 11.4 * v) for u in np.linspace(-1, 1, 7)])
        cream = [[tuple(np.array(srgb(226, 210, 176)) * (0.94 + 0.10 * ((i + j) % 2))) for j in range(6)] for i in range(7)]
        p.sheet(g, cream)
        p.tube([(4.95, -3.5, 13.9), (4.95, 3.5, 13.9)], 0.10, 4, DARK_WOOD)
        p.tube([(5.1, -4.5, 2.5), (5.1, 4.5, 2.5)], 0.10, 4, DARK_WOOD)
        for a, b in (((4.4, 0, 14.1), (13.0, 0, 3.4)), ((4.4, 0, 14.1), (-12.4, 0, 3.2))):
            p.tube([a, b], 0.035, 3, ROPE, caps=False)
        crew = [("stand", -11, 0.5), ("stand", 8.4, 0.6), ("sit", -4, -2.4), ("sit", -3.6, 2.4), ("stand", 6.6, -0.9)]
    else:
        p.tube([(-8.4, 0.35, 3.25), (8.6, 0.35, 2.5)], 0.17, 5, DARK_WOOD)  # mástil abatido
        for x in (-8.4, 8.4):
            p.tube([(x, 0.35, 0.9), (x, 0.35, 3.1)], 0.10, 4, DARK_WOOD, caps=False)
        p.box((-1.0, 0.7, 2.72), (9.5, 0.55, 0.5), 1, 0.9, srgb(214, 196, 158))  # vela recogida
        crew = [("stand", 9.0, -0.4), ("work", 6.8, 1.2)]
    if kind == "rowed":
        crew = [("stand", -11, 0.4), ("stand", 9.6, 0)]
        for k in range(9):
            for side in (-1, 1):
                x = -4.6 + 1.45 * k
                p.join(person("sit", "kilt", k + 3), (x, side * 2.55, 0.62), 180)
                p.tube([(x - 0.4, side * 2.4, 1.55), (x - 1.2, side * 6.9, -0.35)], 0.045, 3, WOOD, caps=False)
                p.box((x - 1.32, side * 7.3, -0.75), (0.28, 0.9, 0.5), 0, 1, WOOD)
    for i, (pose, x, y) in enumerate(crew):
        z = np.interp(x, [q[0] for q in rim], [q[2] for q in rim]) - 0.28
        p.join(person(pose, "kilt", i), (x, y, z), (i * 73) % 360)
    return p


# --- Cosas de la obra -------------------------------------------------------------------------
def block(tone=TURA, seed=0):
    p = Part()
    p.box((0, 0, 0), (1.45, 1.15, 0.95), 0, 0.985, tone, bottom=False)
    return p


def lever():
    """Madera y cuerdas junto a los bloques."""
    p = Part()
    for k in range(4):
        p.tube([(-1.6, 0.25 * k, 0.12 + 0.02 * k), (1.7, 0.25 * k - 0.1, 0.12)], 0.10, 4, WOOD if k % 2 else DARK_WOOD)
    p.lathe([(0.42, 0), (0.45, 0.12), (0.30, 0.2)], (0.4, -0.8, 0), 8, ROPE)
    return p


def sleeper():
    p = Part()
    p.box((0, 0, -0.05), (0.34, 9.6, 0.16), 0, 1, tuple(np.array(DARK_WOOD) * 1.1))
    return p


def big_fork():
    """Horquilla de pie, de siete metros, sobre una base de basalto."""
    p = Part()
    p.lathe([(1.25, -0.3), (1.25, 0.5), (0.95, 0.6), (0.85, 1.2)], (0, 0, 0), 8, srgb(96, 98, 108))
    prongs(p, (0, 0, 1.1), 2.0, 6.4, 0.78, 0.17)
    return p


# --- Alterwelt --------------------------------------------------------------------------------
def big_block():
    """Bloque de unas cien toneladas, con las aristas matadas."""
    p = Part()
    p.box((0, 0, 0.0), (5.2, 4.0, 0.25), 0, 1.05, TURA, top=False, bottom=True)
    p.box((0, 0, 0.25), (5.46, 4.2, 2.6), 0, 1.0, TURA, top=False)
    p.box((0, 0, 2.85), (5.46, 4.2, 0.25), 0, 0.95, tuple(np.array(TURA) * 1.04))
    return p


def obelisk():
    """Obelisco de granito con la punta de metal encendida."""
    p, stone = Part(), srgb(150, 104, 92)
    p.box((0, 0, -1.5), (9.0, 9.0, 2.4), 0, 0.97, srgb(104, 106, 116))
    p.box((0, 0, 0.9), (6.4, 6.4, 1.8), 0, 0.96, srgb(112, 114, 124))
    p.box((0, 0, 2.7), (3.9, 3.9, 34.6), 0, 0.68, stone, top=False)
    top = 3.9 * 0.68 / 2
    low = [(i * top, j * top, 37.3) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    p.add([*low, (0, 0, 41.5)], [(k, (k + 1) % 4, 4) for k in range(4)], glowing(236, 206, 255))
    # Signos grabados que dejan salir algo de luz.
    rng = np.random.default_rng(3)
    for side in range(4):
        a = side * pi / 2
        ax, ay, nx, ny = cos(a), sin(a), sin(a), -cos(a)
        for k in range(11):
            z = 5.5 + 2.75 * k
            half = 1.95 * (1 - 0.32 * (z - 2.7) / 34.6) + 0.03
            w, h = rng.uniform(0.25, 0.75), rng.uniform(0.5, 1.5)
            at = lambda u, t, half=half: (ax * u + nx * (half - 0.018 * (t - z)), ay * u + ny * (half - 0.018 * (t - z)), t)  # noqa: E731
            p.add([at(-w, z), at(w, z), at(w, z + h), at(-w, z + h)], [(0, 1, 2, 3)], glowing(176, 120, 232, own=0.75))
    return p


def lamp():
    p = Part()
    p.tube([(0, 0, -0.3), (0, 0, 2.5)], [0.10, 0.06], 5, srgb(82, 84, 94))
    p.blob((0, 0, 2.75), 0.34, 0, 1, glowing(255, 206, 138), 4, 7)
    return p


def lateen(p, x, size, tone):
    """Mástil con vela triangular colgada de una verga inclinada."""
    p.tube([(x, 0, 6), (x - 1.0, 0, size * 0.86)], [0.75, 0.42], 6, DARK_WOOD)
    low, high = vec(x + size * 0.46, 0.9, 11.5), vec(x - size * 0.40, 0.9, size)
    p.tube([low, (low + high) / 2 + vec(0, 0.1, 0.8), high], [0.34, 0.40, 0.22], 5, WOOD)
    clew = vec(x - size * 0.50, 3.2, 12.5)
    rows, cols, g = 8, 9, []
    for i in range(rows):
        v = i / (rows - 1)
        a, b = low + (high - low) * v, low + (clew - low) * v
        g.append([a + (b - a) * u + vec(0, 5.2 * sin(pi * min(u * 0.92 + 0.04, 1)) * v**0.8, 0) for u in np.linspace(0, 1, cols)])
    paint = [[tuple(np.array(tone if (j // 2) % 2 else srgb(236, 226, 204)) * (0.95 + 0.05 * ((i + j) % 2))) for j in range(cols - 1)] for i in range(rows)]
    p.sheet(g, paint)
    p.tube([clew, vec(x - size * 0.62, 1.0, 9.5)], 0.10, 3, ROPE, caps=False)


def great_ship():
    """Barco de 160 m con tres velas triangulares."""
    p = Part()
    small, rim = hull(26.6, 4.5, 2.3, 1.35, 23, 11, srgb(132, 92, 58))
    p.join(small, scale=6.0)
    at = lambda x: np.interp(x, [q[0] * 6 for q in rim], [q[2] * 6 for q in rim])  # noqa: E731
    wide = lambda x: np.interp(x, [q[0] * 6 for q in rim], [q[1] * 6 for q in rim])  # noqa: E731
    for x, size in ((40, 43), (2, 49), (-35, 38)):
        lateen(p, x, size, srgb(168, 70, 54))
    # Castillo de popa, camarotes y bancos, con luz en las ventanas.
    for x, w, d, h in ((-52, 15, 12, 5.2), (-52, 9, 8, 9.4), (20, 9, 8, 3.6), (-16, 10, 8, 3.6)):
        z = at(x) - 1.9
        p.box((x, 0, z), (w, d, h), 0, 0.96, WOOD)
        p.box((x, 0, z + h), (w * 1.04, d * 1.06, 0.4), 0, 0.98, DARK_WOOD)
        for side in (-1, 1):
            for k in range(int(w / 2.6)):
                u = x - w / 2 + 1.6 + 2.6 * k
                q = [(u - 0.5, side * d * 0.497, z + h - 2.3), (u + 0.5, side * d * 0.497, z + h - 2.3), (u + 0.5, side * d * 0.492, z + h - 0.9), (u - 0.5, side * d * 0.492, z + h - 0.9)]
                p.add(q, [(0, 1, 2, 3) if side < 0 else (3, 2, 1, 0)], glowing(255, 188, 112))
    for k in range(15):  # escudos de cobre en la borda
        x = -42 + 6 * k
        for side in (-1, 1):
            p.lathe([(0.9, 0), (0.7, 0.18), (0.02, 0.3)], (x, side * (wide(x) + 0.55), at(x) + 0.4), 7, COPPER)
    for x, side in ((66, 0), (-66, 0), (30, 1), (30, -1), (-28, 1), (-28, -1)):
        z = at(x) + (2.4 if side else 1.2)
        p.tube([(x, side * wide(x) * 0.9, z - 3), (x, side * wide(x) * 0.9, z)], 0.12, 4, DARK_WOOD, caps=False)
        p.blob((x, side * wide(x) * 0.9, z + 0.4), 0.62, 0, 1, glowing(255, 206, 138), 4, 7)
    for i in range(16):
        x = -40 + 5.6 * i
        p.join(person("stand", "robe", i), (x, (-1) ** i * wide(x) * 0.62, at(x) - 1.75), i * 71 % 360)
    return p


def airship(load="block"):
    """Dirigible con arneses. El origen está en el centro del globo."""
    p = Part()
    x = np.array([-35, -32, -26, -17, -6, 6, 17, 26, 32, 35.5])
    r = np.array([0.3, 2.9, 5.3, 7.2, 8.1, 8.2, 7.4, 5.6, 3.0, 0.3])
    sides = 16
    t = np.arange(sides) / sides * 2 * pi
    rings = [np.c_[np.full(sides, a), -b * np.sin(t), b * np.cos(t)] for a, b in zip(x, r)]
    cloth = [[tuple(np.array(srgb(226, 214, 190)) * (1.0 if j % 2 else 0.88) * (1.02 - 0.03 * (i % 2))) for j in range(sides)] for i in range(len(x))]
    p.sheet(rings, cloth, closed=True)
    for a, b in ((-26, 5.36), (-6, 8.18), (6, 8.28), (26, 5.68)):  # aros de cobre
        p.tube([(a, -b * sin(k), b * cos(k)) for k in np.linspace(0, 2 * pi, 17)], 0.24, 4, COPPER, caps=False)
    for k in range(4):  # timones
        a = pi / 4 + k * pi / 2
        d = vec(0, cos(a), sin(a))
        side = np.cross(vec(1, 0, 0), d) * 0.14
        q = [vec(-34, 0, 0) + d * 1.4, vec(-24.5, 0, 0) + d * 5.0, vec(-29, 0, 0) + d * 10.5, vec(-36.5, 0, 0) + d * 10.0]
        p.add([w + side for w in q] + [w - side for w in q], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], srgb(150, 62, 50))
    # Barquilla.
    p.box((1, 0, -12.6), (15, 3.6, 2.6), 0, (1.06, 1.1), WOOD, bottom=True)
    p.box((1, 0, -10.0), (16.2, 4.2, 0.35), 0, 1.0, DARK_WOOD)
    for k in range(5):
        for side in (-1, 1):
            u = -4.6 + 2.8 * k
            q = [(u - 0.55, side * 1.93, -11.7), (u + 0.55, side * 1.93, -11.7), (u + 0.55, side * 1.96, -10.7), (u - 0.55, side * 1.96, -10.7)]
            p.add(q, [(0, 1, 2, 3) if side < 0 else (3, 2, 1, 0)], glowing(255, 196, 124))
    for a, b in ((-6, -11), (0, 0), (8, 12)):
        for side in (-1, 1):
            p.tube([(a, side * 2.0, -9.8), (b, side * 5.4, -5.6)], 0.09, 3, ROPE, caps=False)
    for a in (-6.5, 8.5):
        p.blob((a, 0, -13.2), 0.5, 0, 1, glowing(214, 170, 255), 4, 7)
    # Arneses y carga.
    low = -40.0
    for a, b in ((-5.5, -2.3), (7.5, 2.3)):
        for side in (-1, 1):
            p.tube([(a, side * 1.7, -12.4), (b, side * 1.7, low + 3.1)], 0.10, 3, ROPE, caps=False)
    if load == "tip":
        half = 5.6
        base = [(i * half, j * half, low - 1.5) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        p.add([*base, (0, 0, low + 5.8)], [(k, (k + 1) % 4, 4) for k in range(4)], (*srgb(232, 170, 120), 0.6))
        p.add(base, [(3, 2, 1, 0)], srgb(140, 92, 60))
    else:
        p.join(big_block(), (0, 0, low))
        for a in (-1.6, 1.6):
            p.box((a, 0, low - 0.06), (0.28, 4.34, 3.24), 0, 1.0, ROPE, bottom=True)
    return p


def sphinx():
    import sculpt

    return sculpt.sphinx()


def fork_bearer():
    """Quien maneja los bloques: bata blanca y una horquilla de pie."""
    p = person("stand", "robe", 2)
    prongs(p, (0.34, -0.3, 0), 1.35, 2.75, 0.20, 0.032)
    return p


for name, build, probe in (
    ("sledge", lambda: sledge(True), None),
    ("sledge-empty", lambda: sledge(False), None),
    ("rope", lambda: rope(12.0), None),
    ("boat-moored", lambda: cargo_boat("moored"), None),
    ("boat-sail", lambda: cargo_boat("sail"), None),
    ("boat-rowed", lambda: cargo_boat("rowed"), None),
    ("block-white", lambda: block(TURA), 1.4),
    ("block-local", lambda: block(LOCAL), 1.4),
    ("timber", lever, 0.7),
    ("sleeper", sleeper, 0.4),
    ("robe-stand", lambda: person("stand", "robe", 0), None),
    ("robe-walk", lambda: person("walk", "robe", 1), None),
    ("robe-fork", fork_bearer, None),
    ("fork", big_fork, 7.8),
    ("slab", big_block, 3.5),
    ("obelisk", obelisk, None),
    ("lamp", lamp, None),
    ("ship", great_ship, None),
    ("airship", lambda: airship("block"), None),
    ("airship-tip", lambda: airship("tip"), None),
    ("sphinx", sphinx, None),
):
    life.add(name, build, probe)

# Los bloques solo flotan mientras vuelan; los posados se quedan quietos.
life.MOTIONS.update(palm={"SWAY": "0.0016"}, tree={"SWAY": "0.004"}, papyrus={"SWAY": "0.004"},
                    airship={"HOVER": "1.6", "PACE": "0.32"}, slab={"MOVING": "", "HOVER": "0.55", "PACE": "0.9"})
