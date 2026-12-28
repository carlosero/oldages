"""Las pinturas de las paredes de Akrotiri, dibujadas de nuevo y simplificadas. No copian ninguna foto.

    .venv/bin/python -I blender/santorini/frescos.py

Cada pared se pinta con sus medidas reales y en metros. Todas caben en una sola imagen, `data/santorini/frescos.png`, y
`frescos.json` dice en qué parte está cada una. Qué hay en cada pared y dónde estaba lo cuenta Doumas 2016 [D16].
Las personas van siempre vestidas, también donde el original no.
"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]

from comun.place import DATA
from comun.textures import cloud, smoothstep

SIZE = 2048
FINE = 3  # se dibuja tres veces más grande y se reduce, para que los bordes salgan limpios

PLASTER = (238, 229, 208)
INK = (46, 38, 38)
RED = (164, 66, 44)
BROWN = (128, 70, 48)
OCHRE = (222, 172, 84)
STRAW = (236, 206, 140)
BLUE = (74, 112, 156)
SKY = (140, 170, 192)
DEEP = (44, 66, 104)
GREEN = (118, 134, 98)
SKIN = (168, 86, 56)  # los hombres se pintaban de rojo, y las mujeres, de blanco
PALE = (246, 236, 216)
LILAC = (150, 92, 138)


def curve(points, rounds=3, closed=False):
    """Redondea una línea quebrada cortándole las esquinas."""
    p = np.asarray(points, float)
    for _ in range(rounds):
        q = np.roll(p, -1, 0) if closed else p[1:]
        a = p if closed else p[:-1]
        cut = np.stack([0.75 * a + 0.25 * q, 0.25 * a + 0.75 * q], 1).reshape(-1, p.shape[1])
        p = cut if closed else np.vstack([p[:1], cut, p[-1:]])
    return p


class Wall:
    """Una pared en blanco de `w` por `h` metros. El cero está abajo a la izquierda, como al mirarla de frente."""

    def __init__(self, w, h, res, color=PLASTER):
        self.w, self.h, self.res, self.k = w, h, res, res * FINE
        self.im = Image.new("RGB", (round(w * self.k), round(h * self.k)), color)
        self.pen = ImageDraw.Draw(self.im)

    def at(self, points):
        return [(x * self.k, (self.h - y) * self.k) for x, y in np.asarray(points, float)[:, :2]]

    def shape(self, points, fill, line=None, wide=0.006, rounds=3):
        q = self.at(curve(points, rounds, True) if rounds else points)
        self.pen.polygon(q, fill=fill)
        if line:
            self.pen.line(q + q[:2], fill=line, width=max(1, round(wide * self.k)), joint="curve")
        return self

    def line(self, points, wide, color, rounds=3):
        q = self.at(curve(points, rounds))
        self.pen.line(q, fill=color, width=max(1, round(wide * self.k)), joint="curve")
        return self

    def limb(self, points, radii, color, line=INK, wide=0.005, rounds=3):
        """Trazo que engorda y adelgaza: brazos, troncos, tallos y peces."""
        p = np.asarray(points, float)
        r = np.broadcast_to(np.asarray(radii, float), len(p))
        q = curve(np.c_[p, r], rounds)
        n = max(2, int(np.linalg.norm(np.diff(q[:, :2], axis=0), axis=1).sum() * self.k / 2))
        t, s = np.linspace(0, 1, n), np.r_[0, np.cumsum(np.linalg.norm(np.diff(q[:, :2], axis=0), axis=1))]
        q = np.c_[[np.interp(t * s[-1], s, q[:, j]) for j in range(3)]].T
        for grow, tone in ((wide, line), (0, color)) if line else ((0, color),):
            for x, y, a in q:
                a = (a + grow) * self.k
                self.pen.ellipse((x * self.k - a, (self.h - y) * self.k - a, x * self.k + a, (self.h - y) * self.k + a), fill=tone)
        return self

    def ball(self, x, y, r, color, line=None, wide=0.005, flat=1.0):
        q = [(x + r * np.cos(a), y + r * flat * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 24, endpoint=False)]
        return self.shape(q, color, line, wide, 0)

    def bands(self, y0, stripes):
        """Rayas a lo largo de la pared, de abajo arriba: `[(alto, color), …]`."""
        for tall, color in stripes:
            self.pen.rectangle((0, (self.h - y0 - tall) * self.k, self.im.width, (self.h - y0) * self.k), fill=color)
            y0 += tall
        return self

    def rocks(self, top, tones, seed, step=0.13, line=INK, wide=0.0055, rough=0.10, low=0.0):
        """Rocas de colores con vetas onduladas. `top` da su altura en metros en varios puntos a lo largo de la pared."""
        w, h = self.im.size
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        side, n = round(4.2 * self.k), max(w, h)  # el ruido mide siempre 4,2 metros
        noise = [np.tile(np.asarray(Image.fromarray(cloud(seed + i, 512, 90, 2.2)).resize((side, side), Image.BICUBIC)), (n // side + 1,) * 2)[:h, :w] for i in range(3)]
        xm, ym = x / self.k + rough * noise[0], self.h - y / self.k + rough * noise[1]
        crest = np.interp(xm, np.linspace(0, self.w, len(top)), top)
        depth = (crest - ym) / step
        veins = depth + 0.9 * noise[2]
        band = np.floor(veins).astype(int)
        tone = np.array(tones, np.float32)[(band * 7 + 3 * np.floor(1.3 * noise[2] + 2).astype(int)) % len(tones)]
        tone *= (1 + 0.06 * noise[1])[..., None]
        px = np.hypot(*np.gradient(veins)) + 1e-6
        near = np.abs(veins - np.round(veins)) / px
        seam = np.clip(1.4 - near / (wide * self.k * 0.5), 0, 1)
        edge = np.clip(1.4 - np.abs(depth) / (np.hypot(*np.gradient(depth)) + 1e-6) / (wide * self.k * 0.7), 0, 1)
        inside = (depth > 0) & (ym > low)
        a = np.asarray(self.im, np.float32)
        full = tone * (1 - 0.75 * seam)[..., None] + np.array(line, np.float32) * (0.75 * seam)[..., None]
        a = np.where(inside[..., None], full, a)
        a = a * (1 - edge * (ym > low))[..., None] + np.array(line, np.float32) * (edge * (ym > low))[..., None]
        self.im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        self.pen = ImageDraw.Draw(self.im)
        return self

    def done(self, seed=0, wear=1.0):
        """Reduce y envejece: color algo comido, manchas suaves y grietas finas."""
        out = np.asarray(self.im.resize((round(self.w * self.res), round(self.h * self.res)), Image.LANCZOS), np.float32) / 255
        h, w = out.shape[:2]
        n = 1024
        tile = lambda s, scale, slope=1.8: np.tile(cloud(s, n, scale, slope), (h // n + 1, w // n + 1))[:h, :w]  # noqa: E731
        base = np.array(PLASTER, np.float32) / 255
        fade = wear * np.clip(0.10 + 0.12 * tile(200 + seed, 120) + 0.10 * tile(201 + seed, 9, 1.2), 0, 0.5)
        out = out * (1 - fade)[..., None] + base * fade[..., None]
        crack = np.abs(tile(202 + seed, 260, 2.0) - 0.15)
        crack = np.clip(1 - crack / (np.hypot(*np.gradient(tile(202 + seed, 260, 2.0))) + 1e-6) / 0.75, 0, 1) * smoothstep(0.1, 0.7, tile(203 + seed, 200))
        out *= (1 - 0.35 * wear * crack)[..., None]
        out *= (1 + 0.05 * tile(204 + seed, 300, 2.0) + 0.03 * tile(205 + seed, 3, 0.6))[..., None]
        return out


# --- La Casa Oeste -----------------------------------------------------------------------------------
def fish(w, x, y, long, a, color=BLUE):
    """Un pez colgado: lomo azul, vientre claro y cola."""
    c, s = np.cos(a), np.sin(a)
    q = lambda u, v: (x + long * (u * c - v * s), y + long * (u * s + v * c))  # noqa: E731
    w.shape([q(0.92, 0), q(1.12, 0.13), q(1.05, 0), q(1.12, -0.13)], color, INK, 0.003, 1)
    w.limb([q(0.02, 0), q(0.3, 0), q(0.65, 0), q(0.95, 0)], [0.05 * long, 0.13 * long, 0.10 * long, 0.03 * long], color, INK, 0.003)
    w.limb([q(0.15, -0.055), q(0.45, -0.06), q(0.8, -0.03)], [0.03 * long, 0.055 * long, 0.02 * long], STRAW, None)
    w.ball(*q(0.09, 0.03), 0.018 * long + 0.002, PALE, INK, 0.002)


def fisher(way):
    """Pescador muy simplificado, con falda corta: lo que manda son las ristras de peces."""
    w = Wall(0.74, 1.32, 300)
    w.bands(0, [(0.10, (206, 186, 150)), (0.012, INK)])
    m = lambda q: [(0.37 + way * (x - 0.37), y) for x, y in q]  # noqa: E731
    for hand, count in ((0.13, 5), (0.63, 6)):
        w.line(m([(hand, 0.90), (hand, 0.86), (hand + 0.005, 0.80)]), 0.008, STRAW)
        for i in range(count):
            x = hand + (i - (count - 1) / 2) * 0.030
            fish(w, *m([(x * 0.4 + hand * 0.6, 0.84)])[0], 0.33 + 0.02 * (i % 2), -np.pi / 2 + way * (i - (count - 1) / 2) * 0.13, BLUE if i % 3 else DEEP)
    w.limb(m([(0.36, 0.56), (0.33, 0.36), (0.31, 0.13)]), [0.055, 0.040, 0.024], SKIN)
    w.limb(m([(0.41, 0.56), (0.46, 0.36), (0.50, 0.14)]), [0.055, 0.040, 0.024], SKIN)
    w.limb(m([(0.30, 0.12), (0.25, 0.115)]), 0.018, SKIN).limb(m([(0.50, 0.12), (0.45, 0.115)]), 0.018, SKIN)
    w.shape(m([(0.31, 0.93), (0.46, 0.93), (0.455, 0.72), (0.32, 0.72)]), SKIN, INK, 0.005, 2)
    w.shape(m([(0.315, 0.74), (0.46, 0.74), (0.52, 0.47), (0.27, 0.47)]), PALE, INK, 0.006, 1)
    for t in (0.0, 0.33, 0.66, 1.0):
        w.line(m([(0.32 + 0.135 * t, 0.73), (0.285 + 0.215 * t, 0.485)]), 0.004, BLUE)
    w.shape(m([(0.315, 0.755), (0.46, 0.755), (0.462, 0.715), (0.313, 0.715)]), RED, INK, 0.004, 1)
    w.limb(m([(0.33, 0.90), (0.21, 0.87), (0.13, 0.93)]), [0.030, 0.024, 0.018], SKIN)
    w.limb(m([(0.45, 0.90), (0.57, 0.87), (0.63, 0.93)]), [0.030, 0.024, 0.018], SKIN)
    w.limb(m([(0.385, 0.94), (0.385, 1.0)]), 0.026, SKIN)
    w.shape(m([(0.36, 1.165), (0.43, 1.14), (0.455, 1.06), (0.44, 0.985), (0.40, 0.965), (0.36, 1.02)]), INK, None)
    w.shape(m([(0.305, 1.125), (0.300, 1.085), (0.282, 1.062), (0.300, 1.045), (0.310, 1.005), (0.36, 0.985), (0.395, 1.03), (0.385, 1.13), (0.34, 1.150)]), SKIN, INK, 0.004, 2)
    w.shape(m([(0.300, 1.120), (0.32, 1.165), (0.38, 1.180), (0.44, 1.14), (0.40, 1.085), (0.375, 1.115)]), INK, None, rounds=2)
    w.ball(*m([(0.327, 1.080)])[0], 0.010, PALE, INK, 0.003).ball(*m([(0.325, 1.080)])[0], 0.004, INK)
    return w.done(1 if way > 0 else 2)


def house(w, x, y, wide, floors, seed, tall=0.040):
    """Casa del fresco: pisos de sillares, ventanas y gente en la azotea."""
    rng = np.random.default_rng(seed)
    for i in range(floors):
        tone = (STRAW, SKY, PALE, (206, 150, 96))[rng.integers(4)]
        w.shape([(x, y), (x + wide, y), (x + wide, y + tall), (x, y + tall)], tone, INK, 0.0022, 0)
        for r in range(1, 3):
            w.line([(x, y + tall * r / 3), (x + wide, y + tall * r / 3)], 0.0012, (150, 118, 88), 0)
        for j in range(int(wide / 0.034)):
            u = x + 0.012 + j * 0.034
            w.shape([(u, y + 0.010), (u + 0.014, y + 0.010), (u + 0.014, y + 0.030), (u, y + 0.030)], (RED, DEEP, INK)[rng.integers(3)], INK, 0.0015, 0)
        y += tall
    w.shape([(x - 0.004, y), (x + wide + 0.004, y), (x + wide + 0.004, y + 0.007), (x - 0.004, y + 0.007)], BROWN, INK, 0.0015, 0)
    for u in np.arange(x + 0.010, x + wide - 0.004, 0.017):
        if rng.random() < 0.75:
            w.limb([(u, y + 0.008), (u, y + 0.022)], 0.0042, (PALE, STRAW, SKIN, BLUE)[rng.integers(4)], INK, 0.0012, 0).ball(u, y + 0.031, 0.0046, SKIN, INK, 0.0012)


def ship(w, x, y, long, hull, mark, awning=True, crew=17):
    """Un barco adornado de la procesión: casco de media luna, cabina en la popa, toldo y remeros con pala."""
    q = lambda u, v: (x + long * u, y + long * v)  # noqa: E731
    w.line([q(0.93, 0.115), q(1.05, 0.19), q(1.16, 0.23)], 0.0045, INK)
    for u in (1.06, 1.12):
        w.ball(*q(u, 0.215), 0.0065, OCHRE, INK, 0.0015)
    for i in range(crew):  # remeros inclinados y palas en el agua
        u = 0.20 + 0.62 * i / (crew - 1)
        w.line([q(u + 0.012, 0.075), q(u - 0.006, 0.0), q(u - 0.022, -0.050)], 0.0030, BROWN, 0)
        w.limb([q(u, 0.075), q(u + 0.016, 0.105)], 0.0045, SKIN, None, rounds=0).ball(*q(u + 0.022, 0.121), 0.0042, INK)
    w.shape([q(-0.04, 0.17), q(0.06, 0.055), q(0.28, 0.005), q(0.62, 0.0), q(0.85, 0.045), q(1.02, 0.16), q(0.86, 0.085), q(0.62, 0.060), q(0.30, 0.062), q(0.10, 0.10)], hull, INK, 0.0025, 2)
    for i in range(9):  # animales o olas pintados en el casco
        u = 0.18 + 0.07 * i
        if mark == "ola":
            w.line([q(u, 0.022), q(u + 0.018, 0.045), q(u + 0.036, 0.022)], 0.0025, PALE)
        else:
            w.limb([q(u, 0.032), q(u + 0.030, 0.036)], 0.0045, PALE if mark == "paloma" else OCHRE, None, rounds=0).line([q(u + 0.03, 0.036), q(u + 0.045, 0.048)], 0.0025, PALE if mark == "paloma" else OCHRE, 0)
    w.shape([q(-0.015, 0.125), q(0.075, 0.095), q(0.085, 0.215), q(0.0, 0.235)], OCHRE, INK, 0.0022, 0)  # cabina
    w.line([q(0.02, 0.12), q(0.03, 0.225)], 0.002, RED, 0).line([q(0.05, 0.11), q(0.058, 0.22)], 0.002, RED, 0)
    w.limb([q(0.115, 0.10), q(0.115, 0.17)], 0.0062, PALE, INK, 0.0015, 0).ball(*q(0.115, 0.197), 0.0055, SKIN, INK, 0.0015)
    w.line([q(0.125, 0.16), q(0.10, 0.04), q(0.07, -0.05)], 0.003, BROWN, 0)
    if awning:
        for u in (0.27, 0.45, 0.63):
            w.line([q(u, 0.07), q(u, 0.235)], 0.0026, INK, 0)
        for i in range(7):  # pasajeros sentados bajo el toldo
            u = 0.285 + 0.055 * i
            w.limb([q(u, 0.135), q(u, 0.168)], 0.0068, (PALE, STRAW, BLUE, RED)[i % 4], INK, 0.0013, 0).ball(*q(u, 0.196), 0.0052, SKIN, INK, 0.0013)
        w.shape([q(0.25, 0.225), q(0.65, 0.225), q(0.65, 0.262), q(0.25, 0.262)], (196, 128, 84), INK, 0.002, 0)
    w.line([q(0.45, 0.26), q(0.45, 0.42)], 0.0032, INK, 0)
    for u0, u1 in ((0.45, 0.06), (0.45, 1.02)):  # guirnaldas del palo a los extremos
        line = curve([q(u0, 0.42), q((u0 + u1) / 2, 0.255), q(u1, 0.19)], 3)
        w.line(line, 0.0018, INK, 0)
        for p in line[2:-1:3]:
            w.ball(p[0], p[1] - 0.003, 0.0040, (RED, OCHRE, BLUE)[int(p[0] * 97) % 3])


def dolphin(w, x, y, long, way=1):
    q = lambda u, v: (x + way * long * u, y + long * v)  # noqa: E731
    w.limb([q(0, 0), q(0.25, 0.12), q(0.6, 0.12), q(0.95, -0.05)], [0.02 * long, 0.10 * long, 0.09 * long, 0.02 * long], BLUE, INK, 0.002)
    w.shape([q(0.42, 0.20), q(0.60, 0.34), q(0.62, 0.18)], BLUE, INK, 0.002, 1).shape([q(0.93, -0.04), q(1.12, 0.05), q(1.02, -0.18)], BLUE, INK, 0.002, 1)
    w.line([q(0.05, -0.02), q(0.35, 0.04), q(0.8, 0.0)], 0.02 * long + 0.002, PALE)


def tree(w, x, y, tall):
    w.line([(x, y), (x + 0.004, y + tall * 0.6)], 0.0035, BROWN)
    for i in range(5):
        a = np.pi * (0.1 + 0.2 * i)
        w.limb([(x + 0.004, y + tall * 0.55), (x + 0.004 + 0.4 * tall * np.cos(a), y + tall * 0.65 + 0.3 * tall * np.sin(a))], [0.006, 0.010], GREEN, None, rounds=0)


def fleet():
    """Friso del sur: barcos adornados que van de un puerto a otro [D16]."""
    w = Wall(3.9, 0.43, 480, (233, 226, 208))
    # Tierra de salida, a la izquierda, con su pueblo, un río y un león que corre tras unos ciervos.
    w.rocks([0.34, 0.37, 0.33, 0.20, 0.10, -0.1, -0.1, -0.1, -0.1, -0.1, -0.1, -0.1, -0.1, -0.1, -0.1, -0.1, -0.1, -0.1, -0.1, -0.1], [(214, 164, 104), (196, 122, 82), STRAW, SKY], 31, 0.055, wide=0.003, rough=0.03)
    for x, y, a, f, s in ((0.04, 0.10, 0.12, 2, 1), (0.17, 0.10, 0.13, 3, 2), (0.31, 0.09, 0.12, 2, 3), (0.44, 0.07, 0.11, 1, 4)):
        house(w, x, y, a, f, s)
    for i in range(3):
        w.limb([(0.10 + 0.13 * i, 0.345), (0.15 + 0.13 * i, 0.350)], 0.008, OCHRE if i == 0 else BROWN, INK, 0.0016, 0)
        for u in (0.10, 0.15):
            w.line([(u + 0.13 * i, 0.342), (u - 0.008 + 0.13 * i, 0.322)], 0.003, BROWN, 0)
        w.ball(0.162 + 0.13 * i, 0.358, 0.007, OCHRE if i == 0 else BROWN, INK, 0.0016)
    for x, y in ((0.05, 0.335), (0.55, 0.20), (0.60, 0.14)):
        tree(w, x, y, 0.075)
    # Tierra de llegada, a la derecha: la ciudad grande, con barcas en la orilla y una loma alta detrás.
    w.rocks([-0.1] * 15 + [0.05, 0.26, 0.38, 0.30, 0.36], [(214, 164, 104), (196, 122, 82), SKY, STRAW], 35, 0.055, wide=0.003, rough=0.03)
    for x, y, a, f, s in ((3.17, 0.07, 0.11, 2, 11), (3.29, 0.08, 0.13, 3, 12), (3.43, 0.08, 0.12, 4, 13), (3.56, 0.08, 0.14, 3, 14), (3.71, 0.09, 0.13, 4, 15), (3.40, 0.29, 0.07, 1, 16)):
        house(w, x, y, a, f, s)
    for i, (x, y, hull, mark, awn) in enumerate(((0.66, 0.235, BLUE, "paloma", True), (1.30, 0.255, (206, 128, 84), "leon", True), (1.95, 0.245, BLUE, "leon", True), (2.58, 0.250, STRAW, "ola", True),
                                                 (0.74, 0.050, (206, 128, 84), "ola", True), (1.40, 0.062, BLUE, "paloma", True), (2.08, 0.050, (150, 170, 176), "leon", True))):
        ship(w, x, y, 0.47, hull, mark, awn)
    # El barco pequeño que navega a vela.
    w.shape([(2.80, 0.085), (2.86, 0.06), (3.00, 0.06), (3.07, 0.09), (3.00, 0.078), (2.87, 0.078)], RED, INK, 0.0025, 2)
    w.line([(2.935, 0.075), (2.935, 0.215)], 0.004, INK, 0).shape([(2.86, 0.12), (3.01, 0.12), (3.02, 0.205), (2.85, 0.205)], PALE, INK, 0.0025, 1)
    for x, y, d in ((1.18, 0.205, 1), (1.86, 0.165, -1), (2.52, 0.195, 1), (0.70, 0.185, -1), (2.62, 0.045, 1), (1.24, 0.035, 1), (1.98, 0.02, -1), (2.70, 0.17, -1)):
        dolphin(w, x, y, 0.10, d)
    w.bands(0, [(0.010, DEEP), (0.006, OCHRE)]).bands(0.412, [(0.006, OCHRE), (0.012, DEEP)])
    return w.done(3, 0.5)


def warriors():
    """Friso del norte: guerreros con casco y escudo grande, mujeres con cántaros y un rebaño [D16]."""
    w = Wall(3.9, 0.43, 264, (233, 226, 208))
    w.rocks([0.20, 0.27, 0.30, 0.24, 0.29, 0.31, 0.26, 0.30, 0.24, 0.27, 0.20, 0.12, 0.05, 0.10, 0.22, 0.28, 0.25], [(222, 184, 122), STRAW, (206, 146, 98), SKY], 41, 0.07, wide=0.003, rough=0.03)
    for i in range(9):
        x = 0.25 + 0.15 * i
        w.line([(x + 0.055, 0.05), (x + 0.075, 0.30)], 0.004, BROWN, 0)
        w.line([(x - 0.01, 0.05), (x - 0.008, 0.10)], 0.012, SKIN, 0).line([(x + 0.02, 0.05), (x + 0.012, 0.10)], 0.012, SKIN, 0)
        w.shape([(x - 0.045, 0.085), (x + 0.045, 0.085), (x + 0.045, 0.21), (x - 0.045, 0.21)], (206, 128, 84) if i % 2 else STRAW, INK, 0.003, 1)
        for u, v in ((-0.02, 0.12), (0.02, 0.15), (-0.015, 0.185)):
            w.ball(x + u, v, 0.009, BROWN)
        w.ball(x, 0.232, 0.013, SKIN, INK, 0.002).shape([(x - 0.017, 0.236), (x + 0.017, 0.236), (x + 0.006, 0.272), (x - 0.006, 0.272)], PALE, INK, 0.002, 1)
    for i in range(3):
        x = 1.85 + 0.13 * i
        w.shape([(x - 0.022, 0.20), (x + 0.022, 0.20), (x + 0.012, 0.275), (x - 0.012, 0.275)], (BLUE, RED, OCHRE)[i], INK, 0.0025, 1)
        w.ball(x, 0.292, 0.011, PALE, INK, 0.002).ball(x, 0.318, 0.014, OCHRE, INK, 0.002, 1.2)
    for i in range(9):
        x, y = 2.35 + 0.085 * (i % 5) + 0.03 * (i // 5), 0.235 + 0.06 * (i // 5)
        w.limb([(x - 0.018, y), (x + 0.018, y)], 0.013, (PALE, BROWN, STRAW)[i % 3], INK, 0.002, 0).ball(x + 0.032, y + 0.010, 0.008, BROWN, INK, 0.002)
        for u in (-0.016, 0.016):
            w.line([(x + u, y - 0.01), (x + u, y - 0.032)], 0.004, INK, 0)
    house(w, 3.32, 0.12, 0.16, 2, 21), house(w, 3.52, 0.10, 0.20, 3, 22)
    ship(w, 2.72, 0.045, 0.42, BLUE, "ola", False, 11)
    w.bands(0, [(0.010, DEEP), (0.006, OCHRE)]).bands(0.412, [(0.006, OCHRE), (0.012, DEEP)])
    return w.done(4, 0.5)


def river():
    """Friso del este: un río entre palmeras y juncos, con patos, un gato montés y un grifo [D16]."""
    # Mide 3,7 por 0,20 metros. Se dibuja a otra escala, 2,15 veces mayor.
    w = Wall(7.96, 0.43, 123, (236, 224, 196))
    path = [(0, 0.20), (0.45, 0.13), (0.9, 0.24), (1.4, 0.15), (1.9, 0.22), (2.4, 0.13), (2.9, 0.23), (3.35, 0.16), (3.85, 0.22), (4.3, 0.14), (4.8, 0.24), (5.35, 0.15), (5.9, 0.21), (6.35, 0.13), (6.9, 0.23), (7.45, 0.15), (7.96, 0.21)]
    for wide, color in ((0.125, INK), (0.118, OCHRE), (0.090, INK), (0.084, BLUE)):
        w.line(path, wide, color, 4)
    for i in range(56):
        x = 0.08 + 0.14 * i
        y = np.interp(x, *curve(path, 4).T)
        w.line([(x, y - 0.015), (x + 0.03, y - 0.008), (x + 0.06, y - 0.016)], 0.0035, SKY)
        if i % 2 == 0:
            up = 1 if i % 4 else -1
            base = y + up * 0.066
            w.line([(x, base), (x, base + 0.06)], 0.006, BROWN)
            for a in np.linspace(0.15, np.pi - 0.15, 7):
                w.line([(x, base + 0.06), (x + 0.035 * np.cos(a), base + 0.065 + 0.03 * np.sin(a)), (x + 0.062 * np.cos(a), base + 0.052 + 0.012 * np.sin(a))], 0.0055, (92, 116, 132) if i % 3 else GREEN)
    for x, y, tone in ((0.62, 0.34, BLUE), (2.18, 0.33, BLUE), (1.12, 0.05, BROWN), (3.72, 0.34, BLUE), (4.55, 0.05, BROWN), (5.6, 0.34, BLUE), (6.62, 0.05, BLUE), (7.42, 0.34, BROWN)):
        w.limb([(x, y), (x + 0.045, y + 0.004)], [0.015, 0.011], tone, INK, 0.002).ball(x + 0.066, y + 0.017, 0.009, tone, INK, 0.002)
        w.shape([(x + 0.005, y + 0.005), (x - 0.03, y + 0.06), (x + 0.035, y + 0.014)], SKY, INK, 0.002, 1)
    for s in (0.0, 4.9):  # un gato montés que persigue a los patos
        w.limb([(1.62 + s, 0.335), (1.70 + s, 0.345), (1.77 + s, 0.335)], [0.013, 0.017, 0.014], OCHRE, INK, 0.0022).ball(1.795 + s, 0.352, 0.014, OCHRE, INK, 0.0022)
        w.line([(1.61 + s, 0.34), (1.57 + s, 0.37), (1.54 + s, 0.35)], 0.006, OCHRE)
    w.limb([(2.98, 0.35), (3.07, 0.36), (3.15, 0.35)], [0.014, 0.017, 0.015], STRAW, INK, 0.0022).shape([(3.02, 0.37), (3.0, 0.415), (3.12, 0.375)], BLUE, INK, 0.0022, 1).ball(3.175, 0.375, 0.013, PALE, INK, 0.0022)
    w.bands(0, [(0.010, DEEP), (0.006, OCHRE)]).bands(0.412, [(0.006, OCHRE), (0.012, DEEP)])
    return w.done(5, 0.5)


def marble():
    """Zócalo que imita losas de mármol, bajo las ventanas de la sala 5 [D16]."""
    w = Wall(1.6, 0.75, 220, (232, 220, 196))
    for i, tone in enumerate(((206, 176, 132), (170, 176, 176), (222, 198, 160), (190, 128, 92))):
        x = 0.4 * i
        w.shape([(x + 0.012, 0.05), (x + 0.388, 0.05), (x + 0.388, 0.68), (x + 0.012, 0.68)], tone, None, 0, 0)
        rng = np.random.default_rng(60 + i)
        for j in range(8):
            u = x + 0.03 + 0.045 * j
            line = [(np.clip(u + 0.10 * t + 0.03 * np.sin(5 * t + j) + rng.normal(0, 0.006), x + 0.014, x + 0.386), 0.055 + 0.62 * t) for t in np.linspace(0, 1, 9)]
            w.line(line, 0.008, (PALE, BROWN, (120, 128, 132))[j % 3])
        w.line([(x, 0.0), (x, 0.75)], 0.012, BROWN, 0)
    w.bands(0, [(0.05, RED), (0.008, INK)]).bands(0.68, [(0.008, INK), (0.062, OCHRE)])
    return w.done(6)


# --- La Primavera -----------------------------------------------------------------------------------
def lily(w, x, y, tall, lean, seed):
    """Mata de tres lirios rojos."""
    rng = np.random.default_rng(seed)
    for i in range(3):
        a = lean + (i - 1) * 0.30
        tip = (x + tall * np.sin(a), y + tall * np.cos(a) * (1 if i == 1 else 0.82))
        w.line([(x, y), (x + 0.45 * (tip[0] - x) - 0.012 * (i - 1), y + 0.55 * (tip[1] - y)), tip], 0.011, (196, 168, 84))
        for j in range(3):
            u = 0.30 + 0.2 * j
            b = (x + u * (tip[0] - x), y + u * (tip[1] - y))
            w.line([b, (b[0] + 0.035 * (-1) ** j, b[1] + 0.030)], 0.007, (176, 150, 78))
        for d in (-0.75, -0.25, 0.25, 0.75):  # pétalos
            c = a * 0.5 + d
            q = (tip[0] + 0.062 * np.sin(c), tip[1] + 0.062 * np.cos(c))
            w.limb([tip, ((tip[0] + q[0]) / 2, (tip[1] + q[1]) / 2 + 0.004), q], [0.008, 0.013, 0.004], (186, 58, 44), BROWN, 0.0025)
        for d in (-0.35, 0.0, 0.35):
            w.line([tip, (tip[0] + 0.078 * np.sin(a * 0.5 + d), tip[1] + 0.078 * np.cos(a * 0.5 + d))], 0.0035, OCHRE, 0)
    for s in (-1, 1):
        w.shape([(x, y - 0.01), (x + 0.045 * s, y + 0.05), (x + 0.085 * s, y + 0.045 + 0.01 * rng.random()), (x + 0.04 * s, y + 0.015)], (150, 142, 84), BROWN, 0.0025)


def swallow(w, x, y, s, a=0.0, way=1):
    c, k = np.cos(a), np.sin(a)
    q = lambda u, v: (x + s * way * (u * c - v * k), y + s * (u * k + v * c))  # noqa: E731
    w.shape([q(-0.10, 0.0), q(-0.62, 0.16), q(-0.30, 0.0), q(-0.60, -0.12)], INK, None)
    w.shape([q(0.10, 0.05), q(-0.12, 0.42), q(-0.42, 0.60), q(-0.22, 0.22), q(-0.12, 0.02)], (58, 62, 84), INK, 0.003, 2)
    w.shape([q(0.10, -0.04), q(-0.02, -0.34), q(-0.28, -0.52), q(-0.18, -0.18), q(-0.10, -0.03)], (58, 62, 84), INK, 0.003, 2)
    w.limb([q(-0.22, 0.0), q(0.0, 0.0), q(0.22, 0.03)], [0.025 * s, 0.075 * s, 0.055 * s], INK, None)
    w.limb([q(-0.12, -0.035), q(0.10, -0.03)], [0.02 * s, 0.042 * s], PALE, None)
    w.ball(*q(0.25, 0.0), 0.030 * s, RED).line([q(0.28, 0.03), q(0.36, 0.02)], 0.012 * s + 0.002, INK, 0)


def spring(width, seed, top, lilies, birds):
    """Rocas de colores, matas de lirios y golondrinas, bajo unas rayas [D16]."""
    w = Wall(width, 2.2, 190, (240, 230, 206))
    w.rocks(top, [(196, 96, 66), (226, 178, 98), (150, 168, 166), (206, 128, 86), (236, 208, 150), (118, 140, 152)], seed, 0.15, wide=0.009, rough=0.13)
    w.bands(0, [(0.16, (170, 78, 54)), (0.014, INK)])
    for i, (x, y, tall, lean) in enumerate(lilies):
        lily(w, x, y, tall, lean, seed * 10 + i)
    for x, y, s, a, way in birds:
        swallow(w, x, y, s, a, way)
    w.bands(1.98, [(0.018, INK), (0.045, OCHRE), (0.014, INK), (0.060, RED), (0.014, INK), (0.069, (228, 208, 168))])
    return w.done(seed)


def springs():
    long = spring(4.0, 71, [0.5, 1.0, 1.18, 0.7, 0.42, 0.95, 1.28, 0.9, 0.45, 0.8, 1.1, 1.0, 0.5],
                  [(0.28, 0.82, 0.42, -0.1), (0.70, 1.12, 0.38, 0.12), (1.18, 0.52, 0.44, 0.0), (1.72, 1.05, 0.40, -0.15), (2.06, 1.20, 0.38, 0.12), (2.55, 0.58, 0.44, 0.1), (3.02, 0.88, 0.40, -0.1), (3.42, 1.06, 0.40, 0.08), (3.82, 0.62, 0.40, 0.0)],
                  [(1.36, 1.55, 0.30, 0.5, 1), (1.62, 1.72, 0.30, 0.25, -1), (2.66, 1.52, 0.30, -0.4, 1), (3.24, 1.74, 0.28, 0.2, -1)])
    left = spring(2.35, 73, [0.6, 1.02, 1.12, 0.6, 0.45, 0.9, 0.7], [(0.30, 0.86, 0.42, -0.08), (0.80, 1.02, 0.40, 0.12), (1.36, 0.50, 0.46, 0.0), (1.98, 0.84, 0.42, 0.08)], [(1.22, 1.62, 0.30, 0.35, 1), (1.88, 1.66, 0.28, 0.1, -1)])
    right = spring(2.35, 75, [0.7, 0.45, 0.85, 1.16, 0.95, 0.5, 0.8], [(0.36, 0.62, 0.44, 0.05), (0.94, 0.94, 0.42, -0.12), (1.42, 1.08, 0.38, 0.1), (2.02, 0.62, 0.44, 0.0)], [(0.62, 1.60, 0.30, -0.3, 1)])
    return {"primavera-larga": long, "primavera-a": left, "primavera-b": right}


# --- Los monos azules -------------------------------------------------------------------------------
def monkey(w, pose, scale=1.0, at=(0, 0), way=1, tone=BLUE):
    """Mono azul de cara clara. `pose` da la línea del cuerpo, de los brazos, de las piernas y de la cola."""
    m = lambda q: [(at[0] + way * scale * x, at[1] + scale * y) for x, y in q]  # noqa: E731
    dark = tuple(int(c * 0.78) for c in tone)
    w.line(m(pose["cola"]), 0.026 * scale, INK).line(m(pose["cola"]), 0.018 * scale, tone)
    for far in ("brazo2", "pierna2"):
        w.limb(m(pose[far]), np.linspace(0.040, 0.020, len(pose[far])) * scale, dark, INK, 0.004)
    w.limb(m(pose["cuerpo"]), np.array([0.075, 0.085, 0.080, 0.055])[: len(pose["cuerpo"])] * scale, tone, INK, 0.0045)
    low = np.array(pose["cuerpo"], float)
    side = np.gradient(low, axis=0)
    side = np.c_[side[:, 1], -side[:, 0]] / np.linalg.norm(side, axis=1, keepdims=True)
    w.limb(m(low[1:] + 0.040 * side[1:]), np.array([0.020, 0.030, 0.012])[: len(low) - 1] * scale, SKY, None)
    for near in ("pierna", "brazo"):
        w.limb(m(pose[near]), np.linspace(0.048, 0.021, len(pose[near])) * scale, tone, INK, 0.004)
    hx, hy = pose["cuerpo"][-1]
    dx, dy = pose.get("mira", (0.08, 0.03))
    x, y = m([(hx + dx * 0.7, hy + 0.05 + dy)])[0]
    w.ball(x - way * 0.035 * scale, y + 0.05 * scale, 0.022 * scale, tone, INK, 0.004)
    w.ball(x, y, 0.066 * scale, tone, INK, 0.0045).ball(x + way * 0.030 * scale, y - 0.014 * scale, 0.043 * scale, (236, 214, 176), INK, 0.0035)
    w.ball(x + way * 0.030 * scale, y + 0.008 * scale, 0.0125 * scale, PALE, INK, 0.0035).ball(x + way * 0.033 * scale, y + 0.008 * scale, 0.005 * scale, INK)
    w.line([(x + way * 0.045 * scale, y - 0.034 * scale), (x + way * 0.068 * scale, y - 0.030 * scale)], 0.005 * scale, RED, 0)


CLIMB = {"cuerpo": [(0, 0), (0.07, 0.16), (0.18, 0.30), (0.27, 0.40)], "brazo": [(0.24, 0.36), (0.36, 0.40), (0.42, 0.56)], "brazo2": [(0.22, 0.34), (0.38, 0.30), (0.48, 0.38)],
         "pierna": [(0.0, 0.0), (0.12, -0.06), (0.10, -0.24)], "pierna2": [(0.0, 0.0), (-0.06, -0.14), (-0.13, -0.26)], "cola": [(-0.03, 0.02), (-0.18, 0.08), (-0.22, 0.30), (-0.10, 0.42), (-0.16, 0.54)]}
WALK = {"cuerpo": [(0, 0), (0.14, 0.06), (0.30, 0.07), (0.42, 0.10)], "brazo": [(0.38, 0.06), (0.44, -0.08), (0.54, -0.18)], "brazo2": [(0.36, 0.05), (0.36, -0.10), (0.30, -0.20)],
        "pierna": [(0.02, -0.01), (0.09, -0.11), (0.03, -0.22)], "pierna2": [(0.0, 0.0), (-0.08, -0.10), (-0.14, -0.20)], "cola": [(-0.03, 0.03), (-0.16, 0.14), (-0.13, 0.34), (-0.26, 0.42)], "mira": (0.10, 0.01)}
LEAP = {"cuerpo": [(0, 0), (0.12, 0.10), (0.26, 0.17), (0.38, 0.22)], "brazo": [(0.34, 0.19), (0.48, 0.26), (0.62, 0.24)], "brazo2": [(0.33, 0.18), (0.46, 0.12), (0.58, 0.08)],
        "pierna": [(0.0, 0.0), (-0.08, -0.12), (-0.20, -0.15)], "pierna2": [(0.0, 0.0), (-0.13, -0.03), (-0.26, -0.02)], "cola": [(-0.03, 0.03), (-0.20, 0.16), (-0.34, 0.12), (-0.44, 0.24)], "mira": (0.09, 0.02)}


def monkeys(width, seed, top, apes):
    w = Wall(width, 2.2, 190, (240, 228, 202))
    w.rocks(top, [(176, 84, 58), (206, 124, 82), (226, 178, 106), (150, 70, 52), (214, 156, 110)], seed, 0.17, wide=0.009, rough=0.14)
    for i, tone in enumerate((DEEP, SKY, BLUE, SKY)):  # agua al pie, en bandas onduladas
        w.line([(x, 0.05 + 0.055 * i + 0.022 * np.sin(5.2 * x + i)) for x in np.linspace(-0.1, width + 0.1, 24)], 0.05, tone)
    rng = np.random.default_rng(seed)
    for x in np.linspace(0.2, width - 0.2, 6):  # matas de azafrán y hierba entre las rocas
        y = np.interp(x, np.linspace(0, width, len(top)), top) + rng.uniform(-0.05, 0.02)
        for a in np.linspace(-0.8, 0.8, 6):
            w.line([(x, y), (x + 0.12 * np.sin(a), y + 0.14 * np.cos(a))], 0.007, GREEN, 0)
    for pose, scale, at, way in apes:
        monkey(w, pose, scale, at, way)
    w.bands(2.02, [(0.014, INK), (0.045, OCHRE), (0.014, INK), (0.055, BROWN), (0.052, (226, 206, 166))])
    return w.done(seed)


# --- Xeste 3: las recolectoras de azafrán -------------------------------------------------------------
def crocus(w, x, y, s=1.0):
    for a in (-0.75, -0.4, 0.0, 0.4, 0.75):
        w.line([(x, y), (x + 0.05 * s * np.sin(a), y + 0.06 * s * np.cos(a)), (x + 0.10 * s * np.sin(a), y + 0.085 * s * np.cos(a))], 0.006 * s, GREEN)
    for a in (-0.35, 0.0, 0.35):
        tip = (x + 0.10 * s * np.sin(a), y + 0.13 * s * np.cos(a))
        w.line([(x, y), tip], 0.004, GREEN, 0)
        w.limb([(tip[0], tip[1] - 0.008 * s), (tip[0], tip[1] + 0.016 * s)], [0.006 * s, 0.013 * s], LILAC, None, rounds=0).line([(tip[0], tip[1] + 0.01 * s), (tip[0], tip[1] + 0.040 * s)], 0.004, (206, 74, 40), 0)


def woman(w, x, y, tall, way=1, dress=BLUE, skirt=(OCHRE, PALE, RED), arm=((0.10, 0.60), (0.26, 0.52)), arm2=((0.08, 0.62), (0.20, 0.70)), bend=0.0, seated=False):
    """Mujer con vestido largo y cerrado hasta el cuello: corpiño con mangas y falda de volantes."""
    m = lambda q: [(x + way * tall * u, y + tall * v) for u, v in q]  # noqa: E731
    b = bend
    lift = -0.14 if seated else 0.0
    if seated:
        w.shape(m([(-0.10, 0.44), (0.05, 0.45), (0.30, 0.34), (0.40, 0.0), (0.10, 0.0), (0.05, 0.16), (-0.10, 0.17)]), skirt[0], INK, 0.007, 2)
        for i, t in enumerate((0.03, 0.12, 0.21)):
            w.line(m([(0.095 - 0.02 * i, t + 0.012), (0.24, t - 0.012), (0.385 - 0.030 * i, t + 0.012)]), 0.034, skirt[1 + i % 2]).line(m([(0.095 - 0.02 * i, t + 0.030), (0.24, t + 0.006), (0.385 - 0.030 * i, t + 0.030)]), 0.005, INK)
        w.line(m([(-0.08, 0.20), (0.05, 0.22), (0.13, 0.30)]), 0.026, skirt[2])
    else:
        w.limb(m([(-0.05, 0.012), (0.03, 0.010)]), 0.016 * tall, PALE, INK, 0.004).limb(m([(0.03, 0.012), (0.10, 0.010)]), 0.016 * tall, PALE, INK, 0.004)
        for i in range(5):  # volantes, de abajo arriba
            low, high = 0.025 + 0.105 * i, 0.025 + 0.105 * (i + 1) + 0.02
            wide = lambda v: 0.055 + 0.115 * max(0, 1 - v / 0.57) ** 0.75  # noqa: E731
            lace = [(wide(low) * (1 - 2 * k / 12), low - 0.012 * (k % 2) + 0.012 * abs(k - 6) / 6) for k in range(13)]
            w.shape(m([(-wide(high), high), (wide(high), high), *lace]), skirt[i % 3], INK, 0.006, 0)
            w.line(m([(-wide(low + 0.03), low + 0.045), (0, low + 0.030), (wide(low + 0.03), low + 0.045)]), 0.010, skirt[(i + 1) % 3])
    up = lambda q: [(u + b * max(0, v - 0.5) * 2, v + lift - abs(b) * 0.25 * max(0, v - 0.5)) for u, v in q]  # noqa: E731
    w.limb(m(up([(0.0, 0.74), *arm2])), np.array([0.030, 0.024, 0.014]) * tall, dress, INK, 0.0045)
    w.shape(m(up([(-0.058, 0.55), (0.058, 0.55), (0.072, 0.68), (0.045, 0.775), (-0.045, 0.775), (-0.070, 0.68)])), dress, INK, 0.006, 2)
    w.line(m(up([(-0.058, 0.565), (0.0, 0.558), (0.058, 0.565)])), 0.022, RED).line(m(up([(0.0, 0.57), (0.004, 0.76)])), 0.012, OCHRE)
    w.limb(m(up([(0.0, 0.77), (0.004, 0.81)])), 0.020 * tall, PALE, INK, 0.004)
    w.shape(m(up([(-0.055, 0.90), (-0.02, 0.945), (0.035, 0.93), (0.02, 0.86), (-0.02, 0.80), (-0.075, 0.70), (-0.095, 0.72), (-0.07, 0.82)])), INK, None)  # pelo largo
    w.shape(m(up([(-0.02, 0.905), (0.03, 0.915), (0.050, 0.885), (0.056, 0.868), (0.045, 0.860), (0.040, 0.835), (0.0, 0.825), (-0.025, 0.855)])), PALE, INK, 0.005)
    w.ball(*m(up([(0.024, 0.888)]))[0], 0.0085 * tall, INK).line(m(up([(0.012, 0.902), (0.036, 0.903)])), 0.005, INK, 0)
    w.line(m(up([(-0.045, 0.915), (0.0, 0.925), (0.036, 0.918)])), 0.012, BLUE).ball(*m(up([(-0.018, 0.850)]))[0], 0.012 * tall, OCHRE, INK, 0.003)
    w.limb(m(up([(0.02, 0.74), *arm])), np.array([0.032, 0.025, 0.014]) * tall, dress, INK, 0.0045)
    hand = m(up([arm[-1]]))[0]
    w.ball(hand[0], hand[1], 0.015 * tall, PALE, INK, 0.004)
    for r in (0.785, 0.77):
        w.line(m(up([(-0.03, r), (0.004, r - 0.012), (0.035, r)])), 0.006, (RED, BLUE)[r < 0.78])


def basket(w, x, y, s=1.0):
    w.shape([(x - 0.10 * s, y + 0.15 * s), (x + 0.10 * s, y + 0.15 * s), (x + 0.075 * s, y), (x - 0.075 * s, y)], OCHRE, INK, 0.005, 1)
    for v in (0.05, 0.10):
        w.line([(x - 0.085 * s, y + v * s), (x + 0.085 * s, y + v * s)], 0.006, RED, 0)
    for u in np.linspace(-0.08, 0.08, 7):
        w.ball(x + u * s, y + 0.16 * s, 0.015 * s, LILAC, INK, 0.002)


def griffin(w, x, y, s, way=1):
    m = lambda q: [(x + way * s * u, y + s * v) for u, v in q]  # noqa: E731
    w.line(m([(-0.32, 0.30), (-0.46, 0.38), (-0.44, 0.58), (-0.52, 0.64)]), 0.020, STRAW)
    w.limb(m([(-0.26, 0.26), (-0.28, 0.10), (-0.24, 0.02)]), np.array([0.07, 0.035, 0.022]) * s, STRAW, INK, 0.006)
    w.limb(m([(-0.28, 0.30), (-0.05, 0.34), (0.14, 0.46), (0.24, 0.66)]), np.array([0.095, 0.10, 0.09, 0.055]) * s, STRAW, INK, 0.006)
    w.limb(m([(0.10, 0.36), (0.13, 0.18), (0.16, 0.02)]), np.array([0.055, 0.032, 0.024]) * s, STRAW, INK, 0.006)
    w.limb(m([(0.14, 0.44), (0.28, 0.40), (0.34, 0.52)]), np.array([0.05, 0.032, 0.022]) * s, STRAW, INK, 0.006)
    for i in range(7):  # alas azules, abiertas hacia atrás
        a = 1.95 + 0.15 * i
        w.limb(m([(0.10, 0.52), (0.10 + 0.24 * np.cos(a), 0.52 + 0.24 * np.sin(a)), (0.10 + 0.50 * np.cos(a), 0.52 + 0.46 * np.sin(a))]), np.array([0.030, 0.034, 0.012]) * s, (BLUE, SKY, DEEP)[i % 3], INK, 0.004)
    w.shape(m([(0.18, 0.70), (0.24, 0.80), (0.34, 0.78), (0.42, 0.68), (0.36, 0.69), (0.30, 0.64)]), PALE, INK, 0.006)
    w.ball(*m([(0.29, 0.735)])[0], 0.018 * s, OCHRE, INK, 0.005).line(m([(0.24, 0.79), (0.18, 0.90), (0.10, 0.90)]), 0.012, BLUE)


def saffron_north():
    """Muro norte: la mujer sentada en un estrado, con el grifo detrás, y el mono que le ofrece la cosecha [D16]."""
    w = Wall(5.6, 2.3, 175, (243, 234, 212))
    for x in np.arange(0.15, 5.6, 0.34):
        for y in (1.98, 1.55, 1.12):
            if abs(x - 3.6) > 0.75 or y > 1.85:
                crocus(w, x + 0.13 * ((y * 10) % 3 - 1), y, 0.72)
    w.rocks([0.42, 0.62, 0.50, 0.30, 0.26, 0.26, 0.26, 0.26, 0.28, 0.44, 0.56, 0.48], [(206, 128, 86), (226, 178, 106), SKY, (236, 208, 160)], 91, 0.13, wide=0.007, rough=0.07)
    w.bands(0, [(0.15, (170, 78, 54)), (0.014, INK)])
    for i, tall in enumerate((0.0, 0.17, 0.34)):  # estrado de tres peldaños
        w.shape([(2.55 + 0.22 * i, 0.16 + tall), (4.75 - 0.18 * i, 0.16 + tall), (4.75 - 0.18 * i, 0.33 + tall), (2.55 + 0.22 * i, 0.33 + tall)], (STRAW, OCHRE, (236, 214, 176))[i], INK, 0.008, 0)
        for x in np.arange(2.62 + 0.22 * i, 4.65 - 0.18 * i, 0.16):
            w.line([(x, 0.18 + tall), (x + 0.05, 0.31 + tall)], 0.007, RED, 0)
    griffin(w, 4.62, 0.46, 1.25, -1)
    for v in (0.66, 0.80):
        w.shape([(3.58, v), (4.06, v), (4.06, v + 0.14), (3.58, v + 0.14)], (BLUE, OCHRE)[v > 0.7], INK, 0.007, 1)
    woman(w, 3.84, 0.70, 1.50, -1, (92, 126, 160), (PALE, RED, OCHRE), ((0.12, 0.60), (0.27, 0.55)), ((0.08, 0.58), (0.18, 0.48)), 0.0, True)
    monkey(w, {"cuerpo": [(0, 0), (0.04, 0.17), (0.10, 0.33), (0.13, 0.45)], "brazo": [(0.12, 0.38), (0.26, 0.36), (0.38, 0.46)], "brazo2": [(0.11, 0.37), (0.24, 0.30), (0.36, 0.38)],
               "pierna": [(0.0, 0.0), (0.12, -0.07), (0.07, -0.25)], "pierna2": [(0.0, 0.0), (-0.02, -0.14), (-0.08, -0.25)], "cola": [(-0.03, 0.02), (-0.20, 0.02), (-0.30, 0.20), (-0.20, 0.36), (-0.28, 0.46)]}, 1.28, (2.78, 0.82), 1)
    basket(w, 2.42, 0.16, 1.5)
    woman(w, 1.86, 0.16, 1.52, 1, OCHRE, (BLUE, PALE, RED), ((0.14, 0.60), (0.28, 0.46)), ((0.12, 0.56), (0.24, 0.42)), 0.24)
    woman(w, 0.72, 0.18, 1.52, 1, (182, 82, 58), (STRAW, BLUE, PALE), ((0.10, 0.56), (0.19, 0.50)), ((-0.08, 0.70), (0.02, 0.92)), 0.05)
    basket(w, 0.98, 1.02, 0.9)
    crocus(w, 5.35, 0.62, 1.3), crocus(w, 5.18, 0.50, 1.1), crocus(w, 0.22, 0.60, 1.3), crocus(w, 1.30, 0.34, 1.2)
    w.bands(2.10, [(0.014, INK), (0.050, BLUE), (0.014, INK), (0.055, OCHRE), (0.067, RED)])
    return w.done(92)


def saffron_east():
    """Muro este: una muchacha y una mujer arrancan flores en las rocas [D16]."""
    w = Wall(4.7, 2.3, 175, (243, 234, 212))
    for x in np.arange(0.2, 4.7, 0.36):
        for y in (1.96, 1.52):
            crocus(w, x + 0.15 * ((y * 10) % 3 - 1), y, 0.72)
    w.rocks([1.05, 1.30, 0.90, 0.38, 0.26, 0.52, 0.95, 1.02, 0.55, 0.28, 0.34, 0.90, 1.35, 1.20], [(206, 128, 86), (226, 178, 106), SKY, (236, 208, 160), (150, 168, 166)], 95, 0.15, wide=0.007, rough=0.10)
    w.bands(0, [(0.15, (170, 78, 54)), (0.014, INK)])
    for x, y in ((0.30, 1.22), (0.62, 1.05), (2.10, 0.92), (2.45, 1.00), (2.70, 0.80), (4.05, 1.22), (4.40, 1.28), (3.75, 0.85)):
        crocus(w, x, y, 1.25)
    woman(w, 1.42, 0.20, 1.50, -1, (92, 126, 160), (OCHRE, PALE, RED), ((0.14, 0.62), (0.31, 0.60)), ((0.10, 0.54), (0.17, 0.46)), 0.26)
    woman(w, 3.24, 0.20, 1.55, 1, OCHRE, (PALE, BLUE, RED), ((0.13, 0.62), (0.28, 0.57)), ((-0.06, 0.66), (-0.12, 0.56)), 0.12)
    basket(w, 1.86, 0.20, 1.2), basket(w, 2.92, 0.98, 0.8)
    w.bands(2.10, [(0.014, INK), (0.050, BLUE), (0.014, INK), (0.055, OCHRE), (0.067, RED)])
    return w.done(96)


# --- Beta y la Casa de las Damas -------------------------------------------------------------------------
def antelopes():
    """Dos antílopes trazados casi solo con línea, sobre blanco y bajo una mancha roja ondulada [D16]."""
    w = Wall(2.5, 2.1, 160, (243, 234, 214))
    w.shape([(-0.2, 2.3), (2.7, 2.3), (2.7, 1.62), (2.2, 1.72), (1.7, 1.58), (1.2, 1.74), (0.7, 1.60), (0.2, 1.72), (-0.2, 1.62)], (176, 78, 54), INK, 0.010)
    for x, y, s in ((0.98, 0.24, 1.0), (1.62, 0.20, 1.06)):
        m = lambda q: [(x + s * u, y + s * v) for u, v in q]  # noqa: E731, B023
        w.shape(m([(-0.55, 0.82), (-0.30, 0.86), (0.05, 0.84), (0.22, 1.00), (0.30, 1.16), (0.40, 1.10), (0.36, 0.86), (0.26, 0.66), (0.0, 0.58), (-0.35, 0.58), (-0.58, 0.62)]), PALE, INK, 0.016)
        for a in ([(-0.52, 0.62), (-0.46, 0.36), (-0.52, 0.0)], [(-0.36, 0.58), (-0.34, 0.32), (-0.36, 0.0)], [(0.02, 0.60), (0.06, 0.32), (0.02, 0.0)], [(0.18, 0.62), (0.20, 0.34), (0.22, 0.0)]):
            w.limb(m(a), np.array([0.040, 0.020, 0.016]) * s, PALE, INK, 0.011)
        w.shape(m([(0.29, 1.12), (0.36, 1.20), (0.46, 1.16), (0.58, 1.02), (0.55, 0.98), (0.43, 1.02), (0.36, 1.04)]), (190, 118, 78), INK, 0.013)
        w.line(m([(0.36, 1.19), (0.34, 1.34), (0.24, 1.44)]), 0.018, INK).line(m([(0.39, 1.19), (0.40, 1.34), (0.32, 1.46)]), 0.018, INK)
        w.ball(*m([(0.42, 1.115)])[0], 0.016, PALE, INK, 0.007).line(m([(-0.56, 0.80), (-0.66, 0.70), (-0.64, 0.55)]), 0.016, INK)
    w.bands(0, [(0.16, (206, 176, 132)), (0.014, INK)])
    return w.done(101)


def papyri():
    """Papiros altos sobre una tierra ondulada [D16]."""
    w = Wall(2.2, 2.1, 160, (238, 230, 208))
    w.rocks([0.30, 0.44, 0.34, 0.46, 0.32], [OCHRE, STRAW, (206, 150, 96)], 105, 0.12, wide=0.008, rough=0.05)
    for x in (0.42, 1.10, 1.78):
        for lean, tall in ((-0.24, 0.98), (0.0, 1.22), (0.24, 1.02)):
            tip = (x + lean, 0.36 + tall)
            w.line([(x, 0.36), (x + lean * 0.35, 0.36 + tall * 0.6), tip], 0.026, BLUE)
            w.shape([(tip[0] - 0.012, tip[1]), (tip[0] - 0.105, tip[1] + 0.17), (tip[0], tip[1] + 0.21), (tip[0] + 0.105, tip[1] + 0.17), (tip[0] + 0.012, tip[1])], (96, 132, 162), INK, 0.008, 2)
            for u in np.linspace(-0.10, 0.10, 6):
                w.ball(tip[0] + u, tip[1] + 0.195 - 1.2 * u * u, 0.015, OCHRE, BROWN, 0.004)
        for a in (-1.0, -0.65, -0.3, 0.3, 0.65, 1.0):
            w.limb([(x, 0.34), (x + 0.16 * np.sin(a), 0.50), (x + 0.34 * np.sin(a), 0.50 + 0.10 * np.cos(a))], [0.022, 0.024, 0.005], (110, 142, 164), INK, 0.005)
    w.bands(1.86, [(0.014, INK), (0.05, BLUE), (0.05, INK), (0.05, RED), (0.076, (226, 212, 180))])
    return w.done(106)


def ladies():
    """Dos mujeres con vestidos largos y cerrados, bajo una red de puntos azules [D16]."""
    w = Wall(3.0, 2.1, 160, (243, 234, 214))
    for i in range(16):
        for j in range(3):
            x, y = 0.1 + 0.2 * i + 0.1 * (j % 2), 1.62 + 0.10 * j
            w.line([(x - 0.1, y - 0.05), (x, y), (x + 0.1, y - 0.05)], 0.009, BLUE).ball(x, y, 0.015, DEEP)
    w.line([(-0.1, 1.55), (0.5, 1.50), (1.0, 1.56), (1.5, 1.50), (2.0, 1.56), (2.5, 1.50), (3.1, 1.55)], 0.022, BLUE)
    woman(w, 0.82, 0.14, 1.42, 1, OCHRE, (PALE, BLUE, RED), ((0.13, 0.62), (0.27, 0.58)), ((0.10, 0.56), (0.20, 0.48)), 0.12)
    woman(w, 2.12, 0.14, 1.42, -1, (182, 82, 58), (STRAW, RED, BLUE), ((0.12, 0.60), (0.24, 0.52)), ((-0.05, 0.64), (-0.09, 0.52)), 0.05)
    w.bands(0, [(0.12, (206, 176, 132)), (0.014, INK)]).bands(1.96, [(0.014, INK), (0.05, OCHRE), (0.076, RED)])
    return w.done(108)


def procession():
    """Hombres que suben la escalera de Xeste 4, casi de tamaño real [D16]. Aquí, con falda o túnica larga."""
    w = Wall(5.2, 1.9, 120, (240, 230, 208))
    w.bands(0, [(0.10, (206, 176, 132)), (0.014, INK)])
    for i in range(6):
        x, tall, robe = 0.48 + 0.86 * i, 1.55, i % 3 == 2
        m = lambda q: [(x + tall * u, 0.10 + tall * v) for u, v in q]  # noqa: E731, B023
        w.limb(m([(0.0, 0.46), (-0.05, 0.25), (-0.11, 0.03)]), np.array([0.050, 0.036, 0.020]) * tall, SKIN, INK, 0.006)
        w.limb(m([(0.01, 0.46), (0.09, 0.27), (0.08, 0.03)]), np.array([0.050, 0.036, 0.020]) * tall, SKIN, INK, 0.006)
        w.limb(m([(0.08, 0.018), (0.14, 0.014)]), 0.014 * tall, SKIN, INK, 0.005).limb(m([(-0.11, 0.018), (-0.05, 0.014)]), 0.014 * tall, SKIN, INK, 0.005)
        w.limb(m([(0.0, 0.76), (-0.08, 0.66), (-0.04, 0.56)]), np.array([0.026, 0.021, 0.013]) * tall, SKIN, INK, 0.005)
        w.shape(m([(-0.075, 0.78), (0.075, 0.78), (0.050, 0.55), (-0.050, 0.55)]), PALE if robe else SKIN, INK, 0.007, 2)
        low = 0.10 if robe else 0.36
        w.shape(m([(-0.055, 0.58), (0.055, 0.58), (0.125, low), (-0.105, low + 0.01)]), PALE if robe else (STRAW, PALE)[i % 2], INK, 0.007, 1)
        w.line(m([(-0.100, low + 0.03), (0.0, low + 0.022), (0.118, low + 0.022)]), 0.022, (BLUE, RED)[i % 2]).line(m([(-0.055, 0.575), (0.055, 0.575)]), 0.034, (RED, BLUE, OCHRE)[i % 3], 0)
        w.limb(m([(0.02, 0.76), (0.10, 0.66), (0.20, 0.71)]), np.array([0.027, 0.022, 0.013]) * tall, SKIN, INK, 0.005)
        w.limb(m([(0.0, 0.79), (0.005, 0.83)]), 0.022 * tall, SKIN, INK, 0.005)
        w.shape(m([(-0.055, 0.93), (-0.01, 0.975), (0.035, 0.955), (0.0, 0.88), (-0.03, 0.80), (-0.075, 0.79)]), INK, None)
        w.shape(m([(-0.012, 0.93), (0.038, 0.945), (0.052, 0.908), (0.064, 0.890), (0.050, 0.880), (0.044, 0.850), (0.005, 0.840), (-0.02, 0.875)]), SKIN, INK, 0.006)
        w.ball(*m([(0.028, 0.912)])[0], 0.009 * tall, PALE, INK, 0.004)
    w.bands(1.76, [(0.014, INK), (0.05, BLUE), (0.076, RED)])
    return w.done(111)


GAP = 4


def place(sizes):
    """Busca sitio para cada pared: la primera esquina libre, probando con las altas, las grandes y las anchas por delante."""
    for key in (lambda q: -q[1][0], lambda q: -q[1][0] * q[1][1], lambda q: -q[1][1]):
        spots = {}
        for name, (h, w) in sorted(sizes.items(), key=key):
            free = [(y, x) for x in {0, *(t[2] for t in spots.values())} for y in {0, *(t[3] for t in spots.values())}
                    if x + w <= SIZE and y + h <= SIZE and all(x >= t[2] or x + w <= t[0] or y >= t[3] or y + h <= t[1] for t in spots.values())]
            if not free:
                break
            y, x = min(free)
            spots[name] = (x, y, x + w, y + h)
        else:
            return spots
    raise SystemExit("No caben todas las paredes: baja la resolución de alguna")


def pack(panels):
    """Junta las paredes en una sola imagen, con un margen del color de su borde."""
    panels = {k: np.pad(a, ((GAP, GAP), (GAP, GAP), (0, 0)), mode="edge") for k, a in panels.items()}
    out, where = np.ones((SIZE, SIZE, 3), np.float32) * np.array(PLASTER) / 255, {}
    for name, (x0, y0, x1, y1) in place({k: a.shape[:2] for k, a in panels.items()}).items():
        out[y0:y1, x0:x1] = panels[name]
        where[name] = [(x0 + GAP) / SIZE, 1 - (y1 - GAP) / SIZE, (x1 - GAP) / SIZE, 1 - (y0 + GAP) / SIZE]
    return out, where


if __name__ == "__main__":
    panels = {"pescador-a": fisher(1), "pescador-b": fisher(-1), "flota": fleet(), "guerreros": warriors(), "rio": river(), "marmol": marble(), **springs(),
              "monos-a": monkeys(3.0, 81, [0.7, 1.05, 1.32, 0.9, 0.55, 0.95, 1.25, 0.8], [(CLIMB, 1.05, (0.42, 0.95), 1), (LEAP, 1.0, (1.42, 1.18), 1), (WALK, 1.0, (0.95, 0.50), 1), (CLIMB, 0.95, (2.72, 0.80), -1)]),
              "monos-b": monkeys(3.1, 85, [0.6, 0.9, 1.3, 1.45, 0.9, 0.6, 0.8, 1.1], [(WALK, 1.0, (0.35, 1.06), 1), (CLIMB, 1.0, (1.30, 0.55), 1), (LEAP, 1.0, (2.72, 1.22), -1), (WALK, 0.95, (2.75, 0.52), -1)]),
              "azafran-norte": saffron_north(), "azafran-este": saffron_east(), "antilopes": antelopes(), "papiros": papyri(), "damas": ladies(), "procesion": procession()}
    for k, a in panels.items():
        print(k, a.shape[1::-1])
    sheet, where = pack(panels)
    DATA.mkdir(parents=True, exist_ok=True)
    Image.fromarray((np.clip(sheet, 0, 1) * 255 + 0.5).astype(np.uint8)).save(DATA / "frescos.png")
    (DATA / "frescos.json").write_text(json.dumps(where, indent=1))
