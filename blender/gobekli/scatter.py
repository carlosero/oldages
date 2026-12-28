"""Quién está dónde: la reunión contada por grupos, y las plantas, los animales y los fuegos de alrededor.

Nadie va repartido al azar. Cada grupo hace algo: tira del pilar, muele, cocina, baila, escucha, vuelve de la
caza o mira desde una azotea. Quien es de una pieza comprobada pisa suelo comprobado, para que nadie flote al
separar lo supuesto.
"""

from math import atan2, cos, degrees, hypot, pi, radians, sin

import numpy as np

import copies
import houses
import life
import plan as P
import works
from comun import light, scatter
from comun.ground import inside
from comun.shapes import Part, srgb, to_object

WHO = "reunion"
WIND = (0.42, 0.10)


def toward(a, b):
    return degrees(atan2(b[1] - a[1], b[0] - a[0]))


class Gathering(scatter.Crowd):
    """El reparto de siempre, con grupos de gente que no se pisan."""

    def __init__(self, relief, seed=77):
        super().__init__(relief, seed)
        self.people, self.fires = [], []

    def one(self, kind, x, y, look, piece=WHO, top=None, near=0.42, wobble=9, z=None, **more):
        """Una persona que mira hacia el punto `look`, o hacia un rumbo si es un número."""
        if isinstance(kind, (list, tuple)):
            kind = str(self.rng.choice(kind))
        if any(hypot(x - a, y - b) < near and abs((z or 0) - c) < 1.5 for a, b, c in self.people):
            return False
        turn = look if np.isscalar(look) else toward((x, y), look)
        self.people.append((x, y, z or 0))
        self.put(kind, x, y, turn + self.rng.normal(0, wobble), piece, self.rng.uniform(0.94, 1.05), z, top=top, **more)
        return True

    def round(self, at, r, count, kinds, piece=WHO, gap=None, look=None, jitter=0.10, start=None, **more):
        """Corro alrededor de un punto. `gap` son los rumbos, en grados desde el este, que quedan abiertos."""
        a0 = self.rng.uniform(0, 360) if start is None else start
        for k in range(count):
            if gap:
                a = gap[1] + (gap[0] + 360 - gap[1]) * (k + 0.5) / count
            else:
                a = a0 + 360 * k / count
            a, q = radians(a + self.rng.normal(0, 100 * jitter / max(r, 0.5) / 2)), r * (1 + self.rng.normal(0, jitter / 2))
            x, y = at[0] + q * cos(a), at[1] + q * sin(a)
            self.one(kinds, x, y, look if look is not None else at, piece, **more)

    def chat(self, at, count, piece=WHO, kids=0, **more):
        """Unos cuantos que hablan de pie: unos cuentan y otros escuchan."""
        a, r = self.rng.uniform(0, 360), 0.42 + 0.14 * count
        for k in range(count):
            b = radians(a + 360 * k / count + self.rng.normal(0, 9))
            q = r * self.rng.uniform(0.9, 1.15)
            kinds = life.TALK if k % 2 == 0 else life.STAND + life.ARMS + life.MOTHER
            self.one(kinds, at[0] + q * cos(b), at[1] + q * sin(b), at, piece, **more)
        for _ in range(kids):
            b = self.rng.uniform(0, 2 * pi)
            self.one(life.CHILDREN, at[0] + cos(b) * (r + 0.7), at[1] + sin(b) * (r + 0.7), at, piece, wobble=70, **more)

    def fire(self, at, piece, flame=1.0, light_=6.5, smoke=1.0):
        """Un hogar encendido, con su humo."""
        x, y = at
        z = float(self.relief.height(x, y))
        self.put("hogar-a", x, y, None, piece, 1.0, z - 0.02)
        self.emit("fire", (x, y, z + 0.16), piece, size=0.62 * flame, height=1.15 * flame, light=light_, amount=0.8, color="#ffa85a")
        self.emit("smoke", (x, y, z + 0.9), piece, size=0.55, height=17.0 * smoke, wind=WIND, amount=0.75 * smoke, color="#b7ab9c")
        self.fires.append((x, y, z, piece, flame))

    def glow(self):
        """Las llamas, solo para las fotos de prueba."""
        for x, y, z, piece, flame in self.fires:
            light.bulb((x, y, z + 0.7), 210 * flame, (1.0, 0.46, 0.14), 0.25, piece)
            p = Part()
            for k in range(4):
                a = pi / 2 * k + x
                p.blob((x + 0.13 * cos(a), y + 0.13 * sin(a), z + 0.45 + 0.08 * (k % 2)), (0.13, 0.13, 0.42), 0.2, k, srgb(255, 176, 70), 4, 6)
            to_object(p, "llama", "plain", piece)


# --- La plaza ----------------------------------------------------------------------------------------
def plaza(c):
    f = P.DATA["hogueras"]
    for at in f[:4]:
        c.fire(at, "cocina")
    c.fire(f[4], "cocina")
    c.fire(f[5], "danza", 1.5, 8.5, 1.3)
    c.fire(f[13], "cocina", 0.9)

    # Danza: corro con las manos cogidas; alrededor, quien mira, sentado delante y de pie detrás.
    at, r = P.DATA["danza"]["centro"], P.DATA["danza"]["radio"]
    for k in range(24):
        a = 2 * pi * k / 24
        x, y = at[0] + r * cos(a), at[1] + r * sin(a)
        c.people.append((x, y, 0))
        c.put(life.DANCE[(k * 5) % len(life.DANCE)], x, y, degrees(a) + 180, "danza", 1.0)
    c.round(at, 7.4, 9, life.SEAT, gap=(200, 330), jitter=0.12)
    c.round(at, 9.0, 10, life.STAND + life.ARMS + life.MOTHER + life.ELDER, gap=(205, 330), jitter=0.16)
    c.chat((45.4, -25.4), 3, kids=2)

    # Fuegos donde se asa y se come.
    c.put("asador", *f[1], 20, "cocina")
    c.round(f[1], 2.5, 9, life.SEAT, gap=(238, 292), jitter=0.10)
    c.round(f[1], 4.0, 5, life.STAND + life.ARMS, gap=(170, 345), jitter=0.18)
    c.one(life.TEND[0], f[1][0] - 0.4, f[1][1] - 1.55, f[1], "cocina")
    c.put("cocina", f[1][0] + 3.6, f[1][1] - 1.7, 200, "cocina")
    c.put("asador", *f[2], 100, "cocina")
    c.round(f[2], 2.4, 7, life.SEAT, gap=(225, 300), jitter=0.12)
    c.one(life.TEND[0], f[2][0] + 0.7, f[2][1] - 1.5, f[2], "cocina")
    c.chat((f[2][0] + 4.0, f[2][1] + 1.6), 4)
    c.round(f[3], 2.3, 6, life.SEAT, gap=(210, 300), jitter=0.12)
    c.one(life.ELDER, f[3][0] - 0.2, f[3][1] + 2.4, f[3])
    c.round((f[3][0] - 0.5, f[3][1] - 5.4), 1.7, 6, life.CHILDREN, jitter=0.35, wobble=60)
    c.put("cocina", f[3][0] + 3.1, f[3][1] + 1.2, 80, "cocina")

    # La cocina grande: tinas de piedra, quien aviva, quien trae agua y leña.
    k = f[0]
    c.put("tina", k[0] + 1.25, k[1] + 0.55, 0, "cocina")
    c.put("tina", k[0] - 1.15, k[1] + 0.95, 140, "cocina", 1.15)
    c.put("tina", k[0] + 0.55, k[1] + 1.75, 60, "cocina", 0.9)
    for x, y in ((1.75, 1.45), (-1.7, 1.75), (-0.2, -1.6)):
        c.one(life.TEND[0], k[0] + x, k[1] + y, k, "cocina")
    c.put("cocina", k[0] - 3.1, k[1] + 0.2, 10, "cocina")
    c.put("cocina", k[0] + 3.3, k[1] - 0.9, 150, "cocina")
    c.put("ramas", k[0] - 2.4, k[1] - 2.3, 30, WHO)
    c.one(life.BRING[0], k[0] + 2.9, k[1] + 1.7, k)
    c.one(life.BRING[2], k[0] - 2.7, k[1] - 1.3, k)
    c.one(life.BRING[1], k[0] + 1.0, k[1] + 3.1, (k[0], k[1] + 0.8))
    c.chat((k[0] - 0.4, k[1] - 4.6), 4, kids=1)

    # Un uro recién llegado, a medio despiezar.
    u = (f[4][0] + 3.9, f[4][1] + 1.0)
    c.put("uro", *u, 12, "caza")
    for x, y in ((-0.5, -1.15), (0.75, -1.05), (0.1, 1.35)):
        c.one(life.CARVE[1], u[0] + x, u[1] + y, u, "caza")
    c.round(u, 2.9, 5, life.STAND + life.ARMS + life.CHILDREN, gap=(175, 260), jitter=0.2)
    c.put("asador", *f[4], 60, "cocina")
    c.round(f[4], 2.4, 5, life.SEAT, gap=(300, 420), jitter=0.12)

    # Molenderas y molenderos, en dos corros, con el cereal al lado.
    for (x, y), count in (((-6, -28), 5), ((4, -27.5), 5)):
        c.round((x, y), 1.75, count, life.GRIND, "molienda", gap=(235, 300), jitter=0.06, wobble=5)
        c.put("gavillas", x + 0.2, y + 0.15, None, "molienda")
        c.put("cesto-a", x - 0.75, y - 0.1, None, "molienda")
        c.put("cesto-a", x + 0.75, y + 0.45, None, "molienda")
        c.put("losa", x - 2.9, y - 0.8, 100, "molienda")
    c.one(life.BRING[1], 0.6, -26.7, (4, -27.5))
    c.one(life.MOTHER, -8.8, -26.6, (-6, -28))

    # Los que acaban de llegar por el oeste, con sus fardos.
    w = f[13]
    c.round(w, 2.3, 6, life.SEAT, gap=(330, 390), jitter=0.12)
    c.one(life.GUARD, w[0] + 3.3, w[1] + 1.7, (w[0] + 9, w[1] + 6))
    c.one(life.GUARD, w[0] + 2.7, w[1] + 2.7, (w[0] + 9, w[1] + 6))
    c.chat((w[0] + 5.8, w[1] - 2.0), 3, kids=1)
    c.put("ramas", w[0] - 2.8, w[1] + 1.8, 50, WHO)
    c.put("cesto-a", w[0] - 2.9, w[1] - 0.2, None, WHO)

    # Corrillos entre fuego y fuego, y quien sube a los recintos.
    for x, y, n, kids in ((12.6, -28.4, 4, 1), (1.6, -31.2, 3, 0), (12.8, -36.6, 4, 2), (22.4, -36.6, 3, 0), (31.6, -36.8, 4, 1), (3.4, -37.4, 3, 2), (-13.4, -31.4, 3, 0), (17.4, -26.9, 3, 0)):
        c.chat((x, y), n, kids=kids)
    for x, y in ((21.6, -26.4), (22.2, -24.2), (21.8, -22.6)):
        c.one(life.BRING + life.STAND, x, y, (21.6, -20.5))
    c.one(life.ELDER, 23.6, -27.4, (18, -30))


def hunters(c):
    """Los que vuelven de la caza, en fila por el camino del sur, y quien sale a recibirlos."""
    line = np.array(P.DATA["caminos"]["sur"], float)
    at = lambda s: line[3] + (line[2] - line[3]) * s  # noqa: E731
    d = line[3] - line[2]
    way = degrees(atan2(d[1], d[0]))
    n = np.array([-d[1], d[0]]) / np.hypot(*d)
    k = 0
    for s, off, kind in ((0.02, 0.0, life.PAIR[0]), (0.24, 0.5, life.SHOULDER[0]), (0.20, -0.9, life.GUARD[0]), (0.42, -0.2, life.PAIR[0]), (0.60, 0.9, life.GUARD[1]), (0.64, -0.6, life.SHOULDER[0]), (0.80, 0.3, life.GUARD[0]), (0.88, -0.8, life.WALK[0]), (0.99, 0.4, life.GUARD[1]), (0.10, 1.3, life.GUARD[1]), (1.12, -0.4, life.BRING[0])):
        x, y = at(s) + n * off
        c.one(kind, x, y, way, "caza" if kind not in life.BRING else WHO, near=0.7)
        k += 1
    c.put("gacela-tendida", 19.4, -37.6, 40, "caza")
    c.put("gacela-tendida", 20.3, -36.9, 65, "caza")
    c.one(life.CARVE[1], 19.2, -36.6, (19.6, -37.3), "caza")
    c.one(life.TEND[0], 20.8, -38.2, (20.2, -37.2))
    for x, y, kind in ((17.6, -36.2, life.POINT[1]), (16.8, -37.4, life.CHILDREN[2]), (17.2, -38.3, life.CHILDREN[0]), (18.3, -34.9, life.TALK[1]), (16.0, -36.2, life.ELDER[0])):
        c.one(kind, x, y, (21.5, -39))


# --- Los recintos ------------------------------------------------------------------------------------
def enclosures(c):
    top = 5.6  # por debajo de las vigas de D
    e = "reunion"
    for kind, x, y, look in ((life.ELDER[0], 0.9, 6.3, (3.0, 5.0)), (life.CHILDREN[0], 2.0, 4.9, (1.0, 6.3)), (life.CHILDREN[1], 1.2, 4.4, (1.0, 6.3)), (life.SEAT[1], 2.9, 4.5, (0.9, 6.3)), (life.POINT[0], 7.0, 5.6, (5.4, 9.0)), (life.MOTHER[0], 7.7, 6.4, (5.4, 9.0)), (life.POINT[1], -0.2, 13.0, (-3.4, 14.6)), (life.STAND[0], 0.7, 12.4, (-3.4, 14.6))):
        c.one(kind, x, y, look, e, top=top)
    top = 3.4
    for kind, x, y, look in ((life.POINT[0], 13.6, -4.6, (11.8, -2.9)), (life.CHILDREN[0], 13.0, -5.2, (11.8, -2.9)), (life.STAND[1], 14.0, -5.6, (11.8, -2.9)), (life.TALK[0], 19.6, -5.4, (18.6, -5.2)), (life.TALK[1], 18.4, -5.7, (19.6, -5.4)), (life.ARMS[0], 19.0, -6.4, (19.0, -5.4)), (life.ELDER[0], 17.0, -5.2, (17, -9)), (life.POINT[1], 20.6, -1.6, (18.8, -2.9)), (life.SEAT[4], 15.0, 0.6, (17, -3)), (life.SEAT[5], 18.6, 0.8, (17, -3)), (life.STAND[3], 13.2, -0.4, (15, -3)), (life.BRING[1], 16.4, -7.4, (17, -3))):
        c.one(kind, x, y, look, e, top=top)
    # Las vigas de C: cuatro sostienen la que sube y otros miran o traen más.
    (ax, ay), (bx, by) = works.LIFTED
    d = np.array([bx - ax, by - ay])
    long = np.hypot(*d)
    for k, s in enumerate((0.99, 0.90, 0.81, 0.73)):
        x, y = np.array([ax, ay]) + d * s
        c.one(life.LIFT[k % 2], x + 0.02, y, toward((bx, by), (ax, ay)) + (4 if k % 2 else -4), "techos", near=0.3, top=float(c.relief.height(x, y)) + 1.0, wobble=3)
    c.one(life.TALK[0], bx - 1.7, by + 0.8, (bx, by))
    c.one(life.POINT[0], bx + 1.6, by + 1.2, (ax, ay))
    for x, y in ((10.3, 8.2), (9.4, 9.0)):
        c.one(life.BRING[2], x + 3.2, y - 1.0, (bx, by))
    c.put("ramas", bx + 2.6, by + 0.4, 20, WHO)
    c.put("ramas", bx + 2.9, by + 1.1, 32, WHO)
    assert long > 4


def builders(c):
    """Quien levanta otra vez un trozo de muro de B: uno pisa barro, otros lo llevan y dos asientan piedras."""
    e = "reunion"
    c.put("amasadero", 6.4, -17.4, 25, e)
    c.put("pila", 4.6, -15.0, 40, e)
    c.put("pila", 7.6, -14.6, 110, e, 0.85)
    for kind, x, y, look in ((life.TEND[0], 5.4, -18.2, (6.4, -17.4)), (life.TEND[0], 6.9, -18.5, (6.4, -17.4)), (life.BRING[1], 4.9, -16.4, (2.9, -14.0)), (life.BRING[2], 3.9, -15.3, (2.6, -13.8)),
                             (life.CARVE[0], 1.4, -15.0, (1.9, -13.6)), (life.CARVE[1], 3.4, -14.0, (3.0, -12.9)), (life.POINT[1], 0.2, -16.2, (2.0, -13.8)), (life.STAND[2], -0.6, -16.9, (2.0, -13.8)), (life.CHILDREN[0], 7.9, -17.0, (6.4, -17.4))):
        c.one(kind, x, y, look, e, near=0.3)


def roofs(c):
    """Quien mira la reunión desde una azotea: sentado en el borde, en corro o moliendo."""
    b = np.array(P.B)

    def rim(a, low=4.8):
        """Hasta dónde llega el techo de B por ese lado."""
        d = np.array([cos(radians(a)), sin(radians(a))])
        return max((r for r in np.arange(3.0, 7.0, 0.06) if c.floor(*(b + d * r)) > low), default=3.0)

    for a, kind in ((-128, life.EDGE[0]), (-118, life.EDGE[1]), (-111, life.EDGE[2]), (-84, life.EDGE[3]), (-75, life.EDGE[1]), (-52, life.EDGE[0])):
        x, y = b + (rim(a) - 0.10) * np.array([cos(radians(a)), sin(radians(a))])
        c.one(kind, x, y, a, z=c.floor(x, y) - 0.03, wobble=5)
    hatch = b + [-0.5, -1.9]
    for x, y, kind, look in ((1.9, 0.5, life.TALK[0], hatch), (2.3, -0.5, life.STAND[1], hatch), (-2.6, 1.8, life.SEAT[0], b + [-3.6, 0.6]), (-3.7, 0.7, life.SEAT[3], b + [-2.6, 1.8]), (-3.9, 2.0, life.CHILDREN[1], b + [-3, 1])):
        c.one(kind, *(b + [x, y]), look)
    for n, roof in enumerate(houses.ROOFS):
        if roof["found"]:
            continue
        at, r, z = np.array(roof["at"]), roof["r"], roof["height"]
        south = c.rng.uniform(-125, -55)
        kinds = [life.EDGE[(n + k) % 4] for k in range(2)]
        if n % 2 == 0 and r > 1.9:  # en el borde, con las piernas colgando
            for k, kind in enumerate(kinds):
                a = radians(south + 26 * k / (r / 2.4))
                x, y = at + (roof["far"] + 0.02) * np.array([cos(a), sin(a)])
                c.one(kind, x, y, degrees(a), z=float(z(x, y)) - 0.02, wobble=5)
        if n % 3 == 1:
            x, y = at + r * 0.45 * np.array([cos(radians(south)), sin(radians(south))])
            if roof["hole"] is None or hypot(x - roof["hole"][0], y - roof["hole"][1]) > 0.9:
                c.one(life.POINT + life.STAND, x, y, (9, -33), z=float(z(x, y)) - 0.01)
        if n % 5 == 2 and r > 2.1:
            x, y = at - r * 0.30 * np.array([cos(radians(south)), sin(radians(south))])
            c.one(life.GRIND[0], x, y, south + 90, z=float(z(x, y)) - 0.01)
            c.put("cesto-a", x - 0.9, y + 0.5, None, "aldea", z=float(z(x - 0.9, y + 0.5)) - 0.01)
        if n % 4 == 3:
            x, y = at + r * 0.4 * np.array([cos(radians(south + 170)), sin(radians(south + 170))])
            c.put(["gavillas", "ramas", "cesto-a"][n % 3], x, y, None, "aldea", 0.9, float(z(x, y)) - 0.01)


def yards(c):
    """Lo de cada día entre las casas: fuegos, pieles a secar, gente que charla a la puerta."""
    f = P.DATA["hogueras"]
    for at, kids in ((f[6], 1), (f[7], 2), (f[8], 1), (f[9], 1)):
        c.fire(at, "aldea", 0.85, 5.5, 0.8)
        c.round(at, 1.9, 4, life.SEAT, jitter=0.12, gap=(200, 290))
        c.one(life.TEND, at[0] + 0.3, at[1] - 1.45, at)
        c.one(life.CHILDREN, at[0] + 2.7, at[1] + 0.8, at, wobble=50)
        if kids > 1:
            c.one(life.CHILDREN, at[0] - 2.5, at[1] + 1.4, at, wobble=50)
        c.put("cocina", at[0] - 2.4, at[1] - 1.0, 80, "aldea")
    for x, y, turn in ((-17.8, 4.0, 60), (30.2, 8.2, 10), (13.2, 25.6, 95), (-24.2, 29.6, 40), (8.8, 40.6, 0), (36.2, -6.2, 80), (-9.2, 13.8, 20)):
        c.put("bastidor", x, y, turn, "aldea")
        a = radians(turn)
        c.one(life.STAND + life.BRING, x + 0.75 * cos(a), y + 0.75 * sin(a), (x, y))
    for n, roof in enumerate(houses.ROOFS):
        if roof["found"]:
            continue
        a = radians(roof["door"])
        way = np.array([sin(a), cos(a)])
        x, y = np.array(roof["at"]) + way * (roof["far"] + 1.1)
        if n % 3 == 0:
            c.chat((x + 0.6 * way[0], y + 0.6 * way[1]), 2, kids=n % 2)
        elif n % 3 == 1:
            c.one(life.STAND + life.MOTHER + life.ELDER, x, y, 90 - roof["door"], wobble=25)
            c.put("cesto-a", x + 0.8 * way[1], y - 0.8 * way[0], None, "aldea")
        else:
            c.put(["losa", "cesto-a", "ramas"][n % 3], x + 0.5 * way[1], y - 0.5 * way[0], None, "aldea")
    c.put("craneos", *P.SITES["craneos"], -80, "craneos")


def northwest(c):
    """La zona de las casas halladas y el recinto H."""
    f = P.DATA["hogueras"]
    c.fire(f[10], "casas", 0.8, 6.0, 0.8)
    c.fire(f[11], "casas", 0.8, 6.0, 0.8)
    c.round(f[11], 1.9, 5, life.SEAT, gap=(200, 280), jitter=0.12)
    c.one(life.TEND, f[11][0] + 0.2, f[11][1] - 1.4, f[11])
    c.round((-146.2, 57.2), 1.5, 2, life.GRIND, "molienda", jitter=0.05, start=-60, wobble=4)
    c.one(life.CHILDREN, -140.6, 53.0, (-138, 58), wobble=40)
    c.chat((-136.4, 54.6), 3)
    c.one(life.ELDER, -139.4, 77.0, (-137.6, 78.4), top=4.2)
    c.one(life.STAND, -138.2, 76.4, (-139.4, 77.6), top=4.2)
    c.one(life.MOTHER, -142.0, 80.2, (-138.5, 78), top=4.2)
    c.put("bastidor", -150.6, 55.8, 30, WHO)
    c.put("cocina", -140.4, 65.6, 200, WHO)
    p = np.array(P.PIT)
    c.one(life.BRING[0], *(p + [5.4, -2.0]), p, wobble=5)
    c.one(life.TALK, *(p + [6.4, -1.4]), p + [5.4, -2.0])


def quarry(c):
    """Los canteros: cuatro sobre el pilar a medio sacar, otros con palancas y quien recoge las lascas."""
    q, w = works.quarry_place, "cantera"
    for x, y, look in ((-2.0, 3.45, (-1.5, 4.4)), (-1.0, 5.30, (-1.2, 4.3)), (1.85, 3.6, (0.4, 4.3)), (-3.75, 4.6, (-2.0, 4.4)), (-6.6, -4.9, (-7.2, -4.2)), (7.0, -5.5, (7.6, -4.9))):
        c.one(life.CARVE[0 if x < 0 else 1], *q((x, y)), tuple(q(look)), w)
    for x, y, look in ((-4.3, -2.1, (-3.0, -1.4)), (3.2, -2.2, (4.4, -1.6))):
        c.one(life.PUSH[0], *q((x, y)), tuple(q(look)), w)
    c.one(life.BRING, *q((1.2, -7.2)), tuple(q((6, -11))))
    c.one(life.TALK, *q((-0.9, 2.2)), tuple(q((-1, 4.3))))
    c.one(life.ELDER, *q((-2.4, 2.3)), tuple(q((-1, 4.3))))
    c.one(life.POINT, *q((-9.4, 3.4)), tuple(q((-2, 4))))
    at = P.DATA["hogueras"][12]
    c.fire(at, w, 0.8, 6.0, 0.8)
    c.round(at, 1.8, 3, life.SEAT, gap=(150, 260), jitter=0.12)


def haulers(c):
    """El trineo: dos cuerdas con once personas cada una, dos con palancas, quien coloca rodillos y quien manda."""
    at, w = np.array(P.SITES["arrastre"], float), "arrastre"
    for k, y in enumerate(works.ROPES):
        for i in range(11):
            x = 4.0 + 1.05 * i + 0.5 * k
            c.one(life.PULL[(2 * i + k) % 3], at[0] + x, at[1] + y + 0.27, 0, w, near=0.3, wobble=2.5, tint=c.rng.uniform(0.88, 1.08))
    for s in (-1, 1):
        c.one(life.PUSH[0], at[0] - 4.0, at[1] + s * 0.42, 0, w, wobble=3)
    c.one(life.TEND[0], at[0] + 3.0, at[1] - 1.9, at + [3.6, 0], w)
    c.one(life.BRING[2], at[0] - 2.2, at[1] + 2.0, at + [3, 0.4], wobble=4)
    c.one(life.TALK[2], at[0] + 11.4, at[1] + 2.9, at + [6, 0])
    c.one(life.POINT[0], at[0] + 17.6, at[1] + 1.4, at)


# --- Caminos y aves -------------------------------------------------------------------------------------
def travellers(c):
    for name, points in P.DATA["caminos"].items():
        c.path(name, points, 3.0)
    c.walkers(6, "oeste", life.WALK, WHO, 1.0, (0.3, 1.0))
    c.walkers(4, "norte", life.WALK, WHO, 1.0, (0.3, 0.9))
    c.walkers(5, "sur", life.WALK, WHO, 1.0, (0.3, 1.0))
    c.walkers(5, "este", life.WALK, WHO, 1.0, (0.3, 1.0))
    c.walkers(3, "terraza", life.WALK[:-1], WHO, 0.9, (0.2, 0.7))
    c.walkers(5, "subida", life.WALK, WHO, 0.9, (0.2, 0.9))
    c.walkers(3, "puerta", life.WALK, WHO, 0.9, (0.2, 0.8))
    long = scatter.path_length(c.paths["sur"])
    for k, (kind, start) in enumerate(((life.PAIR[0], 8), (life.SHOULDER[0], 15), (life.PAIR[0], 40), (life.WALK[-1], 21), (life.WALK[-1], 47))):
        c.move(kind, "sur", start % long, -0.2 + 0.25 * (k % 2), 0.92, "caza", 0.9 * k)
    c.move("man-viga", "terraza", 4, 0.1, 0.72, "techos", 0.4)


def birds(c):
    a = np.linspace(0, 2 * pi, 49)
    x, y, z = P.DATA.get("buitres", (-25, 45, 36))
    c.air("buitres", np.c_[x + 27 * np.cos(a), y + 21 * np.sin(a), z + 4.5 * np.sin(2 * a + 1)], 4.0)
    for k in range(6):
        c.move("vulture", "buitres", 26 * k + 9 * (k % 2), 3.5 * (k % 3) - 3, 6.4, "aves", 1.1 * k, 0.9 + 0.05 * k)
    c.air("grullas", [(118, 96, 54), (70, 60, 57), (20, 12, 60), (-30, -44, 58), (-78, -112, 54)], 8.0)
    for k in range(14):  # en cuña
        arm, side = (k + 1) // 2, 1 if k % 2 else -1
        c.move("crane-bird", "grullas", 60 - 2.3 * arm, side * 1.75 * arm, 9.5, "aves", 0.7 * k, 1.0)


# --- Plantas y piedras ------------------------------------------------------------------------------------
def plants(c):
    loma, seen = P.DATA["loma_supuesta"], scatter.mask("hierba-evidencia")
    owner = lambda x, y: "loma" if inside(loma, x, y) else "paisaje"  # noqa: E731
    lines = [np.array(q, float) for q in P.DATA["caminos"].values()]

    def lane(x, y):
        """Metros hasta el camino más cercano."""
        best = 99.0
        for q in lines:
            a, d = q[:-1], np.diff(q, axis=0)
            t = np.clip(((np.array([x, y]) - a) * d).sum(1) / (d**2).sum(1), 0, 1)
            best = min(best, np.hypot(*(a + d * t[:, None] - [x, y]).T).min())
        return best

    crowd = np.array([q[:2] for q in c.people])
    free = lambda x, y, r: np.hypot(*(crowd - [x, y]).T).min() > r  # noqa: E731

    def grow(count, kinds, ok, gap, scale, sink, **more):
        """Como `Crowd.grow`, pero cada planta es de la pieza del suelo que pisa."""
        start = len(c.items)
        c.grow(count, kinds, "paisaje", ok, gap, scale=scale, sink=sink, **more)
        for item in c.items[start:]:
            item["piece"] = owner(*item["at"][:2])
            if item["piece"] == "loma":  # allí hay menos: con pocos modelos distintos basta
                name, _, which = str(item["kind"]).rpartition("-")
                item["kind"] = f"{name}-{'ab'[which in 'bd'] if name in ('grass-seca', 'piedra') else 'a'}"

    def trees(x, y):
        z = float(c.relief.height(x, y))
        if lane(x, y) < 4 or not free(x, y, 5) or hypot(x - 8, y + 4) < 46 or hypot(x + 142, y - 66) < 24 or hypot(x + 160, y + 74) < 22:
            return 0
        return 0.06 if z > 4 else 0.35 if z > 0 else 1.0  # casi ninguno en lo alto

    grow(46, [f"tree-pistacho-{k}" for k in "ab"], trees, 11, (0.85, 1.2), 0.25, cluster=0.35, reach=22)
    grow(38, [f"tree-almendro-{k}" for k in "ac"], trees, 6, (0.8, 1.2), 0.12, cluster=0.55, reach=14)
    for x, y, kind, size in ((54, 4, "tree-pistacho-a", 1.05), (-38, -46, "tree-pistacho-b", 1.0), (-34, 6, "tree-almendro-a", 1.1), (47, 21, "tree-almendro-c", 1.1), (-6, 55, "tree-pistacho-a", 0.9)):
        c.put(kind, x, y, None, owner(x, y), size, float(c.relief.height(x, y)) - 0.2)
    dry = lambda x, y: float(seen(x, y)) * (0.15 if lane(x, y) < 1.4 else 1.0) * (free(x, y, 0.9))  # noqa: E731
    grow(2450, [f"grass-seca-{k}" for k in "abc"], dry, 0.55, (0.75, 1.35), 0.03, cluster=0.72, reach=3.2)
    grow(430, ["shrub-mata-a", "shrub-mata-b"], lambda x, y: (0.2 + 0.8 * float(seen(x, y))) * (lane(x, y) > 1.6) * free(x, y, 1.2), 2.2, (0.7, 1.5), 0.05, cluster=0.5, reach=9)
    grow(300, [f"piedra-{k}" for k in "abc"], lambda x, y: (1.0 - 0.6 * float(seen(x, y))) * (lane(x, y) > 1.8) * free(x, y, 1.4) * (float(c.relief.sample(c.relief.out, x, y)) > 1.6), 1.6, (0.3, 1.2), 0.08, cluster=0.6, reach=5)


def populate(relief):
    c = Gathering(relief)
    for q in copies.LIST:  # lo que las obras dejaron apuntado: cantos, vigas, escaleras y sombrajos
        x, y, z = q["at"]
        c.put(q["kind"], x, y, q["turn"], q["piece"], q["scale"], z, q["tint"], lift=q["lift"], probe=q["probe"])
    plaza(c)
    hunters(c)
    enclosures(c)
    builders(c)
    roofs(c)
    yards(c)
    northwest(c)
    quarry(c)
    haulers(c)
    travellers(c)
    birds(c)
    counted = len(c.people) + len([m for m in c.movers if m["kind"].startswith(("man", "woman"))])
    plants(c)
    print("GENTE", counted)
    return c
