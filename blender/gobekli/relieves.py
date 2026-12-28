"""Los relieves de los pilares: dibujos propios, simplificados, convertidos en piedra con volumen.

    .venv/bin/python -I blender/gobekli/relieves.py [--hoja]

Cada cara tallada es un lienzo en metros. Los animales se dibujan con curvas nuestras, mirando fotos
publicadas pero sin calcarlas; su sitio y su tamaño salen de `medidas.json`. Aquí se da a cada silueta
el bulto de un bajorrelieve, se pasa a triángulos y se pinta una sola imagen para todas las caras.

Deja `relieves.npz` (mallas) y `relieves.png` (color) en la carpeta de datos. `--hoja` guarda además una
foto de prueba de cada cara, alumbrada como en la maqueta.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from pydelatin import Delatin
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(next(p for p in HERE.parents if (p / "comun").is_dir()))]
import plan as P  # noqa: E402
import slabs  # noqa: E402
from comun import place  # noqa: E402
from comun.fields import smoothstep  # noqa: E402

RES = 0.0025  # metros por punto del lienzo
ATLAS = 2048


def curve(points, closed=True, n=7):
    """Curva suave que pasa por los puntos (Catmull-Rom)."""
    p = np.asarray(points, float)
    if closed:
        q = np.vstack([p[-1:], p, p[:2]])
    else:
        q = np.vstack([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    out = [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (-a + 3 * b - 3 * c + d) * t**3)
           for a, b, c, d in zip(q, q[1:], q[2:], q[3:])]
    return np.vstack(out + ([] if closed else [p[-1:]]))


class Face:
    """Lienzo de una cara de piedra. `x` crece a la derecha de quien la mira e `y` hacia arriba, en metros."""

    def __init__(self, wide, high, seed=1):
        self.wide, self.high = wide, high
        self.n, self.m = int(round(wide / RES)) + 1, int(round(high / RES)) + 1
        self.h = np.zeros((self.m, self.n), np.float32)
        self.x, self.y = np.meshgrid(np.arange(self.n) * RES, high - np.arange(self.m) * RES)
        self.rng = np.random.default_rng(seed)
        self.move = lambda p: p
        self.size = 1.0

    # --- Dónde y a qué tamaño se dibuja -------------------------------------------------------
    def at(self, x, y, size=1.0, turn=0.0, flip=False):
        """Coloca el dibujo siguiente: su punto (0, 0) cae en (x, y). Los dibujos van en centímetros y miran a la derecha."""
        c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))

        def move(p):
            p = np.asarray(p, float) * 0.01 * size
            u = -p[:, 0] if flip else p[:, 0]
            return np.c_[x + u * c - p[:, 1] * s, y + u * s + p[:, 1] * c]

        self.move, self.size = move, 0.01 * size
        return self

    # --- Formas -------------------------------------------------------------------------------
    def mask(self, shapes):
        """Mancha de varias formas juntas, y los metros que hay de cada punto a su borde."""
        k = 3
        im = Image.new("L", (self.n * k, self.m * k))
        d = ImageDraw.Draw(im)
        px = lambda p: [((a / RES + 0.5) * k, ((self.high - b) / RES + 0.5) * k) for a, b in p]  # noqa: E731
        for kind, p, width in shapes:
            if kind == "poly":
                d.polygon(px(p), fill=255)
                continue
            w = np.broadcast_to(np.asarray(width, float), len(p)) / 2
            for (a, b), (r, q) in zip(zip(p, p[1:]), zip(w, w[1:])):
                t = b - a
                t = t / (np.linalg.norm(t) or 1)
                side = np.array([-t[1], t[0]])
                d.polygon(px([a + side * r, b + side * q, b - side * q, a - side * r]), fill=255)
            for c, r in zip(p, w):
                (x, y), s = px([c])[0], r / RES * k
                d.ellipse([x - s, y - s, x + s, y + s], fill=255)
        a = np.asarray(im.resize((self.n, self.m), Image.BOX), np.float32) / 255
        d = (ndi.distance_transform_edt(a > 0.5) - np.clip(0.5 - a, 0, 0.5)) * RES
        return a, d

    def poly(self, points, smooth=True):
        p = self.move(points)
        return ("poly", curve(p) if smooth else p, 0)

    def line(self, points, width, smooth=True):
        """Trazo grueso. `width` va en centímetros y puede cambiar en cada punto."""
        p = self.move(points)
        w = np.broadcast_to(np.asarray(width, float), len(p)) * self.size
        if smooth and len(p) > 2:
            q = curve(p, False)
            w = np.interp(np.linspace(0, len(p) - 1, len(q)), np.arange(len(p)), w)
            p = q
        return ("line", p, w)

    def dot(self, at, r):
        t = np.linspace(0, 2 * np.pi, 20, endpoint=False)
        return ("poly", self.move(np.c_[at[0] + r * np.cos(t), at[1] + r * np.sin(t)]), 0)

    # --- Talla --------------------------------------------------------------------------------
    def raise_(self, shapes, tall, soft=0.012, swell=0.0, fade=None):
        """Levanta una silueta: canto redondeado de `soft` metros, cara casi plana y, si se quiere, algo de panza.

        `fade` son dos alturas del lienzo, en metros: entre las dos la talla se funde con la piedra.
        """
        _, d = self.mask(shapes)
        if fade:
            tall = tall * smoothstep(fade[1], fade[0], self.y)
        edge = np.sqrt(np.clip(1 - (1 - np.clip(d / soft, 0, 1)) ** 2, 0, 1))
        most = max(float(d.max()), 1e-6)
        up = (edge * (tall + swell * np.sin(np.pi / 2 * np.clip(d / most, 0, 1)))).astype(np.float32)
        self.h = np.where(d > 0, np.maximum(self.h, up), self.h)  # fuera de la silueta quedan las rayas que ya hubiera
        return self

    def add(self, shapes, tall, soft=0.008):
        """Como `raise_`, pero encima de lo que ya haya: ojos, plumas, manchas."""
        _, d = self.mask(shapes)
        self.h += (tall * np.sqrt(np.clip(1 - (1 - np.clip(d / soft, 0, 1)) ** 2, 0, 1))).astype(np.float32)
        return self

    def cut(self, lines, deep=0.006, wide=0.007):
        """Rayas incisas. `lines` son listas de puntos en centímetros del dibujo."""
        shapes = [self.line(p, max(0.2, 0.45 * RES / self.size)) for p in lines]
        a, _ = self.mask(shapes)
        far = ndi.distance_transform_edt(a < 0.25) * RES
        self.h -= (deep * np.exp(-((far / wide) ** 2))).astype(np.float32)
        return self

    def pit(self, shapes, deep, soft=0.01):
        _, d = self.mask(shapes)
        self.h -= (deep * smoothstep(0, soft, d)).astype(np.float32)
        return self

    # --- Acabado ------------------------------------------------------------------------------
    def finish(self, wear=0.006):
        """Piedra gastada: el canto de la talla se suaviza, la cara ondula un poco y tiene desconchones."""
        def noise(size, slope=2.0):
            f = np.hypot(*np.meshgrid(np.fft.fftfreq(self.n, RES), np.fft.fftfreq(self.m, RES)))
            p = 1 / np.maximum(f, 1 / size) ** slope
            p[0, 0] = 0
            a = np.fft.ifft2(np.fft.fft2(self.rng.standard_normal(self.h.shape)) * p).real
            return a / a.std()

        # Mano de cantero: ninguna línea sale recta ni con el mismo grueso.
        dx, dy = (0.0019 * noise(0.07, 2.4) + 0.0050 * noise(0.45, 2.6) for _ in "xy")
        rows, cols = np.mgrid[:self.m, :self.n].astype(np.float32)
        h = ndi.map_coordinates(self.h, [rows + dy / RES, cols + dx / RES], order=1, mode="nearest")
        # La talla va en triángulos; el grano y los desconchones menudos, solo en el color.
        self.h = (ndi.gaussian_filter(h, 0.0028 / RES) + wear * 0.35 * noise(0.6, 2.6)).astype(np.float32)
        self.fine = (0.00035 * noise(0.03, 1.5) - 0.0045 * smoothstep(2.3, 2.9, noise(0.08, 1.8))).astype(np.float32)
        return self

    def close(self, left, right, margin=0.026):
        """Los bordes que no siguen en otra cara tallada quedan a ras del pilar."""
        margin = min(margin, 0.09 * self.wide)
        edge = np.minimum(self.y, self.high - self.y)
        for free, d in ((not left, self.x), (not right, self.wide - self.x)):
            if free:
                edge = np.minimum(edge, d)
        self.h = (self.h * smoothstep(0, margin, edge)).astype(np.float32)
        return self


def weld(a, b, reach=0.05):
    """Une dos caras vecinas por su arista: el brazo y el cinturón dan la vuelta a la esquina sin escalón."""
    ra, lb = a.h[:, -1].copy(), b.h[:, 0].copy()
    both = (ra + lb) / 2
    a.h += (both - ra)[:, None] * (1 - smoothstep(0, reach, a.wide - a.x))
    b.h += (both - lb)[:, None] * (1 - smoothstep(0, reach, b.x))


# --- Los animales -----------------------------------------------------------------------------
# Cada uno en centímetros, mirando a la derecha. Devuelven sus formas; quien los llama los levanta.
def fox(c, tall=0.02, teeth=True):
    """Zorro que salta: morro abierto, orejas de punta, patas dobladas y cola gruesa que cuelga. Mide unos 98 × 92."""
    body = c.poly([(100, 45), (97, 48.6), (90, 51), (85.5, 54), (81.5, 57.6), (76, 57), (69, 52.6), (60, 50.6), (48, 48), (36, 43), (26, 36), (19, 28), (17, 21), (22, 15), (30, 15), (36, 20), (44, 25.4), (54, 26.4), (63, 24), (71, 26), (76, 32), (80, 38), (85, 41), (90, 43.4), (95, 43.4)])
    ears = [c.poly([(75.5, 55), (72.6, 70), (82, 57)], False), c.poly([(81, 56), (82.4, 70), (87.4, 53)], False)]
    jaw = c.line([(81, 38.5), (88.5, 36.6), (95, 34.6)], [7, 4.6, 2.4])
    tail = c.line([(21, 26), (10, 19), (4, 6), (5, -10), (10.5, -24)], [8, 10, 13.5, 12, 2.6])
    far = [c.line([(69, 30), (80, 20), (72, 9.5), (84, 3.5)], [10, 6.6, 5.2, 4.6], False), c.line([(33, 23), (46, 10), (36.5, -3), (50, -8)], [14, 8.4, 5.6, 4.6], False)]
    near = [c.line([(60, 29), (69.5, 17), (61, 6), (73, 0)], [10, 6.6, 5.2, 4.6], False), c.line([(23, 21), (33.5, 6), (24, -7), (37, -12)], [13, 8.0, 5.4, 4.6], False)]
    c.raise_(far, tall * 0.72, 0.010)
    c.raise_([body, *ears, jaw, tail, *near], tall, 0.012, tall * 0.35)
    c.pit([c.dot((84, 51.6), 1.7)], 0.006, 0.006)
    if teeth:
        c.cut([[(90.5, 43), (89.4, 40)], [(93.8, 43), (92.6, 40.2)], [(79, 60), (77, 66)], [(84, 58), (83, 65)]], 0.005, 0.0045)
        c.cut([[(-1.5, -8), (4, -11), (11, -9)], [(-3, 3), (1, -2)], [(2, 6), (5, 0)], [(8, 5), (10, -1)]], 0.0035, 0.005)


def snake(c, points, width=5.0, tall=0.018, head=1.7):
    """Serpiente por una línea, con la cabeza triangular en el último punto."""
    p = np.asarray(points, float)
    q = curve(p, False)
    c.raise_([c.line(p, [width * 0.55] + [width] * (len(p) - 1))], tall, width * 0.004)
    d = q[-1] - q[-4]
    d = d / np.linalg.norm(d)
    s = np.array([-d[1], d[0]])
    tip, w = q[-1], width * head / 2
    c.raise_([c.poly([tip - d * w * 0.6 + s * w * 0.55, tip + d * w * 0.5 + s * w, tip + d * w * 2.2 + s * w * 0.35, tip + d * w * 2.2 - s * w * 0.35, tip + d * w * 0.5 - s * w, tip - d * w * 0.6 - s * w * 0.55])],
             tall * 1.15, width * 0.005)


def crane(c, tall=0.018):
    """Grulla de cuello largo; las rodillas, dobladas como las de una persona. Mide unos 50 × 88."""
    body = c.poly([(0, 34), (8, 41), (20, 48), (32, 54), (40, 60), (45, 60), (46, 54), (42, 48), (32, 41), (20, 35), (9, 32)])
    neck = c.line([(41, 57), (46, 64), (47.5, 74), (47, 84)], [8, 5.4, 4.6, 4.8])
    beak = c.line([(47, 85.5), (55, 82), (62, 77)], [5.4, 3.0, 1.2])
    legs = [c.line([(17, 35), (24, 25), (17, 12), (15, 1)], [5, 3.6, 3.2, 3.2], False), c.line([(25, 38), (32, 27), (26, 13), (25, 1)], [5, 3.6, 3.2, 3.2], False),
            c.line([(15, 1.5), (22, 0.5)], 2.6), c.line([(25, 1.5), (32, 0.5)], 2.6)]
    c.raise_(legs, tall * 0.85, 0.008)
    c.raise_([body, neck, beak], tall, 0.012, tall * 0.4)
    c.cut([[(3, 35.5), (12, 39)], [(5, 33), (18, 39)], [(16, 37), (30, 46)]], 0.003, 0.005)
    c.pit([c.dot((48, 85.5), 0.9)], 0.004, 0.004)


def duck(c, tall=0.018, legs=True):
    """Pato de pie, con el pico a la derecha. Mide unos 40 × 42."""
    body = c.poly([(-3, 21), (4, 22.5), (12, 23.5), (18, 23.5), (21, 28.5), (19.6, 35), (21.6, 40), (26, 42), (30.6, 39.8), (37.6, 37.2), (37, 34.8), (30.6, 34.6), (28.2, 31), (29.6, 24), (28.4, 16), (22.4, 10.6), (14, 9), (6, 11.6), (1, 16)])
    if legs:
        c.raise_([c.line([(13, 11), (18, 4), (15, 1), (22, 0)], [3.6, 3.0, 2.6, 2.4], False), c.line([(20, 12), (25, 5), (22, 1.5), (29, 0.5)], [3.6, 3.0, 2.6, 2.4], False)], tall * 0.8, 0.007)
    c.raise_([body], tall, 0.012, tall * 0.4)
    c.cut([[(3, 19), (12, 17.5), (21, 19)]], 0.0035, 0.0045)
    c.pit([c.dot((25.5, 38.5), 1.0)], 0.004, 0.004)


def boar(c, tall=0.024):
    """Jabalí de cabeza maciza, crin en el lomo, boca abierta y colmillo fuera. Mide unos 95 × 66."""
    legs = [c.line([(12, 23), (9, 11), (17, 1)], [10, 6.4, 4.6], False), c.line([(22, 21), (19.5, 9), (28, 0)], [10, 6.4, 4.6], False),
            c.line([(48, 21), (50, 10), (58, 1)], [9, 6.2, 4.6], False), c.line([(57, 22), (60, 11), (68, 2)], [9, 6.2, 4.6], False)]
    c.raise_(legs, tall * 0.78, 0.011)
    c.raise_([c.poly([(3, 30), (5, 40), (13, 48), (24, 53), (36, 57), (48, 59.5), (56, 58), (62, 54), (69, 49), (76, 42), (83, 35.5), (89, 32), (92.6, 31), (93.4, 25), (89.6, 24.4), (83, 26.2), (76, 27.6), (70, 27), (64, 20), (54, 17.6), (40, 16.6), (26, 17), (12, 20), (5, 24)]),
              c.poly([(66, 27), (76, 22.8), (83, 20.4), (87.6, 20.8), (88.4, 17.6), (82, 15.4), (74, 15.8), (66, 18), (60, 22)]), c.poly([(59, 54), (60, 67), (68, 50)], False), c.line([(4, 34), (-1, 28), (-2, 20)], [3, 2.6, 1.8])], tall, 0.014, tall * 0.45)
    c.raise_([c.line([(80.5, 18.6), (84.4, 25), (82.4, 32)], [3.8, 3.2, 1.0])], tall * 1.35, 0.007)
    c.cut([[(12 + 5.4 * k, 45.6 + 1.35 * k - 0.055 * k * k), (10 + 5.4 * k, 38.5 + 1.35 * k - 0.055 * k * k)] for k in range(9)], 0.004, 0.0045)
    c.pit([c.dot((71.5, 41), 1.7)], 0.007, 0.006)


def skull(c, tall=0.022):
    """Cráneo de toro visto de frente: los cuernos caen a los lados de una cara estrecha. Mide unos 24 × 26."""
    c.raise_([c.poly([(8.5, 21), (12, 23), (15.5, 21), (15.8, 15), (14.3, 8), (14.6, 3), (12, 1), (9.4, 3), (9.7, 8), (8.2, 15)])], tall, 0.012, tall * 0.4)
    for flip in (1, -1):
        c.raise_([c.line([(12 + 3 * flip, 20), (12 + 8 * flip, 22.5), (12 + 12 * flip, 17), (12 + 11 * flip, 9)], [4.6, 4.2, 3.4, 1.6])], tall * 0.95, 0.010)


def scorpion(c, tall=0.03):
    """Escorpión cabeza arriba: pinzas, ocho patas curvas y cola de cuentas. Mide unos 54 × 70."""
    legs = [[(5, 47), (13, 51), (20, 47), (24, 38)], [(6, 42), (14, 45), (22, 39), (26, 29)], [(6, 37), (14, 38), (21, 31), (24, 20)], [(5, 31), (12, 31), (17, 23), (18, 11)]]
    c.raise_([c.line([(28 + f * x, y) for x, y in leg], [3.6, 3.2, 2.6, 1.4]) for leg in legs for f in (1, -1)], tall * 0.78, 0.008)
    for f in (1, -1):
        c.raise_([c.line([(28 + 5 * f, 50), (28 + 13 * f, 53), (28 + 13 * f, 60)], [4.4, 3.8, 5.0]), c.line([(28 + 13 * f, 59), (28 + 18 * f, 63.5), (28 + 16.5 * f, 70)], [4.6, 3.6, 1.4]),
                  c.line([(28 + 13 * f, 59), (28 + 9 * f, 63.5), (28 + 11 * f, 69)], [4.2, 3.0, 1.2])], tall * 0.92, 0.009)
    c.raise_([c.poly([(22, 53), (28, 55.5), (34, 53), (36, 45), (35, 34), (32, 26), (28, 22.6), (24, 26), (21, 34), (20, 45)])], tall, 0.013, tall * 0.35)
    beads = [(28.4, 21), (29.8, 16.4), (31, 11.8), (31.2, 7.3), (30, 3.2)]
    c.raise_([c.dot(p, 2.9 - 0.22 * i) for i, p in enumerate(beads)] + [c.line([(30, 3), (26.5, -0.5), (23, 0.8)], [3.2, 2.4, 0.9])], tall * 0.95, 0.010)
    c.cut([[(21.5, 45), (28, 44), (34.5, 45)], [(21.8, 40), (28, 39), (34.4, 40)], [(22.3, 35), (28, 34), (33.8, 35)], [(23.2, 30), (28, 29), (32.8, 30)]], 0.004, 0.005)


def vulture(c, tall=0.034):
    """Buitre que mira a la derecha, con un ala abierta. Su círculo va aparte. Mide unos 62 × 58."""
    wing = c.poly([(14, 22), (22, 17), (34, 17), (48, 21), (62, 27), (61, 31), (48, 29), (36, 27), (26, 30), (17, 33)])
    body = c.poly([(7, 36), (6, 28), (8, 20), (12, 12), (18, 3), (22, 4), (20, 12), (19, 20), (20, 28), (18, 36)])
    neck = c.line([(13, 34), (12, 41), (15, 48)], [13, 12, 13])
    head = c.poly([(7, 52), (9, 59), (16, 63), (24, 61), (29, 56), (35, 51), (39, 45), (38, 41), (35, 44), (29, 46), (24, 45), (18, 43), (10, 45)])
    c.raise_([wing], tall * 0.85, 0.012)
    c.raise_([body, neck, head], tall, 0.015, tall * 0.35)
    c.raise_([c.line([(14, 12), (8, 5), (12, 1)], [3.4, 2.8, 2.4], False)], tall * 0.7, 0.008)
    c.cut([[(20 + 5.2 * k, 17.5 + 0.8 * k), (25 + 5.2 * k, 27 + 0.6 * k)] for k in range(7)], 0.007, 0.0045)
    c.cut([[(6, 43), (18, 41)], [(5.8, 39), (18.5, 37)], [(29, 46.5), (36, 45.5)]], 0.006, 0.005)
    c.pit([c.dot((21, 54.5), 1.7)], 0.008, 0.006)


def bird(c, tall=0.03):
    """Pollo de cuello largo. Mide unos 40 × 40."""
    c.raise_([c.poly([(0, 5), (3, 10), (10, 13), (15, 16), (15, 23), (12, 29), (11, 35), (15, 40), (21, 40), (25, 37), (32, 36), (33, 33.5), (26, 32.5), (21, 32), (20, 27), (23, 20), (30, 17), (31, 11), (24, 5), (12, 2), (4, 2)])],
             tall, 0.013, tall * 0.35)
    c.raise_([c.line([(27, 14), (35, 15), (38, 6), (42, 4)], [4, 3.4, 3, 2.4], False)], tall * 0.8, 0.008)
    c.pit([c.dot((18.5, 36.5), 1.3)], 0.006, 0.005)


def aurochs(c, tall=0.02):
    """Uro con las patas dobladas y la cabeza vista desde arriba, entre dos cuernos enormes. Mide unos 27 × 50."""
    c.raise_([c.line([(14, 6), (23, 8), (17, 12.5), (25, 14)], [6, 3.8, 3.2, 2.6], False), c.line([(15.5, 24), (24, 25), (18.5, 19.5), (25.5, 18)], [6, 3.8, 3.2, 2.6], False)], tall * 0.8, 0.008)
    c.raise_([c.poly([(8.6, 31), (3.6, 27), (1, 20), (1, 11), (4, 4), (9, 1), (16, 1.4), (19, 5), (16.8, 9), (15.8, 14), (17.6, 19), (18.4, 25), (15.8, 31)])], tall, 0.013, tall * 0.4)
    c.raise_([c.line([(9, 34.5), (3, 33.6), (-1, 38), (0, 45), (4.6, 49.6)], [4.6, 4.4, 3.8, 2.8, 1.0]), c.line([(15.6, 34.5), (21.6, 33.6), (25.6, 38), (24.6, 45), (20, 49.6)], [4.6, 4.4, 3.8, 2.8, 1.0])], tall * 1.05, 0.009)
    c.raise_([c.poly([(9.2, 29), (8.4, 33), (9, 38), (10, 43), (11.2, 46.6), (13.4, 46.6), (14.6, 43), (15.6, 38), (16.2, 33), (15.4, 29)])], tall * 1.15, 0.012, tall * 0.3)
    c.pit([c.dot((10.4, 38), 0.8), c.dot((14.2, 38), 0.8)], 0.004, 0.003)


def hoofed(c, horns, tall=0.02):
    """Gacela, con cuernos largos, o asno, con orejas. Mide unos 46 × 40."""
    c.raise_([c.poly([(2, 24), (5, 30), (14, 32), (25, 31), (32, 34), (37, 40), (41, 39), (47, 34), (46, 31), (40, 31), (37, 26), (35, 20), (28, 17), (16, 17), (6, 18)])], tall, 0.012, tall * 0.4)
    c.raise_([c.line([(8, 21), (6, 12), (11, 6), (8, 0)], [6, 4, 3, 2.6], False), c.line([(14, 19), (13, 11), (18, 5), (15, 0)], [6, 4, 3, 2.6], False),
              c.line([(28, 20), (33, 12), (28, 5), (34, 1)], [6, 4, 3, 2.6], False), c.line([(33, 22), (39, 14), (35, 7), (41, 3)], [6, 4, 3, 2.6], False)], tall * 0.8, 0.008)
    if horns:
        c.raise_([c.line([(38, 39), (36, 48), (39, 57)], [3, 2.6, 1.2]), c.line([(41, 39), (41, 48), (45, 55)], [3, 2.6, 1.2])], tall * 0.9, 0.007)
    else:
        c.raise_([c.poly([(36, 38), (33, 47), (36, 49), (40, 40)]), c.poly([(39, 39), (39, 48), (42, 49), (43, 39)])], tall * 0.9, 0.008)
    c.raise_([c.line([(3, 27), (-1, 20), (0, 13)], [3, 2.6, 2])], tall * 0.7, 0.007)


def sign_h(c, w, h, bar=0.26, tall=0.015):
    """Signo en forma de H, de `w` × `h` centímetros, centrado."""
    t = w * bar
    c.raise_([c.poly([(-w / 2, -h / 2), (-w / 2 + t, -h / 2), (-w / 2 + t, -t / 2), (w / 2 - t, -t / 2), (w / 2 - t, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (w / 2 - t, h / 2), (w / 2 - t, t / 2), (-w / 2 + t, t / 2), (-w / 2 + t, h / 2), (-w / 2, h / 2)], False)], tall, 0.007)


def hand(c, tall=0.02):
    """Mano con cinco dedos largos, abiertos hacia la derecha. Mide unos 18 × 24."""
    c.raise_([c.poly([(-4, 3), (-4, 21), (2, 23), (7, 21), (7, 3), (2, 1)])], tall, 0.010)
    for k in range(5):
        y = 3.4 + 4.3 * k
        c.raise_([c.line([(4, y), (17 - abs(k - 2.2) * 1.2, y - 0.8)], [3.7, 2.7])], tall, 0.009)


def tufts(c, x0, x1, y, high, count, up=True, lines=4, tall=0.016):
    """Fila de manojos de rayas, como hierba, en centímetros."""
    wide = (x1 - x0) / count
    s = 1 if up else -1
    for k in range(count):
        m = x0 + (k + 0.5) * wide
        for j in range(lines):
            a = (j / (lines - 1) - 0.5) * wide * 0.92
            c.raise_([c.line([(m + a * 0.20, y), (m + a, y + s * high)], [1.5, 1.1])], tall, 0.005)


# --- Las caras ---------------------------------------------------------------------------------
def p43_head(c):
    """Cabeza de la Piedra del Buitre: tres objetos con asa, la fila de cuadritos, el buitre y su círculo, y más aves."""
    k = 0.032
    c.at(0, 0)
    c.raise_([c.poly([(7, 99), (47, 100), (47, 126), (9, 127)], False), c.poly([(50, 100), (100, 101.5), (100, 127.5), (52, 127)], False), c.poly([(103, 102), (153, 103.5), (153, 129), (105, 128.5)], False)], k * 0.8, 0.014)
    c.raise_([c.line([(13, 125), (13.5, 137), (20, 145), (31, 145), (36, 138), (36.5, 126)], 4.8), c.line([(56, 126), (59, 138), (67, 146), (76, 145), (82, 136), (83, 127)], 4.8),
              c.line([(109, 127), (112, 139), (121, 146.5), (131, 145), (139, 137), (142, 128)], 4.8)], k * 0.85, 0.013)
    for x, y, flip in ((41, 130, False), (91, 130, True), (146.5, 131, False)):
        a = c.at(x / 100, y / 100, 0.30 if x < 140 else 0.22, 0, flip)
        a.raise_([a.poly([(2, 14), (0, 28), (8, 42), (22, 46), (32, 38), (34, 24), (26, 12), (12, 8)]), a.line([(8, 14), (4, 2)], 7), a.line([(24, 14), (28, 2)], 7), a.line([(24, 40), (36, 48)], [14, 7])], k * 0.7, 0.008)
    c.at(0, 0)
    c.cut([[(0, 96), (50, 97.2), (100, 98.6), (152, 100)]], 0.012, 0.011)
    for i in range(9):
        x = 47 + 8.7 * i
        c.raise_([c.poly([(x, 83 + 0.10 * i), (x + 7.4, 83 + 0.10 * i), (x + 7.4, 90 + 0.10 * i), (x, 90 + 0.10 * i)], False)], k * 0.6, 0.007)
    tufts(c, 9, 46, 84, 10, 4, True, 5, k * 0.5)
    tufts(c, 47, 124, 91.5, 5.4, 9, True, 3, k * 0.45)
    tufts(c, 56, 104, 81.5, 20, 3, False, 5, k * 0.5)
    vulture(c.at(0.27, 0.07, 1.0))
    c.at(0, 0)
    c.raise_([c.dot((79, 51), 8.2)], k, 0.02, k * 0.25)
    c.raise_([c.poly([(-2, 74), (4, 72), (13, 51), (10, 47), (-2, 47)])], k * 0.8, 0.012)
    c.cut([[(-1, 69 - 5 * i), (9 + 0.4 * i, 63.5 - 4 * i)] for i in range(4)], 0.007, 0.005)
    # Zancuda grande, con las patas hacia la derecha, y otra más pequeña a su lado.
    c.raise_([c.line([(110, 62), (143, 42)], [3.2, 2.4]), c.line([(114, 66), (147, 46)], [3.2, 2.4])], k * 0.7, 0.008)
    c.raise_([c.poly([(99, 58), (98, 66), (103, 74), (112, 79), (121, 78), (124, 71), (120, 63), (111, 58)]), c.line([(121, 74), (125, 85), (126, 92), (133, 94)], [6, 4.6, 4.8, 5]), c.line([(133, 94), (140, 89)], [4, 1.4])], k, 0.012, k * 0.3)
    c.raise_([c.poly([(129, 74), (131, 80), (137, 84), (142, 81), (148, 75), (146, 73), (140, 75), (139, 68), (143, 61), (143, 54), (138, 53), (133, 60), (130, 67)])], k * 0.9, 0.012)
    sign_h(c.at(1.475, 0.875), 7, 9, 0.28, k * 0.6)
    sign_h(c.at(1.485, 0.66), 7, 9, 0.28, k * 0.6)
    bird(c.at(0.97, 0.05, 0.98), k)
    c.at(0, 0)
    c.raise_([c.poly([(36, 3), (62, 6), (62, 13), (37, 10)], False)], k * 0.7, 0.008)
    c.cut([[(37, 6.6), (61, 9.6)]], 0.008, 0.005)


def p43_shaft(c):
    """Fuste de la Piedra del Buitre: el escorpión, un ave grande, un zorro a medias y, abajo, una figura sin cabeza con falda."""
    k = 0.032
    high = c.high * 100
    scorpion(c.at(0.24, high / 100 - 0.75, 1.02), k)
    c.at(0, 0)
    y = high - 137  # el dibujo se pensó para 137 cm a la vista
    c.raise_([c.poly([(-3, 40 + y), (-3, 118 + y), (4, 122 + y), (11, 121 + y), (15, 113 + y), (17, 104 + y), (14, 95 + y), (8, 90 + y), (6, 78 + y), (6, 52 + y)])], k * 0.85, 0.013)
    c.raise_([c.line([(5, 93 + y), (16, 93 + y), (16.5, 87 + y)], [4.6, 3.8, 3.4], False), c.line([(5, 82 + y), (15, 82 + y), (15.5, 76 + y)], [4.6, 3.8, 3.4], False), c.line([(5, 58 + y), (16, 58 + y), (16.5, 50 + y)], [4.6, 3.8, 3.4], False)], k * 0.75, 0.009)
    c.raise_([c.poly([(20, 69 + y), (28, 72 + y), (36, 69 + y), (41, 60 + y), (45, 48 + y), (49, 34 + y), (56, 19 + y), (66, 2 + y), (66, -6), (46, -6), (36, 8 + y), (34, 20 + y), (34, 32 + y), (31, 42 + y), (25, 45 + y), (20, 40 + y), (15, 38 + y), (14, 46 + y), (15, 57 + y)])], k, 0.016, k * 0.3)
    c.cut([[(20.5, 46 + y), (17, 52 + y), (16.5, 57 + y)]], 0.007, 0.005)
    c.add([c.dot((28, 61 + y), 3.0)], 0.006, 0.006)
    c.pit([c.dot((28, 61 + y), 1.5)], 0.010, 0.006)
    # Figura sin cabeza: una silueta muy simple, con falda.
    a = c.at(0.70, 0.07 + max(y, 0) / 100, 1.0)
    a.raise_([a.poly([(3, 30), (13, 30), (13.5, 24), (11.5, 17), (16, 7), (1, 7), (5, 17), (2.5, 24)], False), a.line([(13, 28), (19, 32), (20, 39)], [3.6, 3, 2.4], False), a.line([(4, 28), (-1, 21), (2, 15)], [3.6, 3, 2.4], False),
              a.line([(5.5, 8), (5, 0)], 3.4), a.line([(11.5, 8), (12.5, 0)], 3.4)], k * 0.75, 0.009)


def p43_edge(c):
    """Canto sur de la Piedra del Buitre: una serpiente larga entre dos bandas."""
    w, h = c.wide * 100, c.high * 100
    c.at(0, 0)
    c.raise_([c.line([(2.2, 0), (2.2, h)], 4), c.line([(w - 2.2, 0), (w - 2.2, h)], 4)], 0.012, 0.01)
    snake(c, [(w / 2 + 2.5 * np.sin(k * 1.55), h - 6 - k * (h - 34) / 8) for k in range(9)], 4.6, 0.02)


def arm(c, front_right=True, fox_in=True, tall=0.024):
    """Costado de un pilar del centro: el brazo doblado hacia el frente, el cinturón y, en P18, el zorro en el hueco del codo."""
    w, h = c.wide * 100, c.high * 100
    f = not front_right
    a = c.at(c.wide if f else 0, 0, 1.0, 0, f)
    y = lambda t: h * t  # noqa: E731
    a.raise_([a.line([(w * 0.62, y(0.985)), (w * 0.50, y(0.86)), (w * 0.34, y(0.725)), (w * 0.205, y(0.61)), (w * 0.175, y(0.575)), (w * 0.215, y(0.545)), (w * 0.44, y(0.478)), (w * 0.74, y(0.408)), (w + 4, y(0.352))],
                     [38, 30, 25, 21, 20, 19, 16.5, 14, 12.5])], tall, 0.018, 0, (h * 0.0087, h * 0.0098))
    a.raise_([a.poly([(-4, y(0.292)), (w + 4, y(0.292)), (w + 4, y(0.335)), (-4, y(0.335))], False)], tall * 0.7, 0.012)
    a.cut([[(-4, y(0.300)), (w + 4, y(0.300))], [(-4, y(0.327)), (w + 4, y(0.327))]], 0.004, 0.006)
    if fox_in:  # la hebra de signos solo llega al costado cerca del frente
        for k in range(4):
            sign_h(c.at((w - 12 - 13 * k) / 100, y(0.3135) / 100), 6, 8, 0.3, tall * (1.05 - 0.10 * k))
        fox(c.at((w - w * 0.33) / 100 if f else w * 0.33 / 100, y(0.585) / 100, 0.98, 2, f), tall * 1.2)


def front(c, kind, tall=0.022):
    """Frente de un pilar del centro: signo del cuello, dos bandas, manos sobre el vientre, cinturón, hebilla y piel de zorro."""
    w, h = c.wide * 100, c.high * 100
    m = w / 2
    a = c.at(0, 0)
    a.raise_([a.line([(m - 4.8, h * 0.475), (m - 4.8, h * 0.885)], 4.0, False), a.line([(m + 4.8, h * 0.475), (m + 4.8, h * 0.885)], 4.0, False)], tall * 0.75, 0.010)
    if kind == "P31":
        skull(c.at((m - 12) / 100, h * 0.855 / 100, 1.0), tall)
    else:
        sign_h(c.at(m / 100, h * 0.945 / 100), 13, 15, 0.27, tall * 0.8)
        a = c.at(m / 100, h * 0.892 / 100)
        a.raise_([a.line([(-7.5, 1.5), (-5.5, -4), (0, -6.4), (5.5, -4), (7.5, 1.5)], [1.4, 3.2, 3.8, 3.2, 1.4])], tall * 0.8, 0.008)
        a.raise_([a.dot((0, 1.2), 3.6)], tall * 0.8, 0.012)
    # Las manos llegan de los dos costados y casi se tocan.
    size = m / 17.5
    hand(c.at(0, h * 0.355 / 100 - 0.03, size), tall)
    hand(c.at(c.wide, h * 0.355 / 100 - 0.03, size, 0, True), tall)
    a = c.at(0, 0)
    y0, y1 = h * 0.292, h * 0.335
    a.raise_([a.poly([(-3, y0), (w + 3, y0), (w + 3, y1), (-3, y1)], False)], tall * 0.7, 0.012)
    if kind == "P18":
        for i, x in enumerate((0.12, 0.88)):
            sign_h(c.at(w * x / 100, (y0 + y1) / 200), 5.2, 8, 0.3, tall * 1.15)
    a = c.at(m / 100, (y0 + y1) / 200)
    a.raise_([a.poly([(-5, -8), (5, -8), (5, 8), (-5, 8)], False)], tall * 1.15, 0.010)
    a.cut([[(-2.4, -5), (-2.4, 5)], [(2.4, -5), (2.4, 5)]], 0.004, 0.005)
    # Piel de zorro que cuelga: las patas de atrás a los lados y la cola en medio.
    a = c.at(m / 100, y0 / 100)
    drop = min(h * 0.17, 70)
    a.raise_([a.poly([(-9, 0), (9, 0), (10, -drop * 0.35), (5, -drop * 0.52), (-5, -drop * 0.52), (-10, -drop * 0.35)]), a.line([(-8, -drop * 0.3), (-9.5, -drop * 0.55), (-8, -drop * 0.68)], [5, 3.6, 2]),
              a.line([(8, -drop * 0.3), (9.5, -drop * 0.55), (8, -drop * 0.68)], [5, 3.6, 2]), a.line([(0, -drop * 0.45), (1.2, -drop * 0.72), (0, -drop)], [5, 6.4, 2.4])], tall * 0.85, 0.011)


def ducks(c):
    """Los siete patos del pedestal de P18."""
    high = c.high * 100 - 9
    for k in range(7):
        duck(c.at(c.wide * (k + 0.5) / 7 - 0.18 * high / 42, 0.04, high / 42), 0.014)


def p33_east(c):
    """Las dos grullas y, debajo, el haz de serpientes que forma olas."""
    k = 0.02
    crane(c.at(0.40, 0.88 + c.high - 1.8, 0.92), k)
    crane(c.at(0.42, 0.10 + c.high - 1.8, 0.88), k)
    c.at(0, 0)
    base = (c.high - 1.8) * 100
    w = c.wide * 100
    for i in range(7):
        y = base + 47 - 7.0 * i
        x0 = 72 - 1.6 * i
        pts = [(x0 + (w + 5 - x0) * t, y + 6.0 * np.sin(2 * np.pi * (1.15 * t + 0.10)) - 7 * t) for t in np.linspace(0, 1, 9)]
        c.raise_([c.line(pts, 3.4)], k * 0.75, 0.010)
    sign_h(c.at(0.80, 0.96 + c.high - 1.8), 8, 10, 0.28, k * 0.7)
    sign_h(c.at(0.93, 1.02 + c.high - 1.8), 8, 10, 0.28, k * 0.7)


def p33_north(c):
    """Canto de P33: serpientes que llegan de los dos lados y, en medio, signos, arañas y un carnero."""
    w, h = c.wide * 100, c.high * 100
    k = 0.016
    for i in range(6):
        y = h * (0.30 + 0.115 * i)
        snake(c.at(0, 0), [(-3, y + 5), (3, y + 3), (w * 0.22, y)], 3.0, k)
        snake(c.at(0, 0), [(w + 3, y + 1), (w - 3, y - 1), (w * 0.78, y - 4)], 3.0, k)
    sign_h(c.at(w / 200, h * 0.90 / 100), 9, 11, 0.28, k)
    sign_h(c.at(w / 200, h * 0.74 / 100), 9, 11, 0.28, k)
    for y in (0.58, 0.46):
        a = c.at(w / 200, h * y / 100)
        a.raise_([a.dot((0, 0), 3.0), a.dot((0, 4), 2.0)] + [a.line([(2.4 * f, 1.5 * j), (6 * f, 3.4 * j + 1.5), (8.2 * f, 3.4 * j - 2)], 1.3, False) for f in (1, -1) for j in (-1, 0, 1, 1.7)], k, 0.007)
    hoofed(c.at((w / 2 - 7.5) / 100, h * 0.24 / 100, 0.34), True, k)


def p33_west(c):
    """Zorro grande, casi de pie, y serpientes en olas a su lado."""
    fox(c.at(0.47, c.high - 1.30, 1.10, 62), 0.024)
    c.at(0, 0)
    w, h = c.wide * 100, c.high * 100
    for i in range(4):
        x = 7 + 6.6 * i
        c.raise_([c.line([(x + 2.4 * np.sin(j * 1.5), h - 80 - j * 10) for j in range(9)], 3.4)], 0.015, 0.010)


def p20(c):
    """Canto de P20: una serpiente baja hacia un uro que dobla las patas; abajo, un zorro."""
    w, h = c.wide * 100, c.high * 100
    k = 0.016
    c.at(0, 0)
    c.raise_([c.line([(1.6, 0), (1.6, h)], 4.2), c.line([(w - 1.6, 0), (w - 1.6, h)], 4.2)], 0.012, 0.012)
    top = h - 12
    snake(c, [(w * 0.30, top), (w * 0.40, top - 8), (w * 0.38, top - 15), (w * 0.52, top - 24)], 3.0, k)
    aurochs(c.at(w * 0.14 / 100, (top - 82) / 100, w * 0.74 / 26 * 0.98), k * 1.15)
    fox(c.at(w * 0.14 / 100, (top - 104) / 100, w * 0.72 / 104), k, False)


def p21(c):
    """Gacela arriba, asno salvaje en medio y, debajo, otro animal."""
    h = c.high
    hoofed(c.at(0.20, h - 0.62, 1.05), True, 0.02)
    hoofed(c.at(0.20, h - 1.16, 1.05), False, 0.02)
    a = c.at(0.30, h - 1.60, 0.62)
    hoofed(a, False, 0.014)


def p22_edge(c):
    """Serpiente gruesa en zigzag, cabeza abajo, entre dos bandas."""
    w, h = c.wide * 100, c.high * 100
    c.at(0, 0)
    c.raise_([c.line([(1.8, 0), (1.8, h)], 4), c.line([(w - 1.8, 0), (w - 1.8, h)], 4)], 0.013, 0.011)
    snake(c, [(w / 2 + (3.2 if k % 2 else -3.2), h - 8 - 13 * k) for k in range(9)] + [(w / 2 - 0.6, h - 124), (w / 2, h - 132)], 6.0, 0.024, 1.7)


def p22_side(c):
    fox(c.at(0.10, c.high - 0.80, 0.66), 0.020)


def p30(c):
    """Canto de P30: serpientes que bajan, una con dos cabezas."""
    w, h = c.wide * 100, c.high * 100
    for i, x in enumerate((0.20, 0.42, 0.62, 0.82)):
        n = 7 - i % 2
        snake(c.at(0, 0), [(w * x + 1.9 * np.sin(j * 1.7 + i), h - 2 - j * 12) for j in range(n)], 3.6, 0.018, 1.7)


def p30_head(c):
    """Frente de la cabeza de P30: un signo, un cuadrúpedo y otra serpiente."""
    w, h = c.wide * 100, c.high * 100
    sign_h(c.at(w * 0.5 / 100, h * 0.76 / 100), 12, 14, 0.27, 0.015)
    hoofed(c.at(w * 0.16 / 100, h * 0.40 / 100, 0.36), False, 0.014)
    snake(c.at(0, 0), [(w * 0.78, h * 0.56), (w * 0.66, h * 0.42), (w * 0.80, h * 0.28), (w * 0.68, h * 0.10)], 4.2, 0.018)


def p38(c):
    """Zorro, jabalí con colmillos y, abajo, un pato detrás de dos grullas."""
    h = c.high
    fox(c.at(0.13, h - 0.50, 0.62), 0.019)
    boar(c.at(0.14, h - 0.98, 0.76), 0.022)
    crane(c.at(0.10, h - 1.62, 0.56), 0.016)
    crane(c.at(0.36, h - 1.62, 0.56), 0.016)
    duck(c.at(0.02, h - 1.60, 0.52), 0.014)


def edge_skull(c):
    skull(c.at(c.wide / 2 - 0.12, c.high - 0.45, 1.0), 0.02)


def p19(c):
    w, h = c.wide * 100, c.high * 100
    snake(c.at(0, 0), [(w * 0.5 + 3.0 * np.sin(k * 1.6), h - 10 - 13 * k) for k in range(8)], 5.0, 0.02)


def p12_head(c):
    """Cabeza de P12: cinco patos entre una red de líneas."""
    w, h = c.wide * 100, c.high * 100
    sx, sy = w / 190, h / 122
    q = lambda *p: [(x * sx, y * sy) for x, y in p]  # noqa: E731
    c.at(0, 0)
    net = [q((2, 100), (30, 102), (58, 98)), q((18, 60), (16, 80), (22, 104), (20, 120)), q((2, 78), (18, 80), (34, 74)), q((40, 98), (42, 120)), q((2, 40), (22, 44), (40, 36), (52, 20)), q((52, 20), (76, 24), (98, 12)),
           q((76, 24), (72, 44), (86, 52)), q((98, 12), (120, 20), (150, 18), (186, 24)), q((140, 60), (150, 84), (146, 120)), q((104, 92), (124, 96), (146, 90), (188, 100)), q((150, 60), (172, 66), (188, 64)), q((170, 24), (172, 66), (168, 98), (172, 120)),
           q((118, 96), (116, 120)), q((2, 18), (24, 20), (52, 20)), q((24, 20), (28, 2)), q((150, 84), (188, 84)), q((60, 98), (66, 88), (84, 84), (104, 92)), q((86, 52), (100, 50), (108, 40))]
    c.cut(net, 0.009, 0.008)
    duck(c.at(0.50 * sx, 0.70 * sy, 1.02), 0.024)
    duck(c.at(0.20 * sx, 0.42 * sy, 0.92), 0.022)
    duck(c.at(0.80 * sx, 0.44 * sy, 0.92), 0.024)
    duck(c.at(1.10 * sx, 0.28 * sy, 1.10), 0.024)
    duck(c.at(0.06 * sx, 0.12 * sy, 0.80), 0.020)


def p12_shaft(c):
    """Fuste de P12: el jabalí de los colmillos y, debajo, una cabeza de zorro."""
    h = c.high
    boar(c.at(0.05, h - 0.80, 0.98), 0.028)
    a = c.at(0.42, h - 1.06, 0.50)
    a.raise_([a.poly([(0, 14), (10, 22), (24, 26), (36, 26), (48, 21), (60, 15), (60, 11), (46, 11), (34, 8), (20, 4), (6, 6)]), a.poly([(18, 24), (18, 38), (28, 32), (32, 25)], False)], 0.018, 0.010)
    a.cut([[(34, 15), (44, 14.4), (58, 13)]], 0.006, 0.005)
    c.at(0, 0)
    c.pit([c.dot((c.wide * 100 - 13, h * 100 - 9), 7.6)], 0.09, 0.012)


def p28(c):
    h = c.high
    boar(c.at(0.10, h - 0.62, 0.55), 0.02)
    boar(c.at(0.10, h - 1.08, 0.55), 0.02)


def small_boar(c):
    boar(c.at(0.03, c.high - 0.55, (c.wide - 0.06) * 100 / 92), 0.016)


def p23(c):
    boar(c.at(0.14, c.high - 0.70, 0.78), 0.022)
    for k in range(3):
        duck(c.at(0.14 + 0.27 * k, c.high - 1.10, 0.68), 0.016)


def big_fox(c, flip=False, size=0.84):
    """Zorro que salta hacia el sur, a la altura del pecho."""
    fox(c.at(c.wide * (0.90 if flip else 0.10), c.high * 0.62, size, -6 if flip else 6, flip), 0.024)


def p10(c):
    big_fox(c, True)
    a = c.at(c.wide * 0.36, c.high * 0.46, 0.27)
    a.cut([[(3, 26), (12, 45), (38, 54), (57, 51), (73, 42), (92, 24), (80, 18), (60, 25), (50, 17), (10, 17), (3, 26)], [(14, 17), (14, 2)], [(24, 17), (24, 2)], [(46, 17), (47, 2)], [(55, 19), (56, 3)]], 0.004, 0.004)


def p57(c):
    """Dos serpientes frente a frente, con un círculo en medio."""
    w, h = c.wide * 100, c.high * 100
    snake(c.at(0, 0), [(w * 0.24, 20), (w * 0.14, 50), (w * 0.26, 82), (w * 0.20, 104)], 5, 0.02)
    snake(c.at(0, 0), [(w * 0.76, 20), (w * 0.86, 50), (w * 0.74, 82), (w * 0.80, 104)], 5, 0.02)
    c.at(0, 0)
    c.raise_([c.dot((w / 2, 96), 6.8)], 0.02, 0.02)


def boar_low(c):
    boar(c.at(0.12, c.high - 0.95, 0.60), 0.02)


# Cada cara: el pilar, a qué parte pertenece (cabeza o fuste), hacia qué rumbo mira y quién la dibuja.
FACES = {
    "P43-cabeza-oeste": p43_head, "P43-fuste-oeste": p43_shaft, "P43-fuste-sur": p43_edge,
    "P18-fuste-oeste": lambda c: arm(c, True, True), "P18-fuste-este": lambda c: arm(c, False, False), "P18-fuste-sur": lambda c: front(c, "P18"), "P18-base-sur": ducks,
    "P31-fuste-oeste": lambda c: arm(c, True, False), "P31-fuste-este": lambda c: arm(c, False, False), "P31-fuste-sur": lambda c: front(c, "P31"),
    "P33-fuste-este": p33_east, "P33-fuste-norte": p33_north, "P33-fuste-oeste": p33_west,
    "P20-fuste-norte": p20, "P21-fuste-sur": p21, "P22-fuste-oeste": p22_edge, "P22-fuste-sur": p22_side,
    "P30-fuste-sur": p30, "P30-cabeza-sur": p30_head, "P38-fuste-sur": p38, "P38-fuste-este": edge_skull, "P19-fuste-norte": p19,
    "P27-fuste-sur": boar_low, "P12-cabeza-este": p12_head, "P12-fuste-este": p12_shaft, "P28-fuste-oeste": p28, "P26-fuste-oeste": small_boar, "P23-fuste-sur": p23,
    "P37-fuste-este": lambda c: big_fox(c, True, 0.78), "P10-fuste-este": p10, "P9-fuste-oeste": lambda c: big_fox(c, False), "P57-fuste-este": p57,
}


def mesh(name, c, error):
    """Triángulos que siguen la talla y la arista redondeada: pocos en lo liso y muchos en los bordes."""
    grid = (c.h - slabs.hollow(name, c.x, c.y))[::-1].astype(np.float32)
    tin = Delatin(np.ascontiguousarray(grid), max_error=error)
    v, f = tin.vertices.copy(), tin.triangles.copy()
    x, y = v[:, 0], v[:, 1]
    if np.abs(grid[y.astype(int), x.astype(int)] - v[:, 2]).mean() > np.abs(grid[c.m - 1 - y.astype(int), x.astype(int)] - v[:, 2]).mean():
        y = c.m - 1 - y
    p = np.c_[x * c.wide / (c.n - 1), y * c.high / (c.m - 1), c.h[::-1][y.astype(int), x.astype(int)]]
    a, b, d = (p[f[:, k], :2] for k in range(3))
    turn = (b[:, 0] - a[:, 0]) * (d[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (d[:, 0] - a[:, 0]) < 0
    f[turn] = f[turn][:, ::-1]
    return p.astype(np.float32), f.astype(np.int32)


def light_on(name):
    """Dirección del sol vista desde una cara (derecha, arriba, afuera) y lo que le llega del cielo y del suelo."""
    m, look = P.LIGHT, np.radians(slabs.bearing(name))
    a, e = np.radians(m["azimuth"]), np.radians(m["height"])
    sun = np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)])
    ways = np.array([[-np.cos(look), np.sin(look), 0], [0, 0, 1], [np.sin(look), np.cos(look), 0]])
    power, sky = np.array(m["sun"]) * m["power"] / np.pi, np.array(m["sky"]) * m["glow"]
    soil = np.array([0.40, 0.32, 0.22]) * (power * np.sin(e) * 0.7 + sky)
    return ways @ sun, power, sky, soil


def shine(name, h, sunny=1.0):
    """Cuánta luz recibe cada punto de la talla comparado con la piedra lisa.

    La página solo tiene una imagen de luz para todas las obras, con un punto cada uno o dos centímetros: demasiado
    gruesa para una pluma o un ojo. Por eso el sol rasante sobre la talla se pinta aquí, en el color de la cara.
    `sunny` dice a qué parte de la cara le llega el sol y a cuál no, por la sombra de lo que tiene delante.
    """
    s, power, sky, soil = light_on(name)
    gy, gx = np.gradient(h, RES)
    n = np.dstack([-gx, gy, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    lit = np.clip(n @ s, 0, 1)
    side = np.hypot(s[0], s[1])
    if s[2] > 0.02:  # sombra que arroja la talla
        dark = np.zeros_like(h)
        for t in np.arange(RES, 0.06 / max(s[2], 0.25) * side + RES, RES * 1.5):
            up = ndi.shift(h, (t * s[1] / side / RES, -t * s[0] / side / RES), order=1, mode="nearest")
            dark = np.maximum(dark, smoothstep(0, 0.0016, up - h - t * s[2] / side))
        lit *= 1 - ndi.gaussian_filter(dark, 0.6)
    closed = sum(w * np.clip((ndi.gaussian_filter(h, r / RES) - h) / (r * 0.5), 0, 1) for r, w in ((0.007, 0.5), (0.02, 0.6), (0.05, 0.4)))
    open_ = np.exp(-1.1 * closed)
    up = n[..., 1]
    around = lambda u, o: (0.5 + 0.5 * u)[..., None] * sky * o + (0.5 - 0.5 * u)[..., None] * soil * o  # noqa: E731
    got = (lit * sunny)[..., None] * power + around(up, open_[..., None])
    flat = (np.ones_like(h) * max(s[2], 0) * sunny)[..., None] * power + around(np.zeros_like(h), 1.0)
    return got / flat


def color(name, c, stone, rng, sunny=1.0):
    """Color de la cara: la misma caliza del pilar, clara en lo gastado, con polvo en los huecos y la luz rasante de la tarde."""
    k = P.TILES["caliza"] / stone.shape[0]
    oy, ox = rng.integers(0, stone.shape[0], 2)
    at = [(np.arange(c.m) * RES / k + oy)[:, None] * np.ones((1, c.n)), np.ones((c.m, 1)) * (np.arange(c.n) * RES / k + ox)[None]]
    base = np.stack([ndi.map_coordinates(stone[..., i], at, order=1, mode="wrap") for i in range(3)], -1)
    h = c.h + c.fine - slabs.hollow(name, c.x, c.y)
    out = np.zeros_like(h)
    for r, w in ((0.008, 0.9), (0.018, 0.9), (0.05, 0.5)):  # huecos finos, medianos y anchos
        out += w * np.clip((ndi.gaussian_filter(h, r / RES) - h) / (r * 0.35), -1, 1)
    dark, light = np.clip(out, 0, 1.6), np.clip(-out, 0, 1.6)
    dirt = 1 - np.array([0.13, 0.17, 0.23]) * dark[..., None]
    wear = 1 + np.array([0.075, 0.075, 0.070]) * light[..., None]
    lin = (base * dirt * wear) ** 2.2 * shine(name, h, sunny)
    # Lo que pasa de blanco se dobla con suavidad en vez de cortarse.
    lin = np.where(lin > 0.75, 0.75 + 0.25 * np.tanh((lin - 0.75) / 0.25), lin)
    return (np.clip(lin, 0, 1) ** (1 / 2.2)).astype(np.float32)


def pack(items, side):
    """Reparte rectángulos en un cuadrado, por estantes. Devuelve la escala y el sitio de cada uno."""
    names = sorted(items, key=lambda n: -items[n][1])
    scale = 1.0
    while True:
        x = y = row = 0
        spots, ok = {}, True
        for n in names:
            w, h = (int(np.ceil(v * scale)) + 4 for v in items[n])
            if x + w > side:
                x, y, row = 0, y + row, 0
            if y + h > side or w > side:
                ok = False
                break
            spots[n] = (x, y)
            x, row = x + w, max(row, h)
        if ok:
            return scale, spots
        scale *= 0.985


def main():
    import textures

    out = place.DATA
    stone = textures.limestone(1024)
    rng = np.random.default_rng(5)
    faces, data, joined = {}, {}, set()
    for i, (name, draw) in enumerate(FACES.items()):
        c = Face(*slabs.face(name), seed=300 + i)
        draw(c)
        faces[name] = c.finish()
    for name, c in faces.items():
        for other, q in faces.items():
            if "-fuste-" in name and other.startswith(name.rsplit("-", 1)[0]) and slabs.side_of(other) == (slabs.side_of(name) + 1) % 4:
                weld(c, q)
                joined |= {(name, 1), (other, 0)}
    for name, c in faces.items():
        c.close((name, 0) in joined, (name, 1) in joined)
    # Las caras que se miran de cerca reciben más puntos de imagen.
    more = {"P43": 1.25, "P18-fuste-oeste": 1.0, "P18-fuste-este": 0.6, "P31-fuste-oeste": 0.65, "P31-fuste-este": 0.6, "P20": 1.5, "P18-fuste-sur": 1.3, "P31-fuste-sur": 1.2, "P18-base": 1.3}
    weight = {n: next((w for k, w in more.items() if n.startswith(k)), 1.0) for n in faces}
    scale, spots = pack({n: (c.wide * 500 * weight[n], c.high * 500 * weight[n]) for n, c in faces.items()}, ATLAS)
    atlas = np.full((ATLAS, ATLAS, 3), np.array([0.74, 0.67, 0.56]), np.float32)
    total = 0
    for name, c in faces.items():
        k = 500 * weight[name] * scale
        w, h = int(np.ceil(c.wide * k)), int(np.ceil(c.high * k))
        im = Image.fromarray((color(name, c, stone, rng) * 255 + 0.5).astype(np.uint8)).resize((w, h), Image.LANCZOS)
        a = np.asarray(im, np.float32) / 255
        x, y = spots[name]
        atlas[y:y + h + 4, x:x + w + 4] = np.pad(a, ((2, 2), (2, 2), (0, 0)), "edge")
        near = name.startswith(("P43", "P18", "P20", "P33-fuste-este", "P12", "P31-fuste-sur"))
        v, f = mesh(name, c, 0.0042 if near else 0.0065)
        uv = np.c_[(x + 2 + v[:, 0] / c.wide * w) / ATLAS, 1 - (y + 2 + (1 - v[:, 1] / c.high) * h) / ATLAS]
        data[f"{name}/v"], data[f"{name}/f"], data[f"{name}/uv"] = v, f, uv.astype(np.float32)
        total += len(f)
        print(f"  {name:18s} {c.wide:.2f} x {c.high:.2f} m  {len(f):6d} triángulos  {k:.0f} puntos por metro")
    np.savez_compressed(out / "relieves.npz", **data)
    Image.fromarray((np.clip(atlas, 0, 1) * 255 + 0.5).astype(np.uint8)).save(out / "relieves.png")
    print("relieves", len(faces), "caras", total, "triángulos, escala", round(scale, 3))
    if "--hoja" in sys.argv:
        sheet(faces, stone, out / "relieves-hoja")


def sheet(faces, stone, folder):
    """Fotos de prueba, con la luz que recibe cada cara al atardecer."""
    folder.mkdir(exist_ok=True)
    rng = np.random.default_rng(5)
    for name, c in faces.items():
        s, power, sky, soil = light_on(name)
        lin = color(name, c, stone, rng) ** 2.2 * (power * max(s[2], 0) + 0.5 * sky + 0.5 * soil) * 1.15
        Image.fromarray((np.clip(lin, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(folder / f"{name}.png")


if __name__ == "__main__":
    main()
