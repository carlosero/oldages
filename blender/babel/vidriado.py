"""Dibuja el ladrillo vidriado de Babilonia: toros, dragones, leones, rosetas y columnas sobre azul.

Los animales son dibujo propio, simplificado: siguen la postura y los colores que describe Koldewey (1914), no la
foto de ninguna pieza. La imagen es una hoja de doce casillas de 2,67 por 2 metros; Blender elige la que toca.

    .venv/bin/python -I blender/babel/textures.py vidriado
"""

import numpy as np

try:
    from PIL import Image, ImageDraw
    from scipy import ndimage as ndi
except ModuleNotFoundError:  # el Python de Blender no los trae, y ahí solo se usa `corner`
    pass

WIDE, HIGH = 8.0 / 3, 2.0  # metros de cada casilla
COLUMNS, ROWS = 3, 4
CELLS = {"toro": (0, 0), "toro-b": (1, 0), "dragon": (2, 0), "leon": (0, 1), "leon-b": (1, 1), "dragon-b": (2, 1),
         "rosetas": (0, 2), "columna": (1, 2), "greca": (2, 2), "liso": (0, 3), "liso-b": (1, 3), "liso-c": (2, 3)}

BLUE, LIGHT = (32, 72, 132), (62, 132, 158)
WHITE, YELLOW, AMBER, RED, GREEN, DARK = (232, 226, 206), (214, 160, 62), (176, 116, 48), (150, 74, 48), (74, 118, 92), (24, 30, 44)


class Sheet:
    """Lienzo de una casilla, en metros y con el suelo a cero. Se dibuja al triple y se reduce."""

    def __init__(self, px, ground=0.0):
        self.k = px * 3 / WIDE
        self.size = px * 3, round(px * 3 * HIGH / WIDE)
        self.color = Image.new("RGB", self.size)
        self.mask = Image.new("L", self.size)
        self.pen, self.stencil, self.ground = ImageDraw.Draw(self.color), ImageDraw.Draw(self.mask), ground

    def at(self, points):
        return [(x * self.k, self.size[1] - (y + self.ground) * self.k) for x, y in points]

    def shape(self, points, color, smooth=True):
        p = np.array(points, float)
        if smooth:  # curva que pasa cerca de los puntos (Chaikin)
            for _ in range(3):
                q = np.roll(p, -1, 0)
                p = np.stack([0.78 * p + 0.22 * q, 0.22 * p + 0.78 * q], 1).reshape(-1, 2)
        for pen, tone in ((self.pen, color), (self.stencil, 255)):
            pen.polygon(self.at(p), fill=tone)

    def stroke(self, points, widths, color):
        p, w = np.array(points, float), np.array(widths, float)
        t = np.linspace(0, len(p) - 1, 40)
        i = np.clip(t.astype(int), 0, len(p) - 2)
        # Catmull-Rom, para que las patas y las colas no tengan codos.
        e = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
        a, b, c, d = e[i], e[i + 1], e[i + 2], e[i + 3]
        f = (t - i)[:, None]
        q = 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f**2 + (3 * b - a - 3 * c + d) * f**3)
        r = np.interp(t, np.arange(len(w)), w) / 2
        for (x, y), s in zip(self.at(q), r * self.k):
            for pen, tone in ((self.pen, color), (self.stencil, 255)):
                pen.ellipse([x - s, y - s, x + s, y + s], fill=tone)

    def dot(self, x, y, r, color):
        (a, b), s = self.at([(x, y)])[0], r * self.k
        for pen, tone in ((self.pen, color), (self.stencil, 255)):
            pen.ellipse([a - s, b - s, a + s, b + s], fill=tone)

    def done(self, back):
        """Pega el dibujo sobre los ladrillos con un poco de bulto, como un relieve bajo."""
        h, w = back.shape[:2]
        color = np.asarray(self.color.resize((w, h), Image.LANCZOS), np.float32) / 255
        m = np.asarray(self.mask.resize((w, h), Image.LANCZOS), np.float32) / 255
        lift = np.minimum(ndi.distance_transform_edt(m > 0.5), 7) ** 0.5
        gy, gx = np.gradient(ndi.gaussian_filter(lift, 1.0))
        light = np.clip(1 + 0.34 * (gx * 0.7 + gy), 0.62, 1.35)
        edge = np.clip(ndi.gaussian_filter(m, 1.6) * 1.6, 0, 1) * (1 - m)
        lum = back.mean(2, keepdims=True) / back.mean()
        out = back * (1 - 0.45 * edge)[..., None]
        return out * (1 - m[..., None]) + (color * (0.45 + 0.55 * lum) * light[..., None]) * m[..., None]


def bricks(px, seed, base, wide=0.33, course=0.0833):
    """Hiladas de ladrillo vidriado: cada uno con su tono, juntas finas y algún desconchón."""
    w, h = px, round(px * HIGH / WIDE)
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) / (px / WIDE)
    row = np.floor(y / course).astype(int)
    n = round(WIDE / wide)
    u = x / (WIDE / n) + 0.5 * (row % 2)
    col = np.floor(u).astype(int) % n
    tone = rng.uniform(-1, 1, (row.max() + 1, n))[row, col]
    hue = rng.uniform(-1, 1, (row.max() + 1, n))[row, col]
    c = np.array(base, np.float32) / 255 * (1 + 0.13 * tone)[..., None] * (1 + 0.08 * hue[..., None] * np.array([1.0, 0.2, -0.6]))
    joint = np.minimum(y % course, course - y % course)
    head = np.minimum(u % 1, 1 - u % 1) * WIDE / n
    c *= (0.72 + 0.28 * np.clip(np.minimum(joint, head) / 0.011, 0, 1))[..., None]
    chip = ndi.gaussian_filter(rng.normal(size=(h, w)), 2.2)
    chip = np.clip((chip / chip.std() - 2.5) * 1.6, 0, 1)
    return (c * (1 - chip[..., None]) + np.array([186, 154, 112], np.float32) / 255 * chip[..., None]).astype(np.float32)


def bull(s, coat, hair):
    """Toro que anda, con un solo cuerno a la vista, crines rizadas y la cola colgando."""
    hoof = YELLOW if coat != YELLOW else DARK
    for leg, tone in (([(0.60, 0.80), (0.70, 0.50), (0.78, 0.30), (0.80, 0.08)], 0.82), ([(1.62, 0.78), (1.52, 0.48), (1.46, 0.28), (1.42, 0.08)], 0.82)):  # las del otro lado
        c = tuple(int(v * tone) for v in coat)
        s.stroke(leg, [0.24, 0.15, 0.10, 0.11], c)
        s.shape([(leg[-1][0] - 0.07, 0.0), (leg[-1][0] + 0.10, 0.0), (leg[-1][0] + 0.07, 0.10), (leg[-1][0] - 0.05, 0.10)], hoof, False)
    s.shape([(0.40, 1.16), (0.80, 1.22), (1.20, 1.20), (1.62, 1.32), (1.86, 1.34), (1.94, 1.12), (1.84, 0.84), (1.60, 0.68), (1.10, 0.62), (0.72, 0.66), (0.44, 0.74), (0.32, 0.96)], coat)
    for leg in ([(0.48, 0.92), (0.42, 0.60), (0.50, 0.34), (0.42, 0.08)], [(1.70, 0.84), (1.80, 0.52), (1.90, 0.30), (1.94, 0.08)]):
        s.stroke(leg, [0.30, 0.18, 0.11, 0.12], coat)
        s.shape([(leg[-1][0] - 0.07, 0.0), (leg[-1][0] + 0.11, 0.0), (leg[-1][0] + 0.07, 0.10), (leg[-1][0] - 0.05, 0.10)], hoof, False)
    s.shape([(1.66, 1.34), (1.86, 1.46), (2.04, 1.50), (2.20, 1.42), (2.36, 1.24), (2.38, 1.12), (2.26, 1.08), (2.12, 1.16), (2.00, 1.06), (1.84, 1.00)], coat)  # cuello y cabeza
    s.stroke([(2.06, 1.48), (2.16, 1.62), (2.32, 1.68), (2.44, 1.62)], [0.09, 0.07, 0.05, 0.02], YELLOW)
    s.stroke([(1.98, 1.46), (1.90, 1.50)], [0.06, 0.04], coat)
    for k in range(9):  # rizos del lomo
        s.dot(0.52 + 0.145 * k, 1.17 + 0.03 * np.sin(k) + 0.012 * k, 0.045, hair)
    for k in range(6):  # del pecho
        s.dot(1.90 + 0.02 * np.sin(2 * k), 0.80 + 0.075 * k, 0.05, hair)
    for k in range(7):  # y del vientre
        s.dot(0.86 + 0.11 * k, 0.65, 0.035, hair)
    for x, y in ((0.50, 0.86), (0.58, 0.78), (1.68, 0.80), (1.76, 0.72)):
        s.dot(x, y, 0.04, hair)
    s.stroke([(0.36, 1.10), (0.22, 0.94), (0.20, 0.62), (0.24, 0.40)], [0.05, 0.04, 0.04, 0.05], coat)
    s.shape([(0.18, 0.44), (0.30, 0.44), (0.31, 0.26), (0.24, 0.16), (0.16, 0.26)], hair)
    s.dot(2.19, 1.36, 0.028, DARK)


def dragon(s, coat, trim):
    """Mushjushu: cuerpo con escamas, cuello y cabeza de serpiente con cuernos, manos de león, patas de águila y cola de escorpión."""
    dim = tuple(int(v * 0.80) for v in coat)
    s.stroke([(0.74, 0.86), (0.80, 0.54), (0.70, 0.34), (0.76, 0.06)], [0.20, 0.11, 0.07, 0.07], dim)
    s.stroke([(1.52, 0.84), (1.44, 0.54), (1.40, 0.30), (1.36, 0.06)], [0.18, 0.12, 0.09, 0.09], dim)
    s.shape([(0.42, 1.02), (0.78, 1.10), (1.20, 1.08), (1.58, 1.18), (1.76, 1.10), (1.74, 0.90), (1.50, 0.76), (1.06, 0.72), (0.70, 0.74), (0.44, 0.82)], coat)
    s.stroke([(1.62, 1.04), (1.80, 1.26), (1.86, 1.50), (1.98, 1.66)], [0.26, 0.17, 0.13, 0.11], coat)
    s.shape([(1.90, 1.74), (2.06, 1.76), (2.20, 1.70), (2.36, 1.62), (2.36, 1.56), (2.16, 1.56), (1.98, 1.58)], coat)
    s.stroke([(2.02, 1.74), (2.04, 1.86), (2.00, 1.94)], [0.05, 0.04, 0.02], trim)
    s.stroke([(1.90, 1.68), (1.80, 1.76), (1.76, 1.86)], [0.04, 0.035, 0.02], trim)
    s.stroke([(2.34, 1.58), (2.46, 1.60), (2.52, 1.56)], [0.02, 0.015, 0.01], RED)
    s.stroke([(0.50, 0.92), (0.46, 0.58), (0.36, 0.36), (0.42, 0.06)], [0.26, 0.13, 0.08, 0.08], coat)  # patas de águila
    s.stroke([(1.64, 0.94), (1.78, 0.60), (1.86, 0.34), (1.92, 0.08)], [0.22, 0.14, 0.10, 0.11], coat)  # manos de león
    for x in (0.42, 0.76):
        for d in (-0.05, 0.05, 0.15):
            s.stroke([(x, 0.07), (x + d, 0.02)], [0.05, 0.025], trim)
    for x in (1.36, 1.92):
        s.shape([(x - 0.07, 0.0), (x + 0.15, 0.0), (x + 0.12, 0.09), (x - 0.05, 0.11)], trim)
    s.stroke([(0.46, 0.94), (0.26, 0.96), (0.14, 1.16), (0.16, 1.44), (0.28, 1.58)], [0.16, 0.10, 0.07, 0.05, 0.03], coat)
    s.stroke([(0.27, 1.56), (0.36, 1.60), (0.38, 1.52)], [0.05, 0.04, 0.02], trim)
    for i in range(5):  # escamas
        for j in range(16):
            x, y = 0.52 + 0.075 * j + 0.037 * (i % 2), 0.80 + 0.062 * i + 0.012 * j * 0.5
            if y < 1.06 + 0.05 * (x > 1.3):
                s.dot(x, y, 0.014, dim)
    for k in range(9):  # rizos del cuello
        f = k / 8
        s.dot(1.55 + 0.30 * f + 0.02, 1.18 + 0.44 * f + 0.02, 0.03, trim)
    s.dot(2.10, 1.68, 0.025, DARK)


def lion(s, coat, mane):
    """León que avanza rugiendo, con la cola caída."""
    dim = tuple(int(v * 0.80) for v in coat)
    s.stroke([(0.66, 0.78), (0.78, 0.50), (0.84, 0.28), (0.86, 0.08)], [0.24, 0.15, 0.11, 0.12], dim)
    s.stroke([(1.60, 0.76), (1.48, 0.48), (1.40, 0.26), (1.36, 0.08)], [0.24, 0.15, 0.12, 0.12], dim)
    s.shape([(0.40, 1.06), (0.84, 1.10), (1.30, 1.10), (1.70, 1.20), (1.90, 1.04), (1.80, 0.78), (1.52, 0.66), (1.06, 0.68), (0.72, 0.72), (0.42, 0.78), (0.32, 0.94)], coat)
    s.stroke([(0.50, 0.92), (0.42, 0.56), (0.50, 0.30), (0.42, 0.08)], [0.32, 0.18, 0.12, 0.13], coat)
    s.stroke([(1.72, 0.86), (1.84, 0.54), (1.94, 0.28), (1.98, 0.08)], [0.30, 0.18, 0.13, 0.14], coat)
    for x in (0.42, 0.86, 1.36, 1.98):
        s.shape([(x - 0.08, 0.0), (x + 0.16, 0.0), (x + 0.13, 0.10), (x - 0.05, 0.13)], coat if x in (0.42, 1.98) else dim)
    s.shape([(1.36, 1.10), (1.52, 1.34), (1.80, 1.48), (2.02, 1.40), (2.06, 1.16), (1.96, 0.88), (1.74, 0.66), (1.52, 0.72), (1.40, 0.90)], mane)  # melena
    s.shape([(1.90, 1.42), (2.12, 1.46), (2.30, 1.36), (2.40, 1.26), (2.34, 1.20), (2.20, 1.22), (2.26, 1.12), (2.30, 1.04), (2.16, 1.00), (2.00, 1.06), (1.90, 1.20)], coat)
    s.shape([(2.20, 1.22), (2.32, 1.19), (2.26, 1.10), (2.14, 1.13)], RED)
    s.dot(1.96, 1.44, 0.05, coat)
    for i in range(6):  # mechones
        for j in range(5):
            x, y = 1.50 + 0.085 * i + 0.03 * (j % 2), 0.82 + 0.115 * j + 0.03 * i
            if y < 1.38:
                s.dot(x, y, 0.022, tuple(int(v * 0.72) for v in mane))
    s.stroke([(0.38, 1.00), (0.22, 0.86), (0.14, 0.58), (0.20, 0.36)], [0.07, 0.05, 0.05, 0.04], coat)
    s.shape([(0.13, 0.42), (0.27, 0.42), (0.28, 0.28), (0.20, 0.20), (0.12, 0.30)], mane)
    s.dot(2.16, 1.35, 0.026, DARK)


def rosettes(s, y, n=8, r=0.13):
    for k in range(n):
        x = WIDE * (k + 0.5) / n
        s.dot(x, y, r, DARK)
        for j in range(12):
            a = 2 * np.pi * j / 12
            s.dot(x + r * 0.64 * np.cos(a), y + r * 0.64 * np.sin(a), r * 0.26, WHITE)
        s.dot(x, y, r * 0.34, YELLOW)


def band(s, y0, y1, color):
    s.shape([(0, y0), (WIDE, y0), (WIDE, y1), (0, y1)], color, False)


def sheet(px=1024):
    """La hoja entera, en sRGB de 0 a 1."""
    w = px // COLUMNS
    h = px // ROWS
    out = np.zeros((px, px, 3), np.float32)

    def put(name, art):
        c, r = CELLS[name]
        x0, x1 = round(px * c / COLUMNS), round(px * (c + 1) / COLUMNS)
        im = Image.fromarray((np.clip(art, 0, 1) * 255).astype(np.uint8)).resize((x1 - x0, h), Image.LANCZOS)
        out[r * h:(r + 1) * h, x0:x1] = np.asarray(im, np.float32) / 255

    fine = 2 * w
    for name, draw, tones, base, seed in (("toro", bull, (YELLOW, GREEN), BLUE, 1), ("toro-b", bull, (WHITE, YELLOW), BLUE, 2), ("dragon", dragon, (WHITE, YELLOW), BLUE, 3),
                                          ("dragon-b", dragon, (YELLOW, WHITE), BLUE, 4), ("leon", lion, (WHITE, YELLOW), BLUE, 5), ("leon-b", lion, (YELLOW, RED), LIGHT, 6)):
        s = Sheet(fine, 0.10)
        draw(s, *tones)
        put(name, s.done(bricks(fine, seed, base)))
    for k, name in enumerate(("liso", "liso-b", "liso-c")):
        put(name, bricks(fine, 20 + k, BLUE))
    # Zócalo de rosetas entre bandas.
    s = Sheet(fine)
    for y in (0.36, 1.36):
        for d, tone in ((-0.30, WHITE), (0.24, WHITE)):
            band(s, y + d, y + d + 0.06, tone)
        band(s, y - 0.24, y - 0.19, YELLOW)
        band(s, y + 0.19, y + 0.24, YELLOW)
        rosettes(s, y)
    band(s, 0.80, 0.90, LIGHT)
    band(s, 1.84, 1.94, LIGHT)
    put("rosetas", s.done(bricks(fine, 30, BLUE)))
    # Columna con volutas, como en la fachada de la sala del trono.
    s = Sheet(fine)
    x = WIDE / 2
    band(s, 0.0, 0.07, WHITE)
    s.shape([(x - 0.17, 0.07), (x + 0.17, 0.07), (x + 0.15, 1.10), (x - 0.15, 1.10)], YELLOW, False)
    for d in (-0.09, 0.0, 0.09):
        s.shape([(x + d - 0.018, 0.07), (x + d + 0.018, 0.07), (x + d + 0.016, 1.10), (x + d - 0.016, 1.10)], AMBER, False)
    for y, r in ((1.14, 0.15), (1.38, 0.18), (1.64, 0.21)):
        for q in (-1, 1):
            s.stroke([(x, y - 0.10), (x + q * 0.6 * r, y - 0.02), (x + q * 1.7 * r, y + 0.06), (x + q * 1.9 * r, y - 0.06), (x + q * 1.45 * r, y - 0.08)], [0.05, 0.07, 0.07, 0.05, 0.03], WHITE)
        s.dot(x, y + 0.02, 0.05, YELLOW)
    for q in (-0.95, 0.95):
        s.dot(x + q, 0.62, 0.09, WHITE)
        s.dot(x + q, 0.62, 0.045, YELLOW)
    put("columna", s.done(bricks(fine, 31, BLUE)))
    # Bandas lisas y de rombos para rematar los muros.
    s = Sheet(fine)
    for y0, tone in ((0.02, YELLOW), (0.30, WHITE), (1.02, WHITE), (1.30, YELLOW)):
        band(s, y0, y0 + 0.06, tone)
    for k in range(12):
        x = WIDE * (k + 0.5) / 12
        s.shape([(x - 0.10, 0.70), (x, 0.52), (x + 0.10, 0.70), (x, 0.88)], WHITE if k % 2 else YELLOW, False)
    put("greca", s.done(bricks(fine, 32, BLUE)))
    return out


def corner(name, flip=False, top=1.0, low=0.0):
    """Los cuatro puntos de una casilla en metros de la hoja: abajo izquierda, abajo derecha, arriba derecha y arriba izquierda."""
    c, r = CELLS[name]
    e = 0.012
    x0, x1 = c * WIDE + e, (c + 1) * WIDE - e
    y0 = (ROWS - 1 - r) * HIGH
    if flip:
        x0, x1 = x1, x0
    return np.array([(x0, y0 + low * HIGH + e), (x1, y0 + low * HIGH + e), (x1, y0 + top * HIGH - e), (x0, y0 + top * HIGH - e)])
