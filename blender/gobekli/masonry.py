"""El aparejo de los muros: piedras sin tallar, puestas en hiladas torcidas y con barro en las juntas.

Un solo dibujo de casi 3 metros de lado, que se repite sin costura, sirve para las dos cosas: `textures.py` lo pinta
y `walls.py` lo levanta. Así cada piedra pintada cae sobre su bulto. Las medidas van en metros.
"""

import numpy as np

BASE, GROW = 2.4, 1.2  # el dibujo se hace a 2,4 metros y después crece
SIDE = BASE * GROW


def layout(seed=31):
    """Piedras (contorno, centro y tono al azar) y puntos de las juntas."""
    rng = np.random.default_rng(seed)
    high = []
    while sum(high) < BASE - 0.05:
        high.append(rng.choice([rng.uniform(0.085, 0.12), rng.uniform(0.13, 0.18), rng.uniform(0.19, 0.25)], p=[0.24, 0.46, 0.30]))
    high = np.array(high) * BASE / sum(high)
    level, n = np.r_[0, np.cumsum(high)], len(high)
    waves = [[(rng.uniform(0.3, 1) * 0.024 / m**0.5, m, rng.uniform(0, 2 * np.pi)) for m in (1, 2, 3, 5)] for _ in range(n)]

    def bed(k, s):
        """Altura de la junta tendida `k` en el punto `s`."""
        return level[k] + sum(a * np.sin(2 * np.pi * m * np.asarray(s) / BASE + p) for a, m, p in waves[k % n])

    stones, points = [], []

    def stone(s0, s1, low, top):
        g = rng.uniform(0.004, 0.009)
        j = lambda: rng.uniform(0, 0.012)  # noqa: E731
        lean0, lean1 = rng.uniform(-0.012, 0.012, 2)
        c = [np.array([s0 + g + j() + max(lean0, 0), low(s0) + g + j()]), np.array([s1 - g - j() - max(lean1, 0), low(s1) + g + j()]),
             np.array([s1 - g - j() + min(lean1, 0), top(s1) - g - j()]), np.array([s0 + g + j() - min(lean0, 0), top(s0) - g - j()])]
        out = []
        for i in range(4):
            a, b, z = c[i], c[(i + 1) % 4], c[i - 1]
            tall = min(np.linalg.norm(b - a), np.linalg.norm(z - a))
            if rng.random() < 0.30 and tall > 0.085:  # esquina rota
                cut = rng.uniform(0.16, 0.38, 2) * tall
                out += [a + (z - a) / np.linalg.norm(z - a) * cut[0], a + (b - a) / np.linalg.norm(b - a) * cut[1]]
            else:
                out.append(a)
            if np.linalg.norm(b - a) > 0.46:
                t = rng.uniform(0.35, 0.65)
                inward = np.array([0, 1.0]) if i == 0 else np.array([0, -1.0]) if i == 2 else np.array([1.0 if i == 3 else -1.0, 0])
                out.append(a + (b - a) * t + inward * rng.uniform(-0.004, 0.012))
        p = np.array(out)
        stones.append({"poly": p, "mid": p.mean(0), "size": np.ptp(p, axis=0), "tone": rng.random(), "hue": rng.random(), "seed": int(rng.integers(1 << 30))})

    cuts = []
    for k, h in enumerate(high):
        c = [rng.uniform(0, BASE)]
        while c[-1] < c[0] + BASE:
            c.append(c[-1] + np.clip(rng.gamma(5.0, 0.045) + 0.35 * h + 0.03, 0.12, 0.58))
        c = np.array(c)
        c = c[0] + (c - c[0]) * BASE / (c[-1] - c[0])
        cuts.append(c[:-1])
        low, top = (lambda s, k=k: bed(k, s)), (lambda s, k=k: bed(k + 1, s))
        for s0, s1 in zip(c, c[1:]):
            if (s1 - s0 < 0.15 and h > 0.12) or (h > 0.17 and rng.random() < 0.20):  # ripio o dos lajas
                t = rng.uniform(0.36, 0.62)
                half = lambda s, t=t, low=low, top=top: low(s) + (top(s) - low(s)) * t  # noqa: E731
                stone(s0, s1, low, half)
                stone(s0, s1, half, top)
                points += [(s0, half(s0)), (s1, half(s1))]
            else:
                stone(s0, s1, low, top)
            points += [(s0, (low(s0) + top(s0)) / 2)] if h > 0.17 else []
    for k in range(n):
        s = np.sort(np.r_[cuts[k], cuts[k - 1]] % BASE)
        gaps = np.diff(np.r_[s, s[0] + BASE])
        s = np.sort(np.r_[s, (s + gaps / 2)[gaps > 0.40]])
        points += [(q, bed(k, q)) for q in s]
    keep = []
    for x, z in points:  # dos juntas casi en el mismo sitio darían astillas
        q = (x % BASE, z % BASE)
        if all(np.hypot(min(abs(q[0] - a), BASE - abs(q[0] - a)), min(abs(q[1] - b), BASE - abs(q[1] - b))) > 0.045 for a, b in keep):
            keep.append(q)
    for st in stones:
        st.update({k: st[k] * GROW for k in ("poly", "mid", "size")})
    return stones, np.array(keep) * GROW
