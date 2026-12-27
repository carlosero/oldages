"""Calcula la luz y exporta los modelos.

glTF no tiene un sitio propio para la luz ya calculada, así que viaja en imágenes aparte:

- El suelo usa una imagen vista desde arriba, con las mismas coordenadas que su color.
- Las obras comparten otra, repartida en una segunda capa de coordenadas (TEXCOORD_1).
- Las copias pequeñas llevan un solo color de luz cada una, medido en su sitio.

Todo se calcula dos veces: con la escena entera y solo con lo comprobado. Así, cuando se separa
lo supuesto, también se va su sombra.
"""

import json
from math import radians

import bpy
import numpy as np

import plan as P
from shapes import Part, to_object

# Altura a la que se mide la luz de cada copia, para que no se haga sombra a sí misma.
PROBE = {"man": 2.1, "woman": 2.2, "palm": 14.0, "tree": 7.5, "papyrus": 4.6, "boat": 5.4, "skiff": 2.4, "block": 1.4, "awning": 2.9,
         "jars": 1.0, "timber": 0.7, "sleeper": 0.4, "donkey": 1.9, "cow": 1.9, "sheep": 1.2, "goat": 1.3, "robe": 2.1, "slab": 3.5, "fork": 7.8}
# Modelos grandes: sus rincones se oscurecen a varios metros de distancia.
LARGE = {"ship", "airship", "airship-tip", "sphinx", "obelisk"}


def structures():
    """Objetos fijos con luz en imagen propia: todo menos suelo, corte y agua."""
    return [o for o in bpy.context.scene.objects if o.type == "MESH" and o.get("solid")]


def unwrap(objects):
    """Reparte todas las caras de las obras en una sola imagen de luz."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        layer = o.data.uv_layers.new(name="Light")
        o.data.uv_layers.active = layer
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=radians(48), island_margin=0.0, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=0.0011, shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")


def target(objects, image):
    """Pone la imagen de destino en los materiales de esos objetos."""
    for m in {s.material for o in objects for s in o.material_slots}:
        t = m.node_tree
        n = t.nodes.get("Destino") or t.nodes.new("ShaderNodeTexImage")
        n.name, n.image = "Destino", image
        for x in t.nodes:
            x.select = False
        n.select = True
        t.nodes.active = n


def bake(objects, size, name, layer, margin, clear=True, image=None):
    image = image or bpy.data.images.new(name, *size, float_buffer=True, alpha=False, is_data=True)
    target(objects, image)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=margin, margin_type="EXTEND",
                        use_clear=clear, uv_layer=layer, target="IMAGE_TEXTURES")
    return image


def pixels(image):
    """Imagen a numpy, con la primera fila arriba."""
    w, h = image.size
    a = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(a)
    return a.reshape(h, w, 4)[::-1, :, :3].copy()


def probes(points, name="sondas"):
    """Un cuadradito mirando arriba en cada punto: su único píxel mide la luz que llega."""
    n = int(np.ceil(np.sqrt(len(points))))
    part, uv, s = Part(), [], 0.12
    for i, (x, y, z) in enumerate(points):
        part.add([(x - s, y - s, z), (x + s, y - s, z), (x + s, y + s, z), (x - s, y + s, z)], [(0, 1, 2, 3)])
        c, r = i % n, i // n
        uv += [(c / n, r / n), ((c + 1) / n, r / n), ((c + 1) / n, (r + 1) / n), (c / n, (r + 1) / n)]
    ob = to_object(part, name, "probe", uv=np.array(uv))
    ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = ob.visible_camera = False
    return ob, n


def occlusion(models):
    """Oscurece los rincones de los modelos que se repiten, y lo guarda en el color de sus caras."""
    scene = bpy.context.scene
    hidden = [o for o in scene.objects if not o.hide_render]
    for o in hidden:
        o.hide_render = True
    floor = Part().box((0, 0, -0.06), (9000, 9000, 0.05))
    ground = to_object(floor, "tabla", "probe", offset=False)
    samples, scene.cycles.samples = scene.cycles.samples, 96
    made = []
    for large, gap, reach in ((False, 120, 1.6), (True, 260, 7.0)):
        group = [ob for kind, ob in models.items() if (kind in LARGE) == large]
        if not group:
            continue
        for i, ob in enumerate(group):
            ao = ob.data.color_attributes.new("AO", "BYTE_COLOR", "CORNER")
            ob.data.color_attributes.active_color = ao
            # Lo que flota se sube, para que la tabla no le haga sombra.
            ob.location = ((i % 8) * gap - 4 * gap, (i // 8) * gap - 300, 90 if "airship" in ob.name else 0)
            scene.collection.objects.link(ob)
        scene.world.light_settings.distance = reach
        bpy.ops.object.select_all(action="DESELECT")
        for ob in group:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = group[0]
        bpy.ops.object.bake(type="AO", target="VERTEX_COLORS")
        made += group
        for ob in group:
            scene.collection.objects.unlink(ob)
    scene.cycles.samples = samples
    for ob in made:
        m = ob.data
        n = len(m.loops) * 4
        a, c = np.empty(n, np.float32), np.empty(n, np.float32)
        m.color_attributes["AO"].data.foreach_get("color", a)
        m.color_attributes["Color"].data.foreach_get("color", c)
        shade = 0.30 + 0.70 * np.clip(a.reshape(-1, 4)[:, :3].mean(1), 0, 1) ** 0.9
        c = c.reshape(-1, 4)
        # Lo que tiene luz propia no se oscurece.
        c[:, :3] *= np.where(c[:, 3] > 0.5, shade, 1.0)[:, None]
        m.color_attributes["Color"].data.foreach_set("color", c.ravel())
        m.color_attributes.remove(m.color_attributes["AO"])
        m.color_attributes.active_color = m.color_attributes["Color"]
        ob.location = (0, 0, 0)
    bpy.data.objects.remove(ground)
    for o in hidden:
        o.hide_render = False


def brighten(light, points):
    """Una sonda que cayó dentro de otra cosa sale negra: toma la luz de la vecina más cercana."""
    dark = light.mean(1) < 0.03
    good = np.nonzero(~dark)[0]
    for i in np.nonzero(dark)[0]:
        if len(good):
            light[i] = light[good[np.argmin(((points[good] - points[i]) ** 2).sum(1))]]
    return light


def height_of(item):
    size = item["scale"] if np.isscalar(item["scale"]) else item["scale"][2]
    extra = 0.6 if "carry" in item["kind"] else 0.0
    return PROBE.get(item["kind"].split("-")[0], 2.0) * size + item.get("lift", 0.0) + extra


def lights(crowd, still, moving, supposed, out, version, sizes, samples):
    """Las dos luces: A con todo y B solo con lo comprobado."""
    scene = bpy.context.scene
    scene.cycles.samples = samples
    solid = structures()
    unwrap(solid)
    soil = [o for o in scene.objects if o.type == "MESH" and o.material_slots and o.material_slots[0].material.name.startswith("ground")]
    soil.sort(key=lambda o: o.name != "meseta")
    points = [tuple(np.add(i["at"], i.get("probe") or (0, 0, height_of(i)))) for i in crowd.items]
    starts = {}
    for name, path in crowd.paths.items():
        starts[name] = len(points)
        points += [(x, y, z + 2.2) for x, y, z in path]
    probe, n = probes(points)
    for o in moving + soil[1:] + [o for o in scene.objects if o.name in ("agua", "canto-agua", "corte")]:
        o.hide_render = True
    result = {}
    for tag in "ab":
        if tag == "b":
            for o in scene.objects:
                if o.get("piece") in supposed:
                    o.hide_render = True
        probe.hide_render = True
        shown = [o for o in solid if tag == "a" or o.get("piece") not in supposed]
        # Las franjas que tapan la unión con la cantera usan la luz del suelo de al lado.
        g = bake(soil[:1], (sizes[0],) * 2, f"suelo-{tag}", "Tile", 3)
        w = bake(shown, (sizes[1],) * 2, f"obras-{tag}", "Light", 4) if shown else None
        probe.hide_render = False
        q = bake([probe], (n, n), f"copias-{tag}", "Tile", 0)
        np.save(out / f"light-{version}-ground-{tag}.npy", pixels(g))
        if w:
            np.save(out / f"light-{version}-works-{tag}.npy", pixels(w))
        # La primera fila de la imagen es la de arriba, y las sondas se contaron desde abajo.
        result[tag] = brighten(pixels(q)[::-1].reshape(-1, 3)[:len(points)], np.array(points))
    for o in scene.objects:
        o.hide_render = False
    bpy.data.objects.remove(probe)
    return result, starts


def write(crowd, light, starts, models, out, version):
    """Modelos en glTF y, aparte, la lista de copias y recorridos."""
    scene = bpy.context.scene
    keep = [o for o in scene.objects if o.get("solid") or o.name in ("meseta", "corte", "agua", "canto-agua")]
    bpy.ops.object.select_all(action="DESELECT")
    for o in keep:
        o.select_set(True)
    for kind, ob in models.items():
        scene.collection.objects.link(ob)
        ob["model"] = kind
        ob.select_set(True)
    bpy.context.view_layer.objects.active = keep[0]
    bpy.ops.export_scene.gltf(filepath=str(out / f"{version}-raw.glb"), export_format="GLB", use_selection=True, export_extras=True,
                              export_image_format="NONE", export_vertex_color="ACTIVE", export_all_vertex_colors=False,
                              export_normals=True, export_apply=False, export_animations=False, export_yup=True)
    n = len(crowd.items)
    r = lambda a, k=3: [round(float(x), k) for x in a]  # noqa: E731
    data = {
        "items": [{"kind": str(i["kind"]), "piece": i["piece"], "at": r((i["at"][0] - P.CENTER[0], i["at"][1] - P.CENTER[1], i["at"][2])),
                   "turn": round(float(i["turn"]) % 360, 1), "scale": r([i["scale"]] * 3 if np.isscalar(i["scale"]) else i["scale"]),
                   "tint": round(float(i["tint"]), 2), "a": r(light["a"][k]), "b": r(light["b"][k])} for k, i in enumerate(crowd.items)],
        "paths": {name: {"points": [r((x - P.CENTER[0], y - P.CENTER[1], z), 2) for x, y, z in p],
                         "a": [r(c) for c in light["a"][starts[name]:starts[name] + len(p)]],
                         "b": [r(c) for c in light["b"][starts[name]:starts[name] + len(p)]]} for name, p in crowd.paths.items()},
        "movers": [{**{k: (str(v) if k == "kind" else v) for k, v in m.items() if k in ("kind", "path", "piece")},
                    **{k: round(float(m[k]), 3) for k in ("start", "side", "speed", "phase", "tint")}} for m in crowd.movers],
        "spots": getattr(crowd, "spots", {}),
        # Partes del agua que son un dibujo supuesto: al tocarlas se lee «canal» y no «agua».
        "zones": {name: [r((x - P.CENTER[0], y - P.CENTER[1]), 1) for x, y in ring] for name, ring in (("canal", P.CANAL), ("marina", P.MARINA))},
    }
    assert len(data["items"]) == n
    (out / f"{version}-raw.json").write_text(json.dumps(data))
