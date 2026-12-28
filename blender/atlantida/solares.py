"""Los pisos de la ciudad de Platón: qué se pinta en el suelo de cada solar, plaza y manzana.

Cada función pinta un solar tipo de 100 × 140 metros con la entrada hacia -y. `precintos.py` levanta en Blender
los edificios de esos mismos solares con las mismas medidas, así que un camino pintado llega justo a su puerta.
Aquí no hace falta Blender.
"""

from math import cos, pi, radians, sin

import numpy as np
from PIL import Image, ImageDraw

import plan as P

# Materiales del suelo, en el orden en que se mezclan.
KINDS = ("tierra", "hierba", "losa", "arena", "agua", "seto", "pasto")

PALE, WARM, RED, BLACK = (226, 212, 186), (206, 184, 150), (164, 84, 62), (84, 78, 78)
LAWN, DEEP = (116, 126, 74), (76, 90, 54)


class Brush:
    """Lienzo del suelo entero: un color y un material en cada punto, al doble de fino que la imagen final."""

    def __init__(self, size):
        self.size, self.scale = size, size / (2 * P.HALF)
        self.tint = Image.new("RGB", (size, size), (200, 178, 144))
        self.kind = Image.new("L", (size, size), 0)
        self.inks = ImageDraw.Draw(self.tint), ImageDraw.Draw(self.kind)

    def pixel(self, p):
        return (p[0] - P.CENTER[0] + P.HALF) * self.scale, (P.CENTER[1] + P.HALF - p[1]) * self.scale

    def poly(self, points, kind, color):
        q = [self.pixel(p) for p in points]
        self.inks[0].polygon(q, fill=tuple(int(max(0, min(255, c))) for c in color))
        self.inks[1].polygon(q, fill=KINDS.index(kind))

    def ring(self, r0, r1, kind, color, a0=0.0, a1=360.0, step=0.5):
        """Trozo de anillo entre dos radios y dos rumbos."""
        a = np.linspace(a0, a1, max(3, int((a1 - a0) / step) + 1))
        outer = [P.polar(b, r1) for b in a]
        inner = [P.polar(b, r0) for b in a[::-1]] if r0 > 0 else []
        self.poly(outer + inner, kind, color)

    def line(self, points, wide, kind, color):
        p = np.array(points, float)
        d = np.gradient(p, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        n = np.c_[-d[:, 1], d[:, 0]] * wide / 2
        self.poly([*(p + n), *(p - n)[::-1]], kind, color)

    def on(self, q, base=(100.0, 140.0)):
        return Lot(self, q, base)


class Lot:
    """El mismo lienzo con las medidas de un solar: x de -50 a 50 e y de -70 a 70."""

    def __init__(self, brush, q, base):
        self.brush, self.q = brush, q
        self.sx, self.sy = q["wide"] / base[0] * (-1 if q.get("flip") else 1), q["deep"] / base[1]
        self.c, self.s = cos(radians(q["turn"])), sin(radians(q["turn"]))
        self.shade = q.get("tint", 1.0)

    def out(self, p):
        x, y = p[0] * self.sx, p[1] * self.sy
        return self.q["x"] + x * self.c - y * self.s, self.q["y"] + x * self.s + y * self.c

    def poly(self, points, kind, color):
        self.brush.poly([self.out(p) for p in points], kind, [c * self.shade for c in color])

    def rect(self, x0, y0, x1, y1, kind, color):
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], kind, color)

    def circle(self, x, y, r, kind, color, squash=1.0, n=40):
        self.poly([(x + r * cos(t), y + r * squash * sin(t)) for t in np.arange(n) / n * 2 * pi], kind, color)

    def frame(self, x0, y0, x1, y1, w, kind, color):
        for a in ((x0, y0, x1, y0 + w), (x0, y1 - w, x1, y1), (x0, y0, x0 + w, y1), (x1 - w, y0, x1, y1)):
            self.rect(*a, kind, color)


# --- Solares --------------------------------------------------------------------------------------
def templo(f):
    f.rect(-50, -70, 50, 70, "losa", PALE)
    for x in (-50, 37):
        f.rect(x, -62, x + 13, 70, "hierba", LAWN)
    f.rect(-37, 58, 37, 70, "hierba", LAWN)
    for y in np.arange(-60, 58, 9.0):
        f.rect(-37, y, 37, y + 1.1, "losa", (186, 160, 132))
    f.rect(-7, -70, 7, -14, "losa", RED)
    f.rect(-5, -70, 5, -14, "losa", (238, 228, 206))
    f.circle(0, -36, 13, "losa", BLACK)
    f.circle(0, -36, 11, "losa", (236, 224, 200))
    f.rect(-23, -16, 23, 50, "losa", (238, 230, 212))


def tolos(f):
    f.rect(-50, -70, 50, 70, "hierba", LAWN)
    f.rect(-5, -70, 5, 70, "losa", PALE)
    f.rect(-50, -5, 50, 5, "losa", PALE)
    f.circle(0, 0, 44, "losa", (214, 198, 170))
    f.circle(0, 0, 39, "seto", DEEP)
    f.circle(0, 0, 33, "losa", PALE)
    f.circle(0, 0, 28, "losa", RED)
    f.circle(0, 0, 25.5, "losa", (236, 226, 204))
    for x, y in ((-34, -54), (34, -54), (-34, 54), (34, 54)):
        f.circle(x, y, 11, "seto", DEEP)
        f.circle(x, y, 7.5, "hierba", (150, 150, 70))


def jardin(f):
    f.rect(-50, -70, 50, 70, "losa", (214, 196, 164))
    for sx in (-1, 1):
        for y0, y1 in ((-66, -24), (-18, 18), (24, 52)):
            x0, x1 = sorted((sx * 7.5, sx * 47))
            f.rect(x0, y0, x1, y1, "seto", DEEP)
            f.rect(x0 + 2.4, y0 + 2.4, x1 - 2.4, y1 - 2.4, "hierba", LAWN)
            f.circle((x0 + x1) / 2, (y0 + y1) / 2, 8.5, "hierba", (170, 112, 82) if y0 < 0 else (196, 170, 88))
            f.circle((x0 + x1) / 2, (y0 + y1) / 2, 5.0, "seto", DEEP)
    f.circle(0, 0, 17, "losa", (232, 220, 196))
    f.circle(0, 0, 11, "agua", (64, 118, 128))
    f.rect(-3.4, -60, 3.4, -20, "agua", (60, 112, 124))
    f.rect(-42, 56, 42, 68, "losa", (232, 220, 196))


def huerto(f):
    f.rect(-50, -70, 50, 70, "tierra", (164, 132, 92))
    for k, x in enumerate(np.arange(-44, 45, 11.0)):
        f.rect(x - 3.2, -66, x + 3.2, 66, "hierba", (128, 134, 66) if k % 2 else (112, 124, 58))
    f.rect(-50, -3, 50, 3, "tierra", (206, 180, 138))
    f.rect(-1.6, -70, 1.6, 70, "agua", (84, 124, 122))


def gimnasio(f):
    f.rect(-50, -70, 50, 70, "hierba", LAWN)
    f.rect(-38, -34, 38, 42, "losa", PALE)
    f.rect(-27, -23, 27, 31, "arena", (226, 198, 148))
    f.circle(0, 4, 10, "arena", (208, 176, 124))
    f.rect(-46, 48, 46, 66, "arena", (218, 186, 134))
    for y in (52, 57, 62):
        f.rect(-46, y - 0.4, 46, y + 0.4, "arena", (240, 226, 196))
    f.rect(-5, -70, 5, -34, "losa", PALE)


def caballos(f):
    f.rect(-50, -70, 50, 70, "pasto", (156, 148, 84))
    f.circle(0, 8, 42, "arena", (204, 172, 122), 1.22)
    f.circle(0, 8, 31, "pasto", (148, 146, 80), 1.32)
    f.rect(-48, -68, 48, -52, "tierra", (190, 160, 118))
    f.rect(-22, -4, -12, 20, "arena", (196, 164, 116))
    f.circle(14, 12, 6, "agua", (92, 124, 120))


def cuartel(f):
    f.rect(-50, -70, 50, 70, "tierra", (206, 180, 140))
    for y in (-42, 8, 52):
        f.rect(-47, y - 11, 47, y + 11, "losa", (212, 196, 168))
    f.rect(-47, -29, 47, -5, "arena", (218, 188, 140))
    f.rect(-47, 20, 47, 40, "arena", (214, 184, 136))
    f.rect(-4, -70, 4, 70, "losa", PALE)


def cuartel_patio(f):
    f.rect(-50, -70, 50, 70, "losa", (208, 190, 160))
    f.rect(-32, -48, 32, 44, "arena", (220, 190, 142))
    f.frame(-32, -48, 32, 44, 3, "losa", RED)
    f.circle(0, -2, 12, "losa", PALE)
    f.circle(0, -2, 5, "agua", (72, 118, 124))
    f.rect(-5, -70, 5, -48, "losa", PALE)


def casonas(f):
    f.rect(-50, -70, 50, 70, "tierra", (198, 176, 138))
    for k, (x, y) in enumerate(((-27, -44), (25, -44), (-27, 2), (25, 2), (-27, 46), (25, 46))):
        f.rect(x - 21, y - 19, x + 21, y + 19, "hierba", LAWN if k % 2 else (132, 136, 72))
        f.rect(x - 14, y - 13, x + 14, y + 13, "losa", PALE)
        f.rect(x - 4, y - 4, x + 4, y + 4, "agua", (76, 124, 128))
    f.rect(-3, -70, 3, 70, "losa", (222, 206, 178))


def plaza(f):
    """Un solo color, algo más claro o más oscuro. La imagen da un punto cada 2,3 metros, y de color la mitad: el ajedrez de terracota se veía de cerca como manchas rojas."""
    f.rect(-50, -70, 50, 70, "losa", (224, 209, 183))
    f.rect(-36, -66, 36, 52, "losa", (232, 218, 192))
    f.rect(-7, -66, 7, 52, "losa", (220, 205, 179))
    f.circle(0, 4, 24, "losa", (214, 198, 172))
    f.circle(0, 4, 18, "losa", (234, 220, 194))


def estanque(f):
    f.rect(-50, -70, 50, 70, "hierba", LAWN)
    f.circle(0, 0, 45, "losa", PALE, 1.35)
    f.circle(0, 0, 40, "agua", (52, 104, 116), 1.38)
    f.circle(0, 6, 11, "losa", (232, 220, 196))
    f.rect(-3, -62, 3, 0, "losa", (232, 220, 196))
    f.rect(-5, -70, 5, -52, "losa", PALE)


def bosquete(f):
    f.rect(-50, -70, 50, 70, "seto", (92, 106, 54))
    f.poly([(-6, -70), (4, -70), (12, -30), (2, 6), (-14, 34), (-10, 70), (-18, 70), (-22, 32), (-8, 2), (2, -30)], "tierra", (196, 170, 128))
    f.circle(4, 2, 15, "hierba", LAWN)
    f.circle(4, 2, 7, "losa", PALE)


# --- Sitios de la ciudad de fuera --------------------------------------------------------------------
def mercado(f):
    f.rect(-50, -70, 50, 70, "losa", (222, 206, 178))
    for y in np.arange(-63, 64, 14.0):
        f.rect(-50, y, 50, y + 1.6, "losa", (178, 150, 122))
    f.circle(0, 0, 12, "losa", RED)
    f.circle(0, 0, 9.5, "losa", (236, 224, 200))


def parque(f):
    f.rect(-50, -70, 50, 70, "hierba", (124, 134, 68))
    f.poly([(-50, -12), (-20, -8), (10, 6), (50, 4), (50, 12), (10, 15), (-22, 2), (-50, -2)], "tierra", (206, 180, 138))
    f.poly([(-6, -70), (4, -70), (10, -30), (4, 8), (-6, 8), (-2, -30)], "tierra", (206, 180, 138))
    f.circle(-20, 36, 17, "agua", (66, 112, 114), 1.2)
    f.circle(24, -36, 13, "seto", DEEP)


def teatro(f):
    f.rect(-50, -70, 50, 70, "losa", (212, 194, 164))
    for r in np.arange(46, 17, -3.6):
        f.circle(0, -14, r, "losa", (232, 220, 196) if int(r / 3.6) % 2 else (196, 176, 146), 1.32)
    f.circle(0, -14, 15, "arena", (222, 194, 146), 1.32)
    f.rect(-50, -70, 50, -30, "losa", (206, 188, 158))


def block(f, q):
    """Patio de una manzana: tierra pisada, algo de verde y el agua de un pozo."""
    f.rect(-50, -70, 50, 70, "tierra", (178, 152, 116))
    if q["wide"] > 34:
        f.rect(-24, -24, 24, 24, "hierba" if int(q["x"] * 7) % 3 else "tierra", (134, 134, 74) if int(q["x"] * 7) % 3 else (196, 172, 134))


PLANS = {"templo": templo, "tolos": tolos, "jardin": jardin, "huerto": huerto, "gimnasio": gimnasio, "caballos": caballos, "cuartel": cuartel,
         "cuartel-patio": cuartel_patio, "casonas": casonas, "plaza": plaza, "estanque": estanque, "bosquete": bosquete,
         "mercado": mercado, "parque": parque, "teatro": teatro}
