"""Cuanto desliza la pared y con que roce, segun lo que ocupa la capa limite en la celda."""
import numpy as np, pytest, warp as wp
from reparte import reparte, roce_fino
from cierres import tur_cf
A = lambda x, t: wp.array(np.asarray(x, np.float32), dtype=t, device="cpu"); H0 = 1.6; NU = 3e-5


@wp.kernel
def rf(e: wp.array(dtype=wp.vec4), m: float, nu: float, r: wp.array2d(dtype=float)): i = wp.tid(); r[i, 0] = roce_fino(e[i][0], e[i][1], e[i][3], m, nu); r[i, 1] = 0.5 * tur_cf(e[i][1], m * e[i][0] / nu) * m * m


def pide(E, chi=50.0, ut=0.005, m=0.12, d=0.5, fina=1):
    E = np.atleast_2d(E); n = len(E); G = wp.zeros(n, dtype=wp.vec4, device="cpu"); r = A(np.full(n, ut), float); wp.launch(reparte, dim=n, inputs=[A(np.tile([m, 0, 0, chi], (n, 1)), wp.vec4), A(np.tile([m, 0, 0, chi], (n, 1)), wp.vec4), A(np.tile([0, 0, 1, d], (n, 1)), wp.vec4), A(E, wp.vec4), r, NU, H0, fina, G], device="cpu"); return G.numpy(), r.numpy()


def test_sin_capa_fina_queda_la_ley_4():
    G, r = pide([[0.1, 1.4, 0, 1]], fina=0); f = 50 ** 3 / (50 ** 3 + 7.1 ** 3); assert G[0] == pytest.approx([min(1 / H0, 0.005 ** 2 / (NU * (1 + 50 * f) * 0.12)), NU * 50 * f, 0, 0.41 * 0.005 * 0.5 / NU], rel=1e-4) and r[0] == pytest.approx(0.005)
    g, r = pide([[5.0, 1.4, 0, 1]]); assert g[0] == pytest.approx(G[0], rel=1e-4) and r[0] == pytest.approx(0.005, rel=1e-4)       # capa turbulenta que llena la celda: lo mismo
    G, r = pide([[0.1, 1.4, 0, 1]], m=0.0); assert (G == 0).all() and r[0] == 0


def test_roce_de_la_capa_fina():
    r = wp.zeros((4, 2), dtype=float, device="cpu"); wp.launch(rf, dim=4, inputs=[A([[0.1, 2.568, 0, 0], [0.1, 2.216, 0, 0], [0.1, 5.6, 0, 0], [0.1, 1.4, 9, 1]], wp.vec4), 0.12, NU, r], device="cpu"); r = r.numpy()
    assert r[0, 0] == pytest.approx(NU * 0.2205 * 0.12 / 0.1, rel=0.01) and r[1, 0] == pytest.approx(NU * 0.360 * 0.12 / 0.1, rel=0.04) and r[2, 0] == 0 and r[3, 0] == pytest.approx(r[3, 1], rel=1e-6)


def test_capa_mucho_mas_fina_que_la_celda():
    G, r = pide([[0.02, 1.4, 9, 1], [0.02, 2.61, 0, 0]]); assert (G[:, 0] == 0).all() and (G[:, 1] == 0).all() and G[:, 2] == pytest.approx(r ** 2, rel=1e-4) and G[1, 3] == 0
    de = 0.02 * (3.15 + 1.72 / 0.4 + 1.4); assert G[0, 3] == pytest.approx(0.41 * r[0] * 0.25 * de / NU, rel=1e-4) and G[0, 2] > 1.2 * G[1, 2] > 0


def test_pasa_de_una_a_otra_sin_saltos():
    th = np.linspace(0.01, 0.6, 600); E = np.c_[th, 0 * th + 1.4, 0 * th + 9, 0 * th + 1]; G, r = pide(E); assert np.isfinite(G).all() and np.abs(np.diff(G[:, 0])).max() < 0.02 and np.abs(np.diff(r)).max() < 0.05 * r.max() and G[-1, 2] == 0 and G[0, 1] == 0
    G, r = pide(np.c_[th, 0 * th + 2.61, 0 * th, 0 * th]); assert G[-1, 0] == pytest.approx(1 / H0) and r[-1] ** 2 == pytest.approx(NU * 0.12 / H0, rel=1e-3) and (G[:, 1] == 0).all() and (G[:, 0] <= 1 / H0 + 1e-6).all()


def test_al_despegarse_deja_su_hueco_poco_a_poco():
    H = np.linspace(3.0, 9.0, 200); G, r = pide(np.c_[0 * H + 0.02, H, 0 * H, 0 * H]); assert (G[H <= 4.3, 0] == 0).all() and G[-1, 0] == pytest.approx(2 * 0.02 * 9 / H0 ** 2, rel=1e-4) and (np.diff(G[:, 0]) >= 0).all() and np.diff(G[:, 0]).max() < 0.01


def test_despegada_en_laminar_no_desliza():
    G, r = pide([[0.05, 30.0, 3, 0]]); assert G[0, 0] == pytest.approx(1 / H0, rel=1e-4) and G[0, 3] == 0 and G[0, 2] == 0
