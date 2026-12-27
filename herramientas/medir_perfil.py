"""Compara la seccion central de los perfiles del STL con la formula NACA. No usa Sculta."""
import numpy as np
raw = open("salida/perfil.stl", "rb").read(); n = int.from_bytes(raw[80:84], "little")
t = np.frombuffer(raw, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), n, 84)["v"].astype(float)
c = 120.0
def corte(t, z0):
    d = t[..., 2] - z0; s = []
    for v, dd in zip(t[(d.min(1) < 0) & (d.max(1) > 0)], d[(d.min(1) < 0) & (d.max(1) > 0)]):
        p = [v[i] + dd[i] / (dd[i] - dd[(i + 1) % 3]) * (v[(i + 1) % 3] - v[i]) for i in range(3) if (dd[i] < 0) != (dd[(i + 1) % 3] < 0)]
        s.append([p[0][:2], p[1][:2]])
    return np.array(s)
def formula(x, tt, m, p):
    yt = 5 * tt * (0.2969 * np.sqrt(x) - 0.126 * x - 0.3516 * x**2 + 0.2843 * x**3 - 0.1036 * x**4)
    if m == 0: return np.c_[np.r_[x, x], np.r_[yt, -yt]]
    yc = np.where(x < p, m / p**2 * (2 * p * x - x * x), m / (1 - p)**2 * (1 - 2 * p + 2 * p * x - x * x))
    a = np.arctan(np.where(x < p, 2 * m / p**2 * (p - x), 2 * m / (1 - p)**2 * (p - x)))
    return np.r_[np.c_[x - yt * np.sin(a), yc + yt * np.cos(a)], np.c_[x + yt * np.sin(a), yc - yt * np.cos(a)]]
s = corte(t, 80.0); ym = s[..., 1].mean(1)
for nom, sel, y0, (tt, m, p) in (("gota NACA 0024", ym < 30, 0, (.24, 0, .4)), ("NACA 4412", ym > 60, 90, (.12, .04, .4))):
    q = s[sel] - [0, y0]; a, b = q[:, 0], q[:, 1]
    F = formula(np.linspace(0, 1, 6001)**2, tt, m, p) * c       # contorno teorico denso
    d = b - a; L2 = np.maximum((d**2).sum(1), 1e-18); peor = 0
    for f in np.array_split(F[::4], 40):                         # distancia de la formula a la malla
        k = np.clip(((f[:, None] - a) * d).sum(-1) / L2, 0, 1)
        peor = max(peor, np.hypot(*(a + k[..., None] * d - f[:, None]).T).min(0).max())
    area = abs((a[:, 0] * b[:, 1] - b[:, 0] * a[:, 1]).sum() / 2)
    N = len(F) // 2; G = np.r_[F[:N], F[N:][::-1]]; x, y = G.T
    teo = abs((x * np.roll(y, -1) - np.roll(x, -1) * y).sum() / 2)
    print(f"{nom:15s} desviacion maxima {peor:.4f} mm ({peor / c * 100:.3f} % de la cuerda) · area {area:.1f} mm2 (formula {teo:.1f}, {100 * (area / teo - 1):+.2f} %) · alto {np.ptp(q[..., 1]):.2f} mm")
