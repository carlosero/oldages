"""El Roraima y su árbol: monta la versión `pemon`."""

import bpy
import numpy as np

import mallas
import plan as P
from comun.ground import Relief, planar
from comun.life import SKINS
from comun.place import DATA
from comun.scatter import Crowd
from comun.shapes import Part, to_object
from life import CRAGS, CROWNS, GROVES, SIDES
from relato import spot, tell


# Archivo, imagen, pieza y cuánto detalle de luz recibe por metro. A la copa le basta poco: la tapan los árboles.
WORKS = [
    ("tronco", "corteza", "arbol", 1.0),
    ("ramas", "corteza", "arbol", 1.0),
    ("copa", "follaje", "arbol", 0.5),
    ("raices", "corteza", "arbol", 1.0),
    ("tajo", "madera", "corte", 2.2),
    ("hueco-labio", "corteza", "akuli", 2.2),
    ("hueco-cueva", "madera", "akuli", 2.2),
    ("bejucos", "corteza", "bejucos", 1.0),
    ("selva", "follaje", "selva", 0.4),
    ("pared-roraima", "rock", "roraima", 1.6),
    ("pared-kukenan", "rock", "kukenan", 1.6),
    ("pared-roraiminha", "rock", "roraiminha", 1.6),
    ("corte-arenisca", "rock", "arenisca", 1.0),
    ("corte-ceniza", "rock", "ceniza", 0.6),
]


def soil():
    """El suelo sin selva, ya recortado en disco."""
    d = np.load(DATA / "sabana.npz")
    to_object(Part().add(d["v"], d["f"]), "sabana", "ground-pemon", "sabana", smooth=True, uv=planar(d["v"][d["f"].ravel()]))


def canopy(crowd):
    """Los árboles sueltos que cubren la copa."""
    d = np.load(DATA / "arboles.npz")
    rng = np.random.default_rng(3)
    kinds = np.digitize(d["tone"], [0.30, 0.52, 0.72, 0.93])
    kinds = np.array([3, 0, 1, 2, 4])[kinds]  # del más oscuro al de hoja nueva
    for at, size, side, k, tone, way in zip(d["at"], d["size"], d["side"], kinds, d["tone"], d["way"]):
        tall = size * rng.uniform(0.85, 1.25)
        # La luz se mide por fuera de la copa: pegada al árbol, la sombra del vecino lo dejaría negro entero.
        probe = tuple(way * size * 1.1 + np.array([0, 0, 0.7 * size]))
        crowd.put((SIDES if side else CROWNS)[k], at[0], at[1], piece="arbol", scale=(size, size, tall), z=at[2], tint=0.82 + 0.36 * tone * rng.uniform(0.8, 1.2), probe=probe)


def jungle(crowd):
    """Árboles sueltos de la selva de verdad: los de la orilla, los de las quebradas y unos cuantos que asoman."""
    d = np.load(DATA / "matas.npz")
    rng = np.random.default_rng(4)
    kinds = np.digitize(d["tone"], [0.25, 0.5, 0.8])
    for at, size, k, tone in zip(d["at"], d["size"], kinds, d["tone"]):
        crowd.put(GROVES[k], at[0], at[1], piece="selva", scale=(size, size, size * rng.uniform(0.85, 1.2)), z=at[2], tint=0.66 + 0.30 * tone, probe=(0, 0, 1.7 * size))


def morichales(crowd):
    """Palmas moriche en las quebradas bajas de la sabana del sur, donde el suelo está siempre mojado."""
    d = np.load(DATA / "matas.npz")
    g = np.load(DATA / "relief-pemon.npz")
    side = g["forest"].shape[0]
    cell = lambda x, y: (int((P.HALF - y) / (2 * P.HALF) * (side - 1)), int((x + P.HALF) / (2 * P.HALF) * (side - 1)))  # noqa: E731
    rng = np.random.default_rng(5)
    low = d["at"][(d["at"][:, 1] < -3600) & (d["at"][:, 2] < 1720)]
    done = []
    for k in rng.permutation(len(low)):
        x, y = low[k][:2] + rng.normal(0, 24, 2)
        if len(done) >= 150:
            break
        if np.hypot(x, y) > P.RADIUS - 60 or g["forest"][cell(x, y)] > 0.5 or any(np.hypot(x - a, y - b) < 26 for a, b in done):
            continue
        done.append((x, y))
        crowd.put(f"palm-moriche-{rng.integers(2)}", x, y, None, "sabana", rng.uniform(0.9, 1.25), float(crowd.relief.height(x, y)), rng.uniform(0.9, 1.1))
    return len(done)


def crags(crowd, many=360):
    """Peñascos en las dos cimas de roca: losas grandes, y otras más pequeñas alrededor. Casi todos los tapa el árbol: se ven al separar."""
    g = np.load(DATA / "relief-pemon.npz")
    rng = np.random.default_rng(31)
    side = g["in_roraima"].shape[0]
    inside = lambda name, x, y: float(g[f"in_{name}"][int((P.HALF - y) / (2 * P.HALF) * (side - 1)), int((x + P.HALF) / (2 * P.HALF) * (side - 1))])  # noqa: E731
    clear = [(*spot(u, w), far) for u, w, far in ((-1120, 215, 330), (1262, 190, 330), (330, 250, 260), (655, 330, 300), (60, 560, 260), (905, 770, 420), (-600, 120, 420))]
    done = []

    def lay(x, y, size):
        name = "roraima" if x > -4300 else "kukenan"
        if np.hypot(x, y) > P.RADIUS - 60 - size or inside(name, x, y) < 45 + 0.6 * size or any(np.hypot(x - a, y - b) < far for a, b, far in clear):
            return False
        if any((x - q[0]) ** 2 + (y - q[1]) ** 2 < (0.36 * (size + q[2])) ** 2 for q in done):
            return False
        done.append((x, y, size))
        crowd.put(CRAGS[rng.integers(3)], x, y, None, "cima" if name == "roraima" else "kukenan", (size, size, size * rng.uniform(0.7, 1.5)), float(crowd.relief.height(x, y)), rng.uniform(0.82, 1.12))
        return True

    while len(done) < many:
        x, y = rng.uniform(-P.RADIUS, P.RADIUS, 2)
        size = float(np.clip(rng.lognormal(4.8, 0.40), 60, 270))
        if not lay(x, y, size):
            continue
        for _ in range(rng.integers(2, 9)):  # las pequeñas, a su lado
            turn, away = rng.uniform(0, 2 * np.pi), size * rng.uniform(0.6, 1.9)
            lay(x + away * np.cos(turn), y + away * np.sin(turn), float(np.clip(size * rng.uniform(0.18, 0.55), 22, 130)))


def waterfalls(crowd):
    """Cascadas de verdad: caen donde el borde de la cima es más bajo, que es por donde desagua."""
    rims = np.load(DATA / "contornos-pemon.npz")
    wide = [60, 46, 52, 44, 56, 42, 50, 40]
    for name, nears in (("roraima", ((-987, 2399), (4060, 2267), None, None, None, None, None)), ("kukenan", ((-6060, 1084),))):
        c = rims[name].astype(float)
        d = np.gradient(c, axis=0)
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
        out = np.c_[d[:, 1], -d[:, 0]]
        e = np.roll(c, -1, 0)
        if (c[:, 0] * e[:, 1] - e[:, 0] * c[:, 1]).sum() < 0:  # el contorno puede ir en los dos sentidos
            out = -out
        top = np.array([float(crowd.relief.height(*(q - o * 45))) for q, o in zip(c, out)])
        top = np.convolve(np.r_[top[-7:], top, top[:7]], np.ones(15) / 15, "valid")
        foot = np.array([min(float(crowd.relief.height(*(q + o * s))) for s in (60, 110)) for q, o in zip(c, out)])
        # Ni donde cae el agua del relato, ni en el corte del disco, ni donde no hay pared.
        bad = (np.hypot(*(c - P.NOTCH["at"]).T) < 2300) | (np.hypot(*c.T) > P.RADIUS - 300) | (top - foot < 240)
        score, done = top + 0.25 * foot + 1e5 * bad, []
        # Primero las de los lados que la maqueta señala, y después donde el borde sea más bajo.
        for near in nears:
            s = score + (0 if near is None else 0.06 * np.hypot(*(c - near).T))
            for a in done:
                s = s + 1e4 * (np.hypot(*(c - c[a]).T) < 1500)
            done.append(int(s.argmin()))
        for k in done:
            q, o, drop, size = c[k], out[k], min(top[k] - foot[k], 470), wide.pop()
            crowd.emit("fall", (*(q + o * 10), top[k] + 3), "cascadas", size=size, height=drop, wind=tuple(o * 0.05))
            crowd.emit("spray", (*(q + o * 40), top[k] - drop + 5), "cascadas", size=75, height=70)
            print("CASCADA", name, (q + o * 20).round().tolist(), "borde", round(top[k]), "cae", round(drop), "rumbo", round(float(np.degrees(np.arctan2(o[0], o[1]))) % 360))


def clouds(crowd):
    """Bancos de nubes pegados a las paredes, y un anillo alto alrededor del tronco."""
    for x, y, z, size, thick, amount in ((3300, -4700, 2260, 1500, 300, 0.9), (5200, -700, 2330, 1600, 280, 0.8), (3900, 5000, 2230, 1500, 260, 0.7),
                                         (-3700, 3300, 2300, 1700, 300, 0.9), (-5100, -2700, 2210, 1100, 220, 0.7)):
        crowd.emit("mist", (x, y, z), "nubes", size=size, height=thick, amount=amount)
    crowd.emit("mist", (*P.AXIS, 5250), "arbol", size=3400, height=430, hole=2150, amount=0.85)
    crowd.emit("mist", (P.AXIS[0] - 500, P.AXIS[1] - 300, 4650), "arbol", size=3900, height=330, hole=2700, amount=0.6)


def tidy(crowd):
    """Árboles y peñascos en metros redondos, con ocho giros y ordenados por sitio: sin que se note, pesan la mitad al descargarlos."""

    def near(at, cell=128):  # los vecinos en el terreno quedan cerca en la lista
        q = [int((at[0] + 9000) // cell), int((at[1] + 9000) // cell), int(at[2] // cell)]
        return sum(((q[k] >> b) & 1) << (3 * b + k) for b in range(12) for k in range(3))

    many = ("crown", "bough", "grove", "crag")
    for i in crowd.items:
        if str(i["kind"]).split("-")[0] in many:
            i["at"] = tuple(float(round(float(a))) for a in i["at"])
            i["scale"] = tuple(float(round(float(s))) for s in i["scale"])
            i["turn"] = float(round(float(i["turn"]) / 45) * 45 % 360)
    crowd.items.sort(key=lambda i: (str(i["kind"]), i["piece"], i["turn"] if str(i["kind"]).split("-")[0] in many else 0.0, near(i["at"])))


def skinned():
    """Solo para las fotos: pone su imagen, por tres lados, a las copias que la llevan. Es lo que hace la página."""
    for name, (image, metres) in SKINS.items():
        wrapped(name, image, metres)


def wrapped(name, picture, metres):
    m = bpy.data.materials.new(f"copias-{name}")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()

    def add(kind, **more):
        node = t.nodes.new(f"ShaderNode{kind}")
        for name, value in more.items():
            setattr(node, name, value)
        return node

    out, bsdf, tint, where = add("OutputMaterial"), add("BsdfDiffuse"), add("VertexColor", layer_name="Color"), add("NewGeometry")
    size, facing = add("VectorMath", operation="SCALE"), add("SeparateXYZ")
    size.inputs[3].default_value = 1 / metres
    t.links.new(where.outputs["Position"], size.inputs[0])
    t.links.new(where.outputs["True Normal"], facing.inputs[0])
    place = add("SeparateXYZ")
    t.links.new(size.outputs[0], place.inputs[0])
    image = bpy.data.images.load(str(DATA / f"{picture}.png"), check_existing=True)
    whole = None
    for axis, (u, v) in enumerate(((1, 2), (0, 2), (0, 1))):
        flat, tex, near, part = add("CombineXYZ"), add("TexImage", image=image), add("Math", operation="POWER"), add("VectorMath", operation="SCALE")
        t.links.new(place.outputs[u], flat.inputs[0])
        t.links.new(place.outputs[v], flat.inputs[1])
        t.links.new(flat.outputs[0], tex.inputs[0])
        big = add("Math", operation="ABSOLUTE")
        t.links.new(facing.outputs[axis], big.inputs[0])
        t.links.new(big.outputs[0], near.inputs[0])
        near.inputs[1].default_value = 2.0  # los tres cuadrados de una dirección suman uno
        t.links.new(tex.outputs[0], part.inputs[0])
        t.links.new(near.outputs[0], part.inputs[3])
        if whole is None:
            whole = part
        else:
            plus = add("VectorMath", operation="ADD")
            t.links.new(whole.outputs[0], plus.inputs[0])
            t.links.new(part.outputs[0], plus.inputs[1])
            whole = plus
    mul = add("VectorMath", operation="MULTIPLY")
    t.links.new(whole.outputs[0], mul.inputs[0])
    t.links.new(tint.outputs[0], mul.inputs[1])
    t.links.new(mul.outputs[0], bsdf.inputs[0])
    t.links.new(bsdf.outputs[0], out.inputs[0])
    for mesh in {o.data for o in bpy.context.scene.objects if o.type == "MESH" and o.data.name.split("-")[0] == name}:
        mesh.materials[0] = m


def build():
    relief = Relief("pemon")
    soil()
    for name, image, piece, density in WORKS:
        mallas.load(DATA / f"{name}.npz", name, image, piece)["density"] = density
    crowd = Crowd(relief, 7, water=0.0)
    canopy(crowd)
    jungle(crowd)
    print("MORICHES", morichales(crowd))
    tell(crowd)
    waterfalls(crowd)
    clouds(crowd)
    crags(crowd)
    tidy(crowd)
    crowd.glow = skinned
    return crowd
