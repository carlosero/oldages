"""Las obras de piedra: recintos, pilares, bancos, suelos, techos, pozo y cantera.

Cada función levanta una obra entera y le pone el id de su pieza, el mismo que en los textos. Los contornos
siguen el plano de los excavadores (`muros.json`); donde el plano no llega, lo que se añade es otra pieza.
"""

from math import cos, pi, radians, sin

import numpy as np

import copies
import plan as P
import slabs
import walls as W
from comun.ground import inside
from comun.life import limb
from comun.place import DATA
from comun.shapes import Part, srgb, to_object

FACES = np.load(DATA / "relieves.npz")
CARVED = sorted({k.split("/")[0] for k in FACES.files})
PIECE = {"P43": "piedra-del-buitre", "P18": "pilares-gemelos", "P31": "pilares-gemelos", "P33": "grullas", "P27": "fiera", "P12": "jabalies", "P28": "jabalies",
         "P26": "jabalies", "P23": "jabalies", **{k: "uro" for k in ("P20", "P21", "P22", "P30", "P38", "P19")}}
HOME = {"D": "recinto-d", "C": "recinto-c", "B": "recinto-b", "H": "recinto-h", "E": "recinto-e"}
FLAT = {}  # caras talladas sin su bulto: así se calcula su luz, porque el sol sobre la talla ya va pintado

CAP = (0.87, 0.81, 0.73)  # remate de barro y ripio
CHALK = (1.0, 0.985, 0.96)


class Kit:
    """Reúne lo de cada pieza y cada material, y al final lo levanta en un solo objeto."""

    def __init__(self, name):
        self.name, self.bins = name, {}

    def mesh(self, piece, mat="muro"):
        return self.bins.setdefault((piece, mat, True), W.Mesh())

    def part(self, piece, mat="caliza"):
        part = self.bins.setdefault((piece, mat, False), Part())
        part.piece = piece  # de aquí sacan su pieza las piedras sueltas
        return part

    def build(self, density=1.0, **own):
        """`density` reparte la imagen de luz: más para lo que se mira de cerca. `own` cambia la de un material."""
        base = density
        for (piece, mat, whole), b in self.bins.items():
            density = own.get(mat, base)
            if b.count and whole:
                b.build(f"{self.name}-{piece}-{mat}", mat, piece, density=density)
            elif b.count:
                to_object(b, f"{self.name}-{piece}-{mat}-suelto", mat, piece, density=0.7 * density)


# --- Pilares -------------------------------------------------------------------------------------
DENSE = {"recinto-c": 1.3, "recinto-b": 0.8, "recinto-h": 0.7}  # cuánta imagen de luz recibe cada uno; los demás, 1.5


def pillars(names):
    """Pilares con sus caras talladas, un objeto por pieza."""
    stone, carved, flat = {}, {}, {}
    for name in names:
        home = P.PILLARS[name]["recinto"][0]
        piece = PIECE.get(name, HOME[home])
        faces = [n for n in CARVED if n.startswith(name + "-")]
        middle = name in slabs.BASES or name in ("P9", "P10", "P51", "P63")
        v, f, uv, group = slabs.body(name, faces, 0.30 if middle else 0.36 if home == "D" else 0.48)
        rng = np.random.default_rng(int(name[1:]))
        shift, tone = rng.uniform(0, 1, 2), rng.uniform(0.95, 1.05)
        body = stone.setdefault(piece, W.Mesh())
        group = np.array(group)
        for g in np.unique(group):
            ids = np.nonzero(group == g)[0]
            some = [f[i] for i in ids]
            used, back = np.unique(np.concatenate(some), return_inverse=True)
            corner = np.vstack([uv[i] for i in ids])
            light = corner if g >= 0 else corner * 0.05  # lo que tapa una cara tallada
            ends = np.cumsum([0] + [len(q) for q in some])
            low = v[used][:, 2] < P.PILLARS[name]["base"] + 0.5  # polvo al pie
            color = np.where(low[:, None], np.array([0.93, 0.89, 0.83]), 1.0) * tone
            body.add(v[used], [back[a:b] for a, b in zip(ends, ends[1:])], corner / P.TILES["caliza"] + shift, light, color)
        for n in faces:
            p, t, w = (FACES[f"{n}/{k}"] for k in ("v", "f", "uv"))
            made = carved.setdefault(piece, W.Mesh())
            made.add(slabs.on_face(n, p[:, 0], p[:, 1], p[:, 2]), t, w[t].reshape(-1, 2), p[t][..., :2].reshape(-1, 2), (1, 1, 1))
            flat.setdefault(piece, []).append(slabs.on_face(n, p[:, 0], p[:, 1], 0 * p[:, 2]))
        if name in slabs.BASES:
            v, f = slabs.base(name)
            pedestal = stone[piece]
            m = len(f) - 1
            n = len(f[-1])
            run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([v[:n], v[:1]]), axis=0), axis=1))]
            for a in range(0, n, 9):
                ids = [i for i in range(m) if a <= i % n < a + 9]
                used, back = np.unique(np.concatenate([f[i] for i in ids]), return_inverse=True)
                corner = np.array([[(run[i % n], v[f[i][0]][2]), (run[i % n + 1], v[f[i][1]][2]), (run[i % n + 1], v[f[i][2]][2]), (run[i % n], v[f[i][3]][2])] for i in ids]).reshape(-1, 2)
                pedestal.add(v[used], back.reshape(-1, 4), corner / P.TILES["caliza"], corner, (0.93, 0.90, 0.84))
            top = v[list(f[-1])]
            pedestal.add(top, [list(range(n))], top[:, :2] / P.TILES["caliza"], top[:, :2], (0.95, 0.92, 0.87))
    for piece, mesh in stone.items():
        mesh.build(f"pilares-{piece}", "caliza", piece, density=DENSE.get(piece, 1.5))
    for piece, mesh in carved.items():
        ob = mesh.build(f"relieves-{piece}", "relieves", piece, density=1.8)
        FLAT[ob.name] = np.vstack(flat[piece]) - np.array([*P.CENTER, 0.0])


# --- Muros ---------------------------------------------------------------------------------------
def along(line, height):
    """Función de (x, y) leída a lo largo de una línea."""
    def at(s):
        p, _ = line.at(np.atleast_1d(s))
        z = np.asarray(height(p[:, 0], p[:, 1]), float) * np.ones(len(p))
        return z if np.ndim(s) else z[0]

    return at


def outside(line, relief, down=0.18, away=(0.05, 0.35, 0.8)):
    """Altura del suelo justo delante de una cara de muro, algo por debajo para que no asome el pie."""
    s = np.linspace(0, line.long, max(8, int(line.long / 0.4)))
    p, out = line.at(s)
    z = np.min([relief.height(*(p + out * q).T) for q in away], 0) - down
    return lambda q: np.interp(np.mod(q, line.long) if line.closed else q, s, z)


def edge_stones(part, line, height, rng, every=0.55, side=0.16, tone=(0.86, 1.06), size=(0.18, 0.42), keep=None):
    """Piedras sueltas por el borde de arriba de un muro."""
    a, b = keep or (0, line.long)
    s = np.arange(a, b, every)
    s = s + rng.uniform(-0.25, 0.25, len(s))
    s = s[rng.random(len(s)) < 0.8]
    p, out = line.at(s)
    p = p - out * (side + rng.uniform(-0.05, 0.14, (len(p), 1)))
    W.loose(part, np.c_[p, height(p[:, 0], p[:, 1]) - 0.05], rng, size, tone)


def fallen(part, line, relief, rng, heaps=5, count=40, reach=1.6, size=(0.14, 0.42)):
    """Piedras caídas al pie de un muro: unas sueltas y otras en montones."""
    s = rng.uniform(0, line.long, count)
    p, out = line.at(s)
    p = p + out * (0.12 + reach * rng.random((count, 1)) ** 2)
    W.loose(part, np.c_[p, relief.height(*p.T) - 0.03], rng, size)
    for h in rng.uniform(0, line.long, heaps):
        n = int(rng.integers(7, 14))
        q, out = line.at(h + rng.normal(0, 0.45, n))
        far = np.abs(rng.normal(0, 0.34, (n, 1)))
        q = q + out * (0.10 + far)
        W.loose(part, np.c_[q, relief.height(*q.T) + 0.22 * np.exp(-((far[:, 0] / 0.35) ** 2)) - 0.03], rng, (0.16, 0.46))


def steps(b0, b1, high, rng, piece, swing=0.24, size=(7, 17)):
    """Trozos seguidos de muro entre dos rumbos, cada uno rematado en su hilada."""
    out, b = [], b0
    while b < b1 - 0.01:
        e = min(b + rng.uniform(*size), b1)
        e = b1 if b1 - e < size[0] * 0.6 else e
        out.append((b, e, high + swing * rng.choice([-1, -0.5, 0, 0, 0.5]) * rng.uniform(0.7, 1), piece))
        b = e
    return out


def spans(parts, fine):
    """Parte un muro donde cambia la pieza o el detalle: (pieza, desde, hasta, piedra a piedra)."""
    b0, b1 = parts[0][0], parts[-1][1]
    zones = [(b0, b1)] if fine is True else [] if not fine else [(a + k, b + k) for a, b in fine for k in (-360, 0, 360)]
    cuts = sorted({q for p in parts for q in p[:2]} | {c for z in zones for c in z if b0 < c < b1})
    out = []
    for a, b in zip(cuts, cuts[1:]):
        m = (a + b) / 2
        piece = next(p[3] for p in parts if p[0] <= m <= p[1])
        good = any(x <= m <= y for x, y in zones)
        if out and out[-1][0] == piece and out[-1][3] == good:
            out[-1] = (piece, out[-1][1], b, good)
        else:
            out.append((piece, a, b, good))
    return out


def band(kit, ring, parts, low_in, relief, rng, seed, fine_in=True, fine_out=False, low_out=None, stones=0.62, tone=(1, 1, 1), cap=True):
    """Muro entre las dos caras de un anillo. `parts` son trozos seguidos (rumbo, rumbo, alto, pieza).

    Donde cambia el alto queda un escalón de hiladas, con piedras sueltas al pie.
    """
    b0, b1 = parts[0][0], parts[-1][1]
    full = b1 - b0 >= 359.9
    cuts, highs = np.array([q[0] for q in parts] + [b1], float), np.array([q[2] for q in parts])
    skew = rng.uniform(-1, 1, len(cuts)) * 9.0 / float(np.mean(ring.r["out"])) * 3  # los escalones cruzan el muro torcidos
    skew[[0, -1]] = skew[0] if full else 0.0
    wave = lambda x, y: 0.04 * W.ripple(x, y, 0, seed)  # noqa: E731

    def level(side):
        moved = cuts[:-1] + skew[:-1] * (1 if side == "out" else -1)
        return lambda x, y: highs[np.clip(np.searchsorted(moved, ring.bearing(x, y, moved[0]), "right") - 1, 0, len(highs) - 1)] + wave(x, y)

    for side, fine in (("in", fine_in), ("out", fine_out)):
        high = level(side)
        runs = list(spans(parts, fine))
        for i, (piece, a, b, good) in enumerate(runs):
            line, cut, fit = ring.piece(side, a, b, seed + (side == "out"))
            shown = cut
            if cut and not good:  # pasa por debajo de la cara de piedras vecina, que acaba en dientes
                near = [(full or 0 <= j < len(runs)) and runs[j % len(runs)][3] for j in (i - 1, i + 1)][:: 1 if side == "in" else -1]
                shown = (cut[0] - 0.45 * near[0], cut[1] + 0.45 * near[1])
            if side == "in":
                low = lambda s: low_in + 0 * np.asarray(s, float)  # noqa: E731
            else:
                low = outside(line, relief) if low_out is None else (lambda s: low_out + 0 * np.asarray(s, float))
            (W.facing if good else W.plain)(kit.mesh(piece), line, low, along(line, high), seed=seed + (side == "out"), keep=shown, fit=fit, tone=tone)
            if stones:
                edge_stones(kit.part(piece), line, high, rng, stones, keep=cut)
    for i, (a, b, z, piece) in enumerate(parts):
        n = max(2, int(np.radians(b - a) * float(np.mean(ring.r["out"])) / 0.32) + 1)
        q0, q1 = skew[i], skew[i + 1]
        if cap:  # pasa un palmo de cada escalón que baja, para tapar la junta con las piedras de su cara
            lip = 8.0 / float(np.mean(ring.r["out"]))
            lower = lambda j: (full or 0 <= j < len(parts)) and parts[j % len(parts)][2] < z - 0.03  # noqa: B023, E731
            a1, b1 = a - lip * lower(i - 1), b + lip * lower(i + 1)
            W.strip(kit.mesh(piece), ring.at("in", np.linspace(a1 - q0, b1 - q1, n), -0.015), ring.at("out", np.linspace(a1 + q0, b1 + q1, n), 0.015), lambda x, y: z - 0.06 + wave(x, y), seed=seed + i, sway=seed, lips=(lower(i - 1), lower(i + 1)), tone=tuple(np.array(CAP) * tone), tile=1.8)  # noqa: B023
        # El escalón con el trozo siguiente, y el corte donde el muro se acaba o donde sigue lo que completamos.
        after = parts[(i + 1) % len(parts)] if full or i + 1 < len(parts) else None
        p, q = ring.at("in", [b - q1])[0], ring.at("out", [b + q1])[0]
        if after is not None and abs(after[2] - z) > 0.03:
            down = after[2] < z
            lo, hi, who = (after[2], z, piece) if down else (z, after[2], after[3])
            W.facing(kit.mesh(who), W.Line([p, q] if down else [q, p]), lambda s: lo - 0.14 + 0 * np.asarray(s, float), lambda s: hi - 0.17 + 0 * np.asarray(s, float), seed=seed + 40 + i, reach=0.07)  # noqa: B023
            edge_stones(kit.part(who), W.Line([p, q] if down else [q, p]), lambda x, y: hi + 0 * x, rng, 0.30, side=0.09, size=(0.17, 0.36))  # noqa: B023
            m = int(3 + 7 * (hi - lo))
            c = b + (1 if down else -1) * rng.uniform(0.5, 7, m)
            r = rng.uniform(0.15, 0.85, (m, 1))
            at = ring.at("in", c) * (1 - r) + ring.at("out", c) * r
            W.loose(kit.part(who), np.c_[at, np.full(m, lo - 0.08)], rng, (0.20, 0.46))
        ends = [(p, q)] if after is None or (after[3] != piece and after[3] == "completado") else []
        before = parts[i - 1] if full or i else None
        if before is None or (before[3] != piece and before[3] == "completado"):
            ends.append((ring.at("out", [a + q0])[0], ring.at("in", [a - q0])[0]))
        for p, q in ends:
            line = W.Line([p, q])
            base = min(low_in, float(np.min(relief.height(*line.p.T))) - 0.2) if low_out is None else min(low_in, low_out)
            W.plain(kit.mesh(piece), line, lambda s: base + 0 * np.asarray(s, float), lambda s: z + 0 * np.asarray(s, float), seed=seed + 60 + i, tone=tone)  # noqa: B023


def stub(kit, points, top, relief, piece, rng, seed, fine=False, low=None, stones=0.7, tone=(1, 1, 1), curve=1, fade=()):
    """Tramo de muro de cualquier forma, con el contorno del plano.

    `fade` son los extremos donde el plano se corta porque nadie ha excavado: (x, y, alcance). Ahí baja a trozos hasta la tierra.
    """
    ring = np.asarray(points, float)
    ring = ring if W.area(ring) > 0 else ring[::-1]
    line = W.Line(W.smooth(ring, curve), True)

    def high(x, y):
        z = top + 0.09 * W.ripple(np.asarray(x) * 0.8, np.asarray(y) * 0.8, 0, seed)
        for a, b, reach in fade:
            t = np.clip((np.hypot(np.asarray(x) - a, np.asarray(y) - b) + 0.35 * W.ripple(x, y, 0, seed + 3)) / reach, 0, 1)
            t = (np.floor(t * 4) + np.clip((t * 4 - np.floor(t * 4)) * 3, 0, 1)) / 4  # a escalones
            ground = relief.height(x, y) - 0.10
            z = np.where(t < 1, ground + (z - ground) * t, z)
        return z

    base = outside(line, relief) if low is None else (lambda s: low + 0 * np.asarray(s, float))
    (W.facing if fine else W.plain)(kit.mesh(piece), line, base, along(line, high), seed=seed, tone=tone)
    W.cover(kit.mesh(piece), [line.p[:-1]], lambda x, y: high(x, y) - 0.05, seed=seed, tone=tuple(np.array(CAP) * tone), tile=1.8, skirt=0.32 if fine else 0.0)
    if stones:
        edge_stones(kit.part(piece), line, high, rng, stones, side=0.10, size=(0.16, 0.36))
    for a, b, reach in fade:
        n = int(9 * reach)
        q = np.array([a, b]) + rng.normal(0, 0.42 * reach, (n, 2))
        W.loose(kit.part(piece), np.c_[q, np.where(inside(line.p[:-1], q[:, 0], q[:, 1]), high(q[:, 0], q[:, 1]), relief.height(*q.T)) - 0.05], rng, (0.16, 0.44))
    return line


def clip(points, axis, limit, below):
    """Se queda con la parte de un contorno que cae a un lado de una coordenada."""
    p = np.asarray(points, float)
    sign = 1 if below else -1
    out = []
    for a, b in zip(p, np.roll(p, -1, 0)):
        da, db = sign * (limit - a[axis]), sign * (limit - b[axis])
        if da >= 0:
            out.append(a)
        if da * db < 0:
            out.append(a + (b - a) * da / (da - db))
    return np.array(out)


def slab(mesh, rng, ring, z, thick=0.085, tone=(1, 1, 1), tilt=0.02, step=0):
    """Laja plana con el canto roto. `ring` es su contorno, de cuatro a siete puntos."""
    ring = np.asarray(ring, float)
    ring = ring if W.area(ring) > 0 else ring[::-1]
    m, n = ring.mean(0), len(ring)
    top = np.c_[ring, z + (ring - m) @ rng.normal(0, tilt, 2)]
    v = np.vstack([np.c_[m + (ring - m) * 0.965, top[:, 2]], np.c_[ring, top[:, 2] - 0.018], np.c_[ring, top[:, 2] - thick]])
    f = [tuple(range(n))] + [(k * n + i, (k + 1) * n + i, (k + 1) * n + (i + 1) % n, k * n + (i + 1) % n) for k in (0, 1) for i in range(n)]
    flat = v[:, :2] + (v[:, :2] - m) * (0.10 * (np.arange(3 * n) // n))[:, None]  # el canto se abre alrededor de la laja
    corner = np.vstack([flat[list(q)] for q in f])
    mesh.add(v, f, corner / P.TILES["caliza"] + rng.uniform(0, 1, 2), corner, np.array(CHALK) * tone * rng.uniform(0.88, 1.06))


def bench(kit, piece, line, low, high, wide, rng, fine=True, gap=()):
    """Banco pegado al muro: frente de piedra y, encima, lajas de caliza de lado a lado."""
    front = W.Line(line.p[:-1] + line.out[:-1] * wide, True)
    (W.facing if fine else W.plain)(kit.mesh(piece), front, lambda s: low - 0.1 + 0 * np.asarray(s, float), lambda s: high - 0.06 + 0 * np.asarray(s, float), seed=int(rng.integers(999)), batter=0.02)
    s = 0.0
    while s < line.long - 0.2:
        size = min(rng.uniform(0.42, 0.95), line.long - s)
        t = np.array([s + 0.012, s + size * 0.5, s + size - 0.012]) + np.r_[rng.uniform(-0.03, 0.03), 0, rng.uniform(-0.03, 0.03)] * (size > 0.5)
        s += size
        p, out = line.at(t)
        ring = np.vstack([p + out * (wide + rng.uniform(0.01, 0.06)), (p - out * 0.10)[::-1]])
        if any(np.hypot(*(ring.mean(0) - np.array(q))) < r for q, r in gap):
            continue
        slab(kit.mesh(piece, "caliza"), rng, ring, high + rng.uniform(-0.018, 0.018))
    return front


# --- Recinto D -----------------------------------------------------------------------------------
D_IN = [(-0.9, 14.55), (0.1, 14.6), (2.1, 14.92), (5.0, 15.1), (6.4, 15.15), (8.6, 14.9), (9.8, 14.4), (10.55, 13.7), (10.95, 13.1), (11.15, 12.6), (11.5, 11.55), (11.5, 10.1), (11.35, 9.6), (10.95, 8.5), (10.55, 7.75),
        (9.95, 7.15), (8.7, 6.15), (7.5, 5.4), (6.2, 4.75), (5.0, 4.2), (3.65, 3.95), (3.1, 3.75), (1.4, 3.6), (0.6, 3.75), (-0.8, 3.85), (-1.3, 4.2), (-2.3, 5.45), (-2.3, 5.95), (-1.95, 6.3), (-2.5, 8.95), (-3.4, 9.3),
        (-3.75, 10.1), (-4.2, 10.6), (-4.0, 11.9), (-3.45, 12.85), (-2.9, 13.7), (-2.25, 14.15), (-1.5, 14.75)]
D_OUT = [(10.9, 15.1), (9.8, 15.6), (7.8, 15.85), (5.3, 15.9), (0.3, 15.4), (-1.4, 15.3), (-2.7, 14.95), (-3.65, 14.35), (-4.3, 13.8), (-4.65, 12.6), (-4.8, 11.2), (-4.65, 9.6), (-4.4, 8.6), (-4.1, 7.2), (-3.6, 5.4),
         (-3.2, 4.3), (-2.6, 3.6), (-0.5, 1.85), (0.55, 1.45), (1.3, 1.65), (2.8, 1.8), (4.6, 2.6), (5.4, 2.85), (7.2, 3.3), (8.1, 3.15), (10.0, 4.05), (11.65, 5.95), (11.1, 6.9), (12.0, 8.7), (12.45, 10.2), (12.2, 12.3), (11.65, 13.4)]


def enclosure_d(relief):
    """Recinto D: óvalo de muro grueso con bancos, suelo de roca alisada y sus pilares."""
    kit, rng, who, top = Kit("d"), np.random.default_rng(4), "recinto-d", P.TOP["D"]
    ring = W.Ring.cut(P.D, W.smooth(D_IN), W.smooth(D_OUT))
    # Junto a las caras talladas el muro baja a escalones, para que se vean.
    more = lambda a, b: steps(a, b, top, rng, who)  # noqa: E731
    fixed = lambda *rows: [(a, b, z, who) for a, b, z in rows]  # noqa: E731
    parts = [*more(0, 61), *fixed((61, 65, 4.25), (65, 68, 3.9), (68, 78, 3.55), (78, 82, 4.0), (82, 85, 3.8), (85, 101, 3.4), (101, 105, 3.75), (105, 110, 4.2)), *more(110, 219),
             *fixed((219, 223, 4.2), (223, 226, 3.85), (226, 240, 3.5), (240, 244, 3.9), (244, 249, 4.25)), *more(249, 263), *fixed((263, 270, 4.2), (270, 283, 3.95), (283, 297, 4.1), (297, 309, 3.9), (309, 321, 4.05), (321, 326, 4.3)), *more(326, 360)]
    band(kit, ring, parts, 2.2, relief, rng, 11, fine_in=[(238, 471)], fine_out=[(130, 265)])
    inner = ring.line("in", 0, 360)
    front = bench(kit, who, inner, P.LEVEL["D"], 2.40, 0.58, rng)
    W.cover(kit.mesh(who, "caliza"), [front.p[:-1] - front.out[:-1] * 0.06], P.LEVEL["D"], cell=0.55, seed=6, tone=(0.90, 0.87, 0.81), rough=0.012, tile=P.TILES["caliza"] * 1.3)
    fallen(kit.part(who), ring.line("out", 0, 360), relief, rng, heaps=9, count=90)
    kit.build(1.5)
    pillars([n for n, p in P.PILLARS.items() if p["recinto"] == "D"])


# --- Recinto C y su entrada ----------------------------------------------------------------------
def enclosure_c(relief):
    """Recinto C: dos muros redondos, uno dentro de otro, y restos de más anillos hacia el oeste."""
    kit, rng, who = Kit("c"), np.random.default_rng(5), "recinto-c"
    rows = P.DATA["anillos"]["C"]
    first, second = W.Ring.rows(P.C, rows["primero"]), W.Ring.rows(P.C, rows["segundo"])
    up, low, ours = P.TOP["C_primero"], P.LEVEL["C"], "completado"
    more = lambda a, b, z, piece=who: steps(a, b, z, rng, piece)  # noqa: E731
    # Primer muro. Se entra por el sur, donde el plano deja un hueco.
    band(kit, first, [*more(204, 246, up), *more(246, 262, up, ours), *more(262, 268, up), (268, 280, 2.35, who), *more(280, 360, up), (360, 372, 2.5, who), *more(372, 448, up), (448, 462, 2.45, who), *more(462, 548, up)], 0.8, relief, rng, 21,
         fine_in=[(239, 472)], fine_out=False, low_out=P.LEVEL["C_entre_muros"] - 0.2)
    inner = first.line("in", 0, 360)
    front = bench(kit, who, inner, low, P.LEVEL["C_banco"], 0.62, rng)
    W.cover(kit.mesh(who, "caliza"), [front.p[:-1] - front.out[:-1] * 0.06], low, cell=0.55, seed=7, tone=(0.92, 0.89, 0.83), rough=0.014, tile=P.TILES["caliza"] * 1.3)
    # Segundo muro: por el norte y el este no hay plano, y ahí se acaba.
    up = P.TOP["C_segundo"]
    between = P.LEVEL["C_entre_muros"] - 0.2
    band(kit, second, [*more(200, 212, up), (212, 216, 2.6, who), (216, 226, 2.05, who), (226, 230, 2.7, who), *more(230, 250, up), *more(250, 262, up, ours), *more(262, 338, up)], between, relief, rng, 23, fine_in=False)
    fallen(kit.part(who), second.line("out", 200, 338), relief, rng, heaps=6, count=50)
    walls = [np.array(m["puntos"], float) for m in P.WALLS["muros"]]
    ends = {0: [(5.7, -5.2, 1.6), (12.0, -14.9, 2.4)], 28: [(5.9, -1.4, 1.2), (5.9, -3.8, 1.0)], 18: [(17.5, 4.5, 2.6)], 29: [(27.3, 0.8, 1.6)], 22: [(28.3, -3.9, 2.0), (28.2, 4.6, 1.4)], 20: [(24.8, -20.6, 1.8)]}
    for i, z in ((0, 3.0), (28, 2.9), (18, 2.8), (29, 2.7), (22, 2.6), (15, 2.8), (4, 2.8), (20, 2.6), (33, 3.1)):
        stub(kit, walls[i], z, relief, who, rng, 300 + i, fade=ends.get(i, ()))
    # Los testigos son franjas que no se excavaron: el muro sigue por debajo, y ese trozo es nuestro.
    for k, ring in enumerate(([(23.10, -14.4), (23.62, -14.4), (23.78, -15.7), (23.28, -15.7)], [(17.95, -14.4), (18.33, -14.4), (18.47, -15.7), (18.08, -15.7)], [(19.08, -14.3), (19.50, -14.3), (19.42, -15.7), (19.10, -15.7)],
                              [(14.4, -10.9), (14.4, -14.2), (15.6, -12.7), (16.35, -12.5), (16.35, -11.1)])):
        stub(kit, ring, (2.7, 2.75, 2.75, 2.9)[k], relief, ours, rng, 330 + k, stones=0, curve=0)
    kit.build(1.4)
    pillars([n for n, p in P.PILLARS.items() if p["recinto"][0] == "C"])


def entrance(relief):
    """Entrada del recinto C: los muros del pasillo y los ocho peldaños."""
    kit, rng, who = Kit("entrada"), np.random.default_rng(6), "entrada-c"
    walls = [np.array(m["puntos"], float) for m in P.WALLS["muros"]]
    top = 2.75
    for k, ring in enumerate((clip(walls[9], 0, 18.42, True), clip(walls[9], 0, 19.0, False))):  # el paso se dibuja abierto
        stub(kit, ring, top, relief, who, rng, 340 + k, k == 0, curve=0, fade=[(16.0, -17.7, 1.8)] if k == 0 else [(24.8, -23.6, 2.2)])
    stub(kit, walls[10], top, relief, who, rng, 350, True, fade=[(16.0, -20.0, 2.6)])
    stub(kit, walls[38], 1.0, relief, who, rng, 351)
    low, high = P.LEVEL["C_escalera"]
    n = 8
    for i in range(n):  # peldaños gastados por el centro
        y0, y1 = -25.0 + 3.8 * i / n, -25.0 + 3.8 * (i + 1) / n + 0.10
        z = low + (high - low) * (i + 1) / n
        x0, x1 = 21.25 + rng.uniform(-0.06, 0.06), 22.85 + 0.035 * i + rng.uniform(-0.06, 0.06)
        if i > n - 3:  # arriba el muro se cierra: más largos, asomarían por el otro lado
            x1 = min(x1, 22.3)
        x = np.linspace(x0, x1, 5)
        worn = 0.035 * np.exp(-(((x - (x0 + x1) / 2) / 0.45) ** 2))
        front, back = np.c_[x, y0 + rng.uniform(-0.02, 0.02, 5), z - worn], np.c_[x, np.full(5, y1), z - worn * 0.3]
        v = np.vstack([front, back, np.c_[front[:, :2], np.full(5, z - 0.42)]])
        f = [(j, j + 1, 6 + j, 5 + j) for j in range(4)] + [(10 + j, 11 + j, j + 1, j) for j in range(4)]
        flat = np.vstack([np.c_[x, np.full(5, 0.3)], np.c_[x, np.full(5, 0.3 + y1 - y0)], np.c_[x, np.full(5, -0.12)]])
        corner = np.vstack([flat[list(q)] for q in f])
        kit.mesh(who, "caliza").add(v, f, corner / P.TILES["caliza"] + rng.uniform(0, 1, 2), corner, np.array(CHALK) * rng.uniform(0.9, 1.02))
    kit.build(1.4)


# --- Recinto B -----------------------------------------------------------------------------------
def enclosure_b(relief):
    """Recinto B: un muro redondo, hallado a medias, y dentro dos pilares con un zorro cada uno."""
    kit, rng, who, ours = Kit("b"), np.random.default_rng(8), "recinto-b", "completado"
    ring = W.Ring.rows(P.B, [q for q in P.DATA["anillos"]["B"]["primero"] if q[0] != 250] + [[250, 4.0, 4.75], [290, 4.25, 5.0], [320, 4.5, 5.2]], blur=60)
    top, roof = P.TOP["B_hallado"], P.TOP["B_con_techo"]
    found = lambda a, b: steps(a, b, top, rng, who, 0.2)  # noqa: E731
    band(kit, ring, [*found(-14, 8), (8, 62, top, ours), *found(62, 236), (236, 346, top, ours)], P.LEVEL["B"] - 0.15, relief, rng, 31, fine_in=False, fine_out=[(140, 250)], stones=0)
    band(kit, ring, [(0, 360, roof, ours)], top - 0.25, relief, rng, 32, fine_in=False, fine_out=[(140, 250)], low_out=top - 0.25, stones=0)
    inner = ring.line("in", 0, 360)
    W.cover(kit.mesh(who, "caliza"), [inner.p[:-1] - inner.out[:-1] * 0.06], P.LEVEL["B"], cell=0.6, seed=9, tone=(1.0, 0.97, 0.90), rough=0.008, tile=P.TILES["caliza"] * 1.6)
    fallen(kit.part(who), ring.line("out", 62, 236), relief, rng, heaps=5, count=36)
    walls = [np.array(m["puntos"], float) for m in P.WALLS["muros"]]
    for i, z in ((19, 3.7), (34, 3.6), (25, 2.6)):
        stub(kit, walls[i], z, relief, who, rng, 360 + i, i == 25)
    kit.build(1.0, caliza=0.5)
    pillars([n for n, p in P.PILLARS.items() if p["recinto"] == "B"])


# --- Recintos H y E ------------------------------------------------------------------------------
def enclosure_h(relief):
    """Recinto H: un óvalo grande del que solo se ha excavado el sur. Lo demás es lo que completamos."""
    kit, rng, who, ours = Kit("h"), np.random.default_rng(10), "recinto-h", "completado"
    ring = W.Ring.oval(P.H, P.DATA["edificio_H"]["ancho"], P.DATA["edificio_H"]["muro"], 10)
    ring.r["in"] = ring.r["in"] + 0.12 * np.sin(np.radians(ring.b * 5 + 40)) + 0.09 * np.sin(np.radians(ring.b * 11))
    ring.r["out"] = ring.r["out"] + 0.16 * np.sin(np.radians(ring.b * 4 + 10)) + 0.10 * np.sin(np.radians(ring.b * 9))
    top, low = P.TOP["H"], P.LEVEL["H"]
    more = lambda a, b, piece: steps(a, b, top - (0.30 if piece == ours else 0.10), rng, piece, 0.44, (8, 22))  # noqa: E731
    band(kit, ring, [*more(112, 242, who), *more(242, 288, ours), *more(288, 318, who), *more(318, 472, ours)], low - 0.15, relief, rng, 51, fine_in=False, fine_out=False, stones=0.6)
    inner = ring.line("in", 0, 360)
    W.cover(kit.mesh(who, "caliza"), [inner.p[:-1] - inner.out[:-1] * 0.08], low, cell=0.8, seed=12, tone=(0.92, 0.88, 0.82), rough=0.03, tile=P.TILES["caliza"] * 1.4)
    for i in range(3):  # la escalera estrecha, pegada al muro
        b = 128 + i * 5.0
        a, c = ring.at("in", [b, b + 5.4], -0.02), ring.at("in", [b + 5.4, b], -0.95)
        slab(kit.mesh(who, "caliza"), rng, np.vstack([a, c]), low + 0.19 * (3 - i), 0.30, tilt=0.008)
    fallen(kit.part(who), ring.line("out", 112, 242), relief, rng, heaps=6, count=46)
    fallen(kit.part(ours), ring.line("out", 318, 472), relief, rng, heaps=6, count=34)
    kit.build(0.7, caliza=0.5)
    pillars([n for n, p in P.PILLARS.items() if p["recinto"] == "H"])


def rock_cut(kit, piece, line, low, high, seed, tone=(1, 1, 1), batter=0.08, wave=0.05, mat="rock"):
    """Cara vertical tallada en la roca, con sus bancos y grietas."""
    level = lambda z: z if callable(z) else (lambda s: z + 0 * np.asarray(s, float))  # noqa: E731
    W.plain(kit.mesh(piece, mat), line, level(low), level(high), seed=seed, tone=tone, batter=batter, wave=wave, cell=0.32, tile=P.TILES[mat], tight=True)


def ccw(ring, way=1):
    """El mismo contorno, recorrido al revés de las agujas del reloj, o al derecho si `way` es -1."""
    ring = np.asarray(ring, float)
    return ring if W.area(ring) * way > 0 else ring[::-1]


def rock_top(kit, piece, ring, z, seed, tone=(1, 1, 1), rough=0.03, cell=0.5, holes=(), mat="caliza", tile=1.3, stain=0.25, cracked=0.0):
    """Cara de arriba de la roca, casada con las que suben hasta su contorno. `cracked` son grietas por metro cuadrado."""
    ring = ccw(ring)
    W.cover(kit.mesh(piece, mat), [ring], z, cell=cell, seed=seed, tone=tone, rough=rough, tile=P.TILES[mat] * tile, holes=holes, exact=True, stain=stain)
    if cracked:
        cracks(kit.mesh(piece, "plain"), ring, z, int(abs(W.area(ring)) * cracked), seed, rough, holes)


def cracks(mesh, ring, z, count, seed, rough=0.0, holes=()):
    """Grietas de la roca: rayas oscuras y quebradas que siguen dos direcciones, como las juntas de la caliza."""
    rng = np.random.default_rng(seed + 500)
    lo, hi = ring.min(0), ring.max(0)
    main = rng.uniform(0, np.pi)
    made = 0
    for _ in range(count * 6):
        if made >= count:
            break
        q, a = rng.uniform(lo, hi), main + rng.choice([0, np.pi / 2]) + rng.normal(0, 0.16)
        p, n = [q], int(rng.integers(4, 10))
        for _ in range(n):
            a += rng.normal(0, 0.24)
            p.append(p[-1] + np.array([np.cos(a), np.sin(a)]) * rng.uniform(0.18, 0.42))
        p = np.array(p)
        if not inside(ring, *p.T).all() or any(inside(h, *p.T).any() for h in holes):
            continue
        made += 1
        d = np.gradient(p, axis=0)
        d = np.c_[-d[:, 1], d[:, 0]] / np.linalg.norm(d, axis=1, keepdims=True)
        w = rng.uniform(0.006, 0.016) * np.sin(np.linspace(0.12, np.pi - 0.12, n + 1))[:, None] * rng.uniform(0.7, 1.3, (n + 1, 1))
        up = z + 0.012 + rough * W.ripple(p[:, 0], p[:, 1], 0, seed + 11)
        v = np.vstack([np.c_[p - d * w, up], np.c_[p + d * w, up]])
        f = np.array([(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)])
        mesh.add(v, f, v[f][..., :2].reshape(-1, 2), v[f][..., :2].reshape(-1, 2), np.array([0.21, 0.165, 0.115]) * rng.uniform(0.8, 1.3))


def enclosure_e(relief):
    """Recinto E: solo el suelo de roca, con las bases de los dos pilares. Y los hoyitos de más al norte."""
    kit, rng, who = Kit("e"), np.random.default_rng(12), "recinto-e"
    low, rim = P.LEVEL["E"], P.LEVEL["E_borde"]
    t = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    wide, long = P.DATA["edificio_E"]["suelo"]
    wave = 1 + 0.03 * np.sin(3 * t + 1) + 0.02 * np.sin(7 * t)
    line = W.Line(np.c_[P.E[0] + wide / 2 * np.cos(t) * wave, P.E[1] + long / 2 * np.sin(t) * wave], True, 0.32)
    edge = line.p[:-1]
    rock_cut(kit, who, W.Line(edge[::-1], True, None), low - 0.05, rim + 0.05, 71)
    # Reborde: la roca asoma alrededor y se pierde en la tierra.
    out = line.out * (0.95 + 0.30 * np.sin(np.linspace(0, 12 * np.pi, len(line.p))) + 0.12 * np.sin(np.linspace(0, 38 * np.pi, len(line.p))))[:, None]
    far = line.p + out
    def under(x, y):
        w = np.clip((np.hypot(x - P.E[0], (y - P.E[1]) * wide / long) - 4.6) / 0.75, 0, 1)
        return (rim + 0.05) * (1 - w) + np.minimum(relief.height(x, y) - 0.10, rim + 0.05) * w

    W.strip(kit.mesh(who, "caliza"), line.p, far, under, seed=72, rough=0.012, tile=P.TILES["caliza"] * 1.4)
    size, apart = P.DATA["edificio_E"]["bases"]["lado"], P.DATA["edificio_E"]["bases"]["separacion"]
    holes = []
    for k in (-1, 1):
        c = np.array([P.E[0] + k * apart / 2, P.E[1] + 0.2 * k])
        a = np.linspace(0, 2 * np.pi, 28, endpoint=False)
        e = 0.45  # óvalo de lados casi rectos
        base = W.Line(np.c_[c[0] + size[0] / 2 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** e, c[1] + size[1] / 2 * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** e], True, 0.3).p[:-1]
        slot = W.Line([(c[0] - 0.24, c[1] - 0.66), (c[0] + 0.24, c[1] - 0.66), (c[0] + 0.24, c[1] + 0.66), (c[0] - 0.24, c[1] + 0.66)], True, 0.22).p[:-1]
        holes.append(base)
        rock_cut(kit, who, W.Line(base, True, None), low - 0.03, low + 0.28, 73 + k, wave=0.015, mat="caliza")
        rock_top(kit, who, base, low + 0.28, 75 + k, rough=0.012, cell=0.4, holes=[slot], tile=1.0)
        rock_cut(kit, who, W.Line(slot[::-1], True, None), low + 0.05, low + 0.28, 77 + k, wave=0.0, batter=0.0, tone=(0.72, 0.69, 0.64), mat="caliza")
        rock_top(kit, who, slot, low + 0.07, 78 + k, tone=(0.60, 0.56, 0.50), rough=0.0)
    rock_top(kit, who, edge, low, 76, tone=(1.0, 0.97, 0.91), rough=0.03, cell=0.55, holes=holes, stain=0.35, cracked=0.35)
    # Hoyitos: unos cuarenta, en hileras desiguales sobre una mancha de roca.
    x0, y0 = P.DATA["edificio_E"]["hoyitos"]
    a = np.linspace(0, 2 * np.pi, 26, endpoint=False)
    patch = np.c_[x0 + 2.7 * np.cos(a) * (1 + 0.16 * np.sin(3 * a + 1) + 0.07 * np.sin(7 * a)), y0 + 1.9 * np.sin(a) * (1 + 0.14 * np.sin(2 * a) + 0.08 * np.sin(5 * a + 2))]
    ground = float(np.max(relief.height(*patch.T)))
    level = lambda x, y: ground + 0.07 - 0.16 * np.clip(np.hypot((x - x0) / 2.7, (y - y0) / 1.9) - 0.72, 0, 1) * 1.6  # noqa: E731
    W.cover(kit.mesh(who, "caliza"), [patch], level, cell=0.34, seed=81, rough=0.02, tile=P.TILES["caliza"] * 1.2, skirt=0.5)
    cups = kit.mesh(who, "plain")
    done = []
    while len(done) < 42:
        p = np.array([x0, y0]) + rng.normal(0, 1, 2) * [1.1, 0.75]
        if np.hypot((p[0] - x0) / 2.7, (p[1] - y0) / 1.9) < 0.70 and all(np.hypot(*(p - q)) > 0.23 for q in done):
            done.append(p)
            disc(cups, (*p, float(level(*p)) + 0.03), rng.uniform(0.05, 0.095))
    kit.build(0.55)


def disc(mesh, at, r, sides=8, dark=(0.10, 0.082, 0.06), rim=(0.42, 0.36, 0.27)):
    """Hoyito visto desde arriba: sombra a un lado y luz al otro, según de dónde viene el sol."""
    a = np.radians(P.LIGHT["azimuth"])
    t = np.arange(sides) / sides * 2 * pi
    ring = np.c_[at[0] + r * np.cos(t), at[1] + r * np.sin(t), np.full(sides, at[2])]
    deep = np.array([[at[0] + 0.12 * r * sin(a), at[1] + 0.12 * r * cos(a), at[2] - 0.004]])
    lit = 0.5 - 0.5 * (np.cos(t) * sin(a) + np.sin(t) * cos(a))
    v, f = np.vstack([ring, deep]), np.array([(i, (i + 1) % sides, sides) for i in range(sides)])
    color = np.vstack([np.array(dark) * (1 - q) + np.array(rim) * q for q in lit] + [np.array(dark)])
    mesh.add(v, f, v[f][..., :2].reshape(-1, 2), v[f][..., :2].reshape(-1, 2), color)


# --- El pozo --------------------------------------------------------------------------------------
def pit_hole():
    """Borde del hueco que se abre en el terreno: puntos y lados para `ground.terrain`."""
    n = 56
    t = np.arange(n) / n * 2 * pi
    r = P.PIT_R + 0.42 + 0.06 * np.sin(5 * t)
    points = np.c_[P.PIT[0] + r * np.cos(t), P.PIT[1] + r * np.sin(t), np.full(n, P.LEVEL["pozo_borde"] - 0.24)]
    return points, np.c_[np.arange(n), (np.arange(n) + 1) % n]


def pit(relief):
    """Pozo K10-55: tallado en la roca, con hiladas de losas en el borde, y el canal cubierto de al lado."""
    kit, rng, who = Kit("pozo"), np.random.default_rng(14), "pozo"
    low, rim, r = P.LEVEL["pozo_fondo"], P.LEVEL["pozo_borde"], P.PIT_R
    t = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    wave = 1 + 0.014 * np.sin(4 * t) + 0.010 * np.sin(9 * t + 1)
    line = W.Line(np.c_[P.PIT[0] + r * np.cos(t) * wave, P.PIT[1] + r * np.sin(t) * wave], True, 0.32)
    ring = line.p[:-1]
    rock_cut(kit, who, W.Line(ring[::-1], True, 0.32), low - 0.05, rim - 0.42, 91, wave=0.08, batter=0.02)
    rock_top(kit, who, ring, low, 92, tone=(0.80, 0.76, 0.68), rough=0.05, cell=0.55)
    # Repisa de roca bajo las losas, hasta el terreno.
    W.strip(kit.mesh(who, "caliza"), line.p, line.p + line.out * 0.62, rim - 0.42, seed=93, rough=0.02)
    for k, z in enumerate((rim - 0.28, rim - 0.13, rim)):
        a = rng.uniform(0, 1)
        while a < 2 * np.pi:
            b = a + rng.uniform(0.13, 0.27)
            gone = k == 2 and rng.random() < 0.22  # de la hilada de arriba faltan algunas
            if not gone:
                s = np.array([a + 0.004, (a + b) / 2, b - 0.004])
                inn, out = r - 0.05 * (k + 1) + rng.uniform(-0.03, 0.03, 3), r + rng.uniform(0.42, 0.75) + rng.uniform(-0.05, 0.05, 3)
                q = np.vstack([np.c_[inn * np.cos(s), inn * np.sin(s)], np.c_[out * np.cos(s), out * np.sin(s)][::-1]]) + P.PIT
                slab(kit.mesh(who, "caliza"), rng, q, z + rng.uniform(-0.012, 0.012), 0.125, tilt=0.012, tone=(0.97, 0.95, 0.91))
            a = b
    # El canal: losas de pie a los lados y otras tumbadas encima, a medio destapar.
    x, y = P.PIT[0] - 12.0, P.PIT[1] + 0.4
    d = np.array([sin(radians(135)), cos(radians(135))])
    n = np.array([-d[1], d[0]])
    for k in range(6):
        c = np.array([x, y]) + d * (k - 2.5) * 0.56
        z = float(relief.height(*c)) + 0.10
        if k not in (1, 2):
            slab(kit.mesh(who, "caliza"), rng, [c + d * a * 0.27 + n * b * rng.uniform(0.40, 0.52) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], z + 0.05, 0.12, tilt=0.03)
        for side in (-1, 1):
            slab(kit.mesh(who, "caliza"), rng, [c + d * a * 0.27 + n * (side * 0.30 + b * 0.05) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], z - 0.05, 0.30, tilt=0.03)
    dark = kit.part(who, "plain")
    q = [np.array([x, y]) + d * a * 1.7 + n * b * 0.25 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    dark.add([(*p, float(relief.height(*p)) + 0.025) for p in q], [(0, 1, 2, 3)], (0.09, 0.07, 0.05))
    kit.build(0.6)
    # El agua, si la hubo, es otra pieza.
    s = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    level = P.DATA["pozo"]["agua"]
    water = Part()
    rings = [np.c_[P.PIT[0] + k * r * np.cos(s), P.PIT[1] + k * r * np.sin(s), np.full(40, level)] for k in (0.45, 0.995)]
    water.sheet(rings, [[(0.105, 0.112, 0.082)] * 40, [(0.215, 0.195, 0.135)] * 40], closed=True, flip=True)
    water.add([*rings[0], (*P.PIT, level)], [(i, (i + 1) % 40, 40) for i in range(40)], (0.090, 0.100, 0.076))
    to_object(water, "agua", "plain", "agua", smooth=True)


# --- La cantera ----------------------------------------------------------------------------------
def quarry_place(q):
    """De la cantera al plano. Dentro, x va a lo largo del frente e y, cuesta arriba."""
    a = radians(P.DATA["cantera"]["giro"])
    return np.asarray(q, float) @ np.array([[cos(a), sin(a)], [-sin(a), cos(a)]]) + P.QUARRY


def quarry(relief):
    """Cantera: bancos de caliza cortados en la ladera y un pilar en T a medio sacar, rodeado por su zanja."""
    kit, rng, who = Kit("cantera"), np.random.default_rng(16), "cantera"
    long, wide = P.DATA["cantera"]["lado"]
    foot = P.DATA["cantera"]["suelo"]
    tall = foot + np.cumsum(P.DATA["cantera"]["escalones"])

    def bitten(x0, y0, x1, y1, back):
        """Frente de cantera: una línea quebrada, con los huecos rectos de los bloques que ya se llevaron."""
        p, x = [], x0
        while x < x1 - 0.5:
            w = min(rng.uniform(0.9, 3.0), x1 - x)
            y = y0 + (y1 - y0) * (x - x0) / (x1 - x0) + rng.choice([0, 0, 0.45, 0.8, 1.3]) + rng.uniform(-0.1, 0.1)
            p += [(x + 0.04, y), (x + w - 0.04, y + rng.uniform(-0.10, 0.10))]
            x += w
        for x, y0, y1 in ((x1 + 0.4, p[-1][1], back), (x0 - 0.4, back, p[0][1])):  # los lados tampoco van rectos
            t = np.arange(0.5, abs(y1 - y0) - 0.3, 1.1)
            p += [(x + rng.choice([0, 0.25, 0.7]) * np.sign(x) * -1 + rng.normal(0, 0.12), y0 + np.sign(y1 - y0) * k) for k in t]
            if y1 == back:
                p.append((x, back))
            else:
                p.insert(len(p) - len(t), (x, back))
        return np.array(p)

    trench = np.array([(-3.4, 3.1), (-0.9, 2.9), (1.45, 2.9), (1.52, 5.7), (-0.8, 5.75), (-3.35, 5.5)])
    fronts = [bitten(-long / 2, -wide / 2 + 1.2, long / 2, -wide / 2 + 0.2, wide / 2 + 1.5), bitten(-long / 2 + 1.0, -2.3, long / 2 - 3.4, -3.6, wide / 2 + 1.5), bitten(-long / 2 + 3.6, 1.3, long / 2 - 7.5, 0.5, wide / 2 + 1.5)]
    for k, front in enumerate(fronts):
        ring = W.Line(ccw(quarry_place(front)), True, 0.35).p[:-1]
        rock_cut(kit, who, W.Line(ring, True, None), (foot - 0.45 if k == 0 else tall[k - 1]) - 0.06, tall[k], 101 + k, wave=0.05, batter=0.05, tone=(1.0, 0.99, 0.97))
        holes = [W.Line(quarry_place(trench), True, 0.3).p[:-1]] if k == 2 else []
        rock_top(kit, who, ring, tall[k], 104 + k, rough=0.09, cell=0.75, holes=holes, tone=(1.0, 0.98, 0.94), stain=0.5, cracked=0.22)
    top = tall[2]
    ring = W.Line(quarry_place(trench), True, 0.3).p[:-1]
    rock_cut(kit, who, W.Line(ccw(ring, -1), True, None), top - 0.68, top, 110, wave=0.04, batter=0.02)
    # El pilar: fuste y cabeza en T, de unos 3,4 metros, todavía unido por debajo.
    tee = np.array([(-2.72, 2.70), (-0.14, 2.64), (-0.10, 2.08), (0.88, 2.04), (0.92, 4.12), (-0.10, 4.14), (-0.14, 3.58), (-2.70, 3.50)]) + [0, 1.2]
    fine = np.vstack([a + (b - a) * np.linspace(0, 1, max(2, int(np.hypot(*(b - a)) / 0.17)), endpoint=False)[:, None] for a, b in zip(tee, np.roll(tee, -1, 0))])
    body = W.smooth(quarry_place(fine + rng.normal(0, 0.012, fine.shape)), 1)[::2]  # esquinas apenas matadas
    rock_cut(kit, who, W.Line(ccw(body), True, None), top - 0.68, top - 0.04, 111, wave=0.015, batter=0.03, tone=(1.14, 1.12, 1.07), mat="caliza")
    rock_top(kit, who, body, top - 0.04, 112, rough=0.015, cell=0.4, tile=1.0, tone=(1.16, 1.14, 1.09), stain=0.1)
    rock_top(kit, who, ring, top - 0.62, 113, rough=0.05, cell=0.45, tone=(0.80, 0.75, 0.68), holes=[body])
    # Lascas y pedazos en los rincones y al pie de los frentes.
    chips = []
    for front, z in zip(fronts, (None, *tall)):
        for x, y in front[front[:, 1] < 3.0]:
            for _ in range(int(rng.integers(3, 8))):
                q = quarry_place((x + rng.normal(0, 0.6), y - abs(rng.normal(0, 0.45)) - 0.12))
                chips.append((*q, float(relief.height(*q)) - 0.03 if z is None else z - 0.05))
    W.loose(kit.part(who), chips, rng, (0.10, 0.44), tone=(0.98, 1.15))
    # Bloques ya cortados, a medio llevar, y tierra y cascajo por encima de los bancos.
    blocks = [(-11.2, -4.6, tall[0]), (-7.2, -4.2, tall[0]), (2.4, -5.2, tall[0]), (7.6, -4.9, tall[0]), (-3.0, -1.4, tall[1]), (4.4, -1.6, tall[1]), (-10.4, 0.4, tall[1]), (-8.2, 5.6, tall[2]), (3.6, 6.2, tall[2]), (-9.4, -8.6, None), (1.6, -8.9, None), (8.8, -8.4, None)]
    W.loose(kit.part(who), [(*quarry_place((x, y)), float(relief.height(*quarry_place((x, y)))) - 0.05 if z is None else z - 0.04) for x, y, z in blocks], rng, (0.8, 1.7), tone=(1.0, 1.12))
    drift = [(*quarry_place((rng.uniform(-long / 2, long / 2 - 3), y + rng.normal(0, 0.7))), z - 0.03) for y, z in ((-4.4, tall[0]), (-0.6, tall[1]), (6.0, tall[2])) for _ in range(46)]
    W.loose(kit.part(who), drift, rng, (0.08, 0.26), tone=(0.9, 1.1))
    kit.build(0.5)


def carvings(relief):
    """Las tallas de bulto: la fiera del pilar 27 y la puerta de piedra del recinto C."""
    import sculpt

    kit = Kit("tallas")
    sculpt.fiera(kit.mesh("fiera", "caliza"))
    sculpt.gate(kit.mesh("entrada-c", "caliza"), relief)
    sculpt.porthole(kit.mesh("entrada-c", "caliza"), relief)
    kit.build(1.8)


# --- Vigas ---------------------------------------------------------------------------------------
BARK, POLE = srgb(134, 106, 78), srgb(172, 140, 102)


def beam(part, a, b, r=0.13, rng=None, color=None, rings=6, sides=7):
    """Tronco descortezado, algo torcido, más grueso por el pie."""
    rng = rng or np.random.default_rng(int(abs(a[0] * 97 + a[1] * 31)) % 9999)
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = np.linspace(0, 1, rings)[:, None]
    p = a * (1 - t) + b * t
    p[1:-1] += rng.normal(0, 0.022, (rings - 2, 3)) * np.linalg.norm(b - a) / 4
    c = np.array(color or POLE) * rng.uniform(0.84, 1.1)
    part.tube(p, list(np.linspace(r * 1.12, r * 0.84, rings)), sides, tuple(c))


def beams_d():
    """Las tres vigas del recinto D, de lado a lado sobre los pilares."""
    part, rng = Part(), np.random.default_rng(3)
    for a, b in P.DATA["vigas_D"]:
        beam(part, a, b, 0.14, rng)
    to_object(part, "vigas-d", "plain", "techos", smooth=True)


LIFTED = ((13.85, -2.3), (12.3, 6.3))  # la viga que están subiendo a C: apoyada en un extremo, en manos en el otro


def beams_c(relief):
    """Vigas a medio poner sobre la mitad norte del recinto C, y la que suben ahora."""
    part, rng = Part(), np.random.default_rng(5)
    head = lambda n, off=0.0: np.array([*slabs.world(n, [(off, 0, 0)])[0][:2], P.PILLARS[n]["base"] + P.PILLARS[n]["alto"]])  # noqa: E731
    for a, b, i, j in (("P37", "P35", 0.35, 0.35), ("P37", "P35", -0.45, -0.40), ("P35", "P47", 0.1, 0.2), ("P35", "P46", -0.3, 0.1), ("P35", "P29", -0.62, 0), ("P35", "P28", -0.70, 0.1), ("P37", "P39", -0.66, 0.1), ("P37", "P45", -0.72, 0), ("P37", "P25", -0.35, 0.1), ("P37", "P27", 0.1, 0.2)):
        p, q = head(a, i), head(b, j)
        d = (q - p) / np.linalg.norm(q - p)
        beam(part, p - d * 0.35 + [0, 0, 0.13], q + d * rng.uniform(0.25, 0.7) + [0, 0, 0.10], rng.uniform(0.095, 0.125), rng)
    (a, b), hand = LIFTED, 2.06
    beam(part, (*a, 4.76), (*b, float(relief.height(*b)) + hand), 0.095, rng)
    to_object(part, "vigas-c", "plain", "techos", smooth=True)


def haul(relief):
    """El trineo con un pilar de unos 3 metros, sobre rodillos, y las dos cuerdas de las que tiran."""
    kit, rng, who = Kit("arrastre"), np.random.default_rng(23), "arrastre"
    c = np.array(P.SITES["arrastre"], float)
    ground = lambda x: float(relief.height(c[0] + x, c[1]))  # noqa: E731
    base = max(ground(x) for x in (-2, -1, 0, 1, 2)) + 0.13
    wood = kit.part(who, "plain")
    for x in np.arange(-2.3, 7.4, 0.62):  # rodillos, los de delante sueltos
        y = rng.normal(0, 0.10)
        z = base - 0.07 if x < 2.2 else ground(x) + 0.07
        wood.tube([(c[0] + x, c[1] + y - 0.95, z), (c[0] + x + rng.normal(0, 0.05), c[1] + y + 0.95, z)], 0.072, 7, tuple(np.array(BARK) * rng.uniform(0.75, 1.15)))
    for s in (-1, 1):
        y = c[1] + s * 0.46
        wood.tube([(c[0] - 2.1, y, base + 0.09), (c[0] + 1.7, y, base + 0.09), (c[0] + 2.35, y, base + 0.30)], [0.10, 0.10, 0.075], 7, POLE)
    for x in (-1.7, -0.6, 0.6, 1.6):
        wood.tube([(c[0] + x, c[1] - 0.66, base + 0.22), (c[0] + x, c[1] + 0.66, base + 0.22)], 0.062, 6, tuple(np.array(POLE) * 0.85))
    # El pilar, tumbado de lado.
    out = [(-1.75, -0.36), (0.55, -0.36), (0.55, -0.62), (1.45, -0.60), (1.45, 0.60), (0.55, 0.62), (0.55, 0.36), (-1.75, 0.36)]
    ring = W.Line(W.smooth(np.array(out), 1), True, 0.22).p[:-1]
    stone = kit.mesh(who, "caliza")
    z0, z1 = base + 0.29, base + 0.70
    place = lambda q: np.asarray(q) + c  # noqa: E731
    line = W.Line(ccw(place(ring)), True, 0.22)
    W.plain(stone, line, lambda s: z0 + 0 * np.asarray(s, float), lambda s: z1 - 0.03 + 0 * np.asarray(s, float), seed=5, wave=0.012, cell=0.2, tile=P.TILES["caliza"], tone=(1.05, 1.03, 0.98))
    W.cover(stone, [line.p[:-1] - line.out[:-1] * 0.02], z1, cell=0.3, seed=6, rough=0.012, tile=P.TILES["caliza"], tone=(1.05, 1.03, 0.98), exact=True, skirt=0.05)
    ropes = kit.part(who, "plain")
    fibre = srgb(176, 152, 108)
    for x in (-1.2, -0.3, 0.9):
        half = 0.42 if x < 0.5 else 0.66
        ropes.tube([(c[0] + x, c[1] + q[0] * half, base + q[1]) for q in ((-1.1, 0.12), (-1.03, 0.67), (0, 0.74), (1.03, 0.67), (1.1, 0.12))], 0.022, 5, fibre)
    for s, y in enumerate(ROPES):
        p = [(c[0] + 2.2, c[1] + (0.42 if y > 0 else -0.42), base + 0.24)]
        for x in np.arange(4.0, 15.6, 1.05):
            p.append((c[0] + x, c[1] + y, ground(x) + 0.955 - 0.03 * ((int(x) + s) % 2)))
        p += [(c[0] + 16.2, c[1] + y, ground(16.2) + 0.55), (c[0] + 16.6, c[1] + y + 0.1, ground(16.6) + 0.04), (c[0] + 17.6, c[1] + y - 0.2, ground(17.6) + 0.03)]
        ropes.tube(p, 0.021, 5, fibre)
    for s in (-1, 1):  # palancas por detrás
        ropes.tube([(c[0] - 2.15, c[1] + s * 0.34, base + 0.02), (c[0] - 3.45, c[1] + s * 0.42, ground(-3.4) + 1.16)], [0.045, 0.035], 6, POLE)
    kit.build(0.6)


ROPES = (1.05, -0.62)  # a qué lado del eje va cada cuerda


def roof_b():
    """Techo del recinto B: vigas en abanico, cañizo y barro, y una losa con hueco por la que se entra."""
    kit, rng, who = Kit("techo-b"), np.random.default_rng(7), "techos"
    ring = W.Ring.rows(P.B, [q for q in P.DATA["anillos"]["B"]["primero"] if q[0] != 250] + [[250, 4.0, 4.75], [290, 4.25, 5.0], [320, 4.5, 5.2]], blur=60)
    edge = ring.at("out", np.arange(0, 360, 4.0), 0.30)
    edge = edge + rng.normal(0, 0.05, edge.shape)
    wide = float(np.mean(ring.r["out"])) + 0.3
    fall = lambda x, y: 6.42 - 0.95 * np.clip(np.hypot(np.asarray(x) - P.B[0], np.asarray(y) - P.B[1]) / wide, 0, 1.1) ** 1.5  # noqa: E731
    hatch = np.array([P.B[0] - 0.5, P.B[1] - 1.9])
    hole = hatch + np.array([(-0.42, -0.42), (0.42, -0.42), (0.42, 0.42), (-0.42, 0.42)])
    mud_roof(kit, who, edge, fall, rng, 61, holes=[hole])
    for r in (1, -1):  # la losa cuadrada, en cuatro lados
        for a, b, c, d in (((-0.72 * r, -0.72), (0.72 * r, -0.72), (0.72 * r, -0.40), (-0.72 * r, -0.40)), ((-0.72, -0.40 * r), (-0.40, -0.40 * r), (-0.40, 0.40 * r), (-0.72, 0.40 * r))):
            q = hatch + np.array([a, b, c, d]) * (1 if r > 0 else -1)
            slab(kit.mesh(who, "caliza"), rng, q, float(fall(*hatch)) + 0.17, 0.2, tilt=0.0)
    poles = kit.part(who, "plain")
    for k, b in enumerate(np.arange(3, 363, 12.0)):  # vigas: del centro al muro, y asoman
        q = ring.at("out", [b], 0.45 + rng.uniform(-0.12, 0.22))[0]
        p = np.array([0.37, -6.92]) if ring.bearing(*q) < 170 or ring.bearing(*q) > 335 else np.array([-2.69, -8.04])
        beam(poles, (*(p + (q - p) * 0.06), 6.02), (*q, float(fall(*q)) - 0.24), 0.085, rng, rings=3, sides=5)
    foot, head = np.array([*(hatch + [0.05, -0.34]), P.LEVEL["B"]]), np.array([*(hatch + [0.05, 0.34]), float(fall(*hatch)) + 1.15])
    copies.ladder(foot, (foot + head) / 2, who, 0.42, probe=(0, 0.35, 2.6))  # en dos tramos, uno sobre otro
    copies.ladder((foot + head) / 2, head, who, 0.42, probe=(0, 0.35, 3.0))
    kit.build(0.6)


def mud_roof(kit, piece, edge, height, rng, seed, thick=0.20, holes=(), cell=0.55, tone=(1, 1, 1)):
    """Azotea de barro sobre cañizo: cara de arriba, canto redondeado y el cañizo que asoma por debajo."""
    ring = ccw(edge)
    line = W.Line(ring, True, 0.32)
    p, out = line.p[:-1], line.out[:-1]
    n = len(p)
    top = p - out * 0.10
    W.cover(kit.mesh(piece, "barro"), [top], lambda x, y: height(x, y) + 0.035 * W.ripple(x, y, 0, seed), cell=cell, seed=seed, tone=tone, rough=0.0, tile=P.TILES["barro"], holes=holes, exact=True, stain=0.18)
    z = height(*top.T) + 0.035 * W.ripple(*top.T, 0, seed)
    rows = np.stack([np.c_[top, z], np.c_[p + out * rng.uniform(-0.02, 0.04, (n, 1)), z - 0.07], np.c_[p - out * 0.03, z - thick * rng.uniform(0.80, 0.98, n)],
                     np.c_[p + out * rng.uniform(-0.03, 0.06, (n, 1)), z - thick - rng.uniform(0.02, 0.05, n)], np.c_[p - out * 0.24, z - thick - 0.07]])  # el cañizo asoma en la cuarta
    f = np.array([(r * n + i, (r + 1) * n + i, (r + 1) * n + (i + 1) % n, r * n + (i + 1) % n) for r in range(4) for i in range(n)])
    run = np.r_[line.s]
    down = np.array([0.0, 0.12, 0.25, 0.34, 0.60])
    flat = np.array([[(run[i], -down[r]), (run[i], -down[r + 1]), (run[i + 1], -down[r + 1]), (run[i + 1], -down[r])] for r in range(4) for i in range(n)])
    c = np.repeat(np.array([(1.0, 1.0, 1.0), (0.97, 0.97, 0.97), (0.74, 0.70, 0.64), (0.82, 0.70, 0.46), (0.44, 0.38, 0.30)]), n, axis=0) * np.array(tone) * rng.uniform(0.90, 1.06, (5 * n, 1))
    for a in range(0, n, 14):
        ids = [r * n + i for r in range(4) for i in range(a, min(a + 14, n))]
        used, back = np.unique(f[ids], return_inverse=True)
        corner = flat[ids].reshape(-1, 2)
        kit.mesh(piece, "barro").add(rows.reshape(-1, 3)[used], back.reshape(-1, 4), corner / P.TILES["barro"], corner, c[used])
