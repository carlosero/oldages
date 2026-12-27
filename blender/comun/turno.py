#!/usr/bin/env python3
"""Turno para los trabajos pesados de Blender: entre todos los agentes corre uno a la vez.

    python3 -I blender/comun/turno.py -- /Applications/Blender.app/Contents/MacOS/Blender -b …
    python3 -I blender/comun/turno.py --quien        quién lo tiene y quién espera

Se atiende por orden de llegada. Mientras espera, dice a quién. El turno es un cerrojo del sistema
sobre `data/turno/cerrojo`: si quien lo tenía muere, aunque sea de golpe, el sistema lo suelta solo.

`run.py` lo pide por su cuenta al calcular la luz y en las fotos buenas, así que con las maquetas no
hace falta envolver nada. Esta orden sirve para cualquier otro trabajo pesado.
"""

import fcntl
import json
import os
import subprocess
import sys
import time
from pathlib import Path

FOLDER = Path(__file__).resolve().parents[2] / "data/turno"
LOCK = FOLDER / "cerrojo"
MINE = "MAQUETAS_TURNO"  # la pone quien ya lo tiene, para que lo que arranque dentro no vuelva a pedirlo


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        pass
    return True


def read(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None  # se está escribiendo o ya no está


def queue():
    """Quienes esperan, del primero al último. Borra los papeles de los que ya murieron."""
    line = []
    for path in sorted(FOLDER.glob("*.espera")):
        note = read(path)
        if note and not alive(note["pid"]):
            path.unlink(missing_ok=True)
        elif note:
            line.append((path, note))
    return line


def busy():
    """La nota de quien tiene el turno, o None si está libre."""
    with LOCK.open("a+") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.seek(0)
            try:
                return json.loads(handle.read())
            except ValueError:
                return {"who": "alguien que acaba de empezar", "pid": 0, "since": time.time()}
    return None


def says(note):
    return f"{note['who']} (proceso {note['pid']}, desde hace {(time.time() - note['since']) / 60:.0f} min)"


def take(who):
    """Espera el turno y lo guarda hasta que termine este programa. Devuelve el cerrojo abierto."""
    if os.environ.get(MINE):
        return None
    FOLDER.mkdir(parents=True, exist_ok=True)
    pid, start = os.getpid(), time.time()
    note = {"who": who, "pid": pid, "since": start}
    ticket = FOLDER / f"{time.time_ns()}-{pid}.espera"
    ticket.write_text(json.dumps(note), encoding="utf-8")
    handle, told, last = LOCK.open("a+"), None, 0.0
    try:
        while True:
            ahead = [n for path, n in queue() if path.name < ticket.name]
            if not ahead:
                try:
                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except OSError:
                    pass
            holder = busy()
            news = (holder and holder["pid"], len(ahead))
            if holder and (news != told or time.time() - last > 300):
                print(f"TURNO: {who} espera a {says(holder)}" + (f" y a {len(ahead)} más" if ahead else ""), flush=True)
                told, last = news, time.time()
            time.sleep(2)
    finally:
        ticket.unlink(missing_ok=True)
    note["since"] = time.time()
    handle.truncate(0)
    handle.write(json.dumps(note))
    handle.flush()
    os.environ[MINE] = str(pid)
    KEEP.append(handle)  # si se cerrara, se soltaría
    if time.time() - start > 3:
        print(f"TURNO: le toca a {who}, tras {(time.time() - start) / 60:.0f} min", flush=True)
    return handle


KEEP = []


def main():
    if sys.argv[1:2] == ["--quien"]:
        FOLDER.mkdir(parents=True, exist_ok=True)
        holder = busy()
        print(f"Lo tiene {says(holder)}" if holder else "Está libre")
        for _, note in queue():
            print(f"Espera {says(note)}")
        return 0
    if "--" not in sys.argv or not sys.argv[sys.argv.index("--") + 1:]:
        raise SystemExit(__doc__)
    order = sys.argv[sys.argv.index("--") + 1:]
    script = next((Path(a) for a in order if a.endswith(".py")), Path(order[0]))
    handle = take(" ".join([script.parent.name, *order[order.index("--") + 1:][:1]]) if "--" in order else script.name)
    # El programa hereda el cerrojo: si muere este y no él, el turno sigue ocupado hasta que acabe.
    return subprocess.run(order, pass_fds=[handle.fileno()] if handle else ()).returncode


if __name__ == "__main__":
    sys.exit(main())
