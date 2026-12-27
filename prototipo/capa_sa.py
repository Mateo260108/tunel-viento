import numpy as np
from scipy.linalg.lapack import dgtsv

kappa = 0.41
sigma = 2.0 / 3.0
cb1 = 0.1355
cb2 = 0.622
cw1 = cb1 / (kappa ** 2) + (1.0 + cb2) / sigma
cw2 = 0.3
cw3 = 2.0
cv1 = 7.1
cv2 = 0.7
cv3 = 0.9


def caras(y1, ymax, q=1.08):
    """Genera un array de caras de celda en la dirección normal a la pared."""
    f = [0.0, y1]
    while f[-1] < ymax:
        paso = min((f[-1] - f[-2]) * q, ymax / 40.0)
        f.append(f[-1] + paso)
    return np.array(f)


def tasas(c, om, d, nu):
    """Calcula los términos de producción y destrucción del modelo Spalart-Allmaras."""
    f1 = c**3 / (c**3 + cv1**3)
    fv2 = 1.0 - c / (1.0 + c * f1)
    kd2 = (kappa * d) ** 2
    sbar = c * nu * fv2 / kd2

    st_positivo = om + sbar
    st_negativo = om + om * (cv2**2 * om + cv3 * sbar) / ((cv3 - 2.0 * cv2) * om - sbar)

    # Evitar división por cero en la rama que no se usa
    denom_evitar = (cv3 - 2.0 * cv2) * om - sbar
    st_negativo = np.where(np.abs(denom_evitar) < 1e-30, 0.0, st_negativo)

    st = np.where(sbar >= -cv2 * om, st_positivo, st_negativo)
    st = np.maximum(st, 1e-12)

    r_denom = np.minimum(st * kd2, 1e30)
    r = np.minimum(c * nu / r_denom, 10.0)

    r2 = r * r
    r3 = r2 * r
    r6 = r3 * r3
    cw3_6 = cw3**6

    g = r + cw2 * (r6 - r)

    fw = g * ((1.0 + cw3_6) / (g**6 + cw3_6)) ** (1.0 / 6.0)

    P = cb1 * st
    D = cw1 * fw * nu * c / d**2

    return P, D


def _resuelve(am, b, ap, r):
    """Resuelve el sistema tridiagonal con dgtsv y devuelve la solución."""
    return dgtsv(am[1:], b, ap[:-1], r)[3]


def marcha(s, ue, nu, f, u0=None, c0=None, chi=3.0, guarda=()):
    """Integra la capa límite turbulenta marchando en el espacio mediante volúmenes finitos implícitos."""
    n = len(f) - 1
    y = (f[1:] + f[:-1]) / 2.0
    h = np.diff(f)
    dy = np.diff(y)
    w = (f[1:-1] - y[:-1]) / dy

    u = np.full(n, ue[0]) if u0 is None else np.array(u0, dtype=float)
    c = np.full(n, chi) if c0 is None else np.array(c0, dtype=float)

    def fv1(ch):
        return ch**3 / (ch**3 + cv1**3)

    filas = []
    perfiles = {}

    for k in range(1, len(s)):
        ds = s[k] - s[k - 1]
        px = -(ue[k]**2 - ue[k - 1]**2) / 2.0 / ds
        uo = u.copy()
        co = c.copy()

        for _ in range(60):
            V = np.concatenate(([0.0], -np.cumsum(h * (u - uo) / ds)))
            nt = nu * c * fv1(c)
            g = (nu + (1 - w) * nt[:-1] + w * nt[1:]) / dy

            Vi = V[1:-1]

            am = np.zeros(n)
            b = u / ds
            ap = np.zeros(n)
            r_vec = u / ds * uo - px

            up = (Vi * w - g) / h[:-1]
            ap[:-1] += up
            b[:-1] -= up

            lo = (-Vi * (1 - w) - g) / h[1:]
            am[1:] += lo
            b[1:] -= lo

            b[0] += nu / y[0] / h[0]

            b[-1] = 1.0
            am[-1] = 0.0
            r_vec[-1] = ue[k]

            un = np.maximum(_resuelve(am, b, ap, r_vec), 1e-6)

            du = np.gradient(u, y)
            du[0] = u[0] / y[0]
            P, D = tasas(np.maximum(c, 1e-9), np.abs(du), y, nu)
            kf = nu / (2.0 / 3.0) * (1.0 + 0.5 * (c[1:] + c[:-1])) / dy
            gc = np.gradient(c, y)

            am_c = np.zeros(n)
            b_c = u / ds + 2.0 * D
            ap_c = np.zeros(n)
            r_c = u / ds * co + (P + D) * c + nu * cb2 / (2.0 / 3.0) * gc**2

            up_c = (np.minimum(Vi, 0) - kf) / h[:-1]
            ap_c[:-1] += up_c
            b_c[:-1] -= up_c

            lo_c = (-np.maximum(Vi, 0) - kf) / h[1:]
            am_c[1:] += lo_c
            b_c[1:] -= lo_c

            b_c[0] += nu / (2.0 / 3.0) / y[0] / h[0]

            b_c[-1] = 1.0
            am_c[-1] = 0.0
            r_c[-1] = chi

            cn = np.maximum(_resuelve(am_c, b_c, ap_c, r_c), 0.0)

            e = max(np.max(np.abs(un - u)), np.max(np.abs(cn - c)))
            u = 0.5 * (u + un)
            c = 0.5 * (c + cn)
            if e < 1e-6:
                break

        tw = nu * u[0] / y[0]
        q_prof = np.concatenate(([0.0], u / ue[k]))
        yy = np.concatenate(([0.0], y))
        d1 = np.trapezoid(1.0 - q_prof, yy)
        th = np.trapezoid(q_prof * (1.0 - q_prof), yy)
        filas.append([s[k], ue[k], 2.0 * tw / ue[k]**2, th, d1 / th])

        for sg in guarda:
            if s[k - 1] < sg <= s[k]:
                perfiles[sg] = dict(y=y.copy(), u=u.copy(), c=c.copy(),
                                    tw=tw, px=px, ue=ue[k])

    return np.array(filas), perfiles
