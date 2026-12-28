"""Compone las imágenes de color de las maquetas de Babel con materiales libres de Poly Haven y dibujo propio.

- `ladrillo`, `adobe`, `revoque`, `estera`, `cal`, `losas`: lo que se repite sobre las obras.
- `ground-<versión>.png`: el color del suelo entero, visto desde arriba.
- `edge.png`, `rock`, `gravel` y `waves`: las pide siempre la página.

    .venv/bin/python -I blender/babel/textures.py [tiles] [genesis] [jubileos] [real] [edge] …
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import plan as P  # noqa: E402
from comun import textures as T  # noqa: E402
from comun.textures import TILE, cloud, flat, grey, load, mix, paint, polyline, rgb, save, smoothstep  # noqa: E402


# --- Lo que se repite sobre las obras ------------------------------------------------------------------
def courses(seed, rows, across, joint, wobble=1.0):
    """Hiladas de ladrillos iguales, a soga: junta (0) o ladrillo (1), un número por ladrillo, el alto dentro de él y la hilada."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:TILE, 0:TILE].astype(np.float32)
    shift = cloud(seed + 1, TILE, 60, 1.6) * wobble
    y, x = (y + shift) % TILE, (x + np.roll(shift, 211, 1)) % TILE
    high, wide = TILE / rows, TILE / across
    row = np.floor(y / high).astype(int) % rows
    slide = np.where(np.arange(rows) % 2, 0.5, 0.0) + rng.uniform(-0.07, 0.07, rows)
    u = x / wide + slide[row]
    col = np.floor(u).astype(int) % across
    gap = np.minimum(np.minimum(u % 1, 1 - u % 1) * wide, np.minimum(y % high, high - y % high))
    ident = rng.uniform(0, 1, (rows, across)).astype(np.float32)[row, col]
    return smoothstep(joint * 0.35, joint, gap), ident, (y % high) / high, row


def fired():
    """Ladrillo cocido pegado con betún: juntas negras y una estera de caña cada ocho hiladas."""
    rows = 64
    brick, ident, inner, row = courses(71, rows, 24, 2.5, 0.7)
    grit = 0.5 * flat(grey(load("yellow_brick", TILE)), 12) + 0.5 * flat(grey(load("sandstone_cracks", TILE)), 50)
    # Casi todos del mismo horno; de vez en cuando uno pasado de fuego o uno pálido.
    c = mix(paint(rgb(204, 156, 110), (TILE, TILE)), rgb(188, 138, 96), ident)
    odd = (ident * 53.7) % 1
    c = mix(c, rgb(146, 102, 74) * np.ones_like(c), 0.75 * (odd > 0.965))
    c = mix(c, rgb(222, 194, 150) * np.ones_like(c), 0.60 * (odd < 0.05))
    rng = np.random.default_rng(70)
    c = c * (1 + 0.045 * rng.uniform(-1, 1, rows)[row])[..., None]  # cada hilada, de una hornada
    c = c * (0.60 + 0.40 * grit)[..., None]
    c *= (1 + 0.10 * (0.45 - inner))[..., None]  # canto de arriba al sol y de abajo en sombra
    tar = rgb(66, 51, 41) * (0.75 + 0.5 * flat(grey(load("rough_plaster_broken", TILE)), 30))[..., None]
    c = mix(tar, c, brick)
    # La estera: una línea más gruesa de caña y betún.
    y = np.mgrid[0:TILE, 0:TILE][0].astype(np.float32) + 0.9 * cloud(72, TILE, 60, 1.6)
    band = TILE / 8
    near = np.minimum(y % band, band - y % band)
    reed = mix(paint(rgb(58, 46, 36), c.shape[:2]), rgb(190, 164, 118), smoothstep(-0.1, 0.6, cloud(73, TILE, 9, 0.9)))
    c = mix(c, reed, smoothstep(4.6, 2.6, near))
    # Manchas grandes, sales blancas y chorretes de humedad.
    c *= (1 + 0.075 * cloud(74, TILE, 330, 2.0))[..., None]
    c = mix(c, rgb(228, 210, 176), 0.15 * smoothstep(0.1, 1.0, cloud(75, TILE, 150, 1.7)))
    yy, xx = np.mgrid[0:TILE, 0:TILE].astype(np.float32)
    for x0, y0 in ((262, 190), (775, 702)):
        dx = np.abs((xx - x0 + 512) % TILE - 512)
        dy = (yy - y0 + 512) % TILE - 512
        run = smoothstep(13, 2, dx + 3 * cloud(76, TILE, 40, 1.5)) * smoothstep(420, 60, dy) * (dy > 0)
        c = mix(c, rgb(98, 78, 60), 0.26 * run)
    save(c, "ladrillo")


def raw():
    """Adobe del núcleo: ladrillo de barro sin cocer, con barro entre medias y capas de caña."""
    brick, ident, inner, _ = courses(81, 56, 22, 2.6, 1.8)
    grit = 0.6 * flat(grey(load("gravelly_sand", TILE)), 60) + 0.4 * flat(grey(load("clay_plaster", TILE)), 90)
    c = mix(paint(rgb(188, 170, 140), (TILE, TILE)), rgb(164, 144, 114), np.clip(ident * 1.15 - 0.1, 0, 1))
    c = mix(rgb(144, 124, 98) * np.ones_like(c), c, 0.35 + 0.65 * brick)
    c *= (0.32 + 0.68 * grit)[..., None] * (1 + 0.08 * (0.5 - inner))[..., None]
    y = np.mgrid[0:TILE, 0:TILE][0].astype(np.float32) + 1.6 * cloud(82, TILE, 60, 1.6)
    band = TILE / 7
    near = np.minimum(y % band, band - y % band)
    c = mix(c, mix(paint(rgb(92, 74, 54), c.shape[:2]), rgb(206, 182, 134), smoothstep(-0.2, 0.5, cloud(83, TILE, 8, 0.9))), 0.85 * smoothstep(4.0, 1.8, near))
    worn = smoothstep(-0.1, 0.6, cloud(84, TILE, 170, 1.9))
    c = mix(c, rgb(196, 178, 148) * (0.55 + 0.45 * grit)[..., None], 0.5 * worn)
    c *= (1 + 0.10 * cloud(85, TILE, 360, 2.0))[..., None]
    save(c, "adobe")


def daub():
    """Revoque de barro con paja: muros de casas, azoteas y calles."""
    old = load("rough_plaster_broken", TILE)
    clay = 0.55 * flat(grey(load("clay_plaster", TILE)), 160) + 0.45 * flat(grey(load("clay_floor_001", TILE)), 120)
    c = mix(paint(rgb(202, 174, 134), (TILE, TILE)), rgb(178, 148, 108), 0.5 + 0.5 * cloud(91, TILE, 260, 1.9))
    c *= (0.25 + 0.75 * clay)[..., None] * (0.72 + 0.28 * flat(grey(old), 40))[..., None]
    # Pajas sueltas y grietas finas.
    straw = np.maximum(ndi.gaussian_filter1d(np.random.default_rng(92).normal(size=(TILE, TILE)), 5, axis=1, mode="wrap"),
                       ndi.gaussian_filter1d(np.random.default_rng(93).normal(size=(TILE, TILE)), 5, axis=0, mode="wrap"))
    c = mix(c, rgb(226, 204, 160), 0.6 * smoothstep(0.72, 0.95, straw / straw.std() / 3.2))
    crack = flat(grey(load("mud_cracked_dry_03", TILE)), 60)
    c *= (1 - 0.22 * smoothstep(0.86, 0.62, crack))[..., None]
    c *= (1 + 0.07 * cloud(94, TILE, 330, 2.0))[..., None]
    save(c.astype(np.float32), "revoque")


def mat():
    """Estera de caña trenzada en espiga, por paños."""
    y, x = np.mgrid[0:TILE, 0:TILE].astype(np.float32)
    strand = TILE / 96
    i, j = np.floor(x / strand).astype(int), np.floor(y / strand).astype(int)
    over = ((i + j) % 4) < 2
    rng = np.random.default_rng(101)
    warp, weft = rng.uniform(0, 1, 96)[i % 96], rng.uniform(0, 1, 96)[j % 96]
    tone = np.where(over, warp, weft)
    c = mix(paint(rgb(206, 182, 128), (TILE, TILE)), rgb(168, 138, 88), tone)
    along = np.where(over, x / strand % 1, y / strand % 1)
    c *= (0.70 + 0.34 * np.sin(np.pi * along))[..., None]
    c *= np.where(over, 1.05, 0.90)[..., None]
    # Orillas de cada paño, de dos por cuatro metros.
    seam = np.minimum(np.minimum(x % (TILE / 2), TILE / 2 - x % (TILE / 2)), np.minimum(y, TILE - y))
    c = mix(rgb(96, 76, 50) * np.ones_like(c), c, smoothstep(1.0, 6.0, seam))
    c *= (1 + 0.12 * cloud(102, TILE, 200, 1.9))[..., None]
    save(c.astype(np.float32), "estera")


def lime():
    """Cal sobre barro, con algún desconchón."""
    old = load("white_rough_plaster", TILE)
    g = grey(old)
    c = mix(paint(rgb(236, 228, 210), (TILE, TILE)), rgb(218, 206, 182), 0.5 + 0.5 * cloud(111, TILE, 260, 1.9))
    c *= (0.62 + 0.38 * flat(np.clip(g, 0.55, 1), 60))[..., None]
    bare = smoothstep(0.62, 0.40, ndi.gaussian_filter(g, 1.0)) * smoothstep(0.1, 0.7, cloud(112, TILE, 150, 1.8))
    c = mix(c, rgb(190, 160, 120), 0.75 * bare)
    c = mix(c, rgb(196, 176, 142), 0.22 * smoothstep(0.0, 0.9, cloud(113, TILE, 90, 1.8)))
    save(c.astype(np.float32), "cal")


def slabs():
    """Losas de caliza de la Vía de las Procesiones, de un metro y pico, sobre betún."""
    gap, ident, inner, near = T.blocks(121, 8, (118, 142), 4.0, 0.5)
    grit = 0.5 * flat(grey(load("rock_boulder_dry", TILE)), 70) + 0.5 * flat(grey(load("sandstone_cracks", TILE)), 60)
    c = mix(paint(rgb(222, 212, 190), (TILE, TILE)), rgb(196, 182, 156), ident)
    c *= (0.45 + 0.55 * grit)[..., None]
    c = mix(rgb(96, 82, 66) * np.ones_like(c), c, gap)
    c = mix(c, rgb(178, 158, 128), 0.25 * smoothstep(0.0, 0.9, cloud(122, TILE, 220, 1.9)))
    save(c.astype(np.float32), "losas")


def blue():
    """Ladrillo vidriado liso, para los muros y las almenas azules."""
    import vidriado as V

    a = V.bricks(1024, 40, V.BLUE, 0.3333, 0.0833)  # 2,67 metros de ancho por 2 de alto
    n = round(512 * V.WIDE / 4)
    small = np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((n, 256), Image.LANCZOS), np.float32) / 255
    more = V.bricks(1024, 41, V.BLUE, 0.3333, 0.0833)
    other = np.asarray(Image.fromarray((np.clip(more, 0, 1) * 255).astype(np.uint8)).resize((n, 256), Image.LANCZOS), np.float32) / 255
    row = np.hstack([small, other[:, : 512 - n]])  # la imagen cubre cuatro metros, doce ladrillos justos
    row2 = np.hstack([other[:, n - 256 :], small[:, : 256]])
    T.save(np.vstack([row, row2[:, :512]]), "azul")


def glazed():
    """La hoja de animales, rosetas y grecas de la Puerta de Ishtar."""
    import vidriado as V

    T.save(V.sheet(1024), "vidriado")


def tiles():
    fired()
    blue()
    glazed()
    raw()
    daub()
    mat()
    lime()
    slabs()
    T.rock(tone=rgb(178, 152, 116), beds=0.06)
    T.gravel()
    T.waves()


# --- El suelo de los relatos -----------------------------------------------------------------------------
def silt(g):
    """La llanura: barro seco del río, con sal en lo bajo, pasto ralo y restos de cauces viejos."""
    big, mid, small, grit = g.cloud(1, 520, 2.0), g.cloud(2, 130), g.cloud(3, 28, 1.5), g.cloud(4, 5, 0.8)
    out = np.maximum(-g.river, 0)
    c = mix(paint(rgb(196, 174, 138), g.shape), rgb(178, 154, 118), smoothstep(-0.6, 0.7, big + 0.4 * mid))
    c = mix(c, rgb(208, 190, 156), 0.55 * smoothstep(0.0, 0.9, mid - 0.5 * big + 0.3 * small))
    c = mix(c, rgb(158, 134, 100), 0.45 * smoothstep(0.25, 1.0, -mid + 0.35 * small))
    # Franjas que dejó el río al ir cambiando de sitio.
    stripe = np.sin(out / 17 + 2.6 * g.cloud(5, 340, 2.0)) * smoothstep(40, 120, out) * smoothstep(620, 330, out)
    c *= (1 + 0.035 * stripe)[..., None]
    low = smoothstep(0.10, 0.75, g.hollow * 2.4 + 0.25 * mid)
    c = mix(c, rgb(222, 212, 188), 0.38 * low * smoothstep(-0.2, 0.7, small))
    return c, out, (big, mid, small, grit)


def verdure(g, out, clouds, clear):
    """Dónde hay verde: la ribera y los cauces viejos, lo más espeso; la vega, pasto. `clear` es lo que la obra dejó pelado."""
    big, mid, small, grit = clouds
    bank = smoothstep(3, 12, out) * smoothstep(150, 20, out + 60 * mid)
    old = smoothstep(0.10, 0.55, g.hollow * 2.2 + 0.16 * mid) * (out > 30)  # donde queda humedad
    lush = np.clip(0.95 * bank * smoothstep(-0.7, 0.2, mid + 0.4 * small) + 0.85 * old * smoothstep(-0.9, 0.1, small + 0.5 * mid), 0, 1) * clear
    vega = 0.30 + 0.70 * smoothstep(900, 120, out + 240 * big)
    grass = np.clip(vega * smoothstep(-0.85, 0.35, mid + 0.55 * small + 0.3 * big), 0, 1) * clear
    return lush, grass


def wear(g, lines, wide, seed):
    """Lo que gastan los pies al pasar siempre por el mismo sitio: más ancho y más claro en unos tramos que en otros."""
    worn = np.zeros(g.shape, np.float32)
    rough = 0.13 * wide * g.cloud(seed, 14, 1.5) + 0.26 * wide * g.cloud(seed + 40, 60, 1.6)
    for line in lines:
        worn = np.maximum(worn, smoothstep(wide * 1.08, wide * 0.25, polyline(g.E, g.Y, line)[0] + rough))
    return worn * (0.80 + 0.20 * smoothstep(-0.8, 0.5, g.cloud(seed + 80, 24, 1.3)))


def box(g, at, wide, deep, turn=P.TURN):
    """Metros hasta el borde de un rectángulo girado: negativos dentro."""
    a = np.radians(turn)
    u = (g.E - at[0]) * np.cos(a) + (g.Y - at[1]) * np.sin(a)
    v = -(g.E - at[0]) * np.sin(a) + (g.Y - at[1]) * np.cos(a)
    return np.maximum(np.abs(u) - wide / 2, np.abs(v) - deep / 2), u, v


def wet(g, c, clouds):
    """Barro mojado en la orilla y fondo oscuro bajo el agua."""
    _, mid, small, grit = clouds
    c = mix(c, rgb(150, 126, 92), 0.75 * smoothstep(1.3, 0.35, g.z - P.WATER + 0.25 * small) * (g.river > -40))
    c = mix(c, rgb(104, 84, 60), 0.85 * smoothstep(0.42, 0.05, g.z - P.WATER + 0.08 * small))
    return mix(c, rgb(112, 98, 68), smoothstep(P.WATER, P.WATER - 1.2, g.z))


def green(g, c, lush, grass, clouds):
    big, mid, small, grit = clouds
    meadow = mix(paint(rgb(158, 150, 92), g.shape), rgb(118, 124, 66), smoothstep(-0.7, 0.8, 0.6 * mid + 0.5 * small + 0.3 * big))
    meadow = mix(meadow, rgb(182, 164, 108), 0.55 * smoothstep(0.2, 1.1, small - 0.5 * mid + 0.4 * grit))  # espigas secas
    c = mix(c, meadow, 0.80 * grass)
    deep = mix(paint(rgb(106, 118, 58), g.shape), rgb(66, 84, 40), smoothstep(-0.4, 0.7, small + 0.4 * grit))
    return mix(c, deep, 0.88 * lush)


def tale(version):
    """El suelo de un relato: la llanura, lo que pisó la obra y la huella de cada trabajo."""
    import sitio  # los recorridos y las eras, que también lee Blender

    g, here = T.Plane(version), sitio.layout(version)
    c, out, clouds = silt(g)
    big, mid, small, grit = clouds
    x, y, reach = here["work"]
    work = np.hypot((g.E - x) / 1.28, g.Y - y)
    dusty = smoothstep(reach, reach * 0.66, work + 46 * mid + 14 * small)
    if here["town"]:
        town = sitio.town_mask(g.E, g.Y)
        dusty = np.maximum(dusty, smoothstep(-26, 6, town + 9 * mid))
    if here["camp"]:
        camp = np.hypot(g.E - here["camp"][0], g.Y - here["camp"][1])
        dusty = np.maximum(dusty, 0.8 * smoothstep(92, 48, camp + 22 * mid))
    dusty = dusty * smoothstep(7, 26, out + 6 * mid)
    clear = 1 - np.clip(dusty * 1.1, 0, 1)
    lush, grass = verdure(g, out, clouds, clear)
    c = green(g, c, lush, grass, clouds)
    # El suelo pisado de la obra, más claro y con polvo de ladrillo cerca de la torre y de los hornos.
    fine = g.cloud(6, 9, 1.0)
    churn = mix(paint(rgb(198, 170, 128), g.shape), rgb(158, 130, 94), smoothstep(-0.45, 0.75, 0.8 * small + 0.5 * mid + 0.35 * fine))
    churn = mix(churn, rgb(214, 192, 154), 0.55 * smoothstep(0.2, 0.9, fine - 0.4 * small))
    c = mix(c, churn, 0.88 * dusty)
    near, _, _ = box(g, (0, 0), here["base"], here["base"])
    spread = smoothstep(-0.7, 0.5, small + 0.5 * fine)
    dust = smoothstep(40, 1, near + 15 * mid) * (0.45 + 0.55 * spread)
    dust = np.maximum(dust, 0.62 * wear(g, [here["ways"][k] for k in ("hornos", "vuelta") if k in here["ways"]], 15, 24) * spread)
    c = mix(c, rgb(184, 122, 84), 0.66 * dust)
    # Por donde se anda siempre queda un surco claro y apretado, con la tierra suelta a los lados.
    c = mix(c, rgb(154, 126, 92), 0.42 * wear(g, here["roads"], 14, 26) * dusty)
    c = mix(c, rgb(216, 194, 156), 0.62 * wear(g, here["short"], 3.4, 23))
    c = mix(c, rgb(218, 197, 160), 0.78 * wear(g, here["trails"], 5.0, 21))
    c = mix(c, mix(paint(rgb(230, 212, 178), g.shape), rgb(214, 172, 130), 0.55 * dust), 0.82 * wear(g, here["roads"], 7.5, 22))
    # Eras: barro alisado, con la huella de las filas anteriores.
    for at, wide, deep in here["drying"]:
        d, u, v = box(g, at, wide + 6, deep + 6)
        bed = mix(paint(rgb(186, 156, 114), g.shape), rgb(166, 136, 98), 0.5 + 0.5 * np.sign(np.sin(v / 1.7 * np.pi)))
        c = mix(c, bed * (1 + 0.08 * small)[..., None], 0.78 * smoothstep(1.5, -1.0, d + 0.8 * small))
    # Zanjas de barro: húmedas y oscuras por dentro.
    c = mix(c, rgb(150, 118, 82), 0.88 * smoothstep(1.2, -0.6, g.dug))
    c = mix(c, rgb(118, 90, 62), 0.8 * smoothstep(-0.9, -1.7, g.z) * (g.dug < 0))
    # Hollín alrededor de los hornos y betún derramado.
    for x, y in here["kilns"]:
        r = np.hypot(g.E - x, g.Y - y) + 5 * small
        c = mix(c, rgb(118, 92, 72), 0.62 * smoothstep(15, 4, r))
        c = mix(c, rgb(188, 116, 80), 0.35 * smoothstep(19, 10, r) * smoothstep(0.0, 0.8, small + 0.3 * grit))
    for x, y in here["bitumen"]:
        c = mix(c, rgb(46, 38, 34), 0.85 * smoothstep(6.4, 2.8, np.hypot(g.E - x, g.Y - y) + 1.8 * small + 1.4 * fine))
    for x, y in here["pots"]:
        c = mix(c, rgb(58, 47, 40), 0.75 * smoothstep(4.6, 1.4, np.hypot(g.E - x, g.Y - y) + 1.8 * fine))
    drops = smoothstep(0.50, 0.85, g.cloud(32, 7, 0.9) + 0.45 * g.cloud(33, 46, 1.5)) * wear(g, [here["ways"]["betun"]], 10, 25)
    c = mix(c, rgb(74, 60, 50), 0.60 * drops)
    # Barro y agua alrededor de los pisaderos, paja caída y el quemado de los hornos que ya se deshicieron.
    for x, y, r in here["mud"]:
        q = np.hypot(g.E - x, g.Y - y) + 3.2 * small + 1.2 * fine
        c = mix(c, rgb(136, 106, 74), 0.80 * smoothstep(r * 2.9, r * 1.3, q))
        c = mix(c, rgb(104, 80, 56), 0.65 * smoothstep(r * 1.9, r * 1.1, q + 1.5 * fine))
    for x, y in here["straw"]:
        c = mix(c, rgb(214, 188, 124), 0.62 * smoothstep(9.5, 2.5, np.hypot(g.E - x, g.Y - y) + 2.6 * fine + 1.6 * small))
    for k, at in enumerate(here["spent"]):
        d, u, v = box(g, at, 10.5, 5.6)
        d = d + 1.1 * fine
        c = mix(c, rgb(190, 178, 160), 0.60 * smoothstep(7, 1, d + 2 * small))
        c = mix(c, rgb(166, 128, 98), 0.55 * smoothstep(1.8, 0.2, d))
        c = mix(c, rgb(98, 84, 73), 0.78 * smoothstep(0.2, -1.4, d + 0.6 * np.abs(np.sin(u * 1.9))))
    x, y = P.LANDING
    c = mix(c, rgb(116, 92, 68), 0.6 * smoothstep(24, 6, np.hypot(g.E - x, (g.Y - y) * 0.7) + 7 * small))
    if here["town"]:  # la ciudad que empiezan: solares alisados y calles
        c = mix(c, rgb(212, 186, 146), 0.5 * smoothstep(-2, 8, town))
    if here["camp"]:
        c = mix(c, rgb(174, 146, 106), 0.55 * smoothstep(74, 26, camp + 26 * mid))
    c = wet(g, c, clouds)
    c *= (1 + 0.06 * grit + 0.05 * small)[..., None]
    g.save(c)
    g.mask(lush, "lush")
    g.mask(grass * smoothstep(2, 8, out), "grass")


def genesis():
    tale("genesis")


def jubileos():
    tale("jubileos")


# --- El suelo de Babilonia ---------------------------------------------------------------------------------
def patches(g, shapes, pad=0.0):
    """Pinta contornos en la imagen del suelo: 1 dentro. Con borde suave de un píxel."""
    k = 2
    im = Image.new("L", (g.size * k, g.size * k))
    d = ImageDraw.Draw(im)
    x0, y0, px = P.CENTER[0] - P.HALF, P.CENTER[1] + P.HALF, g.px / k
    for ring in shapes:
        q = [((x - x0) / px, (y0 - y) / px) for x, y in ring]
        d.polygon(q, fill=255)
        if pad:
            d.line([*q, q[0]], fill=255, width=max(1, round(2 * pad / px)))
    return np.asarray(im.resize((g.size, g.size), Image.BOX), np.float32) / 255


def corners(cx, cy, w, h, turn):
    c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
    return [(cx + u * c - v * s, cy + u * s + v * c) for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]


def acres(g, c, clouds, where):
    """Campos de cebada a finales de marzo, en tiras largas, con acequias entre medias."""
    _, mid, small, grit = clouds
    rng = np.random.default_rng(63)
    for turn, side in ((17.0, g.E < 0), (29.0, g.E >= 0)):
        a = np.radians(turn)
        u = g.E * np.cos(a) + g.Y * np.sin(a) + 5 * mid
        v = -g.E * np.sin(a) + g.Y * np.cos(a) + 4 * mid
        row = np.floor(v / 118.0).astype(int)
        col = np.floor((u + 37.0 * row) / 31.0).astype(int)
        pick = rng.uniform(0, 1, (64, 128))[row % 64, col % 128]
        tone = np.where((pick < 0.42)[..., None], rgb(132, 142, 72), np.where((pick < 0.70)[..., None], rgb(172, 162, 90), np.where((pick < 0.86)[..., None], rgb(150, 122, 86), rgb(188, 168, 128))))
        tone = tone * (1 + 0.05 * np.sin(v / 0.9) * (pick < 0.86) + 0.07 * small + 0.10 * (pick - 0.5))[..., None]
        gap = np.minimum(np.minimum((u + 37.0 * row) % 31.0, 31.0 - (u + 37.0 * row) % 31.0), 0.6 * np.minimum(v % 118.0, 118.0 - v % 118.0))
        tone = mix(rgb(178, 156, 116) * np.ones_like(tone), tone, smoothstep(0.7, 2.6, gap + 0.5 * small))
        c = mix(c, tone.astype(np.float32), 0.88 * where * side)
    return c


def real():
    """El suelo de Babilonia: campos fuera; dentro, tierra pisada, huertos, calles, el patio de la torre y las explanadas."""
    import calles as C

    g = T.Plane("real")
    c, out, clouds = silt(g)
    big, mid, small, grit = clouds
    fine = g.cloud(6, 9, 1.0)
    inside = smoothstep(-4, 5, g.inner)
    lush, grass = verdure(g, out, clouds, (1 - inside) * smoothstep(4, 40, out))
    c = green(g, c, lush, grass, clouds)
    c = acres(g, c, clouds, (1 - inside) * smoothstep(26, 60, -g.inner) * smoothstep(14, 34, out + 8 * mid))
    # Las calles: tierra apisonada de siglos, con basura y ceniza; más clara por el medio de las grandes.
    town = mix(paint(rgb(186, 160, 122), g.shape), rgb(158, 132, 98), smoothstep(-0.5, 0.8, 0.7 * small + 0.5 * mid + 0.4 * fine))
    town = mix(town, rgb(206, 184, 146), 0.50 * smoothstep(0.1, 0.9, fine - 0.3 * small))
    c = mix(c, town, 0.96 * inside)
    yards = patches(g, [corners(*q[:5]) for q in C.lots() if q[5] == "casa"])
    c = mix(c, rgb(150, 124, 92), 0.45 * ndi.gaussian_filter(yards, 1.2) * inside)  # sombra y suciedad al pie de los muros
    for name, (points, wide) in C.STREETS.items():
        where = 1.45 if name in C.OUTSIDE else inside
        c = mix(c, mix(paint(rgb(212, 190, 152), g.shape), rgb(186, 160, 122), smoothstep(-0.2, 0.9, small)), 0.62 * wear(g, [points], wide * 0.62, 61) * where)
    for line in (C.VIA, C.CROSS):
        c = mix(c, rgb(206, 186, 150), 0.7 * smoothstep(12, 7, polyline(g.E, g.Y, line)[0] + 1.2 * fine))
    # Huertos: tierra regada, matas en hilera y palmeras.
    plots = [q for q in C.lots() if q[5] == "huerto"]
    beds = patches(g, [corners(x, y, w - 1.2, h - 1.2, a) for x, y, w, h, a, _ in plots])
    a = np.radians(15)
    furrow = np.sin((g.E * np.cos(a) + g.Y * np.sin(a)) * 2 * np.pi / 3.4)
    leaf = mix(paint(rgb(110, 122, 60), g.shape), rgb(82, 100, 46), smoothstep(-0.5, 0.7, small + 0.4 * fine))
    leaf = mix(leaf, rgb(142, 116, 82), 0.62 * smoothstep(0.1, 0.8, furrow + 0.5 * fine))
    c = mix(c, leaf, 0.92 * beds)
    # El patio de la torre: ladrillo y tierra batida, más gastado donde se anda.
    court = patches(g, [[(-124, 216), (266, 294), (381, -98), (-73, -186), (-130, 102)]])
    floor = mix(paint(rgb(214, 192, 154), g.shape), rgb(192, 164, 124), smoothstep(-0.6, 0.7, 0.8 * mid + 0.4 * small))
    a = np.radians(P.TURN)
    u, v = g.E * np.cos(a) + g.Y * np.sin(a), -g.E * np.sin(a) + g.Y * np.cos(a)
    slab = np.floor(u / 13.0) * 31 + np.floor(v / 13.0) * 17
    floor = floor * (1 + 0.075 * np.sin(slab * 2.17) + 0.03 * fine)[..., None]
    joint = np.minimum(np.abs((u / 13.0 + 0.5) % 1 - 0.5), np.abs((v / 13.0 + 0.5) % 1 - 0.5)) * 13.0
    floor = mix(floor, rgb(158, 130, 96), 0.42 * smoothstep(1.3, 0.2, joint) * smoothstep(-0.7, 0.3, small + 0.4 * mid))
    c = mix(c, floor, 0.94 * court)
    foot = P.BASE / 2 + P.STAIR["start"]
    ways = [[(330, 89), (210, 20), P.tower(8, -foot - 6)], [P.tower(0, -foot - 3), (62, -130), (68, -170)], [(140, -148), P.tower(14, -foot - 10)], [(330, 89), (150, 120), (-20, 130), (-96, 60), (-84, -90), P.tower(-20, -foot)]]
    c = mix(c, rgb(230, 212, 178), 0.72 * wear(g, ways, 11, 64) * court)
    near, _, _ = box(g, (0, 0), P.BASE, P.BASE)
    c = mix(c, rgb(196, 152, 112), 0.40 * smoothstep(17, 1, near + 6 * small) * court)
    # Explanadas de adobe y ladrillo.
    for ring, tone in ((C.TERRACE, rgb(200, 172, 132)), (C.OUTWORK, rgb(182, 146, 108)), ([(-168, 562), (-172, 748), (112, 834), (150, 800), (182, 584)], rgb(196, 168, 128))):
        c = mix(c, tone * (1 + 0.08 * small + 0.05 * fine + 0.05 * mid)[..., None], 0.90 * patches(g, [ring]))
    solid = patches(g, [b["ring"] for b in C.PLAN["buildings"] if b["zone"] != "recinto"])
    c = mix(c, rgb(190, 162, 122) * (1 + 0.06 * fine)[..., None], 0.85 * solid)
    c = wet(g, c, clouds)
    c *= (1 + 0.06 * grit + 0.05 * small)[..., None]
    g.save(c)
    g.mask(lush, "lush")
    g.mask(grass * smoothstep(2, 8, out), "grass")
    g.mask(beds, "huertos")


def edge():
    """Corte del borde: suelo pardo, limos del río en capas finas y lentes de arena."""
    r = T.Rim("genesis")
    depth, big, fine, z = r.depth, r.big, r.fine, r.z
    beds = depth + 1.5 * big + 0.35 * fine
    c = mix(paint(rgb(158, 130, 94), r.shape), rgb(134, 108, 76), smoothstep(-0.4, 0.6, fine + np.sin(beds * 2.6)))
    sand = mix(paint(rgb(190, 164, 118), r.shape), rgb(170, 142, 100), smoothstep(-0.4, 0.6, fine + 0.5 * np.sin(beds * 1.7)))
    lens = smoothstep(0.15, 0.55, np.sin(beds / 5.2 + 2.2 * np.sin(beds / 13.0)) + 0.7 * big - 0.15)
    c = mix(c, sand, lens)
    c = mix(c, rgb(112, 92, 70), 0.55 * smoothstep(0.72, 0.95, np.sin(beds / 3.1 + 1.4)))
    c *= (1 - 0.26 * smoothstep(8, 60, depth))[..., None]
    c = mix(c, rgb(122, 96, 64), 0.9 * smoothstep(1.7, 0.7, depth + 0.3 * fine))
    save(c.astype(np.float32), "edge")


if __name__ == "__main__":
    jobs = {"tiles": tiles, "genesis": genesis, "jubileos": jubileos, "real": real, "edge": edge, "ladrillo": fired, "adobe": raw, "revoque": daub, "estera": mat, "cal": lime, "losas": slabs, "azul": blue, "vidriado": glazed}
    for job in sys.argv[1:] or ("tiles", "genesis", "jubileos", "real", "edge"):
        jobs[job]()
