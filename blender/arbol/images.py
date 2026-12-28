"""Pasa a WebP las imágenes que usa la página.

    .venv/bin/python -I blender/arbol/images.py [tiles] [pemon] [nordico]

Las de luz van sin el grano del cálculo y algo más pequeñas: a esta escala no se nota, y pesan la tercera parte.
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

images.QUALITY.update(follaje=40, corteza=48, rock=44, madera=56, waves=70)
SIDES = {"works-a": (2432, 62), "works-b": (1536, 62), "ground-a": (1280, 68), "ground-b": (1280, 64)}


def version(name, out):
    top = images.peak(name)
    (images.DATA / f"{name}-light.json").write_text(json.dumps({"top": top}))
    print(name, "luz máxima", top)
    for path in images.lights(name):
        part = path.stem.removeprefix(f"light-{name}-")
        side, quality = SIDES[part]
        a = images.curve(images.fill(np.load(path)) / top)
        a = np.stack([ndi.gaussian_filter(a[..., k], 0.8) for k in range(3)], -1)
        if a.shape[0] > side:
            a = np.asarray(Image.fromarray((a * 255 + 0.5).astype(np.uint8)).resize((side, side), Image.LANCZOS), np.float32) / 255
        images.save(a, out / f"{path.stem.removeprefix('light-')}.webp", quality)
    images.copy(f"ground-{name}", out / f"{name}-ground.webp", 56)


images.version = version

if __name__ == "__main__":
    images.main()
