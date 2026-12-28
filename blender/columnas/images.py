"""Pasa a WebP las imágenes que usa la página.

    .venv/bin/python -I blender/<lugar>/images.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(next(p for p in HERE.parents if (p / "comun").is_dir()))]
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from comun import images  # noqa: E402

GROUND = (3072, 64)  # lado y calidad de la imagen del suelo: es la que más pesa
SMALL = {"gravel": 768, "chert": 768}  # las que se ven igual con menos puntos
QUALITY = {"gravel": 52, "soil": 52, "grit": 52, "column": 62, "inner": 60, "chert": 60, "edge": 60}
LIGHT = {"ground-a": 76, "ground-b": 68, "works-a": 76, "works-b": 66}
plain_copy, plain_save = images.copy, images.save


def copy(name, path, quality):
    """El suelo se pinta a 2 centímetros por punto y se publica a 2,7: de cerca lo completan el grano y los parches."""
    side, quality = GROUND if name.startswith("ground-") else (SMALL.get(name), QUALITY.get(name, quality))
    if not side:
        return plain_copy(name, path, quality)
    image = Image.open(images.DATA / f"{name}.png").convert("RGB").resize((side, side), Image.LANCZOS)
    plain_save(np.asarray(image, np.float32) / 255, path, quality)


def save(a, path, quality):
    """La luz de «solo lo comprobado» se mira menos: va más comprimida."""
    plain_save(a, path, next((q for part, q in LIGHT.items() if path.stem.endswith(part)), quality))


images.copy, images.save = copy, save

if __name__ == "__main__":
    images.main()
