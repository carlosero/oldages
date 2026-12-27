#!/usr/bin/env python3
"""Convierte los datos crudos de data/raw/ en los mapas ligeros de public/maps/.

    python -I pipeline/build_maps.py            # todo
    python -I pipeline/build_maps.py deep       # solo los continentes antiguos
    python -I pipeline/build_maps.py now ice    # relieve actual y últimos 80.000 años
"""

import hashlib
import json
import re
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))

import netCDF4  # noqa: E402
import numpy as np  # noqa: E402
from scipy.ndimage import gaussian_filter, label  # noqa: E402

import climate  # noqa: E402
import pack  # noqa: E402

RAW = ROOT / "data" / "raw"
OUT = ROOT / "public" / "maps"
CACHE = ROOT / "data" / "cache"

# Edad en millones de años, temperatura en el ecuador y en los polos, y cuánta de la
# tierra húmeda ya tiene plantas. Aproximaciones de este proyecto: solo deciden colores.
AGES = [
    (540, 28, 2, 0.0), (500, 30, 6, 0.0), (470, 28, 2, 0.0), (450, 25, -15, 0.04), (445, 24, -26, 0.05),
    (430, 27, -8, 0.10), (420, 28, 0, 0.16), (405, 29, 4, 0.26), (393, 29, 4, 0.40), (383, 30, 4, 0.62),
    (360, 27, -8, 0.92), (340, 26, -14, 1.0), (320, 24, -28, 1.0), (290, 24, -28, 1.0), (270, 26, -18, 1.0),
    (255, 29, -2, 1.0), (250, 33, 10, 0.8), (230, 31, 6, 1.0), (200, 30, 4, 1.0), (150, 28, -2, 1.0),
    (120, 28, -2, 1.0), (90, 31, 10, 1.0), (70, 29, 2, 1.0), (55, 31, 10, 1.0), (50, 30, 9, 1.0), (40, 29, 2, 1.0),
    (34, 28, -10, 1.0), (20, 28, -14, 1.0), (15, 28, -8, 1.0), (5, 28, -18, 1.0), (0, 27, -24, 1.0),
]


def at_age(age: float) -> tuple[float, float, float]:
    table = np.array(sorted(AGES))
    return tuple(float(np.interp(age, table[:, 0], table[:, i])) for i in (1, 2, 3))


def paleodem(age: int) -> np.ndarray:
    archive = zipfile.ZipFile(RAW / "paleodem" / "PaleoDEMS_6min_nc.zip")
    name = next(n for n in archive.namelist() if re.search(rf"_{age}Ma\.nc$", n) and "__MACOSX" not in n)
    grid = np.array(netCDF4.Dataset("memory", memory=archive.read(name)).variables["z"][:], float)
    grid[0] = grid[1] = grid[2]  # las filas del polo norte traen valores dañados
    grid[-1] = grid[-2] = grid[-3]
    return (grid[:-1, :-1] + grid[1:, :-1] + grid[:-1, 1:] + grid[1:, 1:]) / 4


def etopo() -> np.ndarray:
    parts = [
        np.array(netCDF4.Dataset(str(RAW / "etopo" / f"etopo_3min_{i}.nc")).variables["z"][:], np.float32)
        for i in range(4)
    ]
    grid = np.concatenate(parts)[::-1]  # viene de sur a norte
    grid = np.roll(grid, grid.shape[1] // 2, axis=1).astype(float)  # y de 0 a 360
    return dry_basins(grid)


def dry_basins(grid: np.ndarray) -> np.ndarray:
    """Sube a tierra firme lo que está bajo el nivel del mar sin ser mar.

    El Mar Muerto, Qattara o el Valle de la Muerte están por debajo de cero y saldrían como
    agua. Se conservan los mares casi cerrados, como el Negro, el Báltico y el Caspio.
    """
    rows, cols = grid.shape
    names, count = label(grid < 0, structure=np.ones((3, 3)))
    sizes = np.bincount(names.ravel(), minlength=count + 1)
    sizes[0] = 0
    deepest = np.zeros(count + 1)
    np.minimum.at(deepest, names.ravel(), grid.ravel())
    cell = 111.2 * 180 / rows  # km por celda en el ecuador
    lat = 90 - (np.arange(rows) + 0.5) * 180 / rows
    area = np.bincount(names.ravel(), np.repeat(np.cos(np.radians(lat)), cols) * cell**2, count + 1)
    sea = (deepest < -150) & (area > 8000)
    sea[sizes.argmax()] = True
    dry = (names > 0) & ~sea[names]

    # El Caspio es un lago a 28 m bajo el mar: su orilla norte también queda por debajo de cero.
    caspian = names[int((90 - 42) * rows / 180), int((51 + 180) * cols / 360)]
    dry |= (names == caspian) & (caspian != sizes.argmax()) & (grid > -27)
    return np.where(dry, 2.0, grid)


def today() -> dict[str, np.ndarray]:
    """Humedad de hoy, modelada y corregida. Se guarda porque la usan todos los pasos."""
    saved = CACHE / "today.npz"
    if not saved.exists():
        height = climate.shrink(etopo(), climate.W, climate.H)
        model = climate.moisture(height)
        fixed = np.clip(model + climate.correction(model), 0, 1)
        saved.parent.mkdir(parents=True, exist_ok=True)
        np.savez(saved, height=height, model=model, fixed=fixed)
    return dict(np.load(saved))


def build_deep(age: int) -> tuple[int, int]:
    grid = paleodem(age)
    equator, pole, _ = at_age(age)
    now = today()

    # El modelo solo da contrastes flojos: se le da la misma mezcla de seco y húmedo que hay hoy.
    land = (now["height"] > 0) & (np.abs(climate.LAT_GRID) < 60)
    raw, real = np.sort(now["model"][land]), np.sort(now["fixed"][land])
    model = climate.moisture(grid, equator, pole)
    wet = np.interp(model, raw, real)
    # Hace 5 a 30 millones de años los continentes casi están en su sitio: pesa el mapa de hoy.
    near = np.clip(1 - age / 30, 0, 1) ** 1.3
    wet = wet * (1 - near) + np.clip(model + now["fixed"] - now["model"], 0, 1) * near

    size = pack.write(
        OUT / "deep" / f"{age}.bin",
        [
            pack.relief_plane(climate.shrink(grid, 1024, 512), scale=5),
            pack.linear_plane(climate.shrink(wet, 180, 90), "moisture", 100),
        ],
    )
    return age, size


def build_now() -> dict[str, int]:
    grid = etopo()
    fixed = today()["fixed"]
    return {
        "now/2k.bin": pack.write(
            OUT / "now" / "2k.bin",
            [pack.relief_plane(climate.shrink(grid, 2048, 1024)), pack.linear_plane(fixed, "moisture", 100)],
        ),
        "now/4k.bin": pack.write(OUT / "now" / "4k.bin", [pack.relief_plane(climate.shrink(grid, 4096, 2048))]),
    }


def green_sahara(years: float) -> float:
    """De 0 a 1: el Sahara con lagos y pastos, hace 11.000 a 5.000 años (ficha E09)."""
    return float(np.interp(years, [4000, 5000, 6500, 10500, 12500], [0, 0.25, 1, 1, 0]))


def corners_to_cells(field: np.ndarray) -> np.ndarray:
    return (field[:-1, :-1] + field[1:, :-1] + field[:-1, 1:] + field[1:, 1:]) / 4


def build_ice(step: int) -> dict:
    coarse = netCDF4.Dataset(str(RAW / "paleomist" / "reconstruction_1_degree.nc"))
    years = int(round(-float(coarse.variables["time"][step])))

    def read(data: netCDF4.Dataset, name: str) -> np.ndarray:
        return corners_to_cells(np.array(data.variables[name][step][::-1], float))

    sea = read(coarse, "sea_level")
    base = read(coarse, "base_topography")
    ice = np.maximum(read(coarse, "ice_thickness"), 0)

    fine_path = RAW / "paleomist" / "reconstruction_0.25_degree.nc"
    if fine_path.exists():
        fine = np.maximum(read(netCDF4.Dataset(str(fine_path)), "ice_thickness"), 0)
        thickness = climate.shrink(fine, 720, 360)
    else:
        thickness = climate.shrink(np.kron(ice, np.ones((2, 2))), 720, 360)

    # Altura de la superficie del hielo, extendida hacia afuera para que el borde no se rompa.
    covered = (ice > 30).astype(float)
    top = base + ice
    spread = gaussian_filter(top * covered, 2, mode=("nearest", "wrap"))
    weight = gaussian_filter(covered, 2, mode=("nearest", "wrap"))
    surface = np.where(covered > 0, top, np.where(weight > 1e-3, spread / np.maximum(weight, 1e-3), 0))

    rows = np.abs(climate.LAT_GRID) < 40
    ocean = (base < -2500) & rows
    area = np.cos(np.radians(climate.LAT_GRID))
    level = float((sea * area)[ocean].sum() / area[ocean].sum())

    # Clima: el mapa de hoy más la diferencia que el modelo ve entre esa época y hoy.
    now = today()
    cold = float(np.clip(-level / 124, 0, 1.1))
    rain = green_sahara(years)
    equator, pole = 27 - 3 * cold, -24 - 10 * cold
    then = climate.moisture(now["height"] - sea + ice, equator, pole, monsoon=4 * rain - 3 * cold)
    wet = now["fixed"] + 1.4 * (then - now["model"]) - 0.06 * cold
    lat, lon = climate.LAT_GRID, np.repeat((np.arange(climate.W) + 0.5 - 180)[None, :], climate.H, axis=0)
    desert = ((lat > 13) & (lat < 31) & (lon > -18) & (lon < 53)).astype(float)
    desert = gaussian_filter(desert, 2.2)
    grass = np.interp(lat, [12, 18, 24, 31], [0.66, 0.56, 0.42, 0.30])
    wet = wet + rain * desert * np.maximum(grass - wet, 0)

    name = f"ice/{years}.bin"
    size = pack.write(
        OUT / name,
        [
            pack.linear_plane(sea, "sea", 2),
            pack.linear_plane(surface, "surface", 0.2),
            pack.linear_plane(thickness, "ice", 0.1),
            pack.linear_plane(np.clip(wet, 0, 1), "moisture", 100),
        ],
    )
    return {"years": years, "sea": round(level, 1), "equator": round(equator, 1), "pole": round(pole, 1), "bytes": size}


def main() -> None:
    wanted = set(sys.argv[1:]) or {"deep", "now", "ice"}
    today()
    manifest_path = OUT / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}

    with ProcessPoolExecutor(8) as pool:
        if "now" in wanted:
            for name, size in build_now().items():
                print(f"{name}: {size / 1e6:.2f} MB", flush=True)
        if "deep" in wanted:
            ages = list(range(5, 545, 5))
            sizes = dict(pool.map(build_deep, ages, chunksize=2))
            print(f"deep: {len(sizes)} épocas, {sum(sizes.values()) / 1e6:.1f} MB", flush=True)
            manifest["deep"] = [
                dict(zip(("age", "equator", "pole", "plants"), (age, *(round(v, 2) for v in at_age(age)))))
                for age in ages
            ]
        if "ice" in wanted:
            steps = sorted(pool.map(build_ice, range(33)), key=lambda s: s["years"])
            print(f"ice: {len(steps)} pasos, {sum(s.pop('bytes') for s in steps) / 1e6:.2f} MB", flush=True)
            manifest["ice"] = steps

    # Cambia cuando cambian los mapas, para que el navegador no use copias viejas.
    digest = hashlib.sha256()
    for path in sorted(OUT.rglob("*.bin")):
        digest.update(path.relative_to(OUT).as_posix().encode() + path.read_bytes())
    manifest = {"version": digest.hexdigest()[:10], **{k: v for k, v in manifest.items() if k != "version"}}
    manifest_path.write_text(json.dumps(manifest, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
