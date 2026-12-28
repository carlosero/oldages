"""Reparto de copias y recorridos de lo que se mueve, y sitios de humo, agua que cae y luces.

Las posiciones van en las coordenadas del plano. Lo que se mueve no se coloca: sigue un recorrido.
"""

from math import cos, radians, sin

import bpy
import numpy as np
from mathutils import Vector

import plan as P
from comun import place
from comun.shapes import resample


def flat(at, digits=1):
    """Del plano al disco: los sitios sueltos viajan medidos desde el centro."""
    return [round(float(at[0]) - P.CENTER[0], digits), round(float(at[1]) - P.CENTER[1], digits), round(float(at[2]), digits)]


class Crowd:
    """Lista de copias, recorridos y efectos de una versión. Apoya cada copia en lo que haya debajo."""

    def __init__(self, relief, seed=100, water=None):
        self.relief, self.rng = relief, np.random.default_rng(seed)
        self.water = getattr(P, "WATER", None) if water is None else water
        self.margin = min(6.0, P.RADIUS * 0.05)  # lo que se aparta del borde del disco, para que nada cuelgue
        self.items, self.paths, self.movers, self.spots, self.above = [], {}, [], {}, {}
        self.graph = bpy.context.evaluated_depsgraph_get()
        self.scene = bpy.context.scene
        # Desde dónde se busca el suelo: por encima de lo más alto que haya.
        tops = [(o.matrix_world @ Vector(c)).z for o in self.scene.objects if o.type == "MESH" for c in o.bound_box]
        self.sky = max(400.0, max(tops, default=0.0) + 50.0)

    def floor(self, x, y, top=None):
        """Altura de la primera superficie que se encuentra bajando desde `top`."""
        hit, at, *_ = self.scene.ray_cast(self.graph, Vector((x - P.CENTER[0], y - P.CENTER[1], top or self.sky)), Vector((0, 0, -1)))
        return at.z if hit else float(self.relief.height(x, y))

    def clear(self, x, y, gap=0.4):
        """Si ahí se ve el terreno, sin ninguna obra encima."""
        return self.floor(x, y) < float(self.relief.height(x, y)) + gap

    def within(self, x, y):
        return np.hypot(x - P.CENTER[0], y - P.CENTER[1]) <= P.RADIUS - self.margin

    # --- Copias ---------------------------------------------------------------------------------
    def put(self, kind, x, y, turn=None, piece=None, scale=1.0, z=None, tint=None, top=None, lift=0.0, probe=None):
        """Coloca una copia. `probe` corre el punto donde se mide su luz, si el normal cae dentro de algo."""
        if not piece:
            raise ValueError(f"{kind}: falta decir de qué pieza es")
        if not self.within(x, y):
            return
        z = self.floor(x, y, top) if z is None else z
        turn = self.rng.uniform(0, 360) if turn is None else turn
        tint = self.rng.uniform(0.86, 1.1) if tint is None else tint
        self.items.append({"kind": kind, "at": (x, y, z), "turn": turn, "scale": scale, "tint": tint, "piece": piece, "lift": lift, "probe": probe})

    def spread(self, count, area, kinds, piece, ok=None, gap=1.6, **more):
        """Reparte copias al azar dentro de un rectángulo, sin que se pisen."""
        (x0, y0), (x1, y1) = area
        done = []
        for _ in range(count * 30):
            if len(done) >= count:
                break
            x, y = self.rng.uniform(x0, x1), self.rng.uniform(y0, y1)
            if (ok and not ok(x, y)) or any((x - a) ** 2 + (y - b) ** 2 < gap * gap for a, b in done):
                continue
            done.append((x, y))
            self.put(self.rng.choice(kinds), x, y, piece=piece, **more)

    def grow(self, count, kinds, piece, ok=None, gap=3.0, area=None, cluster=0.6, reach=None, scale=(0.8, 1.2), sink=0.1, clear=True, z=None):
        """Reparte plantas por todo el disco, o por un rectángulo. Aguanta miles.

        `ok(x, y)` dice dónde puede haber: devuelve sí o no, o la probabilidad de 0 a 1. `cluster` es la
        parte que nace a menos de `reach` metros de otra. Con `clear` no crecen encima de las obras.
        Devuelve cuántas colocó: si son menos de las pedidas, no cabían.
        """
        half = P.RADIUS - self.margin
        (x0, y0), (x1, y1) = area or ((P.CENTER[0] - half, P.CENTER[1] - half), (P.CENTER[0] + half, P.CENTER[1] + half))
        reach, cells, done, tried = reach or gap * 4, {}, [], 0
        while len(done) < count and tried < count * 40:
            tried += 1
            if done and self.rng.random() < cluster:
                a, b = done[self.rng.integers(len(done))]
                x, y = a + self.rng.normal(0, reach), b + self.rng.normal(0, reach)
            else:
                x, y = self.rng.uniform(x0, x1), self.rng.uniform(y0, y1)
            if not (x0 <= x <= x1 and y0 <= y <= y1 and self.within(x, y)):
                continue
            if ok and self.rng.random() >= float(ok(x, y)):
                continue
            i, j = int(x // gap), int(y // gap)
            near = [q for a in (-1, 0, 1) for b in (-1, 0, 1) for q in cells.get((i + a, j + b), ())]
            if any((x - a) ** 2 + (y - b) ** 2 < gap * gap for a, b in near) or (clear and not self.clear(x, y)):
                continue
            cells.setdefault((i, j), []).append((x, y))
            done.append((x, y))
            self.put(self.rng.choice(kinds), x, y, None, piece, self.rng.uniform(*scale), (float(self.relief.height(x, y)) if z is None else z) - sink)
        return len(done)

    # --- Recorridos -----------------------------------------------------------------------------
    def path(self, name, points, step=6.0, water=False, above=2.2, lid=None):
        """Recorrido apoyado en el suelo, o en el agua. `above` es a qué altura sobre él se mide la luz.

        Con `lid` se pasa por debajo de lo que esté a más de esos metros del terreno: puertas, toldos y tejados.
        """
        p = resample([(q[0], q[1]) for q in points], step)
        z = [self.water if water else self.floor(*q, None if lid is None else float(self.relief.height(*q)) + lid) for q in p]
        z = np.convolve(np.r_[[z[0]] * 1, z, [z[-1]] * 1], [0.25, 0.5, 0.25], "valid")
        self.paths[name], self.above[name] = np.c_[p, z], above

    def air(self, name, points, step=8.0, above=2.2):
        """Recorrido por el aire: la altura viene dada y se suaviza."""
        p = np.array(points, float)
        run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        s = np.linspace(0, run[-1], max(8, int(run[-1] / step)))
        q = np.stack([np.interp(s, run, p[:, k]) for k in range(3)], 1)
        for _ in range(3):
            q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
        self.paths[name], self.above[name] = q, above

    def move(self, kind, path, start, side, speed, piece, phase=0.0, tint=1.0):
        """Alguien que sigue un recorrido: empieza a `start` metros, va `side` metros a la izquierda y vuelve a empezar al llegar."""
        self.movers.append({"kind": kind, "path": path, "start": start, "side": side, "speed": speed,
                            "phase": phase, "tint": tint, "piece": piece})

    def walkers(self, count, path, kinds, piece, speed=0.95, side=(0.4, 2.0)):
        """Gente que va y viene por un recorrido, cada cual por su derecha."""
        size = path_length(self.paths[path])
        for _ in range(count):
            way = self.rng.choice([-1, 1])
            self.move(self.rng.choice(kinds), path, self.rng.uniform(0, size), -way * self.rng.uniform(*side),
                      way * speed * self.rng.uniform(0.85, 1.15), piece, self.rng.uniform(0, 6.28), self.rng.uniform(0.9, 1.08))

    # --- Efectos --------------------------------------------------------------------------------
    def emit(self, kind, at, piece=None, **more):
        """Humo, vapor, ceniza, fuego, niebla, cascada o salpicadura, que dibuja la página.

        `kind` es smoke, steam, ash, fire, mist, fall, spray, surge o rain. Lo demás es opcional, y lo que falte
        lo pone la página: `size` (ancho al salir), `height` (lo que sube o cae), `wind` (metros al este y al
        norte por metro de alto), `amount` (1 es lo normal), `color` ("#rrggbb"), y según el caso `light`,
        `spread`, `bolts`, `boltsPiece`, `hole`, `every` y `arc`. La tabla está en `blender/README.md`.
        """
        wrong = set(more) - {"size", "height", "wind", "amount", "color", "light", "spread", "bolts", "boltsPiece", "hole", "every", "arc"}
        if kind not in ("smoke", "steam", "ash", "fire", "mist", "fall", "spray", "surge", "rain") or wrong:
            raise ValueError(f"No hay emisor «{kind}» con {sorted(wrong)}")
        tidy = {k: v if isinstance(v, str) else [round(float(c), 3) for c in v] if hasattr(v, "__len__") else round(float(v), 3) for k, v in more.items()}
        self.spots.setdefault("emitters", []).append({"kind": kind, "piece": piece, "at": flat(at, 2), **tidy})

    def beam(self, at, height, width, piece):
        """Columna de luz."""
        self.spots.setdefault("beams", []).append({"at": flat(at), "height": height, "width": width, "piece": piece})

    def halo(self, at, size, color, piece):
        """Resplandor redondo alrededor de una luz."""
        self.spots.setdefault("halos", []).append({"at": flat(at), "size": size, "color": color, "piece": piece})

    def ray(self, start, end, width, bow, piece):
        """Rayo quebrado entre dos puntos, con un arco de `bow` metros."""
        self.spots.setdefault("rays", []).append({"from": flat(start), "to": flat(end), "width": width, "bow": bow, "piece": piece})


def loop(cx, cy, rx, ry, turn=0.0, n=40):
    """Óvalo cerrado, para lo que da vueltas. `turn` va en grados."""
    turn = radians(turn)
    return [(cx + rx * cos(t) * cos(turn) - ry * sin(t) * sin(turn), cy + rx * cos(t) * sin(turn) + ry * sin(t) * cos(turn)) for t in np.linspace(0, 2 * np.pi, n + 1)]


def path_length(p):
    return float(np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1).sum())


def mask(name):
    """Lee una mancha en grises vista desde arriba (`<name>.png` en la carpeta de datos). Devuelve una función que da de 0 a 1 en cada sitio."""
    im = bpy.data.images.load(str(place.DATA / f"{name}.png"))
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)[::-1, :, 0].copy()
    bpy.data.images.remove(im)

    def at(x, y):
        j, i = int((x - P.CENTER[0] + P.HALF) / (2 * P.HALF) * w), int((P.CENTER[1] + P.HALF - y) / (2 * P.HALF) * h)
        return float(a[min(max(i, 0), h - 1), min(max(j, 0), w - 1)])

    return at
