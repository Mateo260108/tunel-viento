"""Velocidad fuera de la capa limite, sacada de la presion media de la pared."""
import numpy as np, pytest, warp as wp
from borde import presion_pared, velocidad_borde
from test_fina import pared
A = lambda x, t: wp.array(x, dtype=t, device="cpu"); U = 0.1


def borde(L, N, bid, P, t, sigma=2.0, m=0.05, Q0=None, per=1):
    Q = np.full((len(L), 19), -1.0); Q[:, 0] = np.random.default_rng(1).uniform(0.5, 1.4, len(L)) if Q0 is None else Q0; V = wp.zeros(len(L), dtype=wp.vec4, device="cpu"); S = np.c_[np.tile(m * np.asarray(t, float), (len(L), 1)), np.full(len(L), 7.0)]
    wp.launch(velocidad_borde, dim=len(L), inputs=[A(L, wp.vec3i), A(N, wp.vec4), A(Q, float), A(bid, wp.int32), A(P, float), A(S, wp.vec4), U, per, int(np.ceil(2 * sigma)), sigma, V], device="cpu"); return V.numpy()


@pytest.mark.parametrize("gira", [0, 20, 45, 80])
def test_presion_constante_es_exacta(gira):
    t, bid, L, N, s = pared(gira)
    for v in (0.0, 0.06, 0.1, 0.15):
        V = borde(L, N, bid, np.full(len(L), np.exp(1.5 * (U ** 2 - v ** 2)) - 1), t); assert V[:, :3] == pytest.approx(np.tile(v * t, (len(L), 1)), abs=2e-4 if v == 0 else 2e-5) and (V[:, 3] == 7).all()
    assert (borde(L, N, bid, np.zeros(len(L)), t, m=0.0)[:, :3] == 0).all()


def test_no_borra_un_cambio_suave_y_si_el_ruido():
    t, bid, L, N, s = pared(17); v = 0.14 - 2e-4 * s; P = np.exp(1.5 * (U ** 2 - v ** 2)) - 1; k = np.abs(s) < 35; V = np.linalg.norm(borde(L, N, bid, P, t)[:, :3], axis=1); assert V[k] == pytest.approx(v[k], rel=4e-3)
    r = 1 + 0.03 * np.random.default_rng(2).standard_normal(len(L)); P = np.exp(1.5 * (U ** 2 - (v * r) ** 2)) - 1; V = np.linalg.norm(borde(L, N, bid, P, t)[:, :3], axis=1); assert (V[k] / v[k] - 1).std() < 0.016


def test_media_en_el_tiempo_apaga_una_onda_que_viaja():
    n = 64; L = np.c_[np.arange(n), 0 * np.arange(n), 0 * np.arange(n)].astype(np.int32); P = wp.zeros(n, dtype=float, device="cpu"); a = [A(L, wp.vec3i), A(np.tile([0, 0, 1, 0.5], (n, 1)), wp.vec4), A(np.arange(3 * n, dtype=np.int32).reshape(n, 1, 3) % 3 * 0 - 1, wp.int32)]
    for k in range(3000):
        g = np.zeros((19, n, 1, 3), np.float32); g[0] = (0.01 + 0.01 * np.sin(2 * np.pi * (np.arange(n) - 0.12 * k) / 8))[:, None, None]; wp.launch(presion_pared, dim=n, inputs=[*a, A(g, float), 1.6, 1, 1 / 400, P], device="cpu")
    assert P.numpy() == pytest.approx(np.full(n, 0.01), rel=0.05)


@pytest.mark.parametrize("gira", [0, 17, 45, 80])
def test_lee_siempre_a_la_misma_distancia(gira):
    """presion que cambia al alejarse de la pared, como en una curva: todas las celdas tienen que leer lo mismo"""
    t, bid, L, N, s = pared(gira); m = np.array([-t[2], 0, t[0]]); d = (np.stack(np.meshgrid(*map(np.arange, bid.shape), indexing="ij"), -1) - np.array([45.0, 0, 45.3])) @ m; g = np.zeros((19, *bid.shape), np.float32); g[3] = 1e-3 * d; P = wp.zeros(len(L), dtype=float, device="cpu")
    wp.launch(presion_pared, dim=len(L), inputs=[A(L, wp.vec3i), A(N, wp.vec4), A(bid, wp.int32), A(g, float), 1.6, 1, 1.0, P], device="cpu"); k = np.abs(s) < 40; assert P.numpy()[k] == pytest.approx(np.full(k.sum(), 1.6e-3), abs=1e-4)


@pytest.mark.parametrize("per", [0, 1])
def test_en_3d_una_banda_de_presion_no_se_mezcla_con_la_de_lado(per):
    """pared inclinada con envergadura: exacta con presion constante, tambien en los bordes, y un cambio suave a lo ancho se conserva"""
    t, bid, L, N, s = pared(25, (60, 24, 60)); V = borde(L, N, bid, np.full(len(L), np.exp(1.5 * (U ** 2 - 0.12 ** 2)) - 1), t, per=per); assert V[:, :3] == pytest.approx(np.tile(0.12 * t, (len(L), 1)), abs=2e-5)
    v = 0.12 + 0.01 * np.cos(2 * np.pi * L[:, 1] / 24); W = np.linalg.norm(borde(L, N, bid, np.exp(1.5 * (U ** 2 - v ** 2)) - 1, t, per=per)[:, :3], axis=1); k = (L[:, 1] > 4) & (L[:, 1] < 19); assert W[k] == pytest.approx(v[k], abs=2e-3) and np.isfinite(W).all()
