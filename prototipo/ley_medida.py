import warp as wp

from sa import fv1, u_tau


@wp.func
def u_bajo(tw: float, tm: float, ym: float, cr: float, yr: float, nu: float) -> float:
    """Velocidad a la distancia yr si el esfuerzo de pared fuera tw."""
    s = float(0.0)
    tr = float(tw + (tm - tw) * yr / ym)
    usr = float(wp.sqrt(wp.max(wp.abs(tr), 1e-14)))
    fi = float(wp.min(cr * nu / (0.41 * yr * usr), 1.5))
    L = float(9.210340372)
    step = float(L / 24.0)
    e = float(-L + 0.5 * step)
    for _ in range(24):
        y = float(yr * wp.exp(e))
        t = float(tw + (tm - tw) * y / ym)
        x = float(0.41 * y * wp.sqrt(wp.abs(t)) / nu * (1.0 - (1.0 - fi) * y / yr))
        s = float(s + t / (nu * (1.0 + x * fv1(x))) * y * step)
        e = float(e + step)
    return float(s + tw / nu * yr * 1e-4)


@wp.func
def roce_medido(ur: float, cr: float, tm: float, ym: float, yr: float, nu: float) -> float:
    """Esfuerzo de pared buscado por biseccion para igualar la velocidad medida."""
    if ur <= 1e-9:
        return 0.0
    u0 = float(u_tau(ur, yr, nu))
    a = float(0.0)
    b = float(4.0 * u0 * u0)
    for _ in range(16):
        q = float(0.5 * (a + b))
        if u_bajo(q, tm, ym, cr, yr, nu) > ur:
            b = float(q)
        else:
            a = float(q)
    return float(0.5 * (a + b))


@wp.kernel
def ley_medida(S: wp.array(dtype=wp.vec4), S2: wp.array(dtype=wp.vec4), lejos: float, nu: float, roce: wp.array(dtype=float)):
    """Esfuerzo de pared de cada celda a partir de medidas a dos distancias."""
    b = wp.tid()
    vx = float(S[b].x)
    vy = float(S[b].y)
    vz = float(S[b].z)
    m = float(wp.sqrt(vx * vx + vy * vy + vz * vz))
    if m <= 1e-9:
        roce[b] = 0.0
        return
    G = float((S2[b].x * vx + S2[b].y * vy + S2[b].z * vz) / m - m)
    c = float(0.5 * (S[b].w + S2[b].w))
    tm = float(nu * (1.0 + c * fv1(c)) * G)
    roce[b] = float(wp.sqrt(roce_medido(m, S[b].w, tm, lejos + 0.5, lejos, nu)))
