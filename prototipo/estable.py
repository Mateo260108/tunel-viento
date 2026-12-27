"""¿Se amplifica sola la pared? Cálculo lineal: una columna de celdas sobre una pared plana alineada, con una onda a lo largo del viento. Da el mayor crecimiento por paso (1 = neutro) para cada tipo de pared.
Uso: estable.py   (en el procesador, segundos)"""
import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np
C = np.array([[0, 0, 0], [1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1], [1, 1, 0], [-1, -1, 0], [1, -1, 0], [-1, 1, 0], [1, 0, 1], [-1, 0, -1], [1, 0, -1], [-1, 0, 1], [0, 1, 1], [0, -1, -1], [0, 1, -1], [0, -1, 1]], float)
W = np.array([1 / 3] + [1 / 18] * 6 + [1 / 36] * 12); OP = [int(np.where((C == -c).all(1))[0][0]) for c in C]; ESP = [int(np.where((C == c * [1, 1, -1]).all(1))[0][0]) for c in C]
x, y, z = C.T; H2 = np.stack([x * x - 1 / 3, y * y - 1 / 3, z * z - 1 / 3, x * y, x * z, y * z]); P2 = np.array([1, 1, 1, 2, 2, 2])
h = [(x * x - 1 / 3) * y, (z * z - 1 / 3) * y, (z * z - 1 / 3) * x, (y * y - 1 / 3) * x, (y * y - 1 / 3) * z, (x * x - 1 / 3) * z]
def her(r, j, a, b): return W * (r + 3 * C @ j + 4.5 * (P2 * a) @ H2 + 4.5 * (3 * (h[0] + h[1]) * (b[0] + b[1]) + (h[0] - h[1]) * (b[0] - b[1]) + 3 * (h[2] + h[3]) * (b[2] + b[3]) + (h[2] - h[3]) * (b[2] - b[3]) + 3 * (h[4] + h[5]) * (b[4] + b[5]) + (h[4] - h[5]) * (b[4] - b[5])))
seg = lambda r, u: r * np.array([u[0] * u[0], u[1] * u[1], u[2] * u[2], u[0] * u[1], u[0] * u[2], u[1] * u[2]])
ter = lambda r, u: r * np.array([u[0] ** 2 * u[1], u[1] * u[2] ** 2, u[0] * u[2] ** 2, u[0] * u[1] ** 2, u[1] ** 2 * u[2], u[0] ** 2 * u[2]])
rec = lambda u, a: np.array([2 * u[0] * a[3] + u[1] * a[0], 2 * u[2] * a[5] + u[1] * a[2], 2 * u[2] * a[4] + u[0] * a[2], 2 * u[1] * a[3] + u[0] * a[1], 2 * u[1] * a[5] + u[2] * a[1], 2 * u[0] * a[4] + u[2] * a[0]])
def choque(f, tau, sg=1.0):
    dr = f.sum(); r = 1 + dr; u = f @ C / r; e = seg(r, u); A = np.array([f @ (x * x), f @ (y * y), f @ (z * z), f @ (x * y), f @ (x * z), f @ (y * z)]) - e - np.array([dr / 3] * 3 + [0] * 3); A = (1 - 1 / tau) * A * sg
    return her(dr, r * u, e + A, ter(r, u) + rec(u, A))
def radio(pared, d=0.5, k=1.0, nz=14, ut=0.005, nu=5e-6, lejos=2.5, U=None, detalle=False):
    """pared: dict(leer='propia'|'punto', s=ganancia, espejo=False, memoria=pasos)"""
    Z = np.arange(nz) + d; nt = 0.41 * ut * np.maximum(Z, lejos); uu = ut / 0.41 * np.log(np.maximum(Z, 0.3) * ut / nu) + 5 * ut; J = []
    for i in range(nz):
        f0 = her(0.0, np.array([uu[i], 0, 0]), seg(1, np.array([uu[i], 0, 0])), ter(1, np.array([uu[i], 0, 0]))); q = np.eye(19) * 1e-6; J.append(np.stack([(choque(f0 + a, 0.5 + 3 * (nu + nt[i])) - choque(f0 - a, 0.5 + 3 * (nu + nt[i]))) / 2e-6 for a in q], 1))
    mem = pared.get("memoria", 0); n = 19 * nz + (1 if mem else 0); S = np.zeros((n, n), complex); fase = np.exp(-1j * k * x); I = lambda i, c: 19 * c + i; s = pared.get("s", 0.85); q = d
    leer = np.zeros(n)
    if pared.get("leer", "punto") == "propia": leer[:19] = x
    else:
        a = lejos - d; c0 = int(np.floor(a)); t = a - c0
        for c, w in ((c0, 1 - t), (c0 + 1, t)): leer[19 * c:19 * c + 19] += w * x
    for c in range(nz):
        for i in range(19):
            c1 = c - int(z[i])
            if 0 <= c1 < nz: S[I(i, c), I(i, c1)] += fase[i]
            elif c1 < 0:
                o = OP[i]
                if pared.get("espejo"): S[I(i, c), I(ESP[i], c)] += fase[i] if False else np.exp(-1j * k * x[i]); continue
                if pared.get("yu"): S[I(i, c), I(o, c)] += q / (1 + q); S[I(i, c), I(o, c + 1)] += (1 - q) / (1 + q) * np.exp(1j * k * x[i]); S[I(i, c), I(i, c)] += q / (1 + q); g = 2 / (1 + q)
                elif q < 0.5: S[I(i, c), I(o, c)] += 2 * q; S[I(i, c), I(o, c + 1)] += (1 - 2 * q) * np.exp(1j * k * x[i]); g = 2.0
                else: S[I(i, c), I(o, c)] += 1 / (2 * q); S[I(i, c), I(i, c)] += (2 * q - 1) / (2 * q); g = 1 / q
                if mem: S[I(i, c), -1] += g * 3 * W[i] * x[i] * s
                else: S[I(i, c)] += g * 3 * W[i] * x[i] * s * leer
    if mem: S[-1] += leer / mem; S[-1, -1] += 1 - 1 / mem
    B = np.eye(n, dtype=complex)
    for c in range(nz): B[19 * c:19 * c + 19, 19 * c:19 * c + 19] = J[c]
    return np.abs(np.linalg.eigvals(B @ S)).max()
def peor(a):
    nom, p, l, d, ut, nu = a; r = max((radio(p, d, k, 11, ut, nu, l), k) for k in np.linspace(0.15, np.pi, 11)); return nom, d, *r
if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    D = (0.12, 0.3, 0.45, 0.5, 0.55, 0.8, 1.0); caso = [("Bouzidi, punto a 2,5", dict(), 2.5), ("Bouzidi, propia celda", dict(leer="propia"), 2.5), ("Yu, punto a 2,5", dict(yu=1), 2.5), ("Yu, punto a 1,6", dict(yu=1), 1.6), ("Yu, propia celda", dict(yu=1, leer="propia"), 2.5), ("Yu, quieta", dict(yu=1, s=0.0), 2.5)]
    with ProcessPoolExecutor(6) as ex: R = list(ex.map(peor, [(*c, d, 0.005, 5e-6) for c in caso for d in D] + [("Yu, aire casi sin roce", dict(yu=1), 2.5, d, 5e-5, 1e-7) for d in D]))
    for nom in dict.fromkeys(r[0] for r in R): print(f"{nom:24s}", "  ".join(f"d={r[1]}: {r[2]:.4f} (onda {2 * np.pi / r[3]:.1f})" for r in R if r[0] == nom))
