"""Un arreglo al reparto de la luz del taller, para las escaleras de Babel.

Un peldaño mide 18 por 32 centímetros: suelto, recibiría un par de puntos de luz y saldría a rayas. Aquí toda la
escalera ocupa una tira seguida, como si fuera una rampa hecha solo de huellas. La contrahuella toma la luz del
borde de su huella y se distingue por el color.
"""

import bpy
import numpy as np

from comun import bake

usual = bake.unwrap


def strip(ob, places):
    """Apunta el sitio de cada punto en la tira, en metros: `places` va de número de punto a (ancho, largo)."""
    corner = np.empty(len(ob.data.loops), np.int32)
    ob.data.loops.foreach_get("vertex_index", corner)
    table = np.full((len(ob.data.vertices), 2), np.nan, np.float32)
    for k, q in places.items():
        table[k] = q
    ob.data.uv_layers.new(name="Strip").data.foreach_set("uv", table[corner].ravel())


def read(ob, name):
    a = np.empty(len(ob.data.loops) * 2, np.float32)
    ob.data.uv_layers[name].data.foreach_get("uv", a)
    return a.reshape(-1, 2)


def unwrap(objects):
    strips = {}
    for o in objects:
        if "Strip" in o.data.uv_layers:
            strips[o] = read(o, "Strip")
            o.data.uv_layers.remove(o.data.uv_layers["Strip"])
    dense = {o for o in objects if "density" in o}
    usual(objects)
    if not strips:
        return
    # Cuánto mide un metro en la imagen, según una obra cualquiera.
    ob = max((o for o in objects if o not in strips and o not in dense), key=lambda o: len(o.data.polygons))
    uv, total, real = read(ob, "Light"), 0.0, 0.0
    for q in ob.data.polygons:
        p = uv[q.loop_start:q.loop_start + q.loop_total]
        total += abs(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])) / 2
        real += q.area
    metre = np.sqrt(total / real)
    for k, (o, places) in enumerate(strips.items()):
        uv = read(o, "Light")
        own = ~np.isnan(places[:, 0])
        uv[own] = places[own] * metre + (3 + 3 * k, 0)
        o.data.uv_layers["Light"].data.foreach_set("uv", uv.ravel())
        o.data.uv_layers.active = o.data.uv_layers["Light"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=0.0011, shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")


bake.unwrap = unwrap
