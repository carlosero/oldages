"""Formas que se repiten en las obras de la ciudad de Platón: tiras que siguen un arco, tejados, columnas y árboles de pocos lados."""

import json
import sys
from math import atan2, cos, degrees, hypot, pi, radians, sin, sqrt

import numpy as np

from comun import life, place
from comun.shapes import WHITE, srgb

UP = (0.0, 0.0, 1.0)
WHITE_ROCK, BLACK_ROCK, RED_ROCK = (1.0, 0.97, 0.92), srgb(92, 88, 92), srgb(196, 92, 68)
BRONZE, TIN, ORICHALCUM, GOLD, SILVER = srgb(226, 166, 92), srgb(214, 222, 234), srgb(196, 118, 90), srgb(250, 196, 96), srgb(226, 232, 242)
TERRACOTTA, IVORY = srgb(208, 112, 74), srgb(246, 234, 208)


def lit(color, own):
    """El mismo color con algo de luz propia: de 0 a 1."""
    return (*color[:3], 1.0 - own)


def full(color):
    """Con sus cuatro números: en una misma malla no se pueden mezclar colores de tres y de cuatro."""
    return (*color[:3], 1.0)[:4] if len(color) == 3 else tuple(color)


def tone(color, k):
    return tuple(min(1.0, c * k) for c in color[:3]) + tuple(color[3:])


def means(tile):
    """Color medio de una imagen de `TILES`, en lineal. Lo apunta `textures.py`."""
    return np.array(json.loads((place.DATA / "medias.json").read_text())[tile])


def wear(part, tile, shown=True):
    """Aclara los colores de algo que lleva encima la imagen `tile`, para que el conjunto quede del color pedido.

    Las fotos del taller no enseñan la imagen de las copias: con `shown=False` solo se aclara al calcular la luz.
    """
    if shown or "--bake" in sys.argv:
        k = 1 / means(tile)
        part.c = [tuple(np.minimum(1.0, np.array(q[:3]) * k)) + tuple(q[3:]) for q in part.c]
    return part


def coat(kind, build, tile, metres, *more):
    """Da de alta una copia quieta que lleva una imagen repetida: hojas, roca o piel."""
    life.SKINS[kind.split("-")[0]] = (tile, metres)
    return life.add(kind, lambda: wear(build(), tile, False), *more)


def arc(r, a0, a1, step=None, count=None):
    """Rumbos repartidos entre dos, con un paso en grados o una cantidad de tramos."""
    count = count or max(1, int(round(abs(a1 - a0) / step)))
    return np.linspace(a0, a1, count + 1)


def spin(bearing):
    """Giro de un modelo que mira a +x para que mire hacia fuera del centro a ese rumbo."""
    return 90.0 - bearing


def frame(at, bearing):
    """Del sistema propio de una obra (a lo largo del rumbo, a su izquierda, alto) al plano."""
    a = radians(bearing)
    along, left = np.array([sin(a), cos(a)]), np.array([-cos(a), sin(a)])

    def out(s, t, z):
        s, t, z = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float), np.asarray(z, float))
        return np.stack([at[0] + s * along[0] + t * left[0], at[1] + s * along[1] + t * left[1], z], -1)

    return out


def mesh(part, grid, uv, color=WHITE, look=UP, group=8, closed=False):
    """Superficie de una cuadrícula de puntos (filas, columnas, 3), partida en trozos de `group` columnas.

    `uv` son metros sobre la imagen. `look` es hacia dónde mira cada fila: una dirección, o una por fila. Hace falta
    que las caras miren hacia fuera para que la luz se calcule bien. `color` puede ser uno por fila.
    """
    g, uv = np.asarray(grid, float), np.asarray(uv, float)
    m, n = g.shape[:2]
    looks = look if np.ndim(look) >= 2 or callable(look) else [look] * (m - 1)
    colors = color if hasattr(color[0], "__len__") else [color] * (m - 1)
    for a in range(0, n - 1, group):
        b = min(a + group, n - 1)
        k = b - a + 1
        v, t = g[:, a:b + 1].reshape(-1, 3), uv[:, a:b + 1].reshape(-1, 2)
        faces, tones, maps = [], [], []
        for i in range(m - 1):
            for j in range(k - 1):
                q = (i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j)
                p = v[list(q)]
                normal = np.cross(p[2] - p[0], p[3] - p[1])
                if np.abs(normal).max() < 1e-9:
                    continue
                want = looks(p.mean(0)) if callable(looks) else np.asarray(looks[i], float)
                if normal @ want < 0:
                    q = q[::-1]
                faces.append(q)
                tones.append(tuple(colors[i]))
                maps.append(t[list(q)])
        if faces:
            part.add(v, faces, tones, maps)
    return part


def sweep(part, angles, r, profile, v, side=1, colors=WHITE, looks=None, group=8, u0=0.0, wide=1.0):
    """Perfil que gira alrededor del centro: `profile` son pares (metros hacia `side`, alto) y `v`, la altura de cada uno en la imagen.

    `side` es 1 si «fuera» es alejarse del centro y -1 si es acercarse. `looks` dice hacia dónde mira cada tramo del
    perfil: "out", "up", "in" o "down".
    """
    a = np.radians(np.asarray(angles, float))
    away = np.stack([np.sin(a), np.cos(a)], -1)
    grid = np.array([np.c_[away * (r + side * d), np.full(len(a), z)] for d, z in profile])
    run = (a - a[0]) * r * wide + u0
    uv = np.array([np.c_[run, np.full(len(a), k)] for k in v])
    names = looks or ["out"] * (len(profile) - 1)
    m = len(profile)

    def face(i):
        name = names[i]
        if name in ("up", "down"):
            return lambda p: (0, 0, 1 if name == "up" else -1)
        sign = side if name == "out" else -side
        return lambda p: (p[0] * sign, p[1] * sign, 0)

    colors = colors if hasattr(colors[0], "__len__") else [colors] * (m - 1)
    # Todas las filas van en la misma malla: comparten puntos y pesan menos.
    looks_at = [face(i) for i in range(m - 1)]
    for a0 in range(0, len(a) - 1, group):
        b0 = min(a0 + group, len(a) - 1)
        k = b0 - a0 + 1
        pts, t = grid[:, a0:b0 + 1].reshape(-1, 3), uv[:, a0:b0 + 1].reshape(-1, 2)
        faces, tones, maps = [], [], []
        for i in range(m - 1):
            if names[i] is None:
                continue
            for j in range(k - 1):
                q = (i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j)
                p = pts[list(q)]
                normal = np.cross(p[2] - p[0], p[3] - p[1])
                if normal @ np.asarray(looks_at[i](p.mean(0)), float) < 0:
                    q = q[::-1]
                faces.append(q)
                tones.append(tuple(colors[i]))
                maps.append(t[list(q)])
        part.add(pts, faces, tones, maps)
    return part


def slab(part, at, size, turn=0.0, color=WHITE, taper=1.0, tile_top=True, bottom=False, courses=None):
    """Caja con la imagen puesta en metros. `courses` corre la altura de las hiladas."""
    return part.box(at, size, turn, taper, color, tile_top, bottom)


def gable(part, at, size, rise, turn=0.0, roof=TERRACOTTA, wall=WHITE, eave=0.7, along=True):
    """Tejado a dos aguas sobre una planta de `size` (largo, ancho), con sus hastiales. La cumbrera va a lo largo."""
    l, w = size[0] / 2, size[1] / 2
    drop = rise * eave / w
    c, s = cos(radians(turn)), sin(radians(turn))
    out = lambda x, y, z: (at[0] + x * c - y * s, at[1] + x * s + y * c, at[2] + z)  # noqa: E731
    e, h = l + eave, w + eave
    slope = hypot(h, rise + drop)
    v = [out(-e, -h, -drop), out(e, -h, -drop), out(e, 0, rise), out(-e, 0, rise), out(e, h, -drop), out(-e, h, -drop)]
    uv = [np.array([(-e, 0), (e, 0), (e, slope), (-e, slope)]), np.array([(-e, 0), (e, 0), (e, slope), (-e, slope)])]
    part.add(v, [(0, 1, 2, 3), (4, 5, 3, 2)], roof, uv)
    part.add([out(-l, -w, 0), out(-l, w, 0), out(-l, 0, rise * 0.97)], [(1, 0, 2)], wall)
    part.add([out(l, -w, 0), out(l, w, 0), out(l, 0, rise * 0.97)], [(0, 1, 2)], wall)
    return part


def column(part, at, r, high, color=WHITE, sides=8, cap=True, base=True, taper=0.84, capital=None):
    """Columna con basa y capitel. Con pocos lados y sin basa sale en 16 triángulos."""
    profile = []
    if base:
        profile += [(r * 1.35, 0), (r * 1.3, r * 0.45)]
    profile += [(r, r * 0.5 if base else 0), (r * taper, high * 0.93)]
    if cap:
        profile += [(r * 1.38, high)] if sides <= 4 else [(r * 1.38, high * 0.985), (r * 1.38, high)]
    t = np.arange(sides) / sides * 2 * pi + pi / sides
    g = [np.c_[at[0] + a * np.cos(t), at[1] + a * np.sin(t), np.full(sides, at[2] + z)] for a, z in profile]
    top = 2 if sides <= 4 else 3
    colors = [[full(capital if capital and cap and i >= len(profile) - top else color)] * sides for i in range(len(profile) - 1)]
    part.sheet(g, colors, closed=True)
    return part


def crown(part, at, high, r, color, seed=0, sides=5, bole=0.32, bark=srgb(104, 84, 62)):
    """Árbol de copa redonda para verlo de lejos: unos 26 triángulos."""
    rng = np.random.default_rng(abs(int(seed)))
    x, y, z = at
    part.add([(x + 0.05 * high * cos(t), y + 0.05 * high * sin(t), z - 0.3) for t in (0, 2.1, 4.2)] + [(x, y, z + high * 0.5)], [(0, 1, 3), (1, 2, 3), (2, 0, 3)], bark)
    t = np.arange(sides) / sides * 2 * pi + rng.uniform(0, 2)
    rings = []
    for share, h in ((0.82, bole + 0.10), (1.0, bole + 0.34), (0.55, 0.88)):
        k = r * share * rng.uniform(0.8, 1.16, sides)
        rings.append(np.c_[x + k * np.cos(t), y + k * np.sin(t), z + high * (h + rng.uniform(-0.04, 0.04, sides))])
    c = np.array(color) * rng.uniform(0.82, 1.15)
    n = sides
    v = [*rings[0], *rings[1], *rings[2], (x + rng.normal(0, 0.08 * r), y, z + high)]
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i) for i in range(n)] + [(2 * n + i, 2 * n + (i + 1) % n, 3 * n) for i in range(n)]
    part.add(v, faces, [tuple(c * 0.62)] * n + [tuple(c * rng.uniform(0.9, 1.06)) for _ in range(n)] + [tuple(c * rng.uniform(1.06, 1.22)) for _ in range(n)])
    return part


def spire(part, at, high, r, color, seed=0, sides=5):
    """Ciprés: un huso de 15 triángulos."""
    rng = np.random.default_rng(abs(int(seed)))
    x, y, z = at
    t = np.arange(sides) / sides * 2 * pi + rng.uniform(0, 2)
    c = np.array(color) * rng.uniform(0.8, 1.14)
    low = [(x + 0.72 * r * cos(a), y + 0.72 * r * sin(a), z + 0.05 * high) for a in t]
    mid = [(x + r * cos(a), y + r * sin(a), z + high * 0.36) for a in t]
    faces = [(i, (i + 1) % sides, sides + (i + 1) % sides, sides + i) for i in range(sides)] + [(sides + i, sides + (i + 1) % sides, 2 * sides) for i in range(sides)]
    part.add([*low, *mid, (x, y, z + high)], faces, [tuple(c * 0.72)] * sides + [tuple(c * rng.uniform(0.92, 1.12)) for _ in range(sides)])
    return part


def pane(part, at, size, turn, color):
    """Vano pintado en una pared: un cuadro que mira hacia `turn` (grados desde +x), con el pie en `at`."""
    c, s = cos(radians(turn)), sin(radians(turn))
    (x, y, z), (wide, high) = at, size
    q = [(x + s * wide / 2, y - c * wide / 2), (x - s * wide / 2, y + c * wide / 2)]
    part.add([(*q[0], z), (*q[1], z), (*q[1], z + high), (*q[0], z + high)], [(0, 1, 2, 3)], color)
    return part


def bearing_of(x, y):
    return degrees(atan2(x, y)) % 360




def sprigs(part, rng, middle, size, color, count, leaf, low=-0.55):
    """Manojos de hojas sueltos, de un triángulo, alrededor de una copa: le rompen el borde y las caras lisas."""
    c = np.array(color[:3])
    for k in range(count):
        up = low + (1.0 - low) * (k + rng.uniform(0.1, 0.9)) / count
        a = k * 2.39996 + rng.normal(0, 0.3)
        flat = sqrt(max(0.0, 1 - up * up))
        n = np.array([flat * cos(a), flat * sin(a), up])
        spot = np.asarray(middle, float) + np.asarray(size, float) * n * rng.uniform(0.86, 1.06)
        n = n + rng.normal(0, 0.55, 3)
        n /= np.linalg.norm(n)
        u = np.cross(n, [0.0, 0.0, 1.0] if abs(n[2]) < 0.9 else [1.0, 0.0, 0.0])
        u /= np.linalg.norm(u)
        w = np.cross(n, u)
        s, b = leaf * rng.uniform(0.7, 1.3), rng.uniform(0, 2 * pi)
        q = [spot + s * rng.uniform(0.7, 1.25) * (cos(b + g) * u + sin(b + g) * w) for g in (0, 2.09, 4.19)]
        part.add(q, [(0, 1, 2)], tuple(c * (0.80 + 0.30 * (up + 1) / 2) * rng.uniform(0.78, 1.28)))
    return part


def leafy(part, at, high, r, color, seed=0, sides=6, sprig=16, bole=0.30, bark=srgb(104, 84, 62), trunk=0.045, squash=1.0, lobes=1):
    """Árbol de copa redonda para verlo de cerca: bultos desiguales, oscuros por debajo, con manojos de hojas que asoman.

    Lleva 3 triángulos de tronco, `6 * sides` por bulto y `sprig` hojas.
    """
    rng = np.random.default_rng(abs(int(seed)))
    x, y, z = at
    part.add([(x + trunk * high * cos(t), y + trunk * high * sin(t), z - 0.3) for t in (0, 2.1, 4.2)] + [(x + rng.normal(0, 0.02 * high), y + rng.normal(0, 0.02 * high), z + high * (bole + 0.25))], [(0, 1, 3), (1, 2, 3), (2, 0, 3)], bark)
    tall = high * (1 - bole) / 2 * squash
    whole = np.array([x, y, z + high - tall])
    c = np.array(color[:3])
    for m in range(lobes):
        a0 = 2 * pi * m / lobes + rng.uniform(0, 1)
        out = 0.0 if lobes == 1 else 0.42 * r
        k = 1.0 if lobes == 1 else rng.uniform(0.60, 0.76)
        middle = whole + [out * cos(a0), out * sin(a0), rng.uniform(-0.16, 0.24) * tall * (lobes > 1)]
        t = np.arange(sides) / sides * 2 * pi + rng.uniform(0, 2)
        rings = []
        for share, up in ((0.62, -0.72), (1.0, -0.10), (0.72, 0.62)):
            d = r * k * share * rng.uniform(0.80, 1.18, sides)
            rings.append(np.c_[middle[0] + d * np.cos(t + 0.3 * up), middle[1] + d * np.sin(t + 0.3 * up), middle[2] + tall * k * (up + rng.uniform(-0.12, 0.12, sides))])
        n = sides
        v = [*rings[0], *rings[1], *rings[2], (middle[0] + rng.normal(0, 0.1 * r), middle[1] + rng.normal(0, 0.1 * r), middle[2] + tall * k)]
        faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i) for i in range(n)] + [(2 * n + i, 2 * n + (i + 1) % n, 3 * n) for i in range(n)]
        b = c * rng.uniform(0.88, 1.12)
        part.add(v, faces, [tuple(b * 0.52 * rng.uniform(0.85, 1.1)) for _ in range(n)] + [tuple(b * rng.uniform(0.76, 1.08)) for _ in range(n)] + [tuple(b * rng.uniform(0.98, 1.24)) for _ in range(n)])
        sprigs(part, rng, middle, (r * k, r * k, tall * k), b, sprig // lobes, r * k * 0.27)
    return part
