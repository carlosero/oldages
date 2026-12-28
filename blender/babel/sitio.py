"""Dónde va cada cosa en la obra de los dos relatos: caminos, hornos, eras y los solares de la ciudad.

Lo leen el programa que pinta el suelo y el que levanta las obras, para que coincidan. Ningún lugar de
estos sale del texto: son elección del proyecto. Está en metros al este y al norte del centro de la torre.
"""

from math import cos, radians, sin

import numpy as np

import plan as P


def turn(at, u, v, angle=P.TURN):
    """Un punto a `u` metros a lo ancho y `v` a lo hondo de `at`, con los ejes girados."""
    c, s = cos(radians(angle)), sin(radians(angle))
    return at[0] + u * c - v * s, at[1] + u * s + v * c


# --- Hornos -----------------------------------------------------------------------------------------
def kilns(plan=P.KILNS):
    """Centros de los hornos: dos filas, con algo de desorden."""
    k, rng, out = plan, np.random.default_rng(4), []
    for r in range(k["rows"]):
        for c in range(k["columns"]):
            u = c * k["step"][0] + rng.uniform(-1.2, 1.2)
            v = -r * k["step"][1] + rng.uniform(-1.4, 1.4)
            out.append(turn(k["from"], u, v))
    return out


# Qué pasa en cada uno: arde, lo están cargando o lo están abriendo.
KILN_STATE = ["arde", "arde", "carga", "arde", "abre", "arde", "carga", "arde", "abre", "arde", "arde", "carga", "arde", "carga"]

# --- Caminos ------------------------------------------------------------------------------------------
STAIR = P.tower(0, -(P.BASE / 2 + P.STAIR["start"] + 2))  # donde arranca la escalera del medio
LANE = turn(P.KILNS["from"], -14, -12.5)  # calle entre las dos filas de hornos
LANE_END = turn(P.KILNS["from"], P.KILNS["columns"] * P.KILNS["step"][0] - 4, -12.5)
EDGE = P.BASE / 2 + P.STAIR["wide"] / 2 - 0.6  # eje de las escaleras laterales
WEST_STAIR, EAST_STAIR = P.tower(-52, -EDGE), P.tower(52, -EDGE)


def smooth(points, times=3):
    """Redondea las esquinas de un camino: nadie anda en líneas quebradas."""
    p = [np.array(q, float) for q in points]
    for _ in range(times):
        q = [p[0]]
        for a, b in zip(p, p[1:]):
            q += [a * 0.75 + b * 0.25, a * 0.25 + b * 0.75]
        p = [*q, p[-1]]
    return [tuple(map(float, q)) for q in p]


WAYS = {
    # De los hornos a la escalera del medio y, de vuelta, por la del este.
    "hornos": [LANE_END, LANE, (98, -96), (76, -112), (48, -116), (28, -108), STAIR],
    "vuelta": [EAST_STAIR, (76, -46), (92, -58), (104, -72), LANE],
    # Del embarcadero a la escalera del oeste.
    "betun": [(-134, -110), (-112, -103), (-84, -88), (-62, -74), WEST_STAIR],
    "orilla": [(-134, -110), (-106, -112), (-60, -118), (-10, -120), (28, -108)],
    # De las eras a los hornos.
    "eras": [(66, -198), (100, -199), (128, -198), (125, -150), (118, -112), LANE],
    "eras-b": [(262, -206), (206, -208), (197, -150), (170, -122), (140, -104), LANE],
    # De las zanjas a las eras.
    "zanjas": [(100, -306), (120, -262), (134, -236), (133, -206)],
    "zanjas-b": [(20, -300), (40, -262), (52, -232), (58, -198)],
    # Agua del río para amasar.
    "agua": [(-104, -196), (-60, -204), (-10, -210), (40, -204), (66, -198)],
    # A la ciudad y al campamento.
    "ciudad": [(92, -58), (98, -26), (106, 10), (134, 44), (176, 62), turn(P.NEW_TOWN["from"], 92, -7), turn(P.NEW_TOWN["from"], 92, 80), turn(P.NEW_TOWN["from"], 92, 216)],  # por la calle más ancha, entre los solares
    "campamento": [(384, 26), (336, 10), (290, 2), (236, -4), (168, -16), (100, -26)],
    "ganado": [(420, 70), (380, 120), (352, 190), (372, 262), (430, 300)],
    "ribera": [(-118, 40), (-134, 110), (-152, 200), (-172, 300), (-196, 420)],
}
WAYS = {name: smooth(line) for name, line in WAYS.items()}
FAR = [smooth(q) for q in (  # sendas que se pierden en la llanura: las mismas en los dos relatos
    [(-104, -196), (-114, -150), (-112, -106)], [(20, -300), (-20, -270), (-60, -204)],
    [(384, 26), (470, -40), (620, -120), (820, -190), (1060, -240)], [(100, -306), (150, -350), (200, -470), (260, -640)],
)]

# --- La obra de Jubileos: la misma llanura, con la base mucho más ancha ----------------------------------------
_half = P.SPREAD[0][0] / 2
FOOT = P.tower(_half + 5, -_half - 4)  # donde arranca la cuesta, en la esquina del sureste
J_LANE = turn(P.J_KILNS["from"], -14, -12.5)
J_LANE_END = turn(P.J_KILNS["from"], P.J_KILNS["columns"] * P.J_KILNS["step"][0] - 4, -12.5)
J_WAYS = {
    "hornos": [J_LANE_END, J_LANE, (176, -84), (152, -84), FOOT],
    "betun": [(-134, -110), (-118, -128), (-86, -146), (-30, -142), (40, -126), (104, -106), FOOT],
    "eras": [(60, -200), (99, -199), (169, -200), (190, -160), (194, -112), J_LANE],
    "eras-b": [(262, -196), (238, -150), (208, -116), J_LANE],
    "zanjas": [(100, -306), (118, -262), (124, -230), (99, -199)],
    "zanjas-b": [(20, -300), (36, -262), (46, -232), (60, -200)],
    "agua": [(-104, -196), (-60, -204), (-10, -206), (30, -203), (60, -200)],
    "orilla": [(-134, -110), (-122, -146), (-104, -196)],
    "levante": [FOOT, (186, -60), (290, -30), (420, 10), (620, 40), (1060, 90)],
}
J_WAYS = {name: smooth(line) for name, line in J_WAYS.items()}


def shortcuts(seed, nodes, count):
    """Sendas que abre la gente al atajar de un trabajo a otro: casi rectas, con una curva floja."""
    rng, out, tried = np.random.default_rng(seed), [], 0
    while len(out) < count and tried < 4000:
        tried += 1
        a, b = (np.array(nodes[k], float) + rng.normal(0, 4, 2) for k in rng.choice(len(nodes), 2, replace=False))
        far = np.hypot(*(b - a))
        if not 26 < far < 150 or any(np.hypot(*(a - p[0])) + np.hypot(*(b - p[-1])) < 18 for p in out):
            continue
        side = np.array([a[1] - b[1], b[0] - a[0]]) / far
        out.append([a, a + (b - a) * 0.36 + side * far * rng.uniform(-0.11, 0.11), a + (b - a) * 0.7 + side * far * rng.uniform(-0.09, 0.09), b])
    return [smooth(q) for q in out]


def heaps(version):
    """Montones de la obra: (este, norte, radio, alto, de qué)."""
    if version == "genesis":
        mud, ash, rubble = P.MUD, kilns(), [P.tower(52, -58), P.tower(57, -12), P.tower(-55, -30), P.tower(-20, -66), (70, -104), (84, -96), (108, -76)]
    else:
        far = P.SPREAD[0][0] / 2
        mud, ash, rubble = P.J_MUD, kilns(P.J_KILNS), [P.tower(far + 12, -60), P.tower(60, -far - 17), P.tower(-30, -far - 13), P.tower(20, -far - 26), (186, -100), (172, -112)]
    rng, out = np.random.default_rng(31), []
    for x, y, r in mud:
        a = rng.uniform(0, 6.28)
        out.append((x + (r + 4.5) * cos(a), y + (r + 4.5) * sin(a), rng.uniform(2.0, 3.0), rng.uniform(0.9, 1.4), "barro"))
    for x, y in ash[1::3]:
        out.append((*turn((x, y), rng.uniform(-3, 3), rng.choice([-1, 1]) * 9.5), rng.uniform(1.6, 2.4), rng.uniform(0.6, 0.9), "ceniza"))
    for x, y in rubble:
        out.append((x, y, rng.uniform(1.8, 3.4), rng.uniform(0.8, 1.5), "cascote"))
    return out


def layout(version):
    """Dónde está cada cosa en cada relato: lo usan el suelo pintado, las obras y la gente."""
    if version == "genesis":
        roads = [WAYS[k] for k in ("hornos", "betun", "orilla", "vuelta", "eras", "ciudad", "campamento")]
        trails = [WAYS[k] for k in ("eras-b", "zanjas", "zanjas-b", "agua", "ganado", "ribera")] + FAR + [smooth([turn(P.NEW_TOWN["from"], 92, 216), (160, 330), (290, 380), (470, 420)])]
        nodes = [WEST_STAIR, STAIR, EAST_STAIR, (60, -84), P.tower(58, -20), LANE, (104, -26), (-12, -140), (190, -126), (84, -140), *P.POTS[:2], *[q[:2] for q in P.MUD], *P.STRAW, (150, -150), (30, -170), (60, -146), (128, -206)]
        return {"mud": P.MUD, "bitumen": P.BITUMEN, "pots": P.POTS, "straw": P.STRAW, "spent": P.SPENT, "short": shortcuts(5, nodes, 34), "tar": "betun", "base": P.BASE, "kilns": kilns(), "drying": P.DRYING, "ways": WAYS, "roads": roads, "trails": trails, "work": (84, -78, 250), "camp": P.CAMP, "town": True}
    roads = [J_WAYS[k] for k in ("hornos", "betun", "eras", "levante")]
    trails = [J_WAYS[k] for k in ("eras-b", "zanjas", "zanjas-b", "agua", "orilla")] + FAR[:2] + FAR[3:]
    nodes = [FOOT, (150, -100), (60, -134), (0, -150), (-40, -160), J_LANE, (190, -120), (250, -106), *P.J_POTS[:2], *[q[:2] for q in P.J_MUD], *P.J_STRAW, (100, -146), (170, -144), (20, -176), (130, -204)]
    return {"mud": P.J_MUD, "bitumen": P.J_BITUMEN, "pots": P.J_POTS, "straw": P.J_STRAW, "spent": P.J_SPENT, "short": shortcuts(6, nodes, 30), "tar": "betun", "base": P.SPREAD[0][0], "kilns": kilns(P.J_KILNS), "drying": P.J_DRYING, "ways": J_WAYS, "roads": roads, "trails": trails, "work": (110, -70, 300), "camp": None, "town": False}


# --- La ciudad que empiezan ------------------------------------------------------------------------------
def plots():
    """Solares: manzanas de casas de patio con calles rectas a medias. Cada uno: centro, ancho, fondo, estado y semilla.

    Estado 0: solo cuerdas y cal; 1: zanja y cimiento; 2: muros a media altura; 3: muros altos; 4: con techo.
    """
    rng, out = np.random.default_rng(12), []
    a = P.NEW_TOWN["from"]
    u = 0.0
    for wide in (40, 46, 38, 44, 36):
        v = rng.uniform(-3, 3)
        for deep in (34, 42, 36, 40, 34):
            cuts = 2 if rng.random() < 0.55 else 1
            first = rng.uniform(0.42, 0.58) if cuts == 2 else 1.0
            for k in range(cuts):
                w = wide * (first if k == 0 else 1 - first)
                at = turn(a, u + (wide * first * k) + w / 2, v + deep / 2)
                far = np.hypot(at[0] - 120, at[1] - 60) / 250  # lo primero es lo que queda más cerca de la torre
                state = int(np.clip(round(3.6 - 4.2 * far + rng.normal(0, 0.7)), 0, 4))
                out.append({"at": at, "size": (w - 0.6, deep), "state": state, "seed": int(rng.integers(1e6))})
            v += deep + rng.uniform(3.2, 6.4)
        u += wide + rng.uniform(3.4, 6.0)
    return out


def town_mask(E, Y):
    """Metros hacia dentro de la zona alisada para la ciudad: negativos fuera."""
    a = radians(P.TURN)
    x0, y0 = P.NEW_TOWN["from"]
    u, v = (E - x0) * cos(a) + (Y - y0) * sin(a), -(E - x0) * sin(a) + (Y - y0) * cos(a)
    return np.minimum(np.minimum(u + 8, 232 - u), np.minimum(v + 8, 214 - v))
