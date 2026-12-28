"""Prototaxites: la forma y el color de un tronco sin ramas ni hojas, vivo.

Publicado: el largo, el grueso, las crestas a lo largo y las arrugas cruzadas del pie (Retallack y Landing, 2014),
y que crecía añadiendo capas (Hueber, 1996). Los pliegues que hacen aquí esas capas, la punta y todos los colores
los elegimos nosotros.
"""

from math import pi, tau

import numpy as np


def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def cloth(rng, count, around, along, spread=0.45):
    """Ruido suave sobre un cilindro, sin costura: `around` son las ondas que caben en una vuelta y `along`, las ondas por metro."""
    k = np.clip(np.round(rng.normal(around, spread * around, count)), 1 if around >= 2 else 0, None)
    w = rng.normal(0, along, count) * tau
    f = rng.uniform(0, tau, count)
    a = 1 / np.sqrt(count / 2)

    def at(t, z):
        t, z = np.broadcast_arrays(np.asarray(t, float), np.asarray(z, float))
        out = np.zeros(t.shape)
        for i in range(count):
            out += np.cos(k[i] * t + w[i] * z + f[i])
        return out * a

    return at


def line(rng, step):
    """Ruido en una dimensión: función de los metros, con un valor nuevo cada `step`."""
    v = rng.uniform(-1, 1, 4000)

    def at(z):
        x = np.asarray(z, float) / step + 1000
        i = np.floor(x).astype(int)
        f = x - i
        f = f * f * (3 - 2 * f)
        return v[i] * (1 - f) + v[i + 1] * f

    return at


CREAM, UMBER = np.array([1.24, 1.20, 1.04]), np.array([0.22, 0.17, 0.155])
AGES = [-0.15, 0.08, 0.26, 0.46, 0.68, 1.0]
PALETTE = [(AGES, tone) for tone in np.array([  # de tierno a viejo: crema, paja, ocre, óxido, pardo, gris pardo
    CREAM, (1.08, 0.99, 0.74), (0.86, 0.66, 0.40), (0.56, 0.365, 0.225), (0.345, 0.262, 0.195), (0.262, 0.240, 0.208)]).T]


class Stem:
    """Un tronco de pie, con el eje vertical. Da la superficie como cuadrícula de anillos; `lay` lo lleva a otra parte.

    `folds` es cuánto abultan los pliegues; `zones`, los metros que mide cada tramo de crecimiento; `club`, cuánto
    engorda la punta; `lean`, cuánto se aparta la punta de la vertical, en metros; `age`, de 0 (tierno) a 1 (viejo y seco).
    `fallen` es para lo que lleva tiempo tumbado: ni pie verde ni punta tierna.
    """

    def __init__(self, seed, height, wide, tip=0.60, flare=0.35, folds=1.0, zones=0.95, club=0.0, lean=(0.0, 0.0), bend=0.12, cracks=3, ribs=None, age=0.5, belly=0.0, point=1.15, fallen=False):
        self.rng = rng = np.random.default_rng(seed)
        self.h, self.w, self.tip, self.flare, self.folds, self.club, self.age, self.belly = height, wide, tip, flare, folds, club, age, belly
        self.lean, self.bend, self.point, self.fallen = lean, bend, point, fallen
        around = ribs or float(np.clip(6.2 * (wide / 0.9) ** 0.6, 2.6, 8))
        # Haces a lo largo: los surcos están donde este ruido pasa por cero, así que se juntan y se separan solos.
        self.rib = cloth(rng, 46, around, 0.11)
        self.rib2 = cloth(rng, 46, around * 2.6, 0.55)
        self.lump = cloth(rng, 30, 2.2, 0.55, 0.8)
        self.knob = cloth(rng, 40, 3.2, 0.8)
        self.sag = cloth(rng, 46, 1.7, 2.9 / max(wide, 0.3) ** 0.5, 0.8)
        self.fine = cloth(rng, 60, 24, 5.5)
        self.stain = cloth(rng, 40, 7, 0.22)
        self.patch = cloth(rng, 40, 3.5, 0.9, 0.7)
        self.wander = [line(rng, height * 0.36), line(rng, height * 0.36)]
        self.swell = line(rng, max(0.7, 1.3 * wide))
        self.twist = rng.uniform(0.02, 0.09) * rng.choice([-1, 1]) * tau / 2
        # Tramos de crecimiento: cada uno asoma por dentro del de abajo, que le hace un reborde caído.
        z, self.rims = rng.uniform(0.8, 1.2) * zones * 1.2, []
        while z < height - 0.45 * zones:
            self.rims.append((z, cloth(rng, 14, 1.4, 0.0, 0.7), cloth(rng, 14, 1.1, 0.0, 0.8), rng.uniform(0.55, 1.0) * (0.25 + 0.75 * float(ss(0.10, 0.42, z / height)))))
            z += zones * rng.uniform(0.65, 1.45)
        self.cracks = []
        for _ in range(cracks):
            z0 = height * rng.uniform(0.02, 0.62)
            self.cracks.append((rng.uniform(0, tau), z0, z0 + min(2.6, height * rng.uniform(0.12, 0.34)), line(rng, 0.7), rng.uniform(0.035, 0.075) * min(wide / 0.6, 1.4)))
        self.pits = [(rng.uniform(0, tau), rng.uniform(0.32, 0.9) * height, rng.uniform(0.05, 0.13) * min(1.1, wide / 0.55), rng.choice([-1, 1], p=[0.7, 0.3]) * rng.uniform(0.25, 0.5)) for _ in range(int(2 + height * wide * 1.6))]
        self.tone = np.array([1.0, 1.0, 1.0]) * rng.uniform(0.93, 1.07) * (1 + rng.normal(0, 0.025, 3))

    # --- Forma ----------------------------------------------------------------------------------
    def rim(self, t, z):
        """Rebordes de los tramos: cuánto sobresalen y dónde queda el hueco de debajo, de 0 a 1."""
        out, hollow, pale = np.zeros(t.shape), np.zeros(t.shape), np.zeros(t.shape)
        for zc, wave, gate, strong in self.rims:
            on = strong * ss(-0.75, 0.55, gate(t, 0 * z))
            d = z - zc - 0.16 * min(1.0, self.w / 0.6) * wave(t, 0 * z)  # metros por encima del reborde
            size = 0.10 + 0.20 * self.w
            out += on * np.where(d < 0, np.exp(-((d / (1.9 * size)) ** 2)), np.exp(-((d / (0.20 * size)) ** 2)))
            hollow += on * np.exp(-(((d - 0.34 * size) / (0.26 * size)) ** 2))
            pale += on * np.where(d < 0, np.exp(-((d / (0.75 * size)) ** 2)), 0.0)
        return out, hollow, pale

    def radius(self, t, z):
        """Radio en cada ángulo y altura, en metros."""
        t, z = np.broadcast_arrays(np.asarray(t, float), np.asarray(z, float))
        s = np.clip(z / self.h, 0, 1)
        a = t + self.twist * z + 0.10 * self.lump(t, z)
        r = self.w / 2 * (1 - (1 - self.tip) * s**0.9) * (1 + 0.07 * self.swell(z) * ss(0, 0.8, z) + self.belly * np.sin(pi * s) ** 2)
        r = r * (1 + self.club * np.exp(-(((self.h - z - 0.75 * self.w) / (0.9 * self.w)) ** 2)))
        foot = np.exp(-np.clip(z, 0, None) / (0.40 * self.w + 0.05))
        rib = self.rib(a, z)
        furrow = np.exp(-((rib / 0.24) ** 2))  # surco donde dos haces se tocan
        bulk = np.abs(rib) ** 0.6
        up = ss(self.h, self.h - 1.2 * self.w - 0.2, z)  # hacia la punta, la piel es más lisa
        r = r * (1 + self.flare * foot * (0.75 + 0.65 * np.clip(rib, -1.1, 1.5)))
        calm = 0.30 + 0.70 * ss(0.5, 2.6, z)  # abajo manda el haz, no el bulto: que parezca raíz y no carne
        r = r * (1 + self.folds * (0.055 * calm * self.lump(t, z) + (0.35 + 0.65 * up) * (0.075 * bulk - 0.085 * furrow) + 0.013 * up * self.rib2(a, z) + 0.030 * calm * self.knob(t, z)))
        # Arrugas cruzadas del pie. Las publicadas son de un centímetro y van en la imagen; aquí, solo una huella.
        low = ss(1.9 * self.w + 0.35, 0.12, z) * ss(0.0, 0.10, z)
        r = r * (1 - self.folds * low * 0.014 * np.exp(-((self.sag(t, z) / 0.20) ** 2)))
        out, hollow, _ = self.rim(t, z)
        r = r * (1 + self.folds * (0.150 * out - 0.050 * hollow))
        for a0, z0, z1, wander, deep in self.cracks:
            off, on = self.gap(t, z, r, a0, z0, z1, wander)
            r = r - on * deep * np.exp(-((off / 0.030) ** 2)) + on * deep * 0.40 * np.exp(-(((off - 0.085) / 0.050) ** 2))
        for a0, zc, size, high in self.pits:
            off = np.hypot(((t - a0 + pi) % tau - pi) * r, (z - zc) * 0.8) / size
            r = r - high * size * np.exp(-(off**2) * 1.4)
        return r + 0.0012 * self.fine(t, z) * min(1, self.w / 0.5)

    def gap(self, t, z, r, a0, z0, z1, wander):
        """Distancia a una grieta, en metros, y cuánto está abierta ahí."""
        mid = a0 + 0.5 * wander(z) * min(1, 0.45 / self.w) - self.twist * z
        off = np.abs((t - mid + pi) % tau - pi) * r
        return off / (0.5 + 0.8 * np.clip(np.sin(pi * np.clip((z - z0) / (z1 - z0), 0, 1)), 0.05, 1)), ss(z0, z0 + 0.3, z) * ss(z1, z1 - 0.4, z)

    def axis(self, z):
        """Cuánto se aparta el eje de la vertical a cada altura."""
        s = np.clip(np.asarray(z, float) / self.h, 0, 1)
        return [self.lean[k] * s**1.6 + self.bend * self.h * 0.35 * (self.wander[k](z) - self.wander[k](0.0) * (1 - s)) * ss(0, 0.30, s) for k in (0, 1)]

    # --- Color ----------------------------------------------------------------------------------
    def phase(self, t, z):
        """En qué parte de su tramo cae cada punto: 0 recién nacido del de abajo y 1 en el reborde."""
        low, out = np.zeros(t.shape), np.zeros(t.shape)
        for zc, wave, *_ in [*self.rims, (self.h, lambda t, z: 0 * t)]:
            top = zc + 0.16 * min(1.0, self.w / 0.6) * wave(t, 0 * z)
            out = np.where(z > low, np.clip((z - low) / np.maximum(top - low, 0.05), 0, 1), out)
            low = top
        return out

    def color(self, t, z):
        """Tono que multiplica a la imagen. Lo que crece es crema; al hacerse viejo pasa a ocre, a óxido y a gris pardo."""
        t, z = np.broadcast_arrays(np.asarray(t, float), np.asarray(z, float))
        a = t + self.twist * z + 0.10 * self.lump(t, z)
        s = np.clip(z / self.h, 0, 1)
        patch = self.patch(t, z)
        # Edad de la piel, de 0 a 1: baja hacia la punta y, en cada tramo, hacia su reborde.
        old = 0.42 + 0.58 * self.age - (0.15 if self.fallen else 0.80) * s**1.3 + 0.10 * patch
        band = 0.16 + 0.42 * ss(0.12, 0.75, s)
        old = old + band * (0.62 - 1.25 * self.phase(t, z) ** 1.7)
        if not self.fallen:
            old = old - 1.1 * ss(self.h - 0.5 - 0.9 * self.w, self.h - 0.10, z)
        c = np.stack([np.interp(old, *q) for q in PALETTE], -1)
        _, hollow, pale = self.rim(t, z)
        c = c * (1 - 0.55 * np.clip(pale, 0, 1)[..., None]) + CREAM * (0.55 * np.clip(pale, 0, 1) * (1.0 - 0.45 * np.clip(old, 0, 1)))[..., None]
        dark = np.clip(0.74 * np.exp(-((self.rib(a, z) / 0.22) ** 2)) * (0.35 + 0.65 * ss(1.0, 0.75, s)) + 0.85 * hollow, 0, 0.88)[..., None]
        c = c * (1 - dark) + UMBER * dark
        run = 0.50 * ss(0.35, 1.5, self.stain(a, z * 0.5))[..., None]  # chorreones
        c = c * (1 - run * np.array([0.46, 0.55, 0.58]))
        r = self.w / 2 * (1 - (1 - self.tip) * s)
        for a0, z0, z1, wander, _ in self.cracks:  # por dentro, la carne es clara y anaranjada
            off, on = self.gap(t, z, r, a0, z0, z1, wander)
            k = (on * np.exp(-((off / 0.040) ** 2)))[..., None]
            c = c * (1 - 0.85 * k) + np.array([0.72, 0.38, 0.20]) * 0.85 * k
        if self.fallen:
            return np.clip(c * self.tone * (1 + 0.04 * self.fine(t, z)[..., None]), 0.03, 1.55)
        film = (ss(0.1, 1.3, self.stain(t + 1.3, z * 0.7) + 1.2 * ss(1.7, 0.05, z) - 0.40) * 0.70)[..., None]  # verdín
        c = c * (1 - film) + c * np.array([0.66, 0.88, 0.42]) * film
        wet = ss(0.85, 0.04, z + 0.16 * patch - 0.25 * self.w)[..., None]
        return np.clip(c * (1 - 0.50 * wet) * self.tone * (1 + 0.04 * self.fine(t, z)[..., None]), 0.03, 1.55)

    # --- Superficie -----------------------------------------------------------------------------
    def skin(self, sides, rings, sink=0.3, close=True):
        """Puntos, colores, ángulos y alturas de la piel, de abajo arriba, con la punta redondeada como un dedo."""
        cap = min(self.point * self.w, 0.34 * self.h)
        z = np.r_[-sink, np.linspace(0, self.h - (cap if close else 0), rings)]
        if close:
            z = np.r_[z, self.h - cap * (1 - np.sin(np.linspace(0, pi / 2, 18)[1:]))]
        t = np.arange(sides) / sides * tau
        T, Z = np.meshgrid(t, z)
        r = self.radius(T, np.clip(Z, 0, None))
        if close:  # la punta se afina y se cierra; los haces acaban en lóbulos, unos más altos que otros
            u = np.clip((Z - (self.h - cap)) / cap, 0, 1)
            lobe = np.clip(self.rib(T, 0 * Z + self.h), -1.2, 1.2)
            r = r * np.clip(1 - u**2.1, 0.0004, 1) ** 0.54 * (1 + 0.17 * np.sin(pi * u) * lobe)
            high = 0.10 * self.w * 4 * u * (1 - u) * lobe
        else:
            high = 0.0
        ax, ay = self.axis(np.clip(Z, 0, None))
        return np.dstack([ax + r * np.cos(T), ay + r * np.sin(T), Z + high]), self.color(T, Z), T, Z
