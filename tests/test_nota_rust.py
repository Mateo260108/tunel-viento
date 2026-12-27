"""La nota en Rust escribe la misma tabla, letra por letra, que la de Python (banco/nota.py)."""
import json, math, pathlib, random
import pytest
from banco.criterios import CRITERIOS
from banco.nota import nota, tabla
from rust import cargo
R = pathlib.Path(__file__).resolve().parents[1]


def rust(c, r):
    t = json.dumps(dict(criterios=c, resultados={k: v if math.isfinite(v) else str(v) for k, v in r.items()})); q = cargo("run", "-q", "--release", "-p", "nota", "--example", "pon_nota", cwd=R, capture_output=True, input=t, text=True, encoding="utf8"); assert q.returncode in (0, 3), q.stderr[-3000:]
    return None if q.returncode == 3 else q.stdout.rstrip("\n")


def test_el_examen_de_verdad():
    a = random.Random(1); r = {}
    for c in CRITERIOS: v = c.get("valor", c.get("max")); r[c["id"]] = v * a.uniform(0.8, 1.2) + a.uniform(-0.03, 0.03)
    for k in list(r)[::7]: del r[k]
    assert rust(CRITERIOS, r) == tabla(nota(CRITERIOS, r)); assert rust(CRITERIOS, {}) == tabla(nota(CRITERIOS, {}))


def test_numeros_de_todos_los_tamanos():
    """el formato .4g de Python: cuatro cifras, sin ceros de mas y con exponente cuando toca"""
    x = [0.0, -0.0, 1.0, 9.9995, 9.99949, 99.995, 0.00012345, 0.00001234, 0.000099999, 1234.5, 9999.4, 9999.6, 12345.0, 1.5e7, -0.02, 123456789.0, 1e-12, 300.0, 2.5, 0.1 + 0.2]; a = random.Random(2); x += [s * 10 ** a.uniform(-7, 7) for s in (-1, 1) for _ in range(60)]
    c = [dict(id=f"n{i}", tipo="abs", valor=x[-1 - i], margen=abs(v) / 3) for i, v in enumerate(x)] + [dict(id=f"r{i}", tipo="rel", valor=v or 1.0, margen=0.075) for i, v in enumerate(x)]; r = {f"n{i}": v for i, v in enumerate(x)} | {f"r{i}": 1.03 * v for i, v in enumerate(x)}; assert rust(c, r).splitlines() == tabla(nota(c, r)).splitlines()


def test_limites_justos_infinitos_y_errores():
    c = [dict(id="a", tipo="rel", valor=0.8, margen=0.05), dict(id="b", tipo="abs", valor=0.0, margen=0.02), dict(id="c", tipo="rango", min=1.35, max=1.65), dict(id="d", tipo="max", max=300)]
    for r in (dict(a=0.84, b=0.02, c=1.35, d=300), dict(a=0.8401, b=-0.0201, c=1.25, d=301), dict(a=math.nan, b=math.inf, c=-math.inf), dict(c=1.75)): assert rust(c, r) == tabla(nota(c, r))
    assert rust(c + [c[0]], {}) is None and rust(c, dict(x=1.0)) is None and rust([dict(id="x", tipo="rel", valor=0.0, margen=0.1)], {}) is None
