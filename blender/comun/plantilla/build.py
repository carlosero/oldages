"""Levanta la maqueta en Blender, sin abrir la ventana.

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P blender/<lugar>/build.py -- evidencia --view casa

Las opciones están en `comun/run.py`.
"""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(next(p for p in HERE.parents if (p / "comun").is_dir()))]
sys.dont_write_bytecode = True

import plan as P  # noqa: E402
from comun import life, run  # noqa: E402
from comun.ground import Relief, terrain, water  # noqa: E402
from comun.houses import house  # noqa: E402
from comun.scatter import Crowd, mask  # noqa: E402
from comun.shapes import Part, to_object  # noqa: E402

# Encuadres: desde qué dirección (0 es norte y 90, este), a qué altura en grados, a qué distancia y qué mira.
VIEWS = {"casa": (150, 22, 75, (0, 20, 6))}


def evidencia():
    relief = Relief("evidencia")
    # Cada objeto lleva el id de su pieza, el mismo que en content/escenas/<lugar>.json.
    terrain("evidencia", "terreno")
    water(relief, "agua")

    walls, h = Part(), P.HOUSE
    level = float(relief.height(*h["at"]))
    house(walls, np.random.default_rng(1), *h["at"], level, *h["size"], h["turn"])
    to_object(walls, "casa", "adobe", "casa")

    # Las copias se apoyan en lo que ya está construido, así que van al final.
    life.folk("man-tunic", ["walk", "stand"], "tunic")
    crowd = Crowd(relief)
    for k, (x, y) in enumerate(P.TREES):
        crowd.put(f"tree-{'ab'[k % 2]}", x, y, piece="plantas")
    crowd.put("man-tunic-stand", 9, 10, 200, "gente")
    green = mask("lush-evidencia")
    crowd.grow(260, ["shrub-a", "shrub-b"], "plantas", ok=lambda x, y: green(x, y) > 0.4, gap=2.5)
    crowd.path("sendero", P.PATH)
    crowd.move("man-tunic-walk", "sendero", 40, 0, 1.1, "gente")
    crowd.emit("smoke", (3, 22, level + 3.6), "casa", size=0.5, height=9)
    return crowd


if __name__ == "__main__":
    run.run({"evidencia": evidencia}, VIEWS)
