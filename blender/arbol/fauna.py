"""Modelos que se repiten en `nordico`: ramilletes de hojas de fresno, seres de las Eddas y lo de la granja."""

import numpy as np

import plan as P  # noqa: F401
from comun import life
from comun.life import add
from comun.place import DATA
from comun.shapes import Part, srgb
from life import mirrored, trimmed

# --- Hojas ------------------------------------------------------------------------------------------
GREENS = [(112, 134, 98), (134, 152, 104), (152, 166, 108), (176, 180, 116)]  # se multiplica por la imagen de hojas
LEANS = (18, 52, 88)  # cuánto se inclina el ramillete, según mire arriba, de costado o abajo
life.SKINS["ash"] = ("follaje", 140.0)


def spray(seed, tone, lean):
    """Ramillete de hojas de un metro de ancho: hojas largas que salen de un punto y caen por la punta. Mira hacia +X, inclinado `lean` grados."""
    rng = np.random.default_rng(seed)
    p, c = Part(), np.array(srgb(*tone))
    a = np.radians(lean)
    turn = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])  # lleva el eje de la vertical hacia +X
    for ring, (many, lift, size) in enumerate(((7, 14, 0.56), (4, 48, 0.44))):
        for k in range(many):
            t = (k + 0.5 * ring + rng.uniform(-0.25, 0.25)) / many * 2 * np.pi
            up, long, wide = np.radians(lift + rng.normal(0, 9)), size * rng.uniform(0.82, 1.18), rng.uniform(0.105, 0.150)
            d, s = np.array([np.cos(t), np.sin(t), 0]), np.array([-np.sin(t), np.cos(t), 0])
            at = lambda far, down: d * (long * far * np.cos(up)) + np.array([0, 0, long * (far * np.sin(up) - down)])  # noqa: E731
            base, rib, tip = at(0.05, 0.02), at(0.52, 0.02), at(1.0, 0.24 + 0.10 * rng.random())
            fold = np.array([0, 0, 0.035])
            q = np.array([base, rib - s * wide - fold, rib + s * wide - fold, tip, rib]) @ turn.T
            shade = rng.uniform(0.86, 1.14) * (1.0 if ring else 0.93)
            p.add(q, [(0, 1, 4), (0, 4, 2), (1, 3, 4), (4, 3, 2)], [tuple(np.clip(c * shade * k, 0, 1)) for k in (0.66, 0.72, 1.02, 1.12)])
    return p


for _g, _tone in enumerate(GREENS):
    for _l, _lean in enumerate(LEANS):
        add(f"ash-{_g}{_l}", trimmed(lambda g=_g, t=_tone, a=_lean, l=_l: spray(500 + 10 * g + l, t, a)), reach=0.35)
life.PROBE["ash"] = 0.72
life.SKINS["stone"] = ("rock", 45.0)


# --- Lo esculpido (`seres.py`) ----------------------------------------------------------------------
_MADE = np.load(DATA / "n-seres.npz") if (DATA / "n-seres.npz").exists() else {}
INKS = ["skin", "hair", "cloth", "stone", "wood", "fur", "belly", "dark", "fruit", "lid"]


def sculpted(name, **tones):
    """Una figura de `n-seres.npz`. Cada color varía un poco de una cara a otra: así no parece de plástico."""
    rng = np.random.default_rng(4)
    p, ink = Part(), _MADE[f"{name}_ink"]
    look = np.array([srgb(*tones.get(q, (24, 20, 20))) for q in INKS])
    c = look[ink] * rng.uniform(0.90, 1.10, (len(ink), 1))
    p.add(_MADE[f"{name}_v"], _MADE[f"{name}_f"].tolist(), [tuple(np.clip(q, 0, 1)) for q in c])
    return p


def feathered():
    """El águila con las alas a medio abrir: plumas largas que cuelgan del brazo, y otra fila más corta por delante."""
    p = sculpted("aguila", fur=(94, 66, 44), belly=(176, 132, 78), fruit=(234, 176, 58), lid=(246, 196, 70), cloth=(228, 220, 204), stone=(98, 112, 128), dark=(26, 22, 20))
    rng = np.random.default_rng(12)
    arm = np.array([(0.02, 0.115, 0.66), (0.055, 0.30, 0.815), (0.075, 0.50, 0.945), (0.035, 0.68, 0.965), (-0.02, 0.80, 0.935)])
    s = np.linspace(0, 1, len(arm))
    on = lambda t: np.array([np.interp(t, s, arm[:, k]) for k in range(3)])  # noqa: E731
    brown, tan = np.array(srgb(74, 52, 36)), np.array(srgb(128, 92, 58))
    for side in (-1, 1):
        flip = np.array([1, side, 1])
        p.tube(arm * flip, [0.050, 0.046, 0.038, 0.026, 0.012], 7, tuple(tan * 0.9))
        for row, (many, size, ahead, tone) in enumerate(((19, 1.0, 0.0, brown), (15, 0.52, 0.018, (brown + tan) / 2), (13, 0.26, 0.030, tan))):
            for k in range(many):
                t = (k + 0.35) / many
                root = on(t) + [ahead, 0, 0.012 * row]
                down = np.array([-0.30 + 0.16 * t, 0.04 + 1.02 * max(t - 0.42, 0) ** 1.2 * 1.75, -0.95 + 0.92 * max(t - 0.42, 0) ** 1.4 * 1.55])
                down /= np.linalg.norm(down)
                long = size * (0.40 + 0.24 * np.sin(np.pi * min(t * 0.92 + 0.10, 1))) * rng.uniform(0.95, 1.05)
                out = np.cross(down, [1.0, 0, 0])
                out /= np.linalg.norm(out)
                face = np.cross(out, down)
                wide = (0.036 if row == 0 else 0.040) * (1 - 0.25 * t)
                q = [root - out * wide * 0.6, root + out * wide * 0.6, root + down * long * 0.55 + out * wide, root + down * long * 0.55 - out * wide, root + down * long + out * wide * 0.25, root + down * long * 0.55 + face * 0.012, root + face * 0.010]
                f = [(0, 6, 5, 3), (6, 1, 2, 5), (3, 5, 4), (5, 2, 4)]
                c = tone * rng.uniform(0.85, 1.12)
                tones = [tuple(c), tuple(c * 0.90), tuple(c * 0.66), tuple(c * 0.60)]
                p.add(np.array(q) * flip, f if side > 0 else [tuple(reversed(g)) for g in f], tones)
    return p


if _MADE:
    PALE = (232, 190, 164)
    add("norn-urd", trimmed(lambda: sculpted("norna-cubo", skin=PALE, hair=(196, 184, 170), cloth=(140, 62, 48), stone=(78, 68, 64), wood=(140, 104, 66), lid=(214, 230, 236))), probe=2.1, motion={}, reach=0.5)
    add("norn-verdandi", trimmed(lambda: sculpted("norna-barro", skin=PALE, hair=(188, 138, 72), cloth=(80, 100, 124), stone=(172, 156, 126), lid=(246, 243, 232))), probe=2.1, motion={}, reach=0.5)
    add("norn-skuld", trimmed(lambda: sculpted("norna-talla", skin=PALE, hair=(110, 74, 50), cloth=(118, 120, 82), stone=(116, 74, 56), wood=(196, 160, 112))), probe=2.1, motion={}, reach=0.5)
    add("swan", trimmed(lambda: sculpted("cisne", cloth=(244, 244, 240), fruit=(236, 128, 44), dark=(24, 22, 22))), probe=1.3, motion={"HOVER": "0.012", "PACE": "0.7"}, reach=0.4)
    add("ratatosk", trimmed(lambda: sculpted("ratatosk", fur=(150, 86, 56), hair=(104, 58, 40), belly=(232, 212, 184), dark=(24, 18, 16))), probe=0.7, motion={"HOVER": "3.0", "PACE": "0.13"}, reach=0.4)
    add("stag-a", trimmed(lambda: sculpted("ciervo", fur=(150, 114, 84), hair=(108, 82, 62), belly=(206, 184, 154), wood=(204, 184, 150), dark=(34, 26, 24))), probe=2.7, motion={}, reach=0.6)
    add("stag-b", trimmed(lambda: mirrored(sculpted("ciervo", fur=(132, 100, 74), hair=(90, 70, 54), belly=(194, 172, 142), wood=(190, 166, 130), dark=(34, 26, 24)))), probe=2.7, motion={}, reach=0.6)
    add("eagle", trimmed(feathered), probe=1.25, motion={"FLAP": "0.14", "PACE": "0.10"}, reach=0.4)


# --- La isla y el valle -----------------------------------------------------------------------------
def rockling(seed=0, tone=(186, 208, 228)):
    """Piedra suelta de un metro."""
    return Part().blob((0, 0, 0.18), (0.50, 0.42, 0.36), 0.24, seed, srgb(*tone), 4, 7)


def birch(seed=0, height=6.0):
    """Abedul de Islandia: bajo, torcido, de varios troncos claros, y la copa hecha de matas pequeñas de hojas."""
    rng = np.random.default_rng(seed)
    p = Part()
    white, high, low = (np.array(srgb(*c)) for c in ((190, 184, 172), (104, 122, 60), (46, 60, 32)))
    lean = rng.uniform(-0.09, 0.09, 2) * height
    for a in rng.uniform(0, 2 * np.pi) + np.arange(3) * 2.1:
        d = np.array([np.cos(a), np.sin(a), 0]) * height
        up = np.array([*lean, 0])
        p.tube([d * 0.02, d * 0.07 + up * 0.4 + [0, 0, 0.34 * height], d * 0.17 + up + [0, 0, 0.72 * height]], [0.13, 0.09, 0.04], 3, tuple(white * rng.uniform(0.7, 1.05)), caps=False)
    faces = [(i, j, 4) for i, j in ((0, 1), (1, 2), (2, 3), (3, 0))] + [(j, i, 5) for i, j in ((0, 1), (1, 2), (2, 3), (3, 0))]
    many = 29
    for k in range(many):
        h = 1 - 2 * (k + 0.5) / many  # repartidas por un huevo, de arriba abajo
        a = k * 2.39996 + rng.uniform(-0.4, 0.4)
        out = rng.uniform(0.55, 1.08) * np.sqrt(1 - h * h) * rng.choice([1.0, 1.0, 1.22])
        c = np.array([*lean, 0]) * (0.8 + 0.3 * h) + np.array([0.33 * np.cos(a) * out, 0.33 * np.sin(a) * out, 0.58 + 0.36 * h]) * height
        r = height * rng.uniform(0.085, 0.135)
        way = np.array([[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0], [0, 0, 0.62], [0, 0, -0.6]]) * rng.uniform(0.7, 1.4, (6, 1))
        t, s = rng.uniform(0, 2 * np.pi), rng.uniform(-0.5, 0.5)
        turn = np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, np.cos(s), -np.sin(s)], [0, np.sin(s), np.cos(s)]])
        tone = low + (high - low) * np.clip(0.50 + 0.42 * h + rng.normal(0, 0.20), 0, 1.2)
        p.add([tuple(c + turn @ q * r) for q in way], faces, tuple(tone))
    return p


def tuft(seed=0):
    """Mata baja de sauce o de brezo, de un metro."""
    rng = np.random.default_rng(seed)
    p = Part()
    for k in range(2):
        a = 3.1 * k + rng.uniform(0, 1)
        tone = [(116, 124, 62), (128, 98, 62), (98, 112, 62)][(seed + k) % 3]
        p.blob((0.28 * np.cos(a), 0.28 * np.sin(a), 0.16), (0.36, 0.34, 0.30), 0.28, seed + k, tuple(np.array(srgb(*tone)) * rng.uniform(0.85, 1.12)), 3, 6)
    return p


for _k in range(3):
    add(f"seat-{_k}", trimmed(lambda k=_k: sculpted(f"asiento-{k}", stone=(150, 149, 143), fur=(126, 130, 96))), probe=1.7, motion={}, reach=0.6)
    add(f"stone-{_k}", trimmed(lambda k=_k: rockling(k)), probe=0.8, motion={}, reach=0.4)
    add(f"chalk-{_k}", trimmed(lambda k=_k: rockling(10 + k, (236, 232, 220))), probe=0.8, motion={}, reach=0.4)
    add(f"tuft-{_k}", trimmed(lambda k=_k: tuft(k)), probe=0.7, motion={"SWAY": ""}, reach=0.5)
for _k in range(4):
    add(f"tree-birch-{_k}", lambda k=_k: birch(30 + k, (4.8, 6.0, 7.4, 5.4)[k]), probe=10.5, reach=2.0)

# --- La gente y el ganado de la granja ----------------------------------------------------------------
_SKINS = [srgb(226, 184, 156), srgb(214, 168, 138), srgb(234, 198, 172)]
_DYES = [srgb(116, 82, 58), srgb(82, 92, 104), srgb(140, 118, 84), srgb(96, 104, 66), srgb(148, 70, 52)]
for _k, _pose in enumerate(("walk", "stand", "work", "carry", "staff")):
    add(f"man-reyk-{_pose}", lambda k=_k, q=_pose: life.person(q, "tunic", k, _SKINS[k % 3], _DYES[k], srgb(120, 86, 54), "wood"), probe=2.7 if _pose == "carry" else 2.1, motion={"WORK": ""} if _pose == "work" else None)
for _k, _pose in enumerate(("walk", "stand", "carry")):
    add(f"woman-reyk-{_pose}", lambda k=_k, q=_pose: life.person(q, "gown", k + 5, _SKINS[(k + 1) % 3], _DYES[(k * 2 + 4) % 5], srgb(176, 140, 90), "basket"), probe=2.7 if _pose == "carry" else 2.1)
for _k, (_tone, _face) in enumerate((((226, 218, 200), (222, 212, 192)), ((228, 220, 204), (64, 52, 46)), ((96, 76, 62), (70, 54, 46)))):
    add(f"sheep-reyk-{_k}", lambda t=_tone, f=_face: life.beast(1.0, 0.78, 0.56, srgb(*t), srgb(*f), (0.34, 0.20), 0.40, horns=0.17), probe=1.2)
add("cow-reyk", lambda: life.beast(1.9, 1.22, 0.70, srgb(112, 82, 62), srgb(200, 186, 166), (0.40, 0.16), 0.42, horns=0.26), probe=1.8)
add("horse-reyk-0", lambda: life.beast(1.75, 1.34, 0.56, srgb(150, 106, 66), srgb(122, 86, 56), (0.40, 0.40), 0.44, ears=0.10), probe=2.0)
add("horse-reyk-1", lambda: life.beast(1.75, 1.34, 0.56, srgb(196, 184, 166), srgb(150, 138, 124), (0.44, 0.24), 0.44, ears=0.10), probe=2.0)
