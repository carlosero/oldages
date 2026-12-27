"""Herramientas para componer las imágenes de color de una maqueta con materiales libres.

Corre con el Python del proyecto. Las imágenes van en `float32`, de 0 a 1, y se guardan en `data/<lugar>/`:

- `ground-<versión>.png`: el color del suelo entero, visto desde arriba. Se pinta con `Plane`.
- las de `P.TILES`: piedras, barros o maderas que se repiten sobre las obras.
- `rock`, `gravel`, `waves` y `edge`: la página las pide siempre. Si una versión necesita la suya,
  se guarda como `edge-<versión>`.

No hay mapas de relieve fino: las juntas y los bordes de los bloques van pintados.
"""

from math import pi

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

import plan as P
from comun import place
from comun.fields import inside, polyline, smoothstep  # noqa: F401  (también para quien importe esto)

OUT = place.DATA
GROUND = 2048
TILE = 1024


# --- Lo básico --------------------------------------------------------------------------------
def load(name, size, kind="color"):
    """Material bajado, a ese tamaño. Lo busca en la carpeta de esta maqueta y, si no está, en las demás."""
    raw = place.ROOT / "data/raw"
    found = [p for p in (place.RAW / "materiales" / f"{name}_{kind}.jpg", *sorted(raw.glob(f"*/materiales/{name}_{kind}.jpg"))) if p.exists()]
    if not found:
        raise SystemExit(f"Falta el material {name}_{kind}.jpg: apúntalo en fuentes.json y bájalo con pipeline/download.py")
    im = Image.open(found[0]).convert("RGB").resize((size, size), Image.LANCZOS)
    return np.asarray(im, np.float32) / 255


def save(a, name):
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(OUT / f"{name}.png")
    print(name, a.shape[:2], (a.reshape(-1, a.shape[-1]).mean(0) * 255).round().astype(int) if a.ndim == 3 else a.mean())


def grey(a):
    return a @ np.array([0.3, 0.59, 0.11], np.float32)


def flat(a, radius):
    """Quita las manchas grandes para que la repetición no se note. Queda con media 1."""
    return a / np.maximum(ndi.gaussian_filter(a, radius, mode="wrap"), 1e-3)


def mix(a, b, t):
    t = np.asarray(t)[..., None] if np.ndim(t) == 2 else t
    return a * (1 - t) + np.asarray(b, np.float32) * t


def rgb(*c):
    return np.array(c, np.float32) / 255


def paint(color, shape):
    """Imagen lisa de un color, para empezar a pintar encima."""
    return np.broadcast_to(color, (*np.broadcast_shapes(shape), 3)).copy()


def cloud(seed, size, scale, slope=2.0):
    """Ruido que se repite sin costura, entre -1 y 1. `scale` es el tamaño de las manchas en píxeles."""
    rng = np.random.default_rng(seed)
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(size), np.fft.fftfreq(size)))
    p = 1 / np.maximum(f, 1 / scale) ** slope
    p[0, 0] = 0
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((size, size))) * p).real
    return np.clip(a / a.std() / 2.2, -1.4, 1.4).astype(np.float32)


# --- Piedras que se repiten -------------------------------------------------------------------
def blocks(seed, courses, wide, joint, wobble):
    """Hiladas de bloques: junta (0) o piedra (1), un número por bloque, el alto dentro del bloque y los píxeles hasta la junta.

    `courses` son las hiladas que caben en la imagen y `wide`, el ancho menor y mayor de un bloque en píxeles.
    """
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:TILE, 0:TILE].astype(np.float32)
    shift = cloud(seed + 1, TILE, 90, 1.6) * wobble
    y2, x2 = (y + shift) % TILE, (x + np.roll(shift, 300, 1)) % TILE
    edges = np.linspace(0, TILE, courses + 1)
    edges[1:-1] += rng.uniform(-0.14, 0.14, courses - 1) * TILE / courses
    near = np.full((TILE, TILE), 1e3, np.float32)
    ident = np.zeros((TILE, TILE), np.float32)
    inner = np.zeros((TILE, TILE), np.float32)
    for k in range(courses):
        a, b = edges[k], edges[k + 1]
        row = (y2 >= a) & (y2 < b)
        cuts = [rng.uniform(0, 1) * wide[1]]
        while cuts[-1] < TILE + cuts[0] - wide[0] * 0.8:
            cuts.append(cuts[-1] + rng.uniform(*wide))
        cuts[-1] = cuts[0] + TILE
        for c0, c1 in zip(cuts, cuts[1:]):
            xs = (x2 - c0) % TILE
            m = row & (xs < c1 - c0)
            d = np.minimum(np.minimum(xs[m], c1 - c0 - xs[m]), np.minimum(y2[m] - a, b - y2[m]))
            near[m], ident[m], inner[m] = d, rng.uniform(0, 1), (y2[m] - a) / (b - a)
    return smoothstep(joint * 0.35, joint, near), ident, inner, near


def masonry(name, seed, courses, wide, tone, other, joint_color, joint, wobble, spread, stain, grain=("rock_boulder_dry", "sandstone_cracks")):
    """Muro de bloques con sus juntas. `tone` y `other` son los colores entre los que cambian los bloques, y
    `spread`, cuánto; `wobble` tuerce las hiladas y `stain` es el color de las manchas."""
    gap, ident, inner, near = blocks(seed, courses, wide, joint, wobble)
    grit = 0.55 * flat(grey(load(grain[0], TILE)), 60) + 0.45 * flat(grey(load(grain[1], TILE)), 60)
    c = mix(paint(tone, (TILE, TILE)), other, np.clip(0.5 + spread * (ident - 0.5) * 2, 0, 1))
    c *= (1 + 0.5 * spread * (((ident * 7.31) % 1) - 0.5))[..., None]
    c *= (0.5 + 0.5 * grit)[..., None]
    # Borde iluminado arriba y sombra abajo: hace de relieve sin gastar otra imagen.
    lip = smoothstep(16, 0, near)
    c *= (1 + 0.13 * lip * (0.5 - inner) * 2)[..., None]
    c = mix(c, rgb(*stain), 0.20 * smoothstep(0.1, 0.95, 0.5 + 0.5 * cloud(seed + 5, TILE, 260, 1.8)))
    c = mix(joint_color * (0.8 + 0.2 * grit)[..., None], c, gap)
    save(c, name)


def adobe(name="adobe", tone=rgb(168, 136, 98), other=rgb(146, 114, 78), plaster=rgb(184, 154, 114)):
    """Ladrillos de barro con revoque gastado."""
    gap, ident, inner, near = blocks(21, 40, (30, 52), 3.0, 1.6)
    dirt = flat(grey(load("gravelly_sand", TILE)), 80)
    worn = smoothstep(-0.25, 0.45, cloud(22, TILE, 220, 1.9))
    c = mix(paint(tone, (TILE, TILE)), other, 0.6 * ident)
    c = mix(c * 0.72, c, np.maximum(gap, worn * 0.85))
    c = mix(c, plaster, 0.55 * worn) * (0.45 + 0.55 * dirt)[..., None]
    c *= (1 + 0.10 * cloud(23, TILE, 380, 2.0))[..., None]
    save(c, name)


def earth(name="earth", tone=rgb(206, 180, 140), other=rgb(184, 156, 116)):
    """Tierra apisonada: rampas, muelles, suelos y calles."""
    dirt = 0.5 * flat(grey(load("dirt_aerial_03", TILE)), 120) + 0.5 * flat(grey(load("gravelly_sand", TILE)), 60)
    c = mix(paint(tone, (TILE, TILE)), other, 0.5 + 0.5 * cloud(25, TILE, 240, 1.8))
    save(c * (0.35 + 0.65 * dirt)[..., None], name)


def rock(name="rock", tone=rgb(212, 192, 158), beds=0.10):
    """Roca con las capas tumbadas, para taludes y paredes. `beds` es cuánto se marcan."""
    cliff = np.rot90(load("marble_cliff_04", TILE))
    g = flat(grey(cliff), 170)
    tint = cliff / np.maximum(grey(cliff), 0.05)[..., None]
    c = tone * (0.42 + 0.58 * np.clip(g, 0.25, 1.4))[..., None] * (0.86 + 0.14 * tint)
    y, x = np.mgrid[0:TILE, 0:TILE].astype(np.float32)
    layer = 0.5 + 0.5 * np.sin(2 * np.pi * (y / TILE * 7 + 0.5 * cloud(31, TILE, 500, 2.0)))
    c *= (0.94 + beds * layer)[..., None]
    save(c, name)


def gravel():
    """Grava: solo claridad, para dar grano fino al suelo de cerca."""
    g = flat(grey(load("coast_sand_01", TILE)), 120)
    fine = flat(grey(load("sandstone_cracks", TILE)), 90)
    g = np.clip(0.5 + 0.62 * (g - 1) + 0.25 * (fine - 1), 0, 1)
    save(np.repeat(g[..., None], 3, 2), "gravel")


def waves():
    """Olas cortas que se repiten sin costura: pendiente hacia el este en rojo y hacia el sur en verde."""
    n = 512
    rng = np.random.default_rng(61)
    kx, ky = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n)
    k = np.hypot(kx, ky)
    # Van sobre todo con el viento del norte, con algo de desorden.
    along = np.where(k > 0, np.abs(ky * 0.92 + kx * 0.39) / np.maximum(k, 1), 0)
    size = np.where(k > 2, np.exp(-((np.log2(np.maximum(k, 1)) - 3.6) ** 2) / 2.6), 0) / np.maximum(k, 1) * (0.25 + along**2)
    f = size * np.exp(2j * np.pi * rng.uniform(size=(n, n)))
    dx, dy = (np.fft.ifft2(1j * a * f).real for a in (kx, ky))
    s = max(dx.std(), dy.std()) * 3.2
    save(np.dstack([0.5 + 0.5 * dx / s, 0.5 + 0.5 * dy / s, np.full((n, n), 0.5)]).astype(np.float32), "waves")


# --- Suelo y corte ----------------------------------------------------------------------------
class Plane:
    """El relieve de una versión visto desde arriba, al tamaño de la imagen del suelo.

    Trae cada cuadrícula guardada con su nombre (`z`, `shore`…), `E` e `Y` en metros del plano, `px` (metros
    por píxel), `slope` (pendiente: 1 son 45 grados) y `hollow` (metros por debajo de lo que lo rodea).
    `cloud(semilla, metros)` da ruido con manchas de ese tamaño.
    """

    def __init__(self, version, size=GROUND):
        place.choose(version)
        d = np.load(OUT / f"relief-{version}.npz")
        t = (np.arange(size) + 0.5) / size * (d["z"].shape[0] - 1)
        at = np.meshgrid(t, t, indexing="ij")
        self.__dict__.update({k: ndi.map_coordinates(d[k], at, order=1).astype(np.float32) for k in d.files})
        self.version, self.size, self.shape, self.px = version, size, (size, size), 2 * P.HALF / size
        e = P.CENTER[0] - P.HALF + (np.arange(size) + 0.5) * self.px
        y = P.CENTER[1] + P.HALF - (np.arange(size) + 0.5) * self.px
        self.E, self.Y = np.meshgrid(e.astype(np.float32), y.astype(np.float32))
        gy, gx = np.gradient(ndi.gaussian_filter(self.z, 1.2), self.px)
        self.slope = np.hypot(gx, gy)
        self.hollow = ndi.gaussian_filter(self.z, 5) - self.z

    def cloud(self, seed, metres, slope=1.8):
        return cloud(seed, self.size, max(metres / self.px, 2), slope)

    def save(self, color):
        save(color, f"ground-{self.version}")

    def mask(self, a, name):
        """Mancha en grises para repartir cosas en Blender: se lee con `scatter.mask("<nombre>-<versión>")`."""
        Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((1024, 1024), Image.BOX).save(OUT / f"{name}-{self.version}.png")


class Rim:
    """El corte del borde del disco, desenrollado: una vuelta entera de ancho y, de alto, desde `FLOOR` hasta `EDGE_TOP`.

    `e` e `y` son los metros del plano de cada columna; `top`, la altura del suelo en ella; `z`, la altura de cada
    fila, y `depth`, lo que hay hasta la superficie. `big` y `fine` son ruido de manchas grandes y pequeñas.
    """

    def __init__(self, version, w=4096, h=256):
        place.choose(version)
        self.grids = np.load(OUT / f"relief-{version}.npz")
        self.w, self.h, self.shape = w, h, (h, w)
        a = (np.arange(w) + 0.5) / w * 2 * np.pi
        self.e, self.y = P.CENTER[0] + P.RADIUS * np.cos(a), P.CENTER[1] + P.RADIUS * np.sin(a)
        self.top = self.sample(self.grids["z"])
        self.z = (P.EDGE_TOP - (np.arange(h) + 0.5) / h * (P.EDGE_TOP - P.FLOOR))[:, None]
        self.depth = self.top[None, :] - self.z
        self.big, self.fine = cloud(51, w, 700, 2.0)[:h], cloud(52, w, 40, 1.3)[:h]

    def sample(self, grid):
        n = grid.shape[0]
        at = [(P.CENTER[1] + P.HALF - self.y) / (2 * P.HALF) * (n - 1), (self.e - P.CENTER[0] + P.HALF) / (2 * P.HALF) * (n - 1)]
        return ndi.map_coordinates(grid, at, order=1)


def edge(version, layers, name="edge"):
    """Corte del borde por capas, de arriba abajo: `[(metros de grueso, color, otro color), …]`. La última llega al fondo."""
    r = Rim(version)
    c, start = None, 0.0
    for thick, tone, other in layers:
        line = np.sin(r.z / (thick or r.depth.max()) * 5 * pi + 3 * r.big)
        body = mix(paint(tone, r.shape), other, smoothstep(-0.5, 0.6, r.fine + 0.6 * line))
        soft = 0.18 * (thick or 1)
        c = body if c is None else mix(c, body, smoothstep(start - soft, start + soft, r.depth + 1.4 * soft * r.big))
        start += thick or 0
    save(c.astype(np.float32), name)
