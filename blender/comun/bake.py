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
from comun import life, light, place
from comun.shapes import TILES, Part, role, to_object


def structures():
    """Objetos fijos con luz en imagen propia: todo menos suelo, corte y agua."""
    return [o for o in bpy.context.scene.objects if o.type == "MESH" and o.get("solid")]


def size_of(ob):
    """Punto más bajo, más alto y lado más largo de un modelo."""
    c = np.array(ob.bound_box)
    return c[:, 2].min(), c[:, 2].max(), np.ptp(c, axis=0).max()


def unwrap(objects):
    """Reparte todas las caras de las obras en una sola imagen de luz.

    Si una obra ya trae su capa «Light», se respeta su reparto y solo se le busca sitio: una copa o una roca
    llenas de bultos se quedarían, cortadas por ángulos, en miles de trozos que desperdician la imagen.
    """
    ready = [o for o in objects if "Light" in o.data.uv_layers]
    rest = [o for o in objects if o not in ready]
    for o in rest:
        o.data.uv_layers.new(name="Light")
    for o in objects:
        o.data.uv_layers.active = o.data.uv_layers["Light"]

    def edit(some):
        bpy.ops.object.select_all(action="DESELECT")
        for o in some:
            o.select_set(True)
        bpy.context.view_layer.objects.active = some[0]
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")

    if rest:
        edit(rest)
        bpy.ops.uv.smart_project(angle_limit=radians(48), island_margin=0.0, scale_to_bounds=False)
    if ready:
        if rest:
            bpy.ops.object.mode_set(mode="OBJECT")
        edit(objects)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    dense = [o for o in objects if "density" in o]
    if dense:  # las obras que piden más detalle por metro
        bpy.ops.object.mode_set(mode="OBJECT")
        for o in dense:
            uv = np.empty(len(o.data.loops) * 2, np.float32)
            o.data.uv_layers["Light"].data.foreach_get("uv", uv)
            o.data.uv_layers["Light"].data.foreach_set("uv", uv * o["density"])
            del o["density"]
        bpy.ops.object.mode_set(mode="EDIT")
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
    part, uv, s = Part(), [], getattr(P, "PROBE_HALF", 0.12)
    for i, (x, y, z) in enumerate(points):
        part.add([(x - s, y - s, z), (x + s, y - s, z), (x + s, y + s, z), (x - s, y + s, z)], [(0, 1, 2, 3)])
        c, r = i % n, i // n
        uv += [(c / n, r / n), ((c + 1) / n, r / n), ((c + 1) / n, (r + 1) / n), (c / n, (r + 1) / n)]
    ob = to_object(part, name, "probe", uv=np.array(uv))
    ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = ob.visible_camera = False
    return ob, n


def corners(ob):
    """A cuántos metros se oscurecen los rincones de un modelo: 1,6 en lo pequeño y más en lo grande."""
    long = size_of(ob)[2]
    return life.REACH.get(ob["model"], 1.6 if long < 35 else 7.0 if long < 200 else long * 0.04)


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
    for reach in sorted({corners(ob) for ob in models.values()}):
        group = [ob for ob in models.values() if corners(ob) == reach]
        gap = max(120 if reach < 7 else 260, max(size_of(ob)[2] for ob in group) * 1.2 + 2 * reach)
        for i, ob in enumerate(group):
            ao = ob.data.color_attributes.new("AO", "BYTE_COLOR", "CORNER")
            ob.data.color_attributes.active_color = ao
            # Lo que flota se sube, para que la tabla no le haga sombra.
            low, high, _ = size_of(ob)
            flies = low < -0.4 * (high - low)
            ob.location = ((i % 8) * gap - 4 * gap, (i // 8) * gap - 300, max(90, 2 * reach - low) if flies else 0)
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


def even(light, items, models):
    """Lo que mide más de ocho metros no se queda a oscuras entero porque una sombra pequeña caiga justo en su sonda."""
    kinds = {}
    for i, item in enumerate(items):
        kinds.setdefault(str(item["kind"]), []).append(i)
    for kind, mine in kinds.items():
        if len(mine) > 4 and size_of(models[kind])[2] > 8:
            usual = np.median(light[mine], axis=0)
            light[[i for i in mine if light[i].mean() < 0.7 * usual.mean()]] = 0.85 * usual
    return light


def height_of(item, models):
    """A qué altura sobre su pie se mide la luz de una copia: justo por encima de ella."""
    size = item["scale"] if np.isscalar(item["scale"]) else item["scale"][2]
    kind, extra = str(item["kind"]), 0.0
    family = kind.split("-")[0]
    if kind in life.PROBE:
        high = life.PROBE[kind]
    elif family in life.PROBE:
        high, extra = life.PROBE[family], 0.6 if "carry" in kind else 0.0
    else:
        high = size_of(models[kind])[1] + 0.3
    return high * size + item.get("lift", 0.0) + extra


def lights(crowd, still, moving, models, supposed, out, version, sizes, samples):
    """Las dos luces: A con todo y B solo con lo comprobado."""
    # Lo que aparece más tarde dejaría su sombra en el suelo cuando todavía no está.
    later = place.later(version)
    moving = moving + [o for o in still if o["piece"] in later]
    scene = bpy.context.scene
    scene.cycles.samples = samples
    solid = structures()
    if solid:
        unwrap(solid)
    soil = [o for o in scene.objects if role(o) == "ground"]
    points = [tuple(np.add(i["at"], i.get("probe") or (0, 0, height_of(i, models)))) for i in crowd.items]
    starts = {}
    for name, path in crowd.paths.items():
        starts[name] = len(points)
        points += [(x, y, z + crowd.above[name]) for x, y, z in path]
    probe, n = probes(points) if points else (None, 0)
    for o in moving + [o for o in scene.objects if role(o) in ("edge", "water", "water-edge")]:
        o.hide_render = True
    result = {}
    for tag in "ab":
        if tag == "b":
            for o in scene.objects:
                if o.get("piece") in supposed:
                    o.hide_render = True
        if probe:
            probe.hide_render = True
        g, w = ([o for o in some if tag == "a" or o.get("piece") not in supposed] for some in (soil, solid))
        for o in g or soil:  # si todo el suelo es supuesto, se alumbra igual: es donde se apoya lo demás
            o.hide_render = False
        for part, some, size, layer, margin in (("ground", g or soil, sizes[0], "Tile", 3), ("works", w, sizes[1], "Light", 4)):
            path = out / f"light-{version}-{part}-{tag}.npy"
            path.unlink(missing_ok=True)
            if some:
                np.save(path, pixels(bake(some, (size,) * 2, f"{part}-{tag}", layer, margin)))
        if probe:
            probe.hide_render = False
            q = bake([probe], (n, n), f"copias-{tag}", "Tile", 0)
            # La primera fila de la imagen es la de arriba, y las sondas se contaron desde abajo.
            result[tag] = even(brighten(pixels(q)[::-1].reshape(-1, 3)[:len(points)], np.array(points)), crowd.items, models)
        else:
            result[tag] = np.zeros((0, 3))
    for o in scene.objects:
        o.hide_render = False
    if probe:
        bpy.data.objects.remove(probe)
    return result, starts


def whole(x):
    return int(x) if float(x).is_integer() else float(x)


def about(crowd, version):
    """Lo que la página necesita saber de esta versión, además de las copias."""
    used = {str(q["kind"]) for q in crowd.items + crowd.movers}
    stones = {o.material_slots[0].material.name for o in structures()}
    ring = lambda points: [[round(x - P.CENTER[0], 1), round(y - P.CENTER[1], 1)] for x, y in points]  # noqa: E731
    zones = {name: [ring(r) for r in rings] for name, rings in place.zones(version).items()}
    data = {
        # Medida del disco, en metros: lado de las imágenes del suelo, medio lado de las alturas y radio.
        "stage": {"side": whole(2 * P.HALF), "half": whole(P.HALF), "radius": whole(P.RADIUS)},
        "mood": light.mood(),
        "motions": {name: how for name, how in life.MOTIONS.items() if any(k == name or k.startswith(f"{name}-") for k in used)},
        "stones": sorted(stones & set(TILES)),
        "spots": crowd.spots,
        # Partes del agua que son otra pieza: al tocarlas se lee esa y no la del agua.
        "zones": {name: rings if len(rings) > 1 else rings[0] for name, rings in zones.items()},
    }
    if getattr(P, "GRAIN", None):
        data["stage"]["grain"] = P.GRAIN
    if getattr(P, "COVER", None):  # piezas que esconden el terreno, como una selva cerrada
        data["stage"]["cover"] = P.COVER
    if getattr(P, "GREEN", None):
        data["green"] = P.GREEN
    skins = {name: list(how) for name, how in life.SKINS.items() if any(k == name or k.startswith(f"{name}-") for k in used)}
    if skins:
        data["skins"] = skins
    if getattr(P, "METALS", None):  # qué imágenes de piedra son metal y con qué aspereza: {"bronze": 0.35}
        data["metals"] = {name: rough for name, rough in P.METALS.items() if name in stones}
    return data


def write(crowd, light, starts, models, out, version):
    """Modelos en glTF y, aparte, la lista de copias y recorridos."""
    scene = bpy.context.scene
    keep = [o for o in scene.objects if o.get("solid") or role(o) in ("ground", "edge", "water", "water-edge")]
    bpy.ops.object.select_all(action="DESELECT")
    for o in keep:
        o.select_set(True)
    for ob in models.values():
        scene.collection.objects.link(ob)
        ob.select_set(True)
    bpy.context.view_layer.objects.active = keep[0]
    bpy.ops.export_scene.gltf(filepath=str(out / f"{version}-raw.glb"), export_format="GLB", use_selection=True, export_extras=True,
                              export_image_format="NONE", export_vertex_color="ACTIVE", export_all_vertex_colors=False,
                              export_normals=True, export_apply=False, export_animations=False, export_yup=True)
    save(crowd, version, out, lambda k: (light["a"][k], light["b"][k]), lambda name, k: (light["a"][starts[name] + k], light["b"][starts[name] + k]))


def save(crowd, version, out, item_light, path_light):
    """Escribe el `raw.json`. Las dos funciones dan la luz de cada copia y de cada punto de un recorrido."""
    r = lambda a, k=3: [round(float(x), k) for x in a]  # noqa: E731
    fine = 2 if P.RADIUS < 150 else 0  # en los discos pequeños hay animales de milímetros: dos decimales más
    items, paths = [], {}
    for k, i in enumerate(crowd.items):
        a, b = item_light(k)
        items.append({"kind": str(i["kind"]), "piece": i["piece"], "at": r((i["at"][0] - P.CENTER[0], i["at"][1] - P.CENTER[1], i["at"][2]), 3 + fine),
                      "turn": round(float(i["turn"]) % 360, 1), "scale": r([i["scale"]] * 3 if np.isscalar(i["scale"]) else i["scale"], 3 + fine),
                      "tint": round(float(i["tint"]), 2), "a": r(a), "b": r(b)})
    for name, p in crowd.paths.items():
        both = [path_light(name, k) for k in range(len(p))]
        paths[name] = {"points": [r((x - P.CENTER[0], y - P.CENTER[1], z), 5 if fine else 2) for x, y, z in p], "a": [r(a) for a, _ in both], "b": [r(b) for _, b in both]}
    movers = [{**{k: (str(v) if k == "kind" else v) for k, v in m.items() if k in ("kind", "path", "piece")},
               **{k: round(float(m[k]), 3 + fine) for k in ("start", "side", "speed", "phase", "tint")}} for m in crowd.movers]
    data = {"items": items, "paths": paths, "movers": movers, **about(crowd, version)}
    (out / f"{version}-raw.json").write_text(json.dumps(data))


def refresh(crowd, version, source, out):
    """Reescribe el `raw.json` sin calcular la luz otra vez: vale si no cambió ninguna copia ni recorrido."""
    old = json.loads((source / f"{version}-raw.json").read_text())
    items, paths = old["items"], old["paths"]
    same = len(items) == len(crowd.items) and list(paths) == list(crowd.paths) and all(len(paths[n]["points"]) == len(p) for n, p in crowd.paths.items())
    for was, now in zip(items, crowd.items if same else ()):
        spot = (now["at"][0] - P.CENTER[0], now["at"][1] - P.CENTER[1], now["at"][2])
        same &= was["kind"] == str(now["kind"]) and np.abs(np.subtract(was["at"], spot)).max() < 0.01
    if not same:
        raise SystemExit("Las copias o los recorridos ya no son los mismos: hay que calcular la luz con --bake")
    save(crowd, version, out, lambda k: (items[k]["a"], items[k]["b"]), lambda name, k: (paths[name]["a"][k], paths[name]["b"][k]))
