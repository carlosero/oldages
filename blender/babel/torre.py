"""Las torres: terrazas con contrafuertes, escaleras, pretiles y la obra a medio subir.

Todo se levanta con los ejes de la torre, con la fachada sur hacia −v, y al final se gira a su sitio.
"""

from math import floor

import numpy as np

import luz
import plan as P
from comun.shapes import Part, to_object, turned


def tones(seed, base=(1.0, 0.98, 0.95), spread=0.10):
    """Color de cada paño. Cambia sobre todo con la altura, porque la obra sube por tandas de ladrillo; a lo largo, muy poco a poco."""
    rng = np.random.default_rng(seed)
    lifts = [(rng.uniform(0.35, 1.5), rng.uniform(0, 6.28), rng.uniform(0.4, 1.0)) for _ in range(4)]
    along = [(rng.uniform(0.04, 0.13), rng.uniform(0.0, 0.1), rng.uniform(0, 6.28), rng.uniform(0.3, 1.0)) for _ in range(3)]

    def tone(s, z):
        n = 0.42 * sum(k * np.sin(a * z + c) for a, c, k in lifts) + 0.30 * sum(k * np.sin(a * s + b * z + c) for a, b, c, k in along)
        n = 1 + spread * (n + rng.normal(0, 0.16))
        warm = 1 + 0.022 * np.sin(1.7 * z + lifts[0][1]) + 0.008 * rng.normal()
        return tuple(np.array(base) * n * np.array([warm, 1.0, 1 / warm]))

    return tone


def bays(width, niches, recess=3.8, butt=3.7):
    """Tramos de una fachada: (desde, hasta, si es entrante). Las esquinas se llevan lo que sobra."""
    corner = (width - niches * recess - (niches - 1) * butt) / 2
    if corner < recess * 0.7:  # no cabe: se encogen todos por igual
        k = width / (niches * recess + (niches - 1) * butt + 2 * recess)
        recess, butt, corner = recess * k, butt * k, recess * k
    out, s = [], -width / 2
    for i in range(niches):
        w = corner if i == 0 else butt
        out += [(s, s + w, False), (s + w, s + w + recess, True)]
        s += w + recess
    return out + [(s, width / 2, False)]


def terrace(part, width, foot, high, niches, lean, depth=0.6, band=2.0, seed=0, base=(1.0, 0.98, 0.95), row=3.4, crown=None, sides=(0, 1, 2, 3),
            recess=3.8, butt=3.7, dark=0.93, drains=True, solid=False, tone=None, marks=(), cell=4.2):
    """Las cuatro fachadas de una terraza. Los contrafuertes se inclinan `lean` metros en todo el alto y los
    entrantes van a plomo. `crown(lado, s)` da hasta dónde ha subido cada tramo, si no está acabada. `drains`
    pone los desagües: ranuras altas y estrechas para que respire el adobe de dentro. `solid` es para las terrazas
    que se están levantando: por dentro ya va el tajo, que hace de fondo de los entrantes, y hay que tapar la cabeza."""
    top = foot + high
    half = width / 2
    plumb = half - lean - depth  # plano de los entrantes
    at = lambda z: half - lean * (z - foot) / high  # noqa: E731  (plano de los contrafuertes)
    given = tone
    for k in sides:
        tone = given or tones(seed * 10 + k, base)
        plan = bays(width, niches, recess, butt)
        ends = [top if crown is None else min(top, crown(k, (a + b) / 2)) for a, b, _ in plan]
        for i, (_, _, deep) in enumerate(plan):  # un entrante no se cierra por arriba hasta que llegan sus dos vecinos
            if solid and deep and ends[i] >= top - 1e-6 and min(ends[i - 1], ends[i + 1]) < top - 1e-6:
                ends[i] = top - 0.6
        for n_bay, (a, b, deep) in enumerate(plan):
            mid, end = (a + b) / 2, ends[n_bay]
            if end < foot + 0.3:
                continue
            whole = end >= top - 1e-6
            stop = top - band if deep and whole else end
            n = max(1, round((stop - foot) / row))
            zs = np.linspace(foot, stop, n + 1)
            if len(marks):  # una raya fina en cada marca, y los demás cortes lejos de ella
                lines = [q for m in marks if foot + 1 < m < stop - 1 for q in (m - 0.7, m)]
                zs = np.unique(np.r_[[q for q in zs if q in (zs[0], zs[-1]) or all(abs(q - m) > 1.5 for m in lines)], lines])
            wide = max(1, round((b - a) / cell))
            grid = []
            for z in zs:
                y = plumb if deep else at(z)
                lo, hi = (a if deep or a > -half + 1e-6 else -at(z)), (b if deep or b < half - 1e-6 else at(z))
                grid.append([(s, -y, z) for s in np.linspace(lo, hi, wide + 1)])
            shade = dark if deep else 1.0
            if not (deep and solid):
                part.sheet(turned(k, grid), [[tuple(np.array(tone(mid + j, z)) * shade) for j in range(wide)] for z in zs[:-1]])
            if deep:
                for s, flip, beside in ((a, False, ends[n_bay - 1]), (b, True, ends[n_bay + 1])):  # los costados del entrante
                    high_z = beside if solid and beside < top - 1e-6 else stop if whole else top if solid else end
                    if high_z > foot + 0.05:
                        part.sheet(turned(k, [[(s, -at(z), z), (s, -plumb, z)] for z in (foot, high_z)]), tuple(np.array(tone(s, foot)) * 0.97), flip=flip)
                if whole and band:  # la franja lisa de arriba, y el techo del entrante
                    part.sheet(turned(k, [[(a, -at(z), z), (b, -at(z), z)] for z in (stop, top)]), tone(mid, top))
                    part.sheet(turned(k, [[(a, -at(stop), stop), (b, -at(stop), stop)], [(a, -plumb, stop), (b, -plumb, stop)]]), (0.5, 0.48, 0.45), flip=True)
            if solid and (whole or not deep) or not (whole or deep):  # la cabeza de lo que aún no tiene andén encima
                near, far = (min(at(end), b), min(plumb, b)) if b >= half - 1e-6 else (b, b)  # en las esquinas, a inglete
                lo, back = (-min(at(end), -a), -min(plumb, -a)) if a <= -half + 1e-6 else (a, a)
                part.sheet(turned(k, [[(lo, -at(end), end), (near, -at(end), end)], [(back, -plumb, end), (far, -plumb, end)]]), tone(mid, end))
            if drains and not deep and b - a < 5:
                for z in np.arange(foot + (3.4 if round((a + half) / (recess + butt)) % 2 else 6.0), end - 2.4, 5.2):
                    y = [-(at(q) + 0.02) for q in (z - 0.6, z + 0.6)]
                    part.sheet(turned(k, [[(mid - 0.06, y[0], z - 0.6), (mid + 0.06, y[0], z - 0.6)], [(mid - 0.06, y[1], z + 0.6), (mid + 0.06, y[1], z + 0.6)]]), (0.16, 0.13, 0.12))


def deck(part, outer, inner, z, tone, gap=0.0):
    """El andén de una terraza: suelo entre su borde y el pie de la siguiente."""
    o, i = outer / 2, inner / 2 - gap
    for k in range(4):
        tint = tone(k * 7, z)
        n = max(1, round(outer / 9))
        s = np.linspace(-1, 1, n + 1)
        part.sheet(turned(k, [[(q * o, -o, z) for q in s], [(q * i, -i, z) for q in s]]), [[tuple(np.array(tone(k * 9 + j, z)) * 0.98) for j in range(n)]] if n > 1 else tint)


def parapet(part, width, z, tone, high=1.1, thick=0.9, gaps=()):
    """Pretil del borde. `gaps` son los huecos: (lado, desde, hasta)."""
    o = width / 2
    for k in range(4):
        cuts = sorted((a, b) for side, a, b in gaps if side == k)
        s, runs = -o, []
        for a, b in cuts:
            runs.append((s, a))
            s = b
        runs.append((s, o))
        for a, b in runs:
            if b - a < 0.2:
                continue
            n = max(1, round((b - a) / 9))
            for q0, q1 in zip(np.linspace(a, b, n + 1), np.linspace(a, b, n + 1)[1:]):
                c = tone(q0, z)
                lo, hi = max(q0, -o + thick) if q0 <= -o + 1e-6 else q0, min(q1, o - thick) if q1 >= o - 1e-6 else q1
                part.sheet(turned(k, [[(q0, -o, z), (q1, -o, z)], [(q0, -o, z + high), (q1, -o, z + high)], [(lo, -o + thick, z + high), (hi, -o + thick, z + high)], [(lo, -o + thick, z), (hi, -o + thick, z)]]), c)
            for s, flip in ((a, False), (b, True)):  # cabezas de los huecos
                if abs(abs(s) - o) > 0.5:
                    part.sheet(turned(k, [[(s, -o, z), (s, -o + thick, z)], [(s, -o, z + high), (s, -o + thick, z + high)]]), tone(s, z), flip=not flip)


def flight(body, steps, start, end, wide, foot, top, tone, rail=1.1, thick=0.9, rise=P.STAIR["rise"], ribs=True, wear=1.0, deep=None):
    """Escalera maciza que sube de `start` a `end`, en planta. Va con sus peldaños de verdad y un pretil a cada lado.

    `deep` es hasta dónde bajan sus costados, si no es justo debajo de `foot`: hace falta cuando se hace en dos trozos."""
    a, b = np.array(start, float), np.array(end, float)
    run = np.linalg.norm(b - a)
    d = (b - a) / run
    side = np.array([-d[1], d[0]])
    n = round((top - foot) / rise)
    inner = wide / 2 - thick
    at = lambda s, off, z: (*(a + d * s + side * off), z)  # noqa: E731
    slope = (top - foot) / run
    grid, table, strip = [], [], []
    for i in range(n + 1):
        s0, z0 = run * i / n, foot + (top - foot) * i / n
        z1 = foot + (top - foot) * min(i + 1, n) / n
        c = np.array(tone(s0, z0)) * wear * (1 + 0.05 * ((i * 7) % 5 - 2) / 2)
        for z in (z0, z1)[:2 if i < n else 1]:
            grid.append([at(s0, -inner, z), at(s0, inner, z)])
            strip += [(0.0, s0), (2 * inner, s0)]
        table += [[tuple(c * 0.70)], [tuple(c * 1.08)]]  # contrahuella y huella
    steps.strip = getattr(steps, "strip", {})
    steps.strip.update({steps.count + k: q for k, q in enumerate(strip)})
    steps.sheet(grid, table[:len(grid) - 1], flip=True)
    m = max(2, round(run / 4.5))
    for q in (-1, 1):
        o, i = q * wide / 2, q * inner
        xs = np.linspace(0, run, m + 1)
        for k in range(m):
            s0, s1 = xs[k], xs[k + 1]
            h0, h1 = foot + slope * s0 + rail, foot + slope * s1 + rail
            c = tone(s0, h0)
            back = ribs and k % 2 == 1 and k < m  # tramos algo metidos, como los de las fachadas
            w = o - q * 0.45 if back else o
            rows = max(1, round((h1 - foot) / 5))
            low = foot - 1.0 if deep is None else deep
            crest = 1.6 if back else 0.0
            g = [[at(s0, w, low + (h0 - crest - low) * r / rows), at(s1, w, low + (h1 - crest - low) * r / rows)] for r in range(rows + 1)]
            table = [[tuple(np.array(tone(s0, h0 * r / rows)) * (0.94 if back else 1.0))] for r in range(rows)]
            body.sheet(g, table, flip=q > 0)
            if back:
                for s, h, turn in ((s0, h0, False), (s1, h1, True)):
                    body.sheet([[at(s, o, low), at(s, w, low)], [at(s, o, h - crest), at(s, w, h - crest)]], c, flip=turn == (q < 0))
                body.sheet([[at(s0, o, h0 - crest), at(s1, o, h1 - crest)], [at(s0, o, h0), at(s1, o, h1)]], c, flip=q > 0)
                body.sheet([[at(s0, w, h0 - crest), at(s1, w, h1 - crest)], [at(s0, o, h0 - crest), at(s1, o, h1 - crest)]], (0.5, 0.48, 0.45), flip=q > 0)
            body.sheet([[at(s0, o, h0), at(s1, o, h1)], [at(s0, i, h0), at(s1, i, h1)]], tuple(np.array(c) * 1.05), flip=q > 0)
            body.sheet([[at(s0, i, h0), at(s1, i, h1)], [at(s0, i, h0 - rail - 0.4), at(s1, i, h1 - rail - 0.4)]], c, flip=q > 0)
        body.sheet([[at(run, o, top - 0.3), at(run, i, top - 0.3)], [at(run, o, top + rail), at(run, i, top + rail)]], tone(run, top), flip=q > 0)
        # El frente del pretil, al pie.
        body.sheet([[at(0, o, foot - 1), at(0, i, foot - 1)], [at(0, o, foot + rail), at(0, i, foot + rail)]], tone(0, foot), flip=q < 0)


def triple(body, steps, half, foot, top, tone, lean):
    """Las tres escaleras de la fachada sur: una de frente y dos pegadas a ella, que se juntan en la primera terraza."""
    w = P.STAIR["wide"]
    inside, front = half - lean, -(half + w - 0.6)
    flight(body, steps, (0, -(half + P.STAIR["start"])), (0, front), w, foot, top, tone)
    for q in (-1, 1):
        flight(body, steps, (q * (half + P.SIDE_STAIR), -(half + w / 2 - 0.6)), (q * w / 2, -(half + w / 2 - 0.6)), w, foot, top, tone)
    # Rellano: junta las tres y llega hasta la terraza.
    c = tone(0, top)
    v = [(-w / 2, front, top), (w / 2, front, top), (w / 2, -inside, top), (-w / 2, -inside, top)]
    steps.add(v, [(0, 1, 2, 3)], tuple(np.array(c) * 1.05))
    for x, flip in ((-w / 2, False), (w / 2, True)):  # costados que quedan a la vista por encima de las laterales
        body.sheet([[(x, front, foot), (x, -inside, foot)], [(x, front, top), (x, -inside, top)]], c, flip=not flip)


def field(brick, clay, edges, base, height, is_clay, tone_brick, tone_clay):
    """La parte que está creciendo: una cuadrícula de tajos a distinta altura, con cortes en `edges`.

    `height(u, v)` da la altura de cada tajo e `is_clay(u, v)`, si es del núcleo de adobe.
    """
    e = np.asarray(edges, float)
    c, n = (e[:-1] + e[1:]) / 2, len(e) - 1
    rng = np.random.default_rng(77)
    h = np.array([[max(base, height(x, y)) for x in c] for y in c])
    pad = np.pad(h, 1, constant_values=base)
    for j in range(n):
        for i in range(n):
            z = h[j, i]
            if z <= base + 0.02:
                continue
            x0, x1, y0, y1 = e[i], e[i + 1], e[j], e[j + 1]
            part, tone = (clay, tone_clay) if is_clay(c[i], c[j]) else (brick, tone_brick)
            top = np.array(tone(c[i], c[j])) * 1.04
            patch = np.sin(c[i] / 2.9 + 1.3) * np.sin(c[j] / 3.7 + 0.4) + rng.normal(0, 0.22)  # por trozos: betún tendido o arena
            if part is brick:
                top = top * (0.36 if patch > 0.55 else 1.16 if patch < -0.45 else 1.0)
            elif patch > 0.80:
                top = top * 0.45
            part.add([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], tuple(top))
            for di, dj, (ax, ay), (bx, by) in ((0, -1, (x0, y0), (x1, y0)), (1, 0, (x1, y0), (x1, y1)), (0, 1, (x1, y1), (x0, y1)), (-1, 0, (x0, y1), (x0, y0))):
                low = pad[j + 1 + dj, i + 1 + di]
                if low < z - 0.02:
                    part.add([(ax, ay, low), (bx, by, low), (bx, by, z), (ax, ay, z)], [(0, 1, 2, 3)], tone(c[i] + di, z))

    def level(x, y):
        i, j = int(np.searchsorted(e, x)) - 1, int(np.searchsorted(e, y)) - 1
        return h[j, i] if 0 <= i < n and 0 <= j < n else base

    return level


def place(part, name, mat, piece, density=1.0, at=(0, 0, 0)):
    """Gira a su sitio una pieza hecha con los ejes de la torre y la pone en la escena."""
    if part.count:
        ob = to_object(Part().join(part, at, P.TURN), name, mat, piece, density=density)
        if getattr(part, "strip", None):
            luz.strip(ob, part.strip)
        return ob


# --- La torre del Génesis ---------------------------------------------------------------------------------
GROUND = 0.0  # en los relatos el suelo de la obra queda a cero
LEVELS = [GROUND + 27.1, GROUND + 36.6, GROUND + 45.4, GROUND + 54.2]


def step(z, by=0.6):
    return floor(z / by + 0.5) * by


HALF3, HALF4, CORE4 = 34.6, 29.86, 20.9  # medio lado de lo que se ve por dentro: tercera y cuarta terraza, y núcleo de adobe


def progress(u, v):
    """Hasta dónde ha subido la obra en cada sitio.

    La esquina del sureste va más atrasada y deja la torre abierta: se ven el forro de ladrillo cocido, el
    núcleo de adobe y las hiladas de caña. Cada cuadrilla sube su tajo a escalones grandes.
    """
    m = max(HALF3 - u, HALF3 + v)  # escuadras alrededor de esa esquina
    along = min(HALF3 - u, HALF3 + v)
    crew = np.sin(along / 5.1 + m / 8.3) > 0.25  # unos tajos llevan una tanda más que otros
    edge = max(abs(u), abs(v))
    steps = [(8.0, LEVELS[1] + 1.8), (13.7, LEVELS[1] + 4.2), (20.0, LEVELS[1] + 6.6), (27.0, LEVELS[2]), (34.0, LEVELS[2] + 3.0), (42.0, LEVELS[2] + 6.0)]
    z = next((q for far, q in steps if m < far), LEVELS[3])
    if edge > HALF4:  # andén de la tercera terraza
        return min(z + (0.6 if crew and z < LEVELS[2] else 0), LEVELS[2])
    if edge > CORE4:  # forro de la cuarta
        late = 0.0 if u < -8 or v > 14 else 1.2
        return z + (0.6 if crew else 0) if z < LEVELS[3] else LEVELS[3] - late - (0.6 if crew else 0)
    clay = z + 1.8 if m < 42 else LEVELS[3] + (3.6 if u < -3 and v > -4 else 1.8)  # el núcleo, siempre por delante
    return clay + (0.6 if crew else 0)


def genesis(piece="torre", stairs="subida"):
    """La torre a medio subir. Devuelve la altura del tajo en cada punto, con los ejes de la torre."""
    brick, clay, floors, steps, body = Part(), Part(), Part(), Part(), Part()
    tone = tones(5)
    widths = [w for w, _, _ in P.STEPS]
    lean = [0.9, 0.34, 0.3]
    terrace(brick, widths[0], GROUND - 1.0, 28.1, 11, lean[0], seed=1)
    deck(floors, widths[0] - 2 * lean[0], widths[1], LEVELS[0], tone, 1.4)
    door = P.STAIR["wide"] / 2 - 0.9
    parapet(brick, widths[0] - 2 * lean[0], LEVELS[0], tone, gaps=[(0, -door, door)])
    terrace(brick, widths[1], LEVELS[0], 9.5, 9, lean[1], depth=0.55, band=1.6, seed=2, row=3.0)
    deck(floors, widths[1] - 2 * lean[1], widths[2], LEVELS[1], tone, 1.4)
    spin = [(1, 0), (0, 1), (-1, 0), (0, -1)]

    def crown(inside):  # punto de la fachada k a s metros de su centro, un poco hacia dentro
        return lambda k, s: progress(s * spin[k][0] + inside * spin[k][1], s * spin[k][1] - inside * spin[k][0])

    terrace(brick, widths[2], LEVELS[1], 8.8, 8, lean[2], depth=0.6, band=1.4, seed=3, row=2.9, crown=crown(33.8), solid=True)
    terrace(brick, widths[3], LEVELS[2], 8.8, 7, lean[2], depth=0.59, band=1.4, seed=4, row=2.9, crown=crown(29.0), drains=False, solid=True)
    pale = tones(8, (1.0, 0.99, 0.97), 0.07)
    edges = np.r_[np.linspace(-HALF3, -HALF4, 4)[:-1], np.linspace(-HALF4, HALF4, 41), np.linspace(HALF4, HALF3, 4)[1:]]
    height = field(brick, clay, edges, LEVELS[1], progress, lambda u, v: max(abs(u), abs(v)) < CORE4, tone, pale)
    triple(body, steps, widths[0] / 2, GROUND, LEVELS[0], tones(6), lean[0])
    place(brick, "torre", "ladrillo", piece)
    place(clay, "nucleo", "adobe", piece)
    place(floors, "andenes", "revoque", piece)
    place(body, "escaleras", "ladrillo", stairs)
    place(steps, "peldaños", "ladrillo", stairs)
    return height


# --- La torre de Jubileos -----------------------------------------------------------------------------------
YEAR = P.TALL / P.YEARS  # lo que sube cada año: 56,6 metros


def yearly(seed, base=(0.98, 1.01, 1.04)):
    """Cada año de obra, un tono de ladrillo distinto, y entre uno y otro una raya de betún y caña."""
    rng = np.random.default_rng(seed)
    kinds = np.array([(1.10, 1.00, 0.88), (0.74, 0.68, 0.62), (1.32, 1.26, 1.14), (0.92, 0.74, 0.62), (1.18, 1.16, 1.10), (0.84, 0.80, 0.78)])
    order = [0]
    while len(order) < 60:  # nunca dos años seguidos con el mismo barro
        q = int(rng.integers(6))
        if q != order[-1]:
            order.append(q)
    tint = [kinds[q] * rng.uniform(0.95, 1.05) for q in order]

    def tone(s, z):
        year = int(np.clip(round(z / YEAR), 0, P.YEARS))
        off = z - year * YEAR
        drift = 1 + 0.05 * np.sin(z / 19 + s / 31 + seed) + 0.03 * np.sin(s / 13 + z / 47)
        c = np.array(base) * tint[year if off > -1e-6 else max(year - 1, 0)] * drift
        return tuple(c * (0.42 if 0 < year < P.YEARS and -0.8 < off < -1e-6 else 1.0))

    return tone


def ramp(slabs, rails, section, k0, sides, wall, high, foot, tone, wide=P.RAMP["wide"], sink=1.4, cuts=5, line=None):
    """La cuesta de un tramo: `sides` lados seguidos alrededor de una terraza, apoyada en ménsulas de ladrillo.

    `wall(z)` da medio ancho del muro a cada altura. Devuelve la cara en la que acaba.
    """
    lift = high / sides
    for i in range(sides):
        k, z0 = (k0 + i) % 4, foot + lift * i
        a, b = -wall(z0) - wide, wall(z0 + lift) + wide
        # El giro es llano: ocupa el cuadrado de la esquina.
        flat0, flat1 = a + wide, b - wide
        s = np.r_[a, np.linspace(flat0, flat1, cuts), b]
        z = np.r_[z0, np.linspace(z0, z0 + lift, cuts), z0 + lift]
        inner = [-(wall(q) - sink) for q in z]
        outer = [-(wall(q) + wide) for q in z]
        deep = min(P.RAMP["thick"] + 3.4, lift * 0.7 + 1.2)
        last = i == sides - 1
        row = lambda y, h: [(max(s[j], y[j]) if last else np.clip(s[j], y[j], -y[j]), y[j], z[j] + h) for j in range(len(s))]  # noqa: E731, B023  (en las esquinas, a inglete)
        shade_of = [tone(s[j] + 40 * k, z[j]) for j in range(len(s) - 1)]
        dim = lambda q: [[tuple(np.array(c) * q) for c in shade_of]]  # noqa: E731, B023
        # Suelo, pretil por sus tres caras, canto y ménsula hasta el muro.
        slabs.sheet(turned(k, [row(np.array(outer) + 0.7, 0.0), row(inner, 0.0)]), dim(1.10))
        rails.sheet(turned(k, [row(outer, -1.6), row(outer, 1.1), row(np.array(outer) + 0.7, 1.1), row(np.array(outer) + 0.7, 0.0)]), dim(1.0) + dim(1.12) + dim(0.92))
        rails.sheet(turned(k, [row(inner, -deep), row(outer, -1.6)]), dim(0.62))
        if last:  # el final de la cuesta, cerrado
            y, end = np.array([outer[-1], outer[-1] + 0.7, inner[-1]]), z[-1]
            rails.sheet(turned(k, [[(b, y[0], end - 1.6), (b, y[2], end - deep)], [(b, y[0], end), (b, y[2], end)]]), tuple(np.array(shade_of[-1]) * 0.9), flip=False)
            rails.sheet(turned(k, [[(wall(end) - 1.0, y[2], end - deep), (b, y[2], end - deep)], [(wall(end) - 1.0, y[2], end), (b, y[2], end)]]), tuple(np.array(shade_of[-1]) * 0.8), flip=True)
            for x, v, size in ((b - 0.35, (y[0] + y[2]) / 2, (0.7, y[2] - y[0], 1.1)), ((wall(end) + 1.2 + b) / 2, y[2] - 0.35, (b - wall(end) - 1.2, 0.7, 1.1))):
                rails.box(tuple(turned(k, [[(x, v, end)]])[0][0]), size, 90 * k, 1, shade_of[-1])
        if line is not None:
            for j in range(len(s) - 1):
                line.append(tuple(turned(k, [[(s[j], (outer[j] + inner[j] - sink) / 2 + 0.6, z[j])]])[0][0]))
    return (k0 + sides) % 4


def jubileos():
    """La torre de 5.433 codos y dos palmos, sobre su base ensanchada. Devuelve el recorrido de la cuesta y la cima."""
    tone, line, foot, k = yearly(3), [], GROUND, 1
    low, floors = Part(), Part()
    sections = [(w, h, max(5, 2 * round(w / 32) + 1), 3.4) for i, (w, h) in enumerate(P.SPREAD)]
    base_top = sum(h for _, h in P.SPREAD)
    lines = {}
    for i, (w, h, niches, lean) in enumerate(sections):
        part, slabs, rails = Part(), Part(), Part()
        module = (w - 14) / (niches * 2 + 1)
        terrace(part, w, foot - (1.0 if i == 0 else 0), h + (1.0 if i == 0 else 0), niches, lean, depth=2.2, band=9.0, row=YEAR / 4 if i == 0 else YEAR / 2, cell=4.2 if i == 0 else 9.0,
                recess=module, butt=module, dark=0.9, drains=False, seed=60 + i, tone=tone, marks=np.arange(1, P.YEARS) * YEAR)
        wall = lambda z, w=w, foot=foot, h=h, lean=lean: w / 2 - lean * (z - foot) / h  # noqa: E731
        sides = P.RAMP["turns"][i]
        k = ramp(slabs, rails, i, k, sides, wall, h, foot, tone, line=line if i == 0 else None, sink=lean + 2.6)
        foot += h
        wider = P.SPREAD[i + 1][0] if i + 1 < len(P.SPREAD) else P.NEEDLE
        deck(floors, w - 2 * lean, wider, foot, tone, lean + 2.8)
        edge = w / 2 - lean  # el pretil se abre donde llega la cuesta
        parapet(floors, w - 2 * lean, foot, tone, high=1.6, thick=1.4, gaps=[((k - 1) % 4, edge - 11.0, edge - 2.8)])
        thin = [0.5, 0.2, 0.18, 0.17, 0.16, 0.16][i]
        place(part, f"terraza-{i + 1}", "ladrillo", "base", density=thin)
        place(slabs, f"cuesta-{i + 1}", "revoque", "subida", density=1.0 if i == 0 else thin)
        place(rails, f"pretil-{i + 1}", "ladrillo", "subida", density=1.0 if i == 0 else thin)
    place(floors, "andenes", "revoque", "base", density=0.25)

    # La aguja, en cuatro trozos para que la imagen del ladrillo no se repita demasiado en ninguno.
    half, top = P.NEEDLE / 2, P.TALL
    cuts = np.linspace(foot, top - 16.0, 5)
    each = P.RAMP["turns"][-1]
    done = 0
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        part, slabs, rails = Part(), Part(), Part()
        terrace(part, P.NEEDLE, a, b - a, 5, 0.0, depth=1.7, band=0.05 if i == 3 else 0.0, row=YEAR / 1.5, cell=9.0, recess=6.4, butt=5.6, dark=0.88, drains=False, seed=70 + i, tone=tone, marks=np.arange(1, P.YEARS) * YEAR)
        sides = round(each * (i + 1) / 4) - done
        done += sides
        k = ramp(slabs, rails, 9, k, sides, lambda z: half, b - a, a, tone, sink=2.4, cuts=2)
        place(part, f"aguja-{i + 1}", "ladrillo", "torre", density=0.15)
        place(slabs, f"cuesta-aguja-{i + 1}", "revoque", "subida", density=0.15)
        place(rails, f"pretil-aguja-{i + 1}", "ladrillo", "subida", density=0.15)

    # La cima, a medio hacer: tajos a distinta altura.
    rng = np.random.default_rng(12)
    lumps = rng.uniform(0, 1, (12, 12))

    def summit(u, v):
        i, j = int(np.clip((u + half) / P.NEEDLE * 12, 0, 11)), int(np.clip((v + half) / P.NEEDLE * 12, 0, 11))
        far = np.hypot(u + 12, v - 10) / half
        return top - step(np.clip(16 * far * 0.62 + 2.2 * lumps[j, i] - 1.4, 0, 15), 1.2)

    brick, clay = Part(), Part()
    height = field(brick, clay, np.linspace(-half, half, 17), cuts[-1] - 0.01, summit, lambda u, v: max(abs(u), abs(v)) < 20, tone, tones(9, (1.05, 1.04, 1.02), 0.07))
    place(brick, "cima", "ladrillo", "torre", density=0.5)
    place(clay, "cima-adobe", "adobe", "torre", density=0.5)
    spots = [(u, v, float(height(u, v))) for u, v in rng.uniform(-half + 3, half - 3, (70, 2))]
    path = [(*P.tower(x, y), z) for x, y, z in line]
    return {"ramp": path, "top": spots, "base_top": base_top}


# --- Las siluetas para comparar -------------------------------------------------------------------------------
def shadowless(ob):
    """Las siluetas no están allí: ni dan sombra ni alumbran."""
    ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False


def outlines():
    """La torre real y el Burj Khalifa, solo con líneas de luz: se ve que no son de la escena."""
    from math import cos, pi, radians, sin

    from comun.shapes import glowing

    warm, cold = glowing(255, 176, 92, own=0.92), glowing(120, 196, 255, own=0.92)
    real = Part()
    x, y = P.SMALL_TOWER
    here = lambda u, v, z: (x + P.tower(u, v)[0], y + P.tower(u, v)[1], z)  # noqa: E731
    z = GROUND
    bars, sizes = [], [(w, h) for w, h, _ in P.STEPS] + [P.TEMPLE]
    for w, h in sizes:
        o = w / 2
        for level in (z, z + h):
            bars.append([here(*q, level) for q in ((-o, -o), (o, -o), (o, o), (-o, o), (-o, -o))])
        bars += [[here(*q, z), here(*q, z + h)] for q in ((-o, -o), (o, -o), (o, o), (-o, o))]
        z += h
    for q in bars:
        for a, b in zip(q, q[1:]):
            real.tube([a, b], 0.75, 5, warm)
    shadowless(to_object(real, "silueta-real", "plain", "comparar-real"))

    # Burj Khalifa: tres alas en estrella que se acortan por turnos al subir. Medidas redondeadas.
    burj = Part()
    x, y = P.BURJ
    turn = radians(20)
    ring = lambda arms, wide, z: [(x + r * cos(turn + a), y + r * sin(turn + a), z) for r, a in arms(wide)]  # noqa: E731

    def star(reach):  # planta en estrella: tres alas de 14 metros de ancho
        out = []
        for k in range(3):
            a, w = 2 * pi * k / 3, 9.0
            r = max(reach[k], 13.0)
            for side in (-1, 1):
                q = np.array([r * cos(a) - side * w * sin(a) * 1.0, r * sin(a) + side * w * cos(a)])
                out.append((np.hypot(*q), np.arctan2(q[1], q[0])))
            inner = a + pi / 3
            out.append((13.0, inner))
        return out

    tiers = [(0, (62, 62, 62)), (92, (62, 54, 58)), (168, (54, 54, 50)), (244, (54, 44, 50)), (322, (44, 44, 40)), (398, (44, 34, 40)), (470, (32, 34, 28)), (536, (32, 22, 28)), (584, (18, 22, 16)), (636, (13, 13, 13))]
    for (z0, reach), (z1, _) in zip(tiers, tiers[1:]):
        low, high = ring(star, reach, z0), ring(star, reach, z1)
        for level in (low, high):
            loop = level + level[:1]
            for a, b in zip(loop, loop[1:]):
                burj.tube([a, b], 1.25, 5, cold)
        for a, b in zip(low, high):
            burj.tube([a, b], 1.25, 5, cold)
    burj.tube([(x, y, 636), (x, y, 760), (x, y, 828)], [5.0, 2.6, 1.1], 6, cold)
    shadowless(to_object(burj, "silueta-burj", "plain", "comparar-burj"))
