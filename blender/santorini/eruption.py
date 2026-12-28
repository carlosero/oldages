"""La isla en plena erupción: la tierra que se hundió, el islote, Akrotiri medio enterrada y la aldea de Therasia.

El suelo de la maqueta es el relieve de hoy. Lo que se perdió va encima, como una tapa: al separar lo supuesto se
vuelve de cristal y debajo queda la bahía. La ciudad es la misma de la otra maqueta, con menos detalle y hundida en
la piedra pómez.
"""

from math import cos, pi, radians, sin

from functools import lru_cache

import bpy
import numpy as np
from mathutils import Vector

import found
import life  # noqa: F401  (da de alta los modelos)
import lots
import plan as P
import town
import walls as W
from comun import light
from comun.fields import smoothstep
from comun.place import DATA
from comun.shapes import Part, srgb, to_object

ASH = np.array(srgb(206, 196, 184))  # color de la pómez a pleno día


def picture(name):
    """Una imagen de la carpeta de datos, en colores lineales."""
    im = bpy.data.images.load(str(DATA / f"{name}.png"), check_existing=True)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)[:, :, :3]
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


@lru_cache
def tinted(name="pomez"):
    """Color medio de una piedra: dividir entre él deja la obra del color que se pide."""
    return picture(name).mean((0, 1))
CITY = P.VERSIONS["evidencia"]
OLD = np.load(DATA / "relief-evidencia.npz")["z"]
WINDOW, SHADE = srgb(40, 33, 30), srgb(96, 86, 78)


def before(x, y):
    """Altura del suelo de la ciudad antes de la erupción, tomada de la otra maqueta."""
    n, h = OLD.shape[0], CITY["HALF"]
    s = (n - 1) / (2 * h)
    c = np.clip((np.asarray(x, float) - CITY["CENTER"][0] + h) * s, 0, n - 1.001)
    r = np.clip((CITY["CENTER"][1] + h - np.asarray(y, float)) * s, 0, n - 1.001)
    i, j = r.astype(int), c.astype(int)
    a, b = r - i, c - j
    return OLD[i, j] * (1 - a) * (1 - b) + OLD[i, j + 1] * (1 - a) * b + OLD[i + 1, j] * a * (1 - b) + OLD[i + 1, j + 1] * a * b


def waves(x, y, seed, metres, count=7):
    """Ondulación suave de más o menos uno, hecha con unas pocas ondas cruzadas."""
    rng = np.random.default_rng(seed)
    out = 0.0
    for _ in range(count):
        a, k = rng.uniform(0, 2 * pi), rng.uniform(0.6, 1.6) * 2 * pi / metres
        out = out + np.sin((x * cos(a) + y * sin(a)) * k + rng.uniform(0, 2 * pi))
    return out / count**0.5


def even(a, cells):
    """Alisa una cuadrícula: media con peso de campana, de `cells` casillas de ancho."""
    m = int(3 * cells) + 1
    w = np.exp(-0.5 * (np.arange(-m, m + 1) / cells) ** 2)
    for axis in (0, 1):
        a = np.apply_along_axis(lambda q: np.convolve(np.pad(q, m, mode="edge"), w / w.sum(), "valid"), axis, a)
    return a


def dump(x, y):
    """Altura de la pómez alrededor de Akrotiri: lo que había, más lo que ha caído y los montones del viento."""
    z = before(x, y)
    dry = smoothstep(0.6, 3.0, z)
    return z + dry * (P.DRIFT["deep"] + 0.35 * waves(x, y, 5, 46) + 0.18 * waves(x, y, 6, 17))


# --- La tierra que se hundió ------------------------------------------------------------------------
def lid():
    """La tapa y el islote. Llevan su propio reparto de luz, visto desde arriba, partido en sectores para que quepa mejor."""
    d = np.load(DATA / "tapa-malla.npz")
    side = P.TILES["tapa"]
    for name in ("isla-perdida", "isla-perdida-borde", "pre-kameni"):
        piece = name.removesuffix("-borde")
        v, f = d[f"{name}_v"].astype(float), d[f"{name}_f"]
        corner = v[f].reshape(-1, 3)
        ob = to_object(Part().add(v, f.tolist()), name, "tapa", piece, smooth=True, uv=(corner[:, :2] - P.TAPA) / side)
        if name != piece:  # la tira que pisa la tierra de hoy no le quita luz: si no, la costura sale negra
            ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
        mid = v[f].mean(1)[:, :2] - (-700.0, 6800.0)
        sector = ((np.degrees(np.arctan2(mid[:, 1], mid[:, 0])) + 200) // 45).astype(int) if piece == "isla-perdida" else np.zeros(len(f), int)
        layer = ob.data.uv_layers.new(name="Light")
        apart = np.repeat(sector, 3)[:, None] * (3.0, 0.0)
        layer.data.foreach_set("uv", (corner[:, :2] / 12000.0 + apart).astype(np.float32).ravel())


# --- El suelo alrededor de la ciudad ------------------------------------------------------------------
def soil(relief):
    """Lámina de pómez con más detalle que el relieve. No le quita luz: si no, se vería un cerco oscuro alrededor."""
    (cx, cy), reach, step = P.DRIFT["at"], P.DRIFT["reach"], 4.6
    n = int(2 * reach / step) + 1
    x, y = np.meshgrid(np.linspace(cx - reach, cx + reach, n), np.linspace(cy - reach, cy + reach, n))
    r = np.hypot(x - cx, y - cy)
    z = dump(x, y)
    graph, scene = bpy.context.evaluated_depsgraph_get(), bpy.context.scene
    under = np.array([scene.ray_cast(graph, Vector((a - P.CENTER[0], b - P.CENTER[1], 900.0)), Vector((0, 0, -1)))[1].z for a, b in zip(x.ravel(), y.ravel())]).reshape(x.shape)
    rises = np.where(r < reach - 34, under, -9.0)  # lo que el relieve de hoy saca del agua; en el borde no, que quedaría en el aire
    sea = np.maximum(before(x, y), rises)
    rim = smoothstep(reach - 34, reach - 3, r) * smoothstep(-0.1, 0.7, sea)  # en el agua no: se vería un aro
    uy, ux = np.gradient(under, y[:, 0], x[0])
    gap = 0.45 + 1.3 * np.minimum(np.hypot(ux, uy), 1.2)  # en cuesta hace falta más holgura
    z = np.where((before(x, y) > 0.3) | (rises > 0), np.maximum(z, under + gap), z)  # que el relieve no asome por encima
    z = z * (1 - rim) + (under + gap) * rim  # acaba a palmo y medio del relieve: si se mete debajo, el borde sale negro
    dry = smoothstep(0.8, 2.5, sea)
    z = z + (np.maximum(even(z, 1.6), under + gap) - z) * dry  # el relieve de debajo va en casillas de 18 metros: que no se noten
    z = z - 1.6 * smoothstep(-0.4, -1.6, sea)  # en el agua se mete bajo el fondo
    keep = r < reach
    out = (sea < -0.6) & keep & (z > relief.height(x, y) - 0.2)
    print("pómez que asoma bajo el agua:", int((out & (sea > -1.4)).sum()), "puntos")
    a = picture("ground-erupcion")
    h, w = a.shape[:2]
    j, i = (((x - P.CENTER[0] + P.HALF) / (2 * P.HALF) * w).astype(int).clip(0, w - 1), ((y - P.CENTER[1] + P.HALF) / (2 * P.HALF) * h).astype(int).clip(0, h - 1))
    around = np.stack([even(a[i, j, k], 2.2) for k in range(3)], -1)
    gy, gx = np.gradient(z, y[:, 0], x[0])
    steep = even(np.hypot(gx, gy), 2.2)
    rock = np.array(srgb(108, 96, 86))
    tone = ASH * (0.96 + 0.07 * waves(x, y, 8, 60) + 0.05 * waves(x, y, 9, 21))[..., None]
    tone = tone + (rock - tone) * smoothstep(0.55, 1.05, steep)[..., None]
    tone = tone + (around - tone) * smoothstep(reach - 150, reach - 36, r)[..., None]
    wet = smoothstep(1.4, 0.1, z) * (z > -3)
    tone = tone * (1 - 0.35 * wet)[..., None] / tinted()
    part, order = Part(), {}
    verts, faces, colors = [], [], []
    for p in range(n - 1):
        for q in range(n - 1):
            cell = [(p, q), (p, q + 1), (p + 1, q + 1), (p + 1, q)]
            if not all(keep[c] for c in cell) or max(z[c] for c in cell) < -4 or max(sea[c] for c in cell) < -1.4:
                continue
            for c in cell:
                if c not in order:
                    order[c] = len(verts)
                    verts.append((x[c], y[c], z[c]))
            ids = [order[c] for c in cell]
            ring = [ids[:3], [ids[0], ids[2], ids[3]]] if abs(z[cell[0]] - z[cell[2]]) < abs(z[cell[1]] - z[cell[3]]) else [[ids[0], ids[1], ids[3]], ids[1:]]  # por la diagonal más llana
            faces += ring
            colors += [tuple(np.clip(np.mean([tone[c] for c in cell], 0), 0, 1))] * 2
    ob = to_object(part.add(verts, faces, colors), "pomez-suelo", "pomez", "pomez", smooth=True, density=17)
    ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
    layer = ob.data.uv_layers.new(name="Light")
    corner = np.array(verts)[np.array(faces).ravel()]
    layer.data.foreach_set("uv", (corner[:, :2] / 12000.0).astype(np.float32).ravel())


# --- La ciudad ------------------------------------------------------------------------------------------
def grey(color, k):
    """El color de un muro, apagado por la ceniza."""
    return tuple(np.clip(np.array(color, float) * (1 - k) + ASH * k, 0, 1))


def openings(kit, piece, a, b, base, top, street, rng, gap=2.7):
    """Ventanas de un muro: un hueco oscuro con su marco claro, solo lo que asoma de la pómez."""
    long = float(np.linalg.norm(b - a))
    if long < 1.8:
        return
    t = (b - a) / long
    n = np.array([t[1], -t[0]])
    part = kit.part("plain", piece, 9.0)
    for s in W.spots(long, gap * rng.uniform(0.85, 1.2), 0.75):
        p = a + t * (s + rng.uniform(-0.2, 0.2))
        for level in range(0, 3):
            z = base + town.STOREY * level + 0.95
            if z + 1.35 > top or z < street + 0.25 or rng.random() < 0.18:
                continue
            for wide, low, high, out, tone in ((1.24, -0.12, 1.32, 0.03, grey(srgb(206, 190, 160), 0.3)), (0.92, 0.0, 1.16, 0.06, WINDOW)):
                q = [p - t * wide / 2 + n * out, p + t * wide / 2 + n * out]
                part.add([(*q[0], z + low), (*q[1], z + low), (*q[1], z + high), (*q[0], z + high)], [(0, 1, 2, 3)], tone)


def heap(kit, piece, area, top, rng):
    """Pómez amontonada en un techo: una capa que se redondea hacia los bordes."""
    inner = lots.shrink(W.ccw(area), 0.55)
    if len(inner) < 3:
        return
    ring, deep = W.ccw(area), rng.uniform(0.28, 0.5)
    n, m = len(ring), len(inner)
    part = kit.part("pomez", piece, 9.0)
    tone = tuple(np.clip(ASH / tinted() * rng.uniform(0.93, 1.05), 0, 1))
    if n == m:
        part.add([(*q, top + 0.05) for q in ring] + [(*q, top + deep) for q in inner], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], tone)
    part.add([(*q, top + deep) for q in inner], [tuple(range(m))], tone)


def cave_in(kit, piece, area, floor, top, coat, rng):
    """Techo hundido por el peso: muros solos, el cuarto lleno de pómez y vigas que asoman."""
    ring, inner = W.ccw(area), lots.shrink(W.ccw(area), 0.55)
    wood = kit.part("plain", piece, 9.0)
    c = inner.mean(0)
    fill = floor + 0.2 + (top - floor) * rng.uniform(0.25, 0.5)
    for _ in range(rng.integers(4, 8)):
        a = inner[rng.integers(len(inner))] * 0.8 + c * 0.2
        b = c + rng.normal(0, 0.9, 2)
        wood.tube([(*a, top - rng.uniform(0.1, 0.9)), (*b, fill + rng.uniform(-0.1, 0.5))], 0.13, 4, W.WOOD)
    part = kit.part("pomez", piece, 9.0)
    m = len(inner)
    part.add([(*q, fill + rng.uniform(-0.2, 0.3)) for q in inner] + [(*c, fill + 0.6)], [(i, (i + 1) % m, m) for i in range(m)], tuple(np.clip(ASH / tinted() * 0.95, 0, 1)))
    return ring, inner


def block(kit, piece, ring, low, top, side, cap, whole=True, seed=0):
    """Cuerpo de una casa. Si no está entero, se queda en los muros."""
    plan = W.Plan(9.0)
    plan.add(ring, low, top, side, cap, piece)
    if not whole:
        inner = lots.shrink(W.ccw(ring), 0.55)
        if len(inner) > 2:
            plan.room(inner, low + 0.1, top + 3, side, None, found=False)
    plan.build(kit)


def houses(kit):
    """Las casas supuestas de la otra maqueta, con su mismo contorno y su misma altura."""
    for lot in lots.lots():
        shape = np.random.default_rng(lot["seed"])
        r, floor, low, coat, earth, yard, bodies = town.shape(lot, before, shape)
        rng = np.random.default_rng(lot["seed"] + 9000)
        wall = (coat[0], grey(np.minimum(coat[1], 1.0), 0.28 + 0.1 * rng.random()))
        level = float(dump(*np.array(r).mean(0)))
        for k, area, top in bodies:
            if len(area) < 3:
                continue
            whole = not (k != yard and lots.area(W.ccw(area)) > 24 and rng.random() < 0.16)
            if k == yard:
                block(kit, "ciudad", area, low, top, wall, wall, False)
                continue
            if whole:
                block(kit, "ciudad", W.grow(area, 0.10), top - 0.24, top, ("revoque", grey((0.62, 0.55, 0.48), 0.25)), ("pomez", (1, 1, 1)))
                heap(kit, "ciudad", area, top, rng)
                block(kit, "ciudad", area, low, top - 0.24, wall, wall)
            else:
                inner = lots.shrink(W.ccw(area), 0.55)
                if len(inner) < 3:
                    continue
                block(kit, "ciudad", area, low, top - rng.uniform(0.2, 1.1), wall, wall, False)
                cave_in(kit, "ciudad", area, max(floor, level - 1.0), top - 0.9, coat, rng)
            ring = W.ccw(area)
            for a, b in zip(ring, np.roll(ring, -1, 0)):
                m = (a + b) / 2
                t = (b - a) / max(np.linalg.norm(b - a), 1e-6)
                out = m + np.array([t[1], -t[0]]) * 0.5
                beside = [q[2] for q in bodies if q[0] != k and W.inside(q[1], *out)]
                if not beside:
                    openings(kit, "ciudad", a, b, floor, top - 0.3, float(dump(*out)), rng)


def excavated(kit):
    """Lo hallado llega hasta donde se conserva, en piedra; lo que le falta encima es de «ciudad»."""
    for i, (name, spec) in enumerate(found.SPEC.items()):
        out = W.ccw(P.MAP["plantas"][name]["contorno"])
        rng = np.random.default_rng(700 + i)
        floors, low = spec["floors"], spec["floors"][0] - 1.0
        kept = max(z for _, z in spec["found"])
        fine = "skin" in spec
        stone = ("sillar", grey((0.98, 0.96, 0.92), 0.2)) if fine else ("muro", grey((1.0, 0.95, 0.88), 0.22))
        plaster = ("revoque", grey(np.minimum(found.OUTSIDE[i % len(found.OUTSIDE)][1], 1.0), 0.3))
        plan = W.Plan(12.0)
        for area, z in spec["found"]:
            plan.add(out if area is None else area, low, z, stone, ("pomez", (0.95, 0.95, 0.95)), "akrotiri", 0, out)
        plan.build(kit)
        # Los techos de la otra maqueta, por orden de altura. Algunos ya se han hundido.
        covers = sorted(spec["cover"], key=lambda q: q[1])
        plan = W.Plan(10.0)
        for area, top in covers:
            area = out if area is None else area
            plan.add(area, min(z for _, z in spec["found"]) - 0.02, top - 0.24, plaster, plaster, "ciudad", 0, out)
            plan.add(W.grow(out, 0.14), top - 0.24, top, ("revoque", grey((0.62, 0.55, 0.48), 0.25)), ("pomez", tuple(np.minimum(ASH / tinted(), 1))), "ciudad", 0, area)
        for area, z in spec["found"]:
            plan.room(out if area is None else area, low, z + 0.01, plaster, None, found=False)
        plan.build(kit)
        for a, b in zip(out, np.roll(out, -1, 0)):
            long = float(np.linalg.norm(b - a))
            if long < 1.5:
                continue
            t = (b - a) / long
            n = np.array([t[1], -t[0]])
            for s in np.arange(1.2, long - 0.6, 2.6):  # cada tramo puede tener su altura
                p, q = a + t * (s - 1.3), a + t * min(s + 1.3, long)
                m = (p + q) / 2
                top, street = found.top_at(spec, m - n * 0.4, kept), float(dump(*(m + n * 0.5)))
                if found.other_house(name, m + n * 0.5, top):
                    continue
                for f in floors:
                    z = f + 0.95
                    if z > street + 0.2 and z + 1.3 < top - 0.2 and rng.random() < 0.8:
                        who = "akrotiri" if z + 0.6 < kept else "ciudad"
                        part = kit.part("plain", who, 9.0)
                        for wide, lo, hi, far, tone in ((1.5, -0.14, 1.34, 0.03, grey(srgb(214, 200, 172), 0.25)), (1.14, 0.0, 1.18, 0.06, WINDOW)):
                            e = [m - t * wide / 2 + n * far, m + t * wide / 2 + n * far]
                            part.add([(*e[0], z + lo), (*e[1], z + lo), (*e[1], z + hi), (*e[0], z + hi)], [(0, 1, 2, 3)], tone)


# --- La aldea de Therasia ----------------------------------------------------------------------------------
def village(kit, relief):
    """Casas en ruinas en lo alto: solo los muros, a distintas alturas, y piedras caídas."""
    rng = np.random.default_rng(31)
    cx, cy = P.VILLAGE
    part = kit.part("plain", "therasia", 9.0)
    done = []
    for _ in range(400):
        if len(done) >= 22:
            break
        x, y = cx + rng.normal(0, 24), cy + rng.normal(0, 15)
        w, d = rng.uniform(5, 9), rng.uniform(4, 6.5)
        if any(np.hypot(x - a, y - b) < 0.62 * (max(w, d) + s) for a, b, s in done):
            continue
        done.append((x, y, max(w, d)))
        turn = rng.normal(12, 7)
        z = float(relief.height(x, y))
        ring = W.rect((x, y), (w, d), turn)
        for a, b in zip(ring, np.roll(ring, -1, 0)):
            n = max(2, int(np.linalg.norm(b - a) / 2.2))
            for k in range(n):
                p, q = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
                if rng.random() < 0.12:
                    continue
                plan = W.Plan(9.0)
                plan.add(W.bar(p, q, 0.6, 0.12), z - 3, z + rng.choice([0.5, 0.9, 1.4, 1.9, 2.4], p=[0.2, 0.25, 0.25, 0.2, 0.1]), ("muro", (0.74, 0.70, 0.66)), ("muro", (0.70, 0.67, 0.64)), "therasia")
                plan.build(kit)
        for _ in range(5):
            a = rng.uniform(0, 2 * pi)
            at = (x + cos(a) * w * 0.7, y + sin(a) * d * 0.8)
            part.blob((*at, z + 0.1), rng.uniform(0.25, 0.6), 0.25, int(rng.integers(99)), srgb(132, 120, 108), 3, 6)


def shadow():
    """La columna no deja pasar el sol: su sombra cruza la isla hacia el este."""
    part, (x, y), tall = Part(), P.VENT, 23000.0
    profile = []
    for t in np.linspace(0, 1, 22):
        up = 0.8 * t
        profile.append((450 * (1 + 0.5 * up) + 30000 * 0.125 * up**1.15, 60 + 30000 * up))
    rings = []
    for r, z in profile:
        up = z / 30000
        a = np.arange(28) / 28 * 2 * pi
        rings.append(np.c_[x + 3000 * up**1.8 + r * np.cos(a), y - 2400 * up**1.8 + r * np.sin(a), np.full(28, z)])
    part.sheet(rings, closed=True)
    light.veil(part, "columna")


def build(kit, relief):
    lid()
    soil(relief)
    houses(kit)
    excavated(kit)
    village(kit, relief)
    shadow()


# --- Lo que se mueve ----------------------------------------------------------------------------------------
def landfall(relief, start, way, far=9000.0):
    """Primer punto de costa que se encuentra saliendo del mar en una dirección."""
    way = np.array(way, float) / np.linalg.norm(way)
    s = np.arange(0, far, 12.0)
    p = np.array(start, float) + s[:, None] * way
    land = np.nonzero(relief.height(p[:, 0], p[:, 1]) > 0.5)[0]
    return p[land[0]] if len(land) else None


def moving(crowd, relief):
    rng = np.random.default_rng(77)
    vent = np.array(P.VENT)
    # La columna, su fuego al pie, las nubes ardientes y la lluvia de piedra pómez.
    crowd.emit("ash", (*vent, 30), "columna", size=950, height=30000, spread=0.5, wind=(0.10, -0.08), bolts=8, boltsPiece="rayos")
    crowd.emit("fire", (*vent, 20), "columna", size=520, height=620, light=2600)
    # Hacia el este y el sur: así llega a las puertas de la ciudad y se siguen viendo la laguna y el islote.
    crowd.emit("surge", (*vent, 60), "oleadas", size=7100, height=480, every=25, arc=(62, 216))
    # Cae sobre el sur y el este, con la ciudad bien dentro, y su parte alta sale de la columna.
    crowd.emit("rain", (3000, 2500, 0), "pomez", size=6500, height=7000, wind=(0.2, -0.66), amount=1, color="#d8cec0")
    # Vapor donde la ceniza caliente llega al agua.
    for x, y, s in ((650, 7050, 520), (1150, 5950, 460)):
        crowd.emit("steam", (x, y, 0), "oleadas", size=s, height=s * 2.2, wind=(0.35, -0.2), color="#b9aa9c", amount=0.8)
    # Bloques en arco. Cada uno repite su vuelo.
    for k in range(30):
        a, far = rng.uniform(0, 2 * pi), rng.uniform(1100, 3500)
        high = far * rng.uniform(0.45, 0.95)
        end = vent + far * np.array([cos(a), sin(a)])
        z0, z1 = 120.0, max(0.0, float(relief.height(*end))) - 25
        t = np.linspace(0, 1, 15)
        crowd.air(f"bloque-{k}", [(*(vent + (end - vent) * u), z0 + (z1 - z0) * u + 4 * high * u * (1 - u)) for u in t], far / 9, 60)
        long = float(np.linalg.norm(np.diff(crowd.paths[f"bloque-{k}"], axis=0), axis=1).sum())
        crowd.move(f"bloque-{'abc'[k % 3]}", f"bloque-{k}", rng.uniform(0, long), 0, long / (8 * high / 9.8) ** 0.5, "bloques", rng.uniform(0, 6))
    # Barcos que se alejan de la costa sur, unos cerca de otros.
    crowd.path("huida", [(-330, -330), (-560, -900), (-800, -1500), (-1150, -2500), (-1900, -4600), (-2500, -6600)], 200, water=True, above=3.0)
    for k, (kind, far, side) in enumerate((("ship-flota-a", 900, 0), ("ship-vela", 985, 60), ("boat-pesca-a", 1035, -40), ("ship-flota-a", 1110, 24), ("ship-vela", 1165, -85), ("boat-pesca-b", 1205, 70), ("ship-flota-a", 1290, -26),
                                             ("ship-vela", 1370, 48), ("ship-flota-a", 1460, -70))):
        crowd.move(kind, "huida", far, side, 1.9 if kind.startswith("ship") else 1.5, "huida", k)
    # Olas que rompen en la costa: nacen y mueren bajo el agua para que no se vea la vuelta.
    k = 0
    for start, way in [((x, -3200), (0.0, 1.0)) for x in (-2900, -1500, -620, -250, 90, 430, 900, 1700, 2600)] + [((10800, y), (-1.0, 0.0)) for y in (500, 2200, 4200, 6000)]:
        p = landfall(relief, start, way)
        if p is None:
            continue
        w = np.array(way)
        run = [(-820, -9), (-640, -3), (-470, -0.4), (-300, 0), (-90, 0.3), (-30, -0.6), (6, -5), (34, -11)]
        crowd.air(f"ola-{k}", [(*(p + w * s), z) for s, z in run], 60, 5)
        for j in range(2):
            crowd.move(f"ola-{'ab'[(k + j) % 2]}", f"ola-{k}", 61 * k + 410 * j, 0, 9.5, "olas", k + j)
        k += 1
    # Donde pegan contra la costa, espuma que salta.
    for start, way, size in (((-105, -900), (0, 1), 34), ((30, -900), (0, 1), 40), ((-560, -2500), (0, 1), 60), ((420, -2500), (0, 1), 55), ((1500, -3000), (0, 1), 70), ((-2100, -3200), (0, 1), 75)):
        p = landfall(relief, start, way)
        if p is not None:
            crowd.emit("spray", (*p, 0), "olas", size=size, height=size * 0.42)
    # Olivos cubiertos de ceniza alrededor de la ciudad.
    (cx, cy), reach = P.DRIFT["at"], P.DRIFT["reach"]
    done = []
    for _ in range(4000):
        x, y = rng.uniform(cx - reach, cx + reach), rng.uniform(cy - reach, cy + reach)
        if len(done) >= 80 or np.hypot(x - cx, y - cy) > reach - 24 or before(x, y) < 5 or any(np.hypot(x - a, y - b) < 7 for a, b in done):
            continue
        z = crowd.floor(x, y)
        if z < float(dump(x, y)) + 0.8:
            done.append((x, y))
            crowd.put(f"olivo-ceniza-{'ab'[len(done) % 2]}", x, y, None, "pomez", rng.uniform(0.8, 1.2), z - 0.9)
