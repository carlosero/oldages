"""Foto de unos modelos puestos en fila, para verlos de cerca antes de repartirlos.

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P blender/comun/muestrario.py -- tree-a conifer-a --out arboles.png

`--place blender/<lugar>` añade los de esa maqueta, los que da de alta su `life.py`. Sin nombres salen todos,
con sus triángulos.
"""

import argparse
import sys
from math import radians
from pathlib import Path

HERE = Path(__file__).resolve().parent
p = argparse.ArgumentParser()
p.add_argument("kinds", nargs="*")
p.add_argument("--place", type=Path, default=HERE / "plantilla")
p.add_argument("--out", type=Path, default=HERE.parents[1] / "data/taller/muestrario.png")
p.add_argument("--width", type=int, default=1600)
p.add_argument("--turn", type=float, default=-55, help="hacia dónde miran")
a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
sys.path[:0] = [str(a.place.resolve()), str(HERE.parent)]
sys.dont_write_bytecode = True

import plan as P  # noqa: E402
from comun import life, light, place, run  # noqa: E402
from comun.shapes import Part, srgb, to_object  # noqa: E402

place.choose(next(iter(P.VERSIONS)))
P.CENTER = (0.0, 0.0)
if (a.place / "life.py").exists():
    import life as own  # noqa: F401

run.reset()
light.engine()
x, tall = 0.0, 0.0
for kind in a.kinds or list(life.MODELS):
    ob = to_object(life.MODELS[kind](), kind, "plain", offset=False)
    ob.rotation_euler = (0, 0, radians(a.turn))
    c = [ob.matrix_basis @ q.co for q in ob.data.vertices]
    x0, x1, z0, z1 = min(q.x for q in c), max(q.x for q in c), min(q.z for q in c), max(q.z for q in c)
    ob.location = (x - x0, 0, max(0, -z0) if z0 < -0.4 * (z1 - z0) else 0)
    x, tall = x + (x1 - x0) * 1.12 + 0.25, max(tall, z1)
    print("MODELO", kind, "TRIÁNGULOS", sum(len(f.vertices) - 2 for f in ob.data.polygons), "ALTO", round(z1, 2))
floor = Part()
floor.box((x / 2, 0, -0.05), (x * 9, x * 9, 0.05), 0, 1, srgb(150, 140, 122))
to_object(floor, "suelo", "plain", offset=False)
light.world((0.6, 0.72, 1.0), 0.45)
light.sun(215, 48, (1.0, 0.93, 0.8), 3.0, 1.0)
far = max(x, tall * 1.7) * 1.45
run.photo((180, 12, far, (x / 2, 0, tall * 0.45)), a.out, a.width, 48)
print("FOTO", a.out)
