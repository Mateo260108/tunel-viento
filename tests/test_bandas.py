"""Mallas por bandas: que ninguna celda que calcula lea de una celda apagada, y que el flujo cruce las fronteras sin notarlas."""
import numpy as np, pytest
from anidado import Anidado, hondura
from banco.capa import prisma


def test_hondura():
    R = np.zeros((9, 1, 9), bool); R[2:7, :, 2:7] = True; h = hondura(R, (0, 2))[:, 0]
    assert h[4].tolist() == [-2, -1, 0, 1, 2, 1, 0, -1, -2] and h[2, 2] == 0 and h[1, 1] == -1 and h[0, 4] == -2
    R[:, :, :2] = True; R[2:7] = True; h = hondura(R, (0, 2))[:, 0]
    assert h[4, 0] == 2                         # la zona sigue mas alla del suelo del tunel: no hay borde por ahi


def cilindro(d, y0, y1, n=48): t = np.linspace(0, 2 * np.pi, n + 1)[:-1]; return prisma(d / 2 * np.c_[np.cos(t), np.sin(t)], y0, y1)


def monta(plano=True, **k):
    v, f = cilindro(20, -40, 40); return Anidado({"c": (v, f)}, [(-160, 320, -8, 8, -160, 160)], 1.0, 20, 40, U=0.08, cs=0.0, suelo=False, lado="periodico", ley=0, plano=plano, banda=10, niveles=4, amort=0.0, **k)


@pytest.mark.parametrize("plano", [True, False])
def test_nadie_lee_de_una_celda_apagada(plano):
    T = monta(plano); C = [(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) if 0 < abs(a) + abs(b) + abs(c) < 3]
    for l, N in enumerate(T.N):
        B = N.bid.numpy(); assert B.shape[1] == (1 if plano else 2 ** (l + 1)); calcula = (B == -1) | (B == -5); q = np.pad(B, ((1, 1), (0, 0), (1, 1)), constant_values=-1)
        for a, b, c in C: v = np.roll(q, (-a, -b, -c), (0, 1, 2))[1:-1, :, 1:-1]; assert not (calcula & (v == -2)).any(), (l, a, b, c)
        assert ((B >= 0).any()) == (l == 3)      # la pieza solo la ve la malla fina
        if l < 3: assert (B == -4).sum() > 0 and (T.N[l + 1].bid.numpy() == -3).sum() > 0


def test_la_banda_da_lo_mismo_que_la_caja():
    """cilindro a Re = 40, estela quieta: resistencia de los libros, 1,5 a 1,6 (aqui algo mas, por el tunel estrecho), y simetrica.
    Sin `amort`: la viscosidad anadida en la frontera entre mallas es aqui un 25 % de la del aire y sube la resistencia un 4 %"""
    T = monta(); T.avanza(2600); F = T.fuerzas(100).sum(0) / 20; v, f = cilindro(20, -40, 40)
    K = Anidado({"c": (v, f)}, [(-160, 320, -8, 8, -160, 160)] + [(-20 * 2 ** j, 20 * 2 ** j, -8, 8, -20 * 2 ** j, 20 * 2 ** j) for j in (2, 1, 0)], 1.0, 20, 40, U=0.08, cs=0.0, suelo=False, lado="periodico", ley=0, plano=True, amort=0.0); K.avanza(2600); G = K.fuerzas(100).sum(0) / 20
    assert F[0] == pytest.approx(G[0], rel=0.02) and 1.5 < F[0] < 1.8 and abs(F[2]) < 0.01
