"""Relieve de las maquetas de la Atlántida.

- `platon`: por fórmula, con los anchos del Critias. La malla va en anillos, para que las orillas salgan redondas.
- `evidencia` y `posible`: el fondo del estrecho de Gibraltar, de EMODnet.

    .venv/bin/python -I blender/atlantida/relief.py [platon] [banco]
"""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import plan as P  # noqa: E402
import trazado  # noqa: E402
from comun import relief as R  # noqa: E402
from comun.fields import smoothstep  # noqa: E402

# ------------------------------------------------------------------------------------------------
# La ciudad de Platón
# ------------------------------------------------------------------------------------------------
TUCK = 1.4  # lo que se mete el terreno por debajo de la coronación y por detrás del muelle


def bed(a, b):
    """Fondo de un anillo de mar: poca agua al pie de los dos muelles y honda en medio."""
    shallow, near, far = P.APRON
    half = [(-TUCK, shallow), (near, shallow - 0.6), ((near + far) / 2, (shallow + P.BED) / 2 - 2.5), (far, P.BED)]
    return [(a + d, z) for d, z in half] + [(b - d, z) for d, z in reversed(half)]


def bands():
    """Perfil de la ciudad del centro hacia fuera: cada tramo son pares de radio y altura, y cuántos lados lleva."""
    s, land = P.SHORES, P.LAND
    wide, back, front, track = P.BANK
    t0, t1 = P.TRACK
    hill, high = [(0.0, P.TOP), (110.0, P.TOP), (215.0, P.TOP)], P.TOP
    for r, z in reversed([(P.HILL[0][0], land["isla"]), *((P.HILL[k + 1][0], P.HILL[k][1]) for k in range(len(P.HILL) - 1))]):
        hill += [(r - 0.6, high), (r + 0.4, z)]
        high = z
    return {
        "isla": (hill + [(s[0] - TUCK, land["isla"])], 180),
        "mar-1": (bed(s[0], s[1]), 180),
        "dentro": ([(s[1] + TUCK, land["dentro"]), ((s[1] + s[2]) / 2, land["dentro"]), (s[2] - TUCK, land["dentro"])], 180),
        "mar-2": (bed(s[2], s[3]), 180),
        "fuera": ([(s[3] + TUCK, land["fuera"]), (t0 - wide - 0.5, land["fuera"]), (t0 - wide, back), (t0 - 0.4, front), (t0 + 0.4, track),
                   ((t0 + t1) / 2, track), (t1 - 0.4, track), (t1 + 0.4, front), (t1 + wide, back), (t1 + wide + 0.5, land["fuera"]), (s[4] - TUCK, land["fuera"])], 240),
        "mar-3": (bed(s[4], s[5]), 180),
    }


def shore_land():
    """Altura del suelo de las casas de fuera: llano junto al agua, y sube un poco hacia el borde, sobre todo por el norte."""
    r, north = np.hypot(R.E, R.Y), 0.5 + 0.5 * R.Y / np.maximum(np.hypot(R.E, R.Y), 1)
    far = smoothstep(2560, 2990, r)
    rise = far * (2.5 + 6.0 * north) + 1.7 * np.clip(R.noise(5, 420), -1, 1) * smoothstep(2535, 2680, r)
    beside = np.where(R.Y < 0, smoothstep(P.CANAL_SIDE + 30, P.CANAL_SIDE + 260, np.abs(R.E)), 1.0)
    return P.LAND["costa"] + rise * beside


def mouth(x, y):
    """Fondo del canal, que en la boca se une al del mar."""
    return P.BED + (-P.CANAL_DEEP - P.BED) * smoothstep(-2360, -2490, y)


def rings(points, angles):
    """Malla de un tramo: `points[i][j]` es el radio, el rumbo y la altura; las filas van del centro hacia fuera."""
    m, n = len(points), len(angles)
    v = np.array([q for row in points for q in row])
    a, b = np.meshgrid(np.arange(m - 1), np.arange(n - 1), indexing="ij")
    a, b = a.ravel(), b.ravel()
    p, q, s, t = a * n + b, a * n + b + 1, (a + 1) * n + b + 1, (a + 1) * n + b
    return v, np.r_[np.c_[p, t, s], np.c_[p, s, q]]


def platon():
    R.use("platon")
    r = np.hypot(R.E, R.Y)
    z = shore_land()
    ground = z.copy()
    parts = bands()
    for name, (profile, _) in parts.items():
        radii, highs = np.array(profile).T
        inner, outer = (0.0 if name == "isla" else P.SHORES[list(parts).index(name) - 1]), P.SHORES[list(parts).index(name)]
        m = (r >= inner) & (r < outer)
        z[m] = np.interp(r[m], radii, highs)
    way = (np.abs(R.E) < P.CANAL_SIDE) & (R.Y < 0)
    z = np.where(way & (r > 2380) & (r < P.SHORES[5]), np.minimum(z, mouth(R.E, R.Y)), z)
    z = np.where(way & (r >= P.SHORES[5]), -P.CANAL_DEEP, z)
    z, shore = R.pour(z, P.WATER)

    verts, faces, base = [], [], 0

    def add(v, f):
        nonlocal base
        a, b, c = (v[f[:, k]] for k in range(3))
        up = np.cross(b - a, c - a)[:, 2]
        f = f[np.abs(up) > 1e-6]
        f[up[np.abs(up) > 1e-6] < 0] = f[up[np.abs(up) > 1e-6] < 0][:, ::-1]
        verts.append(v)
        faces.append(f + base)
        base += len(v)

    side = np.degrees(np.arcsin(P.CANAL_SIDE / P.SHORES[5]))
    for name, (profile, count) in parts.items():
        angles = np.linspace(0, 360, count + 1)
        if name == "mar-3":  # la boca del canal pide más lados
            angles = np.unique(np.r_[angles, 180 + np.array([-side - 0.05, -side + 0.05, -side / 2, 0, side / 2, side - 0.05, side + 0.05])])
        rows = []
        for rad, high in profile:
            x, y = rad * np.sin(np.radians(angles)), rad * np.cos(np.radians(angles))
            h = np.full(len(angles), high)
            if name == "mar-3":
                inside = (np.abs(x) < P.CANAL_SIDE) & (y < -2370)
                h = np.where(inside, np.minimum(h, mouth(x, y)), h)
            rows.append(np.c_[x, y, h])
        add(*rings(rows, angles))
    # Las casas de fuera: el primer y el último radio siguen las orillas del canal.
    reach = np.r_[P.SHORES[5] + TUCK, 2535, 2600, 2665, 2730, 2800, 2870, 2940, 3012]
    edge = P.CANAL_SIDE + 0.8
    count = 360
    rows = []
    for rad in reach:
        a = np.degrees(np.arcsin(edge / rad))
        angles = np.linspace(180 + a, 540 - a, count)
        x, y = rad * np.sin(np.radians(angles)), rad * np.cos(np.radians(angles))
        rows.append(np.c_[x, y, R.at(ground, x, y)])
    add(*rings(rows, np.zeros(count)))
    # El fondo del canal.
    x = np.linspace(-P.CANAL_SIDE, P.CANAL_SIDE, 7)
    rows = [np.c_[x, -np.sqrt(rad**2 - x**2), np.full(7, -P.CANAL_DEEP)] for rad in (P.SHORES[5] + TUCK, 2600, 2720, 2840, 2940, 3012)]
    add(*rings(rows, x))

    v, f = np.vstack(verts), np.vstack(faces)
    R.OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(R.OUT / "relief-platon.npz", z=z.astype(np.float32), shore=shore.astype(np.float32))
    np.savez_compressed(R.OUT / "ground-platon.npz", v=v.astype(np.float32), f=f.astype(np.int32))
    R.shade(z, R.OUT / "relief-platon.png", P.WATER, P.LIGHT)
    print("platon", "vértices", len(v), "triángulos", len(f), "alturas de", round(float(z.min()), 1), "a", round(float(z[r < P.RADIUS].max()), 1))
    trazado.save(R.OUT / "trazado.json")


# ------------------------------------------------------------------------------------------------
# El banco Majuán
# ------------------------------------------------------------------------------------------------
def beds(seed, reach, thin, wide):
    """Corte de las capas: por cada medio metro, cuánto sobresale la roca. Un lado es escarpado y el otro, tendido."""
    rng = np.random.default_rng(seed)
    out, at = np.zeros(int(2 * reach / 0.5)), 0.0
    while at < 2 * reach - 60:
        at += rng.uniform(*wide)
        size, high = rng.uniform(*thin), rng.uniform(0.35, 1.0)
        i, j = int(at / 0.5), int((at + size) / 0.5)
        t = np.linspace(0, 1, max(j - i, 2))
        out[i:i + len(t)] = high * np.minimum(smoothstep(0, 0.16, t), 1 - 0.85 * t)
        at += size
    return out


def capsule(points, E, Y):
    from comun import fields

    return fields.polyline(E, Y, points)[0]


def banco():
    """Fondo medido, cada 100 metros, más lo que el mapa no ve: costillas de roca, playas, dunas y tres rellanos."""
    from comun import place

    R.use("evidencia")
    base = R.today(str(place.RAW / "emodnet/spartel-mean.tif"))
    E, Y = R.E, R.Y
    gy, gx = np.gradient(R.blur(base, 45), R.STEP)
    slope = np.hypot(gx, gy)
    s = np.radians(P.STRIKE)
    across = E * np.cos(s) - Y * np.sin(s)
    fold = 52 * R.noise(11, 900, 2.6) + 9 * R.noise(12, 160, 2.2)
    layer = across + fold + 0.7 * (base + 90)
    profile = beds(3, 4200, (3.5, 11.0), (4.0, 30.0))
    rib = np.interp(layer + 4200, np.arange(len(profile)) * 0.5, profile)
    along = E * np.sin(s) + Y * np.cos(s)
    broken = np.clip(0.55 + 1.3 * R.noise(13, 130, 1.6), 0, 1) * np.clip(1.1 - 1.4 * np.exp(-(((along + 14 * R.noise(14, 60)) % 47) / 3.4) ** 2), 0, 1)
    # Arena donde es llano y en las calas; roca en las cuestas y en los cabos.
    cape = capsule(P.FOCUS, E, Y)
    sandy = smoothstep(0.055, 0.025, slope + 0.018 * R.noise(15, 300))
    beach = smoothstep(4.5, 1.2, np.abs(base + 100.2)) * smoothstep(-0.05, 0.35, R.noise(16, 340, 2.2) + 0.55 * smoothstep(0.07, 0.04, slope))
    sand = np.clip(np.maximum(sandy * smoothstep(-88, -97, base), beach), 0, 1)
    rock = np.clip(smoothstep(0.03, 0.085, slope + 0.02 * R.noise(17, 220)) * 0.9 + 0.35, 0, 1) * (1 - 0.92 * sand)
    top = smoothstep(420, 120, np.hypot(E - P.SUMMIT[0], (Y - P.SUMMIT[1]) * 1.1))
    rock = np.maximum(rock, 0.95 * top * (0.6 + 0.4 * np.clip(R.noise(18, 90) + 0.5, 0, 1)))
    near = smoothstep(1300, 420, cape)  # lejos del cabo los escalones van sobre todo pintados: en la malla pesan mucho
    out = rib * broken * rock * (0.45 + 1.85 * near)
    # Dunas detrás de las playas, con la cresta mirando al viento del oeste.
    ridge = 1 - np.abs(np.sin((E * 0.93 + Y * 0.36 + 16 * R.noise(19, 130)) / 21.0))
    # Bajas donde se para el mar: con crestas altas, la orilla de −96 metros salía dentada como una sierra.
    calm = 1 - 0.88 * np.exp(-(((base + 96) / 1.5) ** 2))
    dune = ridge**2 * 2.6 * smoothstep(-100.4, -98.2, base) * smoothstep(-91, -95, base) * sandy * calm * np.clip(0.75 + 0.6 * R.noise(26, 240, 2.0), 0.15, 1.2)
    worn = np.clip(0.2 + 1.2 * R.noise(24, 170, 2.2), 0.0, 1.0)
    gully = -1.7 * worn * np.clip(1 - np.abs(R.noise(20, 330, 2.6)) * (3.2 + 5 * (1 - worn)), 0, 1) ** 1.4 * smoothstep(0.03, 0.08, slope) * smoothstep(-103, -97, base)
    detail = out + (dune + gully) * (0.5 + 0.5 * near) + 0.16 * R.noise(21, 24, 1.6) * near + 0.34 * R.noise(22, 70, 1.8) * (1 - sand) * (0.4 + 0.6 * near)
    z = base + detail
    for _ in range(4):  # lo que se añade no puede cambiar la media de cada 100 metros
        z -= R.blur(z - base, 42)
    for name, (x, y, level, flat) in P.CAMPS.items():
        d = np.hypot(E - x, Y - y) + 3.2 * R.noise(30, 30)
        t = smoothstep(flat + 15, flat, d)
        z = z * (1 - t) + (level + 0.10 * R.noise(23, 14, 1.4)) * t
        rock *= 1 - smoothstep(flat + 9, flat - 2, d)
        sand = np.maximum(sand, (0.9 if name == "playa" else 0.25) * smoothstep(flat + 12, flat, d))
    # La playa del cabo: arena que baja suave al agua.
    x, y, level, flat = P.CAMPS["playa"]
    side = np.abs(E - x) + 9 * R.noise(31, 45)
    strand = smoothstep(50, 26, side) * smoothstep(y + 2, y + 14, Y) * smoothstep(y + 95, y + 70, Y) * smoothstep(-107, -103.5, base)
    slide = level - 0.15 - 0.165 * np.maximum(Y - (y + 10 + 6 * np.clip(side / 40, 0, 1.2) ** 2), 0)
    z = z * (1 - strand) + slide * strand
    sand, rock = np.maximum(sand, strand), rock * (1 - strand)
    box = 45
    from scipy import ndimage as ndi

    off = np.abs(ndi.uniform_filter(z - base, box, mode="nearest"))[np.hypot(E, Y) < P.RADIUS]
    print("media de cada 100 metros: se aparta como mucho", round(float(off.max()), 2), "m; el 99 % menos de", round(float(np.percentile(off, 99)), 2))
    z, shore = R.pour(z, P.WATER)
    # Dónde hay pinos y dónde matas: lo leen las imágenes del suelo y quien reparte las plantas.
    dry = smoothstep(-98.8, -96.6, z) * (1 - sand)
    camp = np.min([np.hypot(E - x, Y - y) - flat for x, y, _, flat in P.CAMPS.values()], axis=0)
    open_ = smoothstep(-2, 12, camp)
    windy = smoothstep(260, 60, np.hypot(E - P.SUMMIT[0], (Y - P.SUMMIT[1]) * 1.2))
    wood = smoothstep(-0.02, 0.42, R.noise(40, 520, 2.0) + 0.45 * R.noise(41, 120, 1.6)) * dry * open_ * (1 - 0.75 * windy) * smoothstep(0.20, 0.11, slope) * (1 - 0.45 * rock)
    bush = np.clip(0.30 + 0.9 * R.noise(42, 90, 1.6), 0, 1) * dry * smoothstep(-6, 4, camp) * (1 - 0.35 * windy) * (1 - 0.35 * rock)
    grids = dict(shore=shore, sand=sand, rock=rock, rib=rib * broken * rock, near=cape, wood=wood, bush=bush)
    focus(z, sand, rock, cape)
    R.save("evidencia", z, 0.42, **grids)
    coast()


REACH = 92.0  # metros a cada lado del cabo que llevan su propia hoja de suelo, más fina


def edge_of(E, Y):
    """Contorno desigual de la hoja fina, positivo dentro."""
    return REACH - capsule(P.FOCUS, E, Y) + 9 * np.sin(E / 23.0) * np.cos(Y / 19.0) + 5 * np.sin((E + Y) / 11.0)


def focus(z, sand, rock, cape):
    """Hoja de suelo del cabo, con un punto cada metro: es lo que se mira de cerca."""
    from scipy import ndimage as ndi
    from pydelatin import Delatin

    x = np.arange(930.0, 1481.0)
    y = np.arange(-300.0, -961.0, -1.0)
    X, V = np.meshgrid(x, y)
    where = [(R.north[0] - V) / R.STEP, (X - R.east[0]) / R.STEP]
    h = ndi.map_coordinates(z, where, order=3, mode="nearest")
    s, k = (np.clip(ndi.map_coordinates(g, where, order=1), 0, 1) for g in (sand, rock))
    rng = np.random.default_rng(8)
    rough = lambda sigma: (lambda a: a / a.std())(ndi.gaussian_filter(rng.standard_normal(h.shape), sigma))  # noqa: E731
    h += 0.035 * rough(1.3) * (0.5 + k) + 0.05 * rough(4) + 0.10 * rough(1.6) * k
    inside = edge_of(X, V)
    calm = 1 - 0.52 * smoothstep(-640, -700, V)  # en la última roca basta con la mitad de detalle
    tin = Delatin(np.where(inside > -6, h * calm, 0).astype(np.float32), max_error=0.055)
    v, f = tin.vertices, tin.triangles
    i, j = v[:, 0].astype(int), v[:, 1].astype(int)
    told = np.where(inside > -6, h * calm, 0)
    row = len(y) - 1 - j if np.abs(told[len(y) - 1 - j, i] - v[:, 2]).mean() < np.abs(told[j, i] - v[:, 2]).mean() else j
    p = np.c_[x[i], y[row], h[row, i]]
    a, b, c = (p[f[:, n]] for n in range(3))
    f = f.copy()
    down = np.cross(b - a, c - a)[:, 2] < 0
    f[down] = f[down][:, ::-1]
    middle = p[f].mean(1)
    keep = (edge_of(middle[:, 0], middle[:, 1]) > 0) & (middle[:, 2] > -104.5)
    f = f[keep]
    used, f = np.unique(f, return_inverse=True)
    np.savez_compressed(R.OUT / "cabo.npz", v=p[used].astype(np.float32), f=f.reshape(-1, 3).astype(np.int32), sand=s[row, i][used].astype(np.float32), rock=k[row, i][used].astype(np.float32))
    print("cabo", len(used), "vértices", len(f.reshape(-1, 3)), "triángulos")


FINE = 0.34  # metros que puede apartarse la malla de la isla


def crossings(z, level):
    """Puntos por donde pasa la curva de nivel, uno en cada lado de la cuadrícula que corta."""
    d = z - level
    x, y = R.east, R.north
    a, b = d[:, :-1], d[:, 1:]
    i, j = np.nonzero((a > 0) != (b > 0))
    across = np.c_[x[j] + (x[j + 1] - x[j]) * a[i, j] / (a[i, j] - b[i, j]), y[i]]
    a, b = d[:-1], d[1:]
    i, j = np.nonzero((a > 0) != (b > 0))
    down = np.c_[x[j], y[i] + (y[i + 1] - y[i]) * a[i, j] / (a[i, j] - b[i, j])]
    return np.r_[across, down]


def thin(points, gap):
    """Deja un punto por casilla de `gap` metros: el más cercano a su centro."""
    cell = np.floor(points / gap)
    off = np.hypot(*(points / gap - cell - 0.5).T)
    order = np.lexsort((off, cell[:, 1], cell[:, 0]))
    _, first = np.unique(cell[order], axis=0, return_index=True)
    return points[order[first]]


def coast():
    """La malla de la isla, con la orilla de cada parada del mar dibujada punto a punto.

    Repartida solo por alturas, en una playa casi llana el agua cortaría los triángulos en dientes de sierra.
    """
    import shutil

    from scipy.spatial import Delaunay, cKDTree

    R.use("evidencia")  # las dos cuadrículas tienen las mismas casillas y distinto tamaño: sin esto saldría un 11 % más grande
    z = np.load(R.OUT / "relief-evidencia.npz")["z"].astype(float)
    near = smoothstep(420, 260, np.hypot(R.E - P.SUMMIT[0], R.Y - P.SUMMIT[1]))
    R.mesh(z + 0.6 * near * (z - R.blur(z, 6)), FINE, "evidencia")
    path = R.OUT / "ground-evidencia.npz"
    v = np.load(path)["v"].astype(float)
    i, j = np.rint((R.north[0] - v[:, 1]) / R.STEP).astype(int), np.rint((v[:, 0] - R.east[0]) / R.STEP).astype(int)
    v[:, 2] = z[i, j]  # se repartieron con el relieve exagerado; la altura es la de verdad
    # Dos curvas por orilla, una a cada lado del agua: así ningún triángulo queda tumbado justo en la superficie.
    rows = []
    for level, gap in ((-101, 8.0), (-96, 9.0), (-86, 9.0), (-75, 5.0)):
        for high in (level - 0.15, level + 0.15):
            line = thin(crossings(z, high), gap)
            rows.append(np.c_[line, np.full(len(line), high)])
    rows = np.concatenate(rows)
    rows = rows[np.hypot(rows[:, 0], rows[:, 1]) < P.RADIUS]
    v = v[cKDTree(rows[:, :2]).query(v[:, :2])[0] > 5.0]
    v = np.r_[v, rows]
    f = Delaunay(v[:, :2]).simplices
    a, b, c = (v[f[:, k]] for k in range(3))
    turn = np.cross(b - a, c - a)[:, 2]
    f[turn < 0] = f[turn < 0][:, ::-1]
    f = f[np.abs(turn) > 0.02]
    np.savez_compressed(path, v=v.astype(np.float32), f=f.astype(np.int32))
    print("orillas", len(rows), "puntos;", len(v), "vértices y", len(f), "triángulos")
    sink(z)
    for kind in ("relief-{}.npz", "ground-{}.npz"):
        shutil.copy(R.OUT / kind.format("evidencia"), R.OUT / kind.format("posible"))


def sink(z):
    """Baja la malla gruesa por debajo de la hoja fina del cabo, para que no asome."""
    path = R.OUT / "ground-evidencia.npz"
    d = np.load(path)
    v = d["v"].copy()
    under = smoothstep(4, 16, edge_of(v[:, 0], v[:, 1])) * (v[:, 2] > -103.5)
    v[:, 2] -= 1.3 * under
    np.savez_compressed(path, v=v, f=d["f"])


if __name__ == "__main__":
    for name in sys.argv[1:] or ["platon", "banco"]:
        globals()[name]()
