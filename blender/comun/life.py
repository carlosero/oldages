"""Modelos que se repiten: gente, animales, plantas, barcos y cosas de uso diario.

Cada modelo se hace una sola vez, con la base en el origen y mirando hacia +X, y después se
repite muchas veces. Los colores van en las caras: a esta distancia no hace falta imagen.

Solo viaja a la página lo que se usa. Para dar de alta un modelo propio:

    life.add("gacela", lambda: life.beast(1.1, 1.0, 0.36, srgb(190, 150, 104)), motion={"TROT": ""})
"""

from math import cos, pi, radians, sin

import numpy as np

from comun.shapes import Part, srgb

SKIN = [srgb(150, 98, 66), srgb(128, 82, 54), srgb(166, 112, 78)]
LINEN = srgb(232, 224, 204)
CHALK = srgb(240, 241, 242)
WOOL = srgb(176, 138, 96)
HIDE = srgb(134, 96, 62)
HAIR = srgb(34, 27, 24)
WOOD = srgb(150, 112, 72)
DARK_WOOD = srgb(104, 76, 50)
REED = srgb(186, 160, 104)
ROPE = srgb(170, 146, 104)
CLAY = srgb(172, 110, 76)

# --- Alta de modelos ----------------------------------------------------------------------------
MODELS = {}
# Altura a la que se mide la luz de cada copia, para que no se haga sombra a sí misma. Vale para todos los
# modelos que empiezan por ese nombre; si no está, se mide un poco por encima de lo más alto del modelo.
PROBE = {"man": 2.1, "woman": 2.2, "robe": 2.1, "palm": 14.0, "tree": 7.5, "papyrus": 4.6, "boat": 5.4, "skiff": 2.4,
         "awning": 2.9, "jars": 1.0, "donkey": 1.9, "cow": 1.9, "sheep": 1.2, "goat": 1.3}
MOTIONS = {}  # cómo lo mueve la página, si no basta con su tabla por nombre. Vale para todos los que empiezan así
SKINS = {}  # copias quietas que llevan una imagen que se repite: `{"crown": ("follaje", 560.0)}`, cuál y metros que cubre
REACH = {}  # a cuántos metros se oscurecen sus rincones, si no basta con lo que sale de su tamaño


def add(kind, build, probe=None, motion=None, reach=None):
    """Da de alta un modelo. `build` es la función que lo hace y devuelve una `Part`.

    La página ya mueve por su nombre a la gente (man, woman, robe, child), al ganado, a los barcos (boat,
    skiff, ship), a las aves (bird) y a las plantas (tree, palm, shrub, grass…): la lista está en
    `src/engine/motions.ts`. Para otros nombres, `motion` dice cómo: `{"SWAY": ""}`. Sin número, la
    medida sale del tamaño del modelo.
    """
    MODELS[kind] = build
    for table, value in ((PROBE, probe), (MOTIONS, motion), (REACH, reach)):
        if value is not None:
            table[kind] = value
    return kind


def folk(name, poses, dress="kilt", skin=None, **look):
    """Da de alta una figura por postura y devuelve sus nombres: `folk("man-hide", ["walk", "dance"], "hide")`.

    `name` tiene que empezar por man o woman para que la página los haga andar. `skin` puede ser una
    lista de tonos, y se turnan.
    """
    tones = skin if isinstance(skin, list) else [skin]
    for k, pose in enumerate(poses):
        add(f"{name}-{pose}", lambda pose=pose, k=k: person(pose, dress, k, tones[k % len(tones)], **look),
            2.5 if pose == "dance" else 2.7 if pose == "carry" else 2.1, ACTS.get(pose))
    return [f"{name}-{pose}" for pose in poses]


# Lo que hace quien no anda: un golpe detrás de otro, o saltitos con algo de giro.
ACTS = {"work": {"WORK": ""}, "dance": {"HOVER": "0.06", "PACE": "5.2"}}


def vec(*a):
    return np.array(a, float)


def limb(part, a, b, r0, r1, color, sides=4):
    part.tube([a, b], [r0, r1], sides, color, caps=False)


def ring(c, a, b, n=6):
    return [c + vec(a * cos(t), b * sin(t), 0) for t in np.arange(n) / n * 2 * pi]


# --- Gente ------------------------------------------------------------------------------------
def person(pose="stand", dress="kilt", seed=0, skin=None, cloth=None, hair=HAIR, load=None):
    """Figura de 1,7 m. `pose` decide piernas y brazos; `dress`, la ropa.

    Posturas: stand, walk, carry, work (en cuclillas), sit (hace falta un asiento a 0,45 m), dance (brazos
    en alto), row (rema), pull, push y staff (con bastón). Ropa: kilt (falda de lino), gown (vestido largo), robe (bata), tunic (túnica a la
    rodilla), hide (de piel) y bare (casi desnuda). `skin`, `cloth` y `hair` son colores de `srgb`.
    `load` es lo que lleva en la cabeza quien carga: basket, jar, bricks o wood.
    """
    p, skin = Part(), skin or SKIN[seed % len(SKIN)]
    cloth = cloth or {"robe": CHALK, "tunic": WOOL, "hide": HIDE, "bare": HIDE}.get(dress, LINEN)
    lean = {"pull": 34, "push": 26, "carry": 3, "work": 24, "row": 12}.get(pose, 2)
    step = {"walk": 0.30, "pull": 0.42, "push": 0.36, "carry": 0.24}.get(pose, 0.07)
    squat = pose == "work"
    low = squat or pose in ("sit", "row")
    hip = vec(0, 0, 0.30 if squat else 0.52 if low else 0.90)
    up = vec(sin(radians(lean)), 0, cos(radians(lean)))
    chest, neck = hip + up * 0.42, hip + up * 0.56
    head = hip + up * 0.74 + vec(0.03, 0, 0)
    raised = (-1 if seed % 2 else 1) if pose == "dance" and dress not in ("gown", "robe") else 0
    for side in (-1, 1):
        foot = vec(side * step - (0.12 if pose == "pull" else 0), side * 0.10, 0.03)
        if low:
            knee = vec(0.34, side * 0.17, 0.46 if squat else 0.50)
            limb(p, hip + vec(0, side * 0.09, 0), knee, 0.085, 0.065, skin)
            limb(p, knee, vec(0.14 if squat else 0.22, side * 0.17, 0.03), 0.062, 0.045, skin)
        elif side == raised:
            knee = vec(0.36, side * 0.14, 0.78)
            limb(p, hip + vec(0, side * 0.08, -0.05), knee, 0.085, 0.065, skin)
            limb(p, knee, vec(0.24, side * 0.12, 0.36), 0.062, 0.045, skin)
        else:
            limb(p, hip + vec(0, side * 0.08, -0.05), foot, 0.085, 0.05, skin)
    # Ropa y torso.
    if dress in ("kilt", "bare"):
        hem = 0.14 if squat else (0.30 if low else 0.50) if dress == "kilt" else (0.42 if low else 0.72)
        p.sheet([ring(vec(0.10 if low else 0, 0, hem), 0.21 + step * 0.35, 0.18), ring(hip + up * 0.12, 0.135, 0.165)], cloth, closed=True)
        p.sheet([ring(hip + up * 0.10, 0.12, 0.155), ring(chest, 0.125, 0.20), ring(neck, 0.05, 0.075)], skin, closed=True)
    elif dress in ("tunic", "hide"):
        hem = 0.14 if squat else (0.34 if low else 0.46) if dress == "tunic" else (0.38 if low else 0.60)
        skirt = ring(vec(0.10 if low else 0, 0, hem), 0.20 + step * 0.35, 0.19)
        if dress == "hide":  # borde desigual
            skirt = [q + vec(0, 0, 0.07 * (-1) ** k) for k, q in enumerate(skirt)]
        waist = hip + up * 0.14
        p.sheet([skirt, ring(waist, 0.13, 0.165), ring(chest, 0.135, 0.205)], cloth, closed=True)
        p.sheet([ring(waist - up * 0.03, 0.142, 0.176), ring(waist + up * 0.03, 0.142, 0.176)], tuple(np.array(cloth) * 0.45), closed=True)
        p.sheet([ring(chest, 0.135, 0.205), ring(neck, 0.05, 0.075)], cloth if dress == "tunic" else skin, closed=True)
        if dress == "hide":  # tirante sobre un hombro
            a, b = chest + vec(0.13, 0.02, -0.02), chest + vec(-0.13, 0.02, -0.02)
            p.sheet([[a, a + vec(0, 0.10, 0)], [neck + vec(0.04, 0.09, 0.0), neck + vec(0.04, 0.17, -0.03)], [b, b + vec(0, 0.10, 0)]], cloth)
    else:
        # Sentada, la falda cae por delante de las rodillas.
        skirt = [ring(vec(0.23, 0, 0.09), 0.18, 0.29), ring(vec(0.19, 0, 0.46), 0.32, 0.31), ring(vec(0.15, 0, 0.62), 0.27, 0.25)] if low else [ring(vec(0, 0, 0.12), 0.20, 0.19)]
        if squat:
            skirt = [ring(vec(0.18, 0, 0.04), 0.26, 0.28), ring(vec(0.18, 0, 0.38), 0.31, 0.30), ring(vec(0.16, 0, 0.50), 0.26, 0.25)]
        p.sheet([*skirt, ring(hip + up * (0.27 if squat else 0.18 * low), 0.15, 0.17), ring(chest, 0.13, 0.20), ring(neck, 0.05, 0.07)], cloth, closed=True)
    # Brazos.
    for side in (-1, 1):
        shoulder = chest + up * 0.08 + vec(0, side * 0.19, 0)
        if pose in ("pull", "push"):
            elbow, hand = shoulder + vec(0.18, side * 0.02, -0.16), shoulder + vec(0.40, -side * 0.12, -0.06)
        elif pose == "carry":
            elbow, hand = shoulder + vec(0.12, side * 0.16, 0.14), shoulder + vec(0.04, side * 0.02, 0.40)
        elif pose == "work":
            elbow, hand = shoulder + vec(0.20, side * 0.05, -0.18), shoulder + vec(0.44, -side * 0.04, -0.22 + 0.28 * (side > 0))
        elif pose == "sit":
            elbow, hand = shoulder + vec(0.16, side * 0.05, -0.20), shoulder + vec(0.42, side * 0.02, -0.14)
        elif pose == "row":
            elbow, hand = shoulder + vec(0.24, side * 0.05, -0.14), shoulder + vec(0.52, -side * 0.06, -0.12)
        elif pose == "dance":
            elbow, hand = shoulder + vec(0.04, side * 0.17, 0.17), shoulder + vec(0.08, side * 0.13, 0.47)
        else:
            swing = side * step * 0.8
            elbow, hand = shoulder + vec(-swing * 0.5, side * 0.05, -0.27), shoulder + vec(-swing + 0.05, side * 0.06, -0.50)
        sleeve = cloth if dress in ("gown", "robe", "tunic") else skin
        limb(p, shoulder, elbow, 0.05, 0.042, sleeve)
        limb(p, elbow, hand, 0.04, 0.032, skin)
    p.blob(head, (0.105, 0.09, 0.135), 0, 1, skin, 3, 5)
    p.blob(head + vec(-0.025, 0, 0.035), (0.118, 0.112, 0.125 if dress != "gown" else 0.19), 0, 2, hair, 3, 5)
    if pose == "carry":
        t = head + vec(0, 0, 0.16)
        load = load or ("basket" if seed % 2 else "jar")
        if load == "basket":
            p.lathe([(0.14, 0), (0.24, 0.14), (0.25, 0.26)], t, 6, REED)
        elif load == "jar":
            p.lathe([(0.07, 0), (0.17, 0.18), (0.13, 0.38), (0.06, 0.44)], t, 6, srgb(168, 104, 70))
        elif load == "bricks":
            p.box(t, (0.36, 0.46, 0.09), 0, 1, CLAY, bottom=True)
            p.box(t + vec(0, 0, 0.10), (0.34, 0.36, 0.09), 0, 1, tuple(np.array(CLAY) * 0.88))
        elif load == "wood":
            for y, z in ((-0.07, 0.03), (0.07, 0.04), (0.0, 0.14)):
                p.tube([t + vec(0.02, y - 0.65, z), t + vec(-0.02, y + 0.65, z)], 0.06, 4, DARK_WOOD if z > 0.1 else WOOD)
    if pose == "staff":
        limb(p, vec(0.32, -0.3, 0), vec(0.30, -0.3, 1.75), 0.018, 0.018, DARK_WOOD, 3)
    return p


# --- Animales ---------------------------------------------------------------------------------
def beast(length, height, bulk, tone, belly=None, neck=(0.42, 0.34), head=0.42, horns=0.0, ears=0.0, load=False, tail=0.5, seed=0, stout=1.0, mane=None, muzzle=None):
    """Cuadrúpedo: sirve de burro, vaca, oveja o cabra según las medidas.

    `stout` engorda el cuello y la cabeza; `mane` y `muzzle` son el color de la crin y del hocico. Sin ellos, un
    burro de cuello fino se lee como una llama.
    """
    p = Part()
    l, h, b = length, height, bulk
    leg = h * 0.52
    mid = leg + b * 0.48
    belly = belly or tone
    rings = []
    for x, rx, rz, dz in ((-0.5, 0.18, 0.22, 0.04), (-0.42, 0.40, 0.46, 0.02), (0.0, 0.46, 0.50, -0.03), (0.34, 0.42, 0.50, 0.0), (0.48, 0.20, 0.28, 0.06)):
        rings.append([(x * l, rx * b * cos(t), mid + dz * b + rz * b * sin(t)) for t in np.arange(6) / 6 * 2 * pi + 0.5])
    p.sheet(rings, tone, closed=True)
    p.add(rings[0], [tuple(range(6))], tone)
    p.add(rings[-1], [tuple(reversed(range(6)))], tone)
    for x in (-0.38, 0.34):
        for side in (-1, 1):
            limb(p, vec(x * l, side * b * 0.26, leg + b * 0.1), vec(x * l + 0.03, side * b * 0.25, 0), b * 0.13, b * 0.07, belly, 3)
    a = vec(0.40 * l, 0, mid + b * 0.22)
    c = a + vec(neck[0] * h * 0.62, 0, neck[1] * h)
    limb(p, a, c, b * 0.24 * stout, b * 0.15 * stout, tone, 5)
    n = c + vec(head * h * 0.62, 0, -head * h * 0.30)
    limb(p, c + vec(-0.05, 0, 0.03), n, b * 0.19 * stout, b * 0.10 * stout, tone, 5)
    if mane:
        up = vec(-neck[1], 0, neck[0] * 0.62) / np.hypot(neck[1], neck[0] * 0.62)
        low, high = a + up * b * 0.20 * stout, c + vec(0.02, 0, 0.03) + up * b * 0.13 * stout
        p.add([low, high, high + up * 0.07, low + up * 0.05], [(0, 1, 2, 3), (3, 2, 1, 0)], mane)
    if muzzle:
        limb(p, c + (n - c) * 0.66, c + (n - c) * 1.03, b * 0.135 * stout, b * 0.115 * stout, muzzle, 5)
    p.add([n + vec(0, y, z) for y, z in ((-0.07, -0.05), (0.07, -0.05), (0, 0.09))], [(0, 1, 2)], srgb(60, 48, 42))
    for side in (-1, 1):
        if horns:
            p.tube([c + vec(0, side * 0.07, 0.10), c + vec(0.02, side * horns * 0.7, 0.10 + horns * 0.5), c + vec(0.05, side * horns * 0.55, 0.12 + horns * 1.1)], [0.035, 0.026, 0.008], 3, srgb(214, 204, 180), caps=False)
        if ears:
            wide = max(0.08, ears * 0.5)
            p.add([c + vec(0.05 - wide, side * 0.05, 0.08), c + vec(0.05, side * 0.07, 0.08), c + vec(-0.05, side * (0.10 + ears * 0.2), 0.08 + ears)], [(0, 1, 2), (2, 1, 0)], tone)
    limb(p, vec(-0.5 * l, 0, mid + b * 0.25), vec(-0.54 * l, 0, mid + b * 0.25 - tail * h), 0.03, 0.045, tone, 3)
    if load:
        for side in (-1, 1):
            p.blob((-0.04 * l, side * b * 0.62, mid + b * 0.12), (l * 0.24, b * 0.26, b * 0.40), 0.05, 3, REED, 4, 6)
        p.box((-0.04 * l, 0, mid + b * 0.46), (l * 0.42, b * 0.95, 0.06), 0, 0.9, srgb(142, 112, 78))
    return p


def bird(span=2.2, tone=(70, 62, 56), wing=(48, 42, 40), seed=0):
    """Ave que planea, con el origen en el cuerpo. Va por un recorrido de `Crowd.air`."""
    p, s = Part(), span / 2
    p.blob((0, 0, 0), (0.24 * span, 0.075 * span, 0.07 * span), 0, seed, srgb(*tone), 3, 5)
    for side in (-1, 1):
        q = [(0.13 * span, 0.0, 0.02), (-0.09 * span, 0.0, 0.02), (0.10 * span, side * 0.55 * s, 0.10 * s), (-0.10 * span, side * 0.50 * s, 0.08 * s), (-0.09 * span, side * s, 0.02 * s)]
        p.add(q, [(0, 1, 3, 2), (2, 3, 4)] if side < 0 else [(2, 3, 1, 0), (4, 3, 2)], srgb(*wing))
    p.add([(-0.18 * span, 0, 0), (-0.36 * span, 0.07 * span, 0), (-0.36 * span, -0.07 * span, 0)], [(0, 1, 2)], srgb(*wing))
    return p


# --- Plantas ----------------------------------------------------------------------------------
def palm(seed=0, height=10.5):
    """Palmera datilera: tronco algo curvo y hojas plumosas que caen."""
    rng = np.random.default_rng(seed)
    p = Part()
    bend = rng.uniform(0.3, 1.3)
    t = np.linspace(0, 1, 5)
    trunk = np.c_[bend * t**2, 0.3 * np.sin(t * 2), height * t]
    p.tube(trunk, [0.34, 0.25, 0.23, 0.22, 0.27], 4, srgb(124, 98, 70), caps=False)
    top = trunk[-1]
    n = 13
    for k in range(n):
        a = 2 * pi * k / n * 2.4 + rng.normal(0, 0.12)
        lift = rng.uniform(0.15, 1.0) if k < 9 else rng.uniform(-0.45, 0.05)
        size = rng.uniform(3.6, 4.7) * (1 if k < 9 else 0.86)
        d, side = vec(cos(a), sin(a), 0), vec(-sin(a), cos(a), 0)
        rib = [top + d * size * s * (1 - 0.10 * s) + vec(0, 0, size * (lift * s - (0.62 + 0.30 * lift) * s * s)) for s in np.linspace(0, 1, 5)]
        tone = np.array(srgb(96, 116, 58)) * rng.uniform(0.75, 1.2) if k < 9 else np.array(srgb(142, 126, 74)) * rng.uniform(0.8, 1.1)
        wide = np.array([0.12, 0.92, 1.0, 0.78, 0.05]) * size * 0.18
        for s in range(4):
            q0, q1 = rib[s], rib[s + 1]
            for z in (-1, 1):
                # Dos dientes por tramo: de lejos se leen como hojas sueltas.
                o0 = q0 + side * z * wide[s] + (q1 - q0) * 0.45 + vec(0, 0, -wide[s] * 0.5)
                o1 = q1 + side * z * wide[s + 1] * 0.8 + (q1 - q0) * 0.25 + vec(0, 0, -wide[s + 1] * 0.5)
                f = (0, 1, 2, 3) if z < 0 else (3, 2, 1, 0)
                p.add([q0, q1, o1, o0], [f], tuple(tone * (0.88 + 0.07 * s) * (1.06 if z > 0 else 0.94)))
    for k in range(2):
        a = 2.6 * k + 0.4
        p.blob(top + vec(0.55 * cos(a), 0.55 * sin(a), -0.75), (0.28, 0.28, 0.55), 0.1, k, srgb(168, 96, 46), 2, 5)
    return p


def tree(seed=0, size=1.0, tone=(94, 112, 58), bole=2.6, bark=(112, 90, 66), blobs=5):
    """Árbol de copa redonda: tronco corto y copa en varios bultos. Mide unos 6,4 metros por `size`.

    `bole` es lo que mide el tronco hasta la copa, también por `size`.
    """
    rng = np.random.default_rng(seed)
    p = Part()
    h = bole * size
    p.tube([(0, 0, 0), (0.15, 0.1, h * 0.6), (0.1, -0.1, h * 1.2)], [0.34 * size, 0.24 * size, 0.18 * size], 5, srgb(*bark), caps=False)
    for k in range(blobs):
        a = 2 * pi * k / blobs + rng.normal(0, 0.3)
        r = (1.7 if k else 0.2) * size
        c = np.array(srgb(*tone)) * rng.uniform(0.75, 1.2)
        p.blob((r * cos(a), r * sin(a), h + (1.2 if k else 2.3) * size + rng.normal(0, 0.25)), np.array([2.0, 2.0, 1.5]) * size * rng.uniform(0.8, 1.1), 0.2, seed * 7 + k, tuple(c), 4, 7)
    return p


def conifer(seed=0, height=12.0, spread=0.20, tone=(62, 88, 56), tiers=5, bare=0.14, bark=(104, 82, 64)):
    """Conífera: pisos de ramas que caen, de más anchos abajo. `spread` es el radio partido por la altura."""
    rng = np.random.default_rng(seed)
    p = Part()
    p.tube([(0, 0, 0), (0, 0, height * 0.55)], [height * 0.024, height * 0.012], 4, srgb(*bark), caps=False)
    n = 8
    for k in range(tiers):
        low = height * (bare + (0.86 - bare) * (k / tiers) ** 0.92)
        top = min(height, low + height * (1.0 - bare) / tiers * 1.75)
        r = height * spread * (1 - k / tiers) ** 0.85
        t = (np.arange(n) + rng.uniform(0, 1)) / n * 2 * pi
        # Puntas y huecos alternados: de lejos se leen como ramas sueltas.
        far = r * np.where(np.arange(n) % 2, 1.0, 0.66) * rng.uniform(0.88, 1.12, n)
        skirt = [(a * cos(b), a * sin(b), low - 0.16 * a + rng.normal(0, 0.02 * r)) for a, b in zip(far, t)]
        shades = [tuple(np.array(srgb(*tone)) * rng.uniform(0.78, 1.15) * (0.86 + 0.24 * k / tiers)) for _ in range(n)]
        p.add([*skirt, (0, 0, top)], [(i, (i + 1) % n, n) for i in range(n)], shades)
    return p


def shrub(seed=0, size=1.2, tone=(108, 112, 70), blobs=3):
    """Matorral bajo de `size` metros de alto."""
    rng = np.random.default_rng(seed)
    p = Part()
    for k in range(blobs):
        a, r = 2 * pi * k / blobs + rng.normal(0, 0.4), size * 0.42 * (blobs > 1)
        c = np.array(srgb(*tone)) * rng.uniform(0.74, 1.18)
        s = size * rng.uniform(0.72, 1.0)
        p.blob((r * cos(a), r * sin(a), s * 0.42), (s * 0.62, s * 0.62, s * 0.52), 0.26, seed * 11 + k, tuple(c), 3, 6)
    return p


def grass(seed=0, height=0.55, blades=16, tone=(132, 128, 72), spread=0.5):
    """Mata de pasto: hojas de un triángulo que salen de un mismo pie. `spread` es el radio partido por la altura."""
    rng = np.random.default_rng(seed)
    p = Part()
    for _ in range(blades):
        a, h = rng.uniform(0, 2 * pi), height * rng.uniform(0.6, 1.05)
        out = vec(cos(a), sin(a), 0) * height * spread
        side = vec(-sin(a), cos(a), 0) * height * 0.055
        foot = out * rng.uniform(0.0, 0.35)
        p.add([foot - side, foot + side, foot + out * rng.uniform(0.3, 1.0) + vec(0, 0, h)], [(0, 1, 2)], tuple(np.array(srgb(*tone)) * rng.uniform(0.7, 1.2)))
    return p


def canopy(seed=0, size=24.0, height=26.0, tone=(58, 84, 42), crowns=4):
    """Mata de selva para verla desde arriba: unas cuantas copas juntas, sin troncos, en unos 100 triángulos.

    `size` es el ancho y `height` la altura de las copas más altas. Los lados bajan casi hasta el suelo,
    para que varias matas juntas se lean como un bosque cerrado.
    """
    rng = np.random.default_rng(seed)
    p, n = Part(), 7
    for k in range(crowns):
        a, far = 2 * pi * k / crowns + rng.normal(0, 0.3), size * 0.26 * (k > 0 or crowns < 4)
        r, h = size * rng.uniform(0.25, 0.34), height * rng.uniform(0.74, 1.0)
        x, y = far * cos(a), far * sin(a)
        t = (np.arange(n) + rng.uniform(0, 1)) / n * 2 * pi
        rings = []
        for share, z in ((0.92, 0.12), (1.0, 0.62), (0.62, 0.90)):
            wide = r * share * rng.uniform(0.84, 1.14, n)
            rings.append(np.c_[x + wide * np.cos(t), y + wide * np.sin(t), h * (z + rng.uniform(-0.03, 0.03, n))])
        c = np.array(srgb(*tone)) * rng.uniform(0.76, 1.22)
        p.sheet(rings, [[tuple(c * k * rng.uniform(0.9, 1.1)) for _ in range(n)] for k in (0.6, 0.95, 1.0)], closed=True)
        top = len(rings) - 1
        p.add([*rings[top], (x, y, h)], [(i, (i + 1) % n, n) for i in range(n)], [tuple(c * rng.uniform(1.0, 1.16)) for _ in range(n)])
    return p


def papyrus(seed=0):
    """Mata de papiro de unos tres metros, con sus penachos."""
    rng = np.random.default_rng(seed)
    p = Part()
    for _ in range(9):
        a, r = rng.uniform(0, 2 * pi), rng.uniform(0.05, 0.75)
        base = vec(r * cos(a), r * sin(a), -0.6)
        tip = base * vec(1.9, 1.9, 0) + vec(rng.normal(0, 0.2), rng.normal(0, 0.2), rng.uniform(2.0, 3.3))
        green = np.array(srgb(104, 124, 58)) * rng.uniform(0.8, 1.2)
        side = vec(-sin(a), cos(a), 0) * 0.05
        p.add([base - side, base + side, tip + side * 0.6, tip - side * 0.6], [(0, 1, 2, 3)], tuple(green))
        s = rng.uniform(0.40, 0.60)
        ring = [tip + vec(s * cos(t + a), s * sin(t + a), 0.16) for t in np.arange(5) / 5 * 2 * pi]
        p.add([tip + vec(0, 0, -0.10), *ring], [(0, 1 + k, 1 + (k + 1) % 5) for k in range(5)], tuple(np.array(srgb(152, 160, 86)) * rng.uniform(0.85, 1.15)))
    return p


# --- Barcos -----------------------------------------------------------------------------------
def hull(length, beam, rise, deck, sections=15, across=9, tone=WOOD, draft=1.05):
    """Casco de fondo redondeado, con proa y popa levantadas `rise` metros. `draft` es lo que se hunde."""
    p = Part()
    g, rim = [], []
    for s in np.linspace(-1, 1, sections):
        a = abs(s)
        half = beam / 2 * max(1 - a**2.7, 0.0) ** 0.72 + 0.10
        gun = deck + rise * a**2.8
        keel = -draft + (deck + rise + draft - 0.55) * a**2.9
        x = s * length / 2 * (1 + 0.03 * a**6)
        t = np.linspace(-pi / 2, pi / 2, across)
        g.append(np.c_[np.full(across, x), half * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** 0.75, gun - (gun - keel) * np.cos(t) ** 0.8])
        rim.append((x, half, gun))
    depth = np.abs(np.linspace(-1, 1, across - 1))  # el fondo, más oscuro que la borda
    tones = [[tuple(np.array(tone) * k) for k in 0.58 + 0.40 * depth**0.8] for _ in range(sections)]
    p.sheet(g, tones)
    top = [[(x, -h * 0.94, z - 0.32), (x, -h * 0.45, z - 0.28), (x, h * 0.45, z - 0.28), (x, h * 0.94, z - 0.32)] for x, h, z in rim]
    p.sheet(top, tuple(np.array(tone) * 1.18), flip=True)
    for side in (-1, 1):
        p.tube([(x, side * h, z + 0.05) for x, h, z in rim], 0.12, 4, tuple(np.array(tone) * 0.8), caps=False)
    return p, rim


def boat(length=12.0, beam=2.6, rise=1.1, deck=0.55, rowers=0, sail=None, crew=2, tone=WOOD, dress="kilt", skin=None, cloth=None):
    """Barco de madera para casi cualquier época, con la línea de agua en el cero.

    `rowers` son remeros por banda, `crew` gente de pie y `sail` el color de una vela cuadrada.
    """
    p, rim = hull(length, beam, rise, deck, 13, 7, tone, min(1.05, 0.3 * beam))
    at = lambda x, k: float(np.interp(x, [q[0] for q in rim], [q[k] for q in rim]))  # noqa: E731
    who = lambda pose, k: person(pose, dress, k, skin, cloth)  # noqa: E731
    for k in range(rowers):
        x = -length * 0.27 + length * 0.52 * (k + 0.5) / rowers
        p.box((x + 0.1, 0, deck - 0.36), (0.22, 1.7 * at(x, 1), 0.08), 0, 1, DARK_WOOD, bottom=True)
        for side in (-1, 1):
            y, z = side * at(x, 1) * 0.55, deck - 0.80
            p.join(who("row", k + (side > 0)), (x, y, z), 180)
            grip, lock = vec(x - 0.62, y, z + 1.0), vec(x - 0.45, side * at(x, 1), at(x, 2) + 0.12)
            tip = lock + (lock - grip) / np.linalg.norm((lock - grip)[:2]) * 2.0
            tip[2] = -0.12
            p.tube([grip, lock, tip], 0.035, 3, tone, caps=False)
            p.box(tip - vec(0, 0, 0.12), (0.07, 0.62, 0.24), 0, 1, tone)
    if sail is not None:
        x, tall = length * 0.10, length * 0.62
        p.tube([(x, 0, -0.1), (x, 0, tall)], [0.018 * length, 0.010 * length], 5, DARK_WOOD, caps=False)
        wide, low, high = beam * 1.55, tall * 0.34, tall * 0.94
        g = [[(x + 0.12 + 0.13 * tall * sin(pi * min(v * 0.85 + 0.1, 1)) * cos(u * pi / 2), u * wide * (1 - 0.08 * v), low + (high - low) * v)
              for u in np.linspace(-1, 1, 6)] for v in np.linspace(0, 1, 5)]
        p.sheet(g, [[tuple(np.array(sail) * (0.95 + 0.08 * ((i + j) % 2))) for j in range(5)] for i in range(5)])
        for z in (low, high):
            p.tube([(x + 0.1, -wide * 1.04, z), (x + 0.1, wide * 1.04, z)], 0.007 * length, 4, DARK_WOOD)
        for end in (-0.46, 0.46):
            p.tube([(x, 0, tall * 0.98), (length * end, 0, at(length * end, 2))], 0.02, 3, ROPE, caps=False)
    for k in range(crew):
        x = (-0.36 if k == 0 else 0.34 - 0.12 * (k - 1)) * length
        p.join(who("stand", k), (x, 0.12 * (-1) ** k, at(x, 2) - 0.36), 180 * (k % 2))
    # Remo de timón, a popa.
    p.tube([(-0.36 * length, 0.25, deck + 1.1), (-0.50 * length, 0.75 * beam / 2, -0.35)], 0.05, 4, DARK_WOOD, caps=False)
    return p


def skiff():
    """Esquife de papiro con un pescador."""
    p, rim = hull(6.4, 1.35, 0.95, 0.30, 9, 7, srgb(158, 146, 88))
    for x in (-1.9, -0.9, 0.2, 1.3, 2.1):
        z = np.interp(x, [q[0] for q in rim], [q[2] for q in rim])
        h = np.interp(x, [q[0] for q in rim], [q[1] for q in rim])
        p.tube([(x, -h, z + 0.05), (x, 0, -0.75), (x, h, z + 0.05)], 0.05, 3, srgb(120, 104, 62), caps=False)
    p.join(person("stand", "kilt", 1), (-1.2, 0, 0.0))
    p.tube([(-0.7, 0.35, 2.7), (-2.3, 0.75, -1.2)], 0.03, 3, DARK_WOOD, caps=False)
    return p


# --- Cosas de uso diario ----------------------------------------------------------------------
def awning(seed=0):
    """Toldo de lino sobre cuatro palos."""
    p = Part()
    for x, y in ((-2, -1.5), (2, -1.5), (2, 1.5), (-2, 1.5)):
        limb(p, vec(x, y, 0), vec(x * 0.98, y * 0.98, 2.3), 0.06, 0.05, DARK_WOOD, 4)
    g = [[(x * 2.2, y * 1.7, 2.3 - 0.28 * (1 - x * x) - 0.18 * (1 - y * y)) for x in np.linspace(-1, 1, 4)] for y in np.linspace(-1, 1, 4)]
    p.sheet(g, srgb(222, 208, 178))
    p.sheet(np.array(g) - [0, 0, 0.03], srgb(180, 164, 134), flip=True)
    return p


def jars():
    p = Part()
    for x, y, s in ((0, 0, 1.0), (0.55, 0.15, 0.85), (0.2, 0.6, 0.95), (-0.45, 0.4, 0.8)):
        p.lathe([(0.10 * s, 0), (0.24 * s, 0.28 * s), (0.20 * s, 0.58 * s), (0.09 * s, 0.72 * s)], (x, y, 0), 6, srgb(172, 110, 76))
    return p


def campfire(seed=0):
    """Piedras en corro y leña. La llama y el humo los pone la página: `Crowd.emit("fire", …)`."""
    rng = np.random.default_rng(seed)
    p = Part()
    for k in range(8):
        a = 2 * pi * k / 8
        p.blob((0.62 * cos(a), 0.62 * sin(a), 0.08), 0.17 * rng.uniform(0.8, 1.15), 0.25, k, tuple(np.array(srgb(128, 120, 110)) * rng.uniform(0.7, 1.1)), 2, 5)
    for k in range(4):
        a = pi * k / 4 + 0.3
        p.tube([(-0.42 * cos(a), -0.42 * sin(a), 0.05), (0.42 * cos(a), 0.42 * sin(a), 0.20)], 0.055, 4, srgb(58, 44, 36))
    p.lathe([(0.40, 0.02), (0.22, 0.10), (0.02, 0.13)], (0, 0, 0), 7, (*srgb(255, 120, 40), 0.25))
    return p


# --- Reparto de base: cada maqueta añade los suyos ------------------------------------------------
MODELS.update({
    "man-stand": lambda: person("stand", "kilt", 0),
    "man-walk": lambda: person("walk", "kilt", 1),
    "man-pull": lambda: person("pull", "kilt", 2),
    "man-push": lambda: person("push", "kilt", 0),
    "man-carry": lambda: person("carry", "kilt", 1),
    "man-carry-jar": lambda: person("carry", "kilt", 2),
    "man-work": lambda: person("work", "kilt", 0),
    "man-staff": lambda: person("staff", "kilt", 1),
    "woman": lambda: person("walk", "gown", 0),
    "woman-carry": lambda: person("carry", "gown", 2),
    "skiff": skiff,
    "donkey": lambda: beast(1.30, 1.18, 0.54, srgb(128, 116, 104), srgb(190, 178, 160), (0.40, 0.23), 0.60, ears=0.27, load=True, stout=1.45, mane=srgb(58, 50, 44), muzzle=srgb(206, 196, 180)),
    "cow": lambda: beast(2.1, 1.45, 0.78, srgb(134, 82, 52), None, (0.40, 0.18), 0.42, horns=0.44),
    "cow-pied": lambda: beast(2.1, 1.45, 0.78, srgb(208, 194, 172), srgb(96, 62, 44), (0.40, 0.18), 0.42, horns=0.44),
    "sheep": lambda: beast(1.05, 0.80, 0.50, srgb(204, 190, 162), srgb(120, 96, 74), (0.36, 0.22), 0.40, horns=0.16),
    "goat": lambda: beast(1.0, 0.82, 0.40, srgb(96, 72, 54), None, (0.36, 0.34), 0.38, horns=0.20),
    "palm-a": lambda: palm(1, 11.0),
    "palm-b": lambda: palm(2, 8.6),
    "palm-c": lambda: palm(5, 13.0),
    "tree-a": lambda: tree(1, 1.0),
    "tree-b": lambda: tree(2, 0.8, (112, 122, 70)),
    "papyrus": lambda: papyrus(1),
    "papyrus-b": lambda: papyrus(4),
    "awning": awning,
    "jars": jars,
    "bird": bird,
    "campfire": campfire,
})
for _k, _name in enumerate("ab"):
    MODELS[f"conifer-{_name}"] = lambda k=_k: conifer(k, 13.0 - 3 * k)
    MODELS[f"shrub-{_name}"] = lambda k=_k: shrub(k, 1.2 - 0.3 * k)
    MODELS[f"grass-{_name}"] = lambda k=_k: grass(k)
    MODELS[f"canopy-{_name}"] = lambda k=_k: canopy(k)
MOTIONS.update(conifer={"SWAY": ""}, canopy={"SWAY": ""})
