"""Pasa a WebP las imágenes que usa la página: luz, colores del suelo y piedras.

La luz se guarda dividida entre un máximo y con la curva sRGB, para que las sombras no se
partan en franjas al comprimir. El mismo máximo va escrito en el modelo.

El `images.py` de cada maqueta solo dice cuál es su plan y llama a `main()`:

    .venv/bin/python -I blender/<lugar>/images.py [tiles] [<versión> …] [--out CARPETA]

Sin nombres lo hace todo. `tiles` son las piedras, el corte y las olas; cada versión, su suelo y su luz.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

import plan as P
from comun import place

DATA = place.DATA
QUALITY = {"adobe": 68, "rock": 74, "earth": 60, "gravel": 66, "edge": 74, "waves": 88}  # las demás, 72
ALWAYS = ("rock", "gravel", "edge", "waves")  # la página las pide aunque ninguna obra las use


def curve(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)


def save(a, path, quality):
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path, quality=quality, method=6)
    print(path.name, a.shape[1::-1], path.stat().st_size // 1024, "KB")


def copy(name, path, quality):
    save(np.asarray(Image.open(DATA / f"{name}.png").convert("RGB"), np.float32) / 255, path, quality)


def fill(a):
    """Los huecos sin calcular toman el color del vecino, para que no manchen los bordes."""
    empty = a.max(-1) < 0.004
    idx = ndi.distance_transform_edt(empty, return_distances=False, return_indices=True)
    return a[tuple(idx)]


def lights(version):
    """Las imágenes de luz que haya de una versión: del suelo y de las obras, entera y solo con lo comprobado."""
    paths = [DATA / f"light-{version}-{part}-{tag}.npy" for part in ("ground", "works") for tag in "ab"]
    return [p for p in paths if p.exists()]


def peak(version):
    """Máximo común de las imágenes de luz, sin contar los pocos puntos con ruido ni los pegados a un foco."""
    top = max(np.percentile(np.load(p), 99.97) for p in lights(version))
    return round(min(float(top) * 1.02, getattr(P, "PEAK", 1.4)), 3)


def tiles(out):
    """Las piedras de `P.TILES` y las que la página pide siempre, con las propias de cada versión si las hay."""
    for name in dict.fromkeys([*getattr(P, "TILES", {}), *ALWAYS]):
        found = [(DATA / f"{name}.png", name), *((DATA / f"{name}-{v}.png", f"{v}-{name}") for v in P.VERSIONS)]
        found = [(path.stem, to) for path, to in found if path.exists()]
        if not found:
            print(f"FALTA {name}.png en {DATA.relative_to(place.ROOT)}")
        for source, to in found:
            copy(source, out / f"{to}.webp", QUALITY.get(name, 72))


def version(name, out):
    top = peak(name)
    (DATA / f"{name}-light.json").write_text(json.dumps({"top": top}))
    print(name, "luz máxima", top)
    for path in lights(name):
        save(curve(fill(np.load(path)) / top), out / f"{path.stem.removeprefix('light-')}.webp", 82)
    copy(f"ground-{name}", out / f"{name}-ground.webp", 80)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("what", nargs="*", choices=["tiles", *P.VERSIONS])
    p.add_argument("--out", type=Path, default=place.PUBLIC)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    for what in a.what or ["tiles", *P.VERSIONS]:
        tiles(a.out) if what == "tiles" else version(what, a.out)
