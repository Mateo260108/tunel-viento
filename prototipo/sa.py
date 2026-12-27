import warp as wp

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


@wp.func
def fv1(chi: float) -> float:
    chi3 = chi * chi * chi
    cv1_3 = cv1 * cv1 * cv1
    return chi3 / (chi3 + cv1_3)


@wp.func
def sa_tasas(chi: float, omega: float, d: float, nu: float) -> wp.vec2:
    f1 = fv1(chi)
    fv2 = 1.0 - chi / (1.0 + chi * f1)
    kd2 = (kappa * d) * (kappa * d)
    sbar = chi * nu * fv2 / kd2

    if sbar >= -cv2 * omega:
        st = omega + sbar
    else:
        st = omega + omega * (cv2 * cv2 * omega + cv3 * sbar) / ((cv3 - 2.0 * cv2) * omega - sbar)

    st = wp.max(st, 0.0)

    denom = st * kd2
    if denom <= 1e-30:
        r = 10.0
    else:
        r = wp.min(chi * nu / denom, 10.0)

    r2 = r * r
    r3 = r2 * r
    r6 = r3 * r3
    cw3_6 = cw3 * cw3 * cw3 * cw3 * cw3 * cw3

    g = r + cw2 * (r6 - r)

    fw = g * wp.pow((1.0 + cw3_6) / (g * g * g * g * g * g + cw3_6), 1.0 / 6.0)

    production = cb1 * st
    destruction = cw1 * fw * nu * chi / (d * d)

    return wp.vec2(production, destruction)


@wp.func
def u_mas(yp: float) -> float:
    if yp < 1.0:
        return yp

    B = 5.0333908790505579
    a1 = 8.148221580024245
    a2 = -6.9287093849022945
    b1 = 7.4600876082527945
    b2 = 7.468145790401841
    c1 = 2.5496773539754747
    c2 = 1.3301651588535228
    c3 = 3.599459109332379
    c4 = 3.6397531868684494

    t1 = yp + a1
    t2 = yp + a2

    u = (B
         + c1 * wp.log(t1 * t1 + b1 * b1)
         - c2 * wp.log(t2 * t2 + b2 * b2)
         - c3 * wp.atan2(b1, t1)
         - c4 * wp.atan2(b2, t2))
    return u


@wp.func
def u_tau(u: float, y: float, nu: float) -> float:
    if u <= 1e-9:
        return 0.0

    re = u * y / nu

    if re < 1.0:
        yp0 = wp.sqrt(re)
        return yp0 * nu / y

    if re > 140.0:
        yp0 = 0.14 * wp.pow(re, 0.9)
    else:
        yp0 = wp.sqrt(re)

    yp = float(yp0)

    for _ in range(8):
        chi = float(kappa * yp)
        um = float(u_mas(yp))
        f = float(yp * um - re)
        fp = float(um + yp / (1.0 + chi * fv1(chi)))
        yp = float(yp - f / fp)
        yp = float(wp.max(yp, 0.1))

    return yp * nu / y
