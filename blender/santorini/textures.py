"""Imágenes de color de las dos maquetas de Santorini: muros, losas, techos, cortes y suelos.

    .venv/bin/python -I blender/santorini/textures.py [obras] [evidencia] [erupcion]

Las pinturas de las paredes van aparte, en `frescos.py`.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]

import lots
import plan as P
from comun import textures as T
from comun.textures import TILE, cloud, flat, grey, load, mix, paint, polyline, rgb, save, smoothstep


# --- Obras ----------------------------------------------------------------------------------------
def rubble():
    """Muro hallado: piedra volcánica sin tallar, con barro entre medias."""
    a = load("broken_wall", TILE)
    g = grey(a)
    a = a * (1 / (0.75 + 0.25 * ndi.gaussian_filter(g, 120, mode="wrap") / g.mean()))[..., None]
    a = mix(a, a * rgb(262, 236, 204), 0.75)
    mud = smoothstep(0.50, 0.66, grey(a)) * 0.55
    a = mix(a, rgb(186, 160, 124) * (0.55 + 0.75 * g)[..., None], mud)
    a = mix(a, rgb(142, 100, 74) * (0.35 + 1.1 * g)[..., None], 0.40 * smoothstep(0.35, 0.8, cloud(41, TILE, 110, 1.6)))
    save(a * 1.08, "muro")


def ashlar():
    """Sillería de toba clara, la de las fachadas buenas."""
    T.masonry("sillar", 7, 10, (120, 270), rgb(228, 208, 174), rgb(206, 182, 146), rgb(142, 118, 90), 3.0, 1.4, 0.42, (178, 138, 98),
              grain=("medieval_blocks_03", "dry_ground_rocks"))


def plaster():
    """Revoque de barro con paja, gastado en algunos sitios hasta enseñar la piedra."""
    size = TILE
    rng = np.random.default_rng(3)
    base = flat(grey(load("clay_plaster", size)), 200)
    fine = flat(grey(load("dry_ground_rocks", size)), 30)
    c = mix(paint(rgb(222, 205, 178), (size, size)), rgb(206, 183, 150), 0.5 + 0.5 * cloud(4, size, 330, 2.0))
    c *= (0.30 + 0.45 * base + 0.25 * fine)[..., None]
    straw = np.zeros((size, size), np.float32)
    for x, y, a, n in zip(rng.uniform(0, size, 5200), rng.uniform(0, size, 5200), rng.uniform(0, np.pi, 5200), rng.integers(4, 11, 5200)):
        k = np.arange(n)
        straw[(y + k * np.sin(a)).astype(int) % size, (x + k * np.cos(a)).astype(int) % size] = rng.uniform(-1, 1)
    c *= (1 + 0.13 * straw)[..., None]
    # Chorreones de la lluvia: manchas estiradas hacia abajo.
    drip = ndi.gaussian_filter1d(cloud(6, size, 60, 1.6), 70, axis=0, mode="wrap")
    c *= (1 + 0.028 * drip / drip.std())[..., None]
    stone = load("broken_wall", size) * rgb(262, 232, 196)
    patch = 0.5 + 0.5 * cloud(9, size, 250, 2.2) + 0.05 * fine
    worn = smoothstep(0.86, 0.97, patch)
    rim = smoothstep(0.76, 0.88, patch) * (1 - worn)
    c = mix(c * (1 - 0.10 * rim)[..., None], stone * 1.25, worn * 0.6)
    save(c, "revoque")


def lime():
    """Revoque fino de cal, casi blanco. El color de cada pared lo ponen sus caras."""
    size = TILE
    grit = flat(grey(load("clay_plaster", size)), 160)
    c = mix(paint(rgb(236, 226, 208), (size, size)), rgb(216, 202, 180), 0.5 + 0.5 * cloud(51, size, 300, 2.2))
    c *= (0.62 + 0.38 * grit)[..., None] * (1 + 0.035 * cloud(52, size, 40, 1.6))[..., None]
    crack = np.abs(cloud(53, size, 170, 1.7))
    c *= (1 - 0.16 * smoothstep(0.018, 0.004, crack) * smoothstep(0.1, 0.7, cloud(54, size, 210, 2.0)))[..., None]
    stain = smoothstep(0.35, 0.95, cloud(55, size, 260, 1.9) + 0.25 * cloud(56, size, 40, 1.5))
    save(mix(c, c * rgb(238, 226, 206), 0.6 * stain), "cal")


def roof():
    """Azotea: tierra apisonada con piedritas de mar encima [D16]."""
    n = TILE // 6
    pebbles = np.tile(load("pebble_cemented_floor", n), (7, 7, 1))[:TILE, :TILE]
    earth = load("dry_ground_rocks", TILE)
    bare = smoothstep(-0.1, 0.55, cloud(12, TILE, 260, 1.9) + 0.25 * cloud(13, TILE, 30, 1.4))
    pebbles = mix(pebbles, paint(pebbles.mean((0, 1)), (TILE, TILE)), 0.45) * rgb(255, 250, 240)
    c = mix(pebbles, mix(earth, rgb(204, 188, 164), 0.75), 0.35 + 0.35 * bare)
    c = mix(c, paint(c.mean((0, 1)), (TILE, TILE)), 0.25)
    # Grietas finas de tierra seca.
    rng, art = np.random.default_rng(15), Image.new("L", (TILE, TILE), 0)
    pen = ImageDraw.Draw(art)
    for _ in range(17):
        p, a = rng.uniform(0, TILE, 2), rng.uniform(0, 6.28)
        for _ in range(rng.integers(8, 26)):
            a += rng.normal(0, 0.45)
            q = p + rng.uniform(9, 26) * np.array([np.cos(a), np.sin(a)])
            for u in (-TILE, 0, TILE):
                for v in (-TILE, 0, TILE):
                    pen.line([p[0] + u, p[1] + v, q[0] + u, q[1] + v], fill=int(rng.integers(120, 255)), width=int(rng.integers(1, 3)))
            p = q
    crack = ndi.gaussian_filter(np.asarray(art, np.float32) / 255, 0.7, mode="wrap")
    c = c * (1 - 0.5 * crack)[..., None]
    save(c * (1 + 0.08 * cloud(14, TILE, 300, 2.0) + 0.07 * cloud(17, TILE, 90, 1.6))[..., None] * 1.32, "azotea")


def paving():
    """Losas grandes e irregulares con tierra en las juntas. Se repiten sin costura."""
    size, rng = TILE, np.random.default_rng(16)
    metres = P.TILES["losas"]
    n = 74
    seeds = rng.uniform(0, 1, (n, 2))
    for _ in range(3):  # las reparte para que no haya losas diminutas
        t = np.vstack([seeds + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)])
        q = rng.uniform(0, 1, (40000, 2))
        near = cKDTree(t).query(q)[1] % n
        for k in range(n):
            own = q[near == k]
            if len(own):
                gap = (own - seeds[k] + 0.5) % 1 - 0.5
                seeds[k] = (seeds[k] + 0.6 * gap.mean(0)) % 1
    t = np.vstack([seeds + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)])
    y, x = np.mgrid[0:size, 0:size] / size
    warp = [0.012 * cloud(s, size, 150, 2.6) for s in (17, 18)]
    d, k = cKDTree(t).query(np.stack([x + warp[0], y + warp[1]], -1), k=2)
    a, b = t[k[..., 0]], t[k[..., 1]]
    edge = (d[..., 1] ** 2 - d[..., 0] ** 2) / (2 * np.linalg.norm(a - b, axis=-1)) * metres  # metros hasta la junta
    ident = rng.uniform(0, 1, n)[k[..., 0] % n]
    grit = 0.35 * flat(grey(load("dry_ground_rocks", size)), 26) + 0.65 * flat(grey(load("seaside_rock", size)), 40)
    c = mix(paint(rgb(168, 154, 134), (size, size)), rgb(136, 116, 98), ident)
    c = mix(c, rgb(152, 128, 110), 0.45 * (rng.uniform(0, 1, n)[k[..., 0] % n] > 0.86))
    c *= (0.42 + 0.58 * grit)[..., None] * (1 + 0.16 * (rng.uniform(-1, 1, n)[k[..., 0] % n]))[..., None]
    c *= (1 + 0.14 * smoothstep(0.09, 0.03, edge))[..., None]
    soil = load("dry_ground_rocks", size)
    soil = mix(soil, rgb(156, 136, 108), 0.5) * 0.80
    c = mix(soil, c, smoothstep(0.012, 0.034, edge + 0.004 * cloud(19, size, 22, 1.8)))
    save(mix(c, soil, 0.22 * smoothstep(0.1, 0.9, cloud(20, size, 200, 1.9))), "losas")


def rock():
    """Roca del volcán para taludes y piedras: gris oscura, con vetas rojizas."""
    a = np.rot90(load("cliff_side", TILE))
    g = flat(grey(np.rot90(a, -1)), 150)
    dark = flat(grey(load("seaside_rock", TILE)), 60)
    c = mix(paint(rgb(134, 122, 112), (TILE, TILE)), rgb(142, 114, 98), 0.6 * smoothstep(-0.4, 0.8, cloud(33, TILE, 420, 2.4)))
    save(c * (0.10 + 0.72 * np.clip(g, 0.3, 1.6) + 0.18 * dark)[..., None], "rock")


# --- Suelo de la ciudad -----------------------------------------------------------------------------
def ground(name, p, repeat, tone=None, strength=1.0, seed=0):
    """Un material repartido por el suelo, girado y sin que se note la repetición."""
    size = int(round(p.size / repeat))
    one = load(name, size)
    one = one / np.maximum(ndi.gaussian_filter(one, (size / 5, size / 5, 0), mode="wrap"), 1e-3) * one.mean((0, 1))
    a = np.tile(one, (repeat + 1, repeat + 1, 1))[: p.size, : p.size]
    if tone is not None:
        a = tone * (1 + strength * (grey(a) / grey(a).mean() - 1))[..., None]
    return a


def city():
    p = T.Plane("evidencia")
    big, mid, small = p.cloud(71, 90), p.cloud(72, 22), p.cloud(73, 5, 1.5)
    dry = ground("dry_ground_rocks", p, 9, rgb(172, 144, 104), 0.9)
    grass = ground("aerial_grass_rock", p, 7, rgb(122, 120, 82), 0.8)
    straw = ground("aerial_grass_rock", p, 7, rgb(188, 170, 128), 0.55)
    c = mix(straw, grass, smoothstep(-0.35, 0.45, 0.7 * big + 0.5 * mid + 0.25 * small))
    c = mix(c, dry, smoothstep(0.05, 0.7, 0.6 * p.cloud(74, 40) + 0.5 * small))
    c = mix(c, ground("terrain_red_01", p, 12, rgb(136, 104, 84), 0.8), 0.6 * smoothstep(0.45, 0.95, p.cloud(75, 70) + 0.3 * small))
    # Roca a la vista en lo empinado y en la orilla.
    lava = ground("seaside_rock", p, 10, rgb(104, 94, 86), 1.6) * (1 + 0.25 * small)[..., None]
    c = mix(c, lava, smoothstep(0.42, 0.85, p.slope + 0.22 * small) * (1 - 0.7 * p.fields))
    c = mix(c, lava, smoothstep(9, 2, p.shore + 3 * mid) * (1 - p.sand))

    # Bancales: cada uno con lo suyo. El número de bancal sale de su altura y de una mancha ancha.
    rng = np.random.default_rng(77)
    seeds = rng.uniform(-1, 1, (260, 2)) * P.HALF + P.CENTER
    cell = cKDTree(seeds).query(np.stack([p.E + 5 * mid, p.Y + 5 * p.cloud(80, 22)], -1))[1]
    level = np.floor((p.z + 0.5 * p.cloud(76, 60)) / 1.5) + 11 * (cell % 97)
    pick = (np.sin(level * 12.9898) * 43758.5453) % 1
    along = p.Y * 0.35 + p.E * 0.94
    rows = 0.5 + 0.5 * np.sin(2 * np.pi * along / 1.7)
    crop = np.where((pick < 0.34)[..., None], ground("dry_ground_rocks", p, 11, rgb(200, 178, 126), 0.5), np.where(
        (pick < 0.62)[..., None], mix(ground("dry_ground_rocks", p, 11, rgb(152, 122, 88), 0.7), rgb(126, 98, 70), 0.45 * rows), mix(
            ground("dry_ground_rocks", p, 11, rgb(158, 128, 88), 0.7), rgb(100, 112, 58), 0.6 * smoothstep(0.45, 0.8, rows + 0.4 * small))))
    c = mix(c, crop, 0.92 * p.fields * smoothstep(0.42, 0.22, p.slope))

    # Ciudad: tierra pisada, más clara por donde se anda y más sucia junto a los muros.
    houses = np.zeros(p.shape, bool)
    for q in lots.lots():
        houses |= T.inside(q["ring"], p.E, p.Y)
    wall = ndi.distance_transform_edt(~houses).astype(np.float32) * p.px
    trod = ground("dry_ground_rocks", p, 14, rgb(180, 158, 126), 0.55) * (1 + 0.07 * mid + 0.05 * small)[..., None]
    trod *= (0.80 + 0.20 * smoothstep(0, 1.6, wall))[..., None]
    c = mix(c, trod, smoothstep(0.35, 0.8, p.town + 0.25 * mid))
    c = mix(c, trod * rgb(262, 250, 232), 0.5 * smoothstep(3.5, 0.6, p.paved + 0.8 * small))

    # Caminos de la ciudad a las calas y a los campos.
    for line, wide in P.PATHS:
        dist, _ = polyline(p.E, p.Y, line)
        c = mix(c, ground("dry_ground_rocks", p, 14, rgb(188, 164, 128), 0.5), 0.8 * smoothstep(wide * 0.75, wide * 0.3, dist + 0.9 * small + 0.5 * mid))

    # Playa: arena oscura del volcán, mojada junto al agua, y el fondo.
    beach = ground("coast_sand_04", p, 9, rgb(128, 112, 94), 1.0) * (1 + 0.10 * mid)[..., None]
    beach = mix(beach, ground("terrain_red_01", p, 12, rgb(112, 92, 80), 0.9), 0.6 * smoothstep(0.1, 0.7, mid + 0.3 * small))
    c = mix(c, beach, p.sand * smoothstep(36, 22, p.shore + 5 * mid) * smoothstep(0.3, 0.7, p.sand + 0.3 * mid))
    wet = smoothstep(2.6, 0.4, p.shore + 0.5 * small) * smoothstep(-0.2, 0.1, p.shore)
    c *= (1 - 0.42 * wet)[..., None]
    bed = mix(ground("coast_sand_04", p, 9, rgb(146, 136, 114), 0.7), lava * 0.95, 0.75 * smoothstep(-0.1, 0.7, 0.7 * p.cloud(78, 34) + 0.4 * mid + 0.25 - 0.9 * p.sand))
    bed = mix(bed, rgb(74, 82, 62), 0.55 * smoothstep(0.1, 0.8, p.cloud(79, 40) + 0.2 * small) * smoothstep(-1.5, -4, p.z))
    c = mix(c, bed, smoothstep(0.2, -0.6, p.shore))
    c *= (1 - 0.30 * np.clip(p.hollow, 0, 0.7))[..., None]
    p.save(c)

    # Dónde pueden crecer cosas: hierba en lo suave y matas en las laderas, nunca en la ciudad ni en los caminos.
    clear = smoothstep(0.5, 0.2, p.town) * smoothstep(4, 9, p.shore)
    for line, wide in P.PATHS:
        clear *= smoothstep(wide * 0.6, wide * 1.4, polyline(p.E, p.Y, line)[0])
    p.mask(clear * (1 - p.fields) * smoothstep(1.0, 0.5, p.slope), "monte")
    p.mask(clear * p.fields * smoothstep(0.30, 0.15, p.slope) * (pick > 0.62), "vides")
    p.mask(clear * p.fields * smoothstep(0.35, 0.15, p.slope) * (pick > 0.34) * (pick < 0.62), "huerta")
    # Corte: tierra, la ignimbrita clara de una erupción anterior y la lava oscura debajo.
    T.edge("evidencia", [(1.6, rgb(132, 104, 74), rgb(108, 82, 58)), (7, rgb(188, 170, 146), rgb(166, 142, 116)), (5, rgb(152, 108, 84), rgb(124, 86, 70)),
                         (None, rgb(86, 78, 76), rgb(60, 54, 54))], "edge-evidencia")


# --- La isla entera ---------------------------------------------------------------------------------
def strata():
    """Acantilado por capas: coladas de lava oscura, escoria roja y ceniza clara, como en la caldera de hoy."""
    size, rng = TILE, np.random.default_rng(81)
    face = flat(grey(np.rot90(load("cliff_side", size))), 170)
    dark = flat(grey(load("seaside_rock", size)), 60)
    y = np.arange(size)[:, None] / size + 0.022 * cloud(82, size, 420, 2.4) + 0.006 * cloud(83, size, 60, 1.6)
    tones = [(88, 80, 78), (112, 98, 90), (78, 72, 72), (126, 92, 76), (96, 86, 82), (180, 166, 148), (104, 92, 86), (116, 86, 74), (84, 78, 76), (164, 148, 130), (92, 84, 80)]
    cuts = np.sort(rng.uniform(0, 1, len(tones)))
    k = np.searchsorted(cuts, y % 1) % len(tones)
    c = np.array([rgb(*t) for t in tones], np.float32)[k]
    c = ndi.gaussian_filter1d(c, 1.6, axis=0, mode="wrap")
    save(c * (0.34 + 0.48 * np.clip(face, 0.3, 1.7) + 0.18 * dark)[..., None], "rock-erupcion")


def pumice(e, y):
    """Metros de piedra pómez caídos a esa hora: mucha hacia el sudeste de la boca y casi nada al oeste."""
    x, n = e - P.VENT[0], y - P.VENT[1]
    a = np.radians(146)
    along, across = x * np.sin(a) + n * np.cos(a), x * np.cos(a) - n * np.sin(a)
    down = np.maximum(along, 0)
    near = np.hypot(np.minimum(along, 0) * 2.1, 0)
    return 5.2 * np.exp(-down / 6500) * np.exp(-near / 1500) * np.exp(-((across / (1500 + 0.78 * down)) ** 2))


def paint_island(p, black=None):
    """Color del suelo: campos y monte seco en lo que aún se ve, roca en lo empinado y encima el manto claro."""
    big, mid, small = p.cloud(91, 2600), p.cloud(92, 600), p.cloud(93, 130, 1.5)
    dry = ground("dry_ground_rocks", p, 13, rgb(160, 134, 100), 0.8)
    scrub = ground("aerial_grass_rock", p, 10, rgb(112, 112, 72), 0.8)
    c = mix(dry, scrub, smoothstep(-0.2, 0.7, 0.7 * mid + 0.6 * small + 0.3 * big))
    # Campos en lo llano: parcelas de paja, tierra y verde.
    rng = np.random.default_rng(94)
    seeds = rng.uniform(-1, 1, (26000, 2)) * P.HALF + P.CENTER
    cell = cKDTree(seeds).query(np.stack([p.E + 25 * small, p.Y + 25 * p.cloud(95, 130, 1.5)], -1))[1]
    tone = np.array([rgb(196, 172, 116), rgb(150, 122, 86), rgb(120, 118, 70), rgb(176, 148, 102), rgb(136, 108, 78)], np.float32)[rng.integers(0, 5, len(seeds))][cell]
    farm = smoothstep(0.20, 0.10, p.slope) * smoothstep(0.1, 0.6, 0.5 + 0.5 * mid + 0.3 * big) * smoothstep(4, 14, p.z)
    c = mix(c, tone * (0.88 + 0.14 * grey(dry) / grey(dry).mean())[..., None], 0.75 * farm)
    # Roca: gris clara en los montes viejos de caliza, oscura y rojiza en la del volcán.
    old = smoothstep(3300, 2200, np.hypot(p.E - 5600, p.Y - 1500)) * smoothstep(110, 200, p.z)
    lava = ground("seaside_rock", p, 12, rgb(96, 86, 80), 1.3)
    lava = mix(lava, ground("terrain_red_01", p, 12, rgb(126, 82, 66), 0.9), 0.65 * smoothstep(0.1, 0.8, mid + 0.4 * small))
    stone = mix(lava, ground("seaside_rock", p, 12, rgb(158, 150, 138), 1.0), old)
    c = mix(c, stone, smoothstep(0.26, 0.55, p.slope + 0.10 * small + 0.12 * old))
    if black is not None:  # el islote: lava negra de bloques
        c = mix(c, ground("seaside_rock", p, 16, rgb(62, 58, 58), 1.7), black)
    # Manto de pómez: se agarra en lo llano y se escurre de lo empinado.
    much = pumice(p.E, p.Y) * smoothstep(0.95, 0.25, p.slope) * (1 + 0.35 * mid + 0.3 * small)
    white = ground("moon_dusted_02", p, 11, rgb(214, 204, 192), 0.55) * (1 + 0.05 * mid)[..., None]
    white = mix(white, rgb(178, 164, 152), 0.55 * smoothstep(0.0, 0.8, 0.8 * small + 0.5 * mid))
    c = mix(c, white, 0.95 * smoothstep(0.05, 1.1, much))
    # Ceniza gris de las nubes ardientes alrededor de la boca, en franjas que salen de ella.
    r, a = np.hypot(p.E - P.VENT[0], p.Y - P.VENT[1]), np.arctan2(p.Y - P.VENT[1], p.E - P.VENT[0])
    ray = 0.5 + 0.5 * np.sin(17 * a + 2.0 * mid + 1.2 * np.sin(5 * a))
    ash = ground("moon_dusted_02", p, 13, rgb(150, 140, 132), 0.6)
    c = mix(c, ash, smoothstep(5200, 900, r + 900 * ray + 500 * mid) * 0.9)
    c = mix(c, rgb(150, 142, 136), 0.16)  # polvo por todas partes
    shore = smoothstep(55, 0, p.shore) * (p.shore > 0)
    c *= (1 - 0.25 * shore)[..., None] * (1 - 0.22 * np.clip(p.hollow / 14, -0.6, 0.9))[..., None]
    return c


def fallen():
    """Pómez recién caída: granos claros y redondos, con algún trozo grande y ceniza entre ellos. Casi blanca, para teñirla."""
    size = TILE
    rock = flat(grey(load("moon_dusted_02", size)), 200)
    grain = flat(grey(load("pebble_cemented_floor", size)), 90)
    c = 0.88 * (0.70 + 0.18 * np.clip(rock, 0.4, 1.7) + 0.12 * np.clip(grain, 0.3, 1.8)) * (1 + 0.06 * cloud(87, size, 260, 2.0))
    save(np.repeat(c[..., None], 3, 2).astype(np.float32) * np.array([1.0, 0.985, 0.965], np.float32), "pomez")


def crop(c, p):
    """Trozo de una imagen del disco entero que cubre la tierra hundida, a más detalle que el suelo."""
    i, j = int((P.CENTER[1] + P.HALF - P.TAPA[1] - P.TILES["tapa"]) / p.px), int((P.TAPA[0] - P.CENTER[0] + P.HALF) / p.px)
    n = int(round(P.TILES["tapa"] / p.px))
    return c[i:i + n, j:j + n]


def resized(c, size):
    return np.stack([np.asarray(Image.fromarray(c[..., k].astype(np.float32), "F").resize((size, size), Image.BOX)) for k in range(3)], -1)


def island():
    strata()
    fallen()
    p = T.Plane("erupcion", 3632)
    p.slope = ndi.gaussian_filter(p.slope, 2.6)  # el relieve va en casillas de 18 metros: sin esto, la roca sale a cuadros
    c = paint_island(p)
    # Pared de la caldera de hoy, que solo se ve al separar: la ceniza clara arriba y las capas de lava debajo.
    band = np.sin(p.z / 17 + 1.1 * p.cloud(96, 900) + 0.5 * p.cloud(97, 160)) + 0.6 * np.sin(p.z / 7.3 + 2 * p.cloud(98, 700))
    wall = mix(paint(rgb(98, 88, 84), p.shape), rgb(168, 150, 132), smoothstep(0.3, 1.1, band))
    wall = mix(wall, rgb(138, 84, 66), 0.8 * smoothstep(-0.4, -1.1, band))
    c = mix(c, wall * (0.8 + 0.25 * grey(ground("seaside_rock", p, 12)) / 0.3)[..., None].clip(0.6, 1.25), smoothstep(0.42, 0.7, p.slope) * smoothstep(3200, 2700, np.hypot((p.E + 1300) * 0.82, p.Y - 6700) - 1900))
    sea = ground("coast_sand_04", p, 9, rgb(120, 112, 98), 0.8)
    p.save(resized(mix(c, mix(sea, rgb(70, 72, 66), smoothstep(-5, -60, p.z)), smoothstep(2, -8, p.shore)), T.GROUND))
    # La tapa: lo que se hundió, pintado igual pero sobre su propio relieve.
    q = p
    d = np.load(T.OUT / "tapa.npz")
    t = (np.arange(q.size) + 0.5) / q.size * (d["whole"].shape[0] - 1)
    at = np.meshgrid(t, t, indexing="ij")
    q.z, q.shore = (ndi.map_coordinates(d[k], at, order=1).astype(np.float32) for k in ("whole", "shore"))
    gy, gx = np.gradient(ndi.gaussian_filter(q.z, 1.2), q.px)
    q.slope, q.hollow = np.hypot(gx, gy), ndi.gaussian_filter(q.z, 5) - q.z
    islet = ndi.map_coordinates(d["islet"].astype(np.float32), at, order=1)
    c = paint_island(q, 0.9 * islet)
    # Lo empinado enseña las capas; el suelo lleva además el grano que la página pone al de al lado.
    face = np.sin(q.z / 13 + 0.9 * q.cloud(96, 900)) + 0.5 * np.sin(q.z / 5.1 + 2 * q.cloud(98, 700))
    c = mix(c, mix(paint(rgb(92, 84, 80), q.shape), rgb(150, 134, 118), smoothstep(0.2, 1.1, face)), 0.8 * smoothstep(0.55, 0.85, q.slope))
    c = c * (1 + 0.10 * q.cloud(99, 60, 1.0) + 0.06 * q.cloud(100, 22, 0.8))[..., None]
    beach = smoothstep(26, 4, q.shore) * (q.shore > 0) * smoothstep(9, 3, q.z)  # orilla de la laguna, blanca de piedra pómez
    c = mix(c, rgb(206, 196, 182), 0.7 * beach)
    save(resized(crop(c, q), 2048), "tapa")
    T.edge("erupcion", [(70, rgb(150, 136, 116), rgb(116, 102, 86)), (260, rgb(112, 92, 78), rgb(84, 74, 68)), (None, rgb(70, 64, 64), rgb(48, 44, 46))], "edge-erupcion")


if __name__ == "__main__":
    for what in sys.argv[1:] or ["obras", "evidencia"]:
        for f in {"obras": (rubble, ashlar, plaster, lime, roof, paving, rock, T.gravel, T.waves), "evidencia": (city,), "erupcion": (island,)}[what]:
            f()
