"""Qué maqueta se está haciendo: sus carpetas, los valores de su plan y los niveles de sus piezas.

Todo lo de `comun` lee las medidas con `import plan as P`, así que la carpeta de la maqueta va
primero en `sys.path`. Los programas de cada maqueta empiezan así:

    HERE = Path(__file__).resolve().parent
    sys.path[:0] = [str(HERE), str(HERE.parent)]

Este módulo sirve igual dentro de Blender que en el Python del proyecto.
"""

import json
from pathlib import Path

import plan as P

ROOT = Path(__file__).resolve().parents[2]
HOME = Path(P.__file__).resolve().parent  # carpeta de la maqueta
DATA = ROOT / "data" / P.PLACE  # lo que se va haciendo, fuera de git
RAW = ROOT / "data/raw" / P.PLACE  # lo que se baja
PUBLIC = ROOT / "public/scenes" / P.PLACE  # lo que se publica


BASE = dict(vars(P))  # el plan tal como está escrito


def choose(version):
    """Pone en el plan lo que es propio de una versión, que está en `P.VERSIONS`, y quita lo de la anterior.

    Desde ahí los demás módulos leen `P.LIGHT`, `P.WATER` o `P.RADIUS` sin preocuparse de qué versión es.
    """
    if version not in P.VERSIONS:
        raise SystemExit(f"El plan no tiene la versión «{version}». Hay: {', '.join(P.VERSIONS)}")
    for name in {name for own in P.VERSIONS.values() for name in own}:
        setattr(P, name, P.VERSIONS[version].get(name, BASE.get(name)))


def texts(version):
    """Los textos de una versión, o None si todavía no están escritos.

    Salen de `content/escenas/<lugar>.json`. Mientras no exista, sirve un `escena.json` junto al plan.
    """
    for path in (ROOT / "content/escenas" / f"{P.PLACE}.json", HOME / "escena.json"):
        if path.exists():
            versions = json.loads(path.read_text(encoding="utf-8"))["versions"]
            for name, data in versions.items():
                if data.get("file", name) == version:
                    return data
    return None


def pieces(version):
    """Las piezas de una versión con su nivel, o None si sus textos todavía no están escritos."""
    data = texts(version)
    return data and {q["id"]: q["level"] for q in data["pieces"]}


def later(version):
    """Las piezas que no están al llegar: aparecen cuando el mar cambia."""
    data = texts(version) or {}
    start = data.get("sea", {}).get("start", 0)
    return {q["id"] for q in data.get("pieces", []) if q.get("span", [start])[0] > start}


def zones(version):
    """Trozos de agua que son otra pieza: `{pieza: [anillos]}`, solo de las piezas que hay en esa versión."""
    known = pieces(version)
    rings = {name: ring if hasattr(ring[0][0], "__len__") else [ring] for name, ring in getattr(P, "ZONES", {}).items()}
    return {name: ring for name, ring in rings.items() if known is None or name in known}
