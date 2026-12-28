"""Terreno de las dos maquetas de Santorini.

    .venv/bin/python -I blender/santorini/relief.py [evidencia] [erupcion]

La ciudad está hoy bajo metros de pómez, así que su suelo no sale de ningún satélite: es una superficie lisa que
pasa por los puntos de `P.GROUND` y baja a cero en la orilla antigua. La isla entera sale del relieve de hoy.
"""

import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import RBFInterpolator

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]

import lots
import plan as P
from comun import relief as R
from comun.fields import smoothstep


def coast(step=4.0):
    """Orilla antigua con las esquinas redondeadas."""
    p = np.array(P.COAST, float)
    run = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    s = np.arange(0, run[-1], step)
    q = np.c_[np.interp(s, run, p[:, 0]), np.interp(s, run, p[:, 1])]
    return ndi.gaussian_filter1d(q, 14 / step, axis=0, mode="nearest")


LAP = 1.7  # metros que la tierra perdida pisa por encima de la de hoy, en la costura


def city():
    R.use("evidencia")
    shore = coast()
    land = R.fill([*map(tuple, shore), (900, 900), (-900, 900)])
    d = R.signed(land) + 2.2 * R.noise(3, 26, 1.8) * smoothstep(60, 20, R.near_line(shore)[0])
    near = shore[(np.abs(shore[:, 0]) < 380) & (np.abs(shore[:, 1]) < 380)][::3]
    paving = [q for street in P.STREETS.values() for q in street["line"]] + [(*q, sq["level"]) for sq in P.SQUARES.values() for q in sq["ring"]]
    known = np.vstack([np.array(P.GROUND, float), np.array(paving, float), np.c_[near, np.full(len(near), 0.2)]])
    smooth = RBFInterpolator(known[:, :2], known[:, 2], kernel="thin_plate_spline", smoothing=0.5)
    k = 16
    coarse = smooth(np.c_[R.E[::k, ::k].ravel(), R.Y[::k, ::k].ravel()]).reshape(R.E[::k, ::k].shape)
    z = ndi.map_coordinates(coarse, np.mgrid[0:R.N, 0:R.N] / k, order=3, mode="nearest")

    # Fuera de la ciudad el suelo es más bravo; dentro, liso.
    town = np.zeros((R.N, R.N), bool)
    for q in lots.lots():
        town |= R.fill(q["ring"])
    built = R.signed(ndi.binary_closing(np.pad(town, 40), iterations=34)[40:-40, 40:-40] | R.disc((-10, 20), 45))
    wild = smoothstep(4, -26, built)
    z = z + wild * (1.5 * R.noise(11, 80, 2.4) + 0.20 * R.noise(12, 16, 2.0)) + 0.05 * R.noise(13, 9, 1.6)

    # Bancales en las laderas: el suelo sube en escalones de metro y medio.
    fields = np.zeros((R.N, R.N))
    for ring in P.FIELDS:
        fields = np.maximum(fields, smoothstep(0, 14, R.signed(R.fill(ring))))
    fields *= smoothstep(6, 22, -built) * smoothstep(12, 34, d) * smoothstep(-0.55, -0.15, R.noise(17, 70, 2.2))
    high = 1.5
    wave = z + 0.5 * R.noise(18, 60, 2.4)
    step = np.floor(wave / high)
    into = wave / high - step
    slope = np.hypot(*np.gradient(R.blur(z, 6), R.STEP))
    tread = high * (step + 0.10 * into + 0.90 * smoothstep(1 - np.clip(slope * 0.8 / high, 0.05, 0.6), 1, into)) - (wave - z)
    steps = fields * smoothstep(0.035, 0.09, slope)
    z = z * (1 - steps) + tread * steps

    # Orilla: arena en las dos calas y roca en lo demás.
    sand = np.zeros((R.N, R.N))
    for line in P.COVES.values():
        dist, t = R.near_line(line)
        sand = np.maximum(sand, smoothstep(46, 16, dist) * smoothstep(0, 0.2, t) * smoothstep(1, 0.8, t))
    crag = 1.5 + 1.1 * R.noise(21, 34, 1.6) + 0.5 * R.noise(22, 7, 1.3)
    rocky = np.minimum(np.maximum(z, np.maximum(0.25, crag) * smoothstep(0.5, 3.2, d)), 0.25 + 1.25 * np.maximum(d, 0) + 0.4 * R.noise(23, 5, 1.2))
    beach = np.minimum(np.maximum(z, 0.02), 0.095 * np.maximum(d, 0) + 0.012 * np.maximum(d - 22, 0) ** 1.6)
    dry = beach * sand + rocky * (1 - sand)
    w = np.maximum(-d, 0)
    under = -(0.07 * w * sand + (0.9 * (1 - np.exp(-w / 2.2)) + 0.11 * w) * (1 - sand))
    under = -13.5 * np.tanh(-under / 13.5) + 0.35 * R.noise(24, 16, 1.6) * smoothstep(2, 14, w) * (1 - 0.7 * sand)
    z = np.where(d > 0, dry, np.minimum(under, -0.03))

    # Calles y plazas halladas.
    paved = np.full((R.N, R.N), 1e3)
    for q in P.STREETS.values():
        z, dist = R.road(z, q["line"], q["wide"] / 2 + 0.7, q["wide"] / 2 + 5)
        paved = np.minimum(paved, dist - q["wide"] / 2)
    for q in P.SQUARES.values():
        z = R.flatten(z, q["ring"], q["level"], 5, inner=-0.8)
        paved = np.minimum(paved, -R.signed(R.fill(q["ring"])))
    z = R.flatten(z, R.square(P.FORGE["at"], np.array(P.FORGE["size"]) / 2, P.FORGE["turn"]), R.at(z, *P.FORGE["at"]), 3)

    # Lo trillado: entre las casas, en los caminos y en las playas junto al agua.
    z, water = R.pour(z, P.WATER)
    R.save("evidencia", z, 0.24, shore=water, town=smoothstep(-14, 3, built), sand=sand, fields=fields, paved=paved)
    fine_mesh("evidencia", z, 1 + 4 * np.exp(-((z / 0.7) ** 2)), 0.24)


# --- La isla entera -------------------------------------------------------------------------------
def solve(z, known, rounds=6000):
    """Rellena lo que no se sabe con la superficie más lisa que une lo que sí. Trabaja en casillas de unos 70 metros."""
    k = 4
    small, fixed = z[::k, ::k].copy(), known[::k, ::k]
    small[~fixed] = small[fixed].mean()
    near = ndi.distance_transform_edt(~fixed, return_distances=False, return_indices=True)
    small = small[tuple(near)]
    for _ in range(rounds):
        m = (np.roll(small, 1, 0) + np.roll(small, -1, 0) + np.roll(small, 1, 1) + np.roll(small, -1, 1)) / 4
        small = np.where(fixed, small, small + 1.0 * (m - small))
    return ndi.map_coordinates(small, np.mgrid[0:R.N, 0:R.N] / k, order=1, mode="nearest")


def gullies(z, where, deep, seed, rounds=4):
    """Barrancos: el agua baja por la cuesta, se junta y excava más donde pasa más. `where` es dónde actúa, de 0 a 1.

    Se repite varias veces: los primeros surcos atraen el agua y acaban siendo valles.
    """
    z = z + where * (13 * R.noise(seed, 900, 2.6) + 2.2 * R.noise(seed + 1, 220, 2.0))
    ways = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
    index = np.arange(z.size).reshape(z.shape)
    for turn in range(rounds):
        rough = z + 0.5 * where * R.noise(seed + 5 + turn, 60, 1.0)
        drop = np.stack([(rough - np.roll(rough, (-i, -j), (0, 1))) / np.hypot(i, j) for i, j in ways])
        to = np.choose(drop.argmax(0), [np.roll(index, (-i, -j), (0, 1)) for i, j in ways])
        to = np.where(drop.max(0) > 0, to, -1).ravel().tolist()
        flow = [1.0] * rough.size
        for i in np.argsort(-rough, axis=None).tolist():
            if to[i] >= 0:
                flow[to[i]] += flow[i]
        flow = np.array(flow).reshape(rough.shape)
        slope = np.hypot(*np.gradient(R.blur(z, 70), R.STEP))
        cut = np.clip(np.log2(R.blur(flow, 16)) - 3.0, 0, 9) * smoothstep(0.02, 0.16, slope)
        z = R.blur(z - where * deep / rounds * cut, 17)
    return z


def soft(points, wide=170, rough=120, seed=70):
    """Máscara de un polígono con las esquinas redondeadas y la orilla quebrada, como una costa de verdad."""
    d = R.blur(np.clip(R.signed(R.fill(points)), -1500, 1500), wide)
    return d + rough * R.noise(seed, 1100, 2.0) + 0.3 * rough * R.noise(seed + 1, 240, 1.6) > 0


def big(mask, square):
    """Quita los trozos sueltos que midan menos de esos metros cuadrados."""
    names, n = ndi.label(mask)
    size = ndi.sum(mask, names, np.arange(1, n + 1)) * R.STEP**2
    return np.isin(names, 1 + np.nonzero(size > square)[0])


def island():
    """La isla de hoy, sin lo que salió después, y aparte la tapa: la parte que se hundió al final de la erupción [K18]."""
    R.use("erupcion")
    today, deep = R.today(R.copernicus()), R.today(R.seabed())
    kameni = R.disc((-700, 5900), 2150)
    dry = big((today > 0.6) & ~kameni, 60_000)
    today = R.refill(today, [(6150, 6800), (6700, 6800), (7650, 4300), (7150, 4200)], 60)  # la pista del aeropuerto
    off = ndi.distance_transform_edt(~dry) * R.STEP
    sea = np.minimum(R.refill(deep, kameni, 200), -1.0 - 0.035 * off)
    z = np.where(dry, np.maximum(today, 0.6), sea)

    # Akrotiri, con el suelo de entonces: hoy está bajo decenas de metros de ceniza.
    old = np.load(R.OUT / "relief-evidencia.npz")["z"]
    side = P.VERSIONS["evidencia"]
    c, h = side["CENTER"], side["HALF"]
    k = (old.shape[0] - 1) / (2 * h)
    ancient = ndi.map_coordinates(ndi.gaussian_filter(old, R.STEP * k / 3), [(c[1] + h - R.Y) * k, (R.E - c[0] + h) * k], order=1, mode="nearest")
    south = R.fill([*map(tuple, coast()), (615, 900), (-1000, 900), (-1000, -394)])  # con el cabo del oeste, que cierra la otra bahía
    around = (R.E > -720) & (R.E < 600) & (R.Y > -394) & (R.Y < 200)
    drown = around & ~south & dry
    z = np.where(drown, np.minimum(z, -1.0 - 0.05 * np.maximum(-R.signed(south), 0)), z)
    bank = ndi.distance_transform_edt(~drown) * R.STEP  # la costa de hoy baja en ladera hasta la de entonces
    z = np.where(dry & ~drown & (bank < 260), np.minimum(z, 0.7 + bank * (0.24 + 0.0026 * bank) * (1 + 0.3 * R.noise(79, 150))), z)
    w = smoothstep(430, 235, np.hypot(R.E - c[0], R.Y - c[1]))
    z = z * (1 - w) + (ancient + P.DRIFT["deep"] * smoothstep(0.6, 3, ancient)) * w
    # Esa ladera sale de distancias que saltan de casilla en casilla, y los bancales, en cuadros: se alisa todo menos la orilla.
    land = z > 0.6
    level = R.blur(np.where(land, z, 0.0), 34) / np.maximum(R.blur(land.astype(float), 34), 1e-3)
    near = R.blur((land & ((dry & ~drown & (bank < 290)) | (w > 0.02))).astype(float), 30)
    flat = np.where(land, z + (level - z) * smoothstep(1.2, 5.5, z) * smoothstep(0.1, 0.8, near), z)
    under = smoothstep(P.DRIFT["reach"] - 10, P.DRIFT["reach"] - 50, np.hypot(R.E - P.DRIFT["at"][0], R.Y - P.DRIFT["at"][1]))
    z = flat - np.maximum(flat - z, 0) * under  # bajo la pómez solo baja: si subiera, asomaría en la orilla
    # Ahí el suelo lo pone una lámina más fina, la de la pómez: el relieve pasa por debajo, menos en el agua.
    z = z - 3.6 * smoothstep(P.DRIFT["reach"] - 14, P.DRIFT["reach"] - 60, np.hypot(R.E - P.DRIFT["at"][0], R.Y - P.DRIFT["at"][1])) * smoothstep(-1.5, 1.5, ancient)

    # Lo que se hundió: la bahía de hoy con sus acantilados, más el costado del sudoeste.
    bay = soft(P.BAY, 90, 90, 71) & ~dry
    steep = np.hypot(*np.gradient(R.blur(np.maximum(today, 0), 28), R.STEP)) > 0.30
    far = ndi.distance_transform_edt(~bay) * R.STEP
    torn = ndi.binary_propagation(bay, mask=bay | (steep & (far < 950) & ~kameni))
    torn = ndi.binary_closing(np.pad(torn, 20), iterations=9)[20:-20, 20:-20]
    torn = ndi.binary_dilation(torn, iterations=2)
    lost = soft(P.LOST, 170, 130, 73)
    region = torn | (lost & ~dry)
    lagoon = soft(P.LAGOON, 130, 130, 75)
    channel, _ = R.near_line(P.CHANNEL)
    channel = channel + 45 * R.noise(77, 500)
    wet = (lagoon | (channel < 130)) & region
    solid = region & ~wet

    # Altura de esa tierra: une lo alto de los acantilados con la orilla de la laguna, pasando por una cresta al sur.
    known = ~region | wet
    base = np.where(wet, 0.0, np.where(region, 0.0, np.where(dry, z, 0.0)))
    outside = ~region & ~dry
    base[outside] = 0.0
    for line in P.CREST:
        dist, t = R.near_line([q[:2] for q in line])
        p = np.array(line, float)
        run = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]
        on = (dist < 55) & solid
        base[on] = np.interp(t[on], run / run[-1], p[:, 2])
        known |= on
    lid = solve(base, known)
    shore = R.signed(solid)  # metros hasta el agua o hasta la tierra que sigue
    water_far = ndi.distance_transform_edt(~(wet | outside)) * R.STEP
    w = smoothstep(0, 260, water_far) * smoothstep(0, 240, ndi.distance_transform_edt(solid) * R.STEP)
    lid = gullies(R.blur(lid, 60), w * solid, 24.0, 61)
    lid = np.maximum(lid, 1.5 + 0.05 * np.minimum(water_far, 200) + 6 * smoothstep(20, 90, water_far) * (0.6 + 0.4 * R.noise(63, 300)))
    # Anillo de ceniza y piedra alrededor de la boca.
    r = np.hypot(R.E - P.VENT[0], R.Y - P.VENT[1]) * (1 + 0.16 * R.noise(64, 900))
    lid = lid + 74 * np.exp(-(((r - 470) / 150) ** 2)) * solid
    lid = np.where(r < 400, np.minimum(lid, -14 + 0.30 * np.maximum(r - 250, 0)), lid)
    # Bajo el agua: el fondo somero de la laguna y el talud de fuera.
    inward = ndi.distance_transform_edt(wet) * R.STEP
    beyond = ndi.distance_transform_edt(~region) * R.STEP
    lid = np.where(wet, -np.where(channel < 130, 10, 70) * (1 - np.exp(-inward / 260)) - 1.0, lid)
    # Islote del volcán: un cono bajo de lava negra, con su cráter.
    x, y = R.E - P.ISLET[0], R.Y - P.ISLET[1]
    a = np.arctan2(y, x)
    r = np.hypot(x, y) / (1 + 0.055 * np.sin(3 * a + 0.7) + 0.045 * np.sin(5 * a + 2.1) + 0.03 * np.sin(9 * a) + 0.03 * R.noise(65, 500))
    cone = 330 * (1 - (r / 1700) ** 1.5) + 13 * R.noise(66, 420, 2.1) * smoothstep(1750, 1300, r) - 60 * np.exp(-((r / 190) ** 4))
    cone = np.where(r > 1700, -70 * smoothstep(1700, 2400, r) - 1.0, np.maximum(cone, 1.2))
    islet = (r < 2300) & wet
    lid = np.where(islet, np.maximum(lid, cone), lid)
    pre = r < 2250

    # Costura: la tapa sale de lo alto de los acantilados de hoy y se une a su propia altura en 420 metros. Por fuera
    # sigue 55 metros más, a palmo y medio del suelo; en la costa, por debajo del agua.
    ground = dry & ~region
    near, (gi, gj) = ndi.distance_transform_edt(~ground, return_indices=True)
    near *= R.STEP
    step = R.blur(np.where(region, (z + LAP - lid)[gi, gj], z + LAP - lid) * smoothstep(420, 0, near), 26)
    lid = np.where(near < 420, lid + step, lid)
    lid = np.where((near < 160) & (z > 1), np.maximum(lid, z + LAP), lid)
    lid = np.where(region, lid, np.where(dry, z + LAP, -2.0 - 0.35 * beyond))
    seam = 4 * np.exp(-((np.where(region, near, np.where(dry, beyond, 999)) / 58) ** 2))
    cover = ndi.binary_dilation(region, iterations=3)
    if P.VILLAGE:
        z = shelf(z, P.VILLAGE, 70, 420, 0.07)

    z, water = R.pour(z, P.WATER)
    whole = np.where(region, lid, z)
    np.savez_compressed(R.OUT / "tapa.npz", z=lid.astype(np.float32), cover=cover, region=region, islet=pre & region, whole=whole.astype(np.float32),
                        shore=R.pour(whole, P.WATER)[1].astype(np.float32), east=R.east, north=R.north)
    R.shade(whole, R.OUT / "relief-antes.png", P.WATER, {"azimuth": 300, "height": 24})
    R.shade(z, R.OUT / "relief-hoy.png", P.WATER, {"azimuth": 300, "height": 24})
    R.save("erupcion", z, shore=water)
    away = np.hypot(R.E - P.DRIFT["at"][0], R.Y - P.DRIFT["at"][1])
    village = np.hypot(R.E - P.VILLAGE[0], R.Y - P.VILLAGE[1])
    fine_mesh("erupcion", z, 1 + 7 * smoothstep(560, 330, away) + 7 * smoothstep(620, 340, village) + seam, 3.0)
    land = whole > 0
    print("tierra", round(land.sum() * R.STEP**2 / 1e6, 1), "km2; laguna", round((wet & (lid < 0)).sum() * R.STEP**2 / 1e6, 1), "km2; islote", round(np.maximum(cone + 70, 0)[r < 2400].sum() * R.STEP**2 / 1e9, 2), "km3")
    lid_mesh(lid, cover, pre & region, 1 + seam, cover & ground)


def shelf(z, at, inner, outer, steep):
    """Repisa suave alrededor de `at`: sigue la pendiente de la propia ladera, sin pasar de `steep`, y se une a ella en `outer` metros."""
    x, y = R.E - at[0], R.Y - at[1]
    far = np.hypot(x, y)
    near = far < inner * 1.5
    gx, gy, level = np.linalg.lstsq(np.c_[x[near], y[near], np.ones(near.sum())], z[near], rcond=None)[0]
    k = min(1.0, steep / max(np.hypot(gx, gy), 1e-6))
    t = smoothstep(outer, inner, far)
    print("aldea: pendiente de la ladera", round(float(np.hypot(gx, gy)), 3), "altura", round(float(level), 1))
    return z * (1 - t) + (level + k * (gx * x + gy * y) * np.minimum(1, 1.4 * inner / np.maximum(far, 1))) * t


def fine_mesh(name, z, care, error):
    """La malla del taller se aparta lo mismo en todas partes. Esta se ajusta `care` veces más donde hace falta: la orilla, o la ciudad enterrada."""
    from pydelatin import Delatin

    out = np.hypot(R.E - P.CENTER[0], R.Y - P.CENTER[1])
    z = np.where(out > P.RADIUS + 7 * R.STEP, 0.0, z)
    tin = Delatin((z * care).astype(np.float32), max_error=error)
    v, f = tin.vertices, tin.triangles
    i, j = v[:, 0].astype(int), v[:, 1].astype(int)
    seen = z * care
    flip = np.abs(seen[R.N - 1 - j, i] - v[:, 2]).mean() < np.abs(seen[j, i] - v[:, 2]).mean()
    row = R.N - 1 - j if flip else j
    xyz = np.c_[R.east[i], R.north[row], z[row, i]]
    a, b, c = (xyz[f[:, k]] for k in range(3))
    back = np.cross(b - a, c - a)[:, 2] < 0
    f = f.copy()
    f[back] = f[back][:, ::-1]
    f = f[(out[row, i][f] < P.RADIUS + 2 * R.STEP).any(1)]
    used, f = np.unique(f, return_inverse=True)
    np.savez_compressed(R.OUT / f"ground-{name}.npz", v=xyz[used].astype(np.float32), f=f.reshape(-1, 3).astype(np.int32))
    print(name, "malla afinada", len(f.reshape(-1, 3)), "triángulos")


def lid_mesh(lid, cover, islet, care, lap):
    """Malla de la tapa: el islote va aparte, porque es otra pieza, y también la tira `lap`, que pisa la tierra de hoy."""
    from pydelatin import Delatin

    parts = {}
    for name, mask, error in (("isla-perdida", cover & ~islet, 4.0), ("pre-kameni", islet, 4.5)):
        a = np.where(ndi.binary_dilation(mask, iterations=2), lid, -40.0)
        a = np.maximum(a, -40.0)
        seen = a * care
        tin = Delatin(seen.astype(np.float32), max_error=error)
        v, f = tin.vertices, tin.triangles
        i, j = v[:, 0].astype(int), v[:, 1].astype(int)
        flip = np.abs(seen[R.N - 1 - j, i] - v[:, 2]).mean() < np.abs(seen[j, i] - v[:, 2]).mean()
        row = R.N - 1 - j if flip else j
        xyz = np.c_[R.east[i], R.north[row], a[row, i]]
        in_mask, up = mask[row, i], xyz[:, 2] > -9.0
        over = lap[row, i]
        keep = in_mask[f].any(1) & up[f].any(1) & (in_mask[f].all(1) | ~over[f].any(1))  # sobre tierra acaba sin faldón
        f = f[keep]
        p, q, s = (xyz[f[:, k]] for k in range(3))
        back = np.cross(q - p, s - p)[:, 2] < 0
        f = f.copy()
        f[back] = f[back][:, ::-1]
        strip = over[f].any(1)
        for part, faces in ((name, f[~strip]), (f"{name}-borde", f[strip])):
            if len(faces):
                used, g = np.unique(faces, return_inverse=True)
                parts[f"{part}_v"], parts[f"{part}_f"] = xyz[used].astype(np.float32), g.reshape(-1, 3).astype(np.int32)
                print(part, "triángulos", len(faces))
    np.savez_compressed(R.OUT / "tapa-malla.npz", **parts)


if __name__ == "__main__":
    for name in sys.argv[1:] or ["evidencia"]:
        {"evidencia": city, "erupcion": island}[name]()
