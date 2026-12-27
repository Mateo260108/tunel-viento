"""La pared con el perfil para el que esta hecha: una recta con viscosidad constante. Un paso tiene que dejarlo igual, sin tragar ni soltar aire, y la pieza tiene que recibir viscosidad por pendiente.
Se usan pendientes 1/k para que la escalera de la malla se repita cada k celdas y las sumas sean exactas."""
import numpy as np, pytest, warp as wp
from banco.capa import prisma
from estable import her, rec, seg, ter
from lbm import C, Tunel
from sa import u_tau


@wp.kernel
def uno(m: float, y: float, nu: float, r: wp.array(dtype=float)): r[0] = u_tau(m, y, nu)


def paso_recto(k, um=0.07, chi=65.0, desfase=0.37, n=64, **op):
    """pared de pendiente 1/k (k=0: horizontal). Devuelve, en unidades del roce de la ley: fuerza a lo largo y a traves, impulso y masa que gana el aire de pared, y lo que se aparta la peor celda"""
    a = np.arctan(1 / k) if k else 0.0; t, m = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]); c0 = np.array([n / 2, 20.0 + desfase]) if a < 0.6 else np.array([n / 2, n / 2 + desfase])
    v, f = prisma(c0 + np.array([[-200, 0], [-200, -100], [200, -100], [200, 0]]) @ np.array([t, m]), -5, 6); T = Tunel({"p": (v, f)}, [0, n, 0, 1, 0, n], 1.0, 1000, 0.07 * 1000 / 5e-6, U=0.07, cs=0.0, suelo=False, lado="periodico", ley=4, esponja=0, chi=chi, **op)
    nu = T.p.nu; r = wp.zeros(1, dtype=float); wp.launch(uno, dim=1, inputs=[um, 1.6, nu, r]); ut = r.numpy()[0]; f1 = chi ** 3 / (chi ** 3 + 7.1 ** 3); nt = nu * (1 + chi * f1); G = ut ** 2 / nt; us = um - 1.6 * G; assert us > 0
    X, Z = np.meshgrid(np.arange(n) + .5, np.arange(n) + .5, indexing="ij"); d = (np.stack([X, Z], -1) - c0) @ m; tt, mm = np.array([t[0], 0, t[1]]), np.array([m[0], 0, m[1]]); u = (us + G * d)[..., None] * tt; tau = 0.5 + 3 * nt
    E = G * np.outer(tt, mm); E = 0.5 * (E + E.T); Al = (-2 * tau / 3) * np.array([E[0, 0], E[1, 1], E[2, 2], E[0, 1], E[0, 2], E[1, 2]]); k1, hib = 1 - 1 / tau, T.p.hib; g = np.zeros((19, n, 1, n))
    for i, j in np.ndindex(n, n):          # esfuerzo que deja quieto el aire lejos de la pared: ademas del viscoso lleva un termino en G^2, tan grande como el roce, que la red anade sola
        w = u[i, j]; f = np.array([her(0.0, w - G * (c @ mm) * tt, seg(1, w - G * (c @ mm) * tt), ter(1, w - G * (c @ mm) * tt))[q] for q, c in enumerate(C)]); e = seg(1 + f.sum(), f @ C / (1 + f.sum())); A0 = np.array([f @ (C[:, a] * C[:, b]) for a, b in ((0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2))]) - e - f.sum() / 3 * np.array([1, 1, 1, 0, 0, 0])
        A2 = k1 * ((1 - hib) * A0 + hib * Al) / (1 - k1 * (1 - hib)); g[:, i, 0, j] = her(0.0, w, seg(1, w) + A2, ter(1, w) + rec(w, A2))
    T.g = wp.array(g, dtype=wp.float32); T.uc = wp.array(u[:, None], dtype=wp.vec3); T.D = wp.full((n, 1, n), 10.0, dtype=wp.float32); T.F.zero_(); T.uno(True, False)
    L = T.lista.numpy()[:T.nb]; s = (np.stack([L[:, 0] + .5, L[:, 2] + .5], -1) - c0) @ t; x = L[:, 0]; p = max(k, 1); w = (x >= 10) & (x < 10 + p * (44 // p)); A = T.Q.numpy()[:T.nb, 0][w].sum(); ley = A * ut ** 2
    q = (T.h.numpy() - g)[:, L[:, 0], 0, L[:, 2]][:, w]; j = np.einsum("ib,ia->ba", q, C); F = T.F.numpy()[:T.nb][w]
    return dict(largo=F.sum(0) @ tt / ley, traves=F.sum(0) @ mm / ley, gana=j.sum(0) @ tt / ley, masa=q.sum() * um / ley, libre=np.abs(np.einsum('ixz,ia->xza', (T.h.numpy() - g)[:, :, 0], C) @ tt)[(d > 5) & (X > 5) & (X < n - 5) & (Z < n - 5)].max() / ut ** 2, peor=np.abs(j @ tt).max() / ut ** 2, area=A / (p * (44 // p) / np.cos(a)))


@pytest.mark.parametrize("k", [0, 1, 2, 4])
def test_la_pared_ni_traga_ni_suelta_aire(k):
    r = paso_recto(k); assert abs(r["masa"]) < 0.01 and r["area"] == pytest.approx(1, abs=1e-3)


def test_alineada_es_exacta():
    r = paso_recto(0); assert r["largo"] == pytest.approx(1, abs=0.02) and abs(r["gana"]) < 0.02 and r["peor"] < 0.03 and abs(r["traves"]) < 0.01


def test_inclinada_casi_no_empuja():
    """con pendiente quedan restos en G^2 (la pendiente del perfil al cuadrado, dos veces el roce): se vigila que no crezcan"""
    assert abs(paso_recto(8)["gana"]) < 0.1 and abs(paso_recto(4)["gana"]) < 0.35


if __name__ == "__main__":
    for k in (0, 1, 2, 3, 4, 8): print(k, {a: round(float(b), 3) for a, b in paso_recto(k).items()}, flush=True)
