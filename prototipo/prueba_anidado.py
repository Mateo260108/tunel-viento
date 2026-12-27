"""Prueba del acoplamiento entre mallas sin ninguna pieza: un remolino que viaja con el viento cruza la caja fina.
Se compara con la misma malla gruesa sin caja fina y con toda la zona en fino. Uso: prueba_anidado.py"""
import sys
import numpy as np, warp as wp
sys.path[:0] = ["herramientas", "prototipo"]
from anidado import Anidado, escribe, S6
from lbm import Tunel
@wp.kernel
def remolino(g: wp.array4d(dtype=wp.float32), o: wp.vec3, dx: float, U: float, R: float, k: float, x0: float, nu: float, cs: float):
    x, y, z = wp.tid(); X = (o[0] + float(x) * dx - x0) / R; Z = (o[2] + float(z) * dx) / R; e = k * U * wp.exp(0.5 * (1.0 - X * X - Z * Z)); s = dx / R
    escribe(g, x, y, z, -1.5 * e * e, wp.vec3(U + e * Z, 0.0, -e * X), S6(-X * Z * e * s, 0.0, X * Z * e * s, 0.0, 0.5 * (X * X - Z * Z) * e * s, 0.0), nu, cs)
lejos = {"nada": (np.array([[5000., 0, 0], [5001, 0, 0], [5000, 1, 0], [5000, 0, 1]]), np.array([[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]]))}
k = dict(U=0.1, cs=0.05, suelo=False, lado="periodico", ley=0); R = 16.0; caja = (-160, 480, 0, 16, -160, 160); sale = {}
for nom, T in (("gruesa", Tunel(lejos, caja, 4.0, 120, 8e5, esponja=10, **k)), ("fina", Tunel(lejos, caja, 2.0, 120, 8e5, esponja=20, **k)), ("anidada", Anidado(lejos, [caja, (80, 200, 0, 16, -80, 80)], 2.0, 120, 8e5, esponja_mm=40, **k))):
    N = getattr(T, "N") if nom == "anidada" else [T]
    for L in N:
        for a in (L.g, L.h): wp.launch(remolino, dim=tuple(L.n), inputs=[a, wp.vec3(*map(float, L.o)), float(L.dx), L.U, R, 0.3, 0.0, L.p.nu, L.p.cs])
    fila = []
    for t in (0, 80, 140, 240, 320):   # mm recorridos
        q = N[0]; p = int(round(t / q.dx / q.U)); ya = getattr(T, "_ya", 0)
        if p > ya: T.avanza(p - ya)
        T._ya = p; ps = []
        for L in N:
            g = L.g.numpy(); b = L.bid.numpy(); rho = g.sum(0) * (b != -2) * (b != -3); uz = (g * np.array([0, 0, 0, 0, 0, 1, -1, 0, 0, 0, 0, 1, -1, -1, 1, 1, -1, -1, 1])[:, None, None, None]).sum(0) * (b != -2); uy = (g * np.array([0, 0, 0, 1, -1, 0, 0, 1, -1, -1, 1, 0, 0, 0, 0, 1, -1, 1, -1])[:, None, None, None]).sum(0) * (b != -2)
            ps.append((rho.min() / 1.5 / L.U ** 2, rho.max() / 1.5 / L.U ** 2, uz.max() / L.U, abs(uy).max() / L.U))
        ps = np.array(ps); fila.append(f"{t}mm: Cp {ps[:, 0].min():+.3f}/{ps[:, 1].max():+.3f} w {ps[:, 2].max():.3f} v {ps[:, 3].max():.4f}")
    print(f"{nom:8s}", " | ".join(fila), flush=True)
