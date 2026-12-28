"""Motor de Blender y luz de una maqueta. El sol está en `P.LIGHT`, y puede ser otro en cada versión.

De esos mismos números sale `mood`, que es lo que la página usa para el agua, el corte y lo que se mueve.
"""

from math import pi, radians

import bpy

import plan as P
from comun.shapes import to_object


def engine():
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type != "CPU"
    s.cycles.device = "GPU"
    s.cycles.max_bounces = 4
    s.cycles.diffuse_bounces = 3


def world(color, strength):
    w = bpy.data.worlds.get("Cielo") or bpy.data.worlds.new("Cielo")
    bpy.context.scene.world = w
    w.use_nodes = True
    n = w.node_tree.nodes
    bg = n.get("Background") or n.new("ShaderNodeBackground")
    out = n.get("World Output") or n.new("ShaderNodeOutputWorld")
    w.node_tree.links.new(bg.outputs[0], out.inputs[0])
    bg.inputs[0].default_value = (*color, 1)
    bg.inputs[1].default_value = strength


def sun(azimuth, height, color, strength, angle):
    lamp = bpy.data.lights.new("Sol", "SUN")
    lamp.energy, lamp.color, lamp.angle = strength, color, radians(angle)
    ob = bpy.data.objects.new("Sol", lamp)
    ob.rotation_euler = (radians(90 - height), 0, radians(180 - azimuth))
    bpy.context.scene.collection.objects.link(ob)
    return ob


def shine():
    """Pone el cielo y el sol, o la luna, de la versión que se está montando."""
    m = P.LIGHT
    world(m["sky"], m["glow"])
    return sun(m["azimuth"], m["height"], m["sun"], m["power"], m["disc"])


def mood():
    """La misma luz, como la lee la página: lo que llega del sol y del cielo a una cara que los mira de frente."""
    m = P.LIGHT
    arrives = [c * m["power"] / pi for c in m["sun"]]
    r = lambda a: [round(float(c), 3) for c in a]  # noqa: E731
    out = {"azimuth": m["azimuth"], "height": m["height"], "sun": r(arrives), "sky": r(c * m["glow"] for c in m["sky"]),
           "spark": r(m.get("spark", [9 * c for c in arrives]))}
    if "water" in m:  # colores (shallow, deep) y medidas (clear, rough, waves, foam)
        out["water"] = {k: r(c) if hasattr(c, "__len__") else c for k, c in m["water"].items()}
    if "air" in m:  # el cielo que se ve al bajar: colores (zenith, horizon), metros de bruma (haze) y estrellas (stars)
        out["air"] = {k: r(c) if hasattr(c, "__len__") else c for k, c in m["air"].items()}
    return out


def bulb(at, power, color, size, piece):
    """Foco redondo. Lleva el nombre de su pieza para apagarse con ella al separar lo supuesto."""
    lamp = bpy.data.lights.new("Foco", "POINT")
    lamp.energy, lamp.color, lamp.shadow_soft_size = power, color, size
    ob = bpy.data.objects.new("Foco", lamp)
    ob.location = (at[0] - P.CENTER[0], at[1] - P.CENTER[1], at[2])
    ob["piece"] = piece
    bpy.context.scene.collection.objects.link(ob)
    return ob


def wet(ob):
    """Agua de prueba para las fotos. La de la página la dibuja Three.js."""
    color = P.LIGHT.get("water", {}).get("deep", (0.045, 0.075, 0.062))
    m = ob.data.materials[0]
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out, bsdf = t.nodes.new("ShaderNodeOutputMaterial"), t.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = 0.12
    t.links.new(bsdf.outputs[0], out.inputs[0])


def veil(part, piece, name="sombra"):
    """Bulto que solo da sombra, para una nube o una columna de ceniza: ni se exporta ni sale en las fotos."""
    ob = to_object(part, name, "veil", piece)
    ob.visible_camera = ob.visible_diffuse = ob.visible_glossy = False
    ob.hide_viewport = True  # así las copias no se apoyan en él; la luz sí lo cuenta
    return ob
