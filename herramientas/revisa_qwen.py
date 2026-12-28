"""Repasa la rama `qwen` antes de pasar nada a `main`. El juez es el de main: de la rama solo se cogen las piezas.

python herramientas/revisa_qwen.py              examina todas las piezas hechas, con 4 tandas de datos nuevos, y audita
python herramientas/revisa_qwen.py --trae sa.wgsl [mas]   ademas, si esas pasan, las copia a main (sin commit)
Opciones: --veces 4   --grafica intel|nvidia
Que un examen pase no basta: antes de traer una pieza, leerla entera al lado de su original.
"""
import pathlib, shutil, subprocess, sys
R = pathlib.Path(__file__).resolve().parents[1]; D = R / ".tmp/revision"
sys.stdout.reconfigure(encoding="utf-8")
def git(*a, **k): return subprocess.run(["git", *a], cwd=R, capture_output=True, check=True, **k).stdout
def op(n, d): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d


def main():
    print(git("log", "--oneline", "qwen-base..qwen").decode("utf-8") or "La rama qwen no tiene nada nuevo.\n")
    ajenos = [f for f in git("diff", "--name-only", "qwen-base", "qwen").decode("utf-8").split() if not f.startswith(("rust/nucleo/wgsl/", "rust/arbol/src/", "notes/", "BASE.md", "UPDATE.md", "PLAN.md", "HISTORIAL.md", "Cargo.lock"))]
    if ajenos: print("OJO, ha tocado archivos que no son suyos:", *ajenos, "\n")
    shutil.rmtree(D, ignore_errors=True); D.mkdir(parents=True)
    for rama, que in (("HEAD", ["arbitro", "banco", "encargos", "herramientas", "prototipo", "rust", "salida", "tests", "Cargo.toml", "Cargo.lock"]), ("qwen", ["rust/nucleo/wgsl", "rust/arbol/src"])):
        subprocess.run(["tar", "-xf", "-"], input=git("archive", rama, *que), cwd=D, check=True)
    trae = sys.argv[sys.argv.index("--trae") + 1:] if "--trae" in sys.argv else []; trae = [t for t in trae if t == "arbol" or t.endswith(".wgsl")]
    r = subprocess.run([sys.executable, "arbitro/comprobar.py", *trae, "--veces", op("--veces", "4"), "--grafica", op("--grafica", "intel"), "--sin-git"], cwd=D).returncode
    for n in ("stuck.md", "doubts.md"):
        t = subprocess.run(["git", "show", f"qwen:notes/{n}"], cwd=R, capture_output=True).stdout.decode("utf-8", "replace"); print(f"\n--- notes/{n}\n{t[-3000:]}")
    if trae and r: print("No traigo nada: alguna no pasa."); return 1
    for t in trae: o = "rust/arbol/src/lib.rs" if t == "arbol" else f"rust/nucleo/wgsl/{t}"; shutil.copy2(D / o, R / o); print("Traida a main, sin commit:", o)
    return r


if __name__ == "__main__": sys.exit(main())
