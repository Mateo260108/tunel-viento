import numpy as np


def interpola(capas, P, periodico=True):
    P = np.asarray(P, dtype=np.float64)
    m = P.shape[0]
    k = capas[0]["campo"].shape[-1]

    result = np.full((m, k), np.nan, dtype=np.float64)
    has_result = np.zeros(m, dtype=bool)

    for gi in range(len(capas)):
        g = capas[gi]
        o = np.asarray(g["o"], dtype=np.float64)
        dx = float(g["dx"])
        vale = np.asarray(g["vale"])
        campo = np.asarray(g["campo"], dtype=np.float64)
        nx, ny, nz = vale.shape

        q = (P - o) / dx
        i0 = np.floor(q).astype(np.int64)
        t = q - i0

        W = np.zeros(m, dtype=np.float64)
        val = np.zeros((m, k), dtype=np.float64)

        for a in range(2):
            cx = i0[:, 0] + a
            vx = (cx >= 0) & (cx < nx)
            wx = np.where(vx, t[:, 0] if a == 1 else 1.0 - t[:, 0], 0.0)

            for b in range(2):
                cy = i0[:, 1] + b
                if periodico:
                    wy = t[:, 1] if b == 1 else 1.0 - t[:, 1]
                    cy_w = cy % ny
                else:
                    wy = t[:, 1] if b == 1 else 1.0 - t[:, 1]
                    cy_w = np.clip(cy, 0, ny - 1)

                for c in range(2):
                    cz = i0[:, 2] + c
                    vz = (cz >= 0) & (cz < nz)
                    wz = t[:, 2] if c == 1 else 1.0 - t[:, 2]

                    w = wx * wy * wz
                    valid = vx & vz; valid[valid] = vale[cx[valid], cy_w[valid], cz[valid]]   # solo se mira dentro de la malla
                    w = np.where(valid, w, 0.0)

                    idx = (valid & (w > 0)).nonzero()[0]
                    if len(idx) > 0:
                        cells = campo[cx[idx], cy_w[idx], cz[idx], :]
                        val[idx] += w[idx, None] * cells
                        W[idx] += w[idx]

        strong = W > 0.5
        fill = (~has_result) & (W > 1e-6) & (W <= 0.5)
        safe_W = np.maximum(W, 1e-6)

        result[strong] = val[strong] / safe_W[strong, None]
        has_result |= strong
        result[fill] = val[fill] / safe_W[fill, None]
        has_result |= fill

    # Fallback: nearest valid cell of the coarsest grid
    no_result = ~has_result
    if np.any(no_result):
        g0 = capas[0]
        o0 = np.asarray(g0["o"], dtype=np.float64)
        dx0 = float(g0["dx"])
        vale0 = np.asarray(g0["vale"])
        campo0 = np.asarray(g0["campo"], dtype=np.float64)
        nx0, ny0, nz0 = vale0.shape

        q0 = (P[no_result] - o0) / dx0
        nearest = np.round(q0).astype(np.int64)
        ncx = np.clip(nearest[:, 0], 0, nx0 - 1)
        ncy = np.clip(nearest[:, 1], 0, ny0 - 1)
        ncz = np.clip(nearest[:, 2], 0, nz0 - 1)

        valid_cells = vale0[ncx, ncy, ncz]
        fallback_vals = campo0[ncx, ncy, ncz, :]

        still_missing = ~valid_cells
        if np.any(still_missing):
            global_mean = campo0[vale0].mean(axis=0)
            fallback_vals[still_missing] = global_mean

        result[no_result] = fallback_vals

    return result
