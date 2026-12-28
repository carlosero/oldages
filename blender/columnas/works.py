"""Obras de la maqueta: columnas de Prototaxites, tronco caído, trozo mordido, molde, huellas y rincones de cerca.

Las formas con mucho detalle se hacen primero con miles de caras y después se reducen: así las que quedan van
donde hay grietas y no en lo liso.
"""

from math import cos, degrees, pi, radians, sin, tau

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

import plan as P
import skin
from comun import shapes
from comun.place import DATA
from comun.shapes import TILES, Part, srgb
from stem import Stem, ss

STONE = srgb(150, 112, 78)


def ripples(rng, count, around, along, decay=1.0):
    """Ruido suave sobre un cilindro: función del ángulo y de los metros de alto, entre -1 y 1 aproximadamente.

    `around` es el mayor número de ondas por vuelta y `along`, las ondas por metro.
    """
    k = rng.integers(1, around + 1, count)
    w = rng.uniform(-along, along, count) * tau
    f = rng.uniform(0, tau, count)
    a = 1 / k**decay
    a = a / np.sqrt((a * a).sum() / 2) / 1.8
    return lambda t, z: (a[:, None, None] * np.cos(k[:, None, None] * t + w[:, None, None] * z + f[:, None, None])).sum(0)


def slim(ob, faces):
    """Reduce un objeto a ese número de triángulos sin tocar lo que más forma da."""
    mesh = ob.data
    now = sum(len(q.vertices) - 2 for q in mesh.polygons)
    if now <= faces:
        return ob
    for kind, extra in (("TRIANGULATE", {}), ("DECIMATE", {"ratio": faces / now})):
        m = ob.modifiers.new(kind, kind)
        for key, value in extra.items():
            setattr(m, key, value)
    solid = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    ob.modifiers.clear()
    ob.data = solid
    solid.shade_smooth()
    bpy.data.meshes.remove(mesh)
    return ob


def soften(ob, near=9.0):
    """Un color por punto, en vez de por cara: el tono pasa suave de una cara a otra y el modelo pesa la mitad.

    Si las caras de un punto se parecen en menos de `near`, todas toman el mismo. Si no, se agrupan por parecido:
    los cambios de color de verdad se quedan.
    """
    mesh = ob.data
    n = len(mesh.loops)
    who, c = np.empty(n, int), np.empty(n * 4, np.float32)
    mesh.loops.foreach_get("vertex_index", who)
    layer = mesh.color_attributes["Color"]
    layer.data.foreach_get("color", c)
    c = c.reshape(-1, 4)
    look = np.sqrt(np.clip(c[:, :3], 0, None))
    low, high = np.full((len(mesh.vertices), 3), 9.0), np.full((len(mesh.vertices), 3), -9.0)
    np.minimum.at(low, who, look)
    np.maximum.at(high, who, look)
    apart = ((high - low).max(1) > near)[who]
    group = np.where(apart, (np.round(look / near).astype(int) * [1, 97, 9409]).sum(1), 0)
    _, at = np.unique(np.c_[who, group], axis=0, return_inverse=True)
    at = at.ravel()
    total = np.bincount(at)
    c = np.stack([np.bincount(at, c[:, k]) / total for k in range(4)], 1)[at]
    layer.data.foreach_set("color", c.astype(np.float32).ravel())
    return ob


# --- Prototaxites -------------------------------------------------------------------------------
def around(width):
    """Cuántas veces cabe la imagen de la piel en una vuelta."""
    return max(1, round(pi * width * 0.9 / TILES["column"]))


def lit(part, spots):
    """Apunta dónde caen, en metros, en la imagen de luz, las últimas caras añadidas."""
    mine = skin.spots(part)
    mine[-len(spots):] = list(spots)
    return part


def wrap(ob, part):
    """Da al objeto su propio reparto de la imagen de luz."""
    mesh = ob.data
    if "Light" in mesh.uv_layers:
        return ob
    if len(mesh.loops) != sum(map(len, part.f)):
        print("sin reparto propio de luz:", ob.name)
        return ob
    layer = mesh.uv_layers.new(name="Light")
    layer.data.foreach_set("uv", skin.layout(part).astype(np.float32).ravel())
    mesh.uv_layers.active = mesh.uv_layers["Tile"]
    return ob


def outward(ob):
    """Vuelve hacia fuera los bultos cerrados que quedaron del revés: la luz se calcula por el lado al que mira cada cara."""
    mesh = ob.data
    n, k = len(mesh.vertices), len(mesh.polygons)
    v, at, normal, area, middle = np.empty(n * 3), np.empty(len(mesh.loops), int), np.empty(k * 3), np.empty(k), np.empty(k * 3)
    start = np.empty(k, int)
    mesh.vertices.foreach_get("co", v)
    mesh.loops.foreach_get("vertex_index", at)
    for name, box in (("normal", normal), ("area", area), ("center", middle), ("loop_start", start)):
        mesh.polygons.foreach_get(name, box)
    normal, middle = normal.reshape(-1, 3), middle.reshape(-1, 3)
    face = np.repeat(np.arange(k), np.diff(np.r_[start, len(at)]))
    lump = np.arange(n)  # cada punto acaba con el número más bajo de su trozo
    while True:
        low = np.full(k, n)
        np.minimum.at(low, face, lump[at])
        new = lump.copy()
        np.minimum.at(new, at, low[face])
        new = new[new]
        if (new == lump).all():
            break
        lump = new
    mine = lump[at[start]]
    add = lambda w: np.stack([np.bincount(mine, q, n) for q in w.T], 1)  # noqa: E731
    size = np.maximum(np.bincount(mine, area, n), 1e-30)
    heart = add(middle * area[:, None]) / size[:, None]
    closed = np.linalg.norm(add(normal * area[:, None]), axis=1) / size < 0.35
    volume = np.bincount(mine, ((middle - heart[mine]) * normal).sum(1) * area, n)
    wrong = (closed & (volume < 0))[mine]
    if wrong.any():
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.faces.ensure_lookup_table()
        bmesh.ops.reverse_faces(bm, faces=[bm.faces[i] for i in np.flatnonzero(wrong)])
        bm.to_mesh(mesh)
        bm.free()
        print("vueltas hacia fuera en", ob.name + ":", int(wrong.sum()), "caras de", k)
    return ob


def to_object(part, *a, holes=False, **more):
    """El del taller, con el reparto propio de la luz y las caras hacia fuera. Con `holes` se dejan como están: son paredes de agujeros."""
    ob = wrap(shapes.to_object(part, *a, **more), part)
    return ob if holes else outward(ob)


def shell(part, grid, tint, T, Z, turns, shift=(0.0, 0.0)):
    """Añade una superficie cerrada con su color por cara y la imagen de la piel siguiendo el tronco."""
    m, n = grid.shape[:2]
    i, j = np.meshgrid(np.arange(m - 1), np.arange(n), indexing="ij")
    i, j = i.ravel(), j.ravel()
    k = (j + 1) % n
    faces = np.stack([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j], 1)
    tile = TILES["column"]
    u0, u1 = j / n * turns * tile + shift[0], (j + 1) / n * turns * tile + shift[0]
    v0, v1 = Z[i, 0] + shift[1], Z[i + 1, 0] + shift[1]
    uv = np.stack([np.c_[u0, v0], np.c_[u1, v0], np.c_[u1, v1], np.c_[u0, v1]], 1)
    c = (tint[i, j] + tint[i, k] + tint[i + 1, j] + tint[i + 1, k]) / 4
    part.add(grid.reshape(-1, 3), faces.tolist(), c.tolist(), uv)
    # En la imagen de luz, la piel desenrollada: lo que mide una vuelta por lo que mide de largo.
    girth = np.linalg.norm(np.diff(np.concatenate([grid, grid[:, :1]], 1), axis=1), axis=2).sum(1).mean() * 0.8
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(grid, axis=0), axis=2).mean(1))]
    a0, a1, b0, b1 = j / n * girth, (j + 1) / n * girth, run[i], run[i + 1]
    return lit(part, np.stack([np.c_[a0, b0], np.c_[a1, b0], np.c_[a1, b1], np.c_[a0, b1]], 1))


def cap(part, ring, bulge, color):
    """Cierra un extremo con una cara algo hundida o abombada."""
    middle = ring.mean(0)
    n = len(ring)
    v = np.vstack([ring, (ring + middle) / 2 + bulge * 0.6, middle[None] + bulge])
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n) for i in range(n)]
    a = np.arange(n) / n * tau
    r = np.linalg.norm(ring - middle, axis=1).mean()
    flat = np.vstack([np.c_[np.cos(a), np.sin(a)] * r, np.c_[np.cos(a), np.sin(a)] * r / 2, [[0.0, 0.0]]])
    return lit(part.add(v, f, color), [flat[list(q)] for q in f])


def place(grid, at, turn=0.0):
    c, s = cos(turn), sin(turn)
    x, y, z = grid[..., 0], grid[..., 1], grid[..., 2]
    return np.stack([x * c - y * s + at[0], x * s + y * c + at[1], z + at[2]], -1)


def lay(grid, start, way):
    """Lleva algo hecho de pie a otra parte: su eje va de `start` hacia `way`."""
    d = np.array(way, float)
    d /= np.linalg.norm(d)
    up = np.array([0, 0, 1.0]) if abs(d[2]) < 0.95 else np.array([1.0, 0, 0])
    a = np.cross(up, d)
    a /= np.linalg.norm(a)
    b = np.cross(d, a)
    return np.array(start, float) + grid[..., :1] * a + grid[..., 1:2] * b + grid[..., 2:3] * d


def branch(part, seed, start, way, length, wide, sides=20, rings=26, **look):
    """Rama corta, con la misma piel."""
    s = Stem(seed, length, wide, **{"tip": 0.62, "flare": 0.18, "cracks": 1, "folds": 0.7, "zones": 0.6, "bend": 0.10, "ribs": 3, **look})
    grid, tint, T, Z = s.skin(sides, rings, sink=0.05)
    return shell(part, lay(grid, start, way), tint, T, Z, 1, (0.37 * seed % 1, 0.61 * seed % 1))


# Cada columna, con su carácter y sus triángulos. El orden es el de `P.COLUMNS`.
LOOKS = [
    dict(faces=17000, seed=5, lean=(0.3, 0.2), flare=0.45, age=0.6, point=0.85),
    dict(faces=12500, seed=23, belly=0.06, age=0.75, point=0.62),
    dict(faces=8000, seed=31, age=0.45, point=1.1, arms=6),
    dict(faces=6500, seed=47, age=0.55, tip=0.70, bend=0.16, point=0.7, arms=3),
    dict(faces=7500, seed=64, age=0.70, lean=(-0.9, 0.2), bend=0.20, flare=0.42, point=0.75),
    dict(faces=8500, seed=58, age=0.5, point=0.55),
    dict(faces=5500, seed=113, age=0.85, tip=0.74, broken=True),
    dict(faces=3600, seed=149, age=0.6, tip=0.60, point=0.6),
    dict(faces=6000, seed=121, age=0.4, lean=(0.3, 0.3), point=0.6),
    dict(faces=4000, seed=163, age=0.9, tip=0.78, broken=True),
    dict(faces=2600, seed=170, age=0.35, tip=0.60, point=0.8),
    dict(faces=3600, seed=177, age=0.65, tip=0.60, belly=0.05, point=0.6),
    dict(faces=2800, seed=184, age=0.5, tip=0.62, point=0.7),
    dict(faces=3600, seed=191, age=0.7, tip=0.60, lean=(0.4, -0.2), point=0.65),
]


def column(k, h, w, at, turn=None):
    """Una columna en pie, con su grieta y su punta."""
    look = dict(LOOKS[k])
    faces, arms, broken = look.pop("faces"), look.pop("arms", 0), look.pop("broken", False)
    s = Stem(height=h, wide=w, **look)
    turn = s.rng.uniform(0, tau) if turn is None else turn
    dense = 1.0 if faces > 9000 else 0.7
    grid, tint, T, Z = s.skin(int(220 * dense), int(30 + h * 52 * dense), close=not broken)
    if broken:  # punta partida: dientes desiguales y el interior a la vista
        bite = w * (0.30 * np.sin(T[-1] + k) + 0.16 * np.sin(T[-1] * 3 + 2) + 0.07 * np.sin(T[-1] * 7 + 1) + s.rng.uniform(-0.03, 0.03, T.shape[1]))
        grid[..., 2] += ss(h - 0.9, h, Z) * bite[None, :]
    part = Part()
    grid = place(grid, at, turn)
    shell(part, grid, tint, T, Z, around(w), (0.31 * k, 0.17 * k))
    if broken:
        cap(part, grid[-1], np.array([0, 0, -0.45 * w]), (0.60, 0.40, 0.26))
    for q in range(arms):  # una de Nueva York tenía ramas cortas arriba; en pie, es nuestra
        a = q * 2.4 + k
        z = h - s.rng.uniform(0.45, 1.5)
        ax, ay = s.axis(np.array([z]))
        base = place(np.array([[ax[0], ay[0], z]]), at, turn)[0]
        tilt = radians(s.rng.uniform(20, 32))
        branch(part, 200 + 10 * k + q, base, (sin(tilt) * cos(a), sin(tilt) * sin(a), cos(tilt)), s.rng.uniform(0.5, 1.05), s.rng.uniform(0.10, 0.15), age=0.05)
    return finish(to_object(part, f"columna-{k}", "column", "columnas", smooth=True, density=1.35 if faces > 9000 else 1.0), part, faces + 420 * arms)


def finish(ob, part, faces):
    """Lo que comparten las pieles: su sitio en la imagen de luz, menos triángulos y un color por punto."""
    wrap(ob, part)
    slim(ob, faces)
    soften(ob)
    ob.shadow_terminator_geometry_offset, ob.shadow_terminator_shading_offset = 0.25, 0.06  # sin triángulos negros al borde de los pliegues
    return ob


def columns(relief):
    """Las columnas en pie."""
    for k, (x, y, h, w) in enumerate(P.COLUMNS):
        column(k, h, w, (x, y, float(relief.height(x, y)) - 0.03), None if k else radians(20))
    for k, (x, y, h, w) in enumerate(P.YOUNG):
        s = Stem(300 + k, h, w, tip=0.66, flare=0.42, folds=1.25, zones=0.45, cracks=1, point=0.6 + 0.1 * (k % 4), age=0.34 + 0.07 * (k % 4), lean=(0.09 * h * cos(k * 2.0), 0.09 * h * sin(k * 2.0)))
        part = Part()
        grid, tint, T, Z = s.skin(72, int(24 + h * 40))
        shell(part, place(grid, (x, y, float(relief.height(x, y)) - 0.02), s.rng.uniform(0, tau)), tint, T, Z, 1, (0.23 * k, 0.41 * k))
        finish(to_object(part, f"joven-{k}", "column", "columnas", smooth=True, density=1.4), part, int(500 + 750 * h))


def trunk(relief):
    """Tronco caído de 8,83 metros: 36 centímetros a 1,4 metros de la base y seis ramas en los últimos 1,2 metros."""
    q = P.TRUNK
    a, b = np.array(q["base"], float), np.array(q["tip"], float)
    way = (b - a) / np.linalg.norm(b - a)
    side = np.array([-way[1], way[0]])
    # El grosor de la base se ajusta para que a 1,4 metros mida lo publicado.
    look = dict(tip=0.52, flare=0.70, cracks=5, age=0.80, folds=1.0, zones=1.3, bend=0.05, ribs=4, fallen=True)
    girth = lambda s: float(2 * s.radius(np.linspace(0, tau, 180)[None], np.full((1, 180), q["at"])).mean())  # noqa: E731
    wide = q["girth"]
    for _ in range(4):
        s = Stem(77, q["length"], wide, **look)
        wide *= q["girth"] / girth(s)
    s = Stem(77, q["length"], wide, **look)
    print("tronco: grueso a 1,4 m", round(girth(s), 3))
    grid, tint, T, Z = s.skin(130, 360, sink=0.0)
    jag = 0.10 * np.sin(T[0] * 3 + 1) + 0.06 * np.sin(T[0] * 7) + s.rng.uniform(-0.03, 0.03, T.shape[1])
    grid[..., 2] += ss(0.55, 0.0, Z) * jag[None, :]
    level = lambda u: float(relief.height(*(a + way * u)))  # noqa: E731
    runs = np.linspace(0, q["length"], 40)
    low = np.array([level(u) for u in runs])
    r = np.interp(runs, Z[1:, 0], np.hypot(grid[1:, :, 0], grid[1:, :, 1]).mean(1))
    fit = np.polyfit(runs, low + 0.60 * r, 1)
    start = (*a, fit[1])
    solid = lay(grid, start, np.array([*way, fit[0]]))
    # Al revés que las de pie, aquí el agua mancha lo de abajo y lo de arriba está seco y claro.
    z = solid[..., 2] - np.interp(Z, runs, low)
    c = tint * (1.18 - ss(0.17, 0.02, z + 0.03 * s.patch(T, Z))[..., None] * np.array([0.62, 0.62, 0.62]))
    part = Part()
    shell(part, solid, np.clip(c, 0.04, 1.4), T, Z, 1, (0.2, 0.0))
    cap(part, solid[0][::-1], np.array([*(way * 0.16), 0.0]), (0.42, 0.28, 0.19))
    rng = np.random.default_rng(8)
    up = np.array([0, 0, 1.0])
    for k, (along, roll, length) in enumerate(((7.62, 25, 1.15), (7.80, 100, 1.05), (7.98, 168, 1.10), (8.14, 330, 1.0), (8.30, 62, 1.02), (8.44, 200, 1.0))):
        tilt = radians(rng.uniform(20, 30))
        out = cos(radians(roll)) * np.array([*side, 0]) + sin(radians(roll)) * up
        way3 = np.array([*way, fit[0]]) * cos(tilt) + out * sin(tilt)
        base = np.array([*(a + way * along), fit[1] + fit[0] * along])
        if way3[2] < 0:
            way3[2] = 0.02
        branch(part, 400 + k, base, way3, length, 0.09, 22, 40, age=0.7, fallen=True)
    finish(to_object(part, "tronco", "column", "tronco", smooth=True, density=1.7), part, 14000)


def chunk(relief):
    """Trozo suelto con la cara cortada: anillos, y galerías de unos 7 milímetros hundidas de verdad."""
    q = P.CHUNK
    x, y = q["at"]
    rng = np.random.default_rng(61)
    s = Stem(91, q["length"], q["wide"], tip=0.95, flare=0.0, cracks=2, folds=0.8, zones=9.0, bend=0.02, ribs=5, age=0.75, fallen=True)
    n = 72
    grid, tint, T, Z = s.skin(n, 44, sink=0.0, close=False)
    grid, tint, T, Z = grid[1:], tint[1:], T[1:], Z[1:]
    far = np.array([0.035 * np.sin(T[0] * 2 + 1) + 0.02 * np.sin(T[0] * 5)])
    grid[..., 2] -= ss(0.16, 0.0, Z) * (0.05 + far[0])[None, :]
    turn = radians(q["turn"])
    r = q["wide"] / 2
    way = np.array([cos(turn), -sin(turn), 0.045])
    way /= np.linalg.norm(way)
    base = np.array([x, y, float(relief.height(x, y)) + r * 0.80]) - way * q["length"] * 0.62
    ax, ay = s.axis(np.array([q["length"]]))
    hull = lay(grid, base, way)
    part = Part()
    shade = np.clip(tint * 1.30, 0, 1.3) * (0.62 + 0.38 * ss(-0.10, 0.06, hull[..., 2:3] - base[2]))
    shell(part, hull, shade, T, Z, 1, (0.5, 0.3))
    cap(part, hull[0][::-1], way * 0.05, (0.40, 0.31, 0.22))
    finish(to_object(part, "trozo", "column", "mordidas", smooth=True, density=4.0), part, 6000)

    # La cara cortada va aparte, con su imagen de anillos y los agujeros abiertos.
    rim = grid[-1][:, :2] - np.array([ax[0], ay[0]])
    holes = [(0.030, 0.026, 0.0035), (-0.046, 0.031, 0.0033), (0.066, -0.020, 0.0036), (-0.018, -0.058, 0.0070), (0.012, 0.078, 0.0034), (-0.078, -0.012, 0.0036), (0.047, 0.066, 0.0031), (0.034, -0.062, 0.0035), (-0.060, 0.070, 0.0034), (0.087, 0.030, 0.0032), (-0.030, 0.000, 0.0036), (-0.008, -0.090, 0.0031)]
    points, edges, rings = [*map(tuple, rim)], [(i, (i + 1) % n) for i in range(n)], []
    for hx, hy, hr in holes:
        k, b = 14, len(points)
        wob = 1 + 0.10 * np.sin(np.arange(k) / k * tau * 2 + hx * 90)
        points += [(hx + hr * w * cos(t), hy + hr * w * sin(t)) for t, w in zip(np.arange(k) / k * tau, wob)]
        edges += [(b + i, b + (i + 1) % k) for i in range(k)]
        rings.append((b, k))
    fill = [(rr * cos(t), rr * sin(t)) for rr in (0.02, 0.045, 0.07, 0.095, 0.115) for t in np.arange(int(rr * 380)) / int(rr * 380) * tau + rr * 40]
    fill = [p for p in fill if np.hypot(*p) < 0.9 * np.interp(np.arctan2(p[1], p[0]) % tau, np.arctan2(rim[:, 1], rim[:, 0]).astype(float) % tau, np.hypot(*rim.T), period=tau) and all(np.hypot(p[0] - hx, p[1] - hy) > hr * 1.7 for hx, hy, hr in holes)]
    v2, _, faces, *_ = delaunay_2d_cdt([Vector(p) for p in points + fill], edges, [], 0, 1e-6)
    v2 = np.array([tuple(p) for p in v2])
    middle = v2[np.array(faces)].mean(1)
    inside = np.array([all(np.hypot(mx - hx, my - hy) > hr * 0.90 for hx, hy, hr in holes) and np.hypot(mx, my) < 1.02 * np.interp(np.arctan2(my, mx) % tau, np.arctan2(rim[:, 1], rim[:, 0]) % tau, np.hypot(*rim.T), period=tau) for mx, my in middle])
    faces = [f for f, ok in zip(faces, inside) if ok]
    rough = 0.0022 * np.sin(v2[:, 0] * 70 + 1) * np.cos(v2[:, 1] * 55) + rng.normal(0, 0.0004, len(v2))
    rough[:len(rim)] = 0
    L = q["length"]
    to3 = lambda p, z: lay(np.c_[p[:, 0] + ax[0], p[:, 1] + ay[0], z], base, way)  # noqa: E731
    face = Part()
    tile = TILES["inner"]
    pick = lambda p: np.asarray(p) + tile / 2  # noqa: E731
    v3 = to3(v2, L + rough)
    normal = np.cross(v3[faces[0][1]] - v3[faces[0][0]], v3[faces[0][2]] - v3[faces[0][0]]) @ way
    faces = [tuple(f) if normal > 0 else tuple(reversed(f)) for f in faces]
    damp = 0.72 + 0.28 * ss(-0.12, -0.02, v3[:, 2] - base[2])  # abajo, mojado
    face.add(v3, faces, [tuple(np.array([1.12, 1.06, 1.0]) * damp[list(f)].mean()) for f in faces], [pick(v2[list(f)]) for f in faces])
    for (b, k), (hx, hy, hr) in zip(rings, holes):
        way_in = np.array([rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35)])
        deep = 0.030 if hr < 0.005 else 0.016
        loop = np.array(points[b:b + k])
        tube = [to3(loop + way_in * d + (loop - [hx, hy]) * (0.25 * sin(d * 160) if hr < 0.005 else 0.3 * d / deep), np.full(k, L - d)) for d in np.linspace(0, deep, 5)]
        dark = np.linspace(0.62, 0.20, 4)
        face.sheet(tube, [[(0.60 * d, 0.46 * d, 0.34 * d)] * k for d in dark], closed=True)
        face.add(tube[-1], [tuple(range(k))], (0.08, 0.06, 0.045))
        if hr > 0.005:  # ensanche con excrementos, en bolitas
            for _ in range(16):
                p = np.array([[hx, hy]]) + rng.uniform(-0.0048, 0.0048, (1, 2))
                face.blob(to3(p, np.array([L - rng.uniform(0.006, 0.013)]))[0], rng.uniform(0.0009, 0.0014), 0.15, int(rng.integers(99)), srgb(74, 52, 34), 3, 5)
    to_object(face, "corte-mordido", "inner", "mordidas", smooth=False, density=9.0, holes=True)


def cast(relief):
    """Molde de arenisca de casi 1,3 metros, medio hundido en la orilla."""
    q = P.CAST
    x, y = q["at"]
    s = Stem(131, q["length"], q["wide"], tip=0.86, flare=0.0, cracks=3, folds=1.3, zones=9.0, bend=0.05, ribs=5, fallen=True)
    grid, tint, T, Z = s.skin(56, 90, sink=0.0, close=False)
    grid, T, Z = grid[1:], T[1:], Z[1:]
    for end, way in ((0, -1), (-1, 1)):
        jag = 0.03 * np.sin(T[0] * 2 + 3 * end) + 0.02 * np.sin(T[0] * 5 + 1)
        grid[..., 2] += (ss(0.2, 0, Z) if end == 0 else ss(q["length"] - 0.2, q["length"], Z)) * jag[None, :] * way
    turn = radians(q["turn"])
    way = np.array([cos(turn), sin(turn), 0.0])
    ends = [float(relief.height(*(np.array([x, y]) + way[:2] * d))) for d in (-0.6, 0.6)]
    way[2] = (ends[1] - ends[0]) / 1.2
    base = np.array([x, y, np.mean(ends) + 0.035]) - way * q["length"] / 2
    solid = lay(grid, base, way)
    part = Part()
    c = np.array(srgb(196, 150, 112)) * (1 + 0.20 * s.patch(T, Z * 1.5) - 0.18 * ss(0.2, 1, s.stain(T, Z)))[..., None]
    shell(part, solid, np.clip(c, 0.02, 1), T, Z, 1)
    for ring, push in ((solid[0][::-1], way * 0.02), (solid[-1], -way * 0.02)):
        cap(part, ring, push, tuple(np.array(srgb(188, 140, 104)) * 0.9))
    finish(to_object(part, "molde", "plain", "tronco-rhynie", smooth=True, density=3.0), part, 3600)


# --- Rincones de cerca ----------------------------------------------------------------------------
EVEN = 0.34  # claridad media de «soil» y «grit»: su color lo pone cada parche


def ground_tone(x, y, cache={}):  # noqa: B006
    """Color del suelo pintado en cada punto, para que un parche empiece donde el suelo acaba."""
    if not cache:
        cache["map"] = np.load(DATA / "tone-evidencia.npy").astype(np.float32)
    m = cache["map"]
    n = m.shape[0]
    i, j = (np.clip((np.asarray(q) / (2 * P.HALF) + 0.5) * n - 0.5, 0, n - 1.001) for q in (P.CENTER[1] - np.asarray(y), np.asarray(x) - P.CENTER[0]))
    i0, j0 = i.astype(int), j.astype(int)
    a, b = (i - i0)[..., None], (j - j0)[..., None]
    return (m[i0, j0] * (1 - a) + m[i0 + 1, j0] * a) * (1 - b) + (m[i0, j0 + 1] * (1 - a) + m[i0 + 1, j0 + 1] * a) * b


SPOTS = {}  # sitios que se miran de cerca, para los encuadres y las marcas
OPEN = 0.84  # hasta dónde llega el hueco del terreno, en partes del parche


def outline(at, half, turn=0.0, n=44):
    """Contorno del hueco que se abre en el terreno para meter un parche: redondo o rectangular."""
    t = np.arange(n) / n * tau
    if np.isscalar(half):
        u, v = half * OPEN * np.cos(t), half * OPEN * np.sin(t)
    else:
        k = OPEN / np.maximum(np.abs(np.cos(t)), np.abs(np.sin(t)))
        u, v = half[0] * k * np.cos(t), half[1] * k * np.sin(t)
    return np.c_[at[0] + u * cos(turn) - v * sin(turn), at[1] + u * sin(turn) + v * cos(turn)]


def holes(relief):
    """Los huecos de todos los parches, como los pide `terrain`."""
    rings = [outline(at, half) for at, half in P.CORNERS.values()] + [outline(P.TRACKS["at"], P.TRACKS["half"], radians(P.TRACKS["turn"]))]
    points, sides = [], []
    for ring in rings:
        k, n = len(points), len(ring)
        points += [(x, y, float(relief.height(x, y))) for x, y in ring]
        sides += [(k + i, k + (i + 1) % n) for i in range(n)]
    return np.array(points), np.array(sides), 0.05


def patch(name, piece, relief, at, half, high, mat, density, faces, tone, step=0.004, turn=0.0, uv_scale=1.0, level=None, inner=(0.45, 0.78), frayed=0.0):
    """Parche de suelo con relieve propio, en un hueco del terreno. `high(x, y)` da su altura en metros sobre `level`.

    Hacia el borde toma la altura y el color del suelo pintado y acaba justo en el contorno del hueco, así que no se ve dónde empieza.
    `tone(x, y)` es su color de dentro; `inner`, entre qué partes del radio pasa de uno a otro.
    """
    hx, hy = (half, half) if np.isscalar(half) else half
    u, v = np.meshgrid(np.arange(-hx, hx + step / 2, step), np.arange(-hy, hy + step / 2, step))
    edge = np.hypot(u / hx, v / hy) if np.isscalar(half) else np.maximum(np.abs(u / hx), np.abs(v / hy))
    c, s = cos(turn), sin(turn)
    x, y = at[0] + u * c - v * s, at[1] + u * s + v * c
    k = ss(0.62, OPEN - 0.03, edge)
    z = (level + high(u, v)) * (1 - k) + (relief.height(x, y) + 0.0006) * k
    keep = edge <= OPEN + 0.4 * step / min(hx, hy)
    m, n = u.shape
    ids = np.full(u.shape, -1)
    ids[keep] = np.arange(keep.sum())
    i, j = np.meshgrid(np.arange(m - 1), np.arange(n - 1), indexing="ij")
    q = np.stack([ids[i, j], ids[i, j + 1], ids[i + 1, j + 1], ids[i + 1, j]], -1).reshape(-1, 4)
    q = q[(q >= 0).all(1)]
    points = np.c_[x[keep], y[keep], z[keep]]
    flat = np.c_[u[keep], v[keep]]
    w = edge[keep]
    sides = np.sort(np.concatenate([q[:, [a, (a + 1) % 4]] for a in range(4)]), 1)
    pairs, times = np.unique(sides, axis=0, return_counts=True)
    rim = np.unique(pairs[times == 1])  # el borde, llevado al contorno
    flat[rim] *= (OPEN / w[rim])[:, None]
    points[rim, 0], points[rim, 1] = at[0] + flat[rim, 0] * c - flat[rim, 1] * s, at[1] + flat[rim, 0] * s + flat[rim, 1] * c
    points[rim, 2], w[rim] = relief.height(points[rim, 0], points[rim, 1]) + 0.0006, OPEN
    if frayed:  # el paso de un color a otro, a jirones
        w = w + frayed * bumps(97, [(0.5 * min(hx, hy), 1.0), (0.2 * min(hx, hy), 0.7)])(flat[:, 0], flat[:, 1])
    w = ss(*inner, w)[:, None]
    c = (tone(flat[:, 0], flat[:, 1]) * (1 - w) + ground_tone(points[:, 0], points[:, 1]) * w) / EVEN
    part = Part().add(points, q.tolist(), np.clip(c, 0, 1)[q].mean(1).tolist(), (flat * uv_scale)[q])
    lit(part, flat[q])
    ob = to_object(part, name, mat, piece, smooth=True, density=density)
    wrap(ob, part)
    return soften(slim(ob, faces))


def bumps(seed, sizes):
    """Relieve de terrones: suma de ruido suave a varias escalas. `sizes` son pares (metros de ancho, metros de alto)."""
    rng = np.random.default_rng(seed)
    waves = []
    for wide, tall in sizes:
        for _ in range(9):
            a, k = rng.uniform(0, tau), tau / wide * rng.uniform(0.6, 1.5)
            waves.append((tall / 2.2, k * cos(a), k * sin(a), rng.uniform(0, tau)))
    return lambda x, y: sum(t * np.sin(kx * x + ky * y + f + 0.8 * np.sin(ky * x * 0.6 - kx * y * 0.5)) for t, kx, ky, f in waves)


def tracks(relief):
    """Rastro de muchas patas en arena mojada: dos hileras de huellas y, encima, otro rastro menor que lo cruza."""
    q = P.TRACKS
    ground = bumps(3, [(0.5, 0.003), (0.16, 0.0014)])
    level = float(relief.height(*q["at"])) + 0.002
    SPOTS["huellas"] = (*q["at"], level)
    rng = np.random.default_rng(17)

    def trail(x0, bend, wide, pitch, foot, deep, slant):
        prints = []
        for k in range(int(1.5 / pitch)):
            s = -0.75 + k * pitch
            cx, cy = s, x0 + bend * np.sin(s * 3.1)
            t = np.arctan(bend * 3.1 * np.cos(s * 3.1))
            for side in (-1, 1):
                a = t + side * slant
                ox, oy = -sin(t) * side * wide / 2, cos(t) * side * wide / 2
                prints.append((cx + ox + rng.normal(0, pitch * 0.08) + side * pitch * 0.25, cy + oy + rng.normal(0, 0.0012), a, foot * rng.uniform(0.85, 1.15), deep * rng.uniform(0.7, 1.1)))
        return prints

    marks = trail(-0.02, 0.055, 0.046, 0.0140, 0.0070, 0.0046, 0.9)
    small = [(-y * 0.95 + 0.17, x * 0.95 + 0.02, a + pi / 2, f, d) for x, y, a, f, d in trail(0.0, 0.03, 0.019, 0.0085, 0.0034, 0.0022, 0.8)]

    def high(u, v):
        z = ground(u, v) + 0.0011 * np.sin((v * 0.86 + u * 0.5) * tau / 0.055 + 1.2 * np.sin(u * 9) + 0.7 * np.sin(v * 23))
        for x, y, a, foot, deep in marks + small:
            near = (np.abs(u - x) < 0.03) & (np.abs(v - y) < 0.03)
            if near.any():
                p, r = (u[near] - x) * cos(a) + (v[near] - y) * sin(a), -(u[near] - x) * sin(a) + (v[near] - y) * cos(a)
                d = np.hypot(p / (foot * 1.0), r / (foot * 0.52))
                z[near] += -deep * np.exp(-(d**2) * 1.1) + 0.32 * deep * np.exp(-((d - 1.75) ** 2) * 3.2)
        return z

    def tone(u, v):
        k, s = cos(radians(q["turn"])), sin(radians(q["turn"]))
        c = ground_tone(q["at"][0] + u * k - v * s, q["at"][1] + u * s + v * k) * (1 + 0.05 * ground(u, v) / 0.003)[:, None]
        for x, y, a, foot, deep in marks + small:
            d = np.hypot(u - x, v - y) / foot
            c *= (1 - 0.45 * np.exp(-(d**2)))[:, None]
        return c

    patch("huellas", "huellas", relief, q["at"], q["half"], high, "grit", 5.0, 10000, tone, step=0.0034, turn=radians(q["turn"]), uv_scale=0.62, level=level, inner=(0.38, 0.80), frayed=0.16)


def fragment(relief):
    """El trozo de 6,9 por 5,6 centímetros, cortado, dentro de una piedra de sílice partida a golpes."""
    x, y = P.FRAGMENT
    level = float(relief.height(x, y)) - 0.012
    rng = np.random.default_rng(21)
    # Una piedra de caras planas: la envoltura de unos pocos puntos, con el corte liso arriba.
    top, wide = 0.050, np.array([0.056, 0.047])
    a = np.arange(11) / 11 * tau + rng.uniform(-0.16, 0.16, 11)
    ring = lambda k, z: np.c_[np.cos(a) * wide[0] * k, np.sin(a) * wide[1] * k, z]  # noqa: E731
    lid = ring(rng.uniform(0.86, 1.04, 11), np.full(11, top))
    belly = ring(rng.uniform(1.04, 1.24, 11), rng.uniform(0.012, 0.034, 11))
    foot = ring(rng.uniform(0.95, 1.15, 11), np.full(11, -0.012))
    mesh = bpy.data.meshes.new("piedra")
    from bmesh import new, ops

    bm = new()
    for q in np.vstack([lid, belly, foot]):
        bm.verts.new(q)
    ops.convex_hull(bm, input=bm.verts)
    ops.dissolve_limit(bm, angle_limit=radians(4), verts=bm.verts, edges=bm.edges)
    ops.bevel(bm, geom=[e for e in bm.edges if e.is_manifold], offset=0.0014, segments=2, affect="EDGES", profile=0.6)
    ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    v = np.array([q.co for q in mesh.vertices])
    faces = [list(q.vertices) for q in mesh.polygons]
    normal = np.array([q.normal for q in mesh.polygons])
    bpy.data.meshes.remove(mesh)
    # El corte cae en el centro de la imagen; los costados, en la franja donde solo hay roca.
    tile = TILES["chert"]
    uv, tone = [], []
    for f, n in zip(faces, normal):
        q = v[f]
        if n[2] > 0.92:
            uv.append(q[:, :2] + tile / 2)
            tone.append((1.0, 1.0, 1.0))
        else:
            side = np.array([-n[1], n[0]]) / (np.hypot(n[0], n[1]) or 1)
            uv.append(np.c_[q[:, :2] @ side + 0.02 * round(float(np.arctan2(n[1], n[0]) * 3)), q[:, 2] * 0.9 - 0.024])
            tone.append(tuple(np.array([0.86, 0.80, 0.70]) * (0.70 + 0.30 * float(ss(0.0, 0.022, q[:, 2].mean())))))
    # Se inclina hacia quien mira.
    tip, way = radians(11), radians(LOOK)
    axis = np.array([cos(way), -sin(way), 0.0])
    v = v * cos(tip) + np.cross(axis, v) * -sin(tip) + np.outer(v @ axis, axis) * (1 - cos(tip))
    turn = radians(24)
    v = np.c_[v[:, 0] * cos(turn) - v[:, 1] * sin(turn) + x, v[:, 0] * sin(turn) + v[:, 1] * cos(turn) + y, v[:, 2] + level]
    part = Part().add(v, faces, tone, uv)
    to_object(part, "fragmento", "chert", "fragmento", smooth=False, density=22.0)
    SPOTS["fragmento"] = (x, y, level + top + 0.004)


# --- Animales quietos y lo que tienen alrededor -------------------------------------------------------
DEAD = [srgb(126, 98, 60), srgb(94, 72, 46), srgb(146, 120, 78), srgb(70, 56, 40), srgb(98, 100, 52)]


class Corner:
    """Rincón llano con su propio suelo: sabe a qué altura queda cada punto."""

    def __init__(self, relief, name, high):
        (self.x, self.y), self.half = P.CORNERS[name]
        self.relief, self.level, self.high, self.name = relief, float(relief.height(self.x, self.y)), high, name
        SPOTS[name] = self.at(0.0, 0.0)

    def z(self, u, v):
        k = float(ss(0.62, OPEN - 0.03, np.hypot(u, v) / self.half))
        return (self.level + float(self.high(np.array([[u]]), np.array([[v]]))[0, 0])) * (1 - k) + (float(self.relief.height(self.x + u, self.y + v)) + 0.003) * k

    def at(self, u, v, up=0.0):
        return (self.x + u, self.y + v, self.z(u, v) + up)

    def ground(self, piece, mat, density, faces, step, uv, tone, **more):
        patch(f"rincon-{self.name}", piece, self.relief, (self.x, self.y), self.half, self.high, mat, density, faces, tone, step=step, uv_scale=uv, level=self.level, frayed=0.10, **more)

    def fallen(self, piece, count, seed, thick, long, density, avoid=()):
        """Tallos muertos tumbados que siguen el relieve; algunos acaban en horquilla, como los de Rhynie."""
        rng, part = np.random.default_rng(seed), Part()
        done = 0
        while done < count:
            u, v = rng.uniform(-0.82, 0.82, 2) * self.half
            size, r, t, b = rng.uniform(*long), rng.uniform(*thick) / 2, rng.uniform(0, tau), rng.normal(0, 0.4)
            tone = np.array(DEAD[rng.integers(5)]) * rng.uniform(0.8, 1.15)
            s = np.linspace(-0.5, 0.5, 7)
            line = np.c_[u + size * s * np.cos(t + b * s), v + size * s * np.sin(t + b * s)]
            wide = np.linspace(-0.5, 0.85, 14)[:, None]  # con sitio para la horquilla
            if np.hypot(u, v) > 0.80 * self.half or any((np.hypot(*(line[3] + (line[-1] - line[0]) * wide - (a, c)).T) < q).any() for a, c, q in avoid):
                continue
            done += 1
            lift = r * rng.uniform(0.75, 1.0) + rng.choice([0, 0, 1.6 * r])
            path = [np.array([*self.at(a, c)[:2], self.z(a, c) + lift + rng.normal(0, 0.1 * r)]) for a, c in line]
            part.tube(path, r * np.linspace(1, 0.85, 7), 6, tuple(tone))
            if rng.random() < 0.45:
                d = path[-1] - path[-2]
                a0 = np.arctan2(d[1], d[0])
                for q in (-1, 1):
                    a1, far = a0 + q * rng.uniform(0.25, 0.5), size * rng.uniform(0.18, 0.35)
                    ends = [path[-1] + np.array([cos(a1), sin(a1), 0]) * far * k for k in (0, 0.5, 1)]
                    ends = [np.array([e[0], e[1], self.z(e[0] - self.x, e[1] - self.y) + lift * (1 - 0.3 * k)]) for k, e in enumerate(ends)]
                    part.tube(ends, r * np.linspace(0.8, 0.55, 3), 5, tuple(tone))
        to_object(part, f"tallos-{self.name}", "plain", piece, smooth=True, density=density)

    def grains(self, piece, count, seed, size, spread, density, avoid=()):
        """Granos de arena de verdad, medio hundidos."""
        rng, part = np.random.default_rng(seed), Part()
        tones = [srgb(140, 118, 88), srgb(164, 146, 116), srgb(108, 88, 66), srgb(178, 166, 142), srgb(84, 72, 58), srgb(150, 104, 74)]
        for k in range(count):
            u, v = rng.normal(0, spread, 2)
            s = rng.uniform(*size) / 2
            if np.hypot(u, v) > 0.85 * self.half or any(np.hypot(u - a, v - b) < r + s for a, b, r in avoid):
                continue
            c = np.array(tones[rng.integers(6)]) * rng.uniform(0.45, 0.80)
            part.blob(self.at(u, v, s * rng.uniform(-0.1, 0.45)), (s, s * rng.uniform(0.7, 1), s * rng.uniform(0.6, 0.9)), 0.16, seed + k, tuple(c), 7, 11)
        to_object(part, f"granos-{self.name}", "plain", piece, smooth=True, density=density)


def still(part, name, piece, at, turn, density):
    """Animal quieto: obra con su sombra calculada."""
    to_object(Part().join(part, at, turn), name, "plain", piece, smooth=True, density=density)


def lane(cx, cy, first=0.030):
    """Sitio despejado alrededor de un animal: hacia quien mira y hacia el sol no hay nada que lo tape."""
    out = [(cx, cy, first)]
    sun = radians(P.VERSIONS["evidencia"]["LIGHT"]["azimuth"])
    for way in (radians(LOOK), sun, (radians(LOOK) + sun) / 2):
        out += [(cx + far * sin(way), cy + far * cos(way), 0.55 * first + 0.18 * far) for far in (0.05, 0.09, 0.14, 0.20)]
    return out


LOOK = 140  # rumbo desde el que se mira cada rincón


def corners(relief):
    """Los cinco sitios para mirar a un palmo. Cada animal va suelto, para no perder precisión al guardarlo."""
    import life as L

    soft = bumps(31, [(0.22, 0.0050), (0.09, 0.0026), (0.035, 0.0012), (0.014, 0.0005)])

    def mud(seed, a=(92, 74, 54), b=(62, 56, 36), c=(74, 82, 40)):
        """Barro pardo con manchas oscuras y algo de verdín."""
        one, two = bumps(seed, [(0.13, 1.0), (0.045, 0.6)]), bumps(seed + 50, [(0.09, 1.0), (0.03, 0.7)])
        a, b, c = (np.array(srgb(*q)) for q in (a, b, c))

        def tone(u, v):
            k, g = ss(-0.6, 0.9, one(u, v))[:, None], ss(0.25, 1.2, two(u, v))[:, None]
            return (a * (1 - k) + b * k) * (1 - 0.7 * g) + c * 0.7 * g

        return tone

    c = Corner(relief, "aracnidos", soft)
    c.ground("suelo", "soil", 7.0, 4000, 0.0045, 1.0, mud(1))
    c.fallen("suelo", 24, 5, (0.0014, 0.0034), (0.04, 0.16), 15.0, avoid=[*lane(0.0, 0.0), (-0.020, 0.024, 0.024), (-0.15, 0.10, 0.03), (0.075, -0.02, 0.05)])
    still(L.trigonotarbid(0.0042, 5), "aracnido-0", "aracnidos", c.at(0.0, 0.0), -28, 110)
    still(L.trigonotarbid(0.017, 9, True, (112, 78, 52), (60, 40, 30)), "aracnido-1", "aracnidos", c.at(-0.020, 0.024), -66, 70)
    still(L.trigonotarbid(0.0032, 12), "aracnido-2", "aracnidos", c.at(0.0115, 0.0105), -118, 110)
    SPOTS["aracnidos"] = c.at(-0.006, 0.009)

    c = Corner(relief, "opilion", lambda u, v: 1.2 * soft(u + 3.1, v - 1.7))
    c.ground("suelo", "soil", 7.0, 4000, 0.0050, 1.0, mud(2, (100, 82, 60)))
    c.fallen("suelo", 24, 15, (0.0016, 0.0042), (0.05, 0.20), 15.0, avoid=[*lane(0.0, 0.0, 0.040), (0.09, 0.04, 0.05)])
    still(L.harvestman(0.0062, 2), "opilion-0", "opilion", c.at(0.0, 0.0), -48, 80)

    c = Corner(relief, "ciempies", lambda u, v: 1.1 * soft(u - 2.3, v + 4.4) * (1 - 0.75 * ss(0.125, 0.075, np.hypot(u - 0.11, v - 0.05))))  # llano por donde anda el otro
    c.ground("suelo", "soil", 7.0, 4000, 0.0045, 1.0, mud(3))
    c.fallen("suelo", 22, 25, (0.0014, 0.0038), (0.05, 0.18), 15.0, avoid=[*lane(0.0, 0.0, 0.034), (0.11, 0.05, 0.05)])
    still(L.centipede(0.036, 6), "ciempies-0", "ciempies", c.at(0.0, 0.0), -36, 60)

    c = Corner(relief, "fragmento", lambda u, v: 0.9 * soft(u + 5.5, v + 0.8))
    c.ground("suelo", "soil", 6.0, 3000, 0.0050, 1.0, mud(4))
    c.fallen("suelo", 16, 35, (0.0016, 0.0036), (0.05, 0.15), 13.0, avoid=lane(0.0, 0.0, 0.070))

    fine = bumps(41, [(0.10, 0.0030), (0.030, 0.0011), (0.010, 0.00045), (0.004, 0.00016)])
    c = Corner(relief, "colembolos", fine)
    c.ground("colembolos", "grit", 14.0, 6500, 0.0020, 1.0, mud(6, (112, 94, 72), (84, 72, 54), (80, 84, 46)))
    c.fallen("colembolos", 7, 45, (0.0012, 0.0022), (0.04, 0.10), 30.0, avoid=[*lane(0.0, 0.0, 0.016), (-0.016, 0.010, 0.016)])
    c.grains("colembolos", 42, 46, (0.0005, 0.0013), 0.010, 100.0, avoid=[(0.0, 0.0, 0.0012), (0.0030, 0.0016, 0.0011)])
    still(L.springtail(0.0017, 6), "colembolo-0", "colembolos", c.at(0.0, 0.0), -30, 320)
    still(L.springtail(0.0013, 8), "colembolo-1", "colembolos", c.at(0.0030, 0.0016), -95, 320)
    still(L.mite(0.00045, 4), "acaro-0", "colembolos", c.at(-0.0016, -0.0012), -10, 500)

    # Restos que flotan en el bajío de los camarones: tallos muertos y cápsulas de esporas.
    rng, part = np.random.default_rng(61), Part()
    (x, y), level = P.SHRIMP, P.POND["level"]
    for k in range(13):
        a, far, b = rng.uniform(0, tau), rng.uniform(0.022, 0.13), rng.uniform(0, tau)
        size, r, curl = rng.uniform(0.025, 0.085), rng.uniform(0.0005, 0.0013), rng.normal(0, 0.6)
        s = np.linspace(-0.5, 0.5, 8)
        line = np.c_[x + far * cos(a) + size * s * np.cos(b + curl * s), y + far * sin(a) + size * s * np.sin(b + curl * s), np.full(8, level + 0.25 * r)]
        if np.hypot(line[:, 0] - x, line[:, 1] - y).min() > 0.012:
            part.tube(line, r * np.linspace(1, 0.7, 8), 8, tuple(np.array(DEAD[rng.integers(5)]) * rng.uniform(0.8, 1.2)))
    for k in range(26):
        a, far, r = rng.uniform(0, tau), 0.10 * rng.uniform(0.1, 1) ** 0.6, rng.uniform(0.0004, 0.0012)
        part.blob((x + far * cos(a), y + far * sin(a), level + 0.2 * r), (r, r * rng.uniform(0.6, 1), r * 0.6), 0.1, k, srgb(158, 104, 52), 5, 9)
    to_object(part, "flotantes", "plain", "laguna", smooth=True, density=30.0)
