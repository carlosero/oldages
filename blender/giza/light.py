"""Luz de la maqueta: el sol de media tarde de «Lo medido» y la noche de «Alterwelt»."""

from math import radians

import bpy
import numpy as np

import plan as P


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


def day():
    world((0.50, 0.66, 1.0), 0.30)
    sun(P.SUN_AZIMUTH, P.SUN_HEIGHT, (1.0, 0.90, 0.74), 3.1, 0.9)


def bulb(at, power, color, size, piece):
    """Foco redondo. Lleva el nombre de su pieza para apagarse con ella al separar lo supuesto."""
    lamp = bpy.data.lights.new("Foco", "POINT")
    lamp.energy, lamp.color, lamp.shadow_soft_size = power, color, size
    ob = bpy.data.objects.new("Foco", lamp)
    ob.location = (at[0] - P.CENTER[0], at[1] - P.CENTER[1], at[2])
    ob["piece"] = piece
    bpy.context.scene.collection.objects.link(ob)
    return ob


VIOLET, WARM = (0.36, 0.28, 1.0), (1.0, 0.60, 0.27)


def night(rays, beams, lamps):
    """Noche de luna, con las puntas, los rayos, los obeliscos y la ciudad encendidos."""
    world((0.36, 0.52, 1.0), 0.20)
    sun(P.MOON_AZIMUTH, P.MOON_HEIGHT, (0.46, 0.66, 1.0), 1.30, 1.2)
    for b in beams:
        x, y, z = b["at"]
        for up, share in ((9, 1.0), (60, 0.8), (150, 0.6)):
            bulb((x, y, z + up), 4.4e5 * share * b["width"] / 28, VIOLET, 7, "luz")
    for r in rays:
        a, b = np.array(r["from"]), np.array(r["to"])
        # Un foco cada 60 metros: más separados dejarían charcos de luz.
        n = max(3, int(np.linalg.norm(b - a) / 60))
        for t in (np.arange(n) + 0.5) / n:
            x, y, z = a + (b - a) * t
            bulb((x, y, z + r["bow"] * 4 * t * (1 - t)), 1.1e4 * r["width"], VIOLET, 8, "luz")
    for x, y in P.OBELISKS:
        bulb((x, y, P.OBELISK_TOP + 17.5), 6.0e4, VIOLET, 3, "obeliscos")
    for x, y, z in lamps:
        bulb((x, y, z + 5.0), 5.2e3, WARM, 1.0, "casas")


def glow(rays, beams):
    """Columnas y rayos de mentira para las fotos de prueba. Los de la página los dibuja Three.js."""
    from shapes import Part, glowing, to_object

    part = Part()
    for b in beams:
        x, y, z = b["at"]
        part.tube([(x, y, z), (x, y, z + b["height"])], b["width"] * 0.08, 10, glowing(214, 190, 255))
    for r in rays:
        a, b = np.array(r["from"]), np.array(r["to"])
        line = [a + (b - a) * t + np.array([0, 0, r["bow"] * 4 * t * (1 - t)]) for t in np.linspace(0, 1, 24)]
        part.tube(line, r["width"] * 0.55, 6, glowing(190, 130, 255))
    ob = to_object(part, "resplandor", "plain")
    ob.visible_diffuse = ob.visible_shadow = False


def wet(ob):
    """Agua de prueba para las fotos. La de la página la dibuja Three.js."""
    m = ob.data.materials[0]
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out, bsdf = t.nodes.new("ShaderNodeOutputMaterial"), t.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.045, 0.075, 0.062, 1)
    bsdf.inputs["Roughness"].default_value = 0.12
    t.links.new(bsdf.outputs[0], out.inputs[0])
