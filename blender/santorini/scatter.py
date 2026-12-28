"""Reparto de la vida de Akrotiri: lo que hay en cada cuarto, las azoteas en uso, la gente, el puerto y los campos."""

import heapq

import numpy as np

import found
import life as own  # noqa: F401  (da de alta los modelos)
import lots
import plan as P
import walls as W
from comun.scatter import loop, mask, path_length

FOLK = ["man-lino-walk", "man-lino-carry", "man-azul-walk", "man-ocre-walk", "man-bata-walk", "woman-azul-walk", "woman-roja-walk", "woman-carga", "woman-cesta", "child-a", "child-b"]
STILL = ["man-lino-stand", "man-azul-stand", "man-ocre-stand", "man-bata-stand", "woman-ocre-stand", "woman-azul-stand"]
ON_WALL = ("ventana", "puerta", "vigas", "lona")


def facing(turn, far, high):
    a = np.radians(turn)
    return (far * np.cos(a), far * np.sin(a), high)


def pinned(crowd, props):
    """Lo que va pegado a los muros: su luz se mide un poco por delante."""
    for kind, x, y, z, turn, piece, scale in props:
        family = kind.split("-")[0]
        crowd.put(kind, x, y, turn, piece, scale, z, probe=facing(turn, 0.75, 0.35 if family == "vigas" else 0.9) if family in ON_WALL else None)


def gap(ring, p):
    """Metros de un punto al lado más cercano de un contorno."""
    a = np.asarray(ring, float)
    b = np.roll(a, -1, 0)
    t = np.clip(((p - a) * (b - a)).sum(1) / np.maximum(((b - a) ** 2).sum(1), 1e-9), 0, 1)
    return float(np.linalg.norm(a + (b - a) * t[:, None] - p, axis=1).min())


class Walkable:
    """Lo que se puede pisar, en cuadros de 42 cm: así nadie sube a una azotea ni atraviesa un muro."""

    STEP, BOX = 0.42, ((-92.0, -128.0), (104.0, 268.0))

    def __init__(self, crowd):
        (x0, y0), (x1, y1) = self.BOX
        xs, ys = np.arange(x0, x1, self.STEP), np.arange(y0, y1, self.STEP)
        ground = np.asarray(crowd.relief.height(*np.meshgrid(xs, ys, indexing="ij")), float)
        top = np.array([[crowd.floor(x, y) for y in ys] for x in xs])
        self.room = np.where((top - ground < 0.7) & (ground > 0.25), 1, 0)
        for _ in range(4):  # cuántos cuadros libres hay alrededor, hasta cinco
            p = np.pad(self.room, 1)
            least = np.minimum.reduce([p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]])
            self.room = np.where((self.room > 0) & (least >= self.room), self.room + 1, self.room)

    def cell(self, q):
        """El cuadro con sitio de sobra más cercano a un punto."""
        i, j = ((np.array(q[:2], float) - self.BOX[0]) / self.STEP).round().astype(int)
        r = 20
        i0, j0 = max(i - r, 0), max(j - r, 0)
        a, b = np.nonzero(self.room[i0:i + r + 1, j0:j + r + 1] >= 2)
        k = np.argmin((a + i0 - i) ** 2 + (b + j0 - j) ** 2)
        return int(a[k] + i0), int(b[k] + j0)

    def has(self, q):
        return all(lo + 4 < v < hi - 4 for v, lo, hi in zip(q, *self.BOX))

    def way(self, a, b):
        """El camino más corto entre dos puntos, por el centro de las calles."""
        start, end = self.cell(a), self.cell(b)
        cost = np.array([np.inf, 12.0, 5.0, 2.2, 1.3, 1.0])
        best, back, queue = {start: 0.0}, {}, [(0.0, start)]
        while queue:
            _, at = heapq.heappop(queue)
            if at == end:
                break
            for di in (-1, 0, 1):
                for dj in (-1, 0, 1):
                    to = (at[0] + di, at[1] + dj)
                    if not (0 <= to[0] < self.room.shape[0] and 0 <= to[1] < self.room.shape[1]) or not self.room[to] or not (self.room[at[0], to[1]] and self.room[to[0], at[1]]):
                        continue
                    much = best[at] + np.hypot(di, dj) * cost[self.room[to]]
                    if much < best.get(to, np.inf) - 1e-9:
                        best[to], back[to] = much, at
                        heapq.heappush(queue, (much + np.hypot(to[0] - end[0], to[1] - end[1]), to))
        if end not in back and end != start:
            print("SIN PASO", np.round(a, 1), np.round(b, 1))
            return [tuple(a), tuple(b)]
        line = [end]
        while line[-1] != start:
            line.append(back[line[-1]])
        p = np.array(line[::-1], float)
        for _ in range(7):  # se redondean las esquinas mientras no toquen una pared
            q = p.copy()
            q[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
            fine = self.room[tuple(q.round().astype(int).T)] >= np.minimum(self.room[tuple(p.round().astype(int).T)], 3)
            p = np.where(fine[:, None], q, p)
        return [tuple(q) for q in p * self.STEP + self.BOX[0]]


def follow(crowd, name, points, step=5.0, loose=0.10):
    """Recorrido por el suelo: un punto cada `step` metros, y más donde el suelo se tuerce, para que nadie vaya por el aire."""
    if not hasattr(crowd, "walkable"):
        crowd.walkable = Walkable(crowd)
    line = [tuple(points[0][:2])]
    for a, b in zip(points[:-1], points[1:]):
        line += crowd.walkable.way(a, b) if crowd.walkable.has(a) and crowd.walkable.has(b) else [tuple(b[:2])]
    crowd.path(name, [q for q, r in zip(line, [None, *line[:-1]]) if r is None or np.hypot(q[0] - r[0], q[1] - r[1]) > 0.05], 1.0)
    p = crowd.paths[name]
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1))]
    keep = [0]
    while keep[-1] < len(p) - 1:
        i = j = keep[-1] + 1
        while j < len(p) - 1 and run[j + 1] - run[keep[-1]] <= step:
            t = ((run[keep[-1]:j + 2] - run[keep[-1]]) / (run[j + 1] - run[keep[-1]]))[:, None]
            if np.abs(p[keep[-1]:j + 2] - (p[keep[-1]] * (1 - t) + p[j + 1] * t)).max() > loose:
                break
            j += 1
        keep.append(max(i, j))
    crowd.paths[name] = p[keep]


def moor(crowd, kind, x, y, turn, piece, k=0):
    """Barca parada que gira despacio en su sitio. No se deja quieta para que no pinte su sombra en el fondo del mar."""
    name = f"fondeo-{k}"
    crowd.path(name, loop(x, y, 2.4, 1.1, turn, 12), 1.2, water=True)
    crowd.move(kind, name, 0, 0, 0.05, piece, k)


def rooms(name):
    return {k: np.array(r, float) for k, r in P.MAP["plantas"][name]["cuartos"].items()}


def along(room, way, count, off, margin=0.45):
    """Puntos repartidos a lo largo de una pared, por dentro, y hacia dónde miran."""
    a, b = found.wall_of(room, way)
    long = np.linalg.norm(b - a)
    t = (b - a) / long
    n = np.array([t[1], -t[0]])
    turn = float(np.degrees(np.arctan2(n[1], n[0])))
    return [(*(a + t * (margin + (long - 2 * margin) * (k + 0.5) / count) + n * off), turn) for k in range(count)]


def indoors(crowd):
    """Lo que se halló dentro de las casas, y alguien usándolo."""
    rng = crowd.rng
    spec, casa = found.SPEC, found.casa
    # Casa Oeste.
    f = spec["casa-oeste"]["floors"][1]
    inside = lambda kind, x, y, turn, piece="casa-oeste", scale=1.0: crowd.put(kind, *casa(x, y), turn + 35.27, piece, scale, f)  # noqa: E731
    inside("telar", 7.4, 5.0, -80)
    inside("telar", 10.4, 4.7, -95)
    inside("woman-sit", 7.5, 4.1, 95, "gente")
    inside("woman-azul-stand", 10.0, 3.7, 80, "gente")
    for x, y, k in ((6.0, 0.9, "canasto-a"), (6.5, 0.7, "canasto-a"), (11.0, 0.7, "tinaja-c"), (10.4, 0.55, "tinaja-c"), (6.1, 5.9, "tinaja-c"), (6.7, 6.3, "tinaja-c")):
        inside(k, x, y, 30)
    inside("bronces", 2.2, 5.7, 20)
    inside("poyo", 4.3, 6.9, 90, scale=0.7)
    inside("man-bata-stand", 3.1, 6.9, 200, "gente")
    inside("vasijas-suelo", 4.2, 2.6, 90)
    # Delta 2: muebles y vasijas guardados bajo la pintura.
    f, r = spec["delta-este"]["floors"][0], rooms("delta-este")
    x, y, turn = along(r["2"], found.SOUTH, 1, 0.55)[0]
    crowd.put("cama", x, y, turn + 90, "primavera", 1, f)
    for k, (x, y, turn) in enumerate(along(r["2"], found.EAST, 5, 0.32)):
        crowd.put(["tinaja-b", "vasijas-suelo", "tinaja-b", "vasijas-suelo", "tinaja-b"][k], x, y, turn, "primavera", 0.72, f)
    for x, y, turn in along(r["21"], found.EAST, 3, 0.45):
        crowd.put("tinaja-a", x, y, turn, "delta", 0.9, f)
    x, y = r["21"].mean(0)
    crowd.put("man-lino-stand", x - 0.6, y, 170, "gente", 1, f)
    # La tienda, con sus vasijas por clases, y el molino.
    f, r = spec["delta-sur"]["floors"][0], rooms("delta-sur")
    for way, n in ((found.EAST, 3), (found.NORTH, 2), (found.SOUTH, 2)):
        for k, (x, y, turn) in enumerate(along(r["16"], way, n, 0.3, 0.6)):
            crowd.put(f"vasijas-{'ac'[(k + n + way[1]) % 2]}", x, y, turn, "tienda", 1, f)
    for k, (x, y, turn) in enumerate(along(r["16"], found.WEST, 3, 0.5, 0.5)):
        crowd.put("vasijas-suelo", x, y, turn, "tienda", 1, f)
    x, y = r["16"].mean(0)
    crowd.put("man-ocre-stand", x - 1.2, y + 0.4, 180, "gente", 1, f)
    crowd.put("woman-ocre-stand", x + 1.1, y - 1.4, 60, "gente", 1, f)
    x, y, turn = along(r["15"], found.EAST, 1, 1.7)[0]
    crowd.put("man-work-b", x, y, turn + 180, "gente", 1, f)
    crowd.put("tinaja-c", x + 0.4, y - 1.0, 0, "tienda", 0.8, f)
    for x, y, turn in along(r["15"], found.WEST, 2, 0.5):
        crowd.put("tinaja-c", x, y, turn, "tienda", 0.9, f)
    # Beta: tinajas y ollas de tres patas abajo; arriba, poca cosa.
    f, r = spec["beta"]["floors"], rooms("beta")
    x, y = r["2"].mean(0)
    crowd.put("ollas", x + 0.7, y - 0.5, 20, "beta", 1, f[0])
    crowd.put("ollas", x - 0.6, y + 0.9, 140, "beta", 0.85, f[0])
    for way, n in ((found.WEST, 5), (found.NORTH, 4)):
        for k, (x, y, turn) in enumerate(along(r["2"], way, n, 0.5)):
            crowd.put(["tinaja-a", "tinaja-c"][k % 2], x, y, turn, "beta", rng.uniform(0.9, 1.05), f[0])
    x, y, turn = along(r["1"], found.EAST, 1, 0.5)[0]
    crowd.put("tinaja-c", x, y, turn, "beta", 0.8, f[1])
    # Almacén de tinajas: A1, la del hogar y la fila; A2 y A3, llenos.
    f, r = spec["tinajas"]["floors"][0], rooms("tinajas")
    for k, (x, y, turn) in enumerate(along(r["A1"], found.SOUTH, 6, 0.52, 0.2)):
        crowd.put("tinaja-a", x, y, turn, "tinajas", rng.uniform(0.94, 1.08), f)
    x, y = r["A1"].mean(0)
    crowd.put("campfire", x - 1.7, y + 0.4, 0, "tinajas", 0.75, f)
    crowd.put("woman-azul-stand", x + 0.6, y + 0.7, 200, "gente", 1, f)
    crowd.put("man-lino-stand", x - 0.4, y - 0.5, 20, "gente", 1, f)
    for name in ("A2", "A3"):
        q = np.array(r[name])
        z = f + spec["tinajas"]["drop"][name]
        for k, (x, y, turn) in enumerate(along(q, found.NORTH, 6, 0.5, 0.15) + along(q, found.SOUTH, 5, 0.5, 0.3) + along(q, found.NORTH, 4, 1.35, 0.5)):
            crowd.put(["tinaja-a", "tinaja-c", "tinaja-b"][(k * 7 + len(name)) % 3], x, y, rng.uniform(0, 360), "tinajas", rng.uniform(0.85, 1.05), z)
    # Casa de las Damas, arriba.
    f, r = spec["damas"]["floors"][2], rooms("damas")
    x, y, turn = along(r["1"], found.EAST, 1, 0.5)[0]
    crowd.put("tinaja-c", x, y, turn, "damas", 0.7, f)
    x, y = r["1"].mean(0)
    crowd.put("woman-azul-stand", x + 0.5, y - 0.4, 80, "gente", 1, f)
    # Xeste 3: quien mira la pintura del azafrán.
    x, y = rooms("xeste-3")["3"].mean(0)
    crowd.put("woman-azul-stand", x - 1.2, y - 1.0, 60, "gente", 1, spec["xeste-3"]["floors"][1])
    crowd.put("woman-ocre-stand", x - 0.3, y - 1.5, 70, "gente", 1, spec["xeste-3"]["floors"][1])


def roofs(crowd):
    """Azoteas en uso: sombras de caña, higos y grano a secar, tinajas, escalas y gente."""
    rng = np.random.default_rng(77)
    taken = [(x, y) for kind, x, y, *_ in found.PROPS if kind == "puerta-a"]
    busy = 0
    for area, out, top, piece in found.ROOFS:
        body = W.ccw(area)
        if abs(lots.area(body)) < 26:
            continue
        lo, hi = body.min(0), body.max(0)
        size = float(np.prod(hi - lo))
        spots = []
        fits = lambda p, far: W.inside(body, *p) and W.inside(out, *p) and min(gap(body, p), gap(out, p)) > far and abs(crowd.floor(*p) - top) < 0.05  # noqa: E731
        for _ in range(60):
            p = rng.uniform(lo, hi)
            if all(np.hypot(p[0] - a, p[1] - b) > 2.4 for a, b in taken + spots) and fits(p, 1.35):
                spots.append(tuple(p))
        if not spots:
            continue
        near = np.hypot(*(np.mean(area, 0) - (-8, 25))) < 95
        side = np.roll(area, -1, 0) - area
        t = side[np.argmax(np.linalg.norm(side, axis=1))]
        turn = float(np.degrees(np.arctan2(t[1], t[0])))
        things = rng.permutation(["pergola", "estera-a", "estera-b", "pithos", "lenero", "canastos", "nadie", "tendido", "telar" if rng.random() < 0.22 else "pithos"])
        for k, (x, y) in enumerate(spots[: 1 + int(size > 60) + int(size > 130) + int(near)]):
            what = str(things[k % len(things)])
            if what == "pithos":
                for j in range(rng.integers(2, 5)):
                    p = np.array([x, y]) + rng.normal(0, 0.55, 2)
                    if fits(p, 0.55):
                        crowd.put((["tinaja-a", "tinaja-b", "tinaja-c"] if piece != "ciudad" else ["pithos-a", "pithos-b", "pithos-c"])[rng.integers(3)], *p, None, piece, rng.uniform(0.6, 0.85), top)
            elif what == "canastos":
                for j in range(3):
                    p = np.array([x, y]) + rng.normal(0, 0.45, 2)
                    if fits(p, 0.4):
                        crowd.put(["canasto-a", "canasto-b"][j % 2], *p, None, piece, 1.1, top)
            elif what == "tendido":
                if fits(np.array([x, y]), 1.7):
                    crowd.put(f"tendido-{'abc'[rng.integers(3)]}", x, y, turn + 90 * rng.integers(2) + rng.normal(0, 4), piece, rng.uniform(0.92, 1.08), top)
            elif what != "nadie":
                crowd.put(what, x, y, turn + 90 * rng.integers(4) + rng.normal(0, 5), piece, rng.uniform(0.9, 1.08), top)
            if rng.random() < (0.55 if near else 0.22) and busy < 64:
                busy += 1
                a = rng.uniform(0, 6.28)
                p = np.array([x + 1.35 * np.cos(a), y + 1.35 * np.sin(a)])
                if fits(p, 0.45):
                    crowd.put(str(rng.choice(STILL + ["woman-sit", "man-work-b", "woman-azul-stand"])), *p, None, "gente", 1, top)


def lane(*points):
    """Puntos de una calle supuesta, torcidos como las casas que la bordean."""
    return [tuple(q) for q in lots.bend(np.array(points, float))]


def streets(crowd):
    """Quien va y viene por las calles, y lo que hay en las puertas y en la plaza."""
    rng = crowd.rng
    street = [q[:2] for q in P.STREETS["telchines"]["line"]]
    dactyls = [q[:2] for q in P.STREETS["dactilos"]["line"]]
    square = [(-20.4, 33.0), (-18.6, 38.5), (-15.2, 43.6), (-12.8, 48.6), (-9.6, 54.2), (-3.0, 55.4)]
    west = lane((-62, 85.5), (-43, 85.5), (-28, 85.6), (-16, 86.2), (-3.4, 87.4))
    follow(crowd, "playa", [*P.PATHS[0][0][::-1], *west, (1.4, 88.5), *dactyls[2:], (-3.0, 55.4), *square[::-1][1:], *street])
    follow(crowd, "levante", [*P.PATHS[1][0][::-1], *lane((62, 59.5), (35, 59.5), (18, 59.6)), (8.0, 57.0), (4.4, 51.0)])
    follow(crowd, "norte", lane((-5.2, 262), (-5.0, 214), (-3.8, 171), (-3.6, 129.5), (-4.2, 104), (-3.6, 90)), 6)
    follow(crowd, "sur", [*lane((-11.6, -90), (-12.0, -62), (-12.0, -36)), (-15.2, -29.5), *street[::-1]])
    follow(crowd, "poniente", lane((-57.0, -30), (-57.0, 13), (-55.8, 40), (-51.5, 57), (-48, 84), (-43.4, 100), (-44.4, 129.5), (-45.6, 171), (-46.8, 213)), 6)
    follow(crowd, "oriente", lane((30, -37), (29.8, -8), (32, 15.6), (32.2, 40), (35, 59.5), (35, 92), (36.6, 130), (41, 171), (46.4, 213)), 6)
    for name, n in (("playa", 24), ("levante", 12), ("norte", 13), ("sur", 10), ("poniente", 14), ("oriente", 14)):
        crowd.walkers(n, name, FOLK, "gente", side=(0.25, 0.85))
    for k, name in enumerate(("playa", "playa", "levante", "norte")):
        crowd.move("donkey", name, 30 + 95 * k, 0.5 * (-1) ** k, 0.8 * (-1) ** k, "animales", k)
        crowd.move("man-lino-walk", name, 30 + 95 * k - 2.0 * (-1) ** k, 0.5 * (-1) ** k + 0.6, 0.8 * (-1) ** k, "gente", k + 1)
    # La plaza triangular.
    for kind, x, y, turn in (("man-bata-stand", -18.0, 42.0, 220), ("man-lino-stand", -18.9, 41.2, 40), ("woman-ocre-stand", -21.6, 37.2, 10), ("woman-azul-stand", -20.6, 37.4, 190),
                             ("child-a", -19.8, 40.0, 120), ("child-b", -20.6, 40.6, 300), ("man-ocre-stand", -16.0, 40.2, 200), ("woman-azul-stand", -22.4, 32.2, 80)):
        crowd.put(kind, x, y, turn, "gente")
    for kind, x, y, turn, s in (("poyo", -15.05, 41.4, 160, 1), ("tinaja-c", -15.4, 39.4, 0, 0.8), ("tinaja-b", -15.9, 38.7, 0, 0.8), ("canasto-a", -21.2, 36.4, 0, 1.1), ("canasto-b", -20.6, 36.1, 0, 1.1)):
        crowd.put(kind, x, y, turn, "pisos-altos", s)
    # Toldo sobre el mostrador de la tienda: se hallaron los dos agujeros para sujetarlo.
    out = W.ccw(P.MAP["plantas"]["delta-sur"]["contorno"])
    _, p, _, n = W.opening(out, (-18.61, 25.35), 1, 1)
    turn = float(np.degrees(np.arctan2(n[1], n[0])))
    crowd.put("lona-b", *p, turn, "pisos-altos", (0.62, 0.9, 0.86), float(crowd.relief.height(*(p + n))) - 0.05, probe=facing(turn, 1.0, 2.6))
    for k in range(3):
        crowd.put("canasto-b" if k % 2 else "pithos-b", *(p + n * 0.45 + np.array([-n[1], n[0]]) * (1.15 + 0.5 * k)), 0, "pisos-altos", 0.6 + 0.2 * (k % 2))
    # Las otras plazas.
    for kind, x, y, turn in (("man-lino-stand", 12.2, 33.0, 30), ("woman-ocre-stand", 13.2, 33.6, 210), ("man-bata-stand", 3.0, 49.6, 90), ("man-azul-stand", 3.2, 51.0, 270), ("child-b", 14.6, 31.2, 10)):
        crowd.put(kind, x, y, turn, "gente")
    crowd.put("tinaja-a", 1.4, 47.2, 0, "delta", 1.04)
    for kind, x, y, s in (("lenero", 9.8, 37.4, 1), ("canasto-a", 16.6, 36.6, 1.1), ("pithos-c", 17.2, 35.8, 0.9), ("lenero", 7.6, 55.0, 1), ("pithos-b", 6.8, 56.4, 0.9)):
        crowd.put(kind, x, y, None, "pisos-altos", s)


def shore(line, t, d):
    """Punto de una playa: a la parte `t` de su línea y a `d` metros tierra adentro. Y el rumbo hacia el mar."""
    p = np.array(line, float)
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    s = t * run[-1]
    at = np.array([np.interp(s, run, p[:, 0]), np.interp(s, run, p[:, 1])])
    k = min(int(np.searchsorted(run, s, "right")) - 1, len(p) - 2)
    u = (p[k + 1] - p[k]) / np.linalg.norm(p[k + 1] - p[k])
    n = np.array([-u[1], u[0]])
    return at + n * d, float(np.degrees(np.arctan2(-n[1], -n[0])))


def harbour(crowd):
    """Las dos calas: barcos varados, redes, mercancías y gente. Y los que navegan."""
    rng, west, east = crowd.rng, P.COVES["oeste"], P.COVES["este"]
    ground = lambda q: float(crowd.relief.height(*q))  # noqa: E731
    for t, d, kind, piece, lift in ((0.44, 15.5, "varado-largo", "barcos", 0.66), (0.60, 7.0, "varada-a", "barcos", 0.30), (0.655, 6.4, "varada-b", "barcos", 0.30), (0.27, 7.2, "varada-b", "barcos", 0.30),
                                    (0.22, 6.2, "varada-a", "barcos", 0.30), (0.71, 7.6, "varada-a", "barcos", 0.30)):
        q, sea = shore(west, t, d)
        crowd.put(kind, *q, sea + rng.normal(0, 6), piece, 1, ground(q) + lift)
    for t, d, kind in ((0.45, 6.5, "varada-a"), (0.52, 7.4, "varada-b"), (0.66, 6.2, "varada-a")):
        q, sea = shore(east, t, d)
        crowd.put(kind, *q, sea + rng.normal(0, 8), "barcos", 1, ground(q) + 0.30)
    for line, spots in ((west, ((0.34, 16, "redes"), (0.37, 19, "redes"), (0.52, 20, "pergola"), (0.555, 21, "pergola"), (0.66, 15, "redes"), (0.30, 13, "redes"), (0.575, 17, "lingotes"), (0.585, 18.2, "lingotes"),
                                (0.535, 17.4, "pithos-c"), (0.545, 18.2, "pithos-c"), (0.55, 17.0, "pithos-c"), (0.562, 18.6, "pithos-c"), (0.545, 16.2, "pithos-c"), (0.60, 16.8, "canasto-b"), (0.608, 17.4, "canasto-b"),
                                (0.50, 24, "campfire"))),
                        (east, ((0.40, 14, "redes"), (0.58, 15, "redes"), (0.62, 14, "canasto-b"), (0.49, 17, "pergola")))):
        for t, d, kind in spots:
            q, sea = shore(line, t, d)
            crowd.put(kind, *q, sea + rng.normal(0, 14), "puerto", 1)
    # Una cuadrilla tira de una barca y otros trabajan en la arena.
    q, sea = shore(west, 0.60, 13.0)
    a = np.radians(sea + 180)
    for k in range(4):
        crowd.put("man-lino-pull", q[0] + 1.25 * k * np.cos(a) + 0.35 * (-1) ** k, q[1] + 1.25 * k * np.sin(a), sea + 180, "gente")
    for t, d, kind in ((0.36, 14.5, "man-work-a"), (0.385, 17.6, "man-work-b"), (0.46, 7.0, "man-lino-stand"), (0.51, 12.0, "man-ocre-stand"), (0.54, 14.8, "man-bata-stand"), (0.57, 15.6, "man-lino-stand"),
                       (0.66, 13.6, "man-work-a"), (0.32, 9.0, "man-lino-stand"), (0.56, 21.5, "man-work-b"), (0.525, 21.0, "woman-azul-stand"), (0.24, 11.0, "man-azul-stand"), (0.48, 22.0, "man-work-b")):
        crowd.put(kind, *shore(west, t, d)[0], None, "gente")
    for t, d, kind in ((0.42, 12.6, "man-work-a"), (0.56, 9.6, "man-lino-stand"), (0.6, 13.6, "man-work-b"), (0.5, 15.8, "woman-ocre-stand"), (0.36, 8, "child-a")):
        crowd.put(kind, *shore(east, t, d)[0], None, "gente")
    follow(crowd, "carga", [shore(west, t, d)[0] for t, d in ((0.45, 4.5), (0.50, 11), (0.545, 14.5), (0.62, 21), (0.70, 27))] + [P.PATHS[0][0][3], P.PATHS[0][0][2]], 4)
    crowd.walkers(9, "carga", ["man-lino-carry", "man-ocre-carry", "man-lino-carry", "woman-cesta"], "gente", side=(0.3, 0.8))
    # En el agua.
    crowd.path("cala", loop(-150, -52, 30, 112, 8, 60), 8, water=True, above=3.0)
    crowd.move("ship-flota-a", "cala", 60, 0, 0.6, "barcos", 1)
    # La flota pasa por delante del cabo, en fila, como en el friso; la acompañan delfines.
    route = loop(0, -188, 150, 33, 0, 600)[::-1]  # hacia el este por delante de la ciudad y de vuelta por mar abierto
    crowd.path("sur-mar", route[::6], 8, water=True, above=3.0)
    long = path_length(crowd.paths["sur-mar"])
    for k, kind in enumerate(("ship-flota-a", "ship-flota-a", "ship-flota-a")):
        crowd.move(kind, "sur-mar", 0.628 * long + 46 * k, (0, 5, -4)[k], 0.55, "barcos", k + 2, (1.0, 1.0, 0.94)[k])
    crowd.move("ship-vela", "sur-mar", 0.12 * long, 0, 0.7, "barcos", 5)
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(route), axis=0), axis=1))]
    leap = [(*q, max(-0.55, 0.95 * np.sin(s * 2 * np.pi / (run[-1] / 88))) - 0.12) for q, s in zip(route, run)]
    crowd.air("delfines", leap[::2], 3.0)
    for k in range(5):
        crowd.move("delfin", "delfines", 0.628 * long + 12 + 26 * k + 5 * (k % 2), (8, 10.5, -8, 9, -9.5)[k], 1.5, "barcos", k)
    crowd.path("pesca", loop(152, -78, 26, 58, -10, 40), 6, water=True)
    crowd.move("boat-pesca-a", "pesca", 20, 0, 0.55, "barcos", 1)
    crowd.move("boat-pesca-b", "pesca", 175, 0, 0.5, "barcos", 3)
    for k, (x, y, turn, kind) in enumerate(((-176, 92, 100, "boat-pesca-b"), (-128, 66, 60, "boat-pesca-a"), (132, 2, 200, "boat-pesca-b"), (-150, 104, 30, "boat-pesca-a"), (-116, 84, 110, "boat-pesca-b"))):
        moor(crowd, kind, x, y, turn, "barcos", k)


def fields(crowd):
    """Bancales, árboles, matas y rebaños."""
    bush, vines, plots = mask("monte-evidencia"), mask("vides-evidencia"), mask("huerta-evidencia")
    relief = crowd.relief
    wild = lambda x, y: bush(x, y) * (1 - 0.94 * float(relief.sample(relief.sand, x, y)))  # noqa: E731  (en la playa, casi nada)
    edge = lambda x, y: float(relief.sample(relief.fields, x, y))  # noqa: E731
    crowd.grow(1000, ["vine-a", "vine-b"], "campos", vines, 1.55, scale=(0.8, 1.15), cluster=0.88, reach=3.2, clear=False)
    crowd.grow(110, ["tree-olivo-a", "tree-olivo-b", "tree-olivo-a", "tree-almendro"], "campos", lambda x, y: 0.9 * plots(x, y) + 0.25 * vines(x, y) + 0.12 * wild(x, y) * edge(x, y), 6.5, cluster=0.7, reach=13, clear=False)
    crowd.grow(34, ["tree-roble", "tree-olivo-a", "tree-higuera-a"], "campos", lambda x, y: 0.7 * wild(x, y), 8.0, cluster=0.55, reach=17, scale=(0.75, 1.1), clear=False)
    crowd.grow(620, ["shrub-lentisco-a", "shrub-lentisco-b", "shrub-tomillo-a", "shrub-tomillo-b"], "cabo", wild, 2.0, cluster=0.72, reach=6.5, scale=(0.6, 1.2), clear=False)
    crowd.grow(1800, ["grass-seca-a", "grass-seca-b"], "cabo", lambda x, y: 0.8 * wild(x, y) + 0.12 * edge(x, y), 0.9, cluster=0.8, reach=4.5, scale=(0.7, 1.3), clear=False)
    # Higueras y parras en los patios y en los huecos de la ciudad.
    rng = np.random.default_rng(9)
    done = 0
    for x, y in rng.uniform((-90, -90), (92, 250), (2600, 2)):
        if done >= 34:
            break
        h = float(relief.height(x, y))
        if relief.sample(relief.town, x, y) > 0.6 and relief.sample(relief.paved, x, y) > 1.8 and all(abs(crowd.floor(x + a, y + b) - h) < 0.4 for a, b in ((0, 0), (1.1, 0), (-1.1, 0), (0, 1.1), (0, -1.1))):
            crowd.put(["tree-higuera-a", "tree-higuera-b", "tree-olivo-b", "tree-almendro"][done % 4], x, y, None, "campos", rng.uniform(0.62, 0.85), h - 0.1)
            done += 1
    for (x0, y0), n, kinds in (((-196, 168), 22, ["sheep", "sheep-parda", "goat-clara"]), ((178, 96), 20, ["goat", "goat-parda", "goat-clara", "sheep"]), ((-30, -104), 9, ["goat-parda", "goat-clara"])):
        crowd.spread(n, ((x0 - 13, y0 - 10), (x0 + 13, y0 + 10)), kinds, "animales", gap=1.7, tint=1.0)
        crowd.put("man-lino-staff", x0 + 9, y0 - 7, None, "gente")
    for k in range(4):  # cerdos en un corral junto a la última casa
        crowd.put("cerdo", 90 + 1.6 * k, 78 - 1.1 * (k % 2), None, "animales")


def town(crowd, here, z):
    """Cosas en las puertas de las casas supuestas, el taller y los humos."""
    rng = np.random.default_rng(31)
    doors = [q for q in found.PROPS if q[0].startswith("puerta") and q[5] == "ciudad" and q[3] - float(crowd.relief.height(q[1], q[2])) < 1]
    for kind, x, y, h, turn, piece, _ in doors:
        a = np.radians(turn)
        n, t = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
        pick = rng.random()
        for side in (-1, 1):
            p = np.array([x, y]) + n * 0.42 + t * side * rng.uniform(1.15, 1.5)
            if crowd.clear(*p) and crowd.clear(*(p + n * 0.5)) and rng.random() < 0.42:
                what = str(rng.choice(["pithos-c", "pithos-b", "canasto-a", "lenero", "poyo"]))
                crowd.put(what, *p, turn if what == "poyo" else turn + 90 if what == "lenero" else None, "ciudad", rng.uniform(0.7, 0.9))
        if pick < 0.2 and crowd.clear(*(np.array([x, y]) + n * 1.9)):
            crowd.put(f"lona-{'abc'[rng.integers(3)]}", x, y, turn, "ciudad", (0.8, 0.85, 1), float(crowd.relief.height(*(np.array([x, y]) + n))) - 0.02, probe=facing(turn, 1.0, 2.6))
    for kind, x, y, turn in (("man-work-a", -0.2, -0.45, 100), ("man-lino-stand", 0.6, 0.1, 30), ("man-work-b", 2.55, -0.25, 150), ("man-ocre-stand", -2.6, -1.4, 40)):
        crowd.put(kind, *here(x, y), turn + 8, "gente", 1, z)
    for kind, x, y in (("lingotes", -2.4, 1.6), ("pithos-c", -3.2, 2.2), ("pithos-c", -2.6, 2.4), ("lingotes", 2.6, -1.6)):
        crowd.put(kind, *here(x, y), None, "taller", 0.9, z)
    x, y = here(1.5, 1.1)
    crowd.emit("smoke", (x, y, z + 1.4), "taller", size=0.7, height=17, wind=[-0.35, -0.55], amount=1.0, color="#8d867e")
    x, y = here(1.5, 0.2)
    crowd.emit("fire", (x, y, z + 0.15), "taller", size=0.4, height=0.55, light=6)
    # Cocinas encendidas aquí y allá, y una hoguera en la playa.
    tops = [q for q in found.ROOFS if q[3] == "ciudad"]
    for k in np.linspace(3, len(tops) - 4, 7).astype(int):
        area, _, top, _ = tops[k]
        crowd.emit("smoke", (*np.mean(area, 0), top + 0.3), "ciudad", size=0.55, height=float(rng.uniform(9, 15)), wind=[-0.35, -0.55], amount=0.55, color="#b9b4ab")
    q, _ = shore(P.COVES["oeste"], 0.50, 24)
    crowd.emit("smoke", (*q, float(crowd.relief.height(*q)) + 0.3), "puerto", size=0.5, height=9, wind=[-0.35, -0.55], amount=0.6, color="#b3aca2")
    crowd.emit("fire", (*q, float(crowd.relief.height(*q)) + 0.12), "puerto", size=0.5, height=0.5, light=5)


def birds(crowd):
    for name, (x, y), r, z, n in (("gaviotas", (-150, 70), (46, 34), 24, 6), ("gaviotas-sur", (20, -150), (70, 30), 19, 5)):
        ring = loop(x, y, *r, 15, 40)
        crowd.air(name, [(a, b, z + 5 * np.sin(k / 40 * 4 * np.pi)) for k, (a, b) in enumerate(ring)])
        for k in range(n):
            crowd.move("gull", name, 42 * k + 11 * (k % 3), 7 * (-1) ** k, 6.5, "mar", k)


def city(crowd, here, z):
    pinned(crowd, found.PROPS)
    indoors(crowd)
    roofs(crowd)
    streets(crowd)
    harbour(crowd)
    town(crowd, here, z)
    fields(crowd)
    birds(crowd)
