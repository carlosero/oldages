"""La isla del centro: bancales, escalinata, templo de Poseidón con su estatua, santuario, palacio, fuentes y bosque."""

from math import cos, degrees, pi, sin, sqrt

import numpy as np

import plan as P
from comun import light
from comun.shapes import Part, srgb
from piezas import BLACK_ROCK, GOLD, IVORY, ORICHALCUM, RED_ROCK, SILVER, TERRACOTTA, UP, WHITE_ROCK, arc, column, frame, gable, lit, means, mesh, pane, sweep, tone

GILT = lit(GOLD, 0.30)
SHINE = lit(GOLD, 0.55)
PLATE = lit(SILVER, 0.08)
FIRE_ROCK = lit(ORICHALCUM, 0.25)
SHADOW = srgb(44, 38, 36)


# --- Bancales y escalinatas ----------------------------------------------------------------------------
STAIRS = ((P.ROAD, 30.8), (50.0, 13.0), (232.0, 13.0), (318.0, 13.0))  # rumbo y ancho


def terraces(w):
    """Muros que sostienen la colina, uno de cada piedra, con su pretil."""
    levels = [P.LAND["isla"], *(z for _, z in P.HILL)]
    for k, ((r, high), color) in enumerate(zip(P.HILL, (WHITE_ROCK, RED_ROCK, BLACK_ROCK, WHITE_ROCK))):
        low = levels[k]
        holes = [(b - degrees(wide / 2 / r), b + degrees(wide / 2 / r)) for b, wide in STAIRS]
        holes = sorted((a % 360, b % 360) for a, b in holes)
        for j in range(len(holes)):
            a, b = holes[j][1], holes[(j + 1) % len(holes)][0] + (360 if j == len(holes) - 1 else 0)
            sweep(w("sillar", "colina"), arc(r, a, b, 3.4), r, [(1.2, low - 0.8), (0.9, high - 0.5), (1.15, high + 0.1), (1.15, high + 1.1), (0.0, high + 1.1), (0.0, high - 0.2)],
                  [0, high - low, high - low + 0.8, high - low + 1.8, high - low + 2.9, high - low + 4], 1, [color, WHITE_ROCK, WHITE_ROCK, WHITE_ROCK, (0.9, 0.87, 0.82)],
                  ["out", "out", "out", "up", "in"], group=8)


def stairs(w):
    levels = [P.LAND["isla"], *(z for _, z in P.HILL)]
    s, floor = w("sillar", "colina"), w("losa", "colina")
    for b, wide in STAIRS:
        for k, (r, high) in enumerate(P.HILL):
            low = levels[k]
            rise = high - low
            run = 19.0
            out = frame(P.polar(b, r), b)  # x crece bajando la cuesta
            n = 11
            y = np.array([-wide / 2, wide / 2])
            rows, maps, looks = [], [], []
            for j in range(n):
                z1, z0 = high - rise * j / n, high - rise * (j + 1) / n
                x = run * (j + 1) / n
                rows += [out(run * j / n, y, z1), out(x, y, z1), out(x, y, z0)]
                maps += [np.c_[y, np.full(2, run * j / n)], np.c_[y, np.full(2, x)], np.c_[y, np.full(2, x + rise / n)]]
                looks += [UP, out(1, 0, 0) - out(0, 0, 0), UP]
            mesh(floor, rows, maps, [(1, 0.98, 0.94) if j % 3 == 0 else (0.86, 0.83, 0.78) for j in range(len(rows) - 1)], looks[:-1], 99)
            for side in (-1, 1):  # zancas a los dos lados, con un pedestal arriba y otro abajo
                x = np.linspace(-1.0, run + 1.5, 6)
                top = high + 1.0 - rise * np.clip(x / run, 0, 1)
                look = out(0, side, 0) - out(0, 0, 0)
                rows = [out(x, side * (wide / 2 + 1.6), low - 0.6), out(x, side * (wide / 2 + 1.6), top), out(x, side * wide / 2, top), out(x, side * wide / 2, top - 1.8)]
                mesh(s, rows, [np.c_[x, np.zeros(6)], np.c_[x, top - low], np.c_[x, top - low + 1.6], np.c_[x, top - low + 3.4]], [RED_ROCK if k % 2 == 0 else BLACK_ROCK, WHITE_ROCK, WHITE_ROCK], [look, UP, -look], 99)
                if wide > 20:
                    s.box(out(run + 1.5, side * (wide / 2 + 1.0), low - 0.5), (4.2, 4.2, 5.2), 90 - b, 0.94, WHITE_ROCK)
                    w("metal", "colina").box(out(run + 1.5, side * (wide / 2 + 1.0), low + 4.7), (1.8, 1.8, 3.4), 90 - b, 0.15, GILT)


# --- Templo de Poseidón ----------------------------------------------------------------------------------
def temple(w):
    """Un estadio de largo y medio de ancho. Por fuera, plata con remates de oro; por dentro, oricalco y techo de marfil.

    El pórtico y las columnas son griegos. Los escalones de colores, el portal que sube en escalones hasta la
    cornisa, las almenas y los cuernos no lo son: Platón dice que tenía algo de bárbaro.
    """
    t = P.TEMPLE
    (cx, cy), long, wide = t["at"], t["long"], t["wide"]
    ground = P.TOP
    s, m, g, f = w("sillar", "templo"), w("metal", "templo"), w("metal", "templo", "-oro"), w("losa", "templo")
    base, steps, rise = ground, 5, 1.25
    for k in range(steps):
        more = 3.0 * (steps - 1 - k)
        s.box((cx, cy, base + rise * k), (wide + 2 * more, long + 2 * more, rise), 0, 1.0, [BLACK_ROCK, WHITE_ROCK, RED_ROCK, WHITE_ROCK, WHITE_ROCK][k], top=True)
    floor = base + rise * steps
    f.add([(cx - wide / 2, cy - long / 2, floor + 0.05), (cx + wide / 2, cy - long / 2, floor + 0.05), (cx + wide / 2, cy + long / 2, floor + 0.05), (cx - wide / 2, cy + long / 2, floor + 0.05)], [(0, 1, 2, 3)], (0.98, 0.95, 0.9))
    for k in range(steps):  # escalera de delante, ancha como la nave
        s.box((cx, cy - long / 2 - 3.0 * steps + 1.5 + 3.0 * k, base), (46, 4.0, rise * (k + 1)), 0, 1.0, WHITE_ROCK)
    high, r = 26.0, 2.45
    ex, ey = wide / 2 - 3.6, long / 2 - 3.6
    gate = 0.47 * ex  # medio hueco del portal
    front = np.array([-1.0, -0.735, -0.47, 0.47, 0.735, 1.0]) * ex
    back = np.linspace(-ex, ex, 8)
    sides = np.linspace(-ey, ey, 17)
    spots = [(x, -ey) for x in front] + [(x, ey) for x in back] + [(x, y) for x in (-ex, ex) for y in sides[1:-1]]
    COLUMNS.extend(("fuste-plata", cx + x, cy + y, floor, 1.0, 1.0) for x, y in spots)
    # Dentro del pórtico, dos pilares de oricalco que llegan al techo.
    for x in (-gate, gate):
        shaft(g, g, (cx + x, cy - ey + 14.5, floor), r * 1.05, high + 8.0, FIRE_ROCK)
    # Nave: muros de plata algo inclinados. Por delante está abierta.
    nx, ny0, ny1, top = 30.0, cy - ey + 20.0, cy + ey - 13.0, floor + high
    thick, roof = 3.2, high + 8.4
    inside = lit(tone(ORICHALCUM, 0.86), 0.04)
    for sx in (-1, 1):
        for z0, z1, x0, x1, color, stone in ((floor, floor + 3.0, nx + 1.5, nx + 1.2, tone(PLATE, 0.8), m), (floor + 3.0, top, nx + 1.0, nx, PLATE, m)):
            y = np.linspace(ny0, ny1, 5)
            mesh(stone, [np.c_[np.full(5, cx + sx * x0), y, np.full(5, z0)], np.c_[np.full(5, cx + sx * x1), y, np.full(5, z1)]], [np.c_[y, np.zeros(5)], np.c_[y, np.full(5, z1 - z0)]], color, (sx, 0, 0), 99)
        x = cx + sx * (nx - thick)
        y = np.linspace(ny0, ny1, 5)
        mesh(g, [np.c_[np.full(5, x), y, np.full(5, floor)], np.c_[np.full(5, x), y, np.full(5, floor + roof)]], [np.c_[y, np.zeros(5)], np.c_[y, np.full(5, roof)]], inside, (-sx, 0, 0), 99)
        for k in range(6):  # pilares adosados de plata, y entre ellos nichos con figuras de oro
            y = ny0 + 8 + 22.0 * k
            if y < ny1 - 6:
                m.box((x - sx * 0.9, y, floor), (1.8, 3.2, roof), 0, 1.0, PLATE)
        s.add([(cx + sx * (nx - thick), ny0, floor), (cx + sx * (nx + 1.5), ny0, floor), (cx + sx * nx, ny0, floor + roof), (cx + sx * (nx - thick), ny0, floor + roof)], [(0, 1, 2, 3) if sx > 0 else (3, 2, 1, 0)], WHITE_ROCK)
    x = np.array([cx - nx - 1, cx + nx + 1])
    mesh(m, [np.c_[x, [ny1] * 2, [floor] * 2], np.c_[x, [ny1] * 2, [top] * 2]], [np.c_[x, [0, 0]], np.c_[x, [high] * 2]], PLATE, (0, 1, 0), 99)
    x = np.array([cx - nx + thick, cx + nx - thick])
    mesh(g, [np.c_[x, [ny1 - 2] * 2, [floor] * 2], np.c_[x, [ny1 - 2] * 2, [floor + roof] * 2]], [np.c_[x, [0, 0]], np.c_[x, [roof] * 2]], inside, (0, -1, 0), 99)
    y = np.array([ny0, ny1 - 2])  # el piso de la nave también es de oricalco
    mesh(g, [np.c_[[cx - nx + thick] * 2, y, [floor + 0.12] * 2], np.c_[[cx + nx - thick] * 2, y, [floor + 0.12] * 2]], [np.c_[y, [0, 0]], np.c_[y, [2 * (nx - thick)] * 2]], tone(inside, 0.85), UP, 99)
    # Techo de marfil, a la altura de la cabeza de la estatua, con vigas de oro, plata y oricalco.
    ys = np.linspace(cy - ey + 6, ny1, 12)
    for k, (a, b) in enumerate(zip(ys, ys[1:])):
        w("cal", "templo").add([(cx - nx, a, floor + roof), (cx + nx, a, floor + roof), (cx + nx, b, floor + roof), (cx - nx, b, floor + roof)], [(3, 2, 1, 0)], lit(IVORY, 0.2))
        g.box((cx, a, floor + roof - 0.9), (2 * nx, 1.1, 0.9), 0, 1.0, (GILT, PLATE, FIRE_ROCK)[k % 3], top=False, bottom=True)
    # Entablamento de plata: se corta en el portal, que sube en escalones hasta la cornisa.
    lx, ly = wide + 1.0, long + 1.0
    z = floor + high
    frieze = tone(PLATE, 0.62)
    for dz, more, color, door in ((3.4, 0.0, PLATE, gate - 4.5), (3.2, -0.4, frieze, gate - 8.0)):
        a, b = lx / 2 + more, ly / 2 + more
        m.box((cx, cy + b - 3, z), (2 * a, 6.0, dz), 0, 1.0, color, bottom=True)
        for sx in (-1, 1):
            m.box((cx + sx * (a - 3), cy, z), (6.0, 2 * b - 12, dz), 0, 1.0, color, bottom=True)
            m.box((cx + sx * (a + door) / 2, cy - b + 3, z), (a - door, 6.0, dz), 0, 1.0, color, bottom=True)
        z += dz
    cornice = z + 1.8
    beam(m, cx, cy, lx + 4.4, ly + 4.4, 6.0, z, 1.8, tone(PLATE, 0.95))
    for x in np.linspace(-lx / 2 + 3, lx / 2 - 3, 14):  # discos del friso
        for y in (cy - ly / 2, cy + ly / 2):
            if y > cy or abs(x) > gate - 6.0:
                m.box((cx + x, y, floor + high + 3.9), (2.2, 1.2, 2.2), 0, 1.0, PLATE, bottom=True)
    for y in np.linspace(-ly / 2 + 3, ly / 2 - 3, 27):
        for x in (-lx / 2, lx / 2):
            m.box((cx + x, cy + y, floor + high + 3.9), (1.2, 2.2, 2.2), 0, 1.0, PLATE, bottom=True)
    # Tejado de plata a dos aguas, en ocho paños por lado, con nervios.
    peak = ground + t["top"]
    half, end = lx / 2 + 2.6, ly / 2 + 2.6
    slope = ((peak - cornice) ** 2 + half**2) ** 0.5
    ys = np.linspace(cy - end, cy + end, 9)
    for k, (a, b) in enumerate(zip(ys, ys[1:])):
        for sx in (-1, 1):
            q = [(cx + sx * half, a, cornice), (cx + sx * half, b, cornice), (cx, b, peak), (cx, a, peak)]
            uv = [np.array([(a, 0), (b, 0), (b, slope), (a, slope)])]
            m.add(q, [(0, 1, 2, 3)] if sx > 0 else [(3, 2, 1, 0)], tone(PLATE, 0.93 if k % 2 else 1.0), uv if sx > 0 else [uv[0][::-1]])
    for y in ys:
        for sx in (-1, 1):
            m.tube([(cx + sx * half, y, cornice + 0.4), (cx, y, peak + 0.4)], 0.7, 4, tone(PLATE, 1.05), caps=False)
    # De aquí para arriba, los remates: son de oro.
    g.tube([(cx, cy - end - 1, peak + 0.6), (cx, cy + end + 1, peak + 0.6)], 1.1, 6, SHINE)
    for k in range(17):
        g.box((cx, cy - end + 2 * end * (k + 0.5) / 17, peak + 1.4), (0.8, 3.0, 2.6), 0, (1.0, 0.3), GILT)
    for sy in (-1, 1):
        y = cy + sy * (ly / 2 + 0.4)
        tri = [(cx - lx / 2 + 1, y, cornice), (cx + lx / 2 - 1, y, cornice), (cx, y, peak - 0.9)]
        m.add(tri, [(0, 1, 2) if sy < 0 else (2, 1, 0)], tone(PLATE, 0.46))
        trident(m, cx, y + sy * 1.0, cornice + 0.8, 9.6, tone(PLATE, 1.1))
        for side in (-1, 1):  # escudos de plata, menores hacia las esquinas
            for k in range(4):
                a = 9.5 + 8.4 * k
                r = min(3.0, ((peak - cornice) * (1 - a / (lx / 2)) - 0.8) * 0.46)
                if r > 0.6:
                    disc(m, (cx + side * a, y, cornice + 0.6 + r), r, sy, PLATE)
        g.box((cx, y, peak), (4.0, 4.0, 9.5), 0, 0.1, SHINE)
        for side in (-1, 1):
            x = cx + side * (lx / 2 + 1.0)
            g.box((x, y, cornice), (6.0, 6.0, 2.6), 0, 0.9, GILT)
            for d in (-1, 1):
                g.tube([(x + d * 1.4, y, cornice + 2.4), (x + d * 4.4, y, cornice + 4.4), (x + d * 4.8, y, cornice + 7.6), (x + d * 3.4, y, cornice + 10.4)], [1.1, 0.95, 0.65, 0.12], 6, SHINE, caps=False)
    for y in np.linspace(-end + 6, end - 6, 24):  # almenas escalonadas
        for sx in (-1, 1):
            g.box((cx + sx * half, cy + y, cornice), (1.4, 4.2, 1.5), 0, 1.0, GILT)
            g.box((cx + sx * half, cy + y, cornice + 1.5), (1.4, 2.0, 1.4), 0, 1.0, GILT)
    glow = (1.0, 0.80, 0.54)
    for y, z, power in ((cy - ey + 26, floor + 24, 34000), (cy - 32, floor + 29, 26000), (cy + 34, floor + 24, 22000)):
        light.bulb((cx, y, z), power, glow, 5.0, "templo")
    for x in (-34, 34):
        light.bulb((cx + x, cy - long / 2 - 4, floor + 7), 6000, (1.0, 0.55, 0.22), 1.5, "templo")
    return floor


COLUMNS = []  # las que se repiten: modelo, sitio, ancho y alto. Las coloca `vida.py` como copias, que pesan mucho menos


def shaft(body, trim, at, r, high, color=PLATE):
    """Columna estriada con basa y capitel lisos."""
    ends = tone(color, 1.06)
    n = 14
    t = np.arange(n) / n * 2 * pi
    flute = np.where(np.arange(n) % 2, 1.0, 0.93)
    x, y, z = at
    ring = lambda a, h, k=1.0: np.c_[x + a * np.cos(t) * k, y + a * np.sin(t) * k, np.full(n, z + h)]  # noqa: E731
    rows = [ring(r, 1.0, flute), ring(r * 0.98, high * 0.35, flute), ring(r * 0.82, high - 3.0, flute)]
    run = np.r_[t, 2 * pi] * r
    close = lambda q: np.vstack([q, q[:1]])  # noqa: E731
    mesh(body, [close(q) for q in rows], [np.c_[run, np.full(n + 1, h)] for h in (1.0, high * 0.35, high - 3.0)], color, lambda p: (p[0] - x, p[1] - y, 0), 99)
    trim.lathe([(r * 1.28, 0), (r * 1.24, 0.6), (r * 1.02, 1.0)], at, n, ends)
    trim.lathe([(r * 0.84, high - 3.0), (r * 1.0, high - 2.4), (r * 1.42, high - 1.2)], at, n, ends)
    trim.box((x, y, z + high - 1.2), (r * 2.9, r * 2.9, 1.2), 0, 1.0, ends, bottom=True)


def beam(part, cx, cy, lx, ly, thick, z, high, color):
    """Marco rectangular: cuatro vigas."""
    part.box((cx, cy - ly / 2 + thick / 2, z), (lx, thick, high), 0, 1.0, color, bottom=True)
    part.box((cx, cy + ly / 2 - thick / 2, z), (lx, thick, high), 0, 1.0, color, bottom=True)
    for sx in (-1, 1):
        part.box((cx + sx * (lx / 2 - thick / 2), cy, z), (thick, ly - 2 * thick, high), 0, 1.0, color, bottom=True)


def disc(part, at, r, way, color):
    """Escudo redondo en relieve, sobre una pared que mira a -y o a +y según `way`."""
    x, y, z = at
    n = 14
    t = np.arange(n) / n * 2 * pi
    hoop = lambda k, d: np.c_[x + r * k * np.cos(t), np.full(n, y + way * d), z + r * k * np.sin(t)]  # noqa: E731
    part.sheet([hoop(1.0, 0.0), hoop(1.0, 0.7), hoop(0.74, 0.8), hoop(0.66, 0.45), hoop(0.3, 0.6), hoop(0.04, 1.3)], [[tone(color, k)] * n for k in (0.8, 1.05, 0.7, 0.86, 1.05)], closed=True, flip=way > 0)


def trident(part, x, y, z, high, color=SHINE):
    part.box((x, y, z), (high * 0.09, 1.2, high * 0.62), 0, 1.0, color)
    part.box((x, y, z + high * 0.52), (high * 0.66, 1.2, high * 0.09), 0, 1.0, color)
    for k in (-1, 0, 1):
        part.box((x + k * high * 0.285, y, z + high * 0.55), (high * 0.09, 1.2, high * (0.45 if k == 0 else 0.36)), 0, (0.4, 1.0), color)


# --- La estatua -------------------------------------------------------------------------------------------
def horse(part, at, turn, size, color, seed=0, wings=True):
    """Caballo alado al galope, de oro. `size` son los metros hasta la cruz."""
    p = Part()
    rng = np.random.default_rng(seed)
    rings = []
    for x, rx, rz, z in ((-0.62, 0.10, 0.12, 1.02), (-0.52, 0.20, 0.24, 1.0), (-0.2, 0.21, 0.24, 0.98), (0.2, 0.20, 0.25, 1.02), (0.5, 0.18, 0.26, 1.1), (0.62, 0.09, 0.14, 1.16)):
        t = np.arange(8) / 8 * 2 * pi
        rings.append(np.c_[np.full(8, x), rx * np.cos(t), z + rz * np.sin(t)])
    p.sheet(rings, color, closed=True)
    p.tube([(0.48, 0, 1.14), (0.66, 0, 1.40), (0.76, 0, 1.68)], [0.19, 0.14, 0.10], 6, color, caps=False)
    p.tube([(0.70, 0, 1.70), (0.86, 0, 1.64), (1.06, 0, 1.46)], [0.10, 0.10, 0.055], 6, color)
    p.add([(0.40, 0, 1.36), (0.58, 0, 1.62), (0.70, 0, 1.88), (0.62, 0.0, 1.60), (0.48, 0, 1.28)], [(0, 1, 2, 3, 4)], tone(color, 0.8))
    lift = rng.uniform(-0.06, 0.06)
    for y, k in ((-0.12, 0), (0.12, 1)):
        p.tube([(0.46, y, 0.98), (0.80 - 0.1 * k, y, 0.86 + lift), (0.74 - 0.06 * k, y, 0.52 + lift)], [0.09, 0.055, 0.045], 5, color)
        p.tube([(-0.50, y, 0.98), (-0.66 - 0.06 * k, y, 0.60), (-0.60 - 0.14 * k, y, 0.32), (-0.76 - 0.1 * k, y, 0.04)], [0.12, 0.07, 0.05, 0.045], 5, color)
    p.tube([(-0.60, 0, 1.10), (-0.84, 0, 1.12), (-1.06, 0, 0.84)], [0.05, 0.09, 0.02], 5, tone(color, 0.85), caps=False)
    if wings:
        for side in (-1, 1):
            root = [(0.34, side * 0.17, 1.18), (0.12, side * 0.18, 1.18), (-0.10, side * 0.17, 1.14)]
            mid = [(0.30, side * 0.52, 1.66), (-0.02, side * 0.50, 1.56), (-0.36, side * 0.44, 1.40)]
            tip = [(0.02, side * 0.80, 2.16), (-0.34, side * 0.74, 1.96), (-0.66, side * 0.62, 1.66)]
            p.sheet([root, mid, tip], [[tone(color, 1.0), tone(color, 0.88)], [tone(color, 0.92), tone(color, 0.8)]], flip=side > 0)
    return part.join(p, at, turn, size)


def poseidon(w, floor):
    """Poseidón de pie en su carro, con manto y tridente, y seis caballos alados delante. Con la cabeza roza el techo."""
    x, y = P.TEMPLE["at"][0], P.TEMPLE["at"][1] - 40.0
    g, d = w("metal", "estatua"), w("metal", "estatua", "-manto")
    w.density["estatua"] = 3.0
    gold, cloak = lit(GOLD, 0.16), lit(srgb(206, 112, 66), 0.12)
    z = floor
    w("sillar", "estatua").box((x, y, z), (30, 26, 2.4), 0, 0.97, BLACK_ROCK)
    z += 2.4
    # Carro: caja curva con dos ruedas.
    t = np.linspace(-0.15 * pi, 1.15 * pi, 13)
    rim = lambda r, h: np.c_[x + 6.2 * r * np.cos(t), y + 1.5 - 5.2 * r * np.sin(t), np.full(13, z + h)]  # noqa: E731
    g.sheet([rim(1.0, 2.0), rim(1.10, 5.2), rim(1.16, 7.6)], tone(gold, 0.9))
    g.sheet([rim(1.10, 7.6), rim(0.94, 2.4)], tone(gold, 0.7), flip=True)
    g.box((x, y + 2.0, z + 1.6), (12.4, 10.0, 0.9), 0, 1.0, tone(gold, 0.8), bottom=True)
    for side in (-1, 1):
        cx = x + side * 7.6
        a = np.arange(17) / 16 * 2 * pi
        hoop = lambda r, k: np.c_[np.full(17, cx + k), y + 3.0 + r * np.cos(a), z + 3.2 + r * np.sin(a)]  # noqa: B023, E731
        g.sheet([hoop(2.5, -0.35), hoop(3.2, -0.35), hoop(3.2, 0.35), hoop(2.5, 0.35), hoop(2.5, -0.35)], gold)
        for k in range(4):
            b = pi * k / 4
            g.tube([(cx, y + 3.0 - 2.7 * cos(b), z + 3.2 - 2.7 * sin(b)), (cx, y + 3.0 + 2.7 * cos(b), z + 3.2 + 2.7 * sin(b))], 0.25, 4, gold, caps=False)
    # El dios: 30 metros de pies a cabeza. Túnica hasta los pies y manto que cae por detrás.
    h = 29.2
    base = z + 2.4
    n = 16
    t = np.arange(n) / n * 2 * pi
    fold = lambda k: 1 + k * np.where(np.arange(n) % 2, 1, -1)  # noqa: E731
    body = [(0.0, 4.3, 3.6, 0.0, 0.07), (0.10, 3.7, 3.2, 0.0, 0.08), (0.30, 3.2, 2.8, -0.1, 0.07), (0.46, 3.0, 2.5, -0.2, 0.05), (0.56, 2.6, 2.1, -0.2, 0.02), (0.68, 3.5, 2.4, -0.2, 0.0), (0.77, 3.9, 2.3, -0.1, 0.0), (0.815, 2.6, 1.7, 0.0, 0.0), (0.835, 1.25, 1.2, 0.0, 0.0), (0.865, 1.1, 1.1, -0.1, 0.0)]
    g.sheet([np.c_[x + a * fold(k) * np.cos(t), y + 2.0 + c + b * fold(k) * np.sin(t), np.full(n, base + h * s)] for s, a, b, c, k in body], [[gold if i < 4 else tone(gold, 1.04)] * n for i in range(len(body) - 1)], closed=True)
    head = (x, y + 1.7, base + h * 0.915)
    g.blob(head, (1.75, 1.9, 2.2), 0.0, 1, tone(gold, 1.05), 7, 12)
    g.blob((head[0], head[1] - 1.2, head[2] - 1.9), (1.35, 1.0, 2.0), 0.16, 4, tone(gold, 0.86), 5, 9)  # barba
    g.blob((head[0], head[1] + 0.5, head[2] + 0.5), (2.0, 1.9, 1.9), 0.12, 5, tone(gold, 0.84), 5, 10)  # pelo
    for k in range(9):  # corona de puntas
        a = 2 * pi * k / 9
        g.box((head[0] + 1.9 * cos(a), head[1] + 0.2 + 1.9 * sin(a), head[2] + 1.2), (0.55, 0.55, 1.9), degrees(a), 0.15, SHINE)
    belt = lambda s, k: np.c_[x + 2.75 * k * np.cos(t), y + 1.8 + 2.25 * k * np.sin(t), np.full(n, base + h * s)]  # noqa: E731
    g.sheet([belt(0.535, 1.0), belt(0.54, 1.12), belt(0.565, 1.12), belt(0.57, 1.0)], SHINE, closed=True)
    # Brazo izquierdo con las riendas y derecho con el tridente.
    shoulder = base + h * 0.775
    g.tube([(x + 3.4, y + 1.8, shoulder), (x + 5.6, y - 0.6, shoulder - 4.2), (x + 4.4, y - 5.0, shoulder - 5.2)], [1.25, 0.95, 0.7], 8, gold)
    g.tube([(x - 3.4, y + 1.8, shoulder), (x - 6.6, y + 0.2, shoulder - 2.6), (x - 7.4, y - 2.4, shoulder + 1.8)], [1.25, 0.95, 0.7], 8, gold)
    pole = (x - 7.5, y - 2.8)
    g.tube([(*pole, z + 1.0), (*pole, base + h * 0.99)], 0.36, 6, SHINE)
    trident(g, pole[0], pole[1], base + h * 0.90, 6.4)
    cape = []
    for s, wide, back in ((0.80, 3.4, 1.6), (0.66, 4.6, 3.2), (0.44, 5.4, 4.4), (0.22, 6.0, 5.4), (0.02, 6.6, 6.6)):
        u = np.linspace(-1, 1, 11)
        cape.append(np.c_[x + wide * u, y + 2.0 + back * (1 - 0.42 * u * u) + 0.34 * np.where(np.arange(11) % 2, 1, -1), np.full(11, base + h * s)])
    d.sheet(cape, cloak)
    d.sheet(np.array(cape) - [0, 0.35, 0], tone(cloak, 0.7), flip=True)
    # Seis caballos en abanico, saliendo hacia la puerta.
    for k, (dx, dy, turn) in enumerate(((-2.3, -14.5, 0), (2.3, -14.5, 0), (-6.9, -13.0, -5), (6.9, -13.0, 5), (-11.6, -10.6, -11), (11.6, -10.6, 11))):
        horse(g, (x + dx, y + dy, z - 1.0), -90 + turn, 7.4, tone(gold, 0.92 + 0.05 * (k % 3)), k)
        g.tube([(x + 4.4 - 0.4 * k, y - 5.2, shoulder - 5.2), (x + dx * 0.9, y + dy - 3.6, z + 9.6)], 0.12, 3, SHINE, caps=False)
    light.bulb((x + 9, y - 20, z + 24), 7000, (1.0, 0.86, 0.66), 4.0, "estatua")
    return x, y, z


# --- Santuario, columna y altar ------------------------------------------------------------------------------
def shrine(w):
    """Santuario de Clito: muro de oro sin puerta y, dentro, una capilla antigua entre olivos."""
    (x, y), side, z = P.SHRINE["at"], P.SHRINE["side"], P.TOP
    g, s = w("metal", "santuario"), w("sillar", "santuario")
    half, high = side / 2, 7.5
    for k in range(4):
        a = 90 * k
        out = frame((x, y), a)
        q = np.linspace(-half, half, 7)
        look = out(1, 0, 0) - out(0, 0, 0)
        mesh(s, [out(half + 0.5, q, z - 0.3), out(half + 0.5, q, z + 1.2)], [np.c_[q, np.zeros(7)], np.c_[q, np.full(7, 1.5)]], BLACK_ROCK, look, 99)
        rows = [out(half, q, z + 1.2), out(half, q, z + high), out(half - 1.2, q, z + high), out(half - 1.2, q, z)]
        mesh(g, rows, [np.c_[q, np.full(7, v)] for v in (0, 6, 6.6, 13)], [GILT, SHINE, tone(GILT, 0.9)], [look, UP, -look], 99)
        for j in range(7):
            g.box(out(half - 0.6, -half + side * j / 7 + side / 14, z + high), (1.2, 2.6, 1.5), 90 - a, (1.0, 0.45), SHINE)
        g.box(out(half - 0.4, half - 0.4, z), (3.4, 3.4, high + 2.2), 90 - a, 0.94, GILT)
        g.box(out(half - 0.4, half - 0.4, z + high + 2.2), (2.2, 2.2, 3.6), 90 - a, 0.1, SHINE)
    s.box((x, y, z), (13, 15, 1.4), 0, 0.96, WHITE_ROCK)
    s.box((x, y + 1, z + 1.4), (8, 9, 5.4), 0, 0.96, RED_ROCK)
    for dx in (-4.6, 4.6):
        column(s, (x + dx, y - 5.6, z + 1.4), 0.7, 5.4, WHITE_ROCK, 8)
    gable(w("teja", "santuario"), (x, y, z + 6.8), (14, 11), 3.0, 90, IVORY, WHITE_ROCK, 0.6)


def law_column(w):
    """La columna de oricalco con las leyes y el altar grande delante del templo."""
    x, y = P.COLUMN
    z = P.TOP
    s, g = w("sillar", "columna"), w("metal", "columna")
    s.lathe([(8.0, 0), (8.0, 0.6), (6.4, 0.6), (6.4, 1.2), (4.8, 1.2), (4.8, 1.8)], (x, y, z), 20, WHITE_ROCK)
    g.lathe([(1.7, 0), (1.6, 0.5), (1.25, 0.8), (1.18, 7.6), (1.7, 8.2), (1.7, 8.8), (0.6, 9.0), (0.5, 10.4), (0.0, 11.0)], (x, y, z + 1.8), 16, FIRE_ROCK)
    for k in range(7):  # renglones grabados
        g.lathe([(1.26, 0), (1.28, 0.12), (1.26, 0.24)], (x, y, z + 3.4 + 0.8 * k), 16, tone(FIRE_ROCK, 0.5))
    ax, ay = P.ALTAR
    for k in range(4):
        s.box((ax, ay, z + 0.9 * k), (26 - 3.4 * k, 17 - 3.2 * k, 0.9), 0, 1.0, [BLACK_ROCK, WHITE_ROCK, RED_ROCK, WHITE_ROCK][k])
    s.box((ax, ay, z + 3.6), (12.0, 5.2, 3.0), 0, 0.92, WHITE_ROCK)
    g.box((ax, ay, z + 6.6), (12.8, 6.0, 0.8), 0, 1.0, GILT, bottom=True)
    for d in (-1, 1):
        for e in (-1, 1):
            g.box((ax + d * 5.8, ay + e * 2.4, z + 7.4), (1.0, 1.0, 1.7), 0, 0.2, GILT)


# --- Palacio ---------------------------------------------------------------------------------------------------
def wing(w, at, size, high, stone, roof=None, arcade=None, floors=2):
    """Cuerpo del palacio: muro con hiladas de otro color, ventanas en cada piso y tejado o azotea."""
    x, y, z = at
    l, d = size
    s, p = w("sillar", "palacio"), w("plain", "palacio")
    s.box((x, y, z - 0.5), (l + 1.0, d + 1.0, 2.0), 0, 1.0, BLACK_ROCK)
    s.box((x, y, z + 1.5), (l, d, high - 1.5), 0, 0.985, stone, top=roof is None)
    each = high / floors
    for f in range(floors):
        if f:
            s.box((x, y, z + each * f), (l + 0.8, d + 0.8, 0.8), 0, 1.0, RED_ROCK if stone is not RED_ROCK else WHITE_ROCK, bottom=True)
        for face, (size_, count) in enumerate(((l, int(l / 6.5)), (d, int(d / 6.5)), (l, int(l / 6.5)), (d, int(d / 6.5)))):
            for k in range(count):
                q = -size_ / 2 + size_ * (k + 0.5) / count
                n = [(0, -1), (1, 0), (0, 1), (-1, 0)][face]
                cx, cy = x + n[0] * l / 2 + abs(n[1]) * q, y + n[1] * d / 2 + abs(n[0]) * q
                lean = 0.13 - 0.0075 * (l if n[0] else d) * (each * f + each * 0.3) / high  # la pared se mete un poco al subir
                pane(p, (cx + n[0] * lean, cy + n[1] * lean, z + each * f + each * 0.3), (1.7, each * 0.46), -90 + 90 * face, SHADOW)
    if roof:
        along = 0 if l >= d else 90
        a, b = (l, d) if along == 0 else (d, l)
        gable(w("teja", "palacio"), (x, y, z + high), (a, b), b * 0.24, along, roof, stone, 0.9)
    else:
        for sx, sy, a, b in ((0, -1, l, 1.0), (0, 1, l, 1.0), (-1, 0, 1.0, d), (1, 0, 1.0, d)):
            s.box((x + sx * (l / 2 - 0.5), y + sy * (d / 2 - 0.5), z + high), (a, b, 1.5), 0, 1.0, WHITE_ROCK)


def arcade(w, a, b, z, high, count, roof=None):
    """Galería de columnas rojas entre dos puntos, con su dintel."""
    s = w("sillar", "palacio")
    COLUMNS.extend(("fuste-rojo", a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, z, 1.0, high / 10) for k in np.linspace(0, 1, count))
    l, d = abs(b[0] - a[0]) + 2.4, abs(b[1] - a[1]) + 2.4
    s.box(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + high), (l, d, 1.5), 0, 1.0, WHITE_ROCK, bottom=True)


def tower(w, at, side, high, stone, crown=True):
    x, y, z = at
    s, g, p = w("sillar", "palacio"), w("metal", "palacio"), w("plain", "palacio")
    s.box((x, y, z - 0.5), (side + 2, side + 2, 4.5), 0, 0.97, BLACK_ROCK)
    s.box((x, y, z + 4), (side, side, high - 4), 0, 0.9, stone)
    k = side * 0.9
    s.box((x, y, z + high), (k + 2.4, k + 2.4, 1.4), 0, 1.0, WHITE_ROCK, bottom=True)
    for a in (-1, 1):
        for b in (-1, 1):
            g.box((x + a * (k / 2 + 0.3), y + b * (k / 2 + 0.3), z + high + 1.4), (1.6, 1.6, 3.0), 0, 0.3, GILT)
            for c in (0.45, 0.75):
                far = side / 2 * (1 - 0.1 * (high * c - 4) / (high - 4)) + 0.12
                pane(p, (x + a * far, y + b * side * 0.2, z + high * c), (1.5, 3.4), 0 if a > 0 else 180, SHADOW)
                pane(p, (x + a * side * 0.2, y + b * far, z + high * c), (1.5, 3.4), 90 * b, SHADOW)
    if crown:
        g.box((x, y, z + high + 1.4), (k * 0.8, k * 0.8, side * 0.62), 0, 0.12, GILT)
        g.box((x, y, z + high + 1.4 + side * 0.6), (0.9, 0.9, 4.5), 0, 0.1, SHINE)


def palace(w):
    """Cada rey añadía algo: cuerpos de tres piedras alrededor de tres patios, con una torre por esquina y otra mayor en medio."""
    (x, y), (l, d), z = P.PALACE["at"], P.PALACE["size"], P.TOP
    tiles = [TERRACOTTA, tone(TERRACOTTA, 0.86), srgb(196, 128, 92)]
    e = 17.0
    # Anillo de fuera.
    wing(w, (x - 30, y - d / 2 + e / 2, z), (l - 84, e), 15, WHITE_ROCK, tiles[0])
    wing(w, (x, y + d / 2 - e / 2, z), (l - 24, e), 17, RED_ROCK, tiles[1])
    wing(w, (x - l / 2 + e / 2, y, z), (e, d - 24), 16, WHITE_ROCK, tiles[2])
    wing(w, (x + l / 2 - e / 2, y + 14, z), (e, d - 58), 14, WHITE_ROCK, tiles[0])
    # Cuerpos de dentro, que parten los patios.
    wing(w, (x - 22, y + 8, z), (15, d - 52), 19, WHITE_ROCK, None, floors=3)
    wing(w, (x + 20, y + 6, z), (66, 15), 21, RED_ROCK, tiles[1], floors=3)
    wing(w, (x + 24, y + 34, z), (24, 40), 12, BLACK_ROCK, None)
    # Terrazas con jardín.
    for (tx, ty), (a, b), h in (((x - 52, y - 24), (34, 30), 6.5), ((x - 52, y + 28), (34, 38), 9.5), ((x + 44, y - 26), (38, 32), 5.0)):
        w("sillar", "palacio").box((tx, ty, z - 0.3), (a, b, h), 0, 0.97, WHITE_ROCK)
        w("hoja", "palacio").box((tx, ty, z + h - 0.3), (a - 1.2, b - 1.2, 0.8), 0, 1.0, tuple(np.clip(np.array(srgb(98, 112, 56)) / means("hoja"), 0, 1)))
    # Entrada al este, hacia el santuario: pórtico alto entre dos torres.
    ex = x + l / 2
    arcade(w, (ex + 6, y - 46), (ex + 6, y - 20), z, 13, 5)
    w("sillar", "palacio").box((ex + 1.0, y - 33, z + 14.5), (13, 30, 3.4), 0, 1.0, RED_ROCK, bottom=True)
    gable(w("teja", "palacio"), (ex + 1.0, y - 33, z + 17.9), (30, 13), 3.6, 90, tiles[0], WHITE_ROCK)
    for k in range(4):
        w("sillar", "palacio").box((ex + 9.6 - 1.6 * k, y - 33, z), (3.2, 34, 0.45 * (k + 1)), 0, 1.0, WHITE_ROCK)
    # Galerías de los patios.
    arcade(w, (x - 70, y - 46), (x + 6, y - 46), z, 9, 14)
    arcade(w, (x - 4, y - 8), (x + 56, y - 8), z, 9, 11)
    arcade(w, (x - 66, y + 47), (x + 60, y + 47), z, 10, 20)
    for sx, sy, h, c in ((-1, -1, 30, WHITE_ROCK), (-1, 1, 34, RED_ROCK), (1, 1, 32, WHITE_ROCK), (1, -1, 27, RED_ROCK)):
        tower(w, (x + sx * (l / 2 - 9), y + sy * (d / 2 - 9), z), 19, h, c)
    tower(w, (x - 22, y - 34, z), 24, 46, WHITE_ROCK)


# --- Fuentes, baños y silueta del Partenón -------------------------------------------------------------------------
def springs(w):
    s, g = w("sillar", "fuentes"), w("metal", "fuentes")
    z = P.TOP
    for (x, y), color in ((P.SPRINGS["cold"], BLACK_ROCK), (P.SPRINGS["hot"], RED_ROCK)):
        s.lathe([(16.5, 0), (16.5, 0.5), (14.6, 0.5), (14.6, 1.3), (12.6, 1.3), (12.6, 0.1)], (x, y, z), 22, color)
        s.lathe([(3.4, 0), (3.0, 2.2), (5.4, 3.0), (5.2, 3.3), (1.2, 3.0), (1.0, 6.0), (2.8, 6.8), (2.6, 7.1), (0.5, 6.9)], (x, y, z), 11, WHITE_ROCK)
        g.box((x, y, z + 6.8), (1.0, 1.0, 3.2), 0, 0.2, GILT)
        for r, up, n in ((12.7, 0.95, 22), (4.9, 3.12, 11), (2.5, 6.93, 11)):  # el agua del pilón y de las dos tazas
            ring = [(x + r * cos(2 * pi * i / n), y + r * sin(2 * pi * i / n), z + up) for i in range(n)]
            for i in range(n):
                k = 0.96 + 0.09 * ((7 * i) % 5) / 4
                w("plain", "fuentes", "-agua").add([(x, y, z + up), ring[i], ring[(i + 1) % n]], [(0, 1, 2)], (0.085 * k, 0.30 * k, 0.33 * k, 0.88))
    # Cuatro casas de baños: para los reyes, la gente, las mujeres y los caballos.
    for k, (x, y, a, b, h) in enumerate(((176, 62, 34, 19, 9), (221, 62, 30, 19, 8), (174, -14, 32, 18, 8), (222, -14, 36, 18, 7))):
        stone = (WHITE_ROCK, WHITE_ROCK, RED_ROCK, BLACK_ROCK)[k]
        s.box((x, y, z - 0.4), (a + 2, b + 2, 1.4), 0, 1.0, WHITE_ROCK)
        s.box((x, y, z + 1.0), (a, b, h), 0, 1.0, stone)
        s.box((x, y, z + 1.0 + h), (a + 1.2, b + 1.2, 0.9), 0, 1.0, WHITE_ROCK, bottom=True)
        for j in (-1, 0, 1):  # bóvedas de media esfera
            n, r = 12, min(a / 6.6, b / 2.4)
            q = np.linspace(0, pi / 2, 5)
            w("cal", "fuentes").lathe([(max(0.02, r * cos(i)), r * 0.8 * sin(i)) for i in q], (x + j * a / 3.1, y, z + 1.9 + h), n, (1.0, 0.97, 0.9) if k < 2 else tone(TERRACOTTA, 1.1))
        face = -1 if y > 20 else 1
        for j in range(5):
            pane(w("plain", "fuentes"), (x - a / 2 + a * (j + 0.5) / 5, y + face * (b / 2 + 0.12), z + 1.0), (2.4, 4.8), 90 * face, SHADOW)
        for j in range(6):
            COLUMNS.append(("fuste-rojo", x - a / 2 + 1.2 + (a - 2.4) * j / 5, y + face * (b / 2 + 3.6), z, 0.63, (h - 1.6) / 10))
        s.box((x, y + face * (b / 2 + 2.6), z + h - 1.6), (a, 4.4, 0.9), 0, 1.0, WHITE_ROCK, bottom=True)


def parthenon(w):
    """Silueta de luz con las medidas del Partenón, para comparar tamaños."""
    q = P.PARTHENON
    (x, y), z = q["at"], P.TOP + 0.3
    l, d, top = q["long"] / 2, q["wide"] / 2, q["top"]
    eave = 15.3  # con las gradas: columnas de 10,4 y, encima, 3,3 de dintel, friso y cornisa
    glow = (*srgb(150, 226, 255), 0.0)
    p = w("plain", "partenon")
    bar = lambda a, b, r=0.16: p.tube([a, b], r, 4, glow, caps=False)  # noqa: E731
    at = lambda s, t, h: (x + s * d, y + t * l, z + h)  # noqa: E731
    for h in (0, 1.6, eave):
        for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            bar(at(*a, h), at(*b, h), 0.22)
    for t in (-1, 1):
        bar(at(-1, t, eave), at(0, t, top), 0.22)
        bar(at(1, t, eave), at(0, t, top), 0.22)
        for k in range(8):
            bar(at(-1 + 2 * k / 7, t, 1.6), at(-1 + 2 * k / 7, t, eave))
    bar(at(0, -1, top), at(0, 1, top), 0.22)
    for s in (-1, 1):
        for k in range(1, 8):  # los cabios, para que el tejado se vea como tejado
            bar(at(s, -1 + k / 4, eave), at(0, -1 + k / 4, top))
        for k in range(1, 16):
            bar(at(s, -1 + 2 * k / 16, 1.6), at(s, -1 + 2 * k / 16, eave))


def guard_houses(w):
    """Casas de los guardias de más confianza, junto a los reyes."""
    z = P.TOP
    for k, b in enumerate((152, 163.5, 175, 186.5, 198, 209.5)):
        for r in (252, 279):
            out = frame(P.polar(b, r), b)
            turn = -b
            c = w("cal", "guardia", "-isla")
            c.box(out(0, 0, z - 0.3), (38 if r > 260 else 34, 12, 7.3), turn, 1.0, [(1, 0.97, 0.92), (0.96, 0.82, 0.62), (1, 0.97, 0.92)][k % 3])
            gable(w("teja", "guardia", "-isla"), out(0, 0, z + 7.0), (38 if r > 260 else 34, 12), 3.0, turn, tone(TERRACOTTA, 0.9 + 0.05 * (k % 4)), WHITE_ROCK, 0.7)
            for j in range(7):
                q = -15 + 5 * j
                for side in (-1, 1):
                    pane(w("plain", "guardia", "-isla"), out(side * 6.14, q, z), (1.9, 3.6), 90 - b + (0 if side > 0 else 180), SHADOW)


GREENS = (  # lo que no se enlosa en la explanada: rumbos y radios. Son los del suelo pintado en `solares.py`
    (P.GROVE[0], P.GROVE[1], 140, 290), (292, 330, 222, 292), (108, 132, 236, 285), (148, 212, 236, 291),
)


def plaza(w):
    """Enlosado de la explanada, con sus franjas de piedra negra y roja en círculos y en rayos.

    Es una obra y no pintura del suelo para que las sombras del templo y de las estatuas salgan nítidas.
    """
    f, z = w("losa", "colina", "-plaza"), P.TOP + 0.10
    rng = np.random.default_rng(12)
    radii = [48.0, 84.0, 122.0, 124.0, 140.0, 178.0, 180.0, 222.0, 235.0, 237.0, 266.0, 293.0, 296.5]
    bands = {2: tone(BLACK_ROCK, 1.35), 5: tone(RED_ROCK, 1.05), 8: tone(BLACK_ROCK, 1.35), 11: tone(RED_ROCK, 1.05)}
    marks = sorted({*(15.0 * k + d for k in range(24) for d in (-0.32, 0.32, 5.0, 10.0)), *(a for g in GREENS for a in g[:2])})
    at = lambda b, r: (*P.polar(b, r), z)  # noqa: E731
    boxes = [(-73, 73, 62, 300), (-288, -124, -60, 68)]  # el templo y el palacio
    for a, b in zip(marks, [*marks[1:], marks[0] + 360]):
        middle = (a + b) / 2 % 360
        ray = b - a < 1.0
        shade = rng.uniform(0.90, 1.03)
        for k, (r0, r1) in enumerate(zip(radii, radii[1:])):
            r = (r0 + r1) / 2
            if any(g0 <= middle <= g1 and s0 - 1 <= r <= s1 + 1 for g0, g1, s0, s1 in GREENS):
                continue
            q = [at(b, r0), at(a, r0), at(a, r1), at(b, r1)]
            if any(all(x0 < p[0] < x1 and y0 < p[1] < y1 for p in q) for x0, x1, y0, y1 in boxes):
                continue
            color = bands.get(k) or ((tone(RED_ROCK, 1.0) if round(middle / 15) % 2 else tone(BLACK_ROCK, 1.35)) if ray and r0 >= 84 else None) or tone((0.97, 0.94, 0.89), shade * (1 + 0.035 * ((k * 5) % 3 - 1)))
            f.add(q, [(3, 2, 1, 0)], color, [[p[:2] for p in q[::-1]]])
    w.density["colina", "-plaza"] = 1.5


def pavement(w):
    """Losas de verdad por donde se camina: de la escalinata al santuario y alrededor, y delante del templo."""
    f, z = w("losa", "colina", "-camino"), P.TOP + 0.22
    half = P.BRIDGE_WIDE / 2
    lanes = [-half, -half + 1.6, -half + 2.6, -1.6, 1.6, half - 2.6, half - 1.6, half]
    tones = [(0.95, 0.92, 0.87), tone(RED_ROCK, 1.1), (1.0, 0.98, 0.94), (0.74, 0.70, 0.67), (1.0, 0.98, 0.94), tone(RED_ROCK, 1.1), (0.95, 0.92, 0.87)]
    out = frame((0.0, 0.0), P.ROAD)
    s = np.linspace(43, 300, 14)
    # La avenida acaba en arco, tres centímetros por debajo del anillo: a la misma altura parpadearían.
    starts = [np.r_[sqrt(46.5**2 - y * y), s[1:]] for y in lanes]
    level = np.r_[z - 0.03, np.full(13, z)]
    mesh(f, [out(a, y, level) for a, y in zip(starts, lanes)], [np.c_[a, np.full(14, y)] for a, y in zip(starts, lanes)], tones, UP, 7)
    sweep(f, arc(43, 0, 360, 9), 39.0, [(-9, z), (-7, z), (7, z), (9, z)], [30, 32, 46, 48], 1, [tone(BLACK_ROCK, 1.2), (1.0, 0.98, 0.94), tone(RED_ROCK, 1.1)], ["up"] * 3, group=8, wide=1.0)
    x0, x1, y0, y1 = -46.0, 46.0, 33.0, 84.0
    x, y = np.linspace(x0, x1, 6), np.linspace(y0, y1, 4)
    mesh(f, [np.c_[x, np.full(6, b), np.full(6, z + 0.05)] for b in y], [np.c_[x, np.full(6, b)] for b in y], (1.0, 0.98, 0.94), UP, 99)


def build(w):
    terraces(w)
    stairs(w)
    plaza(w)
    pavement(w)
    floor = temple(w)
    poseidon(w, floor)
    shrine(w)
    law_column(w)
    palace(w)
    springs(w)
    parthenon(w)
    guard_houses(w)
    w.density.update({"templo": 2.2, "santuario": 2.0, "columna": 2.0, "palacio": 1.7, "fuentes": 1.7, "colina": 1.2, "guardia": 1.4})
    return floor


