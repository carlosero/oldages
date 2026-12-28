"""Levanta edificios a partir de su planta: se suman cuerpos y se vacían cuartos, puertas y ventanas, por orden.

Todo son polígonos en planta con una altura de abajo y otra de arriba. El programa los une, quita las caras que no se
ven y separa las que son de cada material y de cada pieza. Así un muro hallado y lo que le falta encima encajan sin
huecos, y al quitar lo supuesto queda la parte de arriba del muro.

    plan = Plan()
    plan.add(contorno, 20, 25, side=("muro", BLANCO), top=("azotea", BLANCO), piece="delta")
    plan.room(cuarto, 22, 25, wall=("revoque", OCRE), floor=("losas", BLANCO))
    plan.hole(puerta, 22, 24, side=("plain", MADERA))
    plan.build(kit)
"""

from collections import defaultdict
from math import ceil, hypot

import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

from comun.fields import inside
from comun.shapes import Part, srgb, to_object

WHITE = (1.0, 1.0, 1.0)
WOOD = srgb(112, 82, 58)
DARK = srgb(34, 27, 23)
TUFF = srgb(214, 200, 172)
GRID = 0.05  # las alturas se redondean a esto, para no gastar en tramos de milímetros


class Kit:
    """Junta la geometría por material, pieza y detalle, y al final hace un objeto con cada montón."""

    def __init__(self):
        self.parts = defaultdict(Part)

    def part(self, mat, piece, density=1.0):
        return self.parts[mat, piece, density]

    def finish(self, smooth=()):
        for (mat, piece, density), part in self.parts.items():
            if part.count:
                to_object(part, f"{piece}-{mat}-{density:g}", mat, piece, density=density, smooth=mat in smooth)


def snap(z):
    return round(round(z / GRID) * GRID, 3)


def ccw(ring):
    ring = np.asarray(ring, float)[:, :2]
    x, y = ring.T
    return ring if np.dot(x, np.roll(y, -1)) > np.dot(y, np.roll(x, -1)) else ring[::-1]


def grow(ring, d):
    """El mismo contorno, con los lados `d` metros más afuera, o más adentro si es negativo."""
    ring = ccw(ring)
    t = np.roll(ring, -1, 0) - ring
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    n = np.c_[t[:, 1], -t[:, 0]]
    m = n + np.roll(n, 1, 0)
    return ring + m * (d / np.maximum((m * n).sum(1), 0.35))[:, None]


def rect(at, size, turn=0.0):
    """Rectángulo centrado en `at`, girado."""
    c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
    w, d = size[0] / 2, size[1] / 2
    return np.array([(at[0] + x * c - y * s, at[1] + x * s + y * c) for x, y in ((-w, -d), (w, -d), (w, d), (-w, d))])


def bar(a, b, thick, over=0.0):
    """Muro recto entre dos puntos, con su grueso. `over` lo alarga por las dos puntas."""
    a, b = np.array(a, float), np.array(b, float)
    t = (b - a) / np.linalg.norm(b - a)
    n = np.array([-t[1], t[0]]) * thick / 2
    a, b = a - t * over, b + t * over
    return np.array([a - n, b - n, b + n, a + n])


class Plan:
    """Obra que se va sumando y vaciando. Cada paso manda sobre los anteriores."""

    def __init__(self, density=1.0, bottoms=False):
        self.steps, self.density, self.bottoms = [], density, bottoms

    def add(self, ring, z0, z1, side, top=None, piece="", rank=0, within=None):
        """Cuerpo macizo. `side` y `top` son (material, color). `rank` 1 es lo supuesto: lo hallado se ve también detrás de ello.

        Con `within`, otro contorno, solo cuenta lo que queda dentro de los dos.
        """
        self.steps.append({"ring": ccw(ring), "z0": snap(z0), "z1": snap(z1), "side": side, "top": top or side, "piece": piece, "rank": rank,
                           "add": True, "within": within})
        return self

    def room(self, ring, z0, z1, wall, floor=None, found=True):
        """Cuarto vacío, con el color de sus paredes y su suelo. Con `found` no toca lo supuesto: sus techos siguen en su sitio."""
        self.steps.append({"ring": ccw(ring), "z0": snap(z0), "z1": snap(z1), "side": wall, "top": floor, "back": None, "add": False, "found": found})
        return self

    def hole(self, ring, z0, z1, side=("plain", WOOD), back=None, facing=None, sill=None):
        """Puerta o ventana. `back` es el color del fondo si no atraviesa el muro, y `facing`, hacia dónde mira."""
        self.steps.append({"ring": ccw(ring), "z0": snap(z0), "z1": snap(z1), "side": side, "top": sill or side, "back": back, "facing": facing, "add": False, "found": False})
        return self

    def build(self, kit):
        steps = [s for s in self.steps if s["z1"] > s["z0"]]
        if not steps:
            return self
        points, sides = [], []
        for s in steps:
            n = len(s["ring"])
            sides += [(len(points) + i, len(points) + (i + 1) % n) for i in range(n)]
            points += [Vector(p) for p in s["ring"]]
        v, _, tris, _, _, _ = delaunay_2d_cdt(points, sides, [], 0, 0.012)
        v, tris = np.array([tuple(p) for p in v]), [list(t) for t in tris]
        a, b, c = (v[[t[k] for t in tris]] for k in range(3))
        turn = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        tris = [t if q > 0 else t[::-1] for t, q in zip(tris, turn)]
        mid = (a + b + c) / 3
        z = sorted({s[k] for s in steps for k in ("z0", "z1")})
        level = {q: i for i, q in enumerate(z)}
        own, space = np.full((len(z) + 1, len(tris)), -1), np.full((len(z) + 1, len(tris)), -1)
        rank = np.array([s.get("rank", 0) for s in steps])
        for i, s in enumerate(steps):
            t = inside(s["ring"], mid[:, 0], mid[:, 1])
            if s.get("within") is not None:
                t &= inside(np.asarray(s["within"], float), mid[:, 0], mid[:, 1])
            t = np.nonzero(t)[0]
            for k in range(level[s["z0"]], level[s["z1"]]):
                if s["add"]:
                    own[k, t] = i
                else:
                    free = t[own[k, t] >= 0]  # un hueco no cambia el color de lo que ya estaba vacío
                    free = free[rank[own[k, free]] == 0] if s["found"] else free
                    own[k, free], space[k, free] = -1, i
        near = defaultdict(list)
        for j, t in enumerate(tris):
            for p, q in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                near[min(p, q), max(p, q)].append((j, p, q))
        lids, sides = defaultdict(list), defaultdict(list)  # caras de arriba y de lado, por aspecto y altura
        shown = lambda i, j: j < 0 or (rank[i] == 0 and rank[j] > 0)  # si la cara de `i` se ve teniendo al lado a `j`  # noqa: E731
        for k in range(len(z) - 1):
            for j, t in enumerate(tris):
                i = own[k, j]
                if i < 0:
                    continue
                if shown(i, own[k + 1, j]):
                    here = steps[space[k + 1, j]] if space[k + 1, j] >= 0 else None
                    lids[steps[i]["piece"], here["top"] if here and here["top"] and here["z0"] == z[k + 1] else steps[i]["top"], k + 1, 1].append(t)
                if k and own[k - 1, j] < 0 and (self.bottoms or (space[k - 1, j] >= 0 and not steps[space[k - 1, j]]["found"])):
                    lids[steps[i]["piece"], ("plain", WOOD), k, -1].append(t)
        for (p, q), users in near.items():
            for n in range(2):
                j, a0, b0 = users[n] if n < len(users) else (-1, 0, 0)
                other = users[1 - n][0] if len(users) > 1 else -1
                if j < 0:
                    continue
                run = None  # los tramos seguidos con el mismo aspecto son una sola cara
                for k in range(len(z)):
                    i = own[k, j] if k < len(z) - 1 else -1
                    key = None
                    if i >= 0 and shown(i, own[k, other] if other >= 0 else -1):
                        skin, gap = steps[i]["side"], steps[space[k, other]] if other >= 0 and space[k, other] >= 0 else None
                        if gap:
                            skin = gap["side"]
                            if gap["back"]:
                                d = v[b0] - v[a0]
                                if abs((d[1] * gap["facing"][0] - d[0] * gap["facing"][1]) / hypot(*d)) > 0.8:
                                    skin = gap["back"]
                        key = (steps[i]["piece"], skin)
                    if run and run[0] != key:
                        sides[(*run[0], run[1], k)].append((a0, b0))
                        run = None
                    if key and not run:
                        run = (key, k)
        for (piece, (mat, color), k, way), group in lids.items():
            points, faces = merged(v, group)
            kit.part(mat, piece, self.density).add(np.c_[points, np.full(len(points), z[k])], [f[::way] for f in faces], color)
        for (piece, (mat, color), low, high), edges in sides.items():
            for a0, b0 in chains(v, edges):
                p, q = v[a0], v[b0]
                kit.part(mat, piece, self.density).add([(*p, z[low]), (*q, z[low]), (*q, z[high]), (*p, z[high])], [(0, 1, 2, 3)], color)
        return self


def straight(p, q, r):
    """Si `q` está en la recta que va de `p` a `r`, entre los dos."""
    a, b = q - p, r - q
    return abs(a[0] * b[1] - a[1] * b[0]) < 0.004 * hypot(*a) * hypot(*b) and a @ b > 0


def chains(v, edges):
    """Une los lados que siguen en línea recta. Cada uno va de su primer punto al segundo."""
    ahead, back = defaultdict(list), defaultdict(list)
    for a, b in edges:
        ahead[a].append(b)
        back[b].append(a)
    joins = {q for q in ahead if len(ahead[q]) == 1 and len(back.get(q, ())) == 1 and straight(v[back[q][0]], v[q], v[ahead[q][0]])}
    out = []
    for a, b in edges:
        if a in joins:
            continue
        while b in joins:
            b = ahead[b][0]
        out.append((a, b))
    return out


def merged(v, tris):
    """Rehace con menos triángulos una superficie llana. Devuelve sus puntos y sus caras, con el mismo sentido."""
    ids = sorted({q for t in tris for q in t})
    place = {q: k for k, q in enumerate(ids)}
    plain = v[ids], [tuple(place[q] for q in t) for t in tris]
    if len(tris) < 3:
        return plain
    rim = {(t[k], t[(k + 1) % 3]) for t in tris for k in range(3)}
    rim = [(a, b) for a, b in rim if (b, a) not in rim]
    rim = chains(v, rim)
    ids = sorted({q for e in rim for q in e})
    if not ids:
        return plain
    place = {q: k for k, q in enumerate(ids)}
    points, _, faces, *_ = delaunay_2d_cdt([Vector(v[q]) for q in ids], [(place[a], place[b]) for a, b in rim], [], 0, 1e-5)
    points = np.array([tuple(q) for q in points])
    a, b = v[[e[0] for e in rim]], v[[e[1] for e in rim]]
    good = []
    for f in faces:
        x, y = points[list(f)].mean(0)
        over = (a[:, 1] > y) != (b[:, 1] > y)
        cut = a[over, 0] + (y - a[over, 1]) / (b[over, 1] - a[over, 1]) * (b[over, 0] - a[over, 0])
        if (cut > x).sum() % 2:
            p, q, r = points[list(f)[:3]]
            good.append(tuple(f) if (q[0] - p[0]) * (r[1] - p[1]) > (q[1] - p[1]) * (r[0] - p[0]) else tuple(f)[::-1])
    size = lambda p, fs: sum(abs((p[f[1]] - p[f[0]])[0] * (p[f[2]] - p[f[0]])[1] - (p[f[1]] - p[f[0]])[1] * (p[f[2]] - p[f[0]])[0]) for f in fs)  # noqa: E731
    if len(good) >= len(tris) or abs(size(points, good) - size(*plain)) > 0.02 * size(*plain) + 1e-4:
        return plain
    return points, good


def spots(length, gap, margin):
    """Reparte cosas a lo largo de un lado, dejando `margin` en las esquinas."""
    room = length - 2 * margin
    n = max(1, ceil(room / gap)) if room > 0 else 0
    return [margin + room * (i + 0.5) / n for i in range(n)]


def side_of(ring, at):
    """Lado del contorno más cercano a un punto: su principio, su dirección, la normal hacia fuera y los metros recorridos."""
    ring, at = ccw(ring), np.array(at, float)
    best = None
    for a, b in zip(ring, np.roll(ring, -1, 0)):
        long = np.linalg.norm(b - a)
        t = (b - a) / long
        s = float(np.clip((at - a) @ t, 0, long))
        far = np.linalg.norm(at - a - t * s)
        if best is None or far < best[0]:
            best = (far, a, t, np.array([t[1], -t[0]]), s)
    return best[1:]


def opening(ring, at, wide, deep, out=0.12):
    """Hueco en la fachada, frente al punto `at`: su planta, el punto de la fachada, la dirección del muro y la normal."""
    a, t, n, s = side_of(ring, at)
    p = a + t * s
    return np.array([p - t * wide / 2 + n * out, p + t * wide / 2 + n * out, p + t * wide / 2 - n * deep, p - t * wide / 2 - n * deep]), p, t, n


def slab(part, p, t, n, wide, z0, z1, out, color, back=0.06):
    """Listón pegado a un muro: jambas, dinteles, alféizares y vigas."""
    a, b = p - t * wide / 2, p + t * wide / 2
    q = [a + n * out, b + n * out, b - n * back, a - n * back]
    part.prism([tuple(k) for k in ccw(q)], z0, z1, color)
