"""La forma del fresno de `nordico`: tronco, tres raíces, ramas y copa. Se guarda en `data/arbol/` con nombres que empiezan por `n-`.

    .venv/bin/python -I blender/arbol/fresno.py [madera] [copa] [vestir]      (después de `relief.py nordico`)

Se modela cuatro veces más grande y con el pie en el origen: así valen las medidas de corteza, ramas y hojas del árbol del
Roraima (`forma.py`). Al guardar, todo pasa a metros de la maqueta.
"""

import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator, RegularGridInterpolator
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import plan as P  # noqa: E402
from campo import Box, Noise, blend, normals, only, pieces, plates, relax, scatter, skin  # noqa: E402
from comun import place  # noqa: E402
from comun.fields import smoothstep  # noqa: E402
from forma import COLUMNS, Bark, Limbs, chains_field, lump  # noqa: E402
from vestir import apart, by_axis, carry, charts, flatten, layers, lighten, mixed  # noqa: E402

place.choose("nordico")
OUT = place.DATA
S = P.ASH["scale"]
FOOT = np.array([*P.ASH["at"], P.ASH["foot"]])
STEP = 50.0
model = lambda p: (np.asarray(p, float) - FOOT) * S  # noqa: E731
real = lambda q: np.asarray(q, float) / S + FOOT  # noqa: E731
_G = np.load(OUT / "relief-nordico.npz")


def ground(x, y):
    """Altura del terreno en metros de la maqueta."""
    side = _G["z"].shape[0]
    at = np.linspace(-P.HALF, P.HALF, side + 1)[:-1] + P.HALF / side
    return RegularGridInterpolator((at, at), _G["z"][::-1], bounds_error=False, fill_value=None)(np.c_[np.ravel(y), np.ravel(x)]).reshape(np.shape(x))


# --- El tronco ------------------------------------------------------------------------------------
class Trunk:
    """Fuste con costillas que giran un poco al subir. Abajo cada costilla se abre en un contrafuerte."""

    def __init__(self):
        z, r = np.array(P.ASH["trunk"], float).T * S
        self.radius, self.low, self.high = PchipInterpolator(z, r), z[0], z[-1]
        rng = np.random.default_rng(7)
        self.turn = np.arange(COLUMNS) / COLUMNS * 2 * np.pi
        ridges = np.radians([12, 40, 68, 101, 128, 156, 184, 211, 237, 262, 296, 330])  # las de 101, 211 y 262 son las tres raíces
        self.fold = np.zeros(COLUMNS)
        for a, b in zip(ridges, np.r_[ridges[1:], ridges[0] + 2 * np.pi]):
            i = np.arange(int(np.ceil(a / (2 * np.pi) * COLUMNS)), int(np.ceil(b / (2 * np.pi) * COLUMNS)))
            t = np.clip((i / COLUMNS * 2 * np.pi - a) / (b - a), 0, 1) ** rng.uniform(0.75, 1.3)
            self.fold[i % COLUMNS] = np.sin(np.pi * t) ** 1.4 * rng.uniform(0.75, 1.15)
        self.flute = 0.5 * np.sin(29 * self.turn + 1.3) + 0.5 * np.sin(41 * self.turn + 2 * np.sin(3 * self.turn))
        self.depth = PchipInterpolator([self.low, 60, 360, 900, 2000, 4500, self.high], [0.46, 0.44, 0.34, 0.22, 0.15, 0.10, 0.05])
        self.slope = self.radius.derivative()

    def axis(self, z):
        return np.array([100 * np.sin(z / 1900), 70 * (np.sin(z / 1400 + 0.8) - np.sin(0.8))])

    def twist(self, z):
        return 0.55 * max(z, 0) / self.high

    def wide(self, z):
        """Radio de cada columna a esa altura."""
        z = float(np.clip(z, self.low, self.high))
        crest = np.clip(1 - self.fold, 0, 1) ** 2
        return float(self.radius(z)) * (1 - float(self.depth(z)) * self.fold + 0.42 * np.exp(-max(z, 0) / 330) * (crest - 0.35) + 0.018 * self.flute)

    def ring(self, z):
        z = float(np.clip(z, self.low, self.high))
        a = self.turn + self.twist(z)
        return self.axis(z) + np.stack([np.sin(a), np.cos(a)], 1) * self.wide(z)[:, None]

    def field(self, box):
        X, Y = np.meshgrid(box.x, box.y, indexing="ij")
        round_ = np.r_[self.turn, 2 * np.pi]
        for k, z in enumerate(box.z):
            if not self.low - 300 < z < self.high + 400:
                continue
            q = float(np.clip(z, self.low, self.high))
            x, y = self.axis(q)
            r = self.wide(q)
            far = np.hypot(X - x, Y - y) - np.interp(np.mod(np.arctan2(X - x, Y - y) - self.twist(q), 2 * np.pi), round_, np.r_[r, r[0]])
            far = far / np.sqrt(1 + min(abs(float(self.slope(q))), 1.4) ** 2)
            box.field[:, :, k] = np.maximum.reduce([far, np.full_like(far, self.low - z), np.full_like(far, z - self.high)])


# --- Las raíces -----------------------------------------------------------------------------------
def roots():
    """Las tres raíces y las que corren por el suelo. Cada una: grupo, puntos de su eje y radio, en metros de la maqueta."""
    h = lambda x, y, up=0.0: float(ground(x, y)) + up  # noqa: E731
    ix, iy, iz = P.ISLAND
    out = [("cielo", [(30, 352, 390), (175, 325, 492), (390, 285, 590), (ix - 420, iy + 70, iz - 250), (ix - 215, iy + 20, iz - 135), (ix - 40, iy, iz - 88), (ix + 120, iy - 25, iz - 60)], [86, 76, 64, 54, 44, 32, 13]),
           ("cielo", [(ix - 345, iy + 55, iz - 200), (ix - 275, iy + 62, iz - 105), (ix - 205, iy + 52, iz - 4), (ix - 150, iy + 38, iz + 15), (ix - 104, iy + 22, iz + 9), (ix - 66, iy + 6, iz - 1), (ix - 44, iy - 4, iz - 12)], [40, 35, 29, 22, 15, 9, 4]),
           ("cielo", [(ix - 300, iy + 45, iz - 180), (ix - 190, iy + 100, iz - 120), (ix - 60, iy + 140, iz - 85), (ix + 60, iy + 150, iz - 60)], [34, 27, 18, 7]),
           ("cielo", [(ix - 330, iy + 50, iz - 195), (ix - 220, iy - 50, iz - 145), (ix - 90, iy - 115, iz - 95), (ix + 50, iy - 140, iz - 62)], [34, 28, 19, 7]),
           ("cielo", [(ix - 160, iy + 14, iz - 118), (ix - 60, iy + 10, iz - 165), (ix + 10, iy + 20, iz - 235), (ix - 10, iy + 10, iz - 300)], [22, 16, 9, 3]),
           ("mimir", [(-60, 345, 214), (-210, 338, 214), (-380, 322, h(-380, 322, 78)), (-600, 312, h(-600, 312, 46)), (-800, 272, h(-800, 272, 34)), (-950, 226, h(-950, 226, 16)), (-1046, 196, h(-1046, 196, -34))], [108, 92, 74, 60, 47, 33, 15]),
           ("mimir", [(-770, 280, h(-770, 280, 30)), (-880, 320, h(-880, 320, 18)), (-1000, 330, h(-1000, 330, 5)), (-1130, 300, h(-1130, 300, -22))], [32, 24, 16, 7]),
           ("mimir", [(-850, 258, h(-850, 258, 22)), (-930, 160, h(-930, 160, 14)), (-1010, 95, h(-1010, 95, 2)), (-1090, 60, h(-1090, 60, -20))], [28, 21, 14, 6]),
           ("niflheim", [(-20, 300, 204), (-110, 140, 196), (-235, -90, h(-235, -90, 82)), (-420, -420, h(-420, -420, 52)), (-610, -730, h(-610, -730, 44)), (-790, -1000, h(-790, -1000, 46)), (-905, -1168, 62),
                         (-985, -1275, -32), (-1006, -1302, -180), (-972, -1250, -330), (-905, -1170, -455), (-868, -1120, -560)], [112, 98, 82, 70, 64, 61, 59, 57, 52, 43, 30, 15]),
           ("niflheim", [(-1000, -1296, -140), (-1052, -1330, -250), (-1068, -1322, -360), (-1040, -1290, -470)], [30, 25, 18, 10]),
           ("niflheim", [(-990, -1276, -270), (-930, -1262, -370), (-902, -1283, -458), (-898, -1290, -504)], [27, 20, 13, 8]),
           ("niflheim", [(-985, -1270, -90), (-900, -1300, -170), (-846, -1318, -270), (-838, -1300, -350)], [24, 19, 14, 9]),
           ("niflheim", [(-560, -650, h(-560, -650, 34)), (-690, -720, h(-690, -720, 22)), (-840, -760, h(-840, -760, 6)), (-960, -800, h(-960, -800, -14))], [30, 23, 14, 6])]
    rng = np.random.default_rng(9)
    for bearing, size in ((12, 430), (40, 330), (68, 470), (101, 300), (128, 420), (156, 340), (184, 400), (237, 380), (296, 450), (330, 360)):
        a = np.radians(bearing)
        d, s = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
        bend, wide = rng.uniform(-90, 90), rng.uniform(30, 44)
        line = []
        for far, up in ((130, 40), (210, 16), (0.62 * size + 110, 5), (0.85 * size + 120, -2), (size + 130, -14)):
            t = far / (size + 130)
            q = FOOT[:2] + d * far + s * (bend * t**2 + rng.normal(0, 9) * (far > 200))
            line.append((*q, h(*q, up)))
        out.append(("suelo", line, [wide * 1.5, wide * 1.2, wide * 0.72, wide * 0.42, 7]))
    return out


def skeleton(trunk):
    """Ramas y raíces en una sola lista de puntos. Devuelve también de qué grupo es cada línea."""
    at, wide, up = masses(trunk)
    limbs = Branches(trunk, at - up * (wide * 0.10)[:, None], wide)
    lines = limbs.chains()
    group = ["ramas"] * len(lines)
    points, radius = [limbs.at], [limbs.radius]
    n = len(limbs.at)
    rng = np.random.default_rng(15)
    for name, line, size in roots():
        p = model(line)
        run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        s = np.linspace(0, run[-1], max(6, int(run[-1] / 150)))
        q = CubicSpline(run, p)(s)
        r = np.interp(s, run, np.array(size) * S)
        wave = np.stack([np.sin(s / rng.uniform(420, 700) + rng.uniform(0, 6)) for _ in range(3)], 1) * [1, 1, 0.5]
        q = q + wave * (0.16 * r)[:, None] * np.clip(s / 600, 0, 1)[:, None]
        points.append(q)
        radius.append(r)
        lines.append(list(range(n, n + len(q))))
        group.append(name)
        n += len(q)
    return SimpleNamespace(at=np.concatenate(points), radius=np.concatenate(radius)), lines, np.array(group), (at, wide, up, limbs)


# --- La copa --------------------------------------------------------------------------------------
class Branches(Limbs):
    """Las de un fresno: salen altas, suben y acaban mirando arriba."""

    FROM = np.arange(3000, 7560, 130.0)
    CLIMB = 0.95
    END = (0.50, 0.72)
    THICK = 84


def masses(trunk, seed=11):
    """Centros, tamaños e inclinación de las masas de hojas, sobre una copa más alta que ancha y con claros."""
    rng = np.random.default_rng(seed)
    a, high, low, base = 4120.0, 2820.0, 2150.0, 6350.0
    n = 16000
    u, f = rng.uniform(-0.78, 1, n), rng.uniform(0, 2 * np.pi, n)
    c = np.sqrt(1 - u * u)
    way = np.c_[c * np.cos(f), c * np.sin(f), u]
    size = 1 + 0.17 * Noise(170)(way * [1, 1, 1.3] + 5, 0.62)  # lados que se alargan y otros que se quedan cortos
    tall = np.where(u > 0, high, low)
    dome = way * np.c_[np.full(n, a), np.full(n, a), tall] * size[:, None] + [*trunk.axis(base), base]
    keep = rng.random(n) < np.sqrt((c * high) ** 2 + (u * a) ** 2) / a * np.clip(1.15 + 1.2 * np.minimum(u, 0), 0.15, 1)
    dome, way, tall = dome[keep], way[keep], tall[keep]
    pick = list(scatter(dome, 1290.0, seed))
    wide = list(rng.uniform(560, 860, len(pick)))
    for small, big, room, share in ((370, 560, 0.84, 1.0), (230, 350, 0.90, 0.85)):
        for q in rng.permutation(len(dome)):
            r = rng.uniform(small, big)
            if (np.linalg.norm(dome[pick] - dome[q], axis=1) > room * (np.array(wide) + r)).all() and rng.random() < share:
                pick.append(q)
                wide.append(r)
    pick, wide = np.array(pick), np.array(wide)
    gap = Noise(171)(way[pick] * 1.0 + 9, 0.42)  # claros por los que se ven las ramas
    stay = gap > -0.50
    pick, wide = pick[stay], wide[stay]
    at = dome[pick] + rng.normal(0, [90, 90, 130], (len(pick), 3))
    out = way[pick] / np.c_[np.full(len(pick), a), np.full(len(pick), a), tall[pick]]
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    up = out * 0.36 + np.array([0, 0, 0.64])
    k = 34
    turn, far, z = rng.uniform(0, 2 * np.pi, k), rng.uniform(900, 2700, k), rng.uniform(5200, 8300, k)
    inner = np.c_[far * np.cos(turn), far * np.sin(turn), z]
    at, wide, up = np.r_[at, inner], np.r_[wide, rng.uniform(400, 640, k)], np.r_[up, np.tile([0, 0, 1.0], (k, 1))]
    return at, wide, up / np.linalg.norm(up, axis=1, keepdims=True)


def crown_field(box, at, wide, up, seed=9):
    """Cada masa es una nube de hojas: redonda por arriba, más plana por debajo, hecha de bultos con otros menores encima."""
    rng = np.random.default_rng(seed)
    for c, w, z_axis in zip(at, wide, up):
        x_axis = np.cross(z_axis, [0.3, 1.0, 0.1])
        x_axis /= np.linalg.norm(x_axis)
        frame = np.stack([x_axis, np.cross(z_axis, x_axis), z_axis])
        lump(box, c, frame, 0.66 * w, 0.46 * w, 0.24 * w, 60)
        n = int(rng.integers(9, 14))
        for k in range(n):
            far = w * (0.80 * np.sqrt((k + 0.6) / n) + rng.uniform(-0.07, 0.12))
            turn = k * 2.39996 + rng.normal(0, 0.4)
            r = w * rng.uniform(0.26, 0.45) * (1.08 - 0.25 * far / w)
            lift = 0.46 * w * np.sqrt(max(0, 1 - (far / (1.02 * w)) ** 2)) - 0.12 * w * (far / w) ** 2 + rng.normal(0, 0.09) * w
            if k % 4 == 3:
                lift = -0.45 * lift
            here = c + np.array([far * np.cos(turn), far * np.sin(turn), lift]) @ frame
            tall = r * rng.uniform(0.62, 0.90)
            lump(box, here, frame, r, tall, 0.50 * r, 0.22 * r)
            for _ in range(int(rng.integers(3, 6))):
                q = r * rng.uniform(0.32, 0.55)
                if q < 95:
                    continue
                e, g = rng.uniform(0.05, 1.0), rng.uniform(0, 2 * np.pi)
                e = np.sqrt(1 - e * e), e
                spot = np.array([0.86 * r * e[0] * np.cos(g), 0.86 * r * e[0] * np.sin(g), 0.80 * tall * e[1]])
                lump(box, here + spot @ frame, frame, q, 0.85 * q, 0.6 * q, 0.2 * q)
    rough = Noise(50)
    near = np.abs(box.field) < 500
    p = box.low + np.argwhere(near) * box.step
    box.field[near] += (105 * rough(p, 820, 2) + 52 * rough(p + 9000, 300)).astype(np.float32)


def crown():
    t0 = time.time()
    at, wide, up = masses(Trunk())
    box = Box((-6200, -6200, 3000), (6300, 6300, 11300), 58.0)
    crown_field(box, at, wide, up)
    v, f = skin(box)
    v = relax(v, f, 1, 0.5)
    group = np.bincount(place_of := pieces(f, len(v)))
    v, f, place_of = only(v, f, group[place_of[f[:, 0]]] > 150, place_of)
    n = normals(relax(v, f, 3, 0.6), f)
    print("copa", len(at), "masas", len(v), "puntos; alto", (v[:, 2].max() / S + FOOT[2]).round(), "bajo", (v[:, 2].min() / S + FOOT[2]).round(), "ancho", (np.ptp(v[:, 0]) / S).round(), round(time.time() - t0, 1))
    np.savez(OUT / "n-copa-fina.npz", v=v, f=f, normal=n)
    np.savez(OUT / "n-copa-campo.npz", field=box.field.astype(np.float16), low=box.low, step=box.step)
    leaves(v, f, n)


def shades(p):
    """De hoja oscura (0) a hoja nueva (1)."""
    return np.clip(0.5 + 0.40 * Noise(160)(p, 1500, 2) + 0.32 * Noise(164)(p, 380, 2), 0, 1)


def leaves(v, f, n, seed=14, wanted=15800):
    """Los ramilletes de hojas que cubren la copa: sitio, ancho, hacia dónde miran y tono."""
    rng = np.random.default_rng(seed)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    weight = area * smoothstep(-1.05, -0.30, n[f].mean(1)[:, 2])
    some = rng.choice(len(f), 150_000, p=weight / weight.sum())
    s, t = np.sqrt(rng.random(len(some)))[:, None], rng.random(len(some))[:, None]
    p = a[some] * (1 - s) + b[some] * s * (1 - t) + c[some] * s * t
    way = n[f[some]].mean(1)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    size = np.clip(142 * np.exp(rng.normal(0, 0.26, len(p))) * (1 + 0.22 * Noise(165)(p, 1300)), 80, 260)
    pick = scatter(p, size * 0.78, seed)
    print("superficie", round(weight.sum() / 1e6), "ramilletes", len(pick), "caben")
    pick = pick[:wanted]
    p, way, size = p[pick], way[pick], size[pick]
    lift = np.where(rng.random(len(p)) < 0.24, rng.uniform(0.10, 0.48, len(p)), -0.10)  # una de cada cuatro sobresale, y el contorno no queda recortado
    np.savez(OUT / "n-hojas.npz", at=real(p + way * (size * lift)[:, None]), size=size / S, way=way, tone=np.clip(shades(p) + rng.normal(0, 0.17, len(p)), 0, 1))


# --- La madera ------------------------------------------------------------------------------------
def wood():
    t0 = time.time()
    trunk = Trunk()
    bones, lines, group, (at, wide, up, limbs) = skeleton(trunk)
    print("masas", len(at), "ramas", (group == "ramas").sum(), "del tronco", sum(q[0] < limbs.stem for q in lines[: (group == "ramas").sum()]), "grueso mayor", (limbs.radius[limbs.stem:].max() / S).round())
    bump = Noise(21)
    box = Box((-5400, -7300, -2720), (5400, 5400, 10700), STEP)
    trunk.field(box)
    trunk_field = box.field.copy()
    limb_field = chains_field(box, bones, lines, bump)
    box.field = blend(trunk_field, limb_field, 240)
    v, f = skin(box)
    print("piel", len(v), len(f), box.shape, round(time.time() - t0, 1))
    v = relax(v, f, 1, 0.4)
    n = normals(relax(v, f, 8, 0.6), f)
    bark = Bark(trunk, bones, lines)
    row, column, grow = bark.on_trunk(v)
    i, way = bark.on_limb(v)
    share = smoothstep(-160, 160, box.at(v, trunk_field) - box.at(v, limb_field))
    way = way * np.sign((way * grow).sum(1) + 1e-6)[:, None]
    along = grow * (1 - share)[:, None] + way * share[:, None]
    along -= n * (along * n).sum(1)[:, None]
    along /= np.maximum(np.linalg.norm(along, axis=1, keepdims=True), 1e-6)
    size = np.interp(v[:, 2], [0, 1200, 4000, 7000], [190, 165, 140, 110]) * (1 - share) + np.clip(0.42 * bark.size[i], 52, 150) * share
    bent = v + size[:, None] * np.stack([0.30 * Noise(30 + k)(v / size[:, None], 1.6) + 0.55 * Noise(33 + k)(v / size[:, None], 7) for k in range(3)], 1)
    seeds = scatter(v, size * 1.5, 8)
    plate, crack, _ = plates(bent, along, size, seeds, 5.0, 36)
    rng = np.random.default_rng(4)
    tone = rng.normal(0, 1, len(seeds))
    groove = smoothstep(0.0, 0.5, crack)
    across = np.cross(n, along)
    fibre = Noise(40)(np.c_[(v * across).sum(1), (v * along).sum(1) / 7, share * 700], 120, 2)
    ridge = 1 - np.abs(Noise(41)(np.c_[(v * across).sum(1), (v * along).sum(1) / 9, share * 900], 330))
    rise = (groove - 1) * 0.40 * size + 0.10 * size * np.clip(tone[plate], -1.5, 1.5) * groove + 0.10 * size * fibre + 0.24 * size * (ridge - 0.7)
    moved = relax(v + n * rise[:, None], f, 1, 0.25)
    print("placas", len(seeds), round(time.time() - t0, 1))
    np.savez(OUT / "n-madera-fina.npz", base=v, v=moved, f=f, groove=groove, tone=tone[plate], share=share, fibre=fibre)
    np.savez(OUT / "n-esqueleto.npz", mass=at, wide=wide, up=up)


# --- Vestir ---------------------------------------------------------------------------------------
def dress_crown(wanted):
    d = np.load(OUT / "n-copa-fina.npz")
    v, f = lighten(d["v"], d["f"], wanted)
    (n,) = carry(d["v"], v, d["normal"])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
    light = shades(v)
    c = np.tile([0.225, 0.290, 0.160], (len(v), 1))
    c = mixed(c, [0.385, 0.410, 0.190], smoothstep(0.55, 1.0, light))
    c = mixed(c, [0.145, 0.205, 0.140], smoothstep(0.45, 0.0, light))
    c *= mixed(np.tile([0.60, 0.68, 0.72], (len(v), 1)), [1.0, 1.0, 1.0], smoothstep(-0.55, 0.20, n[:, 2]))
    plane, part = by_axis(v, f, n)
    plane = flatten(v, f, plane, part) / S
    tile, _ = layers(plane, part, P.TILES["follaje"], 1)
    _, light = layers(plane, apart(f, plane, part), 1.0)
    np.savez(OUT / "n-copa.npz", v=real(v), f=f, color=c, tile=tile, light=light)
    print("copa", len(v), "puntos", len(f), "triángulos", part.max() + 1, "trozos")


def dress_wood(wanted):
    trunk = Trunk()
    bones, lines, group, _ = skeleton(trunk)
    bark = Bark(trunk, bones, lines)
    d = np.load(OUT / "n-madera-fina.npz")
    v, f = d["v"], d["f"]
    crown_ = np.load(OUT / "n-copa-campo.npz")
    box = Box(crown_["low"], crown_["low"] + 1, float(crown_["step"]))
    deep = np.where(v[:, 2] > crown_["low"][2] + 100, box.at(v, crown_["field"].astype(np.float32)), 9e3)
    x, y, z = real(v).T
    under = (z < ground(x, y) - 7) & (np.hypot(x, y) < P.RADIUS - 6)
    away = (deep < -150)[f].all(1) | under[f].all(1)
    names = ("groove", "tone", "share", "fibre", "base")
    v, f, *values = only(v, f, ~away, *(d[k] for k in names))
    v2, f = lighten(v, f, wanted)
    groove, tone, share, fibre, base = carry(v, v2, *values)
    v = v2
    row, column = bark.on_sheet(base)
    n = normals(v, f)
    i, _ = bark.on_limb(base)
    mine = group[bark.who[i]]
    p = real(v)
    c = np.tile([0.475, 0.470, 0.440], (len(v), 1))
    wash = Noise(61)(v, 1500, 2)
    c = mixed(c, [0.60, 0.585, 0.53], 0.55 * np.clip(wash, 0, 1))
    c = mixed(c, [0.33, 0.315, 0.30], 0.6 * np.clip(-wash, 0, 1))
    c = mixed(c, [0.62, 0.64, 0.54], 0.55 * smoothstep(0.35, 0.75, Noise(66)(v, 260, 2)))  # liquen
    c *= np.clip(1 + 0.17 * tone + 0.10 * fibre, 0.55, 1.5)[:, None]
    root = share * np.isin(mine, ["cielo", "mimir", "niflheim", "suelo"])
    moss = smoothstep(0.10, 0.75, n[:, 2] + 0.55 * Noise(62)(v, 520, 2)) * np.clip(0.30 + 0.45 * share + 0.45 * root, 0, 1)
    c = mixed(c, [0.27, 0.38, 0.17], 0.78 * moss)
    # El barro blanco con que lo riegan: escurre por el tronco, y salpica las raíces de cerca.
    run = Noise(67)(v * [1, 1, 0.20], 270, 2) + 0.35 * Noise(68)(v, 1100)
    clay = smoothstep(0.14, 0.46, run + 0.25 * smoothstep(1400, 200, v[:, 2])) * smoothstep(2900, 1500, v[:, 2] + 500 * Noise(69)(v * [1, 1, 0.1], 330)) * smoothstep(1700, 1100, np.hypot(v[:, 0], v[:, 1]))
    c = mixed(c, [1.0, 0.98, 0.92], 0.92 * clay)
    # Escarcha en las dos raíces frías.
    cold = root * (np.where(mine == "mimir", smoothstep(-760, -960, p[:, 0]), 0) + np.where(mine == "niflheim", smoothstep(20, -220, p[:, 2]), 0))
    c = mixed(c, [0.86, 0.96, 1.0], 0.75 * cold * smoothstep(-0.35, 0.5, n[:, 2] + 0.7 * Noise(70)(v, 420, 2)))
    c = np.clip(c, 0, 1) * (0.30 + 0.70 * groove)[:, None]
    # Los trozos, como en el Roraima: gajos del tronco y tramos de rama o de raíz.
    middle = base[f].mean(1)
    r, k = bark.on_sheet(middle)
    i, _ = bark.on_limb(middle)
    limb = share[f].mean(1) > 0.5
    gore = 100
    around = np.arctan2(((middle - bark.at[i]) * np.cross(bark.way[i], bark.side[i])).sum(1), ((middle - bark.at[i]) * bark.side[i]).sum(1))
    label = np.where(limb, 10**7 + bark.who[i] * 1000 + np.floor(bark.run[i] / 1300).astype(int) * 4 + np.floor((around + np.pi) / (2 * np.pi) * 3).clip(0, 2).astype(int),
                     np.floor(k % COLUMNS / gore).astype(int) * 10 + np.searchsorted([420, 1200, 2400, 4000, 5600], middle[:, 2]))
    names, code = np.unique(label, return_inverse=True)
    part, kept = charts(f, code.ravel())
    label = names[kept]
    corner, each = f.ravel(), np.repeat(label, 3)
    plane = np.zeros((len(corner), 2))
    on = each < 10**7
    q = corner[on]
    plane[on] = np.stack(bark.spread_out(row[q], column[q], each[on] // 10 * gore + gore / 2), 1)
    for who in np.unique((each[~on] - 10**7) // 1000):
        some = ~on & ((each - 10**7) // 1000 == who)
        own = np.nonzero(bark.who == who)[0]
        q = base[corner[some]]
        j = own[cKDTree(bark.at[own]).query(q)[1]]
        e = q - bark.at[j]
        turn = np.arctan2((e * np.cross(bark.way[j], bark.side[j])).sum(1), (e * bark.side[j]).sum(1))
        want = ((each[some] - 10**7) % 1000 % 4 + 0.5) / 3 * 2 * np.pi - np.pi
        plane[some] = np.c_[((turn - want + np.pi) % (2 * np.pi) - np.pi) * bark.size[j], bark.run[j] + (e * bark.way[j]).sum(1)]
    plane = flatten(v, f, plane.reshape(-1, 3, 2), part) / S
    tile, _ = layers(plane, part, P.TILES["corteza"], 2)
    alone = apart(f, plane, part)
    print("trozos", part.max() + 1, "y, sin los que se montaban,", alone.max() + 1)
    _, light = layers(plane, alone, 1.0)
    tile, light = tile.reshape(-1, 3, 2), light.reshape(-1, 3, 2)
    # Tronco, ramas y cada raíz van aparte: así la página sabe por dónde se puede pasar.
    of = np.where(label >= 10**7, group[np.clip((label - 10**7) // 1000, 0, len(group) - 1)], "tronco")
    of = np.where(of == "suelo", "tronco", of)
    for name in ("tronco", "ramas", "cielo", "mimir", "niflheim"):
        some = of == name
        v2, f2, c2 = only(p, f, some, c)
        t2, l2 = tile[some], light[some]
        if name == "tronco":  # el asiento, bajo tierra: con él la página sabe que es macizo
            flat, cells = seat(trunk)
            patch = (flat[:, :2] - flat[:, :2].min(0))[cells] * 2e-5 + l2.reshape(-1, 2).max(0) + [40.0, 0.0]
            f2 = np.r_[f2, cells + len(v2)]
            v2, c2 = np.r_[v2, flat], np.r_[c2, np.full((len(flat), 3), 0.02)]
            t2, l2 = np.r_[t2, np.zeros((len(cells), 3, 2)) + (flat[:, :2] * 1e-4)[cells]], np.r_[l2, patch]
        np.savez(OUT / f"n-{name}.npz", v=v2, f=f2, color=c2, tile=t2.reshape(-1, 2), light=l2.reshape(-1, 2))
        print(name, len(v2), "puntos", len(f2), "triángulos")


def seat(trunk, step=19.0, low=60.0):
    """Suelo de cuadros escondido dentro del tronco, a ras del pie."""
    x = np.arange(-300, 300, step)
    gx, gy = (q.ravel() for q in np.meshgrid(x, x))
    keep = np.hypot(gx + step / 2, gy + step / 2) < 175
    q = np.c_[gx, gy][keep] + FOOT[:2]
    corners = np.concatenate([q, q + [step, 0], q + [step, step], q + [0, step]])
    points, where = np.unique(corners.round(3), axis=0, return_inverse=True)
    a, b, c, d = where.reshape(4, -1)
    return np.c_[points, np.full(len(points), low)], np.r_[np.c_[a, b, c], np.c_[a, c, d]]


if __name__ == "__main__":
    what = sys.argv[1:] or ["madera", "copa", "vestir"]
    if "madera" in what:
        wood()
    if "copa" in what:
        crown()
    if "vestir" in what:
        dress_crown(42_000)
        dress_wood(64_000)
