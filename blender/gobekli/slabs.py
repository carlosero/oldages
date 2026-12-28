"""Los pilares en T: medidas de cabeza y fuste, forma de piedra gastada y sitio de cada cara tallada.

No usa Blender, para que `relieves.py` y las obras hagan las mismas cuentas. Cada pilar tiene sus propios
ejes: `x` sigue su largo (hacia el rumbo que da el plano), `y` su grueso y `z` la altura. Las cuatro caras
se numeran 0 (+x), 1 (+y), 2 (-x) y 3 (-y).
"""

from math import cos, radians, sin

import numpy as np

import plan as P

ARC = (45.0, 0.0)  # la esquina redondeada, de su mitad a la cara plana
Q = 1 - cos(radians(45))
GAP = 0.05  # lo que queda sin tallar bajo la cabeza

# Lo que el plano no dice o dice mal: cabeza y fuste en metros. El resto sale de las proporciones comunes.
OWN = {
    "P18": {"head_high": 1.35, "r": 0.048}, "P31": {"head_high": 1.35, "r": 0.046},
    "P37": {"head_high": 1.20}, "P35": {"head_high": 1.20},
    "P9": {"head_high": 1.03}, "P10": {"head_high": 1.03}, "P51": {"head_high": 1.05}, "P63": {"head_high": 1.05},
    "P43": {"head": (1.62, 0.31), "head_high": 1.60, "shaft": (1.06, 0.29), "shift": -0.055, "r": 0.034},
    "P12": {"head_high": 1.28, "shaft": (1.22, 0.62), "r": 0.05},
    "P22": {"shaft": (0.86, 0.255), "r": 0.026}, "P30": {"shaft": (0.60, 0.27), "r": 0.026}, "P20": {"shaft": (1.07, 0.30), "r": 0.026},
    "P19": {"shaft": (1.20, 0.42)}, "P26": {"shaft": (0.80, 0.34)}, "P57": {"shaft": (0.90, 0.40)},
}
# Los pilares del centro se apoyan en un pedestal: medio largo, medio ancho y alto a la vista.
BASES = {"P18": (1.10, 0.62, 0.25), "P31": (1.06, 0.60, 0.25), "P37": (1.02, 0.62, 0.25), "P35": (1.02, 0.62, 0.25)}
AWAY = {"P57-fuste-este": 45}  # la que el nombre no aclara
COMPASS = {"norte": 0, "este": 90, "sur": 180, "oeste": 270}


def shape(name):
    """Medidas de un pilar en sus propios ejes."""
    p, own = P.PILLARS[name], OWN.get(name, {})
    long, thick = own.get("head", (p["largo"], p["ancho"]))
    top = p["base"] + p["alto"]
    tall = own.get("head_high", min(1.1, 0.28 * p["alto"]))
    shaft = own.get("shaft", (0.68 * long, 0.86 * thick))
    return {"at": (p["e"], p["n"]), "turn": p["rumbo"], "head": (long / 2, thick / 2), "shaft": (shaft[0] / 2, shaft[1] / 2), "shift": own.get("shift", 0.0),
            "neck": top - tall, "top": top, "base": p["base"], "foot": p["base"] - (0.04 if name in BASES else 0.6),
            "r": own.get("r", min(0.05, 0.13 * thick)), "rise": 0.035 * long}


def turn_of(name, z=None):
    """Rumbo al que mira una cara, por su nombre: la cara del pilar que más se acerca a ese punto cardinal."""
    pillar, _, side = name.split("-")
    if name in AWAY:
        return AWAY[name]
    first = P.PILLARS[pillar]["rumbo"]
    away = lambda b: abs((b - COMPASS[side] + 180) % 360 - 180)  # noqa: E731
    return min(((first + 90 * k) % 360 for k in range(4)), key=away)


bearing = turn_of


def side_of(name):
    """Número de la cara: 0 mira hacia el rumbo del pilar y las demás siguen en sentido contrario al reloj."""
    return int(round((P.PILLARS[name.split("-")[0]]["rumbo"] - turn_of(name)) % 360 / 90)) % 4


def frame(name):
    """Sitio de una cara tallada en los ejes de su pilar: su número, media anchura, distancia al eje, alturas y radio de las esquinas."""
    pillar, part, _ = name.split("-")
    s, k = shape(pillar), side_of(name)
    if part == "base":
        long, wide, high = BASES[pillar]
        return {"k": k, "half": 0.60, "deep": (long if k % 2 == 0 else wide) + 0.004, "low": s["base"] - high, "high": s["base"] - 0.01, "r": 0.0, "shift": 0.0, "all": False}
    a, b = s["head" if part == "cabeza" else "shaft"]
    half, deep = (b, a) if k % 2 == 0 else (a, b)
    low, high = (s["neck"] + s["rise"] + Q * s["r"], s["top"] - Q * s["r"]) if part == "cabeza" else (s["base"] + (0.03 if pillar in BASES else 0.12), s["neck"] - GAP)
    return {"k": k, "half": half, "deep": deep, "low": low, "high": high, "r": s["r"], "shift": s["shift"] if part == "fuste" else 0.0, "all": part == "cabeza"}


def face(name):
    """Ancho y alto del lienzo de una cara: llega hasta la mitad de cada esquina redondeada."""
    f = frame(name)
    return 2 * (f["half"] - Q * f["r"]), f["high"] - f["low"]


def fall(d, r):
    """Cuánto se hunde una esquina redondeada, y su giro, a `d` metros de la arista."""
    if r <= 0:
        return np.zeros_like(d), np.zeros_like(d)
    s = np.clip((r - d) / r, 0, 1)
    return r * (1 - np.sqrt(1 - s**2)), np.arcsin(s)


def hollow(name, u, v):
    """Hundimiento de los bordes redondeados en cada punto del lienzo."""
    f = frame(name)
    s = np.abs(np.asarray(u) - (f["half"] - Q * f["r"]))
    out = fall(f["half"] - s, f["r"])[0]
    if f["all"]:
        high = f["high"] - f["low"]
        out = out + fall(np.minimum(v, high - np.asarray(v)) + Q * f["r"], f["r"])[0]
    return out


def noise(name):
    """Ondas suaves y golpes de una piedra trabajada a mano, iguales para el cuerpo y para sus caras talladas."""
    rng = np.random.default_rng(int(name[1:]) * 7 + 3)
    s = shape(name)
    waves = [(rng.normal(size=3), rng.normal(size=3), rng.uniform(0, 2 * np.pi), size) for size in (1.4, 0.9, 0.55, 0.36) for _ in range(4)]
    chips = []
    for _ in range(int(6 + 5 * s["head"][0])):
        a, b = s["head"] if rng.random() < 0.7 else s["shaft"]
        sx, sy = rng.choice([-1, 1], 2)
        head = a == s["head"][0]
        edge = rng.integers(0, 3) if head else 0
        x, y = sx * a, sy * b
        z = rng.uniform(s["neck"], s["top"]) if head else rng.uniform(s["base"], s["neck"])
        if edge == 1:
            x, z = rng.uniform(-a, a), s["top"]
        elif edge == 2:
            x, z = rng.uniform(-a, a), s["neck"] + s["rise"]
        into = np.array([-0.6 * sx if edge == 0 else 0.0, -sy, 0.0 if edge == 0 else -0.8 if edge == 1 else 0.8])
        chips.append((np.array([x, y, z]), into / np.linalg.norm(into), rng.uniform(0.05, 0.15), rng.uniform(0.010, 0.034)))
    lean = rng.normal(0, 0.006, 2) * (0.15 if name in BASES else 1.0)
    return waves, chips, lean


def warp(name, p, _seen={}):  # noqa: B006
    """Lleva puntos de la forma perfecta del pilar a la de verdad: ondulada, golpeada y no del todo a plomo."""
    if name not in _seen:
        _seen[name] = noise(name)
    waves, chips, lean = _seen[name]
    s = shape(name)
    p = np.asarray(p, float)
    out = p.copy()
    for k, way, phase, size in waves:
        k = k / np.linalg.norm(k) * 2 * np.pi / size
        out += 0.0032 * size**0.7 * np.sin(p @ k + phase)[:, None] * way
    for c, into, r, deep in chips:
        out += deep * np.exp(-((p - c) ** 2).sum(1) / r**2)[:, None] * into
    out[:, :2] += lean * (p[:, 2:] - s["base"])
    return out


def world(name, p):
    """De los ejes del pilar a los del plano."""
    s = shape(name)
    c, k = cos(radians(s["turn"])), sin(radians(s["turn"]))
    p = np.asarray(p, float)
    return np.c_[s["at"][0] + p[:, 0] * k - p[:, 1] * c, s["at"][1] + p[:, 0] * c + p[:, 1] * k, p[:, 2]]


OUT = np.array([(1, 0), (0, 1), (-1, 0), (0, -1)], float)  # hacia dónde mira cada cara
RIGHT = np.array([(0, 1), (-1, 0), (0, -1), (1, 0)], float)  # la derecha de quien la mira


def on_face(name, u, v, h):
    """Puntos del lienzo de una cara (metros a la derecha, hacia arriba y hacia fuera) en el plano de la maqueta."""
    f, pillar = frame(name), name.split("-")[0]
    s = np.asarray(u) - (f["half"] - Q * f["r"])
    deep, turn = fall(f["half"] - np.abs(s), f["r"])
    side = np.sign(s) * np.sin(turn) * h
    z = f["low"] + np.asarray(v)
    out = np.cos(turn) * h - deep
    if f["all"]:
        high = f["high"] - f["low"]
        up = np.sign(v - high / 2)
        d2, t2 = fall(np.minimum(v, high - v) + Q * f["r"], f["r"])
        out = np.cos(turn) * np.cos(t2) * h - deep - d2
        z = z + up * np.sin(t2) * h
    p = OUT[f["k"]] * (f["deep"] + out)[:, None] + RIGHT[f["k"]] * (s + side)[:, None]
    p = np.c_[p[:, 0] + f["shift"], p[:, 1], z]
    return world(pillar, p if f["r"] == 0 else warp(pillar, p))


def section(a, b, r, nx, ny):
    """Contorno de un corte, cara por cara en sentido contrario al reloj, y qué puntos son mitad de esquina."""
    pts, own = [], []
    for k in range(4):
        half, deep, n = (b, a, ny) if k % 2 == 0 else (a, b, nx)
        s = [-half + r - r * sin(radians(t)) for t in ARC]
        d = [r * (1 - cos(radians(t))) for t in ARC]
        s += list(np.linspace(-half + r, half - r, n + 2)[1:-1]) + [-q for q in s[::-1]][:-1]
        d += [0.0] * n + d[::-1][:-1]
        for i, (x, y) in enumerate(zip(s, d)):
            pts.append(OUT[k] * (deep - y) + RIGHT[k] * x)
            own.append((k, i == 0))
    return np.array(pts), own


def body(name, faces=(), fine=0.34):
    """Cuerpo del pilar: puntos, caras, coordenadas de imagen en metros y a qué trozo pertenece cada cara.

    Detrás de las caras talladas se hunde un poco, y esas caras, que nadie ve, llevan el trozo -1.
    """
    s = shape(name)
    (a, b), (c, d), r = s["head"], s["shaft"], s["r"]
    nx, ny = max(2, round(2 * a / fine) - 1), max(0, round(2 * b / 0.45) - 1)
    frames = [frame(f"{f}") for f in faces if "-base-" not in f]
    cuts = sorted({q for f in frames if not f["all"] for q in (f["low"], f["high"])})
    steps = lambda lo, hi: list(np.linspace(lo, hi, max(2, round((hi - lo) / fine) + 1)))  # noqa: E731
    zs = sorted(set(np.round(steps(s["foot"], s["neck"] - GAP) + cuts, 4)))
    zs = [z for i, z in enumerate(zs) if i in (0, len(zs) - 1) or z in np.round(cuts, 4) or min(z - zs[i - 1], zs[i + 1] - z) > 0.08]
    low, high = s["neck"] + s["rise"], s["top"]
    rings = [(z, c, d, r, s["shift"]) for z in zs]
    rings += [(s["neck"], c + 0.012, d + 0.008, r, s["shift"]), (low - 0.3 * s["rise"], a - 1.2 * r, b - 1.2 * r if b - 1.2 * r > d + 0.01 else d + 0.5 * (b - d), r * 0.8, 0.0),
              (low + Q * r, a - Q * r, b - Q * r, r, 0.0), (low + r, a, b, r, 0.0)]
    rings += [(z, a, b, r, 0.0) for z in steps(low + r, high - r)[1:]]
    rings += [(high - Q * r, a - Q * r, b - Q * r, r, 0.0), (high, a - r, b - r, r * 0.8, 0.0)]
    grid, run, along, own, sunk = [], 0.0, [], None, []
    for i, (z, la, lb, lr, shift) in enumerate(rings):
        p, own = section(la, lb, lr, nx, ny)
        head, low_ = i >= len(zs) + 1, np.zeros(len(p), bool)
        for f in frames:
            if f["all"] == head and f["low"] + 1e-3 < z < f["high"] - 1e-3:
                inner = np.array([k == f["k"] and not first for k, first in own])
                p[inner] -= OUT[f["k"]] * 0.05
                low_ |= inner
        sunk.append(low_)
        grid.append(np.c_[p[:, 0] + shift, p[:, 1], np.full(len(p), z)])
        if i:
            run += float(np.median(np.linalg.norm(grid[-1] - grid[-2], axis=1)))
        along.append(run)
    n, m = len(own), len(grid)
    v = np.vstack(grid)
    length = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([section(a, b, r, nx, ny)[0], section(a, b, r, nx, ny)[0][:1]]), axis=0), axis=1))]
    f, uv, group = [], [], []
    for i in range(m - 1):
        for j in range(n):
            k = (j + 1) % n
            f.append((i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j))
            hidden = sunk[i][j] or sunk[i][k] or sunk[i + 1][j] or sunk[i + 1][k]
            group.append(-1 if hidden else 0)
            uv.append([(length[j], along[i]), (length[j + 1], along[i]), (length[j + 1], along[i + 1]), (length[j], along[i + 1])])
    # La tapa: tiras de lado a lado y un remate en cada extremo.
    size = [sum(1 for k, _ in own if k == q) for q in range(4)]
    top = (m - 1) * n
    s1, s2, s3 = size[0], size[0] + size[1], size[0] + size[1] + size[2]
    left, right = list(range(s1, s2 + 1)), [q % n for q in range(n, s3 - 1, -1)]
    for i in range(len(left) - 1):
        f.append((top + right[i], top + left[i], top + left[i + 1], top + right[i + 1]))
    f.append(tuple(top + q for q in range(0, s1 + 1)))
    f.append(tuple(top + q for q in range(s2, s3 + 1)))
    uv += [[tuple(v[q][:2]) for q in face] for face in f[len(uv):]]
    group += [12] * (len(f) - len(group))
    return world(name, warp(name, v)), f, uv, group


def base(name):
    """Pedestal labrado en la roca, con los cantos gastados."""
    long, wide, high = BASES[name]
    s = shape(name)
    rings = [(s["base"] - high - 0.10, long + 0.05, wide + 0.05, 0.10), (s["base"] - high, long, wide, 0.10), (s["base"] - 0.03, long - 0.004, wide - 0.004, 0.09),
             (s["base"], long - 0.035, wide - 0.035, 0.07)]
    grid = [np.c_[section(a, b, r, 5, 3)[0], np.full(len(section(a, b, r, 5, 3)[0]), z)] for z, a, b, r in rings]
    n, v = len(grid[0]), np.vstack(grid)
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(grid) - 1) for j in range(n)]
    f.append(tuple((len(grid) - 1) * n + q for q in range(n)))
    return world(name, v), f
