"""Ley de pared con el esfuerzo y la turbulencia que el tunel mide en el punto de referencia, en vez de suponer que el esfuerzo es el mismo hasta la pared."""
import numpy as np, pytest, warp as wp
from sa import u_mas
from ley_medida import ley_medida, roce_medido
A = lambda x, t: wp.array(np.asarray(x, np.float32), dtype=t, device="cpu"); K = 0.41


@wp.kernel
def pide(e: wp.array2d(dtype=float), r: wp.array(dtype=float)): i = wp.tid(); r[i] = roce_medido(e[i, 0], e[i, 1], e[i, 2], e[i, 3], e[i, 4], e[i, 5])
@wp.kernel
def um(y: wp.array(dtype=float), r: wp.array(dtype=float)): r[wp.tid()] = u_mas(y[wp.tid()])


def roce(*filas): r = wp.zeros(len(filas), dtype=float, device="cpu"); wp.launch(pide, dim=len(filas), inputs=[A(filas, float), r], device="cpu"); return r.numpy()
def mas(y): r = wp.zeros(len(y), dtype=float, device="cpu"); wp.launch(um, dim=len(y), inputs=[A(y, float), r], device="cpu"); return r.numpy()


def exacta(tw, cr, tm, ym, yr, nu):
    """la velocidad en yr con ese roce, integrada con 20000 puntos"""
    y = np.r_[0, np.geomspace(1e-6, 1, 20000)] * yr; t = tw + (tm - tw) * y / ym; x = K * y * np.sqrt(np.abs(t)) / nu; x *= 1 - (1 - min(cr / x[-1], 1.5)) * y / yr; g = t / (nu * (1 + x ** 4 / (x ** 3 + 7.1 ** 3))); return float((0.5 * (g[1:] + g[:-1]) * np.diff(y)).sum())


def test_con_esfuerzo_constante_es_la_ley_de_siempre():
    ut, nu = 0.005, 3e-5; yr = np.array([0.4, 1.6, 5.0]); yp = yr * ut / nu; r = roce(*[(ut * u, K * p, ut ** 2, y + 0.5, y, nu) for u, p, y in zip(mas(yp), yp, yr)]); assert np.sqrt(r) == pytest.approx([ut] * 3, rel=0.01)


def test_recupera_el_roce_con_que_se_hizo_el_perfil():
    casos = [(2e-5, 40.0, 5e-5, 2.1, 1.6, 3e-5), (5e-6, 60.0, 6e-5, 2.1, 1.6, 3e-5), (3e-5, 12.0, 1.5e-5, 2.1, 1.6, 3e-5), (4e-5, 150.0, 4e-5, 2.1, 1.6, 1e-5)]
    assert roce(*[(exacta(*c), *c[1:]) for c in casos]) == pytest.approx([c[0] for c in casos], rel=0.04)


def test_capa_con_subida_de_presion_resuelta_fina():
    # u y chi a 1,6 y 2,6 celdas de 1/480 de cuerda en una capa resuelta con celdas de 4e-6 (presion de la cara de arriba del 4412 a 4 grados, x/c de 0,6 a 0,85); a la derecha, su roce. La ley de siempre da de un 15 a un 33 % de mas
    nu = 4.8e-5; filas = [(0.06813, 41.74, 0.07649, 51.13, 1.3962e-05), (0.05931, 43.34, 0.06677, 56.43, 1.0753e-05), (0.04879, 44.07, 0.05535, 60.69, 7.2714e-06), (0.04206, 43.90, 0.04822, 62.16, 5.1785e-06)]
    nt = lambda c: nu * (1 + c ** 4 / (c ** 3 + 7.1 ** 3)); r = roce(*[(u, c, nt(0.5 * (c + c2)) * (u2 - u), 2.1, 1.6, nu) for u, c, u2, c2, _ in filas]); assert r == pytest.approx([f[4] for f in filas], rel=0.1)


def test_orden_y_casos_limite():
    r = roce(*[(u, 40.0, 4e-5, 2.1, 1.6, 3e-5) for u in np.linspace(0.05, 0.15, 20)]); assert np.isfinite(r).all() and (np.diff(r) >= 0).all() and r[-1] > r[0]
    r = roce(*[(0.09, 40.0, t, 2.1, 1.6, 3e-5) for t in np.linspace(0, 1e-4, 20)]); assert (np.diff(r) <= 1e-9).all() and r[0] > r[-1] >= 0
    r = roce((0.0, 10.0, 1e-5, 2.1, 1.6, 3e-5), (0.02, 200.0, 1e-4, 2.1, 1.6, 3e-5), (0.09, 0.0, 0.0, 2.1, 1.6, 3e-5)); assert r[0] == 0 and 0 <= r[1] < 1e-7 and np.isfinite(r[2]) and r[2] > 0      # sin aire; a punto de despegarse; sin turbulencia


def test_nucleo():
    m, nu, l = 0.1, 3e-5, 1.6; c = 0.5 * (40 + 50); nt = nu * (1 + c ** 4 / (c ** 3 + 7.1 ** 3)); e = np.array([0.6, 0.0, 0.8]); S = [[*(m * e), 40.0], [0, 0, 0, 40.0], [*(m * e), 40.0]]; S2 = [[*(1.1 * m * e), 50.0], [0, 0, 0.1, 50.0], [*(1.1 * m * e + [0, 0.05, 0]), 50.0]]
    r = A([9.0] * 3, float); wp.launch(ley_medida, dim=3, inputs=[A(S, wp.vec4), A(S2, wp.vec4), l, nu, r], device="cpu"); r = r.numpy(); assert r[1] == 0 and r[0] == pytest.approx(np.sqrt(roce((m, 40.0, nt * 0.1 * m, l + 0.5, l, nu))[0]), rel=1e-3) and r[2] == pytest.approx(r[0], rel=1e-4)
