"""La Puerta de Ishtar y la calle de los leones, con su ladrillo vidriado.

Los animales salen de la hoja que dibuja `vidriado.py`. La primera fila es lo que se sabe que hubo a ras de calle; de
ahí para arriba no queda nada en pie, así que es de la otra pieza.
"""

from math import cos, hypot, pi, sin

import numpy as np

import calles as C
import vidriado as V
from babilonia import cap, ccw, facade, frame, parapet, tones
from comun.shapes import resample

PLAIN = (1.0, 1.0, 1.0)
STREET = 15.0  # nivel de la calle en la puerta [P21]
WAY = 4.6 / 2  # medio vano
ARCH = 9.7  # donde empieza la curva: con ella, unos 12 metros
AT = frame(*C.GATE, 360 - C.GATE_WAY)  # u hacia el este, v hacia el norte


def cells(part, a, b, za, zb, names, high=2.0, low=0.0, top=1.0, flip=False, wide=2.9, tone=PLAIN):
    """Una fila de casillas de la hoja sobre un muro que va de `a` a `b`, visto por la derecha de la marcha."""
    a, b = np.array(a, float), np.array(b, float)
    long = hypot(*(b - a))
    n = max(1, round(long / wide))
    for k in range(n):
        p, q = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
        h0, h1 = za + (zb - za) * k / n, za + (zb - za) * (k + 1) / n
        uv = V.corner(names[k % len(names)], flip, top, low)
        if long < 2.0:  # un trozo de casilla, para que el ladrillo no se estreche
            mid = uv[:, 0].mean()
            uv[:, 0] = mid + (uv[:, 0] - mid) * long / V.WIDE
        part.add([(*p, h0), (*q, h1), (*q, h1 + high), (*p, h0 + high)], [(0, 1, 2, 3)], tone, [uv])


def glazed(first, rest, a, b, z, rows, flip=False, plain=False, top=1.0):
    """Zócalo de rosetas, filas de animales y greca de remate. Devuelve hasta dónde llega."""
    cells(first, a, b, z, z, ["rosetas"], 1.0, 0.5, 1.0)
    for k in range(rows):
        who = ["liso", "liso-b"] if plain else [["toro", "toro-b"], ["dragon", "dragon-b"]][(k + 1) % 2]
        if not plain and k % 4 > 1:
            who = who[::-1]
        cells(first if k == 0 else rest, a, b, z + 1 + 2 * k, z + 1 + 2 * k, who, flip=flip)
    end = z + 1 + 2 * rows
    cells(rest, a, b, end, end, ["greca"], top, 0.0, 0.5 * top)
    return end + top


def arch(part, a, b, top, tone):
    """El paso con su bóveda entre las fachadas `v = a` y `v = b`, y el muro que queda encima de cada boca."""
    t = np.linspace(0, pi, 11)
    curve = [(WAY * cos(q), STREET + ARCH + WAY * sin(q)) for q in t]
    grid = [[(*AT(u, v), z) for u, z in curve] for v in np.linspace(b, a, 4)]
    part.sheet(grid, tone(0, 0, 0.8))
    for v, flip in ((a, False), (b, True)):
        for (u0, z0), (u1, z1) in zip(curve, curve[1:]):
            q = [(*AT(u0, v), z0), (*AT(u1, v), z1), (*AT(u1, v), top), (*AT(u0, v), top)]
            part.add(q, [(3, 2, 1, 0) if flip else (0, 1, 2, 3)], tone(u0, v))


def crown(part, ring, z, tone, every=2.3):
    """Almenas escalonadas de ladrillo azul."""
    p = np.asarray(ring, float)
    for a, b in zip(p, np.roll(p, -1, 0)):
        long = hypot(*(b - a))
        if long < 2.2:
            continue
        d = (b - a) / long
        n, turn = max(1, round(long / every)), float(np.degrees(np.arctan2(d[1], d[0])))
        for k in range(n):
            c = a + d * long * (k + 0.5) / n + np.array([-d[1], d[0]]) * 0.32
            part.box((*c, z), (1.5, 0.6, 0.75), turn, 1, tone(*c))
            part.box((*c, z + 0.75), (0.7, 0.6, 0.7), turn, 1, tone(*c, 1.05))


def body(yard, first, rest, blue, roof, north, south, half, gap, notch, base, rows, top_tower, top_mid, tone, seen):
    """Uno de los dos edificios de la puerta: dos torres a cada lado del vano por delante y por detrás.

    `gap` es hasta dónde llega el hueco entre torres y `notch`, lo que se mete la pared del arco. `seen` dice desde qué
    altura se ven los animales de la cara norte, por encima de lo que tiene delante.
    """
    n0, s0 = north - notch, south + notch
    ring = [(half, south), (half, north), (gap, north), (gap, n0), (-gap, n0), (-gap, north), (-half, north), (-half, south), (-gap, south), (-gap, s0), (gap, s0), (gap, south)]
    for k, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        a, b = AT(*p), AT(*q)
        if {k} & {3, 9}:  # la pared del arco: a cada lado del vano, un paño, y encima va `arch`
            side = 1 if k == 3 else -1
            for u, w in ((p[0], side * WAY), (-side * WAY, q[0])):
                e, f = AT(u, p[1]), AT(w, p[1])
                facade(blue, np.array([e, f]), [base, base + 5, top_mid], tone, closed=False)
            continue
        tower_ = p[1] == q[1] or k in (0, 6)
        if not tower_:  # los costados de las torres hacia el vano
            facade(blue, np.array([a, b]), [base, base + 6, top_tower], tone, closed=False)
            continue
        # En las fachadas los animales van hacia el vano; en los costados, hacia el norte.
        flip = p[0] < 0 if k in (1, 5) else p[0] > 0 if k in (7, 11) else k == 6
        if k in (1, 5) and seen > 0:
            facade(blue, np.array([a, b]), [base, base + seen], tone, closed=False)
            for j in range(3):
                cells(rest, a, b, base + seen + 2 * j, base + seen + 2 * j, [["toro", "toro-b"], ["dragon", "dragon-b"]][j % 2], flip=flip)
            facade(blue, np.array([a, b]), [base + seen + 6, top_tower - 1.0], tone, closed=False)
            cells(rest, a, b, top_tower - 1.0, top_tower - 1.0, ["greca"], 1.0, 0.0, 0.5)
            continue
        end = glazed(first, rest, a, b, base, rows, flip=flip)
        if end < top_tower - 0.05:
            facade(blue, np.array([a, b]), [end, top_tower - 1.0], tone, closed=False)
            cells(rest, a, b, top_tower - 1.0, top_tower - 1.0, ["greca"], 1.0, 0.5, 1.0)
    # Techos: el del medio, más bajo que las torres.
    for u0, u1 in ((gap, half), (-half, -gap)):
        r = ccw([AT(u0, south), AT(u1, south), AT(u1, north), AT(u0, north)])
        cap(roof, [r], top_tower - 0.9, (0.96, 0.92, 0.86))
        parapet(blue, r, top_tower - 0.9, top_tower, 0.6, tone)
        crown(blue, r, top_tower, tone)
        inner = [AT(gap if u0 > 0 else -gap, n0), AT(gap if u0 > 0 else -gap, s0)]
        facade(blue, np.array(inner[::-1] if u0 < 0 else inner), [top_mid - 1.0, top_tower], tone, closed=False)
    r = ccw([AT(-gap, s0), AT(gap, s0), AT(gap, n0), AT(-gap, n0)])
    cap(roof, [r], top_mid - 0.9, (0.96, 0.92, 0.86))
    for v, d in ((n0, 1), (s0, -1)):
        q = np.array([AT(d * gap, v), AT(-d * gap, v)])
        r = np.array([AT(-d * gap, v - d * 0.6), AT(d * gap, v - d * 0.6)])  # la cara de dentro del pretil
        facade(blue, r, [top_mid - 0.95, top_mid], tone, closed=False)
        blue.add([(*q[0], top_mid), (*q[1], top_mid), (*r[0], top_mid), (*r[1], top_mid)], [(0, 1, 2, 3)], tone(*q[0]))
        crown(blue, [q[0], q[1], (q[0] + q[1]) / 2], top_mid, tone)
    # El paso, con los animales de las jambas.
    for side in (-1, 1):
        a, b = AT(side * WAY, n0 if side > 0 else s0), AT(side * WAY, s0 if side > 0 else n0)
        end = glazed(first, rest, a, b, base, 3, flip=side > 0)
        facade(blue, np.array([a, b]), [end, base + ARCH], tone, closed=False)
    arch(blue, n0, s0, top_mid, tone)


def gate(yard):
    """Los dos edificios, uno detrás de otro, con cuatro metros en medio."""
    first, rest = yard.part("puerta", "vidriado", "puerta", 2.2), yard.part("puerta-alta", "vidriado", "puerta-alta", 1.6)
    blue, roof = yard.part("puerta-azul", "azul", "puerta-alta", 1.2), yard.part("puerta-techo", "revoque", "puerta-alta", 0.6)
    tone = tones(71, PLAIN, 0.04)
    body(yard, first, rest, blue, roof, 25.0, 12.0, 14.0, 4.6, 2.3, STREET, 6, STREET + 14.0, STREET + 13.2, tone, 0)
    body(yard, first, rest, blue, roof, 8.0, -25.0, 11.0, 4.0, 2.6, STREET, 6, STREET + 20.0, STREET + 17.6, tone, 11.0)
    for side in (-1, 1):  # los cuatro metros de en medio, cerrados por los lados
        a, b = AT(side * 9.0, 12.0 if side > 0 else 8.0), AT(side * 9.0, 8.0 if side > 0 else 12.0)
        q = np.array([a, b])[::-1]
        facade(blue, q, [STREET - 9, STREET, STREET + 12.0], tone, closed=False)
        inner = q + np.array(AT(-side * 0.9, 0)) - np.array(AT(0, 0))
        facade(blue, inner[::-1], [STREET, STREET + 12.0], tone, closed=False)
        cap(roof, [ccw([q[0], q[1], inner[1], inner[0]])], STREET + 12.0, tone(*q[0], 1.04))
    # El suelo de debajo: los cimientos bajan muchos metros, con sus filas viejas ya enterradas.
    base = yard.part("puerta-cimiento", "ladrillo", "puerta", 0.4)
    brick = tones(72, (0.96, 0.9, 0.84), 0.05)
    for v0, v1, half in ((12.0, 25.0, 14.0), (-25.0, 8.0, 11.0)):
        facade(base, ccw([AT(-half - 0.1, v0 - 0.1), AT(half + 0.1, v0 - 0.1), AT(half + 0.1, v1 + 0.1), AT(-half - 0.1, v1 + 0.1)]), [0.0, STREET + 0.02], brick)
    for u, v in ((-6.0, 39.0), (6.0, 39.0), (-6.4, 27.6), (6.4, 27.6)):  # pedestales
        r = ccw([AT(u + a * 1.6, v + b * 1.6) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        facade(base, r, [STREET - 1.2, STREET + 1.1], brick)
        cap(base, [r], STREET + 1.1, brick(*r[0], 1.05))


def lions(yard):
    """Los dos muros de la calle, al norte de la puerta, con la fila de leones que sale a recibir a quien llega."""
    band, low, high = yard.part("leones", "vidriado", "leones", 1.8), yard.part("calle-muros", "ladrillo", "murallas", 0.35), yard.part("altos-calle", "ladrillo", "altos", 0.5)
    tone = tones(73, (1.0, 0.95, 0.88), 0.05)
    axis = np.array([(95, 999), (106, 945), (115, 900), (126, 850), (130.6, 829)], float)
    level = [10.0, 11.4, 12.9, 14.4, 15.0]
    p = resample(np.c_[axis, level], 11.6)
    d = np.gradient(p[:, :2], axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    left = np.c_[-d[:, 1], d[:, 0]]  # hacia el este, porque se baja de norte a sur
    top, more = 22.6, 2.4
    for side in (1, -1):
        for i in range(len(p) - 1):
            tall = i % 2 == 0  # torre sí, torre no
            step = 1.1 if tall else 0.0
            near = [p[j, :2] + left[j] * side * (10.4 - step) for j in (i, i + 1)]
            far = [p[j, :2] + left[j] * side * (17.4 + step) for j in (i, i + 1)]
            z0, z1 = p[i, 2], p[i + 1, 2]
            end = top + (more if tall else 0.0)
            a, b, za, zb = (near[1], near[0], z1, z0) if side < 0 else (near[0], near[1], z0, z1)
            # Hacia la calle: rosetas y leones que caminan al norte.
            cells(band, a, b, za + 0.02, zb + 0.02, ["rosetas"], 1.0, 0.5, 1.0)
            cells(band, a, b, za + 1.02, zb + 1.02, ["leon", "leon-b"], flip=side > 0)
            low.add([(*a, za - 1), (*b, zb - 1), (*b, zb + 0.02), (*a, za + 0.02)], [(0, 1, 2, 3)], tone(*a, 0.8))
            high.add([(*a, za + 3.02), (*b, zb + 3.02), (*b, end), (*a, end)], [(0, 1, 2, 3)], tone(*a))
            cut = max(za, zb) + 3.02
            # Lo que da al otro lado baja hasta el suelo de fuera.
            f, g = (far[0], far[1]) if side < 0 else (far[1], far[0])  # `f` queda junto a `b`, y `g`, junto a `a`
            low.add([(*f, -1.0), (*g, -1.0), (*g, cut), (*f, cut)], [(0, 1, 2, 3)], tone(*f, 0.92))
            high.add([(*f, cut), (*g, cut), (*g, end), (*f, end)], [(0, 1, 2, 3)], tone(*f))
            low.add([(*a, za + 3.02), (*b, zb + 3.02), (*f, cut), (*g, cut)], [(0, 1, 2, 3)], tone(*a, 1.05))
            ring = ccw([a, b, f, g])
            high.add([(*q, end - 0.9) for q in ring], [(0, 1, 2, 3)], tone(*a, 1.03))
            parapet(high, ring, end - 0.9, end, 0.6, tone)
            for j, away in ((i, -1), (i + 1, 1)):  # los costados, por donde la torre asoma o el muro se acaba
                if tall or j in (0, len(p) - 1):
                    q0, q1 = near[j - i], far[j - i]
                    for part, lo, hi in ((low, -1.0, cut), (high, cut, end)):
                        v = [(*q0, lo), (*q1, lo), (*q1, hi), (*q0, hi)]
                        out = np.cross([*(q1 - q0), 0.0], [0.0, 0.0, 1.0])[:2] @ d[j] * away > 0
                        part.add(v, [(0, 1, 2, 3) if out else (3, 2, 1, 0)], tone(*q0, 0.96))
            yard.crown([a, b], end, "almena-ladrillo", "altos", every=2.6, closed=False)
            yard.crown([f, g], end, "almena-ladrillo", "altos", every=2.6, closed=False)


def build(yard):
    gate(yard)
    lions(yard)

