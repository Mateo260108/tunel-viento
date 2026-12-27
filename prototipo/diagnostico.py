"""Reparto de presiones de un perfil en el tunel frente al flujo ideal (metodo de paneles), y resistencia separada en presion y roce.
Uso: diagnostico.py curvado|gota angulo [--celdas 60] [--cs 0.1] [--t 25] [--ancho 8] [--ley 3] [--mapa ruta.png: perdida de presion total y, debajo, coeficiente de presion]"""
import sys
import numpy as np
sys.path[:0] = ["herramientas", "prototipo"]
from glb import leer
from corte import soldar, cortar
def op(n, d): return type(d)(sys.argv[sys.argv.index("--" + n) + 1]) if "--" + n in sys.argv else d
def influencia(m, p, propio=False):
    """velocidad en los puntos m por unidad de intensidad en cada vertice del contorno p (vortices de intensidad lineal por tramos)"""
    n = len(p) - 1; a, b = p[:-1], p[1:]; d = b - a; L = np.hypot(*d.T); t = d / L[:, None]; K = np.zeros((len(m), n + 1, 2))
    for j in range(n):
        r = m - a[j]; e = np.array([-t[j, 1], t[j, 0]]); x = r @ t[j]; y = r @ e; r1 = np.hypot(x, y); r2 = np.hypot(x - L[j], y); th = np.arctan2(y * L[j], y * y + x * x - x * L[j]); lg = np.log(r2 / r1)
        if propio: th[j] = np.pi
        u2 = (y * lg + x * th) / (2 * np.pi * L[j]); u1 = th / (2 * np.pi) - u2; w2 = (x * lg + L[j] - y * th) / (2 * np.pi * L[j]); w1 = lg / (2 * np.pi) - w2
        K[:, j] += u1[:, None] * t[j] + w1[:, None] * e; K[:, j + 1] += u2[:, None] * t[j] + w2[:, None] * e
    return K
def paneles(p, al, suelo=None):
    """Flujo ideal con condicion de Kutta. p: contorno cerrado desde el borde de salida, antihorario; suelo: altura z del suelo (se refleja el perfil). Devuelve centros, Cp, normales y longitudes."""
    n = len(p) - 1; d = p[1:] - p[:-1]; m = (p[1:] + p[:-1]) / 2; L = np.hypot(*d.T); t = d / L[:, None]; no = np.c_[t[:, 1], -t[:, 0]]; K = influencia(m, p, True)
    if suelo is not None: K = K + influencia(m * [1, -1] + [0, 2 * suelo], p) * [1, -1]
    A = np.zeros((n + 1, n + 1)); A[:n] = np.einsum("ijk,ik->ij", K, no); A[n, 0] = A[n, n] = 1; V = np.array([np.cos(al), np.sin(al)]); g = np.linalg.solve(A, np.r_[-(no @ V), 0])
    q = (g[:-1] + g[1:]) / 2; return m, 1 - q ** 2, no, L   # por dentro la velocidad es cero: por fuera vale la intensidad del vortice
def contorno(v, f, y, n=100):
    """seccion del perfil en unidades de cuerda (x desde el borde de ataque), con n puntos por cara, mas juntos en los bordes"""
    K = max(cortar(v, f, 1, y), key=len); K = np.roll(K, -K[:, 0].argmax(), 0); K = np.r_[K, K[:1]]
    if ((K[1:, 0] - K[:-1, 0]) * (K[1:, 1] + K[:-1, 1])).sum() > 0: K = K[::-1]
    ex = K[:, 0].min(); c = np.ptp(K[:, 0]); K = (K - [ex, 0]) / c; s = np.r_[0, np.cumsum(np.hypot(*np.diff(K, axis=0).T))]; k = 1 - np.cos(np.linspace(0, np.pi, n + 1)); q = np.r_[s[-1] / 4 * k, s[-1] / 2 + s[-1] / 4 * k[1:]]
    return np.c_[np.interp(q, s, K[:, 0]), np.interp(q, s, K[:, 1])], ex, c
if __name__ == "__main__":
    from examen import tunel_perfil
    pieza, g = sys.argv[1], float(sys.argv[2]); v, f = soldar(*leer("salida/perfil.glb")[pieza]); c = op("celdas", 60); dx = 120 / c; v = v[:, [0, 2, 1]] * [1, -1, 1]
    if pieza == "curvado": v = v - [0, 0, 90]
    b = op("ancho", 8) * dx; p, ex, _ = contorno(v, f, -80); K = p; m, cpi, no, L = paneles(p, np.radians(g)); Fi = -(cpi * L) @ no; r = np.radians(g); giro = lambda F: (F[1] * np.cos(r) - F[0] * np.sin(r), F[0] * np.cos(r) + F[1] * np.sin(r)); print("flujo ideal: Cl=%.3f Cd=%.4f" % giro(Fi))
    T, h = tunel_perfil({pieza: (v, f)}, dx, b, g); tc = c / T.U / h
    T.avanza(int(op("t", 25.0) * tc)); F = T.fuerzas(int(4 * tc), media=True).sum(0) / (120 * b); T0 = T; T = getattr(T, "fino", T); M = T.campo(); L3 = T.lista.numpy(); P3 = L3 * dx + T.o; cp = M[L3[:, 0], L3[:, 1], L3[:, 2], 3] / (0.5 * T.U ** 2)
    P2 = np.c_[(P3[:, 0] - ex) / 120, P3[:, 2] / 120]; D = ((m[:, None] - P2[None]) ** 2).sum(2); I = np.argsort(D, 1)[:, :12]; cpm = np.take(cp, I).mean(1); Fp = -(cpm * L) @ no
    tot = giro(F[[0, 2]]); pre = giro(Fp); print("tunel: Cl=%.3f Cd=%.4f | solo presion Cl=%.3f Cd=%.4f | resto (roce) Cd=%.4f" % (*tot, *pre, tot[1] - pre[1]))
    sup = m[:, 1] > np.interp(m[:, 0], [0, 1], [K[K[:, 0].argmin(), 1], K[0, 1]]); print("x/c   Cp extrados (ideal, tunel)   intrados (ideal, tunel)")
    for x in (0.002, 0.01, 0.025, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.85, 0.95, 0.99):
        z = [np.abs(m[:, 0] - x) + 9 * (sup != w) for w in (True, False)]; i, j = z[0].argmin(), z[1].argmin(); print(f"{x:5.3f}  {cpi[i]:+.2f} {cpm[i]:+.2f}        {cpi[j]:+.2f} {cpm[j]:+.2f}")
    for x in (0.3, 0.6, 0.9):   # velocidad por encima de la pared, a lo largo de la vertical
        i = int(round((ex + 120 * x - T.o[0]) / dx)); z0 = p[:, 1][np.abs(p[:, 0] - x) < 0.02].max() * 120; k0 = int(np.ceil((z0 - T.o[2]) / dx)); q = M[i, 2, k0:k0 + 12]; print(f"x/c={x}: u/U a", " ".join(f"{(T.o[2] + (k0 + n) * dx - z0) / 120:.3f}c:{np.hypot(q[n, 0], q[n, 2]) / T.U:.2f}" for n in range(len(q))))
    if "--mapa" in sys.argv:
        from PIL import Image
        q = M[:, 2].astype(float); so = T.bid.numpy()[:, 2] == -2; v2 = (q[..., :3] ** 2).sum(-1) / T.U ** 2; cp2 = q[..., 3] / (0.5 * T.U ** 2); per = 1 - (cp2 + v2)
        def pinta(a, lo, hi): x = np.clip((a - lo) / (hi - lo), 0, 1); im = np.stack([np.clip(3 * x, 0, 1), np.clip(3 * x - 1, 0, 1), np.clip(3 * x - 2, 0, 1)], -1); im[so] = [0, 0.4, 0.9]; return im
        im = np.concatenate([pinta(per, -0.2, 1), pinta(-cp2, -1, 1.6)], 1).transpose(1, 0, 2)[::-1]; e = max(1, 1100 // im.shape[1]); Image.fromarray((im * 255).astype(np.uint8)).resize((im.shape[1] * e, im.shape[0] * e), 0).save(sys.argv[sys.argv.index("--mapa") + 1])
    N = getattr(T0, "N") if hasattr(T0, "celdas") else [T0]; print("presion total 1-Cp0 delante del perfil (x=-0.1 cuerdas), de abajo arriba, por nivel:")
    for R in N:
        m0 = R.campo(); i = int(round((ex - op("delante", 12.0) - R.o[0]) / R.dx)); q = m0[i, 0]; z = (R.o[2] + np.arange(R.n[2]) * R.dx) / 120; b = R.bid.numpy()[i, 0]; per = 1 - (q[:, :3] ** 2).sum(1) / R.U ** 2 - q[:, 3] / (0.5 * R.U ** 2); I = np.where((np.abs(z) < 0.8) & (b != -2))[0]; I = I[::max(1, len(I) // 14)]; print(f"  dx={R.dx:g}:", " ".join(f"{z[k]:+.2f}:{per[k]:+.3f}" for k in I))
