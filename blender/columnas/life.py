"""Plantas y animales de Rhynie, y lo que hay suelto por el suelo. Todo mira hacia +X y nace en el origen.

De cada planta hay tres calidades: `cerca`, para las matas que se miran a medio metro; `mata`, para andar entre
ellas, y `lejos`, con tallos de cinta. Las medidas y los ángulos están publicados; los colores son nuestros.
"""

from math import cos, pi, radians, sin, tau

import numpy as np

from comun import life
from comun.shapes import Part, srgb

UP = np.array([0.0, 0.0, 1.0])


def vec(*a):
    return np.array(a, float)


def unit(v):
    return v / (np.linalg.norm(v) or 1)


def tone(rng, c, spread=0.14, hue=0.05):
    return tuple(np.clip(np.array(c) * rng.uniform(1 - spread, 1 + spread) * (1 + rng.normal(0, hue, 3)), 0.003, 1.2))


def fade(a, b, t):
    return tuple(np.array(a) * (1 - t) + np.array(b) * t)


# --- Tallos que se parten en dos ------------------------------------------------------------------
def grow(rng, start, way, length, levels, angle, bend=0.25, short=0.8, droop=0.0, points=4, uneven=0.25):
    """Tallo que se bifurca `levels` veces. Devuelve tramos (puntos, nivel) y las puntas (sitio, dirección)."""
    parts, tips = [], []

    def go(p, d, size, level):
        path = [p]
        side = unit(np.cross(d, rng.normal(size=3)))
        n = points if level == 0 else max(2, points - 2)
        for k in range(1, n):
            d = unit(d + UP * bend / n + side * rng.normal(0, 0.10) - UP * droop / n * level)
            p = p + d * size / (n - 1)
            path.append(p)
        parts.append((np.array(path), level))
        if level >= levels:
            tips.append((p, d))
            return
        half = radians(rng.uniform(*angle)) / 2
        a = rng.uniform(0, pi)
        ref = unit(np.cross(d, UP if abs(d[2]) < 0.9 else vec(1, 0, 0)))
        out = ref * cos(a) + np.cross(d, ref) * sin(a)
        for s in (-1, 1):
            if level and rng.random() < 0.10:
                continue
            go(p, unit(d * cos(half) + out * s * sin(half)), size * short * rng.uniform(1 - uneven, 1 + uneven), level + 1)

    go(np.array(start, float), unit(np.array(way, float)), length, 0)
    return parts, tips


def pod(part, at, way, long, wide, color, sides=5, rows=3, tip=None):
    """Cápsula de esporas: un huso en la punta de un tallo."""
    d = unit(way)
    a = unit(np.cross(d, UP if abs(d[2]) < 0.9 else vec(1, 0, 0)))
    b = np.cross(d, a)
    rings = []
    for i in range(rows + 1):
        u = i / rows
        r = wide / 2 * max(0.10, sin(pi * (0.10 + 0.84 * u)) ** 0.75)
        t = np.arange(sides) / sides * tau + 0.6 * i
        rings.append(at + d * long * u + r * (np.outer(np.cos(t), a) + np.outer(np.sin(t), b)))
    part.sheet(rings, [[fade(color, tip or color, i / max(rows - 1, 1))] * sides for i in range(rows)], closed=True)
    return part.add(rings[-1], [tuple(range(sides))], tip or color)


def ribbon(part, path, wide, color, turn, narrow=0.7):
    """Tallo de lejos: una cinta."""
    side = vec(cos(turn), sin(turn), 0) / 2
    n = len(path)
    w = np.linspace(wide, wide * narrow, n)
    v = np.vstack([path - side * w[:, None], path + side * w[:, None]])
    return part.add(v, [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)], color)


def spot(part, at, long, wide, color, turn):
    """Cápsula de lejos: un rombo."""
    side = vec(cos(turn), sin(turn), 0) * wide / 2
    return part.add([at - UP * long * 0.15, at + side + UP * long * 0.4, at + UP * long, at - side + UP * long * 0.4], [(0, 1, 2, 3)], color)


SPECIES = {
    # alto, grueso del tallo, horquilla en grados, veces que se parte, primer tramo, cápsula (largo, ancho), colores
    "rhynia": dict(tall=0.19, thick=0.0030, angle=(17, 35), levels=2, first=0.50, pod=(0.0050, 0.0030), pods=0.6,
                   low=srgb(92, 92, 44), top=srgb(150, 158, 78), cap=srgb(168, 112, 52), lean=0.24, bend=0.30),
    "aglao": dict(tall=0.155, thick=0.0060, angle=(60, 90), levels=2, first=0.44, pod=(0.0120, 0.0042), pods=0.55,
                  low=srgb(90, 98, 50), top=srgb(146, 158, 86), cap=srgb(186, 160, 84), lean=0.46, bend=0.85),
    "horneo": dict(tall=0.185, thick=0.0024, angle=(24, 48), levels=2, first=0.55, pod=(0.0085, 0.0032), pods=0.75,
                   low=srgb(104, 98, 50), top=srgb(170, 166, 84), cap=srgb(150, 92, 50), lean=0.16, bend=0.2),
    "nothia": dict(tall=0.150, thick=0.0034, angle=(28, 55), levels=1, first=0.62, pod=(0.0040, 0.0036), pods=1.0,
                   low=srgb(104, 80, 48), top=srgb(150, 126, 72), cap=srgb(150, 70, 46), lean=0.2, bend=0.35),
}
DEAD = [srgb(126, 98, 60), srgb(94, 72, 46), srgb(150, 124, 82), srgb(72, 56, 40)]
LEAF = srgb(82, 92, 44)
LEAF_TOP = srgb(138, 144, 70)


def close(name, seed, stems, spread):
    """Mata para mirarla de cerca: tubos, cápsulas con volumen, tallos muertos y los que se arrastran."""
    rng, s, p = np.random.default_rng(seed), SPECIES[name], Part()
    sides = 6 if s["thick"] > 0.005 else 4
    for k in range(stems):
        a, r = rng.uniform(0, tau), spread * rng.uniform(0, 1) ** 0.6
        foot = vec(r * cos(a), r * sin(a), -0.006)
        size = rng.uniform(0.55, 1.0) if k % 5 else rng.uniform(0.18, 0.4)
        lean = s["lean"] * rng.uniform(0.2, 1.0)
        b = a + rng.normal(0, 0.9)
        dead = rng.random() < 0.10
        levels = s["levels"] if size > 0.5 else 1 if size > 0.3 else 0
        parts, tips = grow(rng, foot, (lean * cos(b), lean * sin(b), 1), s["tall"] * s["first"] * size, levels, s["angle"], s["bend"], 0.62, 0.9 if dead else 0.0, 5)
        base = tone(rng, s["low"] if not dead else DEAD[rng.integers(4)])
        tip = tone(rng, s["top"] if not dead else DEAD[2])
        for path, level in parts:
            r0, r1 = s["thick"] / 2 * (0.94 - 0.16 * level), s["thick"] / 2 * (0.86 - 0.16 * level)
            t = np.linspace(0, 1, len(path))
            z = np.clip(path[:-1, 2] / s["tall"], 0, 1)
            rows = [[fade(base, tip, q)] * sides for q in z]
            tube(p, path, r0 + (r1 - r0) * t, sides, rows)
        if name == "horneo":  # el bulto de la base, medio fuera del barro
            p.blob(foot + UP * 0.007, (0.0042, 0.0042, 0.0036), 0.2, k, tone(rng, srgb(116, 92, 58)), 3, 6)
        for at, d in tips:
            if size < 0.5 or rng.random() > s["pods"]:
                r = s["thick"] / 2 * 0.6
                pod(p, at - d * r, d, r * 2.6, r * 2.0, tip, 4, 1)
                continue
            cap = tone(rng, s["cap"] if not dead else DEAD[1])
            if name == "aglao":  # dos cápsulas juntas
                side = unit(np.cross(d, rng.normal(size=3)))
                for q in (-1, 1):
                    pod(p, at + side * q * 0.0016, unit(d + side * q * 0.24), *s["pod"], cap, 5, 4, tone(rng, srgb(204, 178, 100)))
            elif name == "horneo":  # cápsula que se parte en dedos
                side = unit(np.cross(d, rng.normal(size=3)))
                pod(p, at - d * 0.001, d, 0.0050, 0.0030, cap, 4, 2)
                for q in (-1, 0, 1)[: rng.integers(2, 4)]:
                    pod(p, at + d * 0.003, unit(d + side * q * 0.42), s["pod"][0], s["pod"][1] * 0.72, cap, 4, 2, tone(rng, srgb(188, 128, 70)))
            else:
                pod(p, at - d * 0.0004, d, *s["pod"], cap, 5, 3, tone(rng, srgb(190, 138, 70)))
    # Tallos rastreros, que se arquean y vuelven a tocar el suelo.
    for _ in range(max(3, stems // 5)):
        a, size = rng.uniform(0, tau), rng.uniform(0.10, 0.20)
        b = a + rng.normal(0, 0.5)
        foot = vec(cos(a), sin(a), 0) * spread * rng.uniform(0.1, 0.7)
        t = np.linspace(0, 1, 8)
        high = 0.004 + (0.018 if name == "aglao" else 0.007) * np.abs(np.sin(t * pi * rng.uniform(1.2, 2.4)))
        path = np.c_[foot[0] + cos(b) * size * t + 0.012 * np.sin(4 * t + a), foot[1] + sin(b) * size * t + 0.012 * np.cos(5 * t), high]
        tube(p, path, s["thick"] / 2 * 0.95, sides, tone(rng, fade(s["low"], DEAD[1], 0.45)))
    for _ in range(stems // 3):  # restos caídos
        fallen(p, rng, spread * 1.1, 3)
    return p


def tube(part, path, radius, sides, color):
    """Tubo que se cierra en punta: sin tapas ni caras escondidas."""
    p = np.array(path, float)
    r = np.broadcast_to(np.asarray(radius, float), len(p))
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    ref = UP if abs(d[0][2]) < 0.9 else vec(1, 0, 0)
    rings, t = [], np.arange(sides) / sides * tau
    for i in range(len(p)):
        a = unit(np.cross(d[i], ref))
        b = np.cross(d[i], a)
        ref = np.cross(a, d[i])
        rings.append(p[i] + r[i] * (np.outer(np.cos(t), a) + np.outer(np.sin(t), b)))
    return part.sheet(rings, color, closed=True)


def fallen(part, rng, spread, sides=3):
    """Un trozo de tallo muerto en el suelo."""
    a, b, size = rng.uniform(0, tau), rng.uniform(0, tau), rng.uniform(0.02, 0.10)
    x, y = spread * rng.uniform(0, 1) ** 0.5 * np.array([cos(a), sin(a)])
    t = np.linspace(-0.5, 0.5, 4)
    z = 0.0024 + rng.uniform(0, 0.004) + rng.uniform(-0.03, 0.03) * size * t
    path = np.c_[x + size * t * cos(b) + 0.08 * size * np.sin(3 * t + a), y + size * t * sin(b), np.maximum(z, 0.0014)]
    return tube(part, path, rng.uniform(0.0009, 0.0022), sides, tone(rng, DEAD[rng.integers(4)]))


def clump(name, seed, stems, spread, wide=1.35):
    """Mata para andar entre ellas: tallos de cinta que se bifurcan y cápsulas."""
    rng, s, p = np.random.default_rng(seed), SPECIES[name], Part()
    for k in range(stems):
        a, r = rng.uniform(0, tau), spread * rng.uniform(0, 1) ** 0.62
        foot = vec(r * cos(a), r * sin(a), -0.004)
        size = rng.uniform(0.6, 1.05)
        lean = s["lean"] * rng.uniform(0.3, 1.2)
        b = a + rng.normal(0, 0.8)
        dead = rng.random() < 0.12
        low, top = (s["low"], s["top"]) if not dead else (DEAD[1], DEAD[rng.integers(4)])
        parts, tips = grow(rng, foot, (lean * cos(b), lean * sin(b), 1), s["tall"] * s["first"] * size, 2, s["angle"], s["bend"], 0.62, 0.6 if dead else 0.0, 3)
        turn = rng.uniform(0, pi)
        light = rng.uniform(0.84, 1.16)
        for path, level in parts:
            c = tuple(np.array(fade(low, top, [0.25, 0.7, 1.0][level])) * light)
            ribbon(p, path, s["thick"] * wide * (1 - 0.12 * level), c, turn + level * 0.9)
        for at, _ in tips[:: 1 if len(tips) < 3 else 2]:
            if rng.random() < s["pods"] + 0.1:
                spot(p, at, s["pod"][0] * (2.0 if name == "aglao" else 2.4), s["pod"][1] * (2.4 if name == "aglao" else 2.2), tuple(np.array(tone(rng, s["cap"])) * light), rng.uniform(0, pi))
    return p


def stand(name, seed, stems, spread, wide=1.5):
    """Trozo de mata para verlo de lejos: cada tallo son tres triángulos.

    Dos son el tallo, romo y algo más fino arriba, para que no parezca hierba; el otro, su rama o su cápsula.
    """
    rng, s, p = np.random.default_rng(seed), SPECIES[name], Part()
    wide *= 0.8 if name == "aglao" else 1.0
    for _ in range(stems):
        a, r = rng.uniform(0, tau), spread * rng.uniform(0, 1) ** 0.55
        size = rng.uniform(0.50, 1.05) * (1.08 - 0.35 * r / spread)
        lean, b, turn = s["lean"] * rng.uniform(0.0, 1.1), a + rng.normal(0, 1.0), rng.uniform(0, pi)
        dead = rng.random() < 0.14
        low, top = (s["low"], s["top"]) if not dead else (DEAD[1], DEAD[rng.integers(4)])
        light = rng.uniform(0.80, 1.18)
        side = vec(cos(turn), sin(turn), 0)
        foot = vec(r * cos(a), r * sin(a), -0.004)
        way = vec(lean * cos(b), lean * sin(b), 1)
        open_ = np.tan(radians(rng.uniform(*s["angle"])) / 2) * side
        u = rng.uniform(0.42, 0.62)
        fork = foot + way * s["tall"] * size * u
        half = side * s["thick"] * wide * 0.5
        cap = rng.random() < 0.34 * s["pods"]
        for q, start in ((-1, foot), (1, fork)):
            tip = fork + (open_ * q + way) * s["tall"] * size * rng.uniform(0.30, 0.50)
            if q < 0:
                end = tip
                p.add([start - half, start + half, tip + half * 0.62, tip - half * 0.62], [(0, 1, 2, 3)], tuple(np.array(fade(low, top, 0.5)) * light))
            elif cap:  # la cápsula, ancha por el medio de su altura, en la punta del tallo
                long, fat = s["pod"][0] * 1.9, side * s["pod"][1] * 1.3
                p.add([end - unit(way) * long * 0.35, end + fat + UP * long * 0.35, end - fat * 0.5 + UP * long * 0.75], [(0, 1, 2)], tuple(np.array(tone(rng, s["cap"])) * light))
            else:
                p.add([start - half * 0.9, start + half * 0.9, tip], [(0, 1, 2)], tuple(np.array(fade(low, top, 1.0)) * light))
    return p


def leafy(part, rng, path, thick, leaf, whorl, step, low, top):
    """Tallo cubierto de hojitas como escamas: Asteroxylon."""
    p = np.array(path)
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    tube(part, p, np.linspace(thick / 2, thick * 0.24, len(p)), 6, [[fade(low, top, i / len(p))] * 6 for i in range(len(p) - 1)])
    d = np.gradient(p, axis=0)
    for k, s in enumerate(np.arange(step, run[-1], step)):
        at, way = (np.array([np.interp(s, run, q[:, i]) for i in range(3)]) for q in (p, d))
        way = unit(way)
        a = unit(np.cross(way, UP if abs(way[2]) < 0.9 else vec(1, 0, 0)))
        b = np.cross(way, a)
        u = s / run[-1]
        r = thick * (0.5 - 0.26 * u)
        for i in range(whorl):
            t = (i + 0.5 * (k % 2)) / whorl * tau + rng.normal(0, 0.12)
            out, side = a * cos(t) + b * sin(t), -a * sin(t) + b * cos(t)
            size = leaf * rng.uniform(0.8, 1.15) * (1 - 0.35 * u)
            c = tone(rng, fade(low, top, 0.35 + 0.65 * u), 0.16)
            root = at + out * r * 0.8
            part.add([root - side * size * 0.26, root + side * size * 0.26, root + out * size * 0.62 + way * size * 0.90], [(0, 1, 2)], c)
    # Yema de la punta.
    pod(part, p[-1] - unit(d[-1]) * thick * 0.2, d[-1], leaf * 1.3, thick * 0.62, top, 6, 3)


def scaly(seed, shoots, spread, fine=True):
    """Mata de Asteroxylon: tallos de un centímetro, altos, con ramas que caen."""
    rng, p = np.random.default_rng(seed), Part()
    for k in range(shoots):
        a, r = rng.uniform(0, tau), spread * rng.uniform(0, 1) ** 0.6
        foot, tall = vec(r * cos(a), r * sin(a), -0.008), rng.uniform(0.22, 0.38) * (1 if k % 3 else 0.62)
        t = np.linspace(0, 1, 9 if fine else 4)[:, None]
        lean = vec(cos(a), sin(a), 0) * tall * rng.uniform(0.05, 0.30)
        path = foot + UP * tall * t + lean * t**2 + vec(*rng.normal(0, 0.010, 2), 0) * np.sin(t * 5)
        low, top = tone(rng, LEAF), tone(rng, LEAF_TOP)
        arms = [(path, 0.0112, 1.0)]
        for i in range(rng.integers(3, 6) if fine else rng.integers(2, 4)):
            u = rng.uniform(0.28, 0.85)
            at = np.array([np.interp(u, t[:, 0], path[:, j]) for j in range(3)])
            b, size = a + rng.uniform(0, tau), tall * rng.uniform(0.22, 0.42)
            way = vec(cos(b), sin(b), 0)
            v = np.linspace(0, 1, 6 if fine else 3)[:, None]
            arms.append((at + way * size * v * 0.85 + UP * size * (0.75 * v - 0.55 * v**2.4), 0.0070, 0.8))
        for q, thick, grown in arms:
            if fine:
                leafy(p, rng, q, thick, 0.0068 * grown, 8 if thick > 0.01 else 6, 0.0050, low, top)
            else:
                bristle(p, rng, q, thick, low, top)
    return p


def bristle(part, rng, path, thick, low, top, step=0.0115):
    """Asteroxylon visto a un par de metros: tallo de tres caras y hojitas de un triángulo."""
    q = np.array(path)
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    tube(part, q, np.linspace(thick * 0.55, thick * 0.30, len(q)), 3, [[tuple(np.array(fade(low, top, i / len(q))) * 0.8)] * 3 for i in range(len(q) - 1)])
    for k, s in enumerate(np.arange(step * 0.5, run[-1], step)):
        at = np.array([np.interp(s, run, q[:, i]) for i in range(3)])
        i = min(int(np.searchsorted(run, s)), len(q) - 1)
        way = unit(q[i] - q[i - 1])
        a = unit(np.cross(way, UP if abs(way[2]) < 0.9 else vec(1, 0, 0)))
        b = np.cross(way, a)
        u = s / run[-1]
        for j in range(3):
            t = j / 3 * tau + 1.05 * k + rng.normal(0, 0.2)
            out, side = a * cos(t) + b * sin(t), -a * sin(t) + b * cos(t)
            size = 0.0125 * (1 - 0.35 * u) * (1 if thick > 0.01 else 0.8)
            root = at + out * thick * 0.40
            part.add([root - side * size * 0.32, root + side * size * 0.32, root + out * size * 0.70 + way * size * 0.85], [(0, 1, 2)], tone(rng, fade(low, top, 0.35 + 0.65 * u), 0.16))


def sprouts(seed, stems, spread, colors):
    """Matitas de medio a dos centímetros y medio, en grupos apretados: así se halló la otra generación de Rhynia, la que nace de las esporas."""
    rng, p = np.random.default_rng(seed), Part()
    while len(p.f) < stems:
        a, r, big = rng.uniform(0, tau), spread * rng.uniform(0, 1) ** 0.5, rng.uniform(0.5, 1.25)
        middle, base = vec(r * cos(a), r * sin(a), 0), colors[rng.integers(len(colors))]
        for _ in range(int(rng.integers(8, 15))):
            b, far, h = rng.uniform(0, tau), 0.016 * big * rng.uniform(0, 1) ** 0.6, rng.uniform(0.008, 0.021) * big
            out = vec(cos(b), sin(b), 0)
            foot = middle + out * far - UP * 0.002
            top = foot + out * h * rng.uniform(0.05, 0.55) + UP * h
            c = rng.uniform(0, tau)
            side = vec(cos(c), sin(c), 0) * rng.uniform(0.0010, 0.0018) * big
            p.add([foot - side, foot + side, top + side * 0.5, top - side * 0.5], [(0, 1, 2, 3)], tone(rng, base, 0.22))
    return p


def litter(seed, count, spread):
    """Tallos muertos tumbados: cintas estrechas y torcidas que se afinan hacia la punta."""
    rng, p = np.random.default_rng(seed), Part()
    for _ in range(count):
        a, b, size = rng.uniform(0, tau), rng.uniform(0, tau), rng.uniform(0.05, 0.17)
        x, y = spread * rng.uniform(0, 1) ** 0.5 * vec(cos(a), sin(a))[:2]
        curl, wide = rng.normal(0, 0.7), rng.uniform(0.0008, 0.0019)
        s = np.linspace(-0.5, 0.5, 4)
        way = b + curl * s
        line = np.c_[x + size * s * np.cos(way), y + size * s * np.sin(way), 0.001 + rng.uniform(0.002, 0.009) * (1 - (2 * s) ** 2)]
        side = np.c_[-np.sin(way), np.cos(way), np.full(4, 0.45)] * wide * np.linspace(1.0, 0.5, 4)[:, None]
        p.add(np.vstack([line - side, line + side]), [(i, i + 1, 5 + i, 4 + i) for i in range(3)], tone(rng, DEAD[rng.integers(4)], 0.2))
    return p


def stone(seed, size, flat=0.55, sides=7, rows=4, colors=((150, 128, 104), (118, 104, 90), (134, 100, 78), (96, 88, 80))):
    rng = np.random.default_rng(seed)
    c = srgb(*colors[rng.integers(len(colors))])
    return Part().blob((0, 0, size * flat * 0.28), (size / 2, size / 2 * rng.uniform(0.7, 0.95), size / 2 * flat), 0.16, seed, c, rows, sides)


def knobs(seed, count, spread, size, colors, tall=0.8):
    """Bultitos: nódulos de sílice o ampollas de un tapete de microbios."""
    rng, p = np.random.default_rng(seed), Part()
    for k in range(count):
        a, r, s = rng.uniform(0, tau), spread * rng.uniform(0, 1) ** 0.5, size * rng.uniform(0.4, 1.1)
        p.blob((r * cos(a), r * sin(a), s * tall * 0.2), (s / 2, s / 2, s * tall / 2), 0.14, seed * 31 + k, tone(rng, srgb(*colors[rng.integers(len(colors))])), 3, 5)
    return p


def algae(seed, stems, spread):
    """Alga de charca con ramitas en anillos, que asoma del agua: parecida a Palaeonitella."""
    rng, p = np.random.default_rng(seed), Part()
    for _ in range(stems):
        a, r = rng.uniform(0, tau), spread * rng.uniform(0, 1) ** 0.5
        foot, h = vec(r * cos(a), r * sin(a), -0.02), rng.uniform(0.030, 0.055)
        top = foot + vec(*rng.normal(0, 0.016, 2), h)
        c = tone(rng, srgb(78, 104, 46), 0.2)
        ribbon(p, np.array([foot, top]), 0.0012, c, rng.uniform(0, pi))
        for u in np.linspace(0.45, 1.0, 4):
            at, size = foot + (top - foot) * u, 0.009 * (1.35 - 0.7 * u)
            for k in range(6):
                b = k / 6 * tau + u * 3
                d = vec(cos(b), sin(b), 0)
                side = vec(-sin(b), cos(b), 0) * 0.0005
                p.add([at - side, at + side, at + d * size + UP * size * 0.45], [(0, 1, 2)], tuple(np.array(c) * rng.uniform(0.9, 1.3)))
    return p


# --- Animales --------------------------------------------------------------------------------------
def leg(part, joints, radius, sides, color):
    """Pata articulada: se estrecha en cada rodilla."""
    q = np.array(joints, float)
    n = len(q)
    r = np.linspace(radius, radius * 0.28, n)
    path, rad = [q[0]], [r[0] * 0.9]
    for i in range(1, n):
        a, b = q[i - 1], q[i]
        path += [a + (b - a) * 0.22, a + (b - a) * 0.86, b]
        rad += [r[i - 1] * 1.12, r[i] * 1.05, r[i] * 0.82]
    return tube(part, path, rad, sides, color)


def ringed(part, spine, wide, tall, sides, color, flat=0.0):
    """Cuerpo por anillos: `spine` son los centros; `wide` y `tall`, medio ancho y medio alto de cada uno."""
    rings = []
    t = np.arange(sides) / sides * tau
    for c, w, h in zip(spine, wide, tall):
        s = np.sin(t)
        rings.append(np.c_[np.full(sides, c[0]), c[1] + w * np.cos(t), c[2] + h * np.where(s < 0, s * (1 - flat), s)])
    part.sheet(rings, color, closed=True)
    part.add(rings[0], [tuple(reversed(range(sides)))], color if not np.ndim(color) == 3 else color[0][0])
    return part.add(rings[-1], [tuple(range(sides))], color if not np.ndim(color) == 3 else color[-1][0])


def trigonotarbid(size=0.004, seed=0, fine=True, brown=(98, 58, 36), dark=(58, 34, 24)):
    """Palaeocharinus: escudo delantero con ojos en un bulto, vientre en placas, colmillos y ocho patas robustas."""
    rng, p, L = np.random.default_rng(seed), Part(), size
    c, d = srgb(*brown), srgb(*dark)
    n = 14 if fine else 8
    # Escudo delantero.
    x = np.linspace(0.02, 0.44, 8 if fine else 5)
    u = (x - 0.02) / 0.42
    wide = L * 0.205 * np.sqrt(np.clip(1 - (2 * u - 0.92) ** 4, 0.08, 1)) * (1 - 0.18 * u)
    tall = L * (0.105 + 0.05 * np.sin(pi * u))
    ringed(p, np.c_[x * L, 0 * x, np.full(len(x), 0.215 * L)], wide, tall, n, c, 0.35)
    p.blob((0.30 * L, 0, 0.36 * L), (0.062 * L, 0.052 * L, 0.034 * L), 0.0, 1, d, 4, 8)
    for s in (-1, 1):
        p.blob((0.325 * L, s * 0.035 * L, 0.372 * L), (0.018 * L, 0.018 * L, 0.018 * L), 0, 2, srgb(20, 16, 16), 4, 7)
    # Vientre: nueve placas partidas en tres a lo ancho, con el borde de cada una algo levantado.
    m = 9
    xs, ws, hs, tint = [], [], [], []
    for k in range(m):
        for q, up in ((0.0, 0.94), (0.86, 1.04), (0.98, 0.97)):
            u = (k + q) / m
            xs.append(0.02 - 0.60 * u)
            ws.append(0.235 * np.sqrt(max(0.05, 1 - (1.62 * u - 0.60) ** 2)) * up)
            hs.append((0.050 + 0.125 * np.sqrt(max(0.04, 1 - (1.5 * u - 0.5) ** 2))) * up)
            tint.append(tuple(np.array(c) * (1.10 if q == 0.0 else 0.62 if q == 0.86 else 0.45) * rng.uniform(0.92, 1.08)))
    rows = [[tuple(np.array(q) * (0.72 if abs(cos((j + 0.5) / n * tau)) > 0.62 and sin((j + 0.5) / n * tau) > 0 and j % 1 == 0 else 1.0)) for j in range(n)] for q in tint[:-1]]
    ringed(p, np.c_[np.array(xs) * L, np.zeros(len(xs)), np.full(len(xs), 0.225 * L)], np.array(ws) * L, np.array(hs) * L, n, rows, 0.45)
    # Colmillos y palpos.
    for s in (-1, 1):
        p.blob((0.47 * L, s * 0.055 * L, 0.19 * L), (0.062 * L, 0.044 * L, 0.055 * L), 0.04, 3, d, 4, 7)
        tube(p, [(0.50 * L, s * 0.055 * L, 0.16 * L), (0.53 * L, s * 0.04 * L, 0.10 * L), (0.505 * L, s * 0.02 * L, 0.05 * L)], np.array([0.017, 0.012, 0.004]) * L, 5, srgb(34, 20, 16))
        leg(p, np.array([(0.42, s * 0.09, 0.19), (0.60, s * 0.15, 0.26), (0.71, s * 0.13, 0.11), (0.75, s * 0.11, 0.05)]) * L, 0.022 * L, 5, c)
    # Patas: cuatro por lado, con su rodilla en alto.
    for s in (-1, 1):
        for k, (x0, a, reach) in enumerate(((0.36, 52, 0.92), (0.27, 82, 0.84), (0.17, 108, 0.88), (0.07, 142, 1.08))):
            a = radians(a + rng.normal(0, 5))
            way = vec(cos(a), s * sin(a), 0)
            root = vec(x0, s * 0.15, 0.19)
            q = [root, root + way * 0.17 * reach + UP * 0.13, root + way * 0.42 * reach + UP * (0.27 - 0.02 * k), root + way * 0.62 * reach + UP * 0.10, root + way * 0.80 * reach - UP * 0.10, root + way * 0.93 * reach - UP * 0.185]
            leg(p, np.array(q) * L, 0.034 * L, 6 if fine else 4, [[tuple(np.array(c) * (0.72 if i % 3 == 2 else 1.05))] * (6 if fine else 4) for i in range(15)])
            if fine:  # pelos cortos
                for i in range(2, 5):
                    for t in (0.35, 0.7):
                        at = (np.array(q[i - 1]) * (1 - t) + np.array(q[i]) * t) * L
                        out = unit(vec(*rng.normal(0, 1, 3)) + UP * 0.8) * 0.055 * L
                        p.add([at - way * 0.004 * L, at + way * 0.004 * L, at + out], [(0, 1, 2)], d)
    return p


def harvestman(size=0.006, seed=0, fine=True):
    """Eophalangium: cuerpo de una pieza y ocho patas larguísimas."""
    rng, p, L = np.random.default_rng(seed), Part(), size
    c, d = srgb(124, 84, 54), srgb(66, 44, 32)
    n = 14 if fine else 8
    x = np.linspace(-0.5, 0.5, 13)
    wide = 0.30 * np.sqrt(np.clip(1 - (2 * x + 0.10) ** 2 * 0.93, 0.03, 1))
    rows = [[tuple(np.array(fade(c, d, 0.75 if i % 2 else 0.1)) * (1.15 if 0.25 < (j + 0.5) / n < 0.30 else 1))] * 1 * n for i, j in ((i, 0) for i in range(12))]
    high = 2.0
    ringed(p, np.c_[x * L, 0 * x, np.full(13, high * L)], wide * L, wide * 0.78 * L, n, rows, 0.1)
    p.blob((0.24 * L, 0, (high + 0.24) * L), (0.075 * L, 0.085 * L, 0.07 * L), 0, 1, d, 4, 8)
    for s in (-1, 1):
        p.blob((0.27 * L, s * 0.065 * L, (high + 0.27) * L), (0.028 * L,) * 3, 0, 2, srgb(16, 14, 14), 4, 7)
        tube(p, np.array([(0.44, s * 0.08, high - 0.04), (0.60, s * 0.10, high + 0.02), (0.66, s * 0.07, high - 0.18)]) * L, np.array([0.06, 0.05, 0.02]) * L, 6, d)
        leg(p, np.array([(0.38, s * 0.16, high - 0.06), (0.66, s * 0.30, high + 0.16), (0.98, s * 0.24, high - 0.22), (1.12, s * 0.18, high - 0.42)]) * L, 0.035 * L, 5, c)
        for k, (x0, a, reach) in enumerate(((0.26, 40, 3.3), (0.12, 74, 4.9), (-0.02, 104, 3.5), (-0.16, 140, 4.6))):
            a = radians(a + rng.normal(0, 4))
            way = vec(cos(a), s * sin(a), 0)
            root = vec(x0, s * 0.20, high - 0.05)
            knee = root + way * reach * 0.34 + UP * (1.15 + 0.12 * k)
            shin = root + way * reach * 0.66 + UP * (0.45 - 0.05 * k)
            ankle = root + way * reach * 0.88 - UP * (high - 0.55)
            foot = root + way * reach - UP * (high - 0.10)
            leg(p, np.array([root, knee, shin, ankle, foot]) * L, 0.052 * L, 6 if fine else 4, [[tuple(np.array(c if i % 3 else d) * 0.95)] * (6 if fine else 4) for i in range(12)])
    return p


def centipede(size=0.035, seed=0, fine=True):
    """Crussolum: solo se conocen patas, boca y antena; lo demás sigue a los ciempiés de patas largas de hoy."""
    rng, p, L = np.random.default_rng(seed), Part(), size
    c, d, pale = srgb(150, 92, 48), srgb(88, 50, 30), srgb(196, 146, 88)
    n = 12 if fine else 8
    m = 15
    xs, ws, rows = [], [], []
    for k in range(m):
        for q, up in ((0.0, 0.86), (0.18, 1.0), (0.80, 1.0), (0.98, 0.84)):
            xs.append(0.42 - 0.86 * (k + q) / m)
            ws.append(up * (0.047 + 0.012 * sin(pi * (k + 0.5) / m)))
            rows.append([tuple(np.array(c if q < 0.8 else d) * (0.92 + 0.16 * (k % 2)))] * n)
    wave = lambda x: 0.030 * np.sin(np.asarray(x) * 7.0 + seed)  # noqa: E731
    xs, ws = np.array(xs), np.array(ws)
    ringed(p, np.c_[xs * L, wave(xs) * L, np.full(len(xs), 0.115 * L)], ws * L, ws * 0.62 * L, n, rows[:-1], 0.3)
    h = vec(0.455, float(wave(0.455)), 0.118)
    p.blob(h * L, np.array([0.044, 0.046, 0.026]) * L, 0.02, 1, srgb(160, 84, 42), 6, 12)
    for s in (-1, 1):
        p.blob((h + vec(0.004, s * 0.036, 0.008)) * L, (0.010 * L,) * 3, 0, 2, srgb(18, 14, 14), 4, 7)
        t = np.linspace(0, 1, 9)
        tube(p, np.c_[h[0] + 0.03 + 0.30 * t, h[1] + s * (0.02 + 0.16 * t**1.4), h[2] + 0.02 + 0.10 * np.sin(t * 2.6)] * L, np.linspace(0.0075, 0.0022, 9) * L, 5, pale)
        tube(p, np.array([(h[0] + 0.02, h[1] + s * 0.03, 0.10), (h[0] + 0.055, h[1] + s * 0.034, 0.088), (h[0] + 0.062, h[1] + s * 0.010, 0.082)]) * L, np.array([0.013, 0.010, 0.002]) * L, 5, d)
        for k in range(m):
            x = 0.42 - 0.86 * (k + 0.45) / m
            a = radians(62 + 62 * k / (m - 1) + rng.normal(0, 3) + 9 * sin(k * 1.7 + (0 if s > 0 else pi)))
            reach = 0.155 + 0.065 * k / (m - 1) + (0.05 if k == m - 1 else 0)
            way = vec(cos(a), s * sin(a), 0)
            root = vec(x, float(wave(x)) + s * 0.030, 0.104)
            q = [root, root + way * reach * 0.30 + UP * 0.050, root + way * reach * 0.68 + UP * 0.005, root + way * reach * 0.92 - UP * 0.075, root + way * reach * 1.08 - UP * 0.103]
            leg(p, np.array(q) * L, 0.0100 * L, 5 if fine else 3, [[tuple(np.array(pale if i % 3 else c) * 0.95)] * (5 if fine else 3) for i in range(12)])
    return p


def springtail(size=0.0014, seed=0, fine=True):
    """Rhyniella: cuerpo de seis patas, antenas cortas y la horquilla de salto doblada debajo."""
    rng, p, L = np.random.default_rng(seed), Part(), size
    c, d = srgb(176, 158, 130), srgb(120, 102, 84)
    n = 12 if fine else 7
    x = np.linspace(-0.5, 0.34, 19)
    k = (x + 0.5) / 0.84
    wide = (0.085 + 0.060 * np.sin(pi * np.clip(k * 0.95 + 0.05, 0, 1))) * (1 - 0.10 * (np.arange(19) % 2))
    rows = [[tuple(np.array(fade(d, c, 0.25 if i % 2 else 0.9)))] * n for i in range(18)]
    ringed(p, np.c_[x * L, 0 * x, np.full(19, 0.20 * L)], wide * L, wide * 0.92 * L, n, rows)
    p.blob((0.42 * L, 0, 0.195 * L), (0.115 * L, 0.095 * L, 0.090 * L), 0, 1, c, 7, n)
    for s in (-1, 1):
        for e in range(3):
            p.blob((0.45 * L - 0.022 * e * L, s * (0.072 + 0.006 * e) * L, 0.235 * L), (0.012 * L,) * 3, 0, 2, srgb(24, 18, 20), 3, 5)
        q = np.array([(0.50, s * 0.045, 0.235), (0.58, s * 0.085, 0.285), (0.67, s * 0.13, 0.300), (0.78, s * 0.175, 0.275)])
        leg(p, q * L, 0.021 * L, 6, c)
        for x0, a in ((0.24, 60), (0.10, 88), (-0.04, 118)):
            a = radians(a + rng.normal(0, 6))
            way = vec(cos(a), s * sin(a), 0)
            root = vec(x0, s * 0.07, 0.13)
            leg(p, np.array([root, root + way * 0.10 + UP * 0.03, root + way * 0.17 - UP * 0.05, root + way * 0.20 - UP * 0.128]) * L, 0.019 * L, 5, c)
        tube(p, np.array([(-0.36, s * 0.018, 0.10), (-0.22, s * 0.030, 0.052), (-0.06, s * 0.036, 0.042), (0.06, s * 0.030, 0.048)]) * L, np.array([0.020, 0.016, 0.011, 0.004]) * L, 5, d)
    return p


def mite(size=0.0004, seed=0):
    """Ácaro: un saquito con ocho patas."""
    rng, p, L = np.random.default_rng(seed), Part(), size
    c = srgb(150, 78, 48)
    p.blob((-0.08 * L, 0, 0.30 * L), (0.40 * L, 0.29 * L, 0.24 * L), 0.03, seed, c, 7, 12)
    p.blob((0.34 * L, 0, 0.24 * L), (0.14 * L, 0.10 * L, 0.09 * L), 0, 2, srgb(112, 58, 38), 5, 8)
    for s in (-1, 1):
        for x0, a in ((0.26, 32), (0.14, 66), (-0.10, 108), (-0.26, 142)):
            a = radians(a + rng.normal(0, 6))
            way = vec(cos(a), s * sin(a), 0)
            root = vec(x0, s * 0.16, 0.22)
            leg(p, np.array([root, root + way * 0.18 + UP * 0.10, root + way * 0.36 - UP * 0.02, root + way * 0.46 - UP * 0.21]) * L, 0.036 * L, 5, srgb(176, 116, 78))
    return p


def shrimp(size=0.003, seed=0):
    """Lepidocaris: sin ojos, dos antenas largas y ramificadas, once pares de patas de hoja y cola en horquilla."""
    rng, p, L = np.random.default_rng(seed), Part(), size
    c, d = srgb(196, 178, 142), srgb(164, 134, 98)
    n, m = 10, 17
    x = np.linspace(0.34, -0.50, m * 2 + 1)
    k = (0.34 - x) / 0.84
    wide = (0.062 * (1 - 0.62 * k)) * (1 - 0.10 * (np.arange(len(x)) % 2))
    lift = 0.105 + 0.018 * np.sin(k * 3 + seed)
    rows = [[fade(d, c, 0.15 if i % 2 else 0.95)] * n for i in range(m * 2)]
    ringed(p, np.c_[x * L, 0 * x, lift * L], wide * L, wide * 0.86 * L, n, rows)
    p.blob((0.40 * L, 0, 0.108 * L), (0.090 * L, 0.066 * L, 0.054 * L), 0, 1, c, 6, 10)
    for s in (-1, 1):
        root = vec(0.41, s * 0.05, 0.11)
        elbow = root + vec(0.05, s * 0.11, 0.02)
        tube(p, np.array([root, elbow]) * L, np.array([0.022, 0.017]) * L, 6, d)
        for bend, far in ((0.65, 0.34), (-0.35, 0.30)):  # las dos ramas, con sus pelos
            t = np.linspace(0, 1, 7)[:, None]
            arm = elbow + (vec(-0.10 + 0.35 * bend, s * 0.9, 0.04) * t + vec(-0.5 * bend - 0.25, 0, 0.02) * t**2) * far
            tube(p, arm * L, np.linspace(0.011, 0.003, 7) * L, 5, c)
            for q in arm[1:]:
                for e in (-1, 1):
                    p.add(np.array([q - vec(0.003, 0, 0), q + vec(0.003, 0, 0), q + vec(-0.055 + 0.012 * e, s * 0.045, 0.012 * e)]) * L, [(0, 1, 2)], c)
        for i in range(11):
            x0 = 0.29 - 0.042 * i
            beat = 0.045 * sin(i * 0.9 + seed)
            size_ = 0.085 * (1 - 0.045 * i)
            a = vec(x0, s * 0.040, 0.085)
            b = a + vec(-0.02 + beat, s * size_ * 0.75, -size_ * 0.62)
            e = a + vec(-0.05 + beat, s * size_ * 1.15, -size_ * 0.95)
            p.add(np.array([a + vec(0.012, 0, 0), a - vec(0.012, 0, 0), b - vec(0.018, 0, 0), e, b + vec(0.014, 0, 0)]) * L, [(0, 1, 2, 4), (4, 2, 3)], [c, d])
        tube(p, np.array([(-0.49, s * 0.012, lift[-1]), (-0.60, s * 0.035, lift[-1] + 0.005), (-0.72, s * 0.050, lift[-1] + 0.012)]) * L, np.array([0.011, 0.007, 0.002]) * L, 5, c)
    return p


# --- Alta de modelos --------------------------------------------------------------------------------
def enrol():
    sway = {"SWAY": ""}
    for name, stems, spread in (("rhynia", 19, 0.072), ("aglao", 11, 0.068), ("horneo", 14, 0.070)):
        life.PROBE[name], life.MOTIONS[name] = SPECIES[name]["tall"] * 1.35, sway
        for k in range(3):
            life.add(f"{name}-cerca-{k}", lambda name=name, k=k, stems=stems, spread=spread: close(name, 40 + k, stems, spread), reach=0.05)
    for name, stems, spread in (("rhynia", 17, 0.13), ("aglao", 11, 0.14), ("horneo", 17, 0.14), ("nothia", 17, 0.13)):
        life.PROBE[name], life.MOTIONS[name] = SPECIES[name]["tall"] * 1.35, sway
        for k in range(3):
            life.add(f"{name}-mata-{k}", lambda name=name, k=k, stems=stems, spread=spread: clump(name, 10 + k, stems, spread), reach=0.12)
            life.add(f"{name}-lejos-{k}", lambda name=name, k=k, spread=spread: stand(name, 70 + k, 40, spread * 1.6), reach=0.12)
    life.PROBE["astero"], life.MOTIONS["astero"] = 0.46, sway
    for k in range(2):
        life.add(f"astero-cerca-{k}", lambda k=k: scaly(50 + k, 3, 0.050), reach=0.05)
    for k in range(3):
        life.add(f"astero-mata-{k}", lambda k=k: scaly(55 + k, 3, 0.085, False), reach=0.12)
    greens = [srgb(112, 124, 58), srgb(92, 108, 52), srgb(146, 140, 70), srgb(126, 92, 56)]
    for k in range(3):
        life.add(f"brotes-{k}", lambda k=k: sprouts(80 + k, 60, 0.24, greens), 0.09, reach=0.06)
        life.add(f"restos-{k}", lambda k=k: litter(90 + k, 12, 0.22), 0.05, reach=0.06)
        life.add(f"piedra-{k}", lambda k=k: stone(20 + k, 0.10), 0.09, reach=0.15)
        life.add(f"nodulo-{k}", lambda k=k: knobs(30 + k, 9, 0.08, 0.032, ((226, 216, 198), (206, 190, 166), (190, 160, 124))), 0.05, reach=0.05)
        life.add(f"ampolla-{k}", lambda k=k: knobs(35 + k, 9, 0.11, 0.038, ((178, 104, 44), (150, 112, 48), (204, 150, 74), (112, 104, 52)), 0.45), 0.05, reach=0.05)
        life.add(f"alga-{k}", lambda k=k: algae(60 + k, 12, 0.11), 0.05, reach=0.03)
    # Matas que el agua caliente ya bañó de sílice.
    for k in range(2):
        def white(k=k):
            p = stand("rhynia", 95 + k, 26, 0.12, 1.8)
            rng = np.random.default_rng(k)
            p.c = [tone(rng, srgb(214, 204, 186), 0.12, 0.02) for _ in p.c]
            return p
        life.add(f"petrea-{k}", white, 0.24, reach=0.10)
    life.add("aracnido", lambda: trigonotarbid(0.004, 1), 0.004, {"CRAWL": ""}, 0.0016)
    life.add("aracnido-quieto", lambda: trigonotarbid(0.004, 5), 0.004, reach=0.0016)
    life.add("aracnido-grande", lambda: trigonotarbid(0.017, 9, True, (84, 60, 44), (50, 34, 26)), 0.016, reach=0.006)
    life.add("opilion", lambda: harvestman(0.006, 2), 0.022, reach=0.004)
    life.add("opilion-anda", lambda: harvestman(0.0045, 4), 0.018, {"CRAWL": "", "BODY": "0.0035"}, 0.003)
    life.add("ciempies", lambda: centipede(0.035, 3), 0.010, {"CRAWL": ""}, 0.004)
    life.add("colembolo", lambda: springtail(0.0015, 1), 0.0012, {"CRAWL": ""}, 0.0006)
    life.add("colembolo-quieto", lambda: springtail(0.0017, 6), 0.0012, reach=0.0006)
    life.add("acaro", lambda: mite(0.00042, 3), 0.0006, {"CRAWL": ""}, 0.0002)
    life.add("camaron", lambda: shrimp(0.003, 2), 0.0014, {"CRAWL": ""}, 0.0008)


enrol()
