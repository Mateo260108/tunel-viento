import warp as wp
from cierres import paso_capa

@wp.kernel
def avanza_capa(lista: wp.array(dtype=wp.vec3i), N: wp.array(dtype=wp.vec4), Q: wp.array2d(dtype=float), bid: wp.array3d(dtype=wp.int32), S: wp.array(dtype=wp.vec4), E: wp.array(dtype=wp.vec4), nu: float, per: int, salto: float, sigma: float, ncrit: float, E2: wp.array(dtype=wp.vec4)):

    b = wp.tid()
    pos = lista[b]
    x = pos[0]
    y = pos[1]
    z = pos[2]

    v = wp.vec3(float(S[b][0]), float(S[b][1]), float(S[b][2]))
    m = float(wp.length(v))

    if m < 1e-7:
        E2[b] = E[b]
        return

    s = v / m
    n_b = wp.vec3(float(N[b][0]), float(N[b][1]), float(N[b][2]))

    nx = bid.shape[0]
    ny = bid.shape[1]
    nz = bid.shape[2]

    rr = int(3)   # variable a proposito: con limites fijos Warp copia el bucle 343 veces y tarda mas de un minuto en compilar
    ry = int(3)
    if ny == 1:
        ry = int(0)

    sum_w = float(0.0)
    sum_wa = float(0.0)
    sum_wm = float(0.0)
    sum_we = wp.vec4(0.0, 0.0, 0.0, 0.0)

    for i in range(-rr, rr + 1):
        for j in range(-ry, ry + 1):
            for k in range(-rr, rr + 1):
                xi = int(x + i)
                yi = int(y + j)
                zi = int(z + k)

                ok = int(1)

                if xi < 0 or xi >= nx:
                    ok = int(0)
                if zi < 0 or zi >= nz:
                    ok = int(0)

                if per == 1:
                    yi = (y + j + ny * 4) % ny
                else:
                    if yi < 0 or yi >= ny:
                        ok = int(0)

                if ok == 1:
                    a = bid[xi, yi, zi]
                    if a >= 0:
                        r = wp.vec3(float(i), float(j), float(k))
                        along = float(wp.dot(r, s))
                        if along <= -0.3:
                            va = wp.vec3(float(S[a][0]), float(S[a][1]), float(S[a][2]))
                            ma = float(wp.length(va))
                            if ma >= 1e-7:
                                n_a = wp.vec3(float(N[a][0]), float(N[a][1]), float(N[a][2]))
                                q = r + salto * s
                                dot_qq = float(wp.dot(q, q))

                                weight = float(wp.max(Q[a, 0], 0.05) * wp.max(0.0, wp.dot(n_a, n_b)) * wp.max(0.0, wp.dot(va, s) / ma) * wp.exp(-dot_qq / (2.0 * sigma * sigma)))

                                sum_w = sum_w + weight
                                sum_wa = sum_wa + weight * along
                                sum_wm = sum_wm + weight * ma
                                sum_we = sum_we + weight * E[a]

    if sum_w < 1e-3:
        theta0 = float(wp.sqrt(0.075 * nu * salto / m))
        E2[b] = wp.vec4(theta0, 2.36, 0.0, 0.0)
        return

    L = float(-(sum_wa / sum_w))
    u0 = float(sum_wm / sum_w)
    e = sum_we / sum_w

    g = float(e[3])
    if g >= 0.5:
        e = wp.vec4(float(e[0]), float(e[1]), float(e[2]), 1.0)
    else:
        e = wp.vec4(float(e[0]), float(e[1]), float(e[2]), 0.0)

    E2[b] = paso_capa(e, u0, m, L, nu, ncrit)
