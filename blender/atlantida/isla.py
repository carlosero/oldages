"""La isla del banco Majuán: el cabo visto de cerca, la roca, los pinares, las aves y las focas.

La comparten `evidencia` y `posible`. La gente y sus campamentos están en `campamento.py`.
Casi todo depende de la altura del mar: los pinos desaparecen cuando se les moja el pie, los troncos secos solo salen
junto a la orilla, y las aves y las focas la siguen cuesta arriba. De eso se encarga el movimiento `SHORE`.
"""

from math import atan2, cos, hypot, pi, radians, sin

import numpy as np

import plan as P
from comun import life, place
from comun.fields import smoothstep
from comun.shapes import Part, srgb, to_object
from piezas import coat, means, sprigs, tone, wear

DIP = 90.0 - P.STRIKE  # giro de lo que sigue las capas de roca
DRY = {"SHORE": "-1000.0, 0.4"}  # está hasta que se le moja el pie
STOPS = (-101.0, -96.0, -86.0, -75.0)
STONE = srgb(162, 150, 130)
PINE, JUNIPER, LENTISK, ROSEMARY, OAK = (104, 122, 62), (62, 84, 52), (86, 100, 52), (118, 124, 88), (74, 88, 56)
SILVER = srgb(176, 164, 146)


# --- Leer el terreno ------------------------------------------------------------------------------
class Land:
    """Las rejillas del relieve, para preguntar por un punto: altura, bosque, matas, roca y arena."""

    def __init__(self, version):
        d = np.load(place.DATA / f"relief-{version}.npz")
        self.grids = {k: d[k] for k in ("z", "wood", "bush", "rock", "sand", "rib")}
        self.n = self.grids["z"].shape[0]

    def cell(self, x, y):
        k = (self.n - 1) / (2 * P.HALF)
        return np.clip(np.rint((P.HALF - np.asarray(y)) * k), 0, self.n - 1).astype(int), np.clip(np.rint((np.asarray(x) + P.HALF) * k), 0, self.n - 1).astype(int)

    def at(self, name, x, y):
        i, j = self.cell(x, y)
        return self.grids[name][i, j]


def cape(x, y):
    """Metros hasta la línea del cabo, que es lo que se ve de cerca."""
    p, best = np.array(P.FOCUS), np.full(np.shape(x), 1e9)
    for a, b in zip(p[:-1], p[1:]):
        t = np.clip(((x - a[0]) * (b - a)[0] + (y - a[1]) * (b - a)[1]) / ((b - a) ** 2).sum(), 0, 1)
        best = np.minimum(best, np.hypot(x - a[0] - t * (b - a)[0], y - a[1] - t * (b - a)[1]))
    return best


def camp(x, y, room=0.0):
    """Si cae dentro de uno de los tres campamentos o del sendero que los une."""
    c = list(P.CAMPS.values())
    inside = np.min([np.hypot(np.asarray(x) - a, np.asarray(y) - b) - r for a, b, _, r in c], axis=0) < room
    way = np.full(np.shape(x), 1e9)
    for (ax, ay, *_), (bx, by, *_) in zip(c[:-1], c[1:]):
        dx, dy = bx - ax, by - ay
        t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        way = np.minimum(way, np.hypot(x - ax - t * dx, y - ay - t * dy))
    return inside | (way < 2.0 + 0.6 * room)


def sow(rng, count, weight, gap, area=None, tries=40):
    """Hasta `count` puntos al azar, más juntos donde `weight(x, y)` es mayor y nunca a menos de `gap` metros."""
    (x0, x1), (y0, y1) = area or ((-P.RADIUS, P.RADIUS), (-P.RADIUS, P.RADIUS))
    full, out = {}, []
    for _ in range(tries):
        x, y = rng.uniform(x0, x1, 4 * count), rng.uniform(y0, y1, 4 * count)
        keep = (np.hypot(x, y) < P.RADIUS - 8) & (rng.uniform(0, 1, len(x)) < weight(x, y))
        for q in zip(x[keep], y[keep]):
            c = int(q[0] // gap), int(q[1] // gap)
            if any(hypot(q[0] - r[0], q[1] - r[1]) < gap for i in (-1, 0, 1) for j in (-1, 0, 1) for r in full.get((c[0] + i, c[1] + j), ())):
                continue
            full.setdefault(c, []).append(q)
            out.append(q)
            if len(out) == count:
                return out
    return out


# --- El suelo del cabo ----------------------------------------------------------------------------
def sheet(version):
    """Hoja fina de suelo, con arena, tierra o roca según lo que haya pintado debajo."""
    d, paint = np.load(place.DATA / "cabo.npz"), np.load(place.DATA / f"cabo-{version}.npz")
    v, f, color, kind = d["v"].astype(float), d["f"], paint["color"], paint["kind"]
    a, b, c = (v[f[:, k]] for k in range(3))
    face = np.cross(b - a, c - a)
    normal = np.zeros_like(v)
    for k in range(3):
        np.add.at(normal, f[:, k], face)
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    who = np.sort(kind[f], axis=1)[:, 1]
    middle = v[f].mean(1)
    near = np.hypot(middle[:, 0] - 1262, middle[:, 1] + 432) < 46
    for k, name in enumerate(("arena", "suelo", "roca")):
        for where, some, density in (("cerca", near, 2.6), ("lejos", ~near & (middle[:, 1] > -660), 1.0), ("roca", ~near & (middle[:, 1] <= -660), 0.55)):
            faces = f[(who == k) & some]
            if not len(faces):
                continue
            used, own = np.unique(faces, return_inverse=True)
            own = own.reshape(-1, 3)
            uv = v[used][own.ravel()][:, :2] / P.TILES[name]
            ob = to_object(Part().add(v[used], [tuple(map(int, q)) for q in own]), f"cabo-{name}-{where}", name, "orilla", smooth=True, uv=uv, density=density)
            # No da sombra: debajo va el fondo del mar, que se ve a través del agua cuando sube y saldría negro.
            for how in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission"):
                setattr(ob, how, False)
            corner = np.c_[np.clip(color[used][own.ravel()] / means(name), 0, 1), np.ones(own.size)]
            ob.data.color_attributes["Color"].data.foreach_set("color", corner.astype(np.float32).ravel())
            ob.data.normals_split_custom_set_from_vertices(normal[used].tolist())


# --- Rocas -----------------------------------------------------------------------------------------
def block(part, rng, at, long, wide, thick, dip, turn, color):
    """Bloque de arenisca de una capa tumbada: esquinas gastadas, cara de arriba en cuesta y pie enterrado."""
    n = 11
    t = np.arange(n) / n * 2 * pi + rng.uniform(0, 0.5) + rng.normal(0, 0.07, n)
    p = 2.7  # entre óvalo y rectángulo
    r = (np.abs(np.cos(t)) ** p + np.abs(np.sin(t)) ** p) ** (-1 / p)
    u, w = long / 2 * r * np.cos(t) * rng.uniform(0.82, 1.10, n), wide / 2 * r * np.sin(t) * rng.uniform(0.78, 1.10, n)
    slope, c, s = np.tan(radians(dip)), cos(radians(turn)), sin(radians(turn))
    lift = 0.5 * wide * slope
    top = lambda w_: lift - (w_ + wide / 2) * slope  # la capa sube hacia un lado y se hunde por el otro  # noqa: E731

    def ring(k, drop, bump):
        return [(at[0] + k * (a * c - b * s), at[1] + k * (a * s + b * c), at[2] + top(-b * k) - drop + e) for a, b, e in zip(u, w, rng.normal(0, bump, n))]

    crown, lip = ring(0.84, 0.0, 0.06 * thick), ring(1.0, 0.20 * thick, 0.08 * thick)
    under, foot = ring(rng.uniform(0.88, 1.10), 0.55 * thick, 0.08 * thick), ring(1.10, thick + 2.2, 0.0)
    mid = (at[0], at[1], at[2] + top(0) + rng.normal(0, 0.05 * thick))
    v = [*crown, *lip, *under, *foot, mid]
    faces, colors = [], []
    base = np.array(color)
    for i in range(n):
        j = (i + 1) % n
        faces += [(i, j, 4 * n), (n + i, n + j, j, i), (2 * n + i, 2 * n + j, n + j, n + i), (3 * n + i, 3 * n + j, 2 * n + j, 2 * n + i)]
        colors += [tuple(base * k) for k in (rng.uniform(1.0, 1.16), rng.uniform(0.96, 1.14), rng.uniform(0.74, 0.96), rng.uniform(0.6, 0.78))]
    part.add(v, faces, colors)


def ledge(part, rng, x, y, z, long, wide, thick, dip, turn):
    """Fila de bloques de una misma capa, separados por grietas."""
    c, s = cos(radians(turn)), sin(radians(turn))
    at, side = -long / 2, 0.0
    while at < long / 2:
        size = min(rng.uniform(0.9, 2.1) * wide, long / 2 - at + 0.4 * wide)
        m = at + size / 2
        side += rng.normal(0, 0.10 * wide)
        k = 1 - 0.55 * abs(2 * m / long) ** 2.5  # hacia las puntas, la capa se mete en el suelo
        block(part, rng, (x + m * c - side * s, y + m * s + side * c, z - 0.32 * thick * (1.35 - k) + rng.normal(0, 0.06 * thick)),
              size * 0.96, wide * rng.uniform(0.82, 1.1) * (0.6 + 0.4 * k), thick * (0.7 + 0.3 * k), dip + rng.normal(0, 2), turn + rng.normal(0, 3.0), np.array(STONE) * rng.uniform(0.84, 1.08))
        at += size + rng.uniform(0.02, 0.16) * wide


def rocks(land):
    """Escalones de roca del cabo y de la cima: los que se ven de cerca."""
    rng = np.random.default_rng(71)
    shore, summit = Part(), Part()
    free = lambda x, y: ~camp(x, y, 5.0) & (np.hypot(x - 1262, y + 398) > 34)  # noqa: E731
    near = lambda x, y: np.where((cape(x, y) < 150) & free(x, y), np.clip(land.at("rib", x, y) * 1.5 - 0.25, 0, 1) * (land.at("rock", x, y) > 0.3), 0)  # noqa: E731
    for x, y in sow(rng, 74, near, 11.0, ((1080, 1430), (-720, -330))):
        ledge(shore, rng, x, y, float(land.at("z", x, y)), rng.uniform(6, 18), rng.uniform(2.2, 4.6), rng.uniform(0.5, 1.1), rng.uniform(13, 21), DIP + rng.normal(0, 6))
    # A los lados de la playa, dos puntas de bloques grandes que entran en el agua.
    for x, y, long, wide, thick in ((1217, -418, 13, 4.4, 1.7), (1226, -402, 10, 4.0, 1.5), (1209, -434, 14, 4.6, 1.8), (1307, -415, 14, 4.4, 1.7), (1299, -401, 10, 3.6, 1.4), (1320, -398, 12, 4.4, 1.6), (1232, -388, 6, 2.8, 1.3), (1296, -386, 7, 3.0, 1.2)):
        ledge(shore, rng, x, y, max(float(land.at("z", x, y)), -102.2) + 0.25, long, wide, thick, 21, DIP + rng.normal(0, 5))
    crest = lambda x, y: np.clip(1.15 - np.hypot(x - P.SUMMIT[0], (y - P.SUMMIT[1]) * 1.15) / 250, 0, 1) * (0.25 + land.at("rib", x, y))  # noqa: E731
    for x, y in sow(rng, 96, crest, 15.0, ((780, 1290), (-1090, -600))):
        high = smoothstep(260, 40, hypot(x - P.SUMMIT[0], y - P.SUMMIT[1]))
        ledge(summit, rng, x, y, float(land.at("z", x, y)) + 0.7 * high * rng.uniform(0, 1), rng.uniform(12, 26), rng.uniform(3.4, 6.0), rng.uniform(1.4, 2.2) + 1.0 * high, rng.uniform(18, 28), DIP + rng.normal(0, 6))
    to_object(wear(shore, "roca"), "escalones", "roca", "orilla", density=1.5)
    to_object(wear(summit, "roca"), "roquedo", "roca", "ultima-roca", density=0.55)


def slab(seed):
    """Laja suelta para repartir por la isla."""
    rng = np.random.default_rng(seed)
    p = Part()
    n = 7
    t = np.arange(n) / n * 2 * pi + rng.uniform(0, 0.6)
    u, w = 1.25 * np.cos(t) * rng.uniform(0.8, 1.15, n), 0.62 * np.sin(t) * rng.uniform(0.8, 1.15, n)
    z = 0.42 + 0.42 * w + rng.normal(0, 0.03, n)
    v = [*np.c_[u, w, z], *np.c_[u * 1.08, w * 1.08, np.full(n, -0.7)]]
    k = rng.uniform(0.9, 1.1)
    p.add(v, [tuple(range(n))] + [(n + i, n + (i + 1) % n, (i + 1) % n, i) for i in range(n)], [tone(STONE, 1.06 * k)] + [tone(STONE, k * rng.uniform(0.62, 0.92)) for _ in range(n)])
    return p


def pebble(seed):
    rng = np.random.default_rng(seed)
    return Part().blob((0, 0, 0.04), (0.27, 0.20, 0.10), 0.22, seed, tone(srgb(158, 148, 130), rng.uniform(0.7, 1.15)), 3, 6)


# --- Plantas ---------------------------------------------------------------------------------------
def umbrella(seed, high=10.0, fine=False):
    """Pino piñonero: tronco desnudo, a veces torcido, y copa ancha y plana como una sombrilla."""
    rng = np.random.default_rng(300 + seed)
    p = Part()
    c = np.array(srgb(*PINE)) * rng.uniform(0.88, 1.12)
    r = high * rng.uniform(0.36, 0.46)
    bend = rng.normal(0, 0.07, 2) * high
    bark = srgb(134, 100, 76)
    base, fork = high * 0.60, high * 0.76
    thick = 0.030 * high
    if not fine:
        p.add([(thick * cos(t), thick * sin(t), -0.4) for t in (0, 2.1, 4.2)] + [(*bend, high * 0.86)], [(0, 1, 3), (1, 2, 3), (2, 0, 3)], bark)
        n = 7
        t = np.arange(n) / n * 2 * pi
        ring = lambda k, z, e: np.c_[bend[0] + k * r * np.cos(t + z) * rng.uniform(1 - e, 1 + e, n), bend[1] + k * r * np.sin(t + z) * rng.uniform(1 - e, 1 + e, n), high * z + rng.normal(0, 0.02 * high, n)]  # noqa: E731
        low, wide, top = ring(0.55, 0.70, 0.1), ring(1.0, 0.80, 0.14), ring(0.55, 0.95, 0.15)
        v = [*low, *wide, *top, (*bend, high)]
        q = lambda i: (i + 1) % n  # noqa: E731
        faces = [(i, q(i), n + q(i), n + i) for i in range(n)] + [(n + i, n + q(i), 2 * n + q(i), 2 * n + i) for i in range(n)] + [(2 * n + i, 2 * n + q(i), 3 * n) for i in range(n)]
        p.add(v, faces, [tuple(c * 0.46 * rng.uniform(0.85, 1.1)) for _ in range(n)] + [tuple(c * rng.uniform(0.74, 1.0)) for _ in range(n)] + [tuple(c * rng.uniform(1.0, 1.25)) for _ in range(n)])
        return p
    knee = np.array([bend[0] * 0.7 + rng.normal(0, 0.02 * high), bend[1] * 0.7, base])
    p.tube([(0, 0, -0.4), tuple(knee * [0.35, 0.35, 0.5]), tuple(knee)], [thick, 0.72 * thick, 0.55 * thick], 5, bark, caps=False)
    lobes = 8
    for k in range(lobes):
        a = 2 * pi * k / (lobes - 1) + rng.uniform(-0.22, 0.22)
        out = 0.0 if k == 0 else r * rng.uniform(0.50, 0.66)
        m = np.array([bend[0] + out * cos(a), bend[1] + out * sin(a), high * (0.895 if k == 0 else rng.uniform(0.80, 0.86))])
        p.tube([tuple(knee), tuple((knee + m) / 2 + [0, 0, -0.03 * high]), tuple(m - [0, 0, 0.04 * high])], [0.45 * thick, 0.3 * thick, 0.16 * thick], 3, tone(bark, 0.8), caps=False)
        puff(p, rng, m, np.array([r * 0.47, r * 0.47, high * 0.10]) * rng.uniform(0.88, 1.14), c * rng.uniform(0.90, 1.10), 12, r * 0.10)
    return p


def puff(p, rng, m, size, color, leaves, leaf, n=9):
    """Bulto de copa para verlo de cerca: 72 caras pequeñas y seguidas, que la página redondea, y hojas que asoman.

    Las filas van por donde mira la superficie, y no por su altura: así entre dos caras vecinas nunca hay una arista.
    """
    t0, wave = rng.uniform(0, 1), rng.uniform(0, 2 * pi, 3)
    rows = []
    for k, look in enumerate((-54, -18, 18, 54)):
        a = atan2(size[2] * sin(radians(look)), size[0] * cos(radians(look)))
        t = t0 + (np.arange(n) + 0.5 * (k % 2)) / n * 2 * pi
        wide = cos(a) * (1 + 0.08 * np.sin(2 * t + wave[0]) + 0.05 * np.sin(3 * t + wave[1]))
        rows.append(np.c_[m[0] + size[0] * wide * np.cos(t), m[1] + size[1] * wide * np.sin(t), m[2] + size[2] * (sin(a) + 0.07 * np.sin(2 * t + wave[2]))])
    q = lambda i: (i + 1) % n  # noqa: E731
    under, top = 4 * n, 4 * n + 1
    faces, colors = [(q(i), i, under) for i in range(n)], [0.44] * n
    for k, dark in enumerate((0.56, 0.82, 1.03)):
        for i in range(n):
            a, b, c, d = k * n + i, k * n + q(i), (k + 1) * n + q(i), (k + 1) * n + i
            # Cada fila va corrida medio lado sobre la de abajo: los triángulos salen parejos.
            faces += [(a, b, d), (b, c, d)] if k % 2 == 0 else [(a, b, c), (a, c, d)]
            colors += [dark, dark]
    faces, colors = faces + [(3 * n + i, 3 * n + q(i), top) for i in range(n)], colors + [1.16] * n
    p.add([*np.vstack(rows), tuple(m - [0, 0, size[2]]), tuple(m + [0, 0, size[2]])], faces, [tuple(np.array(color) * k * rng.uniform(0.95, 1.05)) for k in colors])
    sprigs(p, rng, m, size, color, leaves, leaf, -0.45)


def oak(seed, high=6.0):
    """Encina: tronco corto y grueso, y copa redonda, cerrada y oscura que baja casi hasta el suelo."""
    rng = np.random.default_rng(400 + seed)
    p = Part()
    c = np.array(srgb(*OAK)) * rng.uniform(0.9, 1.1)
    r = high * rng.uniform(0.44, 0.52)
    bark = srgb(104, 92, 80)
    fork = np.array([rng.normal(0, 0.04) * high, rng.normal(0, 0.04) * high, high * 0.30])
    p.tube([(0, 0, -0.4), tuple(fork * [0.4, 0.4, 0.5]), tuple(fork)], [0.052 * high, 0.040 * high, 0.036 * high], 6, bark, caps=False)
    for k in range(9):
        ring = 0 if k == 0 else 1 if k < 4 else 2  # uno arriba, tres a media altura y cinco abajo
        a = rng.uniform(-0.25, 0.25) + (2 * pi * k / 3 if ring == 1 else 2 * pi * k / 5)
        out = (0.0, 0.30, 0.56)[ring] * r * rng.uniform(0.9, 1.1)
        m = np.array([fork[0] + out * cos(a), fork[1] + out * sin(a), high * (0.80, 0.68, 0.48)[ring] * rng.uniform(0.96, 1.04)])
        if ring:
            p.tube([tuple(fork - [0, 0, 0.04 * high]), tuple(m)], [0.020 * high, 0.008 * high], 3, tone(bark, 0.8), caps=False)
        puff(p, rng, m, np.array([0.50 * r, 0.50 * r, 0.19 * high]) * rng.uniform(0.90, 1.12), c * rng.uniform(0.90, 1.10), 10, r * 0.085)
    return p


def juniper(seed, high=3.0, fine=False):
    """Enebro o sabina: mata alta, oscura y despeinada por el viento."""
    rng = np.random.default_rng(320 + seed)
    p = Part()
    c = np.array(srgb(*JUNIPER)) * rng.uniform(0.85, 1.15)
    n, r, lean = 7 if fine else 5, 0.30 * high, rng.normal(0, 0.07, 2) * high
    t = np.arange(n) / n * 2 * pi
    rows = [np.c_[lean[0] * z + r * w * np.cos(t + z) * rng.uniform(0.76, 1.2, n), lean[1] * z + r * w * np.sin(t + z) * rng.uniform(0.76, 1.2, n), np.full(n, high * z) + rng.normal(0, 0.03 * high, n)] for w, z in ((0.75, 0.0), (1.0, 0.28), (0.62, 0.66))]
    q = lambda i: (i + 1) % n  # noqa: E731
    faces = [(i, q(i), n + q(i), n + i) for i in range(n)] + [(n + i, n + q(i), 2 * n + q(i), 2 * n + i) for i in range(n)] + [(2 * n + i, 2 * n + q(i), 3 * n) for i in range(n)]
    p.add([*rows[0], *rows[1], *rows[2], (*lean, high)], faces, [tuple(c * k * rng.uniform(0.85, 1.15)) for k in (0.62, 0.95, 1.18) for _ in range(n)])
    if fine:
        sprigs(p, rng, (lean[0] * 0.4, lean[1] * 0.4, high * 0.42), (r * 0.95, r * 0.95, high * 0.46), c, 26, r * 0.42)
    return p


def bush(seed, tint, size=1.0, fine=False):
    """Lentisco, romero o jara: matas bajas, más anchas que altas."""
    rng = np.random.default_rng(340 + seed)
    p = Part()
    c = np.array(srgb(*tint)) * rng.uniform(0.86, 1.14)
    for k in range(3 if fine else 1):
        a = 2.1 * k + rng.uniform(0, 1)
        o = 0.42 * size * fine
        m, s = (o * cos(a), o * sin(a), 0.26 * size), np.array([0.62, 0.62, 0.46]) * size * (rng.uniform(0.7, 0.95) if fine else 1.0)
        n = 6
        t = np.arange(n) / n * 2 * pi + rng.uniform(0, 1)
        low, top = (np.c_[m[0] + s[0] * w * np.cos(t) * rng.uniform(0.8, 1.2, n), m[1] + s[1] * w * np.sin(t) * rng.uniform(0.8, 1.2, n), m[2] + s[2] * (h + rng.uniform(-0.14, 0.14, n))] for w, h in ((1.0, -0.5), (0.74, 0.45)))
        q = lambda i: (i + 1) % n  # noqa: B023, E731
        p.add([*low, *top, (m[0], m[1], m[2] + s[2])], [(i, q(i), n + q(i), n + i) for i in range(n)] + [(n + i, n + q(i), 2 * n) for i in range(n)], [tuple(c * rng.uniform(0.66, 0.94)) for _ in range(n)] + [tuple(c * rng.uniform(0.98, 1.26)) for _ in range(n)])
        if fine:
            sprigs(p, rng, m, s, c, 14, 0.20 * size, -0.3)
    return p


def snag(seed):
    """Pino muerto por la sal: tronco gris, ramas partidas y corteza caída."""
    rng = np.random.default_rng(360 + seed)
    p = Part()
    high = rng.uniform(4.0, 7.5)
    lean = rng.normal(0, 0.12, 2) * high
    c = np.array(SILVER) * rng.uniform(0.8, 1.1)
    p.tube([(0, 0, -0.6), (lean[0] * 0.35, lean[1] * 0.35, high * 0.5), (*lean, high)], [0.20, 0.14, 0.03], 4, tuple(c), caps=False)
    for k in range(6):
        h = rng.uniform(0.38, 0.92)
        a, long = 2.4 * k + rng.uniform(0, 1), high * rng.uniform(0.14, 0.32)
        b = np.array([lean[0] * h, lean[1] * h, high * h])
        end = b + [long * cos(a), long * sin(a), long * rng.uniform(0.1, 0.75)]
        side = np.array([-sin(a), cos(a), 0]) * 0.05
        p.add([b - side, b + side, b - [0, 0, 0.10], end], [(0, 3, 1), (1, 3, 2), (2, 3, 0)], tuple(c * rng.uniform(0.8, 1.1)))
    return p


def log(seed):
    """Tronco varado en la playa."""
    rng = np.random.default_rng(380 + seed)
    long = rng.uniform(2.0, 4.5)
    return Part().tube([(-long / 2, 0, 0.12), (0, rng.normal(0, 0.12), 0.16), (long / 2, rng.normal(0, 0.2), 0.10)], [0.15, 0.13, 0.07], 5, tone(SILVER, rng.uniform(0.8, 1.1)))


# --- Animales ---------------------------------------------------------------------------------------
def auk(seed):
    """Alca gigante: 75 centímetros de alto, negra por detrás y blanca por delante, con alas de juguete."""
    rng = np.random.default_rng(seed)
    p = Part()
    black, white = srgb(38, 34, 34), srgb(236, 230, 218)
    n = 6
    t = np.arange(n) / n * 2 * pi + pi / n
    rows = []
    for r, x, z in ((0.05, 0.0, 0.04), (0.135, -0.01, 0.16), (0.150, 0.0, 0.34), (0.095, 0.015, 0.54), (0.062, 0.03, 0.63)):
        rows.append(np.c_[x + r * np.cos(t), r * 0.92 * np.sin(t), np.full(n, z)])
    front = [i in (0, n - 1, n - 2, 1) and i in (0, n - 1) or i == n - 2 for i in range(n)]
    p.sheet(rows, [[white if front[i] else black for i in range(n)] for _ in range(4)], closed=True)
    head = (0.05 + 0.02 * rng.uniform(-1, 1), 0, 0.69)
    p.blob(head, (0.075, 0.056, 0.062), 0, 1, black, 2, 5)
    p.add([(head[0] + 0.05, -0.018, head[2] - 0.03), (head[0] + 0.05, 0.018, head[2] - 0.03), (head[0] + 0.05, 0, head[2] + 0.035), (head[0] + 0.17, 0, head[2] - 0.02)], [(0, 3, 2), (3, 1, 2), (0, 1, 3)], srgb(62, 58, 58))
    for side in (-1, 1):
        p.add([(-0.02, side * 0.135, 0.46), (0.05, side * 0.15, 0.44), (-0.04, side * 0.17, 0.24)], [(0, 1, 2) if side < 0 else (0, 2, 1)], srgb(50, 44, 42))
        p.box((0.05, side * 0.055, 0.0), (0.13, 0.06, 0.03), 0, 1, srgb(56, 50, 46))
    return p


def gannet(seed):
    """Alcatraz posado: blanco, de un metro escaso, con la cabeza dorada."""
    p = Part()
    white = srgb(242, 240, 232)
    p.blob((0, 0, 0.22), (0.34, 0.13, 0.14), 0.05, seed, white, 3, 6)
    p.tube([(0.22, 0, 0.26), (0.31, 0, 0.44), (0.34, 0, 0.56)], [0.075, 0.05, 0.055], 4, srgb(240, 222, 176))
    p.add([(0.36, -0.02, 0.55), (0.36, 0.02, 0.55), (0.36, 0, 0.59), (0.52, 0, 0.55)], [(0, 3, 2), (3, 1, 2), (0, 1, 3)], srgb(150, 160, 164))
    p.add([(-0.28, -0.05, 0.24), (-0.28, 0.05, 0.24), (-0.60, 0, 0.20)], [(0, 1, 2), (2, 1, 0)], srgb(46, 42, 42))
    return p


def flier(seed, span=1.8, tip=srgb(40, 38, 38), body=srgb(244, 242, 236), hood=srgb(240, 222, 176)):
    """Alcatraz en vuelo: alas largas y estrechas, blancas, con la punta negra."""
    p = Part()
    p.blob((0, 0, 0), (0.44, 0.10, 0.09), 0, seed, body, 3, 5)
    p.add([(0.40, -0.045, 0.02), (0.40, 0.045, 0.02), (0.40, 0, -0.06), (0.62, 0, -0.01)], [(0, 3, 1), (1, 3, 2), (2, 3, 0)], hood)
    p.add([(-0.36, -0.05, 0.0), (-0.36, 0.05, 0.0), (-0.66, 0, 0.0)], [(0, 1, 2), (2, 1, 0)], body)
    h = span / 2
    for s in (-1, 1):
        v = [(0.13, 0, 0.05), (-0.12, 0, 0.05), (0.17, s * 0.42 * h, 0.13), (-0.07, s * 0.42 * h, 0.13), (0.06, s * 0.74 * h, 0.10), (-0.09, s * 0.74 * h, 0.10), (-0.14, s * h, 0.06)]
        faces = [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 6)]
        p.add(v, faces + [q[::-1] for q in faces], [body, body, tip] * 2)
    return p


def seal(seed):
    """Foca monje tumbada: dos metros y medio, parda, con la panza clara."""
    rng = np.random.default_rng(seed)
    p = Part()
    back, belly = np.array(srgb(96, 78, 64)) * rng.uniform(0.75, 1.2), np.array(srgb(168, 150, 126))
    curl = rng.choice([-1, 1]) * rng.uniform(0.05, 0.3)
    n, rows = 7, []
    t = np.arange(n) / n * 2 * pi + pi / 2
    for x, r, z in ((-1.18, 0.05, 0.10), (-0.85, 0.17, 0.17), (-0.25, 0.33, 0.27), (0.40, 0.36, 0.30), (0.85, 0.24, 0.36), (1.08, 0.15, 0.46), (1.26, 0.14, 0.50), (1.38, 0.05, 0.46)):
        rows.append(np.c_[np.full(n, x), curl * x * x + r * np.cos(t), np.maximum(z + r * 0.88 * np.sin(t), 0.0)])
    p.sheet(rows, [[tuple(back * rng.uniform(0.92, 1.08) if sin(t[i] + pi / n) > -0.3 else belly) for i in range(n)] for _ in range(7)], closed=True, flip=True)
    for s in (-1, 1):
        p.add([(0.55, curl * 0.3 + s * 0.28, 0.14), (0.28, curl * 0.1 + s * 0.30, 0.10), (0.24, curl * 0.1 + s * 0.62, 0.02)], [(0, 1, 2), (2, 1, 0)], tuple(back * 0.8))
        p.add([(-1.12, curl * 1.25 - 0.03, 0.10), (-1.12, curl * 1.25 + 0.03, 0.08), (-1.48, curl * 1.9 + s * 0.16, 0.06)], [(0, 1, 2), (2, 1, 0)], tuple(back * 0.8))
    return p


# --- Reparto -----------------------------------------------------------------------------------------
def register():
    for k in range(4):
        coat(f"pino-lejos-{k}", lambda k=k: umbrella(k, (8.0, 10.0, 11.5, 9.0)[k]), "hoja", 5.0, (8.0, 10.0, 11.5, 9.0)[k] + 0.6, DRY, 1.0)
        coat(f"laja-{k}", lambda k=k: slab(k), "roca", 7.0, 0.9, {})
        life.add(f"seco-{k}", lambda k=k: snag(k), 8.0, {"SHORE": "-1.6, 5.2"})
        life.add(f"seal-{k}", lambda k=k: seal(k), 0.9, {"SHORE": "-1.5, 0.3"})
    for k in range(5):
        coat(f"pino-cerca-{k}", lambda k=k: umbrella(k, (9.0, 11.0, 8.0, 12.0, 10.0)[k], True), "hoja", 5.0, (9.0, 11.0, 8.0, 12.0, 10.0)[k] + 0.6, {"SWAY": "0.003", **DRY}, 1.0)
    for k in range(3):
        coat(f"encina-{k}", lambda k=k: oak(k, (6.0, 7.2, 5.0)[k]), "hoja", 3.6, (6.0, 7.2, 5.0)[k] + 0.6, {"SWAY": "0.002", **DRY}, 1.0)
        coat(f"enebro-{k}", lambda k=k: juniper(k, (2.6, 3.6, 1.9)[k]), "hoja", 2.6, 4.0, DRY, 0.6)
        coat(f"enebro-cerca-{k}", lambda k=k: juniper(k, (2.4, 3.4, 1.8)[k], True), "hoja", 2.6, 4.0, {"SWAY": "0.004", **DRY}, 0.6)
        coat(f"mata-{k}", lambda k=k: bush(k, (LENTISK, ROSEMARY, (108, 112, 62))[k], (1.5, 1.0, 1.25)[k]), "hoja", 2.2, 1.5, DRY, 0.5)
        coat(f"mata-cerca-{k}", lambda k=k: bush(k, (LENTISK, ROSEMARY, (120, 118, 64))[k], (1.35, 0.9, 1.1)[k], True), "hoja", 2.2, 1.5, {"SWAY": "0.006", **DRY}, 0.5)
        life.add(f"esparto-{k}", lambda k=k: life.grass(k, (0.62, 0.48, 0.75)[k], 11, ((166, 152, 92), (138, 136, 76), (186, 164, 104))[k], 0.62), 0.7, {"SWAY": "0.02", **DRY}, 0.3)
        life.add(f"canto-{k}", lambda k=k: pebble(k), 0.5, {})
        life.add(f"varado-{k}", lambda k=k: log(k), 0.7, {"SHORE": "-1.6, 0.1"})
        life.add(f"auk-{k}", lambda k=k: auk(k), 0.9, {"SHORE": "-1.6, 0.2"})
    life.add("nido-alcatraz", lambda: gannet(3), 0.8, DRY)
    life.add("bird-alcatraz", lambda: flier(5), 0.8)


def plants(crowd, land, rng):
    z = lambda x, y: float(land.at("z", x, y))  # noqa: E731
    clear = lambda x, y, room: ~camp(x, y, room)  # noqa: E731

    def put(kind, x, y, piece, scale, close=False, sink=0.1):
        crowd.put(kind, x, y, None, piece, scale, (crowd.floor(x, y) if close else z(x, y)) - sink)

    # Desde la llegada tienen que verse los tres campamentos: por delante de ellos no crecen pinos.
    eye = np.array([1310.0, -290.0])

    def open_(x, y, room=9.0):
        ok = np.ones(np.shape(x), bool)
        for cx, cy, *_ in P.CAMPS.values():
            d = np.array([cx, cy]) - eye
            t = np.clip(((x - eye[0]) * d[0] + (y - eye[1]) * d[1]) / (d @ d), 0, 1)
            ok &= np.hypot(x - eye[0] - t * d[0], y - eye[1] - t * d[1]) > room + 6 * t
        return ok

    rock = lambda x, y: np.hypot(x - P.SUMMIT[0], (y - P.SUMMIT[1]) * 1.1) > 300  # en la última roca, con el viento, no hay árboles  # noqa: E731
    wood = lambda x, y: np.clip(1.25 * land.at("wood", x, y) - 0.1, 0, 1) * (cape(x, y) > 190) * rock(x, y)  # noqa: E731
    for x, y in sow(rng, 5600, wood, 6.5):
        put(f"pino-lejos-{rng.integers(4)}", x, y, "pinares", rng.uniform(0.62, 1.2))
    grove = lambda x, y: np.clip(1.3 * land.at("wood", x, y) + 0.10 * (land.at("sand", x, y) < 0.3), 0, 1) * (cape(x, y) <= 190) * open_(x, y) * clear(x, y, 6.0) * (land.at("z", x, y) > -98) * rock(x, y)  # noqa: E731
    for x, y in sow(rng, 170, grove, 6.0, ((1010, 1480), (-790, -300))):
        put(f"pino-cerca-{rng.integers(5)}", x, y, "pinares", rng.uniform(0.55, 1.08), True, 0.05)
    scrub = lambda x, y: np.clip(0.9 * land.at("bush", x, y), 0, 1) * (cape(x, y) > 150)  # noqa: E731
    for k, (x, y) in enumerate(sow(rng, 5200, scrub, 4.0)):
        kind = f"enebro-{rng.integers(3)}" if k % 4 == 0 else f"mata-{rng.integers(3)}"
        put(kind, x, y, "pinares", rng.uniform(0.7, 1.35))
    low = lambda x, y: np.clip(0.25 + 1.1 * land.at("bush", x, y), 0, 1) * (cape(x, y) <= 150) * clear(x, y, 1.0) * (land.at("sand", x, y) < 0.5) * (land.at("z", x, y) > -99.3)  # noqa: E731
    for k, (x, y) in enumerate(sow(rng, 1250, low, 2.4, ((1040, 1460), (-760, -330)))):
        tall = k % 6 == 0 and bool(open_(x, y, 4.0))
        put(f"enebro-cerca-{rng.integers(3)}" if tall else f"mata-cerca-{rng.integers(3)}", x, y, "pinares", rng.uniform(0.6, 1.25), True, 0.04)
    turf = lambda x, y: np.exp(-((cape(x, y) / 95) ** 2)) * clear(x, y, -2.5) * (0.35 + 0.65 * (land.at("rock", x, y) < 0.6)) * (land.at("z", x, y) > -99.6)  # noqa: E731
    for x, y in sow(rng, 3000, turf, 0.9, ((1090, 1440), (-720, -370))):
        put(f"esparto-{rng.integers(3)}", x, y, "pinares", rng.uniform(0.6, 1.3), True, 0.02)
    # Troncos secos: donde hay pinar, a cualquier altura. Solo salen cuando el agua les llega cerca.
    dead = lambda x, y: np.clip(1.4 * land.at("wood", x, y) + 0.30 * (land.at("bush", x, y) > 0.35), 0, 1) * (land.at("z", x, y) > -103.4) * (np.hypot(x - 1262, y + 400) > 42) * rock(x, y)  # noqa: E731
    for x, y in sow(rng, 1500, dead, 7.0):
        put(f"seco-{rng.integers(4)}", x, y, "ahogados", rng.uniform(0.7, 1.15), False, 0.0)
    # El bosque ahogado que se ve desde la llegada en cada parada: los pinos muertos asoman del agua.
    for low_, high_, count, area in ((-100.4, -95.8, 26, ((1090, 1400), (-480, -400))), (-90.6, -85.6, 40, ((1090, 1400), (-600, -480))), (-79.9, -75.2, 60, ((1070, 1310), (-720, -560)))):
        sunk = lambda x, y, a=low_, b=high_: ((land.at("z", x, y) > a) & (land.at("z", x, y) < b)) * clear(x, y, 4.0) * open_(x, y, 5.0)  # noqa: E731
        for x, y in sow(rng, count, sunk, 6.0, area):
            put(f"seco-{rng.integers(4)}", x, y, "ahogados", rng.uniform(0.9, 1.3), True, 0.0)
    # Los que hay al llegar, ya con los pies en el agua.
    wet = lambda x, y: ((land.at("z", x, y) > -103.2) & (land.at("z", x, y) < -100.2)) * 0.5 * (np.hypot(x - 1262, y + 400) > 40)  # noqa: E731
    for area, count in ((((1080, 1240), (-520, -380)), 16), (((1300, 1440), (-470, -370)), 14), (((300, 620), (180, 420)), 26)):
        for x, y in sow(rng, count, wet, 6.0, area):
            put(f"seco-{rng.integers(4)}", x, y, "ahogados", rng.uniform(0.7, 1.15), False, 0.0)


def oaks(crowd, land):
    """Encinas entre los campamentos: de ahí salen las bellotas. Se plantan al final, donde los pinos dejan sitio."""
    rng = np.random.default_rng(77)
    # Lejos de los pinos, y un poco de los troncos secos, que salen al subir el mar.
    trees, dead = (np.array([i["at"][:2] for i in crowd.items if i["kind"].startswith(names)]) for names in (("pino-", "enebro-"), ("seco-",)))
    eye = np.array([1310.0, -290.0])

    def ok(x, y):
        good = ~camp(x, y, 6.5) & (land.at("z", x, y) > -97.4) & (land.at("rib", x, y) < 0.4) & (cape(x, y) < 95)
        for cx, cy, *_ in P.CAMPS.values():  # sin tapar los campamentos desde la llegada
            d = np.array([cx, cy]) - eye
            t = np.clip(((x - eye[0]) * d[0] + (y - eye[1]) * d[1]) / (d @ d), 0, 1)
            good &= np.hypot(x - eye[0] - t * d[0], y - eye[1] - t * d[1]) > 9 + 6 * t
        for others, room in ((trees, 6.5), (dead, 3.0)):
            good &= np.min(np.hypot(np.asarray(x)[:, None] - others[:, 0], np.asarray(y)[:, None] - others[:, 1]), axis=1) > room
        return good

    for k, (x, y) in enumerate(sow(rng, 30, ok, 8.0, ((1180, 1350), (-600, -425)), 80)):
        crowd.put(f"encina-{k % 3}", x, y, None, "pinares", rng.uniform(0.75, 1.15), crowd.floor(x, y) - 0.08)


def stones(crowd, land, rng):
    z = lambda x, y: float(land.at("z", x, y))  # noqa: E731
    rib = lambda x, y: np.clip(1.5 * land.at("rib", x, y) - 0.3, 0, 1) * (land.at("z", x, y) > -106) * (cape(x, y) > 60)  # noqa: E731
    for x, y in sow(rng, 1900, rib, 6.0):
        k = rng.uniform(0.9, 3.0)
        crowd.put(f"laja-{rng.integers(4)}", x, y, DIP + rng.normal(0, 9), "orilla", (k * rng.uniform(0.9, 1.9), k, k * rng.uniform(0.6, 1.0)), z(x, y) - 0.15 * k)
    crest = lambda x, y: np.clip(1.3 - np.hypot(x - P.SUMMIT[0], y - P.SUMMIT[1]) / 210, 0, 1) * (land.at("z", x, y) > -77)  # noqa: E731
    for x, y in sow(rng, 520, crest, 3.0, ((800, 1290), (-1090, -600))):
        k = rng.uniform(0.7, 2.6)
        crowd.put(f"laja-{rng.integers(4)}", x, y, DIP + rng.normal(0, 12), "ultima-roca", (k * rng.uniform(0.9, 2.0), k, k * rng.uniform(0.6, 1.1)), crowd.floor(x, y) - 0.12 * k)
    close = lambda x, y: np.clip(0.12 + land.at("rock", x, y) * 0.5, 0, 1) * (cape(x, y) <= 100) * ~camp(x, y, 1.5) * (np.hypot(x - 1262, y + 402) > 26)  # noqa: E731
    for x, y in sow(rng, 520, close, 1.8, ((1130, 1400), (-700, -370))):
        k = rng.uniform(0.18, 0.95)
        crowd.put(f"laja-{rng.integers(4)}", x, y, DIP + rng.normal(0, 25), "orilla", (k * rng.uniform(0.8, 1.6), k, k), crowd.floor(x, y) - 0.12 * k)
    # Cantos y troncos varados en la línea de la marea, a la altura de cada parada.
    beach = lambda x, y: np.exp(-(((land.at("z", x, y) + 100.6) / 0.6) ** 2)) * (cape(x, y) < 110)  # noqa: E731
    for x, y in sow(rng, 420, beach, 0.7, ((1180, 1370), (-440, -380))):
        crowd.put(f"canto-{rng.integers(3)}", x, y, None, "orilla", rng.uniform(0.3, 1.0), crowd.floor(x, y) - 0.02)
    for level, count in zip(STOPS, (14, 10, 10, 0)):
        tide = lambda x, y, level=level: np.exp(-(((land.at("z", x, y) - level - 0.8) / 0.4) ** 2)) * (cape(x, y) < 170)  # noqa: E731
        for x, y in sow(rng, count, tide, 9.0, ((1060, 1420), (-700, -380))):
            crowd.put(f"varado-{rng.integers(3)}", x, y, None, "orilla", rng.uniform(0.7, 1.2), crowd.floor(x, y) - 0.03)


def animals(crowd, land, rng):
    z = lambda x, y: float(land.at("z", x, y))  # noqa: E731

    def flock(kinds, piece, count, level, where, room, band=(0.15, 1.1), scale=(0.9, 1.1), gap=0.75, groups=5, reach=9.0):
        """Grupos junto a la orilla de una parada, mirando más o menos al mar."""
        near = lambda x, y: ((land.at("z", x, y) > level + band[0]) & (land.at("z", x, y) < level + band[1])) * (np.hypot(x - where[0], y - where[1]) < room)  # noqa: E731
        box = ((where[0] - room, where[0] + room), (where[1] - room, where[1] + room))
        middles = sow(rng, groups, near, 2.2 * reach, box)
        if not middles:
            return
        m = np.array(middles)
        close = lambda x, y: near(x, y) * np.clip(1.2 - np.min(np.hypot(np.asarray(x)[:, None] - m[:, 0], np.asarray(y)[:, None] - m[:, 1]), axis=1) / reach, 0, 1)  # noqa: E731
        for x, y in sow(rng, count, close, gap, box, 60):
            crowd.put(str(rng.choice(kinds)), x, y, None, piece, rng.uniform(*scale), crowd.floor(x, y))

    auks, seals = [f"auk-{k}" for k in range(3)], [f"seal-{k}" for k in range(4)]
    east = {-101.0: (1300, -760), -96.0: (1250, -800), -86.0: (1210, -800), -75.0: (1100, -790)}
    for level, count in zip(STOPS, (110, 90, 110, 150)):
        flock(auks, "aves", count, level, east[level], 170 if level > -80 else 130)
    for level, count in zip(STOPS, (22, 16, 12, 0)):
        flock(seals, "focas", count, level, P.COVE if level < -90 else (820, 640), 90 if level < -90 else 220, (0.1, 1.3), (0.8, 1.1), 2.6, 3, 16)
    flock(seals, "focas", 14, -75.0, (1090, -720), 170, (0.1, 1.3), (0.8, 1.1), 2.6, 3, 14)
    flock(seals, "focas", 8, -86.0, (1180, -640), 200, (0.1, 1.3), (0.8, 1.1), 2.6, 2, 14)
    # La colonia de alcatraces, en lo más alto de la última roca.
    colony = lambda x, y: np.clip(1.2 - np.hypot(x - P.SUMMIT[0], y - P.SUMMIT[1]) / 95, 0, 1) * (land.at("z", x, y) > -74.6)  # noqa: E731
    for x, y in sow(rng, 330, colony, 1.3, ((930, 1150), (-950, -740))):
        crowd.put("nido-alcatraz", x, y, rng.normal(150, 40), "aves", rng.uniform(0.9, 1.1), crowd.floor(x, y))
    t = np.linspace(0, 2 * pi, 40)
    for k, (cx, cy, rx, ry, high, count) in enumerate(((1040, -845, 150, 105, -44, 11), (1120, -760, 260, 160, -34, 9), (1275, -470, 105, 80, -52, 6), (1000, 640, 170, 110, -62, 6))):
        crowd.air(f"vuelo-{k}", [(cx + rx * cos(a) * (1 + 0.10 * sin(3 * a)), cy + ry * sin(a), high + 7 * sin(2 * a + k)) for a in t], 26)
        for j in range(count):
            crowd.move("bird-alcatraz", f"vuelo-{k}", 71.0 * j + 23 * k, rng.uniform(-16, 16), rng.uniform(9, 12) * (-1 if k == 1 else 1), "aves", rng.uniform(0, 6), 1.0)


def fill(crowd, version):
    land, rng = Land(version), np.random.default_rng(12)
    plants(crowd, land, rng)
    stones(crowd, land, rng)
    animals(crowd, land, rng)
    if version == "posible":
        oaks(crowd, land)
    return land


# --- Hoy --------------------------------------------------------------------------------------------
def freighter():
    """Portacontenedores de 300 metros de largo y 43 de ancho, con la línea de agua en el cero."""
    rng = np.random.default_rng(4)
    p = Part()
    red, dark, white = srgb(150, 52, 44), srgb(34, 44, 62), srgb(232, 234, 232)
    outline = [(-150, 16), (-150, -16), (-140, -21.5), (96, -21.5), (122, -17), (140, -8), (151, 0), (140, 8), (122, 17), (96, 21.5), (-140, 21.5)]
    n = len(outline)
    flare = [(x - (6 if x > 130 else 2 if x > 110 else 0), y * (0.72 if x > 90 else 1.0)) for x, y in outline]
    v = [(x, y, -13.5) for x, y in flare] + [(x, y, 1.6) for x, y in flare] + [(x, y, 13.5 + (4.0 if x > 115 else 0)) for x, y in outline]
    p.add(v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i) for i in range(n)] + [tuple(range(2 * n, 3 * n))], [red] * n + [dark] * n + [srgb(112, 74, 62)])
    paint = [srgb(*c) for c in ((168, 62, 48), (44, 86, 132), (206, 200, 186), (196, 122, 48), (60, 112, 84), (120, 40, 44), (86, 98, 112))]
    for bay in range(17):
        x = -128 + bay * 13.4 + (10 if bay > 3 else 0)
        if x > 112:
            continue
        for row in range(5):
            y = -17.0 + row * 8.5
            if abs(y) > 20 - max(0, x - 88) * 0.35:
                continue
            tall = rng.integers(3, 7) - (2 if x > 90 else 0)
            z = 13.5
            for k in range(max(1, tall // 2)):
                p.box((x, y, z), (12.2, 8.2, 5.2), 0, 1, tone(paint[rng.integers(7)], rng.uniform(0.8, 1.1)), top=True)
                z += 5.3
    p.box((-72, 0, 13.5), (11, 40, 30), 0, (0.94, 0.98), white)
    p.box((-71, 0, 43.5), (7, 43, 3.4), 0, 1, srgb(70, 84, 96))
    p.box((-71, 0, 46.9), (6, 24, 2.0), 0, 1, white)
    p.box((-140, 0, 13.5), (9, 16, 20), 0, 0.8, red)
    p.tube([(-71, 0, 48), (-71, 0, 60)], 0.5, 4, white)
    return p


def wake():
    """Estela: agua batida tras la popa, crestas en uve y espuma en el costado, en manchas que se achican y se separan.

    Cada mancha es del mismo color de punta a punta: lo que se deshace es el conjunto. Van a un palmo del agua, para que
    desde lejos no se peleen con ella.
    """
    rng = np.random.default_rng(41)
    p = Part()
    foam = np.array(srgb(222, 232, 232))

    def patch(x, y, long, wide, turn, k):
        n = 6
        t = np.arange(n) / n * 2 * pi + rng.uniform(0, 1)
        u, w = long / 2 * np.cos(t) * rng.uniform(0.6, 1.2, n), wide / 2 * np.sin(t) * rng.uniform(0.6, 1.2, n)
        c, s = cos(turn), sin(turn)
        p.add(np.c_[x + u * c - w * s, y + u * s + w * c, np.full(n, 0.30 + rng.uniform(0, 0.05))], [tuple(range(n))], tuple(foam * k))

    for _ in range(620):  # la franja batida
        d = rng.exponential(170.0)
        if d < 700:
            left = (1 - d / 700) ** 2
            patch(-150 - d, rng.normal(0, 0.40) * (15 + 0.03 * d), rng.uniform(6, 16) * (0.16 + 0.84 * left), rng.uniform(1.2, 4.4) * (0.10 + 0.90 * left), rng.normal(0, 0.12), rng.uniform(0.55, 0.75) + 0.25 * left)
    for side in (-1, 1):
        for x in np.arange(128.0, -150.0, -7.0):  # pegada al casco
            hull = 21.5 - max(0.0, x - 96) * 0.42
            patch(x, side * (hull + rng.uniform(0.6, 2.6)), rng.uniform(6, 13), rng.uniform(0.9, 2.6), rng.normal(0, 0.05) - side * 0.06, rng.uniform(0.7, 0.95))
        for d in np.arange(34.0, 700.0, 9.0):  # la uve de proa, a 19 grados del rumbo, hecha de crestas cortas
            left = 1 - d / 700
            if rng.uniform(0, 1) < 0.25 + 0.75 * left:
                patch(146 - d, side * (4 + 0.345 * d + rng.normal(0, 0.012 * d)), rng.uniform(9, 22) * (0.3 + 0.7 * left), rng.uniform(0.9, 2.6) * (0.25 + 0.75 * left), -side * rng.uniform(0.42, 0.72), rng.uniform(0.6, 0.75) + 0.2 * left)
    return p


def today(crowd):
    """El mar de hoy: un carguero sobre la cima, para dar la escala, y otro que pasa de largo, los dos en marcha.

    El primero no avanza, para que no se salga de su encuadre. También va por un recorrido: así no deja su sombra en la
    isla, que está mucho más abajo."""
    life.add("carguero", freighter, 60.0, {}, 1.0)
    life.add("estela", wake, 1.0, {})
    crowd.air("carguero-parado", np.array([(700, -900, 0.0), (1040, -760, 0.0), (1380, -620, 0.0)]), 180, 60.0)
    for kind in ("carguero", "estela"):
        crowd.move(kind, "carguero-parado", 368.0, 0.0, 0.0, "barco-de-hoy", 0.0, 1.0)
    crowd.air("ruta-de-hoy", np.array([(-2400, -300, 0.0), (-1300, 500, 0.0), (-200, 1200, 0.0), (900, 1850, 0.0), (1500, 2150, 0.0)]), 180, 60.0)
    for kind in ("carguero", "estela"):
        crowd.move(kind, "ruta-de-hoy", 1500.0, 0.0, 7.0, "barco-de-hoy", 0.0, 1.0)
