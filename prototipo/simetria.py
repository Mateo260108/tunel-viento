"""Una pieza simetrica no puede tener empuje lateral. Mide cuanto sale, moviendo la pieza una fraccion de celda respecto a la malla, y lo reparte por zonas de las placas.
Uso: simetria.py <glb> --dx 2.35 [--mueve 0,0.25,0.5,0.75] [--ley 3] [--kmh 180] [--guarda x.npz] [clave=valor de Tunel...]   Fuerzas en N"""
import sys, time
import numpy as np
sys.path[:0] = ["herramientas", "prototipo"]
from glb import leer
from corte import soldar
from aleron import op
import pieza as pz

def mide(P, dx, V, ley, mueve=0.0, eje=1, U=0.1, toca=None, **k):
    from anidado import Anidado
    v = np.vstack([q[0] for q in P.values()]); lo, hi = v.min(0), v.max(0); S = (hi - lo).max(); C = pz.cajas(lo, hi, dx, False); X = C[0][1] - C[0][0]; d = np.zeros(3); d[eje] = mueve * dx
    P = {n: (q[0] + d, q[1]) for n, q in P.items()}; a = dict(cs=0.1, suelo=False, lado="simetria", ley=ley, dmin=0.1, esponja_mm=0.07 * X); a.update(k); T = Anidado(P, C, dx, S, V * S / 1000 / pz.NU, U=U, **a)
    if toca: toca(T.fino)   # para probar cambios en celdas sueltas
    vuelta = X / (dx * 2 ** (pz.NIV - 1)) / U; T.arranca(max(200, vuelta / 4)); H = [T.fuerzas(int(vuelta / 2)) for _ in range(3)] + [T.fuerzas(int(vuelta / 4), media=True) for _ in range(4)]; return np.array(H[3:]).sum(2 - 1), T
def zonas(T, q):
    """fuerza lateral (N) sobre las caras que miran a los lados: por fuera y por dentro de cada mitad, y el resto"""
    N = T.fino; F = N.F.numpy()[:N.nb].astype(float); c = N.cara.numpy()[:N.nb]; A, B, D = (N.V[N.T[c, i]] for i in range(3)); n = np.cross(B - A, D - A); n /= np.linalg.norm(n, axis=1)[:, None]; y = N.lista.numpy()[:, 1] * N.dx + N.o[1]; m = np.abs(n[:, 1]) > 0.95
    R = {"fuera-": m & (y < 0) & (n[:, 1] < 0), "dentro-": m & (y < 0) & (n[:, 1] > 0), "dentro+": m & (y > 0) & (n[:, 1] < 0), "fuera+": m & (y > 0) & (n[:, 1] > 0), "resto": ~m}; return {k: (F[i, 1].sum() * q, int(i.sum())) for k, i in R.items()}
if __name__ == "__main__":
    P = {k: soldar(v, f) for k, (v, f) in leer(sys.argv[1]).items()}; dx, V, ley = op("dx", 2.35), op("kmh", 180.0) / 3.6, int(op("ley", 3)); M = [float(x) for x in (sys.argv[sys.argv.index("--mueve") + 1] if "--mueve" in sys.argv else "0,0.25,0.5,0.75").split(",")]; K = {a.split("=")[0]: float(a.split("=")[1]) for a in sys.argv[2:] if "=" in a}
    print(f"celda {dx:g} mm, ley {ley}, {K}\nmueve   frena    lado   carga | lado por zonas (celdas)")
    for s in M:
        t = time.time(); H, T = mide(P, dx, V, ley, s, **K); q = 1e-6 * 0.5 * pz.RHO * V * V; f = H.mean(0) * q; Z = zonas(T, 1.0); r = H[-1, 1] * q / sum(a for a, _ in Z.values()); print(f"{s:5.2f} {f[0]:7.2f} {f[1]:7.2f} {f[2]:7.2f} | " + "  ".join(f"{k} {a * r:.1f} ({n})" for k, (a, n) in Z.items()) + f"  [{time.time() - t:.0f} s]", flush=True)
        if "--guarda" in sys.argv: N = T.fino; np.savez(op("guarda", ""), campo=N.campo().astype(np.float32), bid=N.bid.numpy(), lista=N.lista.numpy()[:N.nb], Q=N.Q.numpy()[:N.nb], N=N.N.numpy()[:N.nb], F=N.F.numpy()[:N.nb] * r, o=N.o, dx=N.dx, U=N.U, mueve=s)   # para mirarlo despues sin grafica
