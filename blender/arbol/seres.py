"""Lo que se esculpe para `nordico`, además del árbol: la isla de Urd, el hielo de Mímir, las serpientes de Niflheim y los animales.

    .venv/bin/python -I blender/arbol/seres.py [isla] [hielo] [serpientes] [capas] [figuras] [sitios]      (después de `fresno.py`)

Las obras se guardan en metros de la maqueta. Las figuras, en su medida real, mirando hacia +X: `fauna.py` las lee y
`nordico.py` las agranda. Ninguna Edda dice de qué tamaño son.
"""

import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from campo import Box, Noise, blend, cone, normals, only, pieces, relax, skin  # noqa: E402
from comun.fields import smoothstep  # noqa: E402
from figuras import BELLY, CLOTH, DARK, FRUIT, FUR, HAIR, LID, SKIN, STONE, WOOD, Sculpt, elbow, vec  # noqa: E402
import fresno  # noqa: E402  (deja elegida la versión)
import plan as P  # noqa: E402
from vestir import apart, by_axis, flatten, layers, lighten, mixed, refine  # noqa: E402

OUT = fresno.OUT


def dressed(name, v, f, color, tile, side, seed=3):
    """Reparte una obra en trozos de imagen y la guarda."""
    n = normals(relax(v, f, 3, 0.6), f)
    plane, part = by_axis(v, f, n, side)
    plane = flatten(v, f, plane, part)
    uv, _ = layers(plane, part, tile, seed)
    _, light = layers(plane, apart(f, plane, part), 1.0)
    np.savez(OUT / f"n-{name}.npz", v=v, f=f, color=np.clip(color, 0, 1), tile=uv, light=light)
    print(name, len(v), "puntos", len(f), "triángulos", part.max() + 1, "trozos")


# --- La isla de Urd -------------------------------------------------------------------------------
def shore(x, y):
    """Cuánto se está por dentro del borde de la isla, de 0 (borde) a 1 (centro), y el rumbo."""
    ix, iy, _ = P.ISLAND
    u, v = (x - ix) / 252, (y - iy) / 212
    r, a = np.hypot(u, v), np.arctan2(v, u)
    edge = 1 + 0.10 * np.sin(2 * a + 0.7) + 0.07 * np.sin(3 * a + 2.1) + 0.05 * np.sin(5 * a) + 0.035 * np.sin(9 * a + 1)
    return 1 - r / edge


def lawn(x, y):
    """Altura del prado de la isla. En el centro está la fuente, en un hoyo de 13 metros."""
    ix, iy, iz = P.ISLAND
    q = np.stack(np.broadcast_arrays(x, y, 0 * np.asarray(x, float)), -1)
    z = iz + 5.5 * Noise(180)(q.reshape(-1, 3), 90, 2).reshape(q.shape[:-1])
    far = np.hypot(x - ix, y - iy)
    z = z * smoothstep(40, 92, far) + (iz + 1.5) * smoothstep(92, 40, far)
    return z - 15 * smoothstep(44, 33, far)


def island(wanted=17000):
    t0 = time.time()
    ix, iy, iz = P.ISLAND
    box = Box((ix - 310, iy - 270, iz - 330), (ix + 310, iy + 270, iz + 40), 5.0)
    X, Y, Z = np.meshgrid(box.x, box.y, box.z, indexing="ij", sparse=True)
    inner = shore(X, Y)
    p = np.stack(np.broadcast_arrays(X, Y, Z), -1).reshape(-1, 3)
    jag = Noise(181)(p * [1, 1, 0.55], 74, 3).reshape(box.shape)
    crag = 1 - np.abs(Noise(182)(p * [1, 1, 0.35], 40, 2).reshape(box.shape))
    depth = 26 + 225 * np.clip(inner, 0, 1) ** 0.72 * (0.95 + 0.55 * jag) + 26 * (crag - 0.6)
    top = lawn(X[..., 0], Y[..., 0])[..., None]
    side = -inner * 205 + 15 * jag - 9 * (crag - 0.7)  # la pared se mete y sale
    box.field = np.maximum.reduce(np.broadcast_arrays((Z - top) * 0.9, (top - depth - Z) * 0.62, side)).astype(np.float32)
    v, f = skin(box)
    group = np.bincount(whole := pieces(f, len(v)))
    v, f = only(v, f, group[whole[f[:, 0]]] > 1500)
    v = relax(v, f, 1, 0.4)
    v, f = lighten(v, f, wanted)
    n = normals(v, f)
    rise = v[:, 2] - lawn(v[:, 0], v[:, 1])
    c = np.tile([0.62, 0.62, 0.64], (len(v), 1))
    c = mixed(c, [0.40, 0.38, 0.38], smoothstep(-0.2, 0.6, Noise(183)(v, 60, 2)))
    c = mixed(c, [0.40, 0.29, 0.19], smoothstep(-34, -12, rise + 9 * Noise(184)(v, 30, 2)))  # tierra bajo la hierba
    c = mixed(c, [0.27, 0.40, 0.16], 0.7 * smoothstep(0.2, 0.7, n[:, 2]) * smoothstep(-120, -20, rise))
    m, up = v[f].mean(1), n[f].mean(1)[:, 2]
    grass = (m[:, 2] - lawn(m[:, 0], m[:, 1]) > -4.5 + 2.5 * Noise(188)(m, 17, 2)) & (up > 0.42)
    v1, f1, c1 = only(v, f, ~grass, c)
    dressed("isla", v1, f1, c1, P.TILES["rock"], 115)
    # El prado va aparte, con su imagen de hierba.
    v2, f2 = only(v, f, grass)
    far = np.hypot(v2[:, 0] - ix, v2[:, 1] - iy)
    q = np.tile([0.62, 0.80, 0.40], (len(v2), 1)) * (1 + 0.24 * Noise(185)(v2, 46, 2))[:, None]
    q = mixed(q, [0.98, 0.86, 0.52], 0.45 * smoothstep(0.2, 0.8, Noise(186)(v2, 70, 2)))
    q = mixed(q, [1.0, 1.0, 1.0], 0.9 * smoothstep(60, 47, far + 9 * Noise(187)(v2, 16)))  # barro blanco en la orilla
    dressed("prado", v2, f2, q, 34.0, 160)
    print(round(time.time() - t0, 1), "s")


# --- El hielo de Mímir ----------------------------------------------------------------------------
def pond():
    """A qué altura queda el agua del pozo: justo por encima del punto más alto del suelo que tapa."""
    a, r = np.meshgrid(np.linspace(0, 2 * np.pi, 60), np.linspace(0, 1, 12))
    return float(fresno.ground(P.WELL[0] + 84 * r * np.cos(a), P.WELL[1] + 68 * r * np.sin(a)).max()) + 0.9


def frost(x, y):
    """Altura del hielo sobre el suelo: bloques levantados alrededor del pozo, y una orilla que retiene el agua."""
    wx, wy = P.WELL
    u, v = (x - wx) / 1.22, y - wy
    r, a = np.hypot(u, v), np.arctan2(v, u)
    q = np.stack(np.broadcast_arrays(x, y, 0 * x), -1).reshape(-1, 3)
    shape = np.shape(np.broadcast_arrays(x, y)[0])
    big = Noise(190)(q, 74, 2).reshape(shape)
    ring = smoothstep(56, 92, r) * smoothstep(232 + 24 * np.sin(3 * a) + 16 * np.sin(7 * a + 1), 120, r)
    root = np.min([np.hypot(x - px, y - py) for px, py in ((-820, 268), (-880, 250), (-930, 232), (-980, 216))], axis=0)  # por donde entra la raíz
    ring = ring * smoothstep(34, 78, root)
    # Cada bloque tiene su altura y su inclinación, y entre uno y otro queda una grieta.
    rng = np.random.default_rng(191)
    seeds = np.c_[wx, wy, 0] + rng.uniform(-1, 1, (420, 3)) * [330, 280, 0]
    p = q + 5 * np.stack([Noise(197 + k)(q, 26, 2) for k in (0, 1, 2)], 1) * [1, 1, 0]
    far, i = cKDTree(seeds[:, :2]).query(p[:, :2], k=2)
    lean, own = rng.normal(0, 0.24, (420, 2)), rng.uniform(0.35, 1.25, 420)
    block = own[i[:, 0]] + ((p - seeds[i[:, 0]])[:, :2] * lean[i[:, 0]]).sum(1) / 14
    crack = smoothstep(0.4, 4.5, far[:, 1] - far[:, 0])
    tall = ring * (13 + 27 * np.clip(big + 0.4, 0, 1.2)) * np.clip(block * (0.35 + 0.65 * crack), 0.06, 1.7).reshape(shape)
    bank = pond() - fresno.ground(x, y) + np.interp(r, [50, 60, 68, 88, 112], [-4, 0, 2.4, 1.6, -9]) + 0.8 * Noise(193)(q, 19, 2).reshape(shape)
    return np.maximum(tall - 2.5, np.where((r > 50) & (r < 112), bank, -9))


def ice(wanted=11000):
    wx, wy = P.WELL
    t = np.arange(-300, 301, 2.6)
    X, Y = np.meshgrid(wx + 1.1 * t, wy + t, indexing="ij")
    lift = frost(X, Y)
    z = fresno.ground(X, Y) + lift
    n = len(t)
    i = np.arange(n * n).reshape(n, n)
    f = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)])
    v = np.stack([X, Y, z], -1).reshape(-1, 3)
    v[:, :2] += 0.9 * np.stack([Noise(192 + k)(v, 14, 2) for k in (0, 1)], 1)
    keep = (lift.ravel()[f] > -1.6).any(1) & (np.hypot(*v[f].mean(1)[:, :2].T) < P.RADIUS - 14)
    v, f, lift = only(v, f, keep, lift.ravel())
    v2, f = lighten(v, f, wanted)
    n = normals(v2, f)
    lift = v2[:, 2] - fresno.ground(v2[:, 0], v2[:, 1])
    steep = smoothstep(0.93, 0.55, n[:, 2])
    c = np.tile([0.80, 0.86, 0.90], (len(v2), 1))
    c = mixed(c, [0.42, 0.66, 0.80], 0.85 * steep)
    c = mixed(c, [0.24, 0.48, 0.66], 0.6 * steep * smoothstep(0.1, 0.7, Noise(196)(v2, 22, 2)))
    c = mixed(c, [0.55, 0.57, 0.55], 0.35 * smoothstep(3, -2, lift))
    dressed("hielo", v2, f, c, 10.0, 140)


# --- Las serpientes -------------------------------------------------------------------------------
def snake_tube(box, tint, path, radius, ink):
    """Mete una serpiente en la cuadrícula y apunta, para el color, cuánto se ha recorrido y si es lomo o panza."""
    part = np.full(box.shape, 9e3, np.float32)
    for a, b, ra, rb in zip(path, path[1:], radius, radius[1:]):
        room = max(ra, rb) + 24
        cut, (x, y, z) = box.cut(np.minimum(a, b) - room, np.maximum(a, b) + room)
        part[cut] = np.minimum(part[cut], cone(x, y, z, a, b, ra, rb).astype(np.float32))
    box.field = blend(box.field, part, 3.0)
    tint.append((ink, path, radius))


def coil(axis, wide, start, end, turns, phase, grow, off=0.0, many=90):
    """Vuelta alrededor de la raíz, de `start` a `end` (de 0 a 1 a lo largo de su eje). `grow` es el grueso del cuerpo en cada punto."""
    t = np.linspace(start, end, many)
    p, d = axis(t), axis(t, 1)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    a = np.cross(d, [0.2, 1.0, 0.1])
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    b = np.cross(d, a)
    w = phase + turns * 2 * np.pi * np.linspace(0, 1, many)
    r = np.interp(t, *wide) + grow * 0.82 + off
    return p + (a * np.cos(w)[:, None] + b * np.sin(w)[:, None]) * r[:, None]


def biter(wanted=5200):
    """La cabeza de Nídhögg, con la boca abierta alrededor de la raíz. Mira hacia +X y nace del cuello en el origen. En metros."""
    s = Sculpt((-62, -34, -34), (62, 34, 58), 1.15)
    s.ball((-6, 0, 0), (22, 15, 15), FUR, 6)
    s.ball((9, 0, 5), (22, 17, 14), FUR, 8)
    s.bone((14, 0, 9), (47, 0, 13), 12.5, 7.0, FUR, 7)  # hocico
    s.ball((49, 0, 16), (7, 7.5, 5), FUR, 4)
    s.bone((4, 0, -9), (44, 0, -20), 10.5, 4.6, FUR, 5)  # mandíbula
    s.bone((-4, 0, -4), (8, 0, -8), 12, 10, FUR, 6)
    s.bone((12, 0, -7.5), (38, 0, -15.5), 4.5, 1.6, FRUIT, 1.0)  # lengua
    s.bone((38, 0, -15.5), (50, 0, -11.5), 1.7, 0.6, FRUIT, 1.0)
    for w in (-1, 1):
        s.bone((26, w * 7.5, 20.5), (4, w * 13.5, 21.0), 4.2, 5.0, FUR, 3)  # ceja
        s.ball((16.5, w * 13.8, 14.2), (4.6, 3.4, 4.0), LID, 0.6)
        s.ball((17.3, w * 16.4, 14.4), (0.95, 1.4, 3.5), DARK, 0.2)
        s.ball((52.5, w * 4.4, 18.6), (2.0, 1.4, 1.3), DARK, 0.4)
        for a, b, ra, rb in (((-4, w * 11, 15), (-24, w * 19, 27), 5.4, 3.8), ((-24, w * 19, 27), (-42, w * 22, 41), 3.8, 2.2), ((-42, w * 22, 41), (-50, w * 19, 53), 2.2, 0.6)):
            s.bone(a, b, ra, rb, WOOD, 1.0)  # cuernos
        for a, b, r in (((-2, w * 14, -3), (-21, w * 23, -8), 3.0), ((-6, w * 13, 5), (-26, w * 24, 6), 2.8), ((2, w * 13, -11), (-13, w * 20, -20), 2.6)):
            s.bone(a, b, r, 0.6, FUR, 2.5)  # púas de la mejilla
        for k, x in enumerate((22, 27, 32, 37, 42, 47)):
            half = 11.6 - 0.135 * x
            long = (5.5, 4.0, 6.0, 4.5, 8.0, 5.0)[k]
            top = 9 - 8.6 + 0.12 * (x - 14)
            s.bone((x, w * half, top + 3.5), (x + 0.8, w * (half - 0.6), top - long), 1.9, 0.35, CLOTH, 0.4)
            q = x - 4
            half = 8.6 - 0.105 * q
            low = -9 - 0.275 * (q - 4)
            s.bone((q, w * half, low + 1.0), (q + 0.6, w * (half - 0.3), low + 6.5 + 0.6 * long), 1.6, 0.35, CLOTH, 0.4)
    for k, x in enumerate((-20, -10, 0, 10)):
        s.bone((x, 0, 13 + 1.2 * k), (x - 9, 0, 24 + 1.0 * k), 3.2, 0.6, FUR, 2.5)
    v, f, ink = s.finish(wanted)
    look = {FUR: (0.24, 0.33, 0.29), LID: (0.86, 0.44, 0.05), DARK: (0.012, 0.012, 0.012), CLOTH: (0.78, 0.74, 0.60), WOOD: (0.62, 0.56, 0.46), FRUIT: (0.95, 0.30, 0.28)}
    each = np.array([look[k] for k in ink])
    # Ojos y dientes guardan su color cara a cara, para que no se corra a las vecinas.
    solid = np.isin(ink, [LID, DARK, CLOTH])
    v2, f2 = v[f[solid].ravel()], np.arange(3 * solid.sum()).reshape(-1, 3)
    c2 = np.repeat(each[solid], 3, 0)
    keep = ~solid
    many = np.maximum(np.bincount(f[keep].ravel(), minlength=len(v)), 1)
    c1 = np.stack([np.bincount(f[keep].ravel(), np.repeat(each[keep][:, k], 3), len(v)) / many for k in range(3)], 1)
    c1 = mixed(c1, [0.95, 0.92, 0.70], 0.62 * smoothstep(-6, -18, v[:, 2]))
    v1, f1, c1 = only(v, f, keep, c1)
    return (v1, f1, c1), (v2, f2, c2)


TURNS, PHASE = 1.55, 3.6  # vueltas de Nídhögg y dónde empiezan


def aim(a, b):
    """El giro más corto que lleva la dirección `a` a la `b`, y lo que falta después para llegar a `b`."""
    far = np.linalg.norm(b) - np.linalg.norm(a)
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    w = np.cross(a, b)
    k = np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]])
    return np.eye(3) + k + k @ k / (1 + a @ b), b * far


def serpents(wanted=17000):
    """Nídhögg, enroscado en la punta de la raíz, que muerde, y seis serpientes más."""
    t0 = time.time()
    line = np.array([(-905, -1168, 62), (-985, -1275, -32), (-1006, -1302, -180), (-972, -1250, -330), (-905, -1170, -455), (-868, -1120, -560)], float)
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    axis = CubicSpline(run / run[-1], line)
    wide = (run / run[-1], [61, 59, 57, 52, 43, 14])
    box = Box((-1180, -1480, -690), (-760, -1010, -60), 4.2)
    tint = []
    # El cuerpo de Nídhögg: la cola arriba y la cabeza en la punta.
    grow = np.interp(np.linspace(0, 1, 110), [0, 0.12, 0.35, 0.62, 0.86, 1], [2.5, 9, 18, 21, 16, 13])
    body = coil(axis, wide, 0.30, 0.74, TURNS, PHASE, grow, many=110)
    tip = np.array([-902.0, -1283.0, -458.0])  # la raíz que muerde: una delgada, de las que cuelgan delante
    face = np.array([-0.90, 0.40, 0.10])
    face /= np.linalg.norm(face)
    out = body[-1] - axis(0.74)
    out /= np.linalg.norm(out)
    ahead = body[-1] - body[-2]
    ahead /= np.linalg.norm(ahead)
    base = tip - face * 35
    s = np.linspace(0, 1, 18)[1:, None]
    p1, p2 = body[-1] + ahead * 80 + out * 22, base - face * 92 + np.array([0, 0, 26.0])
    neck = (1 - s) ** 3 * body[-1] + 3 * (1 - s) ** 2 * s * p1 + 3 * (1 - s) * s**2 * p2 + s**3 * base
    path, size = np.r_[body, neck], np.r_[grow, np.interp(s[:, 0], [0, 0.6, 1], [13, 12, 14])]
    print("cuello: de", body[-1].round(), "a", base.round())
    snake_tube(box, tint, path, size, 0)
    # Los ejes de la cabeza, que se esculpe aparte y más fina.
    side = np.cross(face, [0, 0, 1.0])
    side /= np.linalg.norm(side)
    up = np.cross(side, face)
    X, Y, Z = np.meshgrid(box.x, box.y, box.z, indexing="ij", sparse=True)

    def horn(a, b, ra, rb, k=3.0):
        box.field = blend(box.field, cone(X, Y, Z, np.array(a), np.array(b), ra, rb).astype(np.float32), k)

    # La cresta del lomo.
    way = np.gradient(path, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    t = np.linspace(0.30, 0.74, len(body))
    back = np.r_[body - axis(t), np.tile(out, (len(neck), 1))]
    back -= way * (back * way).sum(1, keepdims=True)
    back /= np.linalg.norm(back, axis=1, keepdims=True)
    for i in range(8, len(path) - 5, 3):
        r = size[i]
        horn(path[i] + back[i] * r * 0.8, path[i] + back[i] * (r + 0.55 * r + 3) - way[i] * 0.5 * r, 0.30 * r + 1, 1.0, 2.0)
    # Las demás serpientes.
    rng, eyes = np.random.default_rng(23), []
    for k, (start, end, turns, phase, thick, off) in enumerate(((0.08, 0.36, -1.30, 0.4, 10.0, 2), (0.24, 0.50, -1.05, 4.4, 8.5, 3), (0.50, 0.78, -1.45, 1.2, 9.0, 5), (0.12, 0.30, 0.9, 3.2, 8.0, 2), (0.62, 0.86, 1.3, 5.2, 7.5, 5), (0.36, 0.62, 1.0, 0.9, 9.5, 14))):
        grow = np.interp(np.linspace(0, 1, 60), [0, 0.3, 0.75, 0.93, 1], [1.8, 0.8 * thick, thick, 0.62 * thick, 0.8 * thick])
        way_ = coil(axis, wide, start, end, turns, phase, grow, off=0, many=60)
        t = np.linspace(start, end, 60)
        away = way_ - axis(t)
        away /= np.linalg.norm(away, axis=1, keepdims=True)
        q = np.linspace(0, 1, 60)
        way_ = way_ + away * (off * np.sin(np.pi * np.clip(q, 0, 1) ** 1.5) + 52 * smoothstep(0.78, 1.0, q) ** 1.3)[:, None]  # a ratos se separan, y la cabeza mira hacia fuera
        way_ += rng.normal(0, 1, 3) * 6 * np.sin(q * 13 + k)[:, None]
        snake_tube(box, tint, way_, grow, 1 + k)
        d = way_[-1] - way_[-3]
        d /= np.linalg.norm(d)
        horn(way_[-1], way_[-1] + d * 2.3 * thick, 1.12 * thick, 0.55 * thick, 3.0)  # la cabeza
        eyes.append((way_[-1] + d * 1.1 * thick, d, thick))
    v, f = skin(box)
    v = relax(v, f, 1, 0.4)
    v, f = lighten(v, f, wanted)
    # Color: lomo oscuro con franjas, panza clara; cada una con su tono.
    best, c = np.full(len(v), 1e9), np.zeros((len(v), 3))
    tones = [((0.045, 0.060, 0.058), (0.115, 0.150, 0.120), (0.42, 0.40, 0.28)), ((0.18, 0.15, 0.06), (0.05, 0.04, 0.03), (0.45, 0.42, 0.28)), ((0.12, 0.13, 0.13), (0.03, 0.03, 0.04), (0.42, 0.42, 0.40)),
             ((0.16, 0.08, 0.05), (0.05, 0.03, 0.02), (0.46, 0.36, 0.26)), ((0.10, 0.13, 0.05), (0.03, 0.04, 0.02), (0.42, 0.42, 0.26)), ((0.17, 0.15, 0.12), (0.06, 0.05, 0.04), (0.46, 0.44, 0.36)), ((0.09, 0.11, 0.12), (0.25, 0.25, 0.22), (0.45, 0.45, 0.42))]
    for ink, path_, size_ in tint:
        fine = np.linspace(0, len(path_) - 1, 12 * len(path_))
        q = np.stack([np.interp(fine, np.arange(len(path_)), path_[:, k]) for k in range(3)], 1)
        r = np.interp(fine, np.arange(len(path_)), size_)
        far, i = cKDTree(q).query(v)
        near = far - r[i]
        d = np.gradient(q, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        t = np.clip(((q[i] - axis(0.0)) @ (axis(1.0) - axis(0.0))) / np.linalg.norm(axis(1.0) - axis(0.0)) ** 2, 0, 1)
        inward = axis(t) - q[i]
        inward /= np.maximum(np.linalg.norm(inward, axis=1, keepdims=True), 1e-6)
        belly = ((v - q[i]) * inward).sum(1) / np.maximum(far, 1e-6)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))][i]
        dark, band, pale = (np.array(k) for k in tones[ink])
        wave = np.sin(s / (0.62 * max(size_)) + 1.2 * np.sin(5 * np.arctan2((v - q[i]) @ [1, 0, 0], (v - q[i]) @ [0, 0, 1])))
        col = mixed(np.tile(dark, (len(v), 1)), band, smoothstep(0.1, 0.55, wave))
        col = mixed(col, pale * (0.85 + 0.15 * np.sign(np.sin(s / 2.6)))[:, None], smoothstep(0.25, 0.70, belly))
        mine = near < best
        best, c = np.where(mine, near, best), np.where(mine[:, None], col, c)
    c = np.clip(c * 2.6, 0, 1.6)  # la imagen de escamas es oscura
    for at, d, thick in eyes:
        w = np.cross(d, [0, 0, 1.0])
        w /= np.linalg.norm(w)
        for q in (-1, 1):
            c[np.linalg.norm(v - (at + w * q * 0.72 * thick + np.array([0, 0, 0.55 * thick])), axis=1) < 0.42 * thick] = [2.4, 1.9, 0.4]
    dressed("serpientes", v, f, c, P.TILES["escamas"], 130)
    # La cabeza se alza sobre el cuello hasta que la punta de la raíz le entra seis metros en la boca.
    root = np.load(OUT / "n-niflheim.npz")["v"]
    root = root[(np.hypot(*(root[:, :2] - tip[:2]).T) < 45) & (root[:, 2] < tip[2] + 128)]
    turn, push = aim(face * 40 - up * 4.5, root[root[:, 2].argsort()[:4]].mean(0) + [-1.8, 1.4, 5.6] - base)
    for name, (v, f, c) in zip(("cabeza", "dientes"), biter()):
        # `side` queda a la izquierda, así que la cabeza sale en espejo: se da la vuelta a las caras para que miren hacia fuera.
        dressed(name, base + push + v @ np.stack([face, side, up]) @ turn.T, f[:, ::-1], c, P.TILES["escamas"] * 0.62, 60)
    print(round(time.time() - t0, 1), "s; largo de Nídhögg", round(float(np.linalg.norm(np.diff(path, axis=0), axis=1).sum())))


# --- Figuras --------------------------------------------------------------------------------------
def ratatosk(wanted=4200):
    """Ardilla roja agarrada al tronco, que queda hacia +X: cabeza arriba, orejas con pincel y cola larga. Mide 1,9 con la cola."""
    s = Sculpt((-0.52, -0.46, -0.92), (0.24, 0.50, 1.36), 0.0145)
    s.ball((-0.02, 0, 0.30), (0.135, 0.150, 0.200), FUR, 0.05)
    s.ball((-0.03, 0, 0.54), (0.112, 0.122, 0.210), FUR, 0.06)
    s.ball((-0.02, 0, 0.78), (0.112, 0.120, 0.170), FUR, 0.06)
    s.bone((-0.03, 0.0, 0.88), (-0.055, 0.015, 1.02), 0.090, 0.075, FUR, 0.05)
    front = vec(-0.32, 0.50, 0.80)
    front /= np.linalg.norm(front)
    side = np.cross(front, vec(-1, 0, 0.2))
    side /= np.linalg.norm(side)
    crown = np.cross(side, front)
    skull = vec(-0.060, 0.030, 1.085)
    s.ball(skull, (0.100, 0.080, 0.082), FUR, 0.03, (front, side, crown))
    s.bone(skull + front * 0.05, skull + front * 0.150 - crown * 0.022, 0.058, 0.030, FUR, 0.03)
    s.ball(skull + front * 0.182 - crown * 0.020, 0.016, DARK, 0.004)
    for y in (-1, 1):
        ear = skull + side * y * 0.055 - front * 0.035 + crown * 0.062
        s.bone(ear, ear + crown * 0.075 - front * 0.020 + side * y * 0.018, 0.030, 0.018, FUR, 0.012)
        s.bone(ear + crown * 0.075 - front * 0.020 + side * y * 0.018, ear + crown * 0.150 - front * 0.045 + side * y * 0.034, 0.017, 0.004, HAIR, 0.006)
        s.ball(skull + side * y * 0.064 + front * 0.045 + crown * 0.022, (0.021, 0.021, 0.021), DARK, 0.003)
        s.bone((-0.01, y * 0.085, 0.80), (-0.045, y * 0.225, 0.90), 0.062, 0.042, FUR, 0.03)
        s.bone((-0.045, y * 0.225, 0.90), (0.105, y * 0.235, 1.06), 0.038, 0.027, FUR, 0.02)
        s.ball((-0.035, y * 0.150, 0.34), (0.110, 0.090, 0.140), FUR, 0.04)
        s.bone((-0.035, y * 0.170, 0.34), (-0.055, y * 0.310, 0.47), 0.070, 0.045, FUR, 0.03)
        s.bone((-0.055, y * 0.310, 0.47), (0.080, y * 0.300, 0.26), 0.042, 0.028, FUR, 0.02)
        for k in range(4):  # dedos
            a = (k - 1.5) * 0.38
            for at, long, way in (((0.110, y * 0.238, 1.075), 0.075, 1.0), ((0.088, y * 0.300, 0.250), 0.090, 0.55)):
                at = vec(*at)
                s.bone(at, at + vec(0.022, y * np.sin(a) * long, np.cos(a) * long * way), 0.013, 0.007, FUR, 0.006)
    tail = CubicSpline(np.linspace(0, 1, 7), [(-0.03, 0, 0.14), (-0.13, 0.01, 0.02), (-0.23, 0.05, -0.16), (-0.24, 0.13, -0.38), (-0.16, 0.22, -0.56), (-0.13, 0.30, -0.70), (-0.19, 0.36, -0.82)])(np.linspace(0, 1, 26))
    wide = np.interp(np.linspace(0, 1, 26), [0, 0.12, 0.35, 0.65, 0.88, 1], [0.050, 0.098, 0.150, 0.158, 0.112, 0.022])
    for a, b, ra, rb in zip(tail, tail[1:], wide, wide[1:]):
        s.bone(a, b, ra, rb, FUR, 0.03)
    p = np.argwhere(np.abs(s.box.field) < 0.06)
    at = s.box.low + p * s.box.step
    s.box.field[tuple(p.T)] += (0.012 * Noise(200)(at * [1, 1, 0.4], 0.045, 2) * np.where(at[:, 2] < 0.12, 1.7, 0.8)).astype(np.float32)  # pelo

    def paint(m, ink):
        ink = np.where((ink == FUR) & (m[:, 0] > 0.035) & (m[:, 2] > 0.2) & (np.abs(m[:, 1]) < 0.085), BELLY, ink)
        stripe = (ink == FUR) & (m[:, 0] < -0.085) & (np.abs(m[:, 1]) < 0.034) & (m[:, 2] > 0.1) & (m[:, 2] < 0.95)
        return np.where(stripe, HAIR, ink)

    return s.finish(wanted, paint)


def stag(wanted=4200):
    """Ciervo con el cuello echado hacia atrás, como los del poema, y el hocico en alto para morder las ramas. Mide 2,6 hasta las puntas."""
    s = Sculpt((-0.88, -0.62, -0.04), (1.02, 0.62, 2.78), 0.0185)
    s.ball((0.0, 0, 1.06), (0.50, 0.195, 0.235), FUR, 0.08)
    s.ball((0.36, 0, 1.09), (0.27, 0.200, 0.290), FUR, 0.09)
    s.ball((-0.42, 0, 1.10), (0.27, 0.200, 0.245), FUR, 0.09)
    s.bone((-0.66, 0, 1.20), (-0.73, 0, 1.04), 0.045, 0.030, BELLY, 0.03)
    for y, step in ((1, 0.10), (-1, -0.07)):
        s.ball((0.38, y * 0.115, 0.96), (0.120, 0.085, 0.200), FUR, 0.05)
        s.bone((0.38, y * 0.115, 0.88), (0.42 + step, y * 0.112, 0.50), 0.072, 0.040, FUR, 0.03)
        s.bone((0.42 + step, y * 0.112, 0.50), (0.41 + step, y * 0.110, 0.10), 0.036, 0.027, FUR, 0.02)
        s.bone((0.41 + step, y * 0.110, 0.10), (0.45 + step, y * 0.110, 0.02), 0.034, 0.036, DARK, 0.01)
        s.ball((-0.44, y * 0.120, 0.96), (0.170, 0.095, 0.220), FUR, 0.05)
        s.bone((-0.42, y * 0.125, 0.86), (-0.60 - step, y * 0.118, 0.52), 0.088, 0.042, FUR, 0.04)
        s.bone((-0.60 - step, y * 0.118, 0.52), (-0.55 - step, y * 0.115, 0.10), 0.040, 0.028, FUR, 0.02)
        s.bone((-0.55 - step, y * 0.115, 0.10), (-0.50 - step, y * 0.115, 0.02), 0.034, 0.036, DARK, 0.01)
    neck = CubicSpline([0, 0.5, 1], [(0.48, 0, 1.16), (0.68, 0, 1.52), (0.52, 0, 1.84)])(np.linspace(0, 1, 9))
    for a, b, ra, rb in zip(neck, neck[1:], np.linspace(0.185, 0.095, 9), np.linspace(0.173, 0.090, 9)):
        s.bone(a, b, ra, rb, HAIR, 0.05)  # la melena, más oscura
    skull = vec(0.52, 0, 1.90)
    face = vec(0.60, 0, 0.62)
    face /= np.linalg.norm(face)
    s.ball(skull + face * 0.05, (0.125, 0.082, 0.090), FUR, 0.04, (face, vec(0, 1, 0), np.cross(face, vec(0, 1, 0))))
    s.bone(skull + face * 0.12, skull + face * 0.330, 0.062, 0.040, FUR, 0.04)
    s.ball(skull + face * 0.365, 0.031, DARK, 0.01)
    for y in (-1, 1):
        s.ball(skull + face * 0.085 + [-0.030, y * 0.070, 0.040], 0.019, DARK, 0.004)
        s.bone(skull + [-0.05, y * 0.075, 0.0], skull + [-0.16, y * 0.200, 0.0], 0.034, 0.012, FUR, 0.01)
        beam = CubicSpline(np.linspace(0, 1, 5), [skull + [-0.055, y * 0.045, 0.060], (0.24, y * 0.21, 2.02), (0.02, y * 0.39, 2.20), (-0.04, y * 0.47, 2.44), (0.05, y * 0.46, 2.66)])(np.linspace(0, 1, 15))
        for a, b, ra, rb in zip(beam, beam[1:], np.linspace(0.034, 0.013, 15), np.linspace(0.033, 0.010, 15)):
            s.bone(a, b, ra, rb, WOOD, 0.006)
        for at, tip in ((1, (0.50, 0.17, 2.20)), (4, (0.34, 0.31, 2.34)), (7, (0.17, 0.44, 2.46)), (11, (-0.18, 0.46, 2.62)), (12, (0.16, 0.56, 2.62))):
            s.bone(beam[at], (tip[0], y * tip[1], tip[2]), 0.024, 0.008, WOOD, 0.010)

    def paint(m, ink):
        return np.where((ink == FUR) & (m[:, 2] < 0.94) & (m[:, 2] > 0.78) & (np.abs(m[:, 1]) < 0.10), BELLY, ink)

    return s.finish(wanted, paint)


def swan(wanted=1900):
    """Cisne que flota, con la línea de agua en el cero. Mide 1,1 de largo."""
    s = Sculpt((-0.68, -0.30, -0.12), (0.70, 0.30, 1.04), 0.0125)
    s.ball((0.0, 0, 0.10), (0.42, 0.205, 0.175), CLOTH, 0.05)
    s.ball((0.24, 0, 0.13), (0.20, 0.165, 0.165), CLOTH, 0.06)
    s.bone((-0.36, 0, 0.17), (-0.58, 0, 0.27), 0.085, 0.025, CLOTH, 0.06)
    for y in (-1, 1):
        s.ball((-0.06, y * 0.135, 0.225), (0.35, 0.080, 0.130), CLOTH, 0.02, (vec(0.98, 0, -0.18), vec(0, 1, 0), vec(0.18, 0, 0.98)))
        s.bone((-0.20, y * 0.120, 0.27), (-0.52, y * 0.055, 0.33), 0.062, 0.018, CLOTH, 0.02)
    neck = CubicSpline(np.linspace(0, 1, 5), [(0.32, 0, 0.17), (0.45, 0, 0.36), (0.38, 0, 0.58), (0.37, 0, 0.78), (0.46, 0, 0.90)])(np.linspace(0, 1, 14))
    for a, b, ra, rb in zip(neck, neck[1:], np.linspace(0.105, 0.046, 14), np.linspace(0.098, 0.045, 14)):
        s.bone(a, b, ra, rb, CLOTH, 0.03)
    s.ball((0.475, 0, 0.905), (0.070, 0.050, 0.052), CLOTH, 0.02)
    s.bone((0.535, 0, 0.885), (0.640, 0, 0.845), 0.028, 0.014, FRUIT, 0.004)
    s.ball((0.540, 0, 0.912), (0.022, 0.018, 0.018), DARK, 0.004)
    for y in (-1, 1):
        s.ball((0.505, y * 0.040, 0.912), 0.011, DARK, 0.002)
    return s.finish(wanted)


def eagle(wanted=4600):
    """Águila posada, sin las alas, que se añaden aparte. Mide 1 de alto. Entre sus ojos se posa el halcón."""
    s = Sculpt((-0.46, -0.28, -0.12), (0.34, 0.28, 1.24), 0.0105)
    lean = (vec(0.94, 0, -0.34), vec(0, 1, 0), vec(0.34, 0, 0.94))
    s.ball((-0.02, 0, 0.43), (0.160, 0.165, 0.290), FUR, 0.05, lean)
    s.ball((0.055, 0, 0.56), (0.140, 0.150, 0.190), FUR, 0.06, lean)
    s.bone((0.075, 0, 0.68), (0.120, 0, 0.83), 0.105, 0.068, BELLY, 0.06)
    s.ball((0.140, 0, 0.870), (0.080, 0.062, 0.062), BELLY, 0.03)
    s.bone((0.200, 0, 0.872), (0.258, 0, 0.862), 0.034, 0.024, FRUIT, 0.006)
    s.bone((0.258, 0, 0.862), (0.276, 0, 0.812), 0.023, 0.006, FRUIT, 0.006)
    s.ball((-0.24, 0, 0.115), (0.185, 0.105, 0.030), FUR, 0.03, (vec(0.72, 0, 0.69), vec(0, 1, 0), vec(-0.69, 0, 0.72)))
    s.ball((-0.345, 0, 0.015), (0.080, 0.125, 0.022), CLOTH, 0.02, (vec(0.72, 0, 0.69), vec(0, 1, 0), vec(-0.69, 0, 0.72)))
    for y in (-1, 1):
        s.ball((0.182, y * 0.050, 0.884), 0.0135, LID, 0.002)
        s.ball((0.191, y * 0.057, 0.884), 0.0085, DARK, 0.001)
        s.bone((0.150, y * 0.052, 0.905), (0.208, y * 0.046, 0.896), 0.014, 0.010, BELLY, 0.008)
        s.ball((0.030, y * 0.100, 0.225), (0.080, 0.065, 0.125), FUR, 0.03)
        s.bone((0.045, y * 0.100, 0.120), (0.055, y * 0.100, -0.010), 0.032, 0.026, FRUIT, 0.012)
        for a in (-0.5, 0.0, 0.5):
            s.bone((0.055, y * 0.100, -0.015), (0.055 + 0.120 * np.cos(a), y * 0.100 + 0.120 * np.sin(a), -0.045), 0.024, 0.012, FRUIT, 0.012)
        s.bone((0.050, y * 0.100, -0.015), (-0.030, y * 0.100, -0.045), 0.022, 0.012, FRUIT, 0.012)
    # El halcón.
    s.ball((0.150, 0, 0.990), (0.036, 0.034, 0.062), STONE, 0.012, lean)
    s.ball((0.166, 0, 0.998), (0.026, 0.027, 0.046), CLOTH, 0.006, lean)
    s.ball((0.170, 0, 1.062), (0.029, 0.025, 0.026), STONE, 0.012)
    s.bone((0.194, 0, 1.060), (0.206, 0, 1.050), 0.009, 0.004, DARK, 0.002)
    s.bone((0.128, 0, 0.960), (0.078, 0, 0.912), 0.022, 0.010, STONE, 0.010)
    for y in (-1, 1):
        s.bone((0.142, y * 0.026, 1.020), (0.095, y * 0.016, 0.925), 0.019, 0.008, STONE, 0.006)
    p = np.argwhere(np.abs(s.box.field) < 0.045)
    at = s.box.low + p * s.box.step
    small = at[:, 2] > 0.95
    s.box.field[tuple(p.T)] += (0.0075 * Noise(201)(at * [1, 1, 0.45], 0.040, 2) * ~small).astype(np.float32)  # plumas
    return s.finish(wanted)


def norn(pose, wanted=3400):
    """Mujer adulta con vestido largo, manto y pañuelo. Riega con un cubo, lleva barro blanco o talla una tablilla, como en los poemas."""
    lean = {"cubo": 0.16, "barro": 0.10, "talla": 0.03}[pose]
    s = Sculpt((-0.42, -0.44, -0.02), (0.86, 0.44, 1.84), 0.0125)
    at = lambda x, y, z: vec(x + lean * (z - 0.95) * (z > 0.95), y, z)  # noqa: E731
    s.bone((0.0, 0, 0.05), (0.0, 0, 0.62), 0.260, 0.185, CLOTH, 0.02)
    s.bone((0.0, 0, 0.60), at(0.0, 0, 1.06), 0.190, 0.122, CLOTH, 0.05)
    s.ball(at(0.0, 0, 1.27), (0.112, 0.150, 0.170), CLOTH, 0.05)
    s.ball(at(0.050, 0, 1.30), (0.080, 0.125, 0.085), CLOTH, 0.04)
    s.bone(at(-0.005, -0.150, 1.400), at(-0.005, 0.150, 1.400), 0.060, 0.060, CLOTH, 0.04)
    s.bone(at(0, 0, 1.42), at(0.018, 0, 1.54), 0.052, 0.046, SKIN, 0.02)
    # El manto: cae por la espalda hasta las corvas.
    s.bone(at(-0.080, 0, 1.40), (-0.150, 0, 0.42), 0.135, 0.215, STONE, 0.015)
    s.bone(at(-0.030, -0.155, 1.405), at(-0.030, 0.155, 1.405), 0.074, 0.074, STONE, 0.02)
    skull = at(0.030, 0, 1.635)
    s.ball(skull, (0.092, 0.074, 0.104), SKIN, 0.02)
    s.bone(skull + [0.082, 0, 0.012], skull + [0.104, 0, -0.022], 0.010, 0.014, SKIN, 0.012)
    s.ball(skull + [0.030, 0, -0.060], (0.056, 0.054, 0.048), SKIN, 0.03)
    for y in (-1, 1):
        s.ball(skull + [0.078, y * 0.031, 0.010], (0.012, 0.015, 0.008), DARK, 0.001)
    s.wig(skull + [-0.012, 0, 0.018], (0.112, 0.094, 0.112), (vec(1, 0, 0), vec(0, 1, 0), vec(0, 0, 1)), brow=(0.045, 0.040), nape=-0.150)
    s.bone(skull + [-0.085, 0, -0.030], at(-0.165, 0, 1.20), 0.052, 0.040, HAIR, 0.02)  # trenza
    s.bone(at(-0.165, 0, 1.20), at(-0.225, 0, 0.94), 0.038, 0.020, HAIR, 0.01)
    hands = {"cubo": [(0.46, 0.13, 1.10), (0.44, -0.13, 1.06)], "barro": [(0.42, 0.10, 1.14), (0.42, -0.10, 1.14)], "talla": [(0.32, 0.12, 1.16), (0.35, -0.06, 1.24)]}[pose]
    for y, hand in zip((1, -1), hands):
        shoulder, hand = at(0.0, y * 0.175, 1.395), vec(*hand)
        bend = elbow(shoulder, hand, 0.290, 0.255, vec(-0.5, y * 0.7, -0.8))
        s.bone(shoulder, bend, 0.062, 0.056, CLOTH, 0.03)
        s.bone(bend, hand * 0.85 + bend * 0.15, 0.056, 0.050, CLOTH, 0.02)  # manga ancha
        s.bone(hand * 0.80 + bend * 0.20, hand, 0.030, 0.034, SKIN, 0.01)
    if pose == "cubo":
        tilt = vec(0.88, 0, 0.47)
        base = vec(0.42, 0, 1.03)
        s.bone(base, base + tilt * 0.24, 0.105, 0.125, WOOD, 0.004)
        s.bone(base + tilt * 0.205, base + tilt * 0.262, 0.112, 0.112, LID, 0.002)
        for a, b in (((0.70, 0, 1.12), (0.755, 0, 0.88)), ((0.755, 0, 0.88), (0.775, 0, 0.45)), ((0.775, 0, 0.45), (0.780, 0, 0.02))):
            s.bone(a, b, 0.040, 0.046, LID, 0.02)
    elif pose == "barro":
        s.ball((0.45, 0, 1.19), (0.130, 0.150, 0.070), LID, 0.004)
        s.ball((0.47, 0.03, 1.25), (0.070, 0.080, 0.050), LID, 0.03)
    else:
        s.ball((0.36, 0.05, 1.20), (0.018, 0.120, 0.190), WOOD, 0.002, (vec(0.88, 0, -0.47), vec(0, 1, 0), vec(0.47, 0, 0.88)))
    p = np.argwhere(np.abs(s.box.field) < 0.05)
    q = s.box.low + p * s.box.step
    a = np.arctan2(q[:, 1], q[:, 0])
    fold = np.sin(13 * a + 2 * np.sin(2 * a)) * smoothstep(1.10, 0.25, q[:, 2]) * (np.hypot(q[:, 0], q[:, 1]) < 0.40)
    s.box.field[tuple(p.T)] += (0.013 * fold).astype(np.float32)  # pliegues
    return s.finish(wanted)


def chair(k, wanted=330):
    """Asiento de piedra sin labrar del todo, con respaldo. Mide 1 de ancho y mira hacia +X."""
    s = Sculpt((-0.62, -0.72, -0.30), (0.58, 0.72, 1.62), 0.032)
    rng = np.random.default_rng(60 + k)

    def slab(at, half, lean=0.0, soft=0.07):
        """Bloque de cantos gastados, inclinado `lean` hacia atrás."""
        x, y, z = s.X - at[0], s.Y - at[1], s.Z - at[2]
        x, z = x * np.cos(lean) + z * np.sin(lean), z * np.cos(lean) - x * np.sin(lean)
        q = [np.abs(a) - h + soft for a, h in zip((x, y, z), half)]
        s._join(np.sqrt(sum(np.maximum(a, 0) ** 2 for a in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - soft, STONE, 0.03)

    slab((0.02, 0, 0.12), (0.36, 0.46, 0.34))
    slab((-0.33, 0, 0.62 + 0.05 * k), (0.12, 0.49, 0.78 + 0.05 * k), 0.13)
    for y in (-1, 1):
        slab((0.0, y * 0.42, 0.44), (0.33, 0.10, 0.28), 0.0, 0.05)
    p = np.argwhere(np.abs(s.box.field) < 0.16)
    at = s.box.low + p * s.box.step
    s.box.field[tuple(p.T)] += (0.045 * Noise(220 + k)(at, 0.42, 2) + 0.022 * Noise(230 + k)(at, 0.13, 2)).astype(np.float32)

    def paint(m, ink):
        mossy = Noise(240 + k)(m, 0.30, 2) + 0.4 * (m[:, 2] < 0.12) + rng.uniform(-0.35, 0.35, len(m)) > 0.52
        return np.where(mossy, FUR, ink)

    return s.finish(wanted, paint)


def figures():
    out = {}
    for name, made in (*((f"asiento-{k}", chair(k)) for k in range(3)), ("ratatosk", ratatosk()), ("ciervo", stag()), ("cisne", swan()), ("aguila", eagle()), *((f"norna-{q}", norn(q)) for q in ("cubo", "barro", "talla"))):
        v, f, ink = made
        a, b, c = (v[f[:, k]] for k in range(3))
        print(name, len(v), "puntos", len(f), "triángulos, alto", round(float(np.ptp(v[:, 2])), 2), "volumen", round(float((a * np.cross(b, c)).sum() / 6), 4))
        out.update({f"{name}_v": v.astype(np.float32), f"{name}_f": f.astype(np.int32), f"{name}_ink": ink.astype(np.uint8)})
    np.savez(OUT / "n-seres.npz", **out)


def trim(v, f, k, level=0.5):
    """Corta una malla por la línea donde `k` vale `level` y se queda con lo de encima: así el borde sale liso y no en sierra."""
    up = k > level
    many = up[f].sum(1)
    whole = f[many == 3]
    cuts, faces, extra, n = {}, [], [], len(v)

    def on(a, b):
        key = (min(a, b), max(a, b))
        if key not in cuts:
            t = (level - k[a]) / (k[b] - k[a])
            cuts[key] = n + len(extra)
            extra.append(np.r_[v[a] + t * (v[b] - v[a]), level])
        return cuts[key]

    for tri in f[many == 1]:
        i = int(np.nonzero(up[tri])[0][0])
        a, b, c = (int(q) for q in np.roll(tri, -i))
        faces.append((a, on(a, b), on(a, c)))
    for tri in f[many == 2]:
        i = int(np.nonzero(~up[tri])[0][0])
        a, b, c = (int(q) for q in np.roll(tri, -i))
        p, q = on(a, b), on(a, c)
        faces += [(p, b, c), (p, c, q)]
    extra = np.array(extra).reshape(-1, 4)
    v, k = np.r_[v, extra[:, :3]], np.r_[k, extra[:, 3]]
    return only(v, np.r_[whole, np.array(faces, dtype=f.dtype).reshape(-1, 3)], np.ones(len(whole) + len(faces), bool), k)


def drifts():
    """La nieve del suelo alrededor del hielo, a manchas. Es una capa aparte: al separar lo supuesto queda la hierba."""
    wx, wy = P.WELL
    X, Y = np.meshgrid(wx + np.arange(-440, 441, 7.4), wy + np.arange(-370, 371, 7.4), indexing="ij")
    n, m = X.shape
    i = np.arange(n * m).reshape(n, m)
    f = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)])
    v = np.stack([X, Y, 0 * X], -1).reshape(-1, 3)
    v[:, :2] += 2.4 * np.stack([Noise(216 + k)(v, 11, 2) for k in (0, 1)], 1)
    far = np.hypot((v[:, 0] - wx) / 1.2, v[:, 1] - wy)
    k = 0.5 + (236 - far) / 210 + 0.50 * Noise(218)(v, 62, 2) + 0.42 * Noise(219)(v, 23, 2)  # manchas sueltas cada vez más lejos
    k = np.where(np.hypot(v[:, 0], v[:, 1]) > P.RADIUS - 16, 0, k)
    under = np.hypot((v[:, 0] - wx) / 1.22, v[:, 1] - wy) < 46
    f = f[~under[f].any(1)]
    v, f, k = trim(v, f, k)
    size = np.bincount(part := pieces(f, len(v)))
    v, f, k = only(v, f, size[part[f[:, 0]]] > 5, k)
    v[:, 2] = fresno.ground(v[:, 0], v[:, 1]) + 0.7 + 1.6 * smoothstep(0.5, 0.9, k) + 0.5 * smoothstep(0.6, 1.0, k) * Noise(221)(v, 34, 2)
    c = mixed(np.tile([0.82, 0.87, 0.91], (len(v), 1)), [0.62, 0.74, 0.84], 0.7 * smoothstep(0.0, 0.8, Noise(222)(v, 52, 2)))
    c = mixed(c, [0.58, 0.60, 0.50], 0.60 * smoothstep(0.68, 0.5, k))
    dressed("nevada", v, f, c, 10.0, 300)


def snow():
    """La nieve sobre la raíz de Mímir: gruesa en el centro y a ras en el borde."""
    d = np.load(OUT / "n-mimir.npz")
    v, f = d["v"], d["f"]

    def rime(v, n):
        far = smoothstep(-690, -900, v[:, 0])
        return 0.5 + 0.80 * (n[:, 2] - 0.60) + 0.55 * Noise(211)(v, 34, 2) - 0.55 * (1 - far)

    for _ in range(2):
        k = rime(v, normals(v, f))[f]
        v, f = refine(v, f, (k.max(1) > 0.30) & (k.min(1) < 0.75))
    n = normals(relax(v, f, 1, 0.5), f)
    v, f, k = trim(v, f, rime(v, n))
    n = normals(relax(v, f, 1, 0.5), f)
    size = np.bincount(part := pieces(f, len(v)))
    v, f, n, k = only(v, f, size[part[f[:, 0]]] > 24, n, k)
    v = v + n * (0.7 + 3.4 * smoothstep(0.5, 0.86, k))[:, None]
    dressed("nieve", v, f, np.array([0.84, 0.89, 0.93]) * np.clip(1 + 0.10 * Noise(210)(v, 26, 2), 0.7, 1.1)[:, None], 10.0, 150)


def underside(step=46.0):
    """La cara de abajo del disco: roca rota, como la de la isla."""
    x = np.arange(-P.HALF, P.HALF + 1, step)
    X, Y = np.meshgrid(x, x, indexing="ij")
    n = len(x)
    i = np.arange(n * n).reshape(n, n)
    f = np.concatenate([np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3)])
    v = np.stack([X, Y, 0 * X], -1).reshape(-1, 3)
    r = np.hypot(v[:, 0], v[:, 1])
    near = np.abs(r - P.RADIUS) < 0.72 * step  # los puntos del borde, justo en el círculo
    v[near, :2] *= (P.RADIUS / r[near])[:, None]
    r = np.hypot(v[:, 0], v[:, 1])
    v, f, r = only(v, f, (r[f] <= P.RADIUS + 0.01).all(1), r)
    deep = smoothstep(P.RADIUS, 900, r)
    v[:, 2] = P.FLOOR - deep * (46 + 70 * np.clip(Noise(213)(v, 420, 3) + 0.25, 0, 1.4)) - 16 * np.abs(Noise(214)(v, 120, 2)) * (r < P.RADIUS - 5)
    c = mixed(np.tile([0.36, 0.36, 0.38], (len(v), 1)), [0.20, 0.19, 0.19], smoothstep(-0.3, 0.6, Noise(215)(v, 260, 2)))
    dressed("fondo", v, f, c, P.TILES["rock"], 900)


def sites():
    """Dónde se posa cada animal: ramas altas con sitio libre encima, vistas desde el sur."""
    d, c = np.load(OUT / "n-hojas.npz"), np.load(OUT / "n-copa-campo.npz")
    box = Box(c["low"], c["low"] + 1, float(c["step"]))
    field = c["field"].astype(np.float32)
    free = lambda p: box.at(fresno.model(p), field) / fresno.S  # noqa: E731  metros de aire alrededor de un punto
    at, way = d["at"], d["way"]
    flat = np.nonzero(way[:, 2] > 0.80)[0]
    bearing = np.degrees(np.arctan2(at[:, 0], at[:, 1] - P.ASH["at"][1])) % 360
    high = np.array([[0, 0, h] for h in (26, 52, 80, 108)])
    room = np.array([free(at[i] + high) for i in flat])
    good = (room > [12, 28, 40, 45]).all(1)
    out = {}
    tops = flat[good & (np.hypot(at[flat][:, 0] - 60, at[flat][:, 1] - 150) < 420)]
    best = tops[at[tops][:, 2].argmax()]
    out["aguila"] = {"at": (at[best] + [0, 0, 5]).round(1).tolist(), "face": 188}
    stags = []
    front = flat[good & (np.abs(bearing[flat] - 190) < 78) & (at[flat][:, 2] < 2280)]
    for i in front[np.argsort(-room[good & (np.abs(bearing[flat] - 190) < 78) & (at[flat][:, 2] < 2280)].min(1) - 0.06 * np.hypot(at[front][:, 0], at[front][:, 1] - 350))]:
        if len(stags) < 4 and all(np.linalg.norm(at[i] - q) > 430 for q in stags) and np.linalg.norm(at[i] - at[best]) > 420:
            stags.append(at[i])
    stags.sort(key=lambda q: q[0])
    out["ciervos"] = [{"at": (q - [0, 0, 3]).round(1).tolist(), "face": (118, 246, 112, 252)[k]} for k, q in enumerate(stags)]
    trunk, b = fresno.Trunk(), 226.0
    spans = []
    for z in np.arange(430, 700, 20.0):  # sobre el pie: por donde corre
        q = z * fresno.S
        turn = np.mod(np.radians(b) - trunk.twist(q), 2 * np.pi)
        near = np.abs(np.mod(trunk.turn - turn + np.pi, 2 * np.pi) - np.pi) < 0.09
        a = np.radians(b)
        spans.append((np.array([np.sin(a), np.cos(a)]) @ trunk.axis(q) + trunk.wide(q)[near].max()) / fresno.S)
    a = np.radians(b)
    away = np.array([np.sin(a), np.cos(a)])
    r = float(np.median(spans)) + 5.5
    out["ratatosk"] = {"at": [*(np.array(P.ASH["at"]) + away * r).round(1).tolist(), P.ASH["foot"] + 545.0], "face": b - 180, "out": [*away.round(3).tolist(), 0]}
    print("tronco donde corre la ardilla", np.round(spans, 1).tolist())
    ix, iy, iz = P.ISLAND
    out["puente"] = round(float(lawn(np.array([ix - 26.0]), np.array([iy - 168.0]))[0]) + 1.0, 1)
    out["pozo"] = round(pond(), 2)
    (OUT / "n-sitios.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out))


if __name__ == "__main__":
    what = sys.argv[1:] or ["isla", "hielo", "serpientes", "capas", "figuras", "sitios"]
    if "isla" in what:
        island()
    if "hielo" in what:
        ice()
    if "serpientes" in what:
        serpents()
    if "capas" in what:
        snow()
        drifts()
        underside()
    if "figuras" in what:
        figures()
    if "sitios" in what:
        sites()
