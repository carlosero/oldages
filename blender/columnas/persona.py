"""Una persona de hoy, de 1,70 metros, para comparar. Vestida de excursión y mirando la columna más alta.

Está hecha a mano con formas cerradas que se encajan: chaqueta acolchada, pantalón, botas, gorro y mochila.
Mira hacia +X.
"""

from math import cos, pi, radians, sin, tau

import numpy as np

import plan as P
from comun.shapes import Part, srgb
from works import to_object, slim

JACKET, SEAM = srgb(150, 62, 46), srgb(104, 42, 32)
PANTS, BOOT, SOLE = srgb(70, 72, 76), srgb(98, 74, 54), srgb(36, 34, 34)
PACK, PACK2, STRAP = srgb(58, 70, 80), srgb(78, 92, 102), srgb(32, 34, 38)
SKIN, HAIR, HAT = srgb(176, 122, 88), srgb(44, 32, 26), srgb(178, 144, 76)


def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def fit(points, n):
    """Curva suave que pasa cerca de los puntos, con `n` sitios a igual distancia."""
    p = np.array(points, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[:, :3], axis=0), axis=1))]
    t = np.linspace(0, s[-1], n)
    q = np.stack([np.interp(t, s, p[:, k]) for k in range(p.shape[1])], 1)
    for _ in range(max(1, n // 10)):
        q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    return q


def limb(part, points, n, sides, color, shape=lambda s, t: 0.0, square=2.0, front=(1, 0, 0), caps=True):
    """Volumen de sección ovalada. Cada punto es (x, y, z, medio ancho, medio fondo); `shape` suma pliegues en metros."""
    q = fit(points, n)
    d = np.gradient(q[:, :3], axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    t = np.arange(sides) / sides * tau
    c, s = np.cos(t), np.sin(t)
    c, s = np.sign(c) * np.abs(c) ** (2 / square), np.sign(s) * np.abs(s) ** (2 / square)
    rings = []
    for i, (row, way) in enumerate(zip(q, d)):
        side = np.cross(way, front)
        side /= np.linalg.norm(side)
        ahead = np.cross(side, way)
        extra = shape(i / (n - 1), t)
        rings.append(row[:3] + np.outer(c * (row[4] + extra), ahead) + np.outer(s * (row[3] + extra), side))
    table = color if callable(color) else (lambda u, a: color)
    part.sheet(rings, [[table((i + 0.5) / (n - 1), a) for a in t] for i in range(n - 1)], closed=True)  # hacia fuera: una cara del revés recibe la luz de dentro y sale negra
    if caps:
        for ring, k in ((rings[0], 1), (rings[-1], -1)):
            part.add(np.vstack([ring, ring.mean(0)[None]]), [(j, (j + 1) % sides, sides)[::-k] for j in range(sides)], table(0.0 if k > 0 else 1.0, 0.0))
    return part


def folds(seed, tall, count):
    """Pliegues de tela: ondas cruzadas, distintas a cada lado."""
    rng = np.random.default_rng(seed)
    w = [(rng.uniform(6, 26), rng.integers(1, 4), rng.uniform(0, tau), rng.uniform(0.4, 1)) for _ in range(count)]
    return lambda s, t: tall * sum(a * np.sin(k * s * tau / 4 + m * t + f) for k, m, f, a in w) / count**0.5


def figure():
    p = Part()
    # Piernas: una carga el peso y la otra va un paso atrás.
    for side, hip, knee, ankle in ((1, (0.0, 0.092), (0.028, 0.100), (-0.012, 0.106)), (-1, (0.0, -0.092), (0.010, -0.125), (-0.150, -0.150))):
        crease = folds(3 + side, 0.0042, 7)
        limb(p, [(*hip, 0.90, 0.066, 0.080), (hip[0] + 0.004, hip[1] * 0.97, 0.80, 0.076, 0.088), (0.6 * knee[0] + 0.4 * hip[0], 0.6 * knee[1] + 0.4 * hip[1], 0.64, 0.076, 0.082), (*knee, 0.48, 0.064, 0.070),
                 (0.55 * knee[0] + 0.45 * ankle[0], 0.55 * knee[1] + 0.45 * ankle[1], 0.33, 0.063, 0.070), (*ankle, 0.17, 0.060, 0.069), (*ankle, 0.085, 0.068, 0.078)], 34, 20,
             lambda u, a: tuple(np.array(PANTS) * (0.86 + 0.22 * ss(0.8, -0.8, np.cos(a)))), lambda s, t, f=crease: f(s, t) * (0.4 + 1.2 * ss(0.45, 1.0, s) + 0.8 * np.exp(-(((s - 0.52) / 0.08) ** 2))))
        x, y = ankle
        turn = radians(10 if side > 0 else -22)
        fx, fy = cos(turn), sin(turn)
        # Bota: caña, empeine y suela.
        limb(p, [(x, y, 0.185, 0.050, 0.058), (x, y, 0.12, 0.049, 0.058), (x + 0.006 * fx, y + 0.006 * fy, 0.075, 0.046, 0.066)], 8, 16, BOOT, square=2.2)
        limb(p, [(x - 0.078 * fx, y - 0.078 * fy, 0.058, 0.036, 0.030), (x - 0.055 * fx, y - 0.055 * fy, 0.066, 0.045, 0.044), (x + 0.02 * fx, y + 0.02 * fy, 0.064, 0.046, 0.044), (x + 0.10 * fx, y + 0.10 * fy, 0.050, 0.051, 0.034), (x + 0.165 * fx, y + 0.165 * fy, 0.042, 0.046, 0.026), (x + 0.192 * fx, y + 0.192 * fy, 0.036, 0.026, 0.014)], 18, 16, BOOT, square=2.4, front=(0, 0, 1))
        limb(p, [(x - 0.088 * fx, y - 0.088 * fy, 0.017, 0.034, 0.016), (x - 0.06 * fx, y - 0.06 * fy, 0.017, 0.045, 0.017), (x + 0.10 * fx, y + 0.10 * fy, 0.017, 0.054, 0.017), (x + 0.17 * fx, y + 0.17 * fy, 0.019, 0.047, 0.016), (x + 0.202 * fx, y + 0.202 * fy, 0.023, 0.028, 0.012)], 14, 14, SOLE, square=3.5, front=(0, 0, 1))
    # Chaqueta acolchada: un bulto entre costura y costura.
    quilt = lambda s, t: 0.0085 * np.sqrt(np.abs(np.sin(s * pi * 11))) - 0.004 + 0.0022 * np.sin(5 * t + 9 * s)  # noqa: E731
    body = [(0.0, 0, 0.775, 0.178, 0.136), (0.004, 0, 0.83, 0.186, 0.142), (0.004, 0, 0.93, 0.176, 0.134), (0.0, 0, 1.04, 0.166, 0.126), (0.002, 0, 1.16, 0.180, 0.134), (0.0, 0, 1.28, 0.196, 0.136), (-0.006, 0, 1.36, 0.190, 0.122), (-0.012, 0, 1.415, 0.140, 0.098), (-0.012, 0, 1.45, 0.092, 0.084)]
    limb(p, body, 67, 36, lambda u, a: SEAM if abs((u * 11) % 1 - 0.0) < 0.05 or (u * 11) % 1 > 0.95 or (abs(np.cos(a) - 1) < 0.002) else JACKET, quilt, square=2.3)
    limb(p, [(-0.014, 0, 1.425, 0.082, 0.080), (-0.020, 0, 1.47, 0.074, 0.074), (-0.026, 0, 1.505, 0.078, 0.078)], 8, 22, SEAM, caps=False)  # cuello
    # Brazos: el izquierdo sujeta la correa; el derecho cuelga.
    sleeve = lambda s, t: 0.0062 * np.sqrt(np.abs(np.sin(s * pi * 9))) - 0.003  # noqa: E731
    paint = lambda u, a: SEAM if (u * 9) % 1 < 0.06 or (u * 9) % 1 > 0.94 else JACKET  # noqa: E731
    limb(p, [(-0.010, 0.158, 1.392, 0.064, 0.070), (-0.014, 0.206, 1.345, 0.064, 0.068), (-0.030, 0.252, 1.23, 0.057, 0.060), (-0.026, 0.268, 1.115, 0.052, 0.054), (0.050, 0.246, 1.135, 0.048, 0.050), (0.128, 0.190, 1.225, 0.041, 0.043), (0.140, 0.168, 1.255, 0.037, 0.038)], 46, 18, paint, sleeve)
    limb(p, [(-0.010, -0.158, 1.392, 0.064, 0.070), (-0.014, -0.206, 1.345, 0.064, 0.068), (-0.026, -0.244, 1.22, 0.057, 0.060), (-0.030, -0.262, 1.08, 0.051, 0.053), (0.010, -0.268, 0.95, 0.045, 0.046), (0.040, -0.262, 0.845, 0.038, 0.040)], 46, 18, paint, sleeve)
    # Manos.
    limb(p, [(0.034, -0.262, 0.862, 0.024, 0.026), (0.046, -0.260, 0.81, 0.020, 0.036), (0.056, -0.254, 0.765, 0.017, 0.040), (0.058, -0.246, 0.715, 0.014, 0.034), (0.052, -0.238, 0.680, 0.009, 0.022)], 14, 12, SKIN)
    limb(p, [(0.066, -0.250, 0.800, 0.013, 0.014), (0.090, -0.236, 0.765, 0.011, 0.012), (0.094, -0.228, 0.735, 0.008, 0.009)], 8, 8, SKIN)
    limb(p, [(0.136, 0.176, 1.245, 0.024, 0.026), (0.146, 0.150, 1.268, 0.024, 0.032), (0.150, 0.122, 1.276, 0.022, 0.034), (0.138, 0.100, 1.268, 0.018, 0.028)], 12, 12, SKIN)
    # Cabeza echada hacia atrás, mirando arriba.
    head, tilt = Part(), radians(-27)
    limb(p, [(-0.024, 0, 1.44, 0.054, 0.056), (-0.030, 0, 1.50, 0.050, 0.053), (-0.034, 0, 1.55, 0.052, 0.056)], 7, 16, SKIN)
    n, m = 26, 20
    a, b = np.meshgrid(np.arange(n) / n * tau, np.linspace(-pi / 2, pi / 2, m))
    x, y, z = 0.094 * np.cos(b) * np.cos(a), 0.074 * np.cos(b) * np.sin(a), 0.112 * np.sin(b)
    chin = ss(0.02, -0.10, z)
    x = x + 0.016 * chin * ss(-0.2, 0.8, np.cos(a)) + 0.004
    y = y * (1 - 0.22 * chin)
    x = x + 0.020 * np.exp(-((y / 0.012) ** 2) - ((z + 0.012) / 0.020) ** 2) * (np.cos(a) > 0) - 0.007 * np.exp(-(((np.abs(y) - 0.030) / 0.016) ** 2) - ((z - 0.014) / 0.012) ** 2) * (np.cos(a) > 0)
    back = lambda i, j: HAIR if np.cos(a[i, j]) < 0.05 - 0.4 * (z[i, j] < -0.05) and z[i, j] > -0.085 else SKIN  # noqa: E731
    kept = int(np.searchsorted(z[:, 0], 0.030)) + 1  # lo que tapa el gorro no se hace: al aligerar la figura, el pelo lo atravesaba
    head.sheet(np.dstack([x, y, z])[:kept], [[back(i, j) for j in range(n)] for i in range(kept - 1)], closed=True)
    for s in (-1, 1):
        head.blob((-0.006, s * 0.076, -0.004), (0.016, 0.007, 0.027), 0.02, 1, SKIN, 5, 8)
    limb(head, [(0.002, 0, 0.012, 0.083, 0.104), (-0.002, 0, 0.034, 0.085, 0.106), (-0.008, 0, 0.070, 0.079, 0.098), (-0.016, 0, 0.104, 0.058, 0.074), (-0.022, 0, 0.126, 0.028, 0.036), (-0.024, 0, 0.133, 0.006, 0.008)], 22, 26,
         lambda u, a: tuple(np.array(HAT) * (0.80 if u < 0.24 else 1.0)), lambda s, t: (0.004 if s < 0.24 else 0.0) + 0.0016 * np.sin(26 * t) * (s < 0.9))
    head.blob((-0.026, 0, 0.142), (0.024, 0.024, 0.022), 0.16, 4, tuple(np.array(HAT) * 1.12), 7, 12)
    c, s = cos(tilt), sin(tilt)
    head.v = [np.c_[v[:, 0] * c + v[:, 2] * s, v[:, 1], -v[:, 0] * s + v[:, 2] * c] for v in map(np.asarray, head.v)]
    p.join(head, (-0.026, 0, 1.618))
    # Mochila con tapa, bolsillo, bolsas a los lados y correas.
    limb(p, [(-0.205, 0, 0.94, 0.128, 0.066), (-0.212, 0, 0.965, 0.146, 0.082), (-0.216, 0, 1.10, 0.150, 0.088), (-0.212, 0, 1.28, 0.146, 0.084), (-0.206, 0, 1.355, 0.138, 0.078), (-0.204, 0, 1.380, 0.112, 0.056)], 26, 28, PACK, folds(21, 0.0035, 6), square=4.0)
    limb(p, [(-0.205, 0, 1.368, 0.148, 0.090), (-0.205, 0, 1.41, 0.152, 0.094), (-0.200, 0, 1.45, 0.136, 0.080), (-0.196, 0, 1.470, 0.092, 0.050)], 12, 28, PACK2, square=3.6)
    limb(p, [(-0.300, 0, 0.985, 0.090, 0.018), (-0.308, 0, 1.01, 0.104, 0.030), (-0.308, 0, 1.15, 0.104, 0.030), (-0.300, 0, 1.19, 0.088, 0.018)], 14, 22, PACK2, folds(22, 0.002, 4), square=3.8)
    for s in (-1, 1):
        limb(p, [(-0.215, s * 0.150, 0.975, 0.020, 0.045), (-0.215, s * 0.166, 1.00, 0.030, 0.055), (-0.215, s * 0.166, 1.12, 0.030, 0.055), (-0.215, s * 0.156, 1.145, 0.020, 0.046)], 12, 16, PACK2, square=3.0)
        over = [(-0.150, s * 0.085, 1.385), (-0.085, s * 0.098, 1.445), (-0.010, s * 0.106, 1.436), (0.075, s * 0.108, 1.375), (0.132, s * 0.112, 1.285), (0.146, s * 0.126, 1.18), (0.110, s * 0.160, 1.075), (0.010, s * 0.196, 1.02), (-0.120, s * 0.150, 0.99)]
        limb(p, [(*q, 0.024, 0.009) for q in over], 40, 8, STRAP, square=3.0, front=(1, 0, 0.01))
        limb(p, [(-0.292 + 0.0, s * 0.070, 0.965, 0.008, 0.007), (-0.344, s * 0.070, 1.03, 0.008, 0.007), (-0.344, s * 0.070, 1.15, 0.008, 0.007), (-0.308, s * 0.070, 1.24, 0.008, 0.007), (-0.306, s * 0.070, 1.41, 0.008, 0.007), (-0.284, s * 0.070, 1.462, 0.008, 0.007), (-0.235, s * 0.070, 1.478, 0.008, 0.006)], 22, 6, STRAP)
    limb(p, [(-0.215, -0.166, 1.10, 0.034, 0.034), (-0.215, -0.166, 1.20, 0.034, 0.034), (-0.215, -0.166, 1.235, 0.020, 0.020), (-0.215, -0.166, 1.26, 0.020, 0.020)], 14, 14, lambda u, a: srgb(176, 186, 190) if u < 0.8 else SOLE)  # botella
    return p


def stand(relief):
    q = P.PERSON
    x, y = q["at"]
    low = min(float(relief.height(x + a, y + b)) for a in (-0.15, 0, 0.15) for b in (-0.15, 0, 0.15))
    body = Part().join(figure(), scale=0.972)
    print("persona: alto con gorro y botas", round(float(np.ptp(np.vstack(body.v)[:, 2])), 3))
    slim(to_object(Part().join(body, (x, y, low - 0.004), q["turn"]), "persona", "plain", "persona", smooth=True, density=3.4), 10000)
