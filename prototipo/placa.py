"""Examen propio de la pared: placa plana de 1000 mm a Re = 2 millones, alineada con la malla o girada (criterio en notas/capa-limite.md).
Uso: placa.py [--dx 2] [--gira 0] [--ley 4] [--lejos 1.6] [--banda 20] [--niveles 5] [--t 4] [--perfil x]  (t: veces que el aire recorre la placa)"""
import sys, time
import numpy as np, warp as wp
sys.path[:0] = [".", "herramientas", "prototipo"]
from receta import RECETA
from anidado import Anidado
from examen import op
from banco.capa import cf_ks, integra, placa, prisma

def u_mas(y):
    """ley de pared del modelo, en numpy"""
    y = np.asarray(y, float); a1, a2, b1, b2 = 8.148221580024245, -6.9287093849022945, 7.4600876082527945, 7.468145790401841
    u = 5.0333908790505579 + 2.5496773539754747 * np.log((y + a1) ** 2 + b1 ** 2) - 1.3301651588535228 * np.log((y + a2) ** 2 + b2 ** 2) - 3.599459109332379 * np.arctan2(b1, y + a1) - 3.6397531868684494 * np.arctan2(b2, y + a2)
    return np.where(y < 1, y, u)

def muestrea(T, P):
    """velocidad media (y turbulencia) en los puntos P (x, z) en mm, de la malla mas fina que los rodee entera con celdas que calcula (las del borde entre mallas no se promedian); nan si ninguna"""
    r = np.full((len(P), 5), np.nan)
    for N in T.N:                                                    # de gruesa a fina: la fina pisa
        M = N.campo()[:, 0].astype(float); B = N.bid.numpy()[:, 0]; X = N.chi.numpy()[:, 0] if N.turb else np.zeros(B.shape); M = np.concatenate([M, X[..., None]], -1); q = (P - N.o[[0, 2]]) / N.dx; i = np.floor(q).astype(int); t = q - i
        ok = (i >= 0).all(1) & (i + 1 < B.shape).all(1); s = np.zeros((len(P), 5))
        for a in (0, 1):
            for b in (0, 1): I, K = np.where(ok, i[:, 0] + a, 0), np.where(ok, i[:, 1] + b, 0); w = np.abs(1 - a - t[:, 0]) * np.abs(1 - b - t[:, 1]); ok &= (B[I, K] >= -1) | (B[I, K] == -5); s += w[:, None] * M[I, K]
        r[ok] = s[ok]
    return r

def corre(dx, gira, ley, lejos, banda, niveles, t, **k):
    g = np.radians(gira); e, n = np.array([np.cos(g), np.sin(g)]), np.array([-np.sin(g), np.cos(g)]); p = placa(1000, 20); v, f = prisma(p @ np.array([e, n]), -50, 50)
    D = dx * 2 ** (niveles - 1); caja = np.round(np.array([-800, 2000, 0, 1, -800, 800 + 1000 * np.sin(g)]) / D) * D; T = Anidado({"placa": (v, f)}, [caja], dx, 1000, 2e6, U=0.1, cs=0.0 if ley == 4 else 0.1, suelo=False, lado="periodico", ley=ley, dmin=0.1, lejos=lejos, ang=gira, plano=True, banda=banda, niveles=niveles, **k)
    tc = 1000 / dx / 0.1 / 2 ** (niveles - 1); T.avanza(t * tc); wp.synchronize(); F = T.fuerzas(0.5 * tc, media=True).sum(0); return T, e, n, F

def analiza(T, e, n, X):
    N = T.fino; nu = N.p.nu; I = N.lista.numpy(); c = I[:, [0, 2]] * N.dx + N.o[[0, 2]]; nn = N.N.numpy()[:, [0, 2]]; arriba = nn @ n > 0.99; x = c @ e; ro = N.roce.numpy()[:N.nb]; A = N.Q.numpy()[:N.nb, 0]; pasos = T.N[0].nm * 2 ** (len(T.N) - 1); Ft = N.F.numpy()[:N.nb][:, [0, 2]] @ e / pasos; S = []
    for lado, w in (("arriba", arriba), ("abajo", nn @ n < -0.99)): w = w & (x > 300) & (x < 850); S.append((lado, Ft[w].sum() / (A[w] * ro[w] ** 2).sum(), 2e3 * (A[w] * ro[w] ** 2).sum() / A[w].sum() / N.U ** 2))
    T.neto = S; S = []
    for x0 in X:
        w = arriba & (np.abs(x - x0) < 20); ut = np.sqrt((A[w] * ro[w] ** 2).sum() / A[w].sum()); tau = Ft[w].sum() / A[w].sum(); y = np.arange(1.5, 60 / N.dx, 0.5); P = x0 * e + (10 + y[:, None] * N.dx) * n; q = muestrea(T, P); u = q[:, [0, 2]] @ e; ok = np.isfinite(u); y, u, ch = y[ok], u[ok], q[ok, 4]
        yb = np.geomspace(0.01, y[0], 40)[:-1]; r = integra(np.r_[yb, y], np.r_[ut * u_mas(yb * ut / nu), u]); re = r["ue"] * r["theta"] / nu; cf = 2 * ut ** 2 / r["ue"] ** 2
        S.append(dict(x=x0, cf=cf, cf_fuerza=2 * tau / r["ue"] ** 2, ks=float(cf_ks(re)), re=re, theta=r["theta"] * N.dx, H=r["H"], d99=r["delta99"], area=A[w].sum() * N.dx / 40, y=y * ut / nu, u=u / ut, chi=ch, ut=ut, ue=r["ue"], bruto=(yb, y, u)))
    return S

if __name__ == "__main__":
    dx, gira = op("dx", 2.0), op("gira", 0.0); t0 = time.time(); T, e, n, F = corre(dx, gira, op("ley", 4), op("lejos", 1.6), op("banda", 20), op("niveles", 5), op("t", 4.0), **{**({q: d for q, d in RECETA.items() if q not in ("cs", "lejos")} | {"ncrit": 0.0} if op("ley", 4) == 4 else {}), **{q: op(q, d) for q, d in (("hib", 0.02), ("hibf", 0.3), ("fina", 1), ("ncrit", 0.0), ("chi", 0.02), ("liso", 3.0), ("medida", 0), ("masa", 0.0), ("amort", 0.01), ("cada", 16)) if "--" + q in sys.argv}}); X = np.arange(300, 850, 50.0); S = analiza(T, e, n, X)
    print(f"placa {gira:g} grados, celda {dx:g} mm, {T.celdas / 1e6:.2f} M celdas por paso grueso, {time.time() - t0:.0f} s | fuerza a lo largo y a traves (x1000): {1e3 * (F[[0, 2]] @ e) / (1000 * dx):.3f} {1e3 * (F[[0, 2]] @ n) / (1000 * dx):.3f}")
    for s in S[::2]: print(f"  x={s['x']:.0f}: Cf={1e3 * s['cf']:.3f} frente a KS {1e3 * s['ks']:.3f} ({100 * (s['cf'] / s['ks'] - 1):+.1f} %)  Re_th={s['re']:.0f} H={s['H']:.2f} d99={s['d99']:.1f} celdas, y+ por celda {s['ut'] / T.fino.p.nu:.0f}, Ue={s['ue'] / 0.1:.3f}, area {s['area']:.3f}")
    print("  de 300 a 850 mm, " + "; ".join(f"{l}: roce aplicado / ley = {q:.3f}, ley {c:.3f}" for l, q, c in T.neto))
    th = np.array([s["theta"] for s in S]); cf = np.array([s["cf"] for s in S]); w = (X >= 400) & (X <= 800); q = 0.5 * cf[w]; ig = (0.5 * (q[1:] + q[:-1]) * np.diff(X[w])).sum(); H, ue = (np.array([s[k] for s in S])[w] for k in ("H", "ue")); a = (H + 2) * th[w] / ue; pr = (0.5 * (a[1:] + a[:-1]) * np.diff(ue)).sum(); dt = th[w][-1] - th[w][0]
    print(f"  balance de 400 a 800: crece theta {dt:.3f} mm, integral de Cf/2 {ig:.3f} mm ({100 * (dt / ig - 1):+.0f} %); contando que el aire de fuera acelera ({pr:.3f} mm), {100 * ((dt + pr) / ig - 1):+.0f} %", flush=True)
    if "--perfil" in sys.argv:
        s = min(S, key=lambda s: abs(s["x"] - op("perfil", 600.0)))
        for y, u, c in list(zip(s["y"], s["u"], s["chi"]))[:24]: print(f"    y+={y:7.0f} u+={u:6.2f} (ley {float(u_mas(y)):6.2f})  chi={c:7.1f} (ley {0.41 * y:7.1f})")
