"""Lo que hace el `build.py` de cualquier maqueta: monta una versión, la fotografía, calcula su luz y la exporta.

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P blender/<lugar>/build.py -- <versión> [opciones]

    --view NOMBRE …      fotos desde los encuadres de la maqueta. También vale uno suelto, sin espacios:
                         dirección,altura,distancia,este,norte,alto  (grados y metros; 0 es norte y 90, este)
    --width 1200         ancho de las fotos      --samples 48   calidad: 512 para la luz buena
    --proven             fotos solo con lo comprobado
    --bake               calcula la luz y exporta `<versión>-raw.glb` y `<versión>-raw.json`
    --ground 2048        lado de la imagen de luz del suelo      --works 2048   el de las obras
    --keys               reescribe solo el `raw.json`: para cambiar humo, movimientos o zonas sin otra luz
    --out CARPETA        dónde deja todo; si no, en data/<lugar>/

Calcular la luz y las fotos de más de 64 muestras piden turno solas (`turno.py`): van de una en una.
"""

import argparse
import sys
import time
from collections import Counter
from math import atan2, cos, radians, sin
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

import plan as P
from comun import bake, life, light, place, turno
from comun.shapes import role, to_object

HEAVY = 64  # muestras a partir de las que una foto pide turno


def reset():
    for block in (bpy.data.objects, bpy.data.meshes, bpy.data.cameras, bpy.data.lights):
        for item in list(block):
            block.remove(item)


def stamp(crowd):
    """Pone las copias en la escena, para que den sombra y salgan en las fotos."""
    models = {}

    def model(kind):
        if kind not in models:
            ob = to_object(life.MODELS[kind](), kind, "plain", offset=False)
            ob["model"] = kind
            bpy.context.scene.collection.objects.unlink(ob)
            models[kind] = ob
        return models[kind]

    still, moving = [], []
    for it in crowd.items:
        ob = bpy.data.objects.new(it["kind"], model(it["kind"]).data)
        x, y, z = it["at"]
        ob.location = (x - P.CENTER[0], y - P.CENTER[1], z)
        ob.rotation_euler = (0, 0, radians(it["turn"]))
        ob.scale = (it["scale"],) * 3 if np.isscalar(it["scale"]) else it["scale"]
        ob["piece"] = it["piece"]
        bpy.context.scene.collection.objects.link(ob)
        still.append(ob)
    for m in crowd.movers:
        p = crowd.paths[m["path"]]
        run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1))]
        s = m["start"] % run[-1]
        x, y, z = (np.interp(s, run, p[:, k]) for k in range(3))
        k = min(int(np.searchsorted(run, s, "right")) - 1, len(p) - 2)
        d = (p[k + 1] - p[k])[:2]
        d = d / np.linalg.norm(d)
        ob = bpy.data.objects.new(m["kind"], model(m["kind"]).data)
        ob.location = (x - d[1] * m["side"] - P.CENTER[0], y + d[0] * m["side"] - P.CENTER[1], z)
        ob.rotation_euler = (0, 0, atan2(d[1], d[0]) + (0 if m["speed"] >= 0 else radians(180)))
        ob["piece"] = m["piece"]
        bpy.context.scene.collection.objects.link(ob)
        moving.append(ob)
    return models, still, moving


def photo(view, path, width, samples):
    """Foto de prueba. `view` es (dirección, altura, distancia, (este, norte, alto)), en grados y metros."""
    az, el, dist, at = view
    target = Vector((at[0] - P.CENTER[0], at[1] - P.CENTER[1], at[2]))
    a, e = radians(az), radians(el)
    cam = bpy.data.cameras.new("foto")
    cam.angle = radians(40)
    cam.clip_start, cam.clip_end = min(0.1, dist * 0.02), max(9000, P.RADIUS * 8)
    ob = bpy.data.objects.new("foto", cam)
    ob.location = target + Vector((sin(a) * cos(e), cos(a) * cos(e), sin(e))) * dist
    ob.rotation_euler = (target - ob.location).to_track_quat("-Z", "Y").to_euler()
    s = bpy.context.scene
    s.collection.objects.link(ob)
    s.camera = ob
    s.render.resolution_x, s.render.resolution_y = width, int(width * 0.6)
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.view_settings.view_transform = "Khronos PBR Neutral"
    s.render.image_settings.file_format = "PNG"
    s.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def framed(names, views):
    """Encuadres pedidos: los de la maqueta por su nombre, o seis números separados por comas."""
    out = {}
    for name in names:
        if name in views:
            out[name] = views[name]
            continue
        try:
            az, el, dist, *at = map(float, name.split(","))
            x, y, z = at
        except ValueError:
            raise SystemExit(f"No conozco el encuadre «{name}». Hay: {', '.join(views)}. O da seis números: dirección,altura,distancia,este,norte,alto") from None
        out[f"suelta-{len(out) + 1}"] = (az, el, dist, (x, y, z))
    return out


def count(crowd, models, fixed):
    """Triángulos dibujados: la página no debería pasar de 1,2 millones."""
    kinds = Counter(str(i["kind"]) for i in crowd.items) + Counter(m["kind"] for m in crowd.movers)
    tris = {k: sum(len(q.vertices) - 2 for q in m.data.polygons) for k, m in models.items()}
    copies = sum(tris[k] * n for k, n in kinds.items())
    print("COPIAS", sum(kinds.values()), "TRIÁNGULOS DE COPIAS", copies, {k: f"{n} x {tris[k]}" for k, n in kinds.most_common()})
    faces = {o.name: sum(len(q.vertices) - 2 for q in o.data.polygons) for o in fixed}
    print("TRIÁNGULOS FIJOS", sum(faces.values()), faces)
    print("TRIÁNGULOS EN TOTAL", copies + sum(faces.values()))


def run(versions, views=None):
    """`versions` son las funciones que montan cada versión: levantan las obras y devuelven su `Crowd`."""
    p = argparse.ArgumentParser()
    p.add_argument("version", choices=list(versions))
    p.add_argument("--view", nargs="*", default=[])
    p.add_argument("--out", type=Path, default=place.DATA)
    p.add_argument("--width", type=int, default=1200)
    p.add_argument("--samples", type=int, default=48)
    p.add_argument("--proven", action="store_true")
    p.add_argument("--bake", action="store_true")
    p.add_argument("--keys", action="store_true")
    p.add_argument("--ground", type=int, default=2048)
    p.add_argument("--works", type=int, default=2048)
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
    sys.stdout.reconfigure(line_buffering=True)  # para ver cómo va aunque la salida vaya a un archivo
    place.choose(a.version)
    far, (x, y) = P.RADIUS, P.CENTER
    shots = framed(a.view, {"general": (140, 28, far * 1.9, (x, y, 0)), "arriba": (180, 88, far * 2.5, (x, y, 0)), **(views or {})})
    a.out.mkdir(parents=True, exist_ok=True)
    if a.bake or (shots and a.samples > HEAVY):
        turno.take(f"{P.PLACE} {a.version}")

    reset()
    light.engine()
    crowd = versions[a.version]()
    models, still, moving = stamp(crowd)
    light.shine()
    copies = set(still + moving)
    fixed = [o for o in bpy.context.scene.objects if o.type == "MESH" and o not in copies]
    for o in fixed:
        if role(o) == "water":
            light.wet(o)
        # Las obras llevan su luz en una imagen; el suelo, el corte y el agua van por otro lado.
        elif role(o) == "works":
            o["solid"] = True
    count(crowd, models, fixed)
    levels = place.pieces(a.version)
    if levels is None:
        print("SIN TEXTOS: todavía no hay escena con esta versión, así que todo cuenta como comprobado")
    else:
        unknown = {o.get("piece") for o in bpy.context.scene.objects if o.type == "MESH"} - set(levels)
        if unknown:
            print("PIEZAS SIN TEXTO", sorted(map(str, unknown)))
    supposed = {name for name, level in (levels or {}).items() if level != "comprobado"}
    if a.keys:
        bake.refresh(crowd, a.version, place.DATA, a.out)
        print("CLAVES AL DÍA", a.out / f"{a.version}-raw.json")
    if a.bake:
        t = time.time()
        bake.occlusion(models)
        print("RINCONES", round(time.time() - t))
        got, starts = bake.lights(crowd, still, moving, models, supposed, a.out, a.version, (a.ground, a.works), a.samples)
        print("LUZ", round(time.time() - t))
        bake.write(crowd, got, starts, models, a.out, a.version)
        print("EXPORTADO", round(time.time() - t))
        for ob in models.values():  # solo hacían falta en la escena para exportarlos
            bpy.context.scene.collection.objects.unlink(ob)
    if a.proven:
        for o in bpy.context.scene.objects:
            o.hide_render = o.get("piece") in supposed
    if shots and hasattr(crowd, "glow"):
        crowd.glow()  # lo que en la página dibuja Three.js y aquí solo sale en las fotos
    for name, view in shots.items():
        photo(view, a.out / f"foto-{name}.png", a.width, a.samples)
        print("FOTO", a.out / f"foto-{name}.png")
