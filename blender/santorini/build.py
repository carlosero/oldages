"""Monta las dos maquetas de Santorini: la ciudad de Akrotiri (`evidencia`) y la isla en plena erupción (`erupcion`).

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P blender/santorini/build.py -- evidencia --view general

Las opciones están en `comun/run.py`.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]

from math import radians

import numpy as np
import plan as P
from comun import ground, light, run, shapes
from comun.scatter import Crowd

ROUND = ("tinaja", "pithos", "vasijas", "ollas", "man-", "woman-", "child-", "donkey", "sheep", "goat", "delf", "ship-", "boat-", "varad", "bronces", "ola-")


def rounded(part, name, *rest, **more):
    """Las vasijas, la gente, los animales y los barcos llevan las curvas suaves. Lo demás se ve con sus caras."""
    ob = shapes.to_object(part, name, *rest, **more)
    if name.startswith(ROUND):
        ob.data.shade_smooth()
        ob.data.set_sharp_from_angle(angle=radians(74))
    return ob


run.to_object = rounded


def lamps(found):
    """Luz que rebota dentro de los cuartos abiertos: sin ella, las pinturas quedan en sombra."""
    for house, room, floor, power in (("casa-oeste", "5", 1, 95), ("casa-oeste", "4", 1, 40), ("casa-oeste", "4b", 1, 60), ("casa-oeste", "3", 1, 45), ("delta-este", "2", 0, 95), ("beta", "6", 1, 90), ("beta", "1", 1, 60),
                                      ("xeste-3", "3", 1, 95), ("damas", "1", 2, 70), ("delta-sur", "16", 0, 60), ("delta-sur", "15", 0, 40), ("tinajas", "A1", 0, 40), ("tinajas", "A2", 0, 26), ("tinajas", "A3", 0, 26)):
        ring = P.MAP["plantas"][house]["cuartos"].get(room)
        if ring is None:
            print("SIN CUARTO", house, room)
            continue
        x, y = np.mean(ring, 0)[:2]
        light.bulb((x, y, found.SPEC[house]["floors"][floor] + 2.3), power, (1.0, 0.94, 0.85), 0.7, "delta" if house.startswith("delta") else house)


def city():
    import found
    import scatter
    import town
    import walls

    relief = ground.Relief("evidencia")
    kit = walls.Kit()
    found.build(kit, relief)
    forge = town.build(kit, relief)
    west, east = P.FIELDS  # los bancales son supuestos: su suelo se separa con ellos. Un solo contorno, unido por un hilo sin ancho
    ground.terrain("evidencia", "cabo", found.hole(relief), {"campos": [*west, west[0], *east, east[0]]})
    ground.water(relief, "mar")
    kit.finish()
    lamps(found)
    crowd = Crowd(relief)
    scatter.city(crowd, *forge)
    return crowd


def eruption():
    import eruption as E
    import walls

    relief = ground.Relief("erupcion")
    ground.terrain("erupcion", "isla-queda")
    ground.water(relief, "mar")
    kit = walls.Kit()
    E.build(kit, relief)
    kit.finish()
    crowd = Crowd(relief)
    E.moving(crowd, relief)
    return crowd


VIEWS = {
    "isla": (200, 8, 54000, (224, 6159, 13000)),
    "anillo": (205, 32, 26000, (0, 6400, 0)),
    "vacia": (193, 9, 520, (-8, 40, 34)),
    "vacia-cerca": (165, 24, 330, (-8, 40, 28)),
    "aldea": (250, 24, 300, (-4754, 6813, 180)),
    "barcos": (190, 9, 700, (-600, -1500, 3)),
    "olas": (150, 10, 420, (60, -125, 3)),
    "llegada": (150, 30, 400, (-8, 20, 18)),
    "casa": (150, 40, 34, (-21.8, 47.9, 25.0)),
    "sala": (98, 46, 13, (-27.0, 47.0, 25.6)),
    "flota": (323, 42, 13, (-25.8, 45.6, 26.0)),
    "primavera": (84, 46, 13, (-4.1, 36.8, 20.6)),
    "monos": (140, 44, 16, (-7.7, 9.4, 22.6)),
    "azafran": (222, 44, 18, (-39.8, -15.4, 24.2)),
    "xeste-3": (98, 26, 62, (-42, -19, 23)),
    "xeste-4": (40, 30, 70, (12, -21, 20)),
    "delta": (110, 42, 78, (-7, 34, 23)),
    "tienda": (225, 34, 24, (-17.0, 22.5, 22.0)),
    "beta": (130, 46, 50, (-14, 4, 22)),
    "damas": (165, 42, 52, (-7, 74, 27)),
    "tinajas": (96, 40, 36, (11.5, 103.5, 24.5)),
    "plaza": (196, 42, 48, (-18.5, 39.5, 22.6)),
    "calles": (186, 38, 44, (-22.2, 14, 21.7)),
}

if __name__ == "__main__":
    run.run({"evidencia": city, "erupcion": eruption}, VIEWS)
