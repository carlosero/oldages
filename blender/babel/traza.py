"""Convierte el calco de los planos de Babilonia en edificios que Blender pueda levantar: `planta.json`.

    .venv/bin/python -I blender/babel/traza.py

El calco sale de Pedersén, «Babylon Maps» (CC BY 4.0), y vive fuera del repositorio, en `data/babel/traza/`. Cada
edificio queda con su contorno, sus cuartos y cuáles de ellos no tenían techo. Lo dibujado se simplifica, y se
quitan letras, números y cruces del plano. Las posiciones van en metros al este y al norte del centro de la torre.
"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / "data" / "babel"
SHIFT = np.array([-0.5, 4.0])  # del punto de los planos al centro de la torre
STEP = 0.25  # metros por punto al rasterizar

# Zonas: de qué calco, dentro de qué rectángulo, con qué tolerancia, y a partir de cuántos metros de ancho no cabe un techo.
ZONES = {
    "merkes": ("merkes", (236, 226, 540, 474), 0.32, 6.4),
    "nabu": ("merkes", (192, 340, 236, 392), 0.32, 6.4),
    "ishtar": ("merkes", (318, 404, 360, 441), 0.32, 7.0),
    "esagil": ("centro", (-30, -372, 160, -240), 0.45, 9.5),
    "recinto": ("centro", (-140, -200, 392, 312), 0.45, 9.0),
    "palacio": ("centro", (-162, 556, 196, 766), 0.45, 9.8),
    "ninmah": ("centro", (160, 728, 246, 806), 0.40, 7.0),
}
# Contorno del Palacio Sur, puesto a mano: lo calcado trae pegados los patios de fuera y el bastión.
PALACE = [(-125.1, 564.0), (-125.5, 690.9), (-88.2, 701.2), (-12.6, 720.2), (-12.6, 690.4), (42.7, 690.4), (43.4, 739.6), (86.8, 751.3), (123.2, 758.0), (138.9, 743.0), (150.8, 707.2), (162.8, 665.8), (181.4, 584.2)]
NINMAH = [(179.7, 783.1), (202.4, 740.2), (229.5, 752.4), (208.4, 799.0)]
# Muro sur del recinto, en el tramo sin excavar: la línea que da el plano, con 4 metros de grueso.
SOUTH_WALL = [(211.0, -128.0), (378.6, -97.2), (377.8, -93.2), (211.8, -123.6)]


def border(mask):
    """Contorno de una mancha siguiendo los bordes de los puntos."""
    m = np.pad(mask, 1)
    y, x = (int(v) for v in np.argwhere(m)[0])
    pos, way = (x, y), 0
    move = ((1, 0), (0, 1), (-1, 0), (0, -1))
    left = ((0, -1), (0, 0), (-1, 0), (-1, -1))
    right = ((0, 0), (-1, 0), (-1, -1), (0, -1))
    points, first = [], (pos, way)
    while True:
        points.append(pos)
        px, py = pos[0] + move[way][0], pos[1] + move[way][1]
        pos = (px, py)
        for turn in (1, 0, 3, 2):
            d = (way + turn) % 4
            if m[py + right[d][1], px + right[d][0]] and not m[py + left[d][1], px + left[d][0]]:
                way = d
                break
        if (pos, way) == first:
            return np.array(points, float) - 1


def simplify(points, tol):
    """Douglas–Peucker en un anillo cerrado."""
    p = np.asarray(points, float)
    if len(p) < 5:
        return p
    i = int(np.argmax(((p - p[0]) ** 2).sum(1)))
    j = int(np.argmax(((p - p[i]) ** 2).sum(1)))
    i, j = sorted((i, j))
    ring, k = np.r_[p[i:], p[:i]], j - i

    def walk(q):
        keep = np.zeros(len(q), bool)
        keep[[0, -1]] = True
        stack = [(0, len(q) - 1)]
        while stack:
            s, e = stack.pop()
            if e <= s + 1:
                continue
            d = q[e] - q[s]
            n = np.hypot(*d)
            r = q[s + 1:e] - q[s]
            dist = np.abs(r[:, 0] * d[1] - r[:, 1] * d[0]) / n if n else np.hypot(r[:, 0], r[:, 1])
            m = int(np.argmax(dist))
            if dist[m] > tol:
                m += s + 1
                keep[m] = True
                stack += [(s, m), (m, e)]
        return q[keep]

    return np.r_[walk(ring[:k + 1])[:-1], walk(np.r_[ring[k:], ring[:1]])[:-1]]


def area(p):
    x, y = p[:, 0], p[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def squared(p, tol=9.0):
    """Endereza un anillo: los lados casi paralelos al eje principal quedan a escuadra con él."""
    e = np.roll(p, -1, 0) - p
    n = np.hypot(e[:, 0], e[:, 1])
    a = np.arctan2(e[:, 1], e[:, 0])
    main = np.angle(np.sum(n * np.exp(4j * a))) / 4
    off = (a - main + np.pi / 4) % (np.pi / 2) - np.pi / 4
    if np.degrees(np.abs(off)).max() > tol or len(p) > 14:
        return p
    # Cada lado se vuelve una recta a escuadra por su punto medio, y las esquinas son los cruces.
    q = np.round((a - main) / (np.pi / 2)) * (np.pi / 2) + main
    mid = p + e / 2
    out = []
    for i in range(len(p)):
        j = i - 1
        d1, d2 = np.array([np.cos(q[j]), np.sin(q[j])]), np.array([np.cos(q[i]), np.sin(q[i])])
        den = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(den) < 0.3:
            return p
        t = ((mid[i] - mid[j])[0] * d2[1] - (mid[i] - mid[j])[1] * d2[0]) / den
        out.append(mid[j] + d1 * t)
    out = np.array(out)
    return out if np.hypot(*(out - p).T).max() < 1.3 else p


def load(name):
    """Los anillos calcados de una zona, en metros desde el centro de la torre: (metros cuadrados, solidez, anillo)."""
    source, (x0, y0, x1, y1), _, _ = ZONES[name]
    out = []
    for r in json.load(open(DATA / "traza" / f"{source}.json")):
        p = np.array(r["ring"]) + SHIFT
        if x0 < p[:, 0].min() and p[:, 0].max() < x1 and y0 < p[:, 1].min() and p[:, 1].max() < y1:
            out.append((r["m2"], r["solid"], p))
    return out


class Sheet:
    """Un papel de puntos de `STEP` metros sobre una zona."""

    def __init__(self, box):
        self.x0, self.y0, self.x1, self.y1 = box
        self.shape = (int((self.y1 - self.y0) / STEP), int((self.x1 - self.x0) / STEP))

    def fill(self, polygons, edge=True):
        im = Image.new("L", self.shape[::-1])
        d = ImageDraw.Draw(im)
        for p in polygons:
            d.polygon([((x - self.x0) / STEP, (self.y1 - y) / STEP) for x, y in p], fill=255, outline=255 if edge else None)
        return np.asarray(im) > 0

    def ring(self, mask, tol):
        r = border(mask) * STEP
        r = simplify(np.c_[self.x0 + r[:, 0], self.y1 - r[:, 1]], tol)
        return r if area(r) > 0 else r[::-1]

    def has(self, mask, p):
        i, j = int((self.y1 - p[1]) / STEP), int((p[0] - self.x0) / STEP)
        return 0 <= i < mask.shape[0] and 0 <= j < mask.shape[1] and bool(mask[i, j])


def close(mask, metres):
    n = max(1, round(metres / STEP))
    return nd.binary_closing(np.pad(mask, n + 2), nd.generate_binary_structure(2, 1), iterations=n)[n + 2:-n - 2, n + 2:-n - 2]


def width(p):
    """Lo ancho que es un cuarto: el círculo más grande que cabe."""
    lo, hi = p.min(0), p.max(0)
    im = Image.new("L", tuple((np.ceil((hi - lo) / STEP).astype(int) + 4).tolist()))
    ImageDraw.Draw(im).polygon([tuple((v - lo) / STEP + 2) for v in p], fill=255)
    return 2 * STEP * float(nd.distance_transform_edt(np.asarray(im) > 0).max())


def rim(p, whole, sheet):
    """Qué parte de un anillo corre pegada al borde de fuera: si es mucha, es el corazón del muro y no un cuarto."""
    inner = nd.binary_erosion(whole, iterations=max(1, round(0.75 / STEP)))
    q = np.concatenate([p[i] + (p[(i + 1) % len(p)] - p[i]) * np.linspace(0, 1, 12, endpoint=False)[:, None] for i in range(len(p))])
    return np.mean([not sheet.has(inner, v) for v in q])


def buildings(name):
    source, box, tol, wide = ZONES[name]
    sheet, rings = Sheet(box), load(name)
    rooms, lots = [], []
    if name in ("palacio", "ninmah"):
        mass = sheet.fill([PALACE if name == "palacio" else NINMAH])
        rooms = [p for m2, solid, p in rings if m2 > 3.4 and solid > 0.6]
    elif name == "recinto":
        court = max(json.load(open(DATA / "traza" / "centro-grandes.json")), key=lambda r: len(r["ring"]))["ring"]
        void = [np.array(court) + SHIFT] + [p for m2, solid, p in rings if m2 > 1700 and solid > 0.9 and abs(m2 - 3275.2) > 1]
        near = lambda p: p[:, 1].min() > -190 and p[:, 0].min() > -134 and not (p[:, 0].max() < -100 and p[:, 1].max() < 60)  # noqa: E731
        void += [p for m2, solid, p in rings if not near(p)]
        drawn = [r for r in rings if near(r[2]) and not (r[0] > 1700 and r[1] > 0.9 and abs(r[0] - 3275.2) > 1)]
        mass = close(sheet.fill([*[r[2] for r in drawn], np.array(SOUTH_WALL)]), 0.6) & ~nd.binary_dilation(sheet.fill(void, False), iterations=1)
        mass = nd.binary_opening(mass, iterations=3)
        rooms = [p for m2, solid, p in drawn if solid > 0.6 and m2 > 5 and m2 < 3400]
    else:
        big = 420 if source == "merkes" else 6000
        rooms = [p for m2, solid, p in rings if solid >= 0.6 and m2 <= big]
        nets, lots = [], [p for m2, solid, p in rings if solid >= 0.6 and m2 > big]
        for m2, solid, p in rings:  # una red de muros con pocos cuartos es una manzana sin excavar
            if solid < 0.6:
                m = sheet.fill([p])
                full = sum(abs(area(q)) for q in rooms if sheet.has(m, q.mean(0))) / max(abs(area(p)), 1)
                (lots if abs(area(p)) > 900 and full < 0.34 else nets).append(p)
        walls = sheet.fill(nets)
        loose = [p for p in rooms if not sheet.has(walls, p.mean(0))]
        mass = close(sheet.fill(nets + [p for p in rooms if sheet.has(walls, p.mean(0))]), 0.75)
        mass |= nd.binary_dilation(close(sheet.fill(loose), 2.2), iterations=3)  # casas de las que solo se dibujaron los cuartos
    if name == "merkes":  # lo que un muro encierra sin cuartos dibujados es solar sin excavar, no casa
        mass = nd.binary_fill_holes(mass)
        lived = nd.binary_dilation(close(sheet.fill(rooms), 3.0), iterations=round(1.1 / STEP))
        empty = nd.binary_opening(mass & ~lived, iterations=round(2.5 / STEP))
        mass = nd.binary_opening(mass & ~empty, iterations=6)
        marks, count = nd.label(empty)
        lots += [sheet.ring(marks == k, 0.6) for k in range(1, count + 1) if (marks == k).sum() * STEP ** 2 > 260]
    marks, count = nd.label(mass)
    out = []
    for k in range(1, count + 1):
        blob = marks == k
        if blob.sum() * STEP ** 2 < 70:
            continue
        whole = nd.binary_fill_holes(blob)
        ring = sheet.ring(whole, tol)
        middle, around = ring.mean(0), float(np.hypot(*(np.roll(ring, -1, 0) - ring).T).sum())
        if name == "merkes" and ((319 < middle[0] < 359 and 405 < middle[1] < 440) or (middle[0] < 292 and middle[1] < 300) or area(ring) < 1.6 * around):
            continue  # el templo de Ishtar va aparte; lo demás son líneas sueltas
        core = nd.binary_erosion(whole, iterations=round(1.2 / STEP))
        inside, open_ = [], []
        for p in rooms:
            if not sheet.has(whole, p.mean(0)):
                continue
            mine = sheet.fill([p])
            if (mine & ~core).sum() > 0.04 * mine.sum():  # se sale del edificio: se recorta
                bits, n = nd.label(mine & core)
                if not n or np.bincount(bits.ravel())[1:].max() * STEP ** 2 < 4:
                    continue
                p = sheet.ring(bits == 1 + int(np.argmax(np.bincount(bits.ravel())[1:])), tol)
            q = squared(simplify(p, tol))
            if len(q) < 3 or abs(area(q)) < 2.2:
                continue
            across = width(p)
            if across < 1.5 or (name not in ("recinto", "palacio") and rim(p, whole, sheet) > 0.40):
                continue
            q = q if area(q) < 0 else q[::-1]  # los huecos, en sentido contrario al contorno
            open_.append(bool(across > wide) and not (name == "palacio" and 1100 < abs(area(q)) < 1450 and np.ptp(q[:, 0]) > 45))  # la sala del trono sí tenía techo
            inside.append(q.round(2).tolist())
        if name == "recinto":  # los patios que quedan encerrados sin dibujar
            holes, n = nd.label(whole & ~blob)
            for j in range(1, n + 1):
                hole = holes == j
                if hole.sum() * STEP ** 2 > 60:
                    inside.append(sheet.ring(hole, tol)[::-1].round(2).tolist())
                    open_.append(True)
        # Las letras y los números del plano quedan como cuartitos dentro de los patios.
        large = [sheet.fill([np.array(q)]) if abs(area(np.array(q))) > 120 else None for q in inside]
        keep = [not any(m is not None and j != i and abs(area(np.array(q))) < 60 and sheet.has(m, np.mean(q, 0)) for j, m in enumerate(large)) for i, q in enumerate(inside)]
        inside, open_ = [q for q, k in zip(inside, keep) if k], [q for q, k in zip(open_, keep) if k]
        if len(inside) < 2 and name != "recinto":
            continue
        out.append({"zone": name, "ring": ring.round(2).tolist(), "rooms": inside, "open": open_, "m2": round(abs(area(ring)))})
    return out, [simplify(p, 0.6).round(2).tolist() for p in lots]


def show(name, houses, blocks):
    """Dibuja lo sacado, para revisarlo."""
    x0, y0, x1, y1 = ZONES[name][1]
    k = min(6.0, 1600 / max(x1 - x0, y1 - y0))
    im = Image.new("RGB", (int((x1 - x0) * k), int((y1 - y0) * k)), "white")
    d = ImageDraw.Draw(im)
    pt = lambda p: [((x - x0) * k, (y1 - y) * k) for x, y in p]  # noqa: E731
    for b in blocks:
        d.polygon(pt(b), fill=(226, 226, 226))
    for h in houses:
        d.polygon(pt(h["ring"]), fill=(150, 104, 66))
        for r, o in zip(h["rooms"], h["open"]):
            d.polygon(pt(r), fill=(244, 226, 170) if o else (214, 180, 130))
    im.save(DATA / "planta" / f"{name}.png")


if __name__ == "__main__":
    plan, lots = [], []
    for zone in sys.argv[1:] or ZONES:
        houses, blocks = buildings(zone)
        show(zone, houses, blocks)
        plan += houses
        lots += blocks
        print(zone, len(houses), "edificios;", sum(len(h["rooms"]) for h in houses), "cuartos;", sum(len(h["ring"]) + sum(map(len, h["rooms"])) for h in houses), "esquinas;", sum(sum(h["open"]) for h in houses), "patios;", len(blocks), "manzanas")
    if not sys.argv[1:]:
        json.dump({"credit": "Olof Pedersén, Babylon Maps, 2021, CC BY 4.0, https://doi.org/10.5281/zenodo.13380011. Calcado y simplificado.",
                   "buildings": plan, "blocks": lots}, open(HERE / "planta.json", "w"), separators=(",", ":"))
        print("planta.json", (HERE / "planta.json").stat().st_size // 1024, "KB")
