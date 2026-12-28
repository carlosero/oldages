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
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(next(p for p in HERE.parents if (p / "comun").is_dir()))]
from comun import images  # noqa: E402

images.QUALITY.update({"waves": 40, "gravel": 36, "rock": 52, "edge": 32, "caliza": 54, "muro": 52, "barro": 50, "relieves": 60})
LIGHT = {"works-a": (52, 1), "works-b": (54, 2), "ground-a": (66, 1), "ground-b": (58, 1)}
GROUND = 52


def smaller(a, k):
    return a if k == 1 else a[: a.shape[0] // k * k, : a.shape[1] // k * k].reshape(a.shape[0] // k, k, a.shape[1] // k, k, -1).mean((1, 3))


def calm(light, top, reach=9, keep=0.004):
    """El color de la luz, según su claridad: en cada sitio, el sol es cálido y la sombra, azul. Lo que no cuadra con eso es ruido.

    Con el sol bajo, el grano del cálculo dejaba manchas rosas y verdes en el suelo y en los bancos, y al comprimir crecían. La claridad no se toca.
    """
    grey = light @ np.array([0.3, 0.59, 0.11], np.float32)
    hue = light / np.maximum(grey, 1e-3)[..., None]
    guide = images.curve(grey / top).astype(np.float32)
    count = np.clip(grey / top, 0.002, 0.25)  # lo casi negro no tiene color fiable: que no manche a lo de al lado
    box = lambda a: ndi.uniform_filter(a, 2 * reach + 1, mode="nearest")  # noqa: E731
    total = box(count)
    mean = lambda a: box(a * count) / total  # noqa: E731
    middle = mean(guide)
    spread = mean(guide * guide) - middle**2 + keep
    out = np.empty_like(hue)
    for k in range(3):
        around = mean(hue[..., k])
        tilt = (mean(guide * hue[..., k]) - middle * around) / spread
        out[..., k] = mean(tilt) * guide + mean(around - tilt * middle)
    out = np.clip(out, 0.2, 3.0)
    return grey[..., None] * out / (out @ np.array([0.3, 0.59, 0.11], np.float32))[..., None]


def version(name, out):
    top = images.peak(name)
    (images.DATA / f"{name}-light.json").write_text(json.dumps({"top": top}))
    print(name, "luz máxima", top)
    for path in images.lights(name):
        part = path.stem.removeprefix(f"light-{name}-")
        quality, k = LIGHT[part]
        light = smaller(images.fill(np.load(path)), k)
        light = calm(light, top, 9 if part.startswith("ground") else 6)  # en las obras, menos: al lado puede haber otro muro
        images.save(images.curve(light / top), out / f"{path.stem.removeprefix('light-')}.webp", quality)
    images.copy(f"ground-{name}", out / f"{name}-ground.webp", GROUND)


images.version = version

if __name__ == "__main__":
    Image.MAX_IMAGE_PIXELS = None
    images.main()
