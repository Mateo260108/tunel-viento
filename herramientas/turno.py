"""La gráfica, de uno en uno: Qwen4 y el simulador no caben a la vez.

python herramientas/turno.py sim <orden y argumentos>          una simulación (python = el del proyecto)
python herramientas/turno.py qwen encargos/a.md [b.md ...]     una tanda de encargos a Qwen4
python herramientas/turno.py estado                            quién la tiene y cuánta memoria queda

Cada uno espera a que acabe el anterior y a que haya memoria libre. Devuelve el código de salida de la orden.
Opciones, antes de la orden: --espera 60 (minutos como mucho)   --libre 6000 (MB que necesita una simulación)
"""
import msvcrt, os, pathlib, subprocess, sys, time

RAIZ = pathlib.Path(__file__).resolve().parents[1]
CERROJO = RAIZ / ".gpu.turno"
DELEGAR = RAIZ.parent / "Claude/modo-a-fondo/local/delegar.py"
LIBRE_QWEN = 14500          # lo que pide delegar.py
LEJOS = 1 << 30             # el byte que se bloquea: lejos del texto, para que se pueda leer de quién es el turno


def libre():
    return int(subprocess.run(["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"], capture_output=True, text=True, check=True).stdout.split()[0])


def espera_hasta(cond, fin, que):
    """Repite `cond` cada 3 s hasta que se cumpla o se acabe el plazo."""
    avisado = False
    while not cond():
        if time.time() > fin: return False
        if not avisado: print(f"turno: esperando a {que}", file=sys.stderr, flush=True); avisado = True
        time.sleep(3)
    return True


def coger(f):
    """El cerrojo lo suelta Windows si el proceso muere: no puede quedarse echado."""
    try: f.seek(LEJOS); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1); return True
    except OSError: return False


def quien():
    try: return CERROJO.read_text("utf-8").strip() or "nadie"
    except OSError: return "nadie"


def con_turno(quien_soy, mb, orden, minutos=60, memoria=libre):
    fin = time.time() + 60 * minutos
    with open(CERROJO, "a+", encoding="utf-8") as f:
        if not espera_hasta(lambda: coger(f), fin, f"que acabe {quien()}"):
            print(f"turno: sigue ocupada por {quien()}; no he lanzado nada", file=sys.stderr); return 75
        try:
            f.seek(0); f.truncate(); f.write(quien_soy); f.flush()
            if not espera_hasta(lambda: memoria() >= mb, fin, f"tener {mb} MB libres (quedan {memoria()})"):
                print(f"turno: quedan {memoria()} MB libres y hacen falta {mb}; la usa algo ajeno al proyecto. No he lanzado nada", file=sys.stderr); return 75
            return subprocess.run(orden, cwd=RAIZ).returncode
        finally:
            f.seek(0); f.truncate(); f.flush(); f.seek(LEJOS); msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def main(a):
    op = {"--espera": 60, "--libre": 6000}
    while len(a) > 1 and a[0] in op: op[a[0]] = int(a[1]); a = a[2:]
    if a == ["estado"]: print(f"turno de: {quien()} · {libre()} MB libres"); return 0
    if len(a) < 2 or a[0] not in ("sim", "qwen"): print(__doc__); return 2
    python = str(RAIZ / ".venv/Scripts/python.exe"); os.environ["PYTHONIOENCODING"] = "utf-8"
    if a[0] == "qwen": return con_turno("Qwen4", LIBRE_QWEN, [python, str(DELEGAR), *a[1:], "--proyecto", str(RAIZ)], op["--espera"])
    return con_turno("el simulador", op["--libre"], [python if a[1] == "python" else a[1], *a[2:]], op["--espera"])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
