"""La gente, los animales, las plantas y los enseres de esta maqueta.

La ropa no se ha conservado. Vestimos a todos de cuero y piel, con el cinturón y la piel de zorro que
llevan tallados los pilares 18 y 31, y con cuentas de piedra y hueso, que sí se hallaron.
Todos los modelos miran hacia +X y tienen la base en el origen.
"""

from math import cos, pi, radians, sin

import numpy as np

import walls as W
from comun import life
from comun.shapes import Part, srgb

SKIN = [srgb(160, 118, 90), srgb(180, 136, 106), srgb(142, 102, 76), srgb(170, 126, 96)]
HIDE = [srgb(190, 160, 122), srgb(136, 104, 78), srgb(216, 196, 162), srgb(104, 80, 62), srgb(160, 132, 106), srgb(84, 68, 56)]
HAIR = [srgb(44, 34, 28), srgb(62, 44, 33), srgb(36, 29, 26), srgb(158, 150, 140)]
FUR, FOX, BONE = srgb(78, 62, 50), srgb(176, 106, 62), srgb(226, 214, 190)
WOOD, BARK, REED, POLE = srgb(158, 122, 84), srgb(112, 86, 62), srgb(172, 140, 92), srgb(172, 140, 102)
STONE, BASALT, ASH, COAL = srgb(196, 186, 166), srgb(84, 80, 78), srgb(150, 144, 136), srgb(38, 33, 30)
MEAT = srgb(134, 62, 44)

# Los cantos sueltos y las rocas del campo llevan la misma piedra que los muros.
life.SKINS.update({"canto": ("caliza", 2.4), "piedra": ("caliza", 2.4)})


def v3(*a):
    return np.array(a, float)


def unit(a):
    return a / max(np.linalg.norm(a), 1e-9)


def bend(a, b, one, two, hint):
    """Codo o rodilla: el punto medio entre `a` y `b` con los dos huesos de su largo, hacia `hint`. Devuelve también la punta."""
    d = b - a
    far = min(np.linalg.norm(d), (one + two) * 0.998)
    u = unit(d)
    x = (one**2 - two**2 + far**2) / (2 * far)
    side = unit(hint - u * (hint @ u))
    return a + u * x + side * np.sqrt(max(one**2 - x**2, 0.0)), a + u * far


def hoop(c, front, side, a, b, n=8, back=None):
    """Aro alrededor de un punto: `a` hacia los lados y `b` hacia delante; `back`, hacia atrás."""
    t = np.arange(n) / n * 2 * pi
    x = np.where(np.cos(t) >= 0, b, b if back is None else back) * np.cos(t)
    return c + np.outer(x, front) + np.outer(a * np.sin(t), side)


# Cada postura: cadera (delante, alto), inclinación y torsión del tronco en grados, pies y manos (delante,
# hacia fuera, alto) de la izquierda y la derecha, hacia dónde doblan rodillas y codos, y la mirada.
POSES = {
    "pie": dict(hip=(0, 0.90), lean=1, feet=((0.05, 0.10, 0), (-0.05, 0.09, 0)), hands=((0.07, 0.25, 0.80), (0.03, 0.25, 0.80))),
    "habla": dict(hip=(0, 0.90), lean=3, twist=8, feet=((0.08, 0.11, 0), (-0.06, 0.10, 0)), hands=((0.36, 0.20, 1.20), (0.10, 0.23, 0.84))),
    "brazos": dict(hip=(0, 0.90), lean=-2, feet=((0.02, 0.13, 0), (0.0, 0.12, 0)), hands=((0.19, -0.13, 1.13), (0.22, -0.11, 1.17)), elbow=(0.1, 1, -0.6)),
    "cadera": dict(hip=(0, 0.90), lean=0, twist=-12, feet=((0.10, 0.10, 0), (-0.05, 0.10, 0)), hands=((0.02, 0.19, 0.93), (0.05, 0.25, 0.80)), elbow=(-0.5, 1, 0)),
    "senala": dict(hip=(0, 0.90), lean=2, twist=14, feet=((0.10, 0.11, 0), (-0.09, 0.10, 0)), hands=((0.03, 0.24, 0.80), (0.60, 0.16, 1.50)), look=6),
    "mira": dict(hip=(0, 0.90), lean=-4, feet=((0.04, 0.11, 0), (-0.03, 0.10, 0)), hands=((0.05, 0.24, 0.80), (0.17, 0.05, 1.60)), look=16, elbow=(0.2, 1, 0.1)),
    "anda": dict(hip=(0, 0.89), lean=4, feet=((0.03, 0.085, 0), (-0.03, 0.085, 0)), hands=((0.14, 0.23, 0.84), (-0.08, 0.24, 0.84))),
    "carga": dict(hip=(0, 0.89), lean=2, feet=((0.03, 0.085, 0), (-0.03, 0.085, 0)), hands=((0.06, 0.17, 1.74), (0.10, 0.25, 0.84)), elbow=(0.4, 1, 0.2)),
    "alhombro": dict(hip=(0, 0.88), lean=5, feet=((0.04, 0.10, 0), (-0.04, 0.10, 0)), hands=((0.20, 0.16, 1.34), (0.20, 0.16, 1.34)), elbow=(0.6, 0.8, -0.8)),
    "tira": dict(hip=(0.02, 0.80), lean=40, twist=10, feet=((0.24, 0.10, 0), (-0.62, 0.10, 0.03)), hands=((0.84, -0.27, 0.96), (0.56, 0.27, 0.95)), look=16),
    "empuja": dict(hip=(-0.08, 0.80), lean=34, feet=((0.12, 0.11, 0), (-0.58, 0.11, 0.03)), hands=((0.66, 0.12, 1.16), (0.66, 0.12, 1.06)), look=14),
    "alza": dict(hip=(0, 0.90), lean=0, feet=((0.10, 0.14, 0), (-0.08, 0.14, 0)), hands=((0.06, 0.20, 1.98), (0.06, 0.20, 1.98)), look=30, elbow=(0.6, 1, 0)),
    "baila": dict(hip=(0, 0.88), lean=-2, feet=((0.05, 0.10, 0), (0.24, 0.10, 0.34)), hands=((0.05, 0.57, 1.24), (0.05, 0.57, 1.24)), elbow=(0.1, 0.3, -1), look=8),
    "bailb": dict(hip=(0, 0.84), lean=6, feet=((0.14, 0.12, 0), (-0.10, 0.12, 0)), hands=((0.05, 0.57, 1.22), (0.05, 0.57, 1.22)), elbow=(0.1, 0.3, -1), look=4),
    "sentado": dict(hip=(-0.04, 0.12), lean=8, low=True, feet=((0.30, -0.08, 0.02), (0.38, -0.10, 0.02)), hands=((0.33, 0.24, 0.30), (0.28, 0.20, 0.28)), knee=(0.4, 1.2, 0.5)),
    "sentadb": dict(hip=(-0.08, 0.12), lean=14, low=True, feet=((0.46, 0.12, 0.0), (0.42, 0.13, 0.0)), hands=((0.42, 0.02, 0.44), (0.44, 0.02, 0.40)), knee=(0.1, 0.25, 1)),
    "borde": dict(hip=(0, 0.11), lean=6, low=True, feet=((0.44, 0.10, -0.44), (0.38, 0.11, -0.45)), hands=((0.22, 0.20, 0.20), (-0.10, 0.30, 0.06)), knee=(1, 0.1, 0.4), toe=(0.8, 0, -0.5)),
    "cuclillas": dict(hip=(-0.14, 0.27), lean=24, low=True, feet=((0.12, 0.15, 0), (0.04, 0.16, 0)), hands=((0.52, 0.02, 0.42), (0.44, 0.06, 0.44)), knee=(1, 0.35, 0.6)),
    "muele": dict(hip=(-0.32, 0.36), lean=50, low=True, feet=((-0.44, 0.11, 0.05), (-0.42, 0.11, 0.05)), hands=((0.44, 0.05, 0.245), (0.40, 0.05, 0.245)), knee=(1, 0.05, -0.6), toe=(-0.7, 0, -0.5), look=34),
    "talla": dict(hip=(-0.18, 0.46), lean=26, low=True, feet=((0.24, 0.13, 0), (-0.52, 0.10, 0.05)), hands=((0.40, -0.02, 0.86), (0.38, 0.04, 0.78)), knee=(1, 0.1, 0.3), look=28),
    "vara": dict(hip=(0, 0.89), lean=6, feet=((0.06, 0.10, 0), (-0.05, 0.10, 0)), hands=((0.08, 0.23, 0.82), (0.31, 0.24, 1.08))),
    "acarrea": dict(hip=(0, 0.88), lean=-3, feet=((0.05, 0.10, 0), (-0.05, 0.10, 0)), hands=((0.30, 0.13, 0.98), (0.30, 0.13, 0.98)), elbow=(-0.6, 0.7, -0.6)),
    "hijo": dict(hip=(0, 0.90), lean=-4, twist=-6, feet=((0.05, 0.11, 0), (-0.03, 0.10, 0)), hands=((0.20, 0.02, 1.02), (0.22, -0.06, 1.12)), elbow=(-0.3, 1, -0.6)),
}


def shade(rng, color, much=0.07):
    return tuple(np.clip(np.array(color) * (1 + rng.uniform(-much, much)), 0, 1))


def head(p, c, up, front, side, skin, hair, rng, size=1.0, style="corto", beard=False, band=None):
    """Cabeza con mentón, pómulos, nariz y ojos, y el pelo por encima."""
    rows = [(-0.122, 0.030, 0.070, -0.012), (-0.086, 0.057, 0.083, 0.042), (-0.030, 0.071, 0.087, 0.082), (0.026, 0.077, 0.087, 0.098), (0.074, 0.075, 0.084, 0.100), (0.116, 0.052, 0.054, 0.074), (0.134, 0.012, 0.012, 0.016)]
    at = lambda x, y, z: c + (front * x + side * y + up * z) * size  # noqa: E731
    p.sheet([hoop(at(0, 0, z), front, side, a * size, b * size, 7, k * size) for z, a, b, k in rows], [[shade(rng, skin, 0.03) for _ in range(7)] for _ in rows], closed=True)
    warm = tuple(np.array(skin) * 0.92)
    p.add([at(0.086, 0, 0.040), at(0.114, 0, -0.014), at(0.080, 0.021, -0.022), at(0.080, -0.021, -0.022)], [(0, 1, 2), (0, 3, 1), (1, 3, 2)], [tuple(np.array(skin) * 1.05), warm, warm])
    for s in (-1, 1):
        p.add([at(0.0885, s * 0.020, 0.020), at(0.0825, s * 0.044, 0.022), at(0.0855, s * 0.034, 0.033)], [(0, 1, 2) if s > 0 else (0, 2, 1)], COAL)
    p.add([at(0.0875, 0.022, -0.050), at(0.0875, -0.022, -0.050), at(0.0905, 0, -0.057)], [(1, 0, 2)], tuple(np.array(skin) * 0.62))
    low = {"corto": -0.030, "largo": -0.20, "trenza": -0.060, "mono": -0.045}[style]
    back = 0.112 if style != "largo" else 0.122
    cap = [(low, 0.080, -0.030, back), (0.020, 0.088, -0.012, 0.112), (0.056, 0.086, 0.088, 0.114), (0.105, 0.064, 0.074, 0.092), (0.146, 0.020, 0.022, 0.030)]
    t = np.arange(7) / 7 * 2 * pi
    grid = []
    for z, a, b, k in cap:
        x = np.where(np.cos(t) > 0.01, b, k * np.abs(np.cos(t)))
        x = np.where(np.cos(t) > 0.01, b * np.cos(t) if b > 0 else b, -x)
        grid.append(np.array([at(xx, a * sin(tt), z) for xx, tt in zip(x, t)]))
    p.sheet(grid, [[shade(rng, hair, 0.22) for _ in range(7)] for _ in cap], closed=True)
    if style == "trenza":
        p.tube([at(-0.10, 0, 0.0), at(-0.135, 0.01, -0.16), at(-0.115, 0.02, -0.38)], [0.034 * size, 0.030 * size, 0.012 * size], 4, hair)
    if style == "mono":
        p.blob(at(-0.105, 0, 0.085), 0.050 * size, 0.1, 1, hair, 3, 5)
    if beard:
        rows = [(-0.030, 0.076, 0.089, 0.0), (-0.085, 0.063, 0.092, 0.0), (-0.150, 0.030, 0.076, 0.0)]
        half = np.linspace(-1.45, 1.45, 5)
        p.sheet([[at(b * cos(q) * 1.02, a * 1.04 * sin(q), z) for q in half] for z, a, b, _ in rows], [[shade(rng, hair, 0.2) for _ in half] for _ in rows])
    if band is not None:
        p.sheet([hoop(at(0, 0, z), front, side, 0.092 * size, 0.093 * size, 8, 0.120 * size) for z in (0.050, 0.074)], band, closed=True)


def figure(pose="pie", wear="falda", seed=0, skin=None, hide=None, hair=None, style="corto", beard=False, cloak=None, tall=1.0, big=1.0, fox=False, beads=False, band=None, girth=1.0, prop=None, part=None, at=(0, 0, 0)):
    """Una persona de 1,7 m por `tall`. `wear` es falda, túnica o vestido; `prop`, lo que lleva en las manos."""
    p, rng, q = part or Part(), np.random.default_rng(900 + seed), POSES[pose]
    skin, hide = skin or SKIN[seed % 4], hide or HIDE[seed % len(HIDE)]
    hair = hair or HAIR[seed % 3]
    low = q.get("low", False)
    lean, twist = radians(q["lean"]), radians(q.get("twist", 0))
    H = v3(q["hip"][0], 0, q["hip"][1])
    up, side = v3(sin(lean), 0, cos(lean)), v3(0, 1, 0)
    front = np.cross(side, up)
    turned = unit(side * cos(twist) - front * sin(twist))
    ahead = np.cross(turned, up)
    j = lambda k: H + up * k * 0.93  # noqa: E731
    g = girth
    feet, hands, toe = q["feet"], q["hands"], v3(*q.get("toe", (1, 0, 0)))
    legs = []
    for k, s in enumerate((1, -1)):  # izquierda y derecha
        x, y, z = feet[k]
        a = H + side * s * 0.085 - up * 0.02
        hint = v3(*q.get("knee", (1, 0.12, 0)))
        ankle = v3(x, s * y, z + (0.075 if toe[2] == 0 else 0.03))
        knee, ankle = bend(a, ankle, 0.42, 0.41, hint * [1, s, 1])
        legs.append((a, knee, ankle))
        p.tube([a, knee, (knee * 0.62 + ankle * 0.38) - 0.022 * front * (not low), ankle], np.array([0.082, 0.054, 0.053, 0.033]) * g, 5, skin, caps=False)
        d = unit(v3(toe[0], s * (0.22 if toe[2] == 0 else 0), toe[2]))
        w = np.cross(v3(0, 0, 1), d) if abs(d[2]) < 0.9 else side
        n = np.cross(d, unit(w))
        heel, w = ankle - n * 0.045 - d * 0.055, unit(w)
        sole = [heel + w * 0.032, heel - w * 0.032, heel + d * 0.20 - w * 0.044 - n * 0.028, heel + d * 0.23 - n * 0.028, heel + d * 0.19 + w * 0.040 - n * 0.028]
        sole = [c - n * 0.028 if i < 2 else c for i, c in enumerate(sole)]
        top = [ankle + w * 0.032 - d * 0.03, ankle - w * 0.032 - d * 0.03]
        boot = tuple(np.array(HIDE[3]) * 0.9) if seed % 3 else skin
        p.add([*sole, *top], [(0, 5, 6, 1), (5, 4, 3), (5, 3, 6), (6, 3, 2), (6, 2, 1), (5, 0, 4), (0, 1, 2, 3, 4)], boot)
    # Tronco.
    dress = wear in ("tunica", "vestido")
    spine = [(-0.06, 0.150, 0.108, 0.120), (0.04, 0.160, 0.112, 0.125), (0.17, 0.128, 0.094, 0.092), (0.38, 0.172, 0.117, 0.104), (0.520, 0.158, 0.076, 0.086), (0.560, 0.072, 0.056, 0.064), (0.625, 0.054, 0.054, 0.056)]
    grid, tones = [], []
    for i, (k, a, b, back) in enumerate(spine):
        w = np.clip(k / 0.4, 0, 1)
        f, s = unit(front * (1 - w) + ahead * w), unit(side * (1 - w) + turned * w)
        grid.append(hoop(j(k), f, s, a * g, b * g, 8, back * g))
        row = []
        for m in range(8):
            left = sin((m + 0.5) / 8 * 2 * pi) > 0
            cover = dress and (i <= 2 or (i <= 3 and (left or wear == "vestido")))
            row.append(shade(rng, hide if cover else skin, 0.06 if cover else 0.025))
        tones.append(row)
    p.sheet(grid, tones, closed=True)
    # Falda: de pie cuelga alrededor de las piernas; agachado, son los muslos cubiertos y el regazo.
    hem = {"falda": 0.50, "tunica": 0.46, "vestido": 0.24}[wear]
    waist = 0.150
    if low:
        for a, knee, ankle in legs:
            p.tube([a, (a + knee) / 2, knee * 0.97 + a * 0.03], np.array([0.118, 0.106, 0.086]) * g, 6, shade(rng, hide, 0.05), caps=False)
            if wear == "vestido":
                p.tube([knee, knee * 0.35 + ankle * 0.65], np.array([0.085, 0.080]) * g, 6, shade(rng, hide, 0.05), caps=False)
        (a, b, _), (c, d, _) = legs
        lap = [H + up * 0.07 + front * 0.10, H - up * 0.06 + front * 0.03]
        p.add([a + side * 0.04 + up * 0.06, b + v3(0, 0, 0.06), d + v3(0, 0, 0.06), c - side * 0.04 + up * 0.06, (b + d) / 2 + v3(-0.05, 0, -0.04), lap[0]], [(0, 1, 4, 5), (5, 4, 2, 3), (0, 5, 3)], [shade(rng, hide), shade(rng, hide), hide])
        p.sheet([hoop(j(-0.10), front, side, 0.180 * g, 0.12 * g, 8, 0.155 * g), hoop(j(waist), front, side, 0.142 * g, 0.108 * g, 8, 0.108 * g)], [[shade(rng, hide) for _ in range(8)]] * 2, closed=True)
    else:
        def reach(z):
            """Dónde caen las dos piernas a esa altura."""
            out = []
            for a, knee, ankle in legs:
                u, w = (a, knee) if z > knee[2] else (knee, ankle)
                t = np.clip((u[2] - z) / max(u[2] - w[2], 1e-6), 0, 1)
                out.append(u + (w - u) * t)
            return out

        rows = [j(waist)[2], H[2] + 0.02, (H[2] + hem) / 2, hem]
        grid = []
        for i, z in enumerate(rows):
            if i == 0:
                grid.append(hoop(j(waist), front, side, 0.142 * g, 0.106 * g, 8, 0.106 * g))
                continue
            one, two = reach(z)
            mid, far = (one + two) / 2, np.abs(one - two) / 2
            flare = 0.015 * i
            c = v3(mid[0], mid[1], z) if i > 1 else v3(H[0], 0, z)
            o = hoop(c, v3(1, 0, 0), side, (max(far[1], 0.08) + 0.095 + flare) * g, (far[0] + 0.105 + flare) * g, 8, (far[0] + 0.115 + flare) * g)
            if i == 3:  # borde de piel sin cortar
                o[:, 2] += rng.uniform(-0.055, 0.045, 8)
            grid.append(o)
        p.sheet(grid[::-1], [[tuple(np.array(shade(rng, hide, 0.10)) * f) for _ in range(8)] for f in (0.90, 1.0, 1.03)], closed=True)
    belt = tuple(np.array(HIDE[(seed + 3) % 6]) * 0.62)
    p.sheet([hoop(j(k), front, side, r * g, (r - 0.034) * g, 8, (r - 0.034) * g) for k, r in ((0.125, 0.156), (0.180, 0.146))], [[belt if m % 2 else tuple(np.array(BONE) * 0.75) if seed % 2 == 0 else belt for m in range(8)]] * 2, closed=True)
    if fox:  # la piel de zorro, colgada del cinturón
        a, s = j(0.13) + front * 0.128, side * 0.052
        fall = v3(0.045, 0, -1) if not low else unit(front * 0.8 + v3(0, 0, -0.5))
        p.add([a + s, a - s, a + fall * 0.20 + s * 1.15, a + fall * 0.20 - s * 1.15, a + fall * 0.34 + s * 0.4, a + fall * 0.34 - s * 0.4, a + fall * 0.50], [(1, 0, 2, 3), (3, 2, 4, 5), (5, 4, 6)], [FOX, tuple(np.array(FOX) * 0.85), BONE])
    if beads:
        p.sheet([hoop(j(k) + ahead * o, ahead, turned, r, r * 0.86, 8) for k, r, o in ((0.492, 0.134, 0.004), (0.532, 0.104, 0.002))], [[BONE if m % 2 else srgb(108, 134, 112) for m in range(8)]] * 2, closed=True)
    if cloak:  # manto de piel por la espalda y los hombros
        t = np.radians([78, 112, 146, 180, 214, 248, 282])
        rows = [(0.575, 0.085, 0.080), (0.50, 0.215, 0.135), (0.30, 0.245, 0.175), (0.02, 0.245, 0.195), (-0.30 if not low else -0.08, 0.265, 0.235)]
        grid = [[j(k) + ahead * b * cos(w) + turned * a * sin(w) + v3(0, 0, rng.uniform(-0.03, 0.03) if i == 4 else 0) for w in t] for i, (k, a, b) in enumerate(rows)]
        tones = [[shade(rng, cloak, 0.13) if rng.random() > 0.14 else tuple(np.array(cloak) * 0.62) for _ in t] for _ in rows]
        p.sheet(grid[::-1], tones)
    # Brazos.
    grip = []
    for k, s in enumerate((1, -1)):
        shoulder = j(0.478) + turned * s * 0.170 * g
        x, y, z = hands[k]
        hint = v3(*q.get("elbow", (-0.7, 0.55, -0.5)))
        goal = v3(x, s * y, z)
        elbow, wrist = bend(shoulder, goal, 0.275, 0.245, hint * [1, s, 1])
        d = unit(elbow - shoulder)
        p.tube([shoulder - d * 0.050 - turned * s * 0.022, shoulder + d * 0.015, elbow, wrist], np.array([0.022, 0.054, 0.039, 0.026]) * g, 5, skin, caps=False)
        d = unit(unit(wrist - elbow) + v3(0, 0, -0.10))
        n = unit(np.cross(d, turned)) if abs(d @ turned) < 0.9 else up
        w = np.cross(d, n)
        o = [wrist + w * 0.026 + n * 0.014, wrist - w * 0.026 + n * 0.014, wrist - w * 0.026 - n * 0.014, wrist + w * 0.026 - n * 0.014]
        e = [wrist + d * 0.085 + w * 0.032 + n * 0.012, wrist + d * 0.085 - w * 0.032 + n * 0.012, wrist + d * 0.085 - w * 0.032 - n * 0.012, wrist + d * 0.085 + w * 0.032 - n * 0.012]
        tip = wrist + d * 0.125
        p.add([*o, *e, tip], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 8), (5, 6, 8), (6, 7, 8), (7, 4, 8)], skin)
        grip.append(wrist + d * 0.055)
    # Cuello y cabeza.
    pitch = radians(q["lean"] * 0.35 + 2 - q.get("look", 0)) if not low else radians(q["lean"] * 0.35 - q.get("look", 0) * 0.55)
    u = v3(sin(pitch), 0, cos(pitch))
    f = unit(np.cross(side, u) * cos(twist * 1.6) + side * sin(twist * 1.6) * -1)
    s = np.cross(u, f)
    c = j(0.60) + u * (0.036 + 0.090 * big) + f * 0.020
    head(p, c, u, f, s, skin, hair, rng, big, style, beard, band)
    if prop:
        hold(p, prop, grip, c, u, rng)
    if tall != 1.0 or np.any(np.array(at) != 0):
        grown = Part()
        grown.join(p, at, 0, tall)
        p = grown
    return p


def hold(p, prop, grip, top, up, rng):
    """Lo que lleva en las manos, en la cabeza o a la espalda."""
    left, right = grip
    if prop in ("vara", "lanza"):
        long = 1.55 if prop == "vara" else 2.05
        a = v3(right[0], right[1], 0.0)
        p.tube([a, right, v3(right[0] + 0.02, right[1], long)], [0.016, 0.017, 0.014], 4, WOOD)
        if prop == "lanza":
            t = v3(right[0] + 0.02, right[1], long)
            p.add([t + v3(0.03, 0, 0), t - v3(0.03, 0, 0), t + v3(0, 0, 0.16), t + v3(0, 0.012, 0.02)], [(0, 1, 2), (1, 0, 2), (0, 3, 2)], srgb(116, 100, 84))
    elif prop == "cesto":
        t = top + up * 0.145
        p.join(basket(1), t)
    elif prop == "odre":
        p.blob((left + right) / 2 + v3(0.05, 0, -0.03), (0.15, 0.22, 0.13), 0.12, 3, HIDE[3], 4, 7)
    elif prop == "cuenco":
        t = (left + right) / 2 + v3(0.02, 0, -0.01)
        p.lathe([(0.05, 0), (0.12, 0.05), (0.13, 0.09), (0.11, 0.085), (0.0, 0.05)], t, 8, STONE)
    elif prop == "palo":
        a = (left + right) / 2
        p.tube([a - v3(0.25, 0, -0.10), a + v3(0.55, 0, -0.18)], [0.014, 0.011], 4, BARK)
    elif prop == "pico":
        a = (left + right) / 2
        p.tube([a + v3(-0.10, 0, -0.10), a + v3(0.20, 0, 0.24)], [0.018, 0.020], 4, WOOD)
        t = a + v3(0.19, 0, 0.22)
        p.add([t + v3(0.17, 0, -0.12), t + v3(-0.03, 0.03, 0.06), t + v3(-0.03, -0.03, 0.06), t + v3(-0.09, 0, 0.0)], [(0, 1, 2), (0, 3, 1), (0, 2, 3), (1, 3, 2)], srgb(122, 106, 88))
    elif prop == "ramas":
        a = (left + right) / 2 + v3(0.06, 0, 0.03)
        for _ in range(7):
            d = v3(rng.normal(0, 0.10), 1, rng.normal(0, 0.10)) * rng.uniform(0.42, 0.62)
            o = a + v3(rng.normal(0, 0.05), rng.normal(0, 0.05), rng.normal(0, 0.05))
            p.tube([o - d, o + d], [0.016, 0.012], 3, tuple(np.array(BARK) * rng.uniform(0.8, 1.3)))
    elif prop == "viga":
        a = (left + right) / 2 + v3(0, 0, 0.13)
        p.tube([a - v3(0, 1.4, 0), a + v3(0, 1.4, 0)], [0.11, 0.10], 6, WOOD)
    elif prop == "nino":
        a = (left + right) / 2 + v3(-0.03, 0.02, 0.06)
        p.blob(a, (0.11, 0.17, 0.12), 0.08, 2, HIDE[2], 4, 7)
        p.blob(a + v3(0.0, 0.17, 0.06), (0.075, 0.072, 0.080), 0.02, 3, SKIN[1], 4, 7)
        p.blob(a + v3(-0.01, 0.18, 0.085), (0.078, 0.076, 0.070), 0.05, 4, HAIR[1], 3, 6)
    elif prop == "mano":  # losa y mano de moler, con harina
        p.add([(0.18, -0.17, 0.13), (0.72, -0.15, 0.09), (0.72, 0.15, 0.09), (0.18, 0.17, 0.13), (0.14, -0.21, 0), (0.77, -0.19, 0), (0.77, 0.19, 0), (0.14, 0.21, 0)], [(0, 1, 2, 3), (4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3)], [tuple(np.array(BASALT) * 1.35), BASALT, BASALT, BASALT, BASALT])
        p.add([(0.30, -0.09, 0.128), (0.62, -0.08, 0.105), (0.60, 0.09, 0.106), (0.32, 0.08, 0.127)], [(0, 1, 2, 3)], srgb(214, 200, 168))
        p.blob(((left + right) / 2)[[0, 1, 2]] * [1, 0, 0] + v3(0.02, 0, 0.165), (0.060, 0.115, 0.042), 0.06, 5, tuple(np.array(BASALT) * 1.15), 3, 7)
    elif prop == "gacela":  # a hombros, con las patas cogidas por delante
        q = gazelle("hombros")
        p.join(q, (top - up * 0.20)[[0, 1, 2]] + v3(-0.10, 0, 0.02), 90, 1.0)


# --- Animales ------------------------------------------------------------------------------------
def animal(length, height, wide, deep, tone, belly, neck, face, legs, horns=None, rump=None, tail=0.2, sides=8, seed=0, mane=None):
    """Cuadrúpedo con tronco, cuello, cabeza y patas de dos tramos. `legs` son las cuatro pezuñas; el cuerpo va a `height`."""
    p, rng = Part(), np.random.default_rng(seed)
    l, w, d = length / 2, wide / 2, deep / 2
    rows = [(-1.02, 0.30, 0.34, 0.10), (-0.92, 0.72, 0.78, 0.05), (-0.60, 0.94, 0.92, 0.02), (-0.10, 0.96, 0.90, -0.04), (0.45, 0.96, 1.05, -0.04), (0.82, 0.74, 0.88, 0.06), (1.0, 0.42, 0.55, 0.16)]
    t = np.arange(sides) / sides * 2 * pi
    grid = [[(x * l, a * w * cos(q), height + (dz + b * sin(q)) * d) for q in t] for x, a, b, dz in rows]
    tones = []
    for i, _ in enumerate(rows):
        row = []
        for q in t + pi / sides:
            c = belly if sin(q) < -0.35 else tone
            if rump and i < 1:
                c = rump
            if mane and i > 3 and sin(q) > 0.2:
                c = mane
            row.append(shade(rng, c, 0.06))
        tones.append(row)
    p.sheet(grid, tones, closed=True)
    p.add(grid[0], [tuple(range(sides))], rump or tone)
    p.add(grid[-1], [tuple(reversed(range(sides)))], tone)
    for k, hoof in enumerate(legs):
        s, back = (1 if k % 2 else -1), k > 1
        a = v3((-0.70 if back else 0.70) * l, s * w * 0.62, height - 0.25 * d)
        hoof = np.array(hoof, float)
        one = np.linalg.norm(hoof - a) * 0.53
        mid, end = bend(a, hoof, one, one, v3(-1 if back else 1, 0, 0) if abs((hoof - a)[2]) > abs((hoof - a)[0]) else v3(0, 0, 1))
        r = min(w, d)
        p.tube([a, a * 0.5 + mid * 0.5, mid, end], [r * 0.52, r * 0.36, r * 0.17, r * 0.11], 5, belly if k % 2 else tone, caps=False)
        p.tube([end, end + unit(end - mid) * 0.05 * height], [r * 0.13, r * 0.14], 4, srgb(50, 42, 38))
    a = v3(0.86 * l, 0, height + 0.42 * d)
    c = a + np.array(neck, float)
    p.tube([a - v3(0.10 * l, 0, 0.25 * d), a * 0.4 + c * 0.6, c], [d * 0.66, d * 0.42, d * 0.33], 7, tone, caps=False)
    n = c + np.array(face, float)
    f = unit(n - c)
    p.tube([c - f * 0.08 * length, c + f * 0.10 * np.linalg.norm(n - c), c * 0.35 + n * 0.65, n], [d * 0.24, d * 0.38, d * 0.25, d * 0.17], 6, tone)
    p.tube([n - f * 0.02, n + f * 0.02], [d * 0.18, d * 0.12], 5, srgb(46, 38, 36))
    up = unit(np.cross(f, v3(0, 1, 0)))
    up = up if up[2] > 0 else -up
    for s in (-1, 1):
        e = c + up * d * 0.26 + v3(0, s * d * 0.24, 0) - f * 0.02
        p.add([e, e + v3(0, s * d * 0.36, 0) + up * d * 0.16 - f * d * 0.15, e + f * d * 0.18 + v3(0, s * d * 0.10, 0)], [(0, 1, 2), (2, 1, 0)], tuple(np.array(tone) * 0.85))
        if horns:
            pts = [c + up * d * 0.30 + f * x * d + v3(0, s * y * d, 0) + up * z * d for x, y, z in horns[0]]
            p.tube(pts, np.linspace(horns[1] * d, 0.012 * d, len(pts)), 4, horns[2], caps=False)
    if tail:
        e = v3(-1.0 * l, 0, height + 0.35 * d)
        p.tube([e, e + v3(-0.06 * l, 0, -tail * height)], [0.10 * d, 0.05 * d], 3, srgb(48, 38, 34) if tail < 0.3 else tone)
    return p


SAND, CREAM = srgb(188, 146, 100), srgb(232, 220, 198)
LYRE = [(0.0, 0.10, 0.0), (-0.15, 0.24, 0.75), (-0.45, 0.42, 1.45), (-0.30, 0.34, 2.0)]


def tipped(part, turn, shift=(0, 0, 0)):
    """La misma forma, tumbada o vuelta del revés."""
    p = Part()
    return p.add(np.vstack(part.v) @ np.array(turn, float).T + v3(*shift), part.f, part.c)


def gazelle(way="tendida"):
    """Gacela persa de poco más de un metro. Cazada: tendida en el suelo, colgada de un palo o a hombros."""
    if way == "tendida":
        q = animal(0.82, 0.13, 0.26, 0.30, SAND, CREAM, (0.24, 0.0, 0.04), (0.20, 0, -0.05), [(0.45, -0.10, -0.06), (0.62, 0.08, -0.03), (-0.55, -0.10, -0.04), (-0.38, 0.08, -0.07)], (LYRE, 0.12, srgb(58, 50, 46)), CREAM, 0.0, 7, 3)
        return tipped(q, [[1, 0, 0], [0, 0.12, -0.99], [0, 0.99, 0.12]], (0, 0.10, 0.12))  # de costado
    legs = [(0.20, -0.02, -0.46), (0.23, 0.02, -0.47), (-0.24, -0.02, -0.46), (-0.27, 0.02, -0.47)]
    if way == "hombros":
        legs = [(0.40, -0.03, -0.32), (0.36, 0.03, -0.34), (-0.40, -0.03, -0.32), (-0.36, 0.03, -0.34)]
        return animal(0.80, 0.02, 0.24, 0.27, SAND, CREAM, (0.16, -0.10, 0.02), (0.10, -0.13, -0.12), legs, (LYRE, 0.12, srgb(58, 50, 46)), CREAM, 0.0, 7, 4)
    body = animal(0.82, 0.0, 0.25, 0.29, SAND, CREAM, (0.15, 0.02, 0.26), (0.10, 0.03, 0.20), legs, (LYRE, 0.12, srgb(58, 50, 46)), CREAM, 0.0, 7, 5)
    return tipped(body, np.diag([1, -1, -1]))


def bearers(seed=0):
    """Dos cazadores con una gacela colgada de un palo."""
    p = Part()
    a = figure("alhombro", "falda", seed, beard=True, fox=seed % 2 == 0, prop=None)
    b = figure("alhombro", "tunica", seed + 5, style="mono")
    p.join(a, (0.98, -0.16, 0))
    p.join(b, (-0.98, -0.16, 0))
    p.tube([(-1.35, 0, 1.43), (0, 0, 1.385), (1.38, 0, 1.43)], [0.026, 0.030, 0.024], 5, BARK)
    p.join(gazelle("colgada"), (0, 0, 0.95))
    for x in (-0.25, 0.22):
        p.tube([(x - 0.04, 0, 1.40), (x + 0.03, 0, 1.36)], [0.045, 0.045], 5, HIDE[3])
    return p


def loggers():
    """Dos personas con una viga al hombro."""
    p = Part()
    p.join(figure("alhombro", "falda", 7, style="mono", beads=True), (1.25, -0.17, 0))
    p.join(figure("alhombro", "falda", 2, beard=True), (-1.25, -0.17, 0))
    p.tube([(-2.1, 0, 1.46), (0, 0.02, 1.43), (2.0, 0, 1.45)], [0.105, 0.10, 0.085], 7, WOOD)
    return p


def aurochs():
    """Uro, el toro salvaje, tendido y a medio despiezar."""
    dark = srgb(58, 42, 34)
    horns = [(0.0, 0.25, 0.0), (0.25, 0.85, 0.15), (0.70, 0.95, 0.40), (1.05, 0.62, 0.62)]
    body = animal(2.3, 0.42, 0.80, 0.95, dark, srgb(92, 70, 54), (0.42, 0, -0.10), (0.55, 0, -0.25), [(1.2, -0.3, -0.42), (1.45, 0.2, -0.30), (-1.45, -0.3, -0.40), (-1.2, 0.2, -0.42)], (horns, 0.16, BONE), None, 0.35, 8, 9, srgb(44, 32, 27))
    p = tipped(body, [[1, 0, 0], [0, 0.22, -0.975], [0, 0.975, 0.22]], (0, 0.30, 0.32))
    p.add([(-0.55, -0.30, 0.72), (0.05, -0.36, 0.74), (0.10, 0.02, 0.80), (-0.50, 0.06, 0.78)], [(0, 1, 2, 3)], MEAT)
    return p


def vulture(seed=0):
    """Buitre que planea: alas anchas con las puntas abiertas en dedos."""
    p = Part()
    body, wing, pale = srgb(112, 88, 64), srgb(58, 48, 42), srgb(196, 176, 146)
    p.blob((0, 0, 0), (0.46, 0.15, 0.13), 0.04, 1, body, 4, 6)
    p.tube([(0.36, 0, 0.0), (0.52, 0, -0.02), (0.60, 0, -0.05)], [0.08, 0.05, 0.02], 5, pale)
    for s in (-1, 1):
        q = [(0.24, 0.06, 0.03), (-0.26, 0.06, 0.02), (0.30, 0.62, 0.12), (-0.30, 0.60, 0.09), (0.20, 1.04, 0.14), (-0.22, 1.00, 0.12)]
        q = [(x, s * y, z) for x, y, z in q]
        f = [(0, 2, 3, 1), (2, 4, 5, 3)]
        p.add(q, f if s > 0 else [t[::-1] for t in f], [tuple(np.array(body) * 0.9), wing])
        for k in range(5):  # plumas de la punta
            x0 = 0.20 - 0.084 * k
            a = [(x0, 1.03 - 0.008 * k, 0.14), (x0 - 0.075, 1.02 - 0.008 * k, 0.135), (x0 - 0.02 - 0.05 * k, 1.36 - 0.03 * k, 0.17)]
            p.add([(x, s * y, z) for x, y, z in a], [(0, 2, 1) if s > 0 else (0, 1, 2)], tuple(np.array(wing) * 0.8))
    p.add([(-0.40, 0.05, 0), (-0.40, -0.05, 0), (-0.66, -0.15, 0), (-0.70, 0, 0), (-0.66, 0.15, 0)], [(0, 1, 2, 3, 4)], wing)
    return p


def crane():
    """Grulla en vuelo: cuello y patas estirados."""
    p = Part()
    grey, dark = srgb(168, 170, 172), srgb(64, 64, 68)
    p.blob((0, 0, 0), (0.34, 0.11, 0.11), 0.03, 1, grey, 4, 6)
    p.tube([(0.26, 0, 0.02), (0.55, 0, 0.05), (0.78, 0, 0.05)], [0.055, 0.032, 0.030], 5, dark)
    p.tube([(0.78, 0, 0.05), (0.93, 0, 0.04)], [0.030, 0.006], 4, srgb(180, 160, 130))
    p.tube([(-0.28, 0, 0), (-0.95, 0, -0.03)], [0.030, 0.012], 4, dark)
    for s in (-1, 1):
        q = [(0.16, s * 0.05, 0.03), (-0.16, s * 0.05, 0.02), (0.20, s * 0.52, 0.10), (-0.16, s * 0.50, 0.08), (0.02, s * 1.06, 0.08), (-0.14, s * 0.96, 0.06)]
        f = [(0, 2, 3, 1), (2, 4, 5, 3)]
        p.add(q, f if s > 0 else [t[::-1] for t in f], [grey, dark])
    return p


# --- Plantas -------------------------------------------------------------------------------------
def crown(p, blobs, tones, rng, count, leaf=(0.34, 0.62)):
    """Copa: bultos oscuros por dentro y, por fuera, ramilletes de hojas que miran a todos lados."""
    for c, r in blobs:
        p.blob(c, np.array(r) * 0.80, 0.16, int(rng.integers(1e6)), tuple(np.array(tones[0]) * 0.42), 3, 6)
    share = np.array([r[0] * r[1] for _, r in blobs])
    for _ in range(count):
        c, r = blobs[rng.choice(len(blobs), p=share / share.sum())]
        d = unit(rng.normal(0, 1, 3) + v3(0, 0, 0.35))
        q = np.array(c) + d * r * rng.uniform(0.70, 0.98)
        n = unit(d + rng.normal(0, 0.45, 3))
        a = unit(np.cross(n, rng.normal(0, 1, 3)))
        b = np.cross(n, a)
        s = rng.uniform(*leaf)
        high = np.clip(0.55 + 0.45 * d[2] + 0.12 * rng.normal(), 0.32, 1.15)
        tone = np.clip(np.array(tones[int(rng.integers(len(tones)))]) * high, 0, 1)
        p.add([q + a * s, q + b * s * 0.62 + n * 0.10 * s, q - a * s, q - b * s * 0.62 - n * 0.06 * s, q + n * s * 0.34], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], [tuple(tone * k) for k in (1.0, 1.10, 0.92, 0.84)])


def pistachio(seed=0, size=1.0):
    """Pistacho silvestre: tronco corto y torcido y copa ancha y cerrada, con algo de rojo del otoño. Unos 5 m."""
    rng, p = np.random.default_rng(300 + seed), Part()
    s, bark = size, srgb(106, 92, 78)
    fork = v3(rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), 1.35) * s
    p.tube([(0, 0, -0.35), (0.04, 0.0, 0.25 * s), fork * [0.6, 0.6, 0.62], fork], np.array([0.42, 0.29, 0.23, 0.22]) * s, 7, bark, caps=False)
    blobs, n = [], 4 + seed % 2
    for k in range(n):
        a = 2 * pi * k / n + rng.normal(0, 0.25)
        tip = fork + v3(cos(a) * 1.35, sin(a) * 1.35, rng.uniform(0.75, 1.15)) * s
        p.tube([fork - v3(0, 0, 0.1), fork * 0.45 + tip * 0.55 + v3(0, 0, 0.18) * s, tip], np.array([0.15, 0.10, 0.05]) * s, 5, bark, caps=False)
        blobs.append((tip + v3(0, 0, 0.25) * s, v3(1.15, 1.15, 0.85) * s * rng.uniform(0.85, 1.12)))
    blobs.append((fork + v3(0, 0, 2.0) * s, v3(1.45, 1.45, 0.95) * s))
    crown(p, blobs, [srgb(86, 98, 54), srgb(104, 110, 60), srgb(122, 116, 62), srgb(74, 86, 50), srgb(150, 104, 56) if seed % 3 == 0 else srgb(96, 104, 56)], rng, 112, (0.27 * s, 0.50 * s))
    return p


def almond(seed=0, size=1.0):
    """Almendro silvestre: varios pies finos y copa rala, ya medio amarilla. Unos 2,5 m."""
    rng, p = np.random.default_rng(340 + seed), Part()
    s, blobs = size, []
    for k in range(5):
        a = 2 * pi * k / 5 + rng.normal(0, 0.3)
        tip = v3(cos(a) * 0.62, sin(a) * 0.62, rng.uniform(1.3, 1.9)) * s
        p.tube([(cos(a) * 0.07, sin(a) * 0.07, -0.2), tip * [0.45, 0.45, 0.5], tip], np.array([0.065, 0.045, 0.02]) * s, 4, srgb(96, 78, 66), caps=False)
        blobs.append((tip + v3(0, 0, 0.12) * s, v3(0.52, 0.52, 0.48) * s * rng.uniform(0.85, 1.15)))
    crown(p, blobs, [srgb(140, 132, 70), srgb(166, 146, 76), srgb(118, 118, 66), srgb(176, 140, 70)], rng, 62, (0.14 * s, 0.25 * s))
    return p


def cushion(seed=0):
    """Mata baja y redonda de la estepa, gris verdosa, con tallos secos."""
    rng, p = np.random.default_rng(380 + seed), Part()
    p.blob((0, 0, 0.13), (0.30, 0.30, 0.19), 0.2, seed, srgb(92, 88, 62), 3, 6)
    for _ in range(16):
        a, r, h = rng.uniform(0, 2 * pi), rng.uniform(0.10, 0.32), rng.uniform(0.18, 0.42)
        o, w = v3(cos(a) * r, sin(a) * r, 0.10), v3(-sin(a), cos(a), 0) * 0.050
        tone = np.array(srgb(*[(138, 132, 92), (156, 140, 96), (112, 112, 78)][int(rng.integers(3))])) * rng.uniform(0.75, 1.15)
        p.add([o - w, o + w, o * [1.45, 1.45, 1] + v3(0, 0, h)], [(0, 1, 2)], tuple(tone))
    return p


def tuft(seed=0, height=0.42, blades=15, tones=((206, 180, 118), (188, 158, 98), (170, 146, 94), (216, 196, 140))):
    """Mata de hierba seca, con espigas de cereal silvestre."""
    rng, p = np.random.default_rng(400 + seed), Part()
    for k in range(blades):
        a, h = rng.uniform(0, 2 * pi), height * rng.uniform(0.55, 1.1)
        d, w = v3(cos(a), sin(a), 0), v3(-sin(a), cos(a), 0) * 0.016
        foot, far = d * rng.uniform(0, 0.13), rng.uniform(0.10, 0.34) * h / 0.4
        tone = np.array(srgb(*tones[int(rng.integers(len(tones)))])) * rng.uniform(0.75, 1.1)
        tip = foot + d * far + v3(0, 0, h)
        p.add([foot - w, foot + w, tip], [(0, 1, 2)], tuple(tone))
        if k % 4 == 0:  # espiga
            p.add([tip - w * 1.4 - v3(0, 0, 0.09), tip + w * 1.4 - v3(0, 0, 0.09), tip + d * 0.05 + v3(0, 0, 0.05)], [(0, 1, 2)], tuple(np.clip(tone * 1.15, 0, 1)))
    return p


def boulder(seed=0):
    """Piedra suelta de caliza, medio enterrada."""
    rng, p = np.random.default_rng(440 + seed), Part()
    p.blob((0, 0, 0.12), (0.52 * rng.uniform(0.8, 1.2), 0.40 * rng.uniform(0.8, 1.2), 0.30), 0.24, seed, (1, 1, 1), 4, 8)
    q = Part()
    q.add(np.vstack(p.v), p.f, [tuple(np.array([0.98, 0.95, 0.90]) * rng.uniform(0.86, 1.02)) for _ in p.f])
    return q


# --- Enseres ---------------------------------------------------------------------------------------
def hearth(seed=0):
    """Hogar: corro de piedras tiznadas, ceniza y leña cruzada."""
    rng, p = np.random.default_rng(460 + seed), Part()
    p.lathe([(0.60, 0.0), (0.42, 0.055), (0.0, 0.085)], (0, 0, 0), 11, ASH)
    for k in range(11):
        a, r = 2 * pi * k / 11 + rng.normal(0, 0.08), rng.uniform(0.58, 0.70)
        p.blob((cos(a) * r, sin(a) * r, 0.05), (rng.uniform(0.12, 0.18), rng.uniform(0.11, 0.17), rng.uniform(0.09, 0.14)), 0.2, k, tuple(np.array(STONE) * rng.uniform(0.38, 0.85)), 3, 6)
    for k in range(6):
        a = 2 * pi * k / 6 + rng.normal(0, 0.2)
        p.tube([(cos(a) * 0.48, sin(a) * 0.48, 0.06), (-cos(a) * 0.07, -sin(a) * 0.07, 0.30)], [0.045, 0.035], 5, [COAL, tuple(np.array(BARK) * 0.7)][k % 2])
    return p


def roast():
    """Asador: dos horquillas, una vara y carne."""
    p = Part()
    for s in (-1, 1):
        p.tube([(0, s * 0.78, -0.1), (0, s * 0.76, 0.74)], [0.028, 0.022], 5, BARK)
        p.tube([(0, s * 0.76, 0.70), (0.07, s * 0.76, 0.86)], [0.018, 0.012], 4, BARK)
        p.tube([(0, s * 0.76, 0.70), (-0.07, s * 0.76, 0.86)], [0.018, 0.012], 4, BARK)
    p.tube([(0, -1.0, 0.76), (0, 1.0, 0.75)], 0.017, 5, WOOD)
    for y, r in ((-0.30, 0.11), (0.02, 0.14), (0.32, 0.10)):
        p.blob((0, y, 0.75), (r * 0.85, r * 1.45, r), 0.14, int(y * 10 + 9), MEAT, 4, 7)
    return p


def pot():
    """Tina de caliza con gachas y una piedra caliente dentro."""
    p = Part()
    p.lathe([(0.26, 0), (0.34, 0.16), (0.35, 0.38), (0.30, 0.385), (0.27, 0.28)], (0, 0, 0), 10, STONE)
    p.lathe([(0.275, 0.285), (0.0, 0.295)], (0, 0, 0), 10, srgb(176, 150, 106))
    p.blob((0.08, 0.05, 0.30), 0.07, 0.15, 2, BASALT, 3, 6)
    return p


def basket(seed=0, full=True):
    """Cesto de tiras: dos tonos que se alternan."""
    p = Part()
    r = 0.20 + 0.05 * (seed % 3)
    rows = [(r * 0.72, 0), (r * 0.94, r * 0.36), (r * 1.03, r * 0.76), (r * 1.04, r * 1.15), (r * 0.94, r * 1.17)]
    t = np.arange(10) / 10 * 2 * pi
    p.sheet([[(a * cos(q), a * sin(q), z) for q in t] for a, z in rows], [[tuple(np.array(REED) * (0.74 if (i + j) % 2 else 1.06)) for j in range(10)] for i in range(5)], closed=True)
    p.lathe([(r * 0.95, r * 1.0), (r * 0.5, r * 1.12), (0, r * 1.2)] if full else [(r * 0.95, r * 0.45), (0, r * 0.4)], (0, 0, 0), 9, [srgb(214, 186, 122), srgb(150, 118, 74), srgb(120, 96, 66)][seed % 3])
    return p


def cobble(seed=0):
    """Canto suelto de un metro por lado: cada copia lo estira a su medida. Lleva la imagen de la caliza."""
    v, f = W.block(np.random.default_rng(700 + seed), 1.0, 1.0, 1.0)
    return Part().add(v, f, (1.0, 0.985, 0.96))


def stick():
    """Palo de un metro, tendido hacia +x: puntas de viga, dinteles y leña."""
    p = Part()
    t = np.linspace(0, 1, 3)
    return p.tube([(x, 0.006 * sin(5 * x), 0.004 * cos(7 * x)) for x in t], [0.052, 0.050, 0.046], 5, tuple(np.array(BARK) * 0.98), True)


def ladder(high=3.0, run=0.75, wide=0.38, first=0.30):
    """Escalera de mano apoyada hacia +x: dos varas y travesaños atados."""
    p = Part()
    for k in (-1, 1):
        p.tube([(0, k * wide * 0.55, 0), (run / 2 + 0.01 * k, k * wide / 2, high / 2), (run, k * wide * 0.46, high)], [0.042, 0.036, 0.030], 5, tuple(np.array(POLE) * (0.96 + 0.05 * k)))
    for z in np.arange(first, high - 0.08, 0.33):
        x = run * z / high
        p.tube([(x, -wide * 0.60, z), (x, wide * 0.60, z + 0.012 * sin(9 * z))], 0.022, 4, tuple(np.array(BARK) * 1.1))
    return p


def arbour(seed=0, size=(2.6, 2.2)):
    """Sombrajo: horcones, un par de varas y ramas secas echadas por encima."""
    rng, p, top = np.random.default_rng(880 + seed), Part(), 1.95
    for a in (-1, 1):
        for b in (-1, 1):
            x, y = a * size[0] / 2 + rng.normal(0, 0.08), b * size[1] / 2 + rng.normal(0, 0.08)
            p.tube([(x, y, -0.35), (x + rng.normal(0, 0.03), y, 0.9), (x + rng.normal(0, 0.05), y, top + 0.10)], [0.062, 0.054, 0.046], 5, tuple(np.array(BARK) * rng.uniform(0.85, 1.1)))
        x = a * size[0] / 2
        p.tube([(x, -size[1] * 0.62, top), (x, size[1] * 0.62, top + rng.uniform(-0.06, 0.06))], [0.052, 0.044], 5, BARK)
    for k in np.arange(-0.62, 0.62, 0.155):
        y = k * size[1]
        p.tube([(-size[0] * rng.uniform(0.56, 0.70), y, top + 0.08), (size[0] * rng.uniform(0.56, 0.70), y + rng.uniform(-0.1, 0.1), top + 0.08 + rng.uniform(0, 0.05))], 0.028, 4, tuple(np.array(BARK) * rng.uniform(0.7, 1.1)))
    for _ in range(58):
        x, y = rng.uniform(-0.62, 0.62) * size[0], rng.uniform(-0.60, 0.60) * size[1]
        a, w, long = pi / 2 * rng.integers(0, 2) + rng.normal(0, 0.35), rng.uniform(0.05, 0.11), rng.uniform(0.26, 0.52)
        u, v, z = np.array([cos(a), sin(a)]) * long, np.array([-sin(a), cos(a)]) * w, top + 0.12 + rng.uniform(0, 0.10)
        q = [(x - u[0], y - u[1], z - rng.uniform(0, 0.10)), (x - v[0], y - v[1], z), (x + u[0], y + u[1], z - rng.uniform(0, 0.10)), (x + v[0], y + v[1], z), (x, y, z + 0.05)]
        p.add(q, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], tuple(np.array(srgb(166, 138, 96)) * rng.uniform(0.5, 1.15)))
    return p


def mud_pit():
    """Donde se amasa el barro del muro: charco pisado, montón de tierra y paja al lado."""
    rng, p = np.random.default_rng(61), Part()
    t = np.arange(14) / 14 * 2 * pi
    r = 0.95 + 0.10 * np.sin(2 * t) + rng.normal(0, 0.05, 14)
    rows = [[(cos(a) * q * k, sin(a) * q * k * 0.8, z + rng.normal(0, 0.012)) for a, q in zip(t, r)] for k, z in ((1.14, -0.02), (1.0, 0.07), (0.86, 0.035), (0.45, 0.02))]
    wet = [srgb(134, 104, 74), srgb(112, 82, 56), srgb(84, 60, 40), srgb(92, 66, 44)]
    p.sheet(rows, [[tuple(np.array(wet[i]) * rng.uniform(0.9, 1.1)) for _ in t] for i in range(4)], closed=True)
    p.add([*rows[3], (0, 0, 0.03)], [(k, (k + 1) % 14, 14) for k in range(14)], wet[3])
    p.blob((1.35, 0.45, 0.10), (0.46, 0.38, 0.26), 0.2, 4, srgb(150, 118, 84), 4, 8)
    p.blob((1.25, -0.42, 0.06), (0.34, 0.28, 0.16), 0.3, 9, srgb(190, 162, 104), 4, 7)
    p.join(basket(1, False), (-1.25, 0.35, 0))
    return p


def stone_pile():
    """Piedras de muro amontonadas, a mano de quien lo levanta."""
    rng, p = np.random.default_rng(62), Part()
    for k in range(17):
        ring = 0 if k < 9 else 1 if k < 14 else 2
        a, r = 2 * pi * k / (9, 5, 3)[ring] + rng.normal(0, 0.2), (0.72, 0.38, 0.12)[ring] * rng.uniform(0.85, 1.1)
        size = np.array([rng.uniform(0.17, 0.26), rng.uniform(0.12, 0.18), rng.uniform(0.09, 0.13)])
        p.box((cos(a) * r, sin(a) * r * 0.8, 0.18 * ring - 0.02), size * 2, rng.uniform(0, 360), rng.uniform(0.80, 0.95, 2), tuple(np.array(STONE) * [1.0, 0.93, 0.82] * rng.uniform(0.55, 0.85)))
    return p


def kitchen():
    """Lo que hay junto a un fuego: cestos, cuencos de piedra, un odre y leña."""
    p, rng = Part(), np.random.default_rng(5)
    p.join(basket(0), (0, 0, 0))
    p.join(basket(1), (0.50, 0.22, 0))
    p.join(basket(5, False), (0.12, 0.58, 0))
    p.lathe([(0.07, 0), (0.13, 0.05), (0.14, 0.10), (0.12, 0.095), (0, 0.05)], (0.62, -0.26, 0), 9, STONE)
    p.blob((-0.45, 0.35, 0.13), (0.20, 0.28, 0.14), 0.12, 3, HIDE[3], 4, 7)
    for k in range(7):
        p.tube([(-0.95 + rng.normal(0, 0.04), -0.55, 0.05 + 0.07 * (k // 4)), (-0.95 + 0.09 * (k % 4), 0.45 + rng.normal(0, 0.08), 0.05 + 0.08 * (k // 4))], [0.042, 0.034], 5, tuple(np.array(BARK) * rng.uniform(0.75, 1.2)))
    return p


def quern():
    """Losa de moler sin nadie, con su mano encima, y un montón de grano sobre una piel."""
    p = Part()
    p.add([(-0.27, -0.17, 0.12), (0.27, -0.15, 0.09), (0.27, 0.15, 0.09), (-0.27, 0.17, 0.12), (-0.32, -0.21, 0), (0.32, -0.19, 0), (0.32, 0.19, 0), (-0.32, 0.21, 0)], [(0, 1, 2, 3), (4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3)], [tuple(np.array(BASALT) * 1.3), BASALT, BASALT, BASALT, BASALT])
    p.blob((0.05, 0.02, 0.15), (0.06, 0.115, 0.042), 0.06, 5, tuple(np.array(BASALT) * 1.1), 3, 7)
    q = [(0.55 + 0.42 * cos(a) * (1 + 0.15 * sin(3 * a)), 0.45 + 0.36 * sin(a), 0.012) for a in np.arange(9) / 9 * 2 * pi]
    p.add(q, [tuple(range(9))], HIDE[1])
    p.lathe([(0.26, 0.01), (0.14, 0.10), (0, 0.15)], (0.55, 0.45, 0), 9, srgb(206, 174, 110))
    return p


def rack():
    """Piel puesta a secar en un bastidor de ramas."""
    p = Part()
    for y in (-0.75, 0.75):
        p.tube([(-0.05, y, -0.1), (0.05, y * 0.96, 1.75)], [0.032, 0.024], 5, BARK)
    for z in (0.32, 1.62):
        p.tube([(0.0, -0.95, z), (0.03, 0.95, z + 0.03)], [0.024, 0.020], 5, WOOD)
    q = [(0.03, y, z) for y, z in ((-0.50, 0.46), (-0.20, 0.40), (0.0, 0.50), (0.22, 0.40), (0.52, 0.48), (0.44, 0.85), (0.60, 1.40), (0.30, 1.50), (0.0, 1.46), (-0.30, 1.52), (-0.60, 1.42), (-0.45, 0.88))]
    p.add([*q, (0.10, 0, 0.95)], [(i, (i + 1) % 12, 12) for i in range(12)], [tuple(np.array(HIDE[4]) * k) for k in (0.95, 1, 1.04, 0.98, 0.93, 1.02, 1.05, 1, 0.96, 1.02, 0.98, 1.03)])
    for a in (0, 4, 6, 10):
        y, z = q[a][1], q[a][2]
        p.tube([(0.03, y, z), (0.03, 0.78 * np.sign(y), z + 0.10 * np.sign(z - 0.9))], 0.007, 3, HIDE[2])
    return p


def sheaves():
    """Gavillas de cereal silvestre apoyadas unas en otras."""
    rng, p = np.random.default_rng(8), Part()
    for k in range(4):
        a = 2 * pi * k / 4 + 0.4
        foot, top = v3(cos(a) * 0.36, sin(a) * 0.36, 0), v3(cos(a) * 0.06, sin(a) * 0.06, 0.72)
        p.tube([foot, foot * 0.45 + top * 0.55, top, top + (top - foot) * 0.30], [0.17, 0.09, 0.13, 0.05], 7, tuple(np.array(srgb(196, 172, 122)) * rng.uniform(0.85, 1.08)))
        p.tube([foot * 0.47 + top * 0.53, foot * 0.41 + top * 0.59], 0.098, 7, HIDE[3], caps=False)
    return p


def skulls():
    """Tres cráneos tallados que cuelgan de un poste, simplificados."""
    p = Part()
    p.tube([(0, 0, -0.3), (0.03, 0.02, 2.5)], [0.075, 0.060], 6, WOOD)
    p.tube([(0.02, -0.62, 2.30), (0.02, 0.62, 2.34)], [0.040, 0.036], 5, BARK)
    for y, drop in ((-0.48, 0.42), (0.02, 0.62), (0.47, 0.36)):
        z = 2.30 - drop
        p.tube([(0.03, y, 2.32), (0.03, y, z + 0.12)], 0.008, 3, HIDE[2])
        p.blob((0.03, y, z), (0.105, 0.080, 0.095), 0.03, 1, BONE, 5, 8)
        p.blob((0.075, y, z - 0.085), (0.055, 0.052, 0.055), 0.03, 2, tuple(np.array(BONE) * 0.92), 3, 6)
        for s in (-1, 1):
            p.blob((0.118, y + s * 0.034, z - 0.035), (0.012, 0.019, 0.018), 0, 3, COAL, 3, 5)
        p.sheet([[(0.03 + 0.107 * cos(t) * k, y + w, z + 0.097 * sin(t) * k) for t in np.linspace(-0.2, 2.9, 7)] for w, k in ((-0.007, 1.0), (0.007, 1.0))], srgb(150, 70, 48))
    return p


def frond_bundle():
    """Haz de ramas y cañas para los techos."""
    rng, p = np.random.default_rng(11), Part()
    for _ in range(13):
        a = v3(rng.normal(0, 0.08), -1.1 + rng.normal(0, 0.12), 0.12 + abs(rng.normal(0, 0.07)))
        p.tube([a, a + v3(rng.normal(0, 0.10), 2.3 + rng.normal(0, 0.2), rng.normal(0, 0.05))], [0.028, 0.015], 4, tuple(np.array([BARK, WOOD, REED][int(rng.integers(3))]) * rng.uniform(0.8, 1.15)))
    return p


# --- Alta --------------------------------------------------------------------------------------------
STILL = {"HOVER": "0.004", "PACE": "0.55"}  # quien está quieto se mece apenas


def folk(pose, looks, motion=None, probe=2.1, name=None, **same):
    """Da de alta la misma postura con varias personas distintas. Devuelve sus nombres."""
    names = []
    for k, look in enumerate(looks):
        kind = f"{name or 'gente-' + pose}-{'abcdefgh'[k]}"
        life.add(kind, lambda look=look: figure(pose, **{**same, **look}), probe, motion or STILL)
        names.append(kind)
    return names


MEN = [dict(wear="falda", seed=0, beard=True, fox=True), dict(wear="tunica", seed=1, style="mono", beads=True), dict(wear="falda", seed=2, beard=True, cloak=FUR), dict(wear="falda", seed=7, style="corto", beads=True, band=BONE)]
WOMEN = [dict(wear="tunica", seed=4, style="trenza", beads=True, girth=0.94), dict(wear="vestido", seed=8, style="largo", girth=0.95), dict(wear="tunica", seed=6, style="mono", girth=0.93, cloak=HIDE[4]), dict(wear="vestido", seed=10, style="trenza", girth=0.96, band=HIDE[1])]
KIDS = [dict(wear="tunica", seed=13, tall=0.62, big=1.28, girth=0.95), dict(wear="tunica", seed=16, tall=0.74, big=1.18, girth=0.92, style="trenza")]
OLD = dict(wear="vestido", seed=9, hair=HAIR[3], style="largo", cloak=FUR, prop="vara", beard=True)

STAND = folk("pie", [MEN[2], WOMEN[1], MEN[1], WOMEN[2]])
TALK = folk("habla", [MEN[0], WOMEN[0], WOMEN[3], MEN[3]])
ARMS = folk("brazos", [MEN[3]]) + folk("cadera", [WOMEN[0]])
POINT = folk("senala", [MEN[0], WOMEN[2]])
ELDER = folk("vara", [OLD], name="gente-anciano")
CHILDREN = folk("pie", KIDS, name="gente-nino", probe=1.5) + folk("senala", [KIDS[0]], name="gente-ninb", probe=1.5)
MOTHER = folk("hijo", [{**WOMEN[0], "prop": "nino"}])
WAIT = STAND + ARMS + POINT
SEAT = folk("sentado", [MEN[0], WOMEN[1], MEN[2], WOMEN[0]], probe=1.4) + folk("sentadb", [WOMEN[3], MEN[3]], probe=1.4)
EDGE = folk("borde", [MEN[1], WOMEN[2], KIDS[1], MEN[0]], probe=1.4)
TEND = folk("cuclillas", [{**WOMEN[1], "prop": "palo"}], probe=1.5)
GRIND = folk("muele", [{**WOMEN[0], "prop": "mano"}, {**MEN[1], "prop": "mano"}], {"WORK": "", "WAIST": "0.45"}, 1.4)
CARVE = folk("talla", [{**MEN[3], "prop": "pico"}, {**MEN[1], "prop": "pico"}], {"WORK": "", "WAIST": "0.45"}, 1.6)
DANCE = folk("baila", [MEN[0], WOMEN[0]], {"HOVER": "0.05", "PACE": "4.6"}, 1.9) + folk("bailb", [WOMEN[3], MEN[1]], {"HOVER": "0.05", "PACE": "4.6"}, 1.9)
PULL = folk("tira", [MEN[0], MEN[3], {**WOMEN[0], "girth": 1.0}], {"WORK": "", "WAIST": "0.75"}, 1.9)
PUSH = folk("empuja", [MEN[2]], {"WORK": "", "WAIST": "0.8"}, 1.9)
LIFT = folk("alza", [MEN[0], MEN[3]], probe=2.6)
BRING = folk("acarrea", [{**WOMEN[1], "prop": "odre"}, {**WOMEN[3], "prop": "cuenco"}, {**MEN[1], "prop": "ramas"}])
GUARD = folk("vara", [{**MEN[0], "prop": "lanza"}, {**MEN[2], "prop": "lanza"}], name="gente-lanza")
# Los que andan por los caminos: la página les mueve las piernas.
WALK = folk("anda", [MEN[0], WOMEN[1], MEN[2]], {"WALK": ""}, name="man-anda") + folk("carga", [{**WOMEN[3], "prop": "cesto"}], {"WALK": ""}, 2.5, "woman-carga") + folk("vara", [{**MEN[3], "prop": "lanza"}], {"WALK": ""}, 2.3, "man-lanza")
SHOULDER = folk("alhombro", [{**MEN[3], "prop": "gacela", "beads": False}], {"WALK": ""}, 2.3, "man-gacela")
PAIR = [life.add("man-palo-a", lambda: bearers(0), 2.1, {"WALK": ""})]

life.add("man-viga", loggers, 2.2, {"WALK": ""})

for k, kind in enumerate(("a", "b", "c", "d")):
    life.add(f"tree-pistacho-{kind}", lambda k=k: pistachio(k, 0.92 + 0.10 * k), 6.6)
    life.add(f"tree-almendro-{kind}", lambda k=k: almond(k, 0.95 + 0.08 * k), 3.4)
    life.add(f"grass-seca-{kind}", lambda k=k: tuft(k, 0.34 + 0.07 * k, 11), 0.9)
    life.add(f"piedra-{kind}", lambda k=k: boulder(k), 0.9, {})
for k, kind in enumerate(("a", "b")):
    life.add(f"canto-{kind}", lambda k=k: cobble(k), 1.0, {})
    life.add(f"sombrajo-{kind}", lambda k=k: arbour(k), 2.4, {})
    life.add(f"shrub-mata-{kind}", lambda k=k: cushion(k), 0.8)
    life.add(f"hogar-{kind}", lambda k=k: hearth(k), 1.2, {})
for name, build, probe in (("palo", stick, 0.25), ("escala", ladder, 1.8), ("escalerilla", lambda: ladder(1.3, 0.18, 0.36, 0.24), 1.2), ("asador", roast, 1.3), ("tina", pot, 0.8), ("cocina", kitchen, 0.9), ("losa", quern, 0.7), ("amasadero", mud_pit, 1.7), ("pila", stone_pile, 0.9), ("bastidor", rack, 2.1), ("gavillas", sheaves, 1.3), ("craneos", skulls, 2.8), ("ramas", frond_bundle, 0.8),
                           ("cesto-a", lambda: basket(0), 0.8), ("cesto-b", lambda: basket(4), 0.8), ("gacela-tendida", lambda: gazelle("tendida"), 0.9), ("uro", aurochs, 1.8)):
    life.add(name, build, probe, {})
life.add("vulture", vulture, None, {"FLAP": "", "PACE": "0.35"})
life.add("crane-bird", crane, None, {"FLAP": "", "PACE": "0.55"})
