"""Levanta la maqueta de Giza en Blender, sin abrir la ventana.

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P blender/giza/build.py -- measured --view sureste

Con `--view` hace una foto de prueba. Con `--bake` calcula la luz y exporta los modelos.
"""

import argparse
import sys
from math import radians
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import light  # noqa: E402
import plan as P  # noqa: E402
from shapes import Relief  # noqa: E402

DATA = HERE.parents[1] / "data/giza"

# Cámara de prueba: desde dónde (grados, 0 es norte), a qué altura, a qué distancia y qué mira.
VIEWS = {
    "sureste": (128, 27, 2300, (330, -230, 20)),
    "piramide": (140, 24, 620, (-10, -30, 85)),
    "suroeste": (222, 28, 760, (-60, -120, 70)),
    "noreste": (52, 25, 900, (700, 120, 20)),
    "cantera": (158, 30, 520, (110, -420, 40)),
    "puerto": (95, 24, 620, (560, -560, 18)),
    "ciudad": (120, 32, 330, (650, -900, 18)),
    "darsena": (150, 24, 700, (1090, 260, 15)),
    "templo": (120, 26, 330, (850, 230, 18)),
    "cumbre": (150, 38, 230, (0, -8, 118)),
    "muelle": (118, 22, 300, (470, -560, 18)),
    "rampa": (238, 20, 260, (-105, -230, 78)),
    "cima": (165, 30, 120, (0, -20, 121)),
    "arranque": (238, 26, 300, (-112, -330, 62)),
    "camino": (120, 34, 300, (-112, -400, 60)),
    "taller": (152, 30, 130, (742, -392, 17)),
    "tumbas": (128, 28, 330, (300, -120, 52)),
    "arriba": (180, 88, 3000, (380, -200, 0)),
    # De Alterwelt.
    "noche": (124, 20, 1900, (120, -330, 60)),
    "esfinge": (104, 14, 190, (346, -432, 33)),
    "rostro": (96, 6, 62, (332, -432, 36)),
    "vuelo": (150, 16, 420, (40, -330, 100)),
    "dirigible": (140, 6, 420, (-40, -70, 235)),
    "barco": (112, 14, 520, (1130, -330, 40)),
    "basalto": (126, 26, 330, (655, -900, 20)),
    "obelisco": (150, 14, 360, (560, -300, 40)),
}


def reset():
    for block in (bpy.data.objects, bpy.data.meshes, bpy.data.cameras, bpy.data.lights):
        for item in list(block):
            block.remove(item)


def measured():
    import ground
    import scatter
    import works

    relief = Relief("measured")
    pit = np.load(DATA / "quarry.npz")
    ground.terrain("measured", pit)
    ground.water(relief)
    half = ground.quarry(pit)
    works.great_pyramid()
    works.ramps(relief)
    works.harbour(relief)
    works.temples(relief)
    works.tombs(relief)
    ovens = works.town(relief)
    fires = works.copper(relief)
    crowd = scatter.measured(relief, half)
    crowd.spots = {"smoke": [[round(x - P.CENTER[0], 1), round(y - P.CENTER[1], 1), round(z, 1)] for x, y, z in fires + ovens]}
    return crowd


def tale():
    import ground
    import scatter
    import tale as works

    relief = Relief("tale")
    ground.terrain("tale")
    ground.water(relief)
    works.pyramids()
    lamps = works.city(relief)
    crowd = scatter.tale(relief, lamps)
    beams = [{"at": P.TIPS["khafre"], "height": 760.0, "width": 30.0}, {"at": P.TIPS["menkaure"], "height": 620.0, "width": 20.0}]
    top = [(x, y, float(relief.height(x, y)) + P.OBELISK_TOP) for x, y in P.OBELISKS]
    ray = lambda a, b, width, bow: {"from": a, "to": b, "width": width, "bow": bow}  # noqa: E731
    rays = [ray(P.TIPS["khafre"], top[0], 2.6, 26.0), ray(P.TIPS["menkaure"], top[4], 2.4, 30.0), ray(top[4], top[2], 1.6, 14.0),
            ray(top[0], top[3], 1.6, 20.0), ray(top[0], top[1], 1.6, 20.0)]
    move = lambda q: [round(q[0] - P.CENTER[0], 1), round(q[1] - P.CENTER[1], 1), round(q[2], 1)]  # noqa: E731
    halo = lambda at, size, color: {"at": move(at), "size": size, "color": color}  # noqa: E731
    halos = [halo(b["at"], 2.6 * b["width"], "#b48cff") for b in beams] + [halo(q, 24.0, "#a878ff") for q in top]
    halos += [halo((x, y, z + 3.6), 9.0, "#ffa050") for x, y, z in lamps]
    crowd.spots = {"beams": [{**b, "at": move(b["at"])} for b in beams], "halos": halos,
                   "rays": [{**r, "from": move(r["from"]), "to": move(r["to"])} for r in rays]}
    crowd.night = (rays, beams, lamps)
    return crowd


def stamp(crowd):
    """Pone las copias en la escena, para que den sombra y salgan en las fotos."""
    from math import atan2

    import life
    import numpy as np
    from shapes import to_object

    models = {}

    def model(kind):
        if kind not in models:
            ob = to_object(life.MODELS[kind](), kind, "plain", offset=False)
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
    from mathutils import Vector

    az, el, dist, at = VIEWS[view]
    target = Vector((at[0] - P.CENTER[0], at[1] - P.CENTER[1], at[2]))
    from math import cos, sin

    a, e = radians(az), radians(el)
    cam = bpy.data.cameras.new("foto")
    cam.angle = radians(40)
    cam.clip_end = 9000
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


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("version", choices=["measured", "tale"])
    p.add_argument("--view", nargs="*", default=[])
    p.add_argument("--out", default=str(DATA))
    p.add_argument("--width", type=int, default=1200)
    p.add_argument("--samples", type=int, default=48)
    p.add_argument("--bake", action="store_true")
    p.add_argument("--ground", type=int, default=2048)
    p.add_argument("--works", type=int, default=2048)
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
    reset()
    light.engine()
    crowd = measured() if a.version == "measured" else tale()
    models, still, moving = stamp(crowd)
    if a.version == "measured":
        light.day()
    else:
        light.night(*crowd.night)
    if water := bpy.data.objects.get("agua"):
        light.wet(water)
    from collections import Counter

    kinds = Counter(i["kind"] for i in crowd.items) + Counter(m["kind"] for m in crowd.movers)
    tris = {k: sum(len(q.vertices) - 2 for q in m.data.polygons) for k, m in models.items()}
    print("COPIAS", sum(kinds.values()), "TRIÁNGULOS DE COPIAS", sum(tris[k] * n for k, n in kinds.items()), dict(kinds))
    faces = {}
    for o in bpy.data.objects:
        if o.type == "MESH" and o not in still and o not in moving:
            faces[o.name] = sum(len(q.vertices) - 2 for q in o.data.polygons)
    print("TRIÁNGULOS", sum(faces.values()), faces)
    # Las obras llevan su luz en una imagen; el suelo, el corte y el agua van por otro lado.
    fixed = [o for o in bpy.context.scene.objects if o.type == "MESH" and o not in still and o not in moving]
    for o in fixed:
        o["solid"] = not o.material_slots[0].material.name.startswith(("ground", "edge", "water"))
        if not o["solid"]:
            del o["solid"]
    if a.bake:
        import json
        import time

        import bake

        t = time.time()
        scene = json.loads((HERE.parents[1] / "content/escenas/giza.json").read_text())
        pieces = scene["versions"][{"measured": "evidencia", "tale": "alterwelt"}[a.version]]["pieces"]
        supposed = {q["id"] for q in pieces if q["level"] != "comprobado"}
        bake.occlusion(models)
        print("RINCONES", round(time.time() - t))
        light_, starts = bake.lights(crowd, still, moving, supposed, DATA, a.version, (a.ground, a.works), a.samples)
        print("LUZ", round(time.time() - t))
        bake.write(crowd, light_, starts, models, DATA, a.version)
        print("EXPORTADO", round(time.time() - t))
    if a.view and a.version == "tale":
        light.glow(*crowd.night[:2])
    for v in a.view:
        photo(v, Path(a.out) / f"foto-{v}.png", a.width, a.samples)
