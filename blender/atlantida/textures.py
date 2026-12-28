"""Compone las imágenes de color de las maquetas de la Atlántida con materiales libres de Poly Haven.

- `ground-*.png`: el color del suelo entero de cada versión, visto desde arriba.
- `muelle`, `sillar`, `chapa`, `metal`, `teja`, `losa`, `madera` y `cal`: lo que cubre las obras de la ciudad.
- `rock`, `gravel`, `edge-*` y `waves`: lo que la página pide siempre.

    .venv/bin/python -I blender/atlantida/textures.py [piedras] [platon] [evidencia] [posible]
"""

import sys
from math import cos, radians, sin
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import plan as P  # noqa: E402
import solares  # noqa: E402
import trazado  # noqa: E402
from comun import textures as T  # noqa: E402
from comun.textures import TILE, blocks, cloud, flat, grey, load, mix, paint, rgb, save, smoothstep  # noqa: E402

LINE = np.mgrid[0:TILE, 0:TILE].astype(np.float32)
WHITE_STONE, BLACK_STONE, RED_STONE = rgb(226, 214, 192), rgb(66, 62, 64), rgb(158, 74, 54)


def grain(name, radius, power=1.0):
    """Claridad de un material, sin manchas grandes y con media 1."""
    g = flat(grey(load(name, TILE)), radius)
    return np.clip(1 + (g - 1) * power, 0.2, 1.9)


# --- Lo que cubre las obras ---------------------------------------------------------------------
def ashlar(name, seed, courses, wide, joint, spread, dark=0.72):
    """Sillares claros, casi blancos: el color de cada obra se lo pone su pintura."""
    gap, ident, inner, near = blocks(seed, courses, wide, joint, 1.2)
    grit = 0.6 * grain("quarry_wall", 50, 0.8) + 0.4 * grain("marble_01", 60, 1.2)
    c = mix(paint(rgb(238, 230, 214), (TILE, TILE)), rgb(214, 200, 176), np.clip(0.5 + spread * (ident - 0.5) * 2, 0, 1))
    c *= (1 + 0.42 * spread * (((ident * 7.31) % 1) - 0.5))[..., None] * (0.45 + 0.55 * grit)[..., None]
    lip = smoothstep(14, 0, near)
    c *= (1 + 0.16 * lip * (0.5 - inner) * 2)[..., None]
    c = mix(c, rgb(176, 158, 130), 0.24 * smoothstep(0.2, 1.0, 0.5 + 0.5 * cloud(seed + 5, TILE, 300, 1.8)))
    c = mix(rgb(150, 134, 112) * dark * (0.8 + 0.2 * grit)[..., None], c, gap)
    save(c, name)


def quay():
    """Muelle: 16 metros de alto, de la coronación (arriba) al agua. Blanco, con una hilada negra y otra roja, y los
    bajos sucios. La altura cero de la imagen es la coronación."""
    gap, ident, inner, near = blocks(77, 14, (120, 250), 3.2, 1.4)
    grit = 0.5 * grain("quarry_wall", 50) + 0.5 * grain("seaside_rock", 50, 0.7)
    y = LINE[0] / TILE * 16  # metros hacia abajo desde la coronación
    c = mix(paint(rgb(228, 217, 196), (TILE, TILE)), rgb(202, 186, 160), ident)
    courses = np.floor(LINE[0] / (TILE / 14))
    c = mix(c, BLACK_STONE * (0.85 + 0.3 * ident)[..., None], 0.92 * (courses == 1))
    c = mix(c, RED_STONE * (0.85 + 0.3 * ident)[..., None], 0.88 * (courses == 3))
    c *= (0.42 + 0.58 * grit)[..., None]
    c *= (1 + 0.2 * smoothstep(12, 0, near) * (0.5 - inner) * 2)[..., None]
    c = mix(rgb(96, 84, 70) * (0.7 + 0.3 * grit)[..., None], c, gap)
    # Chorretones que bajan de la coronación y verdín cerca del agua.
    streak = ndi.gaussian_filter1d(cloud(78, TILE, 26, 1.0), 130, axis=0, mode="wrap")
    streak = streak / streak.std()
    c = mix(c, rgb(112, 100, 80), 0.42 * smoothstep(0.3, 2.0, streak) * smoothstep(0.4, 3.0, y))
    c = mix(c, rgb(92, 96, 70), 0.62 * smoothstep(7.5, 12.0, y + 1.6 * cloud(79, TILE, 200, 1.6)))
    c = mix(c, rgb(46, 52, 40), 0.7 * smoothstep(10.4, 13.6, y + 1.0 * cloud(80, TILE, 90, 1.4)))
    save(c, "muelle")


def plates():
    """Chapas de metal de un muro entero, de arriba abajo: cornisa, cenefa de olas, paños altos con escudos y zócalo.

    Va en gris claro: el color del metal lo pone la pintura. El reflejo del cielo y del horizonte va pintado, para
    que se lea como metal también de lejos. Las juntas van a plomo: puestas a rompejunta parecería ladrillo.
    """
    y, x = LINE[0] / TILE, LINE[1] / TILE
    rng = np.random.default_rng(5)
    count = 4  # paños en el ancho de la imagen
    j = np.floor(x * count).astype(int) % count
    fx = x * count - np.floor(x * count)
    side = np.minimum(fx, 1 - fx) / count  # distancia a la junta, en partes de la imagen
    # Cuatro franjas de arriba abajo, en partes del alto.
    cuts = [0.0, 0.050, 0.150, 0.560, 0.610, 0.905, 1.0]
    # El reflejo: cielo claro arriba, la línea oscura de la orilla de enfrente y el brillo del agua debajo.
    shine = 0.62 + 0.30 * smoothstep(0.46, 0.14, y) - 0.30 * np.exp(-((y - 0.585) / 0.050) ** 2) + 0.20 * np.exp(-((y - 0.72) / 0.055) ** 2) - 0.12 * smoothstep(0.78, 0.90, y)
    # Aguas del pulido: bandas a plomo, anchas y suaves, distintas en cada paño.
    wave = np.zeros_like(x)
    for k in range(count):
        a, w, h = rng.uniform(0.25, 0.75), rng.uniform(0.10, 0.20), rng.uniform(0.10, 0.24)
        wave += (j == k) * (h * np.exp(-((fx - a - 0.10 * np.sin(5 * y + k)) / w) ** 2) + rng.uniform(-0.06, 0.06))
    brushed = ndi.gaussian_filter1d(cloud(91, TILE, 16, 0.8), 46, axis=0, mode="wrap")
    c = shine + wave + 0.030 * brushed / brushed.std() + 0.035 * cloud(92, TILE, 220, 1.8)
    # Chapas de cada paño: juntas finas a lo ancho y a plomo, con roblones.
    seams = [0.150, 0.355, 0.560, 0.610, 0.7575, 0.905]
    flat_ = np.min([np.abs(y - q) for q in seams], axis=0)
    near = np.minimum(side, flat_) * TILE
    c *= 1 - 0.50 * smoothstep(3.0, 0.8, near)
    c *= 1 + 0.18 * smoothstep(7.5, 3.0, near) * smoothstep(1.4, 3.0, near)
    step = TILE / 32
    for along, away in ((LINE[0], side * TILE), (LINE[1], flat_ * TILE)):
        d = np.hypot(along % step - step / 2, away - 9)
        inside = (y > 0.15) & (y < 0.905)
        c *= 1 + inside * (0.26 * smoothstep(3.6, 1.6, d) - 0.24 * smoothstep(5.4, 3.8, d) * smoothstep(2.8, 3.8, d))
    # Escudo repujado en uno de cada dos paños: borde, campo hundido y umbo.
    mid = 0.355
    for k in range(0, count, 2):
        dx, dy = (x - (k + 0.5) / count) * TILE, (y - mid) * TILE
        d, r = np.hypot(dx, dy), 0.093 * TILE
        slope = -(dy * 0.8 + dx * 0.35) / np.maximum(d, 1)  # luz de arriba a la izquierda
        ring = np.exp(-((d - r) / 7) ** 2)
        c = np.where(d < r + 14, np.where(d < r, 0.52 + 0.20 * smoothstep(0.42, 0.24, y) - 0.12 * slope, c), c)
        c += 0.30 * ring * (0.35 + slope)
        c -= 0.32 * np.exp(-((d - r - 13) / 4.5) ** 2)
        c += (0.36 * slope + 0.12) * smoothstep(r * 0.46, r * 0.36, d) * smoothstep(r * 0.02, r * 0.2, d)
        rays = np.cos(12 * np.arctan2(dy, dx))
        c += 0.085 * rays * smoothstep(r * 0.52, r * 0.58, d) * smoothstep(r * 0.92, r * 0.86, d)
        c += 0.30 * smoothstep(r * 0.12, r * 0.04, d)
        near = np.where(d < r + 14, 99.0, near)  # las juntas no cruzan el escudo
    # Cenefa de olas bajo la cornisa.
    q = (x * 12) % 1.0
    v = (y - 0.052) / 0.095
    curl = np.hypot((q - 0.56) * 1.25, v - 0.46)
    spin = np.arctan2(v - 0.46, (q - 0.56) * 1.25)
    swirl = np.abs(((curl * 5.2 - spin / (2 * np.pi)) % 1.0) - 0.5)
    crest = np.where(curl < 0.46, smoothstep(0.20, 0.30, swirl), (v > 0.62 + 0.22 * np.sin(2 * np.pi * q)) * 1.0)
    band = (y > 0.052) & (y < 0.147)
    c = np.where(band, 0.46 + 0.62 * ndi.gaussian_filter(crest.astype(np.float32), 1.4, mode="wrap"), c)
    c *= 1 - 0.55 * np.exp(-(((y - 0.150) * TILE) / 3.0) ** 2)
    # Listón entre las dos hileras de paños.
    rail = (y > 0.560) & (y < 0.610)
    c = np.where(rail, 0.92 - 7.5 * (y - 0.560), c)
    c = np.repeat(c[..., None], 3, 2).astype(np.float32)
    # Manchas de haber estado al aire: más mates y algo pardas.
    c = mix(c, c * rgb(198, 178, 150), 0.38 * smoothstep(0.2, 1.2, cloud(93, TILE, 170, 1.6) + 0.9 * (y - 0.45)))
    top = smoothstep(0.053, 0.047, y)
    c = mix(c, (0.84 + 0.30 * smoothstep(0.040, 0.012, y) - 0.4 * smoothstep(0.004, 0.0, y))[..., None] * np.ones(3), top)
    # Zócalo de sillares oscuros, sin pintar de metal: queda pardo con cualquier color.
    base = cuts[5]
    foot = smoothstep(base - 0.003, base + 0.003, y)
    stone = 0.30 * (0.5 + 0.5 * grain("quarry_wall", 50)) * (1 - 0.5 * smoothstep(3, 0, np.abs((x * 10 + 0.5 * (y > base + 0.05)) % 1 - 0.5) * 100 - 47))
    stone *= 1 - 0.5 * smoothstep(0.004, 0.001, np.abs(y - base - 0.05))
    c = mix(c, stone[..., None] * rgb(250, 246, 240), foot)
    save(np.clip(c, 0, 1), "chapa")
    copper(c, near, np.maximum(foot, top))


def copper(c, near, bare):
    """La misma chapa, de oricalco: cobre rojizo, con cardenillo en las juntas y en los regueros del agua."""
    y = LINE[0] / TILE
    g = c.mean(-1)
    warm = mix(paint(rgb(230, 140, 100), g.shape), rgb(200, 108, 76), smoothstep(-0.6, 0.9, cloud(98, TILE, 240, 1.7)))
    m = warm * (0.22 + 0.86 * g)[..., None]
    m = mix(m, m * rgb(176, 128, 118), 0.55 * smoothstep(0.75, 0.45, g))  # lo hundido, más oscuro y pardo
    drips = ndi.gaussian_filter1d(cloud(99, TILE, 26, 1.0), 90, axis=0, mode="wrap")
    drips /= drips.std()
    grit = cloud(100, TILE, 18, 0.8)
    age = 0.62 * smoothstep(13, 1.5, near + 5 * grit) + 0.34 * smoothstep(0.6, 1.9, drips + 0.35 * grit) * smoothstep(0.05, 0.4, y)
    age += 0.22 * smoothstep(0.75, 1.6, cloud(101, TILE, 90, 1.3) + 0.4 * (y - 0.3))
    green = mix(paint(rgb(112, 146, 126), g.shape), rgb(92, 122, 112), smoothstep(-0.5, 0.8, grit)) * (0.45 + 0.55 * np.clip(g, 0.2, 1.1))[..., None]
    m = mix(m, green, np.clip(age, 0, 0.72) * (1 - bare))
    save(np.clip(mix(m, c * rgb(236, 206, 190), bare), 0, 1), "cobre")


def sheet():
    """Metal batido en chapas grandes, para columnas, tejados y estatuas. Sin color. Las juntas van a plomo y casi no
    se ven: puestas a rompejunta parecería ladrillo pintado."""
    across, down = 2, 3
    y, x = LINE[0] / TILE * down, LINE[1] / TILE * across
    k, j = np.floor(y).astype(int), np.floor(x).astype(int)
    ident = np.random.default_rng(6).uniform(0, 1, (down, across))[k, j]
    fx, fy = x - j, y - k
    near = np.minimum(np.minimum(fx, 1 - fx) * TILE / across, np.minimum(fy, 1 - fy) * TILE / down)
    brushed = ndi.gaussian_filter1d(cloud(97, TILE, 14, 0.9), 30, axis=0, mode="wrap")
    c = 0.88 + 0.045 * (ident - 0.5) + (0.5 - fy) * 0.05 + 0.040 * cloud(95, TILE, 60, 1.4) + 0.020 * brushed / brushed.std()
    c *= 1 - 0.15 * smoothstep(2.6, 0.6, near)
    c *= 1 + 0.05 * smoothstep(7, 2.6, near) * smoothstep(1.4, 2.6, near)
    c = np.repeat(c[..., None], 3, 2).astype(np.float32)
    save(np.clip(mix(c, c * rgb(214, 198, 172), 0.28 * smoothstep(0.3, 1.3, cloud(96, TILE, 200, 1.6))), 0, 1), "metal")


def tiles():
    """Tejas claras: el rojo, el oro o el marfil lo pone la pintura."""
    a = load("clay_roof_tiles_02", TILE)
    g = flat(grey(a), 130)
    old = flat(grey(load("roof_09", TILE)), 200)
    c = np.clip(0.24 + 0.62 * np.clip(g, 0.1, 1.6), 0, 1.0)[..., None] * (0.88 + 0.12 * a / np.maximum(grey(a), 0.08)[..., None])
    c *= (0.8 + 0.2 * old)[..., None]
    save(np.clip(c * rgb(252, 244, 236), 0, 1), "teja")


def slabs():
    """Losas grandes de piso, claras y gastadas."""
    gap, ident, inner, near = blocks(44, 9, (90, 190), 3.0, 1.0)
    grit = 0.5 * grain("marble_01", 60, 1.2) + 0.5 * grain("stadium_limestone_gravel_floor", 40, 0.7)
    c = mix(paint(rgb(232, 222, 204), (TILE, TILE)), rgb(206, 190, 164), ident)
    c = mix(c, rgb(196, 166, 142), 0.4 * (ident > 0.9))
    c *= (0.4 + 0.6 * grit)[..., None]
    c = mix(rgb(142, 126, 104) * 0.9, c, gap)
    save(mix(c, c * 0.88, 0.5 * smoothstep(0.1, 1.2, cloud(45, TILE, 260, 2.2))), "losa")


def planks():
    a = load("old_planks_02", TILE)
    b = load("wood_planks", TILE)
    c = 0.55 * np.rot90(a) + 0.45 * b
    g = flat(grey(c), 160)
    save(np.clip(rgb(196, 164, 124) * (0.35 + 0.65 * np.clip(g, 0.2, 1.6))[..., None], 0, 1), "madera")


def lime():
    """Cal sobre piedra: casi lisa, con desconchones y la piedra asomando abajo."""
    wall = grain("plastered_stone_wall", 90, 0.7)
    worn = smoothstep(0.45, 1.15, cloud(47, TILE, 150, 1.8))
    c = paint(rgb(240, 233, 219), (TILE, TILE)) * (0.62 + 0.38 * wall)[..., None]
    c = mix(c, rgb(190, 170, 140) * (0.3 + 0.7 * grain("quarry_wall", 40))[..., None], 0.8 * worn)
    streak = ndi.gaussian_filter1d(cloud(48, TILE, 14, 1.0), 90, axis=0, mode="wrap")
    c *= (1 - 0.03 * np.clip(streak / streak.std(), 0, 2.0))[..., None]
    save(np.clip(c, 0, 1), "cal")


def mud():
    """Barro húmedo con ondas y charcos, para la última parada."""
    a = 0.6 * grain("damp_sand", 90, 1.2) + 0.4 * grain("low_tide_rocks", 60, 0.8)
    wet = smoothstep(-0.2, 1.0, cloud(141, TILE, 120, 1.6))
    y, x = LINE
    ripple = np.sin(2 * np.pi * (y / TILE * 30 + 0.9 * cloud(142, TILE, 200, 1.8)))
    c = mix(paint(rgb(214, 196, 168), (TILE, TILE)), rgb(150, 132, 108), wet) * (0.34 + 0.66 * a)[..., None] * (1 + 0.07 * ripple)[..., None]
    Image.fromarray((np.clip(c, 0, 1) * 255 + 0.5).astype(np.uint8)).resize((512, 512), Image.LANCZOS).save(T.OUT / "barro.png")


def small(c, name, size=512):
    Image.fromarray((np.clip(c, 0, 1) * 255 + 0.5).astype(np.uint8)).resize((size, size), Image.LANCZOS).save(T.OUT / f"{name}.png")


def even(c, level):
    """Lleva una imagen a una claridad media dada: así el color de cada sitio lo pone la pintura."""
    return np.clip(c * level / grey(c).mean(), 0, 1)


def shore_sand():
    """Arena de playa: gruesa, con chinas, conchas y líneas de resaca. Clara y casi sin color."""
    a, b, d = grain("withered_grass", 90, 1.1), grain("low_tide_rocks", 60, 0.9), grain("shell_floor_01", 60, 1.2)
    stony = smoothstep(0.35, 1.2, cloud(151, TILE, 170, 1.6))
    y, x = LINE
    drift = np.sin(2 * np.pi * (y / TILE * 9 + 0.55 * cloud(152, TILE, 260, 2.0)))
    c = paint(rgb(236, 224, 202), (TILE, TILE)) * (0.40 + 0.38 * a + 0.22 * d)[..., None]
    c = mix(c, rgb(196, 184, 166) * (0.30 + 0.70 * b)[..., None], 0.75 * stony)
    c *= (1 + 0.035 * drift * (1 - stony))[..., None]
    rng = np.random.default_rng(15)
    im = Image.fromarray((np.clip(even(c, 0.78), 0, 1) * 255).astype(np.uint8))
    d_ = ImageDraw.Draw(im)
    for _ in range(420):  # conchas rotas y chinas
        px, py, r = rng.uniform(0, TILE), rng.uniform(0, TILE), rng.uniform(0.8, 3.0)
        tone = [(248, 242, 230), (226, 206, 186), (120, 108, 98), (92, 88, 86)][rng.integers(4)]
        d_.ellipse([px - r, py - r * 0.7, px + r, py + r * 0.7], fill=tone)
    im.save(T.OUT / "arena.png")


def heath():
    """Tierra con hierba seca, piedrecillas y calvas. El verde o el pardo los pone la pintura."""
    grass, dirt, bare = load("forrest_ground_01", TILE), load("forrest_sand_01", TILE), load("withered_grass", TILE)
    g = flat(grey(grass), 90)[..., None] * rgb(196, 190, 150)
    d = flat(grey(dirt), 70)[..., None] * rgb(204, 186, 162)
    s = flat(grey(bare), 90)[..., None] * rgb(222, 206, 182)
    c = mix(g, d, 0.8 * smoothstep(0.1, 1.0, cloud(161, TILE, 150, 1.6)))
    c = mix(c, s, 0.8 * smoothstep(0.5, 1.2, cloud(162, TILE, 110, 1.6)))
    save(even(np.clip(c, 0, 1.4), 0.70), "suelo")


def outcrop():
    """Arenisca al aire: capas tumbadas, grietas y manchas de liquen. Gris, para que el tono lo ponga la pintura."""
    face, cliff = load("rock_face_03", TILE), load("cliff_side", TILE)
    g = 0.62 * flat(grey(face), 130) + 0.38 * flat(grey(cliff), 60)
    tint = mix(np.ones((TILE, TILE, 3), np.float32), face / np.maximum(grey(face), 0.05)[..., None], 0.12)
    c = rgb(206, 200, 186) * tint * (0.30 + 0.70 * np.clip(g, 0.25, 1.6))[..., None]
    moss, dark = smoothstep(0.7, 1.4, cloud(171, TILE, 60, 1.3)), smoothstep(0.9, 1.7, cloud(172, TILE, 34, 1.1))
    c = mix(c, rgb(194, 186, 142) * (0.4 + 0.6 * g)[..., None], 0.50 * moss)
    c = mix(c, rgb(112, 112, 104) * (0.4 + 0.6 * g)[..., None], 0.45 * dark)
    save(even(np.clip(c, 0, 1.4), 0.66), "roca")


def hides():
    """Pieles cosidas: retales grandes, manchas, arrugas y puntadas. Clara: el tono lo pone cada choza."""
    y, x = LINE
    fold = cloud(181, TILE, 110, 1.9)
    pore = cloud(184, TILE, 3, 0.3)
    c = paint(rgb(214, 198, 176), (TILE, TILE)) * (0.90 + 0.10 * (grain("brown_leather", 60) - 1) + 0.07 * np.clip(fold, -1.6, 1.6) + 0.018 * pore / pore.std())[..., None]
    n, best, second, who = 3, np.full((TILE, TILE), 1e9), np.full((TILE, TILE), 1e9), np.zeros((TILE, TILE), int)
    rng = np.random.default_rng(18)
    bend = 26 * cloud(182, TILE, 90, 1.8)
    at = [((i + rng.uniform(0.2, 0.8)) * TILE / n, (j + rng.uniform(0.2, 0.8)) * TILE / n) for i in range(n) for j in range(n)]
    for k, (px, py) in enumerate(at):  # retales: a cada punto, el de la piel más cercana
        d = np.hypot((x - px + TILE / 2) % TILE - TILE / 2, (y - py + TILE / 2) % TILE - TILE / 2) + bend
        nearer = d < best
        second = np.where(nearer, best, np.minimum(second, d))
        best, who = np.where(nearer, d, best), np.where(nearer, k, who)
    c = mix(c, c * rgb(226, 192, 158), rng.uniform(0, 1, n * n)[who]) * rng.uniform(0.80, 1.06, n * n)[who][..., None]
    gap = second - best
    stitch = smoothstep(26, 20, gap) * smoothstep(12, 17, gap) * (np.sin((x + y) / 5.0) > 0.2)
    c *= (1 - 0.34 * smoothstep(9, 2, gap) - 0.16 * stitch)[..., None]
    c = mix(c, rgb(128, 104, 80), 0.34 * smoothstep(0.7, 1.7, cloud(183, TILE, 80, 1.7)))  # manchas de humo y de uso
    small(even(np.clip(c, 0, 1.3), 0.66), "piel")


def leaves():
    """Hojas en manojos, para que las copas de los árboles no se vean lisas. Clara y casi gris: el verde lo pone el árbol."""
    clump, mid, leaf = cloud(191, TILE, 74, 1.2), cloud(192, TILE, 24, 0.9), cloud(193, TILE, 8, 0.5)
    lit_ = np.clip(0.70 + 0.17 * clump + 0.15 * mid + 0.13 * leaf, 0.14, 1.15)
    lit_ *= 1 - 0.50 * smoothstep(0.7, 1.6, -clump - 0.5 * mid)
    c = mix(rgb(206, 214, 198), rgb(250, 246, 206), np.clip(0.5 + 0.35 * mid + 0.3 * clump, 0, 1)) * lit_[..., None]
    small(even(np.clip(c, 0, 1.3), 0.70), "hoja")


def means():
    """Claridad media de cada imagen, en lineal: el taller la usa para que un modelo con imagen quede del color pedido."""
    import json
    from PIL import Image

    linear = lambda a: np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)  # noqa: E731
    out = {t: [round(float(q), 4) for q in linear(np.asarray(Image.open(T.OUT / f"{t}.png").convert("RGB")) / 255.0).mean((0, 1))] for t in P.TILES if (T.OUT / f"{t}.png").exists()}
    (T.OUT / "medias.json").write_text(json.dumps(out))
    return out


def orilla():
    shore_sand()
    heath()
    outcrop()
    leaves()
    hides()


# --- El banco Majuán, desde arriba ---------------------------------------------------------------
def isla(version):
    g = T.Plane(version, SIDE)
    big, mid, small_, grit = g.cloud(61, 620, 2.0), g.cloud(62, 150, 1.7), g.cloud(63, 34, 1.4), g.cloud(64, 7, 0.7)
    sand_ = pattern("withered_grass", 34, SIDE, 0.8) * pattern("low_tide_rocks", 21, SIDE, 0.4)
    turf = pattern("forrest_ground_01", 40, SIDE, 0.9) * pattern("coast_land_rocks_01", 90, SIDE, 0.35)
    stone = pattern("rock_face_03", 62, SIDE, 0.9) * pattern("aerial_rocks_02", 74, SIDE, 0.45)
    # Hierba: seca en lo alto, más verde en lo hondo de los regueros.
    c = mix(paint(rgb(158, 142, 92), g.shape), rgb(116, 118, 66), smoothstep(-0.5, 0.8, mid * 0.6 + 0.5 * big + 2.2 * g.hollow))
    c = mix(c, rgb(178, 152, 108), 0.75 * smoothstep(0.35, 1.2, small_ * 0.6 + mid * 0.5 - 1.2 * g.hollow))
    c *= turf[..., None]
    # Matorral y suelo del pinar.
    shade = np.clip(g.bush * 1.25, 0, 1) * smoothstep(-0.3, 0.7, small_ + 0.5 * grit)
    c = mix(c, rgb(84, 88, 48) * turf[..., None], 0.62 * shade)
    c = mix(c, rgb(82, 88, 48) * turf[..., None], 0.78 * smoothstep(0.22, 0.75, g.wood + 0.22 * small_ + 0.10 * grit))
    c = mix(c, rgb(112, 90, 60) * turf[..., None], 0.35 * smoothstep(0.55, 1.0, g.wood + 0.35 * small_))  # pinaza
    # Roca: parda, con las capas marcadas y musgo en lo más húmedo.
    bare = np.clip(g.rock * 1.1, 0, 1) * smoothstep(-0.55, 0.35, 0.7 * small_ + 0.5 * mid + 1.6 * (g.rib - 0.18) - 1.0 * g.hollow)
    far = np.hypot(g.E - P.SUMMIT[0], (g.Y - P.SUMMIT[1]) * 1.1)
    crest = smoothstep(330, 190, far + 60 * mid)  # la última roca, pelada
    bare = np.maximum(bare, crest * smoothstep(-1.2, 0.1, small_ + 0.6 * grit + 1.2 * (g.rib - 0.2)))
    r = mix(paint(rgb(176, 156, 126), g.shape), rgb(140, 124, 106), smoothstep(-0.4, 0.8, mid))
    r = mix(r, rgb(196, 172, 136), smoothstep(0.25, 0.75, g.rib))
    r *= (stone * (1 + 0.10 * np.sin(g.rib * 26 + 2 * grit)))[..., None]
    c = mix(c, r, 0.94 * bare)
    c = mix(c, rgb(226, 220, 204), 0.55 * smoothstep(105, 30, far + 22 * small_) * smoothstep(-0.3, 0.9, grit + 0.5 * small_))  # guano de los alcatraces
    c *= (1 - 0.30 * smoothstep(0.05, 0.45, g.hollow) * smoothstep(0.25, 0.7, g.rock))[..., None]  # al pie de cada escalón, sombra y humedad
    # Arena: clara arriba, tostada y con algas en la línea de la marea.
    beach = mix(paint(rgb(222, 200, 158), g.shape), rgb(200, 172, 126), smoothstep(-0.5, 0.9, mid + 0.4 * small_)) * sand_[..., None]
    c = mix(c, beach, smoothstep(0.25, 0.65, g.sand + 0.16 * small_))
    tide = np.exp(-(((g.z - (P.WATER + 1.0) - 0.25 * small_) / 0.22) ** 2)) * (np.abs(g.shore) < 60)
    c = mix(c, rgb(98, 82, 58), 0.42 * tide * smoothstep(-0.2, 0.6, grit + 0.4 * small_))
    low = smoothstep(P.WATER + 2.0, P.WATER + 0.2, g.z) * smoothstep(P.WATER - 5, P.WATER - 1, g.z)
    c = mix(c, rgb(74, 78, 50) * stone[..., None], 0.55 * low * g.rock * (1 - g.sand))  # verdín en las rocas de la orilla
    # Lo que ya estaba bajo el mar: arena, praderas y roca, cada vez más oscuro.
    sea = smoothstep(P.WATER - 0.4, P.WATER - 2.2, g.z)
    bed = mix(paint(rgb(196, 180, 142), g.shape), rgb(96, 108, 74), 0.8 * smoothstep(-0.1, 0.5, mid * 0.8 + small_ * 0.35 + 0.4 * big))
    bed = mix(bed, rgb(120, 110, 92), 0.7 * smoothstep(0.03, 0.10, g.slope))
    bed = mix(bed, rgb(92, 96, 84), smoothstep(P.WATER - 6, P.WATER - 60, g.z))
    deep = np.clip(P.WATER - g.z, 0, 14)
    weed = smoothstep(-0.1, 0.5, mid * 0.8 + small_ * 0.35 + 0.4 * big)
    bed = mix(bed, rgb(234, 226, 206), 0.62 * smoothstep(10, 1, deep) * (1 - weed) * (1 - g.rock))
    # Cada metro de agua se come el rojo antes que el azul: por eso la arena clara del fondo se ve turquesa.
    bed *= np.exp(-deep[..., None] * np.array([0.140, 0.036, 0.012], np.float32))
    c = mix(c, bed * (0.8 + 0.2 * sand_)[..., None], sea)
    if version == "posible":
        c = trodden(c, g, small_, sand_)
    c *= (1 + 0.05 * grit)[..., None]
    c = np.clip(c, 0, 1)
    g.save(c)
    g.mask(np.clip(g.wood, 0, 1), "pinar")
    cape(version, g, c, np.where(g.sand + 0.16 * small_ > 0.42, 0, np.where(bare > 0.5, 2, 1)))
    edge_isla(version)


def cape(version, g, c, kind):
    """Color del suelo pintado en cada punto de la hoja fina del cabo, y qué hay ahí: 0 arena, 1 tierra, 2 roca."""
    linear = lambda a: np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)  # noqa: E731
    v = np.load(T.OUT / "cabo.npz")["v"]
    n = g.E.shape[0]
    i = np.clip((P.HALF - v[:, 1]) / (2 * P.HALF) * n, 0, n - 1).astype(int)
    j = np.clip((v[:, 0] + P.HALF) / (2 * P.HALF) * n, 0, n - 1).astype(int)
    who = kind[i, j]
    np.savez_compressed(T.OUT / f"cabo-{version}.npz", color=linear(c[i, j]).astype(np.float32), kind=who.astype(np.int8))
    print("cabo", version, np.bincount(who, minlength=3))


def trodden(c, g, small_, sand_):
    """Suelo pisado de los tres campamentos, con ceniza en los hogares, y el sendero que los une."""
    from comun.fields import polyline

    for x, y, _, flat_ in P.CAMPS.values():
        d = np.hypot(g.E - x, g.Y - y) + 3 * small_
        c = mix(c, rgb(186, 158, 118) * sand_[..., None], 0.70 * smoothstep(flat_ + 5, flat_ - 7, d))

    x, y, *_ = P.CAMPS["playa"]  # la ceniza de los otros dos hogares llega con su campamento
    c = mix(c, rgb(92, 80, 70), 0.55 * smoothstep(3.4, 1.4, np.hypot(g.E - x, g.Y - y)))
    way, _ = polyline(g.E, g.Y, [(x, y) for x, y, *_ in P.CAMPS.values()] + [(1120.0, -690.0), P.SUMMIT])
    return mix(c, rgb(190, 164, 124), 0.5 * smoothstep(1.9, 0.7, way + 0.6 * small_))


def edge_isla(version):
    """Corte del borde: capas de arenisca clara y arcilla oscura, plegadas, y arena del fondo por encima."""
    r = T.Rim(version)
    a = np.arange(r.w) / r.w * 2 * np.pi
    # Las capas bajan hacia un lado: el rumbo del borde decide si se ven tumbadas o de frente.
    tilt = 0.55 * r.e * cos(radians(P.STRIKE)) - 0.55 * r.y * sin(radians(P.STRIKE))
    fold = r.z + tilt[None, :] * 0.34 + 16 * np.sin(3 * a + 0.7)[None, :] + 9 * np.sin(7 * a + 2.0)[None, :] + 8 * r.big
    layer = np.interp(fold.ravel() % 640, np.arange(1280) * 0.5, strata(9)).reshape(r.shape)
    sandstone = mix(paint(rgb(196, 172, 134), r.shape), rgb(168, 140, 104), smoothstep(-0.5, 0.9, r.fine))
    clay = mix(paint(rgb(98, 90, 84), r.shape), rgb(72, 68, 66), smoothstep(-0.5, 0.9, r.fine))
    c = mix(clay, sandstone, smoothstep(0.35, 0.65, layer + 0.10 * r.fine))
    c *= (0.86 + 0.14 * np.sin(fold * 1.7 + 2 * r.fine))[..., None]
    silt = mix(paint(rgb(176, 160, 128), r.shape), rgb(134, 124, 104), smoothstep(-0.5, 0.8, r.fine))
    c = mix(silt, c, smoothstep(3.0, 7.0, r.depth + 2.0 * r.big))
    save(c.astype(np.float32), f"edge-{version}")


def strata(seed):
    """Arenisca (1) y arcilla (0) en una serie de 640 metros que empalma consigo misma."""
    rng = np.random.default_rng(seed)
    out, k = np.zeros(1280), 0
    while k < 1270:
        k += int(rng.uniform(4, 26))
        size = int(rng.uniform(5, 34))
        out[k:k + size] = 1.0
        k += size
    out[-8:] = 0
    return ndi.gaussian_filter1d(out, 1.0, mode="wrap")


def evidencia():
    isla("evidencia")


def posible():
    isla("posible")


def rocks():
    """Roca y grava, que la página pide siempre. La roca es la del estrecho: gris pardo."""
    T.rock("rock", rgb(176, 158, 134), 0.12)
    g = flat(grey(load("stadium_limestone_gravel_floor", TILE)), 90)
    fine = flat(grey(load("seaside_rock", TILE)), 60)
    save(np.repeat(np.clip(0.5 + 0.55 * (g - 1) + 0.25 * (fine - 1), 0, 1)[..., None], 3, 2), "gravel")
    T.waves()


def piedras():
    ashlar("sillar", 9, 9, (100, 230), 2.4, 0.36, 0.95)
    quay()
    plates()
    sheet()
    tiles()
    slabs()
    planks()
    lime()
    mud()
    rocks()


# --- La ciudad de Platón, desde arriba -----------------------------------------------------------
SIDE = 4096


def pattern(name, metres, size, power=1.0, turn=0):
    """Grano de un material repetido por toda la imagen del suelo, a su tamaño real. Media 1."""
    n = max(48, int(round(metres / (2 * P.HALF) * size)))
    g = grey(load(name, 1024))
    g = np.asarray(Image.fromarray(np.rot90(g, turn)).resize((n, n), Image.BOX))
    g = flat(g, n / 3)
    k = size // n + 1
    return np.clip(1 + (np.tile(g, (k, k))[:size, :size] - 1) * power, 0.3, 1.8)


def lay_floors(city):
    """Pinta el plano de la ciudad: muelles, calles, solares, pista, bancales y patios."""
    b = solares.Brush(SIDE * 2)
    s = P.SHORES
    b.ring(s[5], 3060, "tierra", (198, 176, 142))
    # Calles principales: las lindes entre barrios.
    for q in city["blocks"]:
        solares.block(b.on(q), q)
    for q in city["places"]:
        solares.PLANS[q["kind"]](b.on(q))
    b.ring(s[5], 2528, "losa", (216, 200, 172))
    b.ring(s[5] + 5.5, s[5] + 7.0, "losa", (120, 104, 92))
    for sx in (-1, 1):  # muelles del canal
        x0, x1 = sx * P.CANAL_SIDE, sx * (P.CANAL_SIDE + 29)
        b.poly([(x0, -2490), (x1, -2490), (x1, -3060), (x0, -3060)], "losa", (216, 200, 172))
    b.ring(s[4], s[5], "arena", (150, 150, 116))
    # Los dos anillos de tierra.
    for r0, r1 in ((s[3], s[4]), (s[1], s[2])):
        b.ring(r0, r1, "hierba", (128, 132, 80))
    wide = P.BANK[0]
    t0, t1 = P.TRACK
    b.ring(s[3], s[3] + 15, "losa", (214, 198, 170))
    b.ring(s[4] - 30, s[4], "losa", (208, 192, 164))
    b.ring(t0 - wide, t1 + wide, "losa", (222, 208, 182))
    b.ring(t0 - 0.4, t1 + 0.4, "arena", (216, 188, 146))
    for r in np.linspace(t0 + 16, t1 - 16, 9):  # rodadas y calles de la pista
        b.ring(r - 1.6, r + 1.6, "arena", (200, 170, 126))
    b.ring((t0 + t1) / 2 - 4.5, (t0 + t1) / 2 + 4.5, "hierba", (140, 140, 76))
    b.ring(s[1], s[1] + 16, "losa", (214, 198, 170))
    b.ring(s[2] - 30, s[2], "losa", (208, 192, 164))
    b.ring(819, 837, "losa", (224, 208, 178))
    for q in city["lots"]:
        solares.PLANS[q["kind"]](b.on(q))
    b.ring(s[2], s[3], "arena", (146, 148, 116))
    b.ring(s[0], s[1], "arena", (146, 148, 116))
    # Jardín de los elefantes.
    be, re = P.ELEPHANTS
    x, y = P.polar(be, re)
    e = b.on({"x": x, "y": y, "turn": -be, "wide": 190.0, "deep": 138.0})
    e.rect(-50, -70, 50, 70, "pasto", (150, 148, 82))
    e.circle(16, -8, 17, "arena", (190, 162, 120), 1.5)
    e.circle(16, -8, 13, "agua", (104, 116, 96), 1.5)
    e.circle(-24, 20, 14, "tierra", (176, 142, 100), 1.6)
    hill(b)
    # El camino de los puentes cruza la ciudad entera.
    for r0, r1 in ((452, s[0]), (s[1], s[2]), (s[3], t0 - wide), (t1 + wide, s[4]), (s[5], 3060)):
        for half, color in ((P.BRIDGE_WIDE / 2 + 5, (206, 190, 162)), (P.BRIDGE_WIDE / 2, (150, 78, 58)), (P.BRIDGE_WIDE / 2 - 1.8, (232, 220, 196)), (2.2, (102, 92, 88)), (1.2, (238, 228, 206))):
            b.line([P.polar(P.ROAD, r0), P.polar(P.ROAD, r1)], 2 * half, "losa", color)
    return b


def hill(b):
    """La isla del centro: muelle, bancales con jardines y la explanada de arriba."""
    radii = [P.SHORES[0], *(r for r, _ in P.HILL)]
    b.ring(0, radii[0], "losa", (216, 202, 176))
    b.ring(0, 446, "hierba", (120, 126, 74))
    rng = np.random.default_rng(31)
    beds = [("hierba", (120, 126, 74)), ("hierba", (132, 128, 84)), ("seto", (86, 98, 56)), ("tierra", (168, 140, 104)), ("hierba", (164, 128, 100)), ("hierba", (170, 152, 92))]
    for k, r in enumerate(radii[1:]):
        b.ring(r - 9, r, "losa", (222, 208, 180))
        b.ring(r - 11.5, r - 9, "seto", (76, 90, 52))
        # Parterres de ancho desigual, cada uno con lo suyo: césped, setos, flores o tierra recién movida.
        a = rng.uniform(0, 6)
        while a < 360:
            size = rng.uniform(5.0, 15.0)
            kind, color = beds[rng.choice(6, p=[0.34, 0.2, 0.18, 0.1, 0.1, 0.08])]
            b.ring(r + 7, r + 31, kind, color, a, min(360, a + size))
            if rng.random() < 0.4:  # cuadro dentro de cuadro
                b.ring(r + 13, r + 25, "seto", (80, 94, 52), a + size * 0.25, a + size * 0.75)
            b.ring(r, r + 34, "losa", (212, 196, 168), a - 0.3, a + 0.3)
            a += size
        b.ring(r, r + 5, "seto", (84, 96, 56))
    b.ring(0, 299, "losa", (226, 214, 190))
    for a in np.arange(0, 360, 15.0):  # radios de piedra negra y roja en la explanada
        b.ring(66, 292, "losa", (188, 142, 122) if a % 30 else (158, 146, 134), a - 0.2, a + 0.2, 0.1)
    for r in (292, 236, 180, 124):
        b.ring(r - 1.8, r, "losa", (164, 142, 126))
    b.ring(146, 291, "seto", (98, 108, 62), *P.GROVE)
    for a in np.arange(P.GROVE[0] + 6, P.GROVE[1], 11.0):
        b.ring(150, 288, "tierra", (196, 172, 130), a - 0.5, a + 0.5, 0.2)
    b.ring(214, 219, "tierra", (196, 172, 130), *P.GROVE)
    # Jardines del oeste y del sur, entre las casas de la guardia.
    b.ring(236, 291, "hierba", LAWN, 285, 330)
    b.ring(236, 291, "hierba", LAWN, 110, 132)
    b.ring(236, 291, "hierba", LAWN, 148, 214)
    (tx, ty), (px, py), (qx, qy) = P.TEMPLE["at"], P.PALACE["at"], P.PALACE["size"]
    t = b.on({"x": tx, "y": ty, "turn": 0, "wide": 150.0, "deep": 236.0}, (150.0, 236.0))
    t.rect(-75, -118, 75, 118, "losa", (238, 228, 208))
    for k in range(-9, 10):
        t.rect(-75, k * 12.4 - 0.8, 75, k * 12.4 + 0.8, "losa", (184, 150, 124))
    t.frame(-75, -118, 75, 118, 3.2, "losa", BLACK)
    t.frame(-71, -114, 71, 114, 2.4, "losa", RED)
    p = b.on({"x": px, "y": py, "turn": 0, "wide": qx + 14, "deep": qy + 14}, (qx + 14, qy + 14))
    p.rect(-(qx / 2 + 7), -(qy / 2 + 7), qx / 2 + 7, qy / 2 + 7, "losa", (220, 206, 180))
    c = b.on({"x": P.SHRINE["at"][0], "y": P.SHRINE["at"][1], "turn": 0, "wide": 60.0, "deep": 60.0}, (60.0, 60.0))
    c.circle(0, 0, 32, "losa", BLACK)
    c.circle(0, 0, 30, "losa", (238, 226, 200))
    c.rect(-18, -18, 18, 18, "seto", (92, 108, 54))
    for (x, y), color in ((P.SPRINGS["cold"], (58, 116, 134)), (P.SPRINGS["hot"], (92, 134, 122))):
        s = b.on({"x": x, "y": y, "turn": 0, "wide": 40.0, "deep": 40.0}, (40.0, 40.0))
        s.circle(0, 0, 19, "losa", (204, 122, 96))
        s.circle(0, 0, 17, "losa", (236, 226, 204))
        s.circle(0, 0, 12, "agua", color)


LAWN, BLACK, RED = solares.LAWN, solares.BLACK, solares.RED


def platon():
    g = T.Plane("platon", SIDE)
    E, Y, r = g.E, g.Y, np.hypot(g.E, g.Y)
    city = trazado.load(T.OUT)
    b = lay_floors(city)
    tint = np.asarray(b.tint.resize((SIDE, SIDE), Image.BOX), np.float32) / 255
    kind = np.asarray(b.kind)
    layer = lambda k: np.asarray(Image.fromarray(np.where(kind == solares.KINDS.index(k), 255, 0).astype(np.uint8)).resize((SIDE, SIDE), Image.BOX), np.float32) / 255  # noqa: E731
    big, mid, small, grit = g.cloud(41, 700, 2.0), g.cloud(42, 160, 1.7), g.cloud(43, 30, 1.4), g.cloud(44, 6, 0.7)
    grains = {
        "tierra": pattern("dirt_aerial_03", 58, SIDE, 0.55), "hierba": pattern("forrest_ground_01", 38, SIDE, 0.8),
        "losa": pattern("cobblestone_floor_04", 21, SIDE, 0.34) * pattern("stadium_limestone_gravel_floor", 47, SIDE, 0.5), "arena": pattern("gravelly_sand", 40, SIDE, 0.6),
        "agua": np.ones((1, 1), np.float32), "seto": pattern("forrest_ground_01", 24, SIDE, 1.1, 1), "pasto": pattern("sparse_grass", 42, SIDE, 0.9),
    }
    c = np.zeros_like(tint)
    for k in solares.KINDS:
        m = layer(k)
        if not m.any():
            continue
        a = tint
        if k in ("hierba", "seto", "pasto"):  # el verde cambia de un sitio a otro: seco, fresco y con calvas
            a = mix(a, a * rgb(292, 256, 214), 0.7 * smoothstep(0.0, 0.9, mid + 0.4 * small + 0.4 * big))
            a = mix(a, a * rgb(186, 204, 176), 0.7 * smoothstep(0.1, 0.9, -mid + 0.5 * small))
            a = mix(a, rgb(178, 152, 108), 0.5 * smoothstep(0.75, 1.15, small * 0.7 + mid * 0.6))
        elif k in ("tierra", "losa", "arena"):
            a = mix(a, a * rgb(206, 196, 184), 0.55 * smoothstep(0.1, 1.0, mid + 0.5 * small))
            a = mix(a, a * rgb(272, 266, 256), 0.35 * smoothstep(0.1, 1.0, -mid + 0.4 * big))
        c += (a * grains[k][..., None]) * m[..., None]
    # Suciedad y uso: más oscuro en los rincones de la ciudad de fuera, y las calles principales, más claras.
    out = smoothstep(2526, 2536, r)
    seeds = np.array(city["seeds"])
    from scipy.spatial import cKDTree

    k = 4
    far, who = cKDTree(seeds).query(np.c_[E[::k, ::k].ravel(), Y[::k, ::k].ravel()], k=2)
    a_, b_ = seeds[who[:, 0]], seeds[who[:, 1]]
    gap = (far[:, 1] ** 2 - far[:, 0] ** 2) / (2 * np.linalg.norm(b_ - a_, axis=1))
    avenue = np.asarray(Image.fromarray(gap.reshape(E[::k, ::k].shape).astype(np.float32)).resize((SIDE, SIDE), Image.BILINEAR))
    paved = smoothstep(5.0, 3.2, avenue) * out * (np.asarray(layer("tierra")) > 0.5)
    c = mix(c, rgb(214, 198, 168) * grains["losa"][..., None], 0.75 * paved)
    c = mix(c, rgb(150, 124, 92) * grains["tierra"][..., None], 0.35 * out * layer("tierra") * smoothstep(0.0, 0.8, small + 0.6 * mid) * (1 - paved))
    # Orillas y fondos.
    c = mix(c, rgb(112, 118, 92), smoothstep(0.5, -1.0, g.z) * smoothstep(-22, -6, g.z))
    c = mix(c, rgb(70, 84, 72), smoothstep(-12, -20, g.z))
    wall = smoothstep(4.0, 1.0, np.abs(g.shore - 2)) * smoothstep(0, 1, g.z)
    c = mix(c, c * 0.82, wall)
    c *= (1 + 0.05 * grit + 0.05 * small)[..., None]
    g.save(np.clip(c, 0, 1))
    g.mask(layer("hierba") + layer("seto") + layer("pasto"), "verde")
    edge_platon()


def edge_platon():
    """Corte del borde: las mismas capas que la roca de `ciudad.cliff`, que va delante y es la que se ve casi siempre."""
    r = T.Rim("platon")
    a = np.arange(r.w) / r.w * 2 * np.pi
    fold = r.z + 7.0 * r.big + 5.0 * np.sin(a * 3 + 1.0)[None, :] + 2.5 * np.sin(a * 11)[None, :]
    beds = [(-4, WHITE_STONE), (-16, RED_STONE), (-38, BLACK_STONE), (-66, WHITE_STONE), (-84, RED_STONE), (-106, BLACK_STONE), (-128, RED_STONE)]
    c = paint(rgb(196, 180, 154), r.shape)
    for top, tone in beds:
        dull = mix(paint(tone, r.shape), rgb(150, 134, 116), 0.35)
        c = mix(c, dull * (1 + 0.10 * r.fine)[..., None], smoothstep(top + 2.5, top - 2.5, fold + 2.0 * r.fine))
    soil = mix(paint(rgb(150, 118, 84), r.shape), rgb(118, 92, 66), smoothstep(-0.5, 0.6, r.fine))
    c = mix(soil, c, smoothstep(1.6, 3.4, r.depth + 0.8 * r.big))
    save(np.clip(c, 0, 1).astype(np.float32), "edge-platon")


if __name__ == "__main__":
    for name in sys.argv[1:] or ["piedras", "orilla", "platon", "evidencia", "posible"]:
        globals()[name]()
