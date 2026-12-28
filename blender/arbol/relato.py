"""Lo que cuentan los relatos del Roraima, colocado en la maqueta: los hermanos, el agua y los peces, los frutos, los animales y los platanales.

Todo va mucho más grande de lo que sería, para que se vea: un hermano mide 290 metros. Lo dicen los textos.
"""

import json

import numpy as np
from mathutils import Vector

import life
import plan as P
from comun.place import DATA
from comun.shapes import Part, to_object

SITES = json.loads((DATA / "sitios.json").read_text())
GIANT = 170.0  # escala de los hermanos

# El corte visto desde fuera: `u` va hacia la derecha a lo largo de la boca y `w`, hacia dentro de la madera.
_a = np.radians(P.NOTCH["face"])
OUT = np.array([np.sin(_a), np.cos(_a)])
RIGHT = np.array([-OUT[1], OUT[0]])


def spot(u, w):
    return np.array(P.NOTCH["at"]) + u * RIGHT - w * OUT


def facing(d):
    """Giro de una copia para que mire hacia `d` (este, norte)."""
    return float(np.degrees(np.arctan2(d[1], d[0])))


def rim():
    """Borde de la cima delante del corte, de izquierda a derecha: sitio y hacia dónde cae."""
    c = np.load(DATA / "contornos-pemon.npz")["roraima"].astype(float)
    q = c - P.NOTCH["at"]
    u, w = q @ RIGHT, -(q @ OUT)
    near = np.hypot(u, w) < 2600
    a = int(np.argmin(np.where(near, np.hypot(u + 1330, w - 90), 1e9)))
    b = int(np.argmin(np.where(near, np.hypot(u - 1430, w + 60), 1e9)))
    n = len(c)
    one, two = [np.arange(a, a + (b - a) % n + 1) % n, np.arange(a, a - (a - b) % n - 1, -1) % n]
    k = one if len(one) < len(two) else two
    p = c[k]
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    out = np.c_[d[:, 1], -d[:, 0]]
    if (out @ OUT).mean() < 0:
        out = -out
    return p, out


def at_rim(line, u):
    p, out = line
    k = int(np.abs((p - P.NOTCH["at"]) @ RIGHT - u).argmin())
    near = out[max(0, k - 6): k + 7].mean(0)
    return p[k], near / np.linalg.norm(near)


# --- Los hermanos ---------------------------------------------------------------------------------
def brothers(crowd):
    """Dos talan, uno a cada lado de la boca, y tres esperan en la parte seca."""
    where = [("man-work-strike", -1120, 215, -RIGHT, 14, 1.02), ("man-work-raise", 1262, 190, RIGHT, -16, 1.05),
             ("man-point", 330, 250, OUT, -28, 0.97), ("man-basket", 655, 330, OUT, 32, 0.98), ("man-rest", 60, 560, OUT, 18, 1.03)]
    for kind, u, w, way, turn, size in where:
        x, y = spot(u, w)
        crowd.put(kind, x, y, facing(way) + turn, "hermanos", GIANT * size, crowd.relief.height(x, y) - 3, 1.0)
    rng = np.random.default_rng(12)
    for u0, w0, su, sw, n in ((-960, 330, 190, 150, 17), (1080, 330, 170, 130, 19), (200, 420, 420, 170, 9)):
        for _ in range(n):
            u, w = u0 + rng.normal(0, su), w0 + rng.normal(0, sw)
            x, y = spot(np.clip(u, -1180, 1330), np.clip(w, 110, 1100))
            z = max(float(crowd.relief.height(x, y)), P.FLOOD + 1)
            crowd.put(f"chip-{rng.integers(3)}", x, y, None, "corte", rng.uniform(45, 115), z, rng.uniform(0.9, 1.08))


# --- El agua que se escapa ------------------------------------------------------------------------
JETS = [(-1065, 235), (-775, 285), (-480, 250), (-205, 200)]  # sitio en la boca y ancho


def flood(crowd):
    """Una lámina de agua dentro del corte, cuatro chorros y los peces."""
    line = rim()
    # A la derecha el suelo queda por encima del agua: ahí la lámina se mete debajo de la roca.
    wet = int(np.argmax((line[0] - P.NOTCH["at"]) @ RIGHT > -60))
    p, out = line[0][:wet], line[1][:wet]
    lip = p + out * 1.5
    back = [spot(110, 40), spot(600, 60), spot(1250, 300), spot(1560, 800), spot(1560, 1100), spot(700, 1900), spot(-700, 1900), spot(-1420, 1100), spot(-1390, 60)]
    # Junto al borde el agua baja hasta el labio de roca: si no, se quedaría colgada en el aire.
    brim = np.array([float(crowd.relief.height(*(q - o * 26))) for q, o in zip(p, out)])
    brim = np.minimum(np.convolve(np.r_[[brim[0]] * 3, brim, [brim[-1]] * 3], np.ones(7) / 7, "valid") + 7, P.FLOOD)
    part = Part()
    rows = [np.c_[lip - out * s, brim * (1 - k) + P.FLOOD * k] for s, k in ((0, 0.0), (38, 0.45), (95, 0.85), (170, 1.0))]
    part.sheet(rows)
    ring = np.array([*rows[-1][:, :2], *back])
    part.add(np.c_[ring, np.full(len(ring), P.FLOOD)], [tuple(range(len(ring)))])
    v = np.vstack(part.v)
    turn = lambda q: np.cross(v[list(q)], np.roll(v[list(q)], -1, 0)).sum(0)[2]  # noqa: E731  (positivo si mira hacia arriba)
    part.f = [list(q) if turn(q) > 0 else list(reversed(q)) for q in part.f]
    to_object(part, "crecida", "water", "agua")
    rng = np.random.default_rng(21)
    kinds = ["silver", "ruddy", "silver", "traira", "ruddy"]
    feet = []
    for n, (u, wide) in enumerate(JETS):
        at, way = at_rim(line, u)
        foot = min(float(crowd.relief.height(*(at + way * s))) for s in (70, 120))
        drop = P.FLOOD - foot
        feet.append((at, way, foot))
        crowd.emit("fall", (*(at + way * 6), P.FLOOD + 2), "agua", size=wide, height=drop, wind=tuple(way * 0.10))
        side = np.array([-way[1], way[0]]) * wide * (0.17 if n % 2 else -0.17)
        crowd.emit("fall", (*(at + side + way * 12), P.FLOOD + 6), "agua", size=0.58 * wide, height=drop + 4, wind=tuple(way * 0.18))  # el golpe fuerte, por delante
        crowd.emit("spray", (*(at + way * 85), foot + 5), "agua", size=wide * 1.25, height=170)
        for k in range(5):  # los que caen con el chorro
            z = foot + drop * (0.16 + 0.16 * k + rng.uniform(-0.04, 0.04))
            q = at + way * (34 + 40 * (1 - (z - foot) / drop)) + np.array([-way[1], way[0]]) * rng.uniform(-0.42, 0.42) * wide
            crowd.put(f"fish-{kinds[(n + k) % 5]}", *q, facing(way) + rng.uniform(-70, 70), "agua", rng.uniform(110, 165), z, rng.uniform(0.95, 1.1))
    # Los que asoman en el agua, y la traíra más grande, en el borde.
    for u, w, kind, size in ((-900, 420, "silver", 130), (-610, 300, "ruddy", 140), (-330, 380, "silver", 120), (-760, 640, "traira", 150), (-420, 700, "ruddy", 125), (-250, 210, "silver", 115)):
        x, y = spot(u, w)
        crowd.put(f"fish-{kind}", x, y, facing(OUT) + rng.uniform(-60, 60), "agua", size, P.FLOOD - 0.36 * size, 1.05)
    at, way = at_rim(line, -610)
    crowd.put("fish-traira", *(at + way * 60), facing(way) - 52, "agua", 235, P.FLOOD - 150, 1.08)
    # Tres saltan por encima del borde, una y otra vez.
    for n, (u, kind, start, high) in enumerate(((-920, "silver", 0, 190), (-300, "ruddy", 330, 150), (-620, "traira", 640, 230))):
        at, way = at_rim(line, u)
        foot = float(crowd.relief.height(*(at + way * 150)))
        t = np.linspace(0, 1, 13)
        far = -260 + 480 * t
        top = P.FLOOD - 130 + 4 * high * t * (1 - t) * 1.6 - (P.FLOOD - 130 - foot + 90) * t**2.6
        crowd.air(f"salto-{n}", [(*(at + way * f), z) for f, z in zip(far, top)], 24.0, 60.0)
        crowd.move(f"leap-{kind}", f"salto-{n}", start, 0.0, 74.0, "agua", 0.0, 1.05)


def basket(crowd):
    """El cesto con el que Žigé tapó el tocón, apoyado en la parte seca."""
    x, y = spot(905, 770)
    crowd.put("basket", x, y, facing(OUT) + 12, "agua", 350, crowd.relief.height(x, y) - 14, 1.0)


# --- Los frutos -----------------------------------------------------------------------------------
def fruits(crowd):
    """Colgados de la parte baja de la copa, más juntos en el lado del sol."""
    d = np.load(DATA / "copa.npz")
    v, f = d["v"].astype(float), d["f"]
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    m, n = v[f].mean(1), g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
    course = np.degrees(np.arctan2(m[:, 0] - P.AXIS[0], m[:, 1] - P.AXIS[1])) % 360
    out = np.hypot(m[:, 0] - P.AXIS[0], m[:, 1] - P.AXIS[1])
    ok = (n[:, 2] < -0.25) & (m[:, 2] < 8300) & (out > 2300)
    sunny = np.exp(-(((course - 228 + 180) % 360 - 180) / 62.0) ** 2)
    edge = np.clip((out - 2300) / 4200, 0.25, 1)
    odds = np.linalg.norm(g, axis=1) * ok * (0.10 + sunny) * edge * np.clip((8500 - m[:, 2]) / 1500, 0.1, 1)
    rng = np.random.default_rng(33)
    pick = rng.choice(len(f), 4000, replace=False, p=odds / odds.sum())
    kinds = [("fruit-banana-0", 350, 250), ("fruit-papaya", 235, 170), ("fruit-corn", 290, 190), ("fruit-cashew-0", 200, 150), ("fruit-orange", 165, 140), ("fruit-cashew-1", 200, 150), ("fruit-banana-1", 330, 250)]
    many = [36, 44, 44, 34, 42, 30, 30]
    order = np.repeat(np.arange(len(kinds)), many)
    rng.shuffle(order)
    done = []
    for k in pick:
        if len(done) >= len(order):
            break
        name, size, gap = kinds[order[len(done)]]
        if any(np.linalg.norm(m[k] - q) < 0.5 * (gap + g_) + 40 for q, g_ in done):
            continue
        done.append((m[k], gap))
        way = m[k][:2] - P.AXIS
        way /= np.linalg.norm(way)
        size *= rng.uniform(0.86, 1.14)
        crowd.put(name, *m[k][:2], None, "frutos", size, m[k][2] + 14, rng.uniform(0.98, 1.16), probe=(*(way * size * 0.9), -size * 0.75))
    return len(done)


# --- Loros y pericos ------------------------------------------------------------------------------
def parrots(crowd):
    """Dos bandadas que dan vueltas por el borde de la copa."""
    t = np.linspace(0, 2 * np.pi, 73)
    x, y = P.AXIS
    crowd.air("vuelta-grande", np.c_[x + 7700 * np.sin(t), y + 7500 * np.cos(t), 7250 + 420 * np.sin(3 * t + 1.0)], 260.0, 0.0)
    crowd.air("vuelta-corta", np.c_[2500 + 1500 * np.sin(t), -6700 + 760 * np.cos(t), 7150 + 260 * np.sin(t + 0.7)], 90.0, 0.0)
    rng = np.random.default_rng(41)
    kinds = ["bird-loro", "bird-perico", "bird-loro", "bird-guacamaya", "bird-perico"]
    for path, first, count, speed in (("vuelta-grande", 27200, 8, 95.0), ("vuelta-grande", 36500, 6, 95.0), ("vuelta-corta", 0, 12, 70.0)):
        for k in range(count):
            crowd.move(kinds[(k + count) % 5], path, first + k * rng.uniform(210, 330), rng.uniform(-300, 300), speed, "loros", rng.uniform(0, 6.28), rng.uniform(1.0, 1.12))


# --- Kalí y las avispas ---------------------------------------------------------------------------
def open_spot(crowd, points):
    """El punto del bejuco que mejor se ve desde el oeste y al que además le da el sol."""
    marks = []
    for q in points:
        way = (q[:2] - P.AXIS) / np.linalg.norm(q[:2] - P.AXIS)
        start = Vector((*(q[:2] + way * 90), q[2] + 120))
        seen = 0
        for course, height, worth in ((238, 3, 1), (248, 3, 1), (258, 3, 1), (228, 3, 1), (P.LIGHT["azimuth"], P.LIGHT["height"], 3)):
            a, e = np.radians(course), np.radians(height)
            hit, *_ = crowd.scene.ray_cast(crowd.graph, start, Vector((np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e))))
            seen += worth * (not hit)
        marks.append(seen - abs(q[2] - 4500) / 900)
    print("KALÍ", [round(float(m), 1) for m in marks], points[int(np.argmax(marks))])
    return int(np.argmax(marks))


def climber(crowd):
    """Kalí sube por un bejuco, vista de perfil, y arriba la esperan las avispas."""
    p = np.array(SITES["kali"])
    k = open_spot(crowd, p)
    at = p[k]
    way = at[:2] - P.AXIS
    way /= np.linalg.norm(way)
    face = np.array([way[1], -way[0]])  # mira al bejuco, y con la cabeza vuelta hacia fuera
    size = 620.0
    x, y = at[:2] + face * 0.082 * size + way * 26
    crowd.put("squirrel", x, y, facing(-face), "bejucos", size, at[2] - 70, 1.08, probe=(*(way * 260), 300))
    rng = np.random.default_rng(51)
    for n in range(12):
        a = rng.uniform(-1.5, 1.5)
        d = np.array([way[0] * np.cos(a) - way[1] * np.sin(a), way[0] * np.sin(a) + way[1] * np.cos(a)])
        q = at[:2] + d * rng.uniform(120, 330)
        crowd.put("wasp", *q, facing(at[:2] + way * 60 - q) + rng.uniform(-35, 35), "bejucos", rng.uniform(42, 66), at[2] + rng.uniform(40, 330), 1.1, probe=(*(d * 90), 60))
    leaves = np.load(DATA / "bejucos-hojas.npz")
    for q, s in zip(leaves["at"], leaves["size"]):
        way = q[:2] - P.AXIS
        way = way / np.linalg.norm(way)
        crowd.put(life.CROWNS[int(rng.integers(3))], *q[:2], None, "bejucos", (s, s, s * 0.8), q[2], rng.uniform(0.85, 1.1), probe=(*(way * 80), 60))


# --- El hueco de Akúli ----------------------------------------------------------------------------
def den(crowd):
    """Akúli dentro de su hueco, con la comida, la leña y el fuego."""
    way = np.array(SITES["hueco"]["n"][:2])
    way /= np.linalg.norm(way)
    side = np.array([way[1], -way[0]])
    middle = np.array(SITES["hueco"]["middle"])
    floor = SITES["akuli"][2]
    inside_ = middle[:2] - way * 95
    near = lambda x, y, z: (middle[0] + way[0] * 30 - x, middle[1] + way[1] * 30 - y, middle[2] + 120 - z)  # noqa: E731
    x, y = inside_ - side * 28
    crowd.put("agouti", x, y, facing(way) + 34, "akuli", 560, floor, 1.2, probe=near(x, y, floor))
    x, y = SITES["fuego"][:2]
    crowd.put("sticks", x, y, facing(way) + 60, "akuli", 105, floor, 1.0)
    crowd.emit("fire", (x, y, floor + 12), "akuli", size=62, height=120, light=520)
    rng = np.random.default_rng(61)
    fx, fy = SITES["comida"][:2]
    for n in range(9):
        q = np.array([fx, fy]) + side * rng.uniform(-70, 60) + way * rng.uniform(-40, 70)
        crowd.put(("food-corn", "food-papaya")[n % 3 == 1], *q, None, "akuli", rng.uniform(75, 105), floor - 2, 1.0, probe=near(*q, floor))
    q = np.array([fx, fy]) - way * 60
    crowd.put("sticks", *q, facing(side), "akuli", 130, floor, 0.9, probe=near(*q, floor))
    crowd.put("wax", *middle[:2], 0.0, "akuli", 1.0, middle[2], 1.0, probe=(*(way * 200), 160))


# --- Los platanales del norte ---------------------------------------------------------------------
def groves(crowd):
    """Plátanos que nadie plantó, al norte. Salen por encima de la selva."""
    rng = np.random.default_rng(71)
    done = []
    for _ in range(900):
        if len(done) >= 40:
            break
        x, y = 1500 + rng.normal(0, 620), 7450 + rng.normal(0, 330)
        if np.hypot(x, y) > P.RADIUS - 110 or any(np.hypot(x - a, y - b) < 118 for a, b in done):
            continue
        done.append((x, y))
        crowd.put(f"plant-banana-{rng.integers(2)}", x, y, None, "norte", rng.uniform(105, 165), crowd.floor(x, y, 6000) - 12, rng.uniform(0.92, 1.1))


def tell(crowd):
    brothers(crowd)
    flood(crowd)
    basket(crowd)
    print("FRUTOS", fruits(crowd))
    parrots(crowd)
    climber(crowd)
    den(crowd)
    groves(crowd)
