"""Prepara el terreno de la maqueta de Giza a partir del radar SRTM.

Quita las pirámides y la ciudad de hoy, y pone lo que había hacia 2550 a.C.: la llanura
inundada, el puerto, la cantera y los caminos. Deja en `data/giza/` las alturas, las máscaras
que usan las texturas y la malla de triángulos que Blender convierte en modelo.

    .venv/bin/python -I blender/giza/relief.py
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from pydelatin import Delatin
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).parent))
import plan as P  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
TILES = ROOT / "data/raw/giza/relieve"
OUT = ROOT / "data/giza"
STEP = 2.0
N = int(round(2 * P.HALF / STEP)) + 1

east = P.CENTER[0] - P.HALF + STEP * np.arange(N)
north = P.CENTER[1] + P.HALF - STEP * np.arange(N)
E, Y = np.meshgrid(east, north)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def blur(a, metres):
    return ndi.gaussian_filter(a, metres / STEP, mode="nearest")


def fill(points):
    """Máscara de un polígono, en metros."""
    k = 3
    im = Image.new("L", (N * k, N * k))
    q = [((e - east[0]) / STEP * k + k / 2, (north[0] - y) / STEP * k + k / 2) for e, y in points]
    ImageDraw.Draw(im).polygon(q, fill=1)
    return np.asarray(im.resize((N, N), Image.BOX), np.float32) > 0.5


def signed(mask):
    """Distancia al borde en metros, positiva hacia dentro."""
    return (ndi.distance_transform_edt(mask) - ndi.distance_transform_edt(~mask)) * STEP


def near_line(points, closed=False):
    """Distancia a una línea quebrada y avance (0 a 1) del punto más cercano."""
    pts = [np.array(p[:2], float) for p in points] + ([np.array(points[0][:2], float)] if closed else [])
    total = sum(np.linalg.norm(b - a) for a, b in zip(pts, pts[1:]))
    best, where, run = np.full((N, N), 1e9), np.zeros((N, N)), 0.0
    for a, b in zip(pts, pts[1:]):
        d = b - a
        size = np.linalg.norm(d)
        t = np.clip(((E - a[0]) * d[0] + (Y - a[1]) * d[1]) / size**2, 0, 1)
        dist = np.hypot(E - a[0] - t * d[0], Y - a[1] - t * d[1])
        hit = dist < best
        best[hit], where[hit] = dist[hit], (run + t[hit] * size) / total
        run += size
    return best, where


def noise(seed, metres, slope=2.0):
    """Ruido suave con manchas de hasta `metres` de ancho, entre -1 y 1 aproximadamente."""
    rng = np.random.default_rng(seed)
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(N, STEP), np.fft.fftfreq(N, STEP)))
    power = 1 / np.maximum(f, 1 / metres) ** slope
    power[0, 0] = 0
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * power).real
    return a / a.std() / 2


def radar():
    """Alturas del SRTM llevadas a la cuadrícula de la maqueta."""
    rows = [np.hstack([np.asarray(Image.open(TILES / f"14_{x}_{y}.png").convert("RGB"), float) for x in (9608, 9609, 9610)])
            for y in (6759, 6760, 6761)]
    c = np.vstack(rows)
    h = c[..., 0] * 256 + c[..., 1] + c[..., 2] / 256 - 32768
    lat, lon, n = 29.979175, 31.134358, 2**14 * 256
    px = (lon + 180) / 360 * n - 9608 * 256
    py = (1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2 * n - 6759 * 256
    res = 2 * np.pi * 6378137 / n * np.cos(np.radians(lat))
    return ndi.map_coordinates(h, [py - Y / res, px + E / res], order=3, mode="nearest")


def erase(h, spots):
    """Quita lo construido y rellena el hueco con la forma de alrededor."""
    hole = np.zeros((N, N), bool)
    for e, y, r in spots:
        hole |= np.hypot(E - e, Y - y) < r
    k = 4
    small, gap = h[::k, ::k].copy(), hole[::k, ::k]
    small[gap] = np.nan
    idx = ndi.distance_transform_edt(np.isnan(small), return_distances=False, return_indices=True)
    small = small[tuple(idx)]
    for _ in range(4000):
        m = (np.roll(small, 1, 0) + np.roll(small, -1, 0) + np.roll(small, 1, 1) + np.roll(small, -1, 1)) / 4
        small[gap] = m[gap]
    full = ndi.map_coordinates(small, np.mgrid[0:N, 0:N] / k, order=1, mode="nearest")
    w = blur(hole.astype(float), 12)
    w = np.maximum(w, hole)
    return h * (1 - w) + full * w


# Donde el radar ve terreno de verdad. Fuera de aquí está la ciudad de hoy.
NATURAL = [(-1700, 1500), (-900, 1000), (-700, 800), (-480, 760), (-330, 640), (-210, 560), (-90, 455), (50, 372),
           (175, 296), (325, 222), (440, 170), (520, 95), (552, 0), (552, -120), (535, -260), (505, -370), (440, -430),
           (418, -520), (400, -640), (410, -745), (440, -800), (500, -850), (520, -920), (530, -1010), (580, -1120),
           (600, -1250), (610, -1600), (-1700, -1600)]


def base():
    """La meseta y el desierto bajo, sin obras."""
    h = erase(radar(), [(0, 0, 178), (-334, -354, 168), (-574, -739, 100), (-560, 400, 60), (185, -95, 95),
                        (318, -432, 55), (-650, -860, 60), (-560, -845, 40), (-610, -855, 40)])
    h = blur(h, 13)
    w = blur(fill(NATURAL).astype(float), 22)
    shore = fill(P.SHORE)
    # La orilla se leyó a mano: se redondea, menos en el muelle, que es de obra.
    round_ = blur(shore.astype(float), 15) + 0.045 * noise(3, 90, 1.6) > 0.5
    quay = near_line(P.QUAY)[0] < 34
    land = np.where(quay, shore, round_)
    isles = np.zeros((N, N), bool)
    for pts in P.ISLANDS.values():
        isles |= blur(fill(pts).astype(float), 13) + 0.04 * noise(4, 70, 1.6) > 0.5
    d = signed(land | isles)
    low = P.FLOOD + 0.95 * (1 - np.exp(-np.maximum(d, 0) / 13)) + 1.0 * (1 - np.exp(-np.maximum(d, 0) / 70))
    low += np.minimum(np.maximum(d, 0) * 0.0075, 3.2) + np.minimum(d, 0) * 0.075
    low = np.where(d < 0, np.maximum(low, P.PLAIN - 0.0), low)
    z = low * (1 - w) + np.maximum(low, h) * w
    return z, d, w


def strata(z, w):
    """Marca en las laderas las capas de caliza, que se inclinan seis grados hacia el sureste."""
    gy, gx = np.gradient(blur(z, 8), STEP)
    slope = np.hypot(gx, gy)
    along = (E - Y) / np.sqrt(2)
    s = z + np.tan(np.radians(6)) * along * 0.75
    out = z.copy()
    for period, sharp, k, seed in ((9.5, 0.62, 0.85, 11), (3.4, 0.5, 0.5, 12)):
        q = s / period + 0.35 * noise(seed, 160, 1.9)
        step = np.floor(q) + smoothstep(sharp, 1, q - np.floor(q)) - q + 0.35
        out += k * period * step * smoothstep(0.13, 0.42, slope) * w
    # Barrancos y bultos, más fuertes donde hay pendiente.
    out += (0.22 + 4.0 * np.clip(slope - 0.04, 0, 0.6)) * noise(13, 55, 1.7) * w
    out += 0.28 * noise(14, 26, 1.6) * np.clip(w + 0.35, 0, 1)
    return out, slope


def flatten(z, points, level, margin, inner=0.0):
    d = signed(fill(points)) - inner
    t = smoothstep(-margin, 0, d)
    return z * (1 - t) + level * t


def square(at, half, angle=0.0):
    c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
    hx, hy = (half, half) if np.isscalar(half) else half
    return [(at[0] + x * c - y * s, at[1] + x * s + y * c) for x, y in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))]


def water_bed(z, d):
    """Excava el canal y la dársena en la llanura inundada."""
    for pts, bed in ((P.CANAL, P.CANAL_BED), (P.MARINA, None)):
        inside = signed(fill(pts))
        depth = bed if bed is not None else P.MARINA_BED[0] + (P.MARINA_BED[1] - P.MARINA_BED[0]) * smoothstep(420, -60, Y)
        bank = np.maximum(P.PLAIN + 1.2 - np.maximum(inside, 0) / 2.2, P.FLOOD - 0.3 - np.maximum(-d, 0) / 2.2)
        z = np.where((inside > 0) & (d < 0), np.minimum(z, np.maximum(depth, bank)), z)
    return z


def build(works: bool):
    z, d, w = base()
    z, slope = strata(z, w)
    z += 0.22 * noise(21, 120, 2.0) * smoothstep(0, 40, d) * (1 - w)
    z = np.where(d < 0, np.minimum(z, P.FLOOD - 0.02), np.maximum(z, P.FLOOD + 0.02))
    plain = P.PLAIN + 0.35 * noise(22, 220, 2.2)
    z = np.where(d < 0, np.maximum(z, np.minimum(plain, P.FLOOD - 0.4) - 0.0), z)
    z = water_bed(z, d)
    # Explanadas de las pirámides.
    z = flatten(z, square((0, 0), P.HALF_BASE + 11), P.PLATEAU, 30)
    for q in P.QUEENS if works else []:
        lev = float(np.median(z[np.hypot(E - q["at"][0], Y - q["at"][1]) < 25]))
        z = flatten(z, square(q["at"], q["base"] / 2 + 2.5), lev, 6)
    roads = np.zeros((N, N))
    crest = np.zeros((N, N))
    if not works:
        for s in (P.KHAFRE, P.MENKAURE):
            z = flatten(z, square(s["at"], s["base"] / 2 + 9), s["level"], 34)
        ax, ay = P.SPHINX["at"]
        z = flatten(z, [(ax - 52, ay - 26), (ax + 60, ay - 30), (ax + 60, ay + 24), (ax - 52, ay + 20)], P.SPHINX["level"], 5)
        return z, d, w, slope, roads, crest
    # Camino de arrastre.
    dist, t = near_line(P.HAUL_ROAD)
    pts = np.array(P.HAUL_ROAD)
    run = np.r_[0, np.cumsum(np.hypot(*np.diff(pts[:, :2], axis=0).T))]
    level = np.interp(t, run / run[-1], pts[:, 2])
    k = smoothstep(30, 7, dist)
    z = z * (1 - k) + level * k
    roads = np.maximum(roads, smoothstep(13, 5, dist + 2.5 * noise(31, 30, 1.6)))
    # Calzada que baja de la meseta al templo del valle.
    dist, _ = near_line(P.CAUSEWAY)
    roads = np.maximum(roads, 0.55 * smoothstep(20, 9, dist + 3 * noise(32, 30, 1.6)))
    v = P.VALLEY_TEMPLE
    z = flatten(z, square(v["at"], (v["size"][0] / 2 + 8, v["size"][1] / 2 + 8)), v["level"], 12)
    b = P.BIG_BUILDING
    z = flatten(z, square(b["at"], (b["size"][0] / 2 + 5, b["size"][1] / 2 + 5), b["angle"]), b["level"], 12)
    t0, t1 = P.TOWN["from"], P.TOWN["to"]
    town = smoothstep(-34, 4, signed(blur(fill([t0, (t1[0], t0[1]), t1, (t0[0], t1[1])]).astype(float), 14) > 0.5))
    town *= smoothstep(-4, 14, d)
    z = z * (1 - town) + P.TOWN["level"] * town
    # Diques de la dársena: 16 metros de corona y taludes de dos a uno.
    for line in P.DIKES:
        dist, _ = near_line(line)
        top = P.DIKE_TOP - np.maximum(dist + 1.2 * noise(33, 24, 1.6) - 8, 0) / 2.0
        z = np.maximum(z, top)
        crest = np.maximum(crest, smoothstep(17, 9, dist))
    return z, d, w, slope, roads, crest


def quarry_cells(z):
    """Bancales de la cantera: una cuadrícula torcida, cada casilla con su altura."""
    rng = np.random.default_rng(77)
    q = signed(fill(P.QUARRY))

    def cuts(a, b):
        out = [a]
        while out[-1] < b:
            out.append(out[-1] + rng.uniform(8.5, 15.5))
        return np.array(out)

    x, y = cuts(-96, 352), cuts(-584, -238)
    X, Y2 = np.meshgrid(x, y)
    X = X + rng.uniform(-1.6, 1.6, X.shape) + 0.05 * (Y2 + 410)
    Y2 = Y2 + rng.uniform(-1.6, 1.6, X.shape)
    cx, cy = (a[:-1, :-1] + a[1:, :-1] + a[1:, 1:] + a[:-1, 1:] for a in (X, Y2))
    cx, cy = cx / 4, cy / 4

    def at(grid, e, n):
        return ndi.map_coordinates(grid, [(north[0] - n) / STEP, (e - east[0]) / STEP], order=1)

    deep, top, rim = at(q, cx, cy), at(z, cx, cy), at(z, X, Y2)
    # Ningún bancal asoma por encima del terreno que lo rodea.
    around = np.min([top, rim[:-1, :-1], rim[1:, :-1], rim[1:, 1:], rim[:-1, 1:]], axis=0)
    benches = np.floor((deep + rng.normal(0, 4.0, cx.shape)) / 13.5 + 0.45)
    floor = P.QUARRY_FLOOR + rng.choice([0, 0, 0, 1.6, -1.4], cx.shape) - 0.016 * np.maximum(cx - 120, 0)
    level = np.minimum(np.maximum(top - 5.4 * np.maximum(benches, 0) + rng.choice([0, 0, 1.8, -1.8], cx.shape), floor), around - 0.4)
    level[deep < 2.5] = np.nan
    np.savez_compressed(OUT / "quarry.npz", x=X, y=Y2, level=level, rim=rim)
    return X, Y2, level


def cells_mask(X, Y2, level):
    k = 3
    im = Image.new("L", (N * k, N * k))
    draw = ImageDraw.Draw(im)
    for i, j in zip(*np.nonzero(~np.isnan(level))):
        ring = [(X[a, b], Y2[a, b]) for a, b in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))]
        draw.polygon([((e - east[0]) / STEP * k + k / 2, (north[0] - n) / STEP * k + k / 2) for e, n in ring], fill=1)
    return np.asarray(im.resize((N, N), Image.BOX), np.float32) > 0.02


def mesh(z, error, name):
    """Triangula las alturas: pocos triángulos en lo llano y muchos en las laderas."""
    far = np.hypot(E - P.CENTER[0], Y - P.CENTER[1]) > P.RADIUS + 14
    z = np.where(far, 0.0, z)
    tin = Delatin(z.astype(np.float32), max_error=error)
    v, f = tin.vertices, tin.triangles
    # Delatin cuenta las filas desde abajo o desde arriba según la versión: se comprueba.
    i, j = v[:, 0].astype(int), v[:, 1].astype(int)
    flip = np.abs(z[N - 1 - j, i] - v[:, 2]).mean() < np.abs(z[j, i] - v[:, 2]).mean()
    row = N - 1 - j if flip else j
    xyz = np.c_[east[i], north[row], z[row, i]]
    a, b, c = (xyz[f[:, k]] for k in range(3))
    up = np.cross(b - a, c - a)[:, 2] < 0
    f = f.copy()
    f[up] = f[up][:, ::-1]
    keep = np.min([np.hypot(p[:, 0] - P.CENTER[0], p[:, 1] - P.CENTER[1]) for p in (a, b, c)], axis=0) < P.RADIUS + 4
    f = f[keep]
    used, f = np.unique(f, return_inverse=True)
    f = f.reshape(-1, 3)
    np.savez_compressed(OUT / f"ground-{name}.npz", v=xyz[used].astype(np.float32), f=f.astype(np.int32))
    print(name, "vértices", len(used), "triángulos", len(f))


def shade(z, d, path):
    gy, gx = np.gradient(z, STEP)
    n = np.dstack([-gx, gy, np.ones_like(z)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    a, e = np.radians(P.SUN_AZIMUTH), np.radians(P.SUN_HEIGHT)
    sun = np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)])
    s = np.clip(n @ sun, 0, 1)
    c = np.dstack([s * 235 + 15, s * 215 + 15, s * 175 + 18])
    wet = z < P.FLOOD
    deep = np.clip((P.FLOOD - z) / 9, 0, 1)
    c[wet] = np.c_[90 - 60 * deep[wet], 140 - 70 * deep[wet], 150 - 50 * deep[wet]]
    Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).save(path)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, works in (("measured", True), ("tale", False)):
        z, d, w, slope, roads, crest = build(works)
        quarry = signed(cells_mask(*quarry_cells(z))) if works else np.full((N, N), -1e3)
        np.savez_compressed(OUT / f"relief-{name}.npz", z=z.astype(np.float32), shore=d.astype(np.float32),
                            rock=w.astype(np.float32), roads=roads.astype(np.float32), crest=crest.astype(np.float32),
                            quarry=quarry.astype(np.float32))
        shade(z, d, OUT / f"relief-{name}.png")
        mesh(z, 0.33, name)
