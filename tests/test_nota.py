import pytest
from banco.nota import nota, tabla

C = [dict(id="4412 a 4", tipo="rel", valor=0.8, margen=0.05), dict(id="gota", tipo="abs", valor=0.0, margen=0.02), dict(id="maximo", tipo="rango", min=1.35, max=1.65), dict(id="tiempo", tipo="max", max=300)]


def estados(r): return [f["estado"] for f in nota(C, r)]


def test_aprueba_y_suspende():
    assert estados({"4412 a 4": 0.83, "gota": -0.015, "maximo": 1.5, "tiempo": 299}) == ["APRUEBA"] * 4
    assert estados({"4412 a 4": 0.85, "gota": -0.03, "maximo": 1.7, "tiempo": 301}) == ["SUSPENDE"] * 4


def test_el_limite_justo_aprueba():
    assert estados({"4412 a 4": 0.84, "gota": 0.02, "maximo": 1.35, "tiempo": 300}) == ["APRUEBA"] * 4


def test_lo_que_falta_o_revienta_no_aprueba():
    assert estados({"gota": float("nan"), "maximo": float("inf")}) == ["SIN MEDIR", "SUSPENDE", "SUSPENDE", "SIN MEDIR"]


def test_desvio():
    f = nota(C, {"4412 a 4": 0.88, "gota": -0.01, "maximo": 1.75, "tiempo": 100})
    assert f[0]["desvio"] == pytest.approx(0.10) and f[1]["desvio"] == pytest.approx(-0.01)
    assert f[2]["desvio"] == pytest.approx(0.10) and f[3]["desvio"] == 0
    assert nota(C, {"maximo": 1.25})[2]["desvio"] == pytest.approx(-0.10) and nota(C, {})[0]["desvio"] is None


def test_errores():
    with pytest.raises(ValueError): nota([dict(id="x", tipo="raro")], {})
    with pytest.raises(ValueError): nota(C + [C[0]], {})
    with pytest.raises(ValueError): nota(C, {"no existe": 1.0})
    with pytest.raises(ValueError): nota([dict(id="x", tipo="rel", valor=0.0, margen=0.1)], {})


def test_tabla():
    t = tabla(nota(C, {"4412 a 4": 0.88, "gota": 0.0, "maximo": 1.5})).splitlines()
    assert t[0] == "| Caso | Medido | Desvío | Límite | |" and t[1] == "|---|---|---|---|---|"
    assert t[2] == "| 4412 a 4 | 0,88 | +10,0 % | 0,8 ± 5 % | SUSPENDE |"
    assert t[3] == "| gota | 0 | +0 | 0 ± 0,02 | APRUEBA |"
    assert t[4] == "| maximo | 1,5 | +0 | de 1,35 a 1,65 | APRUEBA |"
    assert t[5] == "| tiempo | - | - | hasta 300 | SIN MEDIR |"
    assert t[-1] == "Aprueba 2 de 4; suspende 1; sin medir 1."
