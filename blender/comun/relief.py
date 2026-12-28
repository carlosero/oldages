"""Relieve de cualquier lugar: baja o lee las alturas, las lleva a metros del plano y las retoca.

Corre con el Python del proyecto, no con el de Blender. Trabaja sobre una cuadrícula que cubre el disco
entero: `E` e `Y` son los metros al este y al norte de cada punto, con el norte en la primera fila. El
paso sale del plan: `STEP`, o el lado partido en 1216.

    R.use("evidencia")                  # la versión: su centro, su radio y su paso
    z = R.today()                       # Terrain Tiles alrededor de P.ORIGIN (latitud, longitud)
    z = R.today("…/gebco.nc")           # o una cuadrícula ya bajada: NetCDF, GeoTIFF o .asc
    z = R.flatten(z, R.square((0, 0), 20), 34.0, 12)
    z, shore = R.pour(z, 0.0)
    R.save("evidencia", z, shore=shore)
"""

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from math import cos, log2, pi, radians

import numpy as np
from PIL import Image, ImageDraw
from pydelatin import Delatin
from scipy import ndimage as ndi

import plan as P
from comun import fields, place
from comun.fields import smoothstep

OUT = place.DATA
OUT.mkdir(parents=True, exist_ok=True)  # no viaja en Git


def use(version):
    """Prepara la cuadrícula de una versión. Hace falta llamarla antes que nada."""
    global STEP, N, E, Y, east, north
    place.choose(version)
    STEP = getattr(P, "STEP", None) or 2 * P.HALF / 1216
    N = int(round(2 * P.HALF / STEP)) + 1
    east = P.CENTER[0] - P.HALF + STEP * np.arange(N)
    north = P.CENTER[1] + P.HALF - STEP * np.arange(N)
    E, Y = np.meshgrid(east, north)


use(next(iter(P.VERSIONS)))

# --- Grados y metros ------------------------------------------------------------------------------
EARTH = 6378137.0


def to_local(lat, lon, origin=None):
    """De grados a metros del plano (este, norte), medidos desde `P.ORIGIN`.

    Es la escala de los mapas web en ese punto: se aparta de la real menos de medio punto por ciento.
    Todo lo que se coloque con esta función cae en su sitio sobre el relieve.
    """
    lat0, lon0 = origin or P.ORIGIN
    k = EARTH * cos(radians(lat0))
    rise = lambda a: np.arcsinh(np.tan(np.radians(a)))  # noqa: E731
    return k * np.radians(np.asarray(lon, float) - lon0), k * (rise(np.asarray(lat, float)) - rise(lat0))


def to_degrees(e, n, origin=None):
    """De metros del plano a grados: latitud y longitud."""
    lat0, lon0 = origin or P.ORIGIN
    k = EARTH * cos(radians(lat0))
    return np.degrees(np.arctan(np.sinh(np.arcsinh(np.tan(radians(lat0))) + np.asarray(n, float) / k))), lon0 + np.degrees(np.asarray(e, float) / k)


# --- De dónde salen las alturas -------------------------------------------------------------------
def heights(lat, lon, e, n, source=None, zoom=None):
    """Alturas en esos metros al este y al norte de un lugar. `source` es un archivo o varios; sin él, Terrain Tiles."""
    if source is None:
        return tiles(lat, lon, e, n, zoom)
    out = np.full(np.shape(e), np.nan)
    for path in [source] if isinstance(source, str) or hasattr(source, "open") else source:
        gap = np.isnan(out)
        if gap.any():
            out[gap] = grid(path, lat, lon, np.asarray(e)[gap], np.asarray(n)[gap])
    if np.isnan(out).all():
        raise SystemExit(f"Ninguno de esos archivos cubre el lugar: {lat}, {lon}")
    if np.isnan(out).any():
        print(f"OJO: {np.isnan(out).mean():.1%} del cuadrado queda fuera de los datos; toma la altura de al lado")
        out = out[tuple(ndi.distance_transform_edt(np.isnan(out), return_distances=False, return_indices=True))]
    return out


def area(lat, lon, half, step, source=None, zoom=None):
    """Cuadrado de `half` metros a cada lado de un lugar. Devuelve alturas y los metros al este y al norte de cada punto."""
    a = step * np.arange(int(round(2 * half / step)) + 1) - half
    e, n = np.meshgrid(a, -a)
    return heights(lat, lon, e, n, source, zoom), e, n


def today(source=None, zoom=None):
    """Alturas de hoy en toda la cuadrícula de la maqueta, alrededor de `P.ORIGIN`."""
    return heights(*P.ORIGIN, E, Y, source, zoom)


def tiles(lat, lon, e, n, zoom=None):
    """Alturas de Terrain Tiles. Baja las baldosas que falten y las apunta en el `fuentes.json` de la maqueta.

    Los datos de verdad tienen un punto cada 30 metros en casi todo el mundo: un nivel mayor de 14 no añade
    detalle. El fondo del mar solo viene hasta el nivel 10, y es basto; de ahí en adelante el mar es un 0.
    """
    whole = 2 * pi * EARTH * cos(radians(lat)) / 256  # metros por píxel si el mundo cupiera en una baldosa
    e, n = np.asarray(e, float), np.asarray(n, float)
    if zoom is None:
        step = max(np.ptp(e) / max(e.shape[-1] - 1, 1), 8.0)
        zoom = min(14, max(0, round(log2(whole / step))))
    size, res = 2**zoom * 256, whole / 2**zoom
    px = (lon + 180) / 360 * size
    py = (1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2 * size
    pad = 64  # algo de sobra, para que el borde del cuadrado también salga curvo
    x0, x1 = (int((px + v / res + d) // 256) for v, d in ((e.min(), -pad), (e.max(), pad)))
    y0, y1 = (int((py - v / res + d) // 256) for v, d in ((n.max(), -pad), (n.min(), pad)))
    folder = place.RAW / "relieve"
    need = [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]
    lack = [(x, y) for x, y in need if not (folder / f"{zoom}_{x}_{y}.png").exists()]
    if lack:
        print(f"Bajando {len(lack)} baldosas de nivel {zoom}")
    fetch("relieve", [{"to": f"{P.PLACE}/relieve/{zoom}_{x}_{y}.png", "url": f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{zoom}/{x}/{y}.png"} for x, y in need], {
        "title": "Terrain Tiles: relieve del lugar",
        "authors": "Mapzen, con datos de USGS (SRTM y GMTED), NOAA (ETOPO1) y agencias de cada país",
        "covers": f"Relieve de hoy alrededor de {lat:.3f}, {lon:.3f}",
        "license": "Uso libre con atribución: https://github.com/tilezen/joerd/blob/master/docs/attribution.md",
        "page": "https://registry.opendata.aws/terrain-tiles/"})
    c = np.vstack([np.hstack([np.asarray(Image.open(folder / f"{zoom}_{x}_{y}.png").convert("RGB"), float) for x in range(x0, x1 + 1)]) for y in range(y0, y1 + 1)])
    h = c[..., 0] * 256 + c[..., 1] + c[..., 2] / 256 - 32768
    if zoom <= 10:  # en estos niveles hay puntos sueltos con cientos de metros de más o de menos
        middle = ndi.median_filter(h, 5)
        off = np.abs(h - middle)
        h = np.where(off > 6 * ndi.median_filter(off, 9) + 40, middle, h)
    elif (h == 0).mean() > 0.02:
        print(f"OJO: a nivel {zoom}, Terrain Tiles no trae el fondo del mar: lo pone a 0. Para eso está `seabed`")
    return ndi.map_coordinates(h, [py - y0 * 256 - n / res, px - x0 * 256 + e / res], order=3, mode="nearest")


def grid(path, lat, lon, e, n):
    """Alturas de una cuadrícula en grados ya bajada. Fuera de ella, o donde no tiene dato, devuelve NaN."""
    la, lo = to_degrees(e, n, (lat, lon))
    z, lats, lons = read_grid(path, (la.min(), la.max(), lo.min(), lo.max()))
    if z.size == 0:
        return np.full(np.shape(e), np.nan)
    i, j = np.interp(-la, -lats, np.arange(len(lats))), np.interp(lo, lons, np.arange(len(lons)))
    bad = np.isnan(z)
    if bad.all():
        return np.full(np.shape(e), np.nan)
    if bad.any():
        z = z[tuple(ndi.distance_transform_edt(bad, return_distances=False, return_indices=True))]
    out = ndi.map_coordinates(z, [i, j], order=3, mode="nearest")
    half = abs(lats[1] - lats[0]) * 0.51, abs(lons[1] - lons[0]) * 0.51
    out[(la > lats[0] + half[0]) | (la < lats[-1] - half[0]) | (lo < lons[0] - half[1]) | (lo > lons[-1] + half[1])] = np.nan
    if bad.any():
        out[ndi.map_coordinates(bad.astype(float), [i, j], order=1, mode="nearest") > 0.5] = np.nan
    return out


def read_grid(path, box=None):
    """Lee NetCDF (GEBCO, EMODnet, ETOPO), GeoTIFF en grados (Copernicus, EMODnet) o texto .asc.

    Devuelve las alturas con el norte arriba, sus latitudes y sus longitudes. `box` (sur, norte, oeste,
    este) lee solo ese trozo: un mapa del mundo entero no cabe en la memoria.
    """
    path = str(path)
    if path.endswith((".nc", ".nc4", ".grd")):
        return read_netcdf(path, box)
    return trim(*(read_ascii(path) if path.endswith((".asc", ".txt")) else read_tiff(path)), box)


def trim(z, lats, lons, box):
    """Recorta al trozo pedido, con unos puntos de sobra."""
    if box is None:
        return z, lats, lons
    more = 6 * abs(lats[1] - lats[0]), 6 * abs(lons[1] - lons[0])
    i = np.nonzero((lats > box[0] - more[0]) & (lats < box[1] + more[0]))[0]
    j = np.nonzero((lons > box[2] - more[1]) & (lons < box[3] + more[1]))[0]
    if not len(i) or not len(j):
        return np.zeros((0, 0)), lats[:0], lons[:0]
    return z[i[0]:i[-1] + 1, j[0]:j[-1] + 1], lats[i[0]:i[-1] + 1], lons[j[0]:j[-1] + 1]


def read_netcdf(path, box):
    from netCDF4 import Dataset

    with Dataset(path) as d:
        find = lambda names: next(d.variables[k] for k in d.variables if k.lower() in names)  # noqa: E731
        lats, lons = (np.asarray(find(names)[:], float) for names in (("lat", "latitude", "y"), ("lon", "longitude", "x")))
        flat = [v for v in d.variables.values() if v.ndim == 2 and v.shape == (len(lats), len(lons))]
        z = next((v for v in flat if v.name.lower() in ("elevation", "z", "altitude", "band1", "topo")), flat[0])
        i, j = np.arange(len(lats)), np.arange(len(lons))
        if box is not None:
            more = 6 * abs(lats[1] - lats[0]), 6 * abs(lons[1] - lons[0])
            i, j = np.nonzero((lats > box[0] - more[0]) & (lats < box[1] + more[0]))[0], np.nonzero((lons > box[2] - more[1]) & (lons < box[3] + more[1]))[0]
        if not len(i) or not len(j):
            return np.zeros((0, 0)), lats[:0], lons[:0]
        a = np.ma.filled(np.ma.asarray(z[i[0]:i[-1] + 1, j[0]:j[-1] + 1], float), np.nan)
        lats, lons = lats[i], lons[j]
    return (a[::-1], lats[::-1], lons) if lats[0] < lats[-1] else (a, lats, lons)


def read_ascii(path):
    head = {}
    with open(path, encoding="ascii") as f:
        for line in f:
            key, *rest = line.split()
            if not key[0].isalpha():
                break
            head[key.lower()] = float(rest[0])
    z = np.loadtxt(path, skiprows=len(head))
    z[z == head.get("nodata_value", -9999)] = np.nan
    step, middle = head["cellsize"], "xllcenter" in head
    x0, y0 = (head["xllcenter"], head["yllcenter"]) if middle else (head["xllcorner"] + step / 2, head["yllcorner"] + step / 2)
    return z, y0 + step * np.arange(z.shape[0])[::-1], x0 + step * np.arange(z.shape[1])


def read_tiff(path):
    Image.MAX_IMAGE_PIXELS = None
    im = Image.open(path)
    tag = im.tag_v2
    if 34264 in tag:  # el tamaño del punto y la esquina, juntos en una matriz: así vienen los de EMODnet
        (sx, _, _, x, _, sy, _, y), i, j = tag[34264][:8], 0, 0
        sy = -sy
    elif 33550 in tag and 33922 in tag:
        (sx, sy, *_), (i, j, _, x, y, _) = tag[33550], tag[33922][:6]
    else:
        raise SystemExit(f"{path} no dice dónde está: hace falta un GeoTIFF")
    keys = tag.get(34735, ())
    keys = {keys[k]: keys[k + 3] for k in range(4, len(keys), 4)}
    if keys.get(1024) == 1:
        raise SystemExit(f"{path} está en metros de otra proyección (EPSG {keys.get(3072)}); hace falta en grados")
    z = np.asarray(im, float)
    none = tag.get(42113)
    if none is not None:
        z = np.where(z == float(str(none).strip("\0 ")), np.nan, z)
    half = 0.0 if keys.get(1025) == 2 else 0.5  # si el valor es del centro del cuadro o de su esquina
    return z, y - sy * (np.arange(z.shape[0]) + half - j), x + sx * (np.arange(z.shape[1]) + half - i)


def around(half=None):
    """Sur, norte, oeste y este del cuadrado de la maqueta, en grados y con algo de sobra."""
    half = (half or max(np.abs([P.CENTER[0], P.CENTER[1]])) + P.HALF) * 1.02 + 200
    (south, north_), (west, east_) = to_degrees([-half, half], [-half, half])
    return float(south), float(north_), float(west), float(east_)


def seabed(half=None):
    """Baja de EMODnet el fondo de los mares de Europa alrededor de `P.ORIGIN`: un punto cada 100 metros, y la tierra también.

    Devuelve el archivo, para pasárselo a `today` o a `heights`. Más basto y del mundo entero es GEBCO, que hay que bajar aparte.
    """
    south, north_, west, east_ = around(half)
    to = f"{P.PLACE}/emodnet/fondo_{south:.3f}_{north_:.3f}_{west:.3f}_{east_:.3f}.tif"
    url = ("https://ows.emodnet-bathymetry.eu/wcs?service=WCS&version=2.0.1&request=GetCoverage&CoverageId=emodnet__mean"
           f"&subset=Lat({south:.3f},{north_:.3f})&subset=Long({west:.3f},{east_:.3f})&format=image/tiff")
    fetch("emodnet", [{"to": to, "url": url}], {
        "title": "EMODnet Digital Bathymetry (DTM)",
        "authors": "EMODnet Bathymetry Consortium",
        "covers": f"Fondo del mar alrededor de {P.ORIGIN[0]:.3f}, {P.ORIGIN[1]:.3f}",
        "license": "CC BY 4.0",
        "page": "https://emodnet.ec.europa.eu/en/bathymetry"})
    return place.ROOT / "data/raw" / to


def copernicus(half=None):
    """Baja de Copernicus la tierra alrededor de `P.ORIGIN`: un punto cada 30 metros, más limpio que Terrain Tiles.

    Devuelve los archivos, para `today` o `heights`. En el mar da 0, y donde solo hay mar no hay archivo.
    """
    south, north_, west, east_ = around(half)
    folder, files = place.RAW / "copernicus", []
    for la in range(int(np.floor(south)), int(np.floor(north_)) + 1):
        for lo in range(int(np.floor(west)), int(np.floor(east_)) + 1):
            name = f"Copernicus_DSM_COG_10_{'NS'[la < 0]}{abs(la):02d}_00_{'EW'[lo < 0]}{abs(lo):03d}_00_DEM"
            url = f"https://copernicus-dem-30m.s3.amazonaws.com/{name}/{name}.tif"
            if (folder / f"{name}.tif").exists() or subprocess.run(["curl", "-fsI", "--max-time", "30", "-o", "/dev/null", url]).returncode == 0:
                files.append({"to": f"{P.PLACE}/copernicus/{name}.tif", "url": url})
    fetch("copernicus", files, {
        "title": "Copernicus DEM GLO-30",
        "authors": "ESA; producido con datos WorldDEM-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018, cedidos a Copernicus por la Unión Europea y la ESA",
        "covers": f"Relieve de hoy alrededor de {P.ORIGIN[0]:.3f}, {P.ORIGIN[1]:.3f}",
        "license": "Uso libre con atribución (licencia de Copernicus DEM GLO-30)",
        "page": "https://registry.opendata.aws/copernicus-dem/"})
    return [place.ROOT / "data/raw" / f["to"] for f in files]


def fetch(what, files, about):
    """Baja a `data/raw/` lo que falte y apunta en el `fuentes.json` de la maqueta lo que aún no esté, con su tamaño y su md5.

    `files` son `{"to": "<lugar>/<carpeta>/<archivo>", "url": …}`, y `about`, su título, autores, licencia y página.
    """
    if str(place.ROOT / "pipeline") not in sys.path:
        sys.path.append(str(place.ROOT / "pipeline"))
    import download

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda item: download.fetch(item, quiet=True), files))
    path = place.HOME / "fuentes.json"
    book, general = (json.loads(q.read_text(encoding="utf-8")) if q.exists() else {} for q in (path, place.ROOT / "pipeline/sources.json"))
    known = {f["to"] for source in [*book.values(), *general.values()] for f in source["files"]}
    if new := [item for item in files if item["to"] not in known]:
        book.setdefault(f"{P.PLACE}-{what}", {**about, "files": []})["files"] += new
        path.write_text(json.dumps(book, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        download.sign(path)
        print(f"Apuntado en {path.name}: {P.PLACE}-{what}, {len(new)} archivos más")


# --- Retoques -------------------------------------------------------------------------------------
def blur(a, metres):
    """Alisa todo lo que mida menos de esos metros."""
    return ndi.gaussian_filter(a, metres / STEP, mode="nearest")


def fill(points):
    """Máscara de un polígono, en metros. Si ya es una máscara, la deja igual: `refill`, `flatten` y `dig` valen con las dos cosas."""
    if np.shape(points) == (N, N):
        return np.asarray(points, bool)
    k = 3
    im = Image.new("L", (N * k, N * k))
    q = [((e - east[0]) / STEP * k + k / 2, (north[0] - y) / STEP * k + k / 2) for e, y in points]
    ImageDraw.Draw(im).polygon(q, fill=1)
    return np.asarray(im.resize((N, N), Image.BOX), np.float32) > 0.5


def disc(at, r):
    """Máscara de un círculo."""
    return np.hypot(E - at[0], Y - at[1]) < r


def signed(mask):
    """Distancia al borde en metros, positiva hacia dentro."""
    return (ndi.distance_transform_edt(mask) - ndi.distance_transform_edt(~mask)) * STEP


def near_line(points, closed=False):
    """Distancia a una línea quebrada y avance (0 a 1) del punto más cercano."""
    return fields.polyline(E, Y, points, closed)


def at(grid, e, n):
    """Lo que vale una cuadrícula en un sitio del plano, o en varios."""
    where = [np.atleast_1d((north[0] - np.asarray(n, float)) / STEP), np.atleast_1d((np.asarray(e, float) - east[0]) / STEP)]
    out = ndi.map_coordinates(grid, where, order=1)
    return out if np.ndim(e) else float(out[0])


def noise(seed, metres, slope=2.0):
    """Ruido suave con manchas de hasta `metres` de ancho, entre -1 y 1 aproximadamente."""
    rng = np.random.default_rng(seed)
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(N, STEP), np.fft.fftfreq(N, STEP)))
    power = 1 / np.maximum(f, 1 / metres) ** slope
    power[0, 0] = 0
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * power).real
    return a / a.std() / 2


def refill(h, hole, soft=12.0):
    """Quita lo que haya en `hole` y rellena con la forma de alrededor. `soft` son los metros de transición."""
    hole = fill(hole)
    wide = 2 * ndi.distance_transform_edt(hole).max()
    k = max(4, int(wide // 48))
    small, gap = h[::k, ::k].copy(), hole[::k, ::k]
    small[gap] = np.nan
    idx = ndi.distance_transform_edt(np.isnan(small), return_distances=False, return_indices=True)
    small = small[tuple(idx)]
    for _ in range(4000):
        m = (np.roll(small, 1, 0) + np.roll(small, -1, 0) + np.roll(small, 1, 1) + np.roll(small, -1, 1)) / 4
        small[gap] = m[gap]
    full = ndi.map_coordinates(small, np.mgrid[0:N, 0:N] / k, order=1, mode="nearest")
    w = blur(hole.astype(float), soft)
    w = np.maximum(w, hole)
    return h * (1 - w) + full * w


def square(at, half, angle=0.0):
    """Esquinas de un rectángulo girado, para `flatten` y `dig`."""
    c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
    hx, hy = (half, half) if np.isscalar(half) else half
    return [(at[0] + x * c - y * s, at[1] + x * s + y * c) for x, y in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))]


def flatten(z, points, level, margin, inner=0.0):
    """Explanada dentro de una zona, que se une al terreno en `margin` metros."""
    d = signed(fill(points)) - inner
    t = smoothstep(-margin, 0, d)
    return z * (1 - t) + level * t


def dig(z, points, bed, bank=0.5):
    """Excava una zona hasta la altura `bed`. `bank` es lo que baja la orilla por metro: 0,5 es suave y 5, casi un muro."""
    d = signed(fill(points))
    return np.where(d > 0, np.minimum(z, np.maximum(bed, z - d * bank)), z)


def road(z, line, flat, end):
    """Camino que sigue una línea de (este, norte, alto): llano hasta `flat` metros a cada lado y unido al terreno en `end`.

    Devuelve las alturas y la distancia de cada punto al camino, que sirve para pintarlo.
    """
    dist, t = near_line(line)
    pts = np.array(line)
    run = np.r_[0, np.cumsum(np.hypot(*np.diff(pts[:, :2], axis=0).T))]
    level = np.interp(t, run / run[-1], pts[:, 2])
    k = smoothstep(end, flat, dist)
    return z * (1 - k) + level * k, dist


def pour(z, level):
    """Pone agua a una altura. Separa lo seco de lo mojado, para que la orilla no parpadee, y mide lo que falta para llegar a ella.

    Devuelve las alturas y la distancia a la orilla en metros, positiva en tierra y negativa en el agua.
    """
    dry = z > level
    return np.where(dry, np.maximum(z, level + 0.02), np.minimum(z, level - 0.02)), signed(dry) if dry.any() and not dry.all() else np.where(dry, 1e3, -1e3)


# --- Lo que se guarda -----------------------------------------------------------------------------
def save(name, z, error=None, **grids):
    """Guarda las alturas y las cuadrículas que se quieran (`shore`, `rock`…), una vista previa y la malla para Blender.

    `error` son los metros que puede apartarse la malla: menos es más fino y más pesado. Sin él sale del
    tamaño del disco, y sube lo que haga falta para no pasar de 150.000 triángulos.
    """
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT / f"relief-{name}.npz", z=z.astype(np.float32), **{k: a.astype(np.float32) for k, a in grids.items()})
    shade(z, OUT / f"relief-{name}.png", getattr(P, "WATER", None), P.LIGHT)
    mesh(z, error, name)


def mesh(z, error, name):
    """Triangula las alturas: pocos triángulos en lo llano y muchos en las laderas."""
    far = np.hypot(E - P.CENTER[0], Y - P.CENTER[1]) > P.RADIUS + 7 * STEP
    z = np.where(far, 0.0, z)
    loose = error or 0.33 * P.HALF / 1216
    tin = Delatin(z.astype(np.float32), max_error=loose)
    while not error and len(tin.triangles) > 150_000:
        loose *= 1.4
        tin = Delatin(z.astype(np.float32), max_error=loose)
    v, f = tin.vertices, tin.triangles
    # Delatin cuenta las filas desde abajo o desde arriba según la versión: se comprueba.
    i, j = v[:, 0].astype(int), v[:, 1].astype(int)
    flip = np.abs(z[N - 1 - j, i] - v[:, 2]).mean() < np.abs(z[j, i] - v[:, 2]).mean()
    row = N - 1 - j if flip else j
    xyz = np.c_[east[i], north[row], z[row, i]]
    a, b, c = (xyz[f[:, k]] for k in range(3))
    up = np.cross(b - a, c - a)[:, 2] < 0
    f = f.copy()
    f[up] = f[up][:, ::-1]
    keep = np.min([np.hypot(p[:, 0] - P.CENTER[0], p[:, 1] - P.CENTER[1]) for p in (a, b, c)], axis=0) < P.RADIUS + 2 * STEP
    f = f[keep]
    used, f = np.unique(f, return_inverse=True)
    f = f.reshape(-1, 3)
    np.savez_compressed(OUT / f"ground-{name}.npz", v=xyz[used].astype(np.float32), f=f.astype(np.int32))
    print(name, "vértices", len(used), "triángulos", len(f), "error", round(loose, 3), "alturas de", round(float(z[~far].min()), 1), "a", round(float(z[~far].max()), 1))


def shade(z, path, level=None, sun=None):
    """Vista previa del relieve, alumbrado como la maqueta."""
    gy, gx = np.gradient(z, STEP)
    n = np.dstack([-gx, gy, np.ones_like(z)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    a, e = np.radians(sun["azimuth"]), np.radians(sun["height"])
    s = np.clip(n @ np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)]), 0, 1)
    c = np.dstack([s * 235 + 15, s * 215 + 15, s * 175 + 18])
    if level is not None:
        wet = z < level
        deep = np.clip((level - z) / 9, 0, 1)
        c[wet] = np.c_[90 - 60 * deep[wet], 140 - 70 * deep[wet], 150 - 50 * deep[wet]]
    Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).save(path)
