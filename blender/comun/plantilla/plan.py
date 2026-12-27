"""Medidas y lugares de la maqueta. Aquí no se dibuja nada: es el plano que leen los demás programas.

Las coordenadas van en metros al este y al norte del punto cero, y las alturas, sobre el nivel del mar.
Apunta de dónde sale cada medida, y cuáles son una elección del proyecto.
"""

PLACE = "taller"  # carpeta en data/, data/raw/ y public/scenes/
ORIGIN = (36.9540, -1.8991)  # latitud y longitud del punto (0, 0): una playa de Almería, como ejemplo

# --- El disco -------------------------------------------------------------------------------
CENTER = (0.0, 0.0)
RADIUS = 300.0
HALF = 304.0  # medio lado del cuadrado que cubren las imágenes y las alturas: el radio y un poco más
FLOOR = -45.0  # cara de abajo
EDGE_TOP = 130.0  # algo más alto que el borde más alto del disco
WATER = 0.0

# Metros que cubre cada imagen que se repite sobre las obras.
TILES = {"adobe": 9.0}

# --- Lo que hay ------------------------------------------------------------------------------
HOUSE = {"at": (0.0, 20.0), "size": (11.0, 8.0, 3.4), "turn": 18.0}
TREES = [(-14.0, 28.0), (16.0, 34.0)]
PATH = [(-70.0, 60.0), (-30.0, 12.0), (8.0, 4.0), (40.0, 30.0), (60.0, 80.0)]

# --- Lo que cambia de una versión a otra ------------------------------------------------------
VERSIONS = {
    "evidencia": {
        "LIGHT": {
            "azimuth": 226, "height": 47,  # de dónde viene el sol (0 es norte, 90 este) y a qué altura, en grados
            "sun": (1.0, 0.90, 0.74), "power": 3.1, "disc": 0.9,  # color, fuerza y ancho en grados: más ancho, sombra más blanda
            "sky": (0.50, 0.66, 1.0), "glow": 0.30,  # color y fuerza del cielo
            "water": {"shallow": (0.10, 0.30, 0.30), "deep": (0.01, 0.06, 0.10), "clear": 6},  # opcional
        },
    },
}
