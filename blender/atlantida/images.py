"""Pasa a WebP las imágenes de la Atlántida que usa la página.

    .venv/bin/python -I blender/atlantida/images.py [tiles] [platon] [posible] [evidencia]

Cada versión tiene que caber en cinco megas, así que aquí se decide cuánto detalle merece cada imagen: la que se mira
de cerca se guarda grande, y la que solo da grano o queda detrás de algo, pequeña.
"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from comun import images, place  # noqa: E402

DATA = place.DATA
# Lado en píxeles y calidad.
STONES = {
    "gravel": (640, 42), "rock": (768, 46), "waves": (512, 72), "hoja": (512, 46), "muelle": (1024, 42), "sillar": (1024, 42), "losa": (1024, 45), "chapa": (1024, 46), "cobre": (1024, 46),
    "metal": (1024, 45), "teja": (512, 46), "cal": (512, 46), "arena": (896, 42), "suelo": (896, 40), "roca": (768, 48), "piel": (512, 50),
}
EDGE = {"platon": (2048, 40), "posible": (3072, 50), "evidencia": (3072, 50)}  # en la ciudad, delante del corte pintado va la roca de verdad. En la isla se ve
GROUND = {"platon": (2560, 46), "posible": (3072, 50), "evidencia": (3072, 50)}
LIGHT = {"ground-a": (1536, 58), "ground-b": (768, 50), "works-a": (2560, 51), "works-b": (1024, 45)}


def shrink(im, side):
    return im if im.width <= side else im.resize((side, round(im.height * side / im.width)), Image.LANCZOS)


def write(im, path, quality):
    im.save(path, quality=quality, method=6)
    print(path.name, im.size, path.stat().st_size // 1000, "KB")


def copy(name, path, quality):
    stone, _, version = name.partition("-")
    side, q = EDGE.get(version, (4096, 58)) if stone == "edge" else STONES.get(stone, (1024, quality))
    write(shrink(Image.open(DATA / f"{name}.png").convert("RGB"), side), path, q)


def calm(light, top, reach, keep=0.004):
    """El color de la luz, según su claridad: en cada sitio, el sol es cálido y la sombra, azul. Lo que no cuadra con eso es ruido.

    Con el sol bajo, el grano del cálculo dejaba manchas rosas y verdes en el suelo. La claridad no se toca. Es la misma cuenta que en Göbekli.
    """
    weights = np.array([0.3, 0.59, 0.11], np.float32)
    grey = light @ weights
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
    return grey[..., None] * out / (out @ weights)[..., None]


def version(name, out):
    top = images.peak(name)
    (DATA / f"{name}-light.json").write_text(json.dumps({"top": top}))
    print(name, "luz máxima", top)
    for path in images.lights(name):
        side, quality = LIGHT[path.stem.removeprefix(f"light-{name}-")]
        a = images.fill(np.load(path))
        if name != "platon" or "ground" in path.stem:  # en la ciudad, junto a un muro va otro de otro color
            a = calm(a, top, 7)
        a = images.curve(a / top)
        write(shrink(Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)), side), out / f"{path.stem.removeprefix('light-')}.webp", quality)
    side, quality = GROUND[name]
    write(shrink(Image.open(DATA / f"ground-{name}.png").convert("RGB"), side), out / f"{name}-ground.webp", quality)


images.copy, images.version = copy, version

if __name__ == "__main__":
    images.main()
