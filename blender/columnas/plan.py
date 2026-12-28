"""Medidas y lugares de la maqueta de las columnas gigantes. Aquí no se dibuja nada: es el plano que leen los demás.

El terreno es inventado: no hay un mapa de Rhynie de hace 407 millones de años. Las posiciones van en metros
al este y al norte del centro del disco, y las alturas, sobre el agua del río. De cada medida se dice si está
publicada o si la elegimos nosotros; las fuentes están en los textos de la escena.
"""

PLACE = "columnas"  # carpeta en data/, data/raw/ y public/scenes/

# --- El disco -------------------------------------------------------------------------------
CENTER = (0.0, 0.0)
RADIUS = 40.0
HALF = 40.96
STEP = 0.04  # metros entre una altura y la siguiente: aquí un charco mide medio metro
FLOOR = -3.2
EDGE_TOP = 2.2
WATER = 0.0  # el río
GRAIN = 0.06  # el grano del suelo, comparado con Giza: la imagen fina cubre 90 cm
PEAK = 2.6  # con el sol tan bajo, una columna recibe tres veces más luz que el suelo
PROBE_HALF = 0.004  # hay animales de un milímetro

# Metros que cubre cada imagen que se repite sobre las obras.
TILES = {"column": 1.6, "inner": 0.32, "soil": 0.09, "grit": 0.022, "chert": 0.12}

# --- El río: canal somero hacia el noreste (Universidad de Aberdeen); el trazado es nuestro -------
RIVER = [(-44, -30), (-31, -27), (-22, -25.5), (-12, -24.5), (-2, -22), (8, -17.5), (17, -10.5), (25, -2), (31, 7.5), (36.5, 18), (41, 27)]
BED = -0.45

# Barra de arena donde encalló el tronco: centro, semiejes y giro en grados.
BAR = {"at": (3.0, -18.9), "half": (5.7, 2.0), "turn": 22.0, "top": 0.17}

# --- Agua caliente. La forma imita fuentes de hoy: no se conserva ninguna boca en Rhynie -----------
SPRING = {"at": (-19.5, 19.5), "pool": 3.0, "level": 1.50, "top": 1.55, "foot": 0.70, "reach": 11.0}
CHANNEL = [(-18.3, 18.1), (-17.0, 17.0), (-15.6, 15.2), (-13.6, 12.9), (-12.4, 10.0), (-13.2, 7.4), (-15.2, 5.2), (-17.0, 2.4), (-17.9, -1.6)]

# Charca de agua fría: centro, semiejes y nivel. Desagua hacia el río.
POND = {"at": (-18.5, -5.0), "half": (5.2, 3.6), "level": 0.42, "deep": 0.22}
OUTLET = [(-17.4, -8.0), (-17.0, -9.6), (-15.6, -11.2), (-15.4, -13.0), (-13.6, -14.6), (-13.3, -16.6), (-11.4, -18.2), (-11.0, -19.8), (-10.2, -21.4)]

# Hondonada de un cauce viejo, donde se juntan los charcos.
SWALE = [(-12.5, -10.6), (-7.5, -9.6), (-2.0, -9.4), (3.6, -8.0), (8.8, -5.4), (13.4, -1.6), (19.0, 3.0), (26.0, 7.0), (35.0, 13.0)]
# Charcos que se ven al llegar: centro, semiejes y giro. Los demás salen del relieve.
PUDDLES = [
    ((-0.9, -8.9), (2.3, 0.85), 8), ((5.5, -7.0), (1.5, 0.6), 24), ((8.9, -5.0), (1.5, 0.62), 40), ((-6.4, -9.3), (1.5, 0.6), 172),
    ((1.9, -12.4), (1.15, 0.5), 20), ((-4.6, -12.9), (1.35, 0.55), 170), ((-9.8, -13.4), (1.2, 0.5), 30), ((-5.6, -4.6), (0.8, 0.42), 160), ((12.6, -3.6), (0.85, 0.45), 48), ((-7.6, 2.2), (1.05, 0.5), 20),
    ((5.6, 6.6), (0.95, 0.5), 30), ((17.6, 5.4), (1.4, 0.6), 38), ((-0.1, 12.4), (1.2, 0.55), 170), ((13.2, 13.2), (1.3, 0.6), 25),
    ((-23.5, 4.5), (1.2, 0.6), 60), ((-8.6, 15.2), (0.9, 0.45), 100), ((2.6, 20.6), (1.3, 0.55), 12), ((24.0, 13.0), (1.3, 0.6), 35),
    ((-28.6, -16.2), (1.4, 0.7), 20),
]
SMALL_PUDDLES = 58  # de menos de un metro, al azar

# --- Prototaxites ---------------------------------------------------------------------------------
# (este, norte, alto, ancho de la base). El más largo hallado mide 8,83 m y la base más ancha, 1,25 m
# (Retallack y Landing, 2014). Cuántas eran y dónde estaban lo elegimos nosotros.
COLUMNS = [
    (0.8, -5.8, 8.3, 1.00), (-7.8, -0.4, 7.2, 0.92), (-2.6, 9.6, 7.6, 0.55), (9.2, 4.6, 6.6, 0.50), (5.4, 16.0, 6.4, 0.80),
    (-12.9, -10.6, 5.6, 0.70), (18.6, 9.6, 5.4, 0.64), (23.0, -25.0, 5.0, 0.60), (14.2, -4.4, 4.8, 0.58), (-26.0, -12.5, 4.3, 0.52),
    (-14.0, -31.0, 3.6, 0.46), (-12.4, 29.0, 7.0, 0.74), (-30.5, 12.0, 6.3, 0.66), (18.0, 25.0, 6.8, 0.72),
]
YOUNG = [(2.6, -6.5, 1.9, 0.36), (-0.9, -4.5, 1.1, 0.29), (-6.2, 0.7, 2.3, 0.40), (-9.0, -1.8, 0.9, 0.26), (12.7, -5.5, 1.5, 0.32), (15.2, -3.2, 0.7, 0.23),
         (10.6, 5.7, 1.5, 0.30), (-11.5, -11.5, 0.8, 0.24), (3.6, 15.1, 1.9, 0.36), (-11.8, -9.3, 1.3, 0.28)]
# Tronco caído: 8,83 m de largo, 36 cm de grueso a 1,4 m de la base y seis ramas de un metro o más en la punta (publicado).
TRUNK = {"base": (-1.2, -20.6), "tip": (7.03, -17.40), "length": 8.83, "girth": 0.36, "at": 1.4}
CHUNK = {"at": (0.9, -18.4), "turn": 20.0, "length": 0.46, "wide": 0.26}  # trozo con anillos y galerías de 7 mm (Hotton y otros, 1996)
CAST = {"at": (14.5, -7.35), "turn": 20.0, "length": 1.29, "wide": 0.18}  # molde de arenisca de casi 1,3 m (Universidad de Aberdeen); su grosor es nuestro
TRACKS = {"at": (3.7, -20.0), "turn": 24.0, "half": 0.62}  # rastro de unos 5 cm de ancho, en la arena de la barra
FRAGMENT = (7.2, 0.8)  # 5,6 x 6,9 cm (Loron y otros, 2026)

# --- Para acercarse -------------------------------------------------------------------------------
PERSON = {"at": (3.1, -8.5), "turn": 128.0}
# Rincones llanos con suelo propio: centro y medio lado del parche.
CORNERS = {"aracnidos": ((-2.6, -2.2), 0.30), "opilion": ((6.6, 2.2), 0.34), "colembolos": ((-13.5, -6.1), 0.16), "ciempies": ((3.6, 1.7), 0.30),
           "fragmento": (FRAGMENT, 0.26)}
SHRIMP = (-14.2, -5.7)
# Matas principales de cada planta.
STANDS = {"rhynia": (-9.5, 9.0), "aglaophyton": (-3.3, -2.9), "asteroxylon": (6.9, 3.4), "horneophyton": (-13.4, -7.4)}

# --- Lo que cambia de una versión a otra: aquí solo hay una -----------------------------------------
VERSIONS = {
    "evidencia": {
        "LIGHT": {
            "azimuth": 106, "height": 16,  # poco más de una hora después de salir el sol, en verano, a 24 grados al sur del ecuador
            "sun": (1.0, 0.80, 0.56), "power": 7.8, "disc": 0.8,
            "sky": (0.33, 0.45, 0.74), "glow": 0.52,
            "spark": (9.0, 6.5, 4.0),
            "water": {"shallow": (0.105, 0.088, 0.052), "deep": (0.030, 0.040, 0.034), "clear": 0.25, "rough": 0.12, "waves": 2.5, "foam": 0},
        },
    },
}
