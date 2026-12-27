"""Pasar el aire de una malla a otra."""
import numpy as np, pytest
from cascada import interpola


def capa(o, dx, n, f, vale=None):
    I = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing="ij"), -1) * dx + np.array(o, float); return dict(o=np.array(o, float), dx=float(dx), vale=np.ones(n, bool) if vale is None else vale, campo=f(I))


recta = lambda I: np.stack([2 + 0.3 * I[..., 0] - 0.1 * I[..., 2], 5 - I[..., 2]], -1)


def test_exacto_con_un_campo_recto():
    C = [capa((-50, 0, -50), 4, (30, 1, 30), recta), capa((-10, -1.5, -10), 1, (25, 4, 25), recta)]; P = np.random.default_rng(0).uniform([-45, -8, -45], [60, 8, 60], (500, 3)); c = P[:, [0, 2]]; orla = ((c > -11) & (c < 15)).all(1) & ~((c > -10) & (c < 14)).all(1)      # a menos de una celda por fuera de la fina se lee por un solo lado: ahi no es exacta
    r = interpola(C, P); assert orla.sum() < 60 and r[~orla] == pytest.approx(recta(P)[~orla], abs=1e-9) and r[orla] == pytest.approx(recta(P)[orla], abs=0.31)


def test_manda_la_fina_y_no_lee_lo_que_no_vale():
    g = capa((0, 0, 0), 4, (10, 1, 10), lambda I: 0 * I[..., :1] + 1); v = np.ones((10, 1, 10), bool); v[:5] = False; f = capa((10, 0, 10), 1, (10, 1, 10), lambda I: 0 * I[..., :1] + 7, v); f["campo"][~v] = np.nan; antes = f["campo"].copy()
    r = interpola([g, f], np.array([[17.0, 0, 14], [12.0, 0, 14], [14.7, 0, 14], [14.3, 0, 14], [30, 0, 30]])); assert r[:, 0] == pytest.approx([7, 1, 7, 1, 1]) and np.array_equal(antes, f["campo"], equal_nan=True)


def test_da_la_vuelta_a_lo_ancho():
    c = capa((0, 0, 0), 1, (4, 4, 4), lambda I: I[..., 1:2]); r = interpola([c], np.array([[1.0, 3.5, 1.0], [1.0, -0.25, 1.0]])); assert r[:, 0] == pytest.approx([1.5, 0.75])
    r = interpola([c], np.array([[1.0, 3.5, 1.0], [1.0, -2.0, 1.0]]), periodico=False); assert r[:, 0] == pytest.approx([3, 0])


def test_fuera_de_todo_siempre_da_un_numero():
    v = np.ones((5, 1, 5), bool); v[4] = False; c = capa((0, 0, 0), 1, (5, 1, 5), lambda I: I[..., :1], v); c["campo"][~v] = np.nan; r = interpola([c], np.array([[-20.0, 0, 2], [20.0, 0, 2], [3.4, 0, 2], [3.6, 0, 2]])); assert r[0, 0] == pytest.approx(0) and r[1, 0] == pytest.approx(1.5) and r[2, 0] == pytest.approx(3) and np.isfinite(r).all()


def test_rapido():
    import time
    c = [capa((0, 0, 0), 1, (200, 1, 200), recta)] * 6; P = np.random.default_rng(0).uniform(0, 199, (200000, 3)); t = time.time(); interpola(c, P); assert time.time() - t < 10
