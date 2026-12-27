"""Examen de la ley de pared cuando sube la presion: la gota NACA 0024 a 0 grados, todo turbulento, contra la capa resuelta fina con la misma presion (capa_sa.py). Criterio: D (roce) y E (grosor), notas/capa-limite.md.
Uso: subida.py [--celdas 240 y las opciones de examen.py, como --medida 0] [--perfil 1: velocidad y turbulencia a cada altura en 0,6 y 0,8, tunel y referencia]"""
import sys, time
import numpy as np
sys.path[:0] = [".", "herramientas", "prototipo"]
for a, b in (("ley", "4"), ("plano", "1"), ("banda", "20"), ("niveles", "6"), ("ncrit", "0"), ("chi", "3")):
    if "--" + a not in sys.argv: sys.argv += ["--" + a, b]
from capa_perfil import capa
from capa_sa import caras, marcha
from corte import soldar
from diagnostico import contorno
from examen import op, tunel_perfil
from glb import leer
from placa import muestrea

EST = (0.4, 0.5, 0.6, 0.7, 0.8, 0.9)

def referencia(s, ue, th0, nu, guarda=()):
    """capa resuelta fina con esa velocidad de fuera, desde un perfil de placa plana con el mismo theta. Todo en cuerdas y viento = 1"""
    f = caras(4e-6, 0.12); sp = np.r_[0, np.geomspace(1e-4, 0.8, 250)]; u = np.full(len(sp), ue[0]); a, _ = marcha(sp, u, nu, f); x = float(a[np.searchsorted(a[:, 3], th0), 0]); p = marcha(sp, u, nu, f, guarda=(x,))[1][x]; return marcha(s, ue, nu, f, u0=p["u"], c0=p["c"], guarda=guarda)

if __name__ == "__main__":
    v, f = soldar(*leer("salida/perfil.glb")["gota"]); v = v[:, [0, 2, 1]] * [1, -1, 1]; c = op("celdas", 240); dx = 120 / c; t0 = time.time(); T, h = tunel_perfil({"gota": (v, f)}, dx, dx, 0.0); tc = c / T.U / h
    T.avanza(int(op("t", 15.0) * tc)); F = T.fuerzas(int(op("medio", 5.0) * tc), media=True).sum(0) / (120 * dx); N = T.fino; nb = N.nb; ro, A, no3 = N.roce.numpy()[:nb], N.Q.numpy()[:nb, 0], N.N.numpy()[:nb][:, [0, 2]]; V = np.linalg.norm(N.V.numpy()[:nb][:, :3], axis=1) / N.U; E = N.E.numpy()[:nb]
    p, ex, cu = contorno(v, f, -80); q = p * cu + [ex, 0]; d = np.roll(q, -1, 0) - np.roll(q, 1, 0); d[0] = q[1] - q[-2]; d[-1] = d[0]; no = np.c_[d[:, 1], -d[:, 0]] / np.linalg.norm(d, axis=1)[:, None]; m = len(q) // 2; c2 = N.lista.numpy()[:nb][:, [0, 2]] * dx + N.o[[0, 2]]
    print(f"gota a 0 grados, {c} celdas, medida {N.medida}, {time.time() - t0:.0f} s: Cl={F[2]:+.4f} Cd={F[0]:.4f}"); R = []
    for I in (np.arange(m, 0, -1), np.arange(m, len(q) - 1)):   # las dos caras, del morro atras
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q[I], axis=0), axis=1))] / cu; x = p[I, 0]; j = np.array([np.linalg.norm(q[I] - a, axis=1).argmin() for a in c2]); su = (np.linalg.norm(c2 - q[I][j], axis=1) < 2.5 * dx) & ((no3 * no[I][j]).sum(1) > 0.5) & (A > 0); sc = s[j]
        media = lambda z, a: np.array([np.average(z[w], weights=A[w]) if (w := su & (np.abs(sc - b) < 3 / c)).any() else np.nan for b in a]); g = np.linspace(np.interp(0.1, x, s), np.interp(0.95, x, s), 300); ue = media(V, g); a = referencia(g, ue, float(media(E[:, 0], g[:1])[0]) * dx / 120, 1 / op("re", 8e5), tuple(float(np.interp(e, x, s)) for e in (0.6, 0.8))); a, pf = a; fila = []
        for e in EST:
            i = I[np.abs(x - e).argmin()]; w = (np.linalg.norm(c2 - q[i], axis=1) < 6 * dx) & (no3 @ no[i] > 0.9); ut = np.sqrt((A[w] * ro[w] ** 2).sum() / A[w].sum()); u, th, H, _ = capa(T, q[i], no[i], ut); k = np.abs(a[:, 0] - np.interp(p[i, 0], x, s)).argmin(); fila.append((2 * (ut / N.U) ** 2 / a[k, 1] ** 2, a[k, 2], th / 120, a[k, 3], H, a[k, 4], a[k, 1]))
        R.append(fila)
        if op("perfil", 0) and I[0] < I[-1]:
            for e, r in zip((0.6, 0.8), pf.values()):
                i = I[np.abs(x - e).argmin()]; h = np.array([0.5, 1, 1.6, 2.1, 2.6, 3.5, 5, 7, 10, 14, 20]); z = muestrea(T, q[i] + h[:, None] * dx * no[i]); tg = np.array([no[i][1], -no[i][0]]); ut = np.abs(z[:, [0, 2]] @ tg) / T.U; ch = z[:, 4]; hc = h / c
                print(f"  perfil en {e}: celdas, u/fuera (tunel, referencia), chi (tunel, referencia), esfuerzo x1000 de la referencia"); nt = 1 / op("re", 8e5) * (1 + r["c"] ** 4 / (r["c"] ** 3 + 7.1 ** 3)) * np.gradient(r["u"], r["y"])
                for k in range(len(h)): print(f"    {h[k]:4.1f}  {ut[k] / r['ue']:.3f} {np.interp(hc[k], r['y'], r['u']) / r['ue']:.3f}   {ch[k]:6.1f} {np.interp(hc[k], r['y'], r['c']):6.1f}   {1e3 * np.interp(hc[k], r['y'], nt):.2f}")
    R = np.array(R).mean(0); bien = []
    print("  x/c, velocidad fuera | Cf x1000: tunel, referencia | theta x1000: tunel, referencia | H: tunel, referencia | desplazamiento x1000: tunel, referencia")
    for e, (cf, cr, th, tr, H, Hr, u) in zip(EST, R):
        D = abs(cf - cr) <= max(0.15 * abs(cr), 3e-4); G = abs(th * H / (tr * Hr) - 1) <= 0.1; bien += [D, G] if cr > 0 else []; print(f"  {e:.1f} {u:.3f} | {1e3 * cf:.2f} {1e3 * cr:.2f} D {'si' if D else 'NO'} | {1e3 * th:.2f} {1e3 * tr:.2f} | {H:.2f} {Hr:.2f} | {1e3 * th * H:.2f} {1e3 * tr * Hr:.2f} ({100 * (th * H / (tr * Hr) - 1):+.0f} %) E {'si' if G else 'NO'}" + ("" if cr > 0 else "   referencia despegada: no cuenta"))
    print("  APRUEBA" if all(bien) else "  SUSPENDE", f"{sum(bien)} de {len(bien)}", flush=True)
