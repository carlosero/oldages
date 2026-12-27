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

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import plan as P  # noqa: E402
from comun import relief as R  # noqa: E402
from comun.fields import smoothstep  # noqa: E402
from comun.relief import N, STEP, E, Y, blur, disc, east, fill, flatten, near_line, noise, north, signed, square  # noqa: E402

# Donde el radar ve terreno de verdad. Fuera de aquí está la ciudad de hoy.
NATURAL = [(-1700, 1500), (-900, 1000), (-700, 800), (-480, 760), (-330, 640), (-210, 560), (-90, 455), (50, 372),
           (175, 296), (325, 222), (440, 170), (520, 95), (552, 0), (552, -120), (535, -260), (505, -370), (440, -430),
           (418, -520), (400, -640), (410, -745), (440, -800), (500, -850), (520, -920), (530, -1010), (580, -1120),
           (600, -1250), (610, -1600), (-1700, -1600)]


def base():
    """La meseta y el desierto bajo, sin obras."""
    built = [(0, 0, 178), (-334, -354, 168), (-574, -739, 100), (-560, 400, 60), (185, -95, 95),
             (318, -432, 55), (-650, -860, 60), (-560, -845, 40), (-610, -855, 40)]
    h = R.refill(R.today(), np.any([disc((e, y), r) for e, y, r in built], axis=0))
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
    z, dist = R.road(z, P.HAUL_ROAD, 7, 30)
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

    deep, top, rim = R.at(q, cx, cy), R.at(z, cx, cy), R.at(z, X, Y2)
    # Ningún bancal asoma por encima del terreno que lo rodea.
    around = np.min([top, rim[:-1, :-1], rim[1:, :-1], rim[1:, 1:], rim[:-1, 1:]], axis=0)
    benches = np.floor((deep + rng.normal(0, 4.0, cx.shape)) / 13.5 + 0.45)
    floor = P.QUARRY_FLOOR + rng.choice([0, 0, 0, 1.6, -1.4], cx.shape) - 0.016 * np.maximum(cx - 120, 0)
    level = np.minimum(np.maximum(top - 5.4 * np.maximum(benches, 0) + rng.choice([0, 0, 1.8, -1.8], cx.shape), floor), around - 0.4)
    level[deep < 2.5] = np.nan
    np.savez_compressed(R.OUT / "quarry.npz", x=X, y=Y2, level=level, rim=rim)
    return X, Y2, level


def cells_mask(X, Y2, level):
    k = 3
    im = Image.new("L", (N * k, N * k))
    draw = ImageDraw.Draw(im)
    for i, j in zip(*np.nonzero(~np.isnan(level))):
        ring = [(X[a, b], Y2[a, b]) for a, b in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))]
        draw.polygon([((e - east[0]) / STEP * k + k / 2, (north[0] - n) / STEP * k + k / 2) for e, n in ring], fill=1)
    return np.asarray(im.resize((N, N), Image.BOX), np.float32) > 0.02


if __name__ == "__main__":
    for name, works in (("measured", True), ("tale", False)):
        R.use(name)
        z, d, w, slope, roads, crest = build(works)
        quarry = signed(cells_mask(*quarry_cells(z))) if works else np.full((N, N), -1e3)
        R.save(name, z, shore=d, rock=w, roads=roads, crest=crest, quarry=quarry)
