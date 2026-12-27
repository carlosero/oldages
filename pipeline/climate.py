"""Humedad aproximada del suelo, para decidir dónde pintar selva, sabana o desierto.

No es un dato medido. Es un cálculo sencillo que hace este proyecto con el relieve de
cada época: el viento lleva humedad del mar hacia la tierra, y llueve más cerca del
ecuador, en las latitudes medias y donde una montaña obliga al aire a subir.
"""

import numpy as np
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import gaussian_filter, map_coordinates

W, H = 360, 180

# Ajustados con un muestreo al azar para que el resultado de hoy se acerque a la realidad.
TUNING = {
    "floor": 0.269, "itcz": 1.676, "itcz_width": 10.26, "storms": 0.603, "storm_lat": 56.9, "storm_width": 21.3,
    "drain": 0.002, "drain_lift": 0.0131, "drain_climb": 0.347, "climb_rain": 0.62, "mix": 0.212,
    "july": 4.66, "january": 4.51, "gain": 1.476, "power": 1.0, "thirst": 0.331,
}

# Humedad de hoy en lugares conocidos: (latitud, longitud, de 0 desierto a 1 selva).
# Son estimaciones a mano, buenas para dar color y no para medir.
TODAY = [
    (71, -156, .45), (65, -150, .5), (61, -150, .7), (58, -135, .95), (62, -110, .5), (68, -100, .4), (75, -95, .2),
    (55, -100, .6), (52, -72, .7), (56, -64, .65), (50, -125, .95), (47, -122, .9), (45, -118, .3), (44, -115, .5),
    (39, -117, .1), (36, -115, .05), (37, -120, .4), (34, -118, .25), (33, -113, .03), (30, -110, .1), (27, -104, .12),
    (25, -112, .03), (35, -106, .2), (40, -106, .45), (45, -108, .28), (48, -100, .4), (40, -100, .35), (35, -101, .28),
    (31, -98, .42), (30, -92, .8), (33, -85, .75), (27, -81, .75), (38, -90, .65), (42, -85, .7), (43, -75, .78),
    (47, -68, .8), (23, -102, .2), (19.5, -99, .45), (17, -92, .85), (20, -89, .6), (13, -85, .85), (9, -80, .9),
    (22, -79, .6), (18.5, -70, .65), (9, -73, .6), (5, -77, 1), (8, -66, .52), (5, -62, .88), (-4, -62, .97),
    (-3, -70, 1), (-8, -55, .85), (0, -52, .92), (-12, -65, .72), (-15, -55, .5), (-10, -48, .5), (-9, -40, .22),
    (-16, -41, .5), (-22, -45, .75), (-27, -52, .85), (-20, -60, .35), (-27, -62, .35), (-34, -61, .55), (-33, -68, .1),
    (-39, -66, .15), (-45, -69, .12), (-50, -70, .2), (-42, -73, .97), (-49, -74, .97), (-33, -71, .3), (-23, -69, 0),
    (-14, -75, .01), (-6, -80, .08), (-16, -69, .25), (-20, -67, .08), (-2, -78, .85), (4, -74, .7),
    (64, -19, .5), (53, -8, .9), (57, -4, .9), (53, -1, .75), (47, 2, .65), (43.3, -6, .85), (39, -4, .3), (37.5, -2, .15),
    (45, 10, .6), (41, 15, .45), (47, 11, .8), (52, 13, .6), (52, 20, .6), (60, 10, .8), (65, 20, .65), (61, 27, .7),
    (43, 20, .65), (38, 22, .35), (47, 30, .4), (56, 38, .65), (60, 50, .65), (50, 45, .25), (46, 47, .1),
    (33, -6, .4), (36, 5, .5), (32, 2, .06), (23, 10, 0), (25, -5, 0), (20, 20, 0), (27, 30, 0), (20, 30, 0), (17, -10, .03),
    (14, -8, .25), (12, 0, .35), (14, 10, .2), (9, -5, .55), (6, -8, .95), (6, 2, .5), (5, 8, .97), (8, 15, .5), (3, 12, .93),
    (0, 22, .95), (-4, 17, .7), (6, 25, .6), (10, 30, .35), (9, 39, .65), (8, 46, .06), (3, 42, .1), (1, 38, .25), (0, 32, .7),
    (-4, 36, .4), (-7, 32, .5), (-10, 24, .6), (-12, 15, .5), (-14, 28, .5), (-17, 16, .25), (-23, 15, 0), (-22, 22, .18),
    (-28, 20, .06), (-29, 30, .6), (-33, 19, .35), (-32, 23, .12), (-31, 28, .5), (-15, 38, .5), (-18, 48, .9), (-22, 45, .25),
    (39, 33, .3), (41, 38, .6), (34, 40, .06), (33, 36, .3), (22, 48, 0), (15, 45, .1), (25, 55, 0), (33, 53, .06), (37, 52, .65),
    (30, 60, .02), (35, 64, .1), (47, 68, .2), (42, 60, .02), (39, 83, 0), (43, 87, .2), (43, 105, .05), (48, 105, .3),
    (37, 95, .06), (32, 88, .12), (30, 95, .6), (51, 85, .6), (27, 71, .05), (31, 75, .35), (27, 80, .45), (21, 79, .45),
    (17, 76, .25), (12, 75.5, .9), (12, 78.5, .4), (25, 91, .97), (23, 87, .6), (7, 80.7, .8), (28, 85, .75), (20, 96, .5),
    (17, 97, .9), (15, 102, .5), (12, 107, .7), (22, 105, .85), (0, 102, .97), (0, 114, 1), (-7, 110, .85), (-9, 121, .4),
    (-4, 138, .98), (-2, 121, .95), (12, 122, .85), (17, 121, .85), (25, 115, .9), (30, 103, .75), (30, 112, .75),
    (35, 110, .45), (36, 117, .5), (41, 112, .2), (45, 125, .5), (50, 125, .6), (37, 128, .75), (36, 138, .85), (43, 143, .8),
    (23.5, 121, .9), (25, 102, .65), (60, 75, .7), (55, 70, .5), (65, 100, .55), (63, 120, .5), (60, 135, .55), (68, 135, .4),
    (65, 170, .4), (55, 160, .65), (72, 100, .35), (52, 110, .5), (-13, 132, .5), (-16, 126, .35), (-25, 130, .04),
    (-23, 120, .04), (-29, 133, .02), (-31, 122, .1), (-33, 116.5, .5), (-35, 139, .35), (-37, 145, .7), (-42, 146.5, .95),
    (-34, 150, .65), (-28, 152, .65), (-17, 145.5, .85), (-20, 141, .25), (-24, 145, .2), (-32, 145, .2), (-38, 176, .85),
    (-43.5, 170.5, 1), (75, -40, .3), (-80, 0, .2), (-80, 120, .2),
]

LAT = 90 - (np.arange(H) + 0.5)
LAT_GRID = np.repeat(LAT[:, None], W, axis=1)


def shrink(field: np.ndarray, width: int, height: int) -> np.ndarray:
    """Promedia por bloques hasta width x height. El origen debe ser igual o más fino."""
    rows, cols = field.shape
    ys = np.linspace(0, rows, height + 1)
    xs = np.linspace(0, cols, width + 1)
    if rows % height == 0 and cols % width == 0:
        return field.reshape(height, rows // height, width, cols // width).mean(axis=(1, 3))

    def spread(edges: np.ndarray, size: int) -> np.ndarray:
        weights = np.zeros((len(edges) - 1, size))
        for i, (start, end) in enumerate(zip(edges[:-1], edges[1:])):
            first, last = int(np.floor(start)), min(int(np.ceil(end)), size)
            for j in range(first, last):
                weights[i, j] = min(end, j + 1) - max(start, j)
        return weights / weights.sum(axis=1, keepdims=True)

    return spread(ys, rows) @ field @ spread(xs, cols).T


def _season(height: np.ndarray, land: np.ndarray, warmth: np.ndarray, shift: np.ndarray, k: dict) -> np.ndarray:
    """Lluvia de una estación. shift es cuántos grados se corre la franja ecuatorial de lluvias."""
    lat = LAT_GRID - shift
    side = np.sign(lat)
    belt = np.clip(np.abs(lat), 0, 90)
    east = -np.cos(np.radians(3 * belt)) * np.where(belt > 60, 0.5, 1.0)
    trades = np.clip(1 - belt / 32, 0, 1)
    westerlies = np.exp(-(((belt - 46) / 14) ** 2))
    north = side * (-0.75 * trades + 0.3 * westerlies)

    stretch = 1 / np.maximum(np.cos(np.radians(LAT_GRID)), 0.25)
    step_x, step_y = east * stretch * 1.3, -north * 1.3
    rows, cols = np.mgrid[0:H, 0:W].astype(float)
    from_rows, from_cols = np.clip(rows - step_y, 0, H - 1), cols - step_x

    smooth = gaussian_filter(np.maximum(height, 0), 1.1, mode=("nearest", "wrap"))
    ahead = map_coordinates(smooth, [from_rows, from_cols], order=1, mode="grid-wrap")
    climb = np.clip((smooth - ahead) / 550, 0, 2.2)

    lifting = (
        k["floor"]
        + k["itcz"] * np.exp(-((lat / k["itcz_width"]) ** 2))
        + k["storms"] * np.exp(-(((np.abs(LAT_GRID) - k["storm_lat"]) / k["storm_width"]) ** 2))
    )
    source = np.clip(0.25 + warmth / 30, 0.12, 1.15)
    drain = np.clip(k["drain"] + k["drain_lift"] * lifting + k["drain_climb"] * climb, 0, 0.9)

    air = source * (1 - land)
    for _ in range(140):
        air = map_coordinates(air, [from_rows, from_cols], order=1, mode="grid-wrap")
        air = (1 - k["mix"]) * air + k["mix"] * gaussian_filter(air, 1.6, mode=("nearest", "wrap"))
        air = (1 - land) * (air + 0.3 * (source - air)) + land * air * (1 - drain)
    return air * (lifting + k["climb_rain"] * climb)


def moisture(
    meters: np.ndarray,
    equator: float = 27.0,
    pole: float = -24.0,
    monsoon: float = 0.0,
    tuning: dict = TUNING,
) -> np.ndarray:
    """Humedad de 0 (desierto) a 1 (selva) en una malla de 1 grado.

    equator y pole son temperaturas al nivel del mar. monsoon corre hacia el norte las
    lluvias de verano; se usa para el Sahara verde.
    """
    height = shrink(meters, W, H)
    land = gaussian_filter(shrink((meters > 0).astype(float), W, H), 0.6, mode=("nearest", "wrap"))
    curve = np.abs(np.sin(np.radians(LAT_GRID))) ** 2.9
    warmth = equator - (equator - pole) * curve  # la misma curva que usa el globo

    # En verano la tierra se calienta más que el mar y arrastra las lluvias hacia ella.
    pull = gaussian_filter(land, 9, mode=("nearest", "wrap"))
    k = tuning
    july = _season(height, land, warmth + 4, 5 + (k["july"] + monsoon) * pull, k)
    january = _season(height, land, warmth - 1, -4 - k["january"] * pull, k)
    rain = 0.5 * (july + january) + 0.22 * np.maximum(july, january)

    surface = warmth - 6.0 * np.maximum(height, 0) / 1000
    thirst = np.clip(k["thirst"] + (surface + 6) / 34, 0.16, 1.1)
    wet = 1 - np.exp(-k["gain"] * (rain / thirst) ** k["power"])

    # Sobre el mar se copia la humedad de la costa: al bajar el agua, esa tierra ya tiene color.
    weight = np.where(land > 0.5, 1.0, 0.0)
    spread = gaussian_filter(wet * weight, 3, mode=("nearest", "wrap"))
    total = gaussian_filter(weight, 3, mode=("nearest", "wrap"))
    coast = np.where(total > 1e-3, spread / np.maximum(total, 1e-3), 0.45)
    filled = np.where(weight > 0, wet, coast)
    return np.clip(gaussian_filter(filled, 0.7, mode=("nearest", "wrap")), 0, 1)


def _on_sphere(lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    lat, lon = np.radians(lat), np.radians(lon)
    return np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], axis=-1)


def correction(modelled_today: np.ndarray) -> np.ndarray:
    """Lo que hay que sumarle al modelo para que el mapa de hoy pase por los lugares de TODAY."""
    lat, lon, real = np.array(TODAY, float).T
    rows = np.clip((90 - lat).astype(int), 0, H - 1)
    cols = ((lon + 180) % 360).astype(int)
    fit = RBFInterpolator(
        _on_sphere(lat, lon), real - modelled_today[rows, cols], kernel="linear", neighbors=14, smoothing=0.002
    )
    grid_lon = np.repeat((np.arange(W) + 0.5 - 180)[None, :], H, axis=0)
    return fit(_on_sphere(LAT_GRID, grid_lon).reshape(-1, 3)).reshape(H, W)
