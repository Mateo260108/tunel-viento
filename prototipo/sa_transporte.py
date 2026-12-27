import warp as wp

from sa import sa_tasas

sigma = 2.0 / 3.0


@wp.func
def npos(axis: int, x: int, y: int, z: int, off: int, ny: int, per: int) -> wp.vec3i:
    ix = x
    iy = y
    iz = z
    if axis == 0:
        ix = x + off
    elif axis == 1:
        if per == 1:
            iy = (y + off + 2 * ny) % ny
        else:
            iy = y + off
    else:
        iz = z + off
    return wp.vec3i(ix, iy, iz)


@wp.func
def vale(bid: wp.array3d(dtype=wp.int32), x: int, y: int, z: int, per: int) -> int:
    ny = bid.shape[1]
    if per == 1:
        y = (y + 2 * ny) % ny
    if x < 0:
        return 0
    if x >= bid.shape[0]:
        return 0
    if y < 0:
        return 0
    if y >= ny:
        return 0
    if z < 0:
        return 0
    if z >= bid.shape[2]:
        return 0
    if bid[x, y, z] == -2:
        return 0
    return 1


@wp.func
def lee(c: wp.array3d(dtype=float), x: int, y: int, z: int, per: int) -> float:
    ny = c.shape[1]
    if per == 1:
        y = (y + 2 * ny) % ny
    return float(c[x, y, z])


@wp.func
def leeu(u: wp.array3d(dtype=wp.vec3), x: int, y: int, z: int, per: int) -> wp.vec3:
    ny = u.shape[1]
    if per == 1:
        y = (y + 2 * ny) % ny
    return u[x, y, z]


@wp.func
def psi(p: float, q: float) -> float:
    if p * q > 0.0:
        return 2.0 * p * q / (p + q)
    return 0.0


@wp.kernel
def transporta(c: wp.array3d(dtype=float), cn: wp.array3d(dtype=float), u: wp.array3d(dtype=wp.vec3), bid: wp.array3d(dtype=wp.int32), D: wp.array3d(dtype=float), nu: float, per: int, lejos: float):
    """un paso de la ecuacion de Spalart-Allmaras. A menos de `lejos` celdas de la pared la velocidad es una recta (lbm.py, ley 4): su torbellino se corrige al de la ley logaritmica, que crece hacia la pared como 1 / distancia"""
    x, y, z = wp.tid()
    nx = c.shape[0]
    ny = c.shape[1]
    nz = c.shape[2]

    b = bid[x, y, z]

    if b != -1 and b != -5:
        cn[x, y, z] = c[x, y, z]
        return

    if x == 0:
        cn[x, y, z] = c[x, y, z]
        return

    if x == nx - 1:
        cn[x, y, z] = c[x - 1, y, z]
        return

    c0 = float(c[x, y, z])
    u0 = u[x, y, z]

    adv = float(0.0)
    suma = float(0.0)
    coef = float(0.0)
    grad2 = float(0.0)
    cx = float(0.0)
    cy = float(0.0)
    cz = float(0.0)

    for a in range(3):
        pp = npos(a, x, y, z, 1, ny, per)
        pm = npos(a, x, y, z, -1, ny, per)

        vp = vale(bid, pp.x, pp.y, pp.z, per)
        vm = vale(bid, pm.x, pm.y, pm.z, per)

        cp = float(c0)
        if vp == 1:
            cp = float(lee(c, pp.x, pp.y, pp.z, per))

        cm = float(c0)
        if vm == 1:
            cm = float(lee(c, pm.x, pm.y, pm.z, per))

        ua = u0[a]

        cmm = float(cm)
        cpp = float(cp)
        right = float(0.0)
        left = float(0.0)

        if ua >= 0.0:
            if vm == 1:
                pmm = npos(a, x, y, z, -2, ny, per)
                if vale(bid, pmm.x, pmm.y, pmm.z, per) == 1:
                    cmm = float(lee(c, pmm.x, pmm.y, pmm.z, per))
            right = c0 + 0.5 * psi(c0 - cm, cp - c0)
            left = cm + 0.5 * psi(cm - cmm, c0 - cm)
        else:
            if vp == 1:
                ppp = npos(a, x, y, z, 2, ny, per)
                if vale(bid, ppp.x, ppp.y, ppp.z, per) == 1:
                    cpp = float(lee(c, ppp.x, ppp.y, ppp.z, per))
            right = cp - 0.5 * psi(cpp - cp, cp - c0)
            left = c0 - 0.5 * psi(cp - c0, c0 - cm)

        adv = adv + ua * (right - left)

        ap = nu / sigma * (1.0 + 0.5 * (c0 + cp))
        am = nu / sigma * (1.0 + 0.5 * (c0 + cm))
        suma = suma + ap * cp + am * cm
        coef = coef + ap + am

        ga = float(0.0)
        if vp == 1 and vm == 1:
            ga = float(0.5 * (cp - cm))
        else:
            ga = float(cp - cm)
        grad2 = grad2 + ga * ga

        up = wp.vec3(0.0, 0.0, 0.0)
        um = wp.vec3(0.0, 0.0, 0.0)
        if vp == 1:
            up = leeu(u, pp.x, pp.y, pp.z, per)
        if vm == 1:
            um = leeu(u, pm.x, pm.y, pm.z, per)

        d = wp.vec3(0.0, 0.0, 0.0)
        if vp == 1 and vm == 1:
            d = 0.5 * (up - um)
        elif vp == 1:
            d = up - u0
        elif vm == 1:
            d = u0 - um

        if a == 0:
            cy = cy - d[2]
            cz = cz + d[1]
        elif a == 1:
            cx = cx + d[2]
            cz = cz - d[0]
        else:
            cx = cx - d[1]
            cy = cy + d[0]

    omega = wp.length(wp.vec3(cx, cy, cz))

    d0 = wp.max(D[x, y, z], 0.05)
    omega = omega * wp.max(1.0, lejos / d0)
    t = sa_tasas(c0, omega, d0, nu)

    val = (c0 + t[0] * c0 - adv + suma + nu * 0.622 / sigma * grad2) / (1.0 + coef + t[1])
    val = wp.max(val, 0.0)

    cn[x, y, z] = val
