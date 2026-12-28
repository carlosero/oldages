"""Las tallas de bulto: se funden volúmenes redondeados y se saca la piel.

La fiera del pilar 27, la piedra en U de la puerta con otra fiera encima, y la losa rota con el jabalí boca arriba.
Todo es dibujo nuestro, hecho a partir de las fotos publicadas y simplificado.
"""

import bpy
import numpy as np
import openvdb

import plan as P
import slabs
import walls as W

STONE = np.array([1.0, 0.985, 0.955])


class Clay:
    """Distancias a una superficie, guardadas en una cuadrícula de paso `step`."""

    def __init__(self, low, high, step):
        self.low, self.step = np.array(low, float), step
        axes = [np.arange(a, b + step, step, dtype=np.float32) for a, b in zip(low, high)]
        self.p = np.stack(np.meshgrid(*axes, indexing="ij"), -1)
        self.d = np.full(self.p.shape[:3], 9.0, np.float32)

    def join(self, d, soft=0.02):
        h = np.clip(0.5 + 0.5 * (self.d - d) / soft, 0, 1)
        self.d = self.d * (1 - h) + d * h - soft * h * (1 - h)
        return self

    def cut(self, d, soft=0.02):
        h = np.clip(0.5 - 0.5 * (self.d + d) / soft, 0, 1)
        self.d = self.d * (1 - h) - d * h + soft * h * (1 - h)
        return self

    def ball(self, at, size):
        q, r = self.p - np.array(at, np.float32), np.broadcast_to(np.array(size, np.float32), 3)
        a = np.linalg.norm(q / r, axis=-1)
        return a * (a - 1) / np.maximum(np.linalg.norm(q / r**2, axis=-1), 1e-6)

    def bone(self, a, b, ra, rb=None):
        rb = ra if rb is None else rb
        a, b = np.array(a, np.float32), np.array(b, np.float32)
        v = b - a
        t = np.clip(((self.p - a) @ v) / (v @ v), 0, 1)
        return np.linalg.norm(self.p - a - t[..., None] * v, axis=-1) - (ra + (rb - ra) * t)

    def bones(self, points, radii):
        d = np.full(self.d.shape, 9.0, np.float32)
        for a, b, ra, rb in zip(points, points[1:], radii, radii[1:]):
            d = np.minimum(d, self.bone(a, b, ra, rb))
        return d

    def slab(self, at, half, edge):
        q = np.abs(self.p - np.array(at, np.float32)) - (np.array(half, np.float32) - edge)
        return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - edge

    def rough(self, much, size, seed):
        """Superficie gastada: bultos suaves, para que ningún canto quede recto."""
        x, y, z = (self.p[..., i].ravel() / size for i in range(3))
        self.d = self.d + much * (W.ripple(x, y, z, seed) + 0.5 * W.ripple(2.3 * x, 2.3 * y, 2.3 * z, seed + 1)).reshape(self.d.shape).astype(np.float32)
        return self

    def hidden(self, v, reach):
        """Cuánta piedra rodea a cada punto de la piel, de 0 (sobresale) a 1 (en el fondo de un hueco): sirve para oscurecer lo tallado."""
        k = max(1, int(round(reach / self.step)))
        full = np.clip(0.5 - self.d / self.step, 0, 1).astype(np.float64)
        for axis in range(3):
            run = np.cumsum(np.pad(full, [(k + 1, k) if a == axis else (0, 0) for a in range(3)], mode="edge"), axis=axis)
            run = np.moveaxis(run, axis, 0)
            full = np.moveaxis((run[2 * k + 1:] - run[: -2 * k - 1]) / (2 * k + 1), 0, axis)
        i = np.clip(np.round((np.asarray(v) - self.low) / self.step).astype(int), 0, np.array(full.shape) - 1)
        return full[tuple(i.T)]

    def skin(self, detail=0.1):
        grid = openvdb.FloatGrid(background=3.0)
        grid.copyFromArray(np.clip(self.d / self.step, -3, 3))
        points, triangles, quads = grid.convertToPolygons(isovalue=0.0, adaptivity=detail)
        v = np.asarray(points, float) * self.step + self.low
        out, n = [], np.array(self.d.shape) - 2
        for some in (triangles, quads):
            faces, right = [tuple(int(i) for i in f) for f in some], 0
            for f in faces:
                q = v[list(f)]
                i = np.clip(np.round((q.mean(0) - self.low) / self.step).astype(int), 1, n)
                slope = [self.d[tuple(i + e)] - self.d[tuple(i - e)] for e in np.eye(3, dtype=int)]
                right += np.cross(q[1] - q[0], q[2] - q[0]) @ slope > 0
            # Todas salen del mismo lado: decide la mayoría. Una a una, en los huecos estrechos se girarían unas pocas y quedarían agujeros.
            out += faces if 2 * right > len(faces) else [f[::-1] for f in faces]
        return v, out


def lighter(v, f, target):
    """La misma talla con unos `target` triángulos: quita puntos donde la piel es casi plana."""
    data = bpy.data.meshes.new("talla")
    data.from_pydata(np.asarray(v).tolist(), [], f)
    ob = bpy.data.objects.new("talla", data)
    bpy.context.scene.collection.objects.link(ob)
    less = ob.modifiers.new("menos", "DECIMATE")
    less.ratio, less.use_collapse_triangulate = min(1.0, target / sum(len(q) - 2 for q in f)), True
    m = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    p, t = np.empty(len(m.vertices) * 3), np.empty(len(m.loops), np.int64)
    m.vertices.foreach_get("co", p)
    m.loops.foreach_get("vertex_index", t)
    bpy.data.objects.remove(ob)
    t = t.reshape(-1, 3)
    # Donde la piel se juntó del todo quedan triángulos repetidos: Blender los quitaría después y descuadraría la luz.
    _, first, times = np.unique(np.sort(t, 1), axis=0, return_index=True, return_counts=True)
    t = t[np.sort(first[times == 1])]
    return p.reshape(-1, 3), t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]


def sides(v, t):
    """Reparte los triángulos en trozos que miran hacia un mismo lado, para que cada uno quede de una pieza en la imagen de luz."""
    n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    for _ in range(3):  # con la dirección suavizada salen trozos grandes
        around = np.zeros_like(v)
        for k in range(3):
            np.add.at(around, t[:, k], n)
        n = n + around[t].sum(1) * 0.4
    axis = np.abs(n).argmax(1)
    way = axis * 2 + (n[np.arange(len(n)), axis] < 0)
    chief = np.arange(len(t))

    def find(i):
        while chief[i] != i:
            chief[i] = i = chief[chief[i]]
        return i

    edges = {}
    for i, q in enumerate(t):
        for a, b in ((q[0], q[1]), (q[1], q[2]), (q[2], q[0])):
            edges.setdefault((min(a, b), max(a, b)), []).append(i)
    for pair in edges.values():
        if len(pair) == 2 and way[pair[0]] == way[pair[1]]:
            chief[find(pair[0])] = find(pair[1])
    group = np.array([find(i) for i in range(len(t))])
    return group, axis


def put(mesh, v, f, place, target, tone=STONE, seed=0, shade=None):
    """Pega una talla en una malla, aligerada y por trozos. La imagen se proyecta por el eje al que mira cada uno."""
    v, t = lighter(v, f, target)
    rng = np.random.default_rng(seed)
    grain = (1 + 0.05 * W.ripple(*(v * 3).T, seed + 5))[:, None] * np.array(tone)
    if shade is not None:
        grain = grain * shade(v)[:, None]
    shift, q = rng.uniform(0, 1, 2), place(v)
    group, axis = sides(v, t)
    # Al colocarla se puede dar la vuelta como un guante: con las caras hacia dentro, la luz la deja negra.
    c = q[t] - q.mean(0)
    if np.einsum("ij,ij->i", c[:, 0], np.cross(c[:, 1], c[:, 2])).sum() < 0:
        t = t[:, ::-1]
    for g in np.unique(group):
        some = t[group == g]
        used, back = np.unique(some, return_inverse=True)
        flat = np.delete(v, axis[group == g][0], 1)[some].reshape(-1, 2)
        mesh.add(q[used], back.reshape(-1, 3), flat / P.TILES["caliza"] + shift, flat, grain[used])


def predator(c, length=1.0, open_mouth=True, tail=((0.20, 0, 0.14), (0.06, 0.01, 0.13), (-0.10, 0.03, 0.10), (-0.20, 0.0, 0.07)), head=1.0, bite=0.0):
    """Fiera agazapada: el eje 0 va de la cola al hocico, el 1 a los lados y el 2 hacia el lomo. Mide un metro de cuerpo.

    `head` agranda la cabeza, con sus dientes, ojos y orejas, a partir de la nuca, y `bite` abre más la boca.
    """
    k = length
    nape = np.array([0.80, 0, 0.185])
    whole, at = k, lambda *q: np.array(q) * k  # noqa: E731
    c.join(c.bone(at(0.26, 0, 0.135), at(0.70, 0, 0.150), 0.088 * k, 0.098 * k), 0.01)
    c.join(c.ball(at(0.25, 0, 0.130), at(0.115, 0.115, 0.105)), 0.05 * k)
    c.join(c.ball(at(0.70, 0, 0.150), at(0.115, 0.122, 0.112)), 0.05 * k)
    c.join(c.bone(at(0.74, 0, 0.175), at(0.88, 0, 0.200), 0.082 * k, 0.076 * k), 0.05 * k)
    k = whole * head  # de aquí a los ojos, todo crece desde la nuca
    size, at = (lambda *q: np.array(q) * k), (lambda *q: (nape + (np.array(q) - nape) * head) * whole)
    c.join(c.ball(at(0.90, 0, 0.205), size(0.092, 0.092, 0.078)), 0.03 * k)
    c.join(c.bone(at(0.93, 0, 0.212), at(1.045, 0, 0.202), 0.050 * k, 0.041 * k), 0.03 * k)  # hocico
    c.join(c.ball(at(1.075, 0, 0.222), size(0.020, 0.024, 0.016)), 0.012 * k)
    c.join(c.bone(at(0.90, 0, 0.140), at(1.015, 0, 0.098 - 0.034 * bite if open_mouth else 0.140), 0.046 * k, 0.030 * k), 0.025 * k)  # quijada
    if open_mouth:
        c.cut(c.bone(at(0.945 - 0.02 * bite, 0, 0.158), at(1.12, 0, 0.140 - 0.014 * bite), 0.020 * k, (0.034 + 0.014 * bite) * k), 0.012 * k)
        for s in (-1, 1):  # dientes
            for x, r in ((1.045, 0.0105), (1.012, 0.007), (0.985, 0.007), (0.960, 0.006)):
                c.join(c.bone(at(x, s * 0.027, 0.186), at(x + 0.004, s * 0.026, 0.186 - (0.040 if r > 0.01 else 0.022) * (1 + 0.5 * bite)), r * k, 0.003 * k), 0.004 * k)
            for x, r in ((1.004, 0.0095), (0.975, 0.0065), (0.950, 0.006)):
                c.join(c.bone(at(x, s * 0.021, 0.112 - 0.030 * bite), at(x + 0.006, s * 0.021, 0.112 - 0.030 * bite + (0.036 if r > 0.009 else 0.020) * (1 + 0.5 * bite)), r * k, 0.003 * k), 0.004 * k)
    for s in (-1, 1):
        c.join(c.ball(at(0.845, s * 0.072, 0.262), size(0.022, 0.026, 0.030)), 0.014 * k)  # orejas
        c.cut(c.ball(at(0.957, s * 0.058, 0.243), size(0.020, 0.018, 0.013)), 0.008 * k)  # ojos
        c.join(c.ball(at(0.955, s * 0.050, 0.238), size(0.012, 0.012, 0.010)), 0.004 * k)
    k, at = whole, lambda *q: np.array(q) * whole  # noqa: E731
    for s in (-1, 1):
        # Pata de delante: hombro, codo atrás y zarpa adelantada. La de atrás, encogida.
        c.join(c.bones([at(0.71, s * 0.095, 0.140), at(0.655, s * 0.135, 0.070), at(0.80, s * 0.140, 0.026)], np.array([0.056, 0.042, 0.033]) * k), 0.02 * k)
        c.join(c.ball(at(0.822, s * 0.140, 0.026), at(0.045, 0.036, 0.028)), 0.015 * k)
        c.join(c.bones([at(0.255, s * 0.090, 0.115), at(0.385, s * 0.138, 0.074), at(0.280, s * 0.146, 0.026)], np.array([0.068, 0.046, 0.031]) * k), 0.02 * k)
        c.join(c.ball(at(0.335, s * 0.148, 0.024), at(0.055, 0.034, 0.027)), 0.015 * k)
        for x in (0.822, 0.335):  # uñas
            for j in (-1, 0, 1):
                c.cut(c.bone(at(x + 0.018, s * 0.140 + j * 0.017, 0.050), at(x + 0.055, s * 0.140 + j * 0.019, 0.020), 0.0045 * k), 0.004 * k)
        for x in (0.40, 0.455, 0.51, 0.565):  # costillas marcadas
            c.cut(c.bone(at(x, s * 0.075, 0.192), at(x - 0.02, s * 0.100, 0.110), 0.0085 * k), 0.012 * k)
    c.join(c.bones([at(*q) for q in tail], np.linspace(0.034, 0.022, len(tail)) * k), 0.025 * k)
    return c


def fiera(mesh):
    """La del pilar 27: baja por el canto que mira al centro del recinto."""
    f = slabs.frame("P27-fuste-este")
    c = predator(Clay((-0.26, -0.22, -0.03), (1.22, 0.22, 0.38), 0.0085), head=1.28, bite=1.0)
    c.d = np.maximum(c.d, -(c.p[..., 2] + 0.02))
    v, faces = c.skin(0.11)
    top = P.PILLARS["P27"]["base"] + 1.72

    def place(q):
        # Cabeza abajo: el eje del cuerpo baja; al dar la vuelta, los lados cambian de mano.
        p = slabs.OUT[f["k"]] * (f["deep"] - 0.012 + q[:, 2])[:, None] - slabs.RIGHT[f["k"]] * q[:, 1:2]
        p = np.c_[p[:, 0] + f["shift"], p[:, 1], top - q[:, 0]]
        return slabs.world("P27", p)

    # El lomo claro y lo hondo oscuro (boca, ojos, entre las patas): el canto mira al este y a esta hora le toca la sombra.
    def shade(q):
        deep = np.clip((c.hidden(q, 0.030) - 0.50) / 0.22, -0.6, 1)
        return np.clip((0.80 + q[:, 2] * 1.35) * (1 - 0.62 * np.clip(deep, 0, 1) - 0.16 * np.clip(deep, -1, 0)), 0.30, 1.22)

    put(mesh, v, faces, place, 5200, seed=27, shade=shade)


def gate(mesh, relief):
    """La piedra en forma de U que hacía de puerta, con la columna derecha rota, y la fiera de la izquierda."""
    at, wide = np.array([18.45, -18.9]), 3.1
    ground = float(relief.height(*at)) - 0.10
    c = Clay((-1.75, -0.42, -0.15), (1.75, 0.42, 3.05), 0.058)
    c.join(c.slab((-1.02, 0, 1.22), (0.52, 0.27, 1.50), 0.10), 0.02)
    c.join(c.slab((1.02, 0, 0.95), (0.52, 0.27, 1.25), 0.10), 0.02)
    c.join(c.slab((0, 0, 0.12), (1.50, 0.28, 0.34), 0.09), 0.12)
    # Rotura de la derecha: varios planos torcidos.
    x, y, z = (c.p[..., i] for i in range(3))
    crack = z - (1.72 + 0.42 * np.sin(2.6 * x + 0.7) - 0.55 * (x - 1.0) + 0.30 * y + 0.10 * np.sin(9 * x + 5 * y))
    c.d = np.maximum(c.d, np.where(x > 0.2, crack * 0.8, -9))
    c.rough(0.030, 0.55, 3).rough(0.009, 0.20, 5)
    v, faces = c.skin(0.22)
    turn = np.radians(-4)
    axis = np.array([[np.cos(turn), np.sin(turn)], [-np.sin(turn), np.cos(turn)]])
    place = lambda q: np.c_[q[:, :2] @ axis + at, q[:, 2] + ground]  # noqa: E731
    put(mesh, v, faces, place, 900, seed=31, shade=lambda q: np.clip(0.86 + q[:, 2] * 0.12, 0.8, 1.04))
    # La fiera, agazapada sobre la columna, mira a quien llega por el sur.
    b = predator(Clay((-0.26, -0.24, -0.06), (1.13, 0.24, 0.34), 0.0135), tail=((0.20, 0, 0.14), (0.07, 0.05, 0.10), (0.08, 0.14, 0.05), (0.22, 0.19, 0.04)))
    v, faces = b.skin(0.16)
    put(mesh, v, faces, lambda q: place(np.c_[-1.02 + q[:, 1] * 0.86, 0.27 - q[:, 0] * 0.66, 2.69 + q[:, 2] * 0.80]), 2600, seed=33, shade=lambda q: np.clip(0.82 + q[:, 2] * 1.0, 0.8, 1.05))


def porthole(mesh, relief):
    """Losa rota con medio hueco y, debajo, un jabalí boca arriba en relieve."""
    at = np.array([18.0, -16.2])
    ground = float(relief.height(*at)) - 0.25
    c = Clay((-1.25, -0.24, -0.1), (1.25, 0.24, 1.75), 0.021)
    c.join(c.slab((0, 0, 0.8), (1.12, 0.125, 1.0), 0.05), 0.01)
    x, y, z = (c.p[..., i] for i in range(3))
    x = x - 0.50  # el hueco y el jabalí caen en el paso, no en el centro
    c.cut(np.hypot(x + 0.05, z - 1.42) - 0.36, 0.05)
    c.p[..., 0] -= 0.50
    crack = z - (1.45 + 0.20 * np.sin(2.1 * x + 2.2) + 0.06 * np.sin(8 * x) + 0.12 * y)
    c.d = np.maximum(c.d, crack * 0.85)
    c.rough(0.016, 0.4, 7)
    f = -0.125  # la cara del sur
    c.join(c.ball((-0.02, f, 0.66), (0.33, 0.10, 0.15)), 0.02)
    c.join(c.ball((0.27, f, 0.65), (0.17, 0.09, 0.10)), 0.03)
    c.join(c.bone((0.36, f, 0.64), (0.52, f, 0.60), 0.075, 0.055), 0.03)
    c.join(c.bone((0.44, f - 0.05, 0.64), (0.47, f - 0.06, 0.75), 0.026, 0.016), 0.012)
    for x0, x1 in ((-0.24, -0.30), (-0.14, -0.16), (0.12, 0.14), (0.21, 0.26)):
        c.join(c.bones([(x0, f, 0.74), (x1, f, 0.86), (x1 + 0.05, f, 0.93)], [0.060, 0.048, 0.040]), 0.03)
    c.p[..., 0] += 0.50
    v, faces = c.skin(0.10)
    turn = np.radians(7)
    axis = np.array([[np.cos(turn), np.sin(turn)], [-np.sin(turn), np.cos(turn)]])
    put(mesh, v, faces, lambda q: np.c_[(q[:, :2] + [0, -0.06] * q[:, 2:3]) @ axis + at, q[:, 2] + ground], 2400, seed=35, shade=lambda q: np.where((np.abs(q[:, 0] - 0.50) < 0.6) & (q[:, 1] < f - 0.012), 1.22, 0.74 - 0.16 * np.exp(-(((q[:, 0] - 0.50) / 0.5) ** 2 + ((q[:, 2] - 0.7) / 0.3) ** 2) * 2)))
