"""¿Se despegaria el aire en la realidad? El tunel no lo ve; aqui se calcula aparte con las presiones que el mide (metodo y criterio en notas/desprendimiento.md).
Uso: desprende.py ideal [grados ...]                  la NACA 4412 con las presiones del flujo ideal, sin grafica (solo para probar el programa)
     desprende.py examen [grados ...] [--celdas 60] [--U 0.1]     la NACA 4412 con las presiones del tunel: es el examen del metodo
     --turbulenta: la capa limite se vuelve turbulenta al 5 % del recorrido (polvo, goma y estela de la pieza de delante) en vez de cuando le toque
     desprende.py aleron <nombre> [--glb salida/aleron.glb] [--paso 25] [--detalle pieza]     cada pieza del aleron, corte a corte, con salida/tunel/<nombre>.npz -> resultados/desprende-<nombre>.json"""
import sys, json
import numpy as np
sys.path[:0] = ["herramientas", "prototipo"]
from glb import leer
from corte import soldar, cortar
def op(n, d): return type(d)(sys.argv[sys.argv.index("--" + n) + 1]) if "--" + n in sys.argv else d
NU, V = 1.5e-5, 50.0; H_SEP = 2.4                          # aire, 180 km/h; H_SEP fijado en las notas: no se toca
ALAS = {"plano": "plano principal", "plano_fija": "plano principal", "plano_ranura": "plano principal", "plano_2": "segundo plano", "plano_2_fija": "segundo plano", "aleta_1": "aletas", "aleta_1_fija": "aletas", "aleta_2": "aletas", "aleta_2_fija": "aletas",
        "aleta_3": "aletas", "aleta_3_fija": "aletas", "cascada": "cascada", "cascada_2": "cascada"}
def h1(H): return 3.3 + np.where(H <= 1.6, 0.8234 * np.maximum(H - 1.1, 1e-3) ** -1.287, 1.5501 * np.maximum(H - 0.6778, 1e-3) ** -3.064)   # Cebeci y Bradshaw
TH = np.r_[np.linspace(1.12, 1.6, 400), np.linspace(1.601, 6, 1200)]; TH1 = h1(TH)
def h_de(H1): return np.interp(-H1, -TH1, TH)              # H1 decrece con H
def capa(s, ue, nu, n=3000):
    """capa limite desde el remanso. s: recorrido en m; ue: velocidad fuera de la capa en m/s. Devuelve (s de transicion, s de despegue o None, H maximo antes)"""
    x = np.linspace(0, s[-1], n); u = np.maximum(np.interp(x, s, ue), 1e-3 * ue.max()); d = np.gradient(u, x); ds = x[1]
    I = np.r_[0, np.cumsum((u[1:] ** 5 + u[:-1] ** 5) / 2 * ds)]; t2 = 0.45 * nu * I / u ** 6; t2[0] = t2[1]; lam = t2 / nu * d; rt = u * np.sqrt(t2) / nu; rx = np.maximum(u * x / nu, 1.0)
    p = np.where((rx > 1e3) & ((lam < -0.09) | (rt > 1.174 * (1 + 22400 / rx) * rx ** 0.46)))[0]
    if TURB: p = np.r_[np.searchsorted(x, 0.05 * x[-1]), p][:1]      # aire ya revuelto: transicion al 5 % del recorrido
    if not len(p): return s[-1], None, 0.0
    i = p[0]; t = np.sqrt(t2[i]); H = 1.4; e = u[i] * t * h1(H); m = H
    for k in range(i, n - 1):
        cf = 0.246 * 10 ** (-0.678 * H) * max(u[k] * t / nu, 20) ** -0.268; H1 = e / (u[k] * t)
        t = max(t + ds * (cf / 2 - (H + 2) * t / u[k] * d[k]), 1e-9); e += ds * 0.0306 * u[k] * max(H1 - 3, 1e-3) ** -0.6169; H = float(h_de(e / (u[k + 1] * t))); m = max(m, H)
        if H >= H_SEP: return x[i], x[k + 1], m
    return x[i], None, m
def suaviza(s, y, a):
    """media con peso gaussiano de anchura a a lo largo del recorrido (puntos a distancias iguales)"""
    k = int(np.ceil(3 * a / (s[1] - s[0]))); w = np.exp(-0.5 * (np.arange(-k, k + 1) * (s[1] - s[0]) / a) ** 2); q = np.pad(y, k, mode="edge"); return np.convolve(q, w / w.sum(), "valid")
def ramas(K, f, celda, n=400):
    """K: contorno cerrado (x, z) en mm; f(puntos, normales) -> Cp. Devuelve la cara de succion: punto de la cuerda en que se despega (None: llega al final), transicion, H maximo, sustentacion por unidad de cuerda, Cp minimo, cuerda"""
    K = np.r_[K, K[:1]]
    if ((K[1:, 0] - K[:-1, 0]) * (K[1:, 1] + K[:-1, 1])).sum() > 0: K = K[::-1]        # antihorario
    A = K[:-1]; D = np.linalg.norm(A[:, None] - A[None], axis=2); i, j = np.unravel_index(D.argmax(), D.shape); ba, bs = (A[i], A[j]) if A[i, 0] < A[j, 0] else (A[j], A[i]); c = D.max(); t = (bs - ba) / c
    g = np.r_[0, np.cumsum(np.hypot(*np.diff(K, axis=0).T))]; q = np.linspace(0, g[-1], 2 * n + 1)[:-1]; P = np.c_[np.interp(q, g, K[:, 0]), np.interp(q, g, K[:, 1])]; T = np.roll(P, -1, 0) - np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.c_[T[:, 1], -T[:, 0]]
    cp = f(P, N); mal = ~np.isfinite(cp); h = g[-1] / (2 * n)
    if mal.mean() > 0.4: return None
    cp[mal] = np.interp(np.where(mal)[0], np.where(~mal)[0], cp[~mal], period=2 * n); xc = (P - ba) @ t / c
    cl = float(-(cp[:, None] * N).sum(0)[1] * h / c); r = np.where(xc < 0.5)[0]; i0 = r[cp[r].argmax()]; ie = int(np.argmin(np.linalg.norm(P - bs, axis=1))); S = []
    for paso in (1, -1):
        I = (i0 + paso * np.arange(((ie - i0) * paso) % (2 * n) + 1)) % (2 * n)
        if len(I) < 20: continue
        s = np.arange(len(I)) * h; b = suaviza(s, cp[I], max(celda, 0.01 * s[-1])); ue = V * np.sqrt(np.maximum(1 - b, 0)); ue[0] = 0
        a, z, H = capa(s * 1e-3 * ESC, ue, NU); x = lambda w: float(np.interp(w / (1e-3 * ESC), s, xc[I])); S.append((float(b.mean()), None if z is None else x(z), x(a), H, float(b.min())))
    m = min(S); return dict(despega=m[1], transicion=m[2], H=m[3], cl=cl, cpmin=m[4], cuerda=float(c))
TURB = "--turbulenta" in sys.argv
ESC = 1.0                                                  # escala de la pieza respecto a la real (el examen la usa para llegar a Re = 800 000)
class Datos(dict):
    files = property(lambda s: list(s))
def sonda(D, y):
    """Cp del tunel sobre el contorno cortado en el plano y (NaN donde no hay celdas de pared cerca)"""
    from pinta import presion
    f = presion(D)
    def g(P, N): c = f(np.c_[P[:, 0], np.full(len(P), y), P[:, 1]], np.c_[N[:, 0], np.zeros(len(N)), N[:, 1]]); return np.where(c == 0, np.nan, c)
    return g
def di(r): return "llega al final" if r["despega"] is None else f"despega al {100 * r['despega']:.0f} %"
def cuatro(modo, G):
    global ESC
    from diagnostico import paneles, contorno
    v, f = soldar(*leer("salida/perfil.glb")["curvado"]); v = v[:, [0, 2, 1]] * [1, -1, 1] - [0, 0, 90]; ESC = 8e5 * NU / V / 0.12; dx = 120 / op("celdas", 60); R = {}
    for g in G:
        if modo == "ideal":
            p, ex, c = contorno(v, f, -80); m, cp, no, L = paneles(p, np.radians(g)); K = p[:-1] * 120; q = np.r_[False, np.ones(len(m) - 2, bool), False]; m, cp, no = m[q], cp[q], no[q]   # los dos tramos que cierran el borde de salida dan un pico que el aire real no tiene
            def fn(P, N): d = ((P[:, None] - m[None] * 120) ** 2).sum(2) + 1e4 * ((N @ no.T) < 0.2); I = np.argsort(d, 1)[:, :2]; w = 1 / (np.take_along_axis(d, I, 1) + 1e-6); return (cp[I] * w).sum(1) / w.sum(1)
        else:
            from examen import tunel_perfil
            b = op("ancho", 8) * dx; T, h = tunel_perfil({"curvado": (v, f)}, dx, b, g); tc = op("celdas", 60) / op("U", 0.1) / h; T.avanza(int(25 * tc)); T.avanza(int(5 * tc), media=True); N0 = T.fino; M = N0.campo(); L = N0.lista.numpy(); q = np.array([0, 160.0, 0])
            D = Datos(dx=dx, o=N0.o + q, pos=L * dx + N0.o + q, normal=N0.N.numpy()[:, :3], cp=M[L[:, 0], L[:, 1], L[:, 2], 3] / (0.5 * N0.U ** 2)); fn = sonda(D, 80.0); K = max(cortar(v, f, 1, -80), key=len)
        r = ramas(K, fn, dx); R[g] = r["despega"] if r["despega"] is not None else 1.0; print(f"NACA 4412 a {g:+.0f} grados ({modo}): {di(r)} de la cuerda; transicion al {100 * r['transicion']:.0f} %, H maximo {r['H']:.2f}, Cp minimo {r['cpmin']:.2f}, Cz {r['cl']:.2f}", flush=True)
    if modo == "examen" and {4, 8, 20} <= set(R):
        A = sorted(R); k = next((i for i in range(1, len(A)) if R[A[i]] <= 0.8 < R[A[i - 1]]), None); cruza = None if k is None else A[k - 1] + (R[A[k - 1]] - 0.8) / (R[A[k - 1]] - R[A[k]]) * (A[k] - A[k - 1]); ok = [R[4] >= 0.85 and R[8] >= 0.85, cruza is not None and 10 <= cruza <= 18, R[20] < 0.7]
        print(f"1) pegado a 4 y 8 grados: {'si' if ok[0] else 'NO'}   2) pasa por el 80 % a {'ningun angulo' if cruza is None else f'{cruza:.1f} grados'} (entre 10 y 18): {'si' if ok[1] else 'NO'}   3) despegado a 20: {'si' if ok[2] else 'NO'}   -> {'APROBADO' if all(ok) else 'SUSPENDIDO'}")
def aleron(nom):
    D = np.load(f"salida/tunel/{nom}.npz"); D = Datos({k: D[k] for k in ("dx", "o", "pos", "normal", "cp")}); G = leer(op("glb", "salida/aleron.glb")); dx = float(D["dx"]); F = []; Y = np.arange(op("paso", 25) / 2 + 100, 900, op("paso", 25)); fs = {y: sonda(D, y) for y in Y}
    for n in ALAS:
        if n not in G: continue
        v, f = soldar(*G[n])
        for y in Y:
            for K in cortar(v, f, 1, y):
                if np.ptp(K[:, 0]) < 15: continue
                r = ramas(K, fs[y], dx)
                if r: F.append(dict(pieza=n, grupo=ALAS[n], y=float(y), **r))
    clase = lambda r: "pegada" if r["despega"] is None or r["despega"] >= 0.9 else "al limite" if r["despega"] >= 0.7 else "despegada"
    for r in F: r["clase"] = clase(r); r["carga"] = -r["cl"] * r["cuerda"]
    W = sum(r["carga"] for r in F); print(f"{nom}: {len(F)} cortes. Reparto de la carga de cada grupo (%), segun como iria el aire de verdad\n| Grupo | pegada | al limite | despegada | despegue mas temprano |\n|---|---|---|---|---|")
    for g in dict.fromkeys(ALAS.values()):
        L = [r for r in F if r["grupo"] == g]; w = sum(r["carga"] for r in L)
        if not L: continue
        q = min(L, key=lambda r: 1 if r["despega"] is None else r["despega"]); print(f"| {g} | " + " | ".join(f"{100 * sum(r['carga'] for r in L if r['clase'] == c) / w:.0f}" for c in ("pegada", "al limite", "despegada")) + f" | {q['pieza']} a y={q['y']:.0f}, {di(q)} |")
    print(f"| **Todo** | " + " | ".join(f"{100 * sum(r['carga'] for r in F if r['clase'] == c) / W:.0f}" for c in ("pegada", "al limite", "despegada")) + " | |")
    if "--detalle" in sys.argv:
        for r in F:
            if r["pieza"].startswith(op("detalle", "")): print(f"{r['pieza']:14s} y={r['y']:.0f} cuerda {r['cuerda']:.0f} mm, Cz {r['cl']:+.2f}, Cp min {r['cpmin']:.2f}, transicion {100 * r['transicion']:.0f} %, H {r['H']:.2f}, {di(r)}: {r['clase']}")
    json.dump(F, open(f"resultados/desprende-{nom}{'-turbulenta' if TURB else ''}.json", "w"), indent=0)
if __name__ == "__main__":
    k = sys.argv[1]; A = []
    for a in sys.argv[2:]:
        if a[:2] == "--": break
        A.append(a)
    aleron(A[0]) if k == "aleron" else cuatro(k, [float(a) for a in A] or [4, 8, 10, 12, 14, 16, 18, 20])
