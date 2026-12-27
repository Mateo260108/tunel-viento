"""Mallas anidadas para el tunel: cada nivel tiene la mitad de celda que el anterior y da dos pasos por cada uno del de fuera.
Se acoplan en los dos sentidos con densidad, velocidad y velocidad de deformacion (la colision regularizada solo guarda eso).
En `bid`: -1 aire, -2 solido o apagada, -3 borde que rellena el nivel grueso, -4 celda gruesa que rellena el nivel fino, -5 aire amortiguado junto a la frontera, >=0 celda de pared."""
import numpy as np, warp as wp
from scipy.ndimage import distance_transform_cdt
from lbm import Tunel, Par, S6, fv1, segundo, tercero, tercero_eq, hermite, cx, cy, cz
wp.set_module_options({"max_unroll": 19, "enable_backward": False, "fast_math": True})

@wp.func
def estado(g: wp.array4d(dtype=wp.float32), x: int, y: int, z: int, nu: float, cs: float):
    """densidad-1, velocidad y deformacion S de una celda ya colisionada"""
    dr = float(0.0); j = wp.vec3(); A = S6()
    for i in range(19):
        s = g[i, x, y, z]; X = float(cx[i]); Y = float(cy[i]); Z = float(cz[i]); dr += s; j += s * wp.vec3(X, Y, Z); A += s * S6(X * X, Y * Y, Z * Z, X * Y, X * Z, Y * Z)
    r = 1.0 + dr; u = j / r; A = A - S6(dr / 3.0, dr / 3.0, dr / 3.0, 0.0, 0.0, 0.0) - segundo(r, u); q = norma(A); t0 = 0.5 + 3.0 * nu; t = t0
    for _ in range(3): t = wp.min(t0 + 4.5 * cs * cs * q / (r * (1.0 - t)), 0.95)
    return dr, u, A * (1.5 / (r * (1.0 - t)))
@wp.func
def norma(A: S6): return wp.sqrt(2.0 * (A[0] * A[0] + A[1] * A[1] + A[2] * A[2] + 2.0 * (A[3] * A[3] + A[4] * A[4] + A[5] * A[5])))
@wp.func
def escribe(h: wp.array4d(dtype=wp.float32), x: int, y: int, z: int, dr: float, u: wp.vec3, S: S6, nu: float, cs: float):
    r = 1.0 + dr; t = 0.5 + 3.0 * (nu + cs * cs * norma(S)); A2 = S * (2.0 * r * (1.0 - t) / 3.0); B = tercero_eq(r, u) + tercero(u, A2); A3 = segundo(r, u) + A2
    for i in range(19): h[i, x, y, z] = hermite(i, dr, r * u, A3, B, u, u)

@wp.func
def nu_de(chi: wp.array3d(dtype=wp.float32), bid: wp.array3d(dtype=wp.int32), x: int, y: int, z: int, p: Par):
    """viscosidad con la que ha chocado esa celda"""
    if p.ley != 4: return p.nu
    c = chi[x, y, z]; nu = p.nu * (1.0 + c * fv1(c))
    if bid[x, y, z] == -5: nu += p.amort
    return nu

@wp.kernel
def al_fino(gc: wp.array4d(dtype=wp.float32), hc: wp.array4d(dtype=wp.float32), bc: wp.array3d(dtype=wp.int32), pc: Par, hf: wp.array4d(dtype=wp.float32), pf: Par, L: wp.array(dtype=wp.vec3i), c0: wp.vec3i, a: float, xa: wp.array3d(dtype=wp.float32), xb: wp.array3d(dtype=wp.float32), xf: wp.array3d(dtype=wp.float32), uf: wp.array3d(dtype=wp.vec3)):
    """borde del nivel fino, interpolado del grueso en espacio y tiempo (a=0,5 a mitad de paso, 1 al final)"""
    e = L[wp.tid()]; I = wp.vec3i(); T = wp.vec3()
    for k in range(3):
        X = float(c0[k]) + 0.5 * float(e[k]) - 0.25; b = int(wp.floor(X))
        if not (k == 1 and pc.lado == 1): b = wp.clamp(b, 0, pc.n[k] - 2)
        I[k] = b; T[k] = X - float(b)
    dr = float(0.0); u = wp.vec3(); S = S6(); W = float(0.0); ch = float(0.0)
    for i in range(2):
        for j in range(2):
            for k in range(2):
                x = I[0] + i; y = I[1] + j; z = I[2] + k
                if pc.lado == 1: y = (y + pc.n[1]) % pc.n[1]
                if bc[x, y, z] != -2:
                    q = (T[0] if i == 1 else 1.0 - T[0]) * (T[1] if j == 1 else 1.0 - T[1]) * (T[2] if k == 1 else 1.0 - T[2]); W += q
                    d1, u1, S1 = estado(hc, x, y, z, nu_de(xb, bc, x, y, z, pc), pc.cs); dr += q * a * d1; u += q * a * u1; S += (q * a) * S1
                    if a < 1.0: d2, u2, S2 = estado(gc, x, y, z, nu_de(xa, bc, x, y, z, pc), pc.cs); dr += q * (1.0 - a) * d2; u += (q * (1.0 - a)) * u2; S += (q * (1.0 - a)) * S2
                    if pc.ley == 4: ch += q * (a * xb[x, y, z] + (1.0 - a) * xa[x, y, z])
    if W > 0.05:
        nf = pf.nu
        if pf.ley == 4: ch = ch / W; xf[e[0], e[1], e[2]] = ch; uf[e[0], e[1], e[2]] = u / W; nf = pf.nu * (1.0 + ch * fv1(ch))
        escribe(hf, e[0], e[1], e[2], dr / W, u / W, S * (0.5 / W), nf, pf.cs)

@wp.kernel
def al_grueso(gf: wp.array4d(dtype=wp.float32), ga: wp.array4d(dtype=wp.float32), bf: wp.array3d(dtype=wp.int32), pf: Par, hc: wp.array4d(dtype=wp.float32), pc: Par, L: wp.array(dtype=wp.vec3i), c0: wp.vec3i, xb: wp.array3d(dtype=wp.float32), xa: wp.array3d(dtype=wp.float32), xc: wp.array3d(dtype=wp.float32), uc: wp.array3d(dtype=wp.vec3)):
    """celda gruesa = media de sus ocho finas; la deformacion, media tambien de los dos subpasos (gf el ultimo, ga el anterior): con tan poca viscosidad cambia de signo en cada subpaso"""
    e = L[wp.tid()]; dr = float(0.0); u = wp.vec3(); S = S6(); W = float(0.0); ch = float(0.0)
    for i in range(2):
        for j in range(2):
            for k in range(2):
                x = 2 * (e[0] - c0[0]) + i; y = (2 * (e[1] - c0[1]) + j) % pf.n[1]; z = 2 * (e[2] - c0[2]) + k
                if bf[x, y, z] != -2: 
                    d1, u1, S1 = estado(gf, x, y, z, nu_de(xb, bf, x, y, z, pf), pf.cs); d2, u2, S2 = estado(ga, x, y, z, nu_de(xa, bf, x, y, z, pf), pf.cs); dr += d1; u += u1; S += 0.5 * (S1 + S2); W += 1.0
                    if pf.ley == 4: ch += xb[x, y, z]
    if W > 0.0:
        nc = pc.nu
        if pc.ley == 4: ch = ch / W; xc[e[0], e[1], e[2]] = ch; uc[e[0], e[1], e[2]] = u / W; nc = pc.nu * (1.0 + ch * fv1(ch))
        escribe(hc, e[0], e[1], e[2], dr / W, u / W, S * (2.0 / W), nc, pc.cs)

@wp.kernel
def promedia(g: wp.array4d(dtype=wp.float32), h: wp.array4d(dtype=wp.float32), bid: wp.array3d(dtype=wp.int32)):
    """media de dos instantes seguidos: borra la oscilacion de periodo dos, que la viscosidad del aire no frena"""
    x, y, z = wp.tid(); b = bid[x, y, z]
    if b >= -1 or b == -5:
        for i in range(19): g[i, x, y, z] = 0.5 * (g[i, x, y, z] + h[i, x, y, z])

@wp.kernel
def junto(m: wp.uint64, o: wp.vec3, dx: float, lejos: float, R: wp.array3d(dtype=wp.int32)):
    """1 en las celdas a menos de `lejos` mm de la superficie"""
    x, y, z = wp.tid(); q = wp.mesh_query_point_no_sign(m, o + dx * wp.vec3(float(x), float(y), float(z)), lejos)
    if q.result: R[x, y, z] = 1

def hondura(R, ejes):
    """capas (en diagonal tambien) desde el borde de la zona R: 0 la ultima de dentro, 1 la siguiente...; fuera, -1, -2... Lo que hay mas alla del tunel cuenta como igual que su borde. ejes: los que cuentan"""
    q = np.pad(R, 1, mode="edge"); q = q if len(ejes) == 3 else q[:, :1, :]
    if q.all(): h = np.full(q.shape, 10 ** 6)
    else: h = np.where(q, distance_transform_cdt(q, "chessboard") - 1, -distance_transform_cdt(~q, "chessboard") if q.any() else -10 ** 6)
    return h[1:-1, 1:-1, 1:-1] if len(ejes) == 3 else np.repeat(h[1:-1, :, 1:-1], R.shape[1], 1)

class Anidado:
    """cajas: de fuera a dentro, en mm; dx: celda del nivel mas fino. Las caras interiores se ajustan a la malla de fuera.
    abiertas: caras (0..5 = x0 x1 y0 y1 z0 z1) en las que un nivel interior puede llegar al limite del tunel (simetria y=0, suelo)."""
    def __init__(s, piezas, cajas, dx, ref, re, esponja_mm=300.0, amort=0.01, cada=16, plano=False, banda=0, niveles=0, **k):
        # banda: en vez de una caja, cada nivel cubre lo que queda a menos de `banda` celdas suyas de la pieza (cajas: solo la del tunel; niveles: cuantas mallas)
        if banda: cajas = [cajas[0]] * niveles
        # plano: una sola celda de ancho en todos los niveles, para piezas iguales en todo su ancho (perfiles). Mismo resultado que con 8 y ocho veces menos trabajo
        s.cada = cada; medio = 0.5 * (cajas[0][2] + cajas[0][3]); m = len(cajas); s.N = []; s.c0 = []; s.fan = []; s.res = []; ant = None
        for l, c in enumerate(cajas):
            d = dx * 2 ** (m - 1 - l); c = np.array(c, float).reshape(3, 2)
            if plano and ant is None: c[1] = medio - d / 2, medio + d / 2
            if ant is None: c[:, 1] = c[:, 0] + np.round((c[:, 1] - c[:, 0]) / d) * d; T = Tunel(piezas, c.ravel(), d, ref, re, amort=amort, esponja=int(esponja_mm / d), **k)
            else:
                P = s.N[-1]; D = 2 * d; per = P.p.lado == 1; b = P.bid.numpy(); n0 = P.n
                if banda:                                            # zona R, en celdas de la malla de fuera
                    Rw = wp.zeros(tuple(n0), dtype=wp.int32); wp.launch(junto, dim=tuple(n0), inputs=[P.malla.id, wp.vec3(*map(float, P.o)), float(D), float(banda * d), Rw]); R = (Rw.numpy() == 1) | s.macizo
                    if per: R = np.repeat(R.any(1, keepdims=True), n0[1], 1)
                    q = [np.flatnonzero(R.any(tuple(t for t in range(3) if t != a))) for a in range(3)]; i0 = np.array([t[0] for t in q]); i1 = np.array([t[-1] + 1 for t in q])
                else:
                    i0 = np.round((c[:, 0] - ant[:, 0]) / D).astype(int); i1 = np.round((c[:, 1] - ant[:, 0]) / D).astype(int)
                    if per: i0[1], i1[1] = 0, n0[1]
                    i0 = np.clip(i0, 0, n0); i1 = np.clip(i1, 0, n0); R = np.zeros(b.shape, bool); R[tuple(slice(i0[a], i1[a]) for a in range(3))] = True
                assert i0[0] > 0 and i1[0] < n0[0], "un nivel interior no puede tocar la entrada ni la salida"
                c = ant[:, :1] + np.c_[i0, i1] * D; ca = c.copy()
                if plano: ca[1] = medio - d / 2, medio + d / 2
                T = Tunel(piezas, ca.ravel(), d, ref, re, amort=amort, esponja=0, **k)
                B = T.bid.numpy(); s.macizo = B == -2; ejes = (0, 2) if per else (0, 1, 2); prof = hondura(R, ejes); K = tuple(slice(i0[a], i1[a]) for a in range(3)); dobla = lambda t: np.repeat(np.repeat(np.repeat(t[K], 2, 0), 1 if plano else 2, 1), 2, 2)
                # borde del nivel fino: su ultima capa por dentro de R, salvo donde R llega al limite del tunel
                Rf = dobla(R); G = np.pad(Rf, 1, constant_values=False)
                for a in range(3):
                    if i0[a] == 0: q = [slice(None)] * 3; q[a] = 0; t = list(q); t[a] = 1; G[tuple(q)] = G[tuple(t)]
                    if i1[a] == n0[a]: q = [slice(None)] * 3; q[a] = -1; t = list(q); t[a] = -2; G[tuple(q)] = G[tuple(t)]
                G = (distance_transform_cdt(G, "chessboard")[1:-1, 1:-1, 1:-1] == 1) & Rf if not G.all() else np.zeros(B.shape, bool); pf = dobla(prof)
                B[(pf <= 2) & (B == -1)] = -5; B[G & (B != -2)] = -3; B[~Rf] = -2
                b[(prof >= -3) & (prof <= 1) & (b == -1)] = -5; b[(prof == 2) & (b != -2)] = -4; b[prof > 2] = -2; T.bid = wp.array(B, dtype=wp.int32); P.bid = wp.array(b, dtype=wp.int32)
                s.fan.append(wp.array(np.argwhere(B == -3).astype(np.int32), dtype=wp.vec3i)); s.res.append(wp.array(np.argwhere(b == -4).astype(np.int32), dtype=wp.vec3i)); s.c0.append(wp.vec3i(*map(int, i0)))
            if ant is None: s.macizo = T.bid.numpy() == -2
            s.N.append(T); ant = c
        s.fino = s.N[-1]; s.U = s.fino.U; s.graf = {}; s.pasos = 0; s.celdas = sum(int((T.bid.numpy() != -2).sum()) * 2 ** l for l, T in enumerate(s.N))   # celdas actualizadas por paso grueso
    def _paso(s, l, f, m):
        T = s.N[l]; ult = l == len(s.N) - 1; T.uno(f and ult, m)
        if not ult:
            F = s.N[l + 1]
            for a in (0.5, 1.0): s._paso(l + 1, f, m); wp.launch(al_fino, dim=len(s.fan[l]), inputs=[T.g, T.h, T.bid, T.p, F.g, F.p, s.fan[l], s.c0[l], a, T.chin, T.chi, F.chi, F.uc])
            wp.launch(al_grueso, dim=len(s.res[l]), inputs=[F.g, F.h, F.bid, F.p, T.h, T.p, s.res[l], s.c0[l], F.chi, F.chin, T.chi, T.uc])
        T.g, T.h = T.h, T.g
    def viscosidad(s, nu=None):
        """cambia la viscosidad de todos los niveles; nu en unidades del nivel fino (None: la del aire real)"""
        if not hasattr(s, "nu0"): s.nu0 = [N.p.nu for N in s.N]
        for N, a in zip(s.N, s.nu0): N.p.nu = a if nu is None else a * nu / s.nu0[-1]
        s.graf = {}
    def torbellino(s, cl, cuerda, x, z, empieza=True):
        for T in s.N: T.torbellino(cl, cuerda, x, z, empieza)
        s.graf = {}   # las ordenes grabadas llevan dentro los valores viejos
    def arranca(s, k, desde=0.05, escalones=6):
        """arranque suave: k pasos gruesos con aire espeso que se aclara por escalones hasta el real. Evita el golpe de poner el viento a tope de repente; no cambia la solucion final"""
        s.viscosidad()
        for q in range(escalones): s.viscosidad(max(desde * 0.25 ** q, s.nu0[-1])); s.avanza(k / escalones)
        s.viscosidad()
    def avanza(s, k, fuerza=False, media=False):
        """k pasos del nivel mas grueso (se redondea a par)"""
        k = max(1, int(round(k / 2)))
        for l, T in enumerate(s.N):
            if media and T.nm == 0: T.M = wp.zeros(tuple(T.n), dtype=wp.vec4)
        q = (fuerza, media)
        if q not in s.graf:
            with wp.ScopedCapture() as c: s._paso(0, fuerza, media); s._paso(0, fuerza, media)
            s.graf[q] = c.graph
        for i in range(k):
            wp.capture_launch(s.graf[q])
            if (s.pasos // 2 + i) % s.cada == 0:
                for T in s.N: wp.launch(promedia, dim=tuple(T.n), inputs=[T.g, T.h, T.bid])
            if i % 200 == 199: wp.synchronize()
        for l, T in enumerate(s.N): T.nm += 2 * k * 2 ** l * media
        s.pasos += 2 * k; return 2 * k
    def fuerzas(s, k, media=False):
        T = s.fino; T.F.zero_(); n = s.avanza(k, True, media) * 2 ** (len(s.N) - 1); F = T.F.numpy()[:T.nb].astype(np.float64) / n
        return np.stack([np.bincount(T.quien, F[:, i], len(T.nombres)) for i in range(3)], 1) * T.dx ** 2 / (0.5 * s.U ** 2)
