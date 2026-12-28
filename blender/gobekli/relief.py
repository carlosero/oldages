"""Prepara el terreno: la meseta de hoy sin la loma de escombros, con los suelos de roca que midieron al excavar.

    .venv/bin/python -I blender/gobekli/relief.py

1. Al relieve de hoy se le resta lo que el radar ve de más en los puntos donde se ha medido la roca.
2. Bajo la loma, que no se ha excavado, se tiende una superficie suave entre los puntos medidos y 35 supuestos.
3. Se tallan los bancos de caliza, los suelos de los recintos, el pozo y la cantera.
"""

import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import RBFInterpolator

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(next(p for p in HERE.parents if (p / "comun").is_dir()))]
import plan as P  # noqa: E402
from comun import relief as R  # noqa: E402

DATA, LEVEL = P.DATA, P.LEVEL
smoothstep = R.smoothstep


def bedrock():
    """La meseta de hoy, corregida con los puntos de roca que publican quienes excavan."""
    wide, _, _ = R.area(*P.ORIGIN, 520, 4.0, zoom=14)
    wide = ndi.gaussian_filter(wide, 4.6 / 4.0) - P.SEA
    side = (wide.shape[0] - 1) / 2

    def dem(e, n):
        return ndi.map_coordinates(wide, [side - np.asarray(n, float) / 4, side + np.asarray(e, float) / 4], order=3, mode="nearest")

    known = np.array([q[1:] for q in DATA["roca"] if np.hypot(q[1] + 97, q[2] - 20) < 330])
    off = known[:, 2] - dem(known[:, 0], known[:, 1])

    def base(e, n, reach=16.0):
        top, low = np.zeros(np.shape(e)), np.full(np.shape(e), 0.15)
        for (a, b, _), k in zip(known, off):
            w = np.exp(-((e - a) ** 2 + (n - b) ** 2) / (2 * reach**2))
            top, low = top + w * k, low + w
        return dem(e, n) + top / low

    z = base(R.E, R.Y)
    ring = [tuple(q) for q in DATA["loma"]]
    rim = np.array([(a + (c - a) * t, b + (d - b) * t) for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1]) for t in np.arange(0, 1, 12 / np.hypot(c - a, d - b))])
    mask = R.fill(ring)
    near = known[np.abs(known[:, :2] - P.CENTER).max(1) < P.HALF]
    near = near[R.at(mask.astype(float), near[:, 0], near[:, 1]) > 0.5]
    points = np.vstack([near, np.array(DATA["roca_supuesta"]), np.c_[rim, base(rim[:, 0], rim[:, 1])]])
    sheet = RBFInterpolator(points[:, :2], points[:, 2], kernel="thin_plate_spline", smoothing=2.0)
    k = 8
    small = sheet(np.stack([R.E[::k, ::k].ravel(), R.Y[::k, ::k].ravel()], 1)).reshape(R.E[::k, ::k].shape)
    under = ndi.map_coordinates(small, np.mgrid[0:R.N, 0:R.N] / k, order=1, mode="nearest")
    return z + (under - z) * smoothstep(0, 14, R.signed(mask))


def ledges(z, rise, seed, sharp=0.16):
    """Bancos de caliza: la ladera baja a escalones de unos `rise` metros, con el filo mordido y tramos en que se borra."""
    lift = 0.60 * R.noise(seed, 30, 2.4) + 0.20 * R.noise(seed + 1, 8, 2.4) + 0.05 * R.noise(seed + 2, 2.2, 1.8)
    t = (z + lift) / rise
    step = np.floor(t) + smoothstep(0.5 - sharp, 0.5 + sharp, t - np.floor(t))
    gy, gx = np.gradient(R.blur(z, 5), R.STEP)
    steep = smoothstep(0.05, 0.14, np.hypot(gx, gy))
    some = smoothstep(-0.55, 0.45, R.noise(seed + 3, 34) + 0.35 * R.noise(seed + 4, 9))
    # Lo de menos es la altura: el escalón sube y baja alrededor de la ladera, sin cambiarla.
    return (step * rise - lift - z) * steep * some, steep * some


def ring_of(name, which, part=0.5):
    """Contorno de un muro en planta, por la mitad de su grueso o por donde se diga (0 es la cara de dentro)."""
    d = DATA["anillos"][name]
    a = np.radians([q[0] for q in d[which]])
    r = np.array([q[1] + (q[2] - q[1]) * part for q in d[which]])
    full = np.radians(np.arange(0, 360, 5))
    r = np.interp(full, np.r_[a - 2 * np.pi, a, a + 2 * np.pi], np.r_[r, r, r])
    return np.c_[d_center(name)[0] + r * np.sin(full), d_center(name)[1] + r * np.cos(full)]


def d_center(name):
    return DATA["anillos"][name]["centro"]


def oval(at, size, turn=0.0, n=60):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
    x, y = size[0] / 2 * np.cos(t), size[1] / 2 * np.sin(t)
    return np.c_[at[0] + x * c - y * s, at[1] + x * s + y * c]


def enclosures():
    """Todo lo que ocupan los recintos A a D, muros incluidos, como una sola mancha."""
    mask = np.zeros(R.E.shape, bool)
    for w in P.WALLS["muros"]:
        mask |= R.fill(w["puntos"])
    for name, which in (("D", "primero"), ("C", "primero"), ("C", "segundo"), ("B", "primero")):
        mask |= R.fill(ring_of(name, which, 1.0))
    return ndi.binary_closing(mask, iterations=int(0.9 / R.STEP))


def evidencia():
    z = bedrock()
    raw = z.copy()

    # Bancos de caliza en las cuestas. Los de detrás de D y de C son los que midieron al excavar.
    step, bare = ledges(z, 0.62, 11)
    wild, wide = ledges(z, 0.95, 21)
    pick = smoothstep(-0.25, 0.35, R.noise(31, 60))
    z = z + step * pick + wild * (1 - pick)
    rock = np.maximum(bare * pick, wide * (1 - pick))
    z += 0.10 * R.noise(41, 18) + 0.045 * R.noise(42, 4.5, 1.7)

    # Tierra y escombro arrimados a los muros: arriba, a media altura del muro; hacia la plaza, en cuesta suave.
    built = enclosures()
    out = np.maximum(-R.signed(built), 0)
    level = 2.75 - 0.105 * np.maximum(0, -9 - R.Y) - 0.055 * np.maximum(0, R.E - 20)
    apron = level + 0.20 * R.noise(43, 5) + 0.07 * R.noise(44, 1.6) - 0.29 * np.maximum(out - 1.0, 0)
    k = 0.35  # redondea el encuentro con la roca
    z = np.where(apron > z - 4 * k, k * np.logaddexp(np.clip(apron / k, -60, 60), np.clip(z / k, -60, 60)), z)
    z = z + (R.blur(z, 0.9) - z) * smoothstep(30, 10, out)  # cerca de las obras, los bancos de roca se pierden bajo la tierra
    earth = smoothstep(-0.05, 0.35, z - raw)
    rock *= 1 - earth * smoothstep(14, 5, out)

    # La plaza, pisada: casi llana y sin escalones.
    square = R.fill(oval((9, -33), (66, 23), -4))
    flat = smoothstep(-9, 3, R.signed(square)) * (1 - smoothstep(3, 0.5, out))
    z = z + (R.blur(z, 5) - z) * flat
    rock *= 1 - flat

    # Suelos de los recintos. El de roca o de cal va aparte, como obra, unos centímetros por encima.
    z = R.flatten(z, ring_of("D", "primero", 0.5), LEVEL["D"] - 0.12, 0.45)
    second = ring_of("C", "segundo", 0.5)  # por el este no hay plano: ahí el suelo de fuera llega al primer muro
    between = R.fill(np.vstack([second[23:70], [P.C]])) | R.fill(ring_of("C", "primero", 0.5))
    z = R.flatten(z, between, LEVEL["C_entre_muros"], 0.45)
    z = R.flatten(z, ring_of("C", "primero", 0.5), LEVEL["C"] - 0.12, 0.45)
    z = R.flatten(z, ring_of("B", "primero", 0.5), LEVEL["B"] - 0.12, 0.45)

    # La entrada de C: el pasillo, alto, y la escalera, que baja a la plaza.
    z = R.flatten(z, [(17.0, -10.5), (20.0, -10.5), (22.6, -16.0), (22.8, -20.9), (18.25, -20.9), (18.25, -15.0), (18.0, -13.5), (17.4, -12.0)], 1.60 + 0.35 * np.clip((R.Y + 19) / 6, 0, 1), 0.6)
    bottom, top = LEVEL["C_escalera"]
    stair = R.fill([(20.75, -21.2), (22.85, -21.2), (22.85, -25.4), (20.75, -25.4)])
    ramp = bottom + (top - bottom) * np.clip((R.Y + 25.0) / 3.8, 0, 1) - 0.30
    z = np.where(stair, np.minimum(z, ramp), z)
    z = R.flatten(z, oval((21.8, -27.4), (6.4, 4.4)), bottom, 3.2)

    # Recinto E: el suelo de roca, hundido en su reborde. Recinto H, dentro de su muro.
    z = R.flatten(z, oval(P.E, (12.4, 13.6)), LEVEL["E_borde"], 3.5)
    z = R.flatten(z, oval(P.E, (9.6, 10.7)), LEVEL["E"] - 0.12, 0.4)
    z = R.flatten(z, oval(P.H, (19.5, 17.8), 10), LEVEL["H_borde"], 4.5)
    # Tierra y cascajo arrimados al muro por fuera, más por el lado de donde sopla el viento.
    away = -R.signed(R.fill(oval(P.H, (19.0, 17.3), 10)))
    z = z + np.clip(0.24 + 0.16 * R.noise(71, 6) + 0.06 * R.noise(72, 1.8), 0, 0.5) * smoothstep(3.4, 0.1, away) * (away > -1.0)
    z = R.flatten(z, oval(P.H, (17.6, 15.9), 10), LEVEL["H"] - 0.12, 0.45)

    # Casas: cada una en su explanada. Las halladas pisan la roca; las demás, lo que haya.
    group = [h for h in P.HOUSES if h["hallada"] and h["e"] > -160]
    middle = np.mean([(h["e"], h["n"]) for h in group], 0)
    z = R.flatten(z, oval(middle, (15.5, 14.0)), LEVEL["casas_K10_13"], 4.0)
    for h in P.HOUSES:
        if h in group:
            continue
        at, r = (h["e"], h["n"]), h["diametro"] / 2 + 0.55
        level = R.at(R.blur(z, 1.5), *at)
        z = R.flatten(z, R.disc(at, r), level, 1.6)

    # El pozo, con su borde de losas a una altura; el hueco lo abre Blender.
    z = R.flatten(z, R.disc(P.PIT, P.PIT_R + 1.1), LEVEL["pozo_borde"] - 0.20, 3.0)
    # La cantera, cortada en la ladera: el terreno pasa por debajo de los escalones, que son obra. Arriba enrasa con ellos.
    long, wide = np.array(DATA["cantera"]["lado"])
    a = np.radians(P.DATA["cantera"]["giro"])
    x, y = R.E - P.QUARRY[0], R.Y - P.QUARRY[1]
    x, y = x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a)
    ragged = 0.5 * R.noise(61, 4) + 0.2 * R.noise(62, 1.2)
    steps = DATA["cantera"]["suelo"] + np.cumsum(DATA["cantera"]["escalones"])
    # Los lados se pierden bajo tierra arrimada, que sube con los escalones por el oeste y se queda baja por el este.
    side = np.where(x < 0, np.interp(y, [-8, -5.2, -2.4, 0.8, 8], [steps[0] - 0.4, steps[0], steps[1], steps[2], steps[2]]), steps[0]) + 0.08 + 0.14 * R.noise(65, 2.2)
    beside = smoothstep(long / 2 + 5.0, long / 2 + 0.2, np.abs(x)) * smoothstep(-wide / 2 - 3.0, -wide / 2 + 1.0, y) * smoothstep(wide / 2 + 3, wide / 2 - 1, y)
    z = z + (side - z) * beside
    within = smoothstep(0.0, 0.7, np.minimum(long / 2 - 0.5 - np.abs(x), wide / 2 + 0.4 - y) + 1.6 * ragged) * smoothstep(-wide / 2 - 3.4, -wide / 2 - 0.6, y)
    z = z + (np.minimum(z, DATA["cantera"]["suelo"] + 0.03 * R.noise(63, 2)) - z) * within
    behind = smoothstep(4.5, 0.6, y - wide / 2) * smoothstep(-0.2, 0.6, y - wide / 2 - 0.4 - ragged) * smoothstep(long / 2 + 3, long / 2 - 3, np.abs(x))
    z = z + (DATA["cantera"]["suelo"] + sum(DATA["cantera"]["escalones"]) + 0.06 + 0.10 * R.noise(64, 2.5) - z) * behind
    rock = np.maximum(rock, 0.8 * within)

    # Los caminos hunden un poco la tierra y le quitan los bultos.
    path = np.full(R.E.shape, 1e3)
    for line in DATA["caminos"].values():
        path = np.minimum(path, R.near_line(line)[0])
    worn = smoothstep(1.7, 0.4, path) * smoothstep(0.5, 2.5, out)
    z = z + (R.blur(z, 1.6) - 0.06 - z) * worn
    rock *= 1 - 0.8 * worn

    gy, gx = np.gradient(z, R.STEP)
    slope = np.hypot(gx, gy)
    rock = np.maximum(rock * smoothstep(0.10, 0.40, slope), 0.9 * smoothstep(0.45, 0.85, slope) * (out > 0.6))
    for name, at in {"plaza": (8, -31), "norte de D": (3, 20), "oeste de D": (-9, 9), "entre D y C": (6, 1.2), "sur de B": (-1, -16), "este de C": (30, -4), "junto a la puerta": (16.2, -22), "escalera": (21.8, -26.5),
                     "casas halladas": (-146, 59), "cumbre": (-60, 40)}.items():
        print(f"  suelo en {name}: {R.at(z, *at):.2f}")
    R.save("evidencia", z, error=0.10, rock=rock, path=np.minimum(path, 50), out=np.minimum(out, 60), earth=earth, square=flat)
    lighter(z, out)


def lighter(z, out):
    """Vuelve a hacer la malla: a medio palmo junto a las obras, donde se mira de cerca, y más suelta lejos."""
    fine = np.interp(out, [2, 9, 28], [2.0, 1.0, 0.30])
    R.mesh(z * fine, 0.036, "evidencia")
    file = R.OUT / "ground-evidencia.npz"
    with np.load(file) as g:
        v, f = g["v"], g["f"]
    v[:, 2] = [R.at(z, x, y) for x, y in v[:, :2]]
    np.savez_compressed(file, v=v, f=f)


if __name__ == "__main__":
    for version in P.VERSIONS:
        R.use(version)
        evidencia()
