import warp as wp
from cierres import lam_l, tur_cf
from sa import fv1

@wp.func
def roce_fino(theta: float, H: float, g: float, m: float, nu: float) -> float:
    theta = wp.max(theta, 1e-6)
    m = wp.max(m, 1e-7)
    re = m * theta / nu
    if g >= 0.5:
        return 0.5 * tur_cf(H, re) * m * m
    else:
        if H >= 3.5:
            return 0.0
        lam = float(0.0)
        if H <= 2.61:
            disc = wp.max(3.75 * 3.75 - 4.0 * 5.24 * (2.61 - H), 0.0)
            lam = (3.75 - wp.sqrt(disc)) / (2.0 * 5.24)
        else:
            lam = 0.0731 / (H - 2.088) - 0.14
        return nu * lam_l(lam) * m / theta

@wp.kernel
def reparte(S: wp.array(dtype=wp.vec4), N: wp.array(dtype=wp.vec4), E: wp.array(dtype=wp.vec4), roce: wp.array(dtype=float), nu: float, h: float, fina: int, G: wp.array(dtype=wp.vec4)):
    b = wp.tid()
    sv = S[b]
    nv = N[b]
    ev = E[b]
    m = wp.length(wp.vec3(sv[0], sv[1], sv[2]))
    chi = sv[3]
    ut = roce[b]
    d = nv[3]

    if m < 1e-9:
        G[b] = wp.vec4(0.0, 0.0, 0.0, 0.0)
        roce[b] = 0.0
        return

    nt = nu * chi * fv1(chi)
    a = wp.min(1.0 / h, ut * ut / ((nu + nt) * m))
    tau = ut * ut

    if fina == 0:
        G[b] = wp.vec4(a, nt, 0.0, 0.41 * ut * d / nu)
        roce[b] = ut
        return

    if fina == 1:
        theta = ev[0]
        H = wp.max(ev[1], 1.05)
        g = ev[3]

        if g < 0.5:
            a = 1.0 / h
            nt = 0.0
            tau = nu * m / h

        ds = theta * H
        de = theta * (3.15 + 1.72 / (H - 1.0)) + ds
        x = wp.clamp((de / h - 0.8) / 0.4, 0.0, 1.0)
        w = x * x * (3.0 - 2.0 * x)
        af = wp.min(2.0 * ds / h, 1.0) / h
        tf = roce_fino(theta, H, g, m, nu)
        a2 = (1.0 - w) * af + w * a
        tau2 = (1.0 - w) * tf + w * tau
        u2 = wp.sqrt(tau2)
        dm = float(min(d, max(0.25 * de, d * w)))
        if w >= 1.0:
            dm = d
        c = float(0.0)
        if g >= 0.5:
            c = 0.41 * u2 * dm / nu
        G[b] = wp.vec4(a2, w * nt, (1.0 - w) * tf, c)
        roce[b] = u2
