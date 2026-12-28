"""Levanta la maqueta de Göbekli Tepe en Blender, sin abrir la ventana.

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P blender/gobekli/build.py -- evidencia --view llegada

Las opciones están en `comun/run.py`. Con `SOLO=d` en el entorno levanta solo el recinto D, para probar deprisa.
"""

import os
import sys
from math import radians
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(next(p for p in HERE.parents if (p / "comun").is_dir()))]
sys.dont_write_bytecode = True

import houses  # noqa: E402
import plan as P  # noqa: E402
import scatter  # noqa: E402
import works  # noqa: E402
from comun import bake, ground, run  # noqa: E402
from comun.ground import Relief, terrain  # noqa: E402
from comun.scatter import Crowd  # noqa: E402

ONLY = set(filter(None, os.environ.get("SOLO", "").split(",")))

# Encuadres: desde qué dirección (0 es norte y 90, este), a qué altura en grados, a qué distancia y qué mira.
VIEWS = {
    "llegada": (200, 22, 50, (6, 6, 2.2)),
    "gemelos": (205, 12, 13, (3.9, 10.6, 4.6)),
    "buitre": (225, 30, 5.6, (-1.4, 13.9, 4.0)),
    "zorro": (235, 10, 6.5, (6.1, 11.7, 4.4)),
    "d-dentro": (190, 14, 11, (4.5, 11.5, 3.2)),
    "d-arriba": (200, 50, 34, (3.9, 9.6, 2.5)),
    "c": (205, 42, 34, (17, -5, 0.6)),
    "puerta": (185, 22, 17, (18.5, -19.0, 2.6)),
    "b": (195, 24, 26, (-0.7, -8.2, 3.6)),
    "h": (200, 38, 34, (-138.5, 77.7, 3)),
    "e": (170, 44, 22, (-140.4, -61.4, 1.8)),
    "pozo": (200, 38, 22, (-109.5, 78.5, 3.4)),
    "cantera": (190, 34, 34, (-165, -78, 0.6)),
    "techos": (190, 30, 38, (4, -3, 3)),
    "casas": (200, 30, 26, (-145.5, 58.5, 3.4)),
    "aldea": (160, 26, 40, (-16, 6, 3.5)),
    "fiera": (128, 10, 2.5, (11.75, -2.87, 1.95)),
    "fiera-sur": (150, 6, 2.2, (11.95, -2.87, 1.9)),
    "peldaños": (200, 40, 7, (22.0, -23.0, 0.4)),
    "u": (186, 14, 6.5, (18.4, -18.2, 3.0)),
    "losa": (187, 30, 4.4, (18.45, -16.3, 1.9)),
    "plaza": (200, 20, 34, (8, -33, 0.5)),
    "fuego": (192, 11, 11, (8, -32.5, 0.6)),
    "danza": (214, 18, 17, (36, -29, 0.4)),
    "cocina": (188, 14, 11, (-3, -33, 0.5)),
    "caza": (240, 14, 13, (22, -39, 0.4)),
    "arrastre": (200, 16, 22, (-54, -31, 3.6)),
    "azoteas": (190, 14, 16, (-0.7, -9.5, 6.0)),
    "molienda": (195, 18, 10, (-6, -28, 0.9)),
    "vigas": (330, 16, 13, (15, 4.5, 4.0)),
    "casa": (175, 12, 9, (-20.5, -1, 4)),
}


def along(ring, step):
    """Un contorno con las esquinas redondeadas y un punto cada `step` metros."""

    def even(q, gap):
        far = np.r_[0, np.cumsum(np.hypot(*(np.roll(q, -1, 0) - q).T))]
        t = np.linspace(0, far[-1], int(far[-1] / gap), endpoint=False)
        return np.c_[np.interp(t, far, np.r_[q[:, 0], q[0, 0]]), np.interp(t, far, np.r_[q[:, 1], q[0, 1]])]

    q = even(np.asarray(ring, float), 9.0)
    for _ in range(3):
        q = np.stack([q * 0.75 + np.roll(q, -1, 0) * 0.25, q * 0.25 + np.roll(q, -1, 0) * 0.75], 1).reshape(-1, 2)
    return even(q, step)


def seam(relief, ring, near=0.62):
    """Hace que la malla del suelo siga un contorno: si no, el suelo supuesto acaba en dientes de sierra al separarlo.

    Se mete delante de `open_hole`, que es quien vuelve a unir los puntos del terreno. Sin nada a menos de media
    distancia entre dos puntos del contorno, siempre quedan unidos.
    """
    plain = ground.open_hole

    def both(v, points, sides, gap=2.0):
        far = np.full(len(v), 1e9)
        for k in range(0, len(ring), 64):
            p, q = ring[k:k + 64], np.roll(ring, -1, 0)[k:k + 64]
            t = np.clip(((v[:, None, :2] - p) * (q - p)).sum(2) / ((q - p) ** 2).sum(1), 0, 1)
            far = np.minimum(far, np.linalg.norm(v[:, None, :2] - p - t[..., None] * (q - p), axis=2).min(1))
        return plain(np.vstack([np.c_[ring, relief.height(ring[:, 0], ring[:, 1])], v[far > near]]), points, sides, gap)

    return both


def want(name):
    return not ONLY or name in ONLY


def evidencia():
    relief = Relief("evidencia")
    loma = along(P.DATA["loma_supuesta"], 1.2)
    ground.open_hole = seam(relief, loma)
    terrain("evidencia", "meseta", hole=works.pit_hole(), parts={"loma": loma})
    for name, build in {"d": works.enclosure_d, "c": works.enclosure_c, "entrada": works.entrance, "b": works.enclosure_b, "h": works.enclosure_h, "e": works.enclosure_e, "pozo": works.pit, "cantera": works.quarry}.items():
        if want(name):
            build(relief)
    if want("tallas"):
        works.carvings(relief)
    if want("casas"):
        houses.village(relief)
    if want("arrastre"):
        works.haul(relief)
    if want("vigas"):
        works.beams_d()
        works.beams_c(relief)
        works.roof_b()
    return scatter.populate(relief) if want("gente") else Crowd(relief)


# --- Reparto de la imagen de luz ------------------------------------------------------------------
def unwrap(objects):
    """Como `bake.unwrap`, pero respeta lo que ya trae su reparto en metros: muros, suelos y caras talladas."""
    rest = [o for o in objects if "ready" not in o]
    for o in rest:
        o.data.uv_layers.active = o.data.uv_layers.new(name="Light")
    bpy.ops.object.select_all(action="DESELECT")
    if rest:
        for o in rest:
            o.select_set(True)
        bpy.context.view_layer.objects.active = rest[0]
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=radians(48), island_margin=0.0, scale_to_bounds=False)
        bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.average_islands_scale()
        bpy.ops.object.mode_set(mode="OBJECT")
        # Una sola escala: cuánto mide en la imagen un metro de verdad.
        paper = real = 0.0
        for o in rest:
            m = o.data
            uv, size = np.empty(len(m.loops) * 2, np.float32), np.empty(len(m.polygons), np.float32)
            m.uv_layers["Light"].data.foreach_get("uv", uv)
            m.polygons.foreach_get("area", size)
            uv = uv.reshape(-1, 2)
            first = np.empty(len(m.polygons), np.int32)
            count = np.empty(len(m.polygons), np.int32)
            m.polygons.foreach_get("loop_start", first)
            m.polygons.foreach_get("loop_total", count)
            for a, n in zip(first, count):
                x, y = uv[a:a + n].T
                paper += abs(np.dot(x, np.roll(y, -1)) - np.dot(np.roll(x, -1), y)) / 2
            real += float(size.sum())
        k = (real / max(paper, 1e-12)) ** 0.5
        for o in rest:
            uv = np.empty(len(o.data.loops) * 2, np.float32)
            o.data.uv_layers["Light"].data.foreach_get("uv", uv)
            o.data.uv_layers["Light"].data.foreach_set("uv", uv * k * o.get("density", 1.0))
    for o in objects:
        o.data.uv_layers.active = o.data.uv_layers["Light"]
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=0.0009, shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")


def carving(raised):
    """Pone o quita el bulto de las caras talladas."""
    for name, flat in works.FLAT.items():
        m = bpy.data.objects[name].data
        if name not in RAISED:
            own = np.empty(len(m.vertices) * 3, np.float32)
            m.vertices.foreach_get("co", own)
            RAISED[name] = own
        m.vertices.foreach_set("co", RAISED[name] if raised else flat.astype(np.float32).ravel())
        m.update()


RAISED = {}
lights, write, to_object = bake.lights, bake.write, run.to_object


def lights_flat(*a, **k):
    carving(False)
    out = lights(*a, **k)
    carving(True)
    return out


# --- Modelos ligeros ------------------------------------------------------------------------------
def melt(ob, near=0.16):
    """Junta los colores casi iguales de un mismo punto, para que la página no lo guarde tres veces."""
    m = ob.data
    c = np.empty(len(m.loops) * 4, np.float32)
    layer = m.color_attributes["Color"].data
    layer.foreach_get("color", c)
    c = c.reshape(-1, 4)
    point = np.empty(len(m.loops), np.int32)
    m.loops.foreach_get("vertex_index", point)
    order = np.argsort(point, kind="stable")
    for ids in np.split(order, np.nonzero(np.diff(point[order]))[0] + 1):
        left = list(ids)
        while left:
            a = c[left[0], :3] ** (1 / 2.2)
            same = [k for k in left if np.abs(c[k, :3] ** (1 / 2.2) - a).max() < near and abs(c[k, 3] - c[left[0], 3]) < 0.01]
            c[same] = c[same].mean(0)
            left = [k for k in left if k not in same]
    layer.foreach_set("color", c.ravel())
    # Los puntos, de cuatro en cuatro milímetros: no se nota, y sin decimales de sobra pesan la mitad.
    v = np.empty(len(m.vertices) * 3, np.float32)
    m.vertices.foreach_get("co", v)
    m.vertices.foreach_set("co", np.round(v * 256) / 256)
    m.update()


def write_light(crowd, light, starts, models, out, version):
    for ob in models.values():
        melt(ob)
    write(crowd, light, starts, models, out, version)


def model(part, name, mat, *a, **k):
    """En las fotos de prueba, las piedras sueltas llevan su imagen; en la página se la pone el motor."""
    return to_object(part, name, "caliza" if name.startswith(("canto", "piedra")) and "--bake" not in sys.argv else mat, *a, **k)


bake.unwrap, bake.lights, bake.write, run.to_object = unwrap, lights_flat, write_light, model

if __name__ == "__main__":
    run.run({"evidencia": evidencia}, VIEWS)
