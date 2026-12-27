"""Prepara el terreno: las alturas de hoy, con los cambios de la época.

    .venv/bin/python -I blender/<lugar>/relief.py
"""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(next(p for p in HERE.parents if (p / "comun").is_dir()))]
import plan as P  # noqa: E402
from comun import relief as R  # noqa: E402

for version in P.VERSIONS:
    R.use(version)
    today = R.blur(R.today(), 8) - 0.6  # en el mar estos datos dan 0 justo: así queda por debajo del agua
    z = today + 0.35 * R.noise(3, 40) * R.smoothstep(0, 4, today)  # el radar trae un punto cada 30 metros: lo fino se inventa
    house = P.HOUSE
    around = R.square(house["at"], (house["size"][0] / 2 + 3, house["size"][1] / 2 + 3), house["turn"])
    z = R.flatten(z, around, R.at(z, *house["at"]), 8)
    z, shore = R.pour(z, P.WATER)
    z = np.where(shore < 0, np.minimum(z, P.WATER + 0.07 * shore), z)  # el fondo baja poco a poco
    R.save(version, z, shore=shore)
