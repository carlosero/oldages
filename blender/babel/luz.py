"""Dos arreglos al reparto de la luz del taller, para las escaleras y los pretiles de Babel.

Un peldaño mide 18 por 32 centímetros: suelto, recibiría un par de puntos de luz y saldría a rayas. Aquí toda la
escalera ocupa una tira seguida, como si fuera una rampa hecha solo de huellas. La contrahuella toma la luz del
borde de su huella y se distingue por el color.

Un pretil de un metro, en una ciudad de dos kilómetros, no llega a medio píxel: ninguno caía dentro y salía negro.
Aquí todo paño mide casi dos píxeles, como poco, por su lado corto.
"""

import bpy
import numpy as np

from comun import bake

usual = bake.unwrap
LEAST, SIZE = 1.8, 2048  # píxeles del lado corto de un paño, y lado de la imagen de luz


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


def together(spot, face, count):
    """Junta las caras seguidas, las que comparten un punto en el mismo sitio. Devuelve el grupo de cada esquina."""
    group = np.arange(count)
    while True:
        low, new = np.full(spot.max() + 1, count), group.copy()
        np.minimum.at(low, spot, group[face])
        np.minimum.at(new, face, low[spot])
        if (new == group).all():
            return np.unique(group[face], return_inverse=True)[1].ravel()
        group = new


def widen(ob):
    """Ensancha en la imagen los paños más finos que `LEAST` píxeles. Devuelve cuántos eran."""
    mesh, uv = ob.data, read(ob, "Light").astype(float) * SIZE
    n, m = len(mesh.loops), len(mesh.polygons)
    vert, first, count = np.empty(n, np.int32), np.empty(m, np.int32), np.empty(m, np.int32)
    mesh.loops.foreach_get("vertex_index", vert)
    mesh.polygons.foreach_get("loop_start", first)
    mesh.polygons.foreach_get("loop_total", count)
    face, after = np.repeat(np.arange(m), count), np.arange(n) + 1
    after[first + count - 1] = first
    index = lambda *q: np.unique(np.c_[q], axis=0, return_inverse=True)[1].ravel()  # noqa: E731
    spot = index(vert, *np.round(uv.T * 64).astype(np.int64))
    isle = together(spot, face, m)
    side = uv[after] - uv
    long = np.hypot(*side.T)
    pick = lambda who: (lambda o: o[np.r_[np.nonzero(np.diff(who[o]))[0], n - 1]])(np.lexsort((long, who)))  # noqa: E731  (su lado mayor)
    # Lo que da la vuelta, como el canto de un pretil, es fino aunque el conjunto sea grande: se parte por tramos rectos.
    edge = index(np.minimum(spot, spot[after]), np.maximum(spot, spot[after]))
    rim = np.bincount(isle, long * (np.bincount(edge)[edge] == 1))
    area = np.abs(np.bincount(isle, uv[:, 0] * uv[after, 1] - uv[after, 0] * uv[:, 1])) / 2
    loop = 2 * area / np.maximum(rim, 1e-9) < 0.6 * LEAST
    way = side[pick(face)]
    way = np.round(np.degrees(np.arctan2(way[:, 1], way[:, 0])) % 180 / 12).astype(np.int64) % 15
    part = together(index(spot, isle, np.where(loop[isle], way[face], -1)), face, m)
    # Cada tramo se aparta un poco: si no, el programa los tomaría por uno solo. Cerca, para no perder decimales.
    uv += np.where(loop[isle], np.array([part % 128, part // 128]) * 0.5 + 2, 0).T * SIZE
    # A lo largo de su lado mayor y a lo ancho.
    last = pick(part)
    along = side[last] / np.maximum(long[last], 1e-9)[:, None]
    thin = 0
    for axis in (np.c_[-along[:, 1], along[:, 0]], along):
        at = (uv * axis[part]).sum(1)
        low, high = np.full(len(last), np.inf), np.full(len(last), -np.inf)
        np.minimum.at(low, part, at)
        np.maximum.at(high, part, at)
        more = np.maximum(LEAST / np.maximum(high - low, 1e-6), 1.0) - 1.0
        thin = max(thin, int((more > 0).sum()))
        uv += ((at - (low + high)[part] / 2) * more[part])[:, None] * axis[part]
    mesh.uv_layers["Light"].data.foreach_set("uv", (uv / SIZE).astype(np.float32).ravel())
    return thin


def pack(objects):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.data.uv_layers.active = o.data.uv_layers["Light"]
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=0.0011, shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")


def unwrap(objects):
    strips = {}
    for o in objects:
        if "Strip" in o.data.uv_layers:
            strips[o] = read(o, "Strip")
            o.data.uv_layers.remove(o.data.uv_layers["Strip"])
    dense = {o for o in objects if "density" in o}
    usual(objects)
    if strips:
        ramps(objects, strips, dense)
        pack(objects)
    print("PAÑOS FINOS", sum(widen(o) for o in objects if o not in strips))
    pack(objects)


def ramps(objects, strips, dense):
    """Pone cada escalera en su tira, a la misma escala que lo demás."""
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


bake.unwrap = unwrap
