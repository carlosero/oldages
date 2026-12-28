"""Levanta las maquetas de la Atlántida.

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P blender/atlantida/build.py -- platon --view llegada --width 900
"""

import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import plan as P  # noqa: E402
import acropolis  # noqa: E402
import barcos  # noqa: E402
import campamento  # noqa: E402
import ciudad  # noqa: E402
import final  # noqa: E402
import isla  # noqa: E402
import precintos  # noqa: E402
import trazado  # noqa: E402
import vida  # noqa: E402
from comun import ground, life, place, run  # noqa: E402
from comun.ground import Relief  # noqa: E402
from comun.scatter import Crowd  # noqa: E402
from piezas import wear  # noqa: E402


def circle(r, n=96):
    return [P.polar(a * 360 / n, r) for a in range(n)]


def hoop(r0, r1, n=360):
    """Anillo como un solo contorno: el de fuera y, por una rendija, el de dentro."""
    outer, inner = circle(r1, n), circle(r0, n)
    return [*outer, outer[0], inner[0], *inner[:0:-1], inner[0]]


def cut(version):
    """En las fotos, el corte del borde usa la imagen de su versión."""
    import bpy

    path = place.DATA / f"edge-{version}.png"
    m = bpy.data.materials.get("edge")
    if not m or not path.exists():
        return
    t = m.node_tree
    tex = t.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(path), check_existing=True)
    t.links.new(tex.outputs[0], next(n for n in t.nodes if n.type == "BSDF_DIFFUSE").inputs[0])


def platon():
    relief = Relief("platon")
    wide = P.BANK[0] + 0.4
    ground.terrain("platon", "anillos", parts={
        "colina": circle((P.SHORES[0] + P.SHORES[1]) / 2),
        "hipodromo": hoop(P.TRACK[0] - wide, P.TRACK[1] + wide),
        "casas": hoop(P.SHORES[5] + 0.5, 3200.0),
    })
    cut("platon")
    ground.water(relief, "mar")
    city = trazado.load(place.DATA)
    w = ciudad.Works()
    ciudad.build(w)
    acropolis.build(w)
    w.build()
    for some in (precintos, barcos, vida):
        some.register()
    for kind in [k for k in life.MODELS if k.startswith(("tree-", "palm-puerto"))]:  # las copas, con hojas
        life.MODELS[kind] = lambda build=life.MODELS[kind]: wear(build(), "hoja", False)
    for kind in [k for k in life.MODELS if k.startswith(("manzana-", "solar-"))]:  # las casas y los edificios de los anillos, con el grano del revoco
        life.MODELS[kind] = lambda build=life.MODELS[kind]: wear(build(), "cal", False)
    life.SKINS.update({"tree": ("hoja", 5.0), "palm": ("hoja", 5.0), "manzana": ("cal", 9.0), "solar": ("cal", 9.0)})
    crowd = Crowd(relief, 100)
    precintos.place(crowd, city)
    vida.fill(crowd, city)
    if "--view" not in sys.argv or os.environ.get("ATL_FINAL"):  # en las fotos de la ciudad en pie estorban
        final.wreck(crowd)
        final.mud()
    return crowd


SEA = os.environ.get("ATL_SEA")  # solo para las fotos: a qué altura está el mar
SPANS = {"campamento": (0, 0.45), "chozas": (0, 0.45), "bellotas": (0, 0.45), "memoria": (0, 0.45), "conchero": (0, 0.3), "pesca": (0, 1.6), "canoas": (0, 1.6),
         "segundo-campamento": (0.55, 1.6), "gente": (0, 2.4), "ultimo-fuego": (1.7, 2.6), "partida": (1.8, 2.9), "barco-de-hoy": (4.7, 5)}


def tide(crowd):
    """Deja en la foto solo lo que habría con el mar a esa altura. En la página lo hace el control."""
    import bpy

    bpy.data.objects["mar"].hide_viewport = False
    if not SEA:
        return crowd

    sea = float(SEA)
    stop = float(np.interp(sea, isla.STOPS + (-61.0, 0.0), range(6)))
    here = lambda piece: SPANS.get(piece, (0, 5))[0] - 1e-6 <= stop <= SPANS.get(piece, (0, 5))[1] + 1e-6  # noqa: E731

    def dry(item):
        how = next((m["SHORE"] for name, m in life.MOTIONS.items() if "SHORE" in m and (item["kind"] == name or item["kind"].startswith(f"{name}-"))), None)
        return not how or float(how.split(",")[0]) <= sea - item["at"][2] <= float(how.split(",")[1])

    crowd.items = [i for i in crowd.items if here(i["piece"]) and dry(i)]
    crowd.movers = [m for m in crowd.movers if here(m["piece"])]
    for name, path in crowd.paths.items():
        path[:, 2] += (sea - P.WATER) * bool(np.allclose(path[:, 2], P.WATER))  # los barcos suben con él
    for ob in list(bpy.context.scene.objects):
        if ob.get("piece") and not here(ob["piece"]):
            bpy.data.objects.remove(ob)
    return crowd


def banco(version):
    """La isla del banco Majuán, igual para las dos versiones."""
    relief = Relief(version)
    ground.terrain(version, "banco")
    cut(version)
    # Mientras se reparten las cosas, el agua no cuenta: lo que está en la orilla pisa el fondo.
    ground.water(relief, "mar", float(SEA) if SEA else None).hide_viewport = True
    isla.sheet(version)
    isla.rocks(isla.Land(version))
    return relief


def evidencia():
    crowd = Crowd(banco("evidencia"), 200)
    isla.register()
    isla.fill(crowd, "evidencia")
    isla.today(crowd)
    return tide(crowd)


def posible():
    relief = banco("posible")
    campamento.works(relief)
    crowd = Crowd(relief, 200)
    isla.register()
    campamento.fill(crowd, isla.fill(crowd, "posible"))
    return tide(crowd)


VIEWS = {
    "llegada": (167, 19.5, 4350, (0, -870, 0)),
    "puente": (165, 16, 620, (1427, -1701, 16)),
    "cocheras": (195, 8, 230, (-503, -1876, 8)),
    "canal": (185, 14, 640, (0, -2720, 0)),
    "puerto": (190, 12, 320, (-120, -2380, 8)),
    "elefantes": (160, 12, 150, (450, -796, 16)),
    "pista": (170, 14, 420, (431, -1608, 13)),
    "ras": (150, 4, 60, (-60, -2470, 9)),
    "colina": (150, 20, 900, (0, 0, 40)),
    "templo": (165, 14, 520, (0, 175, 70)),
    "estatua": (177, 2, 158, (0, 136, 67)),
    "palacio": (205, 18, 330, (-206, 4, 60)),
    "fuentes": (130, 18, 190, (212, 26, 48)),
    "solares": (190, 20, 380, (-144, -817, 22)),
    "guardia": (185, 16, 260, (-159, -1823, 20)),
    "casas": (200, 18, 480, (-900, -2560, 18)),
    "cabo": (22, 16, 150, (1255, -440, -95)),
    "isla": (128, 21, 5100, (-60, -60, -125)),
    "roca": (60, 14, 620, (1040, -845, -82)),
}

if __name__ == "__main__":
    run.run({"platon": platon, "posible": posible, "evidencia": evidencia}, VIEWS)
