import numpy as np, pytest, warp as wp
from sa import fv1, sa_tasas, u_mas, u_tau

K, S, CB1, CB2 = 0.41, 2 / 3, 0.1355, 0.622
CW1 = CB1 / K ** 2 + (1 + CB2) / S


@wp.kernel
def llama(a: wp.array(dtype=wp.vec4), f: wp.array(dtype=float), t: wp.array(dtype=wp.vec2), up: wp.array(dtype=float), ut: wp.array(dtype=float)):
    i = wp.tid(); q = a[i]
    f[i] = fv1(q[0]); t[i] = sa_tasas(q[0], q[1], q[2], q[3]); up[i] = u_mas(q[0]); ut[i] = u_tau(q[1], q[2], q[3])


def corre(chi, om, d, nu):
    a = np.stack(np.broadcast_arrays(chi, om, d, nu), -1).astype(np.float32).reshape(-1, 4); n = len(a)
    f, up, ut = (wp.zeros(n, dtype=float, device="cpu") for _ in range(3)); t = wp.zeros(n, dtype=wp.vec2, device="cpu")
    wp.launch(llama, dim=n, inputs=[wp.array(a, dtype=wp.vec4, device="cpu"), f, t, up, ut], device="cpu")
    return f.numpy(), t.numpy(), up.numpy(), ut.numpy()


def ref(chi, om, d, nu):
    v1 = chi ** 3 / (chi ** 3 + 7.1 ** 3); v2 = 1 - chi / (1 + chi * v1); kd = (K * d) ** 2; sb = chi * nu * v2 / kd
    st = om + sb if sb >= -0.7 * om else om + om * (0.49 * om + 0.9 * sb) / ((0.9 - 1.4) * om - sb)
    r = min(chi * nu / (st * kd), 10) if st * kd > 0 else 10
    g = r + 0.3 * (r ** 6 - r); fw = g * (65 / (g ** 6 + 64)) ** (1 / 6)
    return CB1 * st, CW1 * fw * nu * chi / d ** 2


def test_fv1():
    c = np.array([0, 0.5, 3, 7.1, 50, 1e4]); assert corre(c, 1, 1, 1)[0] == pytest.approx(c ** 3 / (c ** 3 + 7.1 ** 3), rel=1e-5)


def test_tasas():
    casos = [(c, o, d, n) for c in (0.1, 3, 30, 400) for o in (1e-5, 1e-3, 0.03) for d in (0.4, 3, 40) for n in (1e-6, 6e-5)]
    t = corre(*np.array(casos).T)[1]
    for q, (p, e) in zip(casos, t): assert (p, e) == pytest.approx(ref(*q), rel=2e-3, abs=1e-12), q


def test_sin_torbellino_no_revienta():
    t = corre([0, 3, 3, 1e-6], [0, 0, 0, 1e-12], [1, 1e6, 2, 5], 1e-5)[1]
    assert np.isfinite(t).all() and (t >= 0).all()


def test_capa_logaritmica_en_equilibrio():
    """en la zona logaritmica, produccion + difusion = destruccion"""
    ut, nu, y = 0.005, 1e-6, np.array([5.0, 20, 80]); p, e = corre(K * ut * y / nu, ut / (K * y), y, nu)[1].T
    chi = K * ut * y / nu; dif = (1 + CB2) / S * nu * (K * ut / nu) ** 2
    assert p * chi + dif == pytest.approx(e * chi, rel=0.02)


def test_ley_de_pared():
    """la ley de pared es la integral de du/dy = 1 / (1 + chi fv1) con chi = K y"""
    y = np.concatenate([[0], np.geomspace(1e-3, 2e4, 400001)]); c = K * y; h = 1 / (1 + c * c ** 3 / (c ** 3 + 7.1 ** 3))
    u = np.concatenate([[0], np.cumsum(0.5 * (h[1:] + h[:-1]) * np.diff(y))]); q = np.array([0.1, 1, 3, 8, 12, 30, 100, 1000, 1e4])
    assert corre(q, 1, 1, 1)[2] == pytest.approx(np.interp(q, y, u), rel=3e-3)


def test_u_tau_deshace_la_ley():
    yp = np.array([0.03, 0.5, 2, 6, 11, 20, 60, 300, 2e3, 5e4]); y, nu = 1.6, 7e-5; ut = yp * nu / y; up = corre(yp, 1, 1, 1)[2]
    assert corre(0, up * ut, y, nu)[3] == pytest.approx(ut, rel=2e-3)
    assert corre(0, 0, 1.6, 1e-5)[3][0] == 0
