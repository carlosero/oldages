"""Quita triángulos a una malla sin que cambie su forma. Lo llama `forma.py`; corre dentro de Blender, sin ventana.

    Blender -b --factory-startup -P blender/arbol/aligerar.py -- entrada.npz salida.npz triángulos
"""

import sys

import bpy
import numpy as np

source, target, wanted = sys.argv[sys.argv.index("--") + 1:]
d = np.load(source)
v, f = d["v"], d["f"]
mesh = bpy.data.meshes.new("malla")
mesh.vertices.add(len(v))
mesh.vertices.foreach_set("co", v.astype(np.float32).ravel())
mesh.loops.add(3 * len(f))
mesh.loops.foreach_set("vertex_index", f.astype(np.int32).ravel())
mesh.polygons.add(len(f))
mesh.polygons.foreach_set("loop_start", np.arange(len(f), dtype=np.int32) * 3)
mesh.update()
mesh.validate()
ob = bpy.data.objects.new("malla", mesh)
bpy.context.scene.collection.objects.link(ob)
bpy.context.view_layer.objects.active = ob
less = ob.modifiers.new("menos", "DECIMATE")
less.ratio, less.use_collapse_triangulate = min(1.0, float(wanted) / len(f)), True
bpy.ops.object.modifier_apply(modifier="menos")
mesh = ob.data
a, b = np.empty(3 * len(mesh.vertices), np.float32), np.empty(len(mesh.loops), np.int32)
mesh.vertices.foreach_get("co", a)
mesh.loops.foreach_get("vertex_index", b)
if len(mesh.loops) != 3 * len(mesh.polygons):
    raise SystemExit("quedaron caras que no son triángulos")
np.savez(target, v=a.reshape(-1, 3), f=b.reshape(-1, 3))
print("ALIGERADA", len(f), "->", len(mesh.polygons))
