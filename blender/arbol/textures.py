"""Pinta las imágenes que se repiten (corteza, follaje, roca y madera cortada) y el suelo.

    .venv/bin/python -I blender/arbol/textures.py [imágenes] [pemon]
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import plan as P  # noqa: E402
from comun import textures as T  # noqa: E402
from comun.textures import cloud, flat, grey, load, mix, rgb, smoothstep  # noqa: E402
from recortes import need  # noqa: E402

SIZE = 1024


def soft(a, radius):
    return ndi.gaussian_filter(a, radius, mode="wrap")


def between(a, b, t):
    """Como `mix`, pero para cuadrículas de un solo número por punto."""
    return a * (1 - t) + b * t


def relief(height, fine, wide):
    """De 0 en los huecos a 1 en lo que sobresale, sin las lomas grandes."""
    a = soft(height, fine) - soft(height, wide)
    low, high = np.percentile(a, [2, 97])
    return np.clip((a - low) / (high - low), 0, 1)


def bark(name="corteza", source="bark_willow_02", tone=rgb(172, 148, 128), warm=0.45):
    """Corteza de placas largas, con las grietas oscuras y el canto de arriba más claro."""
    height, colour = grey(load(source, SIZE, "height")), load(source, SIZE)
    rise = relief(height, 0.8, 26)
    grain = flat(grey(colour), 40)
    tint = colour / np.maximum(grey(colour), 0.05)[..., None]
    c = tone * (1 - warm + warm * tint)
    c = c * (0.55 + 0.45 * np.clip(grain, 0.3, 1.7))[..., None]
    c = c * (0.24 + 0.88 * smoothstep(0.0, 0.62, rise))[..., None]
    lip = np.clip((np.roll(height, 3, 0) - np.roll(height, -3, 0)) * -2.6, -0.16, 0.16)
    T.save(np.clip(c * (1 + lip + 0.10 * cloud(3, SIZE, 420, 2.0))[..., None], 0, 1), name)


def crowns(height, seed, gap=8):
    """A qué copa pertenece cada punto de una selva vista desde arriba: tres números al azar por copa."""
    h = soft(height, 3.0)
    y, x = np.nonzero((h == ndi.maximum_filter(h, 2 * gap + 1, mode="wrap")) & (h > np.percentile(h, 22)))
    around = [(i, j) for i in (-SIZE, 0, SIZE) for j in (-SIZE, 0, SIZE)]
    tree = cKDTree(np.concatenate([np.c_[y + i, x + j] for i, j in around]))
    Y, X = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    bend = 3.5
    where = np.dstack([Y + bend * cloud(seed + 1, SIZE, 24, 1.2), X + bend * cloud(seed + 2, SIZE, 24, 1.2)]).reshape(-1, 2)
    owner = tree.query(where)[1] % len(y)
    return np.random.default_rng(seed).random((len(y), 3))[owner].reshape(SIZE, SIZE, 3)


def leaves(name="follaje"):
    """La selva vista desde arriba: cientos de copas redondas, cada una de su verde, con huecos oscuros entre ellas.

    El relieve es el de una foto de musgo, que a esta escala tiene la misma forma que un bosque. Va a dos tamaños, para
    que haya manchas de copas grandes y otras de copas menudas.
    """
    half = np.tile(grey(load("moss002", SIZE // 2, "height")), (2, 2))
    small = smoothstep(-0.10, 0.16, cloud(41, SIZE, 210, 1.7))
    big, tiny = grey(load("moss002", SIZE, "height")), np.roll(half, (170, 90), (0, 1))
    fine = flat(grey(load("moss002", SIZE)), 6)
    a = np.where((small > 0.5)[..., None], crowns(tiny, 9, 4), crowns(big, 7))
    dome = between(relief(big, 1.0, 22), relief(tiny, 0.7, 12), small)
    # Tonos claros: el verde de verdad lo pone el color de cada punto de la copa.
    c = mix(T.paint(rgb(156, 172, 116), (SIZE, SIZE)), rgb(188, 190, 124), smoothstep(0.62, 1.0, a[..., 0]))
    c = mix(c, rgb(128, 156, 114), smoothstep(0.35, 0.0, a[..., 0]))
    c = mix(c, rgb(214, 196, 150), 0.75 * smoothstep(0.955, 0.985, a[..., 1]))  # alguna copa en flor o con hoja nueva
    c = c * (0.70 + 0.56 * a[..., 2])[..., None]
    (by, bx), (ty, tx) = np.gradient(soft(big, 1.6)), np.gradient(soft(tiny, 1.1))
    light = np.clip(1 + between(7.0 * (bx * 0.55 + by * 0.75), 4.5 * (tx * 0.55 + ty * 0.75), small), 0.62, 1.4)
    c = c * (0.10 + 0.98 * smoothstep(0.05, 0.75, dome))[..., None] * light[..., None] * (0.62 + 0.38 * np.clip(fine, 0.2, 2.2))[..., None]
    even = c / np.maximum(np.dstack([soft(c[..., k], 70) for k in range(3)]), 1e-3) * c.mean((0, 1))  # sin manchas grandes: de lejos dibujarían una cuadrícula
    T.save(np.clip(even * 1.08, 0, 1), name)


def rock():
    """Arenisca rosada en capas casi tumbadas. La página la usa también en las cuestas; los chorretes van en el color de cada punto."""
    height, colour = grey(load("rock023", SIZE, "height")), load("rock023", SIZE)
    grain = flat(grey(colour), 60)
    c = mix(T.paint(rgb(208, 170, 140), (SIZE, SIZE)), rgb(186, 152, 132), 0.5 + 0.5 * cloud(12, SIZE, 260, 2.0))
    c = mix(c, rgb(222, 196, 166), 0.55 * smoothstep(0.35, 0.9, cloud(13, SIZE, 150, 1.8)))
    bed = ndi.gaussian_filter1d(cloud(15, SIZE, 26, 1.0), 170, axis=1, mode="wrap")  # vetas finas, a lo largo
    bed /= bed.std() * 2
    c = c * (1 + 0.13 * np.clip(bed, -1.5, 1.5))[..., None]
    c = c * (0.28 + 0.72 * np.clip(grain, 0.25, 1.5))[..., None]
    c = c * (0.78 + 0.28 * relief(height, 1.0, 40))[..., None]
    T.save(np.clip(c, 0, 1), "rock")


def timber(name="madera"):
    """Madera recién cortada: la fibra corre hacia arriba y se abre en astillas."""
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    fibre = ndi.gaussian_filter1d(cloud(21, SIZE, 14, 0.9), 60, axis=0, mode="wrap")
    fibre /= fibre.std() * 2
    broad = ndi.gaussian_filter1d(cloud(22, SIZE, 90, 1.6), 200, axis=0, mode="wrap")
    broad /= broad.std() * 2
    crack = ndi.gaussian_filter1d(cloud(23, SIZE, 9, 0.7), 34, axis=0, mode="wrap")
    crack /= crack.std() * 2
    c = mix(T.paint(rgb(232, 214, 182), (SIZE, SIZE)), rgb(212, 182, 142), np.clip(0.5 + 0.55 * broad, 0, 1))
    c = c * (1 + 0.16 * fibre)[..., None]
    c = mix(c, c * rgb(120, 84, 56), 0.8 * smoothstep(0.75, 1.25, crack))
    T.save(np.clip(c, 0, 1), name)


def bushes(name="gravel", side=512, across=9):
    """Grano del suelo de cerca: solo claridad. Son matas redondas, que valen para copas de selva y para hierba de sabana."""
    rng = np.random.default_rng(55)
    y, x = (q.ravel() / across * side for q in np.mgrid[0:across, 0:across] + rng.uniform(0.05, 0.95, (2, across, across)))
    bright, size = rng.normal(0, 1, len(x)), rng.uniform(0.75, 1.25, len(x))
    around = [(i, j) for i in (-side, 0, side) for j in (-side, 0, side)]
    tree = cKDTree(np.concatenate([np.c_[y + i, x + j] for i, j in around]))
    Y, X = np.mgrid[0:side, 0:side].astype(np.float32)
    far, who = tree.query(np.dstack([Y + 7 * cloud(56, side, 40, 1.4), X + 7 * cloud(57, side, 40, 1.4)]).reshape(-1, 2), k=2)
    who = who[:, 0] % len(x)
    dome = np.sqrt(np.clip(1 - (far[:, 0] / (0.62 * side / across * size[who])) ** 2, 0, 1)).reshape(side, side)
    edge = smoothstep(0, 7, (far[:, 1] - far[:, 0]).reshape(side, side))
    leaf = grey(load("moss002", side, "height"))
    g = 0.30 * soft(dome, 1.5) * (0.6 + 0.4 * edge) + 0.055 * bright[who].reshape(side, side) + 0.16 * (relief(leaf, 0.6, 9) - 0.5) + 0.05 * cloud(58, side, 60, 1.4)
    T.save(np.repeat(np.clip(0.5 + g - g.mean(), 0, 1)[..., None], 3, 2), name)


# --- El suelo del Roraima -------------------------------------------------------------------------
def photo(plane, name):
    """Un recorte de satélite llevado a la cuadrícula del suelo: rojo, verde, azul e infrarrojo."""
    a, west, north, dx, dy = need(name)
    lat, lon = P.ORIGIN[0] + plane.Y / P.DEGREE[0], P.ORIGIN[1] + plane.E / P.DEGREE[1]
    at = [(north - lat) / dy - 0.5, (lon - west) / dx - 0.5]
    return np.dstack([ndi.map_coordinates(a[..., k].astype(np.float32), at, order=1, mode="nearest") for k in range(4)])


def treetops(shape, metres, seed):
    """Copas de unos 30 metros vistas desde arriba, de 0 a 1, a los metros por punto que tenga el suelo."""
    a = grey(load("moss002", SIZE, "height"))
    out = np.zeros(shape, np.float32)
    for k, tile in enumerate((1290, 1733)):  # dos medidas que no casan: así no se ve que se repite
        n = int(round(tile / metres))
        small = np.asarray(Image.fromarray((np.roll(a, 311 * (k + seed), (0, 1)) * 65535).astype(np.uint16)).resize((n, n), Image.BOX), np.float32) / 65535
        r = relief(small, 0.4, 5)
        out = np.maximum(out, 0) + np.tile(np.rot90(r, k), (shape[0] // n + 1, shape[1] // n + 1))[: shape[0], : shape[1]] * (0.6, 0.4)[k]
    return out


def pemon():
    """El suelo con los colores de verdad, que son de Sentinel-2. Donde las dos fotos traen nubes, la selva se completa."""
    p = T.Plane("pemon")
    a, b = photo(p, "s2_2020"), photo(p, "s2_2021")
    empty = lambda q: ndi.binary_dilation(q[..., :3].min(-1) < 90, iterations=4)  # noqa: E731
    blue = lambda q: np.where(empty(q), 9e3, q[..., 2])  # noqa: E731
    shot = np.where((blue(a) < blue(b))[..., None], a, b)
    top = p.top > 0.5
    wood = smoothstep(0.35, 0.65, p.forest)
    # Nube: demasiado azul para ser hoja, hierba o roca. La mancha se ensancha para llevarse también su sombra.
    limit = 455 * wood + 760 * (1 - wood)
    limit = np.where(top, 1000, limit)
    foul = ndi.binary_dilation((np.minimum(blue(a), blue(b)) > limit) & ~top, iterations=3).astype(np.float32)
    foul = np.maximum(foul, smoothstep(0.10, 0.34, ndi.gaussian_filter(foul, 34)) * ~top)
    foul = ndi.gaussian_filter(foul, 2.5)
    # De lo que mide el satélite, con la calima del aire, a color de verdad.
    real = np.clip((shot[..., :3] - [205, 330, 280]) * [3.0e-4, 3.45e-4, 2.75e-4], 0.012, 0.5)
    real[..., 1] = np.maximum(real[..., 1], 0.74 * real[..., 0])
    # Al pie de las paredes las dos fotos se tomaron con sombras distintas y salen manchas de colores: también se completan.
    away = ndi.distance_transform_edt(~top) * p.px
    foul = np.maximum(foul, smoothstep(760, 560, away + 130 * p.cloud(19, 240)) * smoothstep(-3300, -2500, p.Y) * ~top)
    odd = ((real[..., 0] > 1.22 * real[..., 1]) | (real[..., 2] > 0.86 * real[..., 1])) & (away < 650) & ~top
    odd = ndi.gaussian_filter(ndi.binary_dilation(ndi.binary_opening(odd, iterations=1), iterations=7).astype(np.float32), 3)
    foul = np.maximum(foul, np.clip(odd * 1.4, 0, 1))
    clear = (1 - foul) * wood * ~top
    luma = shot[..., :3].mean(-1)
    near = ndi.gaussian_filter(luma * clear, 45) / np.maximum(ndi.gaussian_filter(clear, 45), 1e-3)
    usual = np.median(luma[clear > 0.9])
    sun = between(np.ones(p.shape), np.clip(luma / np.maximum(near, 200), 0.55, 1.6) ** 1.5 * np.clip(near / usual, 0.7, 1.3) ** 0.8, clear)  # lo que la foto dice de cada ladera
    hill = np.clip(-p.hollow / 26, -1, 1)  # las lomas, claras; las quebradas, oscuras
    leaf = mix(T.paint(np.array([0.024, 0.045, 0.017]), p.shape), np.array([0.050, 0.070, 0.024]), smoothstep(-0.5, 1.0, 0.8 * p.cloud(5, 700) + 0.7 * p.cloud(6, 190) + 0.5 * hill))
    leaf = mix(leaf, np.array([0.017, 0.036, 0.019]), 0.75 * smoothstep(-0.15, -0.9, hill + 0.3 * p.cloud(14, 260)))
    leaf = leaf * sun[..., None]
    south = smoothstep(-600, -2300, p.Y + 500 * p.cloud(15, 900))  # la sabana está al sur; en lo demás, donde no hay selva hay matorral
    shrub = mix(T.paint(np.array([0.060, 0.076, 0.030]), p.shape), np.array([0.095, 0.092, 0.050]), smoothstep(-0.2, 0.9, p.cloud(16, 120)))
    grass = mix(T.paint(np.array([0.170, 0.145, 0.078]), p.shape), np.array([0.100, 0.108, 0.044]), smoothstep(-0.7, 0.7, p.cloud(7, 420) + 0.6 * p.cloud(17, 90)))
    grass = mix(grass, np.array([0.225, 0.165, 0.105]), 0.5 * smoothstep(0.4, 1.0, p.cloud(18, 260)))
    open_ = mix(real, mix(shrub, grass, south), foul)
    c = mix(open_, leaf, wood)
    # Detalle más fino que el del satélite.
    shade = 0.50 + 0.92 * treetops(p.shape, p.px, 0)
    c *= between(1 + 0.12 * p.cloud(8, 28, 1.2), shade, wood * (1 - top))[..., None]
    stone = flat(grey(load("lichen_rock", SIZE)), 30)
    n = int(round(620 / p.px))
    stone = np.asarray(Image.fromarray(np.clip(stone * 90, 0, 255).astype(np.uint8)).resize((n, n), Image.BOX), np.float32) / 90
    stone = np.tile(stone, (p.size // n + 1,) * 2)[: p.size, : p.size]
    vein = np.abs(p.cloud(9, 130, 1.6))
    bald = T.paint(np.array([0.150, 0.120, 0.103]), p.shape) * (0.55 + 0.45 * stone)[..., None]
    bald = mix(bald, np.array([0.235, 0.190, 0.155]), 0.55 * smoothstep(0.35, 0.95, p.cloud(10, 210)))  # arena clara
    bald = mix(bald, np.array([0.050, 0.058, 0.034]), 0.65 * smoothstep(0.15, 0.80, p.cloud(11, 330) + 0.3 * p.cloud(12, 60)))  # matas entre las rocas
    bald *= (0.50 + 0.50 * smoothstep(0.02, 0.16, vein))[..., None]  # grietas
    seen = luma / np.maximum(ndi.gaussian_filter(luma, 40), 200)
    summit = bald * np.clip(seen, 0.6, 1.5)[..., None] ** 1.6 * (1 + 0.22 * p.cloud(19, 800))[..., None]
    c = np.where(top[..., None], summit, c)
    island = smoothstep(0.35, 0.65, p.wei)
    c = mix(c, mix(bald * 0.9, leaf * 1.1, smoothstep(-0.35, 0.3, p.cloud(13, 180))), island)
    # En las cuestas fuertes asoma la tierra; en las vaguadas todo es más oscuro.
    c *= (1 - 0.22 * smoothstep(6, 34, p.hollow) * ~top)[..., None]
    c = np.clip(c * 1.15, 0, 1)
    p.save(np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055).astype(np.float32))


def tiles():
    bark()
    leaves()
    rock()
    timber()
    bushes()
    T.waves()


if __name__ == "__main__":
    what = sys.argv[1:] or ["imágenes", "pemon"]
    if "imágenes" in what:
        tiles()
    if "pemon" in what:
        pemon()
