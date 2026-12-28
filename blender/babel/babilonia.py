"""La Babilonia de Nabucodonosor II: torre, recinto, templos, palacios, casas excavadas, murallas, muelle, puente y calles.

Cada edificio excavado sale de su plano y se levanta en dos partes: los muros bajos, que es lo hallado, y lo alto,
que completamos. Al separar en la página, la ciudad queda como una excavación. Los planos están en `planta.json` y
`calles.py`; las medidas de la torre, en `plan.py`.
"""

from math import cos, hypot, radians, sin

import numpy as np
import bmesh
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

import calles as C
import plan as P
import torre as T
from comun.shapes import Part, resample, shade, srgb, to_object

DARK = srgb(26, 21, 18)
WOOD = srgb(112, 82, 54)
MUD, LIME, BRICK = (1.0, 0.96, 0.90), (1.0, 0.99, 0.96), (1.04, 0.98, 0.92)


# --- Contornos --------------------------------------------------------------------------------------------
def area(ring):
    x, y = np.asarray(ring, float).T
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def ccw(ring):
    p = np.asarray(ring, float)
    return p if area(p) > 0 else p[::-1]


def cw(ring):
    return ccw(ring)[::-1]


def inset(ring, by):
    """Corre un contorno `by` metros hacia la izquierda de su marcha: hacia dentro si gira al revés que el reloj."""
    p = np.asarray(ring, float)
    d = np.roll(p, -1, 0) - p
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    n = np.c_[-d[:, 1], d[:, 0]]
    m = n + np.roll(n, 1, 0)
    m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)
    return p + m * (by / np.maximum((m * n).sum(1), 0.5))[:, None]


def cover(rings):
    """Triángulos del primer contorno sin los demás. Devuelve los puntos y las caras.

    Los contornos calcados a veces se cruzan: así cada sitio lleva una sola cara, y no dos que parpadean.
    """
    rings = [ccw(r) for r in rings]
    start = np.cumsum([0, *map(len, rings)])
    loops = [list(range(a, b)) for a, b in zip(start, start[1:])]
    v, _, f, _, _, of = delaunay_2d_cdt([Vector(q) for q in np.vstack(rings).tolist()], [], loops, 1, 1e-3)
    p = np.array([tuple(q) for q in v])
    faces = [tuple(q) for q, k in zip(f, of) if list(k) == [0] and abs(area(p[list(q)])) > 1e-4]
    return p, [q if area(p[list(q)]) > 0 else q[::-1] for q in faces]


def cap(part, rings, z, color, cell=52.0):
    """Tapa plana de un contorno con huecos. `color` es un tono o una función de (este, norte).

    Las grandes van a trozos: con un patio en medio, la tapa entera ocuparía en la imagen de luz el sitio del patio.
    """
    p, faces = cover(rings)
    if not faces:
        return
    box = np.ptp(p, axis=0)
    if box.max() < 1.6 * cell or sum(area(p[list(f)]) for f in faces) > 0.62 * box[0] * box[1]:
        colors = [color(*p[list(f)].mean(0)) for f in faces] if callable(color) else color
        part.add(np.c_[p, np.full(len(p), z)], faces, colors)
        return
    bm = bmesh.new()
    v = [bm.verts.new((*q, 0.0)) for q in p]
    for f in faces:
        bm.faces.new([v[i] for i in f])
    c, s = cos(radians(P.TURN)), sin(radians(P.TURN))
    for n in ((c, s), (-s, c)):
        run = p @ np.array(n)
        for k in range(int(np.floor(run.min() / cell)) + 1, int(np.ceil(run.max() / cell))):
            bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], dist=0.01, plane_co=(n[0] * k * cell, n[1] * k * cell, 0.0), plane_no=(*n, 0.0))
    def cell_of(f):
        q = f.calc_center_median()
        return int(np.floor((q.x * c + q.y * s) / cell)), int(np.floor((-q.x * s + q.y * c) / cell))

    inside_cell = [e for e in bm.edges if len(e.link_faces) == 2 and cell_of(e.link_faces[0]) == cell_of(e.link_faces[1])]
    bmesh.ops.dissolve_limit(bm, angle_limit=0.02, verts=[], edges=inside_cell, use_dissolve_boundaries=False)
    cells = {}
    for f in bm.faces:
        cells.setdefault(cell_of(f), []).append([(w.co.x, w.co.y) for w in f.verts])
    bm.free()
    for group in cells.values():
        ids, faces = {}, []
        for f in group:
            faces.append(tuple(ids.setdefault((round(x, 3), round(y, 3)), len(ids)) for x, y in f))
        faces = [f if area(np.array(q)) > 0 else f[::-1] for f, q in zip(faces, group)]
        colors = [color(*np.mean(q, 0)) for q in group] if callable(color) else color
        part.apart = [*getattr(part, "apart", []), (part.count, part.count + len(ids))]
        part.add([(*q, z) for q in ids], faces, colors)


def weld(part):
    """La misma pieza con un solo punto donde se tocan dos paños. Los trozos sueltos (`apart`) no se pegan entre sí."""
    v = np.vstack(part.v)
    group = np.zeros(len(v), np.int64)
    for k, (a, b) in enumerate(getattr(part, "apart", [])):
        group[a:b] = k + 1
    _, first, back = np.unique(np.c_[np.round(v * 100).astype(np.int64), group], axis=0, return_index=True, return_inverse=True)
    out, back = Part(), back.ravel()
    out.v, out.count = [v[first]], len(first)
    for f, c, t in zip(part.f, part.c, part.t):
        g = [int(back[i]) for i in f]
        keep = [i for i in range(len(g)) if g[i] != g[i - 1]]
        if len(keep) > 2:
            out.f.append([g[i] for i in keep])
            out.c.append(c)
            out.t.append(None if t is None else t[keep])
    return out


def soften(ob):
    """Los tonos pasan de un paño al de al lado sin escalón, y la imagen sigue de uno a otro. Así comparten puntos y la obra pesa la mitad."""
    mesh = ob.data
    n = len(mesh.loops)
    vert, start, count = np.empty(n, np.int32), np.empty(len(mesh.polygons), np.int32), np.empty(len(mesh.polygons), np.int32)
    mesh.loops.foreach_get("vertex_index", vert)
    mesh.polygons.foreach_get("loop_start", start)
    mesh.polygons.foreach_get("loop_total", count)
    normal = np.empty(len(count) * 3, np.float32)
    mesh.polygons.foreach_get("normal", normal)
    normal = normal.reshape(-1, 3)
    uv, color = np.empty(n * 2, np.float32), np.empty(n * 4, np.float32)
    tile, paint = mesh.uv_layers["Tile"].data, mesh.color_attributes["Color"].data
    tile.foreach_get("uv", uv)
    paint.foreach_get("color", color)
    uv, color = uv.reshape(-1, 2), color.reshape(-1, 4)
    around = {}
    for f, (a, k) in enumerate(zip(start, count)):
        for i in range(a, a + k):
            around.setdefault(int(vert[i]), []).append((f, i))
    group = np.full(len(count), -1)
    for seed in range(len(count)):
        if group[seed] >= 0:
            continue
        group[seed], stack = seed, [seed]
        while stack:
            f = stack.pop()
            for i in range(start[f], start[f] + count[f]):
                for g, j in around[int(vert[i])]:
                    if group[g] >= 0 or normal[f] @ normal[g] < 0.999:
                        continue
                    jump = np.round(uv[i] - uv[j])
                    if np.abs(uv[i] - uv[j] - jump).max() > 0.01:
                        continue
                    uv[start[g]:start[g] + count[g]] += jump
                    group[g] = seed
                    stack.append(g)
    key = vert.astype(np.int64) * len(count) + np.repeat(group, count)
    _, back = np.unique(key, return_inverse=True)
    total = np.bincount(back)
    color = np.stack([np.bincount(back, color[:, k])[back] / total[back] for k in range(4)], -1)
    tile.foreach_set("uv", uv.astype(np.float32).ravel())
    paint.foreach_set("color", color.astype(np.float32).ravel())
    return len(total)


def tones(seed, base, spread=0.05):
    """Tono de cada paño de un edificio: cambia despacio a lo largo y un poco de uno a otro."""
    rng = np.random.default_rng(seed)
    a, b = rng.uniform(0, 6.28, 2)
    return lambda x, y, k=1.0: tuple(np.array(base) * k * (1 + spread * (0.7 * sin(x / 19 + a) * cos(y / 23 + b) + 0.45 * rng.normal())))


def facade(part, ring, zs, tone, cell=14.0, shades=None, ribs=None, closed=True):
    """Muros a lo largo de un contorno, con el exterior a la derecha de la marcha.

    `zs` son las alturas de cada banda, de abajo arriba. `ribs` pone pilastras en los tramos largos:
    (cada cuántos metros, ancho, saliente, largo mínimo del tramo).
    """
    p = np.asarray(ring, float)
    q = np.roll(p, -1, 0) if closed else p[1:]
    shades = shades or [1.0] * (len(zs) - 1)
    for a, b in zip(p, q):
        long = hypot(*(b - a))
        if long < 0.05:
            continue
        d = (b - a) / long
        n = max(1, round(long / cell))
        for first in range(0, n, 5):  # paños seguidos con los puntos compartidos: pesan la mitad
            m = min(5, n - first)
            at = [a + (b - a) * (first + k) / n for k in range(m + 1)]
            c = [np.array(tone(*(at[k] + at[k + 1]) / 2)) for k in range(m)]
            j = m + 1
            part.add([(*q, z) for z in zs for q in at], [(i * j + k, i * j + k + 1, (i + 1) * j + k + 1, (i + 1) * j + k) for i in range(len(zs) - 1) for k in range(m)],
                     [tuple(c[k] * shades[i]) for i in range(len(zs) - 1) for k in range(m)])
        if ribs and long >= ribs[3]:
            every, wide, deep, _ = ribs
            out = np.array([d[1], -d[0]]) * deep
            m = max(1, round((long - wide - 1.6) / every))
            for k in range(m + 1):  # cada pilastra, de una pieza de abajo arriba
                s = 0.8 + wide / 2 + (long - wide - 1.6) * k / m
                u, w = a + d * (s - wide / 2), a + d * (s + wide / 2)
                c = tone(*(u + w) / 2)
                v = [(*q, z) for z in (zs[0], zs[-1]) for q in (u, u + out, w + out, w)]
                part.add(v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (5, 6, 7, 4)], [tuple(np.array(c) * 1.03)] * 3 + [c])


def parapet(part, ring, z0, z1, thick, tone):
    """La cara de arriba y la de dentro de un pretil. La de fuera es la propia fachada, que sube hasta `z1`."""
    p, i = np.asarray(ring, float), inset(ring, thick)
    for k in range(len(p)):
        a, b, c, d = p[k], p[(k + 1) % len(p)], i[(k + 1) % len(p)], i[k]
        if hypot(*(b - a)) < 0.25:
            continue
        if np.dot(c - d, b - a) <= 0:  # la cara de dentro se cruza: se queda en un punto
            c = d = (c + d) / 2
        n = max(1, round(hypot(*(b - a)) / 14))
        for first in range(0, n, 4):
            m = min(4, n - first)
            out = [a + (b - a) * (first + j) / n for j in range(m + 1)]
            back = [d + (c - d) * (first + j) / n for j in range(m + 1)]
            t = [np.array(tone(*out[j])) for j in range(m)]
            part.add([(*q, z1) for q in out] + [(*q, z1) for q in back], [(j, j + 1, m + 2 + j, m + 1 + j) for j in range(m)], [tuple(q * 1.04) for q in t])
            part.add([(*q, z0) for q in back] + [(*q, z1) for q in back], [(j + 1, j, m + 1 + j, m + 2 + j) for j in range(m)], [tuple(q * 0.92) for q in t])


def raised(walls, roofs, ring, z0, high, tone, lip=0.6, thick=0.6):
    """Un cuerpo que sobresale por encima de una azotea."""
    r = ccw(ring)
    facade(walls, r, [z0 - 0.1, z0 + high + lip], tone)
    parapet(walls, r, z0 + high, z0 + high + lip, thick, tone)
    cap(roofs, [r], z0 + high, tone)


def door(part, dark, at, turn, wide, high, z, tone, deep=0.7, steps=2):
    """Puerta con marco escalonado. `turn` es hacia dónde mira, en grados desde el este."""
    a = radians(turn)
    out, side = np.array([cos(a), sin(a)]), np.array([-sin(a), cos(a)])
    p = np.asarray(at, float)
    for k in range(steps):
        far, w = deep * (steps - k) / steps, 0.55
        for q in (-1, 1):
            c = p + side * q * (wide / 2 + w * (steps - k - 0.5))
            part.box((*(c + out * far / 2), z - 0.3), (far, w, high + 0.3 + w * (steps - k)), turn, 1, tone(*c, 1.04))
        c = p + out * far / 2
        part.box((*c, z + high + w * (steps - k - 1)), (far, wide + 2 * w * (steps - k - 1), w), turn, 1, tone(*c, 1.02), bottom=True)
    s, q = side * wide / 2, p + out * 0.05
    dark.add([(*(q - s), z), (*(q + s), z), (*(q + s), z + high), (*(q - s), z + high)], [(0, 1, 2, 3)], DARK)


# --- Lo que se calcó, puesto en limpio donde el plano es un dibujo de pozos y túneles -----------------------------
def frame(cx, cy, turn):
    c, s = cos(radians(turn)), sin(radians(turn))
    return lambda u, v: (cx + u * c - v * s, cy + u * s + v * c)


ESAGIL = {"at": (28.6, -314.2), "turn": 12.4, "half": (37.2, 39.8)}
PALACE_COURTS = [[(-10.6, 629.2), (43.0, 629.2), (41.6, 688.6), (-10.6, 688.6)], [(110.6, 618.0), (149.3, 621.4), (139.6, 677.2), (109.4, 677.0)],
                 [(60.9, 636.8), (95.4, 636.8), (94.3, 673.4), (61.0, 673.6)], [(-115.1, 636.5), (-86.5, 636.5), (-86.5, 670.6), (-115.1, 670.6)],
                 [(-66.7, 636.2), (-36.5, 636.2), (-36.5, 667.3), (-66.7, 667.3)]]
PALACE_HALLS = [([(-13.5, 603.6), (51.0, 603.6), (51.0, 626.6), (-13.5, 626.6)], 4.2), ([(-71.0, 617.0), (-32.0, 617.0), (-32.0, 633.6), (-71.0, 633.6)], 3.0),
                ([(66.6, 622.4), (98.6, 622.4), (98.6, 634.2), (66.6, 634.2)], 2.6), ([(-114.0, 620.8), (-89.0, 620.8), (-89.0, 634.0), (-114.0, 634.0)], 2.6),
                ([(97.6, 612.8), (108.4, 612.8), (107.6, 679.4), (97.0, 679.4)], 2.2), ([(-34.0, 634.0), (-14.0, 634.0), (-14.0, 668.0), (-34.0, 668.0)], 2.2),
                ([(45.4, 634.6), (58.4, 634.6), (58.4, 668.4), (45.4, 668.4)], 2.2)]
NORTH = {  # el Palacio Norte, simplificado: los dos patios, las salas del sur y algunos cuartos
    "ring": [(-118, 803), (-8, 804), (-8, 809), (3, 809), (3, 814), (16, 814), (17, 930), (-117, 930)],
    "courts": [[(-93, 869), (-60, 869), (-60, 903), (-93, 903)], [(-40, 863), (-7.5, 863), (-7.5, 900), (-40, 900)]],
    "halls": [([(-95, 830), (-58, 830), (-58, 867), (-95, 867)], 3.0), ([(-43, 830), (-6, 830), (-6, 861), (-43, 861)], 3.0)],
    "rooms": [[(-86, 855), (-64, 855), (-64, 863), (-86, 863)], [(-86, 843), (-64, 843), (-64, 851), (-86, 851)], [(-92, 833), (-81, 833), (-81, 840), (-92, 840)], [(-78, 833), (-70, 833), (-70, 840), (-78, 840)],
              [(-41, 848), (-10, 848), (-10, 858), (-41, 858)], [(-41, 835), (-10, 835), (-10, 844), (-41, 844)], [(0, 868), (13, 868), (13, 889), (0, 889)], [(0, 846), (12, 846), (12, 862), (0, 862)],
              [(-2, 822), (11, 822), (11, 838), (-2, 838)], [(-56, 870), (-45, 870), (-45, 884), (-56, 884)], [(-56, 888), (-45, 888), (-45, 898), (-56, 898)], [(-111, 872), (-98, 872), (-98, 886), (-111, 886)],
              [(-111, 890), (-98, 890), (-98, 904), (-111, 904)], [(-111, 850), (-98, 850), (-98, 866), (-111, 866)], [(-108, 812), (-90, 812), (-90, 824), (-108, 824)], [(-84, 811), (-60, 811), (-60, 824), (-84, 824)],
              [(-54, 811), (-34, 811), (-34, 824), (-54, 824)], [(-90, 909), (-70, 909), (-70, 921), (-90, 921)], [(-64, 909), (-44, 909), (-44, 921), (-64, 921)], [(-36, 906), (-12, 906), (-12, 921), (-36, 921)]],
}


def buttress(length, every, wide, deep, tower=None):
    """Perfil de una fachada con pilastras: pares (a lo largo, saliente). `tower` mete un cuerpo saliente en el centro."""
    out, s = [(0.0, 0.0)], every / 2
    half = (tower[0] / 2 + 2.0) if tower else 0.0
    while s < length - wide:
        if not (tower and abs(s + wide / 2 - length / 2) < half):
            out += [(s, 0.0), (s, deep), (s + wide, deep), (s + wide, 0.0)]
        elif tower and s + wide / 2 < length / 2 and out[-1][1] == 0.0 and not any(q[1] == tower[1] for q in out):
            a = length / 2 - tower[0] / 2
            out += [(a, 0.0), (a, tower[1]), (a + tower[0], tower[1]), (a + tower[0], 0.0)]
        s += every
    return out


def esagil_ring():
    """El contorno del templo: casi un cuadrado, con dos resaltos de pilastras y una puerta entre torres a cada lado."""
    at, (hu, hv) = frame(*ESAGIL["at"], ESAGIL["turn"]), ESAGIL["half"]
    out = []
    for (cu, cv), (du, dv), long in (((-hu, -hv), (1, 0), 2 * hu), ((hu, -hv), (0, 1), 2 * hv), ((hu, hv), (-1, 0), 2 * hu), ((-hu, hv), (0, -1), 2 * hv)):
        for s, q in buttress(long, 8.6, 4.6, 1.3, (22.0, 3.4)):
            out.append(at(cu + du * s + dv * q, cv + dv * s - du * q))
    return np.array(out)


def rooms_of(b, deep=1.05):
    """Los cuartos de verdad: los trazos largos y estrechos son zanjas o túneles de la excavación."""
    out = []
    for r in b["rooms"]:
        p = ccw(r)
        round_ = float(np.linalg.norm(np.roll(p, -1, 0) - p, axis=1).sum())
        if not (round_ > 58 and area(p) / round_ < deep):
            out.append(p)
    return out


# --- La torre ------------------------------------------------------------------------------------------------
CUT = 2.5  # hasta aquí, lo hallado: el núcleo de adobe sigue en pie hasta esa altura
LEAN = [0.9, 0.34, 0.3, 0.3, 0.28, 0.26]


def seat(part, *how, **more):
    """Una pieza de la torre en su sitio, con los puntos compartidos."""
    soften(T.place(weld(part), *how, **more))


def tower():
    """Etemenanki según la estela: seis terrazas y el templo azul. Devuelve la altura de cada andén y su ancho."""
    base, core, walls, floors = Part(), Part(), Part(), Part()
    tone = T.tones(5, BRICK)
    foot, (w0, h0, n0) = P.FOOT, P.STEPS[0]
    share = (CUT - foot) / h0
    T.terrace(base, w0, foot, h0, n0, LEAN[0], seed=1, base=BRICK, crown=lambda k, s: CUT)
    inner = w0 - 2 * LEAN[0] - 1.2
    T.deck(base, inner, P.CORE, CUT, tone)
    half, m = P.CORE / 2, 6
    grid = [[(-half + P.CORE * i / m, -half + P.CORE * j / m, CUT - 0.12) for i in range(m + 1)] for j in range(m + 1)]
    core.sheet(grid, [[shade(np.random.default_rng(i * 7 + j), 0.88, 1.04, MUD) for i in range(m)] for j in range(m)])
    T.terrace(walls, w0 - 2 * LEAN[0] * share, CUT, h0 * (1 - share), n0, LEAN[0] * (1 - share), seed=1, base=BRICK)
    z, levels = foot + h0, []
    door_ = P.STAIR["wide"] / 2 - 0.9
    for i, (w, h, n) in enumerate(P.STEPS):
        if i:
            T.terrace(walls, w, z, h, n, LEAN[i], depth=0.55, band=1.5, seed=i + 1, base=BRICK, row=3.0)
            z += h
        wide = w - 2 * LEAN[i]
        beyond = P.STEPS[i + 1][0] if i + 1 < len(P.STEPS) else P.TEMPLE[0]
        T.deck(floors, wide, beyond, z, tone, 1.4 if i + 1 < len(P.STEPS) else 1.0)
        T.parapet(walls, wide, z, tone, gaps=[(0, -door_, door_)] if i == 0 else ())
        levels.append((z, wide, beyond))
    stairs(tone)
    seat(base, "base", "ladrillo", "base")
    seat(core, "nucleo", "adobe", "base", density=0.6)
    seat(walls, "torre", "ladrillo", "torre")
    seat(floors, "andenes", "revoque", "torre", density=0.8)
    shrine(z)
    return levels


def stairs(tone):
    """Las tres escaleras del sur. Lo hallado son los primeros peldaños; de ahí a la terraza, la estela."""
    w, half, foot, top = P.STAIR["wide"], P.BASE / 2, C.COURT, P.FOOT + P.STEPS[0][1]
    front = -(half + w - 0.6)
    low_body, low_steps, body, steps = Part(), Part(), Part(), Part()
    rise = (top - foot) / round((top - foot) / P.STAIR["rise"])
    cut = foot + rise * round(3.0 / rise)
    share = (cut - foot) / (top - foot)
    lines = [((0, -(half + P.STAIR["start"])), (0, front))]
    lines += [((q * (half + P.SIDE_STAIR), -(half + w / 2 - 0.6)), (q * w / 2, -(half + w / 2 - 0.6))) for q in (-1, 1)]
    for a, b in lines:
        mid = tuple(np.array(a) + (np.array(b) - np.array(a)) * share)
        T.flight(low_body, low_steps, a, mid, w, foot, cut, tone)
        T.flight(body, steps, mid, b, w, cut, top, tone, deep=foot - 1.0)
    inside = half - LEAN[0]
    c = tone(0, top)
    steps.add([(-w / 2, front, top), (w / 2, front, top), (w / 2, -inside, top), (-w / 2, -inside, top)], [(0, 1, 2, 3)], tuple(np.array(c) * 1.05))
    for x, flip in ((-w / 2, False), (w / 2, True)):
        body.sheet([[(x, front, foot), (x, -inside, foot)], [(x, front, top), (x, -inside, top)]], c, flip=not flip)
    T.place(low_body, "escaleras-pie", "ladrillo", "escaleras")
    T.place(low_steps, "peldaños-pie", "ladrillo", "escaleras")
    T.place(body, "escaleras", "ladrillo", "torre")
    T.place(steps, "peldaños", "ladrillo", "torre")


def shrine(z):
    """El templo de la cima, de ladrillo azul: un cuerpo central más alto entre dos hombros, como en la estela."""
    blue, dark, roof = Part(), Part(), Part()
    rng = np.random.default_rng(8)
    half = P.TEMPLE[0] / 2
    tone = lambda x, y, k=1.0: tuple(np.array((1.0, 1.0, 1.0)) * k * rng.uniform(0.94, 1.06))  # noqa: E731
    box = lambda u, v, high: ccw([(-u, -v), (u, -v), (u, v), (-u, v)])  # noqa: E731, ARG005
    for (u, v, high), ribs in (((half, half, 15.1), (4.4, 1.7, 0.45, 9.0)), ((9.0, half + 0.7, 17.2), (4.4, 1.6, 0.4, 14.0)), ((6.65, half + 1.4, 20.0), None)):
        r = box(u, v, high)
        facade(blue, r, [z, z + high * 0.5, z + high + 0.5], tone, cell=9, ribs=ribs)
        parapet(blue, r, z + high, z + high + 0.5, 0.6, tone)
        cap(roof, [r], z + high, (0.92, 0.90, 0.86))
    for side in (-1, 1):  # puertas al norte y al sur
        door(blue, dark, (0, side * (half + 1.4)), 90 * side, 3.6, 8.2, z, tone, 1.0, 3)
    seat(blue, "templo", "azul", "templo-alto", density=1.2)
    T.place(dark, "templo-puertas", "plain", "templo-alto")
    T.place(roof, "templo-techo", "revoque", "templo-alto", density=0.6)


# --- Edificios que salen de su plano --------------------------------------------------------------------------------
class Yard:
    """Junta las piezas de los edificios por material y apunta dónde van las almenas y qué azoteas hay."""

    def __init__(self, relief):
        self.relief, self.parts, self.merlons, self.roofs, self.courts = relief, {}, [], [], []

    def part(self, name, mat, piece, density=1.0):
        return self.parts.setdefault((name, mat, piece, density), Part())

    def emit(self):
        for (name, mat, piece, density), part in self.parts.items():
            if part.count:
                soften(to_object(weld(part), name, mat, piece, density=density))

    def crown(self, ring, z, kind, piece, every=3.2, thick=0.6, least=3.0, closed=True):
        """Almenas a lo largo de un contorno, o de una línea suelta con `closed=False`."""
        p = np.asarray(ring, float)
        for a, b in zip(p, np.roll(p, -1, 0) if closed else p[1:]):
            long = hypot(*(b - a))
            if long < least:
                continue
            d = (b - a) / long
            n = max(1, round((long - 0.4) / every))
            for k in range(n):
                q = a + d * (long * (k + 0.5) / n) + np.array([-d[1], d[0]]) * (thick / 2 + 0.03)
                self.merlons.append((kind, *q, z, float(np.degrees(np.arctan2(d[1], d[0]))), piece))


def wells(rooms, courts, count, near=13.0, small=22.0, big=130.0):
    """Cuartos que se dejan sin techo, para que un edificio enorme respire: patios de luz, separados entre sí."""
    spots = [np.mean(c, 0) for c in courts]
    out = []
    for r in sorted((r for r in rooms if small < area(r) < big), key=lambda r: -area(r)):
        c = r.mean(0)
        clear = all(hypot(*(c - s)) > near for s in spots) and all(max(abs(c - np.mean(q, 0))) > np.ptp(np.array(q), 0).max() / 2 + 6 for q in courts)
        around = float(np.linalg.norm(np.roll(r, -1, 0) - r, axis=1).sum())
        if clear and area(r) / around > 1.15 and len(out) < count:
            spots.append(c)
            out.append(cw(r))
    return out


def trim(ring, slack):
    """El mismo contorno sin los quiebros menores de `slack` metros, que son del calco del plano y no de la obra."""
    p = np.asarray(ring, float)
    if len(p) < 5:
        return p
    i = int(np.argmax(np.hypot(*(p - p.mean(0)).T)))
    j = int(np.argmax(np.hypot(*(p - p[i]).T)))
    i, j = sorted((i, j))

    def thin(q):
        a, d = q[0], q[-1] - q[0]
        off = np.abs(d[0] * (q[:, 1] - a[1]) - d[1] * (q[:, 0] - a[0])) / max(hypot(*d), 1e-6)
        k = int(np.argmax(off))
        return [q[0]] if off[k] < slack else thin(q[:k + 1]) + thin(q[k:])

    out = np.array(thin(p[i:j + 1]) + thin(np.vstack([p[j:], p[:i + 1]])))
    return out if len(out) > 3 and abs(abs(area(out)) / abs(area(p)) - 1) < 0.12 else p


def erect(yard, ring, rooms, courts, floor, found, top, low, high, roof, tone, ribs=None, lip=0.9, foot=1.2, halls=(), rows=(1.6,), thick=0.7, merlon=None, piece="altos", inner=None, least=5.0, slack=0.55):
    """Un edificio: `low` y `high` son las partes de los muros hallados y de los que completamos; `roof`, la de los techos.

    `inner` es la cara de dentro del pretil cuando la de fuera va a saltos. Las salas de menos de `least` metros cuadrados no salen.
    `slack` es cuánto se limpia el contorno de quiebros del calco.
    """
    ring = ccw(trim(ring, slack))
    rooms, courts = [cw(trim(r, 0.55)) for r in rooms if abs(area(r)) > least], [cw(trim(r, 0.55)) for r in courts]
    cut = floor + found
    facade(low, ring, [floor - foot, cut], tone, shades=[0.90], ribs=ribs)
    for r in rooms:
        facade(low, r, [floor - 0.2, cut], tone, shades=[0.92])
    cap(low, [ring, *rooms], cut, lambda x, y: tone(x, y, 1.05))
    zs = [cut, *[floor + q for q in rows if floor + q > cut + 0.8], top]
    shades = [0.94, *[1.0] * (len(zs) - 2)]
    facade(high, ring, zs, tone, shades=shades, ribs=ribs)
    flat = top - lip
    if inner is None:
        parapet(high, ring, flat, top, thick, tone)
    else:
        cap(high, [ring, cw(inner)], top, lambda x, y: tone(x, y, 1.04))
        facade(high, cw(inner), [flat, top], tone, shades=[0.92])
    for r in courts:
        facade(high, r, [cut, top], tone, ribs=(ribs[0], ribs[1], ribs[2] * 0.7, max(ribs[3], 12)) if ribs else None)
        parapet(high, r, flat, top, min(thick, 0.55), tone)
        yard.courts.append((r, floor))
    cap(roof, [ring, *courts], flat, lambda x, y: tone(x, y, 1.0))
    for hall, more in halls:
        raised(high, roof, hall, flat, more, tone, lip)
        if merlon:
            yard.crown(ccw(hall), flat + more + lip, merlon, piece)
    if merlon:
        yard.crown(ring, top, merlon, piece)
        for r in courts:
            if abs(area(r)) > 500:
                yard.crown(r, top, merlon, piece)
    yard.roofs.append((ring, courts, flat))


def patches(yard, part, count, seed, size=(4, 13)):
    """Trozos de azotea vueltos a revocar, que se notan por el color."""
    rng = np.random.default_rng(seed)
    done = 0
    for _ in range(count * 30):
        ring, courts, z = yard.roofs[rng.integers(len(yard.roofs))]
        lo, hi = ring.min(0), ring.max(0)
        c = rng.uniform(lo, hi)
        w, h, t = rng.uniform(*size), rng.uniform(*size), radians(P.TURN + rng.normal(0, 4))
        q = [c + np.array([u * cos(t) - v * sin(t), u * sin(t) + v * cos(t)]) for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
        if not all(inside(ring, p) for p in q) or any(inside(r, p) for r in courts for p in [*q, c]) or any(inside(q, p) for r in courts for p in r):
            continue
        part.add([(*p, z + 0.03 + 0.012 * rng.random()) for p in q], [(0, 1, 2, 3)], shade(rng, 0.84, 1.16, MUD))
        done += 1
        if done >= count:
            break


def inside(ring, point):
    """Si un punto cae dentro de un contorno."""
    x, y = point
    p = np.asarray(ring, float)
    q = np.roll(p, -1, 0)
    hit = (p[:, 1] > y) != (q[:, 1] > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        cross = p[:, 0] + (y - p[:, 1]) * (q[:, 0] - p[:, 0]) / (q[:, 1] - p[:, 1])
    return bool((hit & (x < cross)).sum() % 2)


def buildings(yard):
    """Recinto, Esagil, palacios, templos y las casas de Merkes."""
    B = C.PLAN["buildings"]
    of = lambda zone: [b for b in B if b["zone"] == zone]  # noqa: E731

    # --- El recinto de la torre ---
    b = max(of("recinto"), key=lambda b: b["m2"])
    tone = tones(1, MUD)
    low, high, roof = yard.part("recinto", "adobe", "recinto", 0.42), yard.part("altos-recinto", "revoque", "altos", 0.5), yard.part("techos", "revoque", "altos", 0.4)
    rooms = b["rooms"]
    courts = [r for r, o in zip(b["rooms"], b["open"]) if o]
    courts = [r for r in courts if not any(abs(abs(area(r)) - q) < 1.0 for q in (275, 205, 204, 190)) and abs(area(r)) > 60 and np.ptp(np.array(r), 0).min() > 7]
    courts = [r for r in courts if abs(area(r)) / float(np.linalg.norm(np.roll(np.array(r), -1, 0) - np.array(r), axis=1).sum()) > 2.0]
    gate = next(r for r in b["rooms"] if abs(abs(area(r)) - 275) < 1.5)
    # Junto a la puerta grande el calco se mete en el grueso del muro y vuelve a salir: esa muesca no es de la obra.
    ring = [q for q in b["ring"] if not (251.7 < q[0] < 258.4 and 60.8 < q[1] < 68.0)]
    erect(yard, ring, rooms, courts, C.COURT, 4.4, 10.8, low, high, roof, tone, ribs=(8.6, 3.5, 0.55, 13.0), foot=1.4, rows=(7.4,), thick=0.65, merlon="almena-revoque",
          halls=[(inset(cw(gate), 3.0), 4.0)], least=9.0, slack=1.25)

    # --- Esagil ---
    b = of("esagil")[0]
    tone, floor = tones(2, LIME, 0.035), C.FLOORS["esagil"]
    low, high = yard.part("esagil", "adobe", "esagil", 0.55), yard.part("esagil-alto", "cal", "esagil-alto", 0.75)
    roof = yard.part("esagil-techo", "revoque", "esagil-alto", 0.5)
    rooms = rooms_of(b)
    main = [r for r in rooms if inside(esagil_ring(), r.mean(0)) and area(r) < 2000]
    court = [ESAGIL_FRAME(u, v) for u, v in ((-13.4, -17.0), (19.2, -17.0), (19.2, 19.4), (-13.4, 19.4))]
    cx, cy = ESAGIL["at"]
    c, s = cos(radians(ESAGIL["turn"])), sin(radians(ESAGIL["turn"]))
    deep_in = lambda q: abs((q[0] - cx) * c + (q[1] - cy) * s) < ESAGIL["half"][0] - 1.2 and abs(-(q[0] - cx) * s + (q[1] - cy) * c) < ESAGIL["half"][1] - 1.2  # noqa: E731
    in_court = lambda q: -14.6 < (q[0] - cx) * c + (q[1] - cy) * s < 20.4 and -18.2 < -(q[0] - cx) * s + (q[1] - cy) * c < 20.6  # noqa: E731
    rooms_main = [r for r in main if area(r) < 900 and all(deep_in(q) for q in r) and not any(in_court(q) for q in [*r, *(r + np.roll(r, -1, 0)) / 2, r.mean(0)])]
    cella = [ESAGIL_FRAME(u, v) for u, v in ((-35.0, -19.0), (-15.4, -19.0), (-15.4, 18.0), (-35.0, 18.0))]
    towers = []
    hu, hv = ESAGIL["half"]
    for u, v, wu, wv in ((0, -hv - 0.6, 5.6, 2.8), (hu + 0.6, 0, 2.8, 5.6), (0, hv + 0.6, 5.6, 2.8), (-hu - 0.6, 0, 2.8, 5.6)):
        for q in (-1, 1):
            du, dv = (q * 7.8, 0) if wu > wv else (0, q * 7.8)
            towers.append(([ESAGIL_FRAME(u + du + a * wu / 2, v + dv + b_ * wv / 2) for a, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 2.6))
    erect(yard, esagil_ring(), [*rooms_main, court], [court], floor, 2.2, floor + 16.5, low, high, roof, tone, foot=2.0, rows=(7.0,), thick=1.1, lip=1.2,
          halls=[(cella, 3.4), *towers], merlon="almena-cal", piece="esagil-alto",
          inner=[ESAGIL_FRAME(a * (hu - 1.1), b_ * (hv - 1.1)) for a, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    dark = yard.part("esagil-puertas", "plain", "esagil-alto", 0.5)
    for u, v, turn in ((0, -hv - 3.4, -90), (0, hv + 3.4, 90), (-hu - 3.4, 0, 180), (-13.4, -0.5, 0)):  # tres de fuera y la de la sala del dios
        door(high, dark, ESAGIL_FRAME(u, v), ESAGIL["turn"] + turn, 4.2, 8.6, floor, tone, 0.9, 3)
    # El anejo del este: un patio grande, con un muro más bajo.
    annex = [ESAGIL_FRAME(u, v) for u, v in ((hu + 0.05, -17.5), (110.0, -17.5), (110.0, 25.5), (hu + 0.05, 25.5))]
    yard_in = [ESAGIL_FRAME(u, v) for u, v in ((hu + 4.0, -13.6), (106.0, -13.6), (106.0, 21.6), (hu + 4.0, 21.6))]
    erect(yard, annex, [yard_in], [yard_in], floor, 1.8, floor + 9.0, low, high, roof, tone, ribs=(8.0, 3.6, 0.7, 13.0), foot=2.0, rows=(5.0,), thick=0.9, merlon="almena-cal", piece="esagil-alto")

    # --- Palacio Sur ---
    b = of("palacio")[0]
    tone, floor = tones(3, BRICK, 0.045), C.FLOORS["palacio"]
    low, high = yard.part("palacio", "ladrillo", "palacio", 0.35), yard.part("altos-palacio", "ladrillo", "altos", 0.5)
    roof = yard.part("techos", "revoque", "altos", 0.4)
    rooms = [r for r in map(ccw, b["rooms"]) if not any(inside(c, r.mean(0)) for c in PALACE_COURTS)] + [ccw(c) for c in PALACE_COURTS]
    light = wells(rooms, PALACE_COURTS + [q for q, _ in PALACE_HALLS], 46)
    erect(yard, b["ring"], rooms, [*PALACE_COURTS, *light], floor, 1.7, floor + 10.4, low, high, roof, tone, ribs=(8.4, 4.0, 0.7, 14.0), foot=9.0, rows=(5.0,), thick=0.9, lip=1.1,
          halls=PALACE_HALLS, merlon="almena-azul", least=10.0)

    throne(yard, floor, tone)

    # --- Palacio Norte ---
    tone, floor = tones(4, (1.06, 1.0, 0.92), 0.045), 15.0
    low, high = yard.part("palacio-norte", "ladrillo", "palacio-norte", 0.35), yard.part("altos-palacio", "ladrillo", "altos", 0.5)
    light = wells([ccw(r) for r in NORTH["rooms"]], NORTH["courts"] + [q for q, _ in NORTH["halls"]], 7, 12)
    erect(yard, NORTH["ring"], [*NORTH["rooms"], *NORTH["courts"]], [*NORTH["courts"], *light], floor, 1.7, floor + 10.0, low, high, roof, tone, ribs=(8.4, 4.0, 0.7, 14.0), foot=1.5, rows=(5.0,), thick=0.9, lip=1.1,
          halls=NORTH["halls"], merlon="almena-azul")

    # --- Templos de barrio ---
    low, high = yard.part("templos", "adobe", "templos", 0.6), yard.part("altos-templos", "cal", "altos", 0.7)
    dark = yard.part("huecos", "plain", "altos", 0.5)
    ways = {"nabu": (234.5, 380.8, 0), "ishtar": (337.0, 406.7, -87), "ninmah": (194.0, 791.1, 118.5), "ninurta": (518.4, -630.8, 16.4), "ishara": (331.0, -600.8, 23.6)}
    altars = {"nabu": ((239.5, 377.6), (239.5, 384.0)), "ishtar": ((337.2, 401.6),), "ninmah": ((190.4, 797.8),), "ninurta": ((524.2, -632.2), (523.2, -626.6)), "ishara": ()}
    for k, zone in enumerate(ways):
        b, tone, floor = of(zone)[0], tones(10 + k, LIME, 0.035), C.FLOORS[zone]
        rooms = [ccw(r) for r in b["rooms"]]
        courts = [r for r, o in zip(b["rooms"], b["open"]) if o]
        big = max(rooms, key=lambda r: -1 if any(abs(area(r) - abs(area(c))) < 1 for c in courts) else area(r))
        erect(yard, b["ring"], rooms, courts, floor, 1.7, floor + 8.2, low, high, roof, tone, ribs=(5.6, 2.4, 0.55, 9.0), foot=2.4, rows=(4.0,), thick=0.8, halls=[(inset(cw(big), 1.4), 2.2)], merlon="almena-cal")
        x, y, turn = ways[zone]
        door(high, dark, (x, y), turn, 2.6, 5.2, floor, tone, 1.0, 3)
        for q in altars[zone]:  # de adobe encalado, en la calle, delante de la puerta
            low.box((*q, float(yard.relief.height(*q)) - 0.4), (2.0, 2.0, 1.9), turn, 0.94, tone(*q))

    # --- Las casas de Merkes ---
    low, high = yard.part("casas", "adobe", "casas", 0.8), yard.part("altos-casas", "revoque", "altos", 0.8)
    roof = yard.part("techos-casas", "revoque", "altos", 0.7)
    for k, b in enumerate(of("merkes")):
        rng = np.random.default_rng(200 + k)
        tone = tones(30 + k, shade(rng, 0.94, 1.06, MUD))
        rooms = [ccw(r) for r in b["rooms"]]
        courts = [r for r, o in zip(b["rooms"], b["open"]) if o]
        if not courts and len(rooms) > 4:
            best = max(rooms, key=area)
            courts = [best] if area(best) < 0.24 * area(ccw(b["ring"])) and len(best) < 12 else []  # si no, son salas unidas: todo con techo
        ground = float(np.median([yard.relief.height(*q) for q in b["ring"]])) + 0.05
        more = [r for r in rooms if 9 < area(r) < 48 and not any(abs(area(r) - abs(area(c))) < 0.5 for c in courts)]
        rng.shuffle(more)
        extra = [(inset(cw(r), 0.45), rng.uniform(2.0, 2.7)) for r in more[:round(len(more) * 0.24)]]
        erect(yard, b["ring"], rooms, courts, ground, 1.35, ground + 4.1 + rng.uniform(-0.2, 0.5), low, high, roof, tone, foot=1.6, rows=(), thick=0.45, lip=0.65, halls=extra)


def throne(yard, floor, tone):
    """La fachada de la sala del trono: ladrillo de colores, con leones abajo y columnas encima, y tres puertas."""
    from puerta import cells

    part, dark = yard.part("trono", "vidriado", "altos", 1.2), yard.part("huecos", "plain", "altos", 0.5)
    (x0, y0), (x1, _) = PALACE_COURTS[0][0], PALACE_COURTS[0][1]
    y, stops = y0 + 0.75, [x0 + 0.8, 1.6, 6.0, 12.6, 19.8, 26.4, 30.8, x1 - 0.8]
    z = floor + 0.02
    for a, b in ((0, 1), (2, 3), (4, 5), (6, 7)):  # se mira desde el norte: se va de este a oeste
        p, q = (stops[b], y), (stops[a], y)
        cells(part, p, q, z, z, ["rosetas"], 1.0, 0.5, 1.0)
        cells(part, p, q, z + 1.0, z + 1.0, ["leon", "leon-b"], flip=a < 3)
        cells(part, p, q, z + 3.0, z + 3.0, ["greca"], 0.9, 0.0, 0.45)
        cells(part, p, q, z + 3.9, z + 3.9, ["columna"], 3.6)
        cells(part, p, q, z + 7.5, z + 7.5, ["greca"], 1.0, 0.5, 1.0)
        for u, w in (((p[0], y0), p), (q, (q[0], y0))):
            facade(part, np.array([u, w]), [z, z + 8.5], lambda *_: (0.35, 0.4, 0.5), closed=False)
        part.add([(*p, z + 8.5), (*q, z + 8.5), (q[0], y0, z + 8.5), (p[0], y0, z + 8.5)], [(0, 1, 2, 3)], (0.6, 0.6, 0.6))
    for a, b, high in ((1, 2, 5.4), (3, 4, 7.6), (5, 6, 5.4)):
        door(yard.part("altos-palacio", "ladrillo", "altos", 0.5), dark, ((stops[a] + stops[b]) / 2, y0 + 0.5), 90, stops[b] - stops[a] - 2.2, high, floor, tone, 0.6, 2)


def ESAGIL_FRAME(u, v):  # noqa: N802
    return frame(*ESAGIL["at"], ESAGIL["turn"])(u, v)


# --- Murallas, foso y baluartes ---------------------------------------------------------------------------------------
def inland(p, more=3.0):
    return np.hypot(*p) < P.RADIUS - more


def bar(part, line, thick, top, bottom, tone, lid=1.0, ends=(True, True)):
    """Un muro recto de varios tramos con los puntos compartidos. `lid` es cuánto más clara va la parte de arriba."""
    p = np.asarray(line, float)
    d = (p[-1] - p[0]) / hypot(*(p[-1] - p[0]))
    side = np.array([-d[1], d[0]]) * thick / 2
    grid = [[(*(q + side * w), z[k]) for k, q in enumerate(p)] for w, z in ((1, bottom), (1, top), (-1, top), (-1, bottom))]
    c = [np.array(tone((u + w) / 2)) for u, w in zip(p, p[1:])]
    part.sheet(grid, [[tuple(q * k) for q in c] for k in (1.0, lid, 1.0)], flip=True)
    for on, k, f in ((ends[0], 0, (3, 2, 1, 0)), (ends[1], -1, (0, 1, 2, 3))):
        if on:
            part.add([grid[i][k] for i in range(4)], [f], tuple(c[k]))


def rampart(yard, line, thick, crest, found, towers, tone, low, high, side, kind="almena", lip=1.0, least=6.5):
    """Un muro con torres. `towers` es (cada cuántos metros, largo, fondo de la grande, fondo de la pequeña, cuánto sobresale por arriba)."""
    p = [q for q in resample(line, 6.0) if inland(q)]
    if len(p) < 3:
        return
    a, b = np.array(p[0]), np.array(p[-1])
    long = hypot(*(b - a))
    d = (b - a) / long
    n = np.array([-d[1], d[0]]) * side  # hacia el campo
    turn = float(np.degrees(np.arctan2(d[1], d[0])))
    rng = np.random.default_rng(int(abs(a[0]) + abs(a[1])))
    step, wide, deep_a, deep_b, more = towers
    count = max(1, round(long / step))
    piece = long / count
    ground = lambda q: float(yard.relief.height(*q))  # noqa: E731
    ends = [a + d * piece * k for k in range(count + 1)]
    levels = [min(ground(u), ground(w), ground((u + w) / 2)) for u, w in zip(ends, ends[1:])]
    cuts = [max(q, -0.5) + found * rng.uniform(0.85, 1.2) for q in levels]
    tops = [max(crest, q + least) for q in levels]  # donde el suelo es más alto, el muro también
    joint = lambda v, f: np.array([v[0], *[f(p, q) for p, q in zip(v, v[1:])], v[-1]])  # noqa: E731
    foot, broken, crown = joint(levels, min) - 1.5, joint(cuts, lambda p, q: (p + q) / 2), joint(tops, max)
    for first in range(0, count, 5):  # cinco tramos de una pieza: comparten puntos, y en la imagen de luz caben bien
        k = slice(first, min(first + 5, count) + 1)
        line, last = ends[k], min(first + 5, count) == count
        bar(low, line, thick, broken[k], foot[k], lambda q: tone(*q, 0.9), 1.15, (first == 0, last))
        bar(high, line, thick, crown[k], broken[k], lambda q: tone(*q), 1.0, (first == 0, last))
        even = [0, -1] if np.ptp(crown[k]) < 0.01 else slice(None)
        for q, t, h in ((n, 0.8, lip), (-n, 0.5, lip * 0.6)):  # pretiles del paso de ronda
            bar(high, np.array([e + q * (thick / 2 - t / 2) for e in line])[even], t, crown[k][even] + h, crown[k][even], lambda q: tone(*q, 1.03), 1.0, (first == 0, last))
    for k in range(count):
        s0, s1 = piece * k, piece * (k + 1)
        level, cut, top = levels[k], cuts[k], tops[k]
        c = a + d * (s0 + s1) / 2
        deep = deep_a if k % 2 else deep_b
        mid = c + n * (deep - thick) * 0.18
        low.box((*mid, level - 1.5), (wide, deep, cut + 0.25 - level + 1.5), turn, 1, tone(*mid, 0.92))
        high.box((*mid, cut + 0.25), (wide, deep, top + more - cut - 0.25), turn, 1, tone(*mid, 1.02))
        corners = [mid + d * (i * wide / 2) + n * (j * deep / 2) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        yard.crown(ccw(corners), top + more, kind, "altos", every=3.3)
        for i in range(max(1, round((piece - wide) / 3.3))):  # almenas entre torre y torre, solo hacia el campo
            m = max(1, round((piece - wide) / 3.3))
            s = wide / 2 + (piece - wide) * (i + 0.5) / m
            q = c + d * s + n * (thick / 2 - 0.4)
            if s0 + piece / 2 + s < long:
                yard.merlons.append((kind, *q, top + lip, turn, "altos"))


def walls(yard):
    low, high = yard.part("murallas", "adobe", "murallas", 0.28), yard.part("altos-murallas", "adobe", "altos", 0.28)
    W = C.WALL
    for k, name in enumerate(C.WALLS):
        side = C.WALLS[name][1]
        main, front, _ = C.wall_lines(name)
        tone = tones(50 + k, (0.98, 0.93, 0.85), 0.05)
        rampart(yard, main, W["thick"], W["top"] - 1.6, 2.6, (23.0, 8.6, 11.4, 9.4, 2.6), tone, low, high, side)
        if name == "palacio":
            continue
        rampart(yard, front, W["front"], W["front_top"] - 1.4, 1.8, (20.0, 5.4, 5.7, 5.1, 1.5), tone, low, high, side, least=4.6)
    gates(yard, low, high)
    for name in C.BANKS:
        embankment(yard, name)
    # Las del palacio van hasta la puerta de Ishtar por los dos lados.
    tone = tones(61, (0.98, 0.93, 0.85), 0.05)
    at = frame(*C.GATE, 360 - C.GATE_WAY)
    for line, tops in (([(108, 780), at(-11.2, -6)], (24.4, 26.4)), ([at(11.2, -6), (172, 797), (183, 803.4)], (26.6, 22.6, 18.6))):
        p = resample(np.array(line, float), 200) if len(line) < 3 else np.array(line, float)
        a, b = p[0], p[-1]
        d = (b - a) / hypot(*(b - a))
        side = np.array([-d[1], d[0]]) * 3.25
        for k, top in enumerate(tops):
            u, w = a + (b - a) * k / len(tops), a + (b - a) * (k + 1) / len(tops)
            ring = ccw([u - side, w - side, w + side, u + side])
            facade(low, ring, [2.0, 14.0], tone, shades=[0.92])
            cap(low, [ring], 14.0, tone(*u, 1.04))
            facade(high, ring, [14.0, 18.0, top], tone, ribs=(5.6, 2.4, 0.5, 9.0))
            parapet(high, ring, top - 0.9, top, 0.7, tone)
            cap(high, [ring], top - 0.9, tone(*u, 1.02))
            yard.crown(ring, top, "almena", "altos")


def embankment(yard, name):
    """El muelle de ladrillo del foso, con torres que se meten en el agua, y el paso que lo cruza delante de la puerta [P21]."""
    low, high = yard.part("contraescarpa", "ladrillo", "murallas", 0.25), yard.part("altos-contraescarpa", "ladrillo", "altos", 0.25)
    (a, b), side, gate = C.BANKS[name]
    a, b, gate = np.array(a, float), np.array(b, float), np.array(gate, float)
    d = (b - a) / hypot(*(b - a))
    n, turn = np.array([-d[1], d[0]]) * side, float(np.degrees(np.arctan2(d[1], d[0])))
    tone = tones(90 + len(name), (0.98, 0.92, 0.86), 0.05)
    door_at = float((gate - a) @ d)
    base = a + n * C.WALL["kar"]
    for s0, s1 in ((0.0, door_at - 7.5), (door_at + 7.5, hypot(*(b - a)))):
        count = round((s1 - s0) / 23.0)
        line = [q for q in (base + d * (s0 + (s1 - s0) * k / count) for k in range(count + 1)) if inland(q)]
        for first in range(0, len(line) - 1, 5):
            q = line[first:first + 6]
            if len(q) < 2:
                continue
            ends, flat = (first == 0, first + 6 >= len(line)), np.ones(len(q))
            bar(low, q, 3.3, flat * 1.1, flat * -4.6, lambda at: tone(*at, 0.86), 1.0, ends)
            bar(high, q, 3.3, flat * 3.2, flat * 1.1, lambda at: tone(*at), 1.04, ends)
            bar(high, [q[0] + n * 1.35, q[-1] + n * 1.35], 0.6, [4.0, 4.0], [3.2, 3.2], lambda at: tone(*at, 1.02), 1.0, ends)
        for k in range(count):
            u, w = (base + d * (s0 + (s1 - s0) * q / count) for q in (k, k + 1))
            if not (inland(u) and inland(w)):
                continue
            c = (u + w) / 2
            m = c + n * 2.5
            low.box((*m, -4.6), (8.0, 8.3, 5.7), turn, 1, tone(*m, 0.9))
            high.box((*m, 1.1), (8.0, 8.3, 3.4), turn, 1, tone(*m, 1.02))
            yard.crown(ccw([m + d * i * 4.0 + n * j * 4.15 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]), 4.5, "almena-ladrillo", "altos", every=3.9)
    # El paso: dos rampas de ladrillo y, en medio, un puente corto de madera.
    at = lambda s: tuple(gate + n * s)  # noqa: E731
    end = next(s for s in range(100, 150) if float(yard.relief.height(*at(s))) > P.WATER + 1.0) + 7.0
    near, far = float(yard.relief.height(*at(22.0))), float(yard.relief.height(*at(end)))
    for line, tops in (((20.0, 34.0, 66.0), (near + 0.06, 1.7, 1.9)), ((73.0, end - 14.0, end), (1.9, 1.5, far + 0.06))):
        high.wall([at(s) for s in line], 9.6, tops, -5.0, 0.0, tone(*at(line[1]), 0.92), top_color=tone(*at(line[1]), 1.08))
        for q in (-1, 1):
            high.wall([tuple(np.array(at(s)) + d * q * 4.5) for s in line], 0.6, [t + 0.85 for t in tops], 0.5, 0.0, tone(*at(line[1]), 1.0))
    deck, rng = yard.part("tablas-foso", "plain", "altos", 0.8), np.random.default_rng(92)
    for k in range(11):
        deck.box((*at(66.35 + k * 0.63), 1.78), (8.2 + rng.uniform(-0.2, 0.3), 0.58, 0.16), turn, 1, shade(rng, 0.72, 1.2, WOOD), bottom=True)


def gates(yard, low, high):
    """Las puertas de Enlil, Shamash y Urash: dos torres y un paso, en cada uno de los dos muros."""
    dark = yard.part("huecos", "plain", "altos", 0.5)
    for name, at in (("oeste", (-489, 377)), ("suroeste", (-70, -1022.5)), ("sur", (404, -850.5))):
        points, side = C.WALLS[name]
        a, b = np.array(points[0], float), np.array(points[-1], float)
        d = (b - a) / hypot(*(b - a))
        n, turn = np.array([-d[1], d[0]]) * side, float(np.degrees(np.arctan2(d[1], d[0])))
        tone = tones(70 + len(name), (1.0, 0.95, 0.87), 0.05)
        shift = (C.WALL["thick"] + C.WALL["front"]) / 2 + C.WALL["gap"]
        for off, wide, deep, top in ((0.0, 11.0, 20.0, 18.0), (shift + 2, 8.0, 11.0, 14.0)):
            c = np.array(at, float) + n * off
            level = float(yard.relief.height(*c))
            for q in (-1, 1):
                m = c + d * q * (wide / 2 + 2.3)
                low.box((*m, level - 1.5), (wide, deep, 4.2), turn, 1, tone(*m, 0.92))
                high.box((*m, level + 2.7), (wide, deep, top - level - 2.7), turn, 1, tone(*m))
                ring = [m + d * (i * wide / 2) + n * (j * deep / 2) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                yard.crown(ccw(ring), top, "almena", "altos", every=2.8)
            high.box((*c, level + 8.6), (4.7, deep - 3.0, top - 3.0 - level - 8.6), turn, 1, tone(*c), bottom=True)
            for q in (-1, 1):
                e = c + n * q * (deep / 2 - 1.55)
                s = d * 2.3
                dark.add([(*(e - s), level), (*(e + s), level), (*(e + s), level + 8.6), (*(e - s), level + 8.6)], [(0, 1, 2, 3) if q * side < 0 else (3, 2, 1, 0)], DARK)


def terraces(yard):
    """Los muros del palacio que dan al río y al norte, y el baluarte metido en el agua."""
    brick, high = yard.part("terraza-norte", "ladrillo", "palacio-norte", 0.3), yard.part("altos-terraza", "ladrillo", "altos", 0.3)
    tone = tones(62, (1.0, 0.95, 0.89), 0.05)
    # De la calle de los leones, por el norte, hasta el río, y vuelta por el sur, donde el suelo baja hacia el palacio.
    line = ccw([(70, 1022), (62.5, 1051.6), (-190.0, 1051.6), (-191.6, 872), (-176.0, 756), (-150.5, 761.4), (112.2, 837.4), (101, 905), (80, 985)])
    facade(brick, line, [-6.0, 1.2, 8.0, 16.1], tone, shades=[0.62, 0.9, 1.0], ribs=(17.0, 8.0, 1.6, 40.0))
    parapet(brick, line, 15.0, 16.1, 1.1, tone)  # solo hasta el paso: lo tapado sale negro y mancha lo que se ve
    # El paso junto al muro, que además tapa por dónde baja el terreno.
    cap(brick, [line, cw(inset(line, 7.0))], 15.03, lambda x, y: tone(x, y, 1.05))
    ring = [(-289.6, 860.6), (-192.0, 871.5), (-171, 700), (-164.0, 562.0), (-268.4, 558.4)]
    out = yard.part("baluarte", "ladrillo", "murallas", 0.3)
    facade(out, ccw(ring), [-6.0, 1.2, 5.0], tone, shades=[0.62, 0.92], ribs=(19.0, 8.0, 1.6, 40.0))
    facade(high, ccw(ring), [5.0, 9.8], tone, ribs=(19.0, 8.0, 1.6, 40.0))
    parapet(high, ccw(ring), 8.0, 9.8, 1.2, tone)  # solo hasta el paso, como en la terraza
    cap(out, [ccw(ring), cw(inset(ccw(ring), 7.0))], 8.03, lambda x, y: tone(x, y, 1.05))
    # El muro que sujeta el suelo del palacio del lado del río.
    out.wall([(-166.0, 560.0), (-172.0, 700.0), (-177.0, 758.0)], 4.8, 9.4, 1.0, 0.0, tone(-170, 660, 0.94))
    high.wall([(-166.0, 560.0), (-172.0, 700.0), (-177.0, 758.0)], 4.8, 12.6, 9.4, 0.0, tone(-170, 660), top_color=tone(-170, 660, 1.05))
    yard.crown(ccw(ring), 9.8, "almena", "altos", every=3.0)


# --- Muelle y puente --------------------------------------------------------------------------------------------------
def quay(yard):
    """El muelle de ladrillo de la orilla este: un pie en el agua, un andén casi al ras y el muro de arriba."""
    part = yard.part("muelle", "ladrillo", "rio", 0.55)
    tone = tones(80, (0.98, 0.92, 0.86), 0.06)
    p = resample(C.QUAY_LINE, 11.0)
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    out = np.c_[d[:, 1], -d[:, 0]]  # hacia el agua
    top = np.array([float(yard.relief.height(*(q - o * 9))) for q, o in zip(p, out)])
    top = np.clip(np.convolve(np.pad(top, 2, mode="edge"), np.ones(5) / 5, "valid") + 0.45, 2.2, 6.5)
    q = C.QUAY
    s = 3.4  # el pie, algo dentro del agua: así el corte del terreno queda debajo de la obra
    section = [(s, q["foot"] - 1.5), (s, P.WATER + 0.5), (s, q["step"]), (s - q["walk"], q["step"]), (s - q["walk"], None), (s - q["thick"] - 1, None), (s - q["thick"] - 1, -9)]
    grid = [[(*(a + o * s), (t if z is None else t - 1.6 if z == -9 else z)) for a, o, t in zip(p, out, top)] for s, z in section]
    shades = [0.46, 0.78, 0.98, 1.0, 1.04, 0.9]
    part.sheet(grid, [[tone(*p[j], k) for j in range(len(p) - 1)] for k in shades])
    return p, out, top


def bridge(yard):
    """Los ocho pilares hallados y el paso de maderos, que es de Heródoto y nuestro."""
    piers, deck = yard.part("pilares", "ladrillo", "puente", 1.4), Part()
    centres = [(-110, -197), (-127.5, -198.5), (-146.5, -200.2), (-164.7, -201.8), (-182.1, -203.5), (-200.1, -205.1), (-218, -206.7), (-236, -208.3)]
    a, b = np.array(centres[0], float), np.array(centres[-1], float)
    d = (b - a) / hypot(*(b - a))  # hacia el oeste
    up = np.array([d[1], -d[0]])  # aguas arriba, al norte
    tone = tones(81, (1.0, 0.94, 0.88), 0.05)
    rng = np.random.default_rng(81)
    for k, c in enumerate(centres):
        c = np.array(c, float)
        side = [(-10.5, 4.3), (-10.5, -4.3), (3.5, -4.5), (7.4, -2.9), (10.5, 0.0), (7.4, 2.9), (3.5, 4.5)]
        ring = ccw([c + up * s + d * t for s, t in side])
        high = 3.8 - (0.0 if k in (0, 7) else rng.uniform(0.0, 0.35))
        facade(piers, ring, [-8.0, P.WATER + 0.55, high], tone, shades=[0.48, 1.0])
        cap(piers, [ring], high, tone(*c, 1.04))
    # Vigas de pilar a pilar y maderos atravesados.
    start, end = a - d * 19.0, b + d * 9.5
    long = hypot(*(end - start))
    turn = float(np.degrees(np.arctan2(d[1], d[0])))
    for off in (-2.5, -0.85, 0.85, 2.5):
        for k in range(4):
            c = start + d * long * (k + 0.5) / 4 + up * (off + rng.normal(0, 0.06))
            deck.box((*c, 3.82), (long / 4 + 0.8, 0.5, 0.42), turn, 1, shade(rng, 0.7, 1.0, WOOD), bottom=True)
    s = 0.0
    while s < long:
        w = rng.uniform(0.8, 1.15)
        c = start + d * (s + w / 2) + up * rng.normal(0, 0.12)
        deck.box((*c, 4.24), (w - 0.05, 6.2 + rng.uniform(-0.3, 0.4), 0.14), turn, 1, shade(rng, 0.72, 1.25, WOOD))
        s += w
    # Subida de tierra al oeste, donde la orilla es más baja.
    ramp = yard.part("rampa", "revoque", "tablas", 0.6)
    line = [end - d * 1.0, end + d * 9, end + d * 24]
    ramp.wall([tuple(q) for q in line], 7.4, [4.3, 3.7, float(yard.relief.height(*line[2])) + 0.05], -2.5, 0.25, tone(*line[1], 0.95))
    to_object(deck, "tablas", "plain", "tablas", density=1.2)


# --- Calles -----------------------------------------------------------------------------------------------------------------
def strip(part, relief, line, zs, bands, step=7.0, lift=0.07, skirt=0.7):
    """Pavimento de una calle, en franjas a lo largo. `bands` son (desde, hasta, tono), en metros a la izquierda del eje."""
    p = resample([(x, y, z) for (x, y), z in zip(line, zs)], step)
    d = np.gradient(p[:, :2], axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    left = np.c_[-d[:, 1], d[:, 0]]
    run = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]
    rng = np.random.default_rng(90)
    lo, hi = bands[0][0], bands[-1][1]
    level = p[:, 2] + lift
    for s0, s1, tone in bands:
        for first in range(0, len(p) - 1, 12):
            at = range(first, min(first + 12, len(p) - 1) + 1)
            j = len(at)
            v = [(*(p[i, :2] + left[i] * s), level[i]) for s in (s0, s1) for i in at]
            uv = np.array([(run[i], s) for s in (s0, s1) for i in at])
            f = [(k, k + 1, j + k + 1, j + k) for k in range(j - 1)]
            part.add(v, f, [shade(rng, 0.93, 1.07, tone) for _ in f], [uv[list(q)] for q in f])
    for s, flip in ((lo, False), (hi, True)):
        g = [[(*(p[i, :2] + left[i] * s), level[i] - h) for i in range(len(p))] for h in (skirt, 0.0)]
        part.sheet(g, (0.7, 0.66, 0.6), flip=flip)


def streets(yard):
    """La Vía de las Procesiones: losas de caliza en el centro y brecha rojiza a los lados."""
    part = yard.part("via", "losas", "via", 0.8)
    lime, breccia, brick = (1.12, 1.08, 1.0), (0.86, 0.62, 0.54), (0.72, 0.62, 0.52)
    n = 9  # hasta el sur del palacio, la calle ancha
    strip(part, yard.relief, C.VIA[:n], C.VIA_Z[:n], [(-10.6, -5.1, brick), (-5.1, -3.3, breccia), (-3.3, 3.3, lime), (3.3, 5.1, breccia), (5.1, 10.6, brick)], skirt=3.8)  # junto al palacio el terreno queda 3 m más abajo
    strip(part, yard.relief, C.VIA[n - 1:], C.VIA_Z[n - 1:], [(-5.3, -3.2, breccia), (-3.2, 3.2, lime), (3.2, 5.3, breccia)])
    strip(part, yard.relief, C.CROSS, C.CROSS_Z, [(-3.4, 3.4, (0.80, 0.64, 0.52))])


def build(relief):
    """Levanta todo lo fijo. Devuelve lo que necesita el reparto de la gente."""
    import puerta

    yard = Yard(relief)
    levels = tower()
    buildings(yard)
    walls(yard)
    terraces(yard)
    bank = quay(yard)
    bridge(yard)
    streets(yard)
    puerta.build(yard)
    patches(yard, yard.part("techos", "revoque", "altos", 0.4), 150, 5)
    yard.emit()
    return {"yard": yard, "levels": levels, "quay": bank}

