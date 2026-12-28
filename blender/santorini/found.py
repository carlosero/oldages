"""Lo excavado de Akrotiri: muros, cuartos abiertos, pinturas, escaleras, calles y plazas.

La planta de cada edificio está en `medidas.json` (contorno, cuartos y huecos). Aquí se decide lo que el plano no
dice: alturas de los suelos, hasta dónde se conserva cada muro y qué cuartos se enseñan sin techo.
"""

import json

import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

import lots
import plan as P
import walls as W
from comun.fields import inside
from comun.place import DATA
from comun.shapes import srgb

UP = "pisos-altos"
RUBBLE, CAP = ("muro", (1.22, 1.16, 1.08)), ("muro", (0.96, 0.9, 0.84))
CORE = ("muro", (0.82, 0.74, 0.66))  # corte de los muros que abrimos: enseña la piedra de dentro
ASHLAR, ASHLAR_CAP = ("sillar", (1.02, 1.0, 0.97)), ("sillar", (0.86, 0.82, 0.76))
ROOF, SLAB = ("azotea", (0.98, 0.95, 0.90)), ("revoque", (0.7, 0.62, 0.54))
OUTSIDE = [("revoque", (1.12, 1.12, 1.12)), ("cal", (1.04, 1.02, 0.98)), ("revoque", (1.2, 1.14, 1.04)), ("cal", (1.0, 0.9, 0.76)), ("cal", (1.0, 0.82, 0.7))]
EARTH, FLAGS = ("azotea", (0.72, 0.66, 0.6)), ("losas", (1.28, 1.24, 1.18))
WHITE, CREAM, OCHRE = ("cal", (1.12, 1.12, 1.12)), ("cal", (1.02, 0.94, 0.8)), ("cal", (0.94, 0.7, 0.42))
ROSE, CLAY = ("cal", (0.96, 0.7, 0.56)), ("cal", (0.78, 0.68, 0.55))
BLACK = ("plain", W.DARK)
SHEETS = json.loads((DATA / "frescos.json").read_text(encoding="utf-8")) if (DATA / "frescos.json").exists() else {}

PROPS = []  # (modelo, este, norte, alto, giro, pieza, tamaño): lo coloca `scatter.py`
ROOFS = []  # (contorno, alto, pieza): azoteas donde cabe algo


def casa(x, y):
    """De los metros propios de la Casa Oeste, con el lado de la puerta en y = 0, al plano."""
    a, k = np.radians(35.27), 0.987
    return (-25.42 + k * (x * np.cos(a) - y * np.sin(a)), 39.74 + k * (x * np.sin(a) + y * np.cos(a)))


def ring(*points):
    return [casa(*p) for p in points]


# Suelos: alturas de cada planta. `found`: hasta dónde se conserva lo hallado. `cover`: qué tapa el techo y a qué
# altura. `cut`: a qué altura acaban los muros donde no hay techo. `open`: cuartos sin techo, desde qué planta.
SPEC = {
    "casa-oeste": {
        "piece": "casa-oeste", "floors": (21.45, 24.45, 27.35), "found": [(None, 26.35)], "cut": 27.15,
        "cover": [(ring((11.85, -1.5), (17, -1.5), (16, 11), (5.25, 11), (5.25, 7.07), (8.0, 7.07), (8.0, 6.15), (11.85, 6.15)), 27.4),
                  (ring((11.95, 5.95), (16, 5.95), (16, 11), (11.95, 11)), 30.0)],
        "open": {"5": 1, "4": 1, "4b": 1, "3": 1}, "skins": {"5": WHITE, "4": CREAM, "4b": CLAY, "3": CREAM}, "floor": {"5": FLAGS, "4": FLAGS},
    },
    "delta-norte": {"piece": "delta", "floors": (21.4, 24.4, 27.3), "found": [(None, 25.0)], "cover": [(None, 27.3), ([(-5.6, 38), (2, 38), (2, 47.2), (-5.6, 47.2)], 30.2)]},
    "delta-este": {
        "piece": "delta", "floors": (19.4, 22.3, 25.2), "found": [(None, 21.7)], "cut": 22.35, "open": {"2": 0, "21": 0},
        "cover": [([(1.95, 27), (10, 27), (10, 40), (2.7, 40)], 25.2), ([(-3, 27), (3, 27), (3, 33.55), (-3, 33.9)], 25.2)],
        "skins": {"2": WHITE, "21": CREAM}, "floor": {"2": FLAGS, "21": FLAGS},
    },
    "delta-oeste": {
        "piece": "delta", "floors": (21.35, 24.4, 27.3), "found": [(None, 24.9)],
        "cover": [(None, 27.5), ([(-21.5, 28), (-15.55, 28), (-15.55, 36), (-21.5, 36)], 25.0), ([(-8.6, 25), (-2, 25), (-2, 34), (-8.6, 34)], 28.4)],
    },
    "delta-sur": {
        "piece": "delta", "floors": (20.75, 23.7, 26.6), "found": [(None, 22.9)], "cut": 23.75, "open": {"16": 0, "15": 0},
        "cover": [([(-11.4, 15), (-1, 15), (-1, 30), (-10.9, 30)], 26.7)], "skins": {"16": CREAM, "15": CLAY}, "floor": {"16": EARTH, "15": EARTH},
    },
    "beta": {
        "piece": "beta", "floors": (19.95, 22.9, 25.8), "cut": 25.5, "open": {"1": 1, "2": 0, "6": 0},
        "found": [([(-23, -5), (-15.05, -5), (-15.05, 9.05), (-23, 9.05)], 24.2), ([(-18.5, 9.05), (-10.7, 9.05), (-10.7, 16), (-18.5, 16)], 23.4),
                  ([(-15.05, -5), (-4, -5), (-4, 9.05), (-15.05, 9.05)], 21.5), ([(-10.7, 9.05), (-4, 9.05), (-4, 16), (-10.7, 16)], 21.5)],
        "cover": [([(-18.5, 9.4), (-11.0, 9.4), (-11.0, 16), (-18.5, 16)], 26.6), ([(-9.0, -3), (-3.5, -3), (-3.5, 7.0), (-9.0, 7.0)], 25.8)],
        "skins": {"1": WHITE, "2": CLAY, "6": CREAM}, "floor": {"1": FLAGS, "2": EARTH, "6": EARTH},
        "low": [("6", (1, -1), 21.7)],
    },
    "xeste-3": {
        "piece": "xeste-3", "skin": ASHLAR, "cap": ASHLAR_CAP, "floors": (19.5, 22.7, 25.9, 29.1), "cut": 25.85, "open": {"3": 1}, "band": True,
        "found": [([(-56, -30), (-43.4, -30), (-43.4, -12), (-56, -12)], 23.7), ([(-43.4, -30), (-30, -30), (-30, -12), (-43.4, -12)], 24.9)],
        "cover": [([(-56, -30), (-43.15, -30), (-43.15, -12), (-56, -12)], 29.2), ([(-43.2, -30), (-31, -30), (-31, -18.7), (-43.2, -18.7)], 26.0),
                  ([(-36.1, -19), (-31, -19), (-31, -12), (-36.1, -12)], 26.0), ([(-43.2, -30), (-36, -30), (-36, -23.6), (-43.2, -23.6)], 29.2)],
        "skins": {"3": WHITE}, "floor": {"3": FLAGS},
    },
    "xeste-4": {
        "piece": "xeste-4", "skin": ASHLAR, "cap": ASHLAR_CAP, "floors": (15.1, 18.3, 21.5, 24.7), "band": True, "cut": 21.35, "open": {"escalera": 1},
        "start": {"o": 1, "1": 1, "2": 1, "3": 1, "c": 1, "4": 1, "5": 1, "escalera": 1, "sala": 1},
        "found": [([(-6, -36), (11.3, -36), (11.3, -9), (-6, -9)], 20.5), ([(11.3, -36), (27, -36), (27, -9), (11.3, -9)], 19.2)],
        "cover": [([(-6, -20.2), (9.75, -21.15), (10.3, -35), (27, -35), (27, -8), (-6, -8)], 24.8), ([(-6, -20), (4.4, -20), (4.4, -8), (-6, -8)], 21.6),
                  ([(13.8, -36), (27, -36), (27, -23.2), (13.8, -22.4)], 28.0)],
        "skins": {"escalera": WHITE},
    },
    "damas": {
        "piece": "damas", "floors": (22.5, 25.4, 28.3, 31.2), "found": [([(-18, 58), (-8.2, 58), (-8.2, 86), (-18, 86)], 29.2), ([(-8.2, 58), (4, 58), (4, 86), (-8.2, 86)], 26.4)],
        "cut": 30.9, "open": {"1": 2, "luz": 0}, "skins": {"1": WHITE, "luz": CREAM}, "floor": {"1": FLAGS},
        "cover": [([(-18, 60), (4, 60), (4, 79.75), (-18, 79.75)], 31.2), ([(-18, 78), (-9.0, 78), (-9.0, 86), (-18, 86)], 31.2), ([(-4.15, 78), (4, 78), (4, 86), (-4.15, 86)], 31.2)],
    },
    "tinajas": {
        "piece": "tinajas", "floors": (24.1, 27.1), "found": [(None, 25.7)], "cut": 26.6, "open": {"A1": 0, "A2": 0, "A3": 0}, "drop": {"A2": -0.8, "A3": -0.8},
        "cover": [([(0, 95), (9.0, 95), (9.0, 112), (0, 112)], 27.2)], "skins": {"A1": CREAM, "A2": CLAY, "A3": CLAY}, "floor": {"A1": FLAGS, "A2": EARTH, "A3": EARTH},
    },
    "gamma-norte": {"piece": "otras-casas", "floors": (20.4, 23.4, 26.3), "found": [(None, 22.7)], "cover": [(None, 26.3), ([(-32, -4), (-22, -4), (-22, 3.4), (-32, 3.4)], 23.5)]},
    "gamma-sur": {"piece": "otras-casas", "floors": (19.3, 22.3, 25.2), "found": [(None, 21.5)], "cover": [(None, 25.2)]},
    "xeste-4-norte": {"piece": "otras-casas", "floors": (18.5, 21.4, 24.3), "found": [(None, 20.7)], "cover": [(None, 21.5), ([(-10, -19), (-3.9, -19), (-3.9, -8), (-10, -8)], 24.3)]},
    "casa-sur": {"piece": "otras-casas", "floors": (17.8, 20.8, 23.7), "found": [(None, 20.1)], "cover": [(None, 23.7), ([(-5, -28), (0, -28), (0, -20), (-5, -20)], 20.9)]},
    "xeste-2": {"piece": "otras-casas", "skin": ASHLAR, "cap": ASHLAR_CAP, "floors": (15.6, 18.8, 22.0, 25.2), "band": True, "found": [(None, 20.9)],
                "cover": [([(17.95, 21), (31, 21), (31, 27), (17.95, 27)], 25.3), ([(5, 17), (18, 17), (18, 27.5), (5, 27.5)], 22.3)]},
    "edificio-e": {"piece": "otras-casas", "floors": (17.0, 20.0, 22.9), "found": [(None, 19.2)], "cover": [(None, 23.0)]},
    "casa-al-este-de-dactilos": {"piece": "otras-casas", "floors": (22.4, 25.4, 28.3), "found": [(None, 24.6)], "cover": [(None, 28.3)]},
    "theta": {"piece": "otras-casas", "floors": (22.2, 25.2, 28.1), "found": [(None, 24.3)], "cover": [(None, 28.1), ([(-20.4, 57), (-14, 57), (-14, 61), (-20.4, 61)], 25.3)]},
    "casa-del-ancla": {"piece": "otras-casas", "floors": (22.0, 24.9, 27.8), "found": [(None, 24.1)], "cover": [(None, 27.8)]},
}


def tone(rng, color, low=0.88, high=1.1):
    return tuple(np.clip(np.array(color) * rng.uniform(low, high), 0, 1))


def frame(kit, piece, p, t, n, wide, z0, z1, lights, rng, door=False):
    """Marco de piedra clara y, en las ventanas anchas, postes de madera entre los huecos."""
    part, tuff = kit.part("plain", piece, 2.0), tone(rng, W.TUFF)
    for side in (-1, 1):
        W.slab(part, p + side * t * (wide / 2 + 0.1), t, n, 0.2, z0 - (0 if door else 0.12), z1, 0.04, tone(rng, tuff))
    W.slab(part, p, t, n, wide + 0.55, z1, z1 + 0.2, 0.06, tone(rng, tuff))
    if not door:
        W.slab(part, p, t, n, wide + 0.45, z0 - 0.15, z0, 0.1, tone(rng, tuff))
    for k in range(1, lights):
        q = p + t * wide * (k / lights - 0.5) - n * 0.2
        W.slab(part, q, t, n, 0.13, z0, z1, 0.08, tone(rng, W.WOOD, 0.8, 1.2), back=0.08)


def quoins(kit, piece, contour, z0, z1, rng):
    """Esquinas de piedra tallada: sillares largos y cortos, alternados."""
    r = W.ccw(contour)
    part = kit.part("sillar", piece, 1.5)
    for a, b, c in zip(np.roll(r, 1, 0), r, np.roll(r, -1, 0)):
        u, v = (b - a) / np.linalg.norm(b - a), (c - b) / np.linalg.norm(c - b)
        turn = u[0] * v[1] - u[1] * v[0]
        if not 0.75 < turn <= 1.01 or min(np.linalg.norm(b - a), np.linalg.norm(c - b)) < 1.4:
            continue
        nu, nv, z, k = np.array([u[1], -u[0]]), np.array([v[1], -v[0]]), z0, 0
        corner = b + (nu + nv) * 0.03 / (1 + float(nu @ nv))
        while z < z1 - 0.2:
            h = min(rng.uniform(0.32, 0.46), z1 - z)
            la, lb = (0.66, 0.36) if k % 2 else (0.36, 0.66)
            q = [corner - u * la * rng.uniform(0.9, 1.1), corner, corner + v * lb * rng.uniform(0.9, 1.1)]
            pts = [(*q[i], zz) for zz in (z + 0.012, z + h - 0.012) for i in range(3)]
            part.add(pts, [(0, 1, 4, 3), (1, 2, 5, 4)], tuple(np.array((1.0, 0.98, 0.95)) * rng.uniform(0.82, 1.08)))
            z, k = z + h, k + 1


def fresco(kit, key, piece, a, b, z0, high, wide=None, shift=0.0, off=0.02):
    """Pintura pegada a un muro. `a` y `b` son sus extremos, vistos desde el cuarto: de izquierda a derecha."""
    a, b = np.array(a, float), np.array(b, float)
    long = np.linalg.norm(b - a)
    t = (b - a) / long
    n = np.array([t[1], -t[0]])
    wide = min(wide or long, long)
    s = (long - wide) / 2 + shift
    p, q = a + t * s + n * off, a + t * (s + wide) + n * off
    u0, v0, u1, v1 = SHEETS[key]
    kit.part("frescos", piece, 3.0).add([(*p, z0), (*q, z0), (*q, z0 + high), (*p, z0 + high)], [(0, 1, 2, 3)], uv=[np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])])


def wall_of(room, way):
    """Pared del cuarto que mira hacia fuera en la dirección `way`: sus extremos vistos desde dentro."""
    r = W.ccw(room)
    way = np.array(way, float) / np.hypot(*way)
    best = max(range(len(r)), key=lambda i: float(np.dot(np.array([(r[(i + 1) % len(r)] - r[i])[1], -(r[(i + 1) % len(r)] - r[i])[0]]), way)))
    return r[(best + 1) % len(r)], r[best]


def steps(kit, piece, a, b, wide, z0, z1, color):
    """Escalera recta de `a` a `b`, con los peldaños macizos hasta abajo."""
    a, b = np.array(a, float), np.array(b, float)
    n = max(2, int(round((z1 - z0) / 0.2)))
    part = kit.part("plain", piece, 2.0)
    for i in range(n):
        p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
        part.prism([tuple(k) for k in W.ccw(W.bar(p, q, wide))], z0 - 0.1, z0 + (z1 - z0) * (i + 1) / n, color)


def openings(kind, i, street, floors):
    """Alturas y número de huecos de una abertura en la planta `i`. Nada si en esa planta no hay."""
    f = floors[i]
    up = {"v": (f + 0.85, f + 2.0), "x": (f + 0.85, f + 2.0), "puerta": (f + 0.85, f + 2.0), "v2": (f + 0.55, f + 2.0), "n5": (f + 0.78, f + 2.03), "o5": (f + 0.78, f + 2.03),
          "grande": (f + 0.6, f + 2.15), "gran": (f + 0.6, f + 2.25)}
    low = {"puerta": (street, street + 2.05), "bajo": (street + 0.45, street + 0.95), "n3": (f + 1.2, f + 2.3), "tienda": (street + 0.1, street + 1.25), "molino": (street + 0.75, street + 1.6),
           "triple": (street + 0.75, street + 1.85), "v": (street + 0.55, street + 1.1), "gran": (f + 0.7, f + 2.3)}
    return (low if i == 0 else up).get(kind)


def raise_house(kit, relief, name, spec, seed):
    import town  # aquí, porque `town` usa este programa

    rng = np.random.default_rng(seed)
    shape = P.MAP["plantas"][name]
    out, rooms, piece = W.ccw(shape["contorno"]), shape["cuartos"], spec["piece"]
    floors, cut = spec["floors"], spec.get("cut", spec["found"][0][1])
    skin, cap = spec.get("skin", RUBBLE), spec.get("cap", CAP)
    ground = [float(relief.height(*(a + (b - a) * k / 4))) for a, b in zip(out, np.roll(out, -1, 0)) for k in range(4)]
    low = min(min(ground), floors[0] + min(spec.get("drop", {}).values(), default=0)) - 0.7
    plan = W.Plan(spec.get("density", 2.0))
    # Lo que falta: muros hasta el techo donde lo hay, o hasta el corte. Va revocado; lo hallado enseña la piedra.
    coat = spec.get("coat", OUTSIDE[seed % len(OUTSIDE)])
    if cut > min(z for _, z in spec["found"]):
        for area, z in spec["found"]:
            plan.add(out if area is None else area, z, cut, coat, CORE, UP, 1, out)
    for area, top in spec["cover"]:
        area = out if area is None else area
        base = min(z for _, z in spec["found"])
        plan.add(area, base, top - 0.25, coat, ROOF, UP, 1, out)
        plan.add(W.grow(out, 0.2), top - 0.25, top, SLAB, ROOF, UP, 1, area)
        plan.room(area, top, top + 5, coat, None, found=False)
        if len(area) == 4:
            town.edging(kit, area, top, ROOF[1], rng, UP, 2.0, out)
    # Muros que bajamos más para ver un cuarto por ese lado.
    for key, way, z in spec.get("low", ()):
        r = np.array(rooms[key], float)
        reach = 1.35 * np.array(way, float)
        plan.room(np.vstack([r.min(0) + np.minimum(reach, 0) - 0.02, [r.max(0)[0] + max(reach[0], 0), r.min(0)[1] + min(reach[1], 0)], r.max(0) + np.maximum(reach, 0) + 0.02, [r.min(0)[0] + min(reach[0], 0), r.max(0)[1] + max(reach[1], 0)]]), z, cut + 4, coat, CORE, found=False)
    # Lo hallado, con el borde de arriba roto.
    for area, z in spec["found"]:
        plan.add(out if area is None else area, low, z, skin, cap, piece, 0, out)
        side = out[1] - out[0]
        turn = np.degrees(np.arctan2(side[1], side[0]))
        c, reach = out.mean(0), np.ptp(out, 0).max() * 0.75
        top = max([cut] + [q for _, q in spec["cover"]]) - 0.35
        for i in np.arange(-reach, reach, 1.9):
            for j in np.arange(-reach, reach, 1.9):
                h = rng.choice([0, 0, 0.3, 0.6, 0.95])
                a = np.radians(turn)
                at = c + [i * np.cos(a) - j * np.sin(a), i * np.sin(a) + j * np.cos(a)]
                cell = W.rect(at, (1.9, 1.9), turn)
                if h and z + h <= top and (area is None or inside(np.array(area, float), *at)) and near(out, at) < 1.3:
                    plan.add(cell, z, z + h, skin, cap, piece, 0, out)
    # Cuartos, planta por planta.
    tops = max(z for _, z in spec["found"]) + 1.2
    skins, paving, start = spec.get("skins", {}), spec.get("floor", {}), spec.get("start", {})
    plain = [CLAY, CREAM, CLAY, OCHRE, ROSE, CREAM]
    for k, (key, r) in enumerate(rooms.items()):
        drop, first = spec.get("drop", {}).get(key, 0), start.get(key, 0)
        sky = spec.get("open", {}).get(key)
        for i in range(first, len(floors)):
            z0 = floors[i] + (drop if i == 0 else 0)
            if sky is not None and i == sky:
                plan.room(r, z0, max(floors[-1], cut) + 4, skins.get(key, CREAM), paving.get(key, EARTH), found=False)
                break
            z1 = (floors[i + 1] if i + 1 < len(floors) else floors[i] + 3) - 0.3
            if z0 < tops:
                plan.room(r, z0, min(z1, tops), plain[(k + i) % 6], EARTH)
    # Puertas y ventanas.
    frames, holes = [], P.MAP["huecos"][name]
    for x, y, wide, kind in holes:
        beside = {k for a, b, _, k in holes if 0 < np.hypot(a - x, b - y) < 1.6}
        rect, p, t, n = W.opening(out, (x, y), wide, 1.45)
        street = round(float(relief.height(*(p + 0.7 * n))) + 0.04, 2)
        height = top_at(spec, p - n * 0.4, cut)
        for i, f in enumerate(floors):
            z = openings(kind, i, street, floors)
            if (kind == "v" and i == 0 and beside & {"bajo", "puerta"}) or (kind == "puerta" and i and beside & {"v2", "v", "x"}):
                continue
            if z is None or z[1] > height - 0.25 or (i == 0 and (z[1] > floors[1] - 0.3 or z[0] < floors[0] - 0.4 or street > f + 1.6 and kind != "bajo")):
                continue
            w = min(wide, 1.0) if kind == "puerta" and i else min(wide, 0.62) if kind == "v" and i == 0 else wide
            kept = next((q for area, q in spec["found"] if area is None or inside(np.array(area, float), *(p - n * 0.3))), 0)
            behind = p - n * 1.3
            through = z[0] < kept or any(spec.get("open", {}).get(k, 9) <= i and inside(np.array(r, float), *behind) for k, r in rooms.items())
            rect = W.opening(out, (x, y), w, 1.45 if through else 0.4)[0]
            plan.hole(rect, z[0], z[1], ("revoque", (0.9, 0.86, 0.8)), BLACK, n)
            lights = {"n5": 4, "o5": 4, "triple": 3, "grande": 3, "gran": 2, "v2": 2, "tienda": 1}.get(kind, 2 if w > 1.3 else 1)
            frames.append((piece if (z[0] + z[1]) / 2 < kept + 0.3 else UP, p, t, n, w, z[0], z[1], lights, kind == "puerta" and i == 0))
    plan.build(kit)
    for who, *rest in frames:
        frame(kit, who, *rest[:-1], rng, rest[-1])
    if skin is RUBBLE:
        for area, z in spec["found"]:
            quoins(kit, piece, out, min(ground) - 0.1, z, rng) if area is None else None
    # Hiladas que sobresalen a la altura de cada suelo y aleros del techo.
    for a, b in zip(out, np.roll(out, -1, 0)):
        long = np.linalg.norm(b - a)
        t = (b - a) / long
        n, m = np.array([t[1], -t[0]]), (a + b) / 2
        if long < 1:
            continue
        for i, f in enumerate(floors[1:], 1):
            count = max(1, int(long / 3))
            for k in range(count):  # por tramos, porque un lado puede tener varias alturas
                q = a + t * long * (k + 0.5) / count
                top, kept = top_at(spec, q - n * 0.4, cut), next((z for area, z in spec["found"] if area is None or inside(np.array(area, float), *(q - n * 0.4))), 0)
                if spec.get("band") and f + 0.1 < top - 0.4:
                    W.slab(kit.part("sillar", piece if f < kept else UP, 1.5), q, t, n, long / count + 0.02, f - 0.14, f + 0.1, 0.09, (1.06, 1.02, 0.96))
                if i == 1 and roofed(spec, q - n * 0.4) and not other_house(name, q + n * 0.5, top):
                    PROPS.append(("vigas", *(q + n * 0.02), top - 0.42, np.degrees(np.arctan2(n[1], n[0])), UP, (1, min(1.0, long / count / 3.0), 1)))
    for area, top in spec["cover"]:
        ROOFS.append((out if area is None else np.array(area, float), out, top, UP))
    return plan


def near(contour, at):
    """Metros de un punto al borde, o cero si está dentro."""
    if inside(contour, *at):
        return 0.0
    a, t, _, s = W.side_of(contour, at)
    return float(np.linalg.norm(at - a - t * s))


def top_at(spec, at, cut):
    """Altura del muro acabado en un punto: la del último techo que lo tapa, o la del corte."""
    top = cut
    for area, z in spec["cover"]:
        if area is None or inside(np.array(area, float), *at):
            top = z
    return top


def roofed(spec, at):
    return any(area is None or inside(np.array(area, float), *at) for area, _ in spec["cover"])


def other_house(name, at, top):
    """Si al otro lado del muro hay otra casa hallada tan alta como esta: ahí no cabe alero."""
    for other, shape in P.MAP["plantas"].items():
        if other != name and near(W.ccw(shape["contorno"]), at) < 0.25 and top_at(SPEC[other], at, SPEC[other].get("cut", 0)) > top - 0.5:
            return True
    return False


# --- Pinturas y dentro de las casas ---------------------------------------------------------------
NORTH, EAST, SOUTH, WEST = (0, 1), (1, 0), (0, -1), (-1, 0)


def local(x, y):
    """Dirección de la Casa Oeste pasada al plano."""
    a = np.radians(35.27)
    return (x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a))


def paint(kit):
    rooms = {k: {q: np.array(r, float) for q, r in v["cuartos"].items()} for k, v in P.MAP["plantas"].items()}
    # Casa Oeste, sala 5. El suelo de arriba está a 24,45.
    five, f = rooms["casa-oeste"]["5"], SPEC["casa-oeste"]["floors"][1]
    n, w, s, e = (wall_of(five, local(*d)) for d in ((0, 1), (-1, 0), (0, -1), (1, 0)))
    wide = lambda q: float(np.linalg.norm(np.subtract(*q)))  # noqa: E731
    fresco(kit, "pescador-a", "pescadores", *n, f + 0.72, 1.32, 0.74, wide(n) / 2 - 0.39)
    fresco(kit, "pescador-b", "pescadores", *w, f + 0.72, 1.32, 0.74, -wide(w) / 2 + 0.39)
    fresco(kit, "flota", "flota", *s, f + 2.1, 0.46)
    fresco(kit, "guerreros", "flota", *n, f + 2.1, 0.46)
    fresco(kit, "rio", "flota", *e, f + 2.1, 0.20)  # el del este es más bajo que los otros dos [D16]
    for q, side in ((n, -1), (w, 1)):
        for k in range(2):
            fresco(kit, "marmol", "casa-oeste", *q, f + 0.02, 0.7, 1.5, side * (wide(q) / 2 - 0.77 - 1.5 * k), 0.015)
    # La Primavera, en tres paredes de Delta 2.
    room, f = rooms["delta-este"]["2"], SPEC["delta-este"]["floors"][0]
    fresco(kit, "primavera-larga", "primavera", *wall_of(room, WEST), f + 0.42, 2.25)
    fresco(kit, "primavera-a", "primavera", *wall_of(room, NORTH), f + 0.42, 2.25)
    fresco(kit, "primavera-b", "primavera", *wall_of(room, SOUTH), f + 0.42, 2.25)
    # Azafrán: muros norte y este de la sala 3 de Xeste 3, en el primer piso.
    room, f = rooms["xeste-3"]["3"], SPEC["xeste-3"]["floors"][1]
    fresco(kit, "azafran-norte", "azafran", *wall_of(room, NORTH), f + 0.55, 2.35, 5.6)
    fresco(kit, "azafran-este", "azafran", *wall_of(room, EAST), f + 0.55, 2.35, 4.7)
    # Antílopes, en Beta 1; monos, en su propio panel de yeso en Beta 6.
    room, f = rooms["beta"]["1"], SPEC["beta"]["floors"][1]
    fresco(kit, "antilopes", "beta", *wall_of(room, WEST), f + 0.3, 2.1, 2.5)
    room, f = rooms["beta"]["6"], SPEC["beta"]["floors"][0]
    corner = wall_of(room, NORTH)[0]
    kit.part("revoque", "monos", 3.0).prism([tuple(k) for k in W.rect(corner, (0.36, 0.36))], f - 0.1, f + 4.64, WHITE[1])
    for way, key in ((NORTH, "monos-a"), (WEST, "monos-b")):
        a, b = wall_of(room, way)
        t = (b - a) / np.linalg.norm(b - a)
        n = np.array([t[1], -t[0]])
        q = [a - t * 0.02 + n * 0.16, a - t * 0.02 - n * 0.1, b + t * 0.02 - n * 0.1, b + t * 0.02 + n * 0.16]
        kit.part("revoque", "monos", 3.0).prism([tuple(k) for k in W.ccw(q)], f - 0.1, f + 4.6, WHITE[1])
        fresco(kit, key, "monos", a, b, f + 2.2, 2.2, off=0.18)
    # Bordillo del patio de luz de la Casa de las Damas, para que se entienda el hueco del techo.
    well, top = W.ccw(rooms["damas"]["luz"]), top_at(SPEC["damas"], np.mean(rooms["damas"]["luz"], 0), 0)
    for a, b in zip(well, np.roll(well, -1, 0)):
        t = (b - a) / np.linalg.norm(b - a)
        n = np.array([t[1], -t[0]])
        kit.part("cal", UP, 3.0).prism([tuple(k) for k in W.ccw([a, b + t * 0.22, b + t * 0.22 + n * 0.22, a + n * 0.22])], top - 0.1, top + 0.34, WHITE[1])
    # Damas y papiros, en el piso más alto; procesión, en la escalera de Xeste 4.
    room, f = rooms["damas"]["1"], SPEC["damas"]["floors"][2]
    fresco(kit, "damas", "damas", *wall_of(room, NORTH), f + 0.35, 2.1, 3.0)
    fresco(kit, "papiros", "damas", *wall_of(room, WEST), f + 0.35, 2.1, 2.2)
    room, f = rooms["xeste-4"]["escalera"], SPEC["xeste-4"]["floors"][1]
    fresco(kit, "procesion", "xeste-4", *wall_of(room, (0.26, 0.97)), f + 0.75, 1.95, 5.3)


# --- Calles, plazas y hueco del terreno -------------------------------------------------------------
def band(line, wide):
    """Contorno de una calle, con sus esquinas a inglete."""
    p = np.array(line, float)[:, :2]
    d = np.diff(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    side = np.c_[-d[:, 1], d[:, 0]]
    m = np.vstack([side[:1], side[:-1] + side[1:], side[-1:]])
    m /= np.linalg.norm(m, axis=1, keepdims=True)
    k = wide / 2 / np.maximum((m * np.vstack([side, side[-1:]])).sum(1), 0.5)[:, None]
    return W.ccw(np.vstack([p + m * k, (p - m * k)[::-1]]))


def areas():
    """Contornos de lo pavimentado, por pieza, y de lo que lleva suelo propio."""
    paved = [("plaza", W.ccw(P.SQUARES["triangular"]["ring"]))] + [("calles", W.ccw(P.SQUARES[k]["ring"])) for k in ("cenotafio", "cuernos")]
    paved += [("calles", band(q["line"], q["wide"] + 0.9)) for q in P.STREETS.values()]
    houses = [W.grow(v["contorno"], -0.2) for k, v in P.MAP["plantas"].items()]
    return paved, houses, band(P.DRAIN["line"], P.DRAIN["wide"])


def split(rings, extra=()):
    """Une varios contornos en una sola malla de triángulos, con puntos sueltos dentro."""
    points, sides = [], []
    for r in rings:
        n = len(r)
        sides += [(len(points) + i, len(points) + (i + 1) % n) for i in range(n)]
        points += [Vector(p) for p in r]
    v, _, f, _, _, _ = delaunay_2d_cdt(points + [Vector(p) for p in extra], sides, [], 0, 0.02)
    v, f = np.array([tuple(p) for p in v]), np.array([list(t) for t in f])
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    back = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]) < 0
    f[back] = f[back][:, ::-1]
    return v, f, v[f].mean(1)


def hole(relief):
    """Hueco del terreno: todo lo que tiene suelo propio. Son los puntos y lados que pide `ground.terrain`."""
    paved, houses, _ = areas()
    rings = [r for _, r in paved] + houses
    v, f, m = split(rings)
    within = np.zeros(len(f), bool)
    for r in rings:
        within |= inside(r, m[:, 0], m[:, 1])
    edges = {}
    for t in f[within]:
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            edges[(a, b)] = True
    rim = [(a, b) for a, b in edges if (b, a) not in edges]
    used = sorted({i for e in rim for i in e})
    index = {i: k for k, i in enumerate(used)}
    p = v[used]
    return np.c_[p, relief.height(p[:, 0], p[:, 1])], np.array([(index[a], index[b]) for a, b in rim]), 0.45


def streets(kit, relief):
    """Losas de calles y plazas, pegadas al relieve, y el tramo abierto de la alcantarilla."""
    paved, houses, drain = areas()
    rng = np.random.default_rng(5)
    box = np.vstack([r for _, r in paved])
    grid = np.array([(x, y) for x in np.arange(*np.r_[box.min(0)[0], box.max(0)[0]], 1.3) for y in np.arange(*np.r_[box.min(0)[1], box.max(0)[1]], 1.3)]) + 0.0
    grid += rng.uniform(-0.25, 0.25, grid.shape)
    keep = np.zeros(len(grid), bool)
    for _, r in paved:
        keep |= inside(r, grid[:, 0], grid[:, 1])
    v, f, m = split([r for _, r in paved] + houses + [drain], grid[keep])
    z = relief.height(v[:, 0], v[:, 1])
    solid = inside(drain, m[:, 0], m[:, 1])
    for r in houses:
        solid |= inside(r, m[:, 0], m[:, 1])
    taken = solid.copy()
    for piece, r in paved:
        own = inside(r, m[:, 0], m[:, 1]) & ~taken
        taken |= own
        kit.part("losas", piece, 1.4).add(np.c_[v, z], [tuple(t) for t in f[own]], (1.22, 1.18, 1.1))
    # Alcantarilla: paredes de piedra, fondo con agua y las losas levantadas, apoyadas a un lado.
    line = np.array(P.DRAIN["line"], float)
    part, deep = kit.part("muro", "calles", 3.0), P.DRAIN["deep"]
    for a, b in zip(drain, np.roll(drain, -1, 0)):
        za, zb = (float(relief.height(*q)) for q in (a, b))
        part.add([(*a, za), (*b, zb), (*b, zb - deep), (*a, za - deep)], [(0, 1, 2, 3)], (1.0, 0.94, 0.88))
    z = [float(relief.height(*q)) - deep + 0.03 for q in drain]
    kit.part("plain", "calles", 3.0).add([(*q, h) for q, h in zip(drain, z)], [tuple(range(len(drain)))], srgb(128, 142, 132))
    t = (line[1] - line[0]) / np.linalg.norm(line[1] - line[0])
    side = np.array([-t[1], t[0]])
    for k in range(5):
        q = line[0] + t * (0.7 + 1.12 * k) + side * -0.72
        h = float(relief.height(*q))
        c, s = t * 0.44, side * 0.10
        low = [(*(q - c + s), h), (*(q + c + s), h), (*(q + c * 0.94 - s * 1.6), h + 0.62), (*(q - c * 0.9 - s * 1.6), h + 0.58)]
        away = np.array([*(side * -0.13), 0.02])
        pts = [np.array(x) for x in low] + [np.array(x) + away for x in low]
        kit.part("losas", "calles", 1.4).add(pts, [(3, 2, 1, 0), (4, 5, 6, 7), (2, 6, 5, 1), (7, 6, 2, 3), (7, 3, 0, 4)], (1.1, 1.05, 1.0))


def furnish(kit, relief):
    """Lo que se halló dentro: columnas, bancos, escaleras, pilas y muebles. Las vasijas van en `PROPS`."""
    plain = lambda piece: kit.part("plain", piece, 2.5)  # noqa: E731
    stone, red = srgb(196, 184, 162), srgb(132, 58, 44)
    # Casa Oeste: columna de la sala 3, telar, tabiques, retrete y escalera.
    f = SPEC["casa-oeste"]["floors"][1]
    x, y = casa(8.65, 3.25)
    plain("casa-oeste").lathe([(0.34, 0), (0.34, 0.16)], (x, y, f), 12, stone)
    plain(UP).lathe([(0.15, 0.16), (0.19, 2.5), (0.28, 2.52), (0.28, 2.68)], (x, y, f), 12, red)
    for a, b, h in (((5.45, 4.95), (5.45, 6.1), 2.6), ((5.45, 7.0), (5.45, 7.6), 2.6), ((0.96, 4.36), (3.87, 4.36), 2.6), ((1.9, 4.4), (1.9, 4.9), 2.0), ((2.8, 4.4), (2.8, 4.9), 2.0),
                    ((0.85, 2.03), (2.9, 2.03), 0.8), ((2.86, 2.03), (2.86, 1.3), 0.8)):
        kit.part("revoque", "casa-oeste", 3.0).prism([tuple(q) for q in W.ccw(W.bar(casa(*a), casa(*b), 0.14))], f, f + h, WHITE[1])
    for x0, x1, h in ((0.82, 1.35, 0.42), (1.52, 2.0, 0.42)):  # banco del retrete, con su ranura en medio
        plain("retrete").prism([tuple(q) for q in W.ccw(ring((x0, 0.52), (x1, 0.52), (x1, 1.0), (x0, 1.0)))], f, f + h, stone)
    plain("retrete").prism([tuple(q) for q in W.ccw(ring((1.35, 0.52), (1.52, 0.52), (1.52, 1.0), (1.35, 1.0)))], f, f + 0.05, W.DARK)
    kit.part("losas", "retrete", 3.0).prism([tuple(q) for q in W.ccw(ring((0.82, 0.5), (2.78, 0.5), (2.78, 1.92), (0.9, 1.92)))], f - 0.05, f + 0.02, FLAGS[1])
    steps(kit, "casa-oeste", casa(14.3, 0.3), casa(14.05, 5.2), 1.15, f - 1.9, f, stone)
    # Molino y mostrador de la tienda.
    f = SPEC["delta-sur"]["floors"][0]
    a, b = wall_of(P.MAP["plantas"]["delta-sur"]["cuartos"]["15"], EAST)
    m = (np.array(a) + b) / 2
    plain("tienda").box((*(m + [-0.9, 0.1]), f), (1.1, 1.5, 0.62), -8, 0.95, stone)
    plain("tienda").box((*(m + [-0.9, 0.1]), f + 0.62), (0.45, 0.8, 0.12), -8, 0.8, srgb(88, 82, 80))
    r = np.array(P.MAP["plantas"]["delta-sur"]["cuartos"]["16"], float)
    c = r.mean(0)
    plain("tienda").lathe([(0.3, 0), (0.3, 0.18)], (*c, f), 12, stone)
    plain(UP).lathe([(0.14, 0.18), (0.18, 2.6), (0.27, 2.62), (0.27, 2.78)], (*c, f), 12, red)


def build(kit, relief):
    PROPS.clear()
    ROOFS.clear()
    for k, (name, spec) in enumerate(SPEC.items()):
        raise_house(kit, relief, name, spec, 40 + k)
    paint(kit)
    streets(kit, relief)
    furnish(kit, relief)
