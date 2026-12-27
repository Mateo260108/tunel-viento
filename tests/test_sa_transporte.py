import numpy as np, pytest, warp as wp
from sa_transporte import transporta


def corre(c, u, nu, pasos=1, bid=None, d=None, per=1, lejos=0.0):
    """u: funcion (x, y, z) -> (ux, uy, uz) o vector; d: distancia a la pared"""
    c = np.asarray(c, np.float32); n = c.shape; I = np.stack(np.meshgrid(*map(np.arange, n), indexing="ij"), -1).astype(float)
    U = np.broadcast_to(np.asarray(u(I) if callable(u) else u, np.float32), (*n, 3)).copy(); B = np.full(n, -1, np.int32) if bid is None else bid.astype(np.int32); D = np.full(n, 1e6, np.float32) if d is None else np.broadcast_to(np.asarray(d, np.float32), n).copy()
    a, b = wp.array(c, dtype=float, device="cpu"), wp.array(c, dtype=float, device="cpu"); U = wp.array(U, dtype=wp.vec3, device="cpu"); B = wp.array(B, dtype=wp.int32, device="cpu"); D = wp.array(D, dtype=float, device="cpu")
    for _ in range(pasos): wp.launch(transporta, dim=n, inputs=[a, b, U, B, D, float(nu), per, float(lejos)], device="cpu"); a, b = b, a
    return a.numpy()


def bulto(n, x0, z0, s=4.0): x, _, z = np.meshgrid(*map(np.arange, n), indexing="ij"); return 1 + 5 * np.exp(-((x - x0) ** 2 + (z - z0) ** 2) / (2 * s * s))


def centro(c, base=1.0): q = c - base; x, _, z = np.meshgrid(*map(np.arange, c.shape), indexing="ij"); return (q * x).sum() / q.sum(), (q * z).sum() / q.sum()


@pytest.mark.parametrize("v", [(0.1, 0, 0.05), (-0.1, 0, 0.05), (0.07, 0, -0.1)])
def test_el_viento_arrastra_sin_deformar(v):
    n = (70, 1, 70); c = bulto(n, 35, 35); f = corre(c, v, 1e-9, 100); X, Z = centro(f)
    assert (X, Z) == pytest.approx((35 + 100 * v[0], 35 + 100 * v[2]), abs=0.3)
    assert f.max() > 5.3 and f.max() <= c.max() + 1e-4 and f.min() >= c.min() - 1e-4      # con primer orden el pico cae a 3,9


def test_periodica_a_lo_ancho():
    y = np.arange(32); c = np.broadcast_to((2 + np.sin(2 * np.pi * y / 32))[None, :, None], (5, 32, 5)); f = corre(c, (0, 0.1, 0), 1e-9, 80)
    assert f[2, :, 2] == pytest.approx(2 + np.sin(2 * np.pi * (y - 8) / 32), abs=0.06)


def test_solo_toca_el_aire():
    n = (9, 1, 9); b = np.full(n, -1); b[3, 0, 3], b[5, 0, 5], b[3, 0, 5], b[5, 0, 3] = -2, -3, -4, 7; c = bulto(n, 4, 4, 2); f = corre(c, (0.1, 0, 0.1), 1e-3, 1, b)
    for i, k in ((3, 3), (5, 5), (3, 5), (5, 3)): assert f[i, 0, k] == np.float32(c[i, 0, k])
    b[4, 0, 6] = -5; assert corre(c, (0.1, 0, 0.1), 1e-3, 1, b)[4, 0, 6] != np.float32(c[4, 0, 6])


def test_una_celda_apagada_no_contamina():
    n = (20, 1, 20); b = np.full(n, -1); b[:, 0, 0] = -2; c = np.full(n, 3.0); c[:, 0, 0] = 1e6; assert corre(c, (0.1, 0, 0.05), 1e-9, 50, b)[:, 0, 1:] == pytest.approx(3, rel=1e-4)


def test_entrada_y_salida():
    n = (12, 1, 6); c = np.full(n, 3.0); c[0] = 9; f = corre(c, (0.1, 0, 0), 1e-9, 400); assert f == pytest.approx(9, rel=1e-3)


def test_mucha_difusion_no_revienta():
    c = 300 * bulto((40, 1, 40), 20, 20, 2); f = corre(c, (0, 0, 0), 0.01, 200); assert np.isfinite(f).all() and f.min() >= 0 and f.max() <= c.max() and np.ptp(f) < np.ptp(c)


def test_capa_logaritmica_quieta():
    """u = (ut / K) ln(z), chi = K ut z / nu es solucion exacta: tiene que quedarse como esta lejos de los bordes"""
    ut, nu, K, n = 0.005, 2e-6, 0.41, (5, 1, 60); z = np.arange(60) + 4.5; c = np.broadcast_to(K * ut * z / nu, n)
    u = lambda I: np.stack([ut / K * np.log(I[..., 2] + 4.5), 0 * I[..., 0], 0 * I[..., 0]], -1); b = np.full(n, -1); b[:, :, 0] = 5; b[:, :, -1] = -3
    f = corre(c, u, nu, 3000, b, z); assert f[2, 0, 1:-1] == pytest.approx(c[2, 0, 1:-1], rel=0.03)


def test_espejo():
    r = np.random.default_rng(1); n = (14, 3, 14); c = r.uniform(1, 9, n); u = lambda I: np.stack([0.05 * np.sin(I[..., 2]), 0.03 * np.cos(I[..., 0]), 0.05 * np.cos(I[..., 0] * 0.7)], -1); d = np.full(n, 5.0)
    f = corre(c, u, 1e-3, 1, None, d); m = lambda I: u(np.stack([I[..., 0], I[..., 1], 13 - I[..., 2]], -1)) * [1, 1, -1]
    assert corre(c[:, :, ::-1], m, 1e-3, 1, None, d)[:, :, ::-1] == pytest.approx(f, rel=1e-4)


@pytest.mark.parametrize("ejes", [(0, 1), (0, 2), (1, 2)])
def test_solo_produce_lo_que_gira(ejes):
    """aire que gira (u = w x r): produce cb1 * 2w; aire que solo se estira (la misma cizalla con el otro signo): nada"""
    a, b = ejes; k = 0.002
    for s, om in ((-1, 2 * k), (1, 0.0)):
        def u(I): U = np.zeros(I.shape); U[..., a] = k * (I[..., b] - 4) * s; U[..., b] = k * (I[..., a] - 4); return U
        assert corre(np.full((9, 9, 9), 3.0), u, 1e-9, 1, per=0)[4, 4, 4] == pytest.approx(3 * (1 + 0.1355 * om), rel=1e-6)


def test_torbellino_bajo_el_punto_de_referencia():
    """con velocidad en linea recta hasta la pared, la produccion es la de la ley logaritmica: crece como lejos / distancia"""
    d = np.arange(9) + 0.5; u = lambda I: np.stack([1e-3 * I[..., 2], 0 * I[..., 0], 0 * I[..., 0]], -1); f = corre(np.full((9, 1, 9), 3.0), u, 1e-12, 1, None, d, lejos=3.0)[4, 0]
    assert f[1:-1] / 3 - 1 == pytest.approx(0.1355 * 1e-3 * np.maximum(1, 3.0 / d[1:-1]), rel=2e-2)
