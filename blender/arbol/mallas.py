"""Lleva a Blender las mallas grandes que preparan los programas de Python: miles de puntos de una vez, con su color y sus dos imágenes."""

import bpy
import numpy as np

from comun.shapes import material


def raw(name, v, f):
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(v))
    mesh.vertices.foreach_set("co", np.asarray(v, np.float32).ravel())
    mesh.loops.add(3 * len(f))
    mesh.loops.foreach_set("vertex_index", np.asarray(f, np.int32).ravel())
    mesh.polygons.add(len(f))
    mesh.polygons.foreach_set("loop_start", np.arange(len(f), dtype=np.int32) * 3)
    mesh.update()
    return mesh


def solid(name, v, f, color, image, piece, tile=None, light=None, smooth=True):
    """Una obra. `color` va por punto (de 0 a 1, en luz lineal); `tile` y `light`, por esquina de cada triángulo.

    `tile` es el sitio en la imagen que se repite, en vueltas, y `light`, el reparto de la imagen de luz en metros: el
    taller solo le busca sitio. Sin él, lo corta el taller.
    """
    mesh = raw(name, v, f)
    paint = mesh.color_attributes.new("Color", "BYTE_COLOR", "POINT")
    c = np.ones((len(v), 4), np.float32)
    c[:, : np.shape(color)[1]] = color
    paint.data.foreach_set("color", np.clip(c, 0, 1).ravel())
    mesh.color_attributes.active_color = paint
    for layer, uv in (("Tile", np.zeros((3 * len(f), 2)) if tile is None else tile), ("Light", light)):
        if uv is not None:
            mesh.uv_layers.new(name=layer).data.foreach_set("uv", np.asarray(uv, np.float32).ravel())
    mesh.materials.append(material(image))
    if smooth:
        mesh.shade_smooth()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob["piece"] = piece
    # Con caras tan grandes, Blender deja triángulos negros donde la luz pasa rasante. Esto los borra.
    ob.cycles.shadow_terminator_geometry_offset, ob.cycles.shadow_terminator_offset = 0.35, 0.12
    return ob


def load(path, name, image, piece, **more):
    """Una obra guardada con `v`, `f`, `color`, `tile` y `light`."""
    d = np.load(path)
    return solid(name, d["v"], d["f"], d["color"], image, piece, d["tile"] if "tile" in d.files else None, d["light"] if "light" in d.files else None, **more)
