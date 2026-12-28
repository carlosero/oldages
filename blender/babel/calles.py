"""El plano de Babilonia hacia 570 a.C.: orillas, murallas, niveles del suelo, calles, manzanas y solares.

Lo leen el relieve, el programa que pinta el suelo y el que levanta la ciudad, para que coincidan. Corre igual con el
Python del proyecto que con el de Blender. Todo en metros desde el centro de la torre.

- Lo excavado sale de `planta.json`, calcado de los planos de Pedersén (CC BY 4.0).
- Murallas, foso, muelle, vía y puente: de esos mismos planos. Niveles y gruesos: Pedersén 2021.
- Las manzanas y las casas de los barrios son inventadas: se reparten con las medidas y el giro de las que se excavaron.

    .venv/bin/python -I blender/babel/calles.py     # dibuja el plano en data/babel/planta/ciudad.png
"""

import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

try:
    from PIL import Image, ImageDraw
except ModuleNotFoundError:  # el Python de Blender no lo trae: ahí los solares se leen ya repartidos
    Image = None

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import plan as P  # noqa: E402
from comun.place import ROOT  # noqa: E402

PLAN = json.loads((HERE / "planta.json").read_text(encoding="utf-8"))


def oblique(at, turn, boxes):
    """Rectángulos (u0, v0, u1, v1) girados alrededor de un punto."""
    c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
    return [[(at[0] + u * c - v * s, at[1] + u * s + v * c) for u, v in ((a, b), (d, b), (d, e), (a, e))] for a, b, d, e in boxes]


# Dos templos que solo salen en el plano general: contorno, patio y salas principales; lo demás no se dibuja [P21].
PLAN["buildings"] += [
    {"zone": "ninurta", "m2": 1780, "open": [True] + [False] * 8, "ring": [(472.6, -617.5), (489.9, -664.4), (522.8, -645.8), (511.4, -607.0)],
     "rooms": oblique((502.0, -632.0), 15.3, [(-7, -14.2, 7, 14.2), (-14.8, -12, -9.6, -4.6), (-14.8, -2.6, -9.6, 4.6), (-14.8, 7, -9.6, 12.4), (9.4, -12, 12.8, -5), (9.4, -2.4, 13.2, 2.4), (9.4, 5, 13.2, 12),
                                              (-12, 16, -2, 19), (1, 16, 12, 19)])},
    {"zone": "ishara", "m2": 1710, "open": [True] + [False] * 8, "ring": [(323.9, -584.6), (286.8, -602.0), (306.8, -643.5), (342.2, -626.5)],
     "rooms": oblique((315.0, -614.0), 25.7, [(-2.2, -2.7, 9.0, 10.7), (-3.6, -10.2, 9.8, -5.2), (-1.6, -16.6, 8.4, -12.5), (-13.4, 1, -7.4, 11), (-13.4, -14, -7.4, -3), (12, -14, 16, -2), (12, 1.6, 16, 9.4),
                                              (-3, 13.4, 4, 17.6), (6.4, 13.4, 14, 17.6)])},
]
LOTS = ROOT / "data/babel/real-solares.json"

# --- Río, muelle y foso -----------------------------------------------------------------------------------
# La orilla este es el muelle de Nabucodonosor, el de dentro. El que hoy se ve más, el de fuera, se acabó con Nabonido.
EAST = [(-123, 1300), (-145, 1200), (-176, 1056), (-192, 1050), (-190, 873), (-288, 862), (-267, 560), (-150, 555), (-150, 215), (-148, 60), (-133, 0),
        (-108, -75), (-97, -150), (-95, -206), (-70, -300), (-55, -400), (0, -555), (90, -680), (214, -838), (296, -944), (420, -1100), (527, -1300)]
WEST = [(-224, 1300), (-272, 1200), (-368, 1000), (-394, 800), (-380, 600), (-339, 400), (-295, 200), (-262, 0), (-236, -150), (-233, -206), (-222, -260), (-184, -400),
        (-114, -600), (9, -800), (157, -1000), (314, -1200), (392, -1300)]
QUAY = {"thick": 5.25, "walk": 1.65, "step": -0.4, "top": 4.0, "foot": -5.0}  # [P21]
QUAY_LINE = EAST[7:20]  # del palacio a la esquina sur de la muralla

# --- Murallas: el muro principal, el de delante y el foso ----------------------------------------------------
WALLS = {  # línea del muro principal, de oeste a este, y de qué lado queda el campo (+1, a la izquierda de la línea)
    "norte": ([(172, 797), (560, 1022)], 1),
    "sur": ([(300, -902), (960, -575)], -1),
    "oeste": ([(-1112, 197), (-505, 372)], 1),
    "oeste-b": ([(-470, 382), (-392, 404)], 1),
    "palacio": ([(-136, 706), (108, 780)], 1),
    "suroeste": ([(-290, -1086), (84, -978)], -1),
}
WALL = {"thick": 6.5, "top": 15.0, "front": 3.7, "front_top": 8.0, "gap": 7.2, "kar": 31.5, "moat": (32.0, 108.0)}  # [P21]
MOATS = {
    "noroeste": [(-1130, 226), (-392, 438), (-338, 452), (-360, 520), (-410, 512), (-1130, 304)],
    "sureste": [(262, -938), (330, -924), (440, -868), (1010, -585), (1080, -650), (380, -1000), (300, -1040)],
}
BANKS = {"noroeste": ([(-1112, 197), (-392, 404)], 1, (-489, 377)), "sureste": ([(300, -902), (960, -575)], -1, (404, -850.5))}  # muralla que lo manda, lado del campo y puerta que lo cruza
OUTWORK = [(-288, 862), (-192, 873), (-165, 564), (-267, 560)]  # el baluarte del palacio, metido en el río
TERRACE = [(-190, 873), (-188, 1050), (62, 1050), (80, 985), (101, 905), (112, 838), (-150, 763), (-174.5, 758)]  # la terraza del Palacio Norte

ESAGIL_RINGS = [[(28.6 + u * 0.97667 - v * 0.21474, -314.2 + u * 0.21474 + v * 0.97667) for u, v in box] for box in (  # el templo y su anejo, girados 12,4 grados
    ((-37.2, -39.8), (37.2, -39.8), (37.2, 39.8), (-37.2, 39.8)), ((35.0, -17.5), (110.0, -17.5), (110.0, 25.5), (35.0, 25.5)))]

# --- Calles principales ---------------------------------------------------------------------------------------
GATE, GATE_WAY = (140.0, 784.0), 348.0  # Puerta de Ishtar y hacia dónde mira
VIA = [(95, 999), (106, 945), (115, 900), (126, 850), (140, 784), (152, 745), (172, 690), (188, 640), (200, 590), (213, 540), (226, 490), (236, 440), (245.5, 405),
       (276, 300), (309, 200), (338, 100), (365, 0), (393.2, -108.4)]  # acaba donde la cruza la otra
APPROACH = [(95, 999, 10.0), (89, 1028, 8.7), (75, 1099, 4.6)]  # por donde sube del campo: esa cuesta es nuestra
CROSS = [(398.4, -111.2), (300, -130), (200, -150), (100, -170), (0, -190), (-60, -201), (-84, -203)]  # la que va al puente
STREETS = {  # inventadas, salvo que salen de las puertas y del puente
    "norte": ([q[:2] for q in APPROACH], 13.0),
    "urash": ([(394, -112), (392, -300), (398, -520), (402, -700), (397.8, -838), (404, -850.5), (410.3, -863.3), (415, -873)], 8.0),  # por el vano de la puerta
    "marduk": ([(478, 408), (600, 470), (760, 540), (920, 590), (1080, 640)], 7.0),
    "zababa": ([(352, 60), (480, 20), (640, -10), (820, -40), (1090, -60)], 8.0),
    "nueva": ([(160, 778), (180, 748), (200, 731), (240, 718), (340, 640), (420, 560), (470, 470), (486, 420)], 7.0),
    "levante": ([(500, 236), (560, 120), (610, 0), (640, -160), (640, -360), (612, -560), (590, -740)], 6.0),
    "suanna": ([(165, -300), (270, -330), (392, -340), (560, -350), (760, -330), (960, -300)], 6.5),
    "ribera": ([(-128, 520), (-126, 230), (-140, 228), (-138, 60), (-118, -10)], 6.0),
    "kadingirra": ([(-120, 300), (0, 322), (120, 346), (196, 352)], 6.0),
    "ribera-sur": ([(-70, -212), (-44, -310), (-28, -400), (26, -548), (112, -666), (236, -824), (282, -880)], 6.0),
    "puente": ([(-240, -209), (-330, -218), (-470, -262), (-640, -352), (-860, -450), (-1080, -530)], 9.0),
    "enlil": ([(-488, 372), (-470, 240), (-440, 60), (-410, -100), (-400, -236)], 7.5),
    "shamash": ([(-250, -214), (-236, -330), (-200, -520), (-150, -720), (-92, -900), (-72, -1010)], 7.0),
    "rey": ([(-440, 60), (-640, 10), (-860, -40), (-1085, -80)], 6.5),
    "tuba": ([(-470, -262), (-470, -460), (-430, -640), (-360, -800), (-300, -940), (-262, -1040)], 6.0),
}
OUTSIDE = ("norte", "oeste-fuera", "sur-fuera")
for _name, _way in (("oeste-fuera", [(-520, 484), (-560, 600), (-640, 760), (-704, 846)]), ("sur-fuera", [(453, -949), (470, -996)])):  # del foso al campo
    STREETS[_name] = (_way, 8.0)
CANAL = [(-150, 556), (-60, 557), (60, 561), (186, 573), (280, 582), (420, 600), (560, 640), (700, 720), (820, 760)]  # Libil-jegalla, al pie del palacio
CANAL_WIDE = 2.8

# --- Niveles del suelo, sobre el cero de los excavadores [P21] --------------------------------------------------
COURT = 0.10  # el patio de la torre: de sus tres suelos, el más bajo, que es el de las escaleras halladas
FLOORS = {"palacio": 12.5, "recinto": COURT, "esagil": 4.4, "nabu": 8.0, "ishtar": 6.0, "ninmah": 12.0, "ninurta": 3.9, "ishara": 4.7}
VIA_Z = [10.0, 11.4, 12.9, 14.4, 15.0, 14.6, 13.6, 13.0, 12.2, 11.0, 9.7, 8.7, 8.0, 6.2, 4.8, 3.7, 3.3, 3.0]
CROSS_Z = [3.0, 2.7, 2.5, 2.4, 2.3, 3.0, 4.0]
SPOTS = [  # este, norte, alto
    (300, 414, 7.0), (337, 445, 6.4), (440, 364, 5.4), (430, 440, 5.2), (360, 290, 5.4), (400, 240, 5.0), (480, 250, 4.6), (520, 400, 4.6), (560, 694, 5.0), (460, 560, 5.2), (380, 620, 6.0),
    (300, 700, 7.0), (290, 800, 5.0), (640, 860, 2.6), (760, 640, 3.0), (900, 420, 2.6), (1000, 200, 2.2), (700, 300, 3.2), (620, 120, 3.0), (560, -60, 2.8), (800, -100, 2.4), (1050, -200, 1.8),
    (314, -612, 4.6), (498, -634, 3.8), (460, -300, 2.9), (260, -480, 3.2), (150, -420, 3.8), (250, -300, 3.6), (700, -420, 2.5), (900, -420, 2.0), (340, -820, 2.4), (620, -680, 2.2),
    (170, -800, 2.6), (60, -560, 3.0), (0, -300, 3.6), (-20, -430, 3.0), (-60, 500, 4.4), (60, 500, 6.4), (150, 520, 9.4), (-60, 400, 3.4), (60, 420, 4.4), (150, 420, 6.2), (-60, 290, 2.6), (120, 310, 3.8),
    (-310, 100, 1.6), (-300, -100, 1.6), (-420, 0, 2.2), (-600, 100, 2.4), (-800, 100, 1.9), (-1000, 60, 1.5), (-420, -300, 2.4), (-640, -300, 2.6), (-900, -300, 1.8), (-500, -600, 2.2), (-300, -600, 1.8),
    (-760, -640, 1.6), (-400, -900, 1.5), (-160, -760, 1.7), (-100, -940, 1.6), (-560, 300, 1.6), (-360, 330, 1.6),
    (-600, 700, 0.4), (-500, 900, 0.3), (-900, 500, 0.1), (300, 980, 1.0), (500, -900, 0.6), (700, -800, 0.4), (200, -1050, 0.5),
]

# --- Barrios: centro, giro de sus calles y qué parte de los solares se construye -----------------------------------
QUARTERS = [  # el giro va como el de los planos: 14 a 16 grados donde se excavó, y paralelo a la muralla más cercana en los bordes
    (420, 340, 14.0, 0.97), (470, 560, 17.0, 0.93), (340, 700, 21.0, 0.90), (640, 760, 27.0, 0.80), (720, 480, 20.0, 0.88), (900, 330, 15.0, 0.80), (620, 180, 12.0, 0.92), (860, 40, 9.0, 0.84),
    (1000, -200, 13.0, 0.72), (560, -120, 11.0, 0.92), (720, -330, 17.0, 0.86), (480, -330, 13.0, 0.93), (250, -400, 13.0, 0.93), (480, -560, 19.0, 0.90), (780, -540, 25.0, 0.80), (250, -640, 27.0, 0.90),
    (420, -780, 26.0, 0.82), (60, -480, 20.0, 0.92), (40, 440, 9.0, 0.93), (-70, 380, 5.0, 0.92),
    (-350, 60, 13.0, 0.90), (-330, -140, 10.0, 0.92), (-520, 180, 16.0, 0.86), (-540, -80, 12.0, 0.88), (-760, 60, 15.6, 0.74), (-960, 40, 15.6, 0.60), (-740, -220, 18.0, 0.74), (-960, -260, 20.0, 0.56),
    (-360, -380, 14.0, 0.90), (-560, -440, 17.0, 0.80), (-760, -540, 19.0, 0.60), (-300, -620, 20.0, 0.86), (-500, -700, 17.0, 0.66), (-170, -860, 24.0, 0.80), (-360, -900, 16.0, 0.60),
]
GAP = 1.0  # lado de la cuadrícula en que se apunta lo ocupado
SPAN = 1120
SIDE = int(2 * SPAN / GAP)


def cells(points):
    return [((x + SPAN) / GAP, (SPAN - y) / GAP) for x, y in points]


def blank():
    im = Image.new("L", (SIDE, SIDE))
    return im, ImageDraw.Draw(im)


def line(draw, points, wide, close=False):
    q = cells(points)
    draw.line(q + ([q[0]] if close else []), fill=255, width=max(1, round(wide / GAP)), joint="curve")
    r = wide / GAP / 2
    for x, y in q:
        draw.ellipse([x - r, y - r, x + r, y + r], fill=255)


def grown(points, by):
    """Un contorno pintado en la cuadrícula, con `by` metros de margen."""
    im, d = blank()
    d.polygon(cells(points), fill=255)
    if by > 0:
        line(d, points, 2 * by, True)
    return np.asarray(im) > 0


def river():
    """El agua del río en 570 a.C."""
    return [*WEST, *reversed(EAST)]


def shift(points, by):
    """Una línea corrida `by` metros a la izquierda de su marcha."""
    p = np.array(points, float)
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    return p + by * np.c_[-d[:, 1], d[:, 0]]


def wall_lines(name):
    """Del muro principal hacia fuera: el principal, el de delante y el borde del foso."""
    points, side = WALLS[name]
    mid = (WALL["thick"] + WALL["front"]) / 2 + WALL["gap"]
    return points, shift(points, side * mid), shift(points, side * WALL["kar"])


@lru_cache(None)
def taken():
    """Lo que no se puede ocupar con casas: agua, murallas, calles y lo excavado."""
    im, d = blank()
    d.polygon(cells(river()), fill=255)
    line(d, WEST, 2 * 7)
    line(d, QUAY_LINE, 2 * 12)
    for ring in (*MOATS.values(), OUTWORK, TERRACE):
        d.polygon(cells(ring), fill=255)
        line(d, ring, 8, True)
    for name in WALLS:
        a, b, c = wall_lines(name)
        line(d, a, WALL["thick"] + 14)
        for q in (b, c):
            line(d, q, 16)
    line(d, VIA, 23)
    line(d, CROSS, 21)
    for points, wide in STREETS.values():
        line(d, points, wide)
    line(d, CANAL, 11)
    d.ellipse([(GATE[0] - 34 + SPAN) / GAP, (SPAN - GATE[1] - 34) / GAP, (GATE[0] + 34 + SPAN) / GAP, (SPAN - GATE[1] + 34) / GAP], fill=255)
    out = np.asarray(im) > 0
    for b in PLAN["buildings"]:
        out = out | grown(b["ring"], {"merkes": 1.6, "recinto": 7.0, "palacio": 7.0}.get(b["zone"], 5.0))
    out |= grown([(-128, 220), (266, 297), (384, -100), (-73, -189), (-133, 102)], 6)
    out |= grown([(-168, 562), (-172, 770), (112, 838), (150, 800), (182, 584)], 2)  # el palacio y lo que hay entre él y las murallas
    out |= grown([(180, 690), (232, 706), (246, 760), (214, 806), (170, 790)], 3)  # la plaza del templo de Ninmah
    y, x = np.mgrid[0:SIDE, 0:SIDE]
    return out | (np.hypot(x * GAP - SPAN, SPAN - y * GAP) > P.RADIUS - 9)


def split(w, h, rng, depth=0):
    """Parte un solar en dos una y otra vez, dejando calles, callejones o paredes medianeras. Devuelve (x, y, ancho, fondo)."""
    small, big = min(w, h), max(w, h)
    if big < 15.5 or (big < 23 and small < 15.5 and rng.random() < 0.8) or (big < 31 and small > 15 and big / small < 1.5 and rng.random() < (0.78 if big < 25 else 0.5)):
        return [(0.0, 0.0, w, h)]
    lane = rng.uniform(2.0, 3.4) if big > 46 else rng.uniform(1.3, 2.2) if big > 33 and rng.random() < 0.5 else 0.12
    cut = rng.uniform(0.38, 0.62) * (big - lane)
    if min(cut, big - lane - cut) < 8.5:
        return [(0.0, 0.0, w, h)]
    if w >= h:
        a, b = split(cut, h, rng, depth + 1), split(w - lane - cut, h, rng, depth + 1)
        x0, x1 = -w / 2 + cut / 2, w / 2 - (w - lane - cut) / 2
        return [(x + x0, y, u, v) for x, y, u, v in a] + [(x + x1, y, u, v) for x, y, u, v in b]
    a, b = split(w, cut, rng, depth + 1), split(w, h - lane - cut, rng, depth + 1)
    y0, y1 = -h / 2 + cut / 2, h / 2 - (h - lane - cut) / 2
    return [(x, y + y0, u, v) for x, y, u, v in a] + [(x, y + y1, u, v) for x, y, u, v in b]


def GROVE(x, y):  # noqa: N802
    """Manchas de huertos: al oeste y hacia el borde hay más."""
    wave = 0.5 + 0.25 * (np.sin(x / 61 + 1.3 * np.sin(y / 83)) + np.sin(y / 57 + 1.7 * np.sin(x / 95)))
    return wave * np.clip((np.hypot(x - 130, y - 60) - 330) / 520, 0, 1) * (1.15 if x < -250 else 1.0)


@lru_cache(None)
def lots():
    """Los solares: (este, norte, ancho, fondo, giro, qué es). Qué es: «casa» o «huerto»."""
    if Image is None:
        return [tuple(q) for q in json.loads(LOTS.read_text(encoding="utf-8"))]
    busy = taken().copy()
    rng = np.random.default_rng(570)
    seeds = np.array([q[:2] for q in QUARTERS], float)
    out = []

    def free(cx, cy, w, h, c, s):
        """Qué parte de un rectángulo girado está libre, y sus celdas."""
        u, v = np.meshgrid(np.linspace(-w / 2 + 0.3, w / 2 - 0.3, max(3, int(w / 1.3))), np.linspace(-h / 2 + 0.3, h / 2 - 0.3, max(3, int(h / 1.3))))
        i, j = ((SPAN - (cy + u * s + v * c)) / GAP).astype(int), ((cx + u * c - v * s + SPAN) / GAP).astype(int)
        ok = (i >= 0) & (j >= 0) & (i < SIDE) & (j < SIDE)
        return (~busy[np.clip(i, 0, SIDE - 1), np.clip(j, 0, SIDE - 1)] & ok).mean(), i[ok], j[ok]

    def place(cx, cy, w, h, turn, full, quarter, tries=0):
        c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
        if quarter is not None and np.argmin(np.hypot(*(seeds - (cx, cy)).T)) != quarter:
            return
        part, i, j = free(cx, cy, w, h, c, s)
        if part > 0.985:
            kind = "casa" if rng.random() < full - 0.5 * (GROVE(cx, cy) > 0.55) else "huerto"
            busy[i, j] = True
            out.append((cx, cy, w, h, turn, kind))
        elif part > 0.12 and max(w, h) > 17.5 and tries < 3:  # medio solar cabe: se parte y se prueba otra vez
            k = 1 if w >= h else 0
            for t in (-0.25, 0.25):
                du, dv = (t * w, 0.0) if k else (0.0, t * h)
                place(cx + du * c - dv * s, cy + du * s + dv * c, w / 2 - 0.1 if k else w, h if k else h / 2 - 0.1, turn, full, quarter, tries + 1)
        elif part > 0.80 and min(w, h) > 10.5 and tries < 4:  # se encoge un poco
            place(cx, cy, w * 0.86, h * 0.86, turn, full, quarter, tries + 1)

    # Primero, lo que falta de las manzanas que se excavaron en Merkes: su contorno es de verdad.
    for ring in PLAN["blocks"]:
        p = np.array(ring)
        a = 14.0
        c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
        u, v = p[:, 0] * c + p[:, 1] * s, -p[:, 0] * s + p[:, 1] * c
        inside = grown(ring, 0)
        w, h, mu, mv = np.ptp(u), np.ptp(v), (u.min() + u.max()) / 2, (v.min() + v.max()) / 2
        for x, y, lw, lh in split(w, h, rng):
            cx, cy = (mu + x) * c - (mv + y) * s, (mu + x) * s + (mv + y) * c
            if inside[int((SPAN - cy) / GAP), int((cx + SPAN) / GAP)]:
                place(cx, cy, lw, lh, a, 0.97, None)
        busy |= grown(ring, 1.6)
    # Y el resto de la ciudad, barrio a barrio.
    for k, (x0, y0, turn, full) in enumerate(QUARTERS):
        c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
        reach, row = 330, -330.0
        while row < reach:
            deep = rng.uniform(40, 62)
            col = -reach + rng.uniform(0, 40)
            while col < reach:
                wide = rng.uniform(44, 74)
                bu, bv, tilt = col + wide / 2, row + deep / 2, turn + rng.normal(0, 1.1)
                bx, by = x0 + bu * c - bv * s, y0 + bu * s + bv * c
                if np.hypot(bx, by) < P.RADIUS + 30 and city(bx, by):
                    ct, st = np.cos(np.radians(tilt)), np.sin(np.radians(tilt))
                    for x, y, w, h in split(wide, deep, rng):
                        place(bx + x * ct - y * st, by + x * st + y * ct, w, h, tilt, full, k)
                col += wide + rng.uniform(3.6, 6.0)
            row += deep + rng.uniform(3.6, 5.6)
    LOTS.write_text(json.dumps([[*(round(float(v), 2) for v in q[:5]), q[5]] for q in out]), encoding="utf-8")
    return out


def city(x, y):
    """Si un sitio queda dentro de las murallas."""
    east = y < 797 + (x - 172) * 0.58 and y > -902 + (x - 300) * 0.4955 and x > np.interp(y, [q[1] for q in reversed(EAST)], [q[0] for q in reversed(EAST)])
    west = y < 404 + (x + 392) * 0.288 and y > -978 + (x - 84) * 0.289 and x < np.interp(y, [q[1] for q in reversed(WEST)], [q[0] for q in reversed(WEST)])
    return bool(east or west)


def draw(path):
    k = 1600 / SIDE
    im = Image.new("RGB", (1600, 1600), (214, 200, 170))
    d = ImageDraw.Draw(im)
    pt = lambda p: [((x + SPAN) / GAP * k, (SPAN - y) / GAP * k) for x, y in p]  # noqa: E731
    for ring in (river(), *MOATS.values()):
        d.polygon(pt(ring), fill=(110, 140, 150))
    for ring in (OUTWORK, TERRACE):
        d.polygon(pt(ring), fill=(180, 150, 110))
    for name in WALLS:
        for q, w in zip(wall_lines(name), (6.5, 3.7, 3.3)):
            d.line(pt(q), fill=(120, 80, 50), width=max(1, round(w * k)))
    for q, w in ((VIA, 20), (CROSS, 20), *STREETS.values()):
        d.line(pt(q), fill=(246, 236, 214), width=max(1, round(w * k)))
    d.line(pt(CANAL), fill=(110, 140, 150), width=2)
    d.line(pt(QUAY_LINE), fill=(90, 50, 40), width=4)
    count = {"casa": 0, "huerto": 0}
    for cx, cy, w, h, turn, kind in lots():
        c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
        q = [(cx + u * c - v * s, cy + u * s + v * c) for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
        d.polygon(pt(q), fill=(176, 130, 92) if kind == "casa" else (120, 146, 84), outline=(120, 84, 56))
        count[kind] += 1
    for b in PLAN["buildings"]:
        d.polygon(pt(b["ring"]), fill=(150, 90, 60))
        for r, o in zip(b["rooms"], b["open"]):
            if o:
                d.polygon(pt(r), fill=(246, 230, 180))
    d.polygon(pt([P.tower(u * 45.7, v * 45.7) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]), fill=(200, 60, 40))
    im.save(path)
    size = np.array([q[2] * q[3] for q in lots() if q[5] == "casa"])
    print(count, "solar medio", round(float(size.mean())), "m²; construido", round(float(size.sum() / 1e4), 1), "ha")


if __name__ == "__main__":
    draw(ROOT / "data/babel/planta/ciudad.png")
