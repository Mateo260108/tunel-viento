"""Tornillo M10 con tuerca y arandela atravesado al viento a 40 km/h, sin ley de pared (cuerpo grueso, como en resultados/cilindro.txt), frente a un cilindro liso de 10 mm y la misma longitud.
Uso: tornillo.py [--dx 0.8] [--pasadas 1.5] [--medio 2]"""
import sys, time, json
import numpy as np
sys.path[:0] = ["herramientas", "prototipo"]
from glb import leer
from corte import soldar
from aleron import op
from anidado import Anidado
V, NU = 40 / 3.6, 1.5e-5
def corre(P, dx, pasadas, medio, n=4, bloques=8):
    v = np.vstack([q[0] for q in P.values()]); lo, hi = v.min(0), v.max(0); C = []
    for j in range(n - 1): m = 16 * 2.2 ** j; C.insert(0, (lo[0] - m, hi[0] + 1.6 * m, lo[1] - m, hi[1] + m, lo[2] - m, hi[2] + m))
    T = Anidado(P, [(-260, 520, -220, 220, -250, 200)] + C, dx, 10.0, V * 0.01 / NU, U=0.1, cs=0.1, suelo=False, lado="simetria", ley=0, dmin=0.1, esponja_mm=60.0); g = 520 / (dx * 2 ** (n - 1)) / 0.1; T.arranca(max(200, g / 4)); T.avanza(int(pasadas * g)); return np.array([T.fuerzas(int(medio * g / bloques), media=True) for _ in range(bloques)]), T
if __name__ == "__main__":
    dx = op("dx", 0.8); Q = 0.5 * 1.225 * V ** 2; R = {}
    P = {k: soldar(*q) for k, q in leer("salida/tornillo.glb").items()}; v, f = soldar(*leer("salida/cilindro.glb")["cilindro"]); z = np.vstack([q[0] for q in P.values()])[:, 2]
    c = v / [3, 3, 400 / (z.max() - z.min())]; c[:, 2] += (z.max() + z.min()) / 2
    for nom, X in (("tornillo", P), ("cilindro liso", {"cilindro": (c, f)})):
        t0 = time.time(); H, T = corre(X, dx, op("pasadas", 1.5), op("medio", 2.0)); s = H.sum(1)[:, 0]; R[nom] = {"mm2": round(float(s.mean()), 2), "piezas": {k: round(float(x), 2) for k, x in zip(X, H.mean(0)[:, 0])}}
        print(f"{nom}, dx={dx} mm: {s.mean():.1f} ± {s.std(ddof=1) / 8 ** 0.5:.1f} mm2 = {s.mean() * 1e-6 * Q * 1000:.1f} mN a 40 km/h; por piezas {R[nom]['piezas']} | {T.fino.nb} de pared, {time.time() - t0:.0f} s", flush=True)
    json.dump({"dx": dx, "kmh": 40, **R}, open(f"resultados/tornillo-{dx:g}.json", "w"))
