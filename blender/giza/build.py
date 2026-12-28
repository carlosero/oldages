"""Levanta la maqueta de Giza en Blender, sin abrir la ventana.

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P blender/giza/build.py -- measured --view sureste

Con `--view` hace fotos de prueba y con `--bake` calcula la luz y exporta. Las demás opciones, en `comun/run.py`.
"""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
sys.dont_write_bytecode = True

import plan as P  # noqa: E402
from comun import run  # noqa: E402
from comun.ground import Relief, terrain, water  # noqa: E402
from comun.place import DATA  # noqa: E402
from comun.scatter import flat  # noqa: E402

# Cámara de prueba: desde dónde (grados, 0 es norte), a qué altura, a qué distancia y qué mira.
VIEWS = {
    "sureste": (128, 27, 2300, (330, -230, 20)),
    "piramide": (140, 24, 620, (-10, -30, 85)),
    "suroeste": (222, 28, 760, (-60, -120, 70)),
    "noreste": (52, 25, 900, (700, 120, 20)),
    "cantera": (158, 30, 520, (110, -420, 40)),
    "puerto": (95, 24, 620, (560, -560, 18)),
    "ciudad": (120, 32, 330, (650, -900, 18)),
    "darsena": (150, 24, 700, (1090, 260, 15)),
    "templo": (120, 26, 330, (850, 230, 18)),
    "cumbre": (150, 38, 230, (0, -8, 118)),
    "muelle": (118, 22, 300, (470, -560, 18)),
    "rampa": (238, 20, 260, (-105, -230, 78)),
    "cima": (165, 30, 120, (0, -20, 121)),
    "union": (262, 22, 110, (-100, -92, 80)),
    "esquina": (318, 24, 120, (-84, 84, 100)),
    "arranque": (238, 26, 300, (-112, -330, 62)),
    "camino": (120, 34, 300, (-112, -400, 60)),
    "taller": (152, 30, 130, (742, -392, 17)),
    "tumbas": (128, 28, 330, (300, -120, 52)),
    "arriba": (180, 88, 3000, (380, -200, 0)),
    # De Alterwelt.
    "noche": (124, 20, 1900, (120, -330, 60)),
    "esfinge": (104, 14, 190, (346, -432, 33)),
    "rostro": (96, 6, 62, (332, -432, 36)),
    "vuelo": (150, 16, 420, (40, -330, 100)),
    "dirigible": (140, 6, 420, (-40, -70, 235)),
    "barco": (112, 14, 520, (1130, -330, 40)),
    "basalto": (126, 26, 330, (655, -900, 20)),
    "obelisco": (150, 14, 360, (560, -300, 40)),
}


def measured():
    import ground
    import life  # noqa: F401  (da de alta los modelos de Giza)
    import scatter
    import works

    relief = Relief("measured")
    pit = np.load(DATA / "quarry.npz")
    terrain("measured", "meseta", ground.pit_sides(pit))
    water(relief, "agua")
    half = ground.quarry(pit)
    works.great_pyramid()
    works.ramps(relief)
    works.harbour(relief)
    works.temples(relief)
    works.tombs(relief)
    ovens = works.town(relief)
    fires = works.copper(relief)
    crowd = scatter.measured(relief, half)
    crowd.spots = {"smoke": [flat(at) for at in fires + ovens]}
    return crowd


def tale():
    import life  # noqa: F401
    import scatter
    import tale as works

    relief = Relief("tale")
    terrain("tale", "meseta")
    water(relief, "agua")
    works.pyramids()
    lamps = works.city(relief)
    crowd = scatter.tale(relief, lamps)
    beams = [{"at": P.TIPS["khafre"], "height": 760.0, "width": 30.0}, {"at": P.TIPS["menkaure"], "height": 620.0, "width": 20.0}]
    top = [(x, y, float(relief.height(x, y)) + P.OBELISK_TOP) for x, y in P.OBELISKS]
    ray = lambda a, b, width, bow: {"start": a, "end": b, "width": width, "bow": bow}  # noqa: E731
    rays = [ray(P.TIPS["khafre"], top[0], 2.6, 26.0), ray(P.TIPS["menkaure"], top[4], 2.4, 30.0), ray(top[4], top[2], 1.6, 14.0),
            ray(top[0], top[3], 1.6, 20.0), ray(top[0], top[1], 1.6, 20.0)]
    works.lights(rays, beams, lamps)
    for b in beams:
        crowd.beam(**b, piece="luz")
        crowd.halo(b["at"], 2.6 * b["width"], "#b48cff", "luz")
    for at in top:
        crowd.halo(at, 24.0, "#a878ff", "luz")
    for x, y, z in lamps:
        crowd.halo((x, y, z + 3.6), 9.0, "#ffa050", "luz")
    for r in rays:
        crowd.ray(**r, piece="luz")
    crowd.glow = lambda: works.glow(rays, beams)
    return crowd


if __name__ == "__main__":
    run.run({"measured": measured, "tale": tale}, VIEWS)
