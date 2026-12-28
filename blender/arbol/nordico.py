"""El fresno Yggdrasil sobre el valle de Reykholt: monta la versión `nordico`."""

import json

import numpy as np

import fauna  # noqa: F401
import granja
import mallas
import plan as P
from comun.ground import Relief, terrain
from comun.place import DATA
from comun.scatter import Crowd
from comun.shapes import Part, glowing, srgb, to_object
from pemon import skinned

# Archivo, imagen, pieza y cuánto detalle de luz recibe por metro. A la copa le basta poco: la tapan las hojas.
WORKS = [
    ("tronco", "corteza", "fresno", 1.0),
    ("ramas", "corteza", "fresno", 0.8),
    ("copa", "follaje", "fresno", 0.40),
    ("cielo", "corteza", "urd", 1.0),
    ("mimir", "corteza", "mimir", 1.0),
    ("niflheim", "corteza", "niflheim", 1.0),
    ("nieve", "plain", "mimir", 1.0),
    ("nevada", "plain", "mimir", 0.45),
    ("fondo", "rock", "valle", 0.16),
    ("isla", "rock", "urd", 1.2),
    ("prado", "turba", "urd", 1.2),
    ("hielo", "plain", "mimir", 1.1),
    ("serpientes", "escamas", "niflheim", 1.6),
    ("cabeza", "escamas", "niflheim", 3.0),
    ("dientes", "plain", "niflheim", 2.0),
]
SITES = json.loads((DATA / "n-sitios.json").read_text()) if (DATA / "n-sitios.json").exists() else {}
heading = lambda bearing: 90 - bearing  # noqa: E731  de rumbo a giro


def leaves(crowd):
    """Los ramilletes que cubren la copa."""
    d = np.load(DATA / "n-hojas.npz")
    rng = np.random.default_rng(3)
    kinds = np.digitize(d["tone"], [0.30, 0.58, 0.86])
    leans = np.digitize(-d["way"][:, 2], [-0.66, -0.15])
    edge, crowd.margin = crowd.margin, -200.0  # la copa sale un poco del disco
    for at, size, k, l, tone, way in zip(d["at"], d["size"], kinds, leans, d["tone"], d["way"]):
        turn = np.degrees(np.arctan2(way[1], way[0])) + rng.normal(0, 14)
        probe = tuple(way * size * 1.1 + np.array([0, 0, 0.7 * size]))
        crowd.put(f"ash-{k}{l}", at[0], at[1], turn, "fresno", (size, size, size * rng.uniform(0.9, 1.15)), at[2], 0.84 + 0.34 * tone * rng.uniform(0.8, 1.2), probe=probe)
    crowd.margin = edge


def river():
    """El río, de este a oeste, con la bajada que tiene el valle. Acaba justo en el corte del disco."""
    d = np.load(DATA / "rio-nordico.npz")
    line, level = d["line"], d["level"]
    side = np.gradient(line, axis=0)
    side = np.c_[-side[:, 1], side[:, 0]] / np.linalg.norm(side, axis=1, keepdims=True)
    lanes = []
    for off in (-19, -6, 6, 19):
        p = np.c_[line + side * off, level]
        r = np.hypot(p[:, 0], p[:, 1])
        inside = np.nonzero(r < P.RADIUS)[0]
        a, b = inside[0], inside[-1]
        ends = []
        for i, j in ((a, a - 1), (b, b + 1)):
            t = (P.RADIUS - 0.2 - r[i]) / (r[j] - r[i])
            ends.append(p[i] + (p[j] - p[i]) * t)
        q = np.r_[[ends[0]], p[inside], [ends[1]]]
        run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        s = np.linspace(0, run[-1], 190)
        lanes.append(np.stack([np.interp(s, run, q[:, k]) for k in range(3)], 1))
    grid = np.stack(lanes, 1)
    to_object(Part().sheet(grid, flip=True), "rio", "water", "valle")


def fountains(crowd, relief):
    """El agua de las dos fuentes, sus piedras, los asientos de los dioses, las tres mujeres y los cisnes."""
    ix, iy, iz = P.ISLAND
    disc = lambda x, y, r, z: Part().add([(x + r * np.cos(a), y + r * np.sin(a) * 0.96, z) for a in np.arange(40) / 40 * 2 * np.pi], [tuple(range(40))], srgb(172, 214, 224))  # noqa: E731
    to_object(disc(ix, iy, 39.5, iz - 4.2), "fuente-urd", "fuente", "urd", density=0.6)
    wx, wy = P.WELL
    pond = Part().add([(wx + 78 * np.cos(a), wy + 64 * np.sin(a), SITES["pozo"]) for a in np.arange(48) / 48 * 2 * np.pi], [tuple(range(48))], srgb(172, 214, 224))
    to_object(pond, "pozo-mimir", "fuente", "mimir", density=0.6)
    rng = np.random.default_rng(17)
    crowd.sky = 1240.0
    for k in range(26):
        a = (k + rng.uniform(-0.25, 0.25)) / 26 * 2 * np.pi
        size = rng.uniform(6, 12)
        x, y = ix + (44 + rng.uniform(-1, 3)) * np.cos(a), iy + (43 + rng.uniform(-1, 3)) * np.sin(a)
        crowd.put(f"{'chalk' if rng.random() < 0.55 else 'stone'}-{rng.integers(3)}", x, y, None, "urd", size, crowd.floor(x, y) - 0.15 * size, probe=(0, 0, size))
    for k in range(12):
        a = np.radians(24 + 26.5 * k)  # el corro queda abierto por donde llega el puente
        x, y = ix + 148 * np.sin(a) * 1.04, iy + 118 * np.cos(a)
        if crowd.floor(x, y) > iz + 14:  # ahí asoma la raíz
            continue
        crowd.put(f"seat-{k % 3}", x, y, heading(np.degrees(np.arctan2(ix - x, iy - y))), "urd", 19.0, crowd.floor(x, y) - 1.0)
    for kind, (dx, dy), bearing, size in (("norn-urd", (-66, 16), 292, 35), ("norn-verdandi", (-46, -52), 330, 34), ("norn-skuld", (6, -72), 200, 34)):
        x, y = ix + dx, iy + dy
        crowd.put(kind, x, y, heading(bearing), "urd", size, crowd.floor(x, y) - 0.6)
    for dx, dy, bearing in ((12, -9, 235), (-6, 15, 120)):
        crowd.put("swan", ix + dx, iy + dy, heading(bearing), "urd", 31.0, iz - 4.2)
    for _ in range(46):  # matas, para la escala
        a, r = rng.uniform(0, 2 * np.pi), rng.uniform(0.40, 0.86)
        x, y = ix + 252 * r * np.cos(a), iy + 212 * r * np.sin(a)
        crowd.put(f"tuft-{rng.integers(3)}", x, y, None, "urd", rng.uniform(4, 9), crowd.floor(x, y) - 0.6)
    crowd.sky = 205.0


def bridge(crowd, relief):
    """El arcoíris: tres bandas, y el rojo arde."""
    ix, iy, iz = P.ISLAND
    a, b = np.array([-60.0, -1290.0, float(relief.height(-60, -1290)) - 3]), np.array([ix - 26, iy - 168, SITES["puente"]])
    t = np.linspace(0, 1, 73)
    line = a + (b - a) * t[:, None] + np.outer(430 * np.sin(np.pi * t) * (1 - 0.35 * t), [0, 0, 1.0])
    d = np.gradient(line, axis=0)
    side = np.cross(d, [0, 0, 1.0])
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    up = np.cross(side, d)
    up /= np.linalg.norm(up, axis=1, keepdims=True)
    # Cada color son ocho franjas que pasan poco a poco al siguiente, como en el cielo.
    bands = (("rojo", ((160, 40, 34), (200, 54, 36), (218, 72, 42), (214, 92, 54)), 0.45), ("verde", ((112, 160, 86), (82, 162, 88), (66, 150, 92), (60, 136, 100)), 0.22),
             ("azul", ((62, 122, 168), (58, 102, 176), (62, 86, 166), (72, 76, 148)), 0.22))
    for k, (name, tones, own) in enumerate(bands):
        part = Part()
        for j in range(8):
            tone = [np.interp((j + 0.5) / 2 - 0.5, range(4), q) for q in zip(*tones)]
            low, high = (k - 1.5 + j / 8) * 17, (k - 1.5 + (j + 1) / 8) * 17
            part.sheet([[p + s * low + u * 1.3, p + s * high + u * 1.3] for p, s, u in zip(line, side, up)], glowing(*tone, own=own))
            part.sheet([[p + s * high - u * 1.3, p + s * low - u * 1.3] for p, s, u in zip(line, side, up)], glowing(*tone, own=own))
        for w, way in ((k - 1.5, 1), (k - 0.5, -1)):  # los cantos
            if abs(w) > 1:
                g = [[p + s * w * 17 - u * 1.3 * way, p + s * w * 17 + u * 1.3 * way] for p, s, u in zip(line, side, up)]
                part.sheet(g, glowing(*tones[0 if way > 0 else -1], own=own))
        to_object(part, f"arco-{name}", "plain", "puente", smooth=False, density=0.4)
    for i, tall, wide in ((2, 21, 9), (6, 16, 8), (9, 19, 8), (13, 15, 7), (17, 18, 8), (22, 14, 7), (27, 17, 8), (33, 14, 7), (39, 17, 8), (46, 13, 7), (53, 15, 7), (61, 12, 6)):
        p = line[i] + side[i] * (-21)
        crowd.emit("fire", tuple(p + [0, 0, 1]), "puente", size=wide, height=tall, light=0)


def creatures(crowd):
    """Los animales que viven en el árbol. `seres.py sitios` busca dónde se posan."""
    x, y, z = SITES["aguila"]["at"]
    crowd.put("eagle", x, y, heading(SITES["aguila"]["face"]), "aguila", 80.0, z)
    x, y, z = SITES["ratatosk"]["at"]
    crowd.put("ratatosk", x, y, heading(SITES["ratatosk"]["face"]), "ratatosk", 36.0, z, probe=tuple(np.array(SITES["ratatosk"]["out"]) * 30 + [0, 0, 26]))
    for k, q in enumerate(SITES["ciervos"]):
        crowd.put(f"stag-{'ab'[k % 2]}", *q["at"][:2], heading(q["face"]), "ciervos", 42.0, q["at"][2])


def farm(crowd, relief):
    class Drawn:
        """El suelo tal como se dibuja, con sus triángulos grandes: lo bajo tiene que apoyarse en él y no en las alturas finas."""

        height = staticmethod(np.vectorize(crowd.floor))

    relief = Drawn
    granja.foundations(relief)
    vents = granja.standing(relief)
    crowd.graph.update()
    for x, y, z in vents[:4]:
        crowd.emit("smoke", (x, y, z), "casas", size=0.7, height=26, wind=(0.35, 0.18), amount=0.8)
    warm, spring = granja.pool(relief)
    crowd.graph.update()
    crowd.emit("steam", warm, "poza", size=3.2, height=9, wind=(0.3, 0.15), amount=0.9)
    crowd.emit("steam", spring, "poza", size=2.6, height=13, wind=(0.3, 0.15), amount=1.1)


def living(crowd):
    """Gente y ganado a tamaño real, abedules en la ladera y matas en el valle."""
    top = 80.0
    for kind, x, y, turn in (("man-reyk-stand", -30, -262, 40), ("woman-reyk-stand", -28.4, -261, 200), ("man-reyk-work", 10, -249, 120), ("man-reyk-work", 72, -196, 10), ("woman-reyk-carry", -4, -266, 300),
                             ("man-reyk-carry", 14, -274, 80), ("man-reyk-staff", 17, -322, 20), ("man-reyk-stand", 25.5, -313.5, 230), ("woman-reyk-stand", 78, -199, 170), ("man-reyk-staff", -110, -330, 100)):
        crowd.put(kind, x, y, turn, "casas", top=top)
    crowd.path("camino", [(-8, -278), (-30, -420), (-90, -610), (-118, -735)], step=9)
    crowd.path("ladera", [(-34, -248), (-210, -230), (-520, -330), (-800, -390)], step=9)
    crowd.walkers(3, "camino", ["man-reyk-walk", "woman-reyk-walk"], "casas")
    crowd.walkers(2, "ladera", ["man-reyk-walk", "woman-reyk-walk"], "casas")
    crowd.spread(20, ((-150, -345), (-70, -285)), ["sheep-reyk-0", "sheep-reyk-0", "sheep-reyk-1", "sheep-reyk-2"], "casas", gap=3.0, top=top)
    crowd.spread(12, ((70, -330), (160, -260)), ["sheep-reyk-0", "sheep-reyk-1", "sheep-reyk-0"], "casas", gap=3.5, top=top)
    crowd.spread(8, ((48, -232), (110, -205)), ["cow-reyk"], "casas", gap=5.0, top=top, ok=lambda x, y: not (60 < x < 110 and y > -220))
    crowd.spread(6, ((-130, -240), (-70, -205)), ["horse-reyk-0", "horse-reyk-1"], "casas", gap=5.0, top=top)
    clear = lambda x, y: np.hypot(x - P.ASH["at"][0], y - P.ASH["at"][1]) > 300  # noqa: E731
    woods = lambda x, y: float(np.exp(-(((x - 900) / 330) ** 2) - ((y - 880) / 300) ** 2)) + 0.45 * float(np.exp(-(((x + 420) / 260) ** 2) - ((y - 1220) / 150) ** 2))  # noqa: E731
    many = crowd.grow(540, [f"tree-birch-{k}" for k in range(4)], "abedules", ok=lambda x, y: clear(x, y) and woods(x, y), gap=4.6, cluster=0.88, reach=14, scale=(0.75, 1.15), clear=False)
    print("ABEDULES", many)
    g = crowd.relief
    open_ = lambda x, y: (float(g.sample(g.river, x, y)) < -40) * (float(g.sample(g.ice, x, y)) < -60) * clear(x, y) * (0.25 + 1.6 * float(np.exp(-(((x - 10) / 420) ** 2) - ((y + 300) / 300) ** 2)))  # noqa: E731
    meadow = lambda x, y: np.hypot((x - P.FARM[0] - 14) / 178, (y - P.FARM[1] - 6) / 124) > 1  # noqa: E731
    crowd.grow(620, [f"tuft-{k}" for k in range(3)], "valle", ok=lambda x, y: open_(x, y) * meadow(x, y), gap=4, cluster=0.8, reach=16, scale=(0.9, 2.2), clear=False)


def airs(crowd):
    """Bruma en el hielo y donde la raíz baja a Niflheim, «hogar de niebla», y un anillo de nubes por debajo de la copa, que da la medida del tronco."""
    crowd.emit("mist", (P.WELL[0], P.WELL[1], SITES["pozo"] + 16), "mimir", size=250, height=26, hole=60, amount=0.5)
    # Esta llega además hasta donde llegan las serpientes: la página mide por los emisores lo que sobresale del disco, y sin ella las cortaba.
    crowd.emit("mist", (-840, -1120, float(crowd.relief.height(-840, -1120)) + 10), "niflheim", size=310, height=32, amount=0.45)
    crowd.emit("mist", (P.ASH["at"][0], P.ASH["at"][1], 905), "fresno", size=720, height=95, hole=230, amount=0.75)


def tidy(crowd):
    """Las hojas, en medios metros y con dieciséis giros, ordenadas por sitio: no se nota, y pesan la mitad al descargarlas."""

    def near(at, cell=32):
        q = [int((at[0] + 2200) // cell), int((at[1] + 2200) // cell), int(at[2] // cell)]
        return sum(((q[k] >> b) & 1) << (3 * b + k) for b in range(10) for k in range(3))

    for i in crowd.items:
        if str(i["kind"]).startswith("ash-"):
            i["at"] = tuple(round(float(a) * 2) / 2 for a in i["at"])
            i["scale"] = tuple(round(float(s) * 2) / 2 for s in i["scale"])
            i["turn"] = float(round(float(i["turn"]) / 22.5) * 22.5 % 360)
    crowd.items.sort(key=lambda i: (str(i["kind"]), i["piece"], i["turn"] if str(i["kind"]).startswith("ash-") else 0.0, near(i["at"])))


def build():
    relief = Relief("nordico")
    terrain("nordico", "valle")
    river()
    for name, image, piece, density in WORKS:
        mallas.load(DATA / f"n-{name}.npz", name, image, piece)["density"] = density
    crowd = Crowd(relief, 7, water=0.0)
    crowd.sky = 205.0  # por debajo de la copa: si no, todo se apoyaría en ella
    fountains(crowd, relief)
    bridge(crowd, relief)
    farm(crowd, relief)
    leaves(crowd)
    creatures(crowd)
    living(crowd)
    airs(crowd)
    tidy(crowd)
    crowd.glow = skinned
    return crowd
