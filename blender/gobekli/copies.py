"""Lo que se repite suelto por las obras: cantos, puntas de viga, escaleras y sombrajos.

Cada cosa se modela una vez, en `life.py`, y aquí se apunta dónde va. Así mil piedras pesan lo que mil sitios y
no lo que mil mallas. `scatter.py` las coloca al final.
"""

from math import atan2, degrees, hypot

LIST = []


def put(kind, at, turn, piece, scale=1.0, tint=1.0, lift=0.0, probe=None):
    """Apunta una copia. `scale` puede ser (x, y, z), y `probe`, a qué distancia de su pie se mide la luz."""
    LIST.append({"kind": kind, "at": tuple(float(q) for q in at), "turn": float(turn), "piece": piece, "scale": scale, "tint": float(tint), "lift": lift, "probe": probe})


def log(a, b, piece, r=0.05, tint=1.0, probe=None):
    """Un palo tendido de `a` a `b`, a la altura de `a`: las copias no se inclinan."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    put("palo", a, degrees(atan2(dy, dx)), piece, (hypot(dx, dy), r / 0.05, r / 0.05), tint, probe=probe or (dx / 2, dy / 2, 0.25))


def ladder(a, b, piece, wide=0.38, tint=1.0, probe=None):
    """Escalera de mano apoyada, del pie `a` a la punta `b`."""
    run, high = hypot(b[0] - a[0], b[1] - a[1]), b[2] - a[2]
    kind, long, tall = ("escala", 0.75, 3.0) if high > 1.9 else ("escalerilla", 0.18, 1.3)
    put(kind, a, degrees(atan2(b[1] - a[1], b[0] - a[0])), piece, (run / long, wide / 0.38, high / tall), tint, probe=probe)
