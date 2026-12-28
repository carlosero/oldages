"""Medidas y lugares de las dos maquetas del árbol del mundo. Aquí no se dibuja nada.

Metros al este y al norte del centro de cada disco, y alturas sobre el nivel del mar. Los textos de cada pieza
y de dónde sale cada dato están en `content/escenas/arbol.json`.

El árbol del Roraima no tiene medidas en ningún relato: las de `TRUNK` y `CROWN` son una elección nuestra. Lo único
que no elegimos es el pie, que sigue el contorno real de la montaña.
"""

PLACE = "arbol"

# --- El Roraima (`pemon`) -------------------------------------------------------------------------
ORIGIN = (5.187, -60.757)
CENTER = (0.0, 0.0)
RADIUS = 8500.0
HALF = 8640.0
RIM = 8484.0  # cara del corte del disco: algo por dentro del borde, para que quepan las repisas y las marcas
FLOOR = 0.0
EDGE_TOP = 2700.0
PROBE_HALF = 2.0
METALS = {}
GRAIN = 7.1
COVER = ["selva"]  # esconde el terreno: la niebla se deshace en ella

# Metros por grado en ese sitio (elipsoide WGS84), para no arrastrar la escala de los mapas web.
DEGREE = (110574.0, 110864.0)  # norte, este

# Alturas medidas: láser ICESat-2 y puntos de GPS publicados. Copernicus tiene estas cimas hundidas.
LIFT = {"roraima": 450.0, "kukenan": 342.0}
WALL_FOOT = 2130.0  # base de la arenisca de las paredes: unos 600 metros por debajo de la cima, talud incluido

# Perfil del tronco: altura, cuánto se ha redondeado el contorno (0 a 1) y radio cuando ya es redondo.
TRUNK = [(2700, 0.0, 3300), (2950, 0.03, 3200), (3300, 0.10, 3000), (3750, 0.24, 2700), (4250, 0.42, 2350), (4800, 0.62, 2050),
         (5400, 0.80, 1780), (6100, 0.94, 1580), (7000, 1.0, 1380), (8200, 1.0, 1000), (9300, 1.0, 600)]
AXIS = (300.0, 300.0)
CROWN = {"radius": 7400.0, "low": 7000.0, "top": 12300.0}

# El corte: centro de la boca, hacia dónde mira (rumbo), ancho, alto y fondo. El piso es la cima real.
NOTCH = {"at": (-1500.0, -3850.0), "face": 215.0, "wide": 2700.0, "tall": 1500.0, "deep": 1700.0, "floor": 2735.0}
# El hueco de Akúli, en la ladera del tronco que mira al sur: donde la corteza es más lisa y le da el sol.
HOLLOW = {"at": (-3550.0, -1890.0), "face": 198.0, "wide": 300.0, "tall": 380.0, "deep": 430.0, "floor": 2990.0}

# Altura del agua que se junta en el corte y se escapa por el borde.
FLOOD = 2742.0

# Metros que cubre cada imagen que se repite.
TILES = {"rock": 480.0, "corteza": 520.0, "follaje": 560.0, "madera": 700.0, "turba": 7.0, "fuente": 60.0, "escamas": 42.0}

# --- El fresno (`nordico`) ------------------------------------------------------------------------
# Está en Reykholt, la granja de Snorri. Ninguna de las dos Eddas da medidas: todas estas son nuestras.
ASH = {
    "at": (0.0, 350.0), "foot": 88.0,
    "scale": 4.0,  # se modela a este tamaño, para usar las mismas medidas de corteza y de hojas que en el Roraima
    # Alto sobre el pie y radio.
    "trunk": [(-34, 262), (0, 236), (30, 208), (90, 168), (200, 134), (400, 112), (700, 102), (1000, 92), (1300, 74), (1600, 50), (1900, 24)],
}
ISLAND = (1120.0, 120.0, 980.0)  # la fuente de Urd, en el cielo
WELL = (-1060.0, 190.0)  # el pozo de Mímir
FALLS_OFF = 218.0  # por qué rumbo sale del disco la raíz de Niflheim
FARM = (0.0, -250.0)
POOL = (22.0, -318.0)
RIVER = [(-1620, -905), (-1330, -850), (-1120, -905), (-900, -870), (-690, -760), (-470, -745), (-250, -820), (-30, -835), (190, -760), (420, -705), (640, -745),
         (860, -800), (1080, -760), (1290, -665), (1620, -640)]

VERSIONS = {
    "pemon": {
        "LIGHT": {"azimuth": 248, "height": 17, "sun": (1.0, 0.82, 0.60), "power": 3.7, "disc": 1.4, "sky": (0.62, 0.74, 1.0), "glow": 1.0,
                  # El agua del corte: turbia de savia, de unos metros de hondo, y con olas a la medida de los gigantes.
                  "water": {"shallow": (0.16, 0.15, 0.075), "deep": (0.020, 0.052, 0.045), "clear": 22, "rough": 0.42, "waves": 620, "foam": 0},
                  # Aire limpio de montaña: a veinte kilómetros todavía se ve, y lo lejano azulea en vez de blanquear.
                  "air": {"zenith": (0.085, 0.19, 0.42), "horizon": (0.57, 0.62, 0.69), "haze": 65000}},
    },
    "nordico": {
        "ORIGIN": (64.66684, -21.2923), "DEGREE": (111487.0, 47768.0), "RADIUS": 1500.0, "HALF": 1560.0, "FLOOR": -330.0, "EDGE_TOP": 150.0, "GRAIN": 1.25,
        "RIM": 1500.0,
        "TILES": {"rock": 120.0, "corteza": 130.0, "follaje": 140.0, "madera": 3.2, "turba": 4.5, "fuente": 60.0, "escamas": 42.0},
        "METALS": {"fuente": 0.24},  # el agua de las fuentes: refleja como un metal
        "LIGHT": {"azimuth": 140, "height": 17, "sun": (1.0, 0.86, 0.68), "power": 3.7, "disc": 1.2, "sky": (0.60, 0.74, 1.0), "glow": 1.0,
                  "water": {"shallow": (0.075, 0.095, 0.080), "deep": (0.010, 0.030, 0.040), "clear": 2.2, "rough": 0.30, "waves": 26, "foam": 0},
                  "air": {"zenith": (0.075, 0.18, 0.42), "horizon": (0.56, 0.64, 0.74), "haze": 11500}},
    },
}
