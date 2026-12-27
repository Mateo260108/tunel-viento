"""Todos los tests a la vez: cada archivo en su proceso y, los lentos, partidos. Uso: python herramientas/tests.py [parte del nombre] [--vez 6]   Devuelve 1 si falla alguno."""
import pathlib, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
R = pathlib.Path(__file__).resolve().parents[1]; PY = str(R / ".venv/Scripts/python.exe"); n = int(sys.argv[sys.argv.index("--vez") + 1]) if "--vez" in sys.argv else 6; filtro = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1][:2] != "--" else ""
LENTOS = ("test_bandas.py", "test_pared_recta.py")   # cada test suyo, en un proceso
corre = lambda *a: subprocess.run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", *a], cwd=R, capture_output=True, text=True, encoding="utf8", errors="replace")
def partes(f): return [q.strip() for q in corre("--collect-only", str(f)).stdout.splitlines() if "::" in q] if f.name in LENTOS else [f"tests/{f.name}"]
def uno(q): t = time.time(); r = corre(q); return q, r.returncode, time.time() - t, r.stdout + r.stderr
t0 = time.time(); F = [f for f in sorted((R / "tests").glob("test_*.py")) if filtro in f.name]
with ThreadPoolExecutor(n) as E: T = sorted((q for L in E.map(partes, F) for q in L), key=lambda q: "::" not in q); Q = list(E.map(uno, T))
for nom, c, t, s in Q: print(f"{nom[6:]:70s} {'bien' if c == 0 else 'FALLA'} {t:5.1f} s  {s.strip().splitlines()[-1] if s.strip() else ''}"); print(s[-3000:] if c else "", end="")
print(f"{'TODO BIEN' if Q and not any(q[1] for q in Q) else 'HAY FALLOS'}, {len(Q)} procesos, {time.time() - t0:.0f} s"); sys.exit(not Q or any(q[1] for q in Q))
