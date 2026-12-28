"""Reparte la ciudad de Platón: qué hay en cada solar de los anillos y dónde va cada manzana de las casas de fuera.

Platón da los anillos, sus anchos y qué cosas había en ellos. El reparto es nuestro. Se calcula una sola vez, con
`relief.py`, y se guarda en `data/atlantida/trazado.json`: lo leen el suelo pintado (`textures.py`) y Blender
(`ciudad.py`), y así las calles pintadas pasan justo entre las casas.

Un solar o una manzana es un rectángulo: `x`, `y`, giro en grados, ancho, fondo y el modelo que lo llena. Los modelos
tienen la entrada hacia -y.
"""

import json
from math import atan2, cos, degrees, hypot, pi, radians, sin

import numpy as np

import plan as P

# Ancho y fondo de cada modelo, en metros. Se estiran algo para que no haya dos iguales.
LOTS = {name: (100.0, 140.0) for name in (
    "templo", "tolos", "jardin", "huerto", "gimnasio", "caballos", "cuartel", "cuartel-patio", "casonas", "plaza", "estanque", "bosquete")}
BLOCKS = {"grande": (84.0, 58.0, 3), "mediana": (58.0, 44.0, 3), "chica": (40.0, 30.0, 3), "casas": (22.0, 15.0, 3)}  # y cuántas distintas hay

# Hileras de solares: radio de dentro y de fuera, y a qué lado miran las entradas.
ROWS = {
    "dentro-a": (664.0, 819.0, "out"), "dentro-b": (837.0, 987.0, "in"),
    "fuera-a": (1403.0, 1559.0, "in"), "fuera-b": (1771.0, 1913.0, "in"),
}
GUARD = ("cuartel", "cuartel-patio", "casonas")
# Lo que se ve al llegar y al tocar cada pieza se elige a mano: rumbo del centro del solar y modelo.
CHOSEN = {
    "dentro-a": [(151.2, "templo"), (160.1, "cuartel-patio"), (169, "plaza"), (177.9, "tolos"), (186.8, "jardin"), (195.7, "gimnasio"), (204.6, "templo"), (213.5, "huerto")],
    "dentro-b": [(163.4, "jardin"), (170.6, "templo"), (177.8, "gimnasio"), (185, "estanque"), (192.2, "templo"), (199.4, "jardin"), (206.6, "cuartel"), (213.8, "bosquete")],
    "fuera-a": [(145.4, "templo"), (149.7, "jardin"), (154, "caballos"), (158.3, "cuartel"), (162.6, "cuartel"), (166.9, "tolos"), (171.2, "jardin"), (175.5, "gimnasio"), (179.8, "templo"), (184.1, "cuartel"), (188.4, "huerto"), (192.7, "jardin")],
    "fuera-b": [(144.4, "caballos"), (148, "cuartel-patio"), (151.6, "jardin"), (155.2, "templo"), (158.8, "bosquete"), (162.4, "cuartel"), (166, "plaza"), (169.6, "jardin"), (173.2, "cuartel"), (176.8, "cuartel"),
                (180.4, "cuartel-patio"), (184, "cuartel"), (187.6, "cuartel"), (191.2, "estanque"), (194.8, "templo"), (198.4, "casonas")],
}
USUAL = {  # lo demás, al azar: cuánto sale de cada cosa
    "dentro-a": {"templo": 3, "tolos": 1, "jardin": 4, "huerto": 1, "gimnasio": 2, "cuartel-patio": 2, "casonas": 2, "plaza": 1, "estanque": 1, "bosquete": 1},
    "dentro-b": {"templo": 3, "tolos": 1, "jardin": 3, "huerto": 1, "gimnasio": 2, "cuartel": 3, "cuartel-patio": 2, "estanque": 1, "bosquete": 2},
    "fuera-a": {"templo": 2, "tolos": 1, "jardin": 3, "huerto": 2, "gimnasio": 2, "caballos": 3, "cuartel": 4, "casonas": 1, "plaza": 1, "bosquete": 2},
    "fuera-b": {"templo": 2, "tolos": 1, "jardin": 3, "huerto": 2, "gimnasio": 1, "caballos": 3, "cuartel": 4, "cuartel-patio": 3, "casonas": 2, "bosquete": 2, "estanque": 1},
}
FRONT = 2545.0  # radio de la primera fila de edificios del puerto
QUAY = 2526.0  # hasta aquí llega el muelle despejado
RIM = P.RADIUS - 6


def gap(a, b):
    """Diferencia entre dos rumbos, de -180 a 180."""
    return (a - b + 180) % 360 - 180


def road_clear(bearing, r, half):
    """Si a ese rumbo queda libre el camino de los puentes. `half` es lo que ocupa el solar a cada lado, en metros."""
    x = r * sin(radians(gap(bearing, P.ROAD)))
    return abs(gap(bearing, P.ROAD)) > 90 or abs(x) > half + P.BRIDGE_WIDE / 2 + 7


# --- Solares de los anillos ---------------------------------------------------------------------------
def lots(rng):
    out = []
    for row, (r0, r1, face) in ROWS.items():
        middle, deep = (r0 + r1) / 2, r1 - r0
        lane = 9.0
        placed = []  # (rumbo de inicio, de fin, modelo)
        for bearing, kind in CHOSEN[row]:
            half = degrees({"fuera-a": 53, "fuera-b": 54}.get(row, 55) / middle)
            placed.append((bearing - half, bearing + half, kind))
        start, end = placed[-1][1], placed[0][0] + 360
        last, k = "", 0
        names, share = list(USUAL[row]), np.array(list(USUAL[row].values()), float)
        at = start
        while True:
            wide = rng.uniform(88, 128) if k % 5 else rng.uniform(104, 140)
            step = degrees((wide + (lane if k % 4 else 20.0)) / middle)
            if at + step > end - degrees(12 / middle):
                break
            kind = names[rng.choice(len(names), p=share / share.sum())]
            if kind == last:
                k += 1
                continue
            half = degrees(wide / 2 / middle)
            placed.append((at + step - 2 * half, at + step, kind))
            at, last, k = at + step, kind, k + 1
        for b0, b1, kind in placed:
            bearing, wide = (b0 + b1) / 2, radians(b1 - b0) * middle - 1.0
            if not road_clear(bearing, r0, wide / 2):
                continue
            eb, er = P.ELEPHANTS
            if row == "dentro-b" and abs(radians(gap(bearing, eb)) * er) < wide / 2 + 106:
                continue
            if row == "dentro-b" and abs(gap(bearing, P.QUARRY)) < 5 or row == "fuera-b" and abs(gap(bearing, P.QUARRY)) < 5:
                kind = "bosquete"
            x, y = P.polar(bearing, middle)
            # La entrada del modelo mira a -y: con giro -rumbo queda hacia el centro.
            turn = -bearing + (180 if face == "out" else 0)
            out.append({"row": row, "kind": kind, "x": x, "y": y, "turn": turn % 360, "wide": wide, "deep": deep, "flip": bool(rng.random() < 0.5), "tint": float(rng.uniform(0.93, 1.07))})
    return out


# --- Casas de fuera -----------------------------------------------------------------------------------
class City:
    """Barrios de contorno irregular, cada uno con sus calles giradas a su manera, y manzanas de tamaños distintos."""

    CELL = 2.0  # metros por casilla del plano de lo ocupado

    def __init__(self, rng):
        from scipy.spatial import cKDTree  # Blender no trae scipy, y solo hace falta al repartir

        self.rng = rng
        self.n = int(2 * P.HALF / self.CELL)
        self.used = np.zeros((self.n, self.n), bool)
        self.blocks, self.places = [], []
        self.seeds = self.sow()
        self.tree = cKDTree(self.seeds)
        self.turns, self.streets = [], []
        for x, y in self.seeds:
            bearing, r = degrees(atan2(x, y)), hypot(x, y)
            loose = 0 if r < 2650 else 42
            self.turns.append(-bearing + rng.uniform(-loose, loose))
            self.streets.append(rng.uniform(4.6, 7.2))

    def sow(self):
        """Un centro por barrio, separados al menos `near` metros."""
        rng, out = self.rng, []
        for _ in range(6000):
            r, a = rng.uniform(2520, 3060), rng.uniform(0, 2 * pi)
            p = (r * sin(a), r * cos(a))
            near = 215 if r < 2660 else 265
            if all(hypot(p[0] - q[0], p[1] - q[1]) > near for q in out):
                out.append(p)
        return np.array(out)

    def border(self, points):
        """Metros de cada punto a la calle principal más cercana, y de qué barrio es."""
        points = np.atleast_2d(points)
        far, who = self.tree.query(points, k=min(7, len(self.seeds)))
        a = self.seeds[who[:, 0]]
        best = np.full(len(points), 1e9)
        for k in range(1, who.shape[1]):
            b = self.seeds[who[:, k]]
            best = np.minimum(best, (far[:, k] ** 2 - far[:, 0] ** 2) / (2 * np.linalg.norm(b - a, axis=1)))
        return best, who[:, 0]

    def along(self, x, y):
        """Giro que sigue la calle principal más cercana."""
        _, who = self.tree.query((x, y), k=2)
        dx, dy = self.seeds[who[1]] - self.seeds[who[0]]
        return degrees(atan2(dy, dx)) + 90

    def spots(self, x, y, turn, wide, deep, more=0.0, step=5.0):
        """Puntos repartidos por un rectángulo."""
        w, d = wide / 2 + more, deep / 2 + more
        u, v = np.meshgrid(np.linspace(-w, w, max(3, int(2 * w / step) + 1)), np.linspace(-d, d, max(3, int(2 * d / step) + 1)))
        c, s = cos(radians(turn)), sin(radians(turn))
        return np.c_[(x + u * c - v * s).ravel(), (y + u * s + v * c).ravel()]

    def cells(self, points):
        j = ((points[:, 0] + P.HALF) / self.CELL).astype(int)
        i = ((P.HALF - points[:, 1]) / self.CELL).astype(int)
        return np.clip(i, 0, self.n - 1), np.clip(j, 0, self.n - 1)

    def free(self, points, house=None, margin=4.2):
        """Si ahí se puede construir: ni muelle, ni canal, ni avenida, ni otra cosa, y todo dentro del barrio `house`."""
        x, y = points.T
        r = np.hypot(x, y)
        if r.min() < QUAY + 4 or r.max() > RIM:
            return False
        if ((np.abs(x) < P.CANAL_WIDE / 2 + 31) & (y < 0)).any():
            return False
        a = radians(P.ROAD)
        along, aside = x * sin(a) + y * cos(a), x * cos(a) - y * sin(a)
        if ((np.abs(aside) < P.BRIDGE_WIDE / 2 + 7) & (along > 0)).any():
            return False
        if self.used[self.cells(points)].any():
            return False
        if house is not None:
            near, who = self.border(points)
            if (who != house).any() or near.min() < margin:
                return False
        return True

    def take(self, points):
        self.used[self.cells(points)] = True

    def place(self, x, y, turn, wide, deep, house=None, kind=None):
        """Pone una manzana del tamaño más parecido, estirada hasta llenar su sitio."""
        rng = self.rng
        if kind is None:
            size = min(BLOCKS, key=lambda k: abs(np.log(BLOCKS[k][0] / wide)) + abs(np.log(BLOCKS[k][1] / deep)))
            kind = f"{size}-{'abc'[rng.integers(BLOCKS[size][2])]}"
            base = BLOCKS[size]
        else:
            base = (wide, deep)
        self.take(self.spots(x, y, turn, wide, deep, 1.0, 1.4))
        self.blocks.append({"kind": kind, "x": x, "y": y, "turn": (turn + 180 * rng.integers(2)) % 360, "wide": wide, "deep": deep,
                            "sx": wide / base[0] * rng.choice([-1, 1]), "sy": deep / base[1], "sz": float(rng.uniform(0.86, 1.2)), "tint": float(rng.uniform(0.86, 1.08))})

    def build(self):
        self.front()
        self.landmarks()
        for house in range(len(self.seeds)):
            self.quarter(house)
        self.fill()
        return self

    def front(self):
        """La primera fila, mirando al puerto: almacenes y pórticos al sur, y casas y pórticos en lo demás."""
        rng, at = self.rng, 0.0
        while at < 360:
            south = abs(gap(at, 180)) < 34
            wide = rng.choice([64.0, 64.0, 52.0]) if south else rng.uniform(34, 60)
            step = degrees((wide + rng.uniform(7, 13)) / FRONT)
            bearing = at + step / 2
            kind = ("almacen" if rng.random() < 0.62 else "portico") if south else ("portico" if rng.random() < 0.22 else None)
            deep = 24.0 if kind else rng.uniform(26, 34)
            if kind:
                wide = 62.0 if kind == "almacen" else 54.0
            x, y = P.polar(bearing, FRONT + deep / 2 - 12)
            if self.free(self.spots(x, y, -bearing, wide, deep)):
                self.place(x, y, -bearing, wide, deep, kind=kind)
                self.blocks[-1]["turn"] = -bearing % 360  # la entrada, al agua
            at += step

    def landmarks(self):
        """Plazas, mercados, templos de barrio, teatros y parques: huecos y edificios que rompen la trama."""
        rng = self.rng
        kinds = ["mercado"] * 9 + ["templo"] * 11 + ["parque"] * 13 + ["teatro"] * 3 + ["tolos"] * 4 + ["gimnasio"] * 4 + ["estanque"] * 3
        rng.shuffle(kinds)
        size = {"mercado": (78, 62), "templo": (70, 98), "parque": (92, 70), "teatro": (96, 72), "tolos": (70, 98), "gimnasio": (74, 104), "estanque": (70, 98)}
        order = rng.permutation(len(self.seeds))
        for house in order:
            if not kinds:
                break
            kind = kinds[-1]
            wide, deep = size[kind]
            for _ in range(14):
                x, y = self.seeds[house] + rng.uniform(-60, 60, 2)
                turn = self.turns[house] + 90 * rng.integers(4)
                if self.free(self.spots(x, y, turn, wide, deep, 6), house, 8):
                    kinds.pop()
                    self.take(self.spots(x, y, turn, wide, deep, 4, 1.4))
                    self.places.append({"kind": kind, "x": x, "y": y, "turn": turn % 360, "wide": wide, "deep": deep, "flip": bool(rng.random() < 0.5), "tint": float(rng.uniform(0.93, 1.07))})
                    break

    def quarter(self, house):
        """Llena un barrio por hileras de manzanas, con callejones entre ellas."""
        rng = self.rng
        (cx, cy), turn, lane = self.seeds[house], self.turns[house], self.streets[house]
        c, s = cos(radians(turn)), sin(radians(turn))
        big = rng.uniform(0.75, 1.15)  # hay barrios de manzanas grandes y barrios menudos
        v = -230.0 + rng.uniform(0, 20)
        while v < 230:
            deep = float(np.clip(rng.choice([58, 50, 44, 34]) * big * rng.uniform(0.9, 1.12), 26, 68))
            u = -240.0 + rng.uniform(0, 30)
            while u < 240:
                wide = float(np.clip(rng.choice([84, 70, 58, 46]) * big * rng.uniform(0.86, 1.16), 30, 100))
                for w, d in ((wide, deep), (wide * 0.62, deep), (wide * 0.62, deep * 0.6), (24, 17)):
                    a, b = u + w / 2, v + d / 2
                    x, y = cx + a * c - b * s, cy + a * s + b * c
                    if self.free(self.spots(x, y, turn, w, d), house):
                        self.place(x, y, turn, w, d, house)
                        u += w + lane * rng.uniform(0.8, 1.3)
                        break
                else:
                    u += 9
            v += deep + lane * rng.uniform(0.85, 1.35)

    def fill(self):
        """Lo que queda libre: casas alineadas con las calles principales y, en los picos, casas sueltas."""
        rng = self.rng
        for tries, (w0, w1), (d0, d1), edge in ((16000, (34, 54), (22, 32), 45), (26000, (20, 28), (13, 18), 70), (22000, (13, 18), (10, 13), 90)):
            for _ in range(tries):
                r, a = rng.uniform(QUAY + 8, RIM - 5), rng.uniform(0, 2 * pi)
                x, y = r * sin(a), r * cos(a)
                near, house = self.border((x, y))
                if near[0] > edge:
                    continue
                wide, deep = rng.uniform(w0, w1), rng.uniform(d0, d1)
                turn = self.along(x, y) if near[0] < 42 else self.turns[house[0]] + 90 * rng.integers(2)
                if self.free(self.spots(x, y, turn, wide, deep, 2.0, 3.0), house[0], 4.0):
                    self.place(x, y, turn, wide, deep)


def make(seed=11):
    rng = np.random.default_rng(seed)
    city = City(rng).build()
    data = {"lots": lots(np.random.default_rng(seed + 1)), "blocks": city.blocks, "places": city.places, "seeds": city.seeds.tolist(), "streets": city.streets}
    tidy = lambda v: round(v, 3) if isinstance(v, float) else v  # noqa: E731
    for key in ("lots", "blocks", "places"):
        data[key] = [{k: tidy(v.item() if hasattr(v, "item") else v) for k, v in q.items()} for q in data[key]]
    return data


def save(path, seed=11):
    data = make(seed)
    path.write_text(json.dumps(data))
    area = lambda some: sum(q["wide"] * q["deep"] for q in some) / 1e6  # noqa: E731
    print("solares", len(data["lots"]), "manzanas", len(data["blocks"]), round(area(data["blocks"]), 2), "km2; sitios", len(data["places"]), "barrios", len(data["seeds"]))
    return data


def load(folder):
    return json.loads((folder / "trazado.json").read_text())


def corners(q, more=0.0):
    """Las cuatro esquinas de un solar o una manzana."""
    w, d = q["wide"] / 2 + more, q["deep"] / 2 + more
    c, s = cos(radians(q["turn"])), sin(radians(q["turn"]))
    return [(q["x"] + u * c - v * s, q["y"] + u * s + v * c) for u, v in ((-w, -d), (w, -d), (w, d), (-w, d))]
