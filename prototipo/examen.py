"""Examen del tunel de viento con casos de resultado conocido (criterio en notas/tunel.md).
Uso: examen.py esfera | 4412 [angulos] | 0024 [angulos] | filo, romo, gurney_1 o gurney_2 [angulos] (cuarto examen: prototipo/canto.py)   opciones: --celdas 60 (por cuerda) --niveles 3 (1 = malla unica) --t 15 (tiempos previos) --medio 5 --desfases 1 (hasta 4 posiciones de la malla: da la media y el margen)
--ancho 8 (celdas de envergadura) --plano 1 (una sola celda de ancho: lo mismo, mucho antes) --tunel 2 (tamano) --margen 40 (mm de malla fina alrededor) --lejano 1 (planos con banda: torbellino de campo lejano; 0 lo apaga) --dex 0 --dez 0 (desfase de la pieza en celdas) --banda 0 (con un numero, cada malla cubre esas celdas suyas alrededor de la pieza, en vez de una caja)
ajustes de la pared: --cs 0.1 --ley 3 --dmin 0.1 --nupared 0 --lejos 1.6 --mezcla 1 --canto 0.5"""
import sys, time, json
import numpy as np
sys.path[:0] = ["herramientas", "prototipo"]
from glb import leer
from corte import soldar
from lbm import Tunel
from receta import RECETA
import warp as wp
def op(n, d): return type(d)(sys.argv[sys.argv.index("--" + n) + 1]) if "--" + n in sys.argv else d
def corre(T, conv, tc, previo, medio):
    """previo y medio en tiempos convectivos (tc pasos). Devuelve la media y la media de cada mitad, para ver si se ha asentado."""
    t0 = time.time(); T.avanza(int(previo * tc)); wp.synchronize(); a = T.fuerzas(int(medio * tc / 2)).sum(0) * conv; b = T.fuerzas(int(medio * tc / 2)).sum(0) * conv; dt = time.time() - t0
    return (a + b) / 2, a, b, dt, (T.celdas if hasattr(T, "celdas") else np.prod(T.n)) * T.pasos / dt / 1e6
def esfera():
    v, f = soldar(*leer("salida/esfera.glb")["esfera"]); d = op("celdas", 24); dx = 100 / d
    k = dict(U=0.08, cs=0.0, suelo=False, ley=0, lado="simetria"); n = op("niveles", 3)
    if n == 1: T = Tunel({"esfera": (v, f)}, (-400, 800, -400, 400, -400, 400), dx, 100, 100, **k); h = 1
    else:   # media esfera con plano de simetria, como ira el aleron
        from anidado import Anidado
        T = Anidado({"esfera": (v, f)}, [(-800, 1600, 0, 800, -800, 800)] + [(-50 - 50 * 2 ** j, 50 + 75 * 2 ** j, 0, 50 + 50 * 2 ** j, -50 - 50 * 2 ** j, 50 + 50 * 2 ** j) for j in range(n - 2, -1, -1)], dx, 100, 100, amort=0.0, dmin=op("dmin", 0.0), **k); h = 2 ** (n - 1)
    m, a, b, dt, v = corre(T, (1 if n == 1 else 2) / (np.pi * 50 ** 2), d / 0.08 / h, op("t", 25.0), 5); ref = 24 / 100 * (1 + 0.15 * 100 ** 0.687)
    print(f"esfera Re=100, {d} celdas: Cd={m[0]:.4f} (referencia {ref:.3f}, {100 * (m[0] / ref - 1):+.1f} %)  lateral={m[1]:+.4f} {m[2]:+.4f}  mitades {a[0]:.4f} {b[0]:.4f} | {dt:.0f} s, {v:.0f} Mceldas/s", flush=True)
def tunel_perfil(P, dx, b, g, n=None):
    """tunel de un perfil de 120 mm de cuerda; devuelve tambien cuantos pasos finos hay en cada paso que se le pide"""
    R = RECETA if op("ley", 3) == 4 else {}; de = lambda q, d: op(q, R.get(q, d))
    k = dict(U=op("U", 0.1), cs=de("cs", 0.1), suelo=False, lado="periodico", ley=op("ley", 3), hib=de("hib", 0.02), hibf=de("hibf", 0.02), ideal=op("ideal", 0), fina=de("fina", 0), ncrit=de("ncrit", 9.0), memo=de("memo", 40.0), liso=de("liso", 2.0), medida=de("medida", 0), chi=de("chi", 3.0), masa=op("masa", 1.0), dmin=op("dmin", 0.1), nupared=op("nupared", 0.0), lejos=de("lejos", 1.6), mezcla=op("mezcla", 1.0), canto=op("canto", 0.5), popa=op("popa", 1), ang=g); y = (-80 - b / 2, -80 + b / 2); n = n or op("niveles", 3); mg = op("margen", 40); v = np.vstack([q[0] for q in P.values()]); lo, hi = v.min(0), v.max(0)
    P = {k: (q[0] + np.array([op("dex", 0.0), 0, op("dez", 0.0)]) * dx, q[1]) for k, q in P.items()}   # desfase de la pieza respecto a la malla, en celdas
    if n == 1: return Tunel(P, (-600, 960, *y, -600, 600), dx, 120, op("re", 8e5), **k), 1
    from anidado import Anidado
    t = op("tunel", 2.0); C = [(-600 * t, 960 * t, *y, -600 * t, 600 * t)] + [(lo[0] - mg * 2 ** j, hi[0] + 2 * mg * 2 ** j, *y, lo[2] - mg * 2 ** j, hi[2] + mg * 2 ** j) for j in range(n - 2, -1, -1)]; ba = op("banda", 0)
    return Anidado(P, C[:1] if ba else C, dx, 120, op("re", 8e5), banda=ba, niveles=n if ba else 0, amort=de("amort", 0.01), cada=op("cada", 16), plano=bool(op("plano", 0)), **k), 2 ** (n - 1)
def lejano(pieza, v, f, g, c, n):
    """sustentacion con la que empezar el campo lejano (Tunel.torbellino): dos vueltas en una malla de 120 celdas como mucho. Cada vuelta quita lo que el arranque aun falsea (Garrick)"""
    while c > 120: c, n = c / 2, n - 1
    dx = 120 / c; r = np.radians(g); cl = 0.105 * (g + 3.9) * (pieza != "gota"); T, h = tunel_perfil({pieza: (v, f)}, dx, dx, g, n); tc = c / T.U / h
    for _ in range(2): T.torbellino(cl, 120.0, 30.0, 0.0); T.avanza(int(8 * tc)); F = T.fuerzas(int(2 * tc)).sum(0) / (120 * dx); e = 2 / 22; cl = ((F[2] * np.cos(r) - F[0] * np.sin(r)) - e * cl) / (1 - e)
    return float(cl)
def laminar(T):
    """parte de la cuerda que sigue laminar arriba y abajo: donde pasa a turbulento (x/c), segun la capa fina"""
    N = T.fino if hasattr(T, "fino") else T; k = N.N.numpy()[:N.nb]; a = N.Q.numpy()[:N.nb, 0] * k[:, 2]; g = N.E.numpy()[:N.nb, 3] < 0.5; return [float((a * g)[w].sum() / a[w].sum()) for w in (a > 0, a < 0)]
def perfil(pieza, angs):
    v, f = soldar(*leer("salida/perfil.glb" if pieza in ("curvado", "gota") else "salida/examen-canto.glb")[pieza]); c = op("celdas", 60); dx = 120 / c; v = v[:, [0, 2, 1]] * [1, -1, 1]
    v = v - [0, 0, dict(curvado=90, romo=40, gurney_1=80, gurney_2=120).get(pieza, 0)]
    b = (1 if op("plano", 0) else op("ancho", 8)) * dx; de_ley4 = op("ley", 3) == 4
    D = [(0, 0), (0.25, 0.5), (0.5, 0.25), (0.75, 0.75)][:op("desfases", 1)]   # posiciones de la pieza respecto a la malla (x, z), en celdas
    for g in angs:
        R = []; t0 = time.time(); r = np.radians(g); cl = lejano(pieza, v, f, g, c, op("niveles", 3)) if op("lejano", 1) and op("plano", 0) and op("banda", 0) else 0.0; q = lambda F: (F[2] * np.cos(r) - F[0] * np.sin(r), F[0] * np.cos(r) + F[2] * np.sin(r))
        for ex, ez in D:
            T, paso1 = tunel_perfil({pieza: (v + np.array([ex, 0, ez]) * dx, f)}, dx, b, g)
            if cl: T.torbellino(cl, 120.0, 30.0, 0.0)
            m, a, z, dt, vel = corre(T, 1 / (120 * b), c / op("U", 0.1) / paso1, op("t", 15.0), op("medio", 5.0)); R.append((*q(m), q(a)[0], q(z)[0], *(laminar(T) if de_ley4 else (np.nan, np.nan)))); cl = R[-1][0] if cl else 0.0; del T
        R = np.array(R); L, C = R[:, 0].mean(), R[:, 1].mean(); ref = 0.0 if pieza == "gota" else {-4: 0.01, 0: 0.37, 4: 0.74, 8: 1.01}.get(g, 0.105 * (g + 3.9)) if pieza == "curvado" and op("re", 8e5) == 8e5 else 0.105 * (g + 3.9)   # el 4412, contra su ensayo a este Reynolds (banco/criterios.py); lo demas, contra la recta de Abbott
        print(f"{pieza} {g:+.0f} grados, {c} celdas: Cl={L:+.4f} (referencia {ref:+.4f}, dif {L - ref:+.4f}" + (f", {100 * (L / ref - 1):+.1f} %" if ref > 0.5 else "") + f") de {R[:, 0].min():+.3f} a {R[:, 0].max():+.3f}  Cd={C:.4f} de {R[:, 1].min():.4f} a {R[:, 1].max():.4f}" + (f"  transicion arriba {R[:, 4].mean():.3f} (de {R[:, 4].min():.3f} a {R[:, 4].max():.3f}), abajo {R[:, 5].mean():.3f}" if de_ley4 else "") + f"  mitades {R[0, 2]:+.3f} {R[0, 3]:+.3f} | {time.time() - t0:.0f} s", flush=True)
if __name__ == "__main__":
    k = sys.argv[1]; A = []
    for a in sys.argv[2:]:
        if a[:2] == "--": break
        A.append(float(a))
    esfera() if k == "esfera" else perfil({"4412": "curvado", "0024": "gota"}.get(k, k), A or {"4412": [-4, 0, 4, 8], "0024": [0]}.get(k, [1, 5, 9]))
