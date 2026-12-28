"""Reparto de gente, animales, plantas y material suelto en los dos relatos, y los recorridos de lo que se mueve."""

from math import cos, hypot, pi, radians, sin

import numpy as np

import life as own  # noqa: F401  (da de alta los modelos de Babel)
import plan as P
import sitio
from comun.scatter import Crowd, loop, mask

WORKERS = ["man-ocre-work", "man-rojo-work", "man-crudo-work", "man-peon"]
WALKERS = ["man-rojo-walk", "man-ocre-walk", "man-crudo-walk", "woman-anda"]
LOADED = ["man-ladrillo-carry", "man-ladrillo-b", "man-cesto", "man-cesto-b"]
WIND = (0.42, -0.34)  # del noroeste, como casi siempre en esa llanura


ALIKE = {"man-quieto": ["man-quieto", "man-quieto-b", "man-quieto-b", "man-quieto-c"], "woman-agua": ["woman-agua", "woman-agua-b", "woman-agua-c"]}


def vary(crowd):
    """Que quienes hacen lo mismo no vayan todos vestidos igual."""
    rng = np.random.default_rng(77)
    for who in (*crowd.items, *crowd.movers):
        if who["kind"] in ALIKE:
            who["kind"] = str(rng.choice(ALIKE[who["kind"]]))
    return crowd


def length(crowd, path):
    return float(np.linalg.norm(np.diff(crowd.paths[path][:, :2], axis=0), axis=1).sum())


def file(crowd, count, path, kinds, piece, speed=0.8, side=1.1, spread=0.35, start=0.0, end=None):
    """Una fila que avanza en un solo sentido: unos van pegados, en grupos, y otros sueltos."""
    size = (end or length(crowd, path)) - start
    rng = crowd.rng
    tight = min(1.3, 0.6 * size / count)
    loose = rng.gamma(0.62, 1.0, count)
    at = start + np.cumsum(tight + loose * (size - tight * count) / loose.sum()) - rng.uniform(0, tight)
    for s in at:
        crowd.move(rng.choice(kinds), path, float(min(s, start + size - 0.1)), side + rng.normal(0, spread), speed * rng.uniform(0.97, 1.03), piece, rng.uniform(0, 6.28), rng.uniform(0.88, 1.1))


def litter(crowd, spots, piece, kinds=("cascotes", "cascotes-b", "cestos")):
    """Lo que queda por el suelo de una obra: (centro, radio de dentro, de fuera, cuántos)."""
    rng = crowd.rng
    for (cx, cy), near, far, count in spots:
        done = tried = 0
        while done < count and tried < count * 12:
            tried += 1
            a, r = rng.uniform(0, 2 * pi), rng.uniform(near, far)
            x, y = cx + r * cos(a), cy + r * sin(a)
            if crowd.clear(x, y):
                crowd.put(rng.choice(kinds), x, y, None, piece, rng.uniform(0.85, 1.15))
                done += 1


# --- Lo que tienen en común los dos relatos ---------------------------------------------------------------
def banks(crowd, relief, version, piece="palmeras", palms=340, reeds=900, bushes=520, tufts=700, keep=None):
    """Palmeras, cañas y matorral junto al río y en los cauces viejos."""
    lush, grass = mask(f"lush-{version}"), mask(f"grass-{version}")
    out = lambda x, y: -float(relief.sample(relief.river, x, y))  # noqa: E731  (metros desde la orilla)
    dry = lambda x, y: float(relief.height(x, y)) > P.WATER + 0.9  # noqa: E731  (ni en el agua ni en el fondo de las zanjas)
    free = keep or (lambda x, y: True)
    crowd.grow(palms, ["palm-a", "palm-b", "palm-c"], piece, lambda x, y: free(x, y) and out(x, y) > 9 and lush(x, y) > 0.35 and dry(x, y), 5.4, cluster=0.66, reach=17, scale=(0.74, 1.2), clear=True)
    crowd.grow(reeds, ["reed-a", "reed-b"], piece, lambda x, y: free(x, y) and -2.4 < out(x, y) < 5.5, 1.5, cluster=0.88, reach=4.5, scale=(0.75, 1.25), sink=0.05, clear=False)
    # Junto a la obra, donde se mira de cerca, la orilla va más tupida.
    crowd.grow(int(reeds * 0.45), ["reed-a", "reed-b"], piece, lambda x, y: free(x, y) and -2.2 < out(x, y) < 4.0, 1.3, area=((-330, -330), (60, 260)), cluster=0.92, reach=3.4, scale=(0.7, 1.2), sink=0.05, clear=False)
    crowd.grow(tufts, ["grass-a", "grass-b"], piece, lambda x, y: free(x, y) and out(x, y) > 3 and 1.3 * grass(x, y), 1.1, area=((-330, -430), (470, 330)), cluster=0.72, reach=6, scale=(0.6, 1.3), sink=0.02, clear=True)
    # Y por toda la vega, matas sueltas: de cerca, el pasto no puede ser solo color.
    crowd.grow(int(tufts * 1.3), ["grass-a", "grass-b"], piece, lambda x, y: free(x, y) and out(x, y) > 3 and 1.2 * lush(x, y) + 0.5 * grass(x, y), 1.6, cluster=0.86, reach=5, scale=(0.9, 1.9), sink=0.02, clear=True)
    crowd.grow(bushes, ["shrub-a", "shrub-b"], piece, lambda x, y: free(x, y) and out(x, y) > 6 and max(lush(x, y), 0.55 * grass(x, y)) > 0.32 and dry(x, y), 3.0, cluster=0.6, reach=12, scale=(0.6, 1.5), clear=True)


def river_line(shift=0.0):
    """El eje del río, de norte a sur, corrido `shift` metros hacia el este."""
    y = np.linspace(1090, -1090, 60)
    order = np.argsort(P.RIVER_Y)
    west, east = (np.interp(y, np.array(P.RIVER_Y)[order], np.array(q)[order]) for q in (P.RIVER_W, P.RIVER_E))
    mid = (west + east) / 2 + shift
    keep = np.hypot(mid, y) < P.RADIUS - 12
    return list(zip(mid[keep], y[keep]))


def boats(crowd, piece, each=5):
    rng = crowd.rng
    crowd.path("rio", river_line(-6), 14, water=True)
    crowd.path("rio-b", river_line(18), 14, water=True)
    for path, side in (("rio", 14), ("rio-b", -20)):
        for k in range(each):
            crowd.move(rng.choice(["boat-guffa", "boat-guffa-b", "boat-guffa-c", "boat-cana"]), path, 2200 / each * k + rng.uniform(0, 300), side + rng.normal(0, 6), 0.85 * rng.uniform(0.85, 1.15), piece, rng.uniform(0, 6))


def stokers(crowd, centres, spots, crew, piece):
    """Humo, fuego y gente de los hornos."""
    rng = crowd.rng
    for x, y, z in spots["humo"]:
        crowd.emit("smoke", (x, y, z - 0.6), piece, size=8.5, height=74, wind=WIND, amount=1.05, color="#6b6158")
    for k, (x, y, z) in enumerate(spots["fuego"]):
        crowd.emit("fire", (x, y, z), piece, size=0.8, height=1.1, light=9 if k % 2 == 0 else 0)
    for x, y in centres:
        for side in (-1, 1):
            for _ in range(rng.integers(1, 3)):
                q = sitio.turn((x, y), rng.uniform(-5, 5), side * rng.uniform(4.4, 6.4))
                crowd.put(rng.choice([*WORKERS, "man-pala", "man-quieto"]), *q, P.TURN - 90 * side + rng.normal(0, 25), crew)
        if rng.random() < 0.8:
            q = sitio.turn((x, y), rng.uniform(-3, 3), 8.6 * rng.choice([-1, 1]))
            crowd.put("broza", *q, None, piece, rng.uniform(0.8, 1.2))
    for x, y, z, turn in spots["abre"]:
        for _ in range(7):
            q = sitio.turn((x, y), rng.uniform(1, 8), rng.uniform(-6, 6), turn)
            stack = rng.random() < 0.5
            crowd.put("pila-cocida" if stack else rng.choice(WORKERS), *q, None, piece if stack else crew)


def piles(crowd, at, rows, cols, piece, turn=0.0, gap=0.18):
    """Ladrillo cocido apilado en filas, a mano: ni derechas del todo ni completas."""
    rng = crowd.rng
    for row in range(rows):
        for k in range(cols):
            if rng.random() > gap:
                q = sitio.turn(at, k * 2.6 + rng.normal(0, 0.12), row * 3.4 + rng.normal(0, 0.12), P.TURN + turn)
                crowd.put("pila-cocida", *q, P.TURN + turn + 90 + rng.normal(0, 3), piece, (1, 1, rng.uniform(0.7, 1.35)))


def moulders(crowd, free, fields, crew, piece):
    """Las eras: quien moldea, quien da la vuelta a los ladrillos, sombrajos y pilas de adobe ya seco."""
    rng = crowd.rng
    for k, (x, y, z) in enumerate(free):
        crowd.put("frescos", x, y, P.TURN + rng.normal(0, 3), piece, z=z)
        if k % 2 == 0:
            q = sitio.turn((x, y), 2.2, 0.3)
            crowd.put(rng.choice(WORKERS), *q, P.TURN + 180 + rng.normal(0, 12), crew, z=z)
    for (cx, cy), wide, deep in fields:
        for _ in range(5):
            q = sitio.turn((cx, cy), rng.uniform(-wide / 2, wide / 2), rng.choice([-1, 1]) * (deep / 2 + 1.6))
            crowd.put(rng.choice([*WORKERS, "man-capataz", "man-quieto"]), *q, None, crew)
        q = sitio.turn((cx, cy), wide / 2 + 4.4, rng.uniform(-deep / 3, deep / 3))
        crowd.put("sombrajo", *q, P.TURN + 90, piece)
        for _ in range(3):
            crowd.put(rng.choice(["man-sentado", "woman-sentada", "jars"]), q[0] + rng.uniform(-1.5, 1.5), q[1] + rng.uniform(-1.2, 1.2), None, crew, top=2.0)
        for j in range(4):
            crowd.put("pila-cruda", *sitio.turn((cx, cy), -wide / 2 + 6 + j * 3.4, deep / 2 + 3.4), P.TURN + rng.normal(0, 4), piece)


def treaders(crowd, spots, crew, piece):
    """Los pisaderos: se amasa el barro con paja y agua, con los pies."""
    rng = crowd.rng
    for x, y, r, z in spots:
        for k in range(rng.integers(4, 7)):
            a, q = rng.uniform(0, 2 * pi), r * rng.uniform(0.15, 0.78)
            crowd.put(rng.choice(["man-peon", "man-pala", "man-crudo-work"]), x + q * cos(a), y + q * sin(a), None, crew, z=z - 0.12)
        for k in range(3):
            a = rng.uniform(0, 2 * pi)
            crowd.put(["paja", "jars", "woman-agua"][k], x + (r + 2.6) * cos(a), y + (r + 2.6) * sin(a), None, piece if k < 2 else crew, 0.8 if k == 0 else 1.0)


def diggers(crowd, crew):
    """Los que sacan barro de las zanjas: en los bancos secos, sin meterse en el agua del fondo."""
    rng = crowd.rng
    for x, y in P.PITS:
        done = 0
        for _ in range(60):
            a, r = rng.uniform(0, 2 * pi), rng.uniform(2, 16)
            q = x + r * cos(a), y + r * sin(a) * 0.8
            if P.WATER + 0.12 < float(crowd.relief.height(*q)) < -0.35 and done < 6:
                crowd.put("man-pala", *q, None, crew)
                done += 1
        for _ in range(3):
            a = rng.uniform(0, 2 * pi)
            crowd.put(rng.choice(["man-cesto", "man-cesto-b", "man-capataz"]), x + 17 * cos(a), y + 15 * sin(a), None, crew)


def loading(crowd, at, turn, crew, goods, mats, tar):
    """La carga, a los dos lados de donde se empieza a subir: sombra, agua, material a medio repartir y quien espera.

    `at` pasa de metros a lo ancho y a lo hondo, contados desde el pie de la subida, a metros al este y al norte.
    """
    rng = crowd.rng

    def group(kinds, u, v, wide, deep, count, piece, scale=(0.9, 1.1), way=None):
        for _ in range(count):
            q = at(u + rng.uniform(-wide, wide), v + rng.uniform(-deep, deep))
            if crowd.clear(*q, 0.4):
                crowd.put(rng.choice(kinds), *q, None if way is None else turn + way + rng.normal(0, 9), piece, rng.uniform(*scale))

    for u, v in ((17.5, 9.0), (-19.0, 6.0), (31.0, 20.0)):
        crowd.put("sombrajo", *at(u, v), turn + rng.normal(0, 7), goods)
        for k in range(6):
            kind = ["jars", "man-sentado", "woman-sentada", "man-sentado", "jars", "woman-agua"][k]
            crowd.put(kind, *at(u + rng.uniform(-1.7, 1.7), v + rng.uniform(-1.3, 1.3)), None, goods if kind == "jars" else crew, 0.8 if kind == "jars" else 1.0, top=1.5)
    for row in range(3):  # lo que ya se contó para subir
        for k in range(6 - row):
            crowd.put("pila-cocida", *at(9.5 + 2.5 * k + rng.normal(0, 0.15), 25.0 + 3.1 * row + rng.normal(0, 0.15)), turn + 90 + rng.normal(0, 4), goods, (1, 1, rng.uniform(0.5, 1.25)))
    group(["esteras", "canas"], -13.0, 24.0, 5.5, 5.0, 11, mats, (0.85, 1.05), 84)
    group(["cestos"], 11.0, 12.0, 6.0, 7.0, 9, goods)
    group(["cestos", "cestos", "broza"], -11.0, 12.0, 5.0, 6.0, 7, goods)
    group(["cascotes", "cascotes-b"], 0.0, 10.0, 34.0, 22.0, 26, goods, (0.7, 1.2))
    group(["paja-suelta"], 0.0, 4.0, 26.0, 14.0, 12, goods, (0.8, 1.4))
    group(["mancha-a", "mancha-b", "mancha-c"], -8.0, 8.0, 7.0, 12.0, 20, tar, (0.16, 0.6))
    group(["man-capataz", "man-quieto", "woman-agua", "man-quieto", "man-quieto"], 0.0, -4.0, 17.0, 8.0, 14, crew)
    group([*WORKERS, "man-quieto"], 15.0, 21.0, 9.0, 6.0, 8, crew)
    group([*WORKERS, "man-quieto"], -15.0, 21.0, 8.0, 6.0, 6, crew)
    group(["donkey"], 23.0, -1.0, 4.0, 3.5, 5, goods, (0.95, 1.05))
    crowd.put("cart-ladrillo", *at(19.0, 17.0), turn + 196, goods)


def stains(crowd, here, piece, kiln):
    """Lo que se derrama: betún por el camino y al pie de los calderos, charcos en los pisaderos, paja y ceniza."""
    rng = crowd.rng
    tar = ["mancha-a", "mancha-b", "mancha-c"]

    def drop(kind, x, y, of, low, high):
        if crowd.clear(x, y, 0.3):
            crowd.put(kind, x, y, None, of, rng.uniform(low, high))

    line = np.array(here["ways"]["betun"])
    for _ in range(64):
        k, q = rng.integers(len(line) - 1), rng.uniform()
        x, y = line[k] * (1 - q) + line[k + 1] * q + rng.normal(0, 2.4, 2)
        drop(rng.choice(tar), x, y, here["tar"], 0.18, 0.75)
    for x, y in here["pots"]:
        for _ in range(4):
            a, r = rng.uniform(0, 2 * pi), rng.uniform(1.0, 4.2)
            drop(rng.choice(tar), x + r * cos(a), y + r * sin(a), here["tar"], 0.3, 1.2)
    for x, y in here["bitumen"]:
        for _ in range(5):
            a, r = rng.uniform(0, 2 * pi), rng.uniform(4.6, 8.0)
            drop(rng.choice(tar), x + r * cos(a), y + r * sin(a), here["tar"], 0.4, 1.3)
    for x, y, r in here["mud"]:
        for _ in range(7):
            a, q = rng.uniform(0, 2 * pi), r * rng.uniform(1.45, 2.5)
            drop(rng.choice(["charco-a", "charco-b", "charco-c"]), x + q * cos(a), y + q * sin(a), piece, 0.35, 1.3)
    for x, y in here["straw"]:
        for _ in range(5):
            a, q = rng.uniform(0, 2 * pi), rng.uniform(2.6, 6.5)
            drop("paja-suelta", x + q * cos(a), y + q * sin(a), piece, 0.8, 1.3)
    for x, y in [*here["kilns"], *here["spent"]]:
        for _ in range(3):
            drop("ceniza", *sitio.turn((x, y), rng.uniform(-6, 6), rng.choice([-1, 1]) * rng.uniform(4.0, 9.5)), kiln, 0.4, 1.2)


def pitchmen(crowd, relief, crew, pits, boat, cane, here):
    """El betún: calderos al fuego, fosas, cañas descargadas y barcas amarradas."""
    rng = crowd.rng
    for k, (x, y) in enumerate(here["pots"]):
        crowd.put("caldero", x, y, None, pits)
        crowd.emit("smoke", (x, y, float(relief.height(x, y)) + 1.4), pits, size=1.9, height=24, wind=WIND, color="#5d554d", amount=1.0)
        for _ in range(2):
            a = rng.uniform(0, 2 * pi)
            crowd.put(rng.choice(WORKERS), x + 1.7 * cos(a), y + 1.7 * sin(a), np.degrees(a) + 180, crew)
        if k % 2:
            crowd.put("broza", x + 3.4, y + 1.5, None, pits, 0.7)
    for x, y in here["bitumen"]:
        for _ in range(2):
            a = rng.uniform(0, 2 * pi)
            crowd.put(rng.choice(["man-pala", "man-cesto"]), x + 5.0 * cos(a), y + 5.0 * sin(a), np.degrees(a) + 180, crew)
    lx, ly = P.LANDING
    for k in range(9):
        crowd.put("canas", lx + 25 + 4.4 * (k % 3) + rng.normal(0, 0.3), ly + 13 + 2.6 * (k // 3), 78 + rng.normal(0, 6), cane)
    for k in range(6):
        crowd.put("esteras", lx + 40 + 2.6 * (k % 3), ly + 14 + 2.4 * (k // 3), 80 + rng.normal(0, 8), cane)
    for dx, dy, kind, turn in ((-19, 5.5, "boat-guffa", 40), (-20, -6, "boat-guffa-b", 200), (-13.5, 14, "boat-guffa-c", 120), (-7, 22, "boat-guffa", 300), (-9, -19, "boat-cana", 104)):
        crowd.put(kind, lx + dx, ly + dy, turn, boat, z=P.WATER)


def flock(crowd, rounds, piece="palmeras", each=5, speed=8.5):
    """Bandadas que dan vueltas: (este, norte, alto, ancho, fondo)."""
    rng = crowd.rng
    for k, (x, y, z, rx, ry) in enumerate(rounds):
        name = f"aves-{k}"
        line = loop(x, y, rx, ry, 30 * k, 48)
        crowd.air(name, [(*q, z + 9 * sin(2 * pi * i / 48 * 2)) for i, q in enumerate(line)], 12)
        for j in range(each):
            crowd.move("bird", name, 26 * j + rng.uniform(0, 12), rng.normal(0, 7), speed * rng.uniform(0.94, 1.06), piece, rng.uniform(0, 6))


# --- La obra del Génesis -------------------------------------------------------------------------------------
def genesis(relief, spots, free, lots, height, mud):
    """`height` da la altura del tajo de la torre; `free`, los claros de las eras; `lots`, los solares; `mud`, los pisaderos."""
    crowd = Crowd(relief, 41)
    rng, at = crowd.rng, P.tower

    # --- Recorridos ---
    edge, foot = sitio.EDGE, P.BASE / 2 + P.STAIR["start"]
    way = sitio.WAYS
    crowd.path("hornos", [*way["hornos"], at(0, -foot + 3), at(0, -edge), at(0, -42.4), at(9, -42.1), at(26, -42.1)], 4.0)
    crowd.path("vuelta", [at(30, -42.4), at(4, -42.6), at(3.5, -edge), at(46, -edge), *way["vuelta"], sitio.LANE_END], 4.0)
    crowd.path("betun", [*way["betun"], at(-46, -edge), at(-3.5, -edge), at(-2.5, -42.6), at(-12, -42.1), at(-36, -42.1)], 4.0)
    crowd.path("orilla", way["orilla"], 5.0)
    for name in ("eras", "eras-b", "zanjas", "zanjas-b", "agua", "ciudad", "campamento", "ganado", "ribera"):
        crowd.path(name, way[name], 6.0)
    # Escalas de mano: de la primera terraza a la segunda y de la segunda a la tercera.
    rungs = [(26, -42.45, 27.1, 9.5), (-36, -42.45, 27.1, 9.5), (29, -42.45, 27.1, 9.5), (20, -37.72, 36.6, 4.2), (-22, -37.72, 36.6, 8.8), (-25, -37.72, 36.6, 8.8)]
    for k, (u, v, z, high) in enumerate(rungs):
        long = high + 0.9
        kind, scale = ("escala", long / 10.4) if long > 6 else ("escala-corta", long / 4.6)
        crowd.put(kind, *at(u, v), P.TURN + 90, "subida", scale, z, 1.0)
        reach = long * 0.24
        crowd.air(f"escala-{k}", [(*at(u, v - 0.35), z), (*at(u, v - 0.35 + reach), z + high + 0.6)], 0.4)
        for j in range(3):
            crowd.move(rng.choice(["man-cesto", "man-ladrillo-b", "man-crudo-walk"]), f"escala-{k}", reach * (j + rng.uniform(0.2, 0.7)) / 3, 0.0, 0.10, "subida", rng.uniform(0, 6))

    # --- Filas de la obra ---
    file(crowd, 86, "hornos", LOADED, "cuadrillas", 0.72, -0.9)
    file(crowd, 50, "vuelta", WALKERS, "cuadrillas", 0.95, -0.9)
    file(crowd, 38, "betun", ["man-cesto", "man-cesto-b", "man-cana", "woman-agua"], "cuadrillas", 0.72, -0.9)
    file(crowd, 16, "betun", WALKERS, "cuadrillas", -0.95, 1.2)
    file(crowd, 14, "orilla", ["man-cana", "man-cesto", "man-rojo-walk"], "cuadrillas", 0.75, -1.0)
    crowd.walkers(10, "orilla", WALKERS, "cuadrillas", 0.95, (0.8, 2.2))
    file(crowd, 30, "eras", ["man-ladrillo-b", "man-ladrillo-carry"], "cuadrillas", 0.74, -0.9)
    file(crowd, 16, "eras", WALKERS, "cuadrillas", -0.95, 1.1)
    file(crowd, 18, "eras-b", ["man-ladrillo-b", "man-cesto"], "cuadrillas", 0.74, -0.8)
    file(crowd, 16, "zanjas", ["man-cesto", "man-cesto-b"], "cuadrillas", 0.74, -0.7)
    file(crowd, 14, "zanjas-b", ["man-cesto", "man-cesto-b"], "cuadrillas", 0.74, -0.7)
    file(crowd, 14, "agua", ["woman-agua"], "cuadrillas", 0.78, -0.7)
    file(crowd, 8, "agua", ["woman-anda", "man-crudo-walk"], "cuadrillas", -0.95, 0.9)
    crowd.walkers(22, "ciudad", [*WALKERS, "man-cesto", "man-ladrillo-carry"], "cuadrillas", 0.9, (0.6, 2.0))
    crowd.walkers(14, "campamento", [*WALKERS, "woman-agua"], "cuadrillas", 0.9, (0.6, 2.0))
    for path, n in (("hornos", 3), ("ciudad", 2), ("orilla", 2)):
        size = length(crowd, path) * (0.6 if path == "hornos" else 1)
        for k in range(n):
            crowd.move("cart-ladrillo", path, size * (k + rng.uniform(0.2, 0.6)) / n, -3.4, 0.62, "ladrillos", rng.uniform(0, 6))

    # --- Lo alto de la torre ---
    top = lambda u, v: float(height(u, v))  # noqa: E731
    flat = lambda u, v, r=0.8: max(abs(top(u, v) - top(u + a, v + b)) for a, b in ((r, r), (-r, r), (r, -r), (-r, -r))) < 0.05  # noqa: E731
    placed = 0
    for _ in range(900):
        if placed >= 84:
            break
        u, v = rng.uniform(-28, 28), rng.uniform(-28, 28)
        if not flat(u, v):
            continue
        turn = P.TURN + rng.choice([0, 90, 180, 270]) + rng.normal(0, 14)
        roll = rng.random()
        kind, piece = (rng.choice(WORKERS), "cuadrillas") if roll < 0.52 else ("pila-cocida" if max(abs(u), abs(v)) > 21 else "pila-cruda", "torre") if roll < 0.80 else ("man-capataz", "cuadrillas") if roll < 0.85 else (rng.choice(["man-quieto", "man-crudo-walk", "man-cesto"]), "cuadrillas")
        crowd.put(kind, *at(u, v), turn, piece, z=top(u, v))
        placed += 1
    for u, v in ((-25.5, 2), (24.8, 21), (-8, -25.4), (6, 24.6), (15, 16)):
        crowd.put("caldero", *at(u, v), 0, "betun", 0.85, top(u, v))
        crowd.emit("smoke", (*at(u, v), top(u, v) + 1.3), "betun", size=1.5, height=17, wind=WIND, color="#6b625a", amount=0.9)
    # En los andenes: pilas, esteras y gente.
    for k in range(60):
        ring, z = ((42.4, 27.1), (37.9, 36.6))[k % 2]
        side, s = rng.integers(4), rng.uniform(-34, 34)
        if side == 0 and k % 2 == 0 and abs(s) < 7:
            continue
        u, v = [(s, -ring), (ring, s), (s, ring), (-ring, s)][side]
        kind, piece = (("pila-cocida", "torre"), (rng.choice(WORKERS), "cuadrillas"), ("esteras", "esteras"), ("canas", "esteras"), (rng.choice(["man-quieto", "man-capataz"]), "cuadrillas"))[rng.choice(5, p=[0.36, 0.26, 0.12, 0.06, 0.20])]
        crowd.put(kind, *at(u, v), P.TURN + 90 * side + (rng.normal(0, 8) if "man" not in kind else rng.uniform(0, 360)), piece, z=z)

    stokers(crowd, sitio.kilns(), spots, "cuadrillas", "hornos")
    piles(crowd, (58, -88), 4, 11, "ladrillos")
    piles(crowd, at(58, -34), 2, 9, "ladrillos", 90)
    moulders(crowd, free, P.DRYING, "cuadrillas", "ladrillos")
    treaders(crowd, mud, "cuadrillas", "ladrillos")
    diggers(crowd, "cuadrillas")
    here = sitio.layout("genesis")
    pitchmen(crowd, relief, "cuadrillas", "betun", "barcas", "esteras", here)
    stains(crowd, here, "ladrillos", "hornos")
    boats(crowd, "barcas")

    # --- Chozas de caña para las herramientas, paja para el barro y material por el suelo ---
    for x, y, turn in ((-12, -142, 100), (0, -139, 96), (13, -137, 108), (190, -128, 200), (30, -146, 100), (252, -88, 200)):
        crowd.put("choza", x, y, turn, "campamento", rng.uniform(0.9, 1.1))
        for _ in range(3):
            crowd.put(rng.choice(["jars", "esteras", "canas", "man-quieto", "woman-agua", "broza"]), x + rng.uniform(-7, 7), y + rng.choice([-1, 1]) * rng.uniform(4, 6), None, "cuadrillas", 0.8, top=1.5)
    for x, y in P.STRAW:
        crowd.put("paja", x, y, None, "ladrillos", rng.uniform(0.85, 1.25))
    for k in range(34):
        a, r = rng.uniform(0, 2 * pi), rng.uniform(62, 124)
        x, y = 40 + r * cos(a), -64 + 0.72 * r * sin(a)
        if crowd.clear(x, y) and hypot(x, y) > 70:
            crowd.put(rng.choice(["pila-cocida", "canas", "esteras", "man-quieto", "man-capataz", "man-rojo-work", "man-ocre-work"]), x, y, None, "cuadrillas" if rng.random() < 0.3 else "ladrillos", rng.uniform(0.85, 1.05))

    litter(crowd, (((0, 0), 47, 74, 46), ((178, -62), 8, 82, 40), ((58, -88), 6, 24, 14), ((92, -96), 4, 30, 14)), "ladrillos")
    litter(crowd, (((-84, -98), 6, 26, 9), ((146, -126), 7, 24, 12), ((30, -190), 7, 20, 5)), "ladrillos", ("cestos", "cestos", "cascotes-b"))

    loading(crowd, lambda u, v: at(u, v - foot), P.TURN, "cuadrillas", "ladrillos", "esteras", "betun")

    # --- La ciudad ---
    for x, y, z, state in lots:
        for _ in range({0: 1, 1: 4, 2: 4, 3: 3, 4: 1}[state]):
            q = sitio.turn((x, y), rng.uniform(-9, 9), rng.uniform(-9, 9))
            crowd.put(rng.choice([*WORKERS, "man-cesto", "man-quieto"]), *q, None, "cuadrillas", top=z + 2.6 if state > 2 else None)
        if 0 < state < 4:
            for _ in range(2):
                crowd.put("pila-cruda", *sitio.turn((x, y), rng.uniform(-8, 8), rng.uniform(-8, 8)), P.TURN + 90 * rng.integers(2), "ciudad")

    # --- El campamento ---
    cx, cy = P.CAMP
    for ring, n in ((17, 7), (33, 11), (50, 14)):
        for k in range(n):
            a = 2 * pi * (k + 0.5 * (ring > 20)) / n + rng.normal(0, 0.09)
            if ring > 20 and cos(a - pi) > 0.90:  # hacia la obra queda la entrada
                continue
            r = ring + rng.normal(0, 1.6)
            crowd.put(rng.choice(["tienda-a", "tienda-a", "tienda-b", "tienda-c"]), cx + r * cos(a), cy + r * sin(a) * 0.9, np.degrees(a) + 180 + rng.normal(0, 14), "campamento", rng.uniform(0.85, 1.1))
    for dx, dy in ((0, 0), (24, 9), (-6, 25), (6, -25), (-24, -8)):
        x, y = cx + dx, cy + dy
        crowd.put("campfire", x, y, None, "campamento")
        z = float(relief.height(x, y))
        crowd.emit("smoke", (x, y, z + 0.8), "campamento", size=1.6, height=22, wind=WIND, amount=0.9, color="#a39a8f")
        crowd.emit("fire", (x, y, z + 0.1), "campamento", size=0.6, height=0.8, light=0)
        for _ in range(4):
            a = rng.uniform(0, 2 * pi)
            crowd.put(rng.choice(["man-sentado", "woman-sentada"]), x + 2.1 * cos(a), y + 2.1 * sin(a), np.degrees(a) + 180, "cuadrillas")
    crowd.spread(9, ((cx - 30, cy - 30), (cx + 30, cy + 30)), ["jars", "canas", "broza"], "campamento", lambda x, y: crowd.clear(x, y), 4)
    crowd.spread(12, ((cx - 46, cy - 42), (cx + 46, cy + 42)), ["woman-anda", "man-quieto", "man-capataz", "woman-agua"], "cuadrillas", lambda x, y: crowd.clear(x, y), 3)
    crowd.spread(8, ((cx - 76, cy - 30), (cx - 56, cy + 34)), ["donkey"], "campamento", None, 3)
    crowd.spread(46, ((cx + 2, cy + 78), (cx + 58, cy + 124)), ["sheep", "sheep", "goat"], "campamento", None, 1.7)
    crowd.spread(26, ((cx - 58, cy + 150), (cx - 16, cy + 186)), ["sheep", "goat"], "campamento", None, 1.7)
    for x, y in ((cx - 3, cy + 100), (cx - 62, cy + 166)):
        crowd.put("man-capataz", x, y, 10, "cuadrillas")
    file(crowd, 8, "ganado", ["donkey"], "campamento", 0.7, 0.0, 0.6)
    file(crowd, 6, "campamento", ["donkey"], "cuadrillas", 0.72, -2.4, 0.3)

    flock(crowd, ((60, -30, 92, 120, 80), (-170, 150, 60, 150, 90), (230, 160, 74, 130, 100)))
    banks(crowd, relief, "genesis", keep=lambda x, y: hypot(x - cx, y - cy) > 74 and float(sitio.town_mask(x, y)) < -6)
    return vary(crowd)


# --- La obra de Jubileos --------------------------------------------------------------------------------------
def jubileos(relief, spots, free, mud, tower):
    """`tower` trae el recorrido de la cuesta y lo alto de la aguja."""
    crowd = Crowd(relief, 43)
    rng, way = crowd.rng, sitio.J_WAYS

    # --- Recorridos: por el suelo hasta el pie de la cuesta y, desde ahí, tres vueltas a la torre ---
    for name in ("hornos", "betun"):
        crowd.path(name, way[name], 5.0)
    for name in ("eras", "eras-b", "zanjas", "zanjas-b", "agua", "orilla", "levante"):
        crowd.path(name, way[name], 6.0)
    crowd.air("cuesta", tower["ramp"], 9.0)
    file(crowd, 48, "hornos", LOADED, "cuadrillas", 0.72, -0.9)
    file(crowd, 26, "hornos", WALKERS, "cuadrillas", -0.95, 1.0)
    file(crowd, 52, "betun", ["man-cesto", "man-cesto-b", "man-cana", "woman-agua"], "cuadrillas", 0.72, -0.9)
    file(crowd, 26, "betun", WALKERS, "cuadrillas", -0.95, 1.1)
    file(crowd, 190, "cuesta", LOADED, "cuadrillas", 0.66, 1.2, 0.5)
    file(crowd, 110, "cuesta", WALKERS, "cuadrillas", -0.9, -1.1, 0.4)
    for k in range(9):
        crowd.move("cart-ladrillo", "cuesta", length(crowd, "cuesta") * (k + rng.uniform(0.2, 0.7)) / 9, 0.2, 0.55, "obra", rng.uniform(0, 6))
    file(crowd, 14, "cuesta", ["donkey"], "cuadrillas", 0.62, 0.1, 0.3)
    file(crowd, 30, "eras", ["man-ladrillo-b", "man-ladrillo-carry"], "cuadrillas", 0.74, -0.9)
    file(crowd, 16, "eras", WALKERS, "cuadrillas", -0.95, 1.1)
    file(crowd, 18, "eras-b", ["man-ladrillo-b", "man-cesto"], "cuadrillas", 0.74, -0.8)
    file(crowd, 16, "zanjas", ["man-cesto", "man-cesto-b"], "cuadrillas", 0.74, -0.7)
    file(crowd, 14, "zanjas-b", ["man-cesto", "man-cesto-b"], "cuadrillas", 0.74, -0.7)
    file(crowd, 14, "agua", ["woman-agua"], "cuadrillas", 0.78, -0.7)
    file(crowd, 14, "orilla", ["man-cana", "man-cesto", "man-rojo-walk"], "cuadrillas", 0.75, -1.0)
    crowd.walkers(22, "levante", [*WALKERS, "man-cesto", "donkey"], "cuadrillas", 0.9, (0.6, 2.0))
    for path, n in (("hornos", 3), ("betun", 3), ("levante", 3)):
        for k in range(n):
            crowd.move("cart-ladrillo", path, length(crowd, path) * (k + rng.uniform(0.2, 0.6)) / n, -3.4, 0.62, "obra", rng.uniform(0, 6))

    # --- En la cima ---
    for u, v, z in tower["top"]:
        roll = rng.random()
        kind = rng.choice(WORKERS) if roll < 0.55 else rng.choice(["pila-cocida", "esteras"]) if roll < 0.80 else rng.choice(["man-capataz", "man-quieto", "man-cesto"])
        crowd.put(kind, *P.tower(u, v), None, "cuadrillas" if "man" in kind else "obra", z=z)

    stokers(crowd, sitio.kilns(P.J_KILNS), spots, "cuadrillas", "obra")
    piles(crowd, (150, -118), 4, 9, "obra")
    piles(crowd, (-20, -166), 3, 14, "obra", 2)
    moulders(crowd, free, P.J_DRYING, "cuadrillas", "obra")
    treaders(crowd, mud, "cuadrillas", "obra")
    diggers(crowd, "cuadrillas")
    here = sitio.layout("jubileos")
    pitchmen(crowd, relief, "cuadrillas", "betun", "betun", "obra", here)
    stains(crowd, here, "obra", "obra")
    base = P.SPREAD[0][0] / 2
    litter(crowd, ((P.tower(40, -base - 18), 2, 60, 40), ((290, -70), 8, 100, 34), ((160, -104), 4, 34, 14), (P.tower(base + 16, -40), 2, 40, 14)), "obra")
    litter(crowd, (((-70, -164), 6, 26, 9), ((236, -128), 7, 24, 9), ((26, -214), 7, 22, 9)), "obra", ("cestos", "cestos", "cascotes-b"))
    for x, y in P.J_STRAW:
        crowd.put("paja", x, y, None, "obra", rng.uniform(0.85, 1.25))
    boats(crowd, "betun")
    for x, y, turn in ((-52, -176, 100), (-38, -172, 96), (-24, -178, 104), (252, -104, 200), (330, -96, 200)):
        crowd.put("choza", x, y, turn, "obra", rng.uniform(0.9, 1.1))
    for k in range(60):
        a, r = rng.uniform(-2.7, 0.5), rng.uniform(168, 205)
        x, y = r * cos(a), r * sin(a)
        if crowd.clear(x, y) and float(relief.sample(relief.river, x, y)) < -8:
            kind = rng.choice(["pila-cocida", "canas", "esteras", "man-quieto", "man-capataz", "man-rojo-work", "man-ocre-work", "woman-agua", "man-crudo-walk"])
            crowd.put(kind, x, y, None, "cuadrillas" if "man" in kind else "obra", rng.uniform(0.9, 1.05))

    flock(crowd, ((40, -60, 205, 190, 170), (-170, 150, 60, 150, 90), (120, 120, 330, 190, 160)), each=7)
    # Las nubes: un anillo que deja pasar la aguja, y jirones sueltos algo más abajo y más arriba.
    c = P.CLOUDS
    crowd.emit("mist", (0, 0, c["height"]), "nubes", size=c["reach"], height=c["thick"], hole=c["hole"], amount=1.0, color="#f6f3ee")
    for x, y, z, size in ((-420, -330, -120, 330), (470, 210, -70, 380), (250, -560, 90, 300), (-520, 380, 60, 320)):
        crowd.emit("mist", (x, y, c["height"] + z), "nubes", size=size, height=c["thick"] * 0.6, amount=0.8, color="#f6f3ee")
    banks(crowd, relief, "jubileos")
    return vary(crowd)
