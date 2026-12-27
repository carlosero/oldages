"""Obras de «Alterwelt»: tres pirámides con punta de metal, ciudad de basalto y patio de piedra.

Todo esto es relato. Las medidas de las pirámides son las reales; lo demás está inventado para
poder verlo, y en la página va siempre marcado así.
"""

from math import cos, radians, sin

import numpy as np

import plan as P
from comun.light import bulb
from comun.shapes import Part, glowing, shade, srgb, to_object
from works import slope_faces

BASALT = srgb(128, 130, 142)
COPPER = srgb(206, 124, 70)


def tip(part, at, level, half, height):
    """Punta de metal en tres tramos: abajo refleja y arriba tiene luz propia."""
    x, y = at
    cut = [0.0, 0.38, 0.74, 1.0]
    tone = [(*srgb(214, 142, 84), 0.72), (*srgb(236, 178, 140), 0.38), glowing(240, 216, 255)]
    for (a, b), c in zip(zip(cut, cut[1:]), tone):
        r0, r1 = half * (1 - a) + 0.35, half * (1 - b) + (0.35 if b < 1 else 0)
        z0, z1 = level + height * a, level + height * b
        low = [(x + i * r0, y + j * r0, z0) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        if b < 1:
            top = [(x + i * r1, y + j * r1, z1) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            part.add(low + top, [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)], c)
        else:
            part.add([*low, (x, y, z1)], [(k, (k + 1) % 4, 4) for k in range(4)], c)


def pyramids():
    rng = np.random.default_rng(40)
    casing, core, tips = Part(), Part(), Part()
    base, done, built = P.PLATEAU, 92.0, P.TALE_BUILT
    slope_faces(casing, 0.0, done, base, 24, 26, 41, 0.04)
    z = done
    while z < built - 0.01:
        h, top = P.half_at(z) - 2.3, min(z + 1.5, built)
        if z == done:
            q = P.half_at(done)
            core.add([(-q, -q, base + z), (q, -q, base + z), (q, q, base + z), (-q, q, base + z)], [(0, 1, 2, 3)], shade(rng))
        core.prism([(-h, -h), (h, -h), (h, h), (-h, h)], base + z, base + top, shade(rng), top=top >= built - 0.01)
        z = top
    h, n = P.half_at(built) - 3.4, 7
    size = 2 * h / n
    for i in range(n):
        for j in range(n):
            if rng.random() < 0.45:
                x, y = -h + size * (i + 0.5), -h + size * (j + 0.5)
                core.box((x, y, base + built), (size, size, rng.choice([1.5, 1.5, 3.0])), 0, 1.0, shade(rng, 0.84, 1.12))
    for s, metal, rows, cols, seed in ((P.KHAFRE, 11.0, 26, 22, 42), (P.MENKAURE, 7.0, 14, 12, 43)):
        half = lambda t, s=s: s["base"] / 2 * (1 - t / s["height"])  # noqa: E731
        slope_faces(casing, 0.0, s["height"] - metal, s["level"], rows, cols, seed, 0.04, half, (1, 1, 1), s["at"])
        tip(tips, s["at"], s["level"] + s["height"] - metal, half(s["height"] - metal), metal)
    # Solado alrededor de cada base.
    for (x, y), b, z in (((0, 0), P.BASE, P.PLATEAU), (P.KHAFRE["at"], P.KHAFRE["base"], P.KHAFRE["level"]), (P.MENKAURE["at"], P.MENKAURE["base"], P.MENKAURE["level"])):
        a, o = b / 2 - 1, b / 2 + 8
        for x0, y0, x1, y1 in ((-o, -o, o, -a), (-o, a, o, o), (-o, -a, -a, a), (a, -a, o, a)):
            casing.box((x + (x0 + x1) / 2, y + (y0 + y1) / 2, z - 1.2), (x1 - x0, y1 - y0, 1.55), 0, 1.0, shade(rng, 0.86, 0.94))
    to_object(casing, "piramides-caliza", "casing", "piramides")
    to_object(core, "piramides-nucleo", "masonry", "piramides")
    to_object(tips, "piramides-puntas", "plain", "piramides")


def tower(part, rng, x, y, z, w, d, floors, turn):
    """Casa de basalto con muros en talud, cornisa y unas pocas ventanas encendidas."""
    tone = np.array(BASALT) * rng.uniform(0.8, 1.35)
    story, lean = 3.3, 0.085  # metros por piso y cuánto entra el muro por metro que sube
    h = floors * story + 0.7
    c, s = cos(radians(turn)), sin(radians(turn))
    put = lambda a, b: (x + a * c - b * s, y + a * s + b * c)  # noqa: E731
    q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    ring = [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)]
    at = lambda t, grow=0.0: [(*put(a * (w / 2 - lean * t + grow), b * (d / 2 - lean * t + grow)), z + t) for a, b in q]  # noqa: E731
    part.add(at(-1.2) + at(h - 0.7), ring, tuple(tone))
    # Cornisa que vuela un poco, pretil y azotea hundida.
    part.add(at(h - 0.7) + at(h, 0.38), ring, tuple(tone * 1.5))
    part.add(at(h, 0.38) + at(h, -0.35), ring, tuple(tone * 1.7))
    part.add(at(h, -0.35) + at(h - 0.9, -0.35), ring, tuple(tone * 0.9))
    part.add(at(h - 0.9, -0.35), [(0, 1, 2, 3)], tuple(tone * 0.95))
    if floors < 3 and rng.random() < 0.5:  # cuarto en la azotea
        part.box((*put(w * 0.14, d * 0.12), z + h - 0.9), (w * 0.42, d * 0.44, 2.9), turn, 0.93, tuple(tone * 1.1))
    door = int(rng.integers(4))
    for side in range(4):
        wide, far = (w, d / 2) if side % 2 == 0 else (d, w / 2)
        t = radians(turn + 90 * side)
        ax, ay, nx, ny = cos(t), sin(t), sin(t), -cos(t)

        def opening(u, z0, z1, half, light):
            corner = lambda a, v: (x + ax * (u + a) + nx * (far - lean * (v - z) + 0.05), y + ay * (u + a) + ny * (far - lean * (v - z) + 0.05), v)  # noqa: E731
            part.add([corner(-half, z0), corner(half, z0), corner(half * 0.78, z1), corner(-half * 0.78, z1)], [(0, 1, 2, 3)], (*light, 0.0))

        warm = lambda: np.array(srgb(255, rng.integers(168, 204), rng.integers(88, 136))) * rng.uniform(0.4, 1.0)  # noqa: E731
        if side == door:
            opening(0.0, z + 0.05, z + 2.35, 0.75, warm())
        for level in range(floors):
            n = max(1, int(wide / 4.2))
            for k in range(n):
                if (level == 0 and side == door) or rng.random() < 0.52:
                    continue
                opening((k - (n - 1) / 2) * wide / n * 0.86, z + level * story + 1.45, z + level * story + 2.5, 0.30, warm())


def city(relief):
    """Ciudad junto al puerto. Devuelve dónde van las farolas."""
    rng = np.random.default_rng(46)
    part, lamps, taken = Part(), [], [(*o, 11.0) for o in P.OBELISKS]
    (x0, y0), (x1, y1) = P.TOWN["from"], P.TOWN["to"]
    turn = 5.5
    zones = [((x0, y0), (x1 + 60, y1), 92, 1.0), ((640, -745), (930, -590), 26, 0.7), ((690, -300), (930, -90), 24, 0.7)]
    for (a0, b0), (a1, b1), count, tall in zones:
        placed = 0
        for _ in range(6000):
            if placed >= count:
                break
            x, y = rng.uniform(a0, a1), rng.uniform(b0, b1)
            if relief.sample(relief.shore, x, y) < 13 or relief.sample(relief.rock, x, y) > 0.6:
                continue
            r = rng.uniform(5.0, 8.2)
            if any((x - a) ** 2 + (y - b) ** 2 < (r + c + 1.2) ** 2 for a, b, c in taken):
                continue
            taken.append((x, y, r))
            placed += 1
            floors = int(rng.choice([1, 1, 2, 2, 2, 3] if tall == 1 else [1, 1, 1, 2, 2]))
            w, d = r * rng.uniform(1.3, 1.7), r * rng.uniform(1.15, 1.5)
            tower(part, rng, x, y, float(relief.height(x, y)), w, d, floors, turn + rng.choice([0, 90]) + rng.normal(0, 2))
    for _ in range(4000):
        if len(lamps) >= 46:
            break
        (a0, b0), (a1, b1), *_ = zones[int(rng.choice([0, 0, 0, 1, 2]))]
        x, y = rng.uniform(a0, a1), rng.uniform(b0, b1)
        if relief.sample(relief.shore, x, y) < 7 or any((x - a) ** 2 + (y - b) ** 2 < (c + 1.6) ** 2 for a, b, c in taken):
            continue
        if any((x - a) ** 2 + (y - b) ** 2 < 21**2 for a, b, _ in lamps):
            continue
        lamps.append((x, y, float(relief.height(x, y))))
    to_object(part, "ciudad-basalto", "casing", "casas")
    return lamps


# --- Luces de la noche ----------------------------------------------------------------------------
VIOLET, WARM = (0.36, 0.28, 1.0), (1.0, 0.60, 0.27)


def lights(rays, beams, lamps):
    """Enciende las puntas, los rayos, los obeliscos y la ciudad. La luna está en el plan."""
    for b in beams:
        x, y, z = b["at"]
        for up, share in ((9, 1.0), (60, 0.8), (150, 0.6)):
            bulb((x, y, z + up), 4.4e5 * share * b["width"] / 28, VIOLET, 7, "luz")
    for r in rays:
        a, b = np.array(r["start"]), np.array(r["end"])
        # Un foco cada 60 metros: más separados dejarían charcos de luz.
        n = max(3, int(np.linalg.norm(b - a) / 60))
        for t in (np.arange(n) + 0.5) / n:
            x, y, z = a + (b - a) * t
            bulb((x, y, z + r["bow"] * 4 * t * (1 - t)), 1.1e4 * r["width"], VIOLET, 8, "luz")
    for x, y in P.OBELISKS:
        bulb((x, y, P.OBELISK_TOP + 17.5), 6.0e4, VIOLET, 3, "obeliscos")
    for x, y, z in lamps:
        bulb((x, y, z + 5.0), 5.2e3, WARM, 1.0, "casas")


def glow(rays, beams):
    """Columnas y rayos de mentira para las fotos de prueba. Los de la página los dibuja Three.js."""
    part = Part()
    for b in beams:
        x, y, z = b["at"]
        part.tube([(x, y, z), (x, y, z + b["height"])], b["width"] * 0.08, 10, glowing(214, 190, 255))
    for r in rays:
        a, b = np.array(r["start"]), np.array(r["end"])
        line = [a + (b - a) * t + np.array([0, 0, r["bow"] * 4 * t * (1 - t)]) for t in np.linspace(0, 1, 24)]
        part.tube(line, r["width"] * 0.55, 6, glowing(190, 130, 255))
    ob = to_object(part, "resplandor", "plain")
    ob.visible_diffuse = ob.visible_shadow = False
