"""De donde sale la resistencia de un perfil con la ley 4: presion y roce, capa limite punto a punto frente a NeuralFoil todo turbulento, y resistencia leida en la estela.
Uso: capa_perfil.py curvado|gota angulo [--celdas 240 --niveles 6 --banda 20 --t 15 --medio 5 --xtr 0.02 --guarda salida/campo.npz --estado 1 (capa fina celda a celda) y las opciones de examen.py]   (siempre plano, ley 4)
Si la estela ya trae la resistencia de mas, el aire la pierde de verdad; si solo la trae la fuerza, la inventa la pared. Si la capa ya es gruesa en x/c = 0,05, el fallo esta en el morro."""
import sys, time, warnings
import numpy as np, warp as wp
sys.path[:0] = [".", "herramientas", "prototipo"]
for a, b in (("ley", "4"), ("plano", "1"), ("banda", "20"), ("niveles", "6")):
    if "--" + a not in sys.argv: sys.argv += ["--" + a, b]
from glb import leer
from corte import soldar
from diagnostico import contorno
from examen import lejano, op, tunel_perfil
from placa import muestrea, u_mas

def cp_de(p, U): return np.log1p(3 * p) / 3 / (0.5 * U * U)   # el aire de la red es isotermo: con p tal cual, la presion total sube un 1 % donde hay succion y parece que el aire gana energia

def capa(T, P, n, ut):
    """grosores de la capa limite en la normal n que sale del punto P (mm). Lo de fuera es lo que da Bernoulli con la presion de cada punto: vale en las dos caras, aunque el aire de fuera no sea uniforme"""
    N = T.fino; U = N.U; y = np.arange(1.5, 90, 0.5); q = muestrea(T, P + y[:, None] * N.dx * n); t = np.array([n[1], -n[0]]); u = q[:, [0, 2]] @ t / U; ui = np.sqrt(np.maximum(1 - cp_de(q[:, 3], U), 1e-6)); ok = np.isfinite(u); y, u, ui = y[ok], np.abs(u[ok]), ui[ok]
    if len(y) < 5 or y[0] > 4: return np.nan, np.nan, np.nan, np.nan
    yb = np.geomspace(0.01, y[0], 40)[:-1]; ub = ut / U * u_mas(yb * ut / N.p.nu); ub = ub * u[0] / max(ut / U * float(u_mas(y[0] * ut / N.p.nu)), 1e-9) if ut > 0 else 0 * yb; Y, V, I = np.r_[yb, y], np.r_[ub, u], np.r_[np.full(len(yb), ui[0]), ui]; ue = ui[0]
    g = (V / I) ** 2; k = np.where(g > 0.985)[0]; k = k[0] + 1 if len(k) else len(Y); Y, V, I = Y[:k + 6], V[:k + 6], I[:k + 6]; f = lambda a: (0.5 * (a[1:] + a[:-1]) * np.diff(Y)).sum() * N.dx
    d, th = f((I - V) / ue), f(V * (I - V) / ue ** 2); return ue, th, d / max(th, 1e-9), Y[min(k, len(Y) - 1)]

def estela(T, x, g, z0, alto=60.0):
    """resistencia por la formula de Jones en un corte de la estela, a través del viento, a x mm del borde de salida"""
    e, m = np.array([np.cos(g), np.sin(g)]), np.array([-np.sin(g), np.cos(g)]); s = np.arange(-alto, alto, T.fino.dx / 2); q = muestrea(T, z0 + x * e + s[:, None] * m); U = T.U; cp = cp_de(q[:, 3], U); G = cp + (q[:, :3] ** 2).sum(1) / U ** 2; ok = np.isfinite(G); s, cp, G = s[ok], cp[ok], G[ok]
    base = np.median(G[np.abs(s) > 0.75 * alto]); i = np.sqrt(np.maximum(G - cp, 0)) * (np.sqrt(max(base, 0)) - np.sqrt(np.maximum(G, 0))); return 2 * (0.5 * (i[1:] + i[:-1]) * np.diff(s)).sum() / 120, base, G.min()

if __name__ == "__main__":
    pieza, g = sys.argv[1], float(sys.argv[2]); r = np.radians(g); v, f = soldar(*leer("salida/perfil.glb")[pieza]); c = op("celdas", 240); dx = 120 / c; v = v[:, [0, 2, 1]] * [1, -1, 1]
    if pieza == "curvado": v = v - [0, 0, 90]
    t0 = time.time(); T, h = tunel_perfil({pieza: (v, f)}, dx, dx, g); tc = c / T.U / h; cl = op("cl", 0.0)
    if not cl and op("lejano", 1): cl = lejano(pieza, v, f, g, c, op("niveles", 6))
    if cl: T.torbellino(cl, 120.0, 30.0, 0.0)
    T.avanza(int(op("t", 15.0) * tc)); F = T.fuerzas(int(op("medio", 5.0) * tc), media=True).sum(0) / (120 * dx); giro = lambda F: (F[1] * np.cos(r) - F[0] * np.sin(r), F[0] * np.cos(r) + F[1] * np.sin(r))
    N = T.fino; nb = N.nb; S = N.S.numpy()[:nb][:, [0, 2]]; S = S / np.maximum(np.linalg.norm(S, axis=1), 1e-9)[:, None]; ro = N.roce.numpy()[:nb]; A = N.Q.numpy()[:nb, 0]; R = (S * (A * ro ** 2)[:, None]).sum(0) * dx ** 2 / (0.5 * N.U ** 2) / (120 * dx); tot, roz = giro(F[[0, 2]]), giro(R)
    if "--guarda" in sys.argv: np.savez_compressed(op("guarda", "campo"), **{f"{k}{l}": a for l, Q in enumerate(T.N) for k, a in (("m", Q.campo()[:, 0]), ("b", Q.bid.numpy()[:, 0]), ("c", Q.chi.numpy()[:, 0]), ("o", Q.o), ("d", Q.dx))}, n=len(T.N), U=T.U, lista=N.lista.numpy()[:nb], N=N.N.numpy()[:nb], S=N.S.numpy()[:nb], roce=ro, F=N.F.numpy()[:nb], A=A, E=N.E.numpy()[:nb], V=N.V.numpy()[:nb], P=N.P.numpy()[:nb])
    p, ex, cu = contorno(v, f, -80); print(f"{pieza} {g:+g} grados, {c} celdas, campo lejano {cl:.3f}, {time.time() - t0:.0f} s: Cl={tot[0]:.4f} Cd={tot[1]:.4f} = roce {roz[1]:.4f} + presion {tot[1] - roz[1]:.4f}")
    import neuralfoil as nf
    with warnings.catch_warnings(): warnings.simplefilter("ignore"); xt = op("xtr", 0.02); B = nf.get_aero_from_coordinates(p, alpha=g, Re=op("re", 8e5), xtr_upper=xt, xtr_lower=xt, model_size="xlarge", include_boundary_layer=True)
    L = lambda k: float(np.ravel(B[k])[0]); print(f"  NeuralFoil todo turbulento, misma forma: Cl={L('CL'):.4f} Cd={L('CD'):.4f}"); X = np.asarray(nf.bl_x_points); z0 = np.array([ex + cu, p[0, 1] * cu])
    print("  estela, a x cuerdas del borde de salida: Cd, presion total fuera y minima | " + "  ".join("%.2f: %.4f %.3f %.2f" % (x, *estela(T, x * 120, r, z0)) for x in (0.05, 0.1, 0.25, 0.5, 1.0, 2.0)))
    c2 = N.lista.numpy()[:, [0, 2]] * dx + N.o[[0, 2]]; q = p * cu + [ex, 0]; d = np.roll(q, -1, 0) - np.roll(q, 1, 0); d[0] = q[1] - q[-2]; d[-1] = d[0]; no = np.c_[d[:, 1], -d[:, 0]] / np.linalg.norm(d, axis=1)[:, None]; m = len(q) // 2
    for cara, I, nom in (("extrados", np.arange(1, m), "upper"), ("intrados", np.arange(m + 1, len(q) - 1), "lower")):
        print(f"  {cara}: x/c, velocidad fuera, theta/c x1000, H y Cf x1000 (tunel | NeuralFoil), borde en celdas"); D = B["boundary_layer"][nom]
        for x in (0.02, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95):
            i = I[np.abs(p[I, 0] - x).argmin()]; w = (np.linalg.norm(c2 - q[i], axis=1) < 6 * dx) & (N.N.numpy()[:nb][:, [0, 2]] @ no[i] > 0.9); ut = np.sqrt((A[w] * ro[w] ** 2).sum() / max(A[w].sum(), 1e-9)); ue, th, H, y = capa(T, q[i], no[i], ut); o = lambda k: float(np.interp(p[i, 0], X, np.ravel(D[k]))); Rt = abs(o("ue_over_vinf")) * o("theta") * op("re", 8e5)
            print(f"    {p[i, 0]:.3f}  {ue:.3f} | {abs(o('ue_over_vinf')):.3f}   {1e3 * th / 120:6.3f} | {1e3 * o('theta'):6.3f}   {H:.2f} | {o('H'):.2f}   {2e3 * (ut / N.U) ** 2 / max(ue, 1e-3) ** 2:.2f}   {y:.0f}", flush=True)
        if N.fina and op("estado", 0):   # lo que lleva la capa fina a lo largo de la pared, por tramos de x/c
            E = N.E.numpy()[:nb]; V = np.linalg.norm(N.V.numpy()[:nb][:, :3], axis=1) / N.U; j = np.array([I[np.linalg.norm(q[I] - a, axis=1).argmin()] for a in c2]); su = (np.linalg.norm(c2 - q[j], axis=1) < 2.5 * dx) & ((N.N.numpy()[:nb][:, [0, 2]] * no[j]).sum(1) > 0.5); xc = p[j, 0]
            print("    capa fina: x/c, celdas, velocidad (min y max), theta/c x1000 (tunel | NeuralFoil), H (min, max | NeuralFoil), n maxima, parte turbulenta")
            B0 = np.r_[0, 0.005, 0.01, 0.02, 0.03, np.arange(0.05, 1.001, 0.05)]
            for a, b in zip(B0[:-1], B0[1:]):
                w = su & (xc >= a) & (xc < b) & (A > 0)
                if w.any(): o = lambda k: float(np.interp((a + b) / 2, X, np.ravel(D[k]))); print(f"    {a:.3f}-{b:.3f} {w.sum():3d}  {V[w].min():.3f} {V[w].max():.3f}  {1e3 * np.average(E[w, 0], weights=A[w]) * dx / 120:6.3f} | {1e3 * o('theta'):6.3f}  {E[w, 1].min():.2f} {E[w, 1].max():.2f} | {o('H'):.2f}  {E[w, 2].max():6.2f}  {np.average(E[w, 3], weights=A[w]):.2f}", flush=True)
