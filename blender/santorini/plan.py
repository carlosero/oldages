"""Medidas y lugares de las dos maquetas de Santorini. Aquí no se dibuja nada: es el plano que leen los demás programas.

Las coordenadas van en metros al este y al norte de un punto dentro de la excavación de Akrotiri, y las alturas,
sobre el nivel del mar. Las posiciones están en `medidas.json`. De dónde salen:

- [D16] Doumas 2016, «Prehistoric Thera». Los planos de Clairy Palyvou, ajustados al techo moderno de OpenStreetMap,
  la costa antigua, la altura de Xeste 3 y qué había en cada cuarto.
- [K18] Karátson y otros 2018 (CC BY 4.0). La isla antes de la erupción: laguna, islote y costa perdida.
- [N16] Nomikou y otros 2016. Dónde estaba la boca.

Lo que no lleva sigla es una elección del proyecto para que la escena se entienda.
"""

import json
from pathlib import Path

PLACE = "santorini"
ORIGIN = (36.3515, 25.4035)  # latitud y longitud del punto (0, 0)
MAP = json.loads((Path(__file__).resolve().parent / "medidas.json").read_text(encoding="utf-8"))

WATER = 0.0
# Metros que cubre cada imagen que se repite sobre las obras.
TILES = {"muro": 3.0, "sillar": 5.0, "revoque": 6.0, "cal": 5.0, "azotea": 9.36, "losas": 6.0, "frescos": 1.0, "rock": 9.0,
         "tapa": 12600.0, "pomez": 14.0}

# --- La isla entera -----------------------------------------------------------------------------
DRIFT = {"at": (-6.0, 70.0), "reach": 262.0, "deep": 2.4}  # suelo de pómez alrededor de Akrotiri: centro, radio y metros caídos a esa hora
TAPA = (-7000.0, 300.0)  # esquina de la imagen de la tierra que se hundió; mide `TILES["tapa"]` de lado
VENT = (1615.0, 7102.0)  # boca de las primeras fases [N16]
ISLET = (-1139.0, 7368.0)  # centro del volcán pequeño de la laguna [K18]
VILLAGE = (-4754.0, 6813.0)  # aldea en ruinas de Therasia
BAY = [(-5350, 12080), (-3100, 12450), (-2500, 12700), (900, 12600), (2400, 11000), (2700, 9000), (3400, 7000), (3800, 4000), (2400, 1100), (0, 700),
       (-2000, 1000), (-3500, 900), (-4300, 1000), (-5350, 3400), (-4750, 6300), (-5400, 8400), (-5100, 10200), (-5400, 11900)]  # lo que hoy es bahía, con sus acantilados
LOST = [(-5659, 7407), (-5893, 7169), (-5661, 4817), (-5050, 3300), (-4628, 2400), (-4300, 1250), (-3000, 1200), (-1500, 1500), (0, 3000), (-2000, 6000), (-4700, 7600)]  # costado perdido [K18]
LAGOON = [(-3548, 11850), (-2516, 11785), (-1565, 11777), (-280, 11797), (803, 11983), (1270, 11283), (1729, 10594), (1634, 10144), (1051, 8652), (1450, 8450), (1220, 7750),
          (1080, 7100), (1240, 6350), (1800, 5700), (2300, 5150), (2187, 4747), (1516, 4373), (873, 3802), (-244, 3714), (-1529, 3759), (-2128, 4291), (-2710, 4622), (-3302, 5735),
          (-3611, 7054), (-4143, 8908), (-4272, 9144), (-3370, 9369), (-3222, 9798), (-3392, 10818)]  # orilla de la laguna [K18], recortada junto a la boca [N16]
CHANNEL = [(-3000, 11300), (-3700, 11500), (-4500, 11950), (-5000, 12700)]  # salida al mar: su sitio no se conoce
CREST = [[(-4700, 6500, 175), (-4950, 5300, 190), (-4500, 4000, 215), (-3800, 2800, 225), (-3000, 2150, 200), (-2000, 1900, 180)],
         [(-4500, 10700, 60), (-4100, 11200, 40)], [(-3250, 12000, 60), (-3150, 12300, 90)]]  # alturas elegidas

# --- Lo que cambia de una versión a otra ------------------------------------------------------
ZONES = {}  # trozos de agua que son otra pieza: solo en la isla entera
VERSIONS = {
    "evidencia": {  # la ciudad, una mañana de primeros de septiembre, sobre las nueve y media de sol
        "CENTER": (-10.0, -5.0), "RADIUS": 270.0, "HALF": 274.0, "FLOOR": -34.0, "EDGE_TOP": 38.0, "GRAIN": 0.30,
        "LIGHT": {
            "azimuth": 128, "height": 40, "sun": (1.0, 0.90, 0.75), "power": 3.25, "disc": 0.9,
            "sky": (0.50, 0.66, 1.0), "glow": 0.34,
            "water": {"shallow": (0.10, 0.34, 0.36), "deep": (0.01, 0.07, 0.16), "clear": 3.4, "foam": 0.34, "surf": 0.16},
        },
    },
    "erupcion": {  # la isla entera, más o menos una hora antes de ponerse el sol
        "CENTER": (224.0, 6159.0), "RADIUS": 11000.0, "HALF": 11165.0, "FLOOR": -1500.0, "EDGE_TOP": 60.0, "ZONES": {"laguna": LAGOON},
        "LIGHT": {
            "azimuth": 287, "height": 14, "sun": (1.0, 0.76, 0.52), "power": 3.9, "disc": 1.2,
            "sky": (0.44, 0.49, 0.62), "glow": 0.44,
            "water": {"shallow": (0.10, 0.22, 0.24), "deep": (0.02, 0.05, 0.085), "clear": 9, "foam": 0.35, "surf": 5},
            "air": {"zenith": (0.10, 0.11, 0.17), "horizon": (0.62, 0.36, 0.20), "haze": 26000, "stars": 0},
        },
    },
}

# --- La ciudad: suelo -------------------------------------------------------------------------
COAST = MAP["costa"]  # orilla de entonces [D16]
GROUND = MAP["suelo"]  # alturas: solo la de Xeste 3 está medida [D16]
COVES = {  # el fondo de las dos calas, donde hay playa; lo demás de la orilla es roca
    "oeste": [(-206, 126), (-172, 132), (-141, 120), (-123, 101), (-108, 62)],
    "este": [(108, 14), (114, 36), (139, 45), (170, 28), (200, 11)],
}
STREETS = {  # eje, con la altura de la losa; ancho en metros [D16]
    "telchines": {"line": [(-21.6, 29.5, 22.25), (-22.0, 18.0, 21.75), (-23.2, 8.0, 21.25), (-22.9, -4.0, 20.6), (-21.4, -12.0, 19.95), (-19.8, -21.0, 19.15)], "wide": 2.3},
    "dactilos": {"line": [(1.4, 97.0, 24.5), (2.75, 93.0, 24.35), (1.9, 85.0, 24.05), (2.7, 80.0, 23.8), (1.3, 72.0, 23.4), (0.9, 64.0, 22.9), (1.6, 58.0, 22.3)], "wide": 1.9},
    "curetes": {"line": [(-4.6, -18.5, 18.3), (-1.6, -23.0, 17.5), (0.0, -28.0, 16.7)], "wide": 1.8},
}
SQUARES = {  # contorno y altura [D16]
    "triangular": {"ring": [(-25.5, 30.0), (-20.6, 29.4), (-20.2, 35.6), (-16.4, 34.4), (-13.0, 44.6), (-11.4, 48.0), (-13.4, 47.6), (-25.0, 39.6)], "level": 22.45},
    "cenotafio": {"ring": [(-1.6, 51.0), (0.4, 45.4), (8.0, 44.6), (9.4, 57.6), (-2.6, 58.6), (-6.8, 52.4)], "level": 22.2},
    "cuernos": {"ring": [(8.4, 28.6), (18.6, 28.2), (18.8, 37.6), (8.4, 39.0)], "level": 19.2},
}
DRAIN = {"line": [(-21.7, 26.2), (-21.95, 20.4)], "wide": 0.62, "deep": 0.75}  # tramo abierto de la alcantarilla

# --- La ciudad: el resto, supuesto --------------------------------------------------------------
# Trozos de ciudad entre calles, rodeando lo excavado. Dentro de cada uno, `lots.py` reparte las casas.
BLOCKS = {
    "sur-a": [(-77, -32), (-72, -58), (-48, -80), (-15, -88), (-13, -31.5)],
    "sur-b": [(-10.5, -32.5), (-12, -88), (28, -84), (54, -68), (62, -46), (28, -38.5)],
    "este-a": [(28.5, -36), (63, -43.5), (78, -12), (80, 14), (31, 14)],
    "este-b": [(5.0, -3.5), (26, -9), (27.5, 6.4), (5.0, 6.4)],
    "este-c": [(33, 16.8), (80, 16.8), (82, 58), (33.5, 58)],
    "este-d": [(13, 41.5), (30.8, 41.5), (30.8, 58), (13, 58)],
    "este-e": [(6.6, 61), (33.6, 61), (33.6, 80.8), (7.4, 80.8)],
    "este-f": [(36.4, 61), (82, 61), (78, 92), (36.4, 92)],
    "este-h": [(4.6, 85.3), (13.0, 84.5), (13.0, 92.2), (5.3, 92.6)],
    "este-i": [(7.4, 18.2), (17.7, 18.2), (17.7, 24.5), (10.0, 25.5), (7.4, 25.5)],
    "ancla": [(-37.0, 29.6), (-26.5, 31.1), (-29.7, 39.0), (-37.0, 40.4)],
    "centro-a": [(-2.9, -3.8), (2.7, -4.6), (2.7, 14.6), (-2.9, 14.6)],
    "centro-b": [(-0.6, 17.4), (3.8, 17.4), (4.0, 27.2), (-0.4, 27.2)],
    "centro-c": [(22.8, 8.6), (29.0, 8.2), (30.6, 15.4), (30.6, 19.4), (22.8, 19.4)],
    "centro-d": [(-38.2, 42.6), (-33.4, 42.6), (-32.4, 50), (-32.4, 57.4), (-38.2, 57.4)],
    "centro-e": [(-18.6, -6.2), (-11.3, -6.2), (-11.3, -15.6), (-17.0, -16.2)],
    "centro-f": [(-28.4, -18.4), (-23.6, -18.4), (-22.0, -29.4), (-28.4, -29.4)],
    "centro-g": [(4.9, 8.4), (8.6, 8.4), (8.6, 16.6), (4.9, 16.6)],
    "este-g": [(19, 90), (33.6, 90), (34.6, 128), (20, 128)],
    "oeste-a": [(-50, 59), (-30, 59), (-30, 84), (-46, 84)],
    "oeste-b": [(-27.4, 70.8), (-18, 70.8), (-16.4, 84), (-27.4, 84)],
    "oeste-c": [(-56, 15), (-39, 15), (-40, 56), (-54, 56)],
    "oeste-d": [(-36.4, 15.4), (-24.6, 15.4), (-24.4, 28), (-36.4, 25.6)],
    "oeste-e": [(-56, -10.2), (-34, -10.2), (-34, 12.4), (-57, 12.4)],
    "oeste-f": [(-80, -29), (-57.6, -29), (-59.2, 12), (-83, 8)],
    "oeste-g": [(-83, 11), (-59.2, 15), (-56.8, 56), (-80, 50)],
    "oeste-h": [(-78, 53), (-53, 59), (-49, 84), (-73, 84)],
    "norte-a": [(-76, 87), (-45, 87), (-44.6, 128), (-82, 122)],
    "norte-b": [(-42, 87), (-3.6, 87), (-5, 128), (-42, 128)],
    "norte-c": [(-2.4, 114), (17.4, 114), (17.4, 128), (-2.4, 128)],
    "norte-d": [(37, 95), (78, 95), (84, 128), (37.4, 128)],
    "norte-e": [(-84, 125), (-44.6, 131), (-46, 170), (-92, 162)],
    "norte-f": [(-42, 131), (-4.6, 131), (-5.4, 170), (-43.4, 170)],
    "norte-g": [(-2, 131), (36, 131), (40, 170), (-2.8, 170)],
    "norte-h": [(38.8, 131), (86, 131), (92, 166), (42.8, 170)],
    "norte-i": [(-90, 166), (-46, 173), (-48, 212), (-90, 205)],
    "norte-j": [(-43.4, 173), (-5.4, 173), (-6.4, 212), (-45.4, 212)],
    "norte-k": [(-2.8, 173), (41, 173), (46, 212), (-3.8, 212)],
    "norte-l": [(43.8, 173), (90, 169), (90, 205), (48.8, 212)],
    "norte-m": [(-76, 211), (-48, 215), (-48, 252), (-62, 248)],
    "norte-n": [(-45.4, 215), (-6.4, 215), (-6.6, 256), (-45.4, 254)],
    "norte-o": [(-3.8, 215), (46, 215), (46, 249), (-4, 256)],
    "norte-p": [(48.8, 215), (78, 209), (74, 234), (49.6, 246)],
}
LOW = {"centro-a": 2, "centro-b": 2, "centro-d": 2, "centro-e": 2, "centro-f": 1, "centro-g": 1}  # pisos como mucho, para no tapar lo hallado
FORGE = {"at": (46.0, -4.0), "size": (8.0, 6.0), "turn": 8.0}  # patio del taller de metal: su sitio no se conoce
PATHS = [  # caminos de tierra: línea y ancho en metros
    ([(-79, 82), (-92, 92), (-112, 104), (-128, 108), (-150, 128)], 4.0),
    ([(83, 56), (96, 50), (108, 48), (124, 52), (150, 52)], 3.6),
    ([(-91, 164), (-120, 160), (-165, 156), (-200, 178), (-236, 206), (-262, 224)], 2.8),
    ([(92, 134), (124, 130), (150, 142), (196, 152), (262, 158)], 2.8),
    ([(-46, 214), (-60, 256), (-66, 275)], 3.0),
    ([(47, 212), (62, 262), (64, 275)], 3.0),
]
FIELDS = [  # laderas con bancales, fuera de la ciudad
    [(-262, 262), (-262, 150), (-214, 156), (-150, 142), (-112, 132), (-98, 170), (-97, 262)],
    [(98, 262), (96, 160), (88, 96), (96, 64), (140, 62), (196, 34), (268, 10), (268, 262)],
]
