"""Compone las imágenes de color de la maqueta de Giza con materiales libres de Poly Haven.

- `ground-*.png`: el color del suelo entero, visto desde arriba.
- `casing`, `masonry`, `adobe`, `rock`, `gravel`: piedras y tierras que se repiten.
- `edge.png`: el corte del borde, con sus capas.
- `waves.png`: la pendiente de las olas.

No hay mapas de relieve fino: las juntas y los bordes de los bloques van pintados.

    .venv/bin/python -I blender/giza/textures.py
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).parent))
import plan as P  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw/giza/materiales"
OUT = ROOT / "data/giza"
GROUND = 2048
TILE = 1024


def load(name, size, kind="color"):
    im = Image.open(RAW / f"{name}_{kind}.jpg").convert("RGB").resize((size, size), Image.LANCZOS)
    return np.asarray(im, np.float32) / 255


def grey(a):
    return a @ np.array([0.3, 0.59, 0.11], np.float32)


def flat(a, radius):
    """Quita las manchas grandes para que la repetición no se note. Queda con media 1."""
    return a / np.maximum(ndi.gaussian_filter(a, radius, mode="wrap"), 1e-3)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t)[..., None] if np.ndim(t) == 2 else t
    return a * (1 - t) + np.asarray(b, np.float32) * t


def rgb(*c):
    return np.array(c, np.float32) / 255


def cloud(seed, size, scale, slope=2.0):
    """Ruido que se repite sin costura, entre -1 y 1. `scale` es el tamaño de las manchas en píxeles."""
    rng = np.random.default_rng(seed)
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(size), np.fft.fftfreq(size)))
    p = 1 / np.maximum(f, 1 / scale) ** slope
    p[0, 0] = 0
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((size, size))) * p).real
    return np.clip(a / a.std() / 2.2, -1.4, 1.4).astype(np.float32)


def save(a, name):
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(OUT / f"{name}.png")
    print(name, a.shape[:2], (a.reshape(-1, a.shape[-1]).mean(0) * 255).round().astype(int) if a.ndim == 3 else a.mean())


def blocks(seed, courses, wide, joint, wobble):
    """Hiladas de bloques. Devuelve la distancia a la junta, un número por bloque y el alto dentro del bloque."""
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


def masonry(name, seed, courses, wide, tone, other, joint_color, joint, wobble, spread, stain):
    gap, ident, inner, near = blocks(seed, courses, wide, joint, wobble)
    grain = 0.55 * flat(grey(load("rock_boulder_dry", TILE)), 60) + 0.45 * flat(grey(load("sandstone_cracks", TILE)), 60)
    c = mix(np.broadcast_to(tone, (TILE, TILE, 3)).copy(), other, np.clip(0.5 + spread * (ident - 0.5) * 2, 0, 1))
    c *= (1 + 0.5 * spread * (((ident * 7.31) % 1) - 0.5))[..., None]
    c *= (0.5 + 0.5 * grain)[..., None]
    # Borde iluminado arriba y sombra abajo: hace de relieve sin gastar otra imagen.
    lip = smoothstep(16, 0, near)
    c *= (1 + 0.13 * lip * (0.5 - inner) * 2)[..., None]
    c = mix(c, rgb(*stain), 0.20 * smoothstep(0.1, 0.95, 0.5 + 0.5 * cloud(seed + 5, TILE, 260, 1.8)))
    c = mix(joint_color * (0.8 + 0.2 * grain)[..., None], c, gap)
    save(c, name)


def tiles():
    masonry("casing", 5, 26, (48, 104), rgb(243, 236, 221), rgb(228, 216, 194), rgb(190, 174, 146), 2.0, 0.8, 0.5, (208, 190, 158))
    masonry("masonry", 9, 20, (40, 96), rgb(214, 188, 146), rgb(190, 162, 120), rgb(132, 108, 78), 3.0, 1.5, 0.8, (166, 140, 104))
    # Adobe: ladrillos de barro con revoque gastado.
    gap, ident, inner, near = blocks(21, 40, (30, 52), 3.0, 1.6)
    dirt = flat(grey(load("gravelly_sand", TILE)), 80)
    worn = smoothstep(-0.25, 0.45, cloud(22, TILE, 220, 1.9))
    c = mix(np.broadcast_to(rgb(168, 136, 98), (TILE, TILE, 3)).copy(), rgb(146, 114, 78), 0.6 * ident)
    c = mix(c * 0.72, c, np.maximum(gap, worn * 0.85))
    c = mix(c, rgb(184, 154, 114), 0.55 * worn) * (0.45 + 0.55 * dirt)[..., None]
    c *= (1 + 0.10 * cloud(23, TILE, 380, 2.0))[..., None]
    save(c, "adobe")
    # Tierra apisonada: rampas, muelles y calles.
    dirt = 0.5 * flat(grey(load("dirt_aerial_03", TILE)), 120) + 0.5 * flat(grey(load("gravelly_sand", TILE)), 60)
    c = mix(np.broadcast_to(rgb(206, 180, 140), (TILE, TILE, 3)).copy(), rgb(184, 156, 116), 0.5 + 0.5 * cloud(25, TILE, 240, 1.8))
    save(c * (0.35 + 0.65 * dirt)[..., None], "earth")
    # Roca de cantera: la foto del acantilado girada para que las capas queden tumbadas.
    cliff = np.rot90(load("marble_cliff_04", TILE))
    g = flat(grey(cliff), 170)
    tint = cliff / np.maximum(grey(cliff), 0.05)[..., None]
    c = rgb(212, 192, 158) * (0.42 + 0.58 * np.clip(g, 0.25, 1.4))[..., None] * (0.86 + 0.14 * tint)
    y, x = np.mgrid[0:TILE, 0:TILE].astype(np.float32)
    beds = 0.5 + 0.5 * np.sin(2 * np.pi * (y / TILE * 7 + 0.5 * cloud(31, TILE, 500, 2.0)))
    c *= (0.94 + 0.10 * beds)[..., None]
    save(c, "rock")
    # Grava: solo claridad, para dar grano fino al suelo de cerca.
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


# --- Suelo ------------------------------------------------------------------------------------
def ground(name):
    d = np.load(OUT / f"relief-{name}.npz")
    n = d["z"].shape[0]
    works = name == "measured"
    # Cada píxel es una franja de 1,19 m; las alturas venían cada 2 m.
    t = (np.arange(GROUND) + 0.5) / GROUND * (n - 1)
    at = np.meshgrid(t, t, indexing="ij")
    g = {k: ndi.map_coordinates(d[k], at, order=1).astype(np.float32) for k in d.files}
    px = 2 * P.HALF / GROUND
    e = P.CENTER[0] - P.HALF + (np.arange(GROUND) + 0.5) * px
    y = P.CENTER[1] + P.HALF - (np.arange(GROUND) + 0.5) * px
    E, Y = np.meshgrid(e.astype(np.float32), y.astype(np.float32))
    z, shore, rock = g["z"], g["shore"], np.clip(g["rock"], 0, 1)
    gy, gx = np.gradient(ndi.gaussian_filter(z, 1.2), px)
    slope = np.hypot(gx, gy)
    hollow = ndi.gaussian_filter(z, 5) - z
    big, mid, small = cloud(41, GROUND, 520, 1.9), cloud(42, GROUND, 130, 1.7), cloud(43, GROUND, 26, 1.4)
    grit = cloud(44, GROUND, 5, 0.7)

    # Desierto y meseta.
    c = np.broadcast_to(rgb(204, 172, 128), (GROUND, GROUND, 3)).copy()
    c = mix(c, rgb(220, 192, 148), smoothstep(-0.5, 0.9, big + 0.4 * mid))
    c = mix(c, rgb(178, 146, 106), 0.55 * smoothstep(0.15, 1.0, mid - 0.4 * big))
    bare = smoothstep(0.08, 0.30, slope + 0.10 * mid + 0.06 * small) * rock
    beds = ((z + np.tan(np.radians(6)) * (E - Y) / np.sqrt(2) * 0.75) / 4.2 + 0.25 * big) % 1
    stone = mix(np.broadcast_to(rgb(204, 180, 140), c.shape).copy(), rgb(160, 130, 92), smoothstep(0.55, 0.9, beds) * smoothstep(1.0, 0.9, beds))
    stone = mix(stone, rgb(184, 164, 134), 0.5 * smoothstep(-0.2, 0.8, small + 0.5 * mid))
    c = mix(c, stone, 0.92 * bare)
    c = mix(c, rgb(170, 146, 112), 0.55 * smoothstep(0.25, 0.75, small * 0.6 + mid * 0.7 - hollow * 1.6) * rock)
    c = mix(c, rgb(226, 200, 156), 0.6 * smoothstep(0.03, 0.45, hollow) * (1 - bare))

    # Limo junto al agua y en los montículos.
    silt = smoothstep(560, 800, E + 60 * mid) * (1 - rock) * smoothstep(17.2, 14.6, z + 0.5 * mid)
    silt = np.maximum(silt, smoothstep(0, -10, shore))
    silt = np.maximum(silt, 0.85 * smoothstep(1290, 1380, E + 30 * mid) * (1 - rock))
    dry = mix(np.broadcast_to(rgb(164, 134, 98), c.shape).copy(), rgb(138, 110, 78), smoothstep(-0.6, 0.8, mid + 0.4 * small))
    c = mix(c, dry, 0.86 * silt)
    c = mix(c, rgb(92, 72, 50), 0.85 * smoothstep(P.FLOOD + 0.75 + 0.25 * mid, P.FLOOD + 0.05, z))
    c = mix(c, rgb(104, 88, 58), smoothstep(P.FLOOD, P.FLOOD - 1.4, z))

    # Verde: orillas, montículos y huertos.
    near = smoothstep(2, 9, shore) * smoothstep(90, 14, shore + 26 * mid)
    isle = smoothstep(1000, 1060, E) * smoothstep(3, 10, shore)
    tongue = smoothstep(560, 640, E) * smoothstep(-990, -940, Y) * smoothstep(-560, -640, Y) * smoothstep(770, 830, E) * smoothstep(3, 9, shore)
    lush = np.clip(0.62 * near * smoothstep(80, 420, E) + 0.85 * isle + 0.55 * tongue, 0, 1) * (1 - 0.9 * np.clip(rock, 0, 1))
    lush *= smoothstep(-0.55, 0.25, mid + 0.35 * small)
    if works:
        for at_, r in ((P.VALLEY_TEMPLE["at"], 70), (P.BIG_BUILDING["at"], 110), (P.HAMLET["at"], 85), (P.COPPER["at"], 70)):
            lush *= smoothstep(r * 0.7, r * 1.3, np.hypot(E - at_[0], Y - at_[1]))
        lush *= 1 - 0.9 * np.clip(g["crest"], 0, 1)
    green = mix(np.broadcast_to(rgb(112, 116, 62), c.shape).copy(), rgb(70, 86, 42), smoothstep(-0.3, 0.7, small + 0.3 * grit))
    # Bancales: rectángulos girados, cada uno con su tono.
    a = np.radians(14)
    v = (-E * np.sin(a) + Y * np.cos(a)) / 19 + 0.12 * mid
    u = (E * np.cos(a) + Y * np.sin(a)) / 44 + 0.37 * np.floor(v) + 0.06 * mid
    cell = np.sin(np.floor(u) * 12.9898 + np.floor(v) * 78.233) * 43758.5453 % 1
    border = np.minimum(np.minimum(u % 1, 1 - u % 1) * 44, np.minimum(v % 1, 1 - v % 1) * 19)
    plots = mix(np.broadcast_to(rgb(118, 116, 66), c.shape).copy(), rgb(158, 138, 88), smoothstep(0.62, 0.72, cell))
    plots = mix(plots, rgb(92, 100, 52), smoothstep(0.35, 0.25, cell))
    plots = mix(np.broadcast_to(rgb(126, 106, 74), c.shape), plots, smoothstep(0.5, 2.2, border))
    farm = isle * smoothstep(16, 34, shore) * smoothstep(0.05, 0.4, big + 0.45 * mid + 0.15)
    c = mix(c, green, 0.86 * lush)
    c = mix(c, plots, 0.8 * farm * (1 - rock))
    # Matas sueltas en el desierto bajo.
    dots = smoothstep(0.93, 1.05, small * 0.55 + grit * 0.75) * smoothstep(40, 16, z) * smoothstep(8, 40, shore)
    c = mix(c, rgb(116, 112, 70), 0.7 * dots)

    if works:
        chips = smoothstep(210, 128, np.maximum(np.abs(E), np.abs(Y)) + 26 * mid)
        chips = np.maximum(chips, smoothstep(-52, 10, g["quarry"] + 16 * mid))
        c = mix(c, rgb(226, 208, 174), 0.72 * chips)
        c = mix(c, rgb(238, 224, 196), 0.5 * chips * smoothstep(0.1, 0.8, small + 0.4 * grit))
        road = np.clip(g["roads"], 0, 1)
        c = mix(c, rgb(222, 200, 160), 0.85 * road)
        # Surcos mojados por donde pasan los trineos.
        line = haul(E, Y)
        wet = smoothstep(3.4, 1.2, np.abs(line[0] - 2.6)) * smoothstep(0.0, 0.03, line[1]) * smoothstep(1.0, 0.97, line[1])
        c = mix(c, rgb(150, 122, 86), 0.62 * wet * (0.8 + 0.2 * small))
        for path in PATHS:
            dist = polyline(E, Y, path)[0]
            c = mix(c, rgb(226, 202, 160), 0.5 * smoothstep(3.6, 1.0, dist + 0.8 * small) * smoothstep(-2, 6, shore))
        c = mix(c, rgb(176, 150, 112), 0.75 * np.clip(g["crest"], 0, 1) * smoothstep(P.FLOOD, P.FLOOD + 0.8, z))
    else:
        c = mix(c, rgb(212, 192, 158), 0.35 * smoothstep(230, 150, np.maximum(np.abs(E), np.abs(Y)) + 30 * mid))
    c *= (1 + 0.055 * grit + 0.05 * small)[..., None]
    save(c, f"ground-{name}")
    # Dónde hay plantas, para que Blender las reparta.
    Image.fromarray((np.clip(lush, 0, 1) * 255).astype(np.uint8)).resize((1024, 1024), Image.BOX).save(OUT / f"lush-{name}.png")


def polyline(E, Y, points):
    best, where, run = np.full(E.shape, 1e9, np.float32), np.zeros(E.shape, np.float32), 0.0
    pts = [np.array(p[:2], np.float32) for p in points]
    total = sum(np.linalg.norm(b - a) for a, b in zip(pts, pts[1:]))
    for a, b in zip(pts, pts[1:]):
        v = b - a
        size = np.linalg.norm(v)
        t = np.clip(((E - a[0]) * v[0] + (Y - a[1]) * v[1]) / size**2, 0, 1)
        dist = np.hypot(E - a[0] - t * v[0], Y - a[1] - t * v[1])
        hit = dist < best
        best[hit], where[hit] = dist[hit], (run + t[hit] * size) / total
        run += size
    return best, where


def haul(E, Y):
    return polyline(E, Y, P.HAUL_ROAD)


PATHS = [
    [(640, -800), (560, -770), (470, -760), (400, -680), (335, -600)],
    [(900, 200), (820, 40), (800, -120), (770, -300), (640, -440)],
    [(742, -380), (640, -330), (520, -300), (400, -270), (250, -230), (120, -190)],
    [(120, -190), (0, -170), (-90, -190), (-128, -300), (-134, -440)],
    [(560, -430), (520, -330), (430, -250), (300, -235)],
    [(-130, 60), (-190, 20), (-300, 60), (-420, 70)],
]


def edge():
    """Corte del borde: 2048 px de vuelta entera por 256 px entre el fondo y 90 m."""
    d = np.load(OUT / "relief-measured.npz")
    w, h, top = 4096, 256, 90.0
    ang = (np.arange(w) + 0.5) / w * 2 * np.pi
    e, y = P.CENTER[0] + P.RADIUS * np.cos(ang), P.CENTER[1] + P.RADIUS * np.sin(ang)
    n = d["z"].shape[0]
    at = [(P.CENTER[1] + P.HALF - y) / (2 * P.HALF) * (n - 1), (e - P.CENTER[0] + P.HALF) / (2 * P.HALF) * (n - 1)]
    z0 = ndi.map_coordinates(d["z"], at, order=1)
    rock = np.clip(ndi.map_coordinates(ndi.gaussian_filter(d["rock"], 30), at, order=1), 0, 1)
    z = (top - (np.arange(h) + 0.5) / h * (top - P.FLOOR))[:, None]
    nz = cloud(51, w, 700, 2.0)[:h]
    fine = cloud(52, w, 40, 1.3)[:h]
    bed = z + np.tan(np.radians(6)) * 0.75 * ((e - y) / np.sqrt(2))[None, :] + 1.6 * nz
    q = bed / 7.5
    k = np.floor(q)
    tone = (np.sin(k * 12.9898) * 43758.5453) % 1
    lime = mix(np.broadcast_to(rgb(206, 182, 144), (h, w, 3)).copy(), rgb(172, 144, 106), tone)
    lime *= (1 - 0.35 * smoothstep(0.10, 0.0, np.minimum(q - k, 1 - (q - k))))[..., None]
    lime *= (1 + 0.07 * fine)[..., None]
    # Llanura: limo oscuro sobre arena de río, y la roca hundida debajo.
    depth = z0[None, :] - z
    silt = mix(np.broadcast_to(rgb(104, 82, 58), (h, w, 3)).copy(), rgb(124, 98, 70), smoothstep(-0.5, 0.5, fine + np.sin(z * 2.2)))
    sand = mix(np.broadcast_to(rgb(186, 154, 108), (h, w, 3)).copy(), rgb(164, 132, 92), smoothstep(-0.4, 0.6, fine + 0.6 * np.sin(z * 0.9 + 3 * nz)))
    soil = mix(silt, sand, smoothstep(9, 11, depth + 1.8 * nz))
    basement = smoothstep(-26, -30, z + 5 * nz)
    soil = mix(soil, lime * 0.82, basement)
    c = mix(soil, lime, smoothstep(0.42, 0.58, rock)[None, :] * np.ones((h, 1)))
    # Costra clara de desierto arriba del todo.
    c = mix(c, rgb(214, 184, 140), 0.8 * smoothstep(2.2, 0.8, depth) * (z0 > P.FLOOD)[None, :])
    save(c.astype(np.float32), "edge")


if __name__ == "__main__":
    jobs = {"tiles": tiles, "waves": waves, "measured": lambda: ground("measured"), "tale": lambda: ground("tale"), "edge": edge}
    for job in sys.argv[1:] or jobs:
        jobs[job]()
