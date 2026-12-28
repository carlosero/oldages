"""La selva y la sabana: separa el suelo en dos por la orilla del bosque y levanta la selva lo que miden sus árboles.

    .venv/bin/python -I blender/arbol/selva.py      (después de paredes.py)

La orilla sale del mapa de vegetación de WorldCover. Las quebradas estrechas se quedan pintadas en el suelo y llevan
árboles sueltos.
"""

import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import plan as P  # noqa: E402
from campo import Noise, normals, scatter  # noqa: E402
from comun import place  # noqa: E402
from comun.fields import smoothstep  # noqa: E402
from vestir import clip, layers, mixed, refine, rim_of  # noqa: E402

place.choose("pemon")
OUT = place.DATA
RELIEF = np.load(OUT / "relief-pemon.npz")
STEP = 2 * P.HALF / (RELIEF["z"].shape[0] - 1)
TILE = 430.0


def sample(g, p):
    return ndi.map_coordinates(g, [(P.HALF - p[:, 1]) / STEP, (p[:, 0] + P.HALF) / STEP], order=1, mode="nearest")


def tall(p):
    """Metros que mide el bosque a cada altura: 28 en los valles y 10 al pie de las paredes."""
    return np.interp(p[:, 2], [1150, 1350, 1700, 2100], [28, 19, 16, 10]) + 4 * Noise(90)(p, 330, 2)


def main():
    d = np.load(OUT / "disco.npz")
    v, f = d["v"], d["f"]
    wood = ndi.gaussian_filter(RELIEF["forest"].astype(np.float32), 62 / STEP)
    rock = (RELIEF["top"] + RELIEF["wei"]) > 0.5
    # Al pie de las paredes el bosque llega hasta la roca: se acaba justo por detrás de su cara.
    near = ndi.distance_transform_edt(~rock) * STEP
    wood = wood[tuple(ndi.distance_transform_edt(near < 130, return_distances=False, return_indices=True))]
    # Fuera las manchas y los claros pequeños: ahí basta con árboles sueltos.
    for full, value in ((True, 0.30), (False, 0.70)):
        patch, many = ndi.label((wood > 0.5) == full)
        small = np.bincount(patch.ravel()) * STEP**2 < 90_000
        small[0] = False
        wood = np.where(small[patch], np.minimum(wood, value) if full else np.maximum(wood, value), wood)
    within = ndi.gaussian_filter((ndi.distance_transform_edt(rock) - ndi.distance_transform_edt(~rock)) * STEP, 1.5)
    wood = np.minimum(wood, 0.5 + (-12 - within) / 100)
    w = sample(wood, v)[f]
    long = np.linalg.norm(v[f] - v[np.roll(f, 1, 1)], axis=2).max(1)
    v, f = refine(v, f, (w.min(1) < 0.5) & (w.max(1) > 0.5) & (long > 110))
    w = 0.5 - sample(wood, v)
    out = {}
    for name, s in (("selva", w), ("sabana", -w)):
        v2, f2, fresh = clip_flat(v, f, s)
        out[name] = (v2, f2, fresh)
        print(name, len(v2), "puntos", len(f2), "triángulos")
    v2, f2, _ = out["sabana"]
    np.savez(OUT / "sabana.npz", v=v2, f=f2)

    v2, f2, fresh = out["selva"]
    base = v2.copy()
    v2[:, 2] += tall(v2)
    # El canto: donde se acaba el bosque, y en el borde del disco, una pared baja de árboles hasta el suelo.
    edge = rim_of(f2)
    ids, at = np.unique(edge, return_inverse=True)
    at = at.reshape(-1, 2) + len(v2)
    foot = base[ids] - [0, 0, 3]
    v3 = np.r_[v2, foot]
    skirt = np.concatenate([np.c_[edge[:, 1], edge[:, 0], at[:, 0]], np.c_[edge[:, 1], at[:, 0], at[:, 1]]])
    f3 = np.concatenate([f2, skirt])
    # Color: los verdes de la selva, más oscuros en las quebradas.
    hollow = sample(ndi.gaussian_filter(RELIEF["z"], 90 / STEP) - RELIEF["z"], v3)
    c = np.tile([0.150, 0.186, 0.165], (len(v3), 1))
    light = np.clip(0.5 + 0.44 * Noise(91)(v3, 1700, 2) + 0.46 * Noise(92)(v3, 380, 2) - hollow / 50, 0, 1)
    c = mixed(c, [0.262, 0.268, 0.190], smoothstep(0.52, 1.0, light))
    c = mixed(c, [0.082, 0.118, 0.118], smoothstep(0.48, 0.0, light))
    c = mixed(c, [0.215, 0.218, 0.165], 0.5 * smoothstep(1750, 2250, v3[:, 2]))  # arriba, bosque bajo y más claro
    c[len(v2):] *= 0.42
    n = normals(v3, f3)
    print("cuestas", np.percentile(np.degrees(np.arccos(np.clip(n[:len(v2), 2], 0, 1))), [50, 90, 99]).round())
    # La imagen se ve desde arriba, y el canto la sigue como una solapa desdoblada hacia fuera: así comparte los puntos de la orilla y pesa la mitad.
    way = v2[edge[:, 1], :2] - v2[edge[:, 0], :2]
    way = np.c_[way[:, 1], -way[:, 0]] / np.maximum(np.linalg.norm(way, axis=1), 1e-6)[:, None]
    outward = np.stack([np.bincount((at - len(v2)).ravel(), np.repeat(way[:, k], 2), len(ids)) for k in (0, 1)], 1)
    outward /= np.maximum(np.linalg.norm(outward, axis=1, keepdims=True), 1e-6)
    flap = np.r_[v2[:, :2], foot[:, :2] + outward * (v2[ids, 2] - foot[:, 2])[:, None]]
    part = np.zeros(len(f3), int)
    uv, _ = layers(flap[f3], part, TILE, 0, aligned=True)
    _, light_uv = layers(v3[f3][:, :, :2], part, TILE, 0, aligned=True)
    np.savez(OUT / "selva.npz", v=v3, f=f3, color=np.clip(c, 0, 1), tile=uv, light=light_uv, image="follaje")
    print("canto", len(edge), "lados; selva", len(v3), "puntos", len(f3), "triángulos", round(np.linalg.norm(np.cross(base[f2[:, 1]] - base[f2[:, 0]], base[f2[:, 2]] - base[f2[:, 0]])[:, 2:], axis=1).sum() / 2e6, 1), "km²")
    bushes(wood, near, base[ids], v2, f2)


def clip_flat(v, f, s):
    """Como `clip`, pero sin llevar los puntos nuevos a ningún círculo."""
    r = v.copy()
    v2, f2, x, y, fresh = clip(v, f, s, r[:, 0], r[:, 1])
    v2[:, 0], v2[:, 1] = x, y
    return v2, f2, fresh


def bushes(wood, near, rim, v, f, seed=21):
    """Árboles sueltos: en la orilla del bosque, en las quebradas estrechas y salpicados por la selva de la parte sur."""
    rng = np.random.default_rng(seed)
    z = RELIEF["z"]
    # Quebradas: lo que el mapa llama árboles y es demasiado estrecho para la lámina.
    thin = (RELIEF["forest"] > 0.55) & (wood < 0.42) & (RELIEF["top"] < 0.5) & (RELIEF["wei"] < 0.5)
    r, c = np.nonzero(thin)
    pick = rng.choice(len(r), min(len(r), 40000), replace=False)
    creek = np.c_[c[pick] * STEP - P.HALF, P.HALF - r[pick] * STEP] + rng.uniform(-7, 7, (len(pick), 2))
    edge = rim[rng.integers(0, len(rim), 40000)][:, :2] + rng.normal(0, 20, (40000, 2))
    edge = edge[sample(near, np.c_[edge, edge[:, :1]]) > 110]
    a = rng.integers(0, len(f), 60000)
    s, t = np.sqrt(rng.random(60000))[:, None], rng.random(60000)[:, None]
    inner = (v[f[a, 0]] * (1 - s) + v[f[a, 1]] * s * (1 - t) + v[f[a, 2]] * s * t)[:, :2]
    inner = inner[rng.random(len(inner)) < smoothstep(3000, -2500, inner[:, 1])]
    out = []
    for name, p, size, gap, most in (("quebrada", creek, 34, 1.5, 2300), ("orilla", edge, 38, 1.35, 3400), ("dentro", inner, 60, 3.4, 700)):
        p = p[np.hypot(*p.T) < P.RADIUS - 30]
        wide = size * np.exp(rng.normal(0, 0.22, len(p)))
        k = scatter(np.c_[p, p[:, :1] * 0], wide * gap, seed)[:most]
        ground = sample(z, np.c_[p[k], p[k][:, :1]])
        lift = np.where(sample(wood, np.c_[p[k], p[k][:, :1]]) > 0.5, 0.55, 0.05) * tall(np.c_[p[k], ground])
        out.append(np.c_[p[k], ground + lift + 0.12 * wide[k], wide[k]])
        print(name, len(k))
    out = np.concatenate(out)
    out = out[np.lexsort((out[:, 0], np.floor(out[:, 1] / 500)))]
    np.savez(OUT / "matas.npz", at=out[:, :3], size=out[:, 3], tone=np.clip(0.42 + 0.30 * Noise(93)(out[:, :3], 500, 2) + rng.normal(0, 0.2, len(out)), 0, 1))


if __name__ == "__main__":
    main()
