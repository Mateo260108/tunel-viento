"""Lectura del punto de referencia de la pared y su suavizado a lo largo de ella."""
import numpy as np, pytest, warp as wp
from pared import lee_pared, suaviza_pared
from sa import u_tau
A = lambda x, t: wp.array(x, dtype=t, device="cpu")


def pared(gira, n=(40, 1, 40), dos=False, alto=20.3):
    """pared plana inclinada; aire por encima (y, con dos=True, otra pared mirando hacia abajo justo debajo)"""
    g = np.radians(gira); t, m = np.array([np.cos(g), 0, np.sin(g)]), np.array([-np.sin(g), 0, np.cos(g)]); I = np.stack(np.meshgrid(*map(np.arange, n), indexing="ij"), -1).astype(float)
    d = (I - np.array([20.0, 0, alto])) @ m; bid = np.full(n, -1, np.int32); bid[d <= 0] = -2; w = (d > 0) & (d < 1.0)
    if dos: w |= (d > -2.0) & (d <= -1.0); bid[d <= -1.0] = -1
    L = np.argwhere(w); s = np.sign(d[w]); bid[w] = np.arange(len(L)); N = np.c_[s[:, None] * m, np.where(s > 0, d[w], -1.0 - d[w])]
    return t, m, I, d, bid, L.astype(np.int32), N


def lee(L, N, u, chi, bid, lejos=1.6, per=1):
    W = wp.zeros(len(L), dtype=wp.vec4, device="cpu"); wp.launch(lee_pared, dim=len(L), inputs=[A(L, wp.vec3i), A(N, wp.vec4), A(u, wp.vec3), A(chi, float), A(bid, wp.int32), lejos, per, W], device="cpu"); return W.numpy()


def suaviza(L, N, Q, bid, W, per=1, radio=3, sigma=1.6, lejos=1.6, nu=5e-6):
    S = wp.zeros(len(L), dtype=wp.vec4, device="cpu"); r = wp.zeros(len(L), dtype=float, device="cpu"); q = np.full((len(L), 19), -1.0); q[:, 0] = Q
    wp.launch(suaviza_pared, dim=len(L), inputs=[A(L, wp.vec3i), A(N, wp.vec4), A(q, float), A(bid, wp.int32), A(W, wp.vec4), per, radio, sigma, lejos, nu, S, r], device="cpu"); return S.numpy(), r.numpy()


@pytest.mark.parametrize("gira", [0, 15, 30, 45, 80])
def test_lee_exacto_un_perfil_recto(gira):
    t, m, I, d, bid, L, N = pared(gira); u = (0.05 + 0.004 * d)[..., None] * t + 0.02 * m; chi = 40 + 9 * d; u[bid == -2] = 7.0; chi[bid == -2] = 1e4
    dentro = (L[:, [0, 2]] > 3).all(1) & (L[:, [0, 2]] < 36).all(1); x0 = (L + (1.6 - N[:, 3:]) * N[:, :3])[:, [0, 2]]; i = np.floor(x0).astype(int); libre = dentro & np.all([bid[np.clip(i[:, 0] + a, 0, 39), 0, np.clip(i[:, 1] + b, 0, 39)] != -2 for a in (0, 1) for b in (0, 1)], axis=0)
    W = lee(L, N, u, chi, bid); assert libre.sum() > 5
    assert W[libre, :3] == pytest.approx(np.tile((0.05 + 0.004 * 1.6) * t, (libre.sum(), 1)), abs=2e-6)      # sin la parte normal
    assert W[libre, 3] == pytest.approx(40 + 9 * 1.6, rel=1e-4)
    assert (np.abs(W[dentro, :3]) < 0.2).all()                                                              # nunca lee del solido


def test_la_velocidad_constante_no_cambia():
    t, m, I, d, bid, L, N = pared(20); W = np.c_[np.tile(0.06 * t, (len(L), 1)), np.full(len(L), 33.0)]; S, r = suaviza(L, N, np.random.default_rng(0).uniform(0.1, 1, len(L)), bid, W)
    assert S == pytest.approx(W, rel=1e-5)
    k = wp.zeros(1, dtype=float, device="cpu"); wp.launch(uno, dim=1, inputs=[0.06, 1.6, 5e-6, k], device="cpu"); assert r == pytest.approx(np.full(len(L), k.numpy()[0]), rel=1e-4)


@wp.kernel
def uno(m: float, y: float, nu: float, r: wp.array(dtype=float)): r[0] = u_tau(m, y, nu)


def test_borra_el_dibujo_de_la_escalera():
    t, m, I, d, bid, L, N = pared(15); s = L @ t; W = np.c_[(0.06 * (1 + 0.02 * np.cos(2 * np.pi * s / 3.73)))[:, None] * t, 30 + 5 * np.cos(2 * np.pi * s / 3.73)]; S, _ = suaviza(L, N, np.ones(len(L)), bid, W); k = (s > 8) & (s < 32)
    v = S[:, :3] @ t; assert np.ptp(v[k]) < 0.15 * np.ptp((W[:, :3] @ t)[k]) and np.ptp(S[k, 3]) < 1.5
    lento = np.c_[(0.06 * (1 + 0.002 * s))[:, None] * t, np.full(len(L), 30.0)]; S, _ = suaviza(L, N, np.ones(len(L)), bid, lento); assert (S[:, :3] @ t)[k] == pytest.approx((lento[:, :3] @ t)[k], rel=2e-3)      # lo que cambia despacio, se queda


def test_no_mezcla_las_dos_caras_y_pesa_por_superficie():
    t, m, I, d, bid, L, N = pared(0, dos=True); arriba = N[:, 2] > 0; assert arriba.any() and (~arriba).any()
    W = np.zeros((len(L), 4)); W[arriba, 0] = 0.05; W[~arriba, 0] = 0.01; S, _ = suaviza(L, N, np.ones(len(L)), bid, W); assert S[arriba, 0] == pytest.approx(np.full(arriba.sum(), 0.05), rel=1e-5) and S[~arriba, 0] == pytest.approx(np.full((~arriba).sum(), 0.01), rel=1e-5)
    par = L[:, 0] % 2 == 0; W[:, 0] = np.where(par, 0.05, 0.01); S, _ = suaviza(L, N, np.where(par, 1.0, 0.0), bid, W); k = (L[:, 0] > 4) & (L[:, 0] < 35); assert S[k, 0] == pytest.approx(np.full(k.sum(), 0.05), rel=1e-4)


def test_da_la_vuelta_a_lo_ancho():
    t, m, I, d, bid, L, N = pared(0, (12, 8, 40)); y = L[:, 1]; W = np.zeros((len(L), 4)); W[y == 0, 0] = 0.05; S, _ = suaviza(L, N, np.ones(len(L)), bid, W); T, _ = suaviza(L, N, np.ones(len(L)), bid, W, per=0)
    v = lambda S, j: S[y == j, 0].mean(); assert v(S, 7) == pytest.approx(v(S, 1), rel=1e-4) and v(S, 7) > 0.005 and v(T, 7) == 0
    u = np.zeros((12, 8, 40, 3)); u[..., 0] = np.cos(2 * np.pi * I[..., 1] / 8); N[:, :3] = np.array([0, -0.6, 0.8]); W = lee(L, N, u, np.ones(u.shape[:3]), bid); k = y == 0; q = -0.6 * (1.6 - N[k, 3]); a = np.floor(q); f = q - a      # la referencia cae al otro lado del borde
    assert W[k, 0] == pytest.approx((1 - f) * np.cos(2 * np.pi * a / 8) + f * np.cos(2 * np.pi * (a + 1) / 8), abs=1e-5)


def test_sin_aire_alrededor_da_cero():
    n = (6, 1, 6); bid = np.full(n, -2, np.int32); bid[3, 0, 3] = 0; W = lee(np.array([[3, 0, 3]], np.int32), np.array([[0, 0, 1.0, 0.5]]), np.ones((*n, 3)), np.ones(n), bid, lejos=2.5); assert (W == 0).all()
