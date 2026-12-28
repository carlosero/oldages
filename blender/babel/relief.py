"""Prepara el terreno: la llanura de Babilonia, con el río donde pasaba entonces.

No parte del relieve de hoy. El río se ha movido, los ladrilleros vaciaron la torre y encima hay escombros de siglos
posteriores. Se levanta con las orillas y los niveles antiguos que publicaron los excavadores, y entre ellos se calcula.

    .venv/bin/python -I blender/babel/relief.py [relatos] [real]
"""

import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import PchipInterpolator, RBFInterpolator

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import plan as P  # noqa: E402
from comun import relief as R  # noqa: E402
from comun.fields import smoothstep  # noqa: E402

ORDER = np.argsort(P.RIVER_Y)
WEST = PchipInterpolator(np.array(P.RIVER_Y, float)[ORDER], np.array(P.RIVER_W, float)[ORDER])
EAST = PchipInterpolator(np.array(P.RIVER_Y, float)[ORDER], np.array(P.RIVER_E, float)[ORDER])


def river(wander=0.0):
    """Metros hasta la orilla, positivos en el agua, y de qué lado queda la más cercana: 0 la oeste y 1 la este."""
    lean = lambda bank: np.cos(np.arctan(bank.derivative()(R.Y)))  # noqa: E731
    w = (R.E - WEST(R.Y)) * lean(WEST)
    e = (EAST(R.Y) - R.E) * lean(EAST)
    return np.minimum(w, e) + wander, np.where(w < e, 0.0, 1.0)


def plain():
    """La llanura sin ciudad: casi plana, algo más alta junto al río, con cauces viejos que apenas se notan."""
    big, mid, small = R.noise(11, 700, 2.2), R.noise(12, 160, 1.9), R.noise(13, 26, 1.6)
    d, side = river(5.0 * R.noise(14, 90, 1.8) + 1.6 * R.noise(15, 22, 1.5))
    out = np.maximum(-d, 0)
    z = 0.15 + 0.42 * big + 0.16 * mid + 0.07 * small
    z += 1.15 * np.exp(-((out / 95) ** 2)) * smoothstep(0, 16, out)  # el río deja más barro junto a su orilla
    # Cauces abandonados, casi borrados.
    scar = np.abs(np.sin((R.E * 0.86 + 0.32 * R.Y + 120 * R.noise(16, 900, 2.4)) / 128))
    z -= 0.55 * smoothstep(0.16, 0.0, scar) * smoothstep(150, 320, out)
    # La orilla este es un escalón; la oeste, una playa de barro.
    bank = np.where(side > 0.5, 0.34, 0.11 + 0.05 * mid)
    z = np.minimum(z, P.WATER + bank * out + 0.10 * small * smoothstep(0, 8, out))
    deep = P.WATER - (P.WATER - P.BED) * (1 - np.exp(-np.maximum(d, 0) / np.where(side > 0.5, 13, 24)))
    z = np.where(d > 0, deep + 0.25 * mid * smoothstep(4, 20, d), z)
    # Un banco de arena en medio del río, como los que cambian de sitio con cada crecida.
    a = np.radians(8)
    u, v = (R.E + 336) * np.cos(a) + (R.Y - 610) * np.sin(a), -(R.E + 336) * np.sin(a) + (R.Y - 610) * np.cos(a)
    bar = 1 - np.hypot(u / 21, v / 118) + 0.10 * R.noise(17, 50, 1.6)
    z = np.maximum(z, np.where(bar > -0.6, P.WATER - 1.5 + 2.6 * smoothstep(-0.35, 0.75, bar), -99))
    return z, d


def tales():
    """La llanura de los dos relatos: es la misma, con las zanjas de donde sale el barro."""
    R.use("genesis")
    z, d = plain()
    yard = smoothstep(210, 120, np.hypot(R.E - 40, R.Y + 40))
    z = z * (1 - yard) + 0.05 * yard + 0.05 * R.noise(18, 30, 1.6) * yard  # el suelo pisado de la obra
    edge = 3.2 * R.noise(19, 26, 1.6)
    dug = np.full(z.shape, 1e3)
    for k, (x, y) in enumerate(P.PITS):
        rng = np.random.default_rng(k)
        half = rng.uniform(13, 21), rng.uniform(10, 16)
        turn = np.radians(P.TURN + rng.uniform(-9, 9))
        u = np.abs((R.E - x) * np.cos(turn) + (R.Y - y) * np.sin(turn)) - half[0]
        v = np.abs(-(R.E - x) * np.sin(turn) + (R.Y - y) * np.cos(turn)) - half[1]
        out = np.maximum(u, v) + edge
        # Se cava por tandas: cada banco, un escalón. En los más hondos aflora el agua del subsuelo.
        steps = -0.9 * smoothstep(0.4, -0.9, out) - 0.8 * smoothstep(-3.4, -4.6, out + 1.5 * np.sin(k + R.E / 7)) - (0.55 if k % 3 else 0.2) * smoothstep(-7.5, -8.8, out)
        z = np.minimum(z, np.minimum(z, 0.35) + steps)
        # La tierra que se aparta queda en el borde.
        z += 0.5 * np.exp(-(((out - 3.4) / 1.9) ** 2)) * smoothstep(-0.3, 0.7, np.sin(k * 2.1 + np.arctan2(R.Y - y, R.E - x) * 1.0))
        dug = np.minimum(dug, out)
    z, shore = R.pour(z, P.WATER)
    for version in ("genesis", "jubileos"):
        R.use(version)
        R.save(version, z, error=0.13, shore=shore, river=d, dug=dug)


def levels(spots):
    """Una superficie suave que pasa por los niveles excavados."""
    p = np.array(spots, float)
    k = 14  # se calcula cada catorce puntos y se une
    e, y = R.E[::k, ::k], R.Y[::k, ::k]
    e, y = np.pad(e, ((0, 1), (0, 1)), mode="reflect", reflect_type="odd"), np.pad(y, ((0, 1), (0, 1)), mode="reflect", reflect_type="odd")
    z = RBFInterpolator(p[:, :2] / 100, p[:, 2], kernel="thin_plate_spline", smoothing=0.004)(np.c_[e.ravel(), y.ravel()] / 100).reshape(e.shape)
    i, j = np.mgrid[0:R.N, 0:R.N] / k
    return np.clip(ndi.map_coordinates(z, [i, j], order=1), -0.4, 15.2)


def real():
    """Babilonia hacia 570 a.C.: la llanura, la ciudad subida sobre sus escombros, terrazas, muelle y foso."""
    import calles as C

    R.use("real")
    big, mid, small = R.noise(11, 700, 2.2), R.noise(12, 160, 1.9), R.noise(13, 26, 1.6)
    z = 0.25 + 0.38 * big + 0.14 * mid + 0.06 * small
    # Dentro de las murallas, el suelo que fueron subiendo.
    via = [(x, y, h) for (x, y), h in zip(C.VIA, C.VIA_Z)]
    cross = [(x, y, h) for (x, y), h in zip(C.CROSS, C.CROSS_Z)]
    town = levels([*C.SPOTS, *via[4:], *cross]) + 0.10 * small + 0.10 * mid
    inner = np.zeros(z.shape, bool)
    for x0, x1, west in ((-1200, 60, True), (-400, 1200, False)):
        ring = [(-1130, 190), (-392, 402), (-300, 430), (-150, 0), (150, -800), (160, -960), (84, -980), (-300, -1090), (-1130, -1330)] if west else \
               [(-160, 700), (172, 795), (1130, 1350), (1130, -492), (300, -904), (200, -900), (-60, -400), (-160, 0)]
        inner |= R.fill(ring)
    t = smoothstep(-16, 10, R.signed(inner))
    z = z * (1 - t) + town * t
    # La calle que baja de la Puerta de Ishtar, sobre su terraplén.
    dist, along = R.near_line(via)
    pts = np.array(via)
    run = np.r_[0, np.cumsum(np.hypot(*np.diff(pts[:, :2], axis=0).T))]
    level = np.interp(along, run / run[-1], pts[:, 2])
    # Al norte de la puerta va entre dos muros: por fuera de ellos el suelo cae de golpe.
    edge = np.where(R.Y > 800, 19.0, 46.0)
    k = smoothstep(edge, 11.0, dist)
    z = z * (1 - k) + level * k
    dist, along = R.near_line(C.APPROACH)
    pts = np.array(C.APPROACH)
    run = np.r_[0, np.cumsum(np.hypot(*np.diff(pts[:, :2], axis=0).T))]
    k = smoothstep(34.0, 11.0, dist) * (R.Y > 997)
    z = z * (1 - k) + np.interp(along, run / run[-1], pts[:, 2]) * k
    k = smoothstep(26, 9, R.near_line(cross)[0])
    level = np.interp(R.E, [q[0] for q in reversed(cross)], [q[2] for q in reversed(cross)])
    z = z * (1 - k) + level * k
    # Explanadas: cada edificio excavado, a su nivel.
    z = R.flatten(z, C.TERRACE, 15.0, 1.6, 4.0)  # el escalón queda bajo el paso de ladrillo que corre junto al muro
    z = R.flatten(z, C.OUTWORK, 8.0, 1.6, 4.0)
    z = R.flatten(z, [(-168, 562), (-172, 748), (112, 834), (150, 800), (182, 584)], 11.6, 3.0)  # entre el palacio y las murallas
    for b in C.PLAN["buildings"]:
        if b["zone"] == "recinto":
            continue
        floor = C.FLOORS.get(b["zone"])
        if b["zone"] == "merkes":
            z = R.flatten(z, b["ring"], float(np.median(z[R.fill(b["ring"])])) + 0.10, 0.8, 0.7)
            continue
        for ring in C.ESAGIL_RINGS if b["zone"] == "esagil" else [b["ring"]]:
            z = R.flatten(z, ring, floor, 1.4, 2.2)  # el escalón queda metros adentro, tapado por los muros
    z = R.flatten(z, [(-124, 216), (266, 294), (381, -98), (-73, -186), (-130, 102)], C.COURT, 6.0, 0.6)
    z = np.where(R.fill([(-124, 216), (266, 294), (381, -98), (-73, -186), (-130, 102)]), np.minimum(z, C.COURT + 0.05 * small), z)
    # Río y foso. El este y la cara de dentro del foso son muros; lo demás, orilla de barro.
    water = R.fill(C.river())
    west, east = R.near_line(C.WEST)[0], R.near_line(C.EAST)[0]
    wet = np.where(water, 1.0, -1.0)
    d = np.minimum(west, east) * wet
    beach = 0.16 + 0.05 * mid
    z = np.where(~water & (west < east), np.minimum(z, P.WATER + beach * west + 0.08 * small * smoothstep(0, 8, west)), z)
    deep = P.WATER - (P.WATER - P.BED) * (1 - np.exp(-np.minimum(west / 24, 0.35 + east / 9)))
    z = np.where(water, deep + 0.2 * mid * smoothstep(4, 20, d), z)
    quay = np.minimum.reduce([R.near_line(C.shift(points, side * C.WALL["kar"]))[0] for points, side, _ in C.BANKS.values()])
    for ring in C.MOATS.values():
        m = R.fill(ring)
        far = np.where(m, 1.0, -1.0) * R.near_line(ring, closed=True)[0] + 0.5 * small  # a la línea y no a la máscara: sin dientes
        far = np.where(~m & (quay < 7), np.minimum(far, 0) * 9, far)  # detrás del muro del foso el suelo no baja
        ditch = np.maximum(-4.2, P.WATER + 0.2 - 0.5 * far)
        z = np.where(m, np.where(water, np.minimum(z, ditch), ditch), z)  # en la boca manda el fondo del río
        z = np.where(~m & (far > -6) & ~water, np.minimum(z, P.WATER + 0.3 - 0.55 * far), z)
        d = np.maximum(d, far)
    z, shore = R.pour(z, P.WATER)
    R.save("real", z, error=0.28, shore=shore, river=d, inner=R.signed(inner), dug=np.full(z.shape, 1e3))


if __name__ == "__main__":
    jobs = {"relatos": tales, "real": real}
    for job in sys.argv[1:] or jobs:
        jobs[job]()
