"""Pasa a WebP las imágenes de Göbekli Tepe que usa la página.

    .venv/bin/python -I blender/gobekli/images.py [tiles] [evidencia]

La luz de los muros va en una imagen grande, para que cada piedra tenga su sombra; por eso se aprieta más
que en otras maquetas. La que solo lleva lo comprobado se ve al separar: a la mitad de tamaño basta.
"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(next(p for p in HERE.parents if (p / "comun").is_dir()))]
from comun import images  # noqa: E402

images.QUALITY.update({"waves": 40, "gravel": 38, "rock": 52, "edge": 56, "caliza": 54, "muro": 52, "barro": 50, "relieves": 62})
LIGHT = {"works-a": (54, 1), "works-b": (56, 2), "ground-a": (68, 1), "ground-b": (64, 1)}
GROUND = 55


def smaller(a, k):
    return a if k == 1 else a[: a.shape[0] // k * k, : a.shape[1] // k * k].reshape(a.shape[0] // k, k, a.shape[1] // k, k, -1).mean((1, 3))


def version(name, out):
    top = images.peak(name)
    (images.DATA / f"{name}-light.json").write_text(json.dumps({"top": top}))
    print(name, "luz máxima", top)
    for path in images.lights(name):
        quality, k = LIGHT[path.stem.removeprefix(f"light-{name}-")]
        images.save(images.curve(smaller(images.fill(np.load(path)), k) / top), out / f"{path.stem.removeprefix('light-')}.webp", quality)
    images.copy(f"ground-{name}", out / f"{name}-ground.webp", GROUND)


images.version = version

if __name__ == "__main__":
    Image.MAX_IMAGE_PIXELS = None
    images.main()
