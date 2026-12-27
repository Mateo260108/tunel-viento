"""La capa limite resuelta fina con Spalart-Allmaras: la referencia con la que se examina la ley de pared cuando sube la presion."""
import numpy as np, pytest
from capa_sa import caras, marcha
NU = 5e-7
def ks(rt): l = np.log10(rt); return 1 / (17.08 * l * l + 25.11 * l + 6.012)
def placa(ue=1.0, nu=NU, n=220, guarda=()): s = np.r_[0, np.geomspace(1e-4, 1, n)]; return marcha(s, np.full(len(s), ue), nu, caras(5e-6, 0.06), guarda=guarda)
@pytest.fixture(scope="module")
def lisa(): return placa(guarda=(0.5,))


def test_caras():
    f = caras(5e-6, 0.06); d = np.diff(f); assert f[0] == 0 and f[1] == 5e-6 and f[-1] >= 0.06 and f[-2] < 0.06 and d[1:] / d[:-1] == pytest.approx(np.minimum(1.08, (0.06 / 40) / d[:-1]), rel=1e-9)


def test_placa_plana(lisa):
    a, _ = lisa; assert a.shape[1] == 5 and len(a) == 220; a = a[a[:, 0] > 0.4]; r = a[:, 2] / ks(a[:, 3] / NU); assert (r > 0.9).all() and (r < 1.03).all() and (a[:, 4] > 1.32).all() and (a[:, 4] < 1.45).all()


def test_balance_de_impulso(lisa):
    a, _ = lisa; a = a[a[:, 0] > 0.3]; assert a[-1, 3] - a[0, 3] == pytest.approx((0.25 * (a[1:, 2] + a[:-1, 2]) * np.diff(a[:, 0])).sum(), rel=0.03)


def test_perfil_guardado(lisa):
    a, p = lisa; q = p[0.5]; y = q["y"]; assert set(q) >= {"y", "u", "c", "tw"} and len(y) == len(q["u"]) == len(q["c"]) and np.interp(0.5, a[:, 0], 0.5 * a[:, 2]) == pytest.approx(q["tw"], rel=0.02)
    ut = np.sqrt(q["tw"]); w = (y * ut / NU > 30) & (y * ut / NU < 100); assert (q["u"][w] / ut == pytest.approx(np.log(y[w] * ut / NU) / 0.41 + 5.03, rel=0.05)) and q["u"][-1] == pytest.approx(1.0) and q["c"][-1] == pytest.approx(3.0)
    assert (y * ut / NU)[0] < 1 and q["u"][0] == pytest.approx(q["tw"] * y[0] / NU, rel=0.02)


def test_no_depende_de_las_unidades(lisa):
    a = lisa[0]; b, _ = placa(ue=2.0, nu=2 * NU); assert b[-1, 2] == pytest.approx(a[-1, 2], rel=1e-3) and b[-1, 3] == pytest.approx(a[-1, 3], rel=1e-3)


def test_si_la_presion_sube_engorda_y_se_vacia(lisa):
    p = lisa[1][0.5]; s = np.linspace(0.5, 1, 200); lisa2, _ = marcha(s, np.ones(200), NU, caras(5e-6, 0.06), u0=p["u"], c0=p["c"]); a, _ = marcha(s, 1 - 0.4 * (s - 0.5), NU, caras(5e-6, 0.06), u0=p["u"], c0=p["c"])
    assert lisa2[-1, 3] == pytest.approx(lisa[0][-1, 3], rel=0.02) and a[-1, 2] < 0.8 * lisa2[-1, 2] and a[-1, 4] > lisa2[-1, 4] + 0.05
    due = np.gradient(a[:, 1], a[:, 0]); g = 0.5 * a[:, 2] - (2 + a[:, 4]) * a[:, 3] / a[:, 1] * due; assert a[-1, 3] - a[20, 3] == pytest.approx((0.5 * (g[21:] + g[20:-1]) * np.diff(a[20:, 0])).sum(), rel=0.05)
