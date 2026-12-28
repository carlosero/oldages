"""Pinta el suelo, las piedras que se repiten y el corte del borde.

    .venv/bin/python -I blender/gobekli/textures.py [muro ground …]

La imagen de los relieves, `relieves.png`, la pinta `relieves.py` con la misma caliza.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(next(p for p in HERE.parents if (p / "comun").is_dir()))]
import masonry  # noqa: E402
import plan as P  # noqa: E402
from comun import textures as T  # noqa: E402
from comun.textures import TILE, cloud, flat, grey, load, mix, paint, rgb, smoothstep  # noqa: E402

LIME, LIME_OLD, LICHEN = rgb(214, 198, 168), rgb(186, 168, 138), rgb(158, 152, 136)
MUD, MUD_DARK = rgb(150, 118, 84), rgb(112, 86, 60)
EARTH, EARTH_RED, STRAW = rgb(188, 164, 130), rgb(158, 130, 98), rgb(212, 192, 144)


def limestone(size=TILE, seed=70):
    """Caliza picada con piedra dura: manchas suaves, picotazos y algo de liquen. Se repite sin costura."""
    rough = flat(grey(load("rock_boulder_dry", size)), size * 0.07)
    fine = flat(grey(load("stadium_limestone_gravel_floor", size)), size * 0.02)
    skin = flat(grey(load("worn_rock_natural_01", size)), size * 0.03)
    c = mix(paint(LIME, (size, size)), LIME_OLD, 0.55 + 0.45 * cloud(seed, size, size * 0.30, 1.9))
    c *= (0.30 + 0.34 * rough + 0.18 * fine + 0.18 * skin)[..., None]
    # Picotazos: hoyitos de medio centímetro con un canto claro.
    rng = np.random.default_rng(seed)
    peck = np.zeros((size, size), np.float32)
    n = int(size * size / 190)
    np.add.at(peck, (rng.integers(0, size, n), rng.integers(0, size, n)), rng.uniform(0.3, 1.0, n))
    peck = ndi.gaussian_filter(peck, size / 1024 * 1.15, mode="wrap") * 7.5
    c *= (1 - 0.15 * np.clip(peck, 0, 1.3) + 0.09 * np.clip(np.roll(peck, (1, 1), (0, 1)), 0, 1.3))[..., None]
    old = smoothstep(0.30, 1.0, cloud(seed + 3, size, size * 0.16, 1.7) + 0.35 * cloud(seed + 4, size, size * 0.02, 1.2))
    return np.clip(mix(c, LICHEN * (0.55 + 0.45 * rough)[..., None], 0.42 * old), 0, 1)


def rubble(size=TILE, seed=80):
    """Muro de piedra sin tallar con barro en las juntas. Pinta el mismo aparejo que levanta `walls.py`."""
    rng = np.random.default_rng(seed)
    stones, _ = masonry.layout()
    px = masonry.SIDE / size
    # Piel de roca: varias fotos sin sombras grandes; cada piedra toma un trozo distinto.
    skins = [flat(grey(load(n, size)), size * r) for n, r in (("rock_boulder_dry", 0.05), ("worn_rock_natural_01", 0.05), ("rock_surface", 0.05), ("stadium_limestone_gravel_floor", 0.03))]
    wobble = [cloud(seed + k, size, size * 0.022, 2.4) * 0.0026 / px for k in range(2)] + [cloud(seed + 4 + k, size, size * 0.06, 2.4) * 0.0070 / px for k in range(2)]
    yy, xx = np.mgrid[:size, :size].astype(np.float32)
    at = [yy + wobble[0] + wobble[2], xx + wobble[1] + wobble[3]]
    high = np.full((size, size), -0.030, np.float32) + 0.006 * cloud(seed + 8, size, size * 0.03, 1.4)
    skin, who = np.ones((size, size), np.float32), np.zeros((size, size, 3), np.float32)
    bed = np.zeros((size, size), np.float32)
    # Ripio menudo en las juntas, y encima las piedras de verdad.
    small = []
    for _ in range(900):
        c, r, t = rng.uniform(0, masonry.SIDE, 2), rng.uniform(0.005, 0.020), np.sort(rng.uniform(0, 2 * np.pi, 7))
        small.append({"poly": c + np.c_[np.cos(t) * 1.5, np.sin(t)] * r, "tone": rng.random(), "hue": rng.random(), "small": True})
    for s in small + stones:
        little = "small" in s
        im = Image.new("L", (size, size))
        d = ImageDraw.Draw(im)
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                q = [((x + dx * masonry.SIDE) / px, (masonry.SIDE - z - dz * masonry.SIDE) / px) for x, z in s["poly"]]
                if min(a for a, _ in q) < size + 20 and max(a for a, _ in q) > -20 and min(b for _, b in q) < size + 20 and max(b for _, b in q) > -20:
                    d.polygon(q, fill=255)
        m = np.asarray(im) > 127
        rows, cols = np.nonzero(m.any(1))[0], np.nonzero(m.any(0))[0]
        if not len(rows):
            continue
        # Se trabaja en un recorte con margen, dando la vuelta a la imagen si hace falta.
        shift = (size // 2 if rows[0] == 0 and rows[-1] == size - 1 else 0, size // 2 if cols[0] == 0 and cols[-1] == size - 1 else 0)
        m = np.roll(m, shift, (0, 1))
        rows, cols = np.nonzero(m.any(1))[0], np.nonzero(m.any(0))[0]
        pad = 14
        r = np.arange(rows[0] - pad, rows[-1] + pad + 1)
        c = np.arange(cols[0] - pad, cols[-1] + pad + 1)
        box = np.ix_((r - shift[0]) % size, (c - shift[1]) % size)
        k = m[np.ix_(r % size, c % size)].astype(np.float32)
        dy, dx = at[0][box] - yy[box], at[1][box] - xx[box]
        g = np.mgrid[:len(r), :len(c)].astype(np.float32)
        k = ndi.map_coordinates(k, [g[0] + dy, g[1] + dx], order=1)
        far = ndi.distance_transform_edt(k > 0.5) * px
        wide = 0.006 if little else 0.020
        up = np.sqrt(np.clip(1 - (1 - np.clip(far / wide, 0, 1)) ** 2, 0, 1))
        photo = np.roll(skins[int(s["hue"] * 97) % len(skins)], tuple(rng.integers(0, size, 2)), (0, 1))[box]
        if rng.random() < 0.5:
            photo = photo[::-1]
        h = up * (0.004 if little else 0.028 + 0.016 * s["tone"]) + 0.012 * (photo - 1) * up - (0.024 if little else 0.0)
        on = (k > 0.5) & (h > high[box])
        high[box] = np.where(on, h, high[box])
        skin[box] = np.where(on, photo, skin[box])
        tone = mix(LIME, LIME_OLD, float(rng.random())) * rng.uniform(0.84, 1.06)
        if s["hue"] < 0.12:
            tone = tone * np.array([1.0, 0.965, 0.91])
        elif s["hue"] > 0.88:
            tone = tone * np.array([0.93, 0.94, 0.94])
        who[box] = np.where(on[..., None], tone, who[box])
        bed[box] = np.where(on, 1.0, bed[box])
    # El barro llena la junta hasta arriba a trozos y lame los bordes de las piedras.
    mud = 0.004 + 0.013 * cloud(seed + 20, size, size * 0.05, 1.8) + 0.004 * cloud(seed + 21, size, size * 0.012, 1.3)
    over = smoothstep(-0.004, 0.006, mud - high)
    clay = mix(paint(rgb(176, 146, 108), (size, size)), rgb(140, 110, 78), 0.45 + 0.45 * cloud(seed + 22, size, size * 0.05, 1.5)) * (0.66 + 0.34 * skins[3])[..., None]
    c = who * (0.42 + 0.58 * np.clip(skin, 0.3, 1.6))[..., None]
    c = mix(np.where(bed[..., None] > 0, c, clay), clay, over)
    h = np.maximum(high, mud - 0.002)
    # Huecos oscuros y cantos gastados. La luz del cielo entra de arriba.
    wrap = lambda a, s: ndi.gaussian_filter(a, s, mode="wrap")  # noqa: E731
    hollow = sum(w * np.clip((wrap(h, r / px) - h) / (0.42 * r), -1, 1) for r, w in ((0.006, 0.6), (0.016, 0.8), (0.045, 0.6)))
    c *= (1 - 0.25 * np.clip(hollow, 0, 1.5) + 0.09 * np.clip(-hollow, 0, 1.2))[..., None]
    up = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * px)
    c *= (1 + 0.16 * np.clip(-wrap(up, 0.8), -1, 1))[..., None]
    # Musgo seco y liquen: manchas pardas y grises, más en los cantos de arriba.
    moss = smoothstep(0.55, 1.15, cloud(seed + 30, size, size * 0.12, 1.6) + 0.5 * cloud(seed + 31, size, size * 0.012, 1.1))
    c = mix(c, rgb(112, 100, 66) * (0.7 + 0.3 * skins[0])[..., None], 0.55 * moss)
    grey_ = smoothstep(0.7, 1.2, cloud(seed + 32, size, size * 0.09, 1.6) + 0.45 * cloud(seed + 33, size, size * 0.010, 1.1)) * (1 - over)
    c = mix(c, rgb(150, 146, 134) * (0.6 + 0.4 * skins[1])[..., None], 0.5 * grey_)
    return np.clip(c, 0, 1)


def plaster(size=TILE):
    """Barro alisado a mano sobre muros y azoteas: parches de otra mano, paja, chinas y grietas de secado."""
    g = 0.40 * flat(grey(load("clay_floor_001", size)), size * 0.10) + 0.30 * flat(grey(load("patterned_clay_plaster", size)), size * 0.06) + 0.30 * flat(grey(load("sandstone_cracks", size)), size * 0.05)
    c = mix(paint(rgb(204, 182, 150), (size, size)), rgb(178, 153, 119), 0.5 + 0.5 * cloud(90, size, size * 0.20, 1.8))
    patch = smoothstep(0.25, 0.35, cloud(92, size, size * 0.16, 2.6) + 0.05 * cloud(93, size, size * 0.02, 1.2))
    c = mix(c, rgb(160, 136, 104), 0.45 * patch)
    c *= (0.05 + 0.95 * np.clip(g, 0.4, 1.5))[..., None]
    # Grietas: siguen los bordes de unas celdas torcidas, y se borran a trozos.
    rng = np.random.default_rng(91)
    seeds = rng.uniform(0, size, (110, 2))
    yy, xx = np.mgrid[:size, :size].astype(np.float32)
    yy, xx = yy + 0.018 * size * cloud(94, size, size * 0.05, 1.7), xx + 0.018 * size * cloud(95, size, size * 0.05, 1.7)
    one, two = np.full((size, size), 1e9, np.float32), np.full((size, size), 1e9, np.float32)
    for y, x in seeds:
        dy, dx = np.abs(yy - y) % size, np.abs(xx - x) % size
        d = np.hypot(np.minimum(dy, size - dy), np.minimum(dx, size - dx))
        two = np.where(d < one, one, np.minimum(two, d))
        one = np.minimum(one, d)
    crack = smoothstep(size * 0.0042, size * 0.0010, two - one) * smoothstep(-0.1, 0.7, cloud(96, size, size * 0.10, 1.6))
    c *= (1 - 0.42 * crack)[..., None]
    dots = np.zeros((size, size), np.float32)
    np.add.at(dots, (rng.integers(0, size, 1500), rng.integers(0, size, 1500)), rng.uniform(0.4, 1.0, 1500))
    dots = np.clip(ndi.gaussian_filter(dots, size / 1024 * 1.6, mode="wrap") * 14, 0, 1)
    c = mix(c * (1 - 0.35 * np.roll(dots, (2, 1), (0, 1)))[..., None], rgb(222, 208, 180), 0.7 * dots)
    straw = np.zeros((size, size), np.float32)
    for _ in range(2600):
        y, x, a, k = rng.uniform(0, size), rng.uniform(0, size), rng.uniform(0, np.pi), rng.uniform(5, 19) * size / 1024
        t = np.arange(0, k, 0.7)
        straw[(y + np.sin(a) * t).astype(int) % size, (x + np.cos(a) * t).astype(int) % size] = rng.uniform(0.3, 1)
    return np.clip(mix(c, rgb(232, 212, 164), 0.55 * ndi.gaussian_filter(straw, 0.5, mode="wrap")), 0, 1)


def grit():
    """Grano del suelo de cerca: tierra seca con piedrecitas. Solo claridad, con media 0,5."""
    a = flat(grey(load("dry_ground_rocks", TILE)), 110)
    b = flat(grey(load("coast_sand_01", TILE)), 90)
    c = flat(grey(load("rocks_ground_05", TILE)), 45)
    g = 0.5 + 0.34 * (a - 1) + 0.24 * (np.roll(b, 370, 0) - 1) + 0.16 * (np.roll(c, 190, 1) - 1)
    g = np.clip(g + 0.5 - g.mean(), 0, 1)
    T.save(np.repeat(g[..., None], 3, 2), "gravel")


def stones(rng, density, size, reach):
    """Piedras sueltas: un punto claro por piedra, y su sombra al otro lado del sol. `density` son piedras por píxel."""
    seed = (rng.random(density.shape) < density).astype(np.float32) * rng.uniform(0.55, 1.0, density.shape).astype(np.float32)
    body = np.clip(ndi.gaussian_filter(seed, size) * (2 * np.pi * size**2) * 1.25, 0, 1)
    a = np.radians(P.LIGHT["azimuth"])
    dark = ndi.shift(body, (reach * np.cos(a), -reach * np.sin(a)), order=1, mode="constant")
    return body, np.clip(dark - body, 0, 1)


def ground(version):
    """El suelo entero: caliza que asoma, tierra parda, hierba seca, y lo pisado."""
    g = T.Plane(version)
    rng = np.random.default_rng(7)
    big, mid, small, tiny = g.cloud(1, 110), g.cloud(2, 26), g.cloud(3, 6, 1.5), g.cloud(4, 1.2, 1.0)
    c = mix(paint(EARTH, g.shape), EARTH_RED, smoothstep(-0.7, 0.9, big + 0.5 * mid))
    c *= (1 + 0.07 * small + 0.05 * tiny)[..., None]

    # Dónde se pisa: plaza, caminos, orillas de los recintos y de las casas.
    tread = np.maximum(smoothstep(1.9, 0.5, g.path + 0.5 * small), 0.85 * smoothstep(0.15, 0.8, g.square + 0.25 * small))
    tread = np.maximum(tread, 0.75 * smoothstep(5.0, 1.0, g.out + 1.6 * small))
    for h in P.HOUSES:
        d = np.hypot(g.E - h["e"], g.Y - h["n"]) - h["diametro"] / 2 - 0.4
        tread = np.maximum(tread, 0.8 * smoothstep(3.4, 0.4, d + 1.3 * small))
    for at, r in ((P.QUARRY, 17), (P.PIT, 8), (P.H, 12), (P.E, 9), ((-60, -31), 7), ((-146, 59), 13)):
        tread = np.maximum(tread, 0.8 * smoothstep(r + 5, r - 2, np.hypot(g.E - at[0], g.Y - at[1]) + 3 * mid))

    # Caliza pelada: en los escalones, y a trozos en lo llano, donde la tierra es fina.
    slab = smoothstep(0.30, 0.62, 0.55 * g.cloud(5, 34, 2.1) + 0.42 * g.cloud(6, 7, 1.7) + 0.12 * small + 0.10 * big) * (1 - 0.9 * g.earth)
    bare = np.clip(np.maximum(g.rock * (0.75 + 0.35 * small), 0.85 * slab), 0, 1) * (1 - 0.65 * np.clip(g.square, 0, 1))
    crack = np.abs(g.cloud(8, 5.0, 1.5) + 0.3 * tiny)
    lime = mix(paint(rgb(222, 211, 188), g.shape), rgb(190, 179, 156), 0.5 + 0.5 * g.cloud(9, 9, 1.6))
    lime *= (0.93 + 0.10 * tiny - 0.33 * smoothstep(0.075, 0.0, crack))[..., None]
    lime = mix(lime, rgb(142, 136, 120), 0.35 * smoothstep(0.2, 0.9, g.cloud(10, 3.5, 1.4)))
    c = mix(c, lime, smoothstep(0.32, 0.66, bare))
    # Al pie de cada escalón se junta tierra oscura.
    c *= (1 - 0.22 * smoothstep(0.05, 0.45, g.hollow))[..., None]

    # Hierba seca donde hay tierra y nadie pisa.
    grass = smoothstep(-0.15, 0.55, 0.6 * mid + 0.55 * small - 0.25 * big) * smoothstep(0.45, 0.2, bare) * (1 - tread)
    c = mix(c, STRAW * (0.90 + 0.16 * tiny + 0.08 * small)[..., None], 0.62 * grass)
    c = mix(c, rgb(150, 140, 98), 0.30 * smoothstep(0.55, 0.95, small) * grass)

    dust = rgb(204, 182, 148) * (0.96 + 0.05 * small + 0.04 * tiny)[..., None]
    c = mix(c, dust, 0.62 * tread * (1 - 0.45 * smoothstep(0.3, 0.7, bare)))

    # Piedras sueltas: más junto a los muros, las casas y los escalones, y en la cantera.
    near = smoothstep(7, 0.6, g.out) + 0.9 * smoothstep(22, 9, np.hypot(g.E - P.QUARRY[0], g.Y - P.QUARRY[1])) + 0.8 * smoothstep(0.1, 0.6, g.rock)
    base = 0.0035 + 0.012 * smoothstep(-0.2, 0.9, mid) + 0.020 * near
    for size, share, reach in ((0.55, 1.0, 0.9), (0.95, 0.22, 1.5), (1.5, 0.045, 2.2)):
        body, dark = stones(rng, base * share, size, reach)
        c = mix(c * (1 - 0.42 * dark)[..., None], rgb(226, 214, 190), 0.80 * body)

    # Ceniza y tizne alrededor de los fuegos.
    for e, n in P.DATA["hogueras"]:
        d = np.hypot(g.E - e, g.Y - n) + 0.35 * small
        c = mix(c, rgb(132, 118, 102), 0.55 * smoothstep(2.4, 0.7, d))
        c = mix(c, rgb(84, 76, 70), 0.75 * smoothstep(1.0, 0.45, d))
    g.save(np.clip(c, 0, 1))
    g.mask(grass * (1 - smoothstep(0.25, 0.6, bare)), "hierba")
    g.mask(bare, "roca")


def edge(version):
    """Corte del borde: un dedo de tierra con cascajo y, debajo, bancos de caliza de grueso desigual, gastados como un barranco.

    Nada de juntas a plomo ni a distancias iguales: con ellas la roca parece una pared de sillares. Los bancos
    duros sobresalen, los blandos se hunden y las grietas van torcidas, a trozos y sin pasar de un banco a otro.
    """
    r = T.Rim(version, 4096, 512)
    rng = np.random.default_rng(12)
    tall = (P.EDGE_TOP - P.FLOOR) / r.h  # metros por fila; por columna es un cuarto de metro
    slow, mid = T.cloud(54, r.w, 1100, 2.2)[: r.h], T.cloud(55, r.w, 160, 1.9)[: r.h]
    # La misma ondulación para toda la columna: los bancos suben y bajan juntos, y cada vez se parecen menos.
    sway = 1.5 * slow[r.h // 2][None, :] + 0.35 * mid[r.h // 2][None, :]
    level = r.z + sway + 0.16 * mid + 0.05 * r.fine
    tones = [rgb(208, 190, 156), rgb(194, 172, 136), rgb(182, 164, 134), rgb(200, 176, 134), rgb(192, 178, 150)]
    c, high = np.zeros((*r.shape, 3), np.float32), np.zeros(r.shape, np.float32)
    shuts = np.broadcast_to(smoothstep(-0.15, 0.55, T.cloud(65, r.w, 190, 1.6)[7][None, :]), r.shape)
    top, k, last = P.EDGE_TOP + 4.0, 0, tones[0]
    while top > P.FLOOR - 4:
        soft = k % 2 == 1
        thick = rng.uniform(0.12, 0.45) if soft else float(np.clip(rng.lognormal(0.35, 0.62), 0.45, 4.6))
        t = (top - level) / thick
        band = (t >= 0) & (t < 1)
        tone = mix(tones[rng.integers(len(tones))], tones[rng.integers(len(tones))], float(rng.random())) * rng.uniform(0.92, 1.06)
        if soft:
            tone = mix(tone, rgb(150, 118, 82), rng.uniform(0.25, 0.7)) * 0.86
        c[band] = tone
        # Un banco duro es una panza de cantos redondeados; uno blando, una ranura.
        belly = 1 - np.abs(2 * t - 1) ** rng.uniform(5, 12)
        high = np.where(band, rng.uniform(0.05, 0.16) * t if soft else 0.42 + rng.uniform(0.15, 0.55) * belly, high)
        if soft:  # la ranura se cierra a trozos, cada una por su lado
            shut = np.roll(shuts, int(rng.integers(0, r.w)), 1)
            high = np.where(band, high + (0.55 - high) * shut, high)
            c = np.where(band[..., None], mix(c, last, 0.8 * shut), c)
        last = tone
        top, k = top - thick, k + 1
    hard = smoothstep(0.30, 0.50, high)
    # Lo que se ha ido cayendo: entrantes anchos, desconchones y grano.
    chip = T.cloud(56, r.w, 70, 1.5)[: r.h]
    high = high + 0.42 * slow + 0.34 * mid * hard + 0.20 * chip * hard + 0.07 * r.fine
    # Grietas: líneas donde un ruido pasa por cero, estirado de arriba abajo, y solo en algunos sitios.
    steep = ndi.zoom(T.cloud(57, 1024, 26, 1.7)[: 1024 // 8, :], (r.h / (1024 // 8), r.w / 1024), order=1)[: r.h, : r.w]
    crack = smoothstep(0.055, 0.0, np.abs(steep + 0.10 * r.fine)) * hard * smoothstep(0.10, 0.55, T.cloud(58, r.w, 210, 1.8)[: r.h] + 0.25 * chip)
    high -= 0.5 * crack
    c *= (0.90 + 0.16 * T.cloud(59, r.w, 120, 1.8)[: r.h] + 0.10 * chip)[..., None]
    # Chorreras de óxido y de arcilla que bajan de las ranuras, y algún banco gris de liquen.
    drip = ndi.uniform_filter1d(1 - hard, int(3.2 / tall), axis=0, origin=int(1.5 / tall)) * smoothstep(-0.1, 0.7, T.cloud(60, r.w, 34, 1.2)[r.h // 3][None, :] + 0.5 * mid)
    c = mix(c, rgb(150, 112, 74), 0.55 * np.clip(drip, 0, 1))
    c = mix(c, rgb(150, 142, 122), 0.28 * smoothstep(0.35, 0.95, T.cloud(61, r.w, 260, 1.7)[: r.h]))
    grain = np.tile(flat(grey(load("rock_surface", 1024)), 40), (1, 4))[: r.h, : r.w]
    grit = np.tile(flat(grey(load("rock_boulder_dry", 1024)), 60), (1, 4))[300 : 300 + r.h, : r.w]
    c *= (0.30 + 0.38 * grain + 0.32 * grit)[..., None]

    # Tierra: fina en casi todo, con bolsas que bajan por las grietas, y cascajo suelto donde toca la roca.
    pocket = np.clip(T.cloud(62, r.w, 150, 1.5)[r.h // 2] - 0.35, 0, 1) + 0.7 * np.clip(T.cloud(63, r.w, 46, 1.3)[r.h // 2] - 0.55, 0, 1)
    deep = 0.35 + 0.22 * r.big + 2.6 * pocket[None, :] + 0.10 * r.fine
    soil = mix(paint(rgb(142, 108, 76), r.shape), rgb(112, 84, 58), 0.5 + 0.5 * r.fine) * (0.75 + 0.25 * grit)[..., None]
    rubble = smoothstep(0.42, 0.62, T.cloud(64, r.w, 9, 1.0)[: r.h] + 0.35 * r.fine)
    loose = smoothstep(deep - 0.5, deep + 0.4, r.depth) * smoothstep(deep + 1.9, deep + 0.5, r.depth)
    c = mix(c, soil, 0.75 * loose * (1 - rubble))
    high = high * (1 - 0.7 * loose) + 0.35 * loose * rubble
    earth = smoothstep(deep + 0.10, deep - 0.10, r.depth)
    c = mix(c, mix(soil, c, 0.75 * rubble * smoothstep(0.1, 0.5, r.depth)), earth)
    high = high * (1 - earth) + (0.55 + 0.20 * rubble) * earth

    # El relieve, pintado: canto de arriba claro, panza en sombra, y las ranuras y grietas oscuras.
    lean = np.gradient(ndi.gaussian_filter(high, (0.8, 0.8)), tall, axis=0)  # hacia abajo
    side = np.gradient(ndi.gaussian_filter(high, (0.8, 0.8)), 2 * np.pi * P.RADIUS / r.w, axis=1)
    c *= (1 + 0.13 * np.clip(lean, -1.6, 1.2) + 0.13 * np.clip(side, -1.2, 1.2))[..., None]
    for size, much in ((3, 0.38), (9, 0.42), (26, 0.40)):
        c *= (1 - much * np.clip(ndi.gaussian_filter(high, (size, size * 0.7)) - high, 0, 0.9))[..., None]
    c *= (1 - 0.35 * smoothstep(4, 40, r.depth))[..., None]
    c *= 0.60 / max(float(grey(c[r.depth > 1]).mean()) / 0.86, 1e-3)
    T.save(np.clip(c, 0, 1).astype(np.float32), "edge")


JOBS = {
    "caliza": lambda: T.save(limestone(), "caliza"), "muro": lambda: T.save(rubble(), "muro"), "barro": lambda: T.save(plaster(), "barro"),
    "rock": lambda: T.rock(tone=rgb(210, 194, 164), beds=0.09), "gravel": grit, "waves": T.waves,
    "ground": lambda: [ground(name) for name in P.VERSIONS], "edge": lambda: [edge(name) for name in P.VERSIONS],
}

if __name__ == "__main__":  # sin nombres pinta todo; con nombres, solo esas imágenes
    for job in sys.argv[1:] or JOBS:
        JOBS[job]()
