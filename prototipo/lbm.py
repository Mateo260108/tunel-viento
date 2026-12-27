"""Tunel de viento virtual: Boltzmann en red D3Q19 en la GPU (Warp), para mallas cerradas exportadas de Sculta.
Colision regularizada recursiva de tercer orden, turbulencia de Smagorinsky, pared en su sitio exacto (Bouzidi: distancia de cada enlace a la malla)
y ley de pared turbulenta por velocidad de deslizamiento. Se guarda g = f - w para no perder precision.
Unidades de red: celda = 1, paso = 1, densidad = 1. Ejes como en Sculta: x hacia atras (el viento sopla hacia +x), y lateral, z arriba."""
import numpy as np, warp as wp
from sa import fv1, u_tau
from sa_transporte import transporta
from pared import lee_pared, suaviza_pared
from ley_medida import ley_medida
from fina import avanza_capa
from borde import presion_pared, velocidad_borde
from reparte import reparte
wp.config.quiet = True
wp.init(); wp.set_module_options({"max_unroll": 19, "enable_backward": False, "fast_math": True})
C = np.array([[0, 0, 0], [1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1], [1, 1, 0], [-1, -1, 0], [1, -1, 0], [-1, 1, 0], [1, 0, 1], [-1, 0, -1], [1, 0, -1], [-1, 0, 1], [0, 1, 1], [0, -1, -1], [0, 1, -1], [0, -1, 1]])
W = np.array([1 / 3] + [1 / 18] * 6 + [1 / 36] * 12); OP = np.array([np.where((C == -c).all(1))[0][0] for c in C]); EY = np.array([np.where((C == c * [1, -1, 1]).all(1))[0][0] for c in C]); EZ = np.array([np.where((C == c * [1, 1, -1]).all(1))[0][0] for c in C])
v19 = wp.types.vector(19, wp.float32); i19 = wp.types.vector(19, wp.int32)
cx, cy, cz, op, ey, ez = [wp.constant(i19(*map(int, a))) for a in (C[:, 0], C[:, 1], C[:, 2], OP, EY, EZ)]; w = wp.constant(v19(*map(float, W)))
S6 = wp.types.vector(6, wp.float32)   # xx yy zz xy xz yz

@wp.func
def hermite(i: int, r: float, j: wp.vec3, a: S6, b: S6, t1: wp.vec3, t2: wp.vec3):
    """w_i [r + c.j/cs2 + a:H2/(2 cs4) + tercer orden admisible en D3Q19]; b = momentos (xxy, yzz, xzz, xyy, yyz, xxz)"""
    x = float(cx[i]); y = float(cy[i]); z = float(cz[i]); c = 1.0 / 3.0
    h2 = (x * x - c) * a[0] + (y * y - c) * a[1] + (z * z - c) * a[2] + 2.0 * (x * y * a[3] + x * z * a[4] + y * z * a[5])
    hxxy = (x * x - c) * y; hyzz = (z * z - c) * y; hxzz = (z * z - c) * x; hxyy = (y * y - c) * x; hyyz = (y * y - c) * z; hxxz = (x * x - c) * z
    h3 = 3.0 * (hxxy + hyzz) * (b[0] + b[1]) + (hxxy - hyzz) * (b[0] - b[1]) + 3.0 * (hxzz + hxyy) * (b[2] + b[3]) + (hxzz - hxyy) * (b[2] - b[3]) + 3.0 * (hyyz + hxxz) * (b[4] + b[5]) + (hyyz - hxxz) * (b[4] - b[5])
    return w[i] * (r + 3.0 * (x * j[0] + y * j[1] + z * j[2]) + 4.5 * h2 + 4.5 * h3)

@wp.func
def tercero(u: wp.vec3, a: S6):   # a1(3) recursivo: u_a a_bc + u_b a_ca + u_c a_ab
    return S6(2.0 * u[0] * a[3] + u[1] * a[0], 2.0 * u[2] * a[5] + u[1] * a[2], 2.0 * u[2] * a[4] + u[0] * a[2], 2.0 * u[1] * a[3] + u[0] * a[1], 2.0 * u[1] * a[5] + u[2] * a[1], 2.0 * u[0] * a[4] + u[2] * a[0])

@wp.func
def segundo(r: float, u: wp.vec3): return S6(r * u[0] * u[0], r * u[1] * u[1], r * u[2] * u[2], r * u[0] * u[1], r * u[0] * u[2], r * u[1] * u[2])
@wp.func
def tercero_eq(r: float, u: wp.vec3): return S6(r * u[0] * u[0] * u[1], r * u[1] * u[2] * u[2], r * u[0] * u[2] * u[2], r * u[0] * u[1] * u[1], r * u[1] * u[1] * u[2], r * u[0] * u[0] * u[2])
@wp.func
def eq(i: int, dr: float, u: wp.vec3):   # equilibrio menos w_i; dr = rho - 1
    r = 1.0 + dr; return hermite(i, dr, r * u, segundo(r, u), tercero_eq(r, u), u, u)

@wp.func
def curva(i: int, r: float, u: wp.vec3, T: S6):
    """parte de una poblacion que no es lineal en la velocidad; T: esfuerzo fuera del equilibrio"""
    return hermite(i, 0.0, wp.vec3(), segundo(r, u), tercero_eq(r, u) + tercero(u, T), u, u)

@wp.struct
class Par:
    n: wp.vec3i
    U: float
    nu: float
    cs: float
    suelo: int      # 1 = cinta movil a la velocidad del viento (con ley de pared: desliza y el roce entra como fuerza; sin ella, rebote), 0 = deslizante
    lado: int       # 0 = simetria en y=0 y pared deslizante al otro lado, 1 = periodico
    esponja: int    # celdas de la capa de salida
    ley: int        # 0 = sin ley; 1 = ley de pared por velocidad de deslizamiento; 2 = pared deslizante y roce como fuerza en la celda; 3 = como 2, con la velocidad de una celda mas alejada (1,6 celdas) y viscosidad de longitud de mezcla; 4 = como 3, con la turbulencia de Spalart-Allmaras (notas/capa-limite.md)
    lejos: float    # ley 3: a cuantas celdas de la pared se lee la velocidad
    mezcla: float   # ley 3: factor de la viscosidad de longitud de mezcla en la celda de pared
    nupared: float  # ley 2 en adelante: viscosidad anadida en las celdas de pared, que estabiliza la pared deslizante
    amort: float    # viscosidad anadida en las celdas -5, junto a la frontera entre mallas
    masa: float     # ley 4: 1 = la pared conserva la masa celda a celda
    hib: float      # ley 4: parte del esfuerzo que sale de las diferencias de velocidad entre celdas (colision hibrida de Jacob, Malaspinas y Sagaut 2018); apaga el ruido de celda a celda
    hibf: float     # ley 4: lo mismo que hib, en las celdas -5 junto a la frontera entre mallas: apaga el ruido sin frenar el aire liso, al reves que amort
    ideal: int      # ley 4: 1 = pared que desliza sin roce, para el examen del aire ideal (resistencia cero)
    vk: float       # torbellino de campo lejano (solo perfiles): sustentacion * cuerda * U / (4 pi), en unidades de red; en (vx, vz), en celdas, con nucleo vr
    vx: float
    vz: float
    vr: float
    ang: float      # incidencia del viento en radianes (positivo: viento hacia arriba)

@wp.func
def viento(p: Par): return wp.vec3(p.U * wp.cos(p.ang), 0.0, p.U * wp.sin(p.ang))

@wp.func
def lejano(p: Par, x: int, z: int):
    """viento lejos del ala: el uniforme mas el que mueve su sustentacion. Con el uniforme a secas, el tunel entrega aire torcido y el torbellino de arranque induce resistencia durante cientos de recorridos"""
    V = viento(p)
    if p.vk != 0.0: rx = float(x) - p.vx; rz = float(z) - p.vz; q = p.vk / (rx * rx + rz * rz + p.vr * p.vr); V += wp.vec3(q * rz, 0.0, -q * rx)
    return V
@wp.func
def dr_lejano(p: Par, V: wp.vec3): return 1.5 * (p.U * p.U - wp.dot(V, V)) if p.vk != 0.0 else 0.0

@wp.func
def vecina(u: wp.array3d(dtype=wp.vec3), bid: wp.array3d(dtype=wp.int32), x: int, y0: int, z: int, per: int):
    """velocidad de una celda y si vale (1) o cae fuera o en solido (0)"""
    n = bid.shape; y = y0
    if per == 1: y = (y0 + n[1]) % n[1]
    if x < 0 or y < 0 or z < 0 or x >= n[0] or y >= n[1] or z >= n[2]: return wp.vec3(), 0
    if bid[x, y, z] == -2: return wp.vec3(), 0
    return u[x, y, z], 1
@wp.func
def difiere(u: wp.array3d(dtype=wp.vec3), bid: wp.array3d(dtype=wp.int32), x: int, y: int, z: int, a: int, b: int, c: int, per: int, u0: wp.vec3):
    """derivada de la velocidad en una direccion; por un lado si falta el vecino del otro"""
    f, vf = vecina(u, bid, x + a, y + b, z + c, per); t, vt = vecina(u, bid, x - a, y - b, z - c, per)
    if vf == 1 and vt == 1: return 0.5 * (f - t)
    if vf == 1: return f - u[x, y, z]
    if vt == 1: return u[x, y, z] - t
    return wp.vec3()

@wp.kernel
def paso(g: wp.array4d(dtype=wp.float32), h: wp.array4d(dtype=wp.float32), bid: wp.array3d(dtype=wp.int32), Q: wp.array2d(dtype=wp.float32), N: wp.array(dtype=wp.vec4), NL: wp.array2d(dtype=wp.vec3), R: wp.array(dtype=wp.mat33), F: wp.array(dtype=wp.vec3), M: wp.array3d(dtype=wp.vec4), chi: wp.array3d(dtype=wp.float32), uc: wp.array3d(dtype=wp.vec3), roce: wp.array(dtype=wp.float32), S: wp.array(dtype=wp.vec4), D: wp.array3d(dtype=wp.float32), ua: wp.array3d(dtype=wp.vec3), G: wp.array(dtype=wp.vec4), p: Par, media: int, fuerza: int):
    x, y, z = wp.tid(); b = bid[x, y, z]; n = p.n
    if b < -1 and b != -5: return
    f = v19()
    if x == 0 or (p.ang != 0.0 and (z == 0 or z == n[2] - 1)):   # entrada (y techo y suelo si el viento va inclinado): velocidad fija
        V = lejano(p, x, z); dv = dr_lejano(p, V)
        for i in range(19): h[i, x, y, z] = eq(i, dv, V)
        if p.ley == 4: uc[x, y, z] = V
        return
    if x == n[0] - 1:                                            # salida: presion fija y velocidad del vecino
        uu = wp.vec3(); dr = float(0.0)
        for i in range(19): s = g[i, x - 1, y, z]; dr += s; uu += s * wp.vec3(float(cx[i]), float(cy[i]), float(cz[i]))
        uu = uu / (1.0 + dr)
        dv = dr_lejano(p, lejano(p, x, z))
        for i in range(19): h[i, x, y, z] = eq(i, dv, uu)
        if p.ley == 4: uc[x, y, z] = uu
        return
    pared = b >= 0; chp = float(-1.0); nw = wp.vec3(); gp = wp.vec3(); us = wp.vec3(); nut = float(0.0); r0 = float(1.0); fw = wp.vec3(); u0 = wp.vec3()
    if pared and p.ley == 4:                                    # Tamaki, Harada e Imamura 2017: por debajo del punto de referencia (a p.lejos celdas de la pared) la velocidad es una recta y la viscosidad turbulenta, constante, con el mismo esfuerzo que la ley de pared. Con una recta, el rebote de Bouzidi es exacto con cualquier inclinacion
        k = N[b]; nn = wp.vec3(k[0], k[1], k[2]); dr0 = float(0.0)
        for i in range(19): dr0 += g[i, x, y, z]
        r0 = 1.0 + dr0; u0 = wp.vec3(S[b][0], S[b][1], S[b][2]); m = wp.length(u0); chp = 0.0   # velocidad y turbulencia medidas en el punto y suavizadas a lo largo de la pared (pared.py)
        nw = nn
        if m > 1e-9 and p.ideal == 0:                             # G, de reparte.py: cuanto cae la velocidad por celda, viscosidad turbulenta y roce que entra como fuerza (el de una capa mas fina que la celda)
            fw = -(R[b] * u0) * (r0 * wp.min(G[b][2] * Q[b, 0] / m, 0.3)); gp = u0 * G[b][0]; u0 = u0 - p.lejos * gp   # u0: velocidad con la que desliza la pared
    elif pared and p.ley > 0:                                     # ley de pared: el deslizamiento da justo el esfuerzo rho u_tau^2
        dr0 = float(0.0)
        for i in range(19): s = g[i, x, y, z]; dr0 += s; u0 += s * wp.vec3(float(cx[i]), float(cy[i]), float(cz[i]))
        r0 = 1.0 + dr0; u0 = u0 / r0; k = N[b]; nn = wp.vec3(k[0], k[1], k[2]); d = wp.max(k[3], 0.05); ut = u0 - wp.dot(u0, nn) * nn; m = wp.length(ut)
        if m > 1e-7:
            t = wp.pow(m / 8.3, 0.875) * wp.pow(p.nu / d, 0.125)
            if t * d / p.nu < 11.81: t = wp.sqrt(p.nu * m / d)
            if p.ley >= 3:                                       # velocidad de referencia lejos de la pared, a distancia conocida
                rx = int(wp.round(p.lejos * nn[0])); ry = int(wp.round(p.lejos * nn[1])); rz = int(wp.round(p.lejos * nn[2])); X = wp.clamp(x + rx, 0, n[0] - 1); Y = y + ry; Z = wp.clamp(z + rz, 0, n[2] - 1)
                if p.lado == 1: Y = (Y + n[1]) % n[1]
                else: Y = wp.clamp(Y, 0, n[1] - 1)
                if bid[X, Y, Z] != -2:
                    u1 = wp.vec3(); d1 = float(0.0)
                    for i in range(19): s = g[i, X, Y, Z]; d1 += s; u1 += s * wp.vec3(float(cx[i]), float(cy[i]), float(cz[i]))
                    u1 = u1 / (1.0 + d1); m1 = wp.length(u1 - wp.dot(u1, nn) * nn); h1 = d + float(rx) * nn[0] + float(ry) * nn[1] + float(rz) * nn[2]
                    t = wp.pow(m1 / 8.3, 0.875) * wp.pow(p.nu / h1, 0.125)
                    if t * h1 / p.nu < 11.81: t = wp.sqrt(p.nu * m1 / h1)
                if p.ley == 3: dd = 1.0 - wp.exp(-t * d / p.nu / 26.0); nut = p.mezcla * 0.41 * t * d * dd * dd
            if p.ley == 1: dd = 1.0 - wp.exp(-t * d / p.nu / 26.0); nut = 0.41 * t * d * dd * dd; us = ut * wp.max(0.0, 1.0 - t * t * d / ((p.nu + nut) * m))
            else: us = ut; fw = -(R[b] * ut) * (r0 * wp.min(t * t * Q[b, 0] / m, 0.3))   # solo roza lo que puede deslizar: en un rincon el aire rebota y cambia de sentido en cada paso, y el roce, que va un paso por detras, lo aceleraba
    fs = wp.vec3()
    if z == 0 and p.suelo == 1 and p.ley > 0:                    # roce de la cinta: la misma ley de pared, con la velocidad relativa al suelo leida en la tercera celda (a 2,5 de la pared)
        k3 = wp.min(2, n[2] - 1)
        if bid[x, y, k3] == -2: k3 = 0
        d0 = float(0.0); v0 = wp.vec3(); d3 = float(0.0); v3 = wp.vec3()
        for i in range(19): c = wp.vec3(float(cx[i]), float(cy[i]), 0.0); s = g[i, x, y, z]; d0 += s; v0 += s * c; s = g[i, x, y, k3]; d3 += s; v3 += s * c
        cinta = wp.vec3(p.U, 0.0, 0.0); v0 = v0 / (1.0 + d0) - cinta; v3 = v3 / (1.0 + d3) - cinta; m0 = wp.length(v0); m3 = wp.length(v3); h3 = float(k3) + 0.5
        if m0 > 1e-7:
            t = wp.pow(m3 / 8.3, 0.875) * wp.pow(p.nu / h3, 0.125)
            if t * h3 / p.nu < 11.81: t = wp.sqrt(p.nu * m3 / h3)
            fs = -v0 * ((1.0 + d0) * wp.min(t * t / m0, 0.3))
    fz = wp.vec3(); sobra = float(0.0); T0 = S6(); uo = wp.vec3()
    if pared and p.ley == 4:                                     # esfuerzo del aire de la celda tras el choque
        uo = ua[x, y, z]; e0 = segundo(r0, uo); d0 = (r0 - 1.0) / 3.0; T0 = S6(-e0[0] - d0, -e0[1] - d0, -e0[2] - d0, -e0[3], -e0[4], -e0[5])
        for i in range(19): X1 = float(cx[i]); Y1 = float(cy[i]); Z1 = float(cz[i]); T0 += g[i, x, y, z] * S6(X1 * X1, Y1 * Y1, Z1 * Z1, X1 * Y1, X1 * Z1, Y1 * Z1)
    for i in range(19):
        X = x - cx[i]; Y = y - cy[i]; Z = z - cz[i]; o = op[i]; e = int(i); q = float(-1.0)
        if pared and i > 0: q = Q[b, o]                                    # distancia a la pared yendo hacia o (fraccion del enlace)
        if q >= 0.0:
            a0 = g[o, x, y, z]; vv = float(0.0); c = wp.vec3(float(cx[i]), float(cy[i]), float(cz[i])); s3 = 3.0 * w[i] * r0 * wp.dot(c, us)
            if p.ley > 1: nl = NL[b, o]; ur = R[b] * u0; s3 = 3.0 * w[i] * r0 * (wp.dot(c, ur) - wp.dot(ur, nl) * wp.dot(c, nl))   # desliza sobre la cara que corta este enlace
            if p.ley == 4:
                # Yu, Mei, Luo y Shyy 2003: interpola a cualquier distancia. Bouzidi, con la pared justo a media celda, no frena nada y se amplifica solo (prototipo/estable.py)
                # Solo se interpola la parte lineal: la curva (cuadrado y cubo de la velocidad) se pone aparte, con la velocidad que tendria el aire una celda por debajo de la pared si el perfil siguiera recto. Asi un perfil recto es exacto con cualquier inclinacion
                X2 = x + cx[i]; Y2 = y + cy[i]; Z2 = z + cz[i]; al = a0 - curva(o, r0, uo, T0); a2 = al
                if p.lado == 1: Y2 = (Y2 + n[1]) % n[1]
                if Q[b, i] < 0.0 and Y2 >= 0 and Y2 < n[1] and Z2 >= 0 and Z2 < n[2]: a2 = g[o, X2, Y2, Z2] - curva(o, r0, ua[X2, Y2, Z2], T0)
                vv = ((1.0 - q) * a2 + q * al + q * (g[i, x, y, z] - curva(i, r0, uo, T0)) + 2.0 * s3) / (1.0 + q) + curva(i, r0, uo - wp.dot(c, nw) * gp, T0)
                ul = ur + N[b][3] * gp; cn = wp.dot(c, nw)
                sobra += vv - a0 - 2.0 * s3 - 6.0 * w[i] * r0 * (N[b][3] - 0.5 * cn) * wp.dot(c, gp) - curva(i, r0, ul - cn * gp, T0) + curva(o, r0, ul, T0)   # masa de mas respecto a la que cruza el enlace con el perfil recto. Con la velocidad de la celda en vez de la de la recta, la suma no se anula y la pared inclinada se tragaba aire
            elif q < 0.5:
                X2 = x + cx[i]; Y2 = y + cy[i]; Z2 = z + cz[i]
                if p.lado == 1: Y2 = (Y2 + n[1]) % n[1]
                if Q[b, i] < 0.0 and Y2 >= 0 and Y2 < n[1] and Z2 >= 0 and Z2 < n[2]: vv = 2.0 * q * a0 + (1.0 - 2.0 * q) * g[o, X2, Y2, Z2] + 2.0 * s3
                else: vv = a0 + 2.0 * s3
            else: vv = (a0 + (2.0 * q - 1.0) * g[i, x, y, z]) / (2.0 * q) + s3 / q
            f[i] = vv; fz -= (a0 + vv) * c
        else:
            if p.lado == 1: Y = (Y + n[1]) % n[1]
            elif Y < 0 or Y >= n[1]: Y = y; e = ey[e]
            if Z < 0 and p.suelo == 1 and p.ley == 0: f[i] = g[o, x, y, z] + 6.0 * w[i] * float(cx[i]) * p.U
            else:
                if Z < 0 or Z >= n[2]: Z = z; e = ez[e]
                f[i] = g[e, X, Y, Z]
    if pared and p.ley == 4 and p.masa > 0.0:                    # el rebote interpolado no conserva la masa: la que sobra se quita con el impulso que lleva junto a la pared
        ms = -p.masa * sobra; ud = R[b] * u0; fz -= ms * ud
        for i in range(19): f[i] = f[i] + hermite(i, ms, ms * ud, segundo(ms, ud), tercero_eq(ms, ud), ud, ud)
    dr = float(0.0); j = wp.vec3()
    for i in range(19): dr += f[i]; j += f[i] * wp.vec3(float(cx[i]), float(cy[i]), float(cz[i]))
    r = 1.0 + dr; u = j / r; a0eq = segundo(r, u); A = S6(-a0eq[0], -a0eq[1], -a0eq[2], -a0eq[3], -a0eq[4], -a0eq[5])
    for i in range(19):
        X1 = float(cx[i]); Y1 = float(cy[i]); Z1 = float(cz[i]); s = f[i]
        A += s * S6(X1 * X1, Y1 * Y1, Z1 * Z1, X1 * Y1, X1 * Z1, Y1 * Z1)
    A -= S6(dr / 3.0, dr / 3.0, dr / 3.0, 0.0, 0.0, 0.0)
    nu = p.nu + (p.amort if b == -5 else 0.0) + (p.nupared if pared and p.ley > 1 else 0.0); lejos = n[0] - 1 - x
    if lejos < p.esponja: e1 = 1.0 - float(lejos) / float(p.esponja); nu += 0.1 * e1 * e1
    if p.ley == 4:
        c1 = chp if p.ideal == 0 else 0.0
        if pared and p.ideal == 0: nu += G[b][1]
        if c1 < 0.0: c1 = chi[x, y, z] * wp.max(1.0, p.lejos / wp.max(D[x, y, z], 0.05))   # bajo el punto de referencia, la turbulencia del punto (alli chi crece como la distancia)
        nu += p.nu * c1 * fv1(c1); uc[x, y, z] = u
    P = wp.sqrt(2.0 * (A[0] * A[0] + A[1] * A[1] + A[2] * A[2] + 2.0 * (A[3] * A[3] + A[4] * A[4] + A[5] * A[5])))
    t0 = 0.5 + 3.0 * nu; tau = 0.5 * (t0 + wp.sqrt(t0 * t0 + 18.0 * p.cs * p.cs * P / r)); tau = wp.max(tau, 0.5 + 3.0 * (nu + nut))
    if p.ley == 4 and p.hib > 0.0:
        hb = p.hibf if b == -5 else p.hib
        gx = difiere(ua, bid, x, y, z, 1, 0, 0, p.lado, u); gy = difiere(ua, bid, x, y, z, 0, 1, 0, p.lado, u); gz = difiere(ua, bid, x, y, z, 0, 0, 1, p.lado, u)
        A = (1.0 - hb) * A - (hb * 2.0 * r * tau / 3.0) * S6(gx[0], gy[1], gz[2], 0.5 * (gx[1] + gy[0]), 0.5 * (gx[2] + gz[0]), 0.5 * (gy[2] + gz[1]))
    k1 = 1.0 - 1.0 / tau; A2 = k1 * A; B = tercero_eq(r, u) + tercero(u, A2); A3 = a0eq + A2
    for i in range(19): h[i, x, y, z] = hermite(i, dr, j + fw + fs, A3, B, u, u)
    if pared and fuerza == 1: F[b] = F[b] + fz - fw
    if media == 1: M[x, y, z] = M[x, y, z] + wp.vec4(u[0], u[1], u[2], dr / 3.0)

@wp.kernel
def turbia(lista: wp.array(dtype=wp.vec3i), G: wp.array(dtype=wp.vec4), chi: wp.array3d(dtype=wp.float32)):
    """turbulencia en las celdas de pared: la solucion exacta del modelo, de la pared a la zona logaritmica; cero donde la capa es laminar (reparte.py)"""
    b = wp.tid(); e = lista[b]; chi[e[0], e[1], e[2]] = G[b][3]

@wp.kernel
def inicio(g: wp.array4d(dtype=wp.float32), p: Par):
    i, x, y, z = wp.tid(); V = lejano(p, x, z); g[i, x, y, z] = eq(i, dr_lejano(p, V), V)

@wp.kernel
def dentro(m: wp.uint64, a: wp.vec3i, o: wp.vec3, dx: float, bid: wp.array3d(dtype=wp.int32)):
    i, j, k = wp.tid(); x = a[0] + i; y = a[1] + j; z = a[2] + k; q = wp.mesh_query_point_sign_winding_number(m, o + dx * wp.vec3(float(x), float(y), float(z)), 1e6)
    if q.result and q.sign < 0.0: bid[x, y, z] = -2

@wp.func
def solida(bid: wp.array3d(dtype=wp.int32), x: int, y0: int, z: int, per: int):
    n = bid.shape; y = y0
    if per == 1: y = (y0 + n[1]) % n[1]
    if x < 0 or y < 0 or z < 0 or x >= n[0] or y >= n[1] or z >= n[2]: return False
    return bid[x, y, z] == -2 or bid[x, y, z] == -6

@wp.kernel
def pegadas(m: wp.uint64, o: wp.vec3, dx: float, dmin: float, rendija: float, bid: wp.array3d(dtype=wp.int32)):
    """las celdas casi sobre la superficie se cuentan como solidas: con pared deslizante nada las sujeta y se descontrolan. Igual las atrapadas en rendijas y rincones de menos de `rendija` celdas de ancho, que esta malla no puede resolver"""
    x, y, z = wp.tid()
    if bid[x, y, z] != -2:
        c = o + dx * wp.vec3(float(x), float(y), float(z)); q = wp.mesh_query_point_no_sign(m, c, wp.max(dmin, 0.5 * rendija) * dx)
        if q.result:
            if wp.length(c - wp.mesh_eval_position(m, q.face, q.u, q.v)) < dmin * dx: bid[x, y, z] = -2
            elif rendija > 0.0:
                for i in range(1, 19):
                    if i % 2 == 1:   # las direcciones van por parejas opuestas: (1,2), (3,4)...
                        v = wp.normalize(wp.vec3(float(cx[i]), float(cy[i]), float(cz[i]))); a = wp.mesh_query_ray(m, c, v, rendija * dx); b = wp.mesh_query_ray(m, c, -v, rendija * dx)
                        if a.result and b.result and a.t + b.t < rendija * dx: bid[x, y, z] = -6   # provisional: `enlaces` tiene que saber que es una rendija tapada; luego pasa a -2

@wp.kernel
def cerca(m: wp.uint64, o: wp.vec3, dx: float, per: int, bid: wp.array3d(dtype=wp.int32), cuenta: wp.array(dtype=wp.int32), lista: wp.array(dtype=wp.vec3i)):
    x, y, z = wp.tid()
    if bid[x, y, z] == -2 or bid[x, y, z] == -6: return
    c = o + dx * wp.vec3(float(x), float(y), float(z)); q = wp.mesh_query_point_no_sign(m, c, 1.75 * dx)
    if not q.result: return
    toca = False
    for i in range(1, 19):
        v = wp.vec3(float(cx[i]), float(cy[i]), float(cz[i])); L = wp.length(v); h = wp.mesh_query_ray(m, c, v / L, L * dx)
        if h.result or solida(bid, x + cx[i], y + cy[i], z + cz[i], per): toca = True
    if toca:
        k = wp.atomic_add(cuenta, 0, 1)
        if k < lista.shape[0]: lista[k] = wp.vec3i(x, y, z); bid[x, y, z] = k

@wp.kernel
def enlaces(m: wp.uint64, o: wp.vec3, dx: float, per: int, bid: wp.array3d(dtype=wp.int32), lista: wp.array(dtype=wp.vec3i), Q: wp.array2d(dtype=wp.float32), N: wp.array(dtype=wp.vec4), NL: wp.array2d(dtype=wp.vec3), R: wp.array(dtype=wp.mat33), cara: wp.array(dtype=wp.int32), canto: float, popa: wp.vec3, ley: int):
    b = wp.tid(); e = lista[b]; c = o + dx * wp.vec3(float(e[0]), float(e[1]), float(e[2])); q = wp.mesh_query_point_no_sign(m, c, 3.0 * dx); s = wp.mesh_eval_position(m, q.face, q.u, q.v); d = c - s; L = wp.length(d)
    nn = d / wp.max(L, 1e-9)
    if L < 1e-4 * dx: nn = wp.mesh_eval_face_normal(m, q.face)
    N[b] = wp.vec4(nn[0], nn[1], nn[2], L / dx); cara[b] = q.face
    a = wp.vec3(); e1 = wp.vec3(); e2 = wp.vec3(); rincon = False
    for i in range(1, 19):
        pc = s
        v = wp.vec3(float(cx[i]), float(cy[i]), float(cz[i])); l = wp.length(v); h = wp.mesh_query_ray(m, c, v / l, l * dx)
        if h.result: Q[b, i] = wp.max(h.t / (l * dx), 1e-3); a += 6.0 * w[i] * v; NL[b, i] = h.normal; pc = c + v / l * h.t
        elif solida(bid, e[0] + cx[i], e[1] + cy[i], e[2] + cz[i], per):   # la vecina esta pegada a la pared por fuera: el enlace acaba en ella
            k = wp.mesh_query_point_no_sign(m, c + dx * v, 0.5 * dx); Q[b, i] = 1.0; a += 6.0 * w[i] * v; NL[b, i] = nn
            if k.result: NL[b, i] = wp.mesh_eval_face_normal(m, k.face); pc = wp.mesh_eval_position(m, k.face, k.u, k.v)
            ye = e[1] + cy[i]
            if per == 1: ye = (ye + bid.shape[1]) % bid.shape[1]
            if bid[e[0] + cx[i], ye, e[2] + cz[i]] == -6 and wp.dot(NL[b, i], v) > -0.1 * l: NL[b, i] = -v / l   # boca de una rendija cerrada: la tapa mira hacia el enlace
        nl = NL[b, i]
        if Q[b, i] >= 0.0 and wp.dot(nl, nn) < 0.7 and wp.dot(s - pc, nl) > 0.05 * dx:   # rincon o rendija: la otra pared esta delante, no a la vuelta de una arista
            rincon = True; t = nl - wp.dot(nl, nn) * nn; t = t - wp.dot(t, e1) * e1
            if wp.length(t) > 0.3:
                if wp.length(e1) < 0.5: e1 = wp.normalize(t)
                elif wp.length(e2) < 0.5: e2 = wp.normalize(t)
        elif wp.dot(nl, nn) < canto: NL[b, i] = wp.vec3()   # arista viva vista de canto (borde de salida): no desvia el aire hacia ninguna de sus dos caras
    R[b] = wp.identity(3, dtype=wp.float32)
    if rincon: R[b] = wp.identity(3, dtype=wp.float32) - wp.outer(nn, nn) - wp.outer(e1, e1) - wp.outer(e2, e2)   # en un rincon el aire solo desliza a lo largo de la arista comun
    if wp.length(popa) > 0.5:   # esquina viva de popa: a menos de celda y media la pieza se acaba hacia atras y la pared gira mas de 25 grados. El aire real se despega ahi; si desliza, da la vuelta a la esquina e inventa sustentacion (notas/pared.md)
        h = wp.mesh_query_ray(m, s - 0.25 * dx * nn, popa, 1.5 * dx)
        if h.result and wp.dot(h.normal, popa) > 0.5 and wp.dot(h.normal, nn) < 0.9: R[b] = wp.mat33()
    Q[b, 0] = wp.length(a)   # superficie de pared que toca a esta celda
    if ley == 4: Q[b, 0] = wp.max(0.0, -wp.dot(a, nn))   # proyectada: asi la suma es la superficie exacta tambien con la pared inclinada

@wp.kernel
def tapa(bid: wp.array3d(dtype=wp.int32)):
    x, y, z = wp.tid()
    if bid[x, y, z] == -6: bid[x, y, z] = -2

@wp.kernel
def distancia(m: wp.uint64, o: wp.vec3, dx: float, suelo: int, D: wp.array3d(dtype=wp.float32)):
    """distancia de cada celda a la pared mas cercana, en celdas"""
    x, y, z = wp.tid(); c = o + dx * wp.vec3(float(x), float(y), float(z)); q = wp.mesh_query_point_no_sign(m, c, 1e6); d = wp.length(c - wp.mesh_eval_position(m, q.face, q.u, q.v)) / dx
    if suelo == 1: d = wp.min(d, float(z) + 0.5)
    D[x, y, z] = d

def viento_py(p): return wp.vec3(p.U * float(np.cos(p.ang)), 0.0, p.U * float(np.sin(p.ang)))

class Tunel:
    """piezas: {nombre: (vertices en mm, caras)}. caja: (x0, x1, y0, y1, z0, z1) en mm. dx: celda en mm. re: Reynolds con la longitud ref (mm)."""
    def __init__(s, piezas, caja, dx, ref, re, U=0.08, cs=0.1, suelo=True, lado="simetria", ley=3, esponja=40, ang=0.0, amort=0.0, dmin=0.0, rendija=1.0, nupared=0.0, lejos=1.6, mezcla=1.0, canto=0.5, popa=1, chi=3.0, hib=0.02, hibf=None, ideal=0, fina=0, ncrit=9.0, memo=40.0, liso=3.0, masa=1.0, suave=(3, 1.6), medida=0):
        s.dx, s.ref, s.nombres = dx, ref, list(piezas); n = [max(1, int(round((caja[2 * i + 1] - caja[2 * i]) / dx))) for i in range(3)]; s.n = n; s.o = np.array([caja[0], caja[2], caja[4]], float) + dx / 2
        p = Par(); p.n = wp.vec3i(*n); p.U = U; p.nu = U * ref / dx / re; p.cs = cs; p.suelo = int(suelo); p.lado = int(lado == "periodico"); p.esponja = esponja; p.ley = int(ley); p.amort = amort; p.nupared = nupared; p.lejos = lejos; p.mezcla = mezcla; p.hib = hib; p.hibf = hib if hibf is None else hibf; p.ideal = int(ideal); p.masa = masa; p.ang = float(np.radians(ang)); p.vk = 0.0; s.p = p; s.U = U; s.pasos = 0
        s.bid = wp.full(tuple(n), -1, dtype=wp.int32); V, T, s.dueno, k = [], [], [], 0; o = wp.vec3(*map(float, s.o))
        for j, (nom, (v, f)) in enumerate(piezas.items()):
            v = np.asarray(v, np.float32); f = np.asarray(f, np.int32); m = wp.Mesh(wp.array(v, dtype=wp.vec3), wp.array(f.ravel(), dtype=wp.int32), support_winding_number=True)
            a = np.clip(np.floor((v.min(0) - s.o) / dx).astype(int), 0, n); e = np.clip(np.ceil((v.max(0) - s.o) / dx).astype(int) + 1, 0, n)
            if (e > a).all(): wp.launch(dentro, dim=tuple(int(q) for q in e - a), inputs=[m.id, wp.vec3i(*map(int, a)), o, float(dx), s.bid])
            V.append(v); T.append(f + k); k += len(v); s.dueno.append(np.full(len(f), j))
        s.dueno = np.concatenate(s.dueno); s.malla = m = wp.Mesh(wp.array(np.vstack(V), dtype=wp.vec3), wp.array(np.vstack(T).ravel(), dtype=wp.int32)); s.V, s.T = np.vstack(V), np.vstack(T)
        s.dmin = dmin; wp.launch(pegadas, dim=tuple(n), inputs=[m.id, o, float(dx), float(dmin), float(rendija), s.bid]) if dmin > 0 else None
        cu = wp.zeros(1, dtype=wp.int32); li = wp.zeros(6_000_000, dtype=wp.vec3i); wp.launch(cerca, dim=tuple(n), inputs=[m.id, o, float(dx), p.lado, s.bid, cu, li]); nb = int(cu.numpy()[0]); assert nb <= 6_000_000
        s.nb = nb; s.lista = li[:max(nb, 1)]; s.Q = wp.full((max(nb, 1), 19), -1.0, dtype=wp.float32); s.N = wp.zeros(max(nb, 1), dtype=wp.vec4); s.cara = wp.zeros(max(nb, 1), dtype=wp.int32); s.F = wp.zeros(max(nb, 1), dtype=wp.vec3); s.NL = wp.zeros((max(nb, 1), 19), dtype=wp.vec3); s.R = wp.zeros(max(nb, 1), dtype=wp.mat33)
        if nb: wp.launch(enlaces, dim=nb, inputs=[m.id, o, float(dx), p.lado, s.bid, s.lista, s.Q, s.N, s.NL, s.R, s.cara, float(canto), wp.vec3(float(np.cos(p.ang)), 0.0, float(np.sin(p.ang))) * float(popa), int(ley)])
        wp.launch(tapa, dim=tuple(n), inputs=[s.bid])
        s.quien = s.dueno[s.cara.numpy()[:nb]] if nb else np.zeros(0, int)
        s.g = wp.zeros((19, *n), dtype=wp.float32); s.h = wp.zeros((19, *n), dtype=wp.float32); s.M = wp.zeros((1, 1, 1), dtype=wp.vec4); s.nm = 0
        s.turb = p.ley == 4; m1 = tuple(n) if s.turb else (1, 1, 1); s.chi = wp.full(m1, float(chi), dtype=wp.float32); s.chin = wp.full(m1, float(chi), dtype=wp.float32); s.uc = wp.full(m1, viento_py(p), dtype=wp.vec3); s.ucn = wp.full(m1, viento_py(p), dtype=wp.vec3); s.roce = wp.zeros(max(nb, 1), dtype=wp.float32); s.W = wp.zeros(max(nb, 1), dtype=wp.vec4); s.S = wp.zeros(max(nb, 1), dtype=wp.vec4); s.G = wp.zeros(max(nb, 1), dtype=wp.vec4); s.fina = int(fina); s.ncrit = float(ncrit); s.memo = float(memo); s.liso = float(liso); s.P = wp.zeros(max(nb, 1), dtype=wp.float32); s.V = wp.zeros(max(nb, 1), dtype=wp.vec4); s.E, s.E2 = [wp.full(max(nb, 1), wp.vec4(0.02, 2.36, 0.0, 0.0), dtype=wp.vec4) for _ in (0, 1)]; s.suave = suave; s.medida = int(medida); s.W2, s.S2 = [wp.zeros(max(nb, 1), dtype=wp.vec4) for _ in (0, 1)]; s.r2 = wp.zeros(max(nb, 1), dtype=wp.float32); s.D = wp.zeros(m1, dtype=wp.float32)
        if s.turb: wp.launch(distancia, dim=tuple(n), inputs=[m.id, o, float(dx), int(suelo), s.D])
        wp.launch(inicio, dim=(19, *n), inputs=[s.g, p]); wp.launch(inicio, dim=(19, *n), inputs=[s.h, p])
    def torbellino(s, cl, cuerda, x, z, empieza=True):
        """campo lejano de un perfil con esa sustentacion, con el centro en (x, z) mm. empieza: rehace el aire desde cero con el"""
        p = s.p; p.vk = float(cl * cuerda / s.dx * s.U / (4 * np.pi)); p.vx = float((x - s.o[0]) / s.dx); p.vz = float((z - s.o[2]) / s.dx); p.vr = float(0.3 * cuerda / s.dx)
        if empieza:
            for g in (s.g, s.h): wp.launch(inicio, dim=(19, *s.n), inputs=[g, p])
    def uno(s, fuerza, media):
        """un paso, sin intercambiar g y h"""
        if s.turb and s.nb:
            wp.launch(lee_pared, dim=s.nb, inputs=[s.lista, s.N, s.uc, s.chi, s.bid, s.p.lejos, s.p.lado, s.W])
            wp.launch(suaviza_pared, dim=s.nb, inputs=[s.lista, s.N, s.Q, s.bid, s.W, s.p.lado, s.suave[0], s.suave[1], s.p.lejos, s.p.nu, s.S, s.roce])
            if s.medida:                                         # el esfuerzo medido una celda mas alla corrige el roce: con subida de presion no es el de la pared (ley_medida.py)
                wp.launch(lee_pared, dim=s.nb, inputs=[s.lista, s.N, s.uc, s.chi, s.bid, s.p.lejos + 1.0, s.p.lado, s.W2])
                wp.launch(suaviza_pared, dim=s.nb, inputs=[s.lista, s.N, s.Q, s.bid, s.W2, s.p.lado, s.suave[0], s.suave[1], s.p.lejos + 1.0, s.p.nu, s.S2, s.r2])
                wp.launch(ley_medida, dim=s.nb, inputs=[s.S, s.S2, s.p.lejos, s.p.nu, s.roce])
            if s.fina:                                           # memo: celdas que recorre el viento mientras se promedia la presion; liso: suavizado a lo largo de la pared, en celdas
                wp.launch(presion_pared, dim=s.nb, inputs=[s.lista, s.N, s.bid, s.g, s.p.lejos, s.p.lado, min(1.0, s.U / max(s.memo, 1e-6)), s.P])
                wp.launch(velocidad_borde, dim=s.nb, inputs=[s.lista, s.N, s.Q, s.bid, s.P, s.S, s.U, s.p.lado, int(np.ceil(2 * s.liso)), s.liso, s.V])
                wp.launch(avanza_capa, dim=s.nb, inputs=[s.lista, s.N, s.Q, s.bid, s.V, s.E, s.p.nu, s.p.lado, 1.5, 0.8, s.ncrit, s.E2]); s.E, s.E2 = s.E2, s.E
            wp.launch(reparte, dim=s.nb, inputs=[s.S, s.V, s.N, s.E, s.roce, s.p.nu, s.p.lejos, s.fina, s.G])
        wp.launch(paso, dim=tuple(s.n), inputs=[s.g, s.h, s.bid, s.Q, s.N, s.NL, s.R, s.F, s.M, s.chi, s.ucn, s.roce, s.S, s.D, s.uc, s.G, s.p, int(media), int(fuerza)]); s.uc, s.ucn = s.ucn, s.uc
        if s.turb: wp.launch(transporta, dim=tuple(s.n), inputs=[s.chi, s.chin, s.uc, s.bid, s.D, s.p.nu, s.p.lado, s.p.lejos]); s.chi, s.chin = s.chin, s.chi
        if s.turb and s.nb: wp.launch(turbia, dim=s.nb, inputs=[s.lista, s.G, s.chi])
    def avanza(s, k, fuerza=False, media=False):
        if media and s.nm == 0: s.M = wp.zeros(tuple(s.n), dtype=wp.vec4)
        for _ in range(k): s.uno(fuerza, media); s.g, s.h = s.h, s.g
        s.pasos += k; s.nm += k * media
    def fuerzas(s, k, media=False):
        """Avanza k pasos y devuelve la fuerza media por pieza dividida por (rho U^2 / 2), en mm2 (area equivalente: CdA, CyA, CzA)."""
        s.F.zero_(); s.avanza(k, fuerza=True, media=media); F = s.F.numpy()[:s.nb].astype(np.float64) / k; return np.stack([np.bincount(s.quien, F[:, i], len(s.nombres)) for i in range(3)], 1) * s.dx ** 2 / (0.5 * s.U ** 2)
    def campo(s): return s.M.numpy() / max(s.nm, 1)   # ux, uy, uz, p (de red)
