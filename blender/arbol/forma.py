"""La forma del árbol del Roraima: tronco, ramas y copa. Se guarda en `data/arbol/` y `build.py` la lleva a Blender.

    .venv/bin/python -I blender/arbol/forma.py [madera] [copa]

- **La madera** nace del contorno real de la montaña, sube hasta hacerse redonda y se abre en ramas. Todo es un
  campo de distancia (`campo.py`), así que tronco y ramas se funden como en un árbol de verdad.
- **La corteza** son placas alargadas que siguen la fibra, con grietas hondas entre ellas.
- **La copa** son masas de follaje al final de cada rama, con huecos por los que se ven las ramas y el cielo.
"""

import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import plan as P  # noqa: E402
from campo import Box, Noise, blend, cone, normals, only, pieces, plates, relax, scatter, skin, spread  # noqa: E402
from comun import place  # noqa: E402
from comun.fields import smoothstep  # noqa: E402
from vestir import by_axis, carry, charts, flatten, layers, lighten, mixed, refine, rim_of  # noqa: E402

place.choose("pemon")
OUT = place.DATA
COLUMNS = 1400  # puntos del contorno, repartidos por igual


# --- El tronco: del contorno de la montaña a un círculo -------------------------------------------
class Trunk:
    """Anillos del tronco. `ring(z)` da el contorno a esa altura: abajo es la montaña y arriba, redondo."""

    def __init__(self):
        rim = np.load(OUT / "contornos-pemon.npz")["roraima"]
        run = np.r_[0, np.cumsum(np.hypot(*np.diff(np.r_[rim, rim[:1]], axis=0).T))]
        at = np.arange(COLUMNS) / COLUMNS * run[-1]
        self.rim = np.stack([np.interp(at, run, np.r_[rim[:, k], rim[0, k]]) for k in (0, 1)], 1)
        x, y = self.rim.T
        x1, y1 = np.roll(x, -1), np.roll(y, -1)
        cross = x * y1 - x1 * y
        self.middle = np.array([((x + x1) * cross).sum(), ((y + y1) * cross).sum()]) / (3 * cross.sum())
        # Hacia dónde mira cada columna cuando el tronco ya es redondo: su rumbo, sin que nunca dé marcha atrás.
        a = np.unwrap(np.arctan2(x - self.middle[0], y - self.middle[1]))
        turn = np.sign(a[-1] - a[0])
        a = a * turn
        three = np.r_[a - 2 * np.pi, a, a + 2 * np.pi]
        up, down = np.maximum.accumulate(three), np.minimum.accumulate(three[::-1])[::-1]
        a = ndi.gaussian_filter1d((up + down) / 2 + np.linspace(0, 0.3, len(three)), 22)[COLUMNS:2 * COLUMNS] - 0.15
        self.way = np.stack([np.sin(a * turn), np.cos(a * turn)], 1)
        # Contrafuertes: una cresta en cada saliente de la montaña y otras entre medias, con vaguadas redondas.
        out = ndi.gaussian_filter1d(np.hypot(*(self.rim - self.middle).T), 12, mode="wrap")
        tips = [i for i in range(COLUMNS) if out[i] == out[np.arange(i - 60, i + 61) % COLUMNS].max()]
        rng = np.random.default_rng(12)
        ridges = list(tips)
        for a0, a1 in zip(tips, tips[1:] + [tips[0] + COLUMNS]):
            n = max(1, round((a1 - a0) / rng.uniform(58, 84)))
            ridges += [(a0 + (a1 - a0) * (k + rng.uniform(-0.2, 0.2)) / n) for k in range(1, n)]
        ridges = np.sort(np.array(ridges) % COLUMNS)
        self.ridges, self.fold = ridges, np.zeros(COLUMNS)
        for a0, a1 in zip(ridges, np.r_[ridges[1:], ridges[0] + COLUMNS]):
            i = np.arange(int(np.ceil(a0)), int(np.ceil(a1)))
            t = ((i - a0) / (a1 - a0)) ** rng.uniform(0.8, 1.25)
            self.fold[i % COLUMNS] = np.sin(np.pi * t) ** 1.5 * rng.uniform(0.7, 1.2)
        z, t, r = np.array(P.TRUNK, float).T
        self.round, self.radius = PchipInterpolator(z, t), PchipInterpolator(z, r)
        self.depth = PchipInterpolator([2700, 2760, 3100, 3700, 4400, 5200, 6500, 8000, 9300], [0, 0.0, 0.055, 0.125, 0.15, 0.12, 0.075, 0.05, 0.04])
        self.low, self.high = z[0], z[-1]
        # Al subir, los salientes finos de la montaña se van quedando atrás, como raíces.
        self.soft = [0, 3, 7, 14, 26, 45, 70]
        self.rims = np.stack([self.rim] + [np.stack([ndi.gaussian_filter1d(self.rim[:, k], s, mode="wrap") for k in (0, 1)], 1) for s in self.soft[1:]])

    def axis(self, z):
        """Por dónde pasa el corazón del tronco a esa altura."""
        t = float(self.round(z))
        return self.middle * (1 - t) + np.array(P.AXIS) * t

    def ring(self, z):
        z = np.clip(z, self.low, self.high)
        t, r = float(self.round(z)), float(self.radius(z))
        s = np.interp(z, [2700, 2760, 2950, 3300, 3900, 4800, 6000], [0, 0.4, 5, 15, 32, 55, 70])
        k = min(int(np.searchsorted(self.soft, s, "right")) - 1, len(self.soft) - 2)
        q = (s - self.soft[k]) / (self.soft[k + 1] - self.soft[k])
        rim = self.rims[k] * (1 - q) + self.rims[k + 1] * q
        fold = 1 - float(self.depth(z)) * self.fold
        axis = self.middle * (1 - t) + np.array(P.AXIS) * t
        return axis + (rim - self.middle) * ((1 - t) * fold)[:, None] + self.way * (r * t * fold)[:, None]

    def field(self, box):
        """Mete el tronco en la cuadrícula, piso a piso."""
        fine = 2
        step = box.step / fine
        w, h = (box.shape[0] - 1) * fine + 1, (box.shape[1] - 1) * fine + 1
        for k, z in enumerate(box.z):
            if z > self.high + 400:
                break
            p = self.ring(z)
            q = [((x - box.low[0]) / step * 4 + 2, (y - box.low[1]) / step * 4 + 2) for x, y in p]
            im = Image.new("L", (w * 4, h * 4))
            ImageDraw.Draw(im).polygon(q, fill=255)
            cover = np.asarray(im.resize((w, h), Image.BOX), np.float32).T / 255
            full = cover > 0.5
            d = (ndi.distance_transform_edt(~full) - ndi.distance_transform_edt(full)).astype(np.float32)
            d = np.where(np.abs(d) <= 1, 0.5 - cover, d - 0.5 * np.sign(d)) * step
            thin = np.interp(z, [2760, 3050], [0, 105])  # fuera lo más delgado que esto: la cuadrícula lo dejaría a trozos
            if thin > step:
                core = ndi.distance_transform_edt(d > -thin) * step - thin
                d = np.where(d > -thin, np.maximum(d, core), d)
            if z > self.high:
                d = np.maximum(d, z - self.high)
            box.field[:, :, k] = d[::fine, ::fine]


# --- La copa: dónde va cada masa de follaje --------------------------------------------------------
def masses(seed=5):
    """Centros, tamaños e inclinación de las masas: grandes repartidas sobre una cúpula, otras menores en los huecos y unas cuantas por dentro."""
    rng = np.random.default_rng(seed)
    a, b, base = 6050.0, 3650.0, 7700.0
    n = 12000
    u = rng.uniform(-0.07, 1, n)  # seno de la elevación
    f = rng.uniform(0, 2 * np.pi, n)
    c = np.sqrt(1 - u * u)
    way = np.c_[c * np.cos(f), c * np.sin(f), u]
    # Un árbol de verdad no es una media naranja: hay lados que se alargan y otros que se quedan cortos.
    size = 1 + 0.10 * Noise(70)(way * [1, 1, 1.4] + 5, 0.75)
    dome = way * [a, a, b] * size[:, None] + [0, 0, base]
    keep = rng.random(n) < np.sqrt((c * b) ** 2 + (u * a) ** 2) / a  # que salgan repartidas por superficie
    dome, way = dome[keep], way[keep]
    pick = list(scatter(dome, 2420.0, seed))
    wide = list(rng.uniform(1240, 1640, len(pick)))
    for low, high, room, share in ((820, 1180, 0.90, 1.0), (480, 760, 0.95, 0.75)):
        for q in rng.permutation(len(dome)):
            r = rng.uniform(low, high)
            if (np.linalg.norm(dome[pick] - dome[q], axis=1) > room * (np.array(wide) + r)).all() and rng.random() < share:
                pick.append(q)
                wide.append(r)
    wide = np.array(wide)
    at = dome[pick] + rng.normal(0, [110, 110, 170], (len(pick), 3))
    out = way[pick] / [a, a, b]
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    up = out * 0.42 + np.array([0, 0, 0.58])
    k = 9
    turn = np.arange(k) / k * 2 * np.pi + rng.normal(0, 0.16, k)
    far = rng.uniform(3000, 5000, k)
    inner = np.c_[P.AXIS[0] + far * np.cos(turn), P.AXIS[1] + far * np.sin(turn), rng.uniform(7650, 8300, k)]
    at, wide = np.r_[at, inner], np.r_[wide, rng.uniform(700, 940, k)]
    up = np.r_[up, np.tile([0, 0, 1.0], (k, 1))]
    up /= np.linalg.norm(up, axis=1, keepdims=True)
    return at, wide, up


# --- Las ramas ------------------------------------------------------------------------------------
class Limbs:
    """Ramas que buscan cada masa de follaje por el camino que menos madera gasta, y engordan con lo que llevan encima."""

    FROM = np.arange(5250, 8900, 130.0)  # alturas del tronco de las que pueden salir
    CLIMB = 0.5  # cuánto suben, como poco, al salir de él
    END = (0.75, 0.35)  # cómo llegan a su punta: hacia fuera y hacia arriba
    THICK = 118

    def __init__(self, trunk, tips, wide, seed=3):
        rng = np.random.default_rng(seed)
        self.at, self.parent, self.run, self.way = [], [], [], []
        for k, z in enumerate(self.FROM):
            self._add((*trunk.axis(z), z), k - 1, (self.FROM[1] - self.FROM[0]) * k * 0.4, (0, 0, 1))
        self.stem = len(self.FROM)
        left = list(range(len(tips)))
        self.ends = {}
        while left:
            at, run, way = np.array(self.at), np.array(self.run), np.array(self.way)
            gap = tips[left][:, None] - at[None]
            far = np.linalg.norm(gap, axis=2)
            flat = np.hypot(gap[..., 0], gap[..., 1])
            cost = far + 0.62 * run[None]
            cost += 1500 * np.clip(self.CLIMB - (gap[..., 2] / np.maximum(flat, 1)), 0, 2) * (np.arange(len(at)) < self.stem)  # del tronco salen hacia arriba
            cost += 1400 * np.clip(0.55 - (gap * way[None]).sum(2) / np.maximum(far, 1), 0, 2) * (np.arange(len(at)) >= self.stem)  # y no dan la vuelta
            cost += 5e4 * (far < 500)
            i, j = np.unravel_index(cost.argmin(), cost.shape)
            tip = left.pop(i)
            self.ends[tip] = self._grow(j, tips[tip], rng)
        self.at, self.parent = np.array(self.at), np.array(self.parent)
        self._settle()
        self._thick(wide)

    def _add(self, at, parent, run, way):
        self.at.append(tuple(map(float, at)))
        self.parent.append(parent)
        self.run.append(run)
        self.way.append(tuple(way))
        return len(self.at) - 1

    def _grow(self, j, tip, rng):
        """Añade una rama curva: sale siguiendo a su madre, sube y se tiende hacia el final."""
        a, b = np.array(self.at[j]), np.array(tip)
        size = np.linalg.norm(b - a)
        way = np.array(self.way[j])
        flat = (b - a) * [1, 1, 0]
        flat /= max(np.linalg.norm(flat), 1)
        first = way * (0.35 if j < self.stem else 0.8) + (b - a) / size
        first /= np.linalg.norm(first)
        c1, c2 = a + first * size * 0.36, b - (flat * self.END[0] + np.array([0, 0, self.END[1]])) * size * 0.30
        n = max(3, int(size / 210))
        wave = rng.normal(0, 1, 3)
        t = np.linspace(0, 1, n + 1)[1:, None]
        p = (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * c1 + 3 * (1 - t) * t**2 * c2 + t**3 * b
        p += np.sin(np.pi * t) * np.sin(t * rng.uniform(5, 9) + wave[0]) * size * 0.030 * wave / np.linalg.norm(wave)
        last, run, before = j, self.run[j], a
        for q in p:
            step = q - before
            run += np.linalg.norm(step)
            last = self._add(q, last, run, step / np.linalg.norm(step))
            before = q
        return last

    def _settle(self):
        """Afloja las esquinas donde se bifurcan."""
        n = len(self.at)
        fixed = np.zeros(n, bool)
        fixed[: self.stem] = True
        fixed[list(self.ends.values())] = True
        kids = np.arange(self.stem, n)
        up = self.parent[kids]
        for _ in range(3):
            total, count = np.zeros((n, 3)), np.zeros(n)
            np.add.at(total, up, self.at[kids])
            np.add.at(count, up, 1)
            total[kids] += self.at[up] * np.maximum(count[kids], 1)[:, None]
            count[kids] += np.maximum(count[kids], 1)
            mean = total / np.maximum(count, 1)[:, None]
            self.at = np.where((fixed | (count == 0))[:, None], self.at, 0.55 * self.at + 0.45 * mean)

    def _thick(self, wide):
        """Grueso de cada punto: el de todas las puntas que cuelgan de él, sumadas por superficie."""
        n = len(self.at)
        load = np.zeros(n)
        for tip, i in self.ends.items():
            load[i] = (wide[tip] / 1200) ** 2
        for i in range(n - 1, 0, -1):
            j = self.parent[i]
            load[j] += load[i] + 0.10 * np.linalg.norm(self.at[i] - self.at[j]) / 1000
        self.radius = self.THICK * np.maximum(load, 0.16) ** 0.53

    def chains(self):
        """Las ramas como listas de puntos, de una bifurcación a la siguiente. La más gorda sigue a su madre."""
        n = len(self.at)
        kids = [[] for _ in range(n)]
        for i in range(self.stem, n):
            kids[self.parent[i]].append(i)
        out, heads = [], [(j, i) for j in range(self.stem) for i in kids[j]]
        while heads:
            j, i = heads.pop()
            line = [j, i]
            while kids[i]:
                k = max(kids[i], key=lambda q: self.radius[q])
                heads += [(i, q) for q in kids[i] if q != k]
                line.append(k)
                i = k
            out.append(line)
        return out


# --- La madera ------------------------------------------------------------------------------------
STEP = 50.0


def notch(X, Y, Z, grow=0.0):
    """Cuña del corte: techo inclinado y dos costados, que bajan un poco más que la cima: el piso es la roca. Negativo dentro."""
    n = P.NOTCH
    a = np.radians(n["face"])
    out = (X - n["at"][0]) * np.sin(a) + (Y - n["at"][1]) * np.cos(a)
    side = (X - n["at"][0]) * np.cos(a) - (Y - n["at"][1]) * np.sin(a)
    return np.maximum.reduce(np.broadcast_arrays(n["floor"] - 60 - Z, (Z - roof(out)) * 0.76, np.abs(side) - half_mouth(out), -out - n["deep"])) - grow


def roof(out):
    """Altura del techo del corte según lo que se sale (positivo) o se entra (negativo) desde la boca."""
    n = P.NOTCH
    return n["floor"] + n["tall"] * np.interp(out, [-n["deep"], -0.6 * n["deep"], 0, 1600], [0.05, 0.40, 1.0, 2.3])


def half_mouth(out):
    n = P.NOTCH
    return n["wide"] / 2 * np.interp(out, [-n["deep"], 0, 1600], [0.66, 1.0, 1.25])


def chains_field(box, limbs, lines, bump):
    """Las ramas, cada una fundida con las anteriores."""
    whole = np.full(box.shape, 9e3, np.float32)
    for line in lines:
        p, r = limbs.at[line].copy(), limbs.radius[line].copy()
        r[0] = r[1]
        run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        r = r * (1 + 0.55 * np.exp(-run / (1.3 * r[1])))  # cuello donde nace
        r[-1] *= 0.7
        room = r.max() + 420
        part, (X, Y, Z) = box.cut(p.min(0) - room, p.max(0) + room)
        d = np.full(np.broadcast_shapes(X.shape, Y.shape, Z.shape), 9e3, np.float32)
        for a, b, ra, rb in zip(p, p[1:], r, r[1:]):
            near, (x, y, z) = box.cut(np.minimum(a, b) - max(ra, rb) - 420, np.maximum(a, b) + max(ra, rb) + 420)
            inner = tuple(slice(max(n.start, q.start) - q.start, min(n.stop, q.stop) - q.start) for n, q in zip(near, part))
            d[inner] = np.minimum(d[inner], cone(x, y, z, a, b, ra, rb).astype(np.float32))
        whole[part] = blend(whole[part], d, float(np.clip(0.55 * r[1], 50, 220)))
    # Nudos y curvas: el grueso cambia un poco.
    part = np.abs(whole) < 500
    at = np.argwhere(part)
    whole[part] += (34 * bump(box.low + at * box.step, 620, 2)).astype(np.float32)
    return whole


class Bark:
    """Dónde está cada punto de la madera: en qué columna y a qué altura del tronco, o en qué rama, a cuánto de su base y hacia qué lado."""

    def __init__(self, trunk, limbs, lines):
        self.heights = np.arange(trunk.low, trunk.high + 1, 50.0)
        self.rings = np.stack([np.c_[trunk.ring(z), np.full(COLUMNS, z)] for z in self.heights])
        self.round = np.linalg.norm(np.diff(self.rings, axis=1, append=self.rings[:, :1]), axis=2).sum(1)
        climb = np.linalg.norm(np.diff(self.rings, axis=0), axis=2)
        self.climb = np.vstack([np.zeros(COLUMNS), np.cumsum(climb, 0)])
        around = np.linalg.norm(np.diff(self.rings, axis=1, append=self.rings[:, :1]), axis=2)
        self.along = np.c_[np.zeros(len(self.heights)), np.cumsum(around, 1)]  # metros recorridos por cada anillo
        self.up = np.gradient(self.rings, axis=0)
        self.up /= np.linalg.norm(self.up, axis=2, keepdims=True)
        self.trunk_tree = cKDTree(self.rings.reshape(-1, 3))
        at, way, side, run, size, who = [], [], [], [], [], []
        for k, line in enumerate(lines):
            p, r = limbs.at[line], limbs.radius[line]
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
            u = np.linspace(0, s[-1], max(4, int(s[-1] / 40)))
            q = np.stack([ndi.gaussian_filter1d(np.interp(u, s, p[:, c]), 3, mode="nearest") for c in range(3)], 1)
            d = np.gradient(q, axis=0)
            d /= np.linalg.norm(d, axis=1, keepdims=True)
            a = np.cross(d[0], [0, 0, 1.0] if abs(d[0][2]) < 0.9 else [1.0, 0, 0])
            frame = []
            for w in d:  # un costado que no gira a lo largo de la rama
                a = a - w * (a @ w)
                a /= np.linalg.norm(a)
                frame.append(a)
            at.append(q), way.append(d), side.append(np.array(frame)), run.append(u), size.append(np.interp(u, s, np.r_[r[1], r[1:]])), who.append(np.full(len(u), k))
        self.at, self.way, self.side, self.run, self.size, self.who = (np.concatenate(q) for q in (at, way, side, run, size, who))
        self.limb_tree = cKDTree(self.at)

    def on_trunk(self, p):
        """Piso, columna (con decimales) y dirección de la madera."""
        i = self.trunk_tree.query(p)[1]
        row, column = i // COLUMNS, i % COLUMNS
        here = self.rings[row, column]
        ahead = self.rings[row, (column + 1) % COLUMNS] - self.rings[row, (column - 1) % COLUMNS]
        size = np.linalg.norm(ahead, axis=1)
        return row, column + np.clip(((p - here) * ahead).sum(1) / np.maximum(size, 1) / np.maximum(size / 2, 0.5), -3, 3), self.up[row, column]

    def on_sheet(self, p):
        """Lo mismo, con decimales en las dos: cambia poco a poco de un punto a otro."""
        i = self.trunk_tree.query(p)[1]
        row, column = i // COLUMNS, i % COLUMNS
        here = self.rings[row, column]
        a = (self.rings[row, (column + 1) % COLUMNS] - self.rings[row, (column - 1) % COLUMNS]) / 2
        last = len(self.heights) - 1
        low, high = np.maximum(row - 1, 0), np.minimum(row + 1, last)
        b = (self.rings[high, column] - self.rings[low, column]) / (high - low)[:, None]
        d = p - here
        aa, bb, ab, da, db = (a * a).sum(1), (b * b).sum(1), (a * b).sum(1), (d * a).sum(1), (d * b).sum(1)
        det = np.maximum(aa * bb - ab**2, 1e-6)
        return np.clip(row + np.clip((aa * db - ab * da) / det, -1, 1), 0, last), column + np.clip((bb * da - ab * db) / det, -2, 2)

    def spread_out(self, row, column, centre):
        """Metros de tela: cuánto se aparta un punto de la columna `centre` siguiendo su anillo, y cuánto ha subido."""
        r = np.clip(row.astype(int), 0, len(self.heights) - 2)
        q = row - r

        def along(k, c):
            c = np.mod(c, COLUMNS)
            j = np.floor(c).astype(int)
            return self.along[k, j] * (1 - c + j) + self.along[k, j + 1] * (c - j)

        def apart(k):
            whole = self.along[k, -1]
            return np.mod(along(k, column) - along(k, centre) + whole / 2, whole) - whole / 2

        c = np.mod(column, COLUMNS)
        j = np.floor(c).astype(int)
        rise = lambda k: self.climb[k, j] * (1 - c + j) + self.climb[k, (j + 1) % COLUMNS] * (c - j)  # noqa: E731
        return apart(r) * (1 - q) + apart(r + 1) * q, rise(r) * (1 - q) + rise(r + 1) * q

    def on_limb(self, p, many=6):
        """El punto del eje más cercano, contando lo gruesa que es cada rama."""
        far, i = self.limb_tree.query(p, k=many)
        best = (far - self.size[i]).argmin(1)
        i = i[np.arange(len(p)), best]
        return i, self.way[i]


def wood():
    """Tronco y ramas en una sola piel, con el corte ya hecho y las placas de corteza talladas."""
    t0 = time.time()
    trunk = Trunk()
    at, wide, up = masses()
    limbs = Limbs(trunk, at - up * (wide * 0.12)[:, None], wide)
    lines = limbs.chains()
    bump = Noise(21)
    box = Box((-7000, -7000, 2560), (7100, 7400, 11700), STEP)
    trunk.field(box)
    trunk_field = box.field.copy()
    limb_field = chains_field(box, limbs, lines, bump)
    box.field = blend(trunk_field, limb_field, 260)
    whole = box.field.copy()
    X, Y, Z = np.meshgrid(box.x, box.y, box.z, indexing="ij", sparse=True)
    box.field = np.maximum(box.field, -notch(X, Y, Z)).astype(np.float32)
    print("campos", round(time.time() - t0, 1), box.shape)
    v, f = skin(box)
    print("piel", len(v), len(f), round(time.time() - t0, 1))
    v = relax(v, f, 1, 0.4)
    cut = np.abs(notch(*v.T)) < 45
    cut &= box.at(v, whole) < -55  # caras del corte: las hace `corte`, con sus tajos
    n = normals(relax(v, f, 8, 0.6), f)  # la corteza se talla sobre la forma lisa: así las crestas no se rompen
    bark = Bark(trunk, limbs, lines)
    row, column, grow = bark.on_trunk(v)
    i, way = bark.on_limb(v)
    share = smoothstep(-160, 160, box.at(v, trunk_field) - box.at(v, limb_field))  # 0 en el tronco y 1 en la rama
    way = way * np.sign((way * grow).sum(1) + 1e-6)[:, None]
    along = grow * (1 - share)[:, None] + way * share[:, None]
    along -= n * (along * n).sum(1)[:, None]
    along /= np.maximum(np.linalg.norm(along, axis=1, keepdims=True), 1e-6)
    size = np.interp(v[:, 2], [2700, 3300, 4500, 7000], [250, 220, 180, 150]) * (1 - share) + np.clip(0.42 * bark.size[i], 60, 150) * share
    bent = v + size[:, None] * np.stack([0.30 * Noise(30 + k)(v / size[:, None], 1.6) + 0.55 * Noise(33 + k)(v / size[:, None], 7) for k in range(3)], 1)
    seeds = scatter(v, size * 1.5, 8)
    plate, crack, middle = plates(bent, along, size, seeds, 5.0, 36)
    rng = np.random.default_rng(4)
    tone = rng.normal(0, 1, len(seeds))
    groove = smoothstep(0.0, 0.5, crack)  # 0 en el fondo de la grieta
    across = np.cross(n, along)
    fibre = Noise(40)(np.c_[(v * across).sum(1), (v * along).sum(1) / 7, share * 700], 120, 2)
    ridge = 1 - np.abs(Noise(41)(np.c_[(v * across).sum(1), (v * along).sum(1) / 9, share * 900], 330))
    rise = (groove - 1) * 0.42 * size + 0.10 * size * np.clip(tone[plate], -1.5, 1.5) * groove + 0.10 * size * fibre + 0.22 * size * (ridge - 0.7)
    foot = smoothstep(2720, 3100, v[:, 2])
    rise = np.where(rise > 0, rise * foot, rise * (0.35 + 0.65 * foot))
    calm = smoothstep(20, 170, cKDTree(v[cut]).query(v, distance_upper_bound=200)[0].clip(0, 200)) * ~cut  # el borde del corte, sin tallar
    moved = relax(v + n * (rise * calm)[:, None], f, 1, 0.25)
    print("placas", len(seeds), round(time.time() - t0, 1))
    np.savez(OUT / "madera-fina.npz", base=v, v=moved, f=f, groove=groove, tone=tone[plate], share=share, cut=cut, plate=plate, crack=crack, fibre=fibre, deep=box.at(v, whole))
    np.savez(OUT / "esqueleto.npz", at=limbs.at, parent=limbs.parent, radius=limbs.radius, stem=limbs.stem, mass=at, wide=wide, up=up)
    return moved, f


# --- El follaje ----------------------------------------------------------------------------------
LEAF_STEP = 62.0


def lump(box, at, frame, r, high, low, k):
    """Suma a la cuadrícula un bulto aplastado: `r` de radio, `high` hacia arriba y `low` hacia abajo, fundido en `k` metros."""
    room = r * 1.25 + k + 130
    part, (X, Y, Z) = box.cut(at - room, at + room)
    X, Y, Z = X - at[0], Y - at[1], Z - at[2]
    x, y, z = (frame[i][0] * X + frame[i][1] * Y + frame[i][2] * Z for i in range(3))
    tall = np.where(z > 0, high, low)
    k0 = np.sqrt((x**2 + y**2) / r**2 + (z / tall) ** 2)
    k1 = np.sqrt((x**2 + y**2) / r**4 + (z / tall**2) ** 2)
    d = (k0 * (k0 - 1) / np.maximum(k1, 1e-6)).astype(np.float32)
    box.field[part] = blend(box.field[part], d, k)


def crown_field(box, at, wide, up, seed=9):
    """Cada masa es una meseta de follaje: ancha y baja, hecha de bultos aplastados que llevan encima otros menores."""
    rng = np.random.default_rng(seed)
    for c, w, z_axis in zip(at, wide, up):
        x_axis = np.cross(z_axis, [0.3, 1.0, 0.1])
        x_axis /= np.linalg.norm(x_axis)
        frame = np.stack([x_axis, np.cross(z_axis, x_axis), z_axis])
        lump(box, c, frame, 0.74 * w, 0.34 * w, 0.15 * w, 60)
        n = int(rng.integers(9, 14))
        for k in range(n):
            far = w * (0.84 * np.sqrt((k + 0.6) / n) + rng.uniform(-0.07, 0.12))
            turn = k * 2.39996 + rng.normal(0, 0.4)
            r = w * rng.uniform(0.25, 0.46) * (1.08 - 0.25 * far / w)
            lift = 0.32 * w * np.sqrt(max(0, 1 - (far / (1.02 * w)) ** 2)) - 0.13 * w * (far / w) ** 2 + rng.normal(0, 0.06) * w
            here = c + np.array([far * np.cos(turn), far * np.sin(turn), lift]) @ frame
            high = r * rng.uniform(0.52, 0.78)
            lump(box, here, frame, r, high, 0.38 * r, 0.24 * r)
            for _ in range(int(rng.integers(3, 6))):
                q = r * rng.uniform(0.32, 0.55)
                if q < 105:
                    continue
                e, g = rng.uniform(0.05, 1.0), rng.uniform(0, 2 * np.pi)
                e = np.sqrt(1 - e * e), e
                spot = np.array([0.86 * r * e[0] * np.cos(g), 0.86 * r * e[0] * np.sin(g), 0.80 * high * e[1]])
                lump(box, here + spot @ frame, frame, q, 0.78 * q, 0.5 * q, 0.22 * q)
    rough = Noise(50)
    near = np.abs(box.field) < 500
    p = box.low + np.argwhere(near) * box.step
    box.field[near] += (80 * rough(p, 900, 2) + 42 * rough(p + 9000, 330)).astype(np.float32)


def crown():
    """La copa entera: masas de follaje y, encima, el sitio de cada árbol suelto."""
    t0 = time.time()
    at, wide, up = masses()
    box = Box((-8500, -8500, 6300), (8600, 8600, 12900), LEAF_STEP)
    crown_field(box, at, wide, up)
    v, f = skin(box)
    print("follaje", len(at), "masas", len(v), len(f), round(time.time() - t0, 1))
    v = relax(v, f, 1, 0.5)
    group = np.bincount(place_of := pieces(f, len(v)))
    v, f, place_of = only(v, f, group[place_of[f[:, 0]]] > 700, place_of)  # sin migas sueltas
    n = normals(relax(v, f, 3, 0.6), f)
    np.savez(OUT / "copa-fina.npz", v=v, f=f, normal=n)
    np.savez(OUT / "copa-campo.npz", field=box.field.astype(np.float16), low=box.low, step=box.step)
    return v, f, n


def shades(p):
    """El verde de cada sitio de la selva: manchas de especies claras y oscuras. De 0 (oscuro) a 1 (claro)."""
    return np.clip(0.5 + 0.42 * Noise(60)(p, 1900, 2) + 0.30 * Noise(64)(p, 420, 2), 0, 1)


def trees(seed=14, wanted=21000):
    """Los árboles sueltos que forman la copa. Guarda sitio, ancho, clase (arriba o de costado) y tono de cada uno."""
    d = np.load(OUT / "copa-fina.npz")
    v, f, n = d["v"], d["f"], d["normal"]
    rng = np.random.default_rng(seed)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    tilt = n[f].mean(1)[:, 2]
    weight = area * smoothstep(-0.55, -0.05, tilt)
    some = rng.choice(len(f), 150_000, p=weight / weight.sum())
    s, t = np.sqrt(rng.random(len(some)))[:, None], rng.random(len(some))[:, None]
    p = a[some] * (1 - s) + b[some] * s * (1 - t) + c[some] * s * t
    way = n[f[some]].mean(1)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    size = 122 * np.exp(rng.normal(0, 0.30, len(p))) * (1 + 0.25 * Noise(65)(p, 1300))
    size = np.clip(size, 66, 260)
    pick = scatter(p, size * 0.74, seed)
    print("superficie que da al cielo", round(weight.sum() / 1e6), "km²; árboles", len(pick))
    pick = pick[:wanted]
    p, way, size = p[pick], way[pick], size[pick]
    side = way[:, 2] < 0.42
    at = p - way * (size * np.where(side, 0.10, 0.12))[:, None] - np.array([0, 0, 1.0]) * (size * np.where(side, 0.10, 0.02))[:, None]
    np.savez(OUT / "arboles.npz", at=at, size=size, side=side, tone=np.clip(shades(p) + rng.normal(0, 0.17, len(p)), 0, 1), way=way)
    print("de costado", int(side.sum()), "ancho medio", size.mean().round(1))


def dress_crown(wanted):
    """Aligera la copa, le da color y la reparte en trozos."""
    d = np.load(OUT / "copa-fina.npz")
    v, f = lighten(d["v"], d["f"], wanted)
    (n,) = carry(d["v"], v, d["normal"])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
    light = shades(v)
    c = np.tile([0.205, 0.258, 0.200], (len(v), 1))
    c = mixed(c, [0.335, 0.345, 0.220], smoothstep(0.55, 1.0, light))  # hoja clara
    c = mixed(c, [0.135, 0.195, 0.180], smoothstep(0.45, 0.0, light))  # hoja oscura
    c *= mixed(np.tile([0.62, 0.68, 0.76], (len(v), 1)), [1.0, 1.0, 1.0], smoothstep(-0.45, 0.25, n[:, 2]))
    plane, part = by_axis(v, f, n)
    tile, light = layers(flatten(v, f, plane, part), part, P.TILES["follaje"], 1)
    np.savez(OUT / "copa.npz", v=v, f=f, color=c, tile=tile, light=light, image="follaje")
    print("copa", len(v), "puntos", len(f), "triángulos", part.max() + 1, "trozos")


def pierce(v, f, *values):
    """Abre el hueco de Akúli: una elipse en la corteza de la proa sur. Guarda su centro y hacia dónde mira."""
    h = P.HOLLOW
    a = np.radians(h["face"])
    face, side = np.array([np.sin(a), np.cos(a), 0]), np.array([np.cos(a), -np.sin(a), 0])
    q = v - [*h["at"], h["floor"] + h["tall"] / 2]
    near = (np.abs(q @ side) < 60) & (np.abs(q[:, 2]) < 60)
    near &= q @ face > (q @ face)[near].max() - 130
    middle = v[near].mean(0)
    n = normals(relax(v, f, 6, 0.6), f)[np.linalg.norm(v - middle, axis=1) < 260].mean(0)
    n /= np.linalg.norm(n)
    one = np.cross([0, 0, 1.0], n)
    one /= np.linalg.norm(one)
    two = np.cross(n, one)
    half = np.array([h["wide"], h["tall"]]) / 2

    def ring(p):
        q = p - middle
        return np.where(np.abs(q @ n) < 330, np.hypot(q @ one / half[0], q @ two / half[1]), 9.0)

    for _ in range(2):
        v, f, *values = refine(v, f, (ring(v)[f] < 1.7).any(1), *values)
    r = ring(v)
    f = f[~(r[f] < 1).all(1)]
    edge = np.unique(rim_of(f))
    edge = edge[r[edge] < 1.0]
    q = v[edge] - middle
    grow = 1 / np.maximum(r[edge], 0.3)
    v[edge] += np.outer(q @ one * (grow - 1), one) + np.outer(q @ two * (grow - 1), two)
    np.savez(OUT / "hueco.npz", middle=middle, n=n, one=one, two=two, half=half, edge=v[edge])
    return only(v, f, np.ones(len(f), bool), *values)


def dress_wood(wanted):
    """Quita la madera que no se ve, aligera el resto y le da color: piedra al pie y corteza arriba."""
    trunk = Trunk()
    at, wide, up = masses()
    limbs = Limbs(trunk, at - up * (wide * 0.12)[:, None], wide)
    bark = Bark(trunk, limbs, limbs.chains())
    d = np.load(OUT / "madera-fina.npz")
    v, f = d["v"], d["f"]
    crown_ = np.load(OUT / "copa-campo.npz")
    box = Box(crown_["low"], crown_["low"] + 1, float(crown_["step"]))
    deep = box.at(v, crown_["field"].astype(np.float32))
    away = (deep < -150)[f].all(1) | d["cut"][f].all(1) | (v[f][:, :, 2].max(1) < 2625)
    names = ("groove", "tone", "share", "fibre", "base")
    v, f, *values = only(v, f, ~away, *(d[k] for k in names))
    v, f, *values = pierce(v, f, *values)
    v2, f = lighten(v, f, wanted)
    groove, tone, share, fibre, base = carry(v, v2, *values)
    v = v2
    row, column = bark.on_sheet(base)
    n = normals(v, f)
    c = np.tile([0.47, 0.47, 0.46], (len(v), 1))
    wash = Noise(61)(v, 1500, 2)
    c = mixed(c, [0.62, 0.60, 0.56], 0.5 * np.clip(wash, 0, 1))
    c = mixed(c, [0.34, 0.33, 0.34], 0.6 * np.clip(-wash, 0, 1))
    c *= np.clip(1 + 0.17 * tone + 0.10 * fibre, 0.55, 1.5)[:, None]
    moss = smoothstep(0.15, 0.75, n[:, 2] + 0.55 * Noise(62)(v, 520, 2)) * (0.30 + 0.70 * share)
    c = mixed(c, [0.24, 0.36, 0.20], 0.75 * moss)  # musgo y plantas donde la madera mira arriba
    stone = smoothstep(3500, 2760, v[:, 2] + 330 * Noise(63)(v, 800, 2)) * (1 - share)
    c = mixed(c, np.array([0.80, 0.86, 0.92]) * np.clip(1 + 0.12 * tone, 0.7, 1.3)[:, None], 0.72 * stone)  # al pie, el color de la arenisca
    c *= (0.30 + 0.70 * groove)[:, None]
    # Los trozos: gajos del tronco y tramos de rama, siempre con la fibra hacia arriba.
    middle = base[f].mean(1)
    r, k = bark.on_sheet(middle)
    i, _ = bark.on_limb(middle)
    limb = share[f].mean(1) > 0.5
    gore = 56
    around = np.arctan2(((middle - bark.at[i]) * np.cross(bark.way[i], bark.side[i])).sum(1), ((middle - bark.at[i]) * bark.side[i]).sum(1))
    label = np.where(limb, 10**7 + bark.who[i] * 1000 + np.floor(bark.run[i] / 1900).astype(int) * 4 + np.floor((around + np.pi) / (2 * np.pi) * 3).clip(0, 2).astype(int),
                     np.floor(k % COLUMNS / gore).astype(int) * 10 + np.searchsorted([3300, 4200, 5500, 7100], middle[:, 2]))
    names, code = np.unique(label, return_inverse=True)
    part, kept = charts(f, code)
    label = names[kept]
    corner = f.ravel()
    each = np.repeat(label, 3)
    plane = np.zeros((len(corner), 2))
    on = each < 10**7
    p = corner[on]
    plane[on] = np.stack(bark.spread_out(row[p], column[p], each[on] // 10 * gore + gore / 2), 1)
    for who in np.unique((each[~on] - 10**7) // 1000):
        some = ~on & ((each - 10**7) // 1000 == who)
        mine = np.nonzero(bark.who == who)[0]
        q = base[corner[some]]
        j = mine[cKDTree(bark.at[mine]).query(q)[1]]
        d = q - bark.at[j]
        turn = np.arctan2((d * np.cross(bark.way[j], bark.side[j])).sum(1), (d * bark.side[j]).sum(1))
        want = ((each[some] - 10**7) % 1000 % 4 + 0.5) / 3 * 2 * np.pi - np.pi
        plane[some] = np.c_[((turn - want + np.pi) % (2 * np.pi) - np.pi) * bark.size[j], bark.run[j] + (d * bark.way[j]).sum(1)]
    tile, light = layers(flatten(v, f, plane.reshape(-1, 3, 2), part), part, P.TILES["corteza"], 2)
    # Tronco y ramas van aparte: así la página sabe que por debajo de las ramas se puede pasar.
    high = label >= 10**7
    tile, light = tile.reshape(-1, 3, 2), light.reshape(-1, 3, 2)
    for name, some in (("tronco", ~high), ("ramas", high)):
        v2, f2, c2 = only(v, f, some, c)
        t2, l2 = tile[some], light[some]
        if name == "tronco":
            flat, cells = floor()
            low = l2.reshape(-1, 2).max(0) + [40.0, 0.0]
            v2, c2 = np.r_[v2, flat], np.r_[c2, np.full((len(flat), 3), 0.02)]
            f2 = np.r_[f2, cells + len(v2) - len(flat)]
            patch = (flat[:, :2] - flat[:, :2].min(0))[cells] * 2e-5  # en la imagen de luz no necesita sitio: no se ve
            t2, l2 = np.r_[t2, patch], np.r_[l2, patch + low]
        np.savez(OUT / f"{name}.npz", v=v2, f=f2, color=c2, tile=t2.reshape(-1, 2), light=l2.reshape(-1, 2), image="corteza")
        print(name, len(v2), "puntos", len(f2), "triángulos")


def floor(step=420.0, low=2648.0):
    """El asiento del tronco, escondido bajo la cima: con él la página sabe que el árbol es macizo y no deja entrar a la cámara. Delante del corte no hay."""
    ring = np.load(OUT / "contornos-pemon.npz")["roraima"].astype(float)
    a = np.radians(P.NOTCH["face"])
    out, side = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
    x = np.arange(-P.HALF, P.HALF, step)
    gx, gy = (q.ravel() for q in np.meshgrid(x, x))
    mid = np.c_[gx, gy] + step / 2
    e = np.roll(ring, -1, 0)
    inside = np.zeros(len(mid), bool)
    for p, q in zip(ring, e):
        cross = (p[1] > mid[:, 1]) != (q[1] > mid[:, 1])
        inside ^= cross & (mid[:, 0] < (q[0] - p[0]) * (mid[:, 1] - p[1]) / (q[1] - p[1] + 1e-12) + p[0])
    away = cKDTree(np.concatenate([ring + (e - ring) * t for t in (0, 0.5)])).query(mid)[0]
    d = mid - P.NOTCH["at"]
    mouth = (np.abs(d @ side) < P.NOTCH["wide"] / 2 + 260) & (d @ out > -P.NOTCH["deep"] - 260)
    keep = inside & (away > 0.75 * step) & ~mouth
    q = np.c_[gx, gy][keep]
    corners = np.concatenate([q, q + [step, 0], q + [step, step], q + [0, step]])
    points, where = np.unique(corners.round(3), axis=0, return_inverse=True)
    a, b, c, d = where.reshape(4, -1)
    return np.c_[points, np.full(len(points), low)], np.r_[np.c_[a, b, c], np.c_[a, c, d]]


if __name__ == "__main__":
    what = sys.argv[1:] or ["madera"]
    if "esqueleto" in what:
        t0 = time.time()
        trunk = Trunk()
        at, wide, up = masses()
        limbs = Limbs(trunk, at - up * (wide * 0.12)[:, None], wide)
        lines = limbs.chains()
        print("masas", len(at), "ramas", len(lines), "del tronco", sum(q[0] < limbs.stem for q in lines), "grueso mayor", limbs.radius[limbs.stem:].max().round(),
              "contrafuertes", len(trunk.ridges), round(time.time() - t0, 1))
        np.savez(OUT / "prueba-esqueleto.npz", at=limbs.at, parent=limbs.parent, radius=limbs.radius, stem=limbs.stem, mass=at, wide=wide, up=up)
    if "madera" in what:
        wood()
    if "copa" in what:
        crown()
        trees()
    if "vestir" in what:
        dress_crown(46_000)
        dress_wood(64_000)
