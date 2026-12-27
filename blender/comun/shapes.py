"""Herramientas para levantar modelos con código: cajas, muros, tubos y superficies.

Todo se escribe con las coordenadas del plano de cada maqueta (metros al este y al norte de su
punto cero). Al pasar a Blender se resta el centro del disco, así que la maqueta gira alrededor
de su propio centro.
"""

from math import ceil, cos, pi, radians, sin, sqrt

import bpy
import numpy as np

import plan as P
from comun.place import DATA

TILES = getattr(P, "TILES", {})  # metros que cubre cada imagen que se repite


def srgb(*c):
    """Color de 0 a 255 pasado a luz lineal, que es como lo guarda glTF."""
    a = np.array(c, float) / 255
    return tuple(np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4))


def glowing(*c, own=1.0):
    """Color con luz propia, para ventanas y puntas de metal. Viaja en la transparencia: 0 es luz plena."""
    return (*srgb(*c), 1.0 - own)


WHITE = (1.0, 1.0, 1.0)


class Part:
    """Geometría que se va juntando: puntos, caras, un color por cara y, si hace falta, su sitio en la imagen."""

    def __init__(self):
        self.v, self.f, self.c, self.t, self.count = [], [], [], [], 0

    def add(self, verts, faces, color=WHITE, uv=None):
        verts = np.asarray(verts, float).reshape(-1, 3)
        base, self.count = self.count, self.count + len(verts)
        self.v.append(verts)
        single = not hasattr(color[0], "__len__")
        for i, face in enumerate(faces):
            self.f.append([base + k for k in face])
            self.c.append(tuple(color) if single else tuple(color[i]))
            self.t.append(None if uv is None else np.asarray(uv[i], float))
        return self

    def join(self, other, at=(0, 0, 0), turn=0.0, scale=1.0, color=None):
        """Copia otra pieza girada, escalada y movida."""
        v = np.vstack(other.v) * scale
        c, s = cos(radians(turn)), sin(radians(turn))
        v = np.c_[v[:, 0] * c - v[:, 1] * s, v[:, 0] * s + v[:, 1] * c, v[:, 2]] + np.array(at, float)
        return self.add(v, other.f, other.c if color is None else color)

    # --- Formas -------------------------------------------------------------------------------
    def box(self, at, size, turn=0.0, taper=1.0, color=WHITE, top=True, bottom=False):
        """Caja apoyada en `at`. `taper` estrecha la tapa: 1 es recta y 0,9 es un muro inclinado."""
        w, d, h = size
        tx, ty = (taper, taper) if np.isscalar(taper) else taper
        q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        v = [(x * w / 2, y * d / 2, 0) for x, y in q] + [(x * w / 2 * tx, y * d / 2 * ty, h) for x, y in q]
        c, s = cos(radians(turn)), sin(radians(turn))
        v = [(x * c - y * s + at[0], x * s + y * c + at[1], z + at[2]) for x, y, z in v]
        f = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        if top:
            f.append((4, 5, 6, 7))
        if bottom:
            f.append((3, 2, 1, 0))
        return self.add(v, f, color)

    def prism(self, outline, z0, z1, color=WHITE, top=True):
        """Polígono levantado. `outline` gira en sentido contrario al reloj."""
        n = len(outline)
        v = [(x, y, z0) for x, y in outline] + [(x, y, z1) for x, y in outline]
        f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        if top:
            f.append(tuple(range(n, 2 * n)))
        return self.add(v, f, color)

    def wall(self, path, width, top, bottom, batter=0.0, color=WHITE, caps=True, top_color=None):
        """Muro o terraplén que sigue una línea. Los valores pueden cambiar en cada punto."""
        p = np.array([q[:2] for q in path], float)
        n = len(p)
        width, top, bottom = (np.broadcast_to(np.asarray(a, float), n) for a in (width, top, bottom))
        d = np.diff(p, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        side = np.c_[-d[:, 1], d[:, 0]]
        miter = np.vstack([side[:1], side[:-1] + side[1:], side[-1:]])
        miter /= np.linalg.norm(miter, axis=1, keepdims=True)
        grow = 1 / np.maximum(np.abs((miter * np.vstack([side, side[-1:]])).sum(1)), 0.4)
        ring = []
        for i in range(n):
            half, foot = width[i] / 2 * grow[i], (width[i] / 2 + batter * (top[i] - bottom[i])) * grow[i]
            ring.append([(*(p[i] + miter[i] * foot), bottom[i]), (*(p[i] + miter[i] * half), top[i]),
                         (*(p[i] - miter[i] * half), top[i]), (*(p[i] - miter[i] * foot), bottom[i])])
        # Cada tramo va suelto: así la imagen de luz se reparte en trozos cortos, sin huecos.
        for i in range(n - 1):
            f = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)]
            self.add(ring[i] + ring[i + 1], f, [color, top_color or color, color])
        if caps:
            self.add(ring[0], [(3, 2, 1, 0)], color)
            self.add(ring[-1], [(0, 1, 2, 3)], color)
        return self

    def sheet(self, grid, color=WHITE, closed=False, flip=False):
        """Superficie a partir de una cuadrícula de puntos (filas, columnas, 3)."""
        g = np.asarray(grid, float)
        m, n = g.shape[:2]
        f, c = [], []
        table = np.ndim(color) == 3
        for i in range(m - 1):
            for j in range(n if closed else n - 1):
                k = (j + 1) % n
                q = (i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j)
                f.append(tuple(reversed(q)) if flip else q)
                c.append(tuple(color[i][j]) if table else tuple(color))
        return self.add(g.reshape(-1, 3), f, c)

    def tube(self, path, radius, sides=6, color=WHITE, caps=True):
        """Tubo que sigue una línea en el espacio."""
        p = np.array(path, float)
        r = np.broadcast_to(np.asarray(radius, float), len(p))
        d = np.gradient(p, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        ref = np.array([0, 0, 1.0]) if abs(d[0][2]) < 0.9 else np.array([1.0, 0, 0])
        rings = []
        for i in range(len(p)):
            a = np.cross(d[i], ref)
            a /= np.linalg.norm(a)
            b = np.cross(d[i], a)
            ref = np.cross(a, d[i])
            t = np.arange(sides) / sides * 2 * pi
            rings.append(p[i] + r[i] * (np.outer(np.cos(t), a) + np.outer(np.sin(t), b)))
        self.sheet(rings, color, closed=True)
        if caps:
            self.add(rings[0], [tuple(reversed(range(sides)))], color)
            self.add(rings[-1], [tuple(range(sides))], color)
        return self

    def lathe(self, profile, at=(0, 0, 0), sides=10, color=WHITE):
        """Forma de torno: `profile` son pares (radio, altura) de abajo arriba."""
        t = np.arange(sides) / sides * 2 * pi
        g = [np.c_[at[0] + r * np.cos(t), at[1] + r * np.sin(t), np.full(sides, at[2] + z)] for r, z in profile]
        self.sheet(g, color, closed=True)
        if profile[-1][0] > 0.02:
            self.add(g[-1], [tuple(range(sides))], color)
        return self

    def blob(self, at, size, rough=0.18, seed=0, color=WHITE, rows=5, sides=8):
        """Bulto redondeado e irregular: copas de árbol, sacos y montones."""
        rng = np.random.default_rng(seed)
        size = np.broadcast_to(np.asarray(size, float), 3)
        g = []
        for i in range(rows + 1):
            a = pi * i / rows
            t = (np.arange(sides) + 0.5 * (i % 2)) / sides * 2 * pi
            k = 1 + rough * rng.uniform(-1, 1, sides) if 0 < i < rows else np.ones(sides)
            ring = np.c_[np.sin(a) * np.cos(t) * k, np.sin(a) * np.sin(t) * k, np.full(sides, -np.cos(a)) * k]
            g.append(ring * size + np.array(at, float))
        return self.sheet(g, color, closed=True)


def has_image(name):
    """Las piedras que se repiten, el suelo y el corte llevan imagen; lo demás, solo el color de sus caras."""
    return name in TILES or name.startswith("ground") or name == "edge"


def material(name):
    """Material de Blender: imagen que se repite, multiplicada por el color de cada cara."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = False
    t = m.node_tree
    t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial")
    bsdf = t.nodes.new("ShaderNodeBsdfDiffuse")
    tint = t.nodes.new("ShaderNodeVertexColor")
    tint.layer_name = "Color"
    image = DATA / f"{name}.png"
    # Lo que tiene luz propia solo se ve en las fotos de prueba: al calcular la luz lo alumbran focos.
    own, mix, seen = t.nodes.new("ShaderNodeEmission"), t.nodes.new("ShaderNodeMixShader"), t.nodes.new("ShaderNodeLightPath")
    power = t.nodes.new("ShaderNodeMath")
    power.operation = "MULTIPLY"
    power.inputs[1].default_value = 2.2
    t.links.new(seen.outputs["Is Camera Ray"], power.inputs[0])
    t.links.new(power.outputs[0], own.inputs[1])
    t.links.new(tint.outputs[0], own.inputs[0])
    t.links.new(tint.outputs[1], mix.inputs[0])
    t.links.new(own.outputs[0], mix.inputs[1])
    t.links.new(bsdf.outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], out.inputs[0])
    if has_image(name) and not image.exists():
        print("FALTA LA IMAGEN", image.name, "- de momento se ve solo el color de las caras")
    if has_image(name) and image.exists():
        tex = t.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(image), check_existing=True)
        mul = t.nodes.new("ShaderNodeMix")
        mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
        mul.inputs[0].default_value = 1.0
        t.links.new(tex.outputs[0], mul.inputs[6])
        t.links.new(tint.outputs[0], mul.inputs[7])
        t.links.new(mul.outputs[2], bsdf.inputs[0])
    else:
        t.links.new(tint.outputs[0], bsdf.inputs[0])
    return m


def box_map(v, faces, tile, shift=(0.0, 0.0), given=None):
    """Coordenadas de imagen en metros reales, con las hiladas siempre horizontales."""
    out = []
    for i, f in enumerate(faces):
        if given is not None and given[i] is not None:
            out.append(given[i] / tile + np.array(shift))
            continue
        p = v[f]
        q = np.roll(p, -1, 0)
        n = np.cross(p, q).sum(0)
        n /= np.linalg.norm(n) or 1
        flat = sqrt(max(1e-9, 1 - n[2] ** 2))
        if abs(n[2]) > 0.8:
            uv = p[:, :2]
        else:
            uv = np.c_[(-n[1] * p[:, 0] + n[0] * p[:, 1]) / flat, p[:, 2] / flat]
        uv = uv / tile + np.array(shift)
        # La imagen se repite: quitar vueltas enteras no cambia nada y ahorra números grandes.
        out.append(uv - np.floor(uv.mean(0)))
    return np.vstack(out)


def to_object(part, name, mat, piece=None, smooth=False, uv=None, shift=(0.0, 0.0), offset=True, density=1.0):
    """Convierte una pieza en objeto de Blender.

    `mat` es una imagen de `TILES` o «plain», que es solo color. `piece` es el id de la pieza en los
    textos. `density` reparte la imagen de luz: con 3, esta obra recibe tres veces más detalle por
    metro que las demás. Hace falta cuando conviven casas y algo de cientos de metros.
    """
    v = np.vstack(part.v)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata((v - np.array([*P.CENTER, 0.0]) if offset else v).tolist(), [], part.f)
    layer = mesh.uv_layers.new(name="Tile")
    coords = uv if uv is not None else box_map(v, part.f, TILES.get(mat, 10.0), shift, part.t)
    layer.data.foreach_set("uv", np.asarray(coords, np.float32).ravel())
    size = np.array([len(f) for f in part.f])
    c = np.repeat(np.array([(*q, 1.0)[:4] for q in part.c], float), size, axis=0)
    attr = mesh.color_attributes.new("Color", "BYTE_COLOR", "CORNER")
    attr.data.foreach_set("color", c.astype(np.float32).ravel())
    mesh.materials.append(material(mat))
    if smooth:
        mesh.shade_smooth()
    mesh.validate()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    if piece:
        ob["piece"] = piece
    if density != 1.0:
        ob["density"] = density
    return ob


def offset(path, distance):
    """Línea paralela en planta: positiva hacia la izquierda del avance."""
    p = np.array(path, float)
    d = np.gradient(p[:, :2], axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    q = p.copy()
    q[:, 0] -= d[:, 1] * distance
    q[:, 1] += d[:, 0] * distance
    return q


def resample(path, step):
    """Reparte puntos cada `step` metros a lo largo de una línea."""
    p = np.array(path, float)
    out = [p[0]]
    for a, b in zip(p, p[1:]):
        n = max(1, ceil(np.linalg.norm((b - a)[:2]) / step))
        out += [a + (b - a) * k / n for k in range(1, n + 1)]
    return np.array(out)


def turned(k, points):
    """Gira puntos en cuartos de vuelta: las cuatro caras de una torre o una pirámide salen de una sola."""
    c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][k]
    p = np.asarray(points, float)
    return np.stack([p[..., 0] * c - p[..., 1] * s, p[..., 0] * s + p[..., 1] * c, p[..., 2]], -1)


def shade(rng, low=0.88, high=1.08, base=(1.0, 0.98, 0.95)):
    """Tono al azar para una cara o una casa. Multiplica al color de la imagen."""
    return tuple(np.array(base) * rng.uniform(low, high))


def role(ob):
    """Qué es un objeto, según su material: suelo, corte, agua, su canto, bulto que solo da sombra u obra."""
    if ob.type != "MESH" or not ob.material_slots:
        return None
    name = ob.material_slots[0].material.name
    return "ground" if name.startswith("ground") else name if name in ("edge", "water", "water-edge", "veil") else "works"
