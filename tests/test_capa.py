import numpy as np, pytest
from banco.capa import cf_ks, integra, placa, prisma


def test_ks():
    """valores de la formula de Karman y Schoenherr"""
    assert cf_ks(1000) == pytest.approx(1 / (17.08 * 9 + 25.11 * 3 + 6.012)) and cf_ks(np.array([1e3, 1e4])).shape == (2,) and cf_ks(1e4) == pytest.approx(0.002634, rel=2e-3)


def test_integra_septimo():
    """perfil u = (y/d)^(1/7): desplazamiento d/8, cantidad de movimiento 7d/72, forma 9/7"""
    y = np.linspace(0, 2, 4001)[1:]; u = np.minimum(y, 1) ** (1 / 7) * 0.1; r = integra(y, u)
    assert r["ue"] == pytest.approx(0.1) and r["delta_ast"] == pytest.approx(1 / 8, rel=0.01) and r["theta"] == pytest.approx(7 / 72, rel=0.01) and r["H"] == pytest.approx(9 / 7, rel=0.01)
    assert r["delta99"] == pytest.approx(0.99 ** 7, rel=0.01)


def test_integra_con_pocos_puntos():
    """con celdas gruesas lo que hay entre la pared y el primer punto cuenta: rectangulo con la velocidad del primer punto"""
    y = np.array([0.5, 1.5, 2.5, 3.5]); u = np.array([0.5, 0.8, 1.0, 1.0]); r = integra(y, u)
    assert r["delta_ast"] == pytest.approx(0.5 * 0.5 + 0.35 + 0.1) and r["theta"] == pytest.approx(0.25 * 0.5 + 0.5 * (0.25 + 0.16) + 0.5 * 0.16)


def area(p): x, z = p.T; return 0.5 * (x * np.roll(z, -1) - np.roll(x, -1) * z).sum()


def test_placa():
    p = placa(1000, 20); assert p.shape[1] == 2 and p[:, 0].min() == pytest.approx(0) and p[:, 0].max() == pytest.approx(1000) and np.ptp(p[:, 1]) == pytest.approx(20, rel=1e-3)
    assert area(p) > 0 and p[:, 1].max() == pytest.approx(-p[:, 1].min())                       # contraria a las agujas, simetrica
    a = p[(p[:, 0] > 60.01) & (p[:, 0] < 899.9)]; assert np.abs(a[:, 1]) == pytest.approx(10)      # plana entre el morro (3 veces el grosor) y la cola (100 mm)
    m = p[p[:, 0] < 59]; assert ((m[:, 0] - 60) / 60) ** 2 + (m[:, 1] / 10) ** 2 == pytest.approx(1, rel=1e-6) and len(m) >= 60   # morro eliptico
    assert np.hypot(*np.diff(np.vstack([p, p[:1]]), axis=0).T).min() > 1e-6                          # sin puntos repetidos


def test_prisma_cerrado():
    p = placa(1000, 20); v, f = prisma(p, -5, 7); t = v[f]; assert v[:, 1].min() == -5 and v[:, 1].max() == 7
    vol = np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6; assert vol == pytest.approx(12 * area(p), rel=1e-6)     # normales hacia fuera
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); assert (np.unique(e, axis=0, return_counts=True)[1] == 2).all()
    assert np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).min() > 1e-9       # sin triangulos degenerados
