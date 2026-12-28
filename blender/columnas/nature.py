"""Reparte lo vivo: matas de cada planta en su mancha, brotes, restos, piedras, animales, vapor y niebla."""

from math import cos, radians, sin, tau

import numpy as np

import plan as P
from comun.scatter import loop, mask

PIECE = {"rhynia": "rhynia", "aglao": "aglaophyton", "horneo": "horneophyton", "astero": "asteroxylon", "nothia": "suelo"}
STAND = {"rhynia": "rhynia", "aglao": "aglaophyton", "horneo": "horneophyton", "astero": "asteroxylon"}
# Dónde se acerca la gente: allí las matas llevan más detalle.
FOCUS = [*((x, y, 5.0) for x, y in P.STANDS.values()), *((x, y, 4.0) for (x, y), _ in P.CORNERS.values()), (0.5, -6.5, 6.5), (4.6, -0.4, 6.0), (-14.0, -10.5, 4.0), (-8.0, 4.0, 4.5)]
# Sitios que se miran desde el sureste, de donde llega el sol: por ahí no crece nada alto. Centro, largo y medio ancho.
VIEWS = [*((x, y, 1.15, 0.30) for x, y in P.STANDS.values()), *((x, y, 1.3, 0.36) for (x, y), _ in P.CORNERS.values()), (*P.CHUNK["at"], 0, 0), (P.SHRIMP[0], P.SHRIMP[1], 0.9, 0.3)]

SUN = (sin(radians(P.VERSIONS["evidencia"]["LIGHT"]["azimuth"])), cos(radians(P.VERSIONS["evidencia"]["LIGHT"]["azimuth"])))


EYES = [(x + 0.75 * sin(radians(140)), y + 0.75 * cos(radians(140))) for x, y in P.STANDS.values()]  # desde dónde se miran las matas
CLOSE = {"rhynia": 2, "aglao": 2, "horneo": 2, "astero": 1}  # modelos distintos de cada mata de cerca: son los que más pesan


class Sower:
    """Siembra sin que las matas se pisen y sin taparle la vista a lo que se mira de cerca."""

    def __init__(self, crowd, relief):
        self.crowd, self.relief, self.rng = crowd, relief, np.random.default_rng(7)
        self.masks = {k: mask(f"{k}-evidencia") for k in PIECE}
        self.film, self.crust, self.moist, self.beach = (mask(f"{k}-evidencia") for k in ("film", "crust", "moist", "beach"))
        self.cells = {}

    def free(self, x, y, gap):
        """Si no hay otra mata a menos de `gap`."""
        i, j = int(x // 0.5), int(y // 0.5)
        reach = int(gap // 0.5) + 1
        return all((x - a) ** 2 + (y - b) ** 2 >= max(gap, g) ** 2 * (1 if g == gap else 0.55) for p in range(-reach, reach + 1) for q in range(-reach, reach + 1) for a, b, g in self.cells.get((i + p, j + q), ()))

    def seen(self, x, y, room=0.0):
        """Si cae en el pasillo por donde se mira algo de cerca."""
        if any((x - a) ** 2 + (y - b) ** 2 < 0.95 ** 2 for a, b in EYES):
            return True
        for cx, cy, long, half in VIEWS:
            dx, dy = x - cx, y - cy
            far = np.hypot(dx, dy)
            if far < half * 0.75 + room:
                return True
            if far < long:
                turn = (np.degrees(np.arctan2(dx, dy)) - 128 + 180) % 360 - 180  # rumbo desde el que se mira
                if abs(turn) < 62:
                    return True
            along, aside = dx * SUN[0] + dy * SUN[1], abs(dx * SUN[1] - dy * SUN[0])
            if half and 0 < along < 2.1 and aside < half * 0.8 + room:  # que el sol, tan bajo, llegue hasta allí
                return True
        return False

    def put(self, kind, x, y, piece, scale=1.0, sink=0.004, gap=0.2, tint=None, z=None):
        self.cells.setdefault((int(x // 0.5), int(y // 0.5)), []).append((x, y, gap))
        z = float(self.relief.height(x, y)) if z is None else z
        self.crowd.put(kind, x, y, None, piece, scale, z - sink, tint)

    def spots(self, count, where, box=None, tries=60):
        """Sitios al azar: `where(x, y)` da la probabilidad."""
        done, r = 0, P.RADIUS - 0.35
        (x0, y0), (x1, y1) = box or ((-r, -r), (r, r))
        for _ in range(count * tries):
            if done >= count:
                return
            x, y = self.rng.uniform(x0, x1), self.rng.uniform(y0, y1)
            if np.hypot(x, y) < r and self.rng.random() < where(x, y):
                if (yield x, y):
                    done += 1


def near(x, y):
    """De 0 a 1: cuánto se acerca la gente a este sitio."""
    return max(float(np.exp(-(((x - a) ** 2 + (y - b) ** 2) / r**2))) for a, b, r in FOCUS)


def front(x, y):
    """De 0 a 1: cuánto se ve al llegar, desde el sur."""
    return float(np.exp(-(((x + 1) / 20) ** 2 + ((y + 9) / 13) ** 2)))


def plants(crowd, relief):
    sow = Sower(crowd, relief)
    rng = sow.rng
    works_top = {}

    def dry(x, y):
        return crowd.floor(x, y) < float(relief.height(x, y)) + 0.03

    # 1. Las matas que se miran de cerca: cinco o seis alrededor de cada claro, del lado contrario al sol.
    for name, stand in STAND.items():
        cx, cy = P.STANDS[stand]
        size = {"rhynia": 0.15, "aglao": 0.15, "horneo": 0.15, "astero": 0.17}[name]
        for k, (far, turn) in enumerate(((0.0, 0), (1.0, 300), (1.1, 235), (1.15, 5), (1.9, 330), (2.0, 262), (2.1, 25), (2.7, 232), (2.8, 48))[:7 if name == "astero" else 9]):
            t = radians(turn + rng.uniform(-8, 8))
            x, y = cx + far * size * sin(t), cy + far * size * cos(t)
            sow.put(f"{name}-cerca-{k % CLOSE[name]}", x, y, stand, rng.uniform(0.92, 1.06), gap=0.10)
        works_top[name] = (cx, cy)
    # Detrás de los animales, otras pocas.
    for corner, kinds in (("aracnidos", ("rhynia", "aglao", "rhynia")), ("opilion", ("astero", "rhynia", "astero")), ("ciempies", ("rhynia", "rhynia", "aglao")), ("colembolos", ("horneo", "horneo")), ("fragmento", ("aglao", "rhynia"))):
        (cx, cy), half = P.CORNERS[corner]
        for k, name in enumerate(kinds):
            t = radians((285, 345, 30)[k] + rng.uniform(-10, 10))
            far = half * rng.uniform(0.80, 1.05)
            sow.put(f"{name}-cerca-{k % CLOSE[name]}", cx + far * sin(t), cy + far * cos(t), PIECE[name], rng.uniform(0.85, 1.0), gap=0.12)

    # 2. Matas para andar entre ellas, donde la gente se acerca; 3. trozos de mata para todo lo demás.
    share = {"rhynia": 1.0, "aglao": 1.0, "horneo": 1.0, "astero": 0.8, "nothia": 0.8}
    for name, piece in PIECE.items():
        m = sow.masks[name]
        kinds = 2
        count = 0
        for x, y in (gen := sow.spots(int(176 * share[name] * (0.46 if name == "astero" else 1)), lambda x, y: 0.02 + near(x, y) ** 1.6 if m(x, y) > 0.40 else 0, tries=700)):
            ok = not sow.seen(x, y, 0.10) and sow.free(x, y, 0.17) and dry(x, y)
            if ok:
                sow.put(f"{name}-mata-{rng.integers(kinds)}", x, y, piece, (0.72 + 0.34 * m(x, y)) * rng.uniform(0.88, 1.12), gap=0.17)
                count += 1
            try:
                gen.send(ok)
            except StopIteration:
                break
        print("matas", name, count, end=" · ")
    print()
    close = [*P.STANDS.values(), *(at for at, _ in P.CORNERS.values())]  # las matas de cinta no aguantan que se las mire a un metro
    lots = {"rhynia": 760, "aglao": 640, "horneo": 700, "astero": 80, "nothia": 230}
    for name, piece in PIECE.items():
        m = sow.masks[name]
        kind = f"{name}-mata" if name == "astero" else f"{name}-lejos"
        gap = 0.34 if name == "astero" else 0.27
        count = 0
        for x, y in (gen := sow.spots(lots[name], lambda x, y: m(x, y) ** 1.5 * (0.18 + 0.82 * max(near(x, y) ** 0.6, front(x, y))), tries=400)):
            ok = not sow.seen(x, y, 0.16) and sow.free(x, y, gap) and dry(x, y) and (name == "astero" or all(np.hypot(x - a, y - b) > 1.8 for a, b in close))
            if ok:
                sow.put(f"{kind}-{rng.integers(2)}", x, y, piece, (0.66 + 0.42 * m(x, y)) * rng.uniform(0.85, 1.15), gap=gap)
                count += 1
            try:
                gen.send(ok)
            except StopIteration:
                break
        print("lejos", name, count, end=" · ")
    print()
    return sow


def bits(crowd, relief, sow):
    """Brotes, tallos muertos, piedras, nódulos de sílice, ampollas de tapete, matas petrificadas y algas."""
    rng = sow.rng
    height = lambda x, y: float(relief.height(x, y))  # noqa: E731
    cover = lambda x, y: max(m(x, y) for m in sow.masks.values())  # noqa: E731
    shore = lambda x, y: float(relief.sample(relief.shore, x, y))  # noqa: E731
    damp = lambda x, y: float(relief.sample(relief.damp, x, y))  # noqa: E731

    def many(count, where, put, tries=300):
        n = 0
        for x, y in (gen := sow.spots(count, where, tries=tries)):
            ok = all(np.hypot(x - a, y - b) > half + 0.25 for (a, b), half in P.CORNERS.values()) and np.hypot(x - P.TRACKS["at"][0], y - P.TRACKS["at"][1]) > 0.9
            if ok:
                put(x, y)
                n += 1
            try:
                gen.send(ok)
            except StopIteration:
                break
        return n

    land = lambda x, y: damp(x, y) > 0.03 and height(x, y) > 0.05  # noqa: E731
    clear = lambda x, y: crowd.floor(x, y) < height(x, y) + 0.004  # noqa: E731
    many(360, lambda x, y: (0.15 + near(x, y)) * (0.25 + cover(x, y)) * land(x, y) * clear(x, y),
         lambda x, y: crowd.put(f"brotes-{rng.integers(2)}", x, y, None, "rhynia", rng.uniform(0.7, 1.2), height(x, y) - 0.002))
    many(230, lambda x, y: (0.12 + near(x, y)) * (0.3 + cover(x, y)) * land(x, y) * clear(x, y),
         lambda x, y: crowd.put(f"restos-{rng.integers(2)}", x, y, None, "suelo", rng.uniform(0.8, 1.3), height(x, y) + 0.001))
    # Delante de cada mata que se mira de cerca, donde no crece nada alto, el suelo va más vestido.
    for cx, cy in P.STANDS.values():
        for k in range(34):
            turn, far = radians(140 + rng.uniform(-80, 80)), rng.uniform(0.10, 1.25)
            x, y = cx + far * sin(turn), cy + far * cos(turn)
            if land(x, y) and clear(x, y):
                name, lift, size = ("brotes", -0.002, (0.55, 0.95)) if k % 3 else ("restos", 0.001, (0.5, 0.9))
                crowd.put(f"{name}-{rng.integers(2)}", x, y, None, "rhynia" if k % 3 else "suelo", rng.uniform(*size), height(x, y) + lift)
    # Piedras: en la barra, en las orillas del río y alguna en el agua baja.
    def stony(x, y):
        s, z = shore(x, y), height(x, y)
        bar = float(relief.sample(relief.bar, x, y)) < 1.35
        return 0.0 if not clear(x, y) else 0.6 if bar and z > -0.03 else 0.5 if -0.5 < s < 1.0 and sow.beach(x, y) > 0.4 and z > -0.10 else 0.0
    many(330, stony, lambda x, y: crowd.put(f"piedra-{rng.integers(2)}", x, y, None, "rio", float(rng.choice([0.22, 0.35, 0.5, 0.8, 1.3, 2.0], p=[0.28, 0.28, 0.20, 0.13, 0.08, 0.03])) * rng.uniform(0.8, 1.2), height(x, y) - 0.004))
    # Sílice: nódulos en la costra y matas que ya petrificó el agua, en su borde.
    crust = sow.crust
    many(70, lambda x, y: (crust(x, y) > 0.6) * land(x, y), lambda x, y: crowd.put(f"nodulo-{rng.integers(2)}", x, y, None, "silice", rng.uniform(0.8, 1.8), height(x, y) - 0.003), 900)
    many(70, lambda x, y: (0.12 < crust(x, y) < 0.8) * land(x, y), lambda x, y: crowd.put(f"petrea-{rng.integers(2)}", x, y, None, "silice", rng.uniform(0.6, 1.05), height(x, y) - 0.006), 1500)
    # Tapete: ampollas a los lados del arroyo.
    many(95, lambda x, y: (0.30 < float(relief.sample(relief.creek, x, y)) < 0.95) * land(x, y), lambda x, y: crowd.put(f"ampolla-{rng.integers(2)}", x, y, None, "tapete", rng.uniform(0.7, 1.4), height(x, y) - 0.003), 1500)
    # Algas que asoman en la charca, a grupos.
    level = P.POND["level"]
    (px, py), (rx, ry) = P.POND["at"], P.POND["half"]
    beds = [(px + rx * a, py + ry * b) for a, b in ((0.62, -0.30), (0.35, 0.55), (-0.15, -0.62), (0.80, 0.25), (-0.6, 0.35))]
    many(75, lambda x, y: 0.35 < float(relief.sample(relief.pond, x, y)) < 0.95 and min(np.hypot(x - a, y - b) for a, b in beds) < 0.95,
         lambda x, y: crowd.put(f"alga-{rng.integers(2)}", x, y, None, "laguna", rng.uniform(0.8, 1.3), level), 2500)


def animals(crowd, relief):
    """Los que se mueven, en vueltas de un palmo. Los quietos son obras, con su sombra (`works.corners`)."""
    def walk(kind, corner, off, size, speed, piece, count=1, turn=30, start=0.0, long=0.0):
        (cx, cy), _ = P.CORNERS[corner]
        name = f"{piece}-{len(crowd.paths)}"
        crowd.path(name, loop(cx + off[0], cy + off[1], size[0], size[1], turn, 60), step=0.02, above=0.01)
        if long:  # un cuerpo largo va apoyado en lo más alto de lo que pisa, no en lo que tiene debajo del centro
            line = crowd.paths[name]
            z, gap = line[:, 2], np.linalg.norm(np.diff(line[:, :2], axis=0), axis=1).mean()
            k = int(np.ceil(long / 2 / gap))
            top = np.max([np.roll(z, q) for q in range(-k, k + 1)], 0)
            line[:, 2] = np.convolve(np.r_[top[-2:], top, top[:2]], np.ones(5) / 5, "valid") + 0.0008
        whole = np.pi * (size[0] + size[1])
        for k in range(count):
            crowd.move(kind, name, start + whole * k / count + 0.13 * whole * (k % 2), 0.0, speed * (1 + 0.12 * (k % 3)), piece, phase=1.7 * k)

    walk("aracnido", "aracnidos", (0.060, -0.012), (0.044, 0.024), 0.013, "aracnidos", 2, 20)
    walk("aracnido", "aracnidos", (-0.11, 0.07), (0.045, 0.030), 0.013, "aracnidos", 1, 70)
    walk("opilion-anda", "opilion", (0.09, 0.04), (0.080, 0.045), 0.040, "opilion", 1, 120)
    walk("ciempies", "ciempies", (0.11, 0.05), (0.070, 0.038), 0.026, "ciempies", 1, 15, long=0.035)
    walk("colembolo", "colembolos", (0.012, -0.004), (0.011, 0.007), 0.0010, "colembolos", 4, 10)
    walk("colembolo", "colembolos", (-0.016, 0.010), (0.014, 0.006), 0.0012, "colembolos", 3, 65)
    walk("acaro", "colembolos", (0.002, 0.012), (0.007, 0.004), 0.0004, "colembolos", 2, 100)
    (x, y), level = P.SHRIMP, P.POND["level"]
    for k in range(4):
        name = f"camarones-{k}"
        ring = loop(x + 0.030 * cos(k * 1.9), y + 0.030 * sin(k * 1.9), 0.024 + 0.004 * k, 0.014, 40 * k, 40)
        crowd.air(name, [(a, b, level + 0.0004) for a, b in ring], step=0.02, above=0.01)
        for q in range(3 if k < 2 else 2):
            crowd.move("camaron", name, 0.045 * q + 0.01 * k, 0.0, 0.009 * (1 + 0.15 * q), "camarones", phase=q * 2.1 + k)
    # Dos que no se van de donde se mira: dan vueltas de un centímetro.
    crowd.air("camarones-cerca", [(a, b, level + 0.0004) for a, b in loop(x, y, 0.0062, 0.0034, 25, 40)], step=0.02, above=0.01)
    for q in range(2):
        crowd.move("camaron", "camarones-cerca", 0.0155 * q, 0.0, 0.0030, "camarones", phase=2.1 * q)


def air(crowd):
    """Vapor de la fuente y del arroyo tibio, niebla a ras de suelo y aire húmedo al fondo."""
    (x, y), level = P.SPRING["at"], P.SPRING["level"]
    wind = (0.38, 0.16)
    for dx, dy, size, high, amount in ((0.2, -0.1, 2.3, 9.5, 0.55), (-1.4, 0.9, 1.7, 7.0, 0.45), (1.3, -1.2, 1.5, 6.0, 0.45), (0.7, 1.6, 1.4, 5.0, 0.40)):
        crowd.emit("steam", (x + dx, y + dy, level), "vapor", size=size, height=high, wind=wind, amount=amount)
    for a, b, h, size, high in ((-16.6, 16.4, 1.35, 0.9, 4.5), (-13.9, 13.3, 1.05, 0.8, 3.6), (-12.6, 10.2, 0.85, 0.7, 2.8)):
        crowd.emit("steam", (a, b, h), "vapor", size=size, height=high, wind=wind, amount=0.35)
    crowd.emit("mist", (x, y, level), "vapor", size=6.5, height=1.1, wind=wind, amount=0.55)
    (a, b), h = P.POND["at"], P.POND["level"]
    crowd.emit("mist", (a, b, h), None, size=8, height=0.8, wind=(0.3, 0.1), amount=0.45)
    # Sobre el río y la llanura, bancos bajos y anchos; al fondo, aire cargado que separa las columnas del negro.
    for a, b, size, high, amount in ((-24, -26, 13, 0.9, 0.45), (-4, -22.8, 11, 0.7, 0.35), (15, -12.5, 11, 0.8, 0.40), (31, 6, 13, 1.0, 0.45),
                                     (2, 2, 24, 1.3, 0.28), (-24, 27, 13, 5.0, 0.24), (0, 33, 14, 5.5, 0.26), (24, 25, 13, 5.0, 0.24)):
        crowd.emit("mist", (a, b, 0.3), None, size=size, height=high, wind=(0.3, 0.1), amount=amount)
