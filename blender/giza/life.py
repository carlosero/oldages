"""Lo que da vida a la maqueta: barcos, gente, animales y plantas.

Cada modelo se hace una sola vez, con la base en el origen y mirando hacia +X, y después se
repite muchas veces. Los colores van en las caras: a esta distancia no hace falta imagen.
"""

from math import cos, pi, radians, sin

import numpy as np

from shapes import Part, glowing, srgb

SKIN = [srgb(150, 98, 66), srgb(128, 82, 54), srgb(166, 112, 78)]
LINEN = srgb(232, 224, 204)
HAIR = srgb(34, 27, 24)
WOOD = srgb(150, 112, 72)
DARK_WOOD = srgb(104, 76, 50)
REED = srgb(186, 160, 104)
ROPE = srgb(170, 146, 104)
TURA = srgb(236, 228, 210)
LOCAL = srgb(204, 180, 140)


def vec(*a):
    return np.array(a, float)


def limb(part, a, b, r0, r1, color, sides=4):
    part.tube([a, b], [r0, r1], sides, color, caps=False)


# --- Gente ------------------------------------------------------------------------------------
def person(pose="stand", dress="kilt", seed=0):
    """Figura de 1,7 m. `pose` decide piernas y brazos; `dress`, la ropa."""
    p, skin = Part(), SKIN[seed % len(SKIN)]
    lean = {"pull": 34, "push": 26, "carry": 3, "work": 24}.get(pose, 2)
    step = {"walk": 0.30, "pull": 0.42, "push": 0.36, "carry": 0.24}.get(pose, 0.07)
    low = pose in ("sit", "work")
    hip = vec(0, 0, 0.52 if low else 0.90)
    up = vec(sin(radians(lean)), 0, cos(radians(lean)))
    chest, neck = hip + up * 0.42, hip + up * 0.56
    head = hip + up * 0.74 + vec(0.03, 0, 0)
    for side in (-1, 1):
        foot = vec(side * step - (0.12 if pose == "pull" else 0), side * 0.10, 0.03)
        if low:
            knee = vec(0.34, side * 0.17, 0.50)
            limb(p, hip + vec(0, side * 0.09, 0), knee, 0.085, 0.065, skin)
            limb(p, knee, vec(0.22, side * 0.17, 0.03), 0.062, 0.045, skin)
        else:
            limb(p, hip + vec(0, side * 0.08, -0.05), foot, 0.085, 0.05, skin)
    # Ropa y torso.
    ring = lambda c, a, b, n=6: [c + vec(a * cos(t), b * sin(t), 0) for t in np.arange(n) / n * 2 * pi]  # noqa: E731
    if dress == "kilt":
        hem = 0.30 if low else 0.50
        p.sheet([ring(vec(0.10 if low else 0, 0, hem), 0.21 + step * 0.35, 0.18), ring(hip + up * 0.12, 0.135, 0.165)], LINEN, closed=True)
        p.sheet([ring(hip + up * 0.10, 0.12, 0.155), ring(chest, 0.125, 0.20), ring(neck, 0.05, 0.075)], skin, closed=True)
    else:
        cloth = LINEN if dress == "gown" else srgb(240, 241, 242)
        p.sheet([ring(vec(0, 0, 0.12), 0.20, 0.19), ring(hip, 0.15, 0.17), ring(chest, 0.13, 0.20), ring(neck, 0.05, 0.07)], cloth, closed=True)
    # Brazos.
    for side in (-1, 1):
        shoulder = chest + up * 0.08 + vec(0, side * 0.19, 0)
        if pose in ("pull", "push"):
            elbow, hand = shoulder + vec(0.18, side * 0.02, -0.16), shoulder + vec(0.40, -side * 0.12, -0.06)
        elif pose == "carry":
            elbow, hand = shoulder + vec(0.12, side * 0.16, 0.14), shoulder + vec(0.04, side * 0.02, 0.40)
        elif pose == "work":
            elbow, hand = shoulder + vec(0.20, side * 0.05, -0.18), shoulder + vec(0.44, -side * 0.04, -0.22 + 0.28 * (side > 0))
        elif pose == "sit":
            elbow, hand = shoulder + vec(0.16, side * 0.05, -0.20), shoulder + vec(0.42, side * 0.02, -0.14)
        else:
            swing = side * step * 0.8
            elbow, hand = shoulder + vec(-swing * 0.5, side * 0.05, -0.27), shoulder + vec(-swing + 0.05, side * 0.06, -0.50)
        sleeve = skin if dress == "kilt" else (LINEN if dress == "gown" else srgb(240, 241, 242))
        limb(p, shoulder, elbow, 0.05, 0.042, sleeve)
        limb(p, elbow, hand, 0.04, 0.032, skin)
    p.blob(head, (0.105, 0.09, 0.135), 0, 1, skin, 3, 5)
    p.blob(head + vec(-0.025, 0, 0.035), (0.118, 0.112, 0.125 if dress != "gown" else 0.19), 0, 2, HAIR, 3, 5)
    if pose == "carry":
        t = head + vec(0, 0, 0.16)
        if seed % 2:
            p.lathe([(0.14, 0), (0.24, 0.14), (0.25, 0.26)], t, 6, REED)
        else:
            p.lathe([(0.07, 0), (0.17, 0.18), (0.13, 0.38), (0.06, 0.44)], t, 6, srgb(168, 104, 70))
    if pose == "staff":
        limb(p, vec(0.32, -0.3, 0), vec(0.30, -0.3, 1.75), 0.018, 0.018, DARK_WOOD, 3)
    if pose == "fork":
        prongs(p, (0.34, -0.3, 0), 1.35, 2.75, 0.20, 0.032)
    return p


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
def hull(length, beam, rise, deck, sections=15, across=9, tone=WOOD):
    """Casco de río: fondo redondeado y proa y popa levantadas."""
    p = Part()
    g, rim = [], []
    for s in np.linspace(-1, 1, sections):
        a = abs(s)
        half = beam / 2 * max(1 - a**2.7, 0.0) ** 0.72 + 0.10
        gun = deck + rise * a**2.8
        keel = -1.05 + (deck + rise + 1.05 - 0.55) * a**2.9
        x = s * length / 2 * (1 + 0.03 * a**6)
        t = np.linspace(-pi / 2, pi / 2, across)
        g.append(np.c_[np.full(across, x), half * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** 0.75, gun - (gun - keel) * np.cos(t) ** 0.8])
        rim.append((x, half, gun))
    depth = np.abs(np.linspace(-1, 1, across - 1))  # el fondo, más oscuro que la borda
    tones = [[tuple(np.array(tone) * k) for k in 0.58 + 0.40 * depth**0.8] for _ in range(sections)]
    p.sheet(g, tones)
    top = [[(x, -h * 0.94, z - 0.32), (x, -h * 0.45, z - 0.28), (x, h * 0.45, z - 0.28), (x, h * 0.94, z - 0.32)] for x, h, z in rim]
    p.sheet(top, tuple(np.array(tone) * 1.18), flip=True)
    for side in (-1, 1):
        p.tube([(x, side * h, z + 0.05) for x, h, z in rim], 0.12, 4, tuple(np.array(tone) * 0.8), caps=False)
    return p, rim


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


def skiff():
    """Esquife de papiro con un pescador."""
    p, rim = hull(6.4, 1.35, 0.95, 0.30, 9, 7, srgb(158, 146, 88))
    for x in (-1.9, -0.9, 0.2, 1.3, 2.1):
        z = np.interp(x, [q[0] for q in rim], [q[2] for q in rim])
        h = np.interp(x, [q[0] for q in rim], [q[1] for q in rim])
        p.tube([(x, -h, z + 0.05), (x, 0, -0.75), (x, h, z + 0.05)], 0.05, 3, srgb(120, 104, 62), caps=False)
    p.join(person("stand", "kilt", 1), (-1.2, 0, 0.0))
    p.tube([(-0.7, 0.35, 2.7), (-2.3, 0.75, -1.2)], 0.03, 3, DARK_WOOD, caps=False)
    return p


# --- Animales ---------------------------------------------------------------------------------
def beast(length, height, bulk, tone, belly=None, neck=(0.42, 0.34), head=0.42, horns=0.0, ears=0.0, load=False, tail=0.5, seed=0):
    """Cuadrúpedo: sirve de burro, vaca, oveja o cabra según las medidas."""
    p = Part()
    l, h, b = length, height, bulk
    leg = h * 0.52
    mid = leg + b * 0.48
    belly = belly or tone
    rings = []
    for x, rx, rz, dz in ((-0.5, 0.18, 0.22, 0.04), (-0.42, 0.40, 0.46, 0.02), (0.0, 0.46, 0.50, -0.03), (0.34, 0.42, 0.50, 0.0), (0.48, 0.20, 0.28, 0.06)):
        rings.append([(x * l, rx * b * cos(t), mid + dz * b + rz * b * sin(t)) for t in np.arange(6) / 6 * 2 * pi + 0.5])
    p.sheet(rings, tone, closed=True)
    p.add(rings[0], [tuple(range(6))], tone)
    p.add(rings[-1], [tuple(reversed(range(6)))], tone)
    for x in (-0.38, 0.34):
        for side in (-1, 1):
            limb(p, vec(x * l, side * b * 0.26, leg + b * 0.1), vec(x * l + 0.03, side * b * 0.25, 0), b * 0.13, b * 0.07, belly, 3)
    a = vec(0.40 * l, 0, mid + b * 0.22)
    c = a + vec(neck[0] * h * 0.62, 0, neck[1] * h)
    limb(p, a, c, b * 0.24, b * 0.15, tone, 5)
    n = c + vec(head * h * 0.62, 0, -head * h * 0.30)
    limb(p, c + vec(-0.05, 0, 0.03), n, b * 0.19, b * 0.10, tone, 5)
    p.add([n + vec(0, y, z) for y, z in ((-0.07, -0.05), (0.07, -0.05), (0, 0.09))], [(0, 1, 2)], srgb(60, 48, 42))
    for side in (-1, 1):
        if horns:
            p.tube([c + vec(0, side * 0.07, 0.10), c + vec(0.02, side * horns * 0.7, 0.10 + horns * 0.5), c + vec(0.05, side * horns * 0.55, 0.12 + horns * 1.1)], [0.035, 0.026, 0.008], 3, srgb(214, 204, 180), caps=False)
        if ears:
            p.add([c + vec(-0.03, side * 0.05, 0.08), c + vec(0.05, side * 0.07, 0.08), c + vec(-0.05, side * (0.10 + ears * 0.2), 0.08 + ears)], [(0, 1, 2), (2, 1, 0)], tone)
    limb(p, vec(-0.5 * l, 0, mid + b * 0.25), vec(-0.54 * l, 0, mid + b * 0.25 - tail * h), 0.03, 0.045, tone, 3)
    if load:
        for side in (-1, 1):
            p.blob((-0.04 * l, side * b * 0.62, mid + b * 0.12), (l * 0.24, b * 0.26, b * 0.40), 0.05, 3, REED, 4, 6)
        p.box((-0.04 * l, 0, mid + b * 0.46), (l * 0.42, b * 0.95, 0.06), 0, 0.9, srgb(150, 60, 44))
    return p


# --- Plantas ----------------------------------------------------------------------------------
def palm(seed=0, height=10.5):
    """Palmera datilera: tronco algo curvo y hojas plumosas que caen."""
    rng = np.random.default_rng(seed)
    p = Part()
    bend = rng.uniform(0.3, 1.3)
    t = np.linspace(0, 1, 5)
    trunk = np.c_[bend * t**2, 0.3 * np.sin(t * 2), height * t]
    p.tube(trunk, [0.34, 0.25, 0.23, 0.22, 0.27], 4, srgb(124, 98, 70), caps=False)
    top = trunk[-1]
    n = 13
    for k in range(n):
        a = 2 * pi * k / n * 2.4 + rng.normal(0, 0.12)
        lift = rng.uniform(0.15, 1.0) if k < 9 else rng.uniform(-0.45, 0.05)
        size = rng.uniform(3.6, 4.7) * (1 if k < 9 else 0.86)
        d, side = vec(cos(a), sin(a), 0), vec(-sin(a), cos(a), 0)
        rib = [top + d * size * s * (1 - 0.10 * s) + vec(0, 0, size * (lift * s - (0.62 + 0.30 * lift) * s * s)) for s in np.linspace(0, 1, 5)]
        tone = np.array(srgb(96, 116, 58)) * rng.uniform(0.75, 1.2) if k < 9 else np.array(srgb(142, 126, 74)) * rng.uniform(0.8, 1.1)
        wide = np.array([0.12, 0.92, 1.0, 0.78, 0.05]) * size * 0.18
        for s in range(4):
            q0, q1 = rib[s], rib[s + 1]
            for z in (-1, 1):
                # Dos dientes por tramo: de lejos se leen como hojas sueltas.
                o0 = q0 + side * z * wide[s] + (q1 - q0) * 0.45 + vec(0, 0, -wide[s] * 0.5)
                o1 = q1 + side * z * wide[s + 1] * 0.8 + (q1 - q0) * 0.25 + vec(0, 0, -wide[s + 1] * 0.5)
                f = (0, 1, 2, 3) if z < 0 else (3, 2, 1, 0)
                p.add([q0, q1, o1, o0], [f], tuple(tone * (0.88 + 0.07 * s) * (1.06 if z > 0 else 0.94)))
    for k in range(2):
        a = 2.6 * k + 0.4
        p.blob(top + vec(0.55 * cos(a), 0.55 * sin(a), -0.75), (0.28, 0.28, 0.55), 0.1, k, srgb(168, 96, 46), 2, 5)
    return p


def tree(seed=0, size=1.0, tone=(94, 112, 58)):
    """Sauce o sicómoro: tronco corto y copa en varios bultos."""
    rng = np.random.default_rng(seed)
    p = Part()
    h = 2.6 * size
    p.tube([(0, 0, 0), (0.15, 0.1, h * 0.6), (0.1, -0.1, h * 1.2)], [0.34 * size, 0.24 * size, 0.18 * size], 5, srgb(112, 90, 66), caps=False)
    for k in range(5):
        a = 2 * pi * k / 5 + rng.normal(0, 0.3)
        r = (1.7 if k else 0.2) * size
        c = np.array(srgb(*tone)) * rng.uniform(0.75, 1.2)
        p.blob((r * cos(a), r * sin(a), h + (1.2 if k else 2.3) * size + rng.normal(0, 0.25)), np.array([2.0, 2.0, 1.5]) * size * rng.uniform(0.8, 1.1), 0.2, seed * 7 + k, tuple(c), 4, 7)
    return p


def papyrus(seed=0):
    """Mata de papiro de unos tres metros, con sus penachos."""
    rng = np.random.default_rng(seed)
    p = Part()
    for _ in range(9):
        a, r = rng.uniform(0, 2 * pi), rng.uniform(0.05, 0.75)
        base = vec(r * cos(a), r * sin(a), -0.6)
        tip = base * vec(1.9, 1.9, 0) + vec(rng.normal(0, 0.2), rng.normal(0, 0.2), rng.uniform(2.0, 3.3))
        green = np.array(srgb(104, 124, 58)) * rng.uniform(0.8, 1.2)
        side = vec(-sin(a), cos(a), 0) * 0.05
        p.add([base - side, base + side, tip + side * 0.6, tip - side * 0.6], [(0, 1, 2, 3)], tuple(green))
        s = rng.uniform(0.40, 0.60)
        ring = [tip + vec(s * cos(t + a), s * sin(t + a), 0.16) for t in np.arange(5) / 5 * 2 * pi]
        p.add([tip + vec(0, 0, -0.10), *ring], [(0, 1 + k, 1 + (k + 1) % 5) for k in range(5)], tuple(np.array(srgb(152, 160, 86)) * rng.uniform(0.85, 1.15)))
    return p


# --- Cosas de la obra -------------------------------------------------------------------------
def block(tone=TURA, seed=0):
    p = Part()
    p.box((0, 0, 0), (1.45, 1.15, 0.95), 0, 0.985, tone, bottom=False)
    return p


def awning(seed=0):
    """Toldo de lino sobre cuatro palos."""
    p = Part()
    for x, y in ((-2, -1.5), (2, -1.5), (2, 1.5), (-2, 1.5)):
        limb(p, vec(x, y, 0), vec(x * 0.98, y * 0.98, 2.3), 0.06, 0.05, DARK_WOOD, 4)
    g = [[(x * 2.2, y * 1.7, 2.3 - 0.28 * (1 - x * x) - 0.18 * (1 - y * y)) for x in np.linspace(-1, 1, 4)] for y in np.linspace(-1, 1, 4)]
    p.sheet(g, srgb(222, 208, 178))
    p.sheet(np.array(g) - [0, 0, 0.03], srgb(180, 164, 134), flip=True)
    return p


def jars():
    p = Part()
    for x, y, s in ((0, 0, 1.0), (0.55, 0.15, 0.85), (0.2, 0.6, 0.95), (-0.45, 0.4, 0.8)):
        p.lathe([(0.10 * s, 0), (0.24 * s, 0.28 * s), (0.20 * s, 0.58 * s), (0.09 * s, 0.72 * s)], (x, y, 0), 6, srgb(172, 110, 76))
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


# --- Alterwelt: nada de esto está comprobado ---------------------------------------------------
def big_fork():
    """Horquilla de pie, de siete metros, sobre una base de basalto."""
    p = Part()
    p.lathe([(1.25, -0.3), (1.25, 0.5), (0.95, 0.6), (0.85, 1.2)], (0, 0, 0), 8, srgb(96, 98, 108))
    prongs(p, (0, 0, 1.1), 2.0, 6.4, 0.78, 0.17)
    return p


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


MODELS = {
    "man-stand": lambda: person("stand", "kilt", 0),
    "man-walk": lambda: person("walk", "kilt", 1),
    "man-pull": lambda: person("pull", "kilt", 2),
    "man-push": lambda: person("push", "kilt", 0),
    "man-carry": lambda: person("carry", "kilt", 1),
    "man-carry-jar": lambda: person("carry", "kilt", 2),
    "man-work": lambda: person("work", "kilt", 0),
    "man-staff": lambda: person("staff", "kilt", 1),
    "woman": lambda: person("walk", "gown", 0),
    "woman-carry": lambda: person("carry", "gown", 2),
    "sledge": lambda: sledge(True),
    "sledge-empty": lambda: sledge(False),
    "rope": lambda: rope(12.0),
    "boat-moored": lambda: cargo_boat("moored"),
    "boat-sail": lambda: cargo_boat("sail"),
    "boat-rowed": lambda: cargo_boat("rowed"),
    "skiff": skiff,
    "donkey": lambda: beast(1.35, 1.25, 0.52, srgb(138, 124, 108), srgb(196, 184, 166), (0.40, 0.36), 0.46, ears=0.24, load=True),
    "cow": lambda: beast(2.1, 1.45, 0.78, srgb(134, 82, 52), None, (0.40, 0.18), 0.42, horns=0.44),
    "cow-pied": lambda: beast(2.1, 1.45, 0.78, srgb(208, 194, 172), srgb(96, 62, 44), (0.40, 0.18), 0.42, horns=0.44),
    "sheep": lambda: beast(1.05, 0.80, 0.50, srgb(204, 190, 162), srgb(120, 96, 74), (0.36, 0.22), 0.40, horns=0.16),
    "goat": lambda: beast(1.0, 0.82, 0.40, srgb(96, 72, 54), None, (0.36, 0.34), 0.38, horns=0.20),
    "palm-a": lambda: palm(1, 11.0),
    "palm-b": lambda: palm(2, 8.6),
    "palm-c": lambda: palm(5, 13.0),
    "tree-a": lambda: tree(1, 1.0),
    "tree-b": lambda: tree(2, 0.8, (112, 122, 70)),
    "papyrus": lambda: papyrus(1),
    "papyrus-b": lambda: papyrus(4),
    "block-white": lambda: block(TURA),
    "block-local": lambda: block(LOCAL),
    "awning": awning,
    "jars": jars,
    "timber": lever,
    "sleeper": sleeper,
    "robe-stand": lambda: person("stand", "robe", 0),
    "robe-walk": lambda: person("walk", "robe", 1),
    "robe-fork": lambda: person("fork", "robe", 2),
    "robe-sit": lambda: person("sit", "robe", 1),
    "fork": big_fork,
    "slab": big_block,
    "obelisk": obelisk,
    "lamp": lamp,
    "ship": great_ship,
    "airship": lambda: airship("block"),
    "airship-tip": lambda: airship("tip"),
    "sphinx": sphinx,
}
