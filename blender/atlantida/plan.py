"""Medidas y lugares de las maquetas de la Atlántida. Aquí no se dibuja nada: es el plano que leen los demás programas.

Hay dos lugares y tres versiones:

- `platon`: la capital que cuenta el Critias. No tiene sitio en el mapa: el punto cero es el centro de la ciudad.
- `evidencia` y `posible`: el banco Majuán, en la boca del estrecho de Gibraltar. Metros al este y al norte de su
  punto más alto, y alturas sobre el mar de hoy: por eso son negativas.

De Platón se respetan los números que da. Lo que él no dice (alturas, rumbos, formas) lo elegimos aquí y lo decimos
en los textos.
"""

from math import cos, radians, sin

PLACE = "atlantida"
ORIGIN = (35.9108, -5.9745)  # cima del banco Majuán

CENTER = (0.0, 0.0)

# Metros que cubre cada imagen que se repite sobre las obras.
TILES = {
    # La ciudad de Platón.
    "muelle": 16.0, "sillar": 8.0, "chapa": 16.0, "metal": 6.0, "teja": 6.0, "losa": 10.0, "cal": 9.0, "cobre": 16.0, "gravel": 15.0, "rock": 15.0,
    # La costa que se hunde.
    "arena": 9.0, "suelo": 11.0, "roca": 7.0, "piel": 3.0,
    "hoja": 4.0,  # las copas de los árboles, en las tres versiones
}
METALS = {"chapa": 0.36, "cobre": 0.34, "metal": 0.30}  # las que son de metal, con su aspereza


def polar(bearing, r):
    """Del rumbo (0 es norte y 90, este) y el radio a metros al este y al norte."""
    return r * sin(radians(bearing)), r * cos(radians(bearing))


# ------------------------------------------------------------------------------------------------
# La ciudad de Platón
# ------------------------------------------------------------------------------------------------
STADION = 185.0  # metros. Los estudiosos dan entre 177 y 197: aquí, el de seis pletros de 30,8
PLETHRON = STADION / 6

# Critias 115e y 116a: isla de cinco estadios, y anillos de uno, dos, dos, tres y tres.
SHORES = [2.5 * STADION, 3.5 * STADION, 5.5 * STADION, 7.5 * STADION, 10.5 * STADION, 13.5 * STADION]
CANAL_WIDE = 3 * PLETHRON  # Critias 115d: tres pletros de ancho y cien pies de hondo
CANAL_DEEP = 30.8
BRIDGE_WIDE = PLETHRON  # 115c
TRACK = (8.5 * STADION, 9.5 * STADION)  # el hipódromo, un estadio de ancho por el centro del anillo grande (117c)
CANAL_SIDE = CANAL_WIDE / 2

# De aquí en adelante, elección nuestra.
LAND = {"isla": 12.0, "dentro": 13.0, "fuera": 11.0, "costa": 8.0}  # altura de los muelles y del suelo
BED = -20.0  # hondura de los anillos de mar
APRON = (-5.0, 16.0, 78.0)  # al pie del muelle hay 5 metros de agua, que bajan hasta el fondo entre esos metros
HILL = [(426.0, 20.0), (384.0, 28.5), (342.0, 37.0), (300.0, 45.0)]  # bancales de la colina: radio y altura
TOP = 45.0
BANK = (13.5, 14.8, 11.8, 9.8)  # taludes del hipódromo: ancho, alto por detrás, alto junto a la pista y altura de la pista
ROAD = 140.0  # rumbo de los puentes y del camino al palacio
PASS_ASIDE = 74.0  # los pasos cubiertos van paralelos a los puentes, a esos metros hacia el sur
WALLS = {  # radio del muro, altura del muro sobre su suelo, separación de las torres
    "bronce": (1935.0, 24.0, 118.0),
    "estano": (1010.0, 22.0, 96.0),
    "oricalco": (454.0, 28.0, 71.0),
}
WALL_WIDE = 7.0
TEMPLE = {"at": (0.0, 176.0), "long": STADION, "wide": STADION / 2, "cornice": 41.0, "top": 54.0}
PARTHENON = {"at": (-108.0, 176.0), "long": 69.5, "wide": 30.9, "top": 18.8}  # con 1,6 metros de gradas
SHRINE = {"at": (0.0, 0.0), "side": 36.0}
PALACE = {"at": (-206.0, 4.0), "size": (168.0, 132.0)}
SPRINGS = {"cold": (188.0, 26.0), "hot": (236.0, 26.0)}
COLUMN = (-58.0, 52.0)
ALTAR = (0.0, 44.0)
GROVE = (32.0, 78.0)  # rumbos entre los que está el bosque sagrado
SHEDS = {"from": 151.0, "to": 209.0, "groups": 6, "each": 8, "pitch": 16.4, "wide": 13.0, "high": 9.0, "deep": 46.0}
QUARRY = 330.0
ELEPHANTS = (150.5, 915.0)

# --- El banco Majuán ------------------------------------------------------------------------------
# Los campamentos suben por el cabo del nordeste hasta la roca más alta. El sitio lo elegimos nosotros: así, desde la
# misma vista, cada altura del mar enseña el suyo. Este, norte, altura del suelo y radio de lo llano.
CAMPS = {
    "playa": (1262.0, -427.0, -98.5, 21.0),
    "ladera": (1256.0, -482.0, -90.0, 14.0),
    "alto": (1240.0, -558.0, -81.9, 12.0),
}
SUMMIT = (1040.0, -845.0)  # la roca más alta, a 71 metros bajo el mar de hoy
PASS = (125.0, -810.0)  # la lengua baja que une la roca con la isla
COVE = (900.0, 700.0)  # la cala de las focas
STRIKE = 50.0  # rumbo de las capas de roca
FOCUS = [(1275.0, -402.0), (1262.0, -427.0), (1256.0, -482.0), (1235.0, -540.0), (1203.0, -592.0), (1160.0, -650.0), (1108.0, -735.0), (1050.0, -838.0)]  # el cabo y la última roca, que se ven de cerca

ISLAND = {
    "CENTER": (0.0, 0.0), "RADIUS": 2700.0, "HALF": 2736.0, "STEP": 2.25,
    "WATER": -101.0, "EDGE_TOP": -110.0, "FLOOR": -340.0, "ZONES": {}, "GREEN": None, "GRAIN": 1.0,
}

# --- Lo que cambia de una versión a otra ------------------------------------------------------------
VERSIONS = {
    "platon": {
        "RADIUS": 3000.0, "HALF": 3040.0, "STEP": 2.5, "WATER": 0.0, "EDGE_TOP": 22.0, "FLOOR": -140.0, "GRAIN": 0.9, "PEAK": 2.0,
        "ZONES": {"canal": [(-CANAL_WIDE / 2, -2996.0), (CANAL_WIDE / 2, -2996.0), (CANAL_WIDE / 2, -2496.0), (-CANAL_WIDE / 2, -2496.0)]},
        "GREEN": {"piece": "jardines", "bare": [0.36, 0.29, 0.19]},
        "LIGHT": {
            "azimuth": 219, "height": 21,
            "sun": (1.0, 0.77, 0.50), "power": 3.7, "disc": 0.8,
            "sky": (0.42, 0.56, 1.0), "glow": 0.42,
            "water": {"shallow": (0.05, 0.22, 0.24), "deep": (0.008, 0.048, 0.09), "clear": 6, "rough": 0.34, "foam": 0.25, "surf": 1.6},
            "air": {"zenith": (0.11, 0.23, 0.50), "horizon": (0.66, 0.55, 0.47), "haze": 9000.0},
        },
    },
    "evidencia": {
        **ISLAND, "PEAK": 1.6,
        "LIGHT": {
            "azimuth": 235, "height": 30,
            "sun": (1.0, 0.88, 0.70), "power": 3.3, "disc": 0.8,
            "sky": (0.46, 0.62, 1.0), "glow": 0.33,
            "water": {"shallow": (0.08, 0.32, 0.32), "deep": (0.007, 0.048, 0.092), "clear": 18, "rough": 0.34, "waves": 20, "foam": 0.6, "surf": 0.35},
            "air": {"zenith": (0.09, 0.22, 0.52), "horizon": (0.62, 0.72, 0.86), "haze": 14000.0},
        },
    },
    "posible": {
        **ISLAND, "PEAK": 2.4,
        "LIGHT": {
            "azimuth": 288, "height": 13,
            "sun": (1.0, 0.62, 0.36), "power": 5.4, "disc": 1.0,
            "sky": (0.42, 0.50, 0.90), "glow": 0.55,
            "water": {"shallow": (0.055, 0.20, 0.21), "deep": (0.010, 0.040, 0.078), "clear": 15, "rough": 0.38, "waves": 24, "foam": 0.7, "surf": 0.5},
            "air": {"zenith": (0.10, 0.17, 0.40), "horizon": (0.86, 0.50, 0.30), "haze": 8000.0},
        },
    },
}
RADIUS, HALF, FLOOR, EDGE_TOP, WATER = 3000.0, 3040.0, -140.0, 22.0, 0.0
LIGHT = VERSIONS["platon"]["LIGHT"]
