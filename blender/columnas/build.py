"""Levanta la maqueta de las columnas gigantes en Blender, sin abrir la ventana.

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P blender/columnas/build.py -- evidencia --view general

Las opciones están en `comun/run.py`.
"""

import json
import sys
from math import radians
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(next(p for p in HERE.parents if (p / "comun").is_dir()))]
sys.dont_write_bytecode = True

import life  # noqa: E402, F401  (da de alta los modelos)
import nature  # noqa: E402
import persona  # noqa: E402
import plan as P  # noqa: E402
import works  # noqa: E402
from comun import bake, place, run  # noqa: E402
from comun.ground import Relief, terrain, water  # noqa: E402
from comun.scatter import Crowd  # noqa: E402
from comun.shapes import Part, to_object  # noqa: E402

# Encuadres: desde qué dirección (0 es norte y 90, este), a qué altura en grados, a qué distancia y qué mira.
VIEWS = {
    "general": (173, 4.5, 26, (0.4, -5.6, 3.3)),
    "arriba": (180, 60, 95, (0, 0, 0)),
    "persona": (150, 5, 8.5, (2.6, -7.6, 2.1)),
    "tronco": (172, 20, 11, (3, -19, 0.4)),
    "charca": (150, 24, 13, (-19.5, 19.5, 1.5)),
    "laguna": (145, 22, 11, (-18.5, -5, 0.5)),
    "columna": (150, 2, 11, (0.8, -5.8, 4.0)),
    "ras": (195, 2, 14, (-3.0, -4.0, 1.4)),
    "mordidas": (110, 18, 1.0, (0.9, -18.4, 0.30)),
}
CLOSE = {  # lo que se mira de cerca: su altura la deja apuntada la última construcción
    "aracnidos": (140, 34, 0.068), "opilion": (140, 22, 0.085), "ciempies": (140, 34, 0.085), "colembolos": (140, 32, 0.02), "fragmento": (140, 38, 0.26), "huellas": (140, 40, 0.62),
    "rhynia": (140, 10, 0.75), "aglaophyton": (140, 12, 0.60), "asteroxylon": (140, 10, 0.90), "horneophyton": (140, 12, 0.70),
}
if (HERE.parents[1] / "data/columnas/spots.json").exists():
    where = json.loads((HERE.parents[1] / "data/columnas/spots.json").read_text())
    VIEWS.update({k: (*v, where[k]) for k, v in CLOSE.items() if k in where})


def sheets():
    """Láminas de agua que no son el río: la fuente, los arroyos, la charca y los charcos. Una por pieza."""
    parts = {}
    for one in json.loads((place.DATA / "waters.json").read_text()):
        part = parts.setdefault(one["piece"], Part())
        if "ring" in one:
            part.add(one["ring"], [tuple(range(len(one["ring"])))])
    strips = [(one["piece"], one["strip"]) for one in json.loads((place.DATA / "waters.json").read_text()) if "strip" in one]
    for (piece, left), (_, right) in zip(strips[::2], strips[1::2]):
        n = len(left)
        parts.setdefault(piece, Part()).add(right + left, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)])
    for piece, part in parts.items():
        to_object(part, f"agua-{piece}", "water", piece)


def light_work():
    """Un color por punto en obras y modelos: así pesan la tercera parte. En lo que es solo color, la imagen sobra."""
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH" or not ob.get("piece") or ob.data.materials[0].name.startswith(("ground", "edge", "water")):
            continue
        works.soften(ob, 0.10)
        if ob.data.materials[0].name == "plain":
            ob.data.uv_layers["Tile"].data.foreach_set("uv", np.zeros(len(ob.data.loops) * 2, np.float32))


def soft_corners(models, shade=bake.occlusion):
    """El taller oscurece los rincones cara a cara; aquí, después, los colores de cada punto se igualan.

    Además se quita a cada coordenada el último octavo de su precisión, que son milésimas de milímetro: comprime mejor.
    """
    shade(models)
    for ob in models.values():
        works.soften(ob, 0.30)
        v = np.empty(len(ob.data.vertices) * 3, np.float32)
        ob.data.vertices.foreach_get("co", v)
        ob.data.vertices.foreach_set("co", ((v.view(np.uint32) + 0x80) & 0xFFFFFF00).view(np.float32))
        ob.data.update()


bake.occlusion = soft_corners


def together(*a, write=bake.write):
    """Todas las columnas en un solo objeto al guardarlas: pesan menos y se dibujan de una vez."""
    some = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.get("solid") and o.get("piece") == "columnas"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in some:
        o.select_set(True)
    bpy.context.view_layer.objects.active = some[0]
    bpy.ops.object.join()
    write(*a)


bake.write = together


def like_page():
    """Las fotos de prueba, con el encuadre y el fondo negro de la página."""

    def frame(scene, *_):
        scene.camera.data.sensor_fit = "VERTICAL"
        scene.camera.data.angle = radians(40)

    s = bpy.context.scene
    s.render.film_transparent = True
    s.render.image_settings.color_mode = "RGB"
    bpy.app.handlers.render_pre.append(frame)


def evidencia():
    relief = Relief("evidencia")
    terrain("evidencia", "suelo", hole=works.holes(relief))
    water(relief, "rio")
    sheets()
    works.columns(relief)
    works.trunk(relief)
    works.chunk(relief)
    works.cast(relief)
    works.tracks(relief)
    works.fragment(relief)
    works.corners(relief)
    persona.stand(relief)
    works.SPOTS.update({k: (x, y, float(relief.height(x, y)) + 0.09) for k, (x, y) in P.STANDS.items()})
    (place.DATA / "spots.json").write_text(json.dumps(works.SPOTS))
    light_work()
    crowd = Crowd(relief)
    crowd.margin = 0.15  # en un disco tan pequeño, las plantas llegan casi al borde
    sown = nature.plants(crowd, relief)
    nature.bits(crowd, relief, sown)
    nature.animals(crowd, relief)
    nature.air(crowd)
    crowd.glow = like_page
    return crowd


if __name__ == "__main__":
    run.run({"evidencia": evidencia}, VIEWS)
