"""Los anillos de la ciudad de Platón: muelles, muros de metal, puentes, pasos cubiertos, cocheras, hipódromo y puerto."""

from collections import defaultdict
from math import asin, cos, degrees, exp, pi, radians, sin

import numpy as np

import plan as P
from comun.shapes import Part, srgb, to_object
from piezas import BLACK_ROCK, BRONZE, GOLD, ORICHALCUM, RED_ROCK, TIN, UP, WHITE_ROCK, arc, frame, lit, mesh, sweep, tone

LOW = -7.0  # hasta dónde baja un muelle: por debajo del fondo que tiene al pie
METAL = {"bronce": lit(BRONZE, 0.07), "estano": lit(TIN, 0.08), "oricalco": lit((0.98, 0.95, 0.93), 0.0)}  # el oricalco lleva el color en su imagen
SOOT = srgb(38, 34, 32)


class Works:
    """Obras fijas que se van juntando por imagen y pieza."""

    def __init__(self):
        self.parts = defaultdict(Part)
        self.density = {}

    def __call__(self, stone, piece, sector=""):
        return self.parts[stone, piece, sector]

    def build(self):
        for (stone, piece, sector), part in self.parts.items():
            if part.count:
                to_object(part, f"{piece}-{stone}{sector}", stone, piece, density=self.density.get((piece, sector), self.density.get(piece, 1.0)))


# --- Dónde van las aberturas -----------------------------------------------------------------------
def passages():
    """Rumbo de cada boca de los pasos cubiertos: van en línea, paralelos a los puentes."""
    return {r: P.ROAD + degrees(asin(P.PASS_ASIDE / r)) for r in P.SHORES[1:5]}


def sheds():
    """Rumbo de cada cochera y de los dos lados de cada grupo."""
    c = P.SHEDS
    pitch = degrees(c["pitch"] / P.SHORES[4])
    size = pitch * c["each"]
    middles = np.linspace(c["from"] + size / 2, c["to"] - size / 2, c["groups"])
    return [(m - size / 2, m + size / 2, [m + (k - (c["each"] - 1) / 2) * pitch for k in range(c["each"])]) for m in middles]


def split(holes):
    """Vuelta entera menos unas aberturas (rumbo de inicio, de fin): los trozos que quedan."""
    holes = sorted((a % 360, b % 360) for a, b in holes)
    if not holes:
        return [(0.0, 360.0)]
    return [(holes[k][1], holes[(k + 1) % len(holes)][0] + (360 if k == len(holes) - 1 else 0)) for k in range(len(holes))]


QUARRY_SPAN = (P.QUARRY - 3.5, P.QUARRY + 3.5)
RAW_RED, RAW_BLACK, RAW_WHITE = srgb(164, 96, 76), srgb(98, 94, 96), (0.98, 0.94, 0.86)  # recién cortada: más apagada que en los muros
LAYERS = ((-6.5, 3.3, RAW_BLACK), (3.3, 7.5, RAW_RED), (7.5, 11.2, RAW_WHITE))  # de abajo arriba: negra, roja y blanca


def quarry_steps():
    """Cortes de la cantera: por cada tramo de la orilla, su rumbo, su ancho y cuánto entra en el mar cada escalón."""
    rng, out = np.random.default_rng(61), []
    count = 21
    cuts = np.r_[0, np.cumsum(rng.uniform(0.55, 1.6, count))]
    cuts /= cuts[-1]
    front = np.convolve(rng.uniform(0.35, 1.25, count + 4), [0.2, 0.6, 0.2], "valid")[:count]  # unos frentes van más adelantados que otros
    for k in range(count):
        middle = (cuts[k] + cuts[k + 1]) / 2
        b = QUARRY_SPAN[0] + (QUARRY_SPAN[1] - QUARRY_SPAN[0]) * middle
        swell = (0.35 + 0.65 * sin(pi * middle)) * front[k]
        black = rng.uniform(30, 44) * swell + 4
        red = black * rng.uniform(0.42, 0.72)
        out.append((b, radians(QUARRY_SPAN[1] - QUARRY_SPAN[0]) * P.SHORES[3] * (cuts[k + 1] - cuts[k]) + 0.4, (black, red, red * rng.uniform(0.12, 0.62))))
    return out


def quarry(w):
    """La cantera: la orilla del anillo grande, cortada en escalones de tres colores que entran en el mar."""
    rng = np.random.default_rng(62)
    for b, wide, steps in quarry_steps():
        for (low, high, color), deep in zip(LAYERS, steps):
            # Cada capa se saca en varios cortes, no en una sola pared, y por delante quedan bancos a medio sacar.
            cuts = [0.0, rng.uniform(0.35, 0.6), 1.0]
            for j, (z0, z1) in enumerate(zip(cuts, cuts[1:])):
                size = deep * (1.0 if j == 0 else rng.uniform(0.55, 0.92))
                x, y = P.polar(b, P.SHORES[3] + 5 - (size + 5) / 2)
                w("sillar", "piedra").box((x, y, low + (high - low) * z0), (size + 5, wide, (high - low) * (z1 - z0)), 90 - b + rng.uniform(-1.5, 1.5), 1.0, tone(color, rng.uniform(0.80, 1.14)))
            if deep > 9 and rng.random() < 0.7:  # un bloque grande, ya separado, en la repisa de delante
                x, y = P.polar(b + rng.uniform(-0.12, 0.12), P.SHORES[3] - deep - rng.uniform(1.5, 3.5) if low > 0 else P.SHORES[3] - deep + 4.5)
                w("sillar", "piedra").box((x, y, low + (0.0 if low > 0 else 9.8)), (rng.uniform(2.4, 4.4), rng.uniform(3, 6), rng.uniform(1.4, 2.6)), 90 - b + rng.uniform(-14, 14), 1.0, tone(color, rng.uniform(0.9, 1.15)))


# --- Muelles ----------------------------------------------------------------------------------------
def quay_profile(top):
    """Cara, coronación y vuelta hacia el suelo, con su altura en la imagen: lo que cae bajo el agua se queda en lo más oscuro."""
    v = lambda z: max(0.1, 16.0 + z - top - 0.4)  # noqa: E731
    return [(0.0, LOW), (0.0, 0.8), (0.0, top + 0.35), (-2.4, top + 0.35), (-3.9, top - 0.15)], [v(LOW), v(0.8), 15.95, 15.1, 14.8]


def quays(w):
    s, land = P.SHORES, P.LAND
    mouth = {r: (b - degrees(9.0 / r), b + degrees(9.0 / r)) for r, b in passages().items()}
    side_of_canal = degrees(asin((P.CANAL_SIDE + 0.0) / s[5]))
    rows = [
        (s[0], 1, land["isla"], [], 3.0), (s[1], -1, land["dentro"], [mouth[s[1]]], 2.6), (s[2], 1, land["dentro"], [mouth[s[2]]], 2.1),
        (s[3], -1, land["fuera"], [mouth[s[3]], QUARRY_SPAN], 1.8), (s[4], 1, land["fuera"], [mouth[s[4]], *((a, b) for a, b, _ in sheds())], 1.6),
        (s[5], -1, land["costa"], [(180 - side_of_canal, 180 + side_of_canal)], 1.3),
    ]
    for k, (r, side, top, holes, step) in enumerate(rows):
        profile, v = quay_profile(top)
        for a, b in split(holes):
            part = w("muelle", ["colina", "anillos", "anillos", "anillos", "anillos", "casas"][k])
            sweep(part, arc(r, a, b, step), r, profile, v, side, (0.98, 0.98, 0.98), ["out", "out", "up", "up"], group=9)
    # Las dos orillas del canal, hasta el borde del disco.
    top = land["costa"]
    for sx in (-1, 1):
        x = sx * P.CANAL_SIDE
        y = np.linspace(-(s[5] ** 2 - x * x) ** 0.5, -(P.RADIUS**2 - (abs(x) + 3.9) ** 2) ** 0.5 - 0.02, 21)
        profile, v = quay_profile(top)
        profile[0], v[0] = (0.0, -P.CANAL_DEEP - 1), 0.05
        grid = np.array([np.c_[np.full(21, x - sx * d), y, np.full(21, z)] for d, z in profile])
        uv = np.array([np.c_[-y, np.full(21, k)] for k in v])
        mesh(w("muelle", "canal"), grid, uv, (0.98, 0.98, 0.98), [(-sx, 0, 0), (-sx, 0, 0), UP, UP], group=10)


def walks(w):
    """Losas de verdad en los muelles y en las dos avenidas, para que el suelo aguante mirado de cerca."""
    s, land, rng = P.SHORES, P.LAND, np.random.default_rng(64)
    pale, warm, line = (1.0, 0.94, 0.84), (0.95, 0.86, 0.73), tone(RED_ROCK, 0.92)
    side_of_canal = degrees(asin((P.CANAL_SIDE + 4.0) / s[5]))
    rings = [
        ("casas", land["costa"], [s[5] + 3.7, s[5] + 5.6, s[5] + 6.8, s[5] + 17.0, s[5] + 30.5], [pale, line, pale, warm], [(180 - side_of_canal, 180 + side_of_canal)]),
        ("anillos", land["fuera"], [s[3] + 3.7, s[3] + 15.0], [pale], [QUARRY_SPAN]), ("anillos", land["fuera"], [s[4] - 30.0, s[4] - 14.0, s[4] - 3.7], [warm, pale], []),
        ("anillos", land["dentro"], [s[1] + 3.7, s[1] + 16.0], [pale], []), ("anillos", land["dentro"], [s[2] - 30.0, s[2] - 14.0, s[2] - 3.7], [warm, pale], []),
        ("anillos", land["dentro"], [819.0, 821.0, 835.0, 837.0], [line, pale, line], []),
    ]
    for piece, top, radii, tones, holes in rings:
        for a, b in split(holes):
            turns = arc(radii[-1], a, b, 2.4)
            for k in range(0, len(turns) - 1, 6):
                shade = rng.uniform(0.95, 1.02)
                sweep(w("losa", piece, "-paseo"), turns[k:k + 7], radii[0], [(r - radii[0], top + 0.1) for r in radii], radii, 1, [tone(c, shade) for c in tones], ["up"] * len(tones), group=6)
        w.density[piece, "-paseo"] = 0.14
    out = frame((0.0, 0.0), P.ROAD)
    half = P.BRIDGE_WIDE / 2
    lanes = [-half, -half + 1.6, half - 1.6, half]
    for r0, r1, top in ((s[1] + 16.0, s[2] - 30.0, land["dentro"]), (s[3] + 15.0, s[4] - 30.0, land["fuera"])):
        d = np.linspace(r0, r1, 9)
        mesh(w("losa", "anillos", "-paseo"), [out(d, y, top + 0.14) for y in lanes], [np.c_[d, np.full(9, y)] for y in lanes], [line, pale, line], UP, 4)
    for sx in (-1, 1):
        xs = [P.CANAL_SIDE + 3.7, P.CANAL_SIDE + 14.0, P.CANAL_SIDE + 28.0]
        y = np.linspace(-(P.RADIUS**2 - xs[-1] ** 2) ** 0.5 + 0.1, -(s[5] + 30.0), 11)
        mesh(w("losa", "casas", "-paseo"), [np.c_[np.full(11, sx * x), y, np.full(11, land["costa"] + 0.1)] for x in xs], [np.c_[y, np.full(11, x)] for x in xs], [pale, warm], UP, 5)


def portal(w, piece, at, bearing, wide, spring, crown, half, top, deep, stone="muelle", dark=SOOT):
    """Boca de un paso cubierto: el muelle con un arco abierto y el túnel detrás. `bearing` es hacia dónde se sale."""
    out = frame(at, bearing)
    n = 10
    t = np.linspace(-1, 1, n + 1) * wide / 2
    arch = spring + (crown - spring) * np.sqrt(np.clip(1 - (2 * t / wide) ** 2, 0, 1))
    face = (out(1, 0, 0) - out(0, 0, 0))
    v = lambda z: np.maximum(0.1, 16.0 + np.asarray(z, float) - top - 0.4)  # noqa: E731
    p = w(stone, piece)
    high = top + 0.35
    mesh(p, [out(0, t, arch), out(0, t, high)], [np.c_[t, v(arch)], np.c_[t, np.full(n + 1, 15.95)]], (0.98,) * 3, face, 99)
    for a, b in ((-half, -wide / 2), (wide / 2, half)):
        q = np.array([a, b])
        zs = (LOW, 0.8, spring, high)
        mesh(p, [out(0, q, z) for z in zs], [np.c_[q, np.full(2, 15.95 if z == high else v(z))] for z in zs], (0.98,) * 3, face, 99)
    q = np.array([-half, half])
    mesh(p, [out(0, q, high), out(-2.4, q, high), out(-3.9, q, top - 0.15)], [np.c_[q, np.full(2, k)] for k in (15.95, 15.1, 14.8)], (0.98,) * 3, UP, 99)
    # Dovelas: un aro de piedra negra y roja alrededor de la boca, algo salido.
    ring = w("sillar", piece)
    for j in range(n):
        a0, a1 = pi - pi * j / n, pi - pi * (j + 1) / n
        curve = lambda a, more: (cos(a) * (wide / 2 + more), spring + sin(a) * (crown - spring + more))  # noqa: E731
        q = [curve(a0, 0), curve(a1, 0), curve(a1, 1.3), curve(a0, 1.3)]
        ring.add([out(0.35, y, z) for y, z in q], [(0, 1, 2, 3)], [BLACK_ROCK if j % 2 else RED_ROCK], [np.array(q)])
    # El túnel: paredes y bóveda, cada vez más oscuras hacia dentro.
    side = [(-wide / 2, LOW), *zip(t, arch), (wide / 2, LOW)]
    y, z = np.array(side).T
    depths = np.array([0.0, -9.0, -22.0, -deep])
    inside = out(-1.0, 0, spring)
    rows = [out(d, y, z) for d in depths]
    run = np.r_[0, np.cumsum(np.hypot(np.diff(y), np.diff(z)))]
    mesh(w("sillar", piece), rows, [np.c_[run, np.full(len(run), -d)] for d in depths], [(0.62, 0.6, 0.57), (0.3, 0.29, 0.28), (0.1, 0.1, 0.1)],
         lambda q: (inside - q) * (1, 1, 1) + (out(-20, 0, 0) - out(0, 0, 0)) * 0, 99)
    w("plain", piece).add([out(-deep, a, b) for a, b in ((-wide, LOW), (wide, LOW), (wide, crown + 1), (-wide, crown + 1))], [(0, 1, 2, 3)], dark)


def covered_ways(w):
    s = P.SHORES
    for r, b in passages().items():
        side = 1 if r in (s[2], s[4]) else -1
        top = P.LAND["dentro"] if r in s[1:3] else P.LAND["fuera"]
        portal(w, "pasos", P.polar(b, r), b if side > 0 else b + 180, 12.0, 2.2, 7.0, 9.0, top, 60.0)


def ship_sheds(w):
    """Cocheras de dos en fondo, abiertas en la roca del anillo grande."""
    c, r, top = P.SHEDS, P.SHORES[4], P.LAND["fuera"]
    half, wide, high, deep = c["pitch"] / 2, c["wide"] / 2, c["high"], c["deep"]
    for _, _, middles in sheds():
        for b in middles:
            out = frame(P.polar(b, r), b)
            face = out(1, 0, 0) - out(0, 0, 0)
            p = w("muelle", "cocheras")
            v = lambda z: max(0.1, 16.0 + z - top - 0.4)  # noqa: E731
            q = np.array([-half, half])
            mesh(p, [out(0, q, high), out(0, q, top + 0.35), out(-2.4, q, top + 0.35), out(-3.9, q, top - 0.15)], [np.c_[q, np.full(2, k)] for k in (v(high), 15.95, 15.1, 14.8)],
                 (0.98,) * 3, [face, UP, UP], 99)
            for a, d in ((-half, -wide), (wide, half)):
                q = np.array([a, d])
                mesh(p, [out(0, q, z) for z in (LOW, 0.8, high)], [np.c_[q, np.full(2, v(z))] for z in (LOW, 0.8, high)], (0.9,) * 3, face, 99)
            # Capiteles rojos y dinteles de madera.
            for y in (-wide - 0.6, wide + 0.6):
                w("sillar", "cocheras").box(out(0.25, y, high - 1.2), (1.3, 1.7, 1.2), 90 - b, 1.0, RED_ROCK, bottom=True)
            i = w("sillar", "cocheras")
            d = np.array([0.0, -10.0, -deep])
            for y in (-wide, wide):
                look = (out(0, -y, 0) - out(0, 0, 0))
                mesh(i, [out(d, y, LOW), out(d, y, high)], [np.c_[-d, np.full(3, 0.0)], np.c_[-d, np.full(3, high - LOW)]], (0.42, 0.40, 0.38), look, 99)
            q = np.array([-wide, wide])
            mesh(i, [out(k, q, high) for k in d], [np.c_[q, np.full(2, -k)] for k in d], (0.40, 0.38, 0.36), (0, 0, -1), 99)
            mesh(w("plain", "cocheras"), [out(k, q, z) for k, z in ((2.0, -1.8), (-14.0, -0.2), (-deep, 1.4))], [np.c_[q, np.full(2, -k)] for k in (2, -14, -deep)], srgb(92, 70, 50), UP, 99)
            w("plain", "cocheras").add([out(-deep, a, z) for a, z in ((-wide, LOW), (wide, LOW), (wide, high), (-wide, high))], [(3, 2, 1, 0)], SOOT)


# --- Muros de metal -----------------------------------------------------------------------------------
def polish(name, bearing):
    """Brillo de cada tramo de muro: unos más pulidos que otros, y más donde el sol da de frente a quien llega."""
    k = int(round(bearing * 10))
    own = 0.90 + 0.20 * ((k * 7919) % 97) / 96
    return own * (1 + 0.30 * exp(-(((bearing - 194 + 180) % 360 - 180) / 17) ** 2))


def bays(name):
    """Rumbos de las torres de un muro y, entre ellas, los tramos. El hueco de la puerta queda fuera."""
    r, _, pitch = P.WALLS[name]
    count = round(2 * pi * r / pitch)
    towers = [P.ROAD + 360 * (k + 0.5) / count for k in range(count)]
    gap = degrees(GATE_HALF / r)
    return towers, [(P.ROAD + gap, towers[0]), *zip(towers, towers[1:]), (towers[-1], P.ROAD + 360 - gap)]


GATE_HALF = 27.0  # media abertura de las puertas


def curtains(w):
    """Los tres muros. La imagen de las chapas cubre justo el alto del muro."""
    for name, (r, high, _) in P.WALLS.items():
        base = {"bronce": P.LAND["fuera"], "estano": P.LAND["dentro"], "oricalco": P.LAND["isla"]}[name]
        h = P.WALL_WIDE / 2
        profile = [(h + 0.8, base - 0.6), (h, base + high * 0.095), (h, base + high), (-h, base + high), (-h, base + high * 0.095), (-h - 0.8, base - 0.6)]
        v = [0.0, 1.52, 16.0, 15.2, 1.52, 0.0]
        step = {"bronce": 1.8, "estano": 2.6, "oricalco": 4.0}[name]
        for a, b in bays(name)[1]:
            metal = tone(METAL[name], polish(name, (a + b) / 2))
            # La chapa mide 16 metros en la imagen, sea cual sea el alto del muro.
            sweep(w("cobre" if name == "oricalco" else "chapa", f"muro-{name}"), arc(r, a, b, step), r, profile, v, 1, [metal, metal, tone(metal, 0.92), metal, metal],
                  ["out", "out", "up", "in", "in"], group=16, u0=radians(a) * r * 16.0 / high, wide=16.0 / high)


def gatehouse(w, piece, at, bearing, ground, metal, high=37.0, stone=WHITE_ROCK, plate="chapa", wide=21.0, trim=None):
    """Puerta con dos torres sobre el camino: arco en medio, galería encima y remates de oro. Mira a los dos lados."""
    out = frame(at, bearing)
    turn, trim = 90 - bearing, trim or metal
    side = 17.0
    p, s, g = w(plate, piece), w("sillar", piece), w("metal", piece)
    level = lambda z: 16.0 * z / high  # noqa: E731
    for sx in (-1, 1):
        y = sx * (wide / 2 + side / 2)
        s.box(out(0, y, ground - 1.0), (side + 2.6, side + 2.6, 5.0), turn, 0.97, BLACK_ROCK)
        s.box(out(0, y, ground + 4.0), (side + 1.6, side + 1.6, 1.2), turn, 1.0, RED_ROCK)
        for k in range(4):  # cuerpo: cuatro caras con las chapas a la medida
            a = radians(90 * k)
            face = lambda q, z, t: out(cos(a) * (side / 2 * t) - sin(a) * q * t, y + sin(a) * (side / 2 * t) + cos(a) * q * t, z)  # noqa: B023, E731
            q = np.array([-side / 2, side / 2])
            zs, ts = (ground + 5.2, ground + high), (1.0, 0.92)
            look = face(0, 0, 2.0) - face(0, 0, 1.0)
            mesh(p, [face(q, z, t) for z, t in zip(zs, ts)], [np.c_[q, np.full(2, level(z - ground))] for z in zs], metal, look, 99)
        s.box(out(0, y, ground + high), (side * 0.92 + 2.6, side * 0.92 + 2.6, 1.6), turn, 1.0, WHITE_ROCK, bottom=True)
        crown_of(g, out, y, ground + high + 1.6, side * 0.92 + 2.0, trim, turn)
        # Ventanas estrechas a los dos lados del camino.
        for d in (-1, 1):
            for z in (13, 21, 29):
                w("plain", piece).box(out(d * side * 0.478, y, ground + z), (0.5, 1.5, 3.2), turn, 1.0, SOOT)
    # Arco sobre el camino.
    spring, rise, top = ground + 9.0, 9.0, ground + 27.0
    n = 10
    t = np.linspace(-1, 1, n + 1) * wide / 2
    arch = spring + rise * np.sqrt(np.clip(1 - (2 * t / wide) ** 2, 0, 1))
    for d in (-1, 1):
        x = d * 5.5
        look = out(d, 0, 0) - out(0, 0, 0)
        mesh(s, [out(x, t, arch), out(x, t, top)], [np.c_[t, arch], np.c_[t, np.full(n + 1, top)]], stone, look, 99)
        for j in range(n):
            a0, a1 = pi - pi * j / n, pi - pi * (j + 1) / n
            q = [(cos(a) * (wide / 2 + m) if m == 0 else cos(a) * (wide / 2 - 0.2), spring + sin(a) * (rise + m)) for a, m in ((a0, 0), (a1, 0), (a1, 1.6), (a0, 1.6))]
            s.add([out(x + d * 0.3, yy, zz) for yy, zz in q], [(0, 1, 2, 3)], [BLACK_ROCK if j % 2 else RED_ROCK], [np.array(q)])
        g.box(out(x + d * 0.4, 0, top - 4.6), (0.8, wide - 1.0, 2.2), turn, 1.0, lit(GOLD, 0.25), bottom=True)
        # Hojas de la puerta, abiertas contra las torres.
    for sx in (-1, 1):
        g.box(out(-1.0, sx * (wide / 2 - 0.5), ground), (8.5, 0.5, 15.5), turn, 1.0, trim, bottom=False)
    rows = [out(-5.5, t, arch), out(5.5, t, arch)]
    mesh(s, rows, [np.c_[t, np.zeros(n + 1)], np.c_[t, np.full(n + 1, 11.0)]], stone, lambda q: (0, 0, -1) if abs(q[2] - spring) > 0.5 else out(0, 0, spring) - q, 99)
    for sx in (-1, 1):
        q = np.array([-5.5, 5.5])
        mesh(s, [out(q, sx * wide / 2, ground - 0.5), out(q, sx * wide / 2, spring)], [np.c_[q, np.zeros(2)], np.c_[q, np.full(2, 9.5)]], stone, out(0, -sx, 0) - out(0, 0, 0), 99)
    s.box(out(0, 0, top), (12.6, wide, 1.2), turn, 1.0, WHITE_ROCK, bottom=True)
    for d in (-1, 1):
        for k in range(5):
            s.box(out(d * 5.7, (k - 2) * wide / 5, top + 1.2), (1.0, 2.6, 2.2), turn, 1.0, WHITE_ROCK)


def crown_of(part, out, y, z, wide, color, turn, steps=3):
    """Remate de una torre: almenas de cuerno, tejado en escalones y una punta de oro."""
    for a in (-1, 1):
        for b in (-1, 1):
            part.box(out(a * (wide / 2 - 0.9), y + b * (wide / 2 - 0.9), z), (1.8, 1.8, 3.4), turn, 0.55, lit(GOLD, 0.25))
    for k in range(steps):
        size = wide * (0.74 - 0.2 * k)
        part.box(out(0, y, z + 2.4 * k), (size, size, 2.4), turn, 0.86, tone(color, 1 - 0.06 * k))
    part.box(out(0, y, z + 2.4 * steps), (1.5, 1.5, 6.5), turn, 0.12, lit(GOLD, 0.55))


def gates(w):
    """Una puerta a cada lado de cada puente. Las del lado de dentro cierran los muros de metal."""
    s, land = P.SHORES, P.LAND
    for name, (r, _, _) in P.WALLS.items():
        base = {"bronce": land["fuera"], "estano": land["dentro"], "oricalco": land["isla"]}[name]
        gatehouse(w, f"muro-{name}", P.polar(P.ROAD, r), P.ROAD, base, METAL[name], {"bronce": 37, "estano": 35, "oricalco": 42}[name],
                  plate="cobre" if name == "oricalco" else "chapa", trim=lit(ORICHALCUM, 0.08) if name == "oricalco" else None)
    for r, base in ((s[1], land["dentro"]), (s[3], land["fuera"]), (s[5], land["costa"])):
        gatehouse(w, "puentes", P.polar(P.ROAD, r + 11.0), P.ROAD, base, WHITE_ROCK, 32, plate="sillar")


# --- Puentes ---------------------------------------------------------------------------------------------
SPANS = ((0, 1, 5, 3.2), (2, 3, 9, 4.6), (4, 5, 13, 5.6))  # orilla de salida, de llegada, arcos y lomo


def deck(k):
    """Altura del tablero del puente `k` según los metros recorridos. Devuelve también el largo."""
    a, b, _, hump = SPANS[k]
    z = [P.LAND[n] for n in ("isla", "dentro", "dentro", "fuera", "fuera", "costa")]
    size = P.SHORES[b] - P.SHORES[a]
    return lambda s: z[a] + 0.4 + (z[b] - z[a]) * s / size + hump * (1 - (2 * s / size - 1) ** 2), size


def bridges(w):
    for k, (a, _, count, _) in enumerate(SPANS):
        high, size = deck(k)
        out = frame(P.polar(P.ROAD, P.SHORES[a]), P.ROAD)
        half, pier = P.BRIDGE_WIDE / 2, 6.0
        middle = 26.0 if k else 25.0  # el arco del centro, más ancho: por ahí pasan los barcos
        span = (size - middle - (count - 1) * pier) / (count - 1)
        p, floor = w("sillar", "puentes", f"-{k}"), w("losa", "puentes", f"-{k}")
        s0 = 0.0
        for j in range(count):
            wide = middle if j == count // 2 else span
            n = 10
            s = np.linspace(s0, s0 + wide, n + 1)
            t = np.linspace(-1, 1, n + 1)
            spring = 1.6
            rise = high(s0 + wide / 2) - 2.6 - spring
            arch = spring + rise * np.sqrt(np.clip(1 - np.abs(t) ** 2.2, 0, 1))
            ring = np.minimum(arch + 1.4, high(s) - 0.7)
            for side in (-1, 1):
                look = out(0, side, 0) - out(0, 0, 0)
                y = side * half
                mesh(p, [out(s, y, arch), out(s, y, ring), out(s, y, high(s) + 0.1)], [np.c_[s, arch], np.c_[s, ring], np.c_[s, high(s)]], [RED_ROCK if j % 2 else BLACK_ROCK, WHITE_ROCK], look, 99)
            mesh(p, [out(s, -half, arch), out(s, half, arch)], [np.c_[s, np.zeros(n + 1)], np.c_[s, np.full(n + 1, 2 * half)]], (0.86, 0.83, 0.78), lambda q: (0, 0, -1), 99)
            if j < count - 1:
                x = s0 + wide + pier / 2
                foot = [out(x - pier / 2, -half, 0), out(x, -half - 5.0, 0), out(x + pier / 2, -half, 0), out(x + pier / 2, half, 0), out(x, half + 5.0, 0), out(x - pier / 2, half, 0)]
                ring_ = [(q[0], q[1]) for q in foot]
                area = sum(ring_[i][0] * ring_[(i + 1) % 6][1] - ring_[(i + 1) % 6][0] * ring_[i][1] for i in range(6))
                p.prism(ring_ if area > 0 else ring_[::-1], -21.0, spring + 1.4, (0.62, 0.60, 0.54))
                q = np.array([x - pier / 2, x + pier / 2])
                for side in (-1, 1):  # estribo que sube hasta el tablero
                    look = out(0, side, 0) - out(0, 0, 0)
                    mesh(p, [out(q, side * half, 1.0), out(q, side * half, high(q) + 0.1)], [np.c_[q, np.full(2, 1.0)], np.c_[q, high(q)]], WHITE_ROCK, look, 99)
                    p.box(out(x, side * (half + 0.9), spring), (pier * 0.62, 2.2, float(high(x)) - spring + 0.4), 90 - P.ROAD, 0.9, WHITE_ROCK)
            s0 += wide + pier
        s = np.linspace(-9, size + 9, max(12, int(size / 12)))
        z = np.where((s >= 0) & (s <= size), high(np.clip(s, 0, size)), np.where(s < 0, high(0.0), high(size)))
        lanes = [-half - 0.6, -half + 2.2, -half + 3.2, half - 3.2, half - 2.2, half + 0.6]
        mesh(floor, [out(s, y, z + 0.12) for y in lanes], [np.c_[s, np.full(len(s), y)] for y in lanes], [(0.94, 0.92, 0.88), RED_ROCK, (1.0, 0.98, 0.94), RED_ROCK, (0.94, 0.92, 0.88)], UP, 8)
        for side in (-1, 1):
            y = side * (half + 0.1)
            rows = [out(s, y + side * 0.5, z - 1.2), out(s, y + side * 0.5, z + 1.5), out(s, y - side * 0.5, z + 1.5), out(s, y - side * 0.5, z + 0.1)]
            mesh(p, rows, [np.c_[s, np.full(len(s), v)] for v in (0, 2.7, 3.7, 5.1)], [WHITE_ROCK, WHITE_ROCK, (0.95, 0.92, 0.86)], [out(0, side, 0) - out(0, 0, 0), UP, out(0, -side, 0) - out(0, 0, 0)], 8)


# --- Hipódromo -------------------------------------------------------------------------------------------
def track_walls(w):
    """Los dos muros bajos de la pista y el de detrás de cada talud."""
    wide, back, front, track = P.BANK
    ground = P.LAND["fuera"]
    p = w("sillar", "hipodromo")
    for r, side in ((P.TRACK[0], 1), (P.TRACK[1], -1)):
        turns = arc(r, 0, 360, 2.5)
        sweep(p, turns, r, [(0.0, track - 0.6), (0.0, front + 0.2), (0.0, front + 1.0), (-1.1, front + 1.0), (-1.1, front - 0.3)], [0, 2.2, 3.0, 4.1, 5.4], side,
              [WHITE_ROCK, RED_ROCK, WHITE_ROCK, WHITE_ROCK], ["out", "out", "up", "in"], group=8)
        far = r - side * wide
        # El camino de los puentes corta el muro de detrás.
        gap = degrees(25.0 / far)
        for a, b in split([(P.ROAD - gap, P.ROAD + gap)]):
            sweep(p, arc(far, a, b, 2.5), far, [(0.0, ground - 0.5), (0.0, back - 0.9), (0.0, back + 0.9), (1.2, back + 0.9), (1.2, back - 0.4)], [0, 3.4, 5.2, 6.4, 7.6], -side,
                  [WHITE_ROCK, BLACK_ROCK, WHITE_ROCK, WHITE_ROCK], ["out", "out", "up", None], group=8)


def crossing(w):
    """Dos pasarelas llevan el camino de los puentes por encima de la pista, sin cortar las carreras."""
    t0, t1 = P.TRACK
    ground, track = P.LAND["fuera"], P.BANK[3]
    out = frame(P.polar(P.ROAD, t0), P.ROAD)
    size, half, top = t1 - t0, P.BRIDGE_WIDE / 2, 17.5
    p, floor = w("sillar", "puentes", "-pista"), w("losa", "puentes", "-pista")
    ramp = 46.0
    high = lambda s: np.interp(s, [-ramp, 0, size, size + ramp], [ground + 0.2, top, top, ground + 0.2])  # noqa: E731
    s = np.r_[np.linspace(-ramp, 0, 5), np.linspace(0, size, 11)[1:], np.linspace(size, size + ramp, 5)[1:]]
    lanes = [-half - 0.6, -half + 2.2, -half + 3.2, half - 3.2, half - 2.2, half + 0.6]
    mesh(floor, [out(s, y, high(s)) for y in lanes], [np.c_[s, np.full(len(s), y)] for y in lanes], [(0.94, 0.92, 0.88), RED_ROCK, (1.0, 0.98, 0.94), RED_ROCK, (0.94, 0.92, 0.88)], UP, 7)
    count, pier = 7, 5.0
    span = (size - (count - 1) * pier) / count
    for side in (-1, 1):
        look = out(0, side, 0) - out(0, 0, 0)
        y = side * half
        for a, b in ((-ramp, 0.0), (size, size + ramp)):
            q = np.linspace(a, b, 5)
            mesh(p, [out(q, y, np.full(5, ground - 0.6)), out(q, y, high(q))], [np.c_[q, np.zeros(5)], np.c_[q, high(q) - ground]], WHITE_ROCK, look, 99)
        rows = [out(s, y + side * 0.6, high(s) - 1.0), out(s, y + side * 0.6, high(s) + 1.4), out(s, y - side * 0.4, high(s) + 1.4), out(s, y - side * 0.4, high(s))]
        mesh(p, rows, [np.c_[s, np.full(len(s), v)] for v in (0, 2.4, 3.4, 4.8)], [RED_ROCK, WHITE_ROCK, WHITE_ROCK], [look, UP, -look], 7)
        s0 = 0.0
        for j in range(count):
            n = 8
            q, t = np.linspace(s0, s0 + span, n + 1), np.linspace(-1, 1, n + 1)
            arch = track + 1.0 + (top - 2.0 - track - 1.0) * np.sqrt(np.clip(1 - np.abs(t) ** 2.2, 0, 1))
            mesh(p, [out(q, y, arch), out(q, y, np.full(n + 1, top + 0.05))], [np.c_[q, arch], np.c_[q, np.full(n + 1, top)]], WHITE_ROCK, look, 99)
            if side > 0:
                mesh(p, [out(q, -half, arch), out(q, half, arch)], [np.c_[q, np.zeros(n + 1)], np.c_[q, np.full(n + 1, 30.8)]], (0.85, 0.82, 0.77), (0, 0, -1), 99)
                if j < count - 1:
                    p.box(out(s0 + span + pier / 2, 0, track - 0.5), (pier, 2 * half + 0.2, top - track + 0.4), 90 - P.ROAD, 1.0, (0.9, 0.87, 0.82))
            s0 += span + pier


# --- Puerto ------------------------------------------------------------------------------------------------
MOLES = ((158, 104), (165, 84), (171.5, 116), (188.5, 116), (195, 84), (202, 104))  # rumbo y largo


def harbour(w):
    """Espigones de piedra delante de los almacenes y las dos torres de la boca del canal."""
    r, top = P.SHORES[5], P.LAND["costa"] - 3.4
    for b, size in MOLES:
        out = frame(P.polar(b, r), b + 180)
        p = w("muelle", "mercaderes")
        half = 8.0
        s = np.linspace(-1.5, size, 7)
        v = lambda z: max(0.1, 16.0 + z - top - 0.4)  # noqa: E731
        for side in (-1, 1):
            mesh(p, [out(s, side * half, z) for z in (-14.0, 0.8, top)], [np.c_[s, np.full(7, v(z))] for z in (-14.0, 0.8, top)], (0.96,) * 3, out(0, side, 0) - out(0, 0, 0), 99)
        y = np.linspace(-half, half, 3)
        mesh(p, [out(size, y, z) for z in (-14.0, 0.8, top)], [np.c_[y, np.full(3, v(z))] for z in (-14.0, 0.8, top)], (0.96,) * 3, out(1, 0, 0) - out(0, 0, 0), 99)
        mesh(w("losa", "mercaderes"), [out(s, q, top) for q in (-half, -half + 1.4, half - 1.4, half)], [np.c_[s, np.full(7, q)] for q in (-half, -half + 1.4, half - 1.4, half)],
             [(0.9, 0.88, 0.84), (0.98, 0.95, 0.9), (0.9, 0.88, 0.84)], UP, 99)
        stairs = w("sillar", "mercaderes")
        for k in range(7):  # escalera del muelle al espigón
            stairs.box(out(1.0 + 1.1 * k, 0, top - 0.2), (1.1, 9.0, (7 - k) * 3.4 / 7), 90 - (b + 180), 1.0, WHITE_ROCK)
        w("sillar", "mercaderes").box(out(size - 5.0, 0, top), (7.0, 7.0, 7.5), 90 - b, 0.86, BLACK_ROCK if int(b) % 2 else RED_ROCK)
        w("metal", "mercaderes").box(out(size - 5.0, 0, top + 7.5), (3.4, 3.4, 3.6), 90 - b, 0.4, lit(GOLD, 0.45))
    for sx in (-1, 1):
        lighthouse(w, "canal", (sx * (P.CANAL_SIDE + 17.0), -(P.SHORES[5] + 20.0)), P.LAND["costa"])


def lighthouse(w, piece, at, ground):
    """Torre de la boca del canal: tres cuerpos de colores distintos y un fuego arriba."""
    s, g = w("sillar", piece), w("metal", piece)
    x, y = at
    s.box((x, y, ground - 1), (25, 25, 4.0), 0, 0.98, BLACK_ROCK)
    s.box((x, y, ground + 3), (20, 20, 17), 0, 0.93, WHITE_ROCK)
    s.box((x, y, ground + 20), (20.4, 20.4, 1.4), 0, 1.0, RED_ROCK, bottom=True)
    s.box((x, y, ground + 21.4), (13.5, 13.5, 13), 0, 0.92, RED_ROCK)
    s.box((x, y, ground + 34.4), (14.6, 14.6, 1.2), 0, 1.0, WHITE_ROCK, bottom=True)
    for a in (-1, 1):
        for b in (-1, 1):
            s.box((x + a * 4.6, y + b * 4.6, ground + 35.6), (1.7, 1.7, 7.0), 0, 0.9, WHITE_ROCK)
            g.box((x + a * 8.6, y + b * 8.6, ground + 21.4), (1.8, 1.8, 4.2), 0, 0.3, lit(GOLD, 0.35))
    g.box((x, y, ground + 42.6), (12.4, 12.4, 1.0), 0, 1.0, lit(GOLD, 0.2), bottom=True)
    g.box((x, y, ground + 43.6), (10.5, 10.5, 5.2), 0, 0.12, lit(GOLD, 0.25))
    g.lathe([(1.2, 0), (2.6, 1.6), (2.4, 2.0)], (x, y, ground + 35.6), 10, lit(GOLD, 0.2))
    for k in range(4):  # puertas y ventanas
        a = radians(90 * k)
        for z, d, q in ((ground + 3, 10.1, (4.2, 7.0)), (ground + 25, 6.7, (2.2, 5.0))):
            w("plain", piece).box((x + cos(a) * d, y + sin(a) * d, z), (0.5, q[0], q[1]) if k % 2 == 0 else (q[0], 0.5, q[1]), 0, 1.0, SOOT)


FAULTS = ((168.4, 9.0), (177.0, -6.5), (192.3, 11.0), (205.0, -8.0), (151.0, -10.0), (226.0, 7.0), (262.0, -9.0), (301.0, 12.0), (339.0, -7.0), (17.0, 10.0), (58.0, -12.0), (96.0, 8.0), (127.0, -6.0))


def cliff(w):
    """El corte del disco como roca de verdad: la piedra de tres colores en bancos torcidos, partidos por fallas y grietas,
    con unos bloques más salidos que otros."""
    rng = np.random.default_rng(65)
    part, R, foot, land = w("rock", "anillos", "-corte"), P.RADIUS, P.FLOOR, P.LAND["costa"]
    beds = [  # techo de cada banco, color y cuánto pueden salir sus bloques
        (land - 1.2, (0.98, 0.93, 0.85), 4.0), (-7.0, (0.84, 0.78, 0.70), 2.2), (-14.0, srgb(180, 118, 98), 3.4), (-26.0, srgb(150, 102, 88), 2.4), (-37.0, srgb(112, 112, 122), 5.0),
        (-56.0, (0.86, 0.80, 0.73), 4.0), (-76.0, srgb(166, 112, 96), 3.0), (-98.0, srgb(112, 112, 122), 4.0),
    ]
    fold = lambda b: 5.5 * sin(radians(2 * b + 40)) + 3.2 * sin(radians(5 * b + 120)) + 1.6 * sin(radians(11 * b))  # noqa: E731
    slip = lambda b: sum(d * exp(-(b - q) / 9.0) for q, d in FAULTS if b >= q)  # noqa: E731
    mouth = degrees(asin((P.CANAL_SIDE + 0.2) / R))
    surface = lambda b: -P.CANAL_DEEP - 0.1 if abs(b - 180) < mouth - 1e-6 else land  # noqa: E731
    fade = lambda h: 0.07 + 0.93 * min(1.0, max(0.0, (h - foot) / 118.0)) ** 1.25  # noqa: E731
    spot = lambda b, d, h: ((R + d) * sin(radians(b)), (R + d) * cos(radians(b)), h)  # noqa: E731

    def quad(q, uv, color, k):
        part.add(q, [(0, 1, 2, 3)], tone(color, k * fade((q[0][2] + q[2][2]) / 2)), [uv])

    fixed = [180 - mouth, 180 + mouth]
    for i, (top, color, proud) in enumerate(beds):
        # Los bloques son menores delante, por donde se llega, y arriba.
        marks, b = [], 0.0
        while b < 359.2:
            marks.append(b)
            b += rng.uniform(0.8, 2.4) * (1.0 if 100 < b < 260 else 2.8) * (1.0 if i < 4 else 1.7)
        marks = sorted({*marks, *fixed, *(q % 360 for q, _ in FAULTS)})
        marks = [m for m in marks if m in fixed or all(abs(m - f) > 0.12 for f in fixed)]
        cells = []
        for a, b in zip(marks, [*marks[1:], marks[0] + 360]):
            if b - a > 0.6 and rng.random() < 0.26 and i < 5:  # una grieta: estrecha, hundida y oscura
                m = a + rng.uniform(0.25, 0.75) * (b - a)
                h = rng.uniform(0.03, 0.08)
                cells += [(a, m, 0), (m, m + h, 1), (m + h, b, 0)]
            else:
                cells.append((a, b, 0))
        # Un bloque largo es una cuerda del círculo: sale lo justo para no meterse en el corte pintado que lleva detrás.
        out = [R * (1 - cos(radians(b - a) / 2)) + (0.35 if crack else 0.7 + proud * rng.uniform(0, 1) ** 1.4) for a, b, crack in cells]
        lift = rng.uniform(-2.0, 2.0, (len(cells), 2))
        below = beds[i + 1][0] if i + 1 < len(beds) else foot
        for k, (a, b, crack) in enumerate(cells):
            e = 1e-5
            cap = surface((a + b) / 2)
            shift = lambda q: 0.0 if i == 0 else fold(q) + slip(q)  # noqa: B023, E731
            tops = [min(top + shift(q) + (0 if i == 0 else lift[k, m]), cap - 1.2) for m, q in enumerate((a, b - e))]
            feet = [foot if i + 1 == len(beds) else below + fold(q) + slip(q) - 3.0 for q in (a, b - e)]
            tops, feet = [max(t, foot) for t in tops], [max(foot, min(t, f)) for t, f in zip(tops, feet)]
            if max(tops[0] - feet[0], tops[1] - feet[1]) < 0.4:
                continue
            d, own = out[k], rng.uniform(0.80, 1.10) * (0.45 if crack else 1.0)
            lean = 0.25 * d
            u = radians(a) * R, radians(b) * R
            s0, s1 = (0, 0) if crack or a in fixed or b in fixed else np.degrees(rng.uniform(-3, 11, 2) / R)  # los lados no van a plomo
            quad([spot(a, d, tops[0]), spot(b, d, tops[1]), spot(b + s1, d - lean, feet[1]), spot(a - s0, d - lean, feet[0])], [(u[0], tops[0]), (u[1], tops[1]), (u[1], feet[1]), (u[0], feet[0])], color, own)
            if d - (out[k - 1] if k else 0) > 0.8 or crack or d > 1.6:
                quad([spot(a, -0.05, tops[0]), spot(b, -0.05, tops[1]), spot(b, d, tops[1]), spot(a, d, tops[0])], [(u[0], 0), (u[1], 0), (u[1], d), (u[0], d)], color, own * 1.06)
            n = out[(k + 1) % len(cells)]
            if abs(n - d) > 0.25:  # el lado del que sale más
                near, far = min(n, d), max(n, d)
                q = [spot(b, far, tops[1]), spot(b, near, tops[1]), spot(b, near - 0.25 * near, feet[1]), spot(b, far - 0.25 * far, feet[1])]
                uv = [(far, tops[1]), (near, tops[1]), (near, feet[1]), (far, feet[1])]
                quad(q if d > n else q[::-1], uv if d > n else uv[::-1], color, own * 0.9)
    # La tierra de encima, hasta el borde.
    marks = sorted({*np.arange(0, 360, 2.0), *fixed})
    for a, b in zip(marks, [*marks[1:], marks[0] + 360]):
        cap = surface((a + b) / 2)
        u = radians(a) * R, radians(b) * R
        quad([spot(a, 0.02, cap + 0.02), spot(b, 0.02, cap + 0.02), spot(b, 1.3, cap - 1.5), spot(a, 1.3, cap - 1.5)], [(u[0], 0), (u[1], 0), (u[1], 2), (u[0], 2)], srgb(146, 118, 88), rng.uniform(0.85, 1.05))
    w.density["anillos", "-corte"] = 0.16


def build(w):
    cliff(w)
    quarry(w)
    quays(w)
    walks(w)
    covered_ways(w)
    ship_sheds(w)
    curtains(w)
    gates(w)
    bridges(w)
    track_walls(w)
    crossing(w)
    harbour(w)
