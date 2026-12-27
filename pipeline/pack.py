"""Formato binario de los mapas que lee el navegador.

Un archivo es un gzip con: largo de la cabecera (uint32), cabecera JSON y los planos
de datos uno tras otro. Cada plano guarda la diferencia con sus vecinos, que comprime
mucho mejor que el valor. El lector está en src/engine/pack.ts.
"""

import gzip
import json
import struct
from pathlib import Path

import numpy as np

RELIEF_SCALE = 8.0


def _residual(values: np.ndarray) -> np.ndarray:
    """Predice cada punto con izquierda + arriba - diagonal y guarda lo que sobra."""
    v = values.astype(np.int32)
    left = np.zeros_like(v)
    left[:, 1:] = v[:, :-1]
    up = np.zeros_like(v)
    up[1:, :] = v[:-1, :]
    diagonal = np.zeros_like(v)
    diagonal[1:, 1:] = v[:-1, :-1]
    return v - (left + up - diagonal)


def _zigzag(residual: np.ndarray) -> np.ndarray:
    return np.where(residual >= 0, residual * 2, -residual * 2 - 1).astype(np.uint16)


def relief_plane(meters: np.ndarray, name: str = "relief", scale: float = RELIEF_SCALE) -> tuple[dict, bytes]:
    """Altura en metros. Se guarda su raíz: precisión fina en la costa, gruesa en las cumbres."""
    coded = np.round(np.sign(meters) * np.sqrt(np.abs(meters)) * scale)
    packed = _zigzag(_residual(coded))
    body = (packed & 0xFF).astype(np.uint8).tobytes() + (packed >> 8).astype(np.uint8).tobytes()
    height, width = meters.shape
    return {"name": name, "w": width, "h": height, "kind": "sqrt16", "scale": scale}, body


def linear_plane(values: np.ndarray, name: str, scale: float) -> tuple[dict, bytes]:
    """Magnitud suave con signo, guardada en pasos de 1/scale."""
    packed = _zigzag(_residual(np.round(values * scale)))
    body = (packed & 0xFF).astype(np.uint8).tobytes() + (packed >> 8).astype(np.uint8).tobytes()
    height, width = values.shape
    return {"name": name, "w": width, "h": height, "kind": "lin16", "scale": scale}, body


def write(path: Path, planes: list[tuple[dict, bytes]]) -> int:
    header = json.dumps({"planes": [meta for meta, _ in planes]}, separators=(",", ":")).encode()
    raw = struct.pack("<I", len(header)) + header + b"".join(body for _, body in planes)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(raw, 9, mtime=0))
    return path.stat().st_size
