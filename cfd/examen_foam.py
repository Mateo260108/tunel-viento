"""Examen de OpenFOAM con el criterio de notas/openfoam.md, con los casos repartidos entre los nucleos. Uso: examen_foam.py [--niveles 7,6] [--iter 1500] [--a la vez 6] [--rehacer] -> cfd/examen.txt"""
import sys, time
import numpy as np
from concurrent.futures import ThreadPoolExecutor
sys.path[:0] = ["cfd"]
from perfil import prepara, angulo, op
ENS = {"gurney_1": [0.340, 0.383, 0.391], "gurney_2": [0.482, 0.545, 0.565]}; IDEAL = {"2": 1.055, "0.8": 1.191, "0.42": 1.476, "0.3": 1.759}   # Storms y Jang 1994, figura 7; flujo ideal de tunel/suelo.py
def casos(niv): return [("curvado", a) for a in ((-4, 0, 4, 8, 12, 14, 16, 18, 20) if niv == 7 else (-4, 0, 4, 8))] + [("gota", 0)] + [(k, a) for k in ("filo", "romo", "gurney_1", "gurney_2") for a in (1, 5, 9)] + ([(f"suelo:{h}", 0) for h in ("no", *IDEAL)] if niv == 7 else [])
def main():
    sys.stdout.reconfigure(encoding="utf8"); t0 = time.time(); S = open("cfd/examen.txt", "w", encoding="utf8"); NIV = [int(n) for n in op("niveles", "7,6").split(",")]
    def di(x): print(x, flush=True); S.write(x + "\n"); S.flush()
    def intenta(f, *a):
        try: return f(*a)
        except SystemExit as e: return str(e)
    with ThreadPoolExecutor(op("vez", 6)) as E:
        M = [(k, n) for n in NIV for k in dict.fromkeys(q[0] for q in casos(n))]; [di(x) for x in E.map(lambda q: intenta(prepara, *q, "--rehacer" in sys.argv), M)]
        C = [(k, n, a) for n in NIV for k, a in casos(n)]; R = {}
        for q, r in zip(C, E.map(lambda q: intenta(angulo, q[0], q[1], q[2], op("iter", 1500)), C)): R[q] = r if isinstance(r, tuple) else (np.nan, np.nan, False, " ".join(q[:1]) + " FALLA: " + r[:300]); di(R[q][3])
    for n in NIV:
        L = lambda k, a: R[k, n, a][0]; si = lambda b: "APRUEBA" if b else "SUSPENDE"; firme = lambda *K: "" if all(R[k, n, a][2] for k, a in K) else " (algun caso no se asienta)"; di(f"\n== Veredicto con celdas de 1/{2 ** n} de la cuerda")
        r = lambda a: 0.105 * (a + 3.9); d = [L("curvado", a) - r(a) for a in (-4, 0)]; di(f"1. 4412 a -4 y 0 grados: {d[0]:+.3f} y {d[1]:+.3f} (limite 0,08) {si(max(map(abs, d)) <= 0.08)}" + firme(("curvado", -4), ("curvado", 0)))
        d = [100 * (L("curvado", a) / r(a) - 1) for a in (4, 8)]; di(f"2. 4412 a 4 y 8 grados: {d[0]:+.1f} y {d[1]:+.1f} % (limite 10) {si(max(map(abs, d)) <= 10)}" + firme(("curvado", 4), ("curvado", 8)))
        di(f"3. 0024 a 0 grados: {L('gota', 0):+.4f} (limite 0,02) {si(abs(L('gota', 0)) <= 0.02)}" + firme(("gota", 0)))
        if n == 7: d = {h: 100 * (L(f"suelo:{h}", 0) / L("suelo:no", 0) / i - 1) for h, i in IDEAL.items()}; di("4. efecto suelo frente al ideal, a 2, 0,8, 0,42 y 0,3 cuerdas: " + ", ".join(f"{x:+.1f} %" for x in d.values()) + f" (limite 10 en 0,8 y 0,42) {si(max(abs(d['0.8']), abs(d['0.42'])) <= 10)}" + firme(*[(f"suelo:{h}", 0) for h in ("no", "0.8", "0.42")]))
        A = (1, 5, 9); b = np.array([L("filo", a) for a in A]); ok = []
        for k in ENS: x = np.array([L(k, a) for a in A]) - b; m = 100 * (x.mean() / np.mean(ENS[k]) - 1); ok.append(abs(m) <= 25); di(f"5. {k}: aumento {np.round(x, 3)} (ensayo {ENS[k]}), media {m:+.0f} % (limite 25) {si(ok[-1])}" + firme(*[(k, a) for a in A], *[("filo", a) for a in A]))
        x = np.array([L("romo", a) for a in A]) - b; di(f"6. canto romo menos filo: {np.round(x, 3)} (limite 0,04 en cada angulo) {si(np.abs(x).max() <= 0.04)}" + firme(*[("romo", a) for a in A]))
        if n == 7: A = (8, 12, 14, 16, 18, 20); x = [L("curvado", a) for a in A]; j = int(np.argmax(x)); di(f"7. desprendimiento: {', '.join(f'{a}: {v:.2f}' for a, v in zip(A, x))}; maximo {x[j]:.2f} a {A[j]} grados (real, cerca de 1,5 a 14-16; limite: antes de 20 y hasta 1,8) {si(A[j] < 20 and x[j] <= 1.8)}")
        di("Resistencia del 4412 a -4, 0, 4 y 8 grados (ensayos, 0,006 a 0,011): " + ", ".join(f"{R['curvado', n, a][1]:.4f}" for a in (-4, 0, 4, 8)))
    di(f"\n{time.time() - t0:.0f} s en total")
if __name__ == "__main__": main()
