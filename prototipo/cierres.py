import warp as wp

@wp.func
def lam_H(lam: float) -> float:
    lam = wp.clamp(lam, -0.09, 0.1)
    if lam >= 0.0:
        return 2.61 - 3.75 * lam + 5.24 * lam * lam
    else:
        return 2.088 + 0.0731 / (0.14 + lam)

@wp.func
def lam_l(lam: float) -> float:
    lam = wp.clamp(lam, -0.09, 0.1)
    if lam >= 0.0:
        return 0.22 + 1.57 * lam - 1.8 * lam * lam
    else:
        return 0.22 + 1.402 * lam + 0.018 * lam / (0.107 + lam)

@wp.func
def tur_H1(H: float) -> float:
    if H <= 1.6:
        d = wp.max(H - 1.1, 0.001)
        return 3.3 + 0.8234 * wp.pow(d, -1.287)
    else:
        return 3.3 + 1.5501 * wp.pow(H - 0.6778, -3.064)

@wp.func
def tur_H(H1: float) -> float:
    lo = float(1.2)
    hi = float(2.8)
    for _ in range(30):
        mid = float((lo + hi) * 0.5)
        if tur_H1(mid) > H1:
            lo = mid
        else:
            hi = mid
    return float((lo + hi) * 0.5)

@wp.func
def tur_cf(H: float, re: float) -> float:
    return 0.246 * wp.pow(10.0, -0.678 * H) * wp.pow(wp.max(re, 50.0), -0.268)

@wp.func
def crece_n(H0: float, re: float, theta: float) -> float:
    H = wp.clamp(H0, 2.05, 6.0)
    a = 1.0 / (H - 1.0)
    lg = (1.415 * a - 0.489) * wp.tanh(20.0 * a - 12.9) + 3.295 * a + 0.44
    if re < wp.pow(10.0, lg):
        return 0.0
    l = (6.54 * H - 14.07) / (H * H)
    ml = 0.058 * (H - 4.0) * (H - 4.0) * a - 0.068
    s = 2.4 * H - 3.7 + 2.5 * wp.tanh(1.5 * H - 4.65)
    return 0.01 * wp.sqrt(s * s + 0.25) * 0.5 * (ml + l) / theta

HSEP = wp.constant(4.3)   # se despega: H* tiene su minimo en 4,35 y ahi la ecuacion deja de tener solucion
RE_BURBUJA = 400.0   # Reynolds del grosor de desplazamiento por debajo del cual una capa que se despega en laminar ya no se vuelve a pegar (Owen y Klanfer, 1953: burbuja corta por encima de 450, larga por debajo de 400). Con theta en el despegue y la velocidad del punto donde pasa a turbulenta

@wp.func
def lam_roce(H: float) -> float:
    """roce laminar, Re_theta Cf / 2 (cierres de XFOIL 6.9, GPL; Drela 1989)"""
    return wp.max(0.03635 * wp.pow(5.5 - H, 3.0) / (H + 1.0) - 0.035, 0.0) if H < 5.5 else 0.0

@wp.func
def lam_Hs(H: float) -> float:
    t = H - 4.35; return (0.0111 * t * t - 0.0278 * t * t * t) / (H + 1.0) + 1.528 - 0.0002 * t * t * H * H

@wp.func
def lam_disipa(H: float) -> float: return 0.207 + 0.00205 * wp.pow(wp.max(4.0 - H, 0.0), 5.5) - 0.0016 * wp.pow(wp.max(H - 4.0, 0.0), 2.0)

@wp.func
def lam_theta2(t2: float, H: float, u0: float, u1: float, k: float) -> float:
    """theta^2 tras un tramo: cantidad de movimiento integrada con H fija. k = viscosidad por largo"""
    p = 2.0 * H + 4.0; a = u0 / u1; m = 0.5 * (1.0 + a); return t2 * wp.pow(a, p) + 2.0 * k * lam_roce(H) * (wp.pow(a, p - 1.0) + 4.0 * wp.pow(m, p - 1.0) + 1.0) / (6.0 * u1)

@wp.func
def lam_avanza(H0: float, t2: float, u0: float, u1: float, k: float) -> float:
    """H tras un tramo laminar pegado: ecuacion de la energia, theta dH*/ds = H* (D - l) / Re_theta + H* (H - 1) theta/u du/ds, implicita. HSEP: se despega.
    La velocidad entra de forma lineal: el ruido de celda a celda se compensa solo. Con H sacada de lambda en cada punto (Thwaites), un 1 % de ruido despegaba la capa"""
    lo = float(2.0); hi = float(HSEP); h0 = lam_Hs(H0); du = 2.0 * (u1 - u0) / (u1 + u0)
    for _ in range(24):
        H = 0.5 * (lo + hi); hs = lam_Hs(H); q = k / (u1 * lam_theta2(t2, H, u0, u1, k))
        if hs - h0 - hs * (q * (lam_disipa(H) - lam_roce(H)) + (H - 1.0) * du) > 0.0: lo = H
        else: hi = H
    return hi

@wp.func
def paso_capa(e: wp.vec4, u0: float, u1: float, L: float, nu: float, ncrit: float) -> wp.vec4:
    u0 = wp.max(u0, 1e-7)
    u1 = wp.max(u1, 1e-7)
    th = float(e[0])
    H = float(e[1])
    n = float(e[2])

    if e[3] < 0.5:
        rota = int(0)
        Hn = float(HSEP)
        if H < HSEP - 0.01:
            Hn = lam_avanza(H, th * th, u0, u1, nu * L)
        if Hn < HSEP - 0.01:
            th = wp.sqrt(lam_theta2(th * th, Hn, u0, u1, nu * L))
            H = Hn
            n = n + L * crece_n(H, u1 * th / nu, th)
        else:
            th = wp.max(th, 1e-9)
            re = wp.max(u1 * th / nu, 1.0)
            H = wp.min(wp.max(H, HSEP) + 17.0 / re * L / th, 40.0)
            n = n + L * crece_n(H, re, th)
            if HSEP * re < RE_BURBUJA: rota = int(1)
        if n >= ncrit and rota == 0:
            return wp.vec4(th, wp.clamp(1.4 + 0.2 * (H - 2.6), 1.4, 2.2), n, 1.0)
        else:
            return wp.vec4(th, H, n, 0.0)
    else:
        ds = float(L / 4.0)
        du = float((u1 - u0) / L)
        H1 = float(tur_H1(H))
        for k in range(4):
            u = float(u0 + du * ds * (float(k) + 0.5))
            cf = float(tur_cf(H, u * th / nu))
            dth = float(0.5 * cf - (H + 2.0) * th / u * du)
            entr = float(0.0306 * wp.pow(wp.max(H1 - 3.0, 0.001), -0.6169))
            thn = float(wp.max(th + ds * dth, 1e-9))
            H1 = float((th * H1 * u + ds * u * entr) / (thn * u) - H1 * ds * du / u)
            th = thn
            H = tur_H(H1)
            H1 = tur_H1(H)
        return wp.vec4(th, H, n, 1.0)
