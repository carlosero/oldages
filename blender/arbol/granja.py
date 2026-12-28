"""Reykholt en tiempos de Snorri: los cimientos excavados, la poza y, encima, la granja en pie, que es una suposición."""

import numpy as np

import plan as P
from comun.shapes import Part, box_map, srgb, to_object

# Centro, largo, ancho, alto de la cumbrera y giro. El giro y la forma de los tejados son nuestros.
HOUSES = [((-10, -253), 34, 9.0, 6.6, 4), ((5, -240), 26, 8.4, 6.0, 3), ((-26, -238), 18, 8.0, 5.6, 92), ((31, -262), 15, 7.4, 5.0, 12), ((-60, -262), 12, 6.4, 4.2, 23)]
CHURCH = ((21, -291), 15.0, 7.4, 3)
TURF, EARTH = np.array([0.80, 0.86, 0.74]), np.array(srgb(168, 138, 106))


def turned(at, turn, z):
    """Lleva puntos de una casa (largo, ancho, alto) a su sitio."""
    a = np.radians(turn)
    c, s = np.cos(a), np.sin(a)
    return lambda x, y, h: (at[0] + x * c - y * s, at[1] + x * s + y * c, z + h)


def house(turf, wood, at, long, wide, high, turn, z, seed):
    """Casa de tepes: muros gruesos que se inclinan, tejado de hierba algo hundido en el centro y un frente de tablas."""
    rng = np.random.default_rng(seed)
    q = turned(at, turn, z)
    n = max(6, int(long / 2.6))
    rows, tones = [], []
    ribs = [(-1.0, -0.6), (-0.90, 1.55), (-0.97, 1.85), (-0.50, None), (0.0, None), (0.50, None), (0.97, 1.85), (0.90, 1.55), (1.0, -0.6)]
    for i in range(n + 1):
        x = (i / n - 0.5) * long
        sag = 0.30 * np.sin(np.pi * i / n) + rng.normal(0, 0.05)
        row = []
        for w, h in ribs:
            if h is None:
                h = 1.85 + (high - 1.85) * (1 - abs(w) / 0.97) ** 0.92 - sag
            row.append(q(x + rng.normal(0, 0.10), w * wide / 2 + rng.normal(0, 0.07), h + rng.normal(0, 0.05)))
        rows.append(row)
        tones.append([tuple((EARTH if j in (0, 7) else TURF) * rng.uniform(0.88, 1.08)) for j in range(len(ribs))])
    turf.sheet(rows, tones[:-1], flip=True)
    for end, row in ((0, rows[0]), (1, rows[-1])):
        if end:  # un hastial de tepes
            turf.add(row, [tuple(reversed(range(len(row))))[::-1] if end else tuple(range(len(row)))], tuple(EARTH * 0.95))
        else:  # y el otro de tablas, metido un poco hacia dentro
            back = -long / 2 + 0.5
            m = wide / 2 * 0.72
            wood.add([q(back, -m, -0.3), q(back, m, -0.3), q(back, m, 2.0), q(back, 0, high - 0.75), q(back, -m, 2.0)], [(4, 3, 2, 1, 0)], tuple(np.array([0.62, 0.56, 0.50]) * rng.uniform(0.9, 1.05)))
            for w in (-1, 1):  # el canto grueso de los muros
                turf.add([q(-long / 2, w * wide / 2, -0.5), q(-long / 2, w * m, -0.5), q(-long / 2, w * m, 1.9), q(-long / 2, w * wide / 2 * 0.95, 1.85)], [(0, 1, 2, 3) if w < 0 else (3, 2, 1, 0)], tuple(EARTH))
                turf.add([q(-long / 2, w * m, -0.5), q(back, w * m, -0.5), q(back, w * m, 2.0), q(-long / 2, w * m, 2.0)], [(0, 1, 2, 3) if w > 0 else (3, 2, 1, 0)], tuple(EARTH * 0.8))
                wood.add([q(-long / 2 - 0.25, w * (m + 0.35), 1.85), q(-long / 2 - 0.25, 0, high + 0.05), q(-long / 2 - 0.25, 0, high - 0.35), q(-long / 2 - 0.25, w * (m + 0.35), 1.50)], [(0, 1, 2, 3)], (0.80, 0.72, 0.64))
            wood.add([q(back - 0.04, -0.55, 0.0), q(back - 0.04, 0.55, 0.0), q(back - 0.04, 0.55, 1.8), q(back - 0.04, -0.55, 1.8)], [(3, 2, 1, 0)], (0.30, 0.25, 0.21))
    # Una puerta en el costado largo.
    if long > 20:
        side = -wide / 2 - 0.12
        x = long * 0.18
        wood.box(q(x, side + 0.1, 0.0), (1.5, 0.5, 2.0), turn, 1.0, (0.86, 0.78, 0.70))
        wood.add([q(x - 0.48, side - 0.18, 0.0), q(x + 0.48, side - 0.18, 0.0), q(x + 0.48, side - 0.18, 1.75), q(x - 0.48, side - 0.18, 1.75)], [(0, 1, 2, 3)], (0.28, 0.23, 0.20))
    return q(long * 0.12, 0, high - 0.1)


def church(wood, stone, z):
    """La iglesia de madera, sobre su zócalo de piedra: tablas de pie, tejado empinado de ripias y un ábside pequeño."""
    at, long, wide, turn = CHURCH
    q = turned(at, turn, z)
    rng = np.random.default_rng(31)

    def nave(x0, x1, half, wall, top, tone=0.92):
        cuts = np.linspace(x0, x1, max(2, int((x1 - x0) / 1.9)) + 1)
        for a, b in zip(cuts, cuts[1:]):
            for w in (-1, 1):
                f = [q(a, w * half, 0.2), q(b, w * half, 0.2), q(b, w * half, wall), q(a, w * half, wall)]
                wood.add(f, [(0, 1, 2, 3) if w < 0 else (3, 2, 1, 0)], tuple(np.array([0.60, 0.55, 0.50]) * tone * rng.uniform(0.86, 1.12)))
                r = [q(a, w * (half + 0.55), wall - 0.45), q(b, w * (half + 0.55), wall - 0.45), q(b, 0, top), q(a, 0, top)]
                wood.add(r, [(0, 1, 2, 3) if w < 0 else (3, 2, 1, 0)], tuple(np.array([0.34, 0.31, 0.29]) * rng.uniform(0.84, 1.16)))
        for x, way in ((x0, 1), (x1, -1)):
            g = [q(x, -half, 0.2), q(x, half, 0.2), q(x, half, wall), q(x, 0, top - 0.25), q(x, -half, wall)]
            wood.add(g, [(4, 3, 2, 1, 0) if way > 0 else (0, 1, 2, 3, 4)], tuple(np.array([0.56, 0.51, 0.46]) * tone))

    nave(-long / 2, long / 2, wide / 2, 4.6, 10.2)
    nave(long / 2, long / 2 + 4.2, wide / 2 * 0.62, 3.4, 7.2)
    back = -long / 2 - 0.05
    wood.add([q(back, -0.8, 0.2), q(back, 0.8, 0.2), q(back, 0.8, 2.5), q(back, 0, 3.0), q(back, -0.8, 2.5)], [(4, 3, 2, 1, 0)], (0.26, 0.21, 0.18))
    for x in (-long / 2 - 0.2, long / 2 + 0.2):  # una cruz sencilla en cada extremo del tejado
        a, b = q(x, 0, 9.9), q(x, 0, 11.5)
        wood.box(a, (0.20, 0.20, 1.6), turn, 1.0, (0.70, 0.60, 0.50))
        wood.box((b[0], b[1], b[2] - 0.62), (0.20, 0.95, 0.20), turn, 1.0, (0.70, 0.60, 0.50))


def stones(part, at, outline, turn, z, seed, high=0.8, wide=0.85, gap=None):
    """Hilera de piedras que sigue un contorno: lo que queda de un muro. `gap` deja un vano entre dos distancias."""
    rng = np.random.default_rng(seed)
    q = turned(at, turn, 0)
    p = np.array(outline, float)
    run = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    s = 0.0
    while s < run[-1] - 0.3:
        size = rng.uniform(0.55, 1.05)
        if not (gap and gap[0] < s < gap[1]):
            c = np.array([np.interp(s + size / 2, run, p[:, k]) for k in (0, 1)])
            d = np.array([np.interp(min(s + size, run[-1]), run, p[:, k]) - np.interp(s, run, p[:, k]) for k in (0, 1)])
            x, y, _ = q(*c, 0)
            tone = np.array(srgb(136, 132, 126)) * rng.uniform(0.72, 1.18)
            part.box((x, y, z(x, y) - 0.35), (size * 0.94, wide * rng.uniform(0.85, 1.15), high * rng.uniform(0.7, 1.15) + 0.35), turn + np.degrees(np.arctan2(d[1], d[0])) + rng.normal(0, 5), 0.86, tuple(tone))
        s += size


def box_(long, wide):
    x, y = long / 2, wide / 2
    return [(-x, -y), (x, -y), (x, y), (-x, y), (-x, -y)]


def foundations(relief):
    """Lo excavado: el sótano de piedra con su pasadizo, el suelo enlosado con su canal y las cuatro iglesias, una sobre otra."""
    part = Part()
    z = lambda x, y: float(relief.height(x, y))  # noqa: E731
    stones(part, (-14, -253), box_(8.2, 6.4), 4, z, 1, 0.95, 1.0, (21.5, 23.2))
    for off in (-0.85, 0.85):  # el pasadizo, que salía por el oeste hacia la poza
        stones(part, (-14, -253), [(-4.3, off + 0.6), (-9.0, off + 0.2), (-13.5, off - 2.4)], 4, z, 5 + int(off > 0), 0.6, 0.6)
    rng = np.random.default_rng(8)
    q = turned((4, -262), 8, 0)
    for i in range(6):  # el suelo enlosado de 6,8 por 3,5 metros
        for j in range(4):
            if j == 1 and i > 0:  # el canal que lo cruza
                continue
            x, y, _ = q(-3.4 + 1.13 * (i + 0.5), -1.75 + 0.875 * (j + 0.5), 0)
            part.box((x, y, z(x, y) - 0.25), (1.08, 0.82, 0.36 + rng.uniform(0, 0.05)), 8 + rng.normal(0, 3), 0.95, tuple(np.array(srgb(150, 146, 138)) * rng.uniform(0.8, 1.12)))
    stones(part, (4, -262), box_(8.4, 5.2), 8, z, 9, 0.6, 0.75, (3.0, 4.6))
    for k, (long, wide, turn) in enumerate(((15.4, 8.0, 3), (13.2, 7.0, 6), (17.6, 6.6, 1), (11.0, 5.6, 9))):
        stones(part, (CHURCH[0][0] + (0.6, -0.4, 0.9, 0.2)[k], CHURCH[0][1] + (0, 0.5, -0.3, 0.2)[k]), box_(long, wide), turn, z, 20 + k, 0.5 + 0.12 * (k == 0), 0.62)
    to_object(part, "cimientos", "plain", "reykholt", density=4.0)


def standing(relief):
    """La granja en pie. Devuelve por dónde sale el humo de cada casa."""
    turf, wood = Part(), Part()
    vents = []
    for k, (at, long, wide, high, turn) in enumerate(HOUSES):
        z = min(float(relief.height(at[0] + a, at[1] + b)) for a in (-4, 0, 4) for b in (-3, 0, 3))
        vents.append(house(turf, wood, at, long, wide, high, turn, z, 40 + k))
    church(wood, None, float(relief.height(*CHURCH[0])) - 0.1)
    # La cerca de tepes del prado.
    t = np.linspace(0.12, 2 * np.pi - 0.02, 64)
    rng = np.random.default_rng(6)
    ring = np.c_[P.FARM[0] + 14 + 172 * np.cos(t - 1.62), P.FARM[1] + 6 + 118 * np.sin(t - 1.62)] + rng.normal(0, 1.2, (64, 2))
    ground = relief.height(ring[:, 0], ring[:, 1])
    turf.wall(ring, 0.8, ground + 1.15, ground - 0.4, 0.35, tuple(EARTH), top_color=tuple(TURF))
    to_object(turf, "tepes", "turba", "casas", smooth=False, density=3.0)
    to_object(wood, "tablas", "madera", "casas", uv=box_map(np.vstack(wood.v), wood.f, 3.4), density=3.5)
    return vents


def pool(relief):
    """La poza redonda, su pretil de piedra y el canal que trae el agua caliente desde la fuente."""
    x0, y0 = P.POOL
    z = max(float(relief.height(x0 + r * np.cos(a), y0 + r * np.sin(a))) for r in (0, 2.4, 3.8) for a in np.arange(12) / 12 * 2 * np.pi)
    part = Part()
    rng = np.random.default_rng(3)
    n = 16
    t = np.arange(n) / n * 2 * np.pi
    for k, a in enumerate(t):  # pretil
        x, y = x0 + 2.35 * np.cos(a), y0 + 2.35 * np.sin(a)
        part.box((x, y, z - 0.4), (0.62, 0.92, 0.78 + rng.uniform(-0.04, 0.05)), np.degrees(a), 0.92, tuple(np.array(srgb(138, 134, 128)) * rng.uniform(0.78, 1.15)))
    m = 22  # losas alrededor
    for k in range(m):
        a = (k + rng.uniform(-0.2, 0.2)) / m * 2 * np.pi
        x, y = x0 + 3.35 * np.cos(a), y0 + 3.35 * np.sin(a)
        part.box((x, y, z - 0.3), (1.2, 0.90, 0.40), np.degrees(a) + rng.normal(0, 6), 0.95, tuple(np.array(srgb(120, 116, 108)) * rng.uniform(0.8, 1.15)))
    path = [(x0 + 2.6, y0 - 0.6), (x0 + 12, y0 - 3), (x0 + 26, y0 - 2), (x0 + 41, y0 - 9)]
    zed = lambda x, y: float(relief.height(x, y))  # noqa: E731
    for off in (-0.42, 0.42):
        line = [(x + 0.1 * off, y + off) for x, y in path]
        stones(part, (0, 0), line, 0, zed, 12 + int(off > 0), 0.28, 0.38)
    to_object(part, "poza", "plain", "poza", density=6.0)
    water = Part()
    disc = lambda x, y, r, h: [(x + r * np.cos(a), y + r * np.sin(a), h) for a in t]  # noqa: E731
    water.add(disc(x0, y0, 2.12, z + 0.20), [tuple(range(n))], srgb(150, 196, 196))
    spring = path[-1]
    water.add(disc(*spring, 1.5, zed(*spring) + 0.24), [tuple(range(n))], srgb(170, 206, 204))
    run = np.array(path)
    for a, b in zip(run, run[1:]):
        k = max(2, int(np.hypot(*(b - a)) / 3))
        p = [a + (b - a) * i / k for i in range(k + 1)]
        water.sheet([[(q[0], q[1] - 0.26, zed(*q) + 0.15), (q[0], q[1] + 0.26, zed(*q) + 0.15)] for q in p], srgb(150, 196, 196), flip=True)
    to_object(water, "agua-caliente", "fuente", "poza", density=2.0)
    ring = Part()
    for k in range(12):
        a = k / 12 * 2 * np.pi
        ring.blob((spring[0] + 1.7 * np.cos(a), spring[1] + 1.7 * np.sin(a), zed(*spring) + 0.05), (0.42, 0.38, 0.30), 0.2, k, tuple(np.array(srgb(150, 142, 128)) * rng.uniform(0.8, 1.15)), 3, 6)
    to_object(ring, "manantial", "plain", "poza", density=4.0)
    return (x0, y0, z + 0.3), (*spring, zed(*spring) + 0.2)
