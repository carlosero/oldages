"""Las paredes de las tres montañas, el suelo recortado en disco y el corte que enseña las rocas de debajo.

    .venv/bin/python -I blender/arbol/paredes.py

- **Las paredes** siguen el contorno medido. Los bloques, las repisas y los chorretes son nuestros.
- **El corte** va en dos piezas: `arenisca`, las capas casi tumbadas de la montaña que corta el borde, y `ceniza`,
  las rocas de debajo, con sus tobas, inclinadas unos cinco grados hacia el nordeste.
"""

import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import plan as P  # noqa: E402
from campo import Noise  # noqa: E402
from comun import place  # noqa: E402
from comun.fields import smoothstep  # noqa: E402
from vestir import clip, layers, mixed  # noqa: E402

place.choose("pemon")
OUT = place.DATA
RELIEF = np.load(OUT / "relief-pemon.npz")
TILE = P.TILES["rock"]
R0 = P.RIM


def sample(name, p):
    g = RELIEF[name] if isinstance(name, str) else name
    s = (g.shape[0] - 1) / (2 * P.HALF)
    return ndi.map_coordinates(g, [(P.HALF - p[..., 1]) * s, (p[..., 0] + P.HALF) * s], order=1, mode="nearest")


def outward(name, p):
    """Hacia dónde se sale de la montaña más deprisa. La rejilla es positiva dentro."""
    e = 16.0
    d = np.stack([sample(name, p + [e, 0]) - sample(name, p - [e, 0]), sample(name, p + [0, e]) - sample(name, p - [0, e])], -1) / (2 * e)
    size = np.linalg.norm(d, axis=-1, keepdims=True)
    return -d / np.maximum(size, 1e-3), size[..., 0]


FAR = np.array([-60.0, -45, -30, -15, 0, 15, 30, 45, 60, 75, 90])  # metros por fuera del contorno


def combed(name, ring):
    """Para cada punto del contorno, el camino recto hacia fuera y hacia dentro. En los cañones se para en el medio."""
    k0 = int(np.nonzero(FAR == 0)[0][0])
    out = np.zeros((len(FAR), len(ring), 2))
    out[k0] = ring
    for way, order in ((1, range(k0 + 1, len(FAR))), (-1, range(k0 - 1, -1, -1))):
        p = ring.copy()
        for k in order:
            d, size = outward(f"in_{name}", p)
            q = p + way * 15.0 * d
            gain = way * (sample(f"in_{name}", p) - sample(f"in_{name}", q))
            p = np.where((gain > 6)[:, None], q, p)
            out[k] = p
    return np.stack([ndi.gaussian_filter1d(out[..., c], 0.8, axis=1, mode="wrap") for c in (0, 1)], -1)


def blocks(run, whole, low, high, rng):
    """Un número al azar por cada bloque de la pared, de `low` a `high` metros de ancho."""
    cuts = [0.0]
    while cuts[-1] < whole:
        cuts.append(cuts[-1] + rng.uniform(low, high))
    cuts = np.array(cuts) * whole / cuts[-1]
    return rng.normal(0, 1, len(cuts))[np.searchsorted(cuts, run, "right") - 1]


def wall(name, piece, seed, step=30.0):
    rng = np.random.default_rng(seed)
    ring = np.load(OUT / "contornos-pemon.npz")[name]
    x, y = ring.T
    if ((x * np.roll(y, -1) - np.roll(x, -1) * y).sum()) < 0:
        ring = ring[::-1]
    walk = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[ring, ring[:1]], axis=0), axis=1))]
    whole = walk[-1]
    n = int(whole / step)
    run = np.arange(n) / n * whole
    ring = np.stack([np.interp(run, walk, np.r_[ring[:, k], ring[0, k]]) for k in (0, 1)], 1)
    ring = np.stack([ndi.gaussian_filter1d(ring[:, k], 1.1, mode="wrap") for k in (0, 1)], 1)
    lanes = combed(name, ring)

    def spot(d):
        """Punto a `d` metros por fuera del contorno, columna a columna."""
        i = np.clip(np.searchsorted(FAR, d, "right") - 1, 0, len(FAR) - 2)
        t = ((d - FAR[i]) / (FAR[i + 1] - FAR[i]))[:, None]
        c = np.arange(n)
        return lanes[i, c] * (1 - t) + lanes[i + 1, c] * t

    soft = lambda a, s: ndi.gaussian_filter1d(a, s, mode="wrap")  # noqa: E731
    foot = soft(np.minimum(sample("z", lanes[-1]), sample("z", lanes[-2])), 2) - 38
    top = soft(sample("z", lanes[0]), 1.2)
    tall = np.maximum(top - foot, 40)
    big = Noise(seed)(np.c_[ring, run * 0], 480, 2)
    ledge = [0.27 + 0.05 * Noise(seed + 1)(np.c_[ring, run * 0], 1500), 0.53 + 0.05 * Noise(seed + 2)(np.c_[ring, run * 0], 1300), 0.78 + 0.04 * Noise(seed + 3)(np.c_[ring, run * 0], 1100)]
    wide = [np.clip(13 + 9 * blocks(run, whole, 90, 260, rng), 0, 30) for _ in ledge]
    shared = blocks(run, whole, 45, 150, rng)
    own = [blocks(run, whole, 40, 130, rng) for _ in range(4)]
    cracks = (np.abs(np.diff(shared, append=shared[:1])) > 1.5).astype(float)
    push = lambda k: 9.0 * (0.65 * shared + 0.55 * own[k]) + 10 * big - 14 * cracks  # noqa: E731
    e = 0.013
    rows = [  # altura (de 0 a 1), metros por fuera y repisa a la que pertenece
        (np.zeros(n), 84 + 0 * run, 0), (0.09 + 0 * run, 62 + 8 * big, 0), (ledge[0] - e, 27 + sum(wide) + 0.6 * push(0), 0),
        (ledge[0] + e, 25 + wide[1] + wide[2] + push(1), 1), ((ledge[0] + ledge[1]) / 2, 24 + wide[1] + wide[2] + push(1) + 3 * own[0], 1), (ledge[1] - e, 24 + wide[1] + wide[2] + push(1), 1),
        (ledge[1] + e, 22 + wide[2] + push(2), 2), ((ledge[1] + ledge[2]) / 2, 21 + wide[2] + push(2) + 3 * own[1], 2), (ledge[2] - e, 21 + wide[2] + push(2), 2),
        (ledge[2] + e, 19 + push(3), 3), (0.90 + 0 * run, 18 + push(3) + 3 * own[2], 3), (0.975 + 0 * run, 13 + 0.8 * push(3), 3),
    ]
    v = [np.c_[spot(np.clip(d, 16.5, 88)), foot + t * tall] for t, d, _ in rows]
    v.append(np.c_[spot(-13 + 0 * run), sample("z", spot(-32 + 0 * run)) + 5 + 5 * np.clip(shared, -1, 1.5)])
    v.append(np.c_[spot(-52 + 0 * run), sample("z", spot(-52 + 0 * run)) - 5])
    v = np.array(v)
    m = len(v)
    # La imagen va por altura, como las capas de verdad, y se guardan unos metros para cada repisa.
    climb = v[..., 2] + 12.0 * np.arange(m)[:, None]
    climb[-2:] = climb[-3] + np.array([[30.0], [69.0]])
    # La primera columna se repite al final para que la imagen no dé marcha atrás.
    v, climb = np.concatenate([v, v[:, :1]], 1), np.concatenate([climb, climb[:, :1]], 1)
    run = np.r_[run, whole]
    i, j = np.meshgrid(np.arange(m - 1), np.arange(n), indexing="ij")
    a, b, c, d = i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j
    f = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)])
    s, z = np.tile(run, m), v[..., 2].ravel()
    row = np.repeat(np.arange(m), n + 1)
    at = np.c_[v[..., :2].reshape(-1, 2), z]
    # Color: franjas de roca, chorretes negros, desconchones claros y verde en las repisas y el pie.
    c = np.tile([0.66, 0.73, 0.84], (len(z), 1))
    c = mixed(c, [0.86, 0.86, 0.88], 0.7 * smoothstep(0.15, 0.9, Noise(seed + 10)(np.c_[at[:, :2] * 0.06, z], 125)))
    c = mixed(c, [0.50, 0.58, 0.74], 0.7 * smoothstep(0.15, 0.9, Noise(seed + 11)(np.c_[at[:, :2] * 0.06, z], 150)))
    c = mixed(c, [0.95, 0.80, 0.70], 0.65 * smoothstep(0.55, 0.95, Noise(seed + 12)(at, 210)))
    c = mixed(c, [0.24, 0.30, 0.38], 0.72 * smoothstep(0.25, 0.85, Noise(seed + 13)(np.c_[at[:, :2], z * 0.13], 46) + 0.35 * Noise(seed + 14)(np.c_[at[:, :2], z * 0.2], 330)))
    c *= (1 + 0.10 * np.tile(np.r_[shared, shared[:1]], m))[:, None] * (1 - 0.35 * np.tile(np.r_[cracks, cracks[:1]], m))[:, None]
    under = np.isin(row, (2, 5, 8)) * 1.0
    c *= (1 - 0.18 * under)[:, None]
    green = np.where(row <= 1, 0.95, np.where(np.isin(row, (3, 6, 9)), 0.55, np.where(row == 2, 0.35, 0.0))) * smoothstep(-0.55, 0.35, Noise(seed + 15)(at, 260) + (row <= 1))
    c = mixed(c, [0.135, 0.235, 0.150], green)
    v = v.reshape(-1, 3)
    v, f, s, climb, c, _ = clip(v, f, np.hypot(*v[:, :2].T) - R0, s, climb.ravel(), c)
    at_ = v
    part = np.floor(s[f].mean(1) / 1500).astype(int)
    part = np.unique(part, return_inverse=True)[1].ravel()
    along = s + 60 * Noise(seed + 16)(np.c_[at_[:, :2], 0 * at_[:, 2]], 1100)
    tile, light = layers(np.stack([along[f], climb[f]], 2), part, TILE, seed, aligned=True)
    np.savez(OUT / f"pared-{name}.npz", v=v, f=f, color=c, tile=tile, light=light, image="rock")
    print(name, len(v), "puntos", len(f), "triángulos", "| alto medio", tall.mean().round(), "de", tall.min().round(), "a", tall.max().round())
    return v


def disc():
    """El suelo recortado. Devuelve su borde: ángulo y altura."""
    d = np.load(OUT / "ground-pemon.npz")
    v, f = d["v"].astype(float), d["f"].astype(np.int64)
    v, f, fresh = clip(v, f, np.hypot(*v[:, :2].T) - R0)
    np.savez(OUT / "disco.npz", v=v, f=f)
    rim = v[fresh]
    a = np.arctan2(rim[:, 1], rim[:, 0])
    order = np.argsort(a)
    a, z = a[order], rim[order, 2]
    keep = np.r_[True, np.diff(a) > 1e-5]
    print("suelo", len(v), "puntos", len(f), "triángulos | borde", keep.sum())
    return a[keep], z[keep]


def section(shell):
    """Dónde corta el borde a la piel de una pared: sus puntos sobre el círculo."""
    r = np.hypot(*shell[:, :2].T)
    q = shell[np.abs(r - R0) < 0.6]
    return np.arctan2(q[:, 1], q[:, 0]), q[:, 2]


# --- El corte ------------------------------------------------------------------------------------
DIP = np.tan(np.radians(5.0))


def lean(q):
    """Lo que bajan hacia el nordeste, a cada rumbo del borde, las capas de debajo."""
    return -DIP * R0 * (np.cos(q) + np.sin(q)) / np.sqrt(2)


def old_beds(seed=4):
    """Las rocas de debajo, de abajo arriba: grosor, color, cuánto sale o se mete, y cuánto se parte en bloques.

    Bancos gruesos de arenisca, paquetes de capas finas y, entre ellos, tobas rojizas y verdosas, más blandas.
    """
    rng = np.random.default_rng(seed)
    sands = [(0.60, 0.62, 0.66), (0.50, 0.53, 0.58), (0.68, 0.66, 0.64), (0.56, 0.55, 0.60), (0.63, 0.59, 0.58)]
    reds, greens = [(0.47, 0.36, 0.35), (0.42, 0.33, 0.34), (0.52, 0.41, 0.38)], [(0.36, 0.42, 0.43), (0.40, 0.45, 0.43)]
    out, high, k = [], -1500.0, 0
    while high < 3700:
        out.append((rng.uniform(130, 330), sands[k % 5], rng.uniform(-2, 7), 1.0))
        if k % 3 == 1:  # un paquete de capas finas
            for n in range(rng.integers(3, 6)):
                out.append((rng.uniform(16, 46), np.array(sands[(k + n + 1) % 5]) * rng.uniform(0.78, 1.08), -10 if n % 2 == 0 else 4, 0.6))
        soft = reds[k % 3] if k % 2 == 0 else greens[(k // 2) % 2]
        out.append((rng.uniform(24, 60) if k % 4 else rng.uniform(80, 130), soft, rng.uniform(-24, -14), 0.35))
        if k % 4 == 3:
            out.append((rng.uniform(14, 30), np.array(soft) * 1.25, -8, 0.4))
        high = -1500 + sum(q[0] for q in out)
        k += 1
    return -1500.0, out


def new_beds(seed=8):
    """La arenisca de las montañas: casi tumbada, con bancos de grosor muy distinto."""
    rng = np.random.default_rng(seed)
    tones = [(0.62, 0.68, 0.78), (0.86, 0.84, 0.84), (0.48, 0.53, 0.64), (0.76, 0.73, 0.75), (0.92, 0.82, 0.74), (0.55, 0.56, 0.62), (0.82, 0.76, 0.72)]
    out, high, k = [], 0.0, 0
    while high < 760:
        thick = rng.choice([rng.uniform(9, 20), rng.uniform(26, 50), rng.uniform(70, 125)], p=[0.42, 0.33, 0.25])
        out.append((thick, np.array(tones[rng.integers(7)]) * rng.uniform(0.92, 1.06), rng.uniform(-16, -6) if thick < 21 else rng.uniform(-3, 6), 1.0 if thick > 25 else 0.4))
        high += thick
        k += 1
    return float(P.WALL_FOOT), out


def columns(first, last, gap, cracks, seed):
    """Rumbos de las columnas, y en cada grieta tres muy juntas. Devuelve también qué grieta es cada una y si es su centro."""
    rng = np.random.default_rng(seed)
    many = max(int((last - first) * R0 / gap), 2)
    a = np.linspace(first, last, many + 1)
    where = np.sort(rng.uniform(first + 60 / R0, last - 60 / R0, cracks))
    where = where[np.r_[True, np.diff(where) * R0 > 130]]
    half = rng.uniform(8, 17, len(where)) / R0
    a = a[np.abs(a[:, None] - where).min(1) * R0 > 34] if len(where) else a
    q = np.concatenate([a, where - half, where, where + half])
    who = np.concatenate([np.full(len(a), -1), *[np.arange(len(where))] * 3])
    mid = np.concatenate([np.zeros(len(a) + len(where), bool), np.ones(len(where), bool), np.zeros(len(where), bool)])
    order = np.argsort(q)
    return q[order], who[order], mid[order]


def strata(name, a, who, mid, low, high, start, beds, tilt, dark, seed, sway=1.0):
    """Las capas del corte con bulto: los bancos duros salen, los blandos se meten, y las grietas los cruzan de arriba abajo."""
    rng = np.random.default_rng(seed)
    n, m = len(a), len(beds)
    ring = np.c_[R0 * np.cos(a), R0 * np.sin(a)]
    flat = np.c_[ring, 0 * a]
    # Alturas de cada límite: la inclinación, unas ondas largas que comparten todas y otras cortas de cada una.
    level = start + np.r_[0, np.cumsum([q[0] for q in beds])]
    wave = sway * 46 * Noise(seed + 1)(flat, 4600, 2)
    line = np.stack([level[k] + tilt + wave + sway * (17 * Noise(seed + 20 + k)(flat, 1400) + 8 * Noise(seed + 90 + k)(flat, 480)) for k in range(m + 1)])
    for k in range(m):  # una capa adelgaza, y las finas a ratos se acaban, pero no se da la vuelta
        slim = 0.45 if beds[k][0] > 45 else np.clip(0.55 + 0.9 * Noise(seed + 300 + k)(flat, 2100), 0.02, 1)
        line[k + 1] = np.maximum(line[k + 1], line[k] + slim * beds[k][0])
    line = np.clip(line, low, high)
    line[0], line[-1] = low, high
    # Cuánto se mete cada columna en cada capa: bloques, y grietas que cruzan varias capas.
    walk = (a - a[0]) * R0
    shut = smoothstep(0, 90, walk) * smoothstep(0, 90, walk[-1] - walk)
    count = who.max() + 1
    begin = rng.uniform(low.min(), high.max(), max(count, 1))
    reach = np.exp(rng.normal(np.log(520), 0.55, max(count, 1)))
    rows, tone, climb, body = [], [], [], []
    for k, (thick, colour, out, hard) in enumerate(beds):
        blocks_ = blocks(walk, walk[-1], 90, 420, rng)
        # Una grieta no baja a plomo: cada capa la corre un poco.
        slip = rng.normal(0, 13, max(count, 1))[who] * (who >= 0) / R0
        round_a = np.c_[R0 * np.cos(a + slip), R0 * np.sin(a + slip)]
        middle = (line[k] + line[k + 1]) / 2
        split = (who >= 0) & (np.abs(middle - begin[who]) < reach[who])
        push = out + hard * 5.5 * blocks_ + 5 * Noise(seed + 160 + k)(flat, 800)
        push = np.where(split & mid, -46, push) - np.where(split & ~mid, 3, 0)
        for z, round_ in ((line[k], -2.0), (line[k + 1], -3.0)):
            fade = smoothstep(0, 26, z - low) * smoothstep(0, 26, high - z) * shut  # en las orillas acaba a ras del borde
            d = np.clip(push + round_, -48, 9) * fade
            here = np.c_[np.where((fade > 0.99)[:, None], round_a, ring) * (1 + d / R0)[:, None], z]
            rows.append(here)
            climb.append(z + 14 * k)  # la imagen sube con la altura, y se guardan 14 metros para cada escalón
            shade = np.interp(z, [0, 500, 1400, 2700], dark) * (1 + 0.07 * blocks_) * np.where(split & mid, 0.30, np.where(split, 0.82, 1.0))
            tone.append(np.asarray(colour)[None] * shade[:, None])
            body.append(k)
    v, climb, c = np.array(rows), np.array(climb), np.array(tone)
    i, j = np.meshgrid(np.arange(len(rows) - 1), np.arange(n - 1), indexing="ij")
    p, q, r, s = i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j
    f = np.concatenate([np.stack([p, q, r], -1).reshape(-1, 3), np.stack([p, r, s], -1).reshape(-1, 3)])
    v, c, climb = v.reshape(-1, 3), c.reshape(-1, 3), climb.ravel()
    area = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2
    f = f[area > 6]
    # La imagen se estira y se encoge un poco a lo largo de cada capa: así no se nota cada cuánto se repite.
    along = np.tile(walk, len(rows))
    warp = np.concatenate([130 * Noise(seed + 400 + k)(flat, 1500) for k in body])
    bed = np.repeat(np.array(body), n)
    # Cada capa coge la imagen de otro sitio y a otra escala, para que no se vea que se repite.
    scale, slide = rng.uniform(0.8, 1.3, m), rng.uniform(0, TILE, (m, 2))
    return {"v": v, "f": f, "c": c, "u": np.c_[along, climb], "warp": warp, "bed": bed, "scale": scale, "slide": slide, "name": name}


def finish(parts, name, seed, piece_size):
    """Junta los trozos de una obra, les da color y reparte su imagen."""
    v, f, c, u, w, beds, n = [], [], [], [], [], [], 0
    for q in parts:
        owner = q["bed"][q["f"]].max(1)  # el escalón entre dos capas es de la de arriba
        place_ = q["u"] + np.c_[q.get("warp", 0 * q["u"][:, 0]), 0 * q["u"][:, 0]]
        w.append(place_[q["f"]] * q["scale"][owner][:, None, None] + q["slide"][owner][:, None])
        beds.append(owner + 100 * len(beds))
        u.append(q["u"][q["f"]] + [0, 9000.0 * len(u)])
        v.append(q["v"])
        c.append(q["c"])
        f.append(q["f"] + n)
        n += len(q["v"])
    v, c, f, u, w, beds = (np.concatenate(q) for q in (v, c, f, u, w, beds))
    used, f = np.unique(f, return_inverse=True)
    f = f.reshape(-1, 3)
    v, c = v[used], c[used]
    # Manchas grandes, chorretes que bajan y vetas claras: una roca cortada no es de un color liso.
    flat = np.c_[v[:, :2], v[:, 2] * 0.12]
    c = mixed(c, c * [1.10, 1.02, 0.92], 0.8 * smoothstep(0.1, 0.8, Noise(seed)(v, 900, 2)))
    c *= (1 + 0.16 * Noise(seed + 1)(v, 420, 2))[:, None]
    c *= (1 - 0.34 * smoothstep(0.30, 0.95, Noise(seed + 2)(flat, 210) + 0.4 * Noise(seed + 3)(v, 1500)))[:, None]
    part = np.unique(np.floor(u[:, :, 0].mean(1) / piece_size) + 100 * np.floor(u[:, :, 1].mean(1) / 9000 + 0.2), return_inverse=True)[1].ravel()
    _, light = layers(u, part, TILE, seed, aligned=True)
    # Cada capa de cada trozo empieza a contar cerca de cero: así sus triángulos comparten los puntos.
    group = np.unique(part * 1000 + beds, return_inverse=True)[1].ravel()
    low = np.full((group.max() + 1, 2), np.inf)
    np.minimum.at(low, group, (w / TILE).min(1))
    tile = (w / TILE - np.floor(low)[group][:, None]).reshape(-1, 2)
    np.savez(OUT / f"{name}.npz", v=v, f=f, color=np.clip(c, 0, 1), tile=tile, light=light, image="rock")
    print(name, len(v), "puntos", len(f), "triángulos")


def ribbon(a, low, high, colours, name="tierra"):
    """Una franja lisa a ras del borde, con una columna en cada punto del suelo: remata el corte por arriba."""
    n = len(a)
    v = np.concatenate([np.c_[R0 * np.cos(a), R0 * np.sin(a), z] for z in (low, high)])
    j = np.arange(n - 1)
    tall = high - low
    f = np.concatenate([np.c_[j, j + 1, n + j + 1][tall[1:] > 0.2], np.c_[j, n + j + 1, n + j][tall[:-1] > 0.2]])
    return {"v": v, "f": f, "c": np.repeat(np.array(colours, float), n, axis=0), "u": np.c_[np.tile((a - a[0]) * R0, 2), v[:, 2]],
            "bed": np.zeros(2 * n, int), "scale": np.array([1.1]), "slide": np.zeros((1, 2)), "name": name}


def cut(a, z, shells):
    """El corte entero. Por arriba sigue al suelo y, donde asoma una pared, a la pared."""
    more_a, more_z = [], []
    for shell in shells:
        q, h = section(shell)
        more_a.append(q)
        more_z.append(h)
    # El borde de la pared cae por fuera del salto del suelo: se queda la más alta de las dos alturas.
    top_a, top_z = a, z
    if len(more_a) and len(np.concatenate(more_a)):
        qa, qz = np.concatenate(more_a), np.concatenate(more_z)
        order = np.argsort(qa)
        qa, qz = qa[order], qz[order]
        groups = np.split(np.arange(len(qa)), np.nonzero(np.diff(qa) > 0.03)[0] + 1)
        joined = np.unique(np.r_[a, qa])
        top_z = np.interp(joined, a, z, period=2 * np.pi)
        for g in groups:
            inside = (joined >= qa[g[0]] - 1e-9) & (joined <= qa[g[-1]] + 1e-9)
            top_z[inside] = np.maximum(top_z[inside], np.interp(joined[inside], qa[g], np.maximum.reduce([qz[g]])))
        top_a = joined
    # La costura va al nordeste, donde no corta ninguna montaña.
    first = int(np.searchsorted(top_a, np.pi / 4))
    top_a, top_z = np.r_[top_a[first:], top_a[:first] + 2 * np.pi], np.r_[top_z[first:], top_z[:first]]
    a, z = np.r_[top_a, top_a[0] + 2 * np.pi], np.r_[top_z, top_z[0]]

    # Lo de abajo: las capas inclinadas, hasta una línea que va un poco por debajo del suelo. De ahí arriba, tierra.
    main, who, mid = columns(a[0], a[-1], 200, 40, 61)
    near = [(a >= main[max(k - 1, 0)] - 1e-9) & (a <= main[min(k + 1, len(main) - 1)] + 1e-9) for k in range(len(main))]
    line = np.array([z[q].min() if q.any() else np.nan for q in near])
    line = np.interp(main, main[~np.isnan(line)], line[~np.isnan(line)]) - 24
    line = np.clip(np.minimum(line, P.WALL_FOOT), P.FLOOR + 60, None)
    line[-1] = line[0] = min(line[0], line[-1])
    start, beds = old_beds()
    rock = strata("rocas", main, who, mid, np.full(len(main), P.FLOOR), line, start, beds, lean(main), [0.50, 0.78, 1.0, 1.0], 31)
    every = np.unique(np.r_[a, main])
    top = np.minimum(np.interp(every, a, z), P.WALL_FOOT)
    soil = ribbon(every, np.minimum(np.interp(every, main, line), top), top, [(0.44, 0.40, 0.37), (0.30, 0.25, 0.21)])
    finish([rock, soil], "corte-ceniza", 31, 1900)

    # Lo de arriba: solo donde el borde corta una montaña.
    here = z > P.WALL_FOOT + 1
    parts = []
    edge = np.nonzero(np.diff(np.r_[False, here, False].astype(int)))[0].reshape(-1, 2)
    for k, (i, j) in enumerate(edge):
        i, j = max(i - 1, 0), min(j, len(a) - 1)
        if (a[j] - a[i]) * R0 < 150:
            continue
        side, who, mid = columns(a[i], a[j], 95, max(2, int((a[j] - a[i]) * R0 / 420)), 70 + k)
        # Al final de cada lado la pared baja de golpe: ahí hacen falta todos los puntos del borde.
        steep = np.nonzero(np.abs(np.diff(z[i:j + 1])) > 14)[0] + i
        extra = np.setdiff1d(np.unique(np.r_[a[steep], a[steep + 1]]), side)
        q = np.r_[side, extra]
        order = np.argsort(q)
        who, mid = np.r_[who, np.full(len(extra), -1)][order], np.r_[mid, np.zeros(len(extra), bool)][order]
        q = q[order]
        near = [(a >= q[max(m - 1, 0)] - 1e-9) & (a <= q[min(m + 1, len(q) - 1)] + 1e-9) for m in range(len(q))]
        top = np.array([z[m].min() if m.any() else np.nan for m in near])
        top = np.interp(q, q[~np.isnan(top)], top[~np.isnan(top)])
        top = np.maximum(np.where(top > P.WALL_FOOT + 40, top - 9, top), P.WALL_FOOT)
        start, beds = new_beds()
        parts.append(strata("capas", q, who, mid, np.full(len(q), P.WALL_FOOT), top, start, beds, 0 * q, [1, 1, 1, 1], 40 + k, 0.8))
        every = np.unique(np.r_[a[i:j + 1], q])
        high = np.maximum(np.interp(every, a, z), P.WALL_FOOT)
        parts.append(ribbon(every, np.minimum(np.interp(every, q, top), high), high, [(0.60, 0.62, 0.66), (0.46, 0.46, 0.48)]))
    finish(parts, "corte-arenisca", 32, 1900)


if __name__ == "__main__":
    a, z = disc()
    shells = [wall("roraima", "roraima", 60), wall("kukenan", "kukenan", 80), wall("roraiminha", "roraiminha", 100)]
    cut(a, z, shells)
