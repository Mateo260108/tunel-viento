import numpy as np


def cf_ks(re_theta):
    L = np.log10(re_theta)
    return 1.0 / (17.08 * L**2 + 25.11 * L + 6.012)


def integra(y, u):
    y = np.asarray(y, dtype=float)
    u = np.asarray(u, dtype=float)
    ue = float(np.max(u))
    r = u / ue

    k = int(np.argmax(r))

    # Displacement thickness: trapezoid of (1 - r) from index 0 to k
    dy = np.diff(y[:k + 1])
    f1 = 1.0 - r[:k + 1]
    delta_ast = y[0] * (1.0 - r[0]) + np.sum(0.5 * dy * (f1[:-1] + f1[1:]))

    # Momentum thickness: trapezoid of r*(1-r) from index 0 to k
    f2 = r[:k + 1] * (1.0 - r[:k + 1])
    theta = y[0] * r[0] * (1.0 - r[0]) + np.sum(0.5 * dy * (f2[:-1] + f2[1:]))

    H = delta_ast / theta if theta != 0.0 else np.nan

    # delta99: first point where r >= 0.99 with linear interpolation
    idx = np.where(r >= 0.99)[0]
    if len(idx) == 0:
        delta99 = np.nan
    elif idx[0] == 0:
        delta99 = float(y[0])
    else:
        i = idx[0]
        delta99 = float(y[i - 1] + (0.99 - r[i - 1]) / (r[i] - r[i - 1]) * (y[i] - y[i - 1]))

    return {
        "ue": ue,
        "delta_ast": float(delta_ast),
        "theta": float(theta),
        "H": float(H),
        "delta99": delta99,
    }


def placa(largo, grueso, cola=100.0, n=40):
    h = grueso / 2.0
    pts = []

    # Trailing edge
    pts.append((largo, 0.0))
    # Top corner
    pts.append((largo - cola, h))

    # Nose ellipse: t from pi/2 to 3*pi/2 with 2*n+1 points
    for t in np.linspace(np.pi / 2, 3 * np.pi / 2, 2 * n + 1):
        x = 3 * grueso * (1 + np.cos(t))
        z = h * np.sin(t)
        pts.append((x, z))

    # Bottom corner
    pts.append((largo - cola, -h))

    return np.array(pts)


def prisma(p, y0, y1):
    p = np.asarray(p, dtype=float)
    n = len(p)

    # Vertices: first n at y0, next n at y1
    v = np.empty((2 * n, 3))
    v[:n, 0] = p[:, 0]
    v[:n, 1] = y0
    v[:n, 2] = p[:, 1]
    v[n:, 0] = p[:, 0]
    v[n:, 1] = y1
    v[n:, 2] = p[:, 1]

    faces = []

    # Cap at y0 (normal should point in -y direction)
    for i in range(1, n - 1):
        faces.append([0, i, i + 1])

    # Cap at y1 (normal should point in +y direction)
    for i in range(1, n - 1):
        faces.append([n, n + i + 1, n + i])

    # Side faces
    side_start = len(faces)
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, n + i, j])
        faces.append([j, n + i, n + j])

    # Check volume sign for sides and flip if necessary
    vol = 0.0
    for fi in range(side_start, len(faces)):
        tri = faces[fi]
        v0 = v[tri[0]]
        v1 = v[tri[1]]
        v2 = v[tri[2]]
        vol += np.dot(v0, np.cross(v1, v2))
    vol /= 6.0

    if vol < 0:
        for fi in range(side_start, len(faces)):
            faces[fi][0], faces[fi][1] = faces[fi][1], faces[fi][0]

    return v, np.array(faces, dtype=int)
