"""Medidas y lugares de las maquetas de Babel. Aquí no se dibuja nada: es el plano que leen los demás programas.

Las coordenadas van en metros al este y al norte del centro de Etemenanki, la torre real de Babilonia. La altura
cero es la de los excavadores, 25,5 metros sobre el mar. De dónde sale cada medida:

- [MAP] Pedersén, «Babylon Maps» (CC BY 4.0). Orillas, muros y calles, calcados de sus planos. Error de 0,2 a 1 m.
- [P21] Pedersén 2021. Niveles del suelo, tamaños y recuento de ladrillos.
- [P24] Pedersén 2024. Las terrazas de la torre, leídas en una estela atribuida a Nabucodonosor II.
- [M10] Montero Fenollós 2010. Los peldaños y las otras alturas posibles.
- [K14] Koldewey 1914. Ladrillos, juntas de betún y esteras de caña.

Lo que no lleva sigla es una elección del proyecto para que la escena se entienda.
"""

from math import cos, radians, sin

PLACE = "babel"
ORIGIN = (32.53635, 44.42110)  # latitud y longitud del centro de la torre [MAP]

# --- El disco: el mismo en las tres versiones --------------------------------------------------
CENTER = (0.0, 0.0)
RADIUS = 1100.0
HALF = 1116.0
FLOOR = -60.0
EDGE_TOP = 24.0
WATER = -1.6  # el río en verano; en primavera subía algo más de un metro [P21]
GRAIN = 0.62  # el grano del suelo, más fino que en Giza: aquí se mira desde más cerca

# Metros que cubre cada imagen que se repite sobre las obras.
TILES = {"ladrillo": 8.0, "adobe": 8.0, "revoque": 10.0, "estera": 4.0, "cal": 10.0, "losas": 8.0, "azul": 4.0, "vidriado": 8.0}

# --- El giro de la torre [MAP] -------------------------------------------------------------------
# La fachada sur mira a 165,6 grados. Casi toda la ciudad sigue el mismo giro.
TURN = 14.38


def tower(u, v, turn=TURN):
    """De metros a lo ancho y a lo hondo de la torre a metros al este y al norte."""
    c, s = cos(radians(turn)), sin(radians(turn))
    return u * c - v * s, u * s + v * c


# --- El Éufrates [MAP] ------------------------------------------------------------------------------
# Las dos orillas para cada norte. La del oeste no se ha excavado: es aproximada.
RIVER_Y = [1300, 1200, 1000, 800, 600, 400, 200, 0, -200, -400, -600, -800, -1000, -1200, -1300]
RIVER_W = [-224, -272, -368, -394, -380, -339, -295, -260, -221, -184, -114, 9, 157, 314, 392]
RIVER_E = [-123, -145, -189, -286, -271, -215, -186, -157, -118, -76, 9, 140, 295, 443, 517]
BED = -7.0

# --- Etemenanki [P24], a escala de los 91,5 metros que mide la base excavada --------------------------
BASE = 91.5
FOOT = -1.3
STEPS = [(91.5, 27.1, 11), (80.5, 9.5, 9), (71.0, 8.8, 8), (61.5, 8.8, 7), (51.2, 8.8, 6), (40.3, 8.1, 5)]  # ancho, alto y entrantes por cara
TEMPLE = (28.5, 20.4)
CORE = 60.0  # lado del núcleo de adobe
WALK = 5.0  # andén de cada terraza: cuatro metros de paso y uno de pretil
STAIR = {"start": 51.6, "wide": 7.6, "rise": 0.18, "tread": 0.32}  # la central arranca a esos metros de la fachada [P21]; peldaños [M10]
SIDE_STAIR = 1.9  # lo que las laterales asoman más allá de las esquinas

# --- La obra del Génesis: nada de esto está en el texto ------------------------------------------------
KILNS = {"from": (126.0, -62.0), "columns": 7, "rows": 2, "step": (16.4, 25.0), "size": (10.5, 5.6, 4.2), "turn": TURN}
DRYING = [  # eras donde se seca el ladrillo: centro, ancho, fondo
    ((86.0, -168.0), 62.0, 44.0), ((160.0, -176.0), 62.0, 44.0), ((234.0, -178.0), 58.0, 44.0),
    ((96.0, -228.0), 62.0, 48.0), ((172.0, -236.0), 64.0, 48.0),
]
PITS = [(18, -282), (52, -268), (118, -286), (176, -300), (204, -340), (168, -392), (92, -410), (24, -392), (-6, -340)]
ZONES = {"barro": [(-60, -450), (250, -450), (250, -238), (-60, -238)]}  # el agua del fondo de las zanjas es otra pieza que la del río
MUD = [(142.0, -122.0, 5.2), (158.0, -130.0, 4.4), (128.0, -134.0, 4.6), (20.0, -190.0, 5.0), (34.0, -238.0, 4.6), (202.0, -140.0, 4.8)]  # pisaderos: centro y radio
LANDING = (-139.0, -112.0)  # embarcadero del betún
BITUMEN = [(-92.0, -92.0), (-83.0, -99.0), (-96.0, -104.0), (-86.0, -112.0)]
POTS = [(-74.0, -92.0), (-69.0, -97.0), (-73.0, -103.0), (-64.0, -91.0), (-78.0, -86.0), (-66.0, -106.0)]  # calderos
STRAW = [(48.0, -210.0), (56.0, -216.0), (208.0, -214.0), (140.0, -262.0), (216.0, -150.0), (-20.0, -196.0)]
SPENT = [(112.0, -108.0), (92.0, -34.0), (240.0, -72.0), (112.0, -30.0)]  # donde hubo hornos que ya se deshicieron
CAMP = (392.0, 40.0)
NEW_TOWN = {"from": (92.0, 58.0), "to": (326.0, 262.0)}

# --- Jubileos: la altura es del texto; lo que hay por debajo de la aguja, nuestro -----------------------
CUBIT = 0.448  # el codo del túnel de Siloé
TALL = 5433 * CUBIT + 0.15
NEEDLE = 67.0  # 203 ladrillos de 33 centímetros
SPREAD = [(216.0, 140.0), (192.0, 170.0), (168.0, 200.0), (144.0, 230.0), (120.0, 260.0), (92.0, 290.0)]
YEARS = 43
RAMP = {"wide": 7.0, "thick": 2.6, "turns": (6, 8, 10, 14, 19, 27, 141)}  # lados que da la cuesta en cada tramo: al 11 %, 22 kilómetros
J_KILNS = {"from": (214.0, -62.0), "columns": 10, "rows": 2, "step": (17.0, 25.0), "size": (10.5, 5.6, 4.2), "turn": TURN}
J_MUD = [(24.0, -214.0, 5.0), (38.0, -240.0, 4.6), (226.0, -122.0, 5.0), (248.0, -128.0, 4.6), (6.0, -190.0, 4.6)]
J_BITUMEN = [(-100.0, -158.0), (-90.0, -165.0), (-104.0, -171.0), (-92.0, -177.0)]
J_POTS = [(-66.0, -158.0), (-58.0, -164.0), (-73.0, -166.0), (-49.0, -157.0), (-63.0, -171.0), (-80.0, -159.0)]
J_STRAW = [(30.0, -206.0), (44.0, -212.0), (128.0, -202.0), (240.0, -134.0), (198.0, -214.0)]
J_SPENT = [(200.0, -110.0), (190.0, -134.0), (404.0, -34.0), (386.0, -70.0)]
J_DRYING = [((64.0, -172.0), 62.0, 44.0), ((134.0, -172.0), 62.0, 44.0), ((206.0, -170.0), 62.0, 44.0), ((92.0, -228.0), 62.0, 46.0), ((166.0, -230.0), 62.0, 46.0)]
CLOUDS = {"height": 1340.0, "thick": 130.0, "reach": 940.0, "hole": 70.0}
SMALL_TOWER = (-620.0, -400.0)  # siluetas para comparar
BURJ = (-560.0, 120.0)

# --- La luz de cada versión -----------------------------------------------------------------------------
RIVER = {"shallow": (0.118, 0.112, 0.070), "deep": (0.034, 0.058, 0.052), "clear": 0.8, "rough": 0.21, "waves": 19}
VERSIONS = {
    "genesis": {  # por la mañana, con el sol de lado
        "LIGHT": {"azimuth": 97, "height": 25, "sun": (1.0, 0.87, 0.70), "power": 4.9, "disc": 0.8,
                  "sky": (0.50, 0.65, 1.0), "glow": 0.34, "water": RIVER},
        "GREEN": {"piece": "palmeras", "bare": [0.40, 0.31, 0.19]},
    },
    "jubileos": {  # un sol bajo elegido a mano: en Babilonia no baja tanto a mediodía
        "LIGHT": {"azimuth": 188, "height": 27, "sun": (1.0, 0.87, 0.70), "power": 4.7, "disc": 0.8,
                  "sky": (0.46, 0.60, 1.0), "glow": 0.36, "water": RIVER},
        "GREEN": {"piece": "palmeras", "bare": [0.40, 0.31, 0.19]},
    },
    "real": {  # una tarde de finales de marzo, en la fiesta del Año Nuevo
        "STEP": 1.2,  # terrazas y muelles piden un relieve más fino que la llanura
        "LIGHT": {"azimuth": 244, "height": 37, "sun": (1.0, 0.89, 0.72), "power": 3.5, "disc": 0.8,
                  "sky": (0.50, 0.65, 1.0), "glow": 0.32, "water": RIVER},
        "GREEN": {"piece": "palmeras", "bare": [0.40, 0.31, 0.19]},
    },
}
