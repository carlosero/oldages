"""Construye las maquetas del árbol del mundo.

Primero se preparan los datos, con el Python del proyecto:

    .venv/bin/python -I pipeline/download.py arbol                    # materiales
    .venv/bin/python -I blender/arbol/recortes.py                     # trozos del relieve y de las fotos del satélite
    .venv/bin/python -I blender/arbol/relief.py                       # el terreno, con las cimas en su sitio
    .venv/bin/python -I blender/arbol/paredes.py                      # las paredes y el corte del disco
    .venv/bin/python -I blender/arbol/selva.py                        # la selva y los árboles sueltos
    .venv/bin/python -I blender/arbol/forma.py madera copa vestir     # el árbol
    .venv/bin/python -I blender/arbol/detalles.py                     # el corte, el hueco, las raíces y los bejucos
    .venv/bin/python -I blender/arbol/figuras.py                      # la gente y los animales
    .venv/bin/python -I blender/arbol/textures.py                     # las imágenes

El fresno de Reykholt usa las mismas imágenes de corteza, hojas y roca, y además:

    .venv/bin/python -I blender/arbol/relief.py nordico               # el valle
    .venv/bin/python -I blender/arbol/fresno.py madera copa vestir    # el árbol y sus tres raíces
    .venv/bin/python -I blender/arbol/seres.py                        # la isla, el hielo y los animales
    .venv/bin/python -I blender/arbol/textures.py turba fuente escamas grano nordico   # el suelo, el corte, los tejados y el agua

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P blender/arbol/build.py -- pemon [opciones]        (o nordico)

Las opciones (fotos, luz, tamaños) están en `blender/comun/run.py`.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
sys.dont_write_bytecode = True
import plan as P  # noqa: E402
from comun import run  # noqa: E402

import mallas  # noqa: E402
import nordico  # noqa: E402
import pemon  # noqa: E402

VIEWS = {
    "llegada": (200, 8, 26000, (0, 0, 5000)),
    "tronco": (208, 3, 9000, (-900, -2000, 6000)),
    "corte": (214, 10, 4000, (-1500, -3600, 3300)),
    "corteza": (200, 4, 500, (-400, -4300, 4300)),
    "copa": (205, 14, 4000, (-1500, -4500, 9000)),
    "pared": (240, 6, 3000, (-2600, 200, 2500)),
    "fresno": (203, 6, 6300, (0, 0, 1000)),
}

if __name__ == "__main__":
    run.run({"pemon": pemon.build, "nordico": nordico.build}, VIEWS)
