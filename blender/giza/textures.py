"""Compone las imágenes de color de la maqueta de Giza con materiales libres de Poly Haven.

- `ground-*.png`: el color del suelo entero, visto desde arriba.
- `casing`, `masonry`, `adobe`, `earth`, `rock`, `gravel`: piedras y tierras que se repiten.
- `edge.png`: el corte del borde, con sus capas.
- `waves.png`: la pendiente de las olas.

    .venv/bin/python -I blender/giza/textures.py
"""

import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import plan as P  # noqa: E402
from comun import textures as T  # noqa: E402
from comun.textures import GROUND, cloud, mix, paint, polyline, rgb, save, smoothstep  # noqa: E402


def tiles():
    T.masonry("casing", 5, 26, (48, 104), rgb(243, 236, 221), rgb(228, 216, 194), rgb(190, 174, 146), 2.0, 0.8, 0.5, (208, 190, 158))
    T.masonry("masonry", 9, 20, (40, 96), rgb(214, 188, 146), rgb(190, 162, 120), rgb(132, 108, 78), 3.0, 1.5, 0.8, (166, 140, 104))
    T.adobe()
    T.earth()
    T.rock()
    T.gravel()


# --- Suelo ------------------------------------------------------------------------------------
PATHS = [
    [(640, -800), (560, -770), (470, -760), (400, -680), (335, -600)],
    [(900, 200), (820, 40), (800, -120), (770, -300), (640, -440)],
    [(742, -380), (640, -330), (520, -300), (400, -270), (250, -230), (120, -190)],
    [(120, -190), (0, -170), (-90, -190), (-128, -300), (-134, -440)],
    [(560, -430), (520, -330), (430, -250), (300, -235)],
    [(-130, 60), (-190, 20), (-300, 60), (-420, 70)],
]


def ground(name):
    works = name == "measured"
    g = T.Plane(name)
    E, Y, z, shore, slope, hollow = g.E, g.Y, g.z, g.shore, g.slope, g.hollow
    rock = np.clip(g.rock, 0, 1)
    big, mid, small = cloud(41, GROUND, 520, 1.9), cloud(42, GROUND, 130, 1.7), cloud(43, GROUND, 26, 1.4)
    grit = cloud(44, GROUND, 5, 0.7)

    # Desierto y meseta.
    c = paint(rgb(204, 172, 128), g.shape)
    c = mix(c, rgb(220, 192, 148), smoothstep(-0.5, 0.9, big + 0.4 * mid))
    c = mix(c, rgb(178, 146, 106), 0.55 * smoothstep(0.15, 1.0, mid - 0.4 * big))
    bare = smoothstep(0.08, 0.30, slope + 0.10 * mid + 0.06 * small) * rock
    beds = ((z + np.tan(np.radians(6)) * (E - Y) / np.sqrt(2) * 0.75) / 4.2 + 0.25 * big) % 1
    stone = mix(paint(rgb(204, 180, 140), g.shape), rgb(160, 130, 92), smoothstep(0.55, 0.9, beds) * smoothstep(1.0, 0.9, beds))
    stone = mix(stone, rgb(184, 164, 134), 0.5 * smoothstep(-0.2, 0.8, small + 0.5 * mid))
    c = mix(c, stone, 0.92 * bare)
    c = mix(c, rgb(170, 146, 112), 0.55 * smoothstep(0.25, 0.75, small * 0.6 + mid * 0.7 - hollow * 1.6) * rock)
    c = mix(c, rgb(226, 200, 156), 0.6 * smoothstep(0.03, 0.45, hollow) * (1 - bare))

    # Limo junto al agua y en los montículos.
    silt = smoothstep(560, 800, E + 60 * mid) * (1 - rock) * smoothstep(17.2, 14.6, z + 0.5 * mid)
    silt = np.maximum(silt, smoothstep(0, -10, shore))
    silt = np.maximum(silt, 0.85 * smoothstep(1290, 1380, E + 30 * mid) * (1 - rock))
    dry = mix(paint(rgb(164, 134, 98), g.shape), rgb(138, 110, 78), smoothstep(-0.6, 0.8, mid + 0.4 * small))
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
        lush *= 1 - 0.9 * np.clip(g.crest, 0, 1)
    green = mix(paint(rgb(112, 116, 62), g.shape), rgb(70, 86, 42), smoothstep(-0.3, 0.7, small + 0.3 * grit))
    # Bancales: rectángulos girados, cada uno con su tono.
    a = np.radians(14)
    v = (-E * np.sin(a) + Y * np.cos(a)) / 19 + 0.12 * mid
    u = (E * np.cos(a) + Y * np.sin(a)) / 44 + 0.37 * np.floor(v) + 0.06 * mid
    cell = np.sin(np.floor(u) * 12.9898 + np.floor(v) * 78.233) * 43758.5453 % 1
    border = np.minimum(np.minimum(u % 1, 1 - u % 1) * 44, np.minimum(v % 1, 1 - v % 1) * 19)
    plots = mix(paint(rgb(118, 116, 66), g.shape), rgb(158, 138, 88), smoothstep(0.62, 0.72, cell))
    plots = mix(plots, rgb(92, 100, 52), smoothstep(0.35, 0.25, cell))
    plots = mix(paint(rgb(126, 106, 74), g.shape), plots, smoothstep(0.5, 2.2, border))
    farm = isle * smoothstep(16, 34, shore) * smoothstep(0.05, 0.4, big + 0.45 * mid + 0.15)
    c = mix(c, green, 0.86 * lush)
    c = mix(c, plots, 0.8 * farm * (1 - rock))
    # Matas sueltas en el desierto bajo.
    dots = smoothstep(0.93, 1.05, small * 0.55 + grit * 0.75) * smoothstep(40, 16, z) * smoothstep(8, 40, shore)
    c = mix(c, rgb(116, 112, 70), 0.7 * dots)

    if works:
        chips = smoothstep(210, 128, np.maximum(np.abs(E), np.abs(Y)) + 26 * mid)
        chips = np.maximum(chips, smoothstep(-52, 10, g.quarry + 16 * mid))
        c = mix(c, rgb(226, 208, 174), 0.72 * chips)
        c = mix(c, rgb(238, 224, 196), 0.5 * chips * smoothstep(0.1, 0.8, small + 0.4 * grit))
        road = np.clip(g.roads, 0, 1)
        c = mix(c, rgb(222, 200, 160), 0.85 * road)
        # Surcos mojados por donde pasan los trineos.
        line = polyline(E, Y, P.HAUL_ROAD)
        wet = smoothstep(3.4, 1.2, np.abs(line[0] - 2.6)) * smoothstep(0.0, 0.03, line[1]) * smoothstep(1.0, 0.97, line[1])
        c = mix(c, rgb(150, 122, 86), 0.62 * wet * (0.8 + 0.2 * small))
        for path in PATHS:
            dist = polyline(E, Y, path)[0]
            c = mix(c, rgb(226, 202, 160), 0.5 * smoothstep(3.6, 1.0, dist + 0.8 * small) * smoothstep(-2, 6, shore))
        c = mix(c, rgb(176, 150, 112), 0.75 * np.clip(g.crest, 0, 1) * smoothstep(P.FLOOD, P.FLOOD + 0.8, z))
    else:
        c = mix(c, rgb(212, 192, 158), 0.35 * smoothstep(230, 150, np.maximum(np.abs(E), np.abs(Y)) + 30 * mid))
    c *= (1 + 0.055 * grit + 0.05 * small)[..., None]
    g.save(c)
    g.mask(lush, "lush")  # dónde hay plantas, para que Blender las reparta


def edge():
    """Corte del borde: las capas de caliza inclinadas y, en la llanura, limo sobre arena de río."""
    r = T.Rim("measured")
    z, z0, nz, fine, depth, e, y = r.z, r.top, r.big, r.fine, r.depth, r.e, r.y
    rock = np.clip(r.sample(ndi.gaussian_filter(r.grids["rock"], 30)), 0, 1)
    bed = z + np.tan(np.radians(6)) * 0.75 * ((e - y) / np.sqrt(2))[None, :] + 1.6 * nz
    q = bed / 7.5
    k = np.floor(q)
    tone = (np.sin(k * 12.9898) * 43758.5453) % 1
    lime = mix(paint(rgb(206, 182, 144), r.shape), rgb(172, 144, 106), tone)
    lime *= (1 - 0.35 * smoothstep(0.10, 0.0, np.minimum(q - k, 1 - (q - k))))[..., None]
    lime *= (1 + 0.07 * fine)[..., None]
    # Llanura: limo oscuro sobre arena de río, y la roca hundida debajo.
    silt = mix(paint(rgb(104, 82, 58), r.shape), rgb(124, 98, 70), smoothstep(-0.5, 0.5, fine + np.sin(z * 2.2)))
    sand = mix(paint(rgb(186, 154, 108), r.shape), rgb(164, 132, 92), smoothstep(-0.4, 0.6, fine + 0.6 * np.sin(z * 0.9 + 3 * nz)))
    soil = mix(silt, sand, smoothstep(9, 11, depth + 1.8 * nz))
    basement = smoothstep(-26, -30, z + 5 * nz)
    soil = mix(soil, lime * 0.82, basement)
    c = mix(soil, lime, smoothstep(0.42, 0.58, rock)[None, :] * np.ones((r.h, 1)))
    # Costra clara de desierto arriba del todo.
    c = mix(c, rgb(214, 184, 140), 0.8 * smoothstep(2.2, 0.8, depth) * (z0 > P.FLOOD)[None, :])
    save(c.astype(np.float32), "edge")


if __name__ == "__main__":
    jobs = {"tiles": tiles, "waves": T.waves, "measured": lambda: ground("measured"), "tale": lambda: ground("tale"), "edge": edge}
    for job in sys.argv[1:] or jobs:
        jobs[job]()
