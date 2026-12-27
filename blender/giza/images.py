"""Pasa a WebP las imágenes que usa la página: luz, colores del suelo y piedras.

La luz se guarda dividida entre un máximo y con la curva sRGB, para que las sombras no se
partan en franjas al comprimir. El mismo máximo va escrito en el modelo.

    .venv/bin/python -I blender/giza/images.py measured
"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).parent))
import plan as P  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/giza"
OUT = ROOT / "public/scenes/giza"


def curve(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)


def save(a, name, quality, size=None, lossless=False):
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    if size and im.width != size:
        im = im.resize((size, size * im.height // im.width), Image.LANCZOS)
    im.save(OUT / f"{name}.webp", quality=quality, method=6, lossless=lossless)
    print(f"{name}.webp", im.size, (OUT / f"{name}.webp").stat().st_size // 1024, "KB")


def fill(a):
    """Los huecos sin calcular toman el color del vecino, para que no manchen los bordes."""
    empty = a.max(-1) < 0.004
    idx = ndi.distance_transform_edt(empty, return_distances=False, return_indices=True)
    return a[tuple(idx)]


def light(version, top):
    for part in ("ground", "works"):
        for tag in "ab":
            path = DATA / f"light-{version}-{part}-{tag}.npy"
            if path.exists():
                a = fill(np.load(path))
                save(curve(a / top), f"{version}-{part}-{tag}", 82)


def peak(version):
    """Máximo común de las cuatro imágenes, sin contar los pocos puntos con ruido ni los pegados a un foco."""
    top = max(np.percentile(np.load(p), 99.97) for p in DATA.glob(f"light-{version}-*.npy"))
    return round(min(float(top) * 1.02, 1.4), 3)


def water():
    """Profundidad, zona supuesta del canal y distancia a la orilla."""
    for version in ("measured", "tale"):
        d = np.load(DATA / f"relief-{version}.npz")
        n = 768
        t = (np.arange(n) + 0.5) / n * (d["z"].shape[0] - 1)
        at = np.meshgrid(t, t, indexing="ij")
        z, shore = (ndi.map_coordinates(d[k], at, order=1) for k in ("z", "shore"))
        e = P.CENTER[0] - P.HALF + (np.arange(n) + 0.5) * 2 * P.HALF / n
        y = P.CENTER[1] + P.HALF - (np.arange(n) + 0.5) * 2 * P.HALF / n
        mask = inside(P.CANAL, e, y) | inside(P.MARINA, e, y)
        depth = ndi.gaussian_filter(np.clip((P.FLOOD - z) / 10, 0, 1), 1.8)  # el canal se dibujó con esquinas: el barro las redondea
        save(np.dstack([depth, ndi.gaussian_filter(mask.astype(float), 1.2), np.clip(-shore / 40, 0, 1)]),
             f"{version}-water", 90)


def inside(points, e, y):
    X, Y = np.meshgrid(e, y)
    hit = np.zeros(X.shape, bool)
    for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
        cross = (Y < y0) != (Y < y1)
        with np.errstate(divide="ignore", invalid="ignore"):
            hit ^= cross & (X < (x1 - x0) * (Y - y0) / (y1 - y0) + x0)
    return hit


def tiles():
    for name, q in (("casing", 72), ("masonry", 72), ("adobe", 68), ("rock", 74), ("earth", 60), ("gravel", 66)):
        save(np.asarray(Image.open(DATA / f"{name}.png").convert("RGB"), np.float32) / 255, name, q)
    save(np.asarray(Image.open(DATA / "edge.png").convert("RGB"), np.float32) / 255, "edge", 74)
    save(np.asarray(Image.open(DATA / "waves.png").convert("RGB"), np.float32) / 255, "waves", 88)
    water()


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    what = sys.argv[1:] or ["tiles", "measured", "tale"]
    for w in what:
        if w == "tiles":
            tiles()
            continue
        top = peak(w)
        (DATA / f"{w}-light.json").write_text(json.dumps({"top": top}))
        print(w, "luz máxima", top)
        light(w, top)
        save(np.asarray(Image.open(DATA / f"ground-{w}.png").convert("RGB"), np.float32) / 255, f"{w}-ground", 80)
