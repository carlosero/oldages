"""Reparto de «Lo medido»: dónde va cada persona, barco, animal, planta y bloque.

Las cantidades son simbólicas. Lo que se mueve no se coloca aquí: sigue unos recorridos.
"""

from math import atan2, cos, degrees, pi, radians, sin

import bpy
import numpy as np
from mathutils import Vector

import plan as P
from shapes import resample
from works import ramp_path


class Crowd:
    """Lista de copias. Apoya cada una en lo que haya debajo."""

    def __init__(self, relief, seed=100):
        self.relief, self.rng = relief, np.random.default_rng(seed)
        self.items, self.paths, self.movers = [], {}, []
        self.graph = bpy.context.evaluated_depsgraph_get()
        self.scene = bpy.context.scene

    def floor(self, x, y, top=400.0):
        """Altura de la primera superficie que se encuentra bajando."""
        hit, at, *_ = self.scene.ray_cast(self.graph, Vector((x - P.CENTER[0], y - P.CENTER[1], top)), Vector((0, 0, -1)))
        return at.z if hit else float(self.relief.height(x, y))

    def put(self, kind, x, y, turn=None, piece="cuadrillas", scale=1.0, z=None, tint=None, top=400.0, lift=0.0, probe=None):
        if np.hypot(x - P.CENTER[0], y - P.CENTER[1]) > P.RADIUS - 6:
            return
        z = self.floor(x, y, top) if z is None else z
        turn = self.rng.uniform(0, 360) if turn is None else turn
        tint = self.rng.uniform(0.86, 1.1) if tint is None else tint
        self.items.append({"kind": kind, "at": (x, y, z), "turn": turn, "scale": scale, "tint": tint, "piece": piece, "lift": lift, "probe": probe})

    def spread(self, count, area, kinds, piece, ok=None, gap=1.6, **more):
        """Reparte copias al azar dentro de un rectángulo, sin que se pisen."""
        (x0, y0), (x1, y1) = area
        done = []
        for _ in range(count * 30):
            if len(done) >= count:
                break
            x, y = self.rng.uniform(x0, x1), self.rng.uniform(y0, y1)
            if (ok and not ok(x, y)) or any((x - a) ** 2 + (y - b) ** 2 < gap * gap for a, b in done):
                continue
            done.append((x, y))
            self.put(self.rng.choice(kinds), x, y, piece=piece, **more)

    def path(self, name, points, step=6.0, water=False):
        """Recorrido apoyado en el suelo: por él se mueven trineos, caminantes y barcos."""
        p = resample([(q[0], q[1]) for q in points], step)
        z = [P.FLOOD if water else self.floor(*q) for q in p]
        z = np.convolve(np.r_[[z[0]] * 1, z, [z[-1]] * 1], [0.25, 0.5, 0.25], "valid")
        self.paths[name] = np.c_[p, z]

    def air(self, name, points, step=8.0):
        """Recorrido por el aire: la altura viene dada y se suaviza."""
        p = np.array(points, float)
        run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        s = np.linspace(0, run[-1], max(8, int(run[-1] / step)))
        q = np.stack([np.interp(s, run, p[:, k]) for k in range(3)], 1)
        for _ in range(3):
            q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
        self.paths[name] = q

    def move(self, kind, path, start, side, speed, piece, phase=0.0, tint=1.0):
        self.movers.append({"kind": kind, "path": path, "start": start, "side": side, "speed": speed,
                            "phase": phase, "tint": tint, "piece": piece})


MEN = ["man-stand", "man-walk", "man-carry", "man-work", "man-push", "man-carry-jar"]


def stack(c, x, y, turn, rows, cols, kind, piece, layers=1):
    """Bloques en filas, como esperando turno."""
    a, b = cos(radians(turn)), sin(radians(turn))
    for i in range(rows):
        for j in range(cols):
            if c.rng.random() < 0.14:
                continue
            u, v = (i - (rows - 1) / 2) * 1.95, (j - (cols - 1) / 2) * 1.55
            px, py = x + u * a - v * b, y + u * b + v * a
            z = c.floor(px, py)
            s = c.rng.uniform(0.88, 1.12, 3)
            double = layers > 1 and c.rng.random() < 0.4
            c.put(kind, px, py, turn + c.rng.normal(0, 3), piece, tuple(s), z, lift=1.2 * double)
            if double:
                c.put(kind, px, py, turn + c.rng.normal(0, 4), piece, tuple(s * 0.95), z + 0.95 * s[2])


def summit(c):
    """Cima en obras: filas de forro por poner, bloques sueltos y cuadrillas."""
    base, z = P.PLATEAU, 55.0
    h = P.half_at(z) - 1.05
    for side, share in ((0, 0.74), (1, 0.45), (2, 0.30), (3, 0.22)):
        run, on = -h + 1, True
        while run < h - 1:
            size = c.rng.uniform(1.25, 1.75)
            if c.rng.random() < 0.10:
                on = c.rng.random() < share
            if on:
                x, y = run + size / 2, -h
                for _ in range(side):
                    x, y = -y, x
                rows = 1 + (c.rng.random() < 0.45)
                for lay in range(rows):
                    c.put("block-white", x, y, 90 * side, "caliza", (size / 1.47, 1.72, 1.08), base + z + 1.05 * lay, lift=1.05 * (rows - 1 - lay))
            run += size
    pit = lambda x, y: not (-17 < x < 21 and -28 < y < 7)  # noqa: E731
    top = P.half_at(P.BUILT) - 6
    area = ((-top, -top), (top, top))
    c.spread(70, area, ["block-local", "block-local", "block-white"], "piramide", pit, 3.0)
    c.spread(66, area, MEN, "cuadrillas", pit, 2.2)
    c.spread(7, area, ["awning"], "cuadrillas", pit, 14)
    c.spread(10, area, ["timber"], "cuadrillas", pit, 8)
    c.spread(6, area, ["jars"], "cuadrillas", pit, 8)
    c.spread(12, ((-12, -24), (16, 2)), ["man-work", "man-stand"], "cuadrillas", None, 2.4)


def yards(c):
    """Patio de obra al sur, cantera y campos de tumbas."""
    for x, y, t, n, m, k in ((60, -152, 4, 9, 4, "white"), (96, -158, 2, 7, 5, "white"), (20, -160, -3, 8, 4, "white"), (150, -176, 12, 6, 4, "white"),
                             (-28, -178, 5, 9, 3, "local"), (52, -200, 0, 10, 3, "local"), (108, -206, 8, 7, 4, "local"), (-60, -150, -6, 6, 4, "local"),
                             (6, -222, 3, 7, 3, "local"), (188, -214, 16, 5, 4, "white")):
        stack(c, x, y, t, n, m, f"block-{k}", "caliza" if k == "white" else "cantera", 2)
    free = lambda x, y: y > -246 and np.hypot(x, y) > 0  # noqa: E731
    c.spread(16, ((-66, -244), (215, -136)), ["awning"], "cuadrillas", free, 15)
    c.spread(74, ((-90, -246), (215, -130)), MEN, "cuadrillas", free, 3.0)
    c.spread(10, ((-66, -244), (205, -136)), ["jars", "timber"], "cuadrillas", free, 12)
    c.spread(7, ((-60, -240), (200, -140)), ["donkey"], "animales", free, 12)
    pit = lambda x, y: quarry_inside(x, y) > 6  # noqa: E731
    c.spread(120, ((-90, -575), (345, -250)), ["man-work", "man-work", "man-stand", "man-push", "man-carry", "man-staff"], "cuadrillas", pit, 5)
    c.spread(120, ((-90, -575), (345, -250)), ["block-local"], "cantera", pit, 5)
    c.spread(9, ((-90, -575), (345, -250)), ["awning"], "cuadrillas", pit, 30)
    c.spread(16, ((-90, -575), (345, -250)), ["timber"], "cuadrillas", pit, 16)
    c.spread(30, ((222, -210), (392, -10)), MEN, "cuadrillas", None, 5)
    stack(c, 392, -120, 90, 7, 3, "block-white", "caliza")
    c.spread(18, ((-430, -110), (-180, 190)), MEN, "cuadrillas", None, 9)
    c.spread(12, ((128, -30), (170, 30)), MEN, "cuadrillas", None, 3)


def quarry_inside(x, y):
    n = c_grid["quarry"].shape[0]
    j = int(round((x - P.CENTER[0] + P.HALF) / (2 * P.HALF) * (n - 1)))
    i = int(round((P.CENTER[1] + P.HALF - y) / (2 * P.HALF) * (n - 1)))
    return c_grid["quarry"][min(max(i, 0), n - 1), min(max(j, 0), n - 1)]


c_grid = {}


def port(c):
    """Muelles: barcos amarrados, piedra recién bajada y cargadores."""
    z = P.FLOOD
    for x, y, t in ((484, -458, 92), (497, -527, 2), (497, -565, 181), (484, -640, 88), (498, -702, 1), (556, -441, 183), (532, -731, 2), (592, -700, 95)):
        c.put("boat-moored", x, y, t + c.rng.normal(0, 1.5), "barcos", 1.0, z)
    for x, y, t in ((925, 268, 101), (939, 198, 102), (957, 120, 101), (972, 45, 99)):
        c.put("boat-moored", x, y, t, "barcos", 1.0, z)
    for x, y, t, n, m in ((436, -478, 88, 8, 4), (434, -530, 90, 9, 4), (432, -572, 90, 6, 3), (520, -406, 2, 9, 3), (568, -405, 0, 6, 3), (902, 178, 100, 7, 3)):
        stack(c, x, y, t, n, m, "block-white", "caliza", 2)
    land = lambda x, y: c.relief.sample(c.relief.shore, x, y) > 1.5  # noqa: E731
    c.spread(46, ((408, -745), (470, -440)), MEN, "cuadrillas", land, 3.2)
    c.spread(26, ((470, -425), (620, -392)), MEN, "cuadrillas", land, 3.2)
    c.spread(26, ((850, 120), (925, 330)), MEN + ["man-staff", "woman"], "cuadrillas", land, 4)
    c.spread(10, ((405, -740), (468, -430)), ["donkey"], "animales", land, 9)
    c.spread(9, ((405, -740), (468, -430)), ["awning"], "cuadrillas", land, 18)
    c.spread(10, ((405, -740), (468, -430)), ["jars", "timber"], "cuadrillas", land, 10)
    c.spread(16, ((706, -412), (786, -366)), ["man-work", "man-stand", "man-carry"], "cuadrillas", land, 3.4)
    wet = lambda x, y: -90 < c.relief.sample(c.relief.shore, x, y) < -12  # noqa: E731
    c.spread(9, ((160, 160), (820, 900)), ["skiff"], "barcos", wet, 60, z=z)
    c.spread(6, ((640, -1100), (1100, -780)), ["skiff"], "barcos", wet, 50, z=z)


def people_of_town(c):
    t0, t1 = P.TOWN["from"], P.TOWN["to"]
    land = lambda x, y: c.relief.sample(c.relief.shore, x, y) > 4 and c.relief.sample(c.relief.rock, x, y) < 0.6  # noqa: E731
    low = lambda x, y: land(x, y) and c.floor(x, y) < float(c.relief.height(x, y)) + 0.7  # noqa: E731
    c.spread(110, (t0, (t1[0] + 40, t1[1])), ["woman", "woman-carry", "man-walk", "man-stand", "man-carry-jar", "man-carry"], "cuadrillas", low, 4)
    c.spread(14, (t0, (t1[0] + 60, t1[1])), ["awning"], "ciudad", low, 16)
    c.spread(18, (t0, (t1[0] + 40, t1[1])), ["jars"], "ciudad", low, 10)
    c.spread(12, (t0, (t1[0] + 60, t1[1])), ["donkey"], "animales", low, 12)
    # Rebaños en la lengua verde al norte y al este de la ciudad.
    c.spread(34, ((680, -700), (760, -632)), ["sheep", "sheep", "goat"], "animales", land, 2.0)
    c.spread(22, ((800, -735), (930, -640)), ["cow", "cow-pied"], "animales", land, 6)
    c.spread(16, ((840, -955), (925, -885)), ["goat", "sheep"], "animales", land, 2.4)
    c.spread(15, ((1080, -1000), (1300, -860)), ["cow", "cow-pied"], "animales", land, 8)
    c.spread(16, ((1290, -190), (1560, 110)), ["cow", "sheep", "goat"], "animales", land, 7)
    c.spread(7, ((700, -760), (960, -620)), ["man-staff"], "cuadrillas", land, 14)
    c.spread(24, ((700, -270), (860, -150)), ["woman", "man-walk", "man-carry", "woman-carry"], "cuadrillas", low, 5)
    c.spread(12, ((860, -235), (960, -110)), ["man-stand", "man-walk", "woman"], "cuadrillas", low, 5)
    c.spread(22, ((1420, -90), (1540, 20)), ["woman", "man-walk", "man-carry"], "cuadrillas", low, 6)
    c.spread(16, ((1420, -690), (1540, -590)), ["woman", "man-walk", "man-carry"], "cuadrillas", low, 6)


def plants(c, name="measured", piece="plantas", palms=290, trees=96, reeds=520):
    """Vegetación según la mancha verde pintada en el suelo."""
    from pathlib import Path

    im = bpy.data.images.load(str(Path(__file__).resolve().parents[2] / f"data/giza/lush-{name}.png"))
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    lush = a.reshape(h, w, 4)[::-1, :, 0]
    r = c.relief

    def green(x, y):
        j, i = int((x - P.CENTER[0] + P.HALF) / (2 * P.HALF) * w), int((P.CENTER[1] + P.HALF - y) / (2 * P.HALF) * h)
        return lush[min(max(i, 0), h - 1), min(max(j, 0), w - 1)]

    def clear(x, y):
        return c.floor(x, y) < float(r.height(x, y)) + 0.4

    done = []
    # Palmerales: las copias salen en grupos.
    for _ in range(60000):
        if len(done) >= palms:
            break
        if done and c.rng.random() < 0.62:
            a0 = done[c.rng.integers(len(done))]
            x, y = a0[0] + c.rng.normal(0, 17), a0[1] + c.rng.normal(0, 17)
        else:
            x, y = c.rng.uniform(150, 1570), c.rng.uniform(-1390, 990)
        if np.hypot(x - P.CENTER[0], y - P.CENTER[1]) > P.RADIUS - 8 or r.sample(r.shore, x, y) < 5 or green(x, y) < 0.30:
            continue
        if any((x - b) ** 2 + (y - d) ** 2 < 24 for b, d in done) or not clear(x, y):
            continue
        done.append((x, y))
        c.put(c.rng.choice(["palm-a", "palm-b", "palm-c"]), x, y, None, piece, c.rng.uniform(0.8, 1.15), float(r.height(x, y)) - 0.1)
    n = 0
    for _ in range(40000):
        if n >= trees:
            break
        x, y = c.rng.uniform(300, 1570), c.rng.uniform(-1390, 990)
        if np.hypot(x - P.CENTER[0], y - P.CENTER[1]) > P.RADIUS - 8 or r.sample(r.shore, x, y) < 4 or green(x, y) < 0.4 or not clear(x, y):
            continue
        n += 1
        c.put(c.rng.choice(["tree-a", "tree-b"]), x, y, None, piece, c.rng.uniform(0.75, 1.35), float(r.height(x, y)) - 0.15)
    n, seeds = 0, []
    for _ in range(90000):
        if n >= reeds:
            break
        if seeds and c.rng.random() < 0.86:
            q = seeds[c.rng.integers(len(seeds))]
            x, y = q[0] + c.rng.normal(0, 9), q[1] + c.rng.normal(0, 9)
        else:
            x, y = c.rng.uniform(60, 1570), c.rng.uniform(-1390, 990)
        d = r.sample(r.shore, x, y)
        if not -13 < d < -1.2 or np.hypot(x - P.CENTER[0], y - P.CENTER[1]) > P.RADIUS - 8:
            continue
        if 440 < x < 640 and -760 < y < -410 or 880 < x < 1010 and -40 < y < 340 or r.height(x, y) < 10.6:
            continue
        seeds.append((x, y))
        n += 1
        c.put(c.rng.choice(["papyrus", "papyrus-b"]), x, y, None, piece, c.rng.uniform(0.8, 1.35), float(P.FLOOD) - 0.1)


def traffic(c):
    """Recorridos de trineos, caminantes y barcos."""
    pts, _ = ramp_path()
    c.path("arrastre", [q[:2] for q in P.HAUL_ROAD[:-1]] + [tuple(q[:2]) for q in pts])
    size = path_length(c.paths["arrastre"])
    lane = 2.7
    n = 9
    for k in range(n):
        s = size * (k + 0.35) / n
        team(c, "arrastre", s, lane, 0.75, True)
    for k in range(6):
        s = size * (k + 0.8) / 6
        team(c, "arrastre", s, -lane - 0.3, -1.2, False)
    c.path("ciudad-muelle", [(632, -800), (560, -772), (470, -760), (404, -690), (338, -604), (210, -622), (60, -628), (-74, -592), (-136, -500), (-148, -330), (-150, -160), (-134, 40)])
    c.path("templo-muelle", [(880, 190), (826, 40), (806, -110), (770, -300), (640, -418), (470, -418), (404, -470)])
    c.path("taller-patio", [(735, -372), (640, -330), (520, -300), (400, -270), (250, -232), (120, -186), (0, -168), (-78, -190)])
    for name, count, speed in (("ciudad-muelle", 34, 0.95), ("templo-muelle", 20, 0.9), ("taller-patio", 20, 0.95)):
        size = path_length(c.paths[name])
        for _ in range(count):
            way = c.rng.choice([-1, 1])
            kind = c.rng.choice(["man-walk", "man-walk", "man-carry", "man-carry-jar", "woman", "woman-carry", "donkey"])
            c.move(kind, name, c.rng.uniform(0, size), way * c.rng.uniform(0.6, 2.2), way * speed * c.rng.uniform(0.85, 1.15),
                   "animales" if kind == "donkey" else "cuadrillas", c.rng.uniform(0, 6.28), c.rng.uniform(0.9, 1.08))
    loop = lambda cx, cy, rx, ry, turn, n=40: [  # noqa: E731
        (cx + rx * cos(t) * cos(turn) - ry * sin(t) * sin(turn), cy + rx * cos(t) * sin(turn) + ry * sin(t) * cos(turn)) for t in np.linspace(0, 2 * pi, n + 1)]
    c.path("canal-entrada", loop(1010, -505, 330, 34, radians(9)), 10, True)
    c.path("darsena-vuelta", loop(1110, 250, 150, 92, radians(62)), 10, True)
    c.path("llanura", loop(560, 640, 330, 200, radians(20)), 12, True)
    for kind, name, share, speed in (("boat-sail", "canal-entrada", 0.05, 1.5), ("boat-rowed", "canal-entrada", 0.30, 1.4), ("boat-rowed", "canal-entrada", 0.56, 1.4),
                                     ("boat-sail", "canal-entrada", 0.80, 1.5), ("boat-sail", "darsena-vuelta", 0.2, 1.2), ("boat-rowed", "darsena-vuelta", 0.7, 1.2),
                                     ("boat-sail", "llanura", 0.1, 1.6), ("skiff", "llanura", 0.45, 0.9), ("skiff", "llanura", 0.75, 0.9)):
        c.move(kind, name, share * path_length(c.paths[name]), 0, speed, "barcos", c.rng.uniform(0, 6.28))


def team(c, path, s, side, speed, loaded):
    """Una cuadrilla con su trineo: quien tira, quien moja la arena y quien empuja."""
    way = 1 if speed > 0 else -1
    tag = "trineos"
    c.move("sledge" if loaded else "sledge-empty", path, s, side, speed, tag)
    rows = 10 if loaded else 3
    for y in (-0.62, 0.62):
        c.move("rope", path, s + way * (2.2 + 12.0), side + y * 0.8, speed, tag)
    for r in range(rows):
        for y in (-0.62, 0.62):
            c.move("man-pull", path, s + way * (3.7 + 1.05 * r + c.rng.normal(0, 0.08)), side + y + 0.32 * np.sign(y), speed, tag, c.rng.uniform(0, 6.28), c.rng.uniform(0.9, 1.08))
    if loaded:
        c.move("man-carry-jar", path, s + way * 1.9, side, speed, tag, 0.4)
        for y in (-0.5, 0.5):
            c.move("man-push", path, s - way * 2.6, side + y, speed, tag, c.rng.uniform(0, 6.28))
        c.move("man-staff", path, s + way * 9, side + 2.3, speed, tag, 2.0)


def path_length(p):
    return float(np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1).sum())


def measured(relief, half):
    from pathlib import Path

    c_grid["quarry"] = np.load(Path(__file__).resolve().parents[2] / "data/giza/relief-measured.npz")["quarry"]
    c = Crowd(relief)
    for x, y, z, turn, size in half:
        c.put("block-local", x, y, turn, "cantera", size, z)
    traffic(c)  # antes que nada, para que los recorridos no suban por encima de los toldos
    pts, _ = ramp_path()
    line = resample(pts, 4.4)
    d = np.gradient(line[:, :2], axis=0)
    for (x, y, z), (dx, dy) in zip(line[2:-2], d[2:-2]):
        c.put("sleeper", x, y, degrees(atan2(dy, dx)), "rampas", 1.0, c.floor(x, y) + 0.02, 1.0)
    summit(c)
    yards(c)
    port(c)
    people_of_town(c)
    plants(c)
    return c


# --- Alterwelt ----------------------------------------------------------------------------------
ROBES = ["robe-stand", "robe-stand", "robe-walk", "robe-fork"]


def tale(relief, lamps):
    """Reparto del relato: bloques en vuelo, dirigibles, barcos, obeliscos y gente de bata blanca."""
    c = Crowd(relief, 210)
    land = lambda x, y: relief.sample(relief.shore, x, y) > 4  # noqa: E731
    low = lambda x, y: land(x, y) and c.floor(x, y) < float(relief.height(x, y)) + 0.6  # noqa: E731
    # Bloques en vuelo, en dos filas.
    c.air("vuelo", P.FLIGHT)
    size = float(np.linalg.norm(np.diff(c.paths["vuelo"][:, :2], axis=0), axis=1).sum())
    for k in range(26):
        side = 6.5 if k % 2 else -6.5
        c.move("slab", "vuelo", size * (k + 0.5) / 26 + c.rng.normal(0, 2), side + c.rng.normal(0, 0.8), 2.0, "bloques", c.rng.uniform(0, 6.28), c.rng.uniform(0.92, 1.06))
    # Patio de piedra: bloques posados, horquillas de pie y quienes las manejan.
    for row in range(5):
        for col in range(15):
            if c.rng.random() < 0.2:
                continue
            x, y = -40 + 11.5 * col + c.rng.normal(0, 0.5), -492 - 9.5 * row + c.rng.normal(0, 0.4)
            if abs(x - 112) < 14:
                continue
            c.put("slab", x, y, c.rng.normal(4, 3), "bloques", tuple(c.rng.uniform(0.85, 1.12, 3)), float(relief.height(x, y)) - 0.25)
    for x, y in ((92, -500), (132, -502), (86, -462), (122, -458), (64, -412), (104, -404), (26, -352), (70, -340), (2, -262), (44, -250), (-26, -176), (30, -168)):
        c.put("fork", x, y, c.rng.uniform(0, 360), "bloques", 1.0, float(relief.height(x, y)) - 0.1, 1.0)
        for _ in range(2):
            c.put("robe-fork", x + c.rng.normal(0, 3.2), y + c.rng.normal(0, 3.2), None, "gente")
    # Arriba: bloques recién puestos y quien los recibe.
    top = P.half_at(P.TALE_BUILT) - 5
    c.spread(9, ((-top, -top), (top, top)), ["slab"], "bloques", None, 8.5, scale=0.8)
    c.spread(20, ((-top, -top), (top, top)), ROBES, "gente", None, 2.6)
    # Dirigibles: dos quietos junto a la cima y uno que va y viene.
    for kind, x, y, z, turn in (("airship", -70, -100, 250, 24), ("airship-tip", 58, 66, 276, 205)):
        c.put(kind, x, y, turn, "dirigibles", 1.0, z, 1.0, probe=(0, 0, 11))
    t = np.linspace(0, 2 * pi, 60)
    c.air("ronda", np.c_[70 + 250 * np.cos(t), -250 + 150 * np.sin(t), 268 + 14 * np.sin(t + 0.6)], 14)
    c.paths["ronda"][-1] = c.paths["ronda"][0]
    c.move("airship", "ronda", 330, 0, 5.0, "dirigibles", 1.2, 0.98)
    # Obeliscos, barcos y Esfinge.
    for x, y in P.OBELISKS:
        c.put("obelisk", x, y, 8, "obeliscos", 1.0, float(relief.height(x, y)), 1.0, probe=(9, -9, 9))
    for x, y, turn in ((1130, -330, 24), (1190, -640, 118)):
        c.put("ship", x, y, turn, "barcos", 1.0, P.FLOOD, 1.0, probe=(0, 0, 58))
    s = P.SPHINX
    c.put("sphinx", *s["at"], 0, "esfinge", 1.0, s["level"] - 0.2, 1.0, probe=(0, 0, 22.5))
    for x, y in ((362, -440), (362, -424)):
        c.put("lamp", x, y, 0, "casas", 1.5, None, 1.0, probe=(1.6, -1.6, 0.9))
    for x, y, z in lamps:
        c.put("lamp", x, y, 0, "casas", 1.3, z, 1.0, probe=(1.6, -1.6, 0.9))
    # Gente de bata blanca.
    c.spread(16, ((128, -212), (176, -168)), ROBES, "gente", low, 3.0)
    c.spread(34, ((-60, -470), (180, -130)), ROBES, "gente", low, 8)
    c.spread(16, ((352, -462), (392, -402)), ["robe-stand", "robe-walk"], "gente", low, 3.4)
    c.spread(90, ((540, -1000), (820, -790)), ["robe-stand", "robe-walk", "robe-walk"], "gente", low, 5)
    c.spread(22, ((650, -740), (930, -600)), ["robe-stand", "robe-walk"], "gente", low, 6)
    c.spread(24, ((690, -300), (930, -90)), ["robe-stand", "robe-walk"], "gente", low, 6)
    for name, points in (("ciudad-patio", [(628, -770), (560, -768), (470, -760), (410, -700), (300, -590), (170, -540), (112, -478)]),
                         ("patio-base", [(150, -470), (150, -330), (120, -200), (40, -150)])):
        c.path(name, points)
        far = path_length(c.paths[name])
        for _ in range(16 if name == "ciudad-patio" else 9):
            way = c.rng.choice([-1, 1])
            c.move("robe-walk", name, c.rng.uniform(0, far), way * c.rng.uniform(0.6, 2.4), way * c.rng.uniform(0.75, 1.05), "gente", c.rng.uniform(0, 6.28), c.rng.uniform(0.95, 1.05))
    plants(c, "tale", "agua", 250, 84, 430)
    return c
