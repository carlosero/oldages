"""Pasa a WebP las imágenes de Giza que usa la página.

    .venv/bin/python -I blender/giza/images.py [tiles] [measured] [tale]
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from comun import images  # noqa: E402

if __name__ == "__main__":
    images.main()
