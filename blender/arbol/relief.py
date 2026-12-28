"""Prepara el terreno: el relieve de hoy, con las tres cimas que los mapas de satélite traen mal.

    .venv/bin/python -I blender/arbol/relief.py [pemon] [nordico]

Copernicus hunde las cimas del Roraima y del Kukenán, le falta una franja del Roraima y no trae Wei-Assipu. Se
corrigen con el contorno de `contornos.json`, el láser de ICESat-2 y los puntos de GPS publicados: ver `plan.LIFT`.
Las paredes no van aquí: el suelo salta de abajo arriba y una malla propia (`paredes.py`) tapa el salto.
"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from pydelatin import Delatin
from scipy import ndimage as ndi
from scipy.interpolate import CubicSpline

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import plan as P  # noqa: E402
from comun import relief as R  # noqa: E402
from recortes import need  # noqa: E402

RIMS = json.loads((HERE / "contornos.json").read_text(encoding="utf-8"))


BOOST = 3.0  # cuánto se afina la malla en los escalones de roca de la sabana


def local(ring):
    """De latitud y longitud a metros del disco."""
    a = np.array(ring, float)
    return np.c_[(a[:, 1] - P.ORIGIN[1]) * P.DEGREE[1], (a[:, 0] - P.ORIGIN[0]) * P.DEGREE[0]]


def sample(crop, order=1):
    """Un recorte llevado a la cuadrícula de la maqueta."""
    a, west, north, dx, dy = crop
    lat, lon = P.ORIGIN[0] + R.Y / P.DEGREE[0], P.ORIGIN[1] + R.E / P.DEGREE[1]
    at = [(north - lat) / dy - 0.5, (lon - west) / dx - 0.5]
    grids = [ndi.map_coordinates(g.astype(np.float32), at, order=order, mode="nearest") for g in (np.moveaxis(a, -1, 0) if a.ndim == 3 else [a])]
    return np.dstack(grids) if a.ndim == 3 else grids[0]


def nearest(gap):
    """De qué casilla toma su valor cada una: las de `gap`, de la buena más cercana."""
    return tuple(ndi.distance_transform_edt(gap, return_distances=False, return_indices=True))


def level_top(z, mask, up, spread=(90, 80)):
    """Cima subida `up` metros, sin los picos y pozos que el radar mete junto al borde."""
    top = R.blur(z, 26) + up
    middle = np.median(top[ndi.binary_erosion(mask, iterations=10)])
    return np.clip(top, middle - spread[0], middle + spread[1])


def ledges(z, forest, tops):
    """De 0 a 1, los escalones de roca de la sabana: la página pone roca donde el suelo está empinado, y con triángulos grandes su borde sale en dientes."""
    gy, gx = np.gradient(R.blur(z, 20), R.STEP)
    lean = np.degrees(np.arctan(np.hypot(gx, gy)))
    steep = R.smoothstep(21, 30, lean) * R.smoothstep(66, 58, lean)
    near = ndi.distance_transform_edt(~(tops["roraima"] | tops["kukenan"] | tops["roraiminha"])) * R.STEP
    open_ = R.smoothstep(0.75, 0.45, R.blur(forest, 40)) * R.smoothstep(150, 260, near)
    print("escalones de la sabana, km2:", round(float((steep * open_ * (np.hypot(R.E, R.Y) < P.RADIUS)).sum()) * R.STEP**2 / 1e6, 2))
    return R.blur(steep * open_, 30)


def mesh(z, error, care):
    """Como `comun.relief.mesh`, con la malla más fina donde hay `care`: ahí se exageran las formas pequeñas para repartir los puntos."""
    far = np.hypot(R.E, R.Y) > P.RADIUS + 7 * R.STEP
    z = np.where(far, 0.0, z)
    seen = z + care * (z - R.blur(z, 100))
    tin = Delatin(seen.astype(np.float32), max_error=error)
    v, f = tin.vertices, tin.triangles
    i, j = v[:, 0].astype(int), v[:, 1].astype(int)
    n = z.shape[0]
    flip = np.abs(seen[n - 1 - j, i] - v[:, 2]).mean() < np.abs(seen[j, i] - v[:, 2]).mean()
    row = n - 1 - j if flip else j
    v = np.c_[R.east[i], R.north[row], z[row, i]]
    a, b, c = (v[f[:, k]] for k in range(3))
    f = np.where((np.cross(b - a, c - a)[:, 2] < 0)[:, None], f[:, ::-1], f)
    f = f[np.min([np.hypot(*v[f[:, k], :2].T) for k in range(3)], axis=0) < P.RADIUS + 2 * R.STEP]
    used, f = np.unique(f, return_inverse=True)
    np.savez_compressed(R.OUT / "ground-pemon.npz", v=v[used].astype(np.float32), f=f.reshape(-1, 3).astype(np.int32))
    print("suelo:", len(used), "puntos y", f.size // 3, "triángulos")


def pemon():
    R.use("pemon")
    z = sample(need("roraima"), 3).astype(float)
    rims = {name: local(ring) for name, ring in RIMS.items() if name != "nota"}
    tops = {name: R.fill(ring) for name, ring in rims.items()}
    whole = tops["roraima"]

    # La franja noreste no está en Copernicus: hereda la altura de la cima de al lado, y su pie sube a la del resto.
    seen = ndi.binary_opening((z > 1950) & whole, iterations=3)
    missing = whole & ~seen & (R.E + 0.55 * R.Y > 4300)
    z = np.where(missing, z[nearest(~(whole & ~missing))], z)
    far = ndi.distance_transform_edt(~missing) * R.STEP
    foot = P.WALL_FOOT + 45 * R.noise(4, 700, 1.6)
    z = np.where(whole, z, z + np.maximum(foot - z, 0) * np.exp(-far / 330) * R.smoothstep(1500, 700, far))

    # Junto a las paredes el radar mezcla pie y cima: ahí el pie sigue la forma del talud que hay más abajo.
    for name in ("roraima", "kukenan"):
        gap = ndi.distance_transform_edt(~tops[name]) * R.STEP
        ledge = ~tops[name] & (gap < 75)
        slope = np.where(ledge, z[nearest(ledge | tops[name])], z) + np.where(ledge, 0.6 * (75 - gap), 0)
        z = np.where(tops[name], z, np.where(gap < 160, R.blur(np.where(tops[name], slope[nearest(tops[name])], slope), 22), slope))
        z = np.where(tops[name], level_top(z, tops[name], P.LIFT[name]), z)
    # Al pie de la pared oeste el radar rellenó huecos a franjas: se alisan y se les pone grano.
    gap = ndi.distance_transform_edt(~whole) * R.STEP
    torn = ~whole & (gap < 420) & (R.E < 1700) & (R.Y > -500)
    soft = R.blur(torn.astype(float), 60) * ~whole
    z = z * (1 - soft) + (R.blur(np.where(whole, z[nearest(whole)], z), 85) + 13 * R.noise(6, 260, 1.8)) * soft
    # Wei-Assipu: cara inclinada, de 2.300 metros al norte a 2.200 al sur.
    z = np.where(tops["roraiminha"], 2200 + (R.Y - 2530) / 2140 * 100 + 6 * R.noise(8, 260), z)
    # La cima es un laberinto de roca: el mapa no lo ve, así que el grano es inventado.
    crown = tops["roraima"] | tops["kukenan"]
    inner = ndi.distance_transform_edt(crown) * R.STEP
    z += np.where(crown, 8 * R.noise(5, 420, 2.2) * np.clip(inner / 80, 0, 1), 0)

    # Vegetación de WorldCover: 10 árboles, 20 matorral, 30 hierba, 60 roca desnuda.
    kinds = need("wc_2021")
    a, *where = kinds
    share = lambda *codes: sample((ndi.uniform_filter(np.isin(a, codes).astype(np.float32), 3), *where))  # noqa: E731
    forest = share(10)
    forest = np.where(crown | tops["roraiminha"], 0, forest)
    R.save("pemon", z, error=3.4, forest=forest, bare=share(60), shrub=share(20), top=crown.astype(float), wei=tops["roraiminha"].astype(float),
           **{f"in_{n}": np.clip(R.signed(m), -400, 400) for n, m in tops.items()})
    np.savez(R.OUT / "contornos-pemon.npz", **rims)
    # Bajo la selva el suelo no se ve: ahí la malla va más lisa y gasta menos.
    hidden = np.clip(R.blur(forest, 40) * 1.6 - 0.5, 0, 1) * (inner == 0)
    fine = ledges(z, forest, tops)
    z = z * (1 - fine) + R.blur(z, 30) * fine
    mesh(z * (1 - hidden) + R.blur(z, 70) * hidden, 6.4, BOOST * fine)
    r = np.hypot(R.E, R.Y) < P.RADIUS
    print("disco de", z[r].min().round(), "a", z[r].max().round(), "| selva", round(float(forest[r].mean()), 3), "| cima", np.median(z[whole]).round())


def nordico():
    """El valle de Reykholt, tal como es hoy: Copernicus trae un punto cada 30 metros, y el grano más fino es inventado."""
    R.use("nordico")
    a, west, north, dx, dy = need("reykholt")
    lat, lon = P.ORIGIN[0] + R.Y / P.DEGREE[0], P.ORIGIN[1] + R.E / P.DEGREE[1]
    z = ndi.map_coordinates(a.astype(np.float32), [(north - lat) / dy - 0.5, (lon - west) / dx - 0.5], order=3, mode="nearest").astype(float)
    z = R.blur(z, 16)
    gy, gx = np.gradient(z, R.STEP)
    hill = R.smoothstep(0.03, 0.20, np.hypot(gx, gy))
    z += (0.9 * R.noise(31, 130, 1.9) + 0.35 * R.noise(32, 28, 1.6)) * (0.45 + 0.9 * hill)
    # El río, encajado un par de metros. El agua baja sin parar de este a oeste.
    bends = np.array(P.RIVER, float)
    step = np.r_[0, np.cumsum(np.hypot(*np.diff(bends, axis=0).T))]
    run = np.linspace(0, 1, 240)
    here = CubicSpline(step, bends)(run * step[-1])
    here[:, 1] += 16 * np.sin(run * step[-1] / 47) * np.sin(run * step[-1] / 390)
    step = np.r_[0, np.cumsum(np.hypot(*np.diff(here, axis=0).T))]
    away, along = R.near_line(here)
    along = np.interp(along, step / step[-1], run)
    level = np.minimum.accumulate(ndi.gaussian_filter1d(R.at(R.blur(z, 14), *np.clip(here, -P.HALF + 8, P.HALF - 8).T), 6)[::-1])[::-1] - 0.9  # sube hacia el este
    level = ndi.gaussian_filter1d(level, 5)
    flow = np.interp(along, run, level)
    half = 13 + 5 * R.noise(33, 260, 1.8)
    bank = R.smoothstep(half + 34, half + 2, away)
    z = z * (1 - bank) + np.minimum(z, flow + 0.7) * bank
    z = np.where(away < half + 3, np.minimum(z, flow - 1.3 * R.smoothstep(half + 3, half - 8, away) + 0.35), z)
    ice = np.hypot((R.E - P.WELL[0]) / 1.2, R.Y - P.WELL[1])  # hasta dónde llega la nieve de Mímir, que va aparte del suelo
    # La granja y su poza están en llano.
    before = z.copy()
    for at, half, flat in ((P.FARM, (62, 42), 26), (P.POOL, 9, 14)):
        z = R.flatten(z, R.square(at, half, 4), float(R.at(R.blur(z, 30), *at)), flat)
    farm = float(R.at(z, *P.FARM))
    print("allanado en la granja, como mucho", np.abs(z - before).max().round(1), "m")
    np.savez(R.OUT / "rio-nordico.npz", line=here, level=level)
    R.save("nordico", z, error=0.62, river=np.clip(half - away, -200, 60), flow=flow, ice=np.clip(270 - ice, -300, 300), hill=hill)
    r = np.hypot(R.E, R.Y) < P.RADIUS
    print("disco de", z[r].min().round(1), "a", z[r].max().round(1), "| granja", round(farm, 1), "| árbol", round(float(R.at(z, *P.ASH["at"])), 1), "| poza", round(float(R.at(z, *P.POOL)), 1),
          "| río de", level.min().round(1), "a", level.max().round(1), "| pozo", round(float(R.at(z, *P.WELL)), 1))


if __name__ == "__main__":
    for name in sys.argv[1:] or ("pemon",):
        {"pemon": pemon, "nordico": nordico}[name]()
