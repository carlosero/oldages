"""Las figuras grandes de la maqueta: los cinco hermanos, Akúli y Kalí. Se esculpen con campos de distancia y se aligeran.

    .venv/bin/python -I blender/arbol/figuras.py

Miden lo que mediría una persona o un animal de verdad, en metros, y miran hacia +X. `life.py` las lee y `pemon.py` las
agranda. Los hermanos son hombres adultos con taparrabo liso: los relatos no describen cómo visten, y no les ponemos nada más.
"""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from campo import Box, blend, cone, relax, skin  # noqa: E402
from comun import place  # noqa: E402
from vestir import lighten  # noqa: E402

place.choose("pemon")
OUT = place.DATA
SKIN, HAIR, CLOTH, STONE, WOOD, FUR, BELLY, DARK, FRUIT, LID = range(10)  # colores: los pone `life.py`


def vec(*a):
    return np.array(a, float)


class Sculpt:
    """Una figura hecha de bultos fundidos. Cada bulto lleva un color, y cada cara toma el del bulto más cercano."""

    def __init__(self, low, high, step):
        self.box = Box(low, high, step)
        self.X, self.Y, self.Z = np.meshgrid(self.box.x, self.box.y, self.box.z, indexing="ij", sparse=True)
        self.inks = {}

    def _join(self, d, ink, k):
        d = np.broadcast_to(d, self.box.shape).astype(np.float32)
        self.box.field = blend(self.box.field, d, k)
        self.inks[ink] = np.minimum(self.inks[ink], d) if ink in self.inks else d.copy()

    def bone(self, a, b, ra, rb, ink=SKIN, k=0.03):
        self._join(cone(self.X, self.Y, self.Z, vec(*a), vec(*b), ra, rb), ink, k)

    def ball(self, at, size, ink=SKIN, k=0.03, frame=None):
        """Elipsoide. `frame` son sus tres ejes, si va girado."""
        x, y, z = self.X - at[0], self.Y - at[1], self.Z - at[2]
        if frame is not None:
            x, y, z = (f[0] * x + f[1] * y + f[2] * z for f in frame)
        sx, sy, sz = np.broadcast_to(size, 3)
        k0 = np.sqrt((x / sx) ** 2 + (y / sy) ** 2 + (z / sz) ** 2)
        k1 = np.sqrt((x / sx**2) ** 2 + (y / sy**2) ** 2 + (z / sz**2) ** 2)
        self._join(k0 * (k0 - 1) / np.maximum(k1, 1e-6), ink, k)

    def shell(self, clip, thick, ink):
        """Una tela ajustada a lo que ya hay: lo cubre con `thick` metros donde `clip` es negativo."""
        self._join(np.maximum(self.box.field - thick, clip(self.X, self.Y, self.Z)), ink, 0.001)

    def wig(self, at, size, frame, brow, nape):
        """Pelo: un casco abierto por la cara, desde `brow` (adelante, arriba) y hasta `nape` por detrás."""
        q = [self.X - at[0], self.Y - at[1], self.Z - at[2]]
        x, y, z = (f[0] * q[0] + f[1] * q[1] + f[2] * q[2] for f in frame)
        k = np.sqrt((x / size[0]) ** 2 + (y / size[1]) ** 2 + ((z - np.minimum(z, 0) * 0.35) / size[2]) ** 2)
        face = np.minimum(x + 0.012 - brow[0] * np.clip(z / 0.06, 0, 1), brow[1] - z)
        self._join(np.maximum(np.maximum((k - 1) * min(size), face), nape - z), HAIR, 0.001)

    def finish(self, wanted, paint=None, smooth=1):
        """Saca la piel, la aligera y da a cada cara su color. `paint` puede cambiarlos según el sitio."""
        v, f = skin(self.box)
        v = relax(v, f, smooth, 0.4)
        v, f = lighten(v * 1000, f, wanted)
        v = v / 1000
        m = v[f].mean(1)
        names = list(self.inks)
        near = np.stack([self.box.at(m, self.inks[k]) for k in names], 1)
        ink = np.array(names)[near.argmin(1)]
        if paint:
            ink = paint(m, ink)
        return v, f, ink


def elbow(a, b, one, two, pole):
    """Dónde queda el codo (o la rodilla) entre `a` y `b`, con dos huesos de largo `one` y `two`, doblado hacia `pole`."""
    d = b - a
    size = min(np.linalg.norm(d), (one + two) * 0.999)
    d = d / np.linalg.norm(d)
    x = (one**2 - two**2 + size**2) / (2 * size)
    side = pole - d * (pole @ d)
    side = side / np.linalg.norm(side)
    return a + d * x + side * np.sqrt(max(one**2 - x**2, 0))


def turned(v, lean=0.0, twist=0.0):
    """Gira un punto del tronco: primero sobre la vertical y luego hacia delante."""
    a, b = np.radians(twist), np.radians(lean)
    x, y, z = v[0] * np.cos(a) - v[1] * np.sin(a), v[0] * np.sin(a) + v[1] * np.cos(a), v[2]
    return vec(x * np.cos(b) + z * np.sin(b), y, z * np.cos(b) - x * np.sin(b))


def brother(hip, lean, twist, feet, hands, poles=((-0.4, 1, -0.6), (-0.4, -1, -0.6)), look=(0.0, 0.0), build=1.0, axe=None, wanted=3000):
    """Un hombre adulto de 1,7 metros. `feet` y `hands`: izquierda y derecha.

    `axe`: de dónde a dónde va el mango y hacia dónde mira el filo. Si `hands` son números, son metros a lo largo del mango.
    """
    if axe:
        a0, a1, way = (vec(*q) for q in axe)
        d = (a1 - a0) / np.linalg.norm(a1 - a0)
        hands = [a0 + d * h if np.isscalar(h) else vec(*h) for h in hands]
    points = np.array([hip, *feet, *hands, [hip[0], 0, 1.85], *(axe or [])[:2]])
    s = Sculpt(np.minimum(points.min(0) - 0.24, [-0.35, -0.42, -0.03]), points.max(0) + 0.26, 0.0115)
    at = lambda *p: np.array(hip) + turned(vec(*p), lean, twist)  # noqa: E731
    low = lambda *p: np.array(hip) + turned(vec(*p), lean * 0.3, twist * 0.35)  # noqa: E731
    b = build
    # Tronco: caderas, cintura, caja del pecho, pectorales planos, espalda y hombros anchos.
    s.ball(low(0, 0, 0.0), (0.112, 0.158, 0.115), SKIN, 0.05)
    s.ball(at(0.005, 0, 0.17), (0.100, 0.136 * b, 0.15), SKIN, 0.06)
    s.ball(at(0.0, 0, 0.35), (0.120, 0.176 * b, 0.165), SKIN, 0.06)
    for y in (-1, 1):
        s.ball(low(-0.055, y * 0.068, -0.035), (0.088, 0.082, 0.095), SKIN, 0.03)
        s.ball(at(0.062, y * 0.085, 0.418), (0.052, 0.092, 0.060), SKIN, 0.035)
        s.ball(at(-0.065, y * 0.092, 0.40), (0.052, 0.084, 0.110), SKIN, 0.03)
        s.bone(at(-0.01, y * 0.035, 0.585), at(-0.005, y * 0.190 * b, 0.505), 0.052, 0.046, SKIN, 0.03)
    # Piernas.
    for y, foot in zip((1, -1), feet):
        top = low(0, y * 0.088, -0.03)
        foot = np.array(foot, float)
        ankle = foot + [0, 0, 0.075]
        knee = elbow(top, ankle, 0.425, 0.405, vec(1, y * 0.22, 0))
        s.bone(top, knee, 0.088 * b, 0.056, SKIN, 0.035)
        s.ball(top * 0.62 + knee * 0.38 + [0.022, 0, 0], (0.072, 0.074, 0.135), SKIN, 0.04)
        s.bone(knee, ankle, 0.052, 0.034, SKIN, 0.02)
        back = ankle - knee
        back /= np.linalg.norm(back)
        s.ball(knee * 0.68 + ankle * 0.32 - np.array([0.022, 0, 0]), (0.050, 0.050, 0.105), SKIN, 0.03)
        s.bone(foot + [-0.045, 0, 0.034], foot + [0.135, y * 0.022, 0.024], 0.034, 0.027, SKIN, 0.03)
    # El taparrabo: una faja que abraza las caderas, con el borde limpio.
    s.shell(lambda x, y, z: np.abs(z - hip[2] + 0.012) - 0.098, 0.017, CLOTH)
    # Brazos.
    for y, hand, pole in zip((1, -1), hands, poles):
        shoulder = at(0, y * 0.206 * b, 0.495)
        hand = np.array(hand, float)
        bend = elbow(shoulder, hand, 0.300, 0.270, vec(*pole))
        s.ball(shoulder, 0.068 * b, SKIN, 0.035)
        s.bone(shoulder, bend, 0.052 * b, 0.042, SKIN, 0.03)
        s.ball(shoulder * 0.5 + bend * 0.5, 0.055 * b, SKIN, 0.035)
        s.bone(bend, hand, 0.044, 0.030, SKIN, 0.02)
        s.ball(bend * 0.70 + hand * 0.30, 0.048, SKIN, 0.03)
        s.ball(hand, (0.050, 0.044, 0.050), SKIN, 0.02)
    # Cabeza: cráneo, mandíbula, nariz, cejas, boca y orejas.
    neck, skull = at(0.0, 0, 0.575), at(0.022, 0, 0.725)
    s.bone(neck, skull - [0, 0, 0.05], 0.062, 0.054, SKIN, 0.03)
    a, up = np.radians(look[0]), np.radians(look[1])
    front = vec(np.cos(a) * np.cos(up), np.sin(a) * np.cos(up), np.sin(up))
    side = np.cross([0, 0, 1.0], front)
    side /= np.linalg.norm(side)
    crown = np.cross(front, side)
    head = lambda x, y, z: skull + front * x + side * y + crown * z  # noqa: E731
    frame = (front, side, crown)
    s.ball(head(0, 0, 0.012), (0.096, 0.076, 0.100), SKIN, 0.02, frame)
    s.ball(head(0.032, 0, -0.060), (0.062, 0.060, 0.056), SKIN, 0.03, frame)
    s.bone(head(0.092, 0, 0.018), head(0.114, 0, -0.024), 0.011, 0.018, SKIN, 0.015)
    s.bone(head(0.084, -0.036, 0.028), head(0.084, 0.036, 0.028), 0.015, 0.015, SKIN, 0.015)
    s.bone(head(0.090, -0.022, -0.064), head(0.090, 0.022, -0.064), 0.012, 0.012, SKIN, 0.012)
    for y in (-1, 1):
        s.ball(head(-0.004, y * 0.080, -0.012), (0.020, 0.012, 0.030), SKIN, 0.01, frame)
        s.ball(head(0.082, y * 0.034, 0.008), (0.014, 0.017, 0.009), DARK, 0.001, frame)
    # Pelo liso, cortado a la altura de las orejas y con la frente despejada.
    s.wig(head(-0.010, 0, 0.022), (0.112, 0.094, 0.106), frame, brow=(0.045, 0.034), nape=-0.105)
    if axe:
        s.bone(a0, a1, 0.021, 0.025, WOOD, 0.003)
        way = way - d * (way @ d)
        way /= np.linalg.norm(way)
        flat = np.cross(d, way)
        spot = a1 - d * 0.050
        s.ball(spot + way * 0.060, (0.058, 0.145, 0.034), STONE, 0.003, (d, way, flat))
        s.ball(spot, (0.050, 0.050, 0.050), WOOD, 0.008)  # la atadura
    v, f, ink = s.finish(wanted)
    # Los dos paños del taparrabo, delante y detrás, sujetos a la cintura.
    ink_all, v_all, f_all, n = [ink], [v], [f], len(v)
    for way, long in ((1, 0.33), (-1, 0.27)):
        rows = []
        for z, out, half in ((0.080, 0.136, 0.088), (0.0, 0.160, 0.094), (-0.12, 0.172, 0.100), (0.075 - long - 0.02, 0.158, 0.098)):
            rows.append([low(way * out - way * 0.022 * (y / 0.1) ** 2, half * y / 0.1, z) for y in (-0.1, -0.04, 0.04, 0.1)])
        g = np.array(rows).reshape(-1, 3)
        q = np.array([(i * 4 + j, i * 4 + j + 1, i * 4 + j + 5, i * 4 + j + 4) for i in range(3) for j in range(3)])
        t = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
        v_all.append(g)
        f_all.append(t + n)
        ink_all.append(np.full(len(t), CLOTH))
        n += len(g)
    return np.concatenate(v_all), np.concatenate(f_all), np.concatenate(ink_all)


def akuli(wanted=1700):
    """Akúli, el agutí: sentado sobre las patas de atrás, con un fruto entre las manos."""
    s = Sculpt((-0.27, -0.17, -0.02), (0.30, 0.17, 0.47), 0.0056)
    s.ball((-0.085, 0, 0.140), (0.118, 0.098, 0.125), FUR, 0.03)
    s.ball((0.000, 0, 0.205), (0.095, 0.080, 0.110), FUR, 0.04)
    s.ball((0.052, 0, 0.262), (0.066, 0.060, 0.080), FUR, 0.04)
    s.bone((0.065, 0, 0.300), (0.110, 0, 0.352), 0.050, 0.044, FUR, 0.03)
    s.ball((0.122, 0, 0.362), (0.066, 0.043, 0.046), FUR, 0.02)
    s.bone((0.150, 0, 0.358), (0.208, 0, 0.336), 0.034, 0.021, FUR, 0.02)
    s.ball((0.224, 0, 0.338), (0.010, 0.012, 0.009), DARK, 0.004)
    for y in (-1, 1):
        s.ball((0.086, y * 0.036, 0.406), (0.013, 0.016, 0.022), BELLY, 0.006)
        s.ball((0.152, y * 0.034, 0.370), (0.010, 0.008, 0.010), DARK, 0.002)
        s.ball((-0.055, y * 0.078, 0.092), (0.082, 0.040, 0.078), FUR, 0.02)
        s.bone((-0.10, y * 0.088, 0.016), (0.055, y * 0.080, 0.013), 0.016, 0.013, BELLY, 0.012)
        elbow_ = vec(0.085, y * 0.062, 0.196)
        s.bone((0.050, y * 0.050, 0.262), elbow_, 0.026, 0.017, FUR, 0.02)
        s.bone(elbow_, (0.165, y * 0.028, 0.246), 0.016, 0.012, BELLY, 0.01)
    s.ball((0.186, 0, 0.262), 0.034, FRUIT, 0.002)

    def paint(m, ink):
        return np.where((ink == FUR) & (m[:, 0] > 0.045) & (m[:, 2] < 0.29) & (np.abs(m[:, 1]) < 0.045), BELLY, ink)

    return s.finish(wanted, paint)


def kali(wanted=1500):
    """Kalí, la ardilla: agarrada a un bejuco que queda delante de ella, con los párpados hinchados."""
    s = Sculpt((-0.24, -0.13, -0.10), (0.17, 0.13, 0.52), 0.0058)
    s.ball((-0.012, 0, 0.080), (0.052, 0.058, 0.074), FUR, 0.03)
    s.ball((-0.006, 0, 0.170), (0.044, 0.048, 0.080), FUR, 0.03)
    s.bone((-0.002, 0, 0.225), (0.004, 0, 0.268), 0.036, 0.032, FUR, 0.02)
    # Mira hacia un lado, para que se le vean los ojos.
    front, side = vec(0.30, 0.95, 0.10), vec(-0.95, 0.30, 0.0)
    front /= np.linalg.norm(front)
    side /= np.linalg.norm(side)
    skull = vec(0.0, 0.006, 0.298)
    s.ball(skull, (0.046, 0.036, 0.037), FUR, 0.015, (front, side, np.cross(front, side)))
    s.bone(skull + front * 0.030, skull + front * 0.060 - [0, 0, 0.008], 0.024, 0.014, FUR, 0.015)
    s.ball(skull + front * 0.072 - [0, 0, 0.004], 0.007, DARK, 0.002)
    for y in (-1, 1):
        s.ball(skull + side * y * 0.024 - front * 0.016 + [0, 0, 0.040], (0.008, 0.008, 0.017), FUR, 0.006)
        s.ball(skull + side * y * 0.029 + front * 0.024 + [0, 0, 0.012], 0.0125, LID, 0.003)
        s.ball(skull + side * y * 0.037 + front * 0.029 + [0, 0, 0.009], (0.007, 0.007, 0.0045), DARK, 0.001)
        s.bone((0.010, y * 0.040, 0.205), (0.052, y * 0.062, 0.238), 0.017, 0.012, FUR, 0.015)
        s.bone((0.052, y * 0.062, 0.238), (0.094, y * 0.024, 0.262), 0.011, 0.009, BELLY, 0.008)
        s.ball((-0.004, y * 0.050, 0.068), (0.036, 0.026, 0.044), FUR, 0.015)
        s.bone((0.018, y * 0.060, 0.050), (0.090, y * 0.030, 0.030), 0.014, 0.010, BELLY, 0.01)
    tail = [(-0.045, 0, 0.035), (-0.100, 0, 0.040), (-0.140, 0, 0.095), (-0.150, 0, 0.175), (-0.135, 0, 0.255), (-0.150, 0, 0.330), (-0.185, 0, 0.375)]
    wide = [0.018, 0.032, 0.043, 0.048, 0.046, 0.038, 0.020]
    for p, q, a, b in zip(tail, tail[1:], wide, wide[1:]):
        s.bone(p, q, a, b, FUR, 0.02)

    def paint(m, ink):
        return np.where((ink == FUR) & (m[:, 0] > 0.022) & (m[:, 2] < 0.25) & (np.abs(m[:, 1]) < 0.036), BELLY, ink)

    return s.finish(wanted, paint)


def figures():
    """Las posturas. Pies y manos: primero la izquierda."""
    yield "raise", brother((0.0, 0, 0.86), -2, 22, [(0.24, 0.17, 0), (-0.22, -0.17, 0)], (0.05, 0.25), [(0.7, 1, 0.1), (0.35, -1, 0.0)], (6, 6), 1.06,
                           axe=[(0.17, 0.10, 1.755), (-0.40, -0.27, 1.965), (-0.45, -0.25, 0.85)], wanted=3400)
    yield "strike", brother((-0.06, 0, 0.83), 24, -12, [(0.27, 0.17, 0), (-0.34, -0.16, 0)], (0.05, 0.27), [(0.0, 1, -0.6), (0.1, -1, -0.7)], (-4, -8), 1.0,
                            axe=[(0.36, 0.10, 1.02), (1.05, -0.09, 1.16), (0.55, 0.10, -0.80)], wanted=3400)
    yield "point", brother((0.0, 0, 0.89), -3, 8, [(0.06, 0.13, 0), (-0.05, -0.13, 0)], [(0.18, 0.40, 1.80), (0.04, -0.31, 0.80)], [(0.1, 1, -0.2), (-1, -0.5, -0.2)], (18, 34), 0.96)
    yield "carry", brother((0.0, 0, 0.89), -4, 0, [(0.13, 0.12, 0), (-0.12, -0.12, 0)], [(0.33, 0.17, 1.05), (0.33, -0.17, 1.05)], [(-0.3, 1, -0.7), (-0.3, -1, -0.7)], (0, 10), 1.0)
    yield "rest", brother((0.0, 0, 0.885), 2, -14, [(0.10, 0.14, 0), (-0.08, -0.15, 0)], [0.05, (0.02, -0.32, 0.80)], [(-0.3, 1, -0.7), (-1, -0.4, -0.2)], (-10, 22), 1.04,
                          axe=[(0.26, 0.26, 0.98), (0.30, 0.31, 0.09), (1, 0.1, 0)])


if __name__ == "__main__":
    out = {}
    for name, (v, f, ink) in [*((f"man-{n}", g) for n, g in figures()), ("akuli", akuli()), ("kali", kali())]:
        out.update({f"{name}_v": v.astype(np.float32), f"{name}_f": f.astype(np.int32), f"{name}_ink": ink.astype(np.uint8)})
        print(name, len(v), "puntos", len(f), "triángulos, alto", round(float(np.ptp(v[:, 2])), 2))
    np.savez(OUT / "figuras.npz", **out)
