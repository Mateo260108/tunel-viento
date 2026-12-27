"""La capa limite marchando de celda de pared en celda de pared, contra soluciones conocidas."""
import numpy as np, pytest, warp as wp
from fina import avanza_capa
A = lambda x, t: wp.array(x, dtype=t, device="cpu")


def pared(gira, n=(90, 1, 90)):
    """pared plana inclinada que pasa por el centro, aire por encima. s: distancia a lo largo de ella"""
    g = np.radians(gira); t, m = np.array([np.cos(g), 0, np.sin(g)]), np.array([-np.sin(g), 0, np.cos(g)]); I = np.stack(np.meshgrid(*map(np.arange, n), indexing="ij"), -1).astype(float); d = (I - np.array([45.0, 0, 45.3])) @ m
    bid = np.full(n, -1, np.int32); bid[d <= 0] = -2; w = (d > 0) & (d < 1.0); L = np.argwhere(w); bid[w] = np.arange(len(L)); return t, bid, L.astype(np.int32), np.c_[np.tile(m, (len(L), 1)), d[w]], (L - np.array([45.0, 0, 45.3])) @ t


def marcha(L, N, bid, S, nu, k=200, e0=(0.02, 2.36, 0, 0), ncrit=1e9, per=1):
    Q = np.full((len(L), 19), -1.0); Q[:, 0] = np.random.default_rng(1).uniform(0.5, 1.4, len(L)); E = A(np.tile(np.float32(e0), (len(L), 1)), wp.vec4); F = wp.zeros(len(L), dtype=wp.vec4, device="cpu"); a = [A(L, wp.vec3i), A(N, wp.vec4), A(Q, float), A(bid, wp.int32), A(np.c_[S, np.zeros(len(L))], wp.vec4)]
    for _ in range(k): wp.launch(avanza_capa, dim=len(L), inputs=[*a, E, nu, per, 1.5, 0.8, ncrit, F], device="cpu"); E, F = F, E
    return E.numpy()


@pytest.mark.parametrize("gira", [0, 15, 45, 80])
def test_placa_laminar(gira):
    t, bid, L, N, s = pared(gira); s = s - s.min(); nu = 2e-5; E = marcha(L, N, bid, np.tile(0.1 * t, (len(L), 1)), nu); k = (s > 25) & (s < s.max() - 4); assert E[k, 0] == pytest.approx(0.664 * np.sqrt(nu * s[k] / 0.1), rel=0.06) and E[k, 1] == pytest.approx(np.full(k.sum(), 2.591), abs=0.03) and (E[k, 3] == 0).all()
    borde = E[s < 0.3, 0]; assert borde == pytest.approx(np.full(len(borde), np.sqrt(0.075 * nu * 1.5 / 0.1)), rel=1e-3)


@pytest.mark.parametrize("gira", [0, 30])
def test_remanso_reparte_a_los_dos_lados(gira):
    t, bid, L, N, s = pared(gira); s0 = 3.4; nu = 2e-5; k0 = 0.003; E = marcha(L, N, bid, (k0 * (s - s0))[:, None] * t, nu); k = (np.abs(s - s0) > 6) & (np.abs(s) < 36); assert E[k, 0] == pytest.approx(np.full(k.sum(), np.sqrt(0.0854 * nu / k0)), rel=0.08) and np.isfinite(E).all()


def test_transicion_y_nada_vuelve_atras():
    t, bid, L, N, s = pared(10); S = np.tile(0.1 * t, (len(L), 1)); E = marcha(L, N, bid, S, 2e-5, e0=(0.05, 2.61, 0, 0), ncrit=0.0); assert (E[s > s.min() + 4, 3] == 1).all() and ((E[s > s.min() + 12, 1] < 1.9) & (E[s > s.min() + 12, 1] >= 1.2)).all()
    F = marcha(L, N, bid, S, 2e-5, ncrit=1e9); G = marcha(L, N, bid, np.where((s < 10)[:, None], S, 0.06 * t), 2e-5, ncrit=1e9); assert G[s < 9, 0] == pytest.approx(F[s < 9, 0], rel=1e-5)      # lo que pasa aguas abajo no se nota aguas arriba


def test_aire_parado_no_cambia_y_a_lo_ancho_igual():
    t, bid, L, N, s = pared(0); S = np.tile(0.1 * t, (len(L), 1)); S[s > 20] = 0; E = marcha(L, N, bid, S, 2e-5, e0=(0.3, 2.0, 1.0, 1.0)); assert E[s > 20] == pytest.approx(np.tile([0.3, 2.0, 1.0, 1.0], ((s > 20).sum(), 1)))
    a = marcha(L, N, bid, np.tile(0.1 * t, (len(L), 1)), 2e-5)
    t, bid, L, N, s3 = pared(0, (90, 5, 90)); b = marcha(L, N, bid, np.tile(0.1 * t, (len(L), 1)), 2e-5, k=150); y2 = L[:, 1] == 2; o = np.argsort(L[y2, 0]); assert b[y2][o, 0] == pytest.approx(a[np.argsort(s), 0], rel=0.06)
