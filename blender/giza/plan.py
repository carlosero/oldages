"""Medidas y lugares de la maqueta de Giza. Aquí no se dibuja nada: es el plano que leen los demás programas.

Las coordenadas van en metros desde el centro de la Gran Pirámide: (este, norte). Las alturas
van en metros sobre el nivel del mar. De dónde sale cada una:

- [L14] Lehner 2014, AERAGRAM 15-1&2. Alturas del agua, del templo y de los muros, y forma del
  puerto. La orilla se leyó de su figura de la crecida, con un error de 10 a 40 m.
- [P83] Petrie 1883. Medidas de la Gran Pirámide y distancias entre las tres.
- [H98] Hawass 1998. Restos de la rampa y su recorrido propuesto.
- [LQ]  Lehner, página de AERA sobre la cantera de la Gran Pirámide.
- [M15] Mapa 1:5.000 de 1977 reproducido en L14, página 15. Error de unos 10 m.

Lo que no lleva sigla es una elección del proyecto para que la escena se entienda.
"""

from math import radians, tan

PLACE = "giza"
ORIGIN = (29.979175, 31.134358)  # latitud y longitud del punto (0, 0)

# --- El disco -------------------------------------------------------------------------------
CENTER = (380.0, -200.0)
RADIUS = 1200.0
HALF = 1216.0  # media anchura del cuadrado que cubren las imágenes del terreno
FLOOR = -46.0  # cara de abajo de la maqueta
EDGE_TOP = 90.0  # altura a la que llega la imagen del corte
# Metros que cubre cada imagen que se repite sobre las obras.
TILES = {"casing": 26.0, "masonry": 22.0, "adobe": 9.0, "rock": 15.0, "earth": 14.0}

# --- Agua [L14] -----------------------------------------------------------------------------
FLOOD = WATER = 13.5
PLAIN = 12.0
CANAL_BED = 4.0
MARINA_BED = (7.3, 4.1)  # norte y sur

# --- Gran Pirámide [P83] --------------------------------------------------------------------
BASE = 230.33
HEIGHT = 146.6
PLATEAU = 60.0  # altura de su base sobre el mar
HALF_BASE = BASE / 2
SLOPE = 51.844  # grados
BUILT = 60.0  # hasta dónde va la obra
KHAFRE = {"at": (-334.4, -353.9), "base": 215.25, "height": 143.5, "level": 70.0}
MENKAURE = {"at": (-574.4, -739.2), "base": 104.6, "height": 65.0, "level": 71.0}


def half_at(z: float) -> float:
    """Media anchura de la Gran Pirámide a una altura sobre su base."""
    return HALF_BASE * (1 - z / HEIGHT)

# --- Pirámides de las reinas [M15] ----------------------------------------------------------
QUEENS = [
    {"at": (185.0, -42.0), "base": 47.5, "built": 30.0},
    {"at": (185.0, -95.0), "base": 47.5, "built": 19.0},
    {"at": (185.0, -148.0), "base": 46.5, "built": 8.0},
]

# --- Orilla de la crecida [L14] ---------------------------------------------------------------
# Tierra seca al oeste: baja por la bahía del norte, rodea la península y sigue por la lengua del sur.
SHORE = [
    (330, 1500), (330, 1250), (325, 1025), (315, 925), (150, 765), (75, 625), (78, 505), (145, 402),
    (252, 300), (376, 212), (495, 158), (604, 144), (690, 158), (760, 192), (798, 230),
    (795, 300), (715, 385), (630, 385), (580, 410), (575, 465), (660, 515), (740, 540), (800, 500),
    (825, 430), (838, 350), (868, 318), (892, 285), (900, 235), (925, 120), (955, -20), (1050, -25),
    (1130, -25), (1170, -75), (1155, -150), (1060, -220), (1025, -320), (995, -400), (935, -450),
    (785, -455), (690, -458), (612, -460), (602, -424), (472, -424), (460, -470), (455, -600),
    (455, -742), (600, -748), (612, -700), (607, -645), (660, -595), (795, -575), (915, -595),
    (965, -625), (990, -705), (955, -760), (855, -762), (775, -800), (757, -855), (820, -870),
    (890, -865), (932, -895), (928, -960), (815, -995), (700, -1015), (632, -1050), (600, -1095),
    (670, -1120), (795, -1160), (860, -1240), (900, -1500), (-1700, -1500), (-1700, 1500),
]
ISLANDS = {
    "sissi": [(1255, 85), (1290, 128), (1365, 150), (1560, 115), (1680, 50), (1700, -115), (1545, -190),
              (1385, -205), (1355, -175), (1350, -60), (1268, 35)],
    "batran": [(1440, -800), (1410, -645), (1430, -550), (1485, -500), (1645, -445), (1760, -440), (1760, -900)],
    "sur": [(1010, -1500), (1035, -1230), (1078, -1060), (1050, -905), (1098, -800), (1160, -790), (1236, -850),
            (1310, -838), (1375, -905), (1360, -1060), (1290, -1180), (1310, -1500)],
}
# Esquinas que son obra de piedra y no se redondean: el muelle de la cabecera del canal.
QUAY = [(612, -460), (602, -424), (472, -424), (460, -470), (455, -600), (455, -742), (600, -748), (612, -700)]

# Zonas dragadas, donde caben los barcos de carga.
MARINA = [(912, 225), (900, 330), (1020, 412), (1240, 532), (1282, 470), (1335, 330), (1300, 175), (1240, 80),
          (1262, -20), (1318, -90), (1335, -190), (1180, -190), (1190, -60), (1130, -5), (960, 0), (935, 110)]
CANAL = [(470, -432), (600, -432), (622, -475), (800, -472), (940, -468), (1012, -410), (1060, -300), (1160, -190),
         (1300, -150), (1345, -190), (1420, -225), (1800, -190), (1800, -430), (1480, -485), (1405, -560), (1390, -760),
         (1240, -800), (1080, -745), (1010, -640), (920, -580), (795, -560), (655, -580), (592, -640), (596, -735),
         (465, -732), (466, -600)]
ZONES = {"canal": [CANAL, MARINA]}  # agua dibujada a partir de una hipótesis: al tocarla se lee «canal»

# --- Dársena [M15] [L14] --------------------------------------------------------------------
DIKES = [
    [(858, 326), (1000, 418)],
    [(1046, 446), (1267, 566)],
    [(1267, 566), (1392, 282)],
]
DIKE_TOP = 15.0  # cimiento de los muros hallados
# Los tres tramos hallados: centro, largo y hacia dónde corren (metros este, metros norte).
FOUND_WALLS = [
    {"at": (1098, 474), "length": 34.0, "along": (221, 120)},
    {"at": (1327, 430), "length": 70.0, "along": (125, -284)},
    {"at": (1297, 116), "length": 34.0, "along": (458, 180)},
]

# --- Templo del valle y calzada ---------------------------------------------------------------
VALLEY_TEMPLE = {"at": (848.0, 256.0), "size": (56.0, 46.0), "level": 14.5}
# Sale recta 14 grados al norte del este y dobla en el último tramo.
CAUSEWAY = [(172.0, 0.0), (764.0, 148.0), (838.0, 238.0)]
UPPER_TEMPLE = {"at": (147.0, 0.0), "size": (40.0, 52.0)}

# --- Cantera [LQ] -----------------------------------------------------------------------------
# Al sur de la pirámide y abierta hacia el sureste, por donde sale la piedra.
QUARRY = [(-75, -262), (60, -254), (150, -262), (162, -396), (250, -430), (338, -462), (336, -556), (200, -566),
          (40, -562), (-58, -506)]
QUARRY_FLOOR = 28.0

# --- Rampas [H98] -----------------------------------------------------------------------------
# Sube recta desde la cantera hasta la esquina suroeste, sigue apoyada en la cara oeste y termina
# en la norte. Así quedan a la vista las caras sur y este.
RAMP_START = (-116.0, -345.0)  # donde la línea de la rampa sale del terreno
RAMP_CORNER = 30.0  # altura a la que llega a la esquina suroeste
RAMP_NEXT = 49.5  # altura en la esquina noroeste
RAMP_WIDTH = 13.0
# Camino de tierra desde la cabecera del canal hasta el pie de la rampa: este, norte y altura.
HAUL_ROAD = [(466.0, -604.0, 14.6), (400.0, -592.0, 18.5), (335.0, -590.0, 23.0), (200.0, -606.0, 32.0),
             (60.0, -612.0, 40.5), (-62.0, -578.0, 48.0), (-116.0, -506.0, 53.0), (-118.0, -432.0, 58.2), (-116.0, -345.0, 63.8)]

# --- Tumbas [M15] -----------------------------------------------------------------------------
EAST_TOMBS = {"x": [237.0, 278.0, 322.0, 366.0], "y": [-58.0, -152.0], "size": (17.0, 82.0), "height": 6.5}
WEST_TOMBS = [
    {"from": (-405.0, -78.0), "columns": 9, "rows": 4, "step": (23.0, 37.0), "size": (9.0, 24.0), "height": 4.2},
    {"from": (-440.0, 92.0), "columns": 5, "rows": 3, "step": (25.0, 34.0), "size": (10.0, 23.0), "height": 4.0},
    {"from": (-300.0, 96.0), "columns": 5, "rows": 3, "step": (24.0, 33.0), "size": (9.0, 20.0), "height": 4.0},
]

# --- Ciudad de los obreros, poblado y taller ---------------------------------------------------
TOWN = {"from": (548.0, -1000.0), "to": (770.0, -806.0), "level": 16.2}
HAMLET = {"at": (778.0, -205.0), "level": 15.2}
BIG_BUILDING = {"at": (908.0, -172.0), "size": (58.0, 104.0), "angle": 12.0, "level": 15.0}
COPPER = {"at": (742.0, -388.0), "level": 15.0}

# --- Alterwelt ----------------------------------------------------------------------------------
# Nada de esto está medido: son sitios elegidos para que la escena del relato se entienda.
SPHINX = {"at": (318.0, -432.0), "length": 73.5, "level": 21.0}
TALE_BUILT = 118.0  # hasta dónde va la Gran Pirámide en el relato
TIPS = {"khafre": (-334.4, -353.9, 213.5), "menkaure": (-574.4, -739.2, 136.0)}
OBELISKS = [(560.0, -300.0), (850.0, -670.0), (640.0, -782.0), (905.0, -120.0), (420.0, -650.0)]
OBELISK_TOP = 41.5
# Vuelo de los bloques: del patio de piedra a la cima, con la altura en metros sobre el mar.
FLIGHT = [(112.0, -520.0, 52.0), (100.0, -478.0, 62.0), (78.0, -418.0, 84.0), (44.0, -330.0, 112.0), (18.0, -232.0, 146.0),
          (2.0, -140.0, 174.0), (-2.0, -62.0, 190.0), (0.0, -14.0, 187.0)]

# --- Lo que cambia de una versión a otra ----------------------------------------------------------
NILE = {"shallow": (0.12, 0.112, 0.062), "deep": (0.036, 0.058, 0.046), "clear": 0.6667, "rough": 0.34, "waves": 41}
BARE = (0.36, 0.27, 0.15)  # el color del suelo donde se quita el verde
VERSIONS = {
    "measured": {
        # Sol del equinoccio, a media tarde.
        "LIGHT": {"azimuth": 226, "height": 47, "sun": (1.0, 0.90, 0.74), "power": 3.1, "disc": 0.9,
                  "sky": (0.50, 0.66, 1.0), "glow": 0.30, "spark": (9, 7.6, 5.6), "water": NILE},
        "GREEN": {"piece": "plantas", "bare": BARE},
    },
    "tale": {
        # Noche de luna.
        "LIGHT": {"azimuth": 212, "height": 41, "sun": (0.46, 0.66, 1.0), "power": 1.30, "disc": 1.2,
                  "sky": (0.36, 0.52, 1.0), "glow": 0.20, "spark": (1, 1.4, 2.1), "water": NILE},
        "GREEN": {"piece": "agua", "bare": BARE},
    },
}

assert abs(tan(radians(SLOPE)) - HEIGHT / HALF_BASE) < 0.01
