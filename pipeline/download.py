#!/usr/bin/env python3
"""Baja a data/raw/ los datos científicos que necesita el globo y los materiales de las maquetas.

    python -I pipeline/download.py                 # todo lo de sources.json (unos 650 MB)
    python -I pipeline/download.py etopo           # una sola fuente
    python -I pipeline/download.py paleomist:0     # un solo archivo de una fuente
    python -I pipeline/download.py santorini       # todo lo de blender/santorini/fuentes.json

Las fuentes de una maqueta también se pueden pedir de una en una, por su nombre. A sus archivos no hace
falta ponerles tamaño ni md5: se anotan solos la primera vez que se bajan.

PaleoMIST se publica como un zip de 3,7 GB del que aquí se usan dos archivos. En vez
de bajarlo entero, se lee su índice y se pide solo el trozo de cada archivo.
Las descargas cortadas se retoman donde quedaron.
"""

import hashlib
import json
import struct
import subprocess
import sys
import time
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE.parent / "data" / "raw"
BLENDER = HERE.parent / "blender"
TRIES = 8


def curl(*args: str) -> list[str]:
    return ["curl", "-fsSL", "--connect-timeout", "30", "--speed-limit", "500", "--speed-time", "60", *args]


def get_range(url: str, span: str) -> bytes:
    for attempt in range(TRIES):
        done = subprocess.run(curl("-r", span, url), capture_output=True)
        if done.returncode == 0:
            return done.stdout
        time.sleep(2 + attempt)
    raise SystemExit(f"No pude leer {span} de {url}: {done.stderr.decode(errors='replace').strip()}")


def zip_member(url: str, name: str) -> dict:
    """Busca un archivo en el índice de un zip remoto sin bajar el zip."""
    tail = get_range(url, "-65536")
    end = tail.rfind(b"PK\x05\x06")
    size, start = struct.unpack("<II", tail[end + 12 : end + 20])
    index = get_range(url, f"{start}-{start + size - 1}")

    at = 0
    while index[at : at + 4] == b"PK\x01\x02":
        method = struct.unpack("<H", index[at + 10 : at + 12])[0]
        crc, packed, unpacked = struct.unpack("<III", index[at + 16 : at + 28])
        name_len, extra_len, note_len = struct.unpack("<HHH", index[at + 28 : at + 34])
        header = struct.unpack("<I", index[at + 42 : at + 46])[0]
        if index[at + 46 : at + 46 + name_len].decode("utf-8", "replace") == name:
            local = get_range(url, f"{header}-{header + 29}")
            skip = sum(struct.unpack("<HH", local[26:30]))
            return {"start": header + 30 + skip, "packed": packed, "size": unpacked, "crc": crc, "method": method}
        at += 46 + name_len + extra_len + note_len
    raise SystemExit(f"El zip no contiene {name}")


def fetch_member(item: dict, partial: Path, target: Path) -> None:
    info = zip_member(item["url"], item["member"])
    last = info["start"] + info["packed"] - 1
    for attempt in range(TRIES):
        have = partial.stat().st_size if partial.exists() else 0
        if have >= info["packed"]:
            break
        with partial.open("ab") as out:
            subprocess.run(curl("-r", f"{info['start'] + have}-{last}", item["url"]), stdout=out)
        time.sleep(1 + attempt)

    inflate = zlib.decompressobj(-15) if info["method"] == 8 else None
    crc = 0
    unpacking = target.with_name(target.name + ".unpack")
    with partial.open("rb") as packed, unpacking.open("wb") as out:
        for block in iter(lambda: packed.read(1 << 20), b""):
            data = inflate.decompress(block) if inflate else block
            crc = zlib.crc32(data, crc)
            out.write(data)
    if crc != info["crc"] or unpacking.stat().st_size != info["size"]:
        raise SystemExit(f"{target.name}: llegó dañado; borra {partial} y repite")
    unpacking.rename(target)
    partial.unlink()


def fetch_file(item: dict, partial: Path, target: Path) -> None:
    resumable = "bytes" in item
    for attempt in range(TRIES):
        args = ["--compressed", "-o", str(partial)] if not resumable else ["-C", "-", "-o", str(partial)]
        if subprocess.run(curl(*args, item["url"])).returncode == 0:
            break
        time.sleep(2 + attempt)
    else:
        raise SystemExit(f"{target.name}: no se pudo bajar")

    if resumable and partial.stat().st_size != item["bytes"]:
        raise SystemExit(f"{target.name}: el tamaño no coincide; borra {partial} y repite")
    if "md5" in item and md5_of(partial) != item["md5"]:
        raise SystemExit(f"{target.name}: la suma md5 no coincide; borra {partial} y repite")
    partial.rename(target)


def md5_of(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def fetch(item: dict, quiet: bool = False) -> None:
    target = RAW / item["to"]
    if target.exists():
        if not quiet:
            print(f"ya estaba: {item['to']}", flush=True)
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    (fetch_member if "member" in item else fetch_file)(item, partial, target)
    if not quiet:
        print(f"listo: {item['to']} ({target.stat().st_size / 1e6:.0f} MB)", flush=True)


def sign(path: Path) -> None:
    """Anota el tamaño y la suma md5 de los archivos ya bajados de una maqueta que aún no los tienen."""
    book, changed = json.loads(path.read_text(encoding="utf-8")), False
    for item in (item for source in book.values() for item in source["files"]):
        target = RAW / item["to"]
        if "md5" not in item and "member" not in item and target.exists():
            item.update(bytes=target.stat().st_size, md5=md5_of(target))
            changed = True
    if changed:
        path.write_text(json.dumps(book, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    general = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
    books = {path.parent.name: path for path in sorted(BLENDER.glob("*/fuentes.json"))}
    places = {place: json.loads(path.read_text(encoding="utf-8")) for place, path in books.items()}
    sources = dict(general)
    for place, book in places.items():
        for name in book:
            if name in sources:
                raise SystemExit(f"Hay dos fuentes que se llaman {name}; la de blender/{place}/fuentes.json necesita otro nombre")
        sources |= book
    queue = []
    for wanted in sys.argv[1:] or list(general):
        name, _, index = wanted.partition(":")
        if name in places and name not in sources:
            queue += [item for source in places[name].values() for item in source["files"]]
            continue
        if name not in sources:
            raise SystemExit(f"No conozco {name}. Opciones: {', '.join([*sources, *places])}")
        files = sources[name]["files"]
        queue += [files[int(index)]] if index else files
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(fetch, queue))
    for path in books.values():
        sign(path)


if __name__ == "__main__":
    main()
