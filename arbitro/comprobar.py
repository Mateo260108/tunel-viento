"""El arbitro: examina las piezas traducidas y audita lo escrito. Mensajes en ingles simple, porque los lee Qwen4.

python arbitro/comprobar.py                      todas las piezas del plan, con datos nuevos cada vez, y la auditoria. Acaba en 0 solo si todo pasa
python arbitro/comprobar.py lee_pared.wgsl       una pieza (o varias)
python arbitro/comprobar.py --plantilla X.wgsl   la cabecera exacta con la que tiene que empezar esa pieza
Opciones: --grafica intel|nvidia   --semilla N (repite un caso)   --veces 2   --sin-auditoria   --sin-git (no mira que archivos han cambiado)
"""
import contextlib, io, os, pathlib, re, subprocess, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.stdout.reconfigure(encoding="utf-8")
RAIZ = pathlib.Path(__file__).resolve().parents[1]
SUYO = ("rust/nucleo/wgsl/", "rust/arbol/src/", "notes/", "BASE.md", "UPDATE.md", "PLAN.md", "HISTORIAL.md", "Cargo.lock", ".gitignore")      # lo unico que cambia Qwen4
NUM = re.compile(r"(?<![\w.])(\d+\.\d*(?:[eE][+-]?\d+)?|\d+[eE][+-]?\d+)(?=f\b|\b|[^\w.]|$)")
VETADO = {r"\bunsafe\b": "unsafe", r"std::(fs|env|process|net|time)": "files, environment, processes, network or clock", r"include_(str|bytes)!": "include_str or include_bytes", r"catch_unwind": "catch_unwind", r"cfg\s*\(\s*test": "cfg(test)", r"\brand\b": "rand"}
SOBRA = re.compile(r"\b(TODO|FIXME|placeholder|dummy|not implemented|unimplemented!|todo!)", re.I)


@contextlib.contextmanager
def callado():
    """sin los avisos de Warp al cargar, que taparian lo importante; los errores de Python si salen"""
    sys.stderr.flush(); viejo = os.dup(2); nada = os.open(os.devnull, os.O_WRONLY); os.dup2(nada, 2)
    try:
        with contextlib.redirect_stdout(io.StringIO()): yield
    finally: os.dup2(viejo, 2); os.close(viejo); os.close(nada)


def cifras(s): return len(re.sub(r"[eE].*", "", s).replace(".", "").strip("0"))


def numeros_del_prototipo():
    r = set()
    for d in ("prototipo", "banco", "encargos"):
        for f in (RAIZ / d).rglob("*"):
            if f.suffix in (".py", ".md"): r |= {float(x) for x in re.findall(r"\d+\.?\d*(?:[eE][+-]?\d+)?", f.read_text("utf-8", errors="replace"))}
    return r


def git(*a): return subprocess.run(["git", *a], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.splitlines()


def auditoria(contra="qwen-base", en_git=True):
    """lo que un examen no ve: archivos ajenos tocados, numeros sin origen, codigo vetado y restos a medias"""
    r = []; base = (git("rev-parse", "--verify", "-q", contra) or git("merge-base", "main", "HEAD") or ["HEAD"])[0]      # qwen-base: la etiqueta de como quedo la rama al prepararla
    for f in sorted(set() if not en_git else set(git("diff", "--name-only", base)) | set(git("ls-files", "--others", "--exclude-standard"))):
        if not f.startswith(SUYO): r.append(f"{f}: you cannot create or change this file. Delete it, or put it back with git show {base[:8]}:{f}")
    conocidos = numeros_del_prototipo()
    for f in [*sorted((RAIZ / "rust/nucleo/wgsl").glob("*")), *sorted((RAIZ / "rust/arbol/src").glob("**/*.rs"))]:
        n = f.relative_to(RAIZ).as_posix(); t = f.read_text("utf-8", errors="replace")
        for i, l in enumerate(t.splitlines(), 1):
            c = l.split("//")[0]
            for x in NUM.findall(c):
                if cifras(x) >= 4 and float(x) not in conocidos: r.append(f"{n}:{i}: the number {x} is not in the prototype. Copy the numbers from the source, and write derived constants as formulas")
            if f.suffix == ".rs":
                for p, que in VETADO.items():
                    if re.search(p, c): r.append(f"{n}:{i}: not allowed: {que}")
            if SOBRA.search(l): r.append(f"{n}:{i}: unfinished text: {l.strip()[:80]}")
    return r


def arbol(semilla):
    if len((RAIZ / "rust/arbol/src/lib.rs").read_text("utf-8")) < 200: return "rust/arbol/src/lib.rs does not exist yet: it is only a stub"
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider", "tests/test_arbol.py"], cwd=RAIZ, env=os.environ | {"TUNEL_SEMILLA": str(semilla)}, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=280)
    return "" if p.returncode == 0 and " passed" in p.stdout else (p.stdout.strip() or p.stderr)[-2000:]


def main(a):
    op = {"--grafica": "intel", "--semilla": "", "--veces": "2"}; piezas_, i = [], 0; audita = "--sin-auditoria" not in a; en_git = "--sin-git" not in a; a = [x for x in a if x not in ("--sin-auditoria", "--sin-git")]
    if a[:1] == ["--plantilla"]:
        with callado(): import piezas
        q = a[1] if a[1].endswith(".wgsl") else a[1] + ".wgsl"
        if q not in piezas.ORDEN: print("Pieces:", ", ".join(piezas.ORDEN)); return 2
        with callado(): h = piezas.cabecera(q)
        print(h); return 0
    while i < len(a):
        if a[i] in op: op[a[i]] = a[i + 1]; i += 2
        else: piezas_.append(a[i] if a[i] == "arbol" or a[i].endswith(".wgsl") else a[i] + ".wgsl"); i += 1
    A = auditoria(en_git=en_git) if audita else []            # antes de cargar nada: un archivo ajeno puede tapar un modulo
    if any(x.split(":")[0].endswith(".py") for x in A): print("AUDIT, fix this first:\n" + "\n".join(A[:12])); return 1
    with callado(): import dif, piezas
    if mal := [p for p in piezas_ if p not in piezas.ORDEN and p != "arbol"]: print("Unknown piece:", *mal, "\nPieces:", ", ".join([*piezas.ORDEN, "arbol"])); return 2
    S = [int(op["--semilla"])] if op["--semilla"] else [int.from_bytes(os.urandom(4), "little") for _ in range(int(op["--veces"]))]      # datos nuevos en cada pase: no hay nada que aprenderse
    exe = dif.programa(); D = {s: piezas.Datos(s) for s in S}; todas = piezas_ or [*piezas.ORDEN, "arbol"]; bien = 0; primero = ""
    for p in todas:
        t = time.time(); e = ""
        for s in S:
            try:
                with callado(): e = arbol(s % 10 ** 6) if p == "arbol" else piezas.examina(p, s, D[s], op["--grafica"], exe) or ""
            except dif.Mal as x: e = str(x)
            except subprocess.TimeoutExpired: e = "too slow or blocked: stopped by the time limit"
            if e: e += f"\n(to repeat this case: --semilla {s})"; break
        bien += not e; falta = "does not exist yet" in e; print(f"{p:22s} {'to do' if falta else 'FAILS' if e else 'pass'}  {time.time() - t:.1f} s", flush=True)
        if e and not falta and not primero: primero = f"\nFirst failure, {p}:\n{e}"
    if A: print(f"\nAUDIT: {len(A)} problems\n" + "\n".join(A[:12]))
    if primero: print(primero)
    print(f"{bien} of {len(todas)} pieces pass" + (f", {len(A)} audit problems" if A else "")); return int(bien < len(todas) or bool(A))


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
