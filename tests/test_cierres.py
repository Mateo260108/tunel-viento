"""Capa limite por ecuaciones integrales: contra soluciones conocidas."""
import numpy as np, pytest, warp as wp
from banco.capa import cf_ks
from cierres import crece_n, lam_H, lam_l, paso_capa, tur_H, tur_H1, tur_cf
F = lambda x: wp.array(np.atleast_1d(np.asarray(x, np.float32)), dtype=float, device="cpu")


@wp.kernel
def varias(H: wp.array(dtype=float), re: wp.array(dtype=float), r: wp.array2d(dtype=float)):
    i = wp.tid(); r[i, 0] = tur_H1(H[i]); r[i, 1] = tur_H(tur_H1(H[i])); r[i, 2] = tur_cf(H[i], re[i]); r[i, 3] = crece_n(H[i], re[i], 0.5); r[i, 4] = lam_H(H[i] - 2.0); r[i, 5] = lam_l(H[i] - 2.0)


def cada(H, re):
    H = np.atleast_1d(np.asarray(H, float)); r = wp.zeros((len(H), 6), dtype=float, device="cpu"); wp.launch(varias, dim=len(H), inputs=[F(H), F(np.broadcast_to(re, H.shape)), r], device="cpu"); return r.numpy()


@wp.kernel
def marcha(u: wp.array(dtype=float), L: wp.array(dtype=float), nu: float, nc: float, e0: wp.vec4, E: wp.array(dtype=wp.vec4)):
    e = wp.vec4(e0[0], e0[1], e0[2], e0[3]); E[0] = e
    for i in range(1, u.shape[0]):
        e = paso_capa(e, u[i - 1], u[i], L[i], nu, nc); E[i] = e


def lleva(s, u, nu, nc=9.0, e0=(1e-6, 2.36, 0, 0)):
    s, u = np.asarray(s, float), np.asarray(u, float); E = wp.zeros(len(s), dtype=wp.vec4, device="cpu"); wp.launch(marcha, dim=1, inputs=[F(u), F(np.r_[0, np.diff(s)]), nu, nc, wp.vec4(*map(float, e0)), E], device="cpu"); return E.numpy()


def test_formulas():
    r = cada([1.2, 1.4, 1.6, 2.0, 2.6], 1000.0); assert r[:, 1] == pytest.approx([1.2, 1.4, 1.6, 2.0, 2.6], abs=2e-3) and r[1, 0] == pytest.approx(3.3 + 0.8234 * 0.3 ** -1.287, rel=1e-4) and r[3, 0] == pytest.approx(3.3 + 1.5501 * 1.3222 ** -3.064, rel=1e-4)
    assert r[1, 2] == pytest.approx(0.246 * 10 ** (-0.678 * 1.4) * 1000 ** -0.268, rel=1e-4)
    q = cada([1.95, 2.05, 2.5], 1.0); assert q[:, 4] == pytest.approx([2.088 + 0.0731 / 0.09, 2.61 - 3.75 * 0.05 + 5.24 * 0.0025, 2.61 - 0.375 + 0.0524], rel=1e-3) and q[:, 5] == pytest.approx([0.22 - 0.0701 - 0.018 * 0.05 / 0.057, 0.22 + 0.0785 - 0.0045, 0.22 + 0.157 - 0.018], rel=1e-3)
    c = cada([2.59, 2.59, 4.0, 4.0], [100.0, 400.0, 20.0, 400.0])[:, 3]; assert c[0] == 0 and c[2] == 0 and c[3] > 3 * c[1] > 0


def test_placa_laminar():
    s = np.arange(0, 400, 1.5); E = lleva(s, 0 * s + 0.1, 1e-5, 1e9); assert E[20:, 0] == pytest.approx(0.664 * np.sqrt(1e-5 * s[20:] / 0.1), rel=0.01) and E[-1, 1] == pytest.approx(2.591, abs=0.03) and (E[:, 3] == 0).all()


def test_remanso():
    s = np.arange(0, 60, 1.5); E = lleva(s, 0.002 * s, 1e-5, e0=(0.02, 2.36, 0, 0)); assert E[10:, 0] == pytest.approx(np.full(len(s) - 10, np.sqrt(0.0854 * 1e-5 / 0.002)), rel=0.02) and E[-1, 1] == pytest.approx(2.216, abs=0.06)   # Hiemenz, exacta (Thwaites, 2,358)


def test_cilindro_se_despega_a_103_grados():
    a = np.radians(np.arange(0.5, 150, 0.1)); R = 50.0; E = lleva(a * R, 0.2 * np.sin(a), 1e-5, 1e9, e0=(np.sqrt(0.075 * 1e-5 / (0.2 / R)), 2.36, 0, 0)); assert 100 < np.degrees(a[np.argmax(E[:, 1] > 4.28)]) < 106 and (np.diff(E[E[:, 1] > 4.28, 1]) >= 0).all() and (E[:, 3] == 0).all()


def test_transicion_en_placa():
    """el mismo criterio sumado aparte con pasos muy finos"""
    nu, U = 1e-4, 0.1; x = np.linspace(1, 6000, 600001); th = np.sqrt(0.45 * nu * x / U); H = 2.568; a = 1 / (H - 1); lg = (1.415 * a - 0.489) * np.tanh(20 * a - 12.9) + 3.295 * a + 0.44
    r = 0.01 * np.sqrt((2.4 * H - 3.7 + 2.5 * np.tanh(1.5 * H - 4.65)) ** 2 + 0.25) * 0.5 * (0.058 * (H - 4) ** 2 * a - 0.068 + (6.54 * H - 14.07) / H ** 2) / th * (U * th / nu > 10 ** lg); x9 = x[np.searchsorted(np.cumsum(r) * (x[1] - x[0]), 9.0)]
    s = np.arange(0, 6000, 2.0); E = lleva(s, 0 * s + U, nu); i = np.argmax(E[:, 3] > 0.5); assert s[i] == pytest.approx(x9, rel=0.02) and 2e6 < s[i] * U / nu < 4e6 and E[i, 1] == pytest.approx(1.4, abs=0.01) and E[i, 0] == pytest.approx(E[i - 1, 0], rel=0.02)


def test_placa_turbulenta():
    nu, U = 1e-5, 0.1; s = np.arange(0, 6000, 1.5); E = lleva(s, 0 * s + U, nu, e0=(0.1, 1.4, 9, 1)); re = E[:, 0] * U / nu; cf = cada(E[:, 1], re)[:, 2]; k = (re > 1500) & (re < 20000); assert k.sum() > 500 and cf[k] == pytest.approx(cf_ks(re[k]), rel=0.10) and ((E[k, 1] > 1.25) & (E[k, 1] < 1.5)).all()
    assert E[-1, 0] - E[100, 0] == pytest.approx((0.5 * cf[100:-1]).sum() * 1.5, rel=0.02)


def test_turbulenta_con_subida_y_bajada_de_presion():
    s = np.arange(0, 300, 1.5); e0 = (1.0, 1.4, 9, 1); sube = lleva(s, 0.1 * (1 - s / 700), 1e-6, e0=e0); baja = lleva(s, 0.1 * (1 + s / 700), 1e-6, e0=e0); igual = lleva(s, 0 * s + 0.1, 1e-6, e0=e0)
    assert sube[-1, 1] > igual[-1, 1] + 0.1 and baja[-1, 1] < igual[-1, 1] and sube[-1, 0] > igual[-1, 0] > baja[-1, 0] and np.isfinite(sube).all()


def test_tras_despegarse_en_laminar_acaba_en_turbulento():
    s = np.arange(0, 900, 1.5); u = np.where(s < 100, 0.1, np.maximum(0.1 - 0.0004 * (s - 100), 0.09)); E = lleva(s, u, 2e-5, e0=(0.15, 2.6, 0, 0)); i, j = np.argmax(E[:, 1] > 4.28), np.argmax(E[:, 3] > 0.5); assert 0 < i < j and 0.5 < (s[j] - s[i]) / E[i, 0] / 300 < 2 and E[j, 1] <= 2.2 + 1e-5 and np.isfinite(E).all()


def test_el_ruido_de_la_malla_no_despega_la_capa():
    """cae la velocidad hasta despegar; con ondas del 0,2 % y 8 celdas encima (lo mas que se mide en el tunel), casi en el mismo sitio"""
    s = np.arange(0, 400, 1.5); u = np.minimum(0.15, 0.15 * (1 - (s - 60) / 1500)); nu = 3e-5; sitio = lambda u: s[np.argmax(lleva(s, u, nu, 1e9, e0=(0.05, 2.36, 0, 0))[:, 1] > 4.28)]; a = sitio(u); assert a > 100
    for fase in (0, 1, 2, 3, 4, 5): assert sitio(u * (1 + 0.002 * np.sin(2 * np.pi * s / 8 + fase))) == pytest.approx(a, rel=0.2)


def test_howarth():
    """u = 1 - x/8: el roce se anula (H = 3,83 en estos cierres) en 0,959 en la solucion exacta. Aqui sale 0,99: es el error propio de los cierres de XFOIL (Thwaites, 0,984)"""
    x = np.linspace(0, 1.3, 400); E = lleva(x * 300, 0.1 * (1 - x / 8), 1e-5, 1e9); assert x[np.argmax(E[:, 1] >= 3.83)] == pytest.approx(0.959, rel=0.05)


def test_solo_se_vuelve_a_pegar_si_el_reynolds_llega():
    """cilindro con la velocidad medida por Hiemenz: a Re = 22 000 (Reynolds del grosor, 367) se queda despegado; con la misma forma a 2 millones, la burbuja se pega"""
    a = np.radians(np.arange(2.0, 110, 0.5)); R = 100.0; U = 0.1 * (1.814 * a - 0.271 * a ** 3 - 0.0471 * a ** 5); E = {}
    for re in (2.2e4, 2e6): nu = 0.1 * 2 * R / re; E[re] = lleva(a * R, U, nu, e0=(np.sqrt(0.075 * nu * R / 0.18), 2.23, 0, 0))
    b = E[2.2e4]; k = np.argmax(b[:, 1] > 4.28); assert 75 < np.degrees(a[k]) < 90 and (b[:, 3] == 0).all() and (np.diff(b[k:, 1]) >= 0).all() and b[-1, 1] > 10
    b = E[2e6]; assert b[-1, 3] == 1 and b[-1, 1] < 2.8
