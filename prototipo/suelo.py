"""Efecto suelo: el perfil curvado, invertido como en un coche, cerca de un suelo que se mueve con el viento, frente al flujo ideal con el perfil reflejado.
Uso: suelo.py [--celdas 120] [--ang 4] [--alturas 2,0.8,0.42,0.3] [--ideal] [--base 0.920] [--piso movil|liso] [--t 25] [--ancho 8] [--ley 3] (4: la receta unica, receta.py) [--mapa carpeta]
altura: hueco entre el punto mas bajo y el suelo, en cuerdas. base: carga sin suelo ya medida con los mismos ajustes, para no repetirla. mapa: guarda perdida de presion total y presion de cada caso"""
import sys
import numpy as np
sys.path[:0] = ["herramientas", "prototipo"]
from glb import leer
from corte import soldar
from diagnostico import paneles, contorno, op
from receta import RECETA
g = op("ang", 4.0); r = np.radians(g); v, f = soldar(*leer("salida/perfil.glb")["curvado"]); v = v[:, [0, 2, 1]] * [1, -1, 1] - [0, 0, 90]
v = v * [1, 1, -1]; f = f[:, ::-1]; v[:, 0] -= v[:, 0].min(); v = np.c_[v[:, 0] * np.cos(r) - v[:, 2] * np.sin(r), v[:, 1], v[:, 0] * np.sin(r) + v[:, 2] * np.cos(r)]   # invertido y con el morro hacia abajo
def ideal(h, presiones=False):
    p, _, c = contorno(v, f, -80); m, cp, no, L = paneles(p, 0.0, None if h is None else p[:, 1].min() - h); return (m, cp, no, L, c) if presiones else ((cp * L) @ no)[1] * c / 120
def tunel(h):
    """tunel con el suelo a h cuerdas (None: sin suelo). Devuelve el tunel y cuantos pasos gruesos son un tiempo convectivo"""
    from anidado import Anidado
    c = op("celdas", 120); dx = 120 / c; n = op("niveles", 4); b = op("ancho", 8) * dx; y = (-80 - b / 2, -80 + b / 2); lo, hi = v.min(0), v.max(0); mg = op("margen", 40)
    s0 = lo[2] - 1200 if h is None else lo[2] - h * 120; C = [(-1200, 1920, *y, s0, s0 + 1200 + (1200 if h is None else 0))]
    for j in range(n - 2, -1, -1): z = lo[2] - mg * 2 ** j; C.append((lo[0] - mg * 2 ** j, hi[0] + 2 * mg * 2 ** j, *y, s0 if h is not None and z < s0 + 24 * 2 ** j else z, hi[2] + mg * 2 ** j))
    return Anidado({"curvado": (v, f)}, C, dx, 120, 8e5, U=op("U", 0.1), suelo=h is not None and op("piso", "movil") == "movil", lado="periodico", ley=op("ley", 3), dmin=0.1, **(RECETA if op("ley", 3) == 4 else dict(cs=op("cs", 0.1)))), c / op("U", 0.1) / 2 ** (n - 1), b
def pinta(T, h, ruta):
    """arriba, energia perdida por el aire (blanco = toda); abajo, succion. Malla fina, corte por el centro"""
    from PIL import Image
    M = T.campo()[:, T.n[1] // 2].astype(float); so = T.bid.numpy()[:, T.n[1] // 2] == -2; cp = M[..., 3] / (0.5 * T.U ** 2); per = 1 - cp - (M[..., :3] ** 2).sum(-1) / T.U ** 2
    def color(a, x0, x1): x = np.clip((a - x0) / (x1 - x0), 0, 1); im = np.stack([np.clip(3 * x, 0, 1), np.clip(3 * x - 1, 0, 1), np.clip(3 * x - 2, 0, 1)], -1); im[so] = [0, 0.4, 0.9]; return im
    im = np.concatenate([color(-cp, -1, 2.5), color(per, -0.2, 1)], 1).transpose(1, 0, 2)[::-1]; e = max(1, 900 // im.shape[1]); Image.fromarray((im * 255).astype(np.uint8)).resize((im.shape[1] * e, im.shape[0] * e), 0).save(ruta)
def compara(T, h):
    """presion sobre el perfil frente a la ideal, por zonas, y perdidas pegadas al suelo"""
    m, cpi, no, L, c = ideal(h, True); M = T.campo(); I = T.lista.numpy(); cp = M[I[:, 0], I[:, 1], I[:, 2], 3] / (0.5 * T.U ** 2); P = np.c_[(I[:, 0] * T.dx + T.o[0] - v[:, 0].min()) / c, (I[:, 2] * T.dx + T.o[2]) / c]
    J = np.argsort(((m[:, None] - P[None]) ** 2).sum(2), 1)[:, :12]; q = np.take(cp, J).mean(1); s = no[:, 1] < 0; print("   x/c  Cp cara de succion (ideal, tunel)  cara de presion (ideal, tunel)")
    for x in (0.01, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.85, 0.95): i, j = [(np.abs(m[:, 0] - x) + 9 * (s != w)).argmin() for w in (True, False)]; print(f"  {x:.2f}   {cpi[i]:+.2f} {q[i]:+.2f}      {cpi[j]:+.2f} {q[j]:+.2f}")
    if h is None: return
    k = T.n[1] // 2; per = 1 - (M[:, k, :, :3] ** 2).sum(-1) / T.U ** 2 - M[:, k, :, 3] / (0.5 * T.U ** 2)
    for x in (-0.2, 0.3, 0.8, 1.3): i = int(round((v[:, 0].min() + x * c - T.o[0]) / T.dx)); print(f"  x/c={x}: energia perdida desde el suelo:", " ".join(f"{(a + 0.5) * T.dx / c:.3f}c:{per[i, a]:+.2f}" for a in (0, 1, 2, 4, 8, 14, 20, 30)))
if __name__ == "__main__":
    inf = ideal(None); print(f"ideal sin suelo: carga {inf:.3f}"); H = [float(q) for q in op("alturas", "2,0.8,0.42,0.3").split(",")]; base = op("base", 0.0); mapa = op("mapa", "")
    for h in H: print(f"ideal h={h}: carga {ideal(h):.3f}, cociente {ideal(h) / inf:.3f}")
    if "--ideal" in sys.argv: sys.exit()
    from examen import corre
    for h in ([] if base else [None]) + H:
        T, tc, b = tunel(h)
        if mapa: T.avanza(int(op("t", 25.0) * tc)); m = T.fuerzas(int(10 * tc), media=True).sum(0) / (120 * b); a = z = m; dt = 0
        else: m, a, z, dt, _ = corre(T, 1 / (120 * b), tc, op("t", 25.0), 10)
        L = -m[2]
        if h is None: base = L; print(f"tunel sin suelo: carga {L:.3f} Cd={m[0]:.4f} ({dt:.0f} s)", flush=True)
        else: q, qi = L / base, ideal(h) / inf; print(f"tunel h={h}, suelo {op('piso', 'movil')}: carga {L:.3f} Cd={m[0]:.4f} cociente {q:.3f} (ideal {qi:.3f}, {100 * (q / qi - 1):+.1f} %) mitades {-a[2]:.3f} {-z[2]:.3f} ({dt:.0f} s)", flush=True)
        if mapa: compara(T.fino, h); pinta(T.fino, h, f"{mapa}/suelo-{h}-{op('piso', 'movil')}.png")
        del T
