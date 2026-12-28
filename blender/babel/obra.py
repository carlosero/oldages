"""La obra de los relatos: eras de ladrillo, hornos, betún, embarcadero y los primeros muros de la ciudad.

El texto solo dice que cocían ladrillos y los pegaban con betún. Cómo es cada cosa lo tomamos de lo que se
sabe de Mesopotamia, y dónde está lo elegimos nosotros.
"""

from math import cos, hypot, pi, radians, sin

import numpy as np

import plan as P
import sitio
from comun.shapes import Part, glowing, shade, srgb, to_object

DARK = srgb(30, 25, 22)
TAR = srgb(34, 29, 27)


def carry(part, other, at=(0, 0, 0), turn=0.0):
    """Como `Part.join`, pero sin perder el sitio que cada cara tiene en la imagen."""
    if other.count:
        part.join(other, at, turn)
        part.t[-len(other.t):] = other.t


def boxed(part, at, size, turn, color, upright=False, bottom=False):
    """Caja con la imagen puesta a lo largo de ella, también por arriba. `upright` pone las hiladas de pie, como una
    fila de ladrillos de canto."""
    w, d, h = size
    c, s = cos(radians(turn)), sin(radians(turn))
    q = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    v = [(at[0] + x * c - y * s, at[1] + x * s + y * c, at[2] + z) for z in (0, h) for x, y in q]
    u0 = (at[0] * 0.37 + at[1] * 0.61) % 8
    long, short = [(0, 0), (w, 0), (w, h), (0, h)], [(0, 0), (d, 0), (d, h), (0, h)]
    uv = [np.array(f, float) + (u0, 0) for f in (long, short, long, short, [(0, 0), (w, 0), (w, d), (0, d)])]
    if upright:
        uv = [q[:, ::-1] if k in (0, 2, 4) else q for k, q in enumerate(uv)]
    f = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]
    if bottom:
        f.append((3, 2, 1, 0))
        uv.append(uv[4])
    return part.add(v, f, color, uv)


# --- Eras ------------------------------------------------------------------------------------------------
def yards(relief, piece="ladrillos", fields=None, density=1.0):
    """Eras donde se seca el ladrillo: suelo alisado y filas de canto con sus pasillos. Devuelve los sitios libres."""
    floors, rows, free = Part(), Part(), []
    for k, (at, wide, deep) in enumerate(fields or P.DRYING):
        rng = np.random.default_rng(300 + k)
        z = float(relief.height(*at)) + 0.10
        n, m = 6, 5
        g = [[(*sitio.turn(at, -wide / 2 + wide * i / n, -deep / 2 + deep * j / m), z) for i in range(n + 1)] for j in range(m + 1)]
        floors.sheet(g, [[shade(rng, 0.74, 0.86, (0.96, 0.92, 0.86)) for _ in range(n)] for _ in range(m)])
        # Un reborde de tierra alrededor, para que el suelo alisado no quede en el aire.
        rim = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        ring = [[(*sitio.turn(at, a * (wide / 2 + q), b * (deep / 2 + q)), z + h) for a, b in rim] for q, h in ((1.3, -0.45), (0.0, 0.0))]
        floors.sheet(ring, (0.74, 0.70, 0.64), closed=True)
        # Paños de filas iguales: cada cuadrilla llena el suyo de una vez, así que las filas de un paño se parecen.
        cols = max(1, round((wide - 2.4) / 9.4))
        pitch = (wide - 2.4) / cols
        for c in range(cols):
            u = -wide / 2 + 1.2 + pitch * (c + 0.5)
            j = -deep / 2 + 1.5
            while j < deep / 2 - 1.2:
                gang = rng.integers(5, 10)
                kind = rng.random()  # vacío, recién puesto, a medio secar o apilado en dos pisos
                dry = rng.uniform(0.0, 1.0)
                for i in range(gang):
                    if j >= deep / 2 - 1.2:
                        break
                    x, y = sitio.turn(at, u + rng.normal(0, 0.05), j)
                    if kind < 0.13:
                        if i % 2 == 0:
                            free.append((*sitio.turn(at, u + rng.uniform(-2.2, 2.2), j), z))
                    else:
                        long = pitch - 1.5 - (rng.uniform(1.5, 4.0) if i == gang - 1 else 0.0)
                        two = kind > 0.66
                        tone = np.array([1.20, 1.15, 1.06]) * (0.70 + 0.30 * dry) * rng.uniform(0.96, 1.04)
                        boxed(rows, (x, y, z), (long, 0.40, 0.33), P.TURN + rng.normal(0, 0.18), tuple(tone), upright=True)
                        if two:
                            boxed(rows, (*sitio.turn(at, u + rng.uniform(-0.2, 0.2), j), z + 0.33), (long - rng.uniform(0.1, 0.7), 0.36, 0.31), P.TURN + rng.normal(0, 0.3), tuple(tone * 1.05), upright=True)
                    j += 1.5
                j += rng.uniform(0.7, 1.4)
    to_object(floors, "eras", "revoque", piece, density=0.9)
    to_object(rows, "filas", "adobe", piece, density=density)
    return free


# --- Hornos ------------------------------------------------------------------------------------------------
def kiln_body(part, rng, l, w, h, tone):
    """Pila cubierta de barro: paredes algo inclinadas y lomo redondeado, con bultos de haberlo hecho a mano."""
    outline = []
    for a in np.linspace(0, 2 * pi, 29)[:-1]:
        x, y = np.sign(cos(a)) * abs(cos(a)) ** 0.42, np.sign(sin(a)) * abs(sin(a)) ** 0.42
        outline.append((x, y))
    levels = [(1.03, -0.3), (1.0, 0.0), (0.985, 0.28), (0.965, 0.58), (0.93, 0.82), (0.82, 0.95), (0.55, 1.03), (0.0, 1.06)]
    grid, table = [], []
    lumps = rng.uniform(-1, 1, (len(levels), len(outline)))
    around, turn = np.arange(len(outline)) / len(outline) * 2 * pi, rng.uniform(0, 2 * pi, 3)
    stain = 0.05 * np.sin(2 * around + turn[0]) + 0.04 * np.sin(3 * around + turn[1]) + 0.03 * np.sin(5 * around + turn[2])
    for i, (k, z) in enumerate(levels):
        grid.append([(x * l / 2 * k * (1 + 0.012 * lumps[i, j]), y * w / 2 * k * (1 + 0.02 * lumps[i, j]), z * h + 0.05 * lumps[i, j] * (0 < i < 6)) for j, (x, y) in enumerate(outline)])
    for i in range(len(levels) - 1):
        soot = 1.0 if i < 3 else 0.88 if i == 3 else 0.70 if i == 4 else 0.52  # el hollín tizna el lomo
        table.append([tuple(np.array(tone) * soot * (1 + stain[j] + rng.normal(0, 0.008))) for j in range(len(outline))])
    part.sheet(grid, table, closed=True)
    # La imagen del barro envuelve el lomo de una pieza, sin cortes entre caras.
    g = np.array(grid)
    u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[g[1], g[1][:1]], axis=0), axis=1))] + rng.uniform(0, 9)
    v = np.r_[0, np.cumsum(np.linalg.norm(np.diff(g, axis=0), axis=2).mean(1))] + rng.uniform(0, 9)
    n = len(outline)
    part.t[-(len(levels) - 1) * n:] = [np.array([(u[j], v[i]), (u[j + 1], v[i]), (u[j + 1], v[i + 1]), (u[j], v[i + 1])]) for i in range(len(levels) - 1) for j in range(n)]


def stoke(part, dark, x, y, side, deep, lit, rng):
    """Boca de fuego: dos jambas y un dintel de ladrillo; dentro, brasas abajo y sombra arriba."""
    out = 0.62
    for q in (-0.62, 0.62):
        part.box((x + q, y + side * out / 2, -0.2), (0.38, out + 0.5, 1.55), 0, 1, shade(rng, 0.62, 0.9))
    part.box((x, y + side * out / 2, 1.35), (1.72, out + 0.5, 0.40), 0, 0.95, shade(rng, 0.5, 0.78), bottom=True)
    face, order = y + side * 0.06, (0, 1, 2, 3) if side < 0 else (3, 2, 1, 0)
    bands = [(0.0, 0.26, glowing(255, 138, 52, own=0.9)), (0.26, 0.52, glowing(206, 66, 24, own=0.55)), (0.52, 1.36, glowing(70, 26, 16, own=0.25))] if lit else [(0.0, 1.36, DARK)]
    for low, high, c in bands:
        dark.add([(x - 0.44, face, low), (x + 0.44, face, low), (x + 0.44, face, high), (x - 0.44, face, high)], [order], c)
    if lit:  # la ceniza y las brasas que salen al suelo de la boca
        v = [(x - 0.42, face, 0.05), (x + 0.42, face, 0.05), (x + 0.36, face + side * 0.62, 0.04), (x - 0.36, face + side * 0.62, 0.04)]
        dark.add(v, [order[::-1]], glowing(190, 70, 30, own=0.5))


def courses(part, rng, l, w, h, steps, tone, course=0.42):
    """Montón ordenado de ladrillos que baja en escalones hacia un lado."""
    n = int(h / course)
    for k in range(n):
        share = 1.0 if k < 2 else max(0.18, 1 - steps * max(0, k - 1) / n)
        long = l * share
        boxed(part, (-(l - long) / 2 + rng.normal(0, 0.05), rng.normal(0, 0.04), k * course), (long, w * (1 - 0.012 * k), course), 0, shade(rng, 0.88, 1.06, tone), bottom=True)


def kilns(relief, crowd_spots, piece="hornos", places=None, states=None):
    """Hornos de pila. Apunta en `crowd_spots` dónde hay humo, fuego y sitio para trabajar."""
    mud, brick, clay, dark, domes = Part(), Part(), Part(), Part(), Part()
    l, w, h = P.KILNS["size"]
    for k, (x, y) in enumerate(places or sitio.kilns()):
        rng = np.random.default_rng(500 + k)
        state = (states or sitio.KILN_STATE)[k % len(sitio.KILN_STATE)]
        z, turn = float(relief.height(x, y)), P.KILNS["turn"] + rng.normal(0, 2.0)
        size = (l * rng.uniform(0.94, 1.08), w * rng.uniform(0.95, 1.06), h * rng.uniform(0.92, 1.10))
        parts = {"mud": Part(), "brick": Part(), "clay": Part(), "dark": Part(), "dome": Part()}
        mouths = [size[0] * q for q in (-0.36, -0.18, 0.0, 0.18, 0.36)]
        if state == "arde":
            kiln_body(parts["dome"], rng, *size, (0.98, 0.92, 0.86))
            for q in mouths:
                for side in (-1, 1):
                    stoke(parts["brick"], parts["dark"], q, side * size[1] / 2 * 0.985, side, 0.5, True, rng)
            at = sitio.turn((x, y), 0, 0, turn)
            crowd_spots["humo"].append((*at, z + size[2] * 1.02))
            for side in (-1, 1):
                crowd_spots["fuego"].append((*sitio.turn((x, y), mouths[2], side * (size[1] / 2 + 0.35), turn), z + 0.35))
        elif state == "abre":  # ya cocido: se quita el barro y se sacan los ladrillos
            courses(parts["brick"], rng, size[0] * 0.92, size[1] * 0.9, size[2] * 0.95, 0.85, (1.05, 0.96, 0.90))
            for side in (-1, 1):
                boxed(parts["mud"], (-size[0] * 0.28, side * size[1] * 0.49, 0), (size[0] * 0.44, 0.35, size[2] * 0.7), 0, (0.9, 0.84, 0.78))
            boxed(parts["mud"], (-size[0] * 0.49, 0, 0), (0.35, size[1], size[2] * 0.86), 0, (0.86, 0.80, 0.74))
            crowd_spots["abre"].append((x, y, z, turn))
        else:  # lo están cargando: abajo los túneles, encima ladrillo crudo
            for q in mouths:
                boxed(parts["clay"], (q + 0.9 * size[0] * 0.1, 0, 0), (size[0] * 0.085, size[1] * 0.96, 1.1), 0, shade(rng, 0.9, 1.05))
            up = Part()
            courses(up, rng, size[0] * 0.98, size[1] * 0.96, size[2] * rng.uniform(0.45, 0.75), 0.7, (1.0, 0.97, 0.93))
            carry(parts["clay"], up, (0, 0, 1.1))
            crowd_spots["carga"].append((x, y, z, turn))
        for part, own in ((mud, "mud"), (brick, "brick"), (clay, "clay"), (dark, "dark"), (domes, "dome")):
            carry(part, parts[own], (x, y, z), turn)
    for part, name, mat in ((mud, "hornos", "revoque"), (brick, "hornos-ladrillo", "ladrillo"), (clay, "hornos-carga", "adobe"), (dark, "hornos-bocas", "plain")):
        if part.count:
            to_object(part, name, mat, piece)
    to_object(domes, "hornos-lomo", "revoque", piece, smooth=True)


def mud(relief, places, piece="ladrillos"):
    """Pisaderos: charcas de barro donde se amasa con paja y agua. Devuelve (este, norte, radio, alto)."""
    rim, paste, out = Part(), Part(), []
    for k, (x, y, r) in enumerate(places):
        rng, z = np.random.default_rng(900 + k), float(relief.height(x, y))
        n = 34
        t = np.arange(n) / n * 2 * pi
        soft = np.convolve(np.tile(rng.uniform(-1, 1, n), 3), np.ones(4) / 4, "same")[n:2 * n]
        rough = 1 + 0.10 * np.sin(2 * t + k) + 0.05 * np.sin(5 * t + 2 * k) + 0.05 * soft
        ring = lambda q, h: [(x + r * q * rough[j] * cos(a), y + r * q * rough[j] * sin(a) * 0.86, z + h * (1 + 0.5 * soft[j] * (h > 0.1))) for j, a in enumerate(t)]  # noqa: E731, B023
        tint = 0.74 + 0.07 * soft
        rim.sheet([ring(1.34, -0.14), ring(1.16, 0.13), ring(1.03, 0.16), ring(0.93, 0.0)], [[tuple(np.array((1.0, 0.93, 0.84)) * v * w) for v in tint] for w in (1.0, 0.86, 0.62)], closed=True)
        inner = [ring(q, 0.05) for q in (0.98, 0.66, 0.33)]
        wet = 0.34 + 0.06 * np.sin(3 * t + k) + 0.04 * soft
        paste.sheet(inner, [[tuple(np.array((1.0, 0.88, 0.74)) * v * w) for v in wet] for w in (1.0, 1.18)], closed=True)
        paste.add(inner[-1], [tuple(range(n))], tuple(np.array((1.0, 0.88, 0.74)) * 0.40))
        out.append((x, y, r, z + 0.06))
    to_object(rim, "pisaderos", "revoque", piece, smooth=True)
    to_object(paste, "barro", "revoque", piece)
    return out


def heaps(places, relief, pieces):
    """Montones: barro para los pisaderos, ceniza de los hornos y cascote. `pieces` dice de qué pieza es cada clase."""
    looks = {"barro": (0.60, 0.50, 0.38), "ceniza": (0.56, 0.52, 0.48), "cascote": (0.88, 0.62, 0.45)}
    parts = {}
    for k, (x, y, r, h, kind) in enumerate(places):
        rng, z = np.random.default_rng(1200 + k), float(relief.height(x, y))
        n = 20
        t = np.arange(n) / n * 2 * pi
        a, b, c = rng.uniform(0, 6.28, 3)
        w = 1 + 0.13 * np.sin(2 * t + a) + 0.07 * np.sin(3 * t + b) + 0.04 * np.sin(7 * t + c)
        lean = rng.uniform(-0.18, 0.18, 2) * r
        grid, tones = [], []
        for q, up in ((1.18, -0.10), (1.0, 0.03), (0.84, 0.20), (0.64, 0.50), (0.42, 0.78), (0.20, 0.95), (0.04, 1.0)):
            bump = 1 + (0.10 if 0.1 < q < 1.1 else 0) * np.sin(4 * t + b + 5 * q) + 0.05 * rng.normal(size=n) * (0.1 < q < 1.1)
            grid.append(np.c_[x + lean[0] * up + r * q * w * bump * np.cos(t), y + lean[1] * up + r * 0.86 * q * w * bump * np.sin(t), z + h * up * (1 + 0.06 * np.sin(3 * t + c))])
            tones.append([tuple(np.array(looks[kind]) * (0.86 + 0.16 * up) * rng.uniform(0.93, 1.07)) for _ in t])
        part = parts.setdefault((pieces[kind], kind), Part())
        part.sheet(grid, tones[:-1], closed=True)
        part.add(grid[-1], [tuple(range(n))], tones[-1][0])
    for (piece, kind), part in parts.items():
        to_object(part, f"monton-{kind}", "revoque", piece, smooth=True)


# --- Betún --------------------------------------------------------------------------------------------------
def bitumen(relief, piece="betun", pits=None):
    """Fosas donde se guarda el betún, con su brocal de barro."""
    rim, tar = Part(), Part()
    for k, (x, y) in enumerate(pits or P.BITUMEN):
        rng, z = np.random.default_rng(700 + k), float(relief.height(x, y))
        r = rng.uniform(2.6, 3.4)
        t = np.arange(16) / 16 * 2 * pi
        rough = rng.uniform(0.93, 1.08, 16)
        ring = lambda q, h: [(x + r * q * rough[j] * cos(a), y + r * q * rough[(j + 3) % 16] * sin(a), z + h) for j, a in enumerate(t)]  # noqa: E731
        rim.sheet([ring(1.45, -0.05), ring(1.22, 0.42), ring(1.04, 0.46), ring(0.97, 0.10)], [[shade(rng, 0.62, 0.95) for _ in t] for _ in range(3)], closed=True)
        surface = ring(1.0, 0.20)
        tar.add(surface, [tuple(range(16))], TAR)
        for _ in range(5):  # costras más claras
            a, q = rng.uniform(0, 2 * pi), rng.uniform(0.2, 0.75) * r
            tar.blob((x + q * cos(a), y + q * sin(a), z + 0.18), (rng.uniform(0.25, 0.6), rng.uniform(0.2, 0.5), 0.10), 0.3, k, tuple(np.array(TAR) * rng.uniform(1.2, 2.2)), 3, 7)
    to_object(rim, "fosas", "revoque", piece)
    to_object(tar, "betun", "plain", piece)


def landing(relief, piece="barcas"):
    """Embarcadero: una rampa de tierra apisonada con troncos, que entra en el agua."""
    mud, wood = Part(), Part()
    x, y = P.LANDING
    z = float(relief.height(x + 14, y + 3))
    mud.wall([(x + 11, y + 3), (x + 6, y + 1.7), (x - 4, y - 0.5), (x - 13, y - 2.8)], [6.6, 7.6, 7.4, 6.6], [z + 0.03, z + 0.06, P.WATER + 0.75, P.WATER + 0.45], P.WATER - 2.0, 0.6, (0.72, 0.66, 0.58))
    rng = np.random.default_rng(9)
    for k in range(18):
        s = 6 - k * 1.05
        px, py = x + s, y + 0.25 * s - 0.4
        level = float(np.interp(s, [-13, -4, 9, 20], [P.WATER + 0.45, P.WATER + 0.75, z + 0.16, z + 0.06]))
        wood.tube([(px + 0.9, py - 3.6, level + 0.06), (px - 0.9, py + 3.6, level + 0.06)], 0.11, 5, shade(rng, 0.7, 1.1, srgb(120, 90, 60)))
    for s, q in ((-12, 3.9), (-12, -3.9), (-5, 4.3), (-5, -4.3), (-16, 0.5)):
        wood.tube([(x + s - 0.24 * q, y + 0.25 * s + q, P.WATER - 2.5), (x + s - 0.24 * q, y + 0.25 * s + q, P.WATER + 2.0)], 0.13, 6, srgb(104, 78, 52))
    to_object(mud, "embarcadero", "revoque", piece)
    to_object(wood, "troncos", "plain", piece)


# --- La ciudad que empiezan ------------------------------------------------------------------------------------
def rooms(w, d, rng):
    """Planta de una casa de patio, medida desde su centro: muros interiores `(x0, y0, x1, y1)` y el patio."""
    cw, cd = w * rng.uniform(0.30, 0.42), d * rng.uniform(0.28, 0.38)
    x0, y0 = -cw / 2 + rng.uniform(-0.06, 0.06) * w, -cd / 2 + rng.uniform(0.0, 0.10) * d  # el cuarto principal, al sur
    x1, y1 = x0 + cw, y0 + cd
    lines = [(-w / 2, y0, w / 2, y0), (-w / 2, y1, w / 2, y1), (x0, y0, x0, y1), (x1, y0, x1, y1)]
    for low, high in ((-d / 2, y0), (y1, d / 2)):
        n = max(1, round(w / rng.uniform(5.0, 7.5)))
        for k in range(1, n):
            x = -w / 2 + w * k / n + rng.uniform(-0.5, 0.5)
            lines.append((x, low, x, high))
    for left, right in ((-w / 2, x0), (x1, w / 2)):
        if y1 - y0 > 7:
            y = (y0 + y1) / 2 + rng.uniform(-1, 1)
            lines.append((left, y, right, y))
    return lines, (x0, y0, x1, y1)


def town(relief, piece="ciudad"):
    """Solares con sus casas empezadas. Devuelve dónde se trabaja y dónde queda sitio."""
    walls, lime, floors, spots = Part(), Part(), Part(), []
    for lot in sitio.plots():
        rng = np.random.default_rng(lot["seed"])
        (w, d), at, state = lot["size"], lot["at"], lot["state"]
        w, d = w - 1.0, d - 1.0
        put = lambda u, v, at=at: sitio.turn(at, u, v)  # noqa: E731
        z = min(float(relief.height(*put(a * w / 2, b * d / 2))) for a in (-1, 1) for b in (-1, 1))
        inner, court = rooms(w, d, rng)
        outer = [(-w / 2, -d / 2, w / 2, -d / 2), (w / 2, -d / 2, w / 2, d / 2), (w / 2, d / 2, -w / 2, d / 2), (-w / 2, d / 2, -w / 2, -d / 2)]
        tone = np.array(shade(rng, 0.92, 1.08))
        spots.append((*at, z, state))
        if state == 0:  # la planta, marcada con cal y cuerdas
            for x0, y0, x1, y1 in outer + inner:
                (ax, ay), (bx, by) = put(x0, y0), put(x1, y1)
                h = 0.05 + max(float(relief.height(ax, ay)), float(relief.height(bx, by)), float(relief.height((ax + bx) / 2, (ay + by) / 2)))
                lime.wall([(ax, ay), (bx, by)], 0.35, h, h - 0.2, 0, srgb(236, 230, 214), caps=False)
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                lime.box((*put(a * w / 2, b * d / 2), z - 0.3), (0.10, 0.10, 1.2), P.TURN, 1, srgb(120, 90, 60))
            continue
        base = {1: 0.45, 2: 1.5, 3: 3.1, 4: 3.3}[state]
        door = rng.integers(4)
        for k, (x0, y0, x1, y1) in enumerate(outer + inner):
            thick = 1.0 if k < 4 else 0.8
            long = hypot(x1 - x0, y1 - y0)
            dx, dy = (x1 - x0) / long, (y1 - y0) / long
            cuts = [0.0]
            while cuts[-1] < long - 0.05:
                cuts.append(min(long, cuts[-1] + rng.uniform(3.0, 5.5)))
            gate = long * rng.uniform(0.35, 0.65) if (k < 4 and k == door) or k >= 4 else None
            level = base * rng.uniform(0.85, 1.08) if state < 4 else base + (0.62 if k < 4 else 0.0) - 0.011 * k  # nunca dos muros al ras
            for s0, s1 in zip(cuts, cuts[1:]):
                if state < 4:
                    level = float(np.clip(level + rng.choice([-0.45, 0, 0, 0.45]) * (0.4 if state == 1 else 1), 0.25, base * 1.25)) - 0.007 * k
                pieces = [(s0, s1)]
                if gate is not None and s0 < gate < s1:
                    pieces = [(s0, gate - 0.55), (gate + 0.55, s1)]
                for a, b in pieces:
                    if b - a < 0.15:
                        continue
                    if k < 4 and a == 0.0:
                        a = -thick / 2
                    if k < 4 and b == long:
                        b = long - thick / 2
                    m = (a + b) / 2
                    x, y = put(x0 + dx * m, y0 + dy * m)
                    boxed(walls, (x, y, z - 0.5), (b - a, thick, level + 0.5), P.TURN + np.degrees(np.arctan2(dy, dx)), tuple(tone * rng.uniform(0.95, 1.05)))
        g = [[(*put(a * w / 2, b * d / 2), z + 0.08) for a in (-1, 1)] for b in (-1, 1)]
        floors.sheet(g, tuple(tone * 0.95))
        if state == 4:  # con techo: la azotea deja abierto el patio
            x0, y0, x1, y1 = court
            top = z + base + 0.05
            for a, b, c, e in ((-w / 2, -d / 2, w / 2, y0), (-w / 2, y1, w / 2, d / 2), (-w / 2, y0, x0, y1), (x1, y0, w / 2, y1)):
                q = [put(a, b), put(c, b), put(c, e), put(a, e)]
                floors.add([(*r, top) for r in q], [(0, 1, 2, 3)], tuple(tone * rng.uniform(0.98, 1.08)))
    to_object(walls, "muros", "adobe", piece)
    to_object(lime, "trazado", "plain", piece)
    to_object(floors, "suelos", "revoque", piece)
    return spots


# --- Material suelto --------------------------------------------------------------------------------------------------
def mats(height, piece="esteras", spots=None, seed=40):
    """Esteras tendidas en lo alto de la torre, sobre la última hilada y antes del betún."""
    rng, part, done = np.random.default_rng(seed), Part(), []
    for u, v, wide, deep in spots or [(-10, 13, 10, 6), (6, 8, 8, 6), (-24.5, -8, 5, 12), (13, -4, 6, 6), (-4, -9, 8, 4), (24.5, 14, 5, 10), (-15, -25, 12, 4), (12, -13, 4, 4), (3, 25, 14, 5)]:
        for i in range(int(wide / 2)):
            for j in range(int(deep / 4) or 1):
                a, b = u - wide / 2 + 2 * i + 1, v - deep / 2 + 4 * j + min(deep, 4) / 2
                if rng.random() < 0.12:
                    continue
                z = float(height(a, b))
                if abs(z - float(height(a + 0.8, b + 1.4))) > 0.1 or abs(z - float(height(a - 0.8, b - 1.4))) > 0.1:
                    continue
                turn = radians(rng.normal(0, 1.5))
                q = [(-0.96, -min(deep, 4) * 0.48), (0.96, -min(deep, 4) * 0.48), (0.96, min(deep, 4) * 0.48), (-0.96, min(deep, 4) * 0.48)]
                w = [(a + x * cos(turn) - y * sin(turn), b + x * sin(turn) + y * cos(turn)) for x, y in q]
                part.add([(*r, z + 0.05 + 0.02 * rng.random()) for r in w], [(0, 1, 2, 3)], shade(rng, 0.92, 1.12), [np.array(q) + 1])
                done.append((a, b, z))
    whole = Part()
    carry(whole, part, turn=P.TURN)
    to_object(whole, "esteras", "estera", piece)
    return done
