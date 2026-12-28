"""Pasa a WebP las imágenes que usa la página.

    .venv/bin/python -I blender/<lugar>/images.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(next(p for p in HERE.parents if (p / "comun").is_dir()))]
from comun import images  # noqa: E402

images.QUALITY |= {"vidriado": 84, "azul": 70}  # los animales tienen bordes finos

if __name__ == "__main__":
    images.main()
