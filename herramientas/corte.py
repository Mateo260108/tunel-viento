"""Geometria sobre triangulos sueltos: soldar, cortar por un plano, enmascarar y contar secciones. Solo mide, no modela."""
import numpy as np
from PIL import Image, ImageDraw

def soldar(v, f, tol=1e-3):
    _, i, inv = np.unique(np.round(v / tol).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    f = inv.reshape(-1)[f]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    return v[i], f

def aristas_malas(f):
    e = np.sort(np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1); _, n = np.unique(e, axis=0, return_counts=True)
    return int((n % 2 != 0).sum())

def cortar(v, f, eje, c):
    """Contornos cerrados del corte por eje=c. Devuelve listas de puntos en las otras dos coordenadas (en orden x,y,z)."""
    d = v[:, eje] - (c + 1.7e-5); s = d > 0; o = [k for k in range(3) if k != eje]
    m = s[f].sum(1); t = f[(m == 1) | (m == 2)]; sig = {}
    for a in t:
        p = []
        for i, j in ((0, 1), (1, 2), (2, 0)):
            if s[a[i]] != s[a[j]]: p.append((a[i], a[j]) if a[i] < a[j] else (a[j], a[i]))
        sig.setdefault(p[0], []).append(p[1]); sig.setdefault(p[1], []).append(p[0])
    pt = {k: (v[k[0]] + (v[k[1]] - v[k[0]]) * (d[k[0]] / (d[k[0]] - d[k[1]])))[o] for k in sig}
    sale, visto = [], set()
    for k in sig:
        if k in visto: continue
        L, a = [], k
        while a is not None and a not in visto:
            visto.add(a); L.append(pt[a]); a = next((b for b in sig[a] if b not in visto), None)
        if len(L) > 2: sale.append(np.array(L))
    return sale

def area(p): x, y = p[:, 0], p[:, 1]; return 0.5 * float((x * np.roll(y, -1) - y * np.roll(x, -1)).sum())

def mascara(grupos, x0, y0, x1, y1, r):
    """Union rasterizada: cada grupo es la lista de contornos de una pieza (los interiores se restan por paridad)."""
    w, h = int(np.ceil((x1 - x0) / r)), int(np.ceil((y1 - y0) / r)); T = np.zeros((h, w), bool)
    for g in grupos:
        M = np.zeros((h, w), bool)
        for p in g:
            i = Image.new("1", (w, h)); ImageDraw.Draw(i).polygon([((a - x0) / r - 0.5, (b - y0) / r - 0.5) for a, b in p], fill=1, outline=1); M ^= np.array(i)
        T |= M
    return T

def componentes(M, minimo=4):
    """Tamanos de las regiones conexas (vecindad de 4), uniendo tramos horizontales de filas vecinas."""
    padre, tam, prev = [], [], []
    def raiz(i):
        while padre[i] != i: padre[i] = padre[padre[i]]; i = padre[i]
        return i
    for fila in M:
        d = np.diff(np.r_[0, fila.astype(np.int8), 0]); act = []; k = 0
        for a, b in zip(np.where(d == 1)[0], np.where(d == -1)[0]):
            i = len(padre); padre.append(i); tam.append(b - a); act.append((a, b, i))
            while k < len(prev) and prev[k][1] <= a: k += 1
            j = k
            while j < len(prev) and prev[j][0] < b:
                u, w = raiz(prev[j][2]), raiz(i)
                if u != w: padre[u] = w; tam[w] += tam[u]
                j += 1
        prev = act
    return sorted((int(tam[i]) for i in range(len(padre)) if padre[i] == i and tam[i] >= minimo), reverse=True)

def huecos(M):
    """Canales cerrados: regiones de fondo que no tocan el borde."""
    return componentes(np.pad(~M, 1, constant_values=True))[1:]

def distancia(P, Q):
    """Distancia de cada punto de P al contorno cerrado Q."""
    a, b = Q, np.roll(Q, -1, 0); ab = b - a; l = (ab * ab).sum(1) + 1e-30; s = np.full(len(P), np.inf)
    for k in range(0, len(P), 500):
        p = P[k:k + 500, None]; t = np.clip(((p - a) * ab).sum(2) / l, 0, 1); s[k:k + 500] = np.sqrt((((a + ab * t[..., None]) - p) ** 2).sum(2)).min(1)
    return s

def recortar(tri, eje, c, mayor):
    """Recorta triangulos (n,3,3) al semiespacio eje>c o eje<c; devuelve poligonos."""
    sale = []
    for t in tri:
        d = (t[:, eje] - c) * (1 if mayor else -1); p = []
        for i in range(len(t)):
            j = (i + 1) % len(t)
            if d[i] >= 0: p.append(t[i])
            if (d[i] >= 0) != (d[j] >= 0): p.append(t[i] + (t[j] - t[i]) * d[i] / (d[i] - d[j]))
        if len(p) > 2: sale.append(np.array(p))
    return sale

def grosor(v, f, P, N):
    """Distancia desde cada punto P, entrando por -N, hasta la primera cara opuesta de la misma pieza."""
    a, e1, e2 = v[f[:, 0]], v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]; s = np.full(len(P), np.inf)
    for i, (p, d) in enumerate(zip(P, -N)):
        h = np.cross(d, e2); det = (e1 * h).sum(1); ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); w = p - a
        u = (w * h).sum(1) * inv; q = np.cross(w, e1); vv = (q @ d) * inv; t = (e2 * q).sum(1) * inv
        t = t[ok & (u >= -1e-6) & (vv >= -1e-6) & (u + vv <= 1 + 1e-6) & (t > 0.02)]
        if len(t): s[i] = t.min()
    return s
def cruz(a, b): return np.stack([a[..., 1] * b[..., 2] - a[..., 2] * b[..., 1], a[..., 2] * b[..., 0] - a[..., 0] * b[..., 2], a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]], -1)
def pares(p, d, tri, eps=0.0):
    """Interseccion rayo-triangulo por parejas ya emparejadas: (vale, distancia)."""
    a, e1, e2 = tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]; h = cruz(d, e2); det = (e1 * h).sum(1); ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); w = p - a
    u = (w * h).sum(1) * inv; q = cruz(w, e1); v = (q * d).sum(1) * inv; return ok & (u >= -eps) & (v >= -eps) & (u + v <= 1 + eps), (e2 * q).sum(1) * inv
def dentro_de(v, f, P, d=(0.0021, 0.9999, 0.0032)):
    """Que puntos P caen dentro de la malla cerrada (cruces impares en una direccion fija). Antes de calcular descarta por caja, en la proyeccion segun d."""
    d = np.array(d) / np.linalg.norm(d); a = np.cross(d, [1, 0, 0]); a /= np.linalg.norm(a); B = np.stack([a, np.cross(d, a), d], 1); t = v[f] @ B; q = P @ B; lo, hi = t.min(1), t.max(1); n = np.zeros(len(P), int)
    for k in range(0, len(P), 128):
        c = q[k:k + 128, None]; i, j = np.nonzero((c[..., 0] >= lo[:, 0]) & (c[..., 0] <= hi[:, 0]) & (c[..., 1] >= lo[:, 1]) & (c[..., 1] <= hi[:, 1]) & (c[..., 2] <= hi[:, 2]))
        ok, s = pares(q[k + i], np.broadcast_to([0.0, 0, 1], (len(i), 3)), t[j]); np.add.at(n, k + i, ok & (s > 0))
    return n % 2 == 1
def grosor_cerca(v, f, P, N, tope=60):
    """Como grosor(), pero solo busca hasta tope mm (mas alla devuelve inf): descarta antes los triangulos fuera de la caja del tramo de rayo."""
    t = v[f]; lo, hi = t.min(1) - 1e-3, t.max(1) + 1e-3; s = np.full(len(P), np.inf); F = P - N * tope
    for k in range(0, len(P), 128):
        a, b = np.minimum(P, F)[k:k + 128, None], np.maximum(P, F)[k:k + 128, None]; i, j = np.nonzero((a <= hi).all(2) & (b >= lo).all(2)); ok, r = pares(P[k + i], -N[k + i], t[j], 1e-6); ok &= (r > 0.02) & (r <= tope); np.minimum.at(s, k + i[ok], r[ok])
    return s
