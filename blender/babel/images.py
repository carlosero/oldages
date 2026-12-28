"""Pasa a WebP las imágenes que usa la página.

    .venv/bin/python -I blender/<lugar>/images.py

Babilonia lleva el triple de obras que las otras dos torres. Para que no pase de 5 MB, sus imágenes van más
apretadas: menos calidad donde no se nota, y los huecos sin calcular, con un color que cambia despacio.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(next(p for p in HERE.parents if (p / "comun").is_dir()))]
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from scipy import ndimage as ndi  # noqa: E402

from comun import images  # noqa: E402

images.QUALITY |= {"vidriado": 84, "azul": 70, "cal": 62, "losas": 62}  # los animales tienen bordes finos

TIGHT = {"real-ground-a": 32, "real-ground-b": 35, "real-works-a": 48, "real-works-b": 34, "real-ground": 50}  # calidad de cada una
SMALL = ("gravel", "rock")  # el detalle del suelo: en Babilonia, de 512 puntos

save, fill = images.save, images.fill


def tight(a, path, quality):
    save(a, path, TIGHT.get(path.stem, quality))


def smooth(a, grow=2):
    """Los huecos sin calcular: junto al borde, el color del vecino; más allá, una mezcla que casi no pesa."""
    empty = a.max(-1) < 0.004
    if a.shape[0] != a.shape[1] or a.shape[0] & (a.shape[0] - 1):
        return fill(a)
    near = a[tuple(ndi.distance_transform_edt(empty, return_distances=False, return_indices=True))]
    known = (ndi.distance_transform_edt(empty) <= grow).astype(np.float32)
    levels = [(near * known[..., None], known)]
    while levels[-1][1].shape[0] > 4:  # cada nivel, la mitad de grande, con la media de lo que se sabe
        x, w = levels[-1]
        n = w.shape[0] // 2
        x, w = x.reshape(n, 2, n, 2, 3).sum((1, 3)), w.reshape(n, 2, n, 2).sum((1, 3))
        levels.append((x / np.maximum(w, 1e-6)[..., None] * np.minimum(w, 1)[..., None], np.minimum(w, 1)))
    x, w = levels.pop()
    out = x / np.maximum(w, 1e-6)[..., None]
    for x, w in reversed(levels):
        up = np.stack([ndi.zoom(out[..., k], 2, order=1, mode="nearest", grid_mode=True) for k in range(3)], -1)
        out = x + up * (1 - w)[..., None]
    return out


def small():
    """Las versiones propias de Babilonia de las imágenes que comparten todas."""
    for name in SMALL:
        source = images.DATA / f"{name}.png"
        if source.exists():
            im = Image.open(source).convert("RGB")
            im.resize((512, 512), Image.LANCZOS).save(images.DATA / f"{name}-real.png")


images.save, images.fill = tight, smooth

if __name__ == "__main__":
    small()
    images.main()
