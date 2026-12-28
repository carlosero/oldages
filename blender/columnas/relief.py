"""Inventa el terreno: llanura de crecida, río, montículo de sílice, charcas y charcos.

    .venv/bin/python -I blender/columnas/relief.py

Deja las alturas y la malla como cualquier maqueta y, además, `waters.json`: el contorno y la altura de cada
lámina de agua que no es el río.
"""

import heapq
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import Delaunay, cKDTree

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(next(p for p in HERE.parents if (p / "comun").is_dir()))]
import plan as P  # noqa: E402
from comun import relief as R  # noqa: E402

ss = R.smoothstep
VERSION = "evidencia"
R.use(VERSION)
E, Y, STEP = R.E, R.Y, R.STEP
WATERS = []  # láminas de agua: pieza, contorno y altura


# --- Herramientas -----------------------------------------------------------------------------
def turned(at, turn):
    """Coordenadas de cada punto en los ejes de algo girado."""
    c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
    x, y = E - at[0], Y - at[1]
    return x * c + y * s, -x * s + y * c


def contour(field):
    """Contornos cerrados donde el campo pasa de negativo a positivo, en metros del plano. Lo de dentro es lo positivo."""
    a = np.pad(field, 1, constant_values=-1.0)
    pos = a > 0
    cells = np.argwhere((pos[:-1, :-1] != pos[:-1, 1:]) | (pos[1:, :-1] != pos[1:, 1:]) | (pos[:-1, :-1] != pos[1:, :-1]))
    links, spots = {}, {}

    def edge(i0, j0, i1, j1):
        key = (i0, j0, i1, j1)
        if key not in spots:
            t = a[i0, j0] / (a[i0, j0] - a[i1, j1])
            spots[key] = (i0 + (i1 - i0) * t - 1, j0 + (j1 - j0) * t - 1)
        return key

    for i, j in cells:
        q = [(i, j, i, j + 1), (i, j + 1, i + 1, j + 1), (i + 1, j, i + 1, j + 1), (i, j, i + 1, j)]
        cut = [edge(*k) for k in q if pos[k[0], k[1]] != pos[k[2], k[3]]]
        pairs = [cut] if len(cut) == 2 else [cut[:2], cut[2:]]
        for one, two in pairs:
            links.setdefault(one, []).append(two)
            links.setdefault(two, []).append(one)
    rings = []
    while links:
        start = next(iter(links))
        ring, now = [start], start
        while links.get(now):
            nxt = links[now].pop()
            links[nxt].remove(now)
            if not links[now]:
                del links[now]
            now = nxt
            ring.append(now)
            if now == start:
                break
        links.pop(start, None) if not links.get(start) else None
        rings.append(np.array([spots[k] for k in ring[:-1]]))
    return rings


def thin(ring, tolerance=0.012):
    """Quita los puntos que sobran de un contorno (Douglas-Peucker)."""
    if len(ring) < 8:
        return ring
    keep = np.zeros(len(ring), bool)
    half = len(ring) // 2
    keep[[0, half]] = True
    p = np.vstack([ring, ring[:1]])
    stack = [(0, half), (half, len(ring))]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        d = p[b] - p[a]
        size = np.hypot(*d) or 1e-9
        off = np.abs(d[0] * (p[a + 1:b, 1] - p[a, 1]) - d[1] * (p[a + 1:b, 0] - p[a, 0])) / size
        k = int(off.argmax())
        if off[k] > tolerance:
            keep[a + 1 + k] = True
            stack += [(a, a + 1 + k), (a + 1 + k, b)]
    return ring[keep]


def sheet(z, mask, level, piece, gap=0.006, rim=2):
    """Pone una lámina de agua sobre `mask`: baja un poco lo mojado, levanta otro poco la orilla y guarda el contorno.

    El contorno queda escondido bajo la orilla, `rim` puntos más allá del agua.
    """
    i, j = np.nonzero(mask)
    pad = rim + 6
    a = slice(max(i.min() - pad, 0), i.max() + pad + 1), slice(max(j.min() - pad, 0), j.max() + pad + 1)
    m, h = mask[a], z[a]
    wide = ndi.binary_dilation(m, iterations=rim)
    far = ndi.binary_dilation(m, iterations=5)
    h = np.where(m, np.minimum(h, level - gap), h)
    h = np.where(far & ~m, np.maximum(h, level + gap), h)
    z[a] = h
    rings = contour(ndi.gaussian_filter(wide.astype(float), 1.0) - 0.5)
    ring = thin(max(rings, key=len)) if rings else []
    if len(ring) >= 3:
        rows, cols = ring[:, 0] + a[0].start, ring[:, 1] + a[1].start
        points = np.c_[R.east[0] + cols * STEP, R.north[0] - rows * STEP]
        turn = np.sum(points[:, 0] * np.roll(points[:, 1], -1) - np.roll(points[:, 0], -1) * points[:, 1])
        points = points if turn > 0 else points[::-1]
        WATERS.append({"piece": piece, "ring": [[round(float(x), 3), round(float(y), 3), round(float(level), 4)] for x, y in points]})
    return z


def calm(mask, land=4, arm=3):
    """Redondea el contorno de un charco: rellena las lenguas de tierra y quita los brazos de agua de menos de dos palmos."""
    i, j = np.nonzero(mask)
    if not len(i):
        return mask
    pad = 2 * land + 4
    a = slice(max(i.min() - pad, 0), i.max() + pad + 1), slice(max(j.min() - pad, 0), j.max() + pad + 1)
    far = ndi.distance_transform_edt
    m = far(far(~mask[a]) <= land) > land
    if (far(m) > arm).any():
        m = far(~(far(m) > arm)) <= arm
    lab, n = ndi.label(ndi.gaussian_filter(ndi.binary_fill_holes(m).astype(np.float32), 1.6) > 0.5)
    out = np.zeros(mask.shape, bool)
    if n:
        out[a] = lab == 1 + int(np.argmax(ndi.sum(lab > 0, lab, range(1, n + 1))))
    return out


def stream(z, line, levels, half, piece, reach=0.7, deep=0.045):
    """Arroyo que baja: cauce, orillas y una cinta de agua con su pendiente."""
    points = np.array(line, float)
    fine = R_resample(points, 0.25)
    run = np.r_[0, np.cumsum(np.hypot(*np.diff(fine, axis=0).T))]
    wants = np.interp(run / run[-1], np.linspace(0, 1, len(levels)), levels)
    dist, t = R.near_line(fine)
    level = np.interp(t, run / run[-1], wants)
    q = dist / half
    bed = level - deep * np.clip(1 - q * q, 0, 1) - 0.006
    shore = level + 0.012 + 0.03 * np.clip(q - 1, 0, 2)
    k = ss(half + reach, half * 1.1, dist)
    out = np.where(q < 1, bed, z * (1 - k) + np.maximum(shore, np.minimum(z, level + 0.05 + 0.42 * (dist - half))) * k)
    out = np.where((q >= 1) & (q < 2.2), np.maximum(out, level + 0.012), out)
    # La cinta se mete un poco bajo las orillas.
    d = np.gradient(fine, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    wide = np.array([R.at(half, *p) for p in fine]) + 0.10
    for s in (1, -1):
        side = fine + s * np.c_[-d[:, 1], d[:, 0]] * wide[:, None]
        WATERS.append({"piece": piece, "strip": [[*map(float, np.round(p, 3)), round(float(h), 4)] for p, h in zip(side, wants)]})
    return out, dist, q < 1


def R_resample(points, step):
    out = [points[0]]
    for a, b in zip(points, points[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / step)))
        out += [a + (b - a) * k / n for k in range(1, n + 1)]
    p = np.array(out)
    for _ in range(6):  # redondea los codos
        p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
    return p


def ease(z, slope=0.56, reach=0.36):
    """Tiende las cuestas de más de `slope`: arena y barro mojados no aguantan paredes, y la página pone roca en ellas."""
    n = int(round(reach / STEP))
    i, j = np.mgrid[-n:n + 1, -n:n + 1]
    cone = np.hypot(i, j) * STEP * slope
    disc = np.hypot(i, j) <= n
    low = ndi.grey_erosion(z, footprint=disc, structure=-cone)
    high = ndi.grey_dilation(z, footprint=disc, structure=-cone)
    return (low + high) / 2


def spill(z):
    """Hasta dónde se llenaría cada hoyo antes de rebosar (inundación por prioridad)."""
    n, m = z.shape
    done = np.zeros(z.shape, bool)
    out = z.copy()
    heap = [(float(z[i, j]), i, j) for i in range(n) for j in (range(m) if i in (0, n - 1) else (0, m - 1))]
    for _, i, j in heap:
        done[i, j] = True
    heapq.heapify(heap)
    while heap:
        h, i, j = heapq.heappop(heap)
        for a, b in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)):
            if 0 <= a < n and 0 <= b < m and not done[a, b]:
                done[a, b] = True
                out[a, b] = max(h, z[a, b])
                heapq.heappush(heap, (float(out[a, b]), a, b))
    return out


# --- Llanura y río ----------------------------------------------------------------------------
print("llanura y río")
plain = 0.46 + 0.36 * ss(-25, 30, Y) + 0.05 * R.noise(1, 17, 3)
river, _ = R.near_line(P.RIVER)
half = 3.45 + 0.8 * np.sin(E * 0.19 + 0.6) + 0.42 * R.noise(2, 5.5, 2.6)
bank = river - half  # metros desde la orilla: negativo en el agua
rough = R.noise(3, 2.4, 2.8)
old, _ = R.near_line(P.SWALE)
swale = np.exp(-((old + 0.35 * rough) / 1.7) ** 2)
# Barro liso en unos sitios y montecillos en otros, donde las matas frenan el agua y el barro se queda.
seen = ss(34, 16, np.hypot(E - 0.5, Y + 1.0))  # el detalle fino, donde se mira
bumpy = ss(-0.35, 0.45, R.noise(4, 7)) * (1 - 0.75 * swale)
fine = (0.05 * ss(0.0, 0.8, R.noise(5, 2.4, 3.2)) * bumpy + 0.011 * R.noise(6, 1.2, 3) * (0.3 + 0.7 * bumpy)) * (0.35 + 0.65 * seen)
land = plain + 0.10 * np.exp(-((bank - 4.4) / 2.0) ** 2) - 0.115 * swale + fine
# La orilla: playa baja y, donde la corriente aprieta, un escalón de barro.
cut = ss(0.1, 0.8, R.noise(10, 9)) * ss(24, 6, np.abs(E))
slope = bank + 0.22 * rough
gentle, steep = ss(-0.35, 3.0, slope), 0.22 * ss(-0.35, 0.5, slope) + 0.78 * ss(0.45, 1.35, slope)
rise = gentle * (1 - 0.7 * cut) + steep * 0.7 * cut
bed = P.BED + 0.10 * R.noise(7, 4, 3) + 0.36 * ss(0.35, 1.1, R.noise(8, 6.5, 3)) * ss(-3.4, -0.6, bank)
z = land * rise + np.minimum(bed, -0.05) * ss(0.15, -2.1, bank)

# Barra de arena del tronco, con el hoyo que deja la corriente y la arena que se amontona detrás.
u, v = turned(P.BAR["at"], P.BAR["turn"])
q = np.hypot(u / P.BAR["half"][0], v / P.BAR["half"][1]) * (1 + 0.10 * rough + 0.10 * np.sin(u * 0.9 + 1.0))
bar = P.BAR["top"] - 0.085 * q**2 - 0.46 * ss(0.85, 1.75, q) + 0.010 * R.noise(9, 1.1, 3)
trunk = np.array([P.TRUNK["base"], P.TRUNK["tip"]])
log, where = R.near_line(trunk)
_, aside = turned(P.TRUNK["base"], np.degrees(np.arctan2(*(trunk[1] - trunk[0])[::-1])))
bar += 0.075 * np.exp(-((aside - 0.22) / 0.26) ** 2) * ss(1.2, 0.0, log) * ss(0.0, 0.10, where) - 0.05 * np.exp(-((aside + 0.42) / 0.22) ** 2) * ss(1.0, 0.0, log) * ss(0.02, 0.12, where)
z = np.maximum(z, np.where(q < 2.2, bar, -9))
# Al pie de cada columna, un montón de barro y restos que se fue juntando.
for x, y, _, w in [*P.COLUMNS, *P.YOUNG]:
    far = np.hypot(E - x, Y - y) * (1 + 0.16 * R.noise(21, 1.1, 2.6))
    z += 0.13 * min(1.0, w / 0.8) * np.exp(-((far / (1.25 * w + 0.12)) ** 2)) * (z > 0.1)
z = ease(z)

# --- Montículo de sílice ----------------------------------------------------------------------
print("sílice")
(cx, cy), S = P.SPRING["at"], P.SPRING
r, a = np.hypot(E - cx, Y - cy), np.arctan2(Y - cy, E - cx)
n1, n2 = R.noise(11, 2.8, 2.6), R.noise(12, 0.9, 2.4)
rho = r / (1 + 0.09 * np.sin(3 * a + 0.6) + 0.06 * np.sin(5 * a + 2.1) + 0.03 * np.sin(9 * a + 4.0)) + 0.34 * n1
foot = float(R.at(R.blur(z, 1.5), cx + 11.5, cy)) + 0.02
scallop = np.abs(R.noise(19, 2.3, 3.0)) + 0.40 * np.abs(R.noise(20, 1.0, 3.0))  # festones: picos hacia un lado y panzas hacia el otro
goal = S["top"] - (S["top"] - foot) * ss(S["pool"] + 0.35, S["reach"], rho) ** 0.92 + 0.040 * n1 + 0.006 * n2 + 0.062 * (scallop - 0.55) * ss(S["pool"] + 0.3, S["pool"] + 1.6, rho)
steps = np.r_[9.0, S["top"] - 0.03 - np.cumsum([0.0, 0.075, 0.06, 0.09, 0.05, 0.08, 0.065, 0.085, 0.05, 0.07, 0.06])]
steps = steps[steps > foot - 0.05]
k = np.clip(np.searchsorted(-steps, -goal, side="left"), 1, len(steps) - 1)
low, high = steps[k], np.where(k == 1, S["top"] + 0.08, steps[k - 1])
up = np.clip((goal - low) / (high - low), 0, 1)
flatness = 0.35 + 0.65 * ss(-0.5, 0.35, R.noise(13, 4.2))  # hay tramos en escalón y tramos que solo resbalan
stair = low + 0.013 * np.exp(-(up / 0.09) ** 2) - 0.020 * ss(0.08, 0.32, up) * ss(1.0, 0.7, up)
sinter = R.blur(stair * flatness + (goal * 0.75 + stair * 0.25) * (1 - flatness), 0.032)
crust = ss(S["reach"] + 1.1, S["reach"] - 1.0, rho + 0.35 * n2)
z = ease(z * (1 - crust) + np.maximum(sinter, z) * crust)
# La fuente: labio con festones y un cuenco casi llano, porque el azul va pintado en el fondo.
pool = (r / (1 + 0.07 * np.sin(4 * a + 1.0) + 0.05 * np.sin(7 * a + 0.3) + 0.03 * np.sin(13 * a))) + 0.10 * n2
lip = S["level"] + 0.052 + 0.016 * np.sin(23 * a + 3 * np.sin(3 * a)) + 0.012 * n2
z = np.where(pool < S["pool"] + 0.9, np.maximum(z, lip - 0.03 * ss(S["pool"] + 0.1, S["pool"] + 0.9, pool)), z)
bowl = S["level"] - 0.03 - 0.07 * ss(S["pool"], S["pool"] - 1.3, pool)
z = np.where(pool < S["pool"], bowl, z)
hot = pool < S["pool"]
z = sheet(z, hot, S["level"], "charca")

# --- Charca fría y arroyos --------------------------------------------------------------------
print("charca y arroyos")
(px, py), (rx, ry), level = P.POND["at"], P.POND["half"], P.POND["level"]
b = np.arctan2((Y - py) / ry, (E - px) / rx)
p = np.hypot((E - px) / rx, (Y - py) / ry) / (1 + 0.07 * np.sin(3 * b + 1.0) + 0.05 * np.sin(5 * b + 0.4)) + 0.075 * R.noise(14, 2.0, 2.6)
beach = level + 0.012 + (np.maximum(z, level + 0.03) - level - 0.012) * ss(0.97, 1.42, p)
deep = 0.02 + (P.POND["deep"] - 0.02) * ss(1.0, 0.70, p) - 0.012 * n2
shelf = ss(0.60, 0.25, np.hypot(E - P.SHRIMP[0], Y - P.SHRIMP[1]))  # un bajío de tres centímetros, donde se ven los camarones
z = np.where(p < 1, level - deep * (1 - shelf) - (0.030 - 0.006 * n2) * shelf, np.where(p < 1.45, beach, z))
pond = p < 1

soft = R.blur(z, 0.7)
tops = [float(R.at(soft, *q)) for q in P.CHANNEL]
falls = np.minimum.accumulate(np.r_[S["level"] - 0.012, np.array(tops[1:-1]) - 0.055, level + 0.004])
creek = 0.30 + 0.15 * np.clip(R.noise(15, 2.0), -1, 1)
# Sale de la fuente a ras de su agua, sin escalón, y empieza a bajar un palmo más allá.
line = R_resample(np.array(P.CHANNEL, float), 0.25)
run = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]
mouth = run[np.flatnonzero(R.at(hot.astype(np.float32), line[:, 0], line[:, 1]) > 0.5)[-1]] + 0.35
s = np.linspace(0, run[-1], 240)
falls = np.interp(s, np.linspace(0, run[-1], len(falls)), falls)
falls = S["level"] - 0.003 - (S["level"] - 0.003 - falls) * ss(mouth, mouth + 1.8, s)
z, creek_far, creek_wet = stream(z, P.CHANNEL, falls, creek, "laguna", 0.9)
z = np.where(hot, np.minimum(z, bowl), z)  # el arroyo nace dentro de la fuente, sin orillas propias
tops = [float(R.at(soft, *q)) for q in P.OUTLET]
falls = np.interp(np.linspace(0, 1, len(tops)), [0, 0.35, 1], [level - 0.004, level - 0.10, 0.004])
exit_ = 0.27 + 0.09 * np.clip(R.noise(16, 1.4), -1, 1)
z, exit_far, exit_wet = stream(z, P.OUTLET, falls, exit_, "laguna", 0.9)
z = sheet(z, pond & (ndi.label(pond)[0] > 0), level, "laguna")

# --- Charcos ----------------------------------------------------------------------------------
print("charcos")
busy = ndi.binary_dilation(hot | pond | creek_wet | exit_wet | (z < 0.05), iterations=int(0.5 / STEP))
pits = np.zeros(z.shape, bool)
w1, w2 = R.noise(17, 1.1, 2.6), R.noise(18, 0.45, 2.4)
for (at, size, turn) in P.PUDDLES:
    if not size[0]:
        continue
    u, v = turned(at, turn)
    q = np.hypot(u / size[0], v / size[1]) * (1 + 0.24 * w1 + 0.12 * w2)
    apart = ~ndi.binary_dilation(pits, iterations=11)  # dos charcos vecinos no se tocan: cada uno tiene su altura
    here = (q < 3) & apart
    lvl = float(np.percentile(R.blur(z, 0.3)[(q > 0.9) & (q < 1.4)], 25)) - 0.012
    k = ss(2.1, 1.0, q)
    z = np.where(here, z * (1 - k) + np.where(q < 1, lvl - 0.045 * (1 - q * q) - 0.004, lvl + 0.012 + 0.03 * (q - 1)) * k, z)
    lab, n = ndi.label((q < 1) & (z < lvl) & apart)
    if n:
        one = calm(lab == 1 + int(np.argmax(ndi.sum(q < 1, lab, range(1, n + 1)))))
        z = sheet(z, one, lvl, "suelo")
        pits |= one

# Y muchos pequeños, repartidos sin orden donde el suelo está empapado: el agua brilla entre las matas.
rng = np.random.default_rng(12)
taken = [(*at, max(size) + 0.6) for at, size, _ in P.PUDDLES]
taken += [(x, y, 0.9 * w + 0.5) for x, y, _, w in [*P.COLUMNS, *P.YOUNG]]
taken += [(x, y, 1.3) for x, y in [*P.STANDS.values(), P.PERSON["at"], P.TRACKS["at"], P.CAST["at"], *(at for at, _ in P.CORNERS.values())]]
small_ones = 0
for _ in range(4000):
    if small_ones >= P.SMALL_PUDDLES:
        break
    # Más seguidos donde se mira al llegar.
    x, y = (rng.normal(-1, 11), rng.normal(-6, 8)) if rng.random() < 0.7 else rng.uniform(-34, 34, 2)
    size = rng.uniform(0.22, 0.62) * (1.5 if rng.random() < 0.15 else 1.0)
    if np.hypot(x, y) > P.RADIUS - 2.5 or any(np.hypot(x - a, y - b) < r + size for a, b, r in taken):
        continue
    if float(R.at(np.where(busy, 1.0, 0.0), x, y)) > 0 or float(R.at(crust, x, y)) > 0.02 or float(R.at(bank, x, y)) < 1.6 or float(R.at(rough, x, y)) < -0.35:
        continue
    taken.append((x, y, size + 0.35))
    u, v = turned((x, y), rng.uniform(0, 180))
    q = np.hypot(u / size, v / (size * rng.uniform(0.45, 0.8))) * (1 + 0.34 * w1 + 0.22 * w2)
    ring = (q > 0.9) & (q < 1.5)
    if not ring.any():
        continue
    lvl = float(np.percentile(z[ring], 22)) - 0.008
    k = ss(1.9, 1.0, q)
    z = np.where(q < 2.4, z * (1 - k) + np.where(q < 1, lvl - 0.035 * (1 - q * q) - 0.004, lvl + 0.010 + 0.03 * (q - 1)) * k, z)
    lab, n = ndi.label((q < 1) & (z < lvl))
    if n:
        one = lab == 1 + int(np.argmax(ndi.sum(q < 1, lab, range(1, n + 1))))
        one = calm(one, 3, 1)
        if one.sum() * STEP**2 > 0.05:
            z = sheet(z, one, lvl, "suelo")
            pits |= one
            small_ones += 1
print("charcos pequeños:", small_ones)

# Rincones llanos, para los animales y el trozo de sílice.
keep = np.zeros(z.shape, bool)
for (x, y), size in P.CORNERS.values():
    far = np.hypot(E - x, Y - y)
    lvl = float(R.at(R.blur(z, 0.35), x, y))
    if np.hypot((x - px) / rx, (y - py) / ry) < 1.5:
        lvl = level + 0.026
    k = ss(size * 1.45 + 0.55, size * 1.45, far)
    z = z * (1 - k) + lvl * k
    keep |= far < size * 1.45 + 0.6
tx, ty = P.TRACKS["at"]
far = np.maximum(np.hypot(E - tx, Y - ty) - 0.45, 0)
tilt = 0.6 * R.at(R.blur(z, 0.5), tx, ty) + 0.4 * z
k = ss(0.6, 0.0, far)
z = z * (1 - k) + tilt * k
keep |= far < 0.6

# Los hoyos que quedan se llenan solos hasta que rebosan, pero solo donde el suelo está empapado.
small = z[::2, ::2]
full = spill(np.where(np.hypot(E, Y)[::2, ::2] > P.RADIUS + 0.4, -5.0, small))
deep = full - small
soaked = np.maximum.reduce([swale, ss(4.5, 1.2, creek_far), ss(1.9, 1.05, p), ss(2.5, 0.8, exit_far)])[::2, ::2]
lab, n = ndi.label((deep > 0.007) & (soaked > 0.35) & ~ndi.binary_dilation(busy | pits | keep, iterations=5)[::2, ::2] & (small > 0.08))
made = 0
for k, box in enumerate(ndi.find_objects(lab), 1):
    m = lab[box] == k
    size = m.sum() * (2 * STEP) ** 2
    if size < 0.10 or deep[box][m].max() < 0.013:
        continue
    lvl = float(np.median(full[box][m])) - 0.003
    big = np.zeros(z.shape, bool)
    b0, b1 = (slice(max(s.start * 2 - 2, 0), s.stop * 2 + 2) for s in box)
    big[b0, b1] = z[b0, b1] < lvl
    near = np.zeros(z.shape, bool)
    near[b0, b1] = ndi.zoom(np.pad(m, 1), 2, order=0)[:big[b0, b1].shape[0], :big[b0, b1].shape[1]]
    big &= near
    big = ndi.gaussian_filter(ndi.binary_fill_holes(big).astype(np.float32), 2.2) > 0.5
    parts, count = ndi.label(big)
    for part in range(1, count + 1):
        one = calm(parts == part, 3, 2)
        size = one.sum() * STEP**2
        if not 0.10 < size < 9:
            continue
        # El fondo se ahonda hacia el centro: así ningún terrón queda a ras del agua.
        z = np.where(one, np.minimum(z, lvl - 0.012 - 0.035 * ss(0.0, 0.35, ndi.distance_transform_edt(one) * STEP)), z)
        z = sheet(z, one, lvl, "suelo")
        pits |= one
        made += 1
print("charcos que salen solos:", made, "láminas:", len(WATERS))

# Las cuestas que dejaron arroyos y charcos se tienden también, sin tocar lo que está bajo el agua.
dry = ~ndi.binary_dilation((z < 0.02) | hot | pond | creek_wet | exit_wet | pits, iterations=3)
z = np.where(dry, ease(z), z)
n = 1 / np.sqrt(1 + sum(g**2 for g in np.gradient(z, STEP)))
print("cuestas donde la página pondría roca:", f"{(n < 0.84)[np.hypot(E, Y) < P.RADIUS].mean():.2%}")

# --- Orilla del río y lo que hace falta para pintar ---------------------------------------------
gap = 0.008
z = np.where(z > 0, z + gap * np.exp(-np.abs(z) / 0.03), z - gap * np.exp(-np.abs(z) / 0.03))
shore = R.signed(z > 0)
wet = (z < 0) | hot | pond | creek_wet | exit_wet | pits
damp = R.signed(~wet)  # metros hasta el agua más cercana, sea cual sea
print("agua:", f"{wet[np.hypot(E, Y) < P.RADIUS].mean():.1%} del disco")
(R.OUT / "waters.json").write_text(json.dumps(WATERS))
R.save(VERSION, z, error=0.0125, shore=shore, damp=damp, rho=rho, pool=pool, crust=crust, pond=p, creek=creek_far, exit=exit_far, swale=swale, bar=np.hypot(*(np.array(turned(P.BAR["at"], P.BAR["turn"])) / np.array(P.BAR["half"])[:, None, None])))


# --- Orillas lisas: la malla lleva puntos justo donde acaba el agua ------------------------------
def outlines(field):
    """Líneas donde `field` pasa por cero, como listas de puntos (fila, columna)."""
    up = field > 0
    links = {}

    def cut(i, j, across):
        """Dónde corta el lado que sale de (i, j) hacia la derecha o hacia abajo."""
        a, b = field[i, j], field[i, j + 1] if across else field[i + 1, j]
        k = a / (a - b)
        return (i, j + k) if across else (i + k, j)

    cells = np.argwhere((up[:-1, :-1] != up[1:, :-1]) | (up[:-1, :-1] != up[:-1, 1:]) | (up[:-1, :-1] != up[1:, 1:]))
    for i, j in cells.tolist():
        sides = [s for s, (p, q) in {(i, j, True): ((i, j), (i, j + 1)), (i, j + 1, False): ((i, j + 1), (i + 1, j + 1)),
                                     (i + 1, j, True): ((i + 1, j), (i + 1, j + 1)), (i, j, False): ((i, j), (i + 1, j))}.items() if up[p] != up[q]]
        for one, two in zip(sides[::2], sides[1::2]):
            links.setdefault(one, []).append(two)
            links.setdefault(two, []).append(one)
    lines, left = [], set(links)
    while left:
        start = next((s for s in left if len(links[s]) == 1), None) if len(lines) == 0 else None
        now = start or next(iter(left))
        line = []
        while now is not None:
            left.discard(now)
            line.append(cut(*now))
            now = next((s for s in links[now] if s in left), None)
        lines.append(np.array(line))
    return lines


def thin(line, loose):
    """Quita los puntos que sobran: los que quedan no se apartan más de `loose` de la línea."""
    keep = np.zeros(len(line), bool)
    keep[[0, -1]] = True
    todo = [(0, len(line) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        d = line[b] - line[a]
        off = line[a + 1:b] - line[a]
        far = np.abs(off[:, 0] * d[1] - off[:, 1] * d[0]) / np.hypot(*d) if np.hypot(*d) > 1e-6 else np.hypot(*off.T)
        k = int(far.argmax())
        if far[k] > loose:
            keep[a + 1 + k] = True
            todo += [(a, a + 1 + k), (a + 1 + k, b)]
    return line[keep]


field = ndi.gaussian_filter(np.where(np.hypot(E, Y) < P.RADIUS + 0.8, damp, 9.0), 1.1)
rim, fine = [], []
for line in outlines(field):
    if len(line) < 8:
        continue
    line = np.c_[R.east[0] + line[:, 1] * STEP, R.north[0] - line[:, 0] * STEP]
    line = thin(line, 0.006)
    for p, q in zip(line, line[1:]):
        n = max(1, int(np.ceil(np.hypot(*(q - p)) / 0.10)))
        rim += [p + (q - p) * k / n for k in range(n)]
        fine += [p + (q - p) * k / (5 * n) for k in range(5 * n)]
rim = np.array(rim)
rim = rim[np.hypot(*rim.T) < P.RADIUS + 0.3]
# A qué altura está el agua en cada punto: la del río es cero; la de las demás, la de su lámina más cercana.
known = np.array([p for one in WATERS for p in one.get("ring", one.get("strip"))])
ends = np.array([q for one in WATERS for q in (lambda s: s[1:] + s[-1:])(one.get("ring", one.get("strip")))])
away, near = cKDTree(known[:, :2]).query(rim, k=3)
best = np.full(len(rim), 9.0)
level = known[near[:, 0], 2]
for k in near.T:  # un arroyo baja: su altura se toma entre punto y punto de la lámina
    p, q = known[k], ends[k]
    d = q[:, :2] - p[:, :2]
    s = np.clip(((rim - p[:, :2]) * d).sum(1) / np.maximum((d * d).sum(1), 1e-9), 0, 1)
    off = np.hypot(*(p[:, :2] + d * s[:, None] - rim).T)
    level = np.where(off < best, p[:, 2] + (q[:, 2] - p[:, 2]) * s, level)
    best = np.minimum(best, off)
river = (z < 0) & ~(hot | pond | creek_wet | exit_wet | pits)
at = ndi.distance_transform_edt(~wet, return_distances=False, return_indices=True)[:, np.rint((R.north[0] - rim[:, 1]) / STEP).astype(int), np.rint((rim[:, 0] - R.east[0]) / STEP).astype(int)]
high = np.where(river[tuple(at)], 0.0, level)

R.mesh(z, 0.0135, VERSION)
path = R.OUT / f"ground-{VERSION}.npz"
v = np.load(path)["v"].astype(float)
v = v[cKDTree(np.array(fine)).query(v[:, :2])[0] > 0.052]  # sin nada pegado a la orilla, sus lados salen enteros
first = len(v)
v = np.vstack([v, np.c_[rim, high]])
f = Delaunay(v[:, :2]).simplices
# La tierra que toca una orilla no baja del agua: si no, asomaría una esquirla de la lámina.
side = R.at(field.astype(np.float32), v[:, 0], v[:, 1])
dry = side > 0
off, who = cKDTree(rim).query(v[:first, :2])
near, top = off < 0.35, high[who]
v[:first, 2] = np.where(near & dry[:first] & (v[:first, 2] > top - 0.08), np.maximum(v[:first, 2], top + 0.004), v[:first, 2])
v[:first, 2] = np.where((off < 1.5) & (side[:first] < -0.02) & (v[:first, 2] < top + 0.08), np.minimum(v[:first, 2], top - 0.006), v[:first, 2])
for _ in range(3):
    edge = np.where(f >= first, v[f, 2], -9.0).max(1)
    for k in range(3):
        q = f[:, k]
        lift = (q < first) & dry[q] & (edge > -8) & (v[q, 2] < edge + 0.004) & (v[q, 2] > edge - 0.06)
        np.maximum.at(v[:, 2], q[lift], edge[lift] + 0.004)
# Y donde aun así el suelo cae justo al otro lado de la orilla, un cordón de barro a un palmo.
down, across = np.gradient(field)
way = np.c_[R.at(across.astype(np.float32), rim[:, 0], rim[:, 1]), -R.at(down.astype(np.float32), rim[:, 0], rim[:, 1])]
berm = rim + way / np.maximum(np.hypot(*way.T), 1e-6)[:, None] * 0.10
tin = Delaunay(v[:, :2])
s = tin.find_simplex(berm)
m = tin.transform[s]
b = np.einsum("ijk,ik->ij", m[:, :2], berm - m[:, 2])
h = (np.c_[b, 1 - b.sum(1)] * v[tin.simplices[s], 2]).sum(1)
low = (s >= 0) & (h < high + 0.001) & (h > high - 0.10) & (R.at(field.astype(np.float32), berm[:, 0], berm[:, 1]) > 0.045)
v = np.vstack([v, np.c_[berm, high + 0.004][low]])
f = Delaunay(v[:, :2]).simplices
print("cordón:", int(low.sum()), "puntos")
a, b, c = (v[f[:, k]] for k in range(3))
turn = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
f = np.where((turn < 0)[:, None], f[:, ::-1], f)
keep = (np.min([np.hypot(*q[:, :2].T) for q in (a, b, c)], 0) < P.RADIUS + 2 * STEP) & (np.abs(turn) > 1e-7)
used, f = np.unique(f[keep], return_inverse=True)
np.savez_compressed(path, v=v[used].astype(np.float32), f=f.reshape(-1, 3).astype(np.int32))
print("orillas:", len(rim), "puntos; malla:", len(used), "vértices y", keep.sum(), "triángulos")
