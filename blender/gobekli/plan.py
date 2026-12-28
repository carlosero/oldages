"""Medidas y lugares de Göbekli Tepe hacia 9000 a.C. Aquí no se dibuja nada: es el plano que leen los demás programas.

Las coordenadas van en metros al este y al norte de la cuadrícula (965, 965) de la excavación, y las alturas
cuentan desde los 770 metros sobre el mar. Las listas largas (pilares, relieves, casas, caminos) están en
`medidas.json`, y el contorno de los muros, en `muros.json`; cada uno dice de dónde sale. Lo que no tiene
fuente es una elección del proyecto, y los textos de la página lo dicen.
"""

import json
from pathlib import Path

DATA = json.loads((Path(__file__).resolve().parent / "medidas.json").read_text(encoding="utf-8"))
WALLS = json.loads((Path(__file__).resolve().parent / "muros.json").read_text(encoding="utf-8"))

PLACE = "gobekli"
ORIGIN = (37.2232, 38.9224)  # la cuadrícula (965, 965), con un error de unos 10 metros
SEA = 770.0  # lo que hay que restar a la altura sobre el mar

# --- El disco -------------------------------------------------------------------------------
CENTER = (-55.0, 15.0)
RADIUS = 160.0
HALF = 163.0
FLOOR = -38.0
EDGE_TOP = 8.0
GRAIN = 0.42  # el grano del suelo: grava de unos 6 metros por imagen

# Metros que cubre cada imagen que se repite sobre las obras. «relieves» no se repite: trae sus coordenadas.
TILES = {"caliza": 2.4, "barro": 2.6, "muro": 2.88, "relieves": 1.0, "rock": 5.0}
PEAK = 2.6  # con el sol bajo, un muro recibe casi tres veces más luz que el suelo

# --- Alturas de los suelos y de los muros -----------------------------------------------------
LEVEL = DATA["suelos"]
TOP = DATA["muros_arriba"]
SITES = DATA["sitios"]

D, C, B = (3.9, 9.6), (17.0, -3.1), (-0.7, -8.2)  # centro de cada recinto
E, H = (-140.4, -61.4), (-138.5, 77.7)
PIT, PIT_R = (-109.5, 78.5), 4.0
QUARRY = (-165.0, -78.0)

PILLARS = {p["id"]: p for p in DATA["pilares"]}
RELIEFS = DATA["relieves"]
HOUSES = DATA["casas"]

# --- Lo que cambia de una versión a otra: solo hay una -----------------------------------------
VERSIONS = {
    "evidencia": {
        "LIGHT": {
            # Un mes después del equinoccio de otoño, casi dos horas antes de ponerse el sol. Con esta dirección
            # la luz roza las caras del sur, y ni P31 ni P42 dan sombra al zorro ni a la Piedra del Buitre.
            "azimuth": 236, "height": 21,
            "sun": (1.0, 0.715, 0.425), "power": 4.15, "disc": 0.8,
            "sky": (0.46, 0.57, 0.90), "glow": 0.42,
            "air": {"zenith": (0.10, 0.165, 0.31), "horizon": (0.64, 0.43, 0.27), "haze": 1100},
        },
    },
}
LIGHT = VERSIONS["evidencia"]["LIGHT"]
