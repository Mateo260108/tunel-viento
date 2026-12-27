"""Tercer examen del tunel: cilindro atravesado al viento, con las celdas que tendra la bicicleta (criterio en notas/tunel.md).
Uso: cilindro.py [--dx 3] [--ley 0] (4: la receta de las alas, receta.py) [--d 30] [--re 22000] [--desfases 2] [--t 60] [--medio 200]  (t y medio: en veces que el aire recorre 30 mm)"""
import sys, time
import numpy as np
sys.path[:0] = ["herramientas", "prototipo"]
from glb import leer
from corte import soldar
from anidado import Anidado
from examen import op
from receta import RECETA
def mide(dx, ley, d, re, ex, ez, t, medio, bloques=8, n=4, **k):
    v, f = soldar(*leer("salida/cilindro.glb")["cilindro"]); v = v[:, [0, 2, 1]] * [d / 30, -1, d / 30] + np.array([ex, 0, ez]) * dx; g = dx * 2 ** (n - 1); b = round(120 / g) * g; y = (-b / 2, b / 2); r = d / 2   # eje del cilindro a lo largo de y, periodico
    C = [(-450, 1200, *y, -450, 450)] + [(-r - 60 * 2.2 ** j, r + 96 * 2.2 ** j, *y, -r - 60 * 2.2 ** j, r + 60 * 2.2 ** j) for j in range(n - 2, -1, -1)]
    T = Anidado({"cilindro": (v, f)}, C, dx, d, re, U=0.1, suelo=False, lado="periodico", ley=ley, dmin=0.1, **{**(RECETA if ley == 4 else dict(cs=0.1)), **k}); p = 30 / dx / 0.1 / 2 ** (n - 1); T.arranca(max(100, t * p / 4)); T.avanza(int(t * p))
    return np.array([T.fuerzas(int(medio * p / bloques)).sum(0) for _ in range(bloques)]) / (d * b), T
if __name__ == "__main__":
    dx, ley, d, re = op("dx", 3.0), op("ley", 0), op("d", 30.0), op("re", 22000.0); H = []; t0 = time.time(); ref = 1.2 if d > 10 else 1.0
    for ex, ez in [(0, 0), (0.25, 0.5), (0.5, 0.25), (0.75, 0.75)][:op("desfases", 2)]: h, T = mide(dx, ley, d, re, ex, ez, op("t", 60.0), op("medio", 200.0)); H.append(h)
    H = np.array(H); c = H[..., 0].mean(1); m = c.mean(); print(f"cilindro {d:g} mm, Re {re:g}, {d / dx:.2f} celdas, ley {ley}: Cd={m:.3f} (ensayos {ref}, {100 * (m / ref - 1):+.0f} %) por posicion {np.round(c, 3).tolist()} bloques ±{H[..., 0].std(1).mean():.3f}, oscilacion lateral {H[..., 2].std():.3f} | {time.time() - t0:.0f} s", flush=True)
