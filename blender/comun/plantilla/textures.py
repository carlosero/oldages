"""Pinta el suelo, las piedras que se repiten y el corte del borde.

    .venv/bin/python -I blender/<lugar>/textures.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(next(p for p in HERE.parents if (p / "comun").is_dir()))]
import plan as P  # noqa: E402
from comun import textures as T  # noqa: E402
from comun.textures import mix, paint, rgb, smoothstep  # noqa: E402

T.adobe()
# Estas tres las pide siempre la página.
T.rock()
T.gravel()
T.waves()

for version in P.VERSIONS:
    g = T.Plane(version)
    big, small = g.cloud(1, 160), g.cloud(2, 9, 1.4)
    c = mix(paint(rgb(196, 170, 126), g.shape), rgb(168, 140, 102), smoothstep(-0.6, 0.8, big))
    c = mix(c, rgb(150, 132, 112), 0.8 * smoothstep(0.45, 0.9, g.slope + 0.15 * small))  # roca donde hay cuesta
    lush = smoothstep(6, 20, g.shore + 8 * small) * smoothstep(0.6, 0.3, g.slope) * smoothstep(-0.2, 0.6, big + 0.5 * small)
    c = mix(c, rgb(112, 112, 66), 0.7 * lush)
    c = mix(c, rgb(222, 204, 166), smoothstep(1.6, 0.6, g.z))  # arena de la orilla
    g.save(c * (1 + 0.06 * small)[..., None])
    g.mask(lush, "lush")

T.edge(next(iter(P.VERSIONS)), [(1.2, rgb(150, 122, 86), rgb(126, 100, 70)), (None, rgb(178, 156, 124), rgb(138, 116, 90))])
