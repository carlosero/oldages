"""Lo que se añade al árbol del Roraima una vez hecho el tronco: el corte con sus tajos, el hueco de Akúli, las raíces y los bejucos.

    .venv/bin/python -I blender/arbol/detalles.py      (después de forma.py y paredes.py)

Los sitios que hacen falta al colocar las copias (dónde se sienta Akúli, por dónde pasa un bejuco) se guardan en `sitios.json`.
"""

import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import plan as P  # noqa: E402
from campo import Noise, normals, only, plates, relax, scatter  # noqa: E402
from comun import place  # noqa: E402
from comun.fields import smoothstep  # noqa: E402
from vestir import carry, charts, flatten, layers, lighten, mixed, refine, rim_of  # noqa: E402

place.choose("pemon")
OUT = place.DATA
PLACES = {}


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


# --- Tubos: raíces, bejucos y labios --------------------------------------------------------------
def tube(path, radius, sides, up=None, flat=1.0, closed=False):
    """Tubo a lo largo de `path`. `up` es hacia dónde queda su lado aplastado (`flat`). Devuelve puntos, caras, metros en el plano y qué lado es."""
    p, r = np.asarray(path, float), np.broadcast_to(np.asarray(radius, float), len(path))
    d = unit(np.roll(p, -1, 0) - np.roll(p, 1, 0) if closed else np.gradient(p, axis=0))
    if up is None:
        a = unit(np.cross(d[0], [0, 0, 1.0] if abs(d[0][2]) < 0.9 else [1.0, 0, 0]))
        frame = []
        for w in d:
            a = unit(a - w * (a @ w))
            frame.append(a)
        a = np.array(frame)
    else:
        a = unit(up - d * (up * d).sum(1, keepdims=True))
    b = np.cross(d, a)
    t = np.linspace(0, 2 * np.pi, sides + 1)
    v = p[:, None] + r[:, None, None] * (np.sin(t)[None, :, None] * b[:, None] + flat * np.cos(t)[None, :, None] * a[:, None])
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    plane = np.stack(np.broadcast_arrays(t[None] * r.mean(), run[:, None]), -1)
    i, j = np.meshgrid(np.arange(len(p) - 1), np.arange(sides), indexing="ij")
    n = sides + 1
    q = np.stack([i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j], -1).reshape(-1, 4)
    return v.reshape(-1, 3), np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]), plane.reshape(-1, 2), np.tile(np.cos(t), len(p))


class Pile:
    """Junta varios tubos en una sola obra, cada uno en su trozo."""

    def __init__(self):
        self.v, self.f, self.c, self.plane, self.part, self.size = [], [], [], [], [], 0

    def add(self, v, f, plane, color):
        self.plane.append(plane[f])
        self.part.append(np.full(len(f), len(self.part)))
        self.v.append(v)
        self.f.append(f + self.size)
        self.c.append(np.broadcast_to(color, (len(v), 3)))
        self.size += len(v)

    def save(self, name, image, tile, seed=0):
        v, f, c, plane, part = (np.concatenate(q) for q in (self.v, self.f, self.c, self.plane, self.part))
        uv, light = layers(plane, part, tile, seed)
        np.savez(OUT / f"{name}.npz", v=v, f=f, color=np.clip(c, 0, 1), tile=uv, light=light, image=image)
        print(name, len(v), "puntos", len(f), "triángulos", len(self.part), "trozos")


# --- El corte -------------------------------------------------------------------------------------
def axes():
    a = np.radians(P.NOTCH["face"])
    return np.array([*P.NOTCH["at"], 0]), np.array([np.sin(a), np.cos(a), 0]), np.array([np.cos(a), -np.sin(a), 0])


def strokes(v, n, along, wide, long, deep, seed):
    """Tajos de hacha: cada golpe deja una cara lisa que se hunde hacia el final y se acaba en un escalón. Metros que se hunde y qué golpe es."""
    seeds = scatter(v, wide * 1.35, seed)
    plate, crack, far = plates(v, along, np.full(len(v), wide), seeds, long, 24)
    rng = np.random.default_rng(seed)
    d = v - v[seeds][plate]
    run = np.clip((d * along).sum(1) / (0.55 * wide * long), -1, 1)
    much = np.clip(rng.normal(1, 0.28, len(seeds)), 0.4, 1.7)[plate]
    return deep * much * (0.50 + 0.42 * run - 0.30 * np.clip(far, 0, 1) ** 2), plate, crack


def lining(wanted=13_000):
    """La madera a la vista dentro del corte. A la izquierda de quien mira, los tajos largos y limpios de Makunaima; a la derecha, los cortos y mellados de Žigé."""
    d = np.load(OUT / "madera-fina.npz")
    v, f, deep = only(d["v"], d["f"], d["cut"][d["f"]].all(1), d["deep"])
    edge0 = v[np.unique(rim_of(f))]
    v, f, deep = only(v, f, ~((normals(v, f)[f].mean(1)[:, 2] > 0.55) & (v[f][:, :, 2].mean(1) < P.NOTCH["floor"])), deep)  # el piso es la cima de verdad
    for _ in range(2):
        v, f, deep = refine(v, f, np.ones(len(f), bool), deep)
    at, face, side = axes()
    s, out = (v - at) @ side, (v - at) @ face
    n = normals(relax(v, f, 8, 0.5), f)
    roof = n[:, 2] < -0.35
    way = np.where(roof[:, None], -face, -face * 0.85 - np.array([0, 0, 0.5]))
    way = way + 0.35 * np.outer(Noise(80)(v, 700), side)
    way = unit(way - n * (way * n).sum(1, keepdims=True))
    hard = smoothstep(120, -120, s + 160 * Noise(81)(v, 600))  # 0 en el lado blando y 1 en el duro
    clean, one, crack1 = strokes(v, n, way, 118.0, 4.2, 46.0, 5)
    bent = way + 0.5 * np.outer(Noise(82)(v, 180), np.array([0, 0, 1.0]))
    rough, two, crack2 = strokes(v, n, unit(bent - n * (bent * n).sum(1, keepdims=True)), 66.0, 1.9, 40.0, 6)
    rough = rough + 13 * Noise(83)(v, 34, 2)
    hold = smoothstep(0, 80, cKDTree(edge0).query(v)[0])  # el borde se queda donde está, para que case con la corteza
    v = v - n * ((clean * (1 - hard) + rough * hard) * hold)[:, None]
    # Color: corteza, albura clara, anillos y duramen.
    rng = np.random.default_rng(9)
    inside = -deep + 26 * Noise(84)(v, 500, 2)
    c = np.tile([1.00, 0.95, 0.84], (len(v), 1))
    c = mixed(c, [0.92, 0.74, 0.56], smoothstep(420, 900, inside))
    ring = 0.5 + 0.5 * np.cos(2 * np.pi * inside / 96)
    c *= (1 - 0.24 * ring**5 * smoothstep(120, 200, inside))[:, None]
    c = mixed(c, [0.34, 0.25, 0.19], smoothstep(150, 118, inside))
    tone = np.where(hard > 0.5, rng.normal(0, 0.09, two.max() + 1)[two], rng.normal(0, 0.055, one.max() + 1)[one])
    c = c * (1 + tone)[:, None] * mixed(np.ones((len(v), 3)), [0.90, 0.80, 0.72], hard)
    lip = np.where(hard > 0.5, crack2, crack1)
    c *= (0.86 + 0.14 * smoothstep(0, 0.16, lip))[:, None]
    v2, f = lighten(v, f, wanted)
    c, n = carry(v, v2, c, n)
    v = v2
    s, out = (v - at) @ side, (v - at) @ face
    m = n[f].mean(1)
    kind = np.where(m[:, 2] < -0.35, 0, np.where(np.abs(m @ side) > np.abs(m @ face), np.where(m @ side > 0, 1, 2), 3))
    part, kind = charts(f, kind)
    kind = np.unique(kind, return_inverse=True)[1] if kind.max() > 3 else kind
    plane = np.stack([np.where((kind == 0)[:, None] | (kind == 3)[:, None], s[f], out[f]), np.where((kind == 0)[:, None], out[f], v[f][:, :, 2])], 2)
    tile, light = layers(flatten(v, f, plane, part), part, P.TILES["madera"], 4)
    np.savez(OUT / "tajo.npz", v=v, f=f, color=np.clip(c, 0, 1), tile=tile, light=light, image="madera")
    print("tajo", len(v), "puntos", len(f), "triángulos", part.max() + 1, "trozos")


# --- El hueco de Akúli ----------------------------------------------------------------------------
def den():
    """Un labio de madera gruesa, como el que hace un árbol alrededor de una herida, y dentro una cueva de piso llano."""
    h = np.load(OUT / "hueco.npz")
    middle, n, one, two, half = (h[k] for k in ("middle", "n", "one", "two", "half"))
    a = np.radians(P.HOLLOW["face"])
    face = np.array([np.sin(a), np.cos(a), 0])
    q = h["edge"] - middle
    turn = np.arctan2(q @ two / half[1], q @ one / half[0])
    order = np.argsort(turn)
    turn, lift = turn[order], (q @ n)[order]
    sides = 30
    t = np.arange(sides + 1) / sides * 2 * np.pi - np.pi
    lift = np.interp(t, turn, ndi.gaussian_filter1d(lift, 3, mode="wrap"), period=2 * np.pi)
    ring = middle + np.outer(np.cos(t) * half[0], one) + np.outer(np.sin(t) * half[1], two) + np.outer(lift, n)
    noise = Noise(85)
    pile = Pile()
    fat = 46 + 20 * noise(ring, 210, 2) - 9 * np.sin(t)  # más gordo por abajo
    ring = ring + np.outer(np.cos(t), one) * (fat * 0.30)[:, None] + np.outer(np.sin(t), two) * (fat * 0.30)[:, None] - np.outer(fat * 0.30, n)
    fat[-1] = fat[0]
    v, f, plane, up = tube(np.vstack([ring, ring[1:2]])[:-1], fat, 9, up=np.broadcast_to(n, ring.shape))
    v = v + 7 * np.stack([Noise(86 + k)(v, 60) for k in range(3)], 1)
    k = np.arange(len(v)) // 10
    v[k == sides] = v[k == 0]
    c = np.tile([0.50, 0.47, 0.42], (len(v), 1)) * (0.78 + 0.22 * up)[:, None]
    pile.add(v, f, plane, c)
    pile.save("hueco-labio", "corteza", P.TILES["corteza"], 6)
    # La cueva: aros cada vez más adentro. El piso se aplana para que Akúli se siente.
    floor = middle[2] - half[1] * two[2] + 52
    inward = unit(-(0.80 * face + 0.20 * n))
    steps = [(0.98, 0.0), (1.12, 0.10), (1.24, 0.26), (1.27, 0.46), (1.16, 0.66), (0.92, 0.84), (0.55, 0.96), (0.02, 1.0)]
    v = np.array([middle + np.outer(np.cos(t) * half[0] * w, one) + np.outer(np.sin(t) * half[1] * w, two) + np.outer(lift * (1 - s) ** 2, n) + inward * P.HOLLOW["deep"] * s for w, s in steps])
    v += (16 * np.stack([Noise(88 + k)(v.reshape(-1, 3), 120, 2) for k in range(3)], 1)).reshape(v.shape) * np.array([0.2, *[1] * 7])[:, None, None]
    v[:, -1] = v[:, 0]
    low = v[..., 2] < floor
    v[1:, :, 2] = np.where(low, floor + 0.10 * (v[..., 2] - floor), v[..., 2])[1:]
    run = np.vstack([np.zeros(sides + 1), np.cumsum(np.linalg.norm(np.diff(v, axis=0), axis=2), 0)])
    m = sides + 1
    i, j = np.meshgrid(np.arange(len(steps) - 1), np.arange(sides), indexing="ij")
    q = np.stack([i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j], -1).reshape(-1, 4)
    f = np.concatenate([q[:, [0, 2, 1]], q[:, [0, 3, 2]]])
    plane = np.stack(np.broadcast_arrays(t[None] * 170, run), -1).reshape(-1, 2)
    v = v.reshape(-1, 3)
    c = np.tile([0.60, 0.48, 0.36], (len(v), 1)) * (1 + 0.16 * noise(v, 90))[:, None]
    c *= np.repeat(np.linspace(1.0, 0.45, len(steps)), m)[:, None]
    pile = Pile()
    pile.add(v, f, plane, c)
    pile.save("hueco-cueva", "madera", P.TILES["madera"], 7)
    seat = middle + inward * 95 + one * 28
    PLACES.update(akuli=[*seat[:2], floor + 2], fuego=[*(middle + inward * 150 - one * 82)[:2], floor + 4], comida=[*(middle + inward * 235 + one * 20)[:2], floor + 2],
                  tapa=(middle + one * 265 + n * 58 - two * 20).tolist(), hueco={"n": n.tolist(), "one": one.tolist(), "two": two.tolist(), "middle": middle.tolist()})


# --- Las raíces que agarran la pared ----------------------------------------------------------------
def roots(seed=31):
    """Lenguas de raíz: nacen en la falda del tronco, pasan por el borde de la cima y bajan pegadas a la roca. Delante del corte no hay ninguna."""
    rng = np.random.default_rng(seed)
    wall = np.load(OUT / "pared-roraima.npz")
    w, wn = wall["v"], normals(relax(wall["v"], wall["f"], 3, 0.5), wall["f"])
    ring = np.load(OUT / "contornos-pemon.npz")["roraima"]
    walk = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[ring, ring[:1]], axis=0), axis=1))]
    whole = walk[-1]
    on = lambda s: np.stack([np.interp(s % whole, walk, np.r_[ring[:, k], ring[0, k]]) for k in (0, 1)], -1)  # noqa: E731
    at, face, side = axes()
    tree = cKDTree(w * [1, 1, 1.6])
    m = np.load(OUT / "madera-fina.npz")
    skin, skin_n = m["v"], normals(relax(m["v"], m["f"], 6, 0.6), m["f"])
    low = (skin[:, 2] < 3500) & ~m["cut"]
    skin, skin_n = skin[low], skin_n[low]
    bark = cKDTree(skin)
    pile = Pile()

    def lay(s, z, r, sides, sunk=None):
        """Un camino pegado a lo que haya: corteza por encima del borde y roca por debajo. `sunk`, cuánto se hunde en ella, en gruesos."""
        p, out = np.c_[on(s), z], np.zeros((len(z), 3))
        for j in np.nonzero(z > 2745)[0][::-1]:  # de abajo arriba, siguiendo la corteza
            q = np.r_[p[min(j + 1, len(z) - 1), :2], z[j]]
            i = bark.query(q, k=5)[1]
            p[j, :2], out[j] = skin[i].mean(0)[:2], unit(skin_n[i].mean(0))
        below = z <= 2745
        i = tree.query(p[below] * [1, 1, 1.6], k=5)[1]
        out[below] = unit(wn[i].mean(1) * [1, 1, 0.4])
        p[below, :2] = w[i].mean(1)[:, :2]
        p += out * (r * (0.30 if sunk is None else sunk))[:, None]
        for _ in range(3):
            p[1:-1], out[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4, (out[:-2] + 2 * out[1:-1] + out[2:]) / 4
        v, f, plane, up = tube(p, r, sides, up=out, flat=0.66)
        v = v + 6 * np.stack([Noise(90 + c)(v, 80) for c in range(3)], 1)
        v[sides::sides + 1] = v[0::sides + 1]
        c = np.outer(0.70 + 0.30 * up, np.array([0.50, 0.49, 0.47]) * rng.uniform(0.86, 1.1))
        c = mixed(c, [0.25, 0.34, 0.20], 0.55 * smoothstep(0.2, 0.9, Noise(94)(v, 210)))
        pile.add(v, f, plane, c)

    den_at = np.load(OUT / "hueco.npz")["middle"][:2]
    s0, count = 0.0, 0
    while s0 < whole:
        s0 += rng.uniform(330, 860)
        p0 = np.r_[on(s0), 0]
        if (abs((p0 - at) @ side) < 1800 and (p0 - at) @ face > -300) or s0 > whole - 200:
            continue
        if np.linalg.norm(p0[:2] - den_at) < 520:  # sin tapar el hueco de Akúli
            continue
        size = np.exp(rng.normal(-0.05, 0.36))
        end = 2745 - np.clip(rng.uniform(190, 420) * size**0.6, 90, 500)
        t = np.linspace(0, 1, 17)
        z = np.interp(t, [0, 0.42, 1], [2745 + 420 * size**0.5, 2745, end])
        s = s0 + rng.normal(0, 70) * t + 34 * np.sin(t * rng.uniform(6, 10) + rng.uniform(0, 6)) * smoothstep(0.3, 0.7, t)
        r = 84 * size * (0.62 + 0.38 * smoothstep(0, 0.3, t)) * (1 - 0.84 * smoothstep(0.36, 1.0, t))
        lay(s, z, np.maximum(r, 7), 6, np.interp(t, [0, 0.12, 0.36, 1], [-1.25, -0.55, 0.22, 0.30]))
        count += 1
        for k in range(int(rng.integers(1, 3 + (size > 1)))):  # se abre en dedos
            j = int(rng.integers(6, 10))
            u = np.linspace(0, 1, 9)
            way = rng.choice([-1, 1]) if k == 0 else -way
            lay(s[j] + way * rng.uniform(90, 230) * size**0.5 * u**0.8, z[j] + (rng.uniform(0.55, 1.0) * (end - z[j]) - 20) * u, np.maximum(r[j] * 0.72 * (1 - 0.80 * u), 6), 5)
    print("raíces", count)
    pile.save("raices", "corteza", P.TILES["corteza"], 8)


# --- Los bejucos ----------------------------------------------------------------------------------
def vines(seed=17):
    """Bejucos que trepan pegados al tronco y otros que cuelgan de las ramas bajas, en el lado del que da el sol de la tarde."""
    rng = np.random.default_rng(seed)
    d = np.load(OUT / "madera-fina.npz")
    v0, share, deep = d["v"], d["share"], d["deep"]
    n0 = normals(relax(v0, d["f"], 5, 0.6), d["f"])
    bark = cKDTree(v0)
    axis = np.array(P.AXIS)
    pile, tops, leaves = Pile(), [], []

    def finish(path, r, name=None):
        v, f, plane, up = tube(path, r, 6)
        tone = np.array([0.40, 0.44, 0.27]) * rng.uniform(0.82, 1.2)
        pile.add(v, f, plane, np.outer(0.80 + 0.20 * up, tone))
        for k in range(2, len(path) - 1, 3):
            leaves.append([*(path[k] + rng.normal(0, 22, 3)), rng.uniform(46, 88)])
        if name:
            PLACES[name] = path.round(1).tolist()

    # Los que trepan: suben por la corteza dando vueltas.
    for k in range(9):
        turn = np.radians(rng.uniform(205, 300)) if k else np.radians(244)
        twist = rng.uniform(0.35, 0.95) * rng.choice([-1, 1]) if k else 0.42
        z = np.arange(rng.uniform(3500, 4100) if k else 3700, rng.uniform(6400, 7300) if k else 7000, 105.0)
        t = (z - z[0]) / (z[-1] - z[0])
        a = turn + twist * t + 0.05 * np.sin(t * 21 + k)
        far = np.interp(z, [3500, 4500, 5500, 7000], [3300, 2350, 1800, 1420])
        q = np.c_[axis[0] + far * np.sin(a), axis[1] + far * np.cos(a), z]
        for _ in range(3):
            i = bark.query(q)[1]
            q = np.c_[v0[i][:, :2] * 0.7 + q[:, :2] * 0.3, z]
        i = bark.query(q, k=6)[1]
        r = rng.uniform(15, 24) if k else 25.0
        path = v0[i].mean(1) + unit(n0[i].mean(1)) * (r * 0.7 + 6)
        path[:, 2] = z
        for c in range(3):
            path[:, c] = ndi.gaussian_filter1d(path[:, c], 1.4, mode="nearest")
        finish(path, r * (1 - 0.45 * t), "kali" if k == 0 else None)
    # Los que cuelgan: de una rama baja a la falda del tronco, o sueltos.
    low = np.nonzero((share > 0.75) & (n0[:, 2] < -0.45) & (v0[:, 2] < 7500) & (deep > -40))[0]
    a = np.degrees(np.arctan2(v0[low, 0] - axis[0], v0[low, 1] - axis[1])) % 360
    far = np.hypot(v0[low, 0] - axis[0], v0[low, 1] - axis[1])
    low = low[(a > 195) & (a < 300) & (far > 1900) & (far < 4600)]
    for k in range(8):
        top = v0[rng.choice(low)] + [0, 0, 20]
        r = rng.uniform(12, 19)
        if k % 2:
            way = unit(np.r_[top[:2] - axis, 0])
            foot = np.r_[axis + way[:2] * 3500, 3900]
            i = bark.query(foot)[1]
            foot = v0[i]
            sag = rng.uniform(500, 900)
        else:
            foot = top + [rng.normal(0, 160), rng.normal(0, 160), -rng.uniform(1100, 2000)]
            sag = 0
        size = np.linalg.norm(foot - top)
        t = np.linspace(0, 1, int(size / 120) + 3)
        path = top + (foot - top) * t[:, None] - np.outer(sag * 4 * t * (1 - t) * 0.5, [0, 0, 1.0])
        path[:, 0] += 26 * np.sin(t * 13 + k) * np.sin(np.pi * t)
        path[:, 1] += 26 * np.cos(t * 11 + k) * np.sin(np.pi * t)
        finish(path, r * (1 - 0.35 * t))
        tops.append(top.round().tolist())
    pile.save("bejucos", "corteza", P.TILES["corteza"], 9)
    np.savez(OUT / "bejucos-hojas.npz", at=np.array(leaves)[:, :3], size=np.array(leaves)[:, 3])
    print("hojas de bejuco", len(leaves))


if __name__ == "__main__":
    what = sys.argv[1:] or ["corte", "hueco", "raíces", "bejucos"]
    kept = OUT / "sitios.json"
    if kept.exists():
        PLACES.update(json.loads(kept.read_text()))
    for name, make in (("corte", lining), ("hueco", den), ("raíces", roots), ("bejucos", vines)):
        if name in what:
            make()
    kept.write_text(json.dumps(PLACES))
