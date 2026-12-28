"""La cantera de Giza: el hueco que se abre en el terreno y sus bancales."""

from math import atan2

import numpy as np

from comun.shapes import Part, to_object


def pit_sides(pit):
    """Contorno de la cantera: las esquinas que dan al terreno y los lados que las unen."""
    level = np.pad(pit["level"], 1, constant_values=np.nan)
    sides = []
    for i, j in zip(*np.nonzero(~np.isnan(pit["level"]))):
        ring = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
        for k, (di, dj) in enumerate(((-1, 0), (0, 1), (1, 0), (0, -1))):
            if np.isnan(level[i + 1 + di, j + 1 + dj]):
                sides.append((ring[k], ring[(k + 1) % 4]))
    index = {c: n for n, c in enumerate(sorted({c for side in sides for c in side}))}
    return np.array([(pit["x"][c], pit["y"][c], pit["rim"][c]) for c in index]), np.array([(index[a], index[b]) for a, b in sides])


def quarry(pit):
    """Cantera en bancales. Devuelve los bloques a medio sacar, que se reparten como copias."""
    x, y, level, rim = pit["x"], pit["y"], pit["level"], pit["rim"]
    rng = np.random.default_rng(5)
    rock, floor, half = Part(), Part(), []
    rows, cols = level.shape
    tint = lambda: tuple(np.array([1.0, 0.97, 0.92]) * rng.uniform(0.86, 1.08))  # noqa: E731

    def z(i, j):
        return level[i, j] if 0 <= i < rows and 0 <= j < cols else np.nan

    for i in range(rows):
        for j in range(cols):
            a = level[i, j]
            if np.isnan(a):
                continue
            corner = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            p = [np.array([x[c], y[c]]) for c in corner]
            tilt = rng.uniform(-0.25, 0.25, 4)
            floor.add([(*q, a + 0 * t) for q, t in zip(p, tilt)], [(0, 1, 2, 3)], tint())
            for k, (di, dj) in enumerate(((-1, 0), (0, 1), (1, 0), (0, -1))):
                q0, q1 = p[k], p[(k + 1) % 4]
                b = z(i + di, j + dj)
                if np.isnan(b):
                    # Borde: la pared sube hasta el terreno, que se corta justo ahí.
                    h0, h1 = rim[corner[k]], rim[corner[(k + 1) % 4]]
                    rock.add([(*q0, min(a, h0)), (*q1, min(a, h1)), (*q1, h1), (*q0, h0)], [(3, 2, 1, 0)], tint())
                elif b > a:
                    # La pared la pone la casilla baja, en dos lienzos algo desplomados.
                    rock.add([(*q0, a), (*q1, a), (*q1, b), (*q0, b)], [(3, 2, 1, 0)], tint())
            # Bloques marcados con zanjas, en algunos bancales.
            if rng.random() < 0.30 and a < np.nanmax(level) - 3:
                u, w = (p[1] - p[0]) / 3, (p[3] - p[0]) / 3
                for r in range(3):
                    for s in range(3):
                        if rng.random() < 0.25:
                            continue
                        o = p[0] + u * (s + 0.5) + w * (r + 0.5)
                        size = (np.linalg.norm(u) * 0.74 / 1.45, np.linalg.norm(w) * 0.72 / 1.15, rng.uniform(1.0, 1.5))
                        half.append((*o, a - 0.05, np.degrees(atan2(u[1], u[0])), size))
    to_object(rock, "cantera", "rock", "cantera")
    # Las capas de la roca solo se ven en las paredes: tumbadas parecerían tablas. El piso es polvo y lascas.
    to_object(floor, "cantera-piso", "earth", "cantera")
    return half
