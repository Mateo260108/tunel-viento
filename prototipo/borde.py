"""Velocidad del aire justo fuera de la capa limite, para la capa fina. Sale de la presion en la pared (la capa no la cambia) con Bernoulli, y no de la velocidad a 1,6 celdas, que ya puede estar dentro de la capa.
La capa integral describe el aire medio: la presion se promedia en el tiempo y a lo largo de la pared. El aire que desliza ondula solo, con ondas de unas 8 celdas, y con el valor de cada instante la capa se daba por despegada."""
import warp as wp


@wp.kernel
def presion_pared(lista: wp.array(dtype=wp.vec3i), N: wp.array(dtype=wp.vec4), bid: wp.array3d(dtype=wp.int32), g: wp.array4d(dtype=float), lejos: float, per: int, alfa: float, P: wp.array(dtype=float)):
    """P: exceso de densidad a `lejos` celdas de la pared, promediado en el tiempo (alfa = 1 / pasos que recuerda). Siempre a la misma distancia: en una pared curva la presion cambia al alejarse, y leida en cada celda de pared, unas mas cerca y otras mas lejos, metia un 0,2-0,4 % de ruido"""
    b = wp.tid(); d = lejos - N[b][3]; x = wp.vec3(float(lista[b][0]) + d * N[b][0], float(lista[b][1]) + d * N[b][1], float(lista[b][2]) + d * N[b][2]); c = wp.vec3i(int(wp.floor(x[0])), int(wp.floor(x[1])), int(wp.floor(x[2]))); w = float(0.0); p = float(0.0); ny = bid.shape[1]
    for a in range(8):
        i = a & 1; j = (a >> 1) & 1; k = (a >> 2) & 1; X = wp.clamp(c[0] + i, 0, bid.shape[0] - 1); Y = c[1] + j; Z = wp.clamp(c[2] + k, 0, bid.shape[2] - 1)
        if per == 1: Y = (Y + 4 * ny) % ny
        else: Y = wp.clamp(Y, 0, ny - 1)
        if bid[X, Y, Z] == -2: continue
        q = wp.abs(1.0 - float(i) - (x[0] - float(c[0]))) * wp.abs(1.0 - float(j) - (x[1] - float(c[1]))) * wp.abs(1.0 - float(k) - (x[2] - float(c[2]))); dr = float(0.0)
        for l in range(19): dr += g[l, X, Y, Z]
        w += q; p += q * dr
    if w > 1e-6: P[b] = P[b] + alfa * (p / w - P[b])


@wp.kernel
def velocidad_borde(lista: wp.array(dtype=wp.vec3i), N: wp.array(dtype=wp.vec4), Q: wp.array2d(dtype=float), bid: wp.array3d(dtype=wp.int32), P: wp.array(dtype=float), S: wp.array(dtype=wp.vec4), U: float, per: int, radio: int, sigma: float, V: wp.array(dtype=wp.vec4)):
    """V: la direccion de S con la velocidad que da Bernoulli (gas isotermo, como el de la red) con la presion suavizada a lo largo de la pared"""
    b = wp.tid(); c = lista[b]; nb = wp.vec3(N[b][0], N[b][1], N[b][2]); s = wp.vec3(S[b][0], S[b][1], S[b][2]); m = wp.length(s)
    if m < 1e-7:
        V[b] = wp.vec4(0.0, 0.0, 0.0, S[b][3]); return
    ny = bid.shape[1]; ry = radio; w = float(1e-6); p = 1e-6 * P[b]
    if ny == 1: ry = 0
    for i in range(-radio, radio + 1):
        for j in range(-ry, ry + 1):
            for k in range(-radio, radio + 1):
                x = c[0] + i; y = c[1] + j; z = c[2] + k
                if per == 1: y = (y + ny * 8) % ny
                if x < 0 or x >= bid.shape[0] or y < 0 or y >= ny or z < 0 or z >= bid.shape[2]: continue
                a = bid[x, y, z]
                if a < 0: continue
                q = Q[a, 0] * wp.max(wp.dot(wp.vec3(N[a][0], N[a][1], N[a][2]), nb), 0.0) * wp.exp(-float(i * i + j * j + k * k) / (2.0 * sigma * sigma))
                w += q; p += q * P[a]
    ue = wp.sqrt(wp.max(U * U - 2.0 / 3.0 * wp.log(wp.max(1.0 + p / w, 0.1)), 0.0)); s = s * (ue / m)
    V[b] = wp.vec4(s[0], s[1], s[2], S[b][3])
