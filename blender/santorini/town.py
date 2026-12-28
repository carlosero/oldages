"""Lo supuesto de la ciudad: las casas que faltan por excavar, el taller de metal y los cuernos de la entrada.

Las casas imitan a las halladas: muros revocados, dos o tres alturas, techo plano de tierra y ventanas a la calle.
Dónde está cada una sale de `lots.py`.
"""

import numpy as np

import found
import lots
import plan as P
import walls as W
from comun.shapes import glowing, srgb

ROOF, SLAB = found.ROOF, found.SLAB
STOREY = 2.9
# Siempre enlucidas: la piedra a la vista queda para lo hallado.
COATS = [("revoque", (1.0, 0.99, 0.97)), ("revoque", (0.92, 0.85, 0.77)), ("cal", (1.0, 1.0, 0.99)), ("cal", (0.96, 0.9, 0.8)), ("cal", (1.06, 0.84, 0.5)),
         ("cal", (1.02, 0.7, 0.54)), ("cal", (0.84, 0.52, 0.4)), ("cal", (0.72, 0.84, 0.94))]
SHARE = [0.13, 0.10, 0.31, 0.19, 0.11, 0.08, 0.04, 0.04]
ROOFS = [(1.0, 0.99, 0.97), (0.90, 0.88, 0.85), (0.80, 0.71, 0.61), (0.92, 0.80, 0.66), (0.70, 0.68, 0.67)]  # tierras distintas
MUD, FRESH = ("revoque", (0.80, 0.72, 0.62)), (0.56, 0.47, 0.39)  # borde alisado a mano y barro recién puesto
WORKS = [(-46, 70), (20, 66), (40, -54), (62, 146)]  # casas con el techo a medio hacer: las más cercanas a estos puntos


def halves(ring, rng, parts):
    """Parte una casa en cuerpos de distinta altura, cortando siempre por su lado más largo."""
    out = [np.asarray(ring, float)]
    while len(out) < parts:
        k = max(range(len(out)), key=lambda i: lots.area(out[i]))
        r = out.pop(k)
        side = np.roll(r, -1, 0) - r
        t = side[np.argmax(np.linalg.norm(side, axis=1))]
        t = t / np.linalg.norm(t)
        along = r @ t
        at = along.min() + np.ptp(along) * rng.uniform(0.36, 0.64)
        pair = [lots.tidy(lots.clip(r, t * at, way * t), 0.5) for way in (1, -1)]
        pair = [q for q in pair if len(q) >= 3 and lots.area(q) > 9]
        if len(pair) < 2:
            out.append(r)
            break
        out += pair
    return out


def shape(lot, height, rng):
    """Cuerpos de una casa: contorno, suelo, pie, enlucido, tierra del techo, patio y lista de (número, contorno, alto)."""
    r, size = W.ccw(lot["ring"]), lots.area(lot["ring"])
    edge = np.vstack([a + (b - a) * np.linspace(0, 1, 6)[:-1, None] for a, b in zip(r, np.roll(r, -1, 0))])
    ground = height(edge[:, 0], edge[:, 1])
    floor, low = float(ground.mean() + 0.45 * (ground.max() - ground.mean())) + 0.1, float(ground.min()) - 0.5
    coat = COATS[rng.choice(len(COATS), p=SHARE)]
    parts = halves(r, rng, 1 if size < 70 else 2 if size < 150 else 3)
    odds = [0.34, 0.5, 0.16] if lot["far"] else [0.2, 0.52, 0.28]
    tall = [int(rng.choice([1, 2, 3], p=odds)) for _ in parts]
    if len(parts) > 1 and len(set(tall)) == 1:
        tall[0] = tall[0] % 3 + 1
    tall = [min(n, P.LOW.get(lot["block"], 3)) for n in tall]
    yard = int(np.argmin(tall)) if len(parts) > 1 and rng.random() < 0.3 else -1
    earth = np.array(ROOFS[rng.choice(len(ROOFS), p=[0.3, 0.28, 0.18, 0.14, 0.1])])
    bodies = []
    for k, (area, n) in enumerate(zip(parts, tall)):
        top = floor + STOREY * n + rng.uniform(-0.25, 0.3)
        bodies.append([k, area, floor + 1.9 if k == yard else top])
    return r, floor, low, coat, earth, yard, bodies


def edging(kit, area, top, tone, rng, piece, density, within=None):
    """Borde de barro alisado, en chaflán, alrededor de un techo, y remiendos de otro tono.

    Con `within`, el techo es el trozo de esa casa que cae dentro de `area`, y solo lleva borde por fuera.
    """
    ring = W.ccw(area if within is None else within)
    out, inn = W.grow(ring, 0.17 if within is None else 0.2), W.grow(ring, -0.34)
    mud, part = tuple(np.minimum(np.array(MUD[1]) * rng.uniform(0.85, 1.2) * (0.5 + 0.5 * np.array(tone)), 1.0)), kit.part(MUD[0], piece, density)
    box, flat = W.ccw(area), W.grow(ring, -0.5)
    for i in range(len(ring)):
        k = (i + 1) % len(ring)
        lo, hi = 0.0, 1.0
        if within is not None:  # solo el tramo de esta fachada que tiene techo
            for a, b in zip(box, np.roll(box, -1, 0)):
                n = np.array([a[1] - b[1], b[0] - a[0]])
                u, v = (ring[i] - a) @ n, (ring[k] - a) @ n
                if u < 0 and v < 0:
                    lo, hi = 1.0, 0.0
                elif u < 0 or v < 0:
                    lo, hi = (max(lo, u / (u - v)), hi) if u < 0 else (lo, min(hi, u / (u - v)))
        if hi - lo < 0.05:
            continue
        a, b = (out[i] + (out[k] - out[i]) * t for t in (lo, hi))
        c, d = (inn[i] + (inn[k] - inn[i]) * t for t in (lo, hi))
        part.add([(*a, top - 0.02), (*b, top - 0.02), (*b, top + 0.14), (*a, top + 0.14), (*c, top + 0.01), (*d, top + 0.01)], [(0, 1, 2, 3), (3, 2, 5, 4)], mud)
    flat = flat if within is None else W.ccw(area)
    lo, hi = flat.min(0), flat.max(0)
    for _ in range(rng.choice([0, 1, 1, 2, 3])):
        c, size = rng.uniform(lo, hi), rng.uniform(0.5, 1.7)
        a = np.sort(rng.uniform(0, 2 * np.pi, 7))
        patch = np.c_[c[0] + size * np.cos(a) * rng.uniform(0.7, 1.2, 7), c[1] + size * 0.75 * np.sin(a) * rng.uniform(0.7, 1.2, 7)]
        if all(W.inside(flat, *q) and W.inside(W.grow(ring, -0.45), *q) for q in patch) and lots.area(patch) > 0.6 and np.diff(a).max() < 2.4 and a[0] + 2 * np.pi - a[-1] < 2.4:
            new = np.minimum(np.array(tone) * (rng.uniform(0.62, 0.86) if rng.random() < 0.65 else 1.16), 1.0)
            kit.part(ROOF[0], piece, density).add([(*q, top + 0.03) for q in patch], [tuple(range(7))], tuple(new))


def repair(kit, plan, area, top, coat, rng):
    """Techo a medio hacer: vigas a la vista, cañas encima, barro fresco en una parte y gente trabajando."""
    ring = W.ccw(area)
    inner = lots.shrink(ring, 0.42)
    plan.room(inner, top - 2.4, top + 3, coat, ("azotea", (0.62, 0.55, 0.48)), found=False)
    side = np.roll(ring, -1, 0) - ring
    t = side[np.argmax(np.linalg.norm(side, axis=1))]
    t = t / np.linalg.norm(t)
    n = np.array([-t[1], t[0]])
    along, part = ring @ t, kit.part("plain", "ciudad", 1.6)
    cuts = np.arange(along.min() + 0.55, along.max() - 0.4, 0.62)
    reed = np.array(srgb(182, 156, 104))
    spans = []
    for s in cuts:
        q = lots.clip(lots.clip(ring, t * (s - 0.02), t), t * (s + 0.02), -t)
        if len(q) >= 3:
            across = q @ n
            a, b = t * s + n * (across.min() + 0.1), t * s + n * (across.max() - 0.1)
            spans.append((a, b))
            part.tube([(*a, top - 0.40), (*b, top - 0.40)], 0.085, 5, tuple(np.array(W.WOOD) * rng.uniform(0.85, 1.2)))
    done = int(len(spans) * 0.62)
    (a, b), (c, d), strips = spans[0], spans[done], 17
    for i in range(strips):  # haces de cañas cruzados sobre las vigas, cada uno hasta donde llega
        u, v, more = i / strips, (i + 0.94) / strips, t * rng.uniform(-0.5, 0.35)
        q = [a + (b - a) * u, c + (d - c) * u + more, c + (d - c) * v + more, a + (b - a) * v]
        z = top - 0.30 + rng.uniform(0, 0.03)
        part.add([(*p, z) for p in q], [(0, 1, 2, 3), (3, 2, 1, 0)], tuple(reed * rng.uniform(0.68, 1.12)))
    clay = [spans[0][0], spans[done // 2][0], spans[done // 2][1], spans[0][1]]
    if lots.area(np.array(clay)) < 0:
        clay = clay[::-1]
    kit.part("azotea", "ciudad", 1.6).prism([tuple(q) for q in clay], top - 0.29, top - 0.16, FRESH)
    c = np.mean(clay, 0)
    turn = float(np.degrees(np.arctan2(t[1], t[0])))
    for kind, u, v, a, who in (("man-work-a", 0.5, 0.8, 20, "gente"), ("man-work-b", 0.9, -0.9, 150, "gente"), ("canasto-a", -0.6, 0.1, 0, "ciudad"), ("canasto-b", -0.9, 0.7, 0, "ciudad")):
        found.PROPS.append((kind, *(c + t * u + n * v), top - 0.16, turn + a, who, 1.0))
    a, b = spans[done + 1] if done + 1 < len(spans) else spans[-1]
    found.PROPS.append(("man-lino-stand", *((a + b) / 2 + t * 0.9), top - 2.4, turn, "gente", 1.0))


def house(kit, relief, lot, near_found):
    rng = np.random.default_rng(lot["seed"])
    r, floor, low, coat, earth, yard, bodies = shape(lot, relief.height, rng)
    tint = lambda k: (coat[0], tuple(np.array(coat[1]) * k))  # noqa: E731
    plan, bare = W.Plan(1.0), -1
    for k, area, top in sorted(bodies, key=lambda q: q[2]):
        if k == yard:
            plan.add(area, low, top, tint(rng.uniform(0.92, 1.0)), tint(0.84), "ciudad", 0, r)
        else:
            plan.add(area, low, top - 0.22, tint(rng.uniform(0.94, 1.06)), ROOF, "ciudad", 0, r)
            tone = np.minimum(earth * rng.uniform(0.86, 1.08), 1.0)
            if lot.get("works") and top == max(q[2] for q in bodies):
                repair(kit, plan, area, top, tint(1.0), rng)
                bodies[[q[0] for q in bodies].index(k)][2] = top - 0.4
                bare = k
                continue
            plan.add(W.grow(area, 0.17), top - 0.22, top, (SLAB[0], tuple(np.array(SLAB[1]) * rng.uniform(0.85, 1.2))), (ROOF[0], tuple(tone)), "ciudad")
            if lots.area(area) > 14 and np.linalg.norm(np.mean(area, 0) - (-5, 35)) < 135:
                edging(kit, area, top, tuple(tone), rng, "ciudad", 1.0)
    for k, area, top in bodies:
        inner = lots.shrink(area, 0.42)
        if k == yard and len(inner) > 2:
            plan.room(inner, floor, top + 9, tint(0.95), ("azotea", (0.8, 0.74, 0.68)))
        elif len(inner) > 2 and lots.area(area) > 26 and not (lot.get("works") and top == max(q[2] for q in bodies) - 0):
            found.ROOFS.append((np.asarray(area), r, top, "ciudad"))
    # Caseta de la escalera que sube al techo.
    if rng.random() < 0.42 and lot["block"] not in P.LOW:
        k, area, top = max(bodies, key=lambda q: q[2])
        side = np.roll(area, -1, 0) - area
        t = side[np.argmax(np.linalg.norm(side, axis=1))]
        turn = float(np.degrees(np.arctan2(t[1], t[0])))
        spot = lots.shrink(area, 1.7)
        if len(spot) > 2 and k != yard:
            at = spot[rng.integers(len(spot))]
            box = W.rect(at, (2.7, 2.1), turn)
            plan.add(box, top, top + 1.95, tint(0.98), ROOF, "ciudad")
            plan.add(W.grow(box, 0.14), top + 1.95, top + 2.13, SLAB, ROOF, "ciudad")
            found.PROPS.append(("puerta-a", *(at + np.array([t[1], -t[0]]) / np.linalg.norm(t) * 1.06), top, turn - 90, "ciudad", 0.82))
    plan.build(kit)

    def top_of(at):
        return next((z if k != yard else -1 for k, area, z in bodies if W.inside(area, *at)), -1)

    fronts = [i for i, s in enumerate(lot["street"]) if s]
    sides = list(zip(r, np.roll(r, -1, 0)))
    if len(sides) != len(lot["street"]):
        fronts = list(range(len(sides)))
    door = max(fronts, key=lambda i: np.linalg.norm(sides[i][1] - sides[i][0])) if fronts else -1
    for i in fronts:
        a, b = sides[i]
        long = float(np.linalg.norm(b - a))
        if long < 1.8:
            continue
        t = (b - a) / long
        n = np.array([t[1], -t[0]])
        turn = float(np.degrees(np.arctan2(n[1], n[0])))
        places = W.spots(long, rng.uniform(2.3, 3.2), 0.75)
        entry = rng.integers(len(places)) if i == door else -1
        for j, s in enumerate(places):
            s += rng.uniform(-0.25, 0.25)
            p = a + t * s
            top, street = top_of(p - n * 0.6), float(relief.height(*(p + n * 0.35)))
            if j == entry:
                found.PROPS.append(("puerta-a" if rng.random() < 0.6 else "puerta-b", *p, street - 0.04, turn, "ciudad", rng.uniform(0.96, 1.06)))
            for level in range(-1, 3):
                z = floor + STOREY * level + 0.95
                if z + 1.45 > top or z < street + (2.35 if j == entry else 0.55):
                    continue
                if level <= 0:
                    if rng.random() < 0.55:
                        found.PROPS.append(("ventana-c", *p, z + 0.35, turn, "ciudad", 1.0))
                elif rng.random() < 0.86:
                    kind = "ventana-b" if rng.random() < 0.22 and long > 3 else "ventana-a"
                    found.PROPS.append((kind, *p, z, turn, "ciudad", rng.uniform(0.9, 1.06)))
        # Cabezas de las vigas, debajo del alero.
        for k, area, top in bodies:
            if k in (yard, bare) or rng.random() < 0.12:
                continue
            ss = [s for s in np.arange(0.35, long - 0.3, 0.7) if abs(top_of(a + t * s - n * 0.5) - top) < 0.01]
            for q in range(0, len(ss) - 1, 4):
                run = ss[q:q + 4]
                m = a + t * (run[0] + run[-1]) / 2
                if len(run) > 1:
                    found.PROPS.append(("vigas", *m, top - 0.40, turn, "ciudad", (1, (run[-1] - run[0]) / 2.1, 1)))
    return bodies


def forge(kit, relief):
    """Patio del taller de metal: horno, fuelle, yunque de piedra, carbón y un techo ligero de cañas."""
    at, (w, d), turn = np.array(P.FORGE["at"]), P.FORGE["size"], P.FORGE["turn"]
    z = float(relief.height(*at))
    a = np.radians(turn)
    here = lambda x, y: (at[0] + x * np.cos(a) - y * np.sin(a), at[1] + x * np.sin(a) + y * np.cos(a))  # noqa: E731
    clay, wood, stone = srgb(168, 112, 78), W.WOOD, srgb(150, 144, 136)
    plan = W.Plan(1.6)
    for p, q, h in (((-w / 2, -d / 2), (-w / 2, d / 2), 2.2), ((-w / 2, d / 2), (w / 2, d / 2), 2.2), ((w / 2, d / 2), (w / 2, -0.8), 1.3), ((-w / 2, -d / 2), (0.4, -d / 2), 1.0)):
        plan.add(W.bar(here(*p), here(*q), 0.42, 0.2), z - 0.6, z + h, ("revoque", (1.0, 0.92, 0.84)), ("revoque", (0.84, 0.76, 0.68)), "taller")
    plan.build(kit)
    part = kit.part("plain", "taller", 1.6)
    # Horno de barro con la boca encendida.
    x, y = here(1.5, 1.1)
    part.lathe([(0.75, 0), (0.78, 0.5), (0.6, 1.0), (0.38, 1.3), (0.34, 1.34)], (x, y, z), 12, clay)
    part.lathe([(0.3, 1.3), (0.28, 1.31), (0.02, 1.32)], (x, y, z), 10, glowing(255, 126, 38, own=0.9))
    x, y = here(1.5, 0.28)
    part.box((x, y, z + 0.08), (0.42, 0.1, 0.4), turn, 0.9, glowing(255, 132, 44, own=0.9))
    for k, s in enumerate((-0.55, 0.55)):  # fuelles de piel con su boquilla de barro
        x, y = here(1.5 + s * 1.7, 0.4)
        part.blob((x, y, z + 0.2), (0.42, 0.34, 0.22), 0.12, k, srgb(118, 78, 52), 4, 8)
        part.tube([(x, y, z + 0.18), (*here(1.5 + s * 0.6, 0.62), z + 0.22)], [0.07, 0.045], 6, clay)
    x, y = here(-0.6, 0.2)
    part.box((x, y, z), (0.75, 0.6, 0.5), turn + 12, 0.9, stone)
    x, y = here(-0.6, 0.2)
    part.box((x, y, z + 0.5), (0.34, 0.12, 0.05), turn + 30, 1, srgb(196, 132, 74))
    x, y = here(3.1, 2.1)
    part.blob((x, y, z + 0.15), (0.85, 0.7, 0.5), 0.22, 4, srgb(44, 40, 40), 5, 9)
    # Techo de cañas sobre cuatro postes, por el lado del muro.
    for px, py in ((-3.4, 0.4), (-0.9, 0.4), (-3.4, 2.7), (-0.9, 2.7)):
        x, y = here(px, py)
        part.tube([(x, y, z), (x, y, z + (2.5 if py < 1 else 2.8))], 0.07, 6, wood)
    roof = [[(*here(px, py), z + 2.52 + 0.13 * (py - 0.4) + 0.04 * np.sin(px * 5)) for px in np.linspace(-3.9, -0.4, 8)] for py in (-0.2, 1.4, 3.1)]
    part.sheet(roof, [[tuple(np.array(srgb(176, 150, 98)) * (0.8 + 0.3 * ((i + j) % 2))) for j in range(7)] for i in range(2)])
    part.sheet(np.array(roof) - [0, 0, 0.06], srgb(112, 90, 60), flip=True)
    return here, z


def horns(kit):
    """Cuernos dobles de toba, encima de la entrada de Delta Este."""
    out = W.ccw(P.MAP["plantas"]["delta-este"]["contorno"])
    _, p, t, n = W.opening(out, (7.61, 31.19), 1, 1)
    top = found.top_at(found.SPEC["delta-este"], p - n * 0.4, 0)
    c, deep = p - n * 0.32, 0.17
    prof = [(-0.55, 0), (0.55, 0), (0.62, 0.95), (0.47, 0.98), (0.3, 0.42), (0.12, 0.3), (-0.12, 0.3), (-0.3, 0.42), (-0.47, 0.98), (-0.62, 0.95)]
    pts = [np.r_[c + t * x + n * s, top + z] for s in (deep, -deep) for x, z in prof]
    m, k = len(prof), srgb(226, 214, 192)
    quads = [(0, 1, 5, 6), (1, 2, 3, 4), (1, 4, 5), (0, 6, 7), (0, 7, 8, 9)]
    faces = quads + [tuple(m + i for i in reversed(q)) for q in quads] + [(i, m + i, m + (i + 1) % m, (i + 1) % m) for i in range(m)]
    kit.part("plain", "cuernos", 3.0).add(pts, faces, k)


def build(kit, relief):
    some = [q for q in lots.lots() if 60 < lots.area(q["ring"]) < 170]
    for at in WORKS:
        min(some, key=lambda q: np.linalg.norm(np.mean(q["ring"], 0) - at))["works"] = True
    for lot in lots.lots():
        house(kit, relief, lot, None)
    horns(kit)
    return forge(kit, relief)
