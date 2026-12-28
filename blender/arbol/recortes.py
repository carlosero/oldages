"""Lee de internet solo el trozo que hace falta de los mapas enormes: GeoTIFF en la nube, por baldosas.

    .venv/bin/python -I blender/arbol/recortes.py

Baja unos 80 MB en vez de 2 GB y los deja en `data/raw/arbol/recortes/`. Lo que ya esté no lo vuelve a pedir.
"""

import struct
import urllib.request
import zlib
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "data/raw/arbol/recortes"
COPERNICUS = "https://copernicus-dem-30m.s3.amazonaws.com/{0}/{0}.tif"
WORLDCOVER = "https://esa-worldcover-s2.s3.eu-central-1.amazonaws.com/rgbnir"
RORAIMA, PHOTO = (-60.95, 4.95, -60.58, 5.34), (-60.86, 5.1, -60.65, 5.3)  # oeste, sur, este, norte
WANTED = {
    "roraima": (COPERNICUS.format("Copernicus_DSM_COG_10_N05_00_W061_00_DEM"), RORAIMA),
    "reykholt": (COPERNICUS.format("Copernicus_DSM_COG_10_N64_00_W022_00_DEM"), (-21.42, 64.61, -21.16, 64.72)),
    "s2_2020": (f"{WORLDCOVER}/2020/N05/ESA_WorldCover_10m_2020_v100_N05W061_S2RGBNIR.tif", PHOTO),
    "s2_2021": (f"{WORLDCOVER}/2021/N05/ESA_WorldCover_10m_2021_v200_N05W061_S2RGBNIR.tif", PHOTO),
    "wc_2021": ("https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N03W063_Map.tif", PHOTO),
}
SIZE = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 6: 1, 7: 1, 8: 2, 9: 4, 10: 8, 11: 4, 12: 8, 13: 4, 16: 8, 17: 8, 18: 8}
CODE = {1: "B", 3: "H", 4: "I", 6: "b", 8: "h", 9: "i", 11: "f", 12: "d", 13: "I", 16: "Q", 17: "q", 18: "Q"}
KINDS = {(32, 3): np.float32, (16, 2): np.int16, (16, 1): np.uint16, (8, 1): np.uint8, (8, 2): np.int8}


def crop(url, west, south, east, north):
    """Recorte de un GeoTIFF en grados: valores, borde oeste, borde norte y tamaño del punto."""

    def get(a, b):
        ask = urllib.request.Request(url, headers={"Range": f"bytes={a}-{b}", "User-Agent": "curl/8"})
        return urllib.request.urlopen(ask, timeout=120).read()

    head = get(0, 262143)
    end = "<" if head[:2] == b"II" else ">"
    big = struct.unpack(end + "H", head[2:4])[0] == 43
    word, many, entry = ("Q", "HHQ", 20) if big else ("I", "HHI", 12)
    read = lambda at, n: head[at:at + n] if at + n <= len(head) else get(at, at + n - 1)  # noqa: E731
    at = struct.unpack(end + word, head[8:16] if big else head[4:8])[0]
    count = struct.unpack(end + ("Q" if big else "H"), read(at, 8 if big else 2))[0]
    base, room, tag = at + (8 if big else 2), 8 if big else 4, {}
    for i in range(count):
        e = read(base + i * entry, entry)
        key, kind, n = struct.unpack(end + many, e[:-room])
        value, size = e[-room:], SIZE.get(kind, 1) * n
        if size > room:
            value = read(struct.unpack(end + word, value)[0], size)
        if kind in CODE:
            tag[key] = struct.unpack(end + CODE[kind] * n, value[:size])
    w, h, tw, th = (tag[k][0] for k in (256, 257, 322, 323))
    bits, packed, step, form, bands = (tag.get(k, (1,))[0] for k in (258, 259, 317, 339, 277))
    if packed not in (8, 32946):
        raise SystemExit(f"{url}: compresión {packed}, y solo leo Deflate")
    (sx, sy), tie = tag[33550][:2], tag[33922]
    x0, y0 = tie[3] - tie[0] * sx, tie[4] + tie[1] * sy
    c0, c1 = max(0, int((west - x0) / sx)), min(w - 1, int((east - x0) / sx))
    r0, r1 = max(0, int((y0 - north) / sy)), min(h - 1, int((y0 - south) / sy))
    kind = KINDS[(bits, form)]
    out = np.zeros((r1 - r0 + 1, c1 - c0 + 1, bands), kind)
    for ty in range(r0 // th, r1 // th + 1):
        for tx in range(c0 // tw, c1 // tw + 1):
            k = ty * ((w + tw - 1) // tw) + tx
            start, n = tag[324][k], tag[325][k]
            if not n:
                continue
            raw = zlib.decompress(get(start, start + n - 1))
            if step == 3:  # decimales, guardados byte a byte y en diferencias
                b = np.cumsum(np.frombuffer(raw, np.uint8).reshape(th, -1, bands), axis=1, dtype=np.uint8).reshape(th, bits // 8, tw * bands)
                tile = b[:, ::-1, :].transpose(0, 2, 1).copy().view("<f4").reshape(th, tw, bands)
            else:
                tile = np.frombuffer(raw, np.dtype(kind).newbyteorder(end)).reshape(th, tw, bands).astype(kind)
                tile = np.cumsum(tile, axis=1, dtype=kind) if step == 2 else tile
            a, b = max(r0, ty * th), min(r1, ty * th + th - 1)
            c, d = max(c0, tx * tw), min(c1, tx * tw + tw - 1)
            out[a - r0:b - r0 + 1, c - c0:d - c0 + 1] = tile[a - ty * th:b - ty * th + 1, c - tx * tw:d - tx * tw + 1]
    return out.squeeze(), x0 + c0 * sx, y0 - r0 * sy, sx, sy


def need(name):
    """El recorte pedido, como `(valores, oeste, norte, paso este, paso sur)`. Lo baja si falta."""
    path = OUT / f"{name}.npz"
    if not path.exists():
        print("Leyendo", name)
        z, west, north, dx, dy = crop(WANTED[name][0], *WANTED[name][1])
        OUT.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(path, z=z, west=west, north=north, dx=dx, dy=dy)
    d = np.load(path)
    return d["z"], *(float(d[k]) for k in ("west", "north", "dx", "dy"))


if __name__ == "__main__":
    for each in WANTED:
        print(each, need(each)[0].shape)
