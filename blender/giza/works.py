"""Obras de piedra y adobe de «Lo medido»: pirámide, rampas, puerto, templos, tumbas y ciudad."""

from math import cos, degrees, radians, sin

import numpy as np

import plan as P
from shapes import Part, offset, resample, srgb, to_object

GRANITE = srgb(172, 140, 126)
BASALT = np.array(srgb(113, 111, 113)) / (0.78, 0.70, 0.60)  # sin el tono de la piedra con la que se multiplica
LIMEWASH = (1.28, 1.26, 1.2)


def shade(rng, low=0.88, high=1.08, base=(1.0, 0.98, 0.95)):
    return tuple(np.array(base) * rng.uniform(low, high))


def turned(k, points):
    """Gira puntos en cuartos de vuelta: las cuatro caras de una pirámide salen de una sola."""
    c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][k]
    p = np.asarray(points, float)
    return np.stack([p[..., 0] * c - p[..., 1] * s, p[..., 0] * s + p[..., 1] * c, p[..., 2]], -1)


def slope_faces(part, z0, z1, base_level, rows, cols, seed, jitter=0.16, half=P.half_at, tint=(1, 1, 1), at=(0, 0)):
    """Las cuatro caras lisas de una pirámide, con una ondulación mínima para que no parezcan de plástico."""
    rng = np.random.default_rng(seed)
    k = 1 / sin(radians(P.SLOPE))
    for side in range(4):
        g = np.zeros((rows + 1, cols + 1, 3))
        uv = np.zeros((rows + 1, cols + 1, 2))
        for r in range(rows + 1):
            z = z0 + (z1 - z0) * r / rows
            h = half(z)
            x = np.linspace(-h, h, cols + 1)
            push = rng.normal(0, jitter, cols + 1)
            push[[0, -1]] = 0
            g[r] = np.c_[x, -(h + push), np.full(cols + 1, base_level + z)]
            uv[r] = np.c_[x + 41 * side, np.full(cols + 1, z * k)]
        g = turned(side, g) + np.array([at[0], at[1], 0])
        f, t, c = [], [], []
        for r in range(rows):
            for j in range(cols):
                q = [(r, j), (r, j + 1), (r + 1, j + 1), (r + 1, j)]
                f.append([a * (cols + 1) + b for a, b in q])
                t.append([uv[a, b] for a, b in q])
                c.append(tuple(np.array(tint) * rng.uniform(0.965, 1.03)))
        part.add(g.reshape(-1, 3), f, c, t)


def great_pyramid():
    rng = np.random.default_rng(2)
    base = P.PLATEAU
    casing, core, floor, granite = Part(), Part(), Part(), Part()
    done = 55.0
    slope_faces(casing, 0.0, done, base, 26, 32, 3, 0.05)
    to_object(casing, "piramide-revestimiento", "casing", "piramide")

    # Las últimas hiladas están sin forrar: se ve el núcleo, retranqueado y escalonado.
    z, step = done, 1.05
    while z < P.BUILT - 0.01:
        h = P.half_at(z) - 2.3
        top = min(z + step, P.BUILT)
        ring = [(-h, -h), (h, -h), (h, h), (-h, h)]
        lower = P.half_at(done)
        if z == done:
            # Solo el borde que asoma: una tapa entera cortaría el foso de la cámara.
            q = h - 1.0
            for ax, ay, bx, by in ((-lower, -lower, lower, -q), (-lower, q, lower, lower), (-lower, -q, -q, q), (q, -q, lower, q)):
                core.add([(ax, ay, base + z), (bx, ay, base + z), (bx, by, base + z), (ax, by, base + z)], [(0, 1, 2, 3)], shade(rng))
        core.prism(ring, base + z, base + top, shade(rng), top=top >= P.BUILT - 0.01)
        z = top
    # Superficie de trabajo: paños de bloques a distinta altura alrededor del foso de la cámara.
    h, n = P.half_at(P.BUILT) - 3.4, 24
    pit = lambda x, y: -15 < x < 19 and -26 < y < 5  # noqa: E731
    size = 2 * h / n
    lift = rng.choice([0, 0, 0.9, 0.9, 1.8], (n, n))
    for i in range(n):
        for j in range(n):
            x, y = -h + size * (i + 0.5), -h + size * (j + 0.5)
            if pit(x, y) or (y > 30 and abs(x - 12) < 26):
                continue
            up = lift[i, j] * (0.4 + 0.6 * (y < 20))
            if up > 0.2:
                core.box((x, y, base + P.BUILT), (size * 1.0, size * 1.0, up), 0, 1.0, shade(rng, 0.84, 1.12))
    # Foso con la cámara de granito: muros y losas de descarga, por capas.
    cx, cy, bottom = 2.6, -11.0, 53.0
    x0, x1, y0, y1 = cx - 15, cx + 15, cy - 13, cy + 14
    lip = base + P.BUILT + 0.05
    inner = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for k in range(4):
        a, b = inner[k], inner[(k + 1) % 4]
        core.add([(*a, base + bottom), (*b, base + bottom), (*b, lip), (*a, lip)], [(3, 2, 1, 0)], shade(rng, 0.8, 0.95))
    core.add([(*q, base + bottom + 0.02) for q in inner], [(0, 1, 2, 3)], shade(rng, 0.8, 0.9))
    stone = lambda: tuple(np.array(GRANITE) * rng.uniform(0.82, 1.2))  # noqa: E731
    for wall_y in (-1, 1):
        for k in range(5):
            for lay in range(4):
                granite.box((cx - 6 + 3.0 * k, cy + wall_y * 4.1, base + bottom + 2.05 * lay), (2.94, 2.3, 2.0), 0, 0.985, stone())
    for wall_x in (-1, 1):
        for lay in range(4):
            granite.box((cx + wall_x * 6.6, cy, base + bottom + 2.05 * lay), (2.2, 5.9, 2.0), 0, 0.985, stone())
    for k in range(9):
        if k in (6, 7, 8):
            continue
        granite.box((cx - 5.9 + 1.42 * k, cy, base + bottom + 8.25), (1.34, 9.6, rng.uniform(1.5, 1.95)), 0, 0.985, stone())
    granite.box((cx + 9.5, cy + 16.6, base + P.BUILT + 0.5), (1.4, 8.2, 1.8), 78, 0.985, stone())
    granite.box((cx - 12.0, cy + 17.4, base + P.BUILT + 0.5), (1.4, 8.0, 1.7), 95, 0.985, stone())
    to_object(granite, "camara", "plain", "camara")

    # El foso se recorta en la cubierta: la tapa del último anillo se cambia por cuatro franjas.
    h = P.half_at(P.BUILT - 1e-6) - 2.3 + 0.35
    t = base + P.BUILT + 0.03
    for ax, ay, bx, by in ((-h, -h, h, y0), (-h, y1, h, h), (-h, y0, x0, y1), (x1, y0, h, y1)):
        core.add([(ax, ay, t), (bx, ay, t), (bx, by, t), (ax, by, t)], [(0, 1, 2, 3)], shade(rng, 0.95, 1.05))
    drop_cap(core, base + P.BUILT)
    to_object(core, "piramide-nucleo", "masonry", "piramide")

    # Solado blanco alrededor de la base. Al norte queda oculto por la rampa y sin terminar.
    a, b = P.HALF_BASE - 1, P.HALF_BASE + 10.2
    for x0, y0, x1, y1 in ((-b, -b, b, -a), (a, -a, b, b * 0.4), (-b, -a, -a, -20)):
        floor.box(((x0 + x1) / 2, (y0 + y1) / 2, base - 1.2), (x1 - x0, y1 - y0, 1.55), 0, 1.0, shade(rng, 0.94, 1.0))
    to_object(floor, "solado", "casing", "piramide")


def drop_cap(part, level):
    """Quita la tapa entera del último anillo, que taparía el foso."""
    v = np.vstack(part.v)
    for i, f in enumerate(part.f):
        z = v[f][:, 2]
        if len(f) == 4 and np.all(np.abs(z - level) < 1e-3) and np.ptp(v[f][:, 0]) > 100:
            del part.f[i], part.c[i], part.t[i]
            return


def ramp_path():
    """Línea central de la rampa, con su altura sobre el mar y el fondo de sus muros."""
    base = P.PLATEAU
    w = P.RAMP_WIDTH / 2
    pts, foot = [], []
    x0, y0 = P.RAMP_START
    h1 = P.half_at(P.RAMP_CORNER)
    end = (-(h1 + w), -h1)
    start_level = P.HAUL_ROAD[-1][2]
    for t in np.linspace(0, 1, 30):
        pts.append((x0 + (end[0] - x0) * t, y0 + (end[1] - y0) * t, start_level + (base + P.RAMP_CORNER - start_level) * t))
        foot.append(None)
    h2 = P.half_at(P.RAMP_NEXT)
    for t in np.linspace(0, 1, 15)[1:]:
        z = P.RAMP_CORNER + (P.RAMP_NEXT - P.RAMP_CORNER) * t
        pts.append((-(P.half_at(z) + w), -h1 + (h2 + w + h1) * t, base + z))
        foot.append(base + z - 25)
    for t in np.linspace(0, 1, 11)[1:]:
        z = P.RAMP_NEXT + (P.BUILT - P.RAMP_NEXT) * t
        pts.append((-(h2 + w) + (h2 + w + 24) * t, P.half_at(z) + w, base + z))
        foot.append(base + z - 25)
    return np.array(pts), foot


def ramps(relief):
    pts, foot = ramp_path()
    ground = np.array([float(relief.height(x, y)) for x, y, _ in pts])
    if (ground > pts[:, 2] + 0.5).any():
        raise ValueError("La rampa se hunde en el terreno: revisa RAMP_START y HAUL_ROAD en plan.py")
    low = np.array([g - 1.5 if f is None else f for g, f in zip(ground, foot)])
    low = np.minimum(low, pts[:, 2] - 0.6)
    walls, top = Part(), Part()
    batter = np.where([f is None for f in foot], 0.27, 0.16)
    n = len(pts)
    # Cada tramo por separado, porque el talud cambia al apoyarse en la pirámide.
    for i in range(n - 1):
        walls.wall(pts[i:i + 2], P.RAMP_WIDTH, pts[i:i + 2, 2], low[i:i + 2], float(batter[i]), (0.93, 0.87, 0.78), caps=i in (0, n - 2))
    top.sheet(np.stack([offset(pts, P.RAMP_WIDTH / 2 - 0.3) + [0, 0, 0.06], offset(pts, -P.RAMP_WIDTH / 2 + 0.3) + [0, 0, 0.06]]), (1.02, 1.0, 0.96), flip=True)
    for d in (P.RAMP_WIDTH / 2 - 0.4, -P.RAMP_WIDTH / 2 + 0.4):
        line = offset(pts, d)
        walls.wall(line, 0.9, line[:, 2] + 0.75, line[:, 2] - 0.4, 0.05, (0.97, 0.9, 0.8))
    to_object(walls, "rampa-muros", "masonry", "rampas")
    to_object(top, "rampa-piso", "earth", "rampas")


def harbour(relief):
    found, rest, quay = Part(), Part(), Part()
    rng = np.random.default_rng(8)
    level = P.DIKE_TOP

    def stretch(part, a, b, dark):
        path = resample([a, b], 9.0)
        part.wall(path, 2.3, level + 3.4 + rng.normal(0, 0.05, len(path)), level - 1.0, 0.12, (1.02, 0.99, 0.94))
        if dark:
            part.wall(path, 3.3, level + 0.75, level - 1.0, 0.05, tuple(np.array(BASALT) * 1.5))

    spots = [(np.array(w["at"]), w["length"], np.array(w["along"], float) / np.linalg.norm(w["along"])) for w in P.FOUND_WALLS]
    for at, size, d in spots:
        stretch(found, at - d * size / 2, at + d * size / 2, True)
    for line in P.DIKES:
        a, b = (np.array(p, float) for p in line)
        d = (b - a) / np.linalg.norm(b - a)
        cuts = [0.0, float(np.linalg.norm(b - a))]
        for at, size, _ in spots:
            t = (at - a) @ d
            if np.linalg.norm(at - a - d * t) < 12 and 0 < t < cuts[-1]:
                cuts[1:1] = [t - size / 2 - 0.6, t + size / 2 + 0.6]
        for s, e in zip(cuts[::2], cuts[1::2]):
            stretch(rest, a + d * s, a + d * e, False)
    to_object(found, "darsena-hallada", "masonry", "darsena")
    # Muelle de la orilla oeste de la dársena.
    bank = resample([(884, 318), (899, 236), (921, 128), (944, 2)], 20)
    rest.wall(bank, 9.0, 14.8, 9.0, 0.16, (0.98, 0.94, 0.86))
    to_object(rest, "darsena-resto", "masonry", "recinto")
    # Muelle de piedra en la cabecera del canal.
    line = resample(P.QUAY, 24)
    quay.wall(line, 5.4, 14.75, 7.0, 0.14, (0.98, 0.94, 0.86))
    for y in (-505, -548, -680):  # espigones
        quay.box((478, y, 8.0), (44, 9, 6.6), 0, (0.98, 0.9), (0.96, 0.92, 0.84))
    to_object(quay, "muelle", "masonry", "canal")


def temples(relief):
    rng = np.random.default_rng(12)
    stone, dark, bank, pillars = Part(), Part(), Part(), Part()
    v = P.VALLEY_TEMPLE
    (x, y), (w, d), z = v["at"], v["size"], v["level"]
    turn = 14.0
    c, s = cos(radians(turn)), sin(radians(turn))
    put = lambda a, b: (x + a * c - b * s, y + a * s + b * c)  # noqa: E731
    dark.box((x, y, z - 1.6), (w + 10, d + 10, 1.9), turn, 0.985, BASALT)
    # Muros en anillo alrededor de un patio con pilares.
    t = 11.0
    for a, b, sx, sy in ((0, -(d - t) / 2, w, t), (0, (d - t) / 2, w, t), (-(w - t) / 2, 0, t, d - 2 * t), ((w - t) / 2, 0, t, d - 2 * t)):
        stone.box((*put(a, b), z + 0.3), (sx, sy, 8.4), turn, (0.985 if sx > 20 else 0.93, 0.93 if sx > 20 else 1.0), shade(rng, 0.98, 1.04))
        stone.box((*put(a, b), z + 8.7), (sx * 0.93, sy * 0.86, 0.6), turn, 1.0, shade(rng, 0.9, 0.96))
    for i in range(6):
        for j in range(4):
            if 0 < i < 5 and 0 < j < 3:
                continue
            pillars.box((*put(-14 + 5.6 * i, -9 + 6 * j), z + 0.3), (1.5, 1.5, 6.2), turn, 1.0, tuple(np.array(GRANITE) * rng.uniform(0.9, 1.15)))
    for b in (-9, 9):  # rampas de embarque
        dark.box((*put(w / 2 + 11, b), z - 1.9), (18, 6, 1.7), turn, (1.0, 0.9), tuple(np.array(BASALT) * 1.3))
    # Calzada: terraplén alto con un pasillo techado.
    path = resample([(*q, 0) for q in P.CAUSEWAY], 14)
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path[:, :2], axis=0), axis=1))]
    top = np.interp(run / run[-1], [0, 0.86, 1], [59.6, 21.5, 15.6])
    low = np.array([float(relief.height(*q[:2])) for q in path]) - 1.5
    top = np.maximum(top, low + 2.2)
    bank.wall(path, 9.0, top, low, 0.17, (0.98, 0.94, 0.87))
    line = np.c_[path[:, :2], top]
    for off in (2.5, -2.5):
        q = offset(line, off)
        stone.wall(q, 1.5, q[:, 2] + 3.0, q[:, 2] - 0.3, 0.06, (1.0, 0.98, 0.94))
    k = int(len(line) * 0.62)
    stone.wall(line[:k], 6.6, line[:k, 2] + 3.55, line[:k, 2] + 2.95, 0.0, (0.97, 0.95, 0.9))
    # Templo alto, todavía en obras: suelo de basalto, pilares y muros a media altura.
    u = P.UPPER_TEMPLE
    (x, y), (w, d) = u["at"], u["size"]
    dark.box((x, y, P.PLATEAU - 0.6), (w, d, 1.0), 0, 1.0, tuple(np.array(BASALT) * 1.15))
    for a, b, sx, sy, h in ((0, -d / 2 + 2, w, 4, 5.5), (0, d / 2 - 2, w, 4, 3.4), (-w / 2 + 2, 0, 4, d - 8, 6.2), (w / 2 - 2, -13, 4, 18, 2.6), (w / 2 - 2, 14, 4, 17, 4.4)):
        stone.box((x + a, y + b, P.PLATEAU + 0.3), (sx, sy, h), 0, (0.98, 0.95), shade(rng, 0.95, 1.05))
    for i in range(5):
        for j in range(7):
            if (i in (0, 4) or j in (0, 6)) and rng.random() < 0.72:
                pillars.box((x - 11 + 5.5 * i, y - 18 + 6 * j, P.PLATEAU + 0.4), (1.4, 1.4, 5.0), 0, 1.0, tuple(np.array(GRANITE) * rng.uniform(0.9, 1.15)))
    to_object(stone, "templo-muros", "casing", "templo")
    to_object(dark, "templo-basalto", "casing", "templo")
    to_object(pillars, "templo-pilares", "plain", "templo")
    to_object(bank, "calzada", "masonry", "templo")


def tombs(relief):
    rng = np.random.default_rng(14)
    part, pale = Part(), Part()
    ground = lambda x, y, r=6: min(float(relief.height(x + a, y + b)) for a in (-r, r) for b in (-r, r))  # noqa: E731
    # Pirámides de las reinas: núcleo escalonado, con el forro empezado abajo.
    for q in P.QUEENS:
        (x, y), size = q["at"], q["base"]
        z0 = float(relief.height(x, y)) - 0.4
        z, half = 0.0, size / 2 - 1.6
        while z < q["built"]:
            h = min(4.9, q["built"] - z)
            part.box((x, y, z0 + z), (2 * half, 2 * half, h), 0, (half - 0.7) / half, shade(rng, 0.9, 1.05))
            z += h
            half -= 3.75
        slope_faces(pale, 0, min(4.2, q["built"] * 0.4), z0, 3, 10, 300 + int(y), 0.08, lambda t, s=size: s / 2 - t / 1.273, (0.99, 0.98, 0.95), (x, y))
        r0, r1 = size / 2 - min(4.2, q["built"] * 0.4) / 1.273, size / 2 - 5
        t = z0 + min(4.2, q["built"] * 0.4)
        for k in range(4):
            g = turned(k, [[(-r0, -r0, t), (r0, -r0, t)], [(-r1, -r1, t), (r1, -r1, t)]]) + np.array([x, y, 0])
            part.sheet(g, shade(rng, 0.95, 1.0))
    # Grandes mastabas del este.
    e = P.EAST_TOMBS
    for i, x in enumerate(e["x"]):
        for j, y in enumerate(e["y"]):
            if i == 3 and j == 1:  # aún sin empezar
                continue
            w, d = e["size"]
            z = ground(x, y, 20) - 0.6
            h = float(relief.height(x, y)) - z + e["height"]
            pale.box((x, y, z), (w, d, h), 0, (0.86, 0.97), shade(rng, 0.92, 1.0))
            pale.box((x + w / 2 + 1.6, y - d * 0.32, z), (6, 9, h * 0.6), 0, 0.96, shade(rng, 0.92, 1.0))
    # Cementerio del oeste: calles de mastabas pequeñas.
    for f in P.WEST_TOMBS:
        for i in range(f["columns"]):
            for j in range(f["rows"]):
                if rng.random() < 0.10:
                    continue
                x, y = f["from"][0] + i * f["step"][0], f["from"][1] + j * f["step"][1]
                w, d = np.array(f["size"]) * rng.uniform(0.88, 1.08, 2)
                z = ground(x, y) - 0.5
                h = float(relief.height(x, y)) - z + f["height"] * rng.choice([1, 1, 1, 0.55]) * rng.uniform(0.9, 1.08)
                where = pale if rng.random() < 0.4 else part
                where.box((x, y, z), (w, d, h), 0, (0.86, 0.95), shade(rng, 0.88, 1.04))
                for k in (-0.2, 0.22):  # bocas de los pozos
                    part.box((x, y + k * d, z + h - 0.02), (1.7, 1.7, 0.35), 0, 1.0, (0.16, 0.13, 0.10))
                if rng.random() < 0.5:
                    part.box((x + w / 2 + 0.9, y - d * 0.3, z), (2.6, 4.6, h * 0.62), 0, 0.96, shade(rng, 0.88, 1.0))
    to_object(part, "tumbas", "masonry", "tumbas")
    to_object(pale, "tumbas-forradas", "casing", "tumbas")


def house(part, rng, x, y, z, w, d, h, turn, white=0.15):
    """Casa de adobe con pretil, a veces con patio y un cuarto en la azotea."""
    tone = shade(rng, 0.9, 1.12)
    if rng.random() < white:
        tone = tuple(np.array(LIMEWASH) * rng.uniform(0.95, 1.05))
    c, s = cos(radians(turn)), sin(radians(turn))
    put = lambda a, b: (x + a * c - b * s, y + a * s + b * c)  # noqa: E731
    part.box((x, y, z - 0.8), (w, d, h + 0.8), turn, 0.985, tone, top=False)
    lip = 0.45
    q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    outer = [(*put(a * w / 2 * 0.985, b * d / 2 * 0.985), z + h) for a, b in q]
    rim = [(*put(a * (w / 2 - lip), b * (d / 2 - lip)), z + h) for a, b in q]
    deep = [(px, py, z + h - 0.75) for px, py, _ in rim]
    part.add(outer + rim, [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)], tone)
    part.add(rim + deep, [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)], tuple(np.array(tone) * 0.9))
    part.add(deep, [(0, 1, 2, 3)], tuple(np.array(tone) * rng.uniform(0.86, 1.0)))
    if rng.random() < 0.35 and min(w, d) > 6:
        part.box((*put(w * 0.22, d * 0.2), z + h - 0.75), (w * 0.4, d * 0.42, 2.7), turn, 0.98, tone)
    # Puerta en sombra.
    side = rng.choice([-1, 1])
    a = put(rng.uniform(-0.25, 0.25) * w, side * (d / 2 + 0.03))
    part.box((*a, z - 0.1), (1.0, 0.12, 1.95), turn, 1.0, (0.17, 0.13, 0.10))


def yard(part, rng, x, y, z, w, d, h, turn, tone):
    """Cerca de adobe con una entrada."""
    c, s = cos(radians(turn)), sin(radians(turn))
    put = lambda a, b: (x + a * c - b * s, y + a * s + b * c)  # noqa: E731
    for a, b, sx, sy in ((0, d / 2, w, 0.7), (-w / 2, 0, 0.7, d), (w / 2, 0, 0.7, d), (-w * 0.28, -d / 2, w * 0.44, 0.7), (w * 0.3, -d / 2, w * 0.4, 0.7)):
        part.box((*put(a, b), z - 0.6), (sx, sy, h + 0.6), turn, 1.0, tone)


def town(relief):
    """Ciudad de los obreros: naves largas, casas, silos y hornos de pan. Más el poblado del norte."""
    rng = np.random.default_rng(16)
    part, roofs = Part(), Part()
    z = P.TOWN["level"]
    turn = 5.5
    reed = lambda: tuple(np.array(srgb(176, 148, 98)) * rng.uniform(0.8, 1.15))  # noqa: E731
    # Naves paralelas donde dormían las cuadrillas.
    for bx, by, count in ((582, -842, 9), (648, -836, 9), (586, -896, 8)):
        yard(part, rng, bx + 2, by, z, count * 5.6 + 3, 39, 2.9, turn, shade(rng, 0.95, 1.05))
        for k in range(count):
            a = (k - (count - 1) / 2) * 5.6
            c, s = cos(radians(turn)), sin(radians(turn))
            x, y = bx + a * c, by + a * s
            part.box((x, y, z - 0.6), (4.7, 34, 3.3), turn, 0.99, shade(rng, 0.9, 1.1))
            for m in range(3):
                t = -11 + 11 * m
                roofs.box((x - t * s, y + t * c, z + 2.7), (4.9, 10.4, 0.22), turn, 1.0, reed())
    # Casas sueltas, más apretadas cerca de las naves.
    taken = [(582, -842, 34), (648, -836, 34), (586, -896, 32), (662, -966, 25), (724, -905, 20)]
    placed = 0
    for _ in range(5000):
        if placed >= 118:
            break
        x, y = rng.uniform(552, 806), rng.uniform(-1002, -806)
        if relief.sample(relief.shore, x, y) < 12 or relief.sample(relief.rock, x, y) > 0.55:
            continue
        r = rng.uniform(4.2, 6.6)
        if any((x - a) ** 2 + (y - b) ** 2 < (r + c) ** 2 for a, b, c in taken):
            continue
        taken.append((x, y, r))
        placed += 1
        g = float(relief.height(x, y))
        w, d = r * rng.uniform(1.45, 1.85), r * rng.uniform(1.3, 1.6)
        house(part, rng, x, y, g, w, d, rng.uniform(2.8, 4.6), turn + rng.choice([0, 90]) + rng.normal(0, 3), 0.22)
    # Edificio administrativo con silos redondos.
    yard(part, rng, 662, -966, z, 44, 34, 3.2, turn, shade(rng, 1.0, 1.1))
    for k in range(7):
        a = k / 7 * 6.283
        part.lathe([(2.5, -0.4), (2.5, 2.2), (2.0, 3.6), (1.1, 4.5), (0.05, 4.9)], (662 + 10.5 * cos(a), -966 + 9 * sin(a), z), 10, shade(rng, 0.95, 1.12))
    # Panaderías: cuartos pequeños en fila, abiertos por arriba, con la ceniza a la vista.
    ovens = []
    for k in range(8):
        x, y = 716 + 7.0 * (k % 4), -911 + 9.5 * (k // 4)
        yard(part, rng, x, y, z, 5.6, 6.6, 2.4, turn, shade(rng, 0.8, 0.95))
        part.box((x, y, z - 0.02), (4.9, 5.9, 0.10), turn, 1.0, (0.30, 0.26, 0.23))
        part.lathe([(0.9, 0), (0.95, 0.5), (0.6, 1.0), (0.35, 1.15)], (x + 0.9, y + 1.4, z), 8, (0.42, 0.33, 0.27))
        ovens.append((x + 0.9, y + 1.4, z + 1.2))
    # Poblado y edificio grande junto a la dársena.
    b = P.BIG_BUILDING
    (x, y), (w, d) = b["at"], b["size"]
    yard(part, rng, x, y, b["level"], w, d, 5.2, b["angle"], tuple(np.array(LIMEWASH) * 0.98))
    c, s = cos(radians(b["angle"])), sin(radians(b["angle"]))
    for a, e, sx, sy, h in ((-16, 26, 22, 44, 4.6), (15, 30, 24, 34, 5.4), (-15, -30, 24, 32, 4.4), (16, -20, 20, 40, 4.9)):
        house(part, rng, x + a * c - e * s, y + a * s + e * c, b["level"], sx, sy, h, b["angle"], 0.6)
    hx, hy = P.HAMLET["at"]
    spots = []
    for _ in range(400):
        x, y = hx + rng.normal(0, 30), hy + rng.normal(0, 30)
        if len(spots) >= 15:
            break
        if any(np.hypot(x - a, y - b) < 13 for a, b in spots) or np.hypot(x - 908, y + 172) < 74:
            continue
        spots.append((x, y))
        house(part, rng, x, y, float(relief.height(x, y)), rng.uniform(6, 10), rng.uniform(5.5, 8.5), rng.uniform(2.7, 3.9), 14 + rng.choice([0, 90]) + rng.normal(0, 5))
    # Aldeas en los montículos que la crecida deja como islas.
    for (ix, iy), count in (((1462, -40), 16), ((1470, -640), 13), ((1190, -960), 8)):
        spots = []
        for _ in range(600):
            x, y = ix + rng.normal(0, 27), iy + rng.normal(0, 22)
            if len(spots) >= count:
                break
            if any(np.hypot(x - a, y - b) < 11.5 for a, b in spots) or relief.sample(relief.shore, x, y) < 14:
                continue
            if np.hypot(x - P.CENTER[0], y - P.CENTER[1]) > P.RADIUS - 14:
                continue
            spots.append((x, y))
            house(part, rng, x, y, float(relief.height(x, y)), rng.uniform(5.5, 9), rng.uniform(5, 8), rng.uniform(2.6, 3.6), rng.uniform(0, 90))
    to_object(part, "ciudad", "adobe", "ciudad")
    to_object(roofs, "ciudad-techos", "plain", "ciudad")
    return ovens


def copper(relief):
    """Taller de cobre: cobertizos, hornillos en media luna y carbón."""
    rng = np.random.default_rng(18)
    part, wood = Part(), Part()
    x0, y0 = P.COPPER["at"]
    z = float(relief.height(x0, y0))
    fires = []
    for k in range(4):
        x, y = x0 - 24 + 16 * k, y0 + (6 if k % 2 else 0)
        part.box((x, y + 5.2, z - 0.5), (12, 0.8, 3.3), 4, 1.0, shade(rng, 0.8, 0.95))
        part.box((x - 5.6, y, z - 0.5), (0.8, 10, 3.0), 4, 1.0, shade(rng, 0.8, 0.95))
        for a in (-5, 0, 5):
            wood.box((x + a, y - 4.6, z - 0.2), (0.28, 0.28, 3.0), 0, 1.0, srgb(110, 84, 56))
        wood.add([(x - 6.6, y - 5.4, z + 2.6), (x + 6.4, y - 5.0, z + 2.6), (x + 6.2, y + 6.0, z + 3.4), (x - 6.8, y + 5.6, z + 3.4)],
                 [(0, 1, 2, 3)], tuple(np.array(srgb(170, 142, 92)) * rng.uniform(0.85, 1.1)))
    for k in range(9):
        x, y = x0 - 28 + 7 * k, y0 - 13 + rng.normal(0, 1.2)
        for a in range(5):  # piedras en media luna
            t = radians(20 + 35 * a)
            part.box((x + 1.0 * cos(t), y + 1.0 * sin(t), z - 0.2), (0.6, 0.45, 0.95), degrees(t) + 90, 0.9, (0.42, 0.34, 0.28))
        part.box((x, y, z - 0.05), (1.3, 1.0, 0.16), 0, 0.8, (0.07, 0.06, 0.06))
        if k % 2 == 0:
            fires.append((x, y, z + 0.6))
    for k in range(5):
        wood.blob((x0 + 34 + rng.normal(0, 2), y0 - 14 + 5 * k, z + 0.4), (2.6, 2.2, 1.5), 0.2, 60 + k, (0.062, 0.058, 0.056))
    # Tapia baja alrededor del patio, abierta al sur.
    for (x, y), size in (((0, 14), (80, 0.8)), ((-40, -5), (0.8, 38)), ((40, -5), (0.8, 38)), ((-24, -24), (32, 0.8)), ((24, -24), (32, 0.8))):
        at = (x0 + x, y0 + y)
        part.box((*at, float(relief.height(*at)) - 1.2), (*size, 2.6), 0, 1.0, shade(rng, 0.8, 0.95))
    to_object(part, "taller", "adobe", "taller")
    to_object(wood, "taller-techos", "plain", "taller")
    return fires
