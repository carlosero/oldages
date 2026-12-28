"""Muros de piedra: caras levantadas piedra a piedra, su remate de barro y lajas, y las piedras sueltas de encima.

Una cara sigue una línea en planta. El dibujo de `masonry.py` se enrolla en ella y cada piedra sale un poco del
barro. Lo que queda lejos de la vista usa la misma imagen sobre una superficie ondulada, sin piedras de verdad.
"""

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

import copies
import masonry
from comun.shapes import Part, to_object

SIDE = masonry.SIDE
STONES, POINTS = masonry.layout()


def smooth(points, times=2, closed=True):
    """Redondea las esquinas de una línea (Chaikin)."""
    p = np.asarray(points, float)
    for _ in range(times):
        q = np.roll(p, -1, 0) if closed else p[1:]
        a = p if closed else p[:-1]
        cut = np.stack([0.75 * a + 0.25 * q, 0.25 * a + 0.75 * q], 1).reshape(-1, 2)
        p = cut if closed else np.vstack([p[:1], cut, p[-1:]])
    return p


def area(p):
    x, y = np.asarray(p, float).T
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


class Line:
    """Línea en planta con su recorrido en metros. La cara del muro mira a la derecha de quien la recorre.

    Sin `step` se queda con los puntos que recibe: así casa con un remate hecho con ese mismo contorno.
    """

    def __init__(self, points, closed=False, step=0.12):
        p = np.asarray(points, float)
        if closed:
            p = np.vstack([p, p[:1]])
        run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        s = run if step is None else np.linspace(0, run[-1], max(3, int(round(run[-1] / step)) + 1))
        self.p = np.c_[np.interp(s, run, p[:, 0]), np.interp(s, run, p[:, 1])]
        self.s, self.long, self.closed = s, run[-1], closed
        # A cuántos metros hay una esquina de verdad: ahí la cara necesita un punto, o la cortaría en chaflán.
        way = np.degrees(np.arctan2(*np.diff(p, axis=0).T[::-1]))
        turn = np.abs((np.diff(np.r_[way, way[:1]] if closed else way) + 180) % 360 - 180)
        self.corners = run[1:][: len(turn)][turn > 22]
        d = np.gradient(self.p, axis=0)
        if closed:
            d[0] = d[-1] = self.p[1] - self.p[-2]
        for _ in range(2):  # la normal gira poco a poco en las esquinas
            q = np.vstack([d[-2:-1], d, d[1:2]]) if closed else np.vstack([d[:1], d, d[-1:]])
            d = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
        self.out = np.c_[d[:, 1], -d[:, 0]]

    def at(self, s):
        s = np.mod(s, self.long) if self.closed else np.clip(s, 0, self.long)
        f = lambda a: np.interp(s, self.s, a)  # noqa: E731
        n = np.c_[f(self.out[:, 0]), f(self.out[:, 1])]
        return np.c_[f(self.p[:, 0]), f(self.p[:, 1])], n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def ripple(x, y, z=0.0, seed=0):
    """Ondulación suave de una obra hecha a mano, entre -1 y 1."""
    rng = np.random.default_rng(900 + seed)
    out = 0
    for size, much in ((2.3, 0.45), (1.1, 0.35), (0.55, 0.2)):
        a = rng.normal(size=3)
        a *= 2 * np.pi / size / np.linalg.norm(a)
        b = rng.normal(size=3)
        b *= 2 * np.pi / size / np.linalg.norm(b)
        out = out + much * np.sin(a[0] * x + a[1] * y + a[2] * z + rng.uniform(0, 6)) * np.cos(b[0] * x + b[1] * y + b[2] * z + rng.uniform(0, 6)) * 1.6
    return out


class Mesh:
    """Malla con color por punto y su sitio ya repartido en la imagen de luz (`light`, en metros)."""

    def __init__(self):
        self.v, self.f, self.uv, self.c, self.light, self.count, self.islands = [], [], [], [], [], 0, 0

    def add(self, v, f, uv, light, color):
        """`uv` y `light` van por esquina de cada cara, seguidas; `color`, por punto."""
        self.v.append(np.asarray(v, float))
        self.f += [[self.count + int(k) for k in face] for face in f]
        self.uv.append(np.asarray(uv, float))
        light = np.asarray(light, float).copy()
        light[:, 1] += 1000.0 * self.islands  # cada trozo, en su propio sitio: después se empaquetan
        self.light.append(light)
        self.islands += 1
        self.c.append(np.broadcast_to(np.asarray(color, float), (len(v), 3)))
        self.count += len(v)
        return self

    def build(self, name, mat, piece, soft=True, density=1.0):
        if not self.count:
            return None
        part = Part()
        part.v, part.f, part.c, part.t, part.count = self.v, self.f, [(1.0, 1.0, 1.0)] * len(self.f), [None] * len(self.f), self.count
        ob = to_object(part, name, mat, piece, smooth=soft, uv=np.vstack(self.uv))
        corners = np.concatenate([np.asarray(f) for f in self.f])
        if len(ob.data.loops) != len(corners):
            raise ValueError(f"{name}: Blender quitó caras repetidas o rotas, y la luz ya no casa")
        c = np.vstack(self.c)[corners]
        ob.data.color_attributes["Color"].data.foreach_set("color", np.c_[np.clip(c, 0, 1), np.ones(len(c))].astype(np.float32).ravel())
        layer = ob.data.uv_layers.new(name="Light")
        layer.data.foreach_set("uv", (np.vstack(self.light) * density).astype(np.float32).ravel())
        ob.data.uv_layers.active = ob.data.uv_layers["Tile"]
        ob["ready"] = True  # su reparto de luz ya está hecho y mide metros
        return ob


def triangulate(points, sides):
    """Une los puntos respetando los lados dados.

    Donde dos lados se cruzan nace un punto nuevo. Devuelve los puntos, de cuál sale cada uno (-1 si es nuevo) y los triángulos.
    """
    v, _, f, source, _, _ = delaunay_2d_cdt([Vector((float(x), float(y))) for x, y in points], [(int(a), int(b)) for a, b in sides], [], 0, 1e-5)
    return np.array([(q[0], q[1]) for q in v]), np.array([s[0] if s else -1 for s in source]), np.array(f).reshape(-1, 3)


def facing(mesh, line, base, top, seed=0, tone=(1, 1, 1), batter=0.03, chunk=4.8, reach=0.05, keep=None, fit=None):
    """Cara de muro piedra a piedra. `base` y `top` son funciones de la distancia recorrida (`s`).

    `keep` deja solo lo que cae entre dos distancias, y `fit` da el arranque del dibujo, su escala y cuántas
    veces cabe en la vuelta entera: con eso, dos trozos del mismo muro encajan sin costura.
    """
    rng = np.random.default_rng(seed)
    s0, z0 = rng.uniform(0, SIDE), rng.uniform(0, SIDE)
    turns = max(1, round(line.long / SIDE)) if line.closed else None
    k = turns * SIDE / line.long if turns else 1.0  # en un muro cerrado, el dibujo encaja justo al dar la vuelta
    if fit:
        s0, k, turns = fit
    long = line.long * k
    keep = (0.0, long) if keep is None else (keep[0] * k, keep[1] * k)
    probe = np.linspace(0, line.long, 60)
    low, high = float(np.min(base(probe))) - 0.1, float(np.max(top(probe))) + 0.1
    pad = 0.7 if line.closed else 0.0
    points, deep, tint, sides, owner = [], [], [], [], []

    def put(p, h, c, who):
        points.append(p)
        deep.append(h)
        tint.append(c)
        owner.append(who)
        return len(points) - 1

    copies = [(i, j) for i in range(int(np.floor((s0 - pad) / SIDE)) - 1, int(np.ceil((s0 + long + pad) / SIDE)) + 1) for j in range(int(np.floor((z0 + low) / SIDE)) - 1, int(np.ceil((z0 + high) / SIDE)) + 1)]
    turn = lambda i: i % turns if turns else i  # noqa: E731
    count = 0
    for i, j in copies:
        for n, st in enumerate(STONES):
            m = st["mid"] + np.array([i * SIDE - s0, j * SIDE - z0])
            if not (-pad <= m[0] <= long + pad):
                continue
            at = np.mod(m[0], long) / k if line.closed else m[0]
            if m[1] + st["size"][1] / 2 < base(at) - 0.02 or m[1] + 0.30 * st["size"][1] > top(at):
                continue
            luck = np.random.default_rng((st["seed"] + 7919 * turn(i) + 104729 * j + 31 * seed) % (1 << 31))
            out, tilt = luck.uniform(0.010, reach) if luck.random() < 0.88 else luck.uniform(reach, reach * 1.7), luck.uniform(-0.045, 0.045, 2)
            c = luck.uniform(0.86, 1.08) * np.array(luck.uniform(0.97, 1.03, 3))
            ring = []
            for q in st["poly"]:
                r = q + np.array([i * SIDE - s0, j * SIDE - z0])
                ring.append(put(r, max(0.004, out + (r - m) @ tilt), c, count))
            sides += [(a, b) for a, b in zip(ring, ring[1:] + ring[:1])]
            if min(st["size"]) > 0.14 and st["size"][0] > 0.26:
                put(m, out + luck.uniform(0.006, 0.018), c, count)
            count += 1
        for q in POINTS:
            r = q + np.array([i * SIDE - s0, j * SIDE - z0])
            if -pad <= r[0] <= long + pad:
                at = np.mod(r[0], long) / k if line.closed else r[0]
                if base(at) - 0.12 <= r[1] <= top(at) + 0.05:
                    put(r, -0.006 - 0.016 * abs(np.sin(37.0 * q[0] + 91.0 * q[1])), np.full(3, 0.94), -1)
    if len(points) < 8:
        return mesh
    p, source, f = triangulate(np.array(points), sides)
    pick = lambda a, new: np.where((source < 0).reshape(-1, *[1] * (np.ndim(a) - 1)), new, np.array(a)[source])  # noqa: E731
    h, c, own = pick(deep, 0.0), pick(tint, 0.94), pick(owner, -1)
    t = p[f]
    long_side = np.linalg.norm(t - np.roll(t, 1, 1), axis=2).max(1)
    same = (own[f] == own[f][:, :1]).all(1) & (own[f][:, 0] >= 0)
    m = t.mean(1)
    f = f[(m[:, 0] >= keep[0]) & (m[:, 0] < keep[1]) & (same | ((long_side < 0.9) & (m[:, 1] <= top(np.clip(m[:, 0], 0, long) / k) + 0.02)))]
    # El triángulo tiene que mirar hacia fuera: el recorrido crece a la derecha de quien mira la pared.
    a = p[f]
    back = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0]) < 0
    f[back] = f[back][:, ::-1]
    s = p[:, 0] / k
    where, out = line.at(s)
    z = p[:, 1]
    lean = batter * (np.asarray(top(np.mod(s, line.long) if line.closed else np.clip(s, 0, line.long))) - z)
    h = h + lean + 0.030 * ripple(where[:, 0], where[:, 1], z, seed)
    v = np.c_[where + out * h[:, None], z]
    parts = np.floor(a.mean(1)[:, 0] / chunk).astype(int)
    for q in np.unique(parts):
        g = f[parts == q]
        used, new = np.unique(g, return_inverse=True)
        new = new.reshape(g.shape)
        corner = p[g].reshape(-1, 2)
        mesh.add(v[used], new, (corner + np.array([s0, z0])) / SIDE - np.floor((corner.min(0) + np.array([s0, z0])) / SIDE), corner, c[used] * np.array(tone))
    return mesh


def plain(mesh, line, base, top, seed=0, tone=(1, 1, 1), batter=0.03, chunk=4.8, cell=0.5, out=0.012, wave=0.045, keep=None, fit=None, tile=SIDE, tight=False, step=None):
    """Cara de muro de lejos: la misma imagen sobre una superficie ondulada, sin piedras de verdad.

    Vale también para roca tallada: con `tight`, el borde de arriba sigue la línea sin moverse, para que case con su remate.
    """
    rng = np.random.default_rng(seed)
    s0, z0 = rng.uniform(0, SIDE), rng.uniform(0, SIDE)
    turns = max(1, round(line.long / SIDE)) if line.closed else None
    k = turns * SIDE / line.long if turns else 1.0
    if fit:
        s0, k, turns = fit
    first, last = keep or (0.0, line.long)
    for i in range(max(1, int(np.ceil((last - first) / chunk)))):
        a, b = first + i * chunk, min(first + (i + 1) * chunk, last)
        if b - a < 0.05:
            continue
        s = np.linspace(a, b, max(2, int(np.ceil((b - a) / (step or cell))) + 1))
        bends = line.corners[(line.corners > a + 0.02) & (line.corners < b - 0.02)]
        if len(bends):
            far = np.abs(s[:, None] - bends[None]).min(1) > 0.1
            far[[0, -1]] = True
            s = np.sort(np.r_[s[far], bends])
        if tight:
            s = np.r_[a, line.s[(line.s > a + 1e-4) & (line.s < b - 1e-4)], b]
        lo, hi = np.asarray(base(s), float) * np.ones(len(s)), np.asarray(top(s), float) * np.ones(len(s))
        rows = max(2, int(np.ceil(float((hi - lo).max()) / cell)) + 1)
        t = np.linspace(0, 1, rows)[:, None]
        z = lo * (1 - t) + hi * t
        where, n = line.at(s)
        push = out + batter * (hi - z) + wave * ripple(where[:, 0], where[:, 1], z, seed)
        if tight:
            push = push * np.minimum(1, 2.5 * (hi - z) / np.maximum(hi - lo, 0.01))
        else:
            z[-1] += 0.05 * ripple(s, 3.0 * s, 0, seed + 5)
        v = np.dstack([where[None, :, 0] + n[None, :, 0] * push, where[None, :, 1] + n[None, :, 1] * push, z]).reshape(-1, 3)
        w = len(s)
        f = np.array([(r * w + q, r * w + q + 1, (r + 1) * w + q + 1, (r + 1) * w + q) for r in range(rows - 1) for q in range(w - 1)])
        flat = np.c_[np.tile(s, rows), z.ravel()]
        uv = np.c_[flat[:, 0] * k + s0, flat[:, 1] + z0] / tile
        mesh.add(v, f, (uv - np.floor(uv.min(0)))[f].reshape(-1, 2), flat[f].reshape(-1, 2), np.array(tone) * rng.uniform(0.94, 1.04, (len(v), 1)))
    return mesh


def stained(x, y, much, seed=0):
    """Manchas de tierra y de tiempo sobre la roca: un color por punto."""
    if not much:
        return 1.0
    a, b = ripple(x * 0.55, y * 0.55, 0, seed + 21), ripple(x * 0.9, y * 0.9, 0, seed + 22)
    brown = np.clip(a - 0.1, 0, 1)[:, None] * much * 1.6
    return (1 + 0.55 * much * b[:, None]) * (1 - brown * np.array([0.30, 0.42, 0.56]))


def inside(ring, x, y):
    """Puntos dentro de un contorno cerrado."""
    a = np.asarray(ring, float)
    b = np.roll(a, -1, 0)
    x, y = np.asarray(x, float)[..., None], np.asarray(y, float)[..., None]
    hit = ((a[:, 1] > y) != (b[:, 1] > y)) & (x < a[:, 0] + (y - a[:, 1]) * (b[:, 0] - a[:, 0]) / np.where(a[:, 1] == b[:, 1], 1, b[:, 1] - a[:, 1]))
    return hit.sum(-1) % 2 == 1


def shrink(ring, by):
    """Contorno metido hacia dentro `by` metros."""
    line = Line(ring, True, 0.15)
    way = 1 if area(ring) > 0 else -1
    return line.p[:-1] - line.out[:-1] * by * way


def cover(mesh, rings, level, cell=0.32, seed=0, tone=(1, 1, 1), rough=0.05, tile=SIDE, skirt=0.0, holes=(), exact=False, stain=0.0):
    """Remate horizontal de un muro o un relleno, dentro de un contorno. `level` es una altura o una función de (x, y).

    Con `exact` usa los puntos del contorno tal cual, para que case con la cara que sube hasta él, y ahí no se ondula.
    """
    height = level if callable(level) else (lambda x, y: np.full(np.shape(x), float(level)))
    rng = np.random.default_rng(seed)
    for ring in rings:
        edge = np.asarray(ring, float) if exact else Line(ring, True, cell).p[:-1]
        if area(edge) < 0:
            edge = edge[::-1]
        lo, hi = edge.min(0), edge.max(0)
        gx, gy = np.meshgrid(np.arange(lo[0], hi[0], cell), np.arange(lo[1], hi[1], cell * 0.87))
        gx[1::2] += cell / 2
        q = np.c_[gx.ravel(), gy.ravel()] + rng.uniform(-0.2, 0.2, (gx.size, 2)) * cell
        gap = np.min(np.linalg.norm(q[:, None] - edge[None], axis=2), axis=1) if len(q) else np.zeros(0)
        q = q[inside(edge, q[:, 0], q[:, 1]) & (gap > cell * 0.5)]
        loops, sides, n = [edge], [(i, (i + 1) % len(edge)) for i in range(len(edge))], len(edge)
        for hole in holes:
            h = np.asarray(hole, float) if exact else Line(hole, True, cell).p[:-1]
            sides += [(n + i, n + (i + 1) % len(h)) for i in range(len(h))]
            loops.append(h)
            n += len(h)
            q = q[~inside(hole, q[:, 0], q[:, 1])]
        p, _, f = triangulate(np.vstack([*loops, q]), sides)
        m = p[f].mean(1).T
        f = f[inside(edge, *m) & ~np.any([inside(h, *m) for h in holes] or [np.zeros(len(f), bool)], axis=0)]
        if not len(f):
            continue
        a = p[f]
        cw = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0]) < 0
        f[cw] = f[cw][:, ::-1]
        calm = np.where(np.arange(len(p)) < n, 0.0, 1.0) if exact else 1.0
        z = np.asarray(height(p[:, 0], p[:, 1]), float) + rough * calm * ripple(p[:, 0], p[:, 1], 0, seed + 11)
        uv = p / tile
        mesh.add(np.c_[p, z], f, (uv - np.floor(uv.min(0)))[f].reshape(-1, 2), p[f].reshape(-1, 2), np.array(tone) * rng.uniform(0.92, 1.05, (len(p), 1)) * stained(*p.T, stain, seed))
        if skirt:
            m = len(edge)
            v = np.vstack([np.c_[edge, z[:m]], np.c_[edge, z[:m] - skirt]])
            g = np.array([(i, i + m, (i + 1) % m + m, (i + 1) % m) for i in range(m)])
            run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([edge, edge[:1]]), axis=0), axis=1))]
            flat = np.array([[(run[i], z[i]), (run[i], z[i] - skirt), (run[i + 1], z[(i + 1) % m] - skirt), (run[i + 1], z[(i + 1) % m])] for i in range(m)]).reshape(-1, 2)
            for a0 in range(0, m, 14):  # el faldón, en trozos cortos: así la imagen de luz se llena mejor
                some = slice(a0, min(a0 + 14, m))
                ids = np.arange(m)[some]
                pts = np.unique(g[some])
                back = {int(t): i for i, t in enumerate(pts)}
                corner = flat.reshape(m, 4, 2)[ids].reshape(-1, 2)
                mesh.add(v[pts], [[back[int(t)] for t in g[i]] for i in ids], corner / SIDE - np.floor(corner.min(0) / SIDE), corner, np.array(tone) * 0.9)
    return mesh


def strip(mesh, a, b, height, cell=0.32, seed=0, tone=(1, 1, 1), rough=0.05, tile=SIDE, sway=None, lips=(False, False)):
    """Franja horizontal entre dos líneas con los mismos puntos: el remate de un muro. `height` es una altura o una función.

    Dos franjas seguidas con el mismo `sway` ondulan igual y encajan sin rendija. `lips` da un canto de un dedo
    de grueso al principio y al final, donde el remate vuela sobre un escalón.
    """
    a, b = np.asarray(a, float), np.asarray(b, float)
    rng = np.random.default_rng(seed)
    rows = max(2, int(np.ceil(np.linalg.norm(a - b, axis=1).max() / cell)) + 1)
    t = np.linspace(0, 1, rows)[:, None, None]
    p = (a[None] * (1 - t) + b[None] * t).reshape(-1, 2)
    n = len(a)
    z = (np.asarray(height(p[:, 0], p[:, 1]), float) if callable(height) else np.full(len(p), float(height))) + rough * ripple(p[:, 0], p[:, 1], 0, (seed if sway is None else sway) + 11) + rng.normal(0, rough * 0.25, len(p)) * np.tile(np.r_[0, np.ones(n - 2), 0], rows)
    f = np.array([(r * n + i, r * n + i + 1, (r + 1) * n + i + 1, (r + 1) * n + i) for r in range(rows - 1) for i in range(n - 1)])
    q = p[f[0]]
    if area(q) < 0:
        f = f[:, ::-1]
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff((a + b) / 2, axis=0), axis=1))]
    flat = np.c_[np.tile(run, rows), np.repeat(np.linspace(0, 1, rows) * np.linalg.norm(a - b, axis=1).mean(), n)]
    uv = p / tile
    for on, k in zip(lips, (0, n - 1)):
        if on:
            i = np.arange(rows) * n + k
            v = np.vstack([np.c_[p[i], z[i]], np.c_[p[i], z[i] - 0.09]])
            g = np.array([(r, r + rows, r + rows + 1, r + 1) for r in range(rows - 1)])
            away = p[i[0]] - p[i[0] + (1 if k == 0 else -1)]
            if np.cross(v[g[0][1]] - v[g[0][0]], v[g[0][3]] - v[g[0][0]])[:2] @ away < 0:
                g = g[:, ::-1]
            far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[i], axis=0), axis=1))]
            q = np.c_[np.tile(far, 2), np.r_[z[i], z[i] - 0.09]]
            mesh.add(v, g, (q / SIDE - np.floor(q.min(0) / SIDE))[g].reshape(-1, 2), q[g].reshape(-1, 2), np.array(tone) * 0.9)
    return mesh.add(np.c_[p, z], f, (uv - np.floor(uv.min(0)))[f].reshape(-1, 2), flat[f].reshape(-1, 2), np.array(tone) * rng.uniform(0.92, 1.05, (len(p), 1)))


def block(rng, long, wide, high):
    """Piedra suelta: una laja de cinco o seis lados, con el canto roto y la cara de arriba algo inclinada."""
    n = int(rng.integers(5, 7))
    t = np.sort((np.arange(n) + rng.uniform(-0.28, 0.28, n)) / n * 2 * np.pi) + rng.uniform(0, 6)
    ring = np.c_[np.cos(t) * long / 2, np.sin(t) * wide / 2] * rng.uniform(0.80, 1.12, (n, 1))
    tilt = rng.normal(0, 0.16, 2)
    top = ring * rng.uniform(0.66, 0.86)
    v = np.vstack([np.c_[ring * 0.90, np.full(n, -0.04)], np.c_[ring, high * rng.uniform(0.42, 0.66, n)], np.c_[top, high * rng.uniform(0.90, 1.06, n) + top @ tilt * 0.6]])
    f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in (0, 1) for i in range(n)] + [tuple(range(2 * n, 3 * n))]
    return v, f


def loose(part, places, rng, long=(0.18, 0.42), tone=(0.86, 1.08), flat=(0.20, 0.46)):
    """Piedras sueltas en una lista de sitios (x, y, z): copias de dos cantos, giradas y estiradas."""
    for x, y, z in places:
        a = rng.uniform(*long)
        copies.put("canto-b" if part.piece in ("recinto-c", "recinto-d") and rng.random() < 0.5 else "canto-a", (x, y, z), rng.uniform(0, 360), part.piece, (a, a * rng.uniform(0.55, 0.9), a * rng.uniform(*flat)), rng.uniform(*tone), lift=0.10)
    return part


class Ring:
    """Muro redondo visto en planta: a qué distancia del centro queda cada cara según el rumbo."""

    STEP = 1.5

    def __init__(self, center, inner, outer):
        self.center, self.b = np.asarray(center, float), np.arange(0, 360, self.STEP)
        self.r = {"in": np.asarray(inner, float), "out": np.asarray(outer, float)}

    @classmethod
    def cut(cls, center, inner, outer):
        """Desde dos contornos cerrados, midiendo hacia cada rumbo."""
        b = np.radians(np.arange(0, 360, cls.STEP))
        d = np.c_[np.sin(b), np.cos(b)]

        def far(ring, pick):
            a = np.asarray(ring, float) - center
            e = np.roll(a, -1, 0) - a
            det = d[:, None, 0] * -e[None, :, 1] + d[:, None, 1] * e[None, :, 0]
            det = np.where(np.abs(det) < 1e-9, 1e-9, det)
            t = (a[None, :, 0] * -e[None, :, 1] + a[None, :, 1] * e[None, :, 0]) / det
            u = (d[:, None, 0] * a[None, :, 1] - d[:, None, 1] * a[None, :, 0]) / det
            hit = (u >= 0) & (u <= 1) & (t > 0.5)
            return pick(np.where(hit, t, np.nan), axis=1)

        return cls(center, far(inner, np.nanmin), far(outer, np.nanmax))

    @classmethod
    def rows(cls, center, rows, blur=2):
        """Desde una tabla de (rumbo, dentro, fuera)."""
        a = np.array([q[0] for q in rows], float)
        b = np.arange(0, 360, cls.STEP)
        out = []
        for k in (1, 2):
            r = np.array([q[k] for q in rows], float)
            r = np.interp(b, np.r_[a - 360, a, a + 360], np.r_[r, r, r])
            for _ in range(blur):
                r = (np.roll(r, 1) + 2 * r + np.roll(r, -1)) / 4
            out.append(r)
        return cls(center, *out)

    @classmethod
    def oval(cls, center, size, thick, turn=0.0):
        """Óvalo: `size` es el ancho por dentro y `turn`, el rumbo de su lado largo menos 90."""
        t = np.radians(np.arange(0, 360, cls.STEP) - 90 - turn)
        r = lambda a, b: a * b / np.hypot(b * np.cos(t), a * np.sin(t))  # noqa: E731
        return cls(center, r(size[0] / 2, size[1] / 2), r(size[0] / 2 + thick, size[1] / 2 + thick))

    def at(self, side, bearing, off=0.0):
        """Puntos de una cara. `off` los aleja del centro."""
        b = np.asarray(bearing, float)
        r = np.interp(np.mod(b, 360), np.r_[self.b, 360], np.r_[self.r[side], self.r[side][0]]) + off
        return np.c_[self.center[0] + r * np.sin(np.radians(b)), self.center[1] + r * np.cos(np.radians(b))]

    def line(self, side, b0, b1, off=0.0):
        """Cara de muro entre dos rumbos, mirando hacia el centro (`in`) o hacia fuera (`out`)."""
        full = b1 - b0 >= 359.9
        b = np.linspace(b0, b1, max(4, int((b1 - b0) / self.STEP) + 1))
        p = self.at(side, b[:-1] if full else b, off)
        return Line(p if side == "in" else p[::-1], full)

    def bearing(self, x, y, start=0.0):
        """Rumbo de un punto, contado desde `start` hacia delante."""
        return start + np.mod(np.degrees(np.arctan2(np.asarray(x) - self.center[0], np.asarray(y) - self.center[1])) - start, 360)

    def piece(self, side, b0, b1, seed, spare=0.9):
        """Un trozo de cara listo para `facing` o `plain`: la línea, algo más larga, qué parte vale y cómo sigue el dibujo."""
        p = self.at(side, np.r_[self.b, 360])
        run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        turns = max(1, round(run[-1] / SIDE))
        k = turns * SIDE / run[-1]
        s0 = float(np.random.default_rng(seed).uniform(0, SIDE))
        if b1 - b0 >= 359.9:
            return self.line(side, b0, b1), None, (s0, k, turns)
        more = np.degrees(spare / float(np.mean(self.r[side])))
        line = self.line(side, b0 - more, b1 + more)
        far = lambda b: (b // 360) * run[-1] + np.interp(b % 360, np.r_[self.b, 360], run)  # noqa: E731
        start = far(b0 - more) if side == "in" else -far(b1 + more)
        cut = (far(b0) - far(b0 - more), far(b1) - far(b0 - more)) if side == "in" else (far(b1 + more) - far(b1), far(b1 + more) - far(b0))
        return line, cut, (s0 + start * k, k, turns)
