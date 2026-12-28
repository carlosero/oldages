"""Lo que convierte una superficie en una obra de la maqueta: aligerarla, darle color y repartirla en trozos de imagen.

Corre con el Python del proyecto; `lighten` llama a Blender un momento, sin ventana.
"""

import subprocess
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree

from comun import place

HERE = Path(__file__).resolve().parent
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"


def srgb(*c):
    """Color de 0 a 255 pasado a luz lineal. Es el de `comun.shapes`, que solo corre dentro de Blender."""
    a = np.array(c, float) / 255
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def lighten(v, f, wanted):
    """La misma forma con unos `wanted` triángulos: los quita donde menos se nota."""
    a, b = place.DATA / "aligerar-antes.npz", place.DATA / "aligerar-despues.npz"
    np.savez(a, v=v, f=f)
    b.unlink(missing_ok=True)
    done = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", str(HERE / "aligerar.py"), "--", str(a), str(b), str(int(wanted))], capture_output=True, text=True)
    if not b.exists():
        raise SystemExit(done.stdout[-2000:] + done.stderr[-2000:])
    d = np.load(b)
    a.unlink()
    v, f = d["v"].astype(float), d["f"].astype(np.int64)
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    return unfold(v, f), f


def unfold(v, f, rounds=40):
    """Desdobla los triángulos que quedaron del revés: afloja sus puntos hacia los vecinos hasta que todos miran hacia fuera. El borde no se mueve."""
    fixed = np.zeros(len(v), bool)
    fixed[np.unique(rim_of(f))] = True
    a, b = np.r_[f[:, 0], f[:, 1], f[:, 2]], np.r_[f[:, 1], f[:, 2], f[:, 0]]
    many = np.maximum(np.bincount(a, minlength=len(v)), 1)
    for _ in range(rounds):
        g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        n = np.stack([np.bincount(f.ravel(), np.repeat(g[:, k], 3), len(v)) for k in range(3)], 1)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
        bad = (g[:, None] * n[f]).sum(2).min(1) < 0.12
        if not bad.any():
            break
        some = np.zeros(len(v), bool)
        some[f[bad]] = True
        some[b[some[a]]] = True
        some &= ~fixed
        mean = np.stack([np.bincount(a, v[b, k], len(v)) for k in range(3)], 1) / many[:, None]
        v = np.where(some[:, None], 0.5 * v + 0.5 * mean, v)
    return v


def carry(old, new, *values):
    """Pasa valores de los puntos de una malla a los de otra, con los cuatro más cercanos."""
    far, i = cKDTree(old).query(new, k=4)
    w = 1 / np.maximum(far, 0.5) ** 2
    w /= w.sum(1, keepdims=True)
    return [(value[i] * w.reshape(*w.shape, *[1] * (value.ndim - 1))).sum(1) for value in values]


def closest(old, new, *values):
    """Lo mismo, pero sin mezclar: para números de trozo."""
    i = cKDTree(old).query(new)[1]
    return [value[i] for value in values]


def borders(f):
    """Pares de triángulos que comparten un lado."""
    n = len(f)
    sides = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
    face = np.tile(np.arange(n), 3)
    key = sides[:, 0] * (f.max() + 1) + sides[:, 1]
    order = np.argsort(key, kind="stable")
    key, face = key[order], face[order]
    same = key[1:] == key[:-1]
    return face[:-1][same], face[1:][same]


def charts(f, label, least=24, limit=6):
    """Trozos seguidos de triángulos con la misma etiqueta. Los menores de `least` se unen al vecino con el que más linde.

    Devuelve el número de trozo de cada triángulo y la etiqueta con la que se quedó.
    """
    a, b = borders(f)
    label = np.unique(label, return_inverse=True)[1].ravel().copy()
    for _ in range(limit):
        same = label[a] == label[b]
        n, part = connected_components(coo_matrix((np.ones(same.sum(), bool), (a[same], b[same])), (len(f), len(f))), directed=False)
        size = np.bincount(part, minlength=n)
        small = size < least
        if not small.any():
            break
        edge = np.r_[np.c_[part[a], part[b]], np.c_[part[b], part[a]]]
        edge = edge[small[edge[:, 0]] & (edge[:, 0] != edge[:, 1])]
        if not len(edge):
            break
        pair, many = np.unique(edge, axis=0, return_counts=True)
        many = many + 1e-3 * np.minimum(size[pair[:, 1]], 900)
        order = np.lexsort((-many, pair[:, 0]))
        first = np.r_[True, np.diff(pair[order, 0]) > 0]
        host = dict(zip(pair[order][first, 0].tolist(), pair[order][first, 1].tolist()))
        name = np.zeros(n, int)
        name[part] = label
        new = name.copy()
        for q, h in host.items():
            if not small[h] or size[h] >= size[q]:
                new[q] = name[h]
        if (new == name).all():
            break
        label = new[part]
    same = label[a] == label[b]
    return connected_components(coo_matrix((np.ones(same.sum(), bool), (a[same], b[same])), (len(f), len(f))), directed=False)[1], label


def mixed(a, b, t):
    """Colores por punto: de `a` a `b` según `t`, de 0 a 1."""
    t = np.clip(np.asarray(t), 0, 1)[:, None]
    return a * (1 - t) + np.asarray(b) * t


def clip(v, f, beyond, *more):
    """Corta una malla donde `beyond` pasa de cero y se queda con lo de menos de cero. Mezcla los demás valores por punto.

    Los puntos nuevos caen justo en el círculo del borde. Devuelve también sus números.
    """
    inside = beyond <= 0
    count = inside[f].sum(1)
    whole, mix = f[count == 3], f[(count > 0) & (count < 3)]
    lone = np.where(inside[mix].sum(1) == 1, inside[mix].argmax(1), (~inside[mix]).argmax(1))  # el que está solo a un lado
    r = np.arange(len(mix))
    a, b, c = mix[r, lone], mix[r, (lone + 1) % 3], mix[r, (lone + 2) % 3]
    sides = np.sort(np.r_[np.c_[a, b], np.c_[a, c]], 1)
    edge, where = np.unique(sides, axis=0, return_inverse=True)
    where = where.ravel() + len(v)
    ab, ac = where[: len(mix)], where[len(mix):]
    t = beyond[edge[:, 0]] / (beyond[edge[:, 0]] - beyond[edge[:, 1]])
    at = lambda q: np.concatenate([q, q[edge[:, 0]] * (1 - t.reshape(-1, *[1] * (q.ndim - 1))) + q[edge[:, 1]] * t.reshape(-1, *[1] * (q.ndim - 1))])  # noqa: E731
    v2, more = at(v), [at(m) for m in more]
    if len(edge):
        r = np.hypot(*v2[len(v):, :2].T)
        v2[len(v):, :2] *= (np.median(r) / r)[:, None]
    alone = inside[a]
    faces = np.concatenate([whole, np.c_[a, ab, ac][alone], np.c_[ab, b, c][~alone], np.c_[ab, c, ac][~alone]])
    used, faces = np.unique(faces, return_inverse=True)
    fresh = np.nonzero(used >= len(v))[0]
    return (v2[used], faces.reshape(-1, 3), *(m[used] for m in more), fresh)


def refine(v, f, some, *more):
    """Parte en cuatro los triángulos marcados, y en dos o tres a los vecinos, para que no queden grietas. Mezcla los demás valores por punto."""
    s = np.sort(np.stack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 1).reshape(-1, 2), 1)
    edge, where = np.unique(s, axis=0, return_inverse=True)
    where = where.reshape(-1, 3)
    cut = np.zeros(len(edge), bool)
    cut[where[some].ravel()] = True
    m = np.where(cut, len(v) + np.cumsum(cut) - 1, -1)[where]  # el punto medio de cada lado, si se parte
    half = lambda q: np.concatenate([q, (q[edge[cut, 0]] + q[edge[cut, 1]]) / 2])  # noqa: E731
    count = (m >= 0).sum(1)
    q, k = f[count == 3], m[count == 3]
    out = [f[count == 0], np.c_[q[:, 0], k[:, 0], k[:, 2]], np.c_[k[:, 0], q[:, 1], k[:, 1]], np.c_[k[:, 2], k[:, 1], q[:, 2]], k]

    def turned(rows, first):
        order = (first[:, None] + [0, 1, 2]) % 3
        return np.take_along_axis(f[rows], order, 1), np.take_along_axis(m[rows], order, 1)

    rows = np.nonzero(count == 1)[0]
    q, k = turned(rows, (m[rows] >= 0).argmax(1))
    out += [np.c_[q[:, 0], k[:, 0], q[:, 2]], np.c_[k[:, 0], q[:, 1], q[:, 2]]]
    rows = np.nonzero(count == 2)[0]
    q, k = turned(rows, (m[rows] < 0).argmax(1))
    out += [np.c_[q[:, 2], k[:, 2], k[:, 1]], np.c_[q[:, 0], q[:, 1], k[:, 1]], np.c_[q[:, 0], k[:, 1], k[:, 2]]]
    return half(v), np.concatenate(out), *(half(x) for x in more)


def rim_of(f):
    """Lados que solo tienen un triángulo, en el orden en que los recorre: el borde de una malla abierta."""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    _, first, many = np.unique(np.sort(e, 1), axis=0, return_index=True, return_counts=True)
    return e[first[many == 1]]


def by_axis(v, f, n, side=2300.0, up=0.45):
    """Reparte una superficie en trozos planos según hacia dónde mira: de arriba, de abajo o de uno de los cuatro costados.

    Devuelve, por esquina, los metros en el plano de su trozo, y el número de trozo de cada triángulo.
    """
    m, c = n[f].mean(1), v[f].mean(1)
    flat = np.abs(m[:, :2])
    axis = np.where(np.abs(m[:, 2]) > up * np.linalg.norm(m, axis=1), 2, np.where(flat[:, 0] > flat[:, 1], 0, 1))
    way = np.sign(m[np.arange(len(m)), axis]).astype(int)
    one, two = np.array([1, 0, 0])[axis], np.array([2, 2, 1])[axis]
    row = np.arange(len(f))
    label = np.stack([axis, way + 1, np.floor(c[row, one] / side + 50), np.floor(c[row, two] / side + 50)], 1).astype(np.int64)
    label = ((label[:, 0] * 3 + label[:, 1]) * 200 + label[:, 2]) * 200 + label[:, 3]
    names, code = np.unique(label, return_inverse=True)
    part, kept = charts(f, code)
    axis = (names // 40000 // 3)[kept]  # un trozo pequeño que se unió a otro usa el plano de ese otro
    one, two = np.array([1, 0, 0])[axis], np.array([2, 2, 1])[axis]
    p = v[f]
    return np.stack([np.take_along_axis(p, np.broadcast_to(one[:, None, None], (len(f), 3, 1)), 2)[..., 0],
                     np.take_along_axis(p, np.broadcast_to(two[:, None, None], (len(f), 3, 1)), 2)[..., 0]], 2), part


def flatten(v, f, plane, part, rounds=14):
    """Alisa cada trozo sobre el plano como quien estira una tela: que ningún triángulo quede ni estirado ni encogido.

    Parte del reparto `plane` (metros, por esquina) y lo afloja con giros locales (ARAP). Los trozos no se mezclan.
    """
    n = len(v)
    ids, corner = np.unique((part[:, None] * n + f).ravel(), return_inverse=True)
    t = corner.reshape(-1, 3)
    many = np.bincount(corner)
    uv = np.stack([np.bincount(corner, plane.reshape(-1, 2)[:, k]) / many for k in (0, 1)], 1)
    a, b, c = (v[f[:, k]] for k in range(3))
    # Cada triángulo, tumbado sin deformar y mirando hacia el mismo lado que su trozo.
    e = b - a
    long = np.maximum(np.linalg.norm(e, axis=1), 1e-6)
    x = ((c - a) * e).sum(1) / long
    y = np.maximum(np.linalg.norm(np.cross(e, c - a), axis=1) / long, 1e-3)
    cross = lambda p, q: p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]  # noqa: E731
    area = cross(uv[t[:, 1]] - uv[t[:, 0]], uv[t[:, 2]] - uv[t[:, 0]])
    way = np.where(np.bincount(part, area, part.max() + 1) < 0, -1.0, 1.0)[part]
    flat = np.stack([np.zeros((len(f), 2)), np.c_[long, 0 * long], np.c_[x, y * way]], 1)
    # Peso de cada lado: la cotangente del ángulo de enfrente.
    side = [(0, 1, 2), (1, 2, 0), (2, 0, 1)]
    cot = []
    for i, j, k in side:
        p, q = flat[:, i] - flat[:, k], flat[:, j] - flat[:, k]
        cot.append(np.clip((p * q).sum(1) / np.maximum(np.abs(cross(p, q)), 1e-3), 0.05, 6.0))
    m = len(ids)
    row = np.concatenate([t[:, i] for i, _, _ in side] + [t[:, j] for _, j, _ in side])
    col = np.concatenate([t[:, j] for _, j, _ in side] + [t[:, i] for i, _, _ in side])
    w = np.concatenate(cot + cot)
    hold = 1e-4  # sujeta cada trozo donde estaba
    big = coo_matrix((np.r_[-w, np.bincount(row, w, m) + hold], (np.r_[row, np.arange(m)], np.r_[col, np.arange(m)])), (m, m)).tocsc()
    solve = splu(big)
    start = uv.copy()
    for _ in range(rounds):
        s = np.zeros((len(f), 2, 2))
        for (i, j, _), g in zip(side, cot):
            s += g[:, None, None] * np.einsum("na,nb->nab", uv[t[:, i]] - uv[t[:, j]], flat[:, i] - flat[:, j])
        turn = np.arctan2(s[:, 1, 0] - s[:, 0, 1], s[:, 0, 0] + s[:, 1, 1])
        cs, sn = np.cos(turn), np.sin(turn)
        right = hold * start
        for (i, j, _), g in zip(side, cot):
            d = flat[:, i] - flat[:, j]
            r = g[:, None] * np.c_[cs * d[:, 0] - sn * d[:, 1], sn * d[:, 0] + cs * d[:, 1]]
            for k in (0, 1):
                right[:, k] += np.bincount(t[:, i], r[:, k], m) - np.bincount(t[:, j], r[:, k], m)
        uv = solve.solve(right)
    return uv[t]


def apart(f, plane, part):
    """Parte en dos los trozos que, ya aplanados, se montan sobre sí mismos: si no, la luz de un sitio caería también en otro.

    Va añadiendo triángulos vecinos mientras no pisen lo ya puesto; los que pisan empiezan un trozo nuevo.
    """
    flat = np.asarray(plane, float).reshape(-1, 3, 2)
    e, g = flat[:, 1] - flat[:, 0], flat[:, 2] - flat[:, 0]
    area = np.abs(e[:, 0] * g[:, 1] - e[:, 1] * g[:, 0]) / 2
    cell = np.sqrt(np.median(area)) / 3
    middle = flat.mean(1, keepdims=True)
    inner = (middle + (flat - middle) * 0.86) / cell  # un poco encogidos: así el roce con el vecino no cuenta

    def covers(i):
        """Casillas cuyo centro cae dentro del triángulo."""
        (ax, ay), (bx, by), (cx, cy) = inner[i]
        x = np.arange(np.floor(min(ax, bx, cx)), np.ceil(max(ax, bx, cx)) + 1) + 0.5
        y = np.arange(np.floor(min(ay, by, cy)), np.ceil(max(ay, by, cy)) + 1)[:, None] + 0.5
        w = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if abs(w) < 1e-9:
            return []
        s = ((x - ax) * (cy - ay) - (y - ay) * (cx - ax)) / w
        r = ((y - ay) * (bx - ax) - (x - ax) * (by - ay)) / w
        row, col = np.nonzero((s >= 0) & (r >= 0) & (s + r <= 1))
        return [(int(x[k] * 2), int(y[j, 0] * 2)) for j, k in zip(row, col)]

    sides, near = {}, [[] for _ in f]
    for i, (tri, own) in enumerate(zip(f.tolist(), part.tolist())):
        for a, b in ((0, 1), (1, 2), (2, 0)):
            key = (own, min(tri[a], tri[b]), max(tri[a], tri[b]))
            if key in sides:
                near[i].append(sides[key])
                near[sides[key]].append(i)
            else:
                sides[key] = i
    out, count = np.full(len(f), -1), 0
    order = np.lexsort((-area, part))
    for own in np.split(order, np.nonzero(np.diff(part[order]))[0] + 1):
        left = own.tolist()
        while left:
            taken, tried, line = set(), {left[0]}, [left[0]]
            for i in line:  # la lista crece mientras se recorre
                spots = covers(i)
                if any(q in taken for q in spots):
                    continue
                taken.update(spots)
                out[i] = count
                for k in near[i]:
                    if out[k] < 0 and k not in tried:
                        tried.add(k)
                        line.append(k)
            left = [i for i in left if out[i] < 0]
            count += 1
    return out


def layers(plane, part, tile, seed=0, aligned=False):
    """De metros en el plano de cada trozo a los dos repartos: el de la imagen que se repite y el de la luz.

    Cada trozo empieza en un sitio al azar de la imagen, salvo con `aligned`, para lo que tiene que casar con el de al lado.
    """
    rng = np.random.default_rng(seed)
    shift = rng.random((part.max() + 1, 2)) * (not aligned)
    uv = plane / tile + shift[part][:, None]
    # Cada trozo empieza a contar cerca de cero. Va por trozos y no por triángulos: así dos vecinos comparten sus puntos y pesan la mitad.
    low = np.full((part.max() + 1, 2), np.inf)
    np.minimum.at(low, part, uv.min(1))
    uv = uv - np.floor(low)[part][:, None]
    # Cada trozo, en su sitio: si dos se tocaran, Blender los tomaría por uno.
    light = plane + (part[:, None, None] * np.array([53000.0, 0.0]))
    return uv.reshape(-1, 2), light.reshape(-1, 2) / 1000
