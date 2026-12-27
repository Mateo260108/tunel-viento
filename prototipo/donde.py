"""Dónde empieza un descontrol en la placa plana: primera celda que pasa de vmax veces el viento. Uso: donde.py [opciones de placa.py] [--vmax 2] [--cada 20] [--tope 3000]"""
import sys
import numpy as np
sys.path[:0] = [".", "herramientas", "prototipo"]
from anidado import Anidado
from banco.capa import placa, prisma
from examen import op
dx, gira, nv = op("dx", 2.0), op("gira", 0.0), op("niveles", 5); g = np.radians(gira); e, n = np.array([np.cos(g), np.sin(g)]), np.array([-np.sin(g), np.cos(g)]); v, f = prisma(placa(1000, 20) @ np.array([e, n]), -50, 50); D = dx * 2 ** (nv - 1)
T = Anidado({"placa": (v, f)}, [np.round(np.array([-800, 2000, 0, 1, -800, 800 + 1000 * np.sin(g)]) / D) * D], dx, 1000, 2e6, U=0.1, cs=0.0, suelo=False, lado="periodico", ley=4, dmin=0.1, lejos=op("lejos", 2.5), ang=gira, plano=True, banda=op("banda", 20), niveles=nv)
for q in range(op("tope", 3000) // op("cada", 20)):
    T.avanza(op("cada", 20)); r = []
    for N in T.N: u = np.linalg.norm(N.uc.numpy()[:, 0], axis=-1); B = N.bid.numpy()[:, 0]; u = np.where((B >= -1) | (B == -5), np.nan_to_num(u, nan=9), 0); i = np.unravel_index(np.argmax(u), u.shape); r.append((float(u[i]) / N.U, i, int(B[i])))
    l = max(range(nv), key=lambda k: r[k][0]); m, i, b = r[l]
    if m > op("vmax", 2.0) or q % 10 == 0:
        N = T.N[l]; print(f"paso {T.pasos}: nivel {l}, {m:.2f} veces el viento en {((np.array(i) * N.dx + N.o[[0, 2]]) @ np.array([e, n]).T).round(1)} mm (largo, alto), tipo {b}", flush=True)
        if m > op("vmax", 2.0):
            if b >= 0: print("  normal y distancia", N.N.numpy()[b].round(2), "\n  enlaces cortados", {j: round(float(c), 2) for j, c in enumerate(N.Q.numpy()[b]) if j and c >= 0}, "roce", N.roce.numpy()[b])
            np.set_printoptions(precision=3, suppress=True, linewidth=150); x, z = i; s = (slice(max(0, x - 3), x + 4), 0, slice(max(0, z - 3), z + 4)); print("  ux / viento\n", (N.uc.numpy()[s][..., 0] / N.U).round(2), "\n  uz / viento\n", (N.uc.numpy()[s][..., 2] / N.U).round(2), "\n  tipo\n", N.bid.numpy()[s]); break
