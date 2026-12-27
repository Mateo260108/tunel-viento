"""Cuarto examen del tunel (criterio en notas/canto.md): el NACA 4412 acabado en filo, en canto romo y con labio Gurney, con y sin la regla de la esquina de popa.
Uso: canto.py mide <celdas> <popa 0|1>  (una tanda, a resultados/canto.txt)  |  canto.py tabla"""
import sys, re, subprocess
import numpy as np
ANG = [1, 5, 9]; SAL = "resultados/canto.txt"
# aumento de sustentacion medido por Storms y Jang, J. Aircraft 31(3), 1994, figura 7, a 1, 5 y 9 grados (leido sobre la figura ampliada, +-0,01)
ENS = {"gurney_1": [0.340, 0.383, 0.391], "gurney_2": [0.482, 0.545, 0.565]}
def mide(cel, popa):
    for k in ("filo", "romo", "gurney_1", "gurney_2"):
        r = subprocess.run([sys.executable, "prototipo/examen.py", k, *map(str, ANG), "--desfases", "4", "--celdas", str(cel), "--niveles", "4" if cel > 60 else "3", "--popa", str(popa)], capture_output=True, text=True, encoding="utf8", errors="replace")
        L = [q for q in r.stdout.splitlines() if "grados" in q] or [f"{k} ERROR {(r.stderr or r.stdout)[-200:]!r}"]
        with open(SAL, "a", encoding="utf8") as f: f.writelines(f"popa={popa} {q}\n" for q in L)
        print("\n".join(L), flush=True)
def tabla():
    D = {}
    for q in open(SAL, encoding="utf8"):
        m = re.match(r"popa=(\d) (\w+) ([+-]\d+) grados, (\d+) celdas: Cl=([+-][\d.]+|[+-]?nan).*?de ([+-][\d.]+) a ([+-][\d.]+)\s+Cd=(-?[\d.]+)", q)
        if m: D[int(m[4]), int(m[1]), m[2], int(m[3])] = [float(x) for x in m.groups()[4:]]
    for cel in (120, 60):
        for popa in (1, 0):
            if (cel, popa, "gurney_2", 9) not in D: continue
            v = lambda k, i=0: np.array([D[cel, popa, k, a][i] for a in ANG]); b = v("filo"); ref = 0.105 * (np.array(ANG) + 3.9)
            print(f"\n{cel} celdas, regla {'puesta' if popa else 'quitada'} | 1 grado | 5 | 9 | media | limite\n|---|---|---|---|---|---|")
            for k, n in (("gurney_1", "labio 1 %"), ("gurney_2", "labio 2 %")):
                x = v(k) - b; e = np.array(ENS[k]); m = 100 * (x.mean() / e.mean() - 1)
                print(f"| {n}: aumento (ensayo) | " + " | ".join(f"{p:.3f} ({q:.3f})" for p, q in zip(x, e)) + f" | {m:+.0f} % | 25 % {'si' if abs(m) <= 25 else 'NO'} |")
            x = v("romo") - b; print("| romo menos filo | " + " | ".join(f"{q:+.3f}" for q in x) + f" | {x.mean():+.3f} | 0,04 en cada angulo {'si' if np.abs(x).max() <= 0.04 else 'NO'} |")
            for k in ("filo", "romo"): print(f"| {k} frente a la recta de ensayos | " + " | ".join(f"{p:+.3f} ({100 * p / r:+.1f} %)" for p, r in zip(v(k) - ref, ref)) + " | | |")
            print("| resistencia filo, romo, 1 %, 2 % | " + " | ".join(" / ".join(f"{D[cel, popa, k, a][3]:.4f}" for k in ("filo", "romo", "gurney_1", "gurney_2")) for a in ANG) + " | | |")
if __name__ == "__main__": tabla() if sys.argv[1] == "tabla" else mide(int(sys.argv[2]), int(sys.argv[3]))
