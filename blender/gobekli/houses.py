"""Las casas redondas: muro de piedra y barro, puerta baja y azotea con lo de cada día encima.

De las halladas quedan anillos de unos 35 cm: eso es la pieza `casas`, y lo que sube desde ahí, `completado`.
Las demás siguen el dibujo de los excavadores y son enteras de la pieza `aldea`.
"""

from math import cos, pi, sin

import numpy as np

import copies
import plan as P
import walls as W
from works import Kit, band, edge_stones, fallen, mud_roof, outside, slab

HIGH, DOOR, FOUND = 2.05, 1.22, 0.36
ROOFS = []  # azoteas: centro, radio, función de altura y pieza. Aquí se sienta gente


def outline(h, rng):
    """Planta redonda pero torcida, distinta en cada casa."""
    b = np.radians(np.arange(0, 360, W.Ring.STEP))
    r = h["diametro"] / 2
    wave = rng.uniform(0.03, 0.10) * np.sin(2 * b + rng.uniform(0, 6)) + sum(rng.uniform(0.015, 0.05) / k**0.5 * np.sin(k * b + rng.uniform(0, 6)) for k in (3, 4, 6))
    thick = 0.40 + 0.05 * np.sin(3 * b + rng.uniform(0, 6)) + 0.03 * np.sin(7 * b)
    return W.Ring((h["e"], h["n"]), r * (1 + wave), r * (1 + wave) + thick)


def facing_way(h, rng):
    """Hacia dónde da la puerta: hacia el camino o el patio, casi siempre al sur o al este."""
    return h.get("puerta", rng.choice([95, 130, 160, 185, 205]) + rng.uniform(-14, 14))


def house(outer, inner, h, relief, rng, k):
    """Una casa entera. `outer` recoge lo que se ve por fuera e `inner`, lo de dentro, que lleva menos detalle de luz."""
    ring = outline(h, rng)
    ground = float(relief.height(h["e"], h["n"]))
    top = ground + HIGH + rng.uniform(-0.28, 0.26) + 0.04 * max(0, h["diametro"] - 4)
    piece, over = ("casas", "completado") if h["hallada"] else ("aldea", "aldea")
    door = facing_way(h, rng)
    half = np.degrees(0.35 / (h["diametro"] / 2 + 0.4))
    a, b = door + half, door - half + 360
    seed = 700 + 7 * k
    tone = np.array([1.0, 0.985, 0.96]) * rng.uniform(0.92, 1.04)

    def wall(low, high, who, b0, b1, seed):
        """Piedra por fuera, de `low` a `high`, y por dentro."""
        line, cut, fit = ring.piece("out", b0, b1, seed)
        foot = outside(line, relief) if low is None else (lambda s: low + 0 * np.asarray(s, float))
        W.plain(outer.mesh(who), line, foot, lambda s: high + (0.10 if high == top else 0) + 0 * np.asarray(s, float), seed=seed, keep=cut, fit=fit, tone=tone, wave=0.07, cell=0.62, batter=0.07)
        line, cut, fit = ring.piece("in", b0, b1, seed + 1)
        W.plain(inner.mesh(who, "barro"), line, lambda s: (ground - 0.1 if low is None else low) + 0 * np.asarray(s, float), lambda s: high + 0 * np.asarray(s, float), seed=seed + 1, keep=cut, tone=(0.95, 0.92, 0.88), cell=0.90, tile=P.TILES["barro"])

    def cheek(low, high, who):
        """Los lados de la puerta."""
        for p, q in ((ring.at("out", [a])[0], ring.at("in", [a])[0]), (ring.at("in", [b])[0], ring.at("out", [b])[0])):
            W.plain(outer.mesh(who), W.Line([p, q]), lambda s: low + 0 * np.asarray(s, float), lambda s: high + 0 * np.asarray(s, float), seed=seed + 3, tone=tone * 0.95, wave=0.02)

    if h["hallada"]:
        wall(None, ground + FOUND, piece, a, b, seed)
        cheek(ground - 0.15, ground + FOUND, piece)
        line = ring.line("out", a, b)
        edge_stones(outer.part(piece), line, lambda x, y: ground + FOUND + 0 * np.asarray(x), rng, 0.5, side=0.18, size=(0.16, 0.34))
        W.strip(outer.mesh(piece), ring.at("in", np.linspace(a, b, 40)), ring.at("out", np.linspace(a, b, 40)), ground + FOUND - 0.04, seed=seed, tile=1.8, tone=(0.87, 0.81, 0.73))
        wall(ground + FOUND - 0.05, top, over, a, b, seed)
        cheek(ground + FOUND - 0.05, ground + DOOR + 0.05, over)
    else:
        wall(None, top, piece, a, b, seed)
        cheek(ground - 0.15, ground + DOOR + 0.05, piece)
    wall(ground + DOOR, top, over, door - half - 0.5, door + half + 0.5, seed + 2)
    # Enlucido de barro, comido por abajo.
    line, cut, fit = ring.piece("out", a, b, seed)
    much = rng.uniform(0.55, 1.75)
    low = lambda s: np.minimum(top - 0.1, ground + much + 0.42 * W.ripple(line.at(s)[0][:, 0] * 1.3, line.at(s)[0][:, 1] * 1.3, 0, seed + 5))  # noqa: E731
    W.plain(outer.mesh(over, "barro"), line, low, lambda s: top + 0.10 + 0 * np.asarray(s, float), seed=seed, keep=cut, wave=0.07, out=0.045, batter=0.07, tone=np.array([1.0, 0.98, 0.95]) * rng.uniform(0.95, 1.1), tile=P.TILES["barro"], cell=0.8, step=0.26)
    # Dintel de troncos y umbral.
    p, q = ring.at("out", [door - half * 1.5], 0.03)[0], ring.at("out", [door + half * 1.5], 0.03)[0]
    inward = (np.array([h["e"], h["n"]]) - (p + q) / 2) / np.linalg.norm(np.array([h["e"], h["n"]]) - (p + q) / 2)
    for i in range(3):
        a_, b_ = p + inward * 0.14 * i, q + inward * 0.14 * i
        copies.log((*a_, ground + DOOR + 0.03), (*b_, ground + DOOR + 0.05), over, 0.065, rng.uniform(0.85, 1.1), (*((b_ - a_) / 2 - inward * (0.30 + 0.14 * i)), 0.05))
    sill = np.vstack([ring.at("out", [door - half, door + half], 0.30), ring.at("in", [door + half, door - half])])
    slab(outer.mesh(piece, "caliza"), rng, sill, max(ground, float(relief.height(*ring.at("out", [door], 0.2)[0]))) + 0.05, 0.12, tilt=0.01)
    # Azotea: viguetas de rama que asoman, cañizo y barro con una caída suave.
    c, tilt = np.array([h["e"], h["n"]]), rng.normal(0, 0.026, 2)
    height = lambda x, y: top + 0.27 + (np.asarray(x) - c[0]) * tilt[0] + (np.asarray(y) - c[1]) * tilt[1] + 0.05 * np.clip(1 - np.hypot(np.asarray(x) - c[0], np.asarray(y) - c[1]) / (h["diametro"] / 2 + 0.4), 0, 1) + 0.035 * W.ripple(np.asarray(x) * 0.6, np.asarray(y) * 0.6, 0, seed + 9)  # noqa: E731
    edge = ring.at("out", np.arange(0, 360, 7.5), 0.13) + rng.normal(0, 0.05, (48, 2))
    holes = []
    if h.get("trampilla", rng.random() < 0.28):
        at = c + rng.uniform(-0.12, 0.12, 2) * h["diametro"]
        holes = [at + np.array([(-0.32, -0.32), (0.32, -0.32), (0.32, 0.32), (-0.32, 0.32)])]
        high = float(height(*at))
        copies.ladder((at[0], at[1] + 0.06, high - 0.42), (at[0], at[1] + 0.25, high + 0.9), over, 0.36, probe=(0, 0.1, 1.3))
    mud_roof(outer, over, edge, height, rng, seed + 6, holes=holes, tone=np.array([1.02, 1.0, 0.97]) * rng.uniform(0.96, 1.10), cell=0.95)
    turn = rng.uniform(0, pi)
    d, n = np.array([cos(turn), sin(turn)]), np.array([-sin(turn), cos(turn)])
    far = float(np.mean(ring.r["out"]))
    for off in np.arange(-far + 0.35, far - 0.25, 0.60):
        for way in (-1, 1):
            g = c + n * (off + rng.uniform(-0.06, 0.06))
            reach = np.sqrt(max(far**2 - off**2, 0.1))
            x = g + d * way * reach
            long = rng.uniform(0.28, 0.50)
            copies.log((*(x - d * way * 0.12), top + rng.uniform(0.0, 0.04)), (*(x + d * way * (long - 0.12)), top), over, rng.uniform(0.038, 0.058), rng.uniform(0.75, 1.15), (*(d * way * (long + 0.25)), 0.0))
    # Una escalera apoyada fuera en algunas, y piedras en el borde de otras.
    if not holes and rng.random() < 0.45:
        s = door + rng.choice([-1, 1]) * rng.uniform(55, 120)
        p, q = ring.at("out", [s], 0.85)[0], ring.at("out", [s], 0.10)[0]
        copies.ladder((*p, float(relief.height(*p)) - 0.05), (*q, top + 0.95), over, 0.36, probe=(*((p - q) * 0.6), 1.5))
    if rng.random() < 0.5:
        t = np.arange(0, 360, 18.0) + rng.uniform(-6, 6, 20)
        t = t[rng.random(20) < 0.6]
        p = ring.at("out", t, -0.08)
        W.loose(outer.part(over), np.c_[p, height(*p.T) - 0.03], rng, (0.14, 0.30))
    ROOFS.append({"at": tuple(c), "r": h["diametro"] / 2, "height": height, "piece": over, "door": door, "ground": ground, "hole": holes[0].mean(0) if holes else None, "found": h["hallada"], "far": far})
    fallen(outer.part(piece), ring.line("out", 0, 360), relief, rng, heaps=int(rng.integers(0, 2)), count=int(rng.integers(4, 11)), reach=1.1, size=(0.12, 0.34))


YARDS = [  # tapias bajas de patio: centro, radio, desde qué rumbo hasta cuál
    (-15.6, 12.2, 3.2, 200, 300), (-24.6, 17.8, 2.6, 215, 330), (18.0, 27.4, 3.0, 300, 400), (35.6, 14.0, 2.8, 30, 140), (7.6, 47.4, 2.6, 310, 400), (-27.0, 33.6, 2.6, 230, 340), (44.6, -6.6, 2.8, 40, 150), (-20.0, -8.6, 2.6, 160, 270),
]
SHADES = [(-16.2, 7.0, 20), (-15.5, -2.6, 70), (17.5, 18.2, 10), (28.2, 24.2, 60), (34.6, 1.6, 100), (6.0, 33.6, 0), (-23.5, 26.4, 45), (36.4, -14.4, 30)]


def village(relief):
    """Todas las casas, con sus patios y sombrajos."""
    outer, inner = Kit("casas"), Kit("casas-dentro")
    for k, h in enumerate(P.HOUSES):
        house(outer, inner, h, relief, np.random.default_rng(1000 + k), k)
    rng = np.random.default_rng(21)
    for k, (e, n, r, a, b) in enumerate(YARDS):
        t = np.arange(0, 360, W.Ring.STEP)
        wave = 1 + 0.05 * np.sin(np.radians(3 * t + 50 * k))
        ring = W.Ring((e, n), r * wave, r * wave + 0.36)
        z = float(np.mean(relief.height(*ring.at("out", np.linspace(a, b, 12)).T)))
        parts, q = [], a
        while q < b:
            w = min(rng.uniform(16, 34), b - q)
            parts.append((q, q + w, z + rng.uniform(0.45, 0.95), "aldea"))
            q += w
        band(outer, ring, parts, z - 0.35, relief, rng, 900 + k, fine_in=False, fine_out=False, stones=0.6)
    for k, (e, n, turn) in enumerate(SHADES):
        size = rng.uniform(0.92, 1.08)
        copies.put("sombrajo-a", (e, n, float(relief.height(e, n))), turn + 180 * (k % 3 == 0), "aldea", (size, size, rng.uniform(0.95, 1.05)), rng.uniform(0.9, 1.05))
    outer.build(0.5)
    inner.build(0.15)
