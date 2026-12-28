"""Pasa a WebP las imágenes de Santorini que usa la página.

    .venv/bin/python -I blender/santorini/images.py [tiles] [evidencia] [erupcion]
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from comun import images  # noqa: E402

# Líneas finas y colores planos en las pinturas; en el suelo de la ciudad, casi todo lo tapan las casas.
images.QUALITY.update({"frescos": 70, "gravel": 52, "tapa": 70, "rock-erupcion": 66, "edge": 62, "muro": 68})
SIDE = {"muro": 640, "sillar": 640, "azotea": 768, "losas": 640, "revoque": 512, "cal": 512, "rock": 512, "rock-erupcion": 640, "gravel": 512, "pomez": 512}  # las demás, enteras


LIGHT = {"works-a": (2048, 57), "works-b": (1024, 64), "ground-a": (1536, 66), "ground-b": (1024, 62), "ground": (1536, 58)}  # lado y calidad
ISLAND = {"works-a": (2048, 76), "works-b": (1536, 74), "ground-a": (2048, 82), "ground-b": (2048, 80), "ground": (2048, 84)}  # la isla entera: poca imagen por kilómetro


def copy(name, path, quality):
    """Como la del taller, pero cada piedra al tamaño que de verdad se nota en la pantalla."""
    im = Image.open(images.DATA / f"{name}.png").convert("RGB")
    side = SIDE.get(name, im.width)
    if side != im.width:
        im = im.resize((side, round(im.height * side / im.width)), Image.LANCZOS)
    images.save(np.asarray(im, np.float32) / 255, path, quality)


def save(a, path, quality):
    """La luz y el suelo van al lado y la calidad que les bastan: lo que solo se ve al separar, más pequeño."""
    for ending, (side, q) in (ISLAND if path.stem.startswith("erupcion") else LIGHT).items():
        if path.stem.endswith(ending) and a.shape[0] == a.shape[1]:
            im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
            a, quality = np.asarray(im if side >= im.width else im.resize((side, side), Image.LANCZOS), np.float32) / 255, q
            break
    whole(a, path, quality)


whole, images.save, images.copy = images.save, save, copy

if __name__ == "__main__":
    images.main()
