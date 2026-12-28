import warp as wp
from sa import u_tau


@wp.kernel
def lee_pared(lista: wp.array(dtype=wp.vec3i), N: wp.array(dtype=wp.vec4),
              u: wp.array3d(dtype=wp.vec3), chi: wp.array3d(dtype=float),
              bid: wp.array3d(dtype=wp.int32), lejos: float, per: int,
              W: wp.array(dtype=wp.vec4)):

    b = wp.tid()
    pos = lista[b]
    n = wp.vec3(N[b][0], N[b][1], N[b][2])
    d = N[b][3]

    qx = float(pos[0]) + (lejos - d) * n[0]
    qy = float(pos[1]) + (lejos - d) * n[1]
    qz = float(pos[2]) + (lejos - d) * n[2]

    x0 = int(wp.floor(qx))
    y0 = int(wp.floor(qy))
    z0 = int(wp.floor(qz))

    fx = qx - float(x0)
    fy = qy - float(y0)
    fz = qz - float(z0)

    nx = u.shape[0]
    ny = u.shape[1]
    nz = u.shape[2]

    wsum = float(0.0)
    vsum = wp.vec3(0.0, 0.0, 0.0)
    csum = float(0.0)

    for di in range(2):
        for dj in range(2):
            for dk in range(2):
                cx = x0 + di
                cy = y0 + dj
                cz = z0 + dk

                wx = fx if di == 1 else 1.0 - fx
                wy = fy if dj == 1 else 1.0 - fy
                wz = fz if dk == 1 else 1.0 - fz
                weight = wx * wy * wz

                ccx = wp.clamp(cx, 0, nx - 1)
                ccz = wp.clamp(cz, 0, nz - 1)

                if per == 1:
                    ccy = (cy + 2 * ny) % ny
                else:
                    ccy = wp.clamp(cy, 0, ny - 1)

                idc = bid[ccx, ccy, ccz]
                if idc == -2:
                    continue

                wsum += weight
                uc = u[ccx, ccy, ccz]
                vsum += weight * uc
                csum += weight * chi[ccx, ccy, ccz]

    if wsum < float(1e-6):
        W[b] = wp.vec4(0.0, 0.0, 0.0, 0.0)
        return

    vsum = vsum / wsum
    csum = csum / wsum

    vn = wp.dot(vsum, n)
    vsum = vsum - vn * n

    W[b] = wp.vec4(vsum[0], vsum[1], vsum[2], csum)


@wp.kernel
def suaviza_pared(lista: wp.array(dtype=wp.vec3i), N: wp.array(dtype=wp.vec4),
                  Q: wp.array2d(dtype=float), bid: wp.array3d(dtype=wp.int32),
                  W: wp.array(dtype=wp.vec4), per: int, radio: int,
                  sigma: float, lejos: float, nu: float,
                  S: wp.array(dtype=wp.vec4), roce: wp.array(dtype=float)):

    b = wp.tid()
    pos = lista[b]
    nb = N[b]
    n_b = wp.vec3(nb[0], nb[1], nb[2])

    nx = bid.shape[0]
    ny = bid.shape[1]
    nz = bid.shape[2]

    ry = radio
    if ny == 1:
        ry = 0

    wsum = float(0.0)
    vsum = wp.vec3(0.0, 0.0, 0.0)
    csum = float(0.0)

    for i in range(-radio, radio + 1):
        for j in range(-ry, ry + 1):
            for k in range(-radio, radio + 1):
                cx = pos[0] + i
                cz = pos[2] + k

                if cx < 0 or cx >= nx:
                    continue
                if cz < 0 or cz >= nz:
                    continue

                if per == 1:
                    cy = (pos[1] + j + ny * 4) % ny
                else:
                    cy = pos[1] + j
                    if cy < 0 or cy >= ny:
                        continue

                a = bid[cx, cy, cz]
                if a < 0:
                    continue

                na = N[a]
                nd = wp.dot(wp.vec3(na[0], na[1], na[2]), n_b)
                nd = wp.max(nd, float(0.0))

                dist2 = float(i * i + j * j + k * k)
                gauss = wp.exp(-dist2 / (float(2.0) * sigma * sigma))

                weight = Q[a, 0] * nd * gauss

                if i == 0 and j == 0 and k == 0:
                    weight += float(1e-6)

                wa = W[a]
                wsum += weight
                vsum += weight * wp.vec3(wa[0], wa[1], wa[2])
                csum += weight * wa[3]

    if wsum <= float(0.0):   # celda tapada por una malla mas fina: no tiene vecinas, ni ella misma
        S[b] = wp.vec4(0.0, 0.0, 0.0, 0.0)
        roce[b] = 0.0
        return

    vsum = vsum / wsum
    csum = csum / wsum

    vn = wp.dot(vsum, n_b)
    vsum = vsum - vn * n_b

    S[b] = wp.vec4(vsum[0], vsum[1], vsum[2], csum)
    roce[b] = u_tau(wp.length(vsum), lejos, nu)
