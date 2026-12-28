"""Pinta el suelo mojado, la sílice, las imágenes que se repiten y el corte del borde.

    .venv/bin/python -I blender/columnas/textures.py [ground] [tiles] [edge]
"""

import sys
from math import pi
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(next(p for p in HERE.parents if (p / "comun").is_dir()))]
import plan as P  # noqa: E402
from comun import textures as T  # noqa: E402
from comun.textures import cloud, flat, grey, load, mix, paint, rgb, smoothstep as ss  # noqa: E402

VERSION = next(iter(P.VERSIONS))
SIZE = 4096  # el suelo: 2 centímetros por punto


def straight(c):
    """De los valores de una imagen a luz de verdad."""
    c = np.clip(np.asarray(c, np.float32), 0, 1)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def coded(c):
    """Y al revés."""
    c = np.clip(np.asarray(c, np.float32), 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def even(c, level=0.34):
    """Deja una imagen con la misma claridad media en los tres colores: así el tono lo pone cada parche."""
    c = straight(c)
    return coded(c / c.reshape(-1, 3).mean(0) * level)


# --- Imágenes que se repiten --------------------------------------------------------------------
def streaks(seed, size, scale, long, slope=1.8):
    """Ruido estirado hacia arriba `long` veces, que se repite sin costura."""
    rng = np.random.default_rng(seed)
    fx, fy = np.meshgrid(np.fft.fftfreq(size), np.fft.fftfreq(size))
    f = np.hypot(fx, fy * long)
    p = 1 / np.maximum(f, 1 / scale) ** slope
    p[0, 0] = 0
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((size, size))) * p).real
    return np.clip(a / a.std() / 2.2, -1.4, 1.4).astype(np.float32)


def bend(a, seed, scale, push, slope=2.0):
    """Tuerce una imagen que se repite, para que las líneas no salgan rectas. Con más `slope`, curvas más suaves."""
    n = a.shape[0]
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    at = [y + push * cloud(seed, n, scale, slope), x + push * cloud(seed + 1, n, scale, slope)]
    if a.ndim == 2:
        return ndi.map_coordinates(a, at, order=1, mode="grid-wrap")
    return np.dstack([ndi.map_coordinates(a[..., k], at, order=1, mode="grid-wrap") for k in range(3)])


def seamless(a, edge=0.18):
    """Vuelve repetible un recorte: funde cada borde con el del lado contrario."""
    n = a.shape[0]
    k = int(n * edge)
    for axis in (0, 1):
        b = np.roll(a, n // 2, axis)
        t = np.abs(np.arange(n) - (n - 1) / 2) / (n / 2)
        w = ss(1 - 2 * edge, 1 - edge * 0.4, t).reshape((-1, 1, 1) if axis == 0 else (1, -1, 1))
        a = a * (1 - w) + b * w
    return a.astype(np.float32), k


def column():
    """Piel de las columnas: fieltro de fibras a lo largo, arrugas finas cruzadas, poros, costras y algún surco.

    Las fibras, las crestas y las arrugas están publicadas; las costras redondas y los poros son nuestros. El tono es
    casi neutro: el color lo pone cada tronco.
    """
    n = 1024
    sway = lambda a: bend(a, 211, 330, 20, 3.4)  # noqa: E731  (todas las fibras se tuercen juntas)
    c = mix(paint(rgb(206, 194, 172), (n, n)), rgb(178, 164, 142), ss(-1.0, 1.2, cloud(201, n, 170, 2.6)))
    c = mix(c, rgb(222, 214, 198), 0.4 * ss(0.0, 1.2, sway(streaks(205, n, 150, 2.2, 2.6))))
    # Fieltro: fibras a lo largo, no todas a la vez, sobre un grano de lana apretada.
    some = 0.35 + 0.65 * ss(-0.6, 0.7, cloud(207, n, 150, 2.6))
    c *= (1 + 0.045 * sway(streaks(209, n, 60, 6, 2.2)) + 0.085 * some * sway(streaks(213, n, 8, 11, 1.2)) + 0.085 * cloud(215, n, 9, 1.5) + 0.05 * cloud(216, n, 3, 0.8))[..., None]
    # Surcos poco hondos donde se juntan dos haces: una sombra suave y el canto claro al lado.
    s = sway(streaks(221, n, 130, 7, 3.0))
    some = ss(-0.2, 0.9, sway(streaks(226, n, 200, 2.2, 2.6)))
    line, lip = np.exp(-((s / 0.055) ** 2)) * some, np.exp(-(((np.abs(s) - 0.15) / 0.08) ** 2)) * some
    c = mix(c * (1 + 0.05 * lip)[..., None], c * np.array([0.46, 0.38, 0.33], np.float32), 0.74 * line)
    # Arrugas cruzadas, de un centímetro y pico, en manchas.
    fold = bend(streaks(225, n, 11, 5.0, 1.9).T, 227, 90, 7, 2.8)
    c *= (1 - 0.17 * np.exp(-((fold / 0.16) ** 2)) * ss(-0.1, 1.0, cloud(229, n, 170, 2.6)))[..., None]
    rng = np.random.default_rng(233)

    def stamp(count, sizes, make, where=None):
        """Repite un dibujo redondo por la piel, sin costura. `make(q, giro)` da color y cuánto tapa, según la distancia al borde."""
        nonlocal c
        for _ in range(count):
            i, j, r = *rng.integers(0, n, 2), rng.uniform(*sizes) * n / P.TILES["column"]
            if where is not None and rng.random() > where[i, j]:
                continue
            m = int(r * 1.5) + 2
            yy, xx = np.mgrid[-m:m + 1, -m:m + 1].astype(np.float32)
            t = np.arctan2(yy, xx)
            f = rng.uniform(0, 2 * pi, 4)
            wob = 1 + 0.13 * np.sin(3 * t + f[0]) + 0.09 * np.sin(5 * t + f[1]) + 0.06 * np.sin(9 * t + f[2]) + 0.04 * np.sin(17 * t + f[3])
            at = np.ix_((i + np.arange(-m, m + 1)) % n, (j + np.arange(-m, m + 1)) % n)
            tone, w = make(np.hypot(yy / 1.25, xx) / (r * wob))
            c[at] = c[at] * (1 - w[..., None]) + tone * w[..., None]

    # Costras redondas como las de un liquen: claras en el borde, con la orilla del centro ya gastada.
    tones = [rgb(226, 220, 200), rgb(188, 192, 164), rgb(214, 186, 132), rgb(150, 144, 124)]

    def rosette(q):
        tone = tones[rng.choice(4, p=[0.34, 0.30, 0.16, 0.20])]
        rings = 0.90 + 0.10 * np.cos(q * rng.uniform(12, 22))
        return tone * rings[..., None], rng.uniform(0.30, 0.62) * ss(1.0, 0.93, q) * (0.30 + 0.70 * ss(0.25, 0.75, q))

    stamp(230, (0.010, 0.050), rosette, ss(-0.5, 0.6, cloud(236, n, 260, 2.6)))
    # Poros: hoyitos oscuros con el labio claro, en grupos.
    stamp(5200, (0.0022, 0.0046), lambda q: (np.where((q < 0.8)[..., None], rgb(66, 50, 38), rgb(216, 206, 186)), 0.70 * ss(0.8, 0.5, q) + 0.22 * ss(1.35, 1.0, q) * ss(0.8, 1.0, q)),
          ss(0.15, 0.95, cloud(238, n, 120, 2.4)))
    T.save(np.clip(c, 0, 1), "column")


def inner():
    """Corte de un tronco: anillos sin orden de estaciones, grietas que salen del centro y manchas."""
    n = 640
    m = P.TILES["inner"]
    y, x = (np.mgrid[0:n, 0:n] - (n - 1) / 2) / n * m
    a = np.arctan2(y, x)
    wob = 0.004 * np.sin(3 * a + 1) + 0.0025 * np.sin(7 * a) + 0.0016 * cloud(151, n, 70)
    r = np.hypot(x * 1.04, y) + wob
    rng = np.random.default_rng(5)
    edges = np.cumsum(rng.uniform(0.0022, 0.0062, 60))
    k = np.searchsorted(edges, r)
    tone = rng.uniform(0, 1, 62)[k]
    lo, hi = np.r_[0, edges][k], np.r_[edges, 1][k]
    u = np.clip((r - lo) / np.maximum(hi - lo, 1e-4), 0, 1)
    c = mix(paint(rgb(170, 140, 106), (n, n)), rgb(126, 98, 72), tone)
    c = mix(c, rgb(74, 54, 40), 0.72 * ss(0.72, 0.97, u) * (0.45 + 0.55 * rng.uniform(0, 1, 62)[k]))
    c *= (1 + 0.12 * cloud(152, n, 5, 1.0) + 0.08 * cloud(153, n, 50))[..., None]
    spots = ss(0.72, 0.95, cloud(154, n, 9, 1.4))
    c = mix(c, rgb(198, 172, 136), 0.35 * spots)
    for b, near, far in ((0.7, 0.012, 0.085), (2.9, 0.030, 0.118), (4.6, 0.020, 0.070)):  # rajas del secado
        d = np.abs(((a - b - 0.05 * np.sin(r * 70 + b) + pi) % (2 * pi)) - pi) * r
        c = mix(c, rgb(52, 38, 30), 0.8 * ss(0.0009, 0.0003, d) * ss(far, far * 0.6, r) * ss(near, near + 0.01, r))
    T.save(c, "inner")


def grains(n, metres, sizes, colors, seed):
    """Arena vista de muy cerca: granos redondeados de varios tamaños y colores, que se repiten sin costura."""
    rng = np.random.default_rng(seed)
    out, high = np.zeros((n, n, 3), np.float32), np.zeros((n, n), np.float32)
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n * metres
    out[:] = colors[0] * 0.35
    for size, share in sizes:
        count = int(share * metres**2 / (0.6 * size) ** 2)
        p = rng.uniform(0, metres, (count, 2))
        wrap = np.vstack([p + [i * metres, j * metres] for i in (-1, 0, 1) for j in (-1, 0, 1)])
        dist, at = cKDTree(wrap).query(np.c_[y.ravel(), x.ravel()], workers=-1)
        who = (at % count).reshape(n, n)
        big = rng.uniform(0.55, 1.0, count)[who] * size / 2
        q = dist.reshape(n, n) / big * (1 + 0.16 * cloud(seed + 3, n, size / metres * n * 0.7))
        dome = np.sqrt(np.clip(1 - q * q, 0, 1))
        tone = colors[rng.integers(0, len(colors), count)] * rng.uniform(0.72, 1.18, (count, 1))
        w = ss(1.0, 0.86, q)
        out = mix(out, tone[who].astype(np.float32) * (0.50 + 0.55 * dome)[..., None], w)
        high = np.maximum(high, dome * w)
    return out, high


def raking(high, slope):
    """Luz de sol muy bajo sobre un relieve diminuto: 1 es suelo llano. `high` va en puntos de imagen."""
    q = P.VERSIONS["evidencia"]["LIGHT"]
    way, up = np.radians(q["azimuth"]), np.radians(q["height"])
    gx = (np.roll(high, -1, 1) - np.roll(high, 1, 1)) / 2 * slope
    gy = (np.roll(high, 1, 0) - np.roll(high, -1, 0)) / 2 * slope  # el norte está arriba
    n = np.sqrt(gx * gx + gy * gy + 1)
    sun = np.clip((-gx * np.sin(way) * np.cos(up) - gy * np.cos(way) * np.cos(up) + np.sin(up)) / n, 0, None) / np.sin(up)
    return 0.45 / n + 0.55 * np.clip(sun, 0, 2.2)


def soil():
    """Barro negro de restos podridos, visto a un palmo: grumos, granos de arena, hilos, esporas y trozos de tallo. 9 centímetros."""
    n = 768
    mm = n / P.TILES["soil"] / 1000
    rng = np.random.default_rng(9)
    # Relieve en puntos de imagen: grumos de 1 a 4 milímetros sobre un suelo desigual.
    crumbs = np.zeros((n, n), np.float32)
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    x, y = x + 5 * cloud(163, n, 26, 1.8), y + 5 * cloud(164, n, 26, 1.8)
    for size, share in ((4.2, 0.7), (2.2, 0.9), (1.1, 0.9)):
        size *= mm
        count = int(share * n * n / (0.62 * size) ** 2)
        p = rng.uniform(0, n, (count, 2))
        wrap = np.vstack([p + [i * n, j * n] for i in (-1, 0, 1) for j in (-1, 0, 1)])
        dist, at = cKDTree(wrap).query(np.c_[y.ravel(), x.ravel()], workers=-1)
        big = rng.uniform(0.5, 1.0, count)[(at % count).reshape(n, n)] * size / 2
        q = dist.reshape(n, n) / big
        crumbs = np.maximum(crumbs, np.sqrt(np.clip(1 - q * q, 0, 1)) * big * 0.75)
    high = crumbs + 9 * cloud(165, n, 260, 2.4) + 1.1 * cloud(166, n, 14, 1.6)
    c = mix(paint(rgb(98, 78, 58), (n, n)), rgb(60, 50, 40), ss(-0.6, 0.8, cloud(167, n, 90)))
    c *= (0.62 + 0.38 * np.clip(crumbs / (1.0 * mm), 0, 1))[..., None] * (1 + 0.10 * cloud(168, n, 5, 1.0))[..., None]
    # Película verde de cianobacterias: tapa los grumos y brilla menos.
    film = ss(0.10, 0.75, cloud(161, n, 190, 2.4) + 0.25 * cloud(169, n, 22))
    c = mix(c, rgb(74, 88, 44) * (1 + 0.16 * cloud(170, n, 9))[..., None], 0.72 * film)
    high *= 1 - 0.45 * film
    # Granos de arena sueltos, algunos casi transparentes.
    tones = [rgb(196, 184, 160), rgb(168, 146, 116), rgb(214, 208, 194), rgb(150, 112, 84), rgb(96, 84, 72)]
    for _ in range(420):
        i, j, r = *rng.integers(0, n, 2), rng.uniform(0.16, 0.48) * mm
        m = int(r * 1.4) + 2
        yy, xx = np.mgrid[-m:m + 1, -m:m + 1].astype(np.float32)
        a = np.arctan2(yy, xx)
        q = np.hypot(yy, xx) / r * (1 + 0.12 * np.sin(3 * a + rng.uniform(0, 6)) + 0.09 * np.sin(5 * a + rng.uniform(0, 6)))
        at = np.ix_((i + np.arange(-m, m + 1)) % n, (j + np.arange(-m, m + 1)) % n)
        w = ss(1.0, 0.82, q)
        c[at] = mix(c[at], tones[rng.integers(5)] * rng.uniform(0.8, 1.1), w)
        high[at] = high[at] * (1 - w) + (high[i, j] + 0.8 * r * np.sqrt(np.clip(1 - q * q, 0, 1))) * w
    c *= raking(ndi.gaussian_filter(high, 0.7, mode="wrap"), 0.55)[..., None]
    # Trozos de tallo, cada uno con su sombra, sus fibras y su brillo a un lado; después, hilos finos y esporas.
    s = 2
    im = Image.fromarray((np.clip(c / 1.6, 0, 1) * 255).astype(np.uint8)).resize((n * s, n * s), Image.BICUBIC)

    def line(long, wide, tone, coats, curl):
        x, y, t, b = *rng.uniform(0, n, 2), rng.uniform(0, 2 * pi), rng.normal(0, curl)
        u = np.linspace(0, 1, 12)
        a = t + b * u + 0.3 * curl * np.sin(u * rng.uniform(3, 9))
        path = np.c_[x + np.cumsum(np.cos(a)) * long / 12, y + np.cumsum(np.sin(a)) * long / 12]
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                q = path + [ox, oy]
                lo, hi = q.min(0) - 30, q.max(0) + 30
                box = (int(max(lo[0], 0)) * s, int(max(lo[1], 0)) * s, int(min(hi[0], n)) * s, int(min(hi[1], n)) * s)
                if box[2] <= box[0] or box[3] <= box[1]:
                    continue
                for shift, size, shade, blur, alpha in coats:
                    m = Image.new("L", (box[2] - box[0], box[3] - box[1]))
                    ImageDraw.Draw(m).line([((px + shift[0] * wide) * s - box[0], (py + shift[1] * wide) * s - box[1]) for px, py in q], int(255 * alpha), max(1, int(wide * size * s)), joint="curve")
                    im.paste(tuple(int(v) for v in np.clip(tone * shade / 1.6, 0, 255)), box[:2], m.filter(ImageFilter.GaussianBlur(blur * s)))

    body = (((-0.55, 0.20), 1.2, 0.16, 2.2, 0.70), ((0, 0), 1.0, 0.58, 0.5, 0.96), ((0.12, -0.04), 0.66, 1.0, 0.8, 0.9), ((0.24, -0.08), 0.16, 1.7, 0.7, 0.75))
    for _ in range(32):
        tone = np.array([(134, 104, 66), (92, 70, 46), (154, 126, 82), (74, 60, 42), (112, 108, 60)][rng.integers(5)]) * rng.uniform(0.85, 1.15)
        line(rng.uniform(2.5, 13) * mm, rng.uniform(0.35, 1.25) * mm, tone, body, 0.35)
    for _ in range(140):
        line(rng.uniform(3, 16) * mm, rng.uniform(0.05, 0.12) * mm, np.array([(196, 182, 150), (120, 92, 62), (226, 218, 198)][rng.integers(3)]), (((-1.2, 0.5), 1.4, 0.2, 0.7, 0.4), ((0, 0), 1.0, 1.15, 0.2, 0.75)), 1.6)
    c = np.asarray(im.resize((n, n), Image.LANCZOS), np.float32) / 255 * 1.6
    spore = np.zeros((n, n), np.float32)
    spore[tuple(rng.integers(0, n, (2, 600)))] = 1
    c = mix(c, rgb(196, 112, 48), np.clip(ndi.gaussian_filter(spore, 0.75, mode="wrap") * 3.6, 0, 0.85))
    T.save(even(np.clip(c, 0, 1)), "soil")


def grit():
    """Arena y limo de la orilla de la charca, para mirarla a dos centímetros."""
    n = 640
    colors = np.array([rgb(142, 122, 96), rgb(166, 146, 118), rgb(112, 92, 70), rgb(190, 178, 156), rgb(92, 78, 62), rgb(158, 116, 84), rgb(204, 198, 184)])
    c, high = grains(n, P.TILES["grit"], [(0.0017, 0.55), (0.0010, 0.95), (0.00055, 1.0), (0.00028, 0.8)], colors, 171)
    mm = n / P.TILES["grit"] / 1000
    c = c * raking(ndi.gaussian_filter(high * 0.16 * mm, 1.6, mode="wrap"), 1.0)[..., None] * (1 + 0.05 * cloud(173, n, 4, 1.0))[..., None]
    slime = ss(0.0, 0.8, cloud(172, n, 220)) * (1 - 0.75 * high)
    c = mix(c, rgb(92, 104, 54), 0.30 * slime)
    T.save(even(np.clip(ndi.gaussian_filter(c, (0.8, 0.8, 0)), 0, 1)), "grit")


def chert():
    """El trozo de Rhynie, cortado: tejido pardo claro con manchas oscuras de 0,2 a 0,6 milímetros (Loron y otros, 2026)
    dentro de su roca de sílice gris. Solo el trozo mide lo publicado, 6,9 por 5,6 centímetros; la roca es nuestra."""
    n = 1024
    tile = P.TILES["chert"]
    rng = np.random.default_rng(12)
    y, x = np.mgrid[0:n, 0:n] / n * tile
    c = mix(paint(rgb(172, 134, 94), (n, n)), rgb(134, 98, 66), ss(-0.6, 0.8, cloud(181, n, 150)))
    c = mix(c, rgb(196, 166, 126), 0.6 * ss(0.3, 1.0, cloud(182, n, 60)))
    count = 11000
    p, size = rng.uniform(0, tile, (count, 2)), rng.uniform(0.0001, 0.0003, count)
    dist, at = cKDTree(p).query(np.c_[y.ravel(), x.ravel()], k=1, workers=-1)
    c = mix(c, rgb(58, 38, 28), 0.88 * ss(1.15, 0.7, (dist / size[at]).reshape(n, n)))
    # La roca: sílice gris y crema, algo nublada, con tallos cortados de través y vetas blancas.
    stone = mix(paint(rgb(126, 126, 122), (n, n)), rgb(86, 90, 94), ss(-0.5, 0.7, cloud(186, n, 170, 2.6)))
    stone = mix(stone, rgb(176, 166, 146), 0.7 * ss(0.15, 1.0, cloud(187, n, 110, 2.4)))
    for _ in range(46):  # tallos de planta, de 2 a 5 milímetros
        a, b, r = *rng.uniform(0, tile, 2), rng.uniform(0.0010, 0.0026)
        d = np.hypot((x - a + tile / 2) % tile - tile / 2, ((y - b + tile / 2) % tile - tile / 2) * rng.uniform(0.8, 1.25)) / r
        stone = mix(stone, rgb(94, 72, 50), 0.75 * ss(1.0, 0.86, d))
        stone = mix(stone, rgb(178, 160, 128), 0.75 * ss(0.84, 0.70, d))
        stone = mix(stone, rgb(70, 52, 38), 0.8 * ss(0.26, 0.16, d))
    u, v = (x - tile / 2) / 0.0345, (y - tile / 2) / 0.0280
    edge_ = np.hypot(u, v) * (1 + 0.07 * cloud(188, n, 210, 2.6) + 0.02 * cloud(189, n, 40))
    c = mix(stone, c, ss(1.0, 0.985, edge_))
    c = mix(c, rgb(66, 46, 34), 0.7 * ss(0.030, 0.008, np.abs(edge_ - 0.985)))
    vein = np.abs(bend(cloud(183, n, 230, 2.6), 184, 120, 12))
    c = mix(c, rgb(206, 200, 188), 0.65 * ss(0.012, 0.004, vein))
    T.save(c * (1 + 0.05 * cloud(185, n, 5, 1.0))[..., None], "chert")


def gravel():
    """Grano fino del suelo, solo en claridad: barro, arenilla y alguna fibra. Cubre 90 centímetros."""
    n = T.TILE
    mud = flat(grey(load("brown_mud_02", n)), 60)
    sand = flat(grey(load("low_tide_rocks", n)), 40)
    beach = flat(grey(load("damp_beach_sand", n)), 90)
    g = 0.5 + 0.40 * (mud - 1) + 0.16 * (sand - 1) + 0.25 * (beach - 1)
    fiber = np.zeros((n, n), np.float32)
    rng = np.random.default_rng(33)
    m = Image.new("L", (n, n))
    for _ in range(420):
        x, y, t, long = *rng.uniform(0, n, 2), rng.uniform(0, 2 * pi), rng.uniform(14, 90)
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                ImageDraw.Draw(m).line([(x + ox, y + oy), (x + ox + long * np.cos(t), y + oy + long * np.sin(t))], int(rng.uniform(60, 255)), int(rng.integers(1, 4)))
    fiber = np.asarray(m.filter(ImageFilter.GaussianBlur(0.7)), np.float32) / 255
    g += 0.10 * fiber * np.sign(cloud(34, n, 30)) - 0.02
    g = np.clip(g + 0.5 - g.mean(), 0.06, 1)
    T.save(np.repeat(g[..., None].astype(np.float32), 3, 2), "gravel")


def rock():
    """Pared de orillas y escalones: barro oscuro y mojado, en láminas finas."""
    n = T.TILE
    a = grey(load("brown_mud_02", n))
    y = np.mgrid[0:n, 0:n][0].astype(np.float32)
    layer = 0.5 + 0.5 * np.sin(2 * pi * (y / n * 34 + 0.7 * cloud(41, n, 420, 2.4)))
    c = mix(paint(rgb(88, 72, 54), (n, n)), rgb(58, 50, 40), 0.60 * layer * ss(-0.5, 0.8, cloud(42, n, 200)))
    c = mix(c, rgb(104, 84, 58), 0.30 * ss(0.0, 1.2, cloud(43, n, 260)))
    T.save(c * (0.45 + 0.55 * flat(a, 90))[..., None], "rock")


# --- El suelo visto desde arriba -----------------------------------------------------------------
def strokes(n, spots, long, wide, seed, value=(120, 255)):
    """Briznas: rayitas sueltas en los sitios dados (fila, columna). Devuelve cuánto tapan."""
    rng = np.random.default_rng(seed)
    m = Image.new("L", (n, n))
    draw = ImageDraw.Draw(m)
    for i, j in spots:
        t, d, b = rng.uniform(0, pi), rng.uniform(*long) / 2, rng.normal(0, 0.10)
        a = [(j - d * np.cos(t - b), i - d * np.sin(t - b)), (j, i), (j + d * np.cos(t + b), i + d * np.sin(t + b))]
        draw.line(a, int(rng.uniform(*value)), int(rng.integers(wide[0], wide[1] + 1)), joint="curve")
    return np.asarray(m, np.float32) / 255


def sprinkle(where, count, seed):
    """Puntos al azar, más seguidos donde `where` vale más."""
    rng = np.random.default_rng(seed)
    n = where.shape[0]
    p = rng.integers(0, n, (count * 4, 2))
    return p[rng.random(len(p)) < where[p[:, 0], p[:, 1]]][:count]


def ground(size=SIZE):
    g = T.Plane(VERSION, size)
    n, px = g.size, g.px

    def tile(name, metres, seed=0, kind="color", turn=0.0, warp=0.0):
        """Un material a su tamaño real, repetido por todo el suelo."""
        k = max(8, int(round(metres / px)))
        a = load(name, k, kind)
        c, s = np.cos(turn), np.sin(turn)
        e, y = (g.E * c - g.Y * s) / px, (g.E * s + g.Y * c) / px
        if warp:
            e, y = e + warp / px * g.cloud(seed + 1, 9), y + warp / px * g.cloud(seed + 2, 9)
        if kind == "height":
            return ndi.map_coordinates(grey(a), [y % k, e % k], order=1, mode="grid-wrap")
        return np.dstack([ndi.map_coordinates(a[..., i], [y % k, e % k], order=1, mode="grid-wrap") for i in range(3)])

    big, mid, small, tiny = g.cloud(1, 14), g.cloud(2, 3.2), g.cloud(3, 0.8), g.cloud(4, 0.22, 1.4)
    damp = np.maximum(g.damp, 0)
    land = ss(-0.02, 0.02, g.damp)
    high = ss(0.0, 0.045, -g.hollow)  # montecillos
    # Cuánto moja: junto al agua, en la hondonada y donde el suelo queda bajo.
    moist = np.clip(0.55 + 0.50 * np.exp(-damp / 0.8) + 0.45 * g.swale + 0.20 * big + 0.16 * mid - 0.40 * high - 0.05 * ss(4, 12, damp), 0, 1)
    print("humedad", round(float(moist.mean()), 2))

    # Barro: casi negro donde está empapado, pardo donde escurre y con óxido por donde sale agua.
    mud = tile("brown_mud_02", 1.31, 11, turn=0.4, warp=0.5)
    mud2 = tile("brown_mud_02", 3.7, 12, turn=2.0, warp=1.2)
    mud = mud * 0.55 + mud2 * 0.45
    mud /= mud.reshape(-1, 3).mean(0)
    dry = mix(paint(rgb(124, 100, 76), g.shape), rgb(104, 78, 60), ss(-0.4, 0.8, g.cloud(5, 11)))
    wet_ = mix(paint(rgb(60, 50, 42), g.shape), rgb(44, 42, 40), ss(-0.5, 0.7, g.cloud(6, 4)))
    wet_ = mix(wet_, rgb(98, 58, 36), 0.7 * ss(0.35, 0.9, g.cloud(10, 2.1) + 0.3 * small))
    c = mix(dry, wet_, ss(0.10, 0.62, moist + 0.10 * small)) * (0.30 + 0.70 * mud)

    # Plantas: dónde crece cada una. Se reparten antes que los tapetes, que ocupan los claros.
    fields = stands(g, moist, big, mid, small)
    cover = np.clip(sum(fields.values()), 0, 1)

    # Tapetes de microbios en los claros mojados: manchas de uno a cuatro metros con la orilla seca y clara, el
    # color fuerte dentro y el centro, casi negro. En cada zona manda un color.
    skin = tile("ground083", 1.9, 13, "height", turn=0.9, warp=0.6)
    skin = skin / skin.mean()
    depth = g.cloud(70, 2.4, 3.0) + 0.16 * g.cloud(71, 0.5, 2.4) + 0.05 * tiny + 0.55 * (moist - 0.50) - 0.02
    film = ss(0.00, 0.035, depth) * land * (1 - ss(0.15, 0.45, cover)) * (1 - 0.8 * ss(0.34, 0.12, g.damp + 0.12 * small) * ss(0.6, 0.9, g.shore))
    kinds = ((rgb(88, 52, 50), rgb(136, 98, 78)), (rgb(42, 48, 42), rgb(92, 94, 64)), (rgb(136, 90, 44), rgb(170, 132, 80)), (rgb(74, 80, 36), rgb(122, 118, 62)))
    rule = np.stack([g.cloud(80 + k, 5.5, 3.0) + 0.10 * small + s for k, s in enumerate((-0.06, 0.10, -0.04, 0.12))])
    rule = np.exp(16 * (rule - rule.max(0)))
    rule /= rule.sum(0)
    inner, rim = (sum(rule[k][..., None] * kinds[k][q] for k in range(4)) for q in (0, 1))
    shade = mix(rim, inner, ss(0.03, 0.13, depth))
    shade = mix(shade, shade * 0.45, 0.8 * ss(0.30, 0.55, depth + 0.10 * small))
    rings = 0.5 + 0.5 * np.sin(depth * 70 + 2.5 * small)  # crece y se seca a tandas: queda en ondas
    shade = shade * (0.86 + 0.24 * rings * ss(0.30, 0.10, depth))[..., None] * (1 + 0.10 * g.cloud(72, 0.35, 1.6))[..., None]
    c = mix(c, shade * (0.40 + 0.60 * skin)[..., None] * (0.70 + 0.30 * mud), 0.90 * film)

    # El verde pintado es la mata vista desde arriba y su sombra.
    under = mix(paint(rgb(50, 42, 30), g.shape), rgb(78, 60, 40), ss(-0.4, 0.6, small + tiny))
    c = mix(c, under * (0.40 + 0.60 * mud), 0.90 * ss(0.05, 0.6, cover + 0.25 * tiny * (cover > 0.02)))
    tints = {"rhynia": rgb(98, 100, 38), "aglao": rgb(78, 92, 48), "horneo": rgb(126, 110, 44), "astero": rgb(52, 72, 36), "nothia": rgb(116, 78, 44)}
    knots = 0.16 + 0.84 * ss(-0.55, 0.75, g.cloud(35, 0.13, 1.2) + 0.55 * tiny + 0.45 * small)
    for name, where in fields.items():
        c = mix(c, tints[name] * (1 + 0.20 * mid)[..., None], 0.62 * where * knots)
    # Briznas caídas y tallos vistos desde arriba: lo que quita la cara de mancha lisa.
    spots = sprinkle(np.clip(0.18 + cover, 0, 1) * land * ss(0.5, 0.2, g.crust) * ss(0.04, 0.12, g.z), 100000, 31)
    c = mix(c, rgb(138, 104, 66), 0.42 * strokes(n, spots[:40000], (2, 8), (1, 1), 32))
    c = mix(c, rgb(40, 32, 24), 0.46 * strokes(n, spots[40000:70000], (2, 7), (1, 1), 33))
    c = mix(c, rgb(124, 122, 54), 0.40 * strokes(n, spots[70000:], (2, 5), (1, 1), 34) * ss(0.1, 0.5, cover))

    # Río: arena con ondas de corriente, más clara donde está seca.
    sand = tile("damp_beach_sand", 2.0, 15)
    sand /= sand.reshape(-1, 3).mean(0)
    ripple = tile("ground061", 1.6, 16, "height", turn=-1.05, warp=0.35)
    ripple = (ripple - ndi.gaussian_filter(ripple, 6)) / 0.10
    pebble = tile("low_tide_rocks", 2.17, 17)
    pebble /= pebble.reshape(-1, 3).mean(0)
    # `bar` es 1 en el borde de la barra de arena; la playa es la franja baja de las orillas.
    island = ss(1.5, 1.15, g.bar)
    bank = np.maximum(ss(0.9, 0.1, g.shore + 0.75 * mid + 0.25 * small) * ss(0.40, 0.16, g.z), ss(0.25, -0.1, g.shore))
    beach = np.maximum(island, bank)
    low = ss(0.10, 0.015, g.z)
    s = mix(paint(rgb(118, 98, 74), g.shape), rgb(168, 144, 108), island * ss(0.02, 0.10, g.z))
    s = mix(s, rgb(84, 70, 52), np.clip(low + 0.25 * mid * (1 - island), 0, 1))
    s = s * (0.45 + 0.35 * sand + 0.20 * pebble) * (1 + 0.16 * np.clip(ripple, -1.2, 1.2) * ss(-0.4, 0.5, g.cloud(18, 5)))[..., None]
    stones = ss(0.35, 0.8, g.cloud(19, 4.5) + 0.3 * small)
    s = mix(s, pebble * rgb(112, 98, 82), 0.75 * stones)
    c = mix(c, s, beach)
    # Marcas que deja el agua al bajar: dos o tres líneas finas de limo y briznas, rotas y desiguales.
    for at, tall in ((0.055, 0.006), (0.095, 0.008), (0.150, 0.010)):
        line = ss(tall, tall * 0.3, np.abs(g.z - at - 0.016 * mid - 0.010 * small)) * ss(-0.1, 0.5, g.cloud(26 + int(at * 100), 2.4) + 0.4 * small)
        c = mix(c, rgb(66, 54, 38), 0.55 * line * beach * ss(0.0, 0.1, g.shore))
    c = mix(c, rgb(80, 74, 52) * (0.6 + 0.4 * sand), 0.65 * ss(-0.05, -0.36, g.z) * ss(0.0, -0.6, g.shore))

    # Charca fría: limo oscuro y algas en el fondo.
    inside = ss(1.03, 0.97, g.pond)
    floor_ = mix(paint(rgb(104, 92, 60), g.shape), rgb(58, 74, 32), ss(-0.25, 0.45, g.cloud(20, 1.3) + 0.4 * tiny))
    shelf = ss(0.65, 0.20, np.hypot(g.E - P.SHRIMP[0], g.Y - P.SHRIMP[1]) + 0.10 * small)
    floor_ = mix(floor_, mix(paint(rgb(168, 146, 106), g.shape), rgb(122, 104, 70), ss(-0.6, 0.6, tiny)), 0.85 * shelf)
    c = mix(c, floor_ * (0.5 + 0.5 * mud), inside)

    # Sílice: gris claro y crema, con los labios algo más blancos y barro fino en los rellanos.
    vein = tile("rock021", 1.7, 21, turn=1.1, warp=0.4)
    vein = vein / vein.reshape(-1, 3).mean(0)
    a = np.arctan2(g.Y - P.SPRING["at"][1], g.E - P.SPRING["at"][0])
    white = mix(paint(rgb(168, 156, 136), g.shape), rgb(136, 122, 102), ss(-0.6, 0.7, mid + 0.5 * small))
    white = mix(white, rgb(126, 124, 118), 0.60 * ss(0.0, 0.8, g.cloud(22, 2.2)))
    white *= (0.50 + 0.50 * vein)
    white = mix(white, rgb(206, 198, 182), 0.55 * ss(0.003, 0.018, -g.hollow))
    white = mix(white, rgb(112, 96, 76), 0.50 * ss(0.004, 0.022, g.hollow))
    # Por donde resbala el agua tibia: lenguas de tapete que bajan desde el labio, amarillas, naranjas y al final pardas.
    lane = np.zeros(g.shape, np.float32)
    for b, wide, far in ((-0.62, 0.20, 12.0), (0.55, 0.11, 8.5), (1.9, 0.16, 9.5), (2.75, 0.09, 7.4), (3.9, 0.15, 10.2), (4.75, 0.10, 8.8), (5.35, 0.07, 7.0)):
        off = np.abs((a - b - 0.10 * g.cloud(40 + int(b * 9), 3.0) - 0.05 * small + pi) % (2 * pi) - pi)
        lane = np.maximum(lane, ss(wide * 1.25, wide * 0.5, off * (0.75 + 0.05 * g.rho) + 0.05 * tiny) * ss(far, far * 0.72, g.rho + 0.8 * mid))
    hue = g.rho + 0.9 * mid + 0.4 * small
    tint = mix(paint(rgb(170, 136, 78), g.shape), rgb(146, 92, 50), ss(3.6, 5.2, hue))
    tint = mix(tint, rgb(104, 78, 48), ss(5.4, 7.2, hue))
    tint = mix(tint, rgb(76, 76, 46), ss(7.4, 9.6, hue))
    tint = mix(tint, rgb(84, 62, 42), 0.7 * ss(0.1, 0.7, g.cloud(27, 0.5, 1.6)))
    white = mix(white, tint * (0.62 + 0.38 * vein), 0.86 * lane)
    crust = np.clip(ss(0.28, 0.72, g.crust + 0.22 * small + 0.10 * tiny), 0, 1)
    plates = np.abs(g.cloud(24, 0.7, 2.4))  # placas rotas en el borde de la costra
    crust *= 1 - 0.75 * ss(0.045, 0.015, plates) * ss(0.9, 0.5, g.crust)
    c = mix(c, white, crust)

    # La fuente: azul en el centro, verde y amarillo hacia la orilla, naranja en el labio.
    q = g.pool + 0.12 * small + 0.06 * tiny
    r0 = P.SPRING["pool"]
    water = mix(paint(rgb(34, 116, 150), g.shape), rgb(82, 168, 170), ss(0.25, 0.66, q / r0))
    water = mix(water, rgb(150, 178, 124), ss(0.64, 0.82, q / r0))
    water = mix(water, rgb(190, 158, 76), ss(0.82, 0.96, q / r0))
    vent = np.hypot(g.E - P.SPRING["at"][0] - 0.35, g.Y - P.SPRING["at"][1] + 0.2)
    water = mix(water, rgb(10, 52, 80), 0.85 * ss(1.1, 0.35, vent + 0.14 * small))  # la boca
    ring = mix(paint(rgb(164, 104, 50), g.shape), rgb(114, 72, 42), ss(3.10, 3.5, q))
    ring = mix(ring, rgb(104, 88, 52), ss(3.4, 3.9, q))
    c = mix(c, ring * (0.70 + 0.30 * vein), 0.85 * ss(4.0, 3.25, q + 0.40 * mid) * ss(r0 - 0.1, r0 + 0.05, q))
    c = mix(c, water, ss(r0 + 0.03, r0 - 0.03, q))

    # Arroyo de agua tibia: naranja arriba y verde hacia la charca, con el tapete desbordando las orillas.
    run = ss(18.0, -2.0, g.Y)  # de la fuente a la charca
    hot = mix(paint(rgb(154, 96, 48), g.shape), rgb(116, 96, 46), ss(0.10, 0.42, run))
    hot = mix(hot, rgb(66, 82, 36), ss(0.42, 0.85, run))
    wide = 0.72 + 0.50 * mid + 0.30 * small
    on = ss(1.0, 0.62, g.creek / np.maximum(wide, 0.36)) * ss(r0 - 0.1, r0 + 0.3, g.pool) * ss(0.98, 1.05, g.pond)
    c = mix(c, hot * (0.35 + 0.65 * skin)[..., None], 0.85 * on)
    c = mix(c, hot * 0.60, 0.7 * ss(0.36, 0.10, g.creek) * on)
    c = mix(c, rgb(66, 64, 40), 0.6 * ss(0.5, 0.15, g.exit) * ss(1.0, 1.1, g.pond) * ss(-0.1, 0.3, g.shore))

    # Charcos: fondo de barro fino con algas.
    puddle = ss(0.01, -0.02, g.damp) * ss(0.05, 0.2, g.shore) * (1 - inside) * ss(3.0, 3.2, g.pool) * ss(0.30, 0.45, g.creek) * ss(0.25, 0.4, g.exit)
    c = mix(c, mix(paint(rgb(86, 74, 54), g.shape), rgb(66, 78, 38), ss(-0.3, 0.5, g.cloud(25, 1.1) + 0.3 * tiny)), 0.85 * puddle)
    # Orillas empapadas: junto al agua, un margen de barro liso casi negro, y de ahí a medio metro, cada vez más claro.
    wetland = land * (1 - 0.6 * crust) * (1 - 0.5 * island) * ss(0.02, 0.05, g.z)
    mire = mix(paint(rgb(50, 43, 36), g.shape), rgb(38, 36, 32), ss(-0.4, 0.5, small)) * (0.70 + 0.30 * mud)
    c = mix(c, mire, 0.85 * wetland * ss(0.17, 0.03, g.damp + 0.06 * small + 0.03 * tiny) * (1 - 0.7 * cover) * ss(0.5, 0.9, g.shore))
    c = mix(c, c * 0.62, wetland * ss(0.55, 0.05, g.damp + 0.14 * small))

    # Sombra suave en lo hundido, y variación grande.
    c *= (1 - np.clip(9 * g.hollow, -0.10, 0.22) * (1 - crust) + 0.05 * big + 0.05 * small)[..., None]
    c = np.clip(c, 0.02, 1)
    g.save(c)
    k = max(1, n // 2048)  # para que los parches de cerca copien el tono de donde están
    np.save(T.OUT / "tone-evidencia.npy", straight(c).reshape(n // k, k, n // k, k, 3).mean((1, 3)).astype(np.float16))
    for name, where in fields.items():
        g.mask(where, name)
    g.mask(np.clip(film * (1 - cover), 0, 1), "film")
    g.mask(np.clip(crust, 0, 1), "crust")
    g.mask(moist, "moist")
    g.mask(beach, "beach")


def stands(g, moist, big, mid, small):
    """Manchas de plantas: en cada sitio manda una, como en los suelos hallados en Rhynie. Devuelve cuánto cubre cada una."""
    dry = ss(0.75, 0.30, moist)
    likes = {
        "rhynia": 0.18 + 0.10 * dry + g.cloud(61, 7),
        "aglao": 0.06 + 0.25 * (1 - dry) + g.cloud(62, 6),
        "horneo": -0.05 + 0.45 * (1 - dry) + g.cloud(63, 5),
        "astero": -0.10 + 0.40 * dry + g.cloud(64, 6),
        "nothia": -0.16 + g.cloud(65, 5),
    }
    for name, stand, r in (("rhynia", "rhynia", 2.6), ("aglao", "aglaophyton", 2.2), ("astero", "asteroxylon", 2.0), ("horneo", "horneophyton", 2.2)):
        x, y = P.STANDS[stand]
        likes[name] = likes[name] + 3.0 * ss(r, r * 0.4, np.hypot(g.E - x, g.Y - y))
    best = np.maximum.reduce(list(likes.values()))
    # Matas densas de dos a cinco metros con claros de barro y tapete entre medias.
    core = ss(38, 14, np.hypot(g.E + 1, (g.Y + 3) * 0.95))
    want = 0.10 + 0.16 * core + 0.95 * g.cloud(66, 3.4, 2.8) + 0.30 * g.cloud(67, 0.9, 2.2) + 0.10 * ss(0.3, 0.6, moist) - 0.25 * ss(0.62, 0.9, moist) - 0.35 * ss(2.2, 0, g.shore)
    for x, y in P.STANDS.values():
        want = want + 1.1 * ss(2.4, 0.9, np.hypot(g.E - x, g.Y - y) * (1 + 0.25 * small))
    room = ss(0.0, 0.10, g.damp) * ss(0.35, 1.0, g.shore + 0.55 * mid) * ss(0.05, 0.14, g.z) * ss(1.45, 1.75, g.bar) * ss(0.45, 0.12, g.crust) * ss(P.SPRING["pool"] + 1.2, P.SPRING["pool"] + 2.2, g.pool)
    for (x, y, h, w) in P.COLUMNS + P.YOUNG:
        room = room * ss(0.52 * w, 0.52 * w + 0.12, np.hypot(g.E - x, g.Y - y))
    room = room * ss(0.30, 0.55, np.hypot(g.E - P.PERSON["at"][0], g.Y - P.PERSON["at"][1]))
    for (x, y), size in P.CORNERS.values():
        room = room * ss(0.75 * size, 1.05 * size, np.hypot(g.E - x, g.Y - y))
    thick = ss(0.10, 0.42, want + 0.10 * small) * room
    out = {}
    for name, like in likes.items():
        out[name] = thick * ss(-0.10, 0.02, like - best)
    total = np.maximum(sum(out.values()), 1e-4)
    out = {k: (v * thick / np.maximum(total, thick)).astype(np.float32) for k, v in out.items()}
    print("plantas: cubren", f"{float((sum(out.values()) * (np.hypot(g.E, g.Y) < P.RADIUS)).sum() * g.px**2):.0f} m²", {k: round(float(v.sum() * g.px**2)) for k, v in out.items()})
    return out


def edge():
    """Corte del disco: capas de barro y arena de crecida, y láminas de sílice cerca de la fuente."""
    r = T.Rim(VERSION, 4096, 384)
    rng = np.random.default_rng(71)
    layers, down = [(0.10, rgb(82, 66, 48), rgb(58, 48, 36))], 0.10
    tones = [(rgb(134, 108, 80), rgb(112, 86, 62)), (rgb(120, 78, 56), rgb(98, 62, 46)), (rgb(150, 126, 94), rgb(128, 104, 76)), (rgb(98, 92, 72), rgb(84, 74, 58)), (rgb(110, 84, 62), rgb(92, 68, 50))]
    last = -1
    while down < 5.6:
        k = rng.choice([i for i in range(5) if i != last])
        thick = rng.uniform(0.10, 0.42)
        layers.append((thick, *tones[k]))
        down, last = down + thick, k
    c, start = None, 0.0
    wave = 0.10 * r.big + 0.05 * T.cloud(73, r.w, 260, 2.2)[:r.h]
    for i, (thick, tone, other) in enumerate(layers):
        # Los lentes de arena se adelgazan y desaparecen.
        body = mix(paint(tone, r.shape), other, ss(-0.5, 0.6, r.fine + 0.7 * np.sin(r.z * rng.uniform(40, 90) + 5 * r.big)))
        c = body if c is None else mix(c, body, ss(start - 0.012, start + 0.012, r.depth + wave * (1 + 0.6 * np.sin(i * 1.7 + r.big * 3))))
        start += thick
    silt = np.abs(((r.z * 11 + 2.2 * r.big + 0.5 * r.fine) % 1) - 0.5)
    c = mix(c, c * 0.72, 0.5 * ss(0.10, 0.02, silt))
    near = ss(17.0, 10.5, np.hypot(r.e - P.SPRING["at"][0], r.y - P.SPRING["at"][1]))[None, :]
    lam = 0.5 + 0.5 * np.sin(r.z * 150 + 6 * r.big)
    c = mix(c, mix(paint(rgb(204, 192, 170), r.shape), rgb(160, 136, 104), lam), near * ss(0.02, 0.05, r.depth) * ss(0.62, 0.5, r.depth + 0.15 * r.big) * ss(-0.2, 0.3, r.big + 0.5))
    T.save((c * (1 + 0.10 * r.fine)[..., None]).astype(np.float32), "edge")


if __name__ == "__main__":
    what = sys.argv[1:] or ["tiles", "ground", "edge"]
    if "tiles" in what:
        for make in (column, inner, soil, grit, chert, gravel, rock, T.waves):
            make()
    for name in what:
        if name in globals() and name not in ("ground", "edge", "tiles"):
            globals()[name]()
    if "ground" in what:  # con un número detrás, a ese tamaño, para probar deprisa
        ground(next((int(q) for q in what if q.isdigit()), SIZE))
    if "edge" in what:
        edge()
