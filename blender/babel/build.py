"""Levanta las maquetas de Babel en Blender, sin abrir la ventana.

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P blender/babel/build.py -- genesis --view llegada

Las opciones están en `comun/run.py`.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
sys.dont_write_bytecode = True

import plan as P  # noqa: E402
import luz  # noqa: E402, F401  (el reparto de la luz de las escaleras)
from comun import run  # noqa: E402
from comun.ground import Relief, terrain, water  # noqa: E402

# Encuadres: desde qué dirección (0 es norte y 90, este), a qué altura en grados, a qué distancia y qué mira.
VIEWS = {
    "llegada": (140, 7, 260, (24, -34, 21)),
    "torre": (160, 10, 300, (0, -20, 26)),
    "esquina": (128, 16, 170, (18, -14, 40)),
    "ciudad": (207, 13, 780, (20, 20, 34)),
}


def genesis():
    import gente
    import obra
    import sitio
    import torre

    relief = Relief("genesis")
    terrain("genesis", "llanura")
    water(relief, "rio")
    spots = {"humo": [], "fuego": [], "abre": [], "carga": []}
    height = torre.genesis()
    obra.mats(height)
    free = obra.yards(relief)
    paste = obra.mud(relief, P.MUD)
    obra.kilns(relief, spots)
    obra.heaps(sitio.heaps("genesis"), relief, {"barro": "ladrillos", "cascote": "ladrillos", "ceniza": "hornos"})
    obra.bitumen(relief)
    obra.landing(relief)
    lots = obra.town(relief)
    return gente.genesis(relief, spots, free, lots, height, paste)


def jubileos():
    import gente
    import obra
    import sitio
    import torre

    relief = Relief("jubileos")
    terrain("jubileos", "llanura")
    water(relief, "rio")
    spots = {"humo": [], "fuego": [], "abre": [], "carga": []}
    tower = torre.jubileos()
    torre.outlines()
    free = obra.yards(relief, "obra", P.J_DRYING, density=2.0)
    paste = obra.mud(relief, P.J_MUD, "obra")
    obra.kilns(relief, spots, "obra", sitio.kilns(P.J_KILNS))
    obra.heaps(sitio.heaps("jubileos"), relief, dict.fromkeys(("barro", "cascote", "ceniza"), "obra"))
    obra.bitumen(relief, pits=P.J_BITUMEN)
    obra.landing(relief, "betun")
    return gente.jubileos(relief, spots, free, paste, tower)


def real():
    import babilonia
    import gente

    relief = Relief("real")
    terrain("real", "terreno")
    water(relief, "rio")
    return gente.real(relief, babilonia.build(relief))


if __name__ == "__main__":
    run.run({"genesis": genesis, "jubileos": jubileos, "real": real}, VIEWS)
