"""El lector de piezas en Rust da lo mismo que el de Python (herramientas/glb.py, que ya se usa en todo el examen), y rechaza lo roto sin reventar."""
import json, pathlib, struct, subprocess, sys
import numpy as np, pytest
from corte import aristas_malas, soldar
from glb import leer, volumen
from rust import cargo
R = pathlib.Path(__file__).resolve().parents[1]
CUBO = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)], float); CARAS = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])


def lee(ruta):
    r = cargo("run", "-q", "--release", "-p", "malla", "--example", "lee", "--", str(ruta), cwd=R, capture_output=True, text=True, encoding="utf8"); assert r.returncode in (0, 3), r.stderr[-3000:]
    return None if r.returncode == 3 else [(q[0], *map(float, q[1:])) for q in (l.split("\t") for l in r.stdout.splitlines())]


def espera(ruta):
    s = []
    for n, (v, f) in leer(str(ruta)).items(): w, g = soldar(v, f); s.append((n, len(f), len(v), len(w), aristas_malas(g), volumen(w, g), *v.min(0), *v.max(0)))
    return s


def igual(a, b):
    assert [q[0] for q in a] == [q[0] for q in b]
    for p, q in zip(a, b): assert p[1:5] == q[1:5] and p[5] == pytest.approx(q[5], rel=1e-6, abs=1e-3) and p[6:] == pytest.approx(q[6:], abs=1e-4)


def glb(ruta, nodos, escena, tipo=5123):
    """GLB minimo: un cubo de 1 m compartido por los nodos que se pidan"""
    p = CUBO.astype("<f4").tobytes(); i = CARAS.astype({5121: "u1", 5123: "<u2", 5125: "<u4"}[tipo]).tobytes(); i += b"\0" * (-len(i) % 4); g = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=escena)], nodes=nodos, meshes=[dict(primitives=[dict(attributes=dict(POSITION=0), indices=1)])], buffers=[dict(byteLength=len(p) + len(i))],
        bufferViews=[dict(buffer=0, byteOffset=0, byteLength=len(p)), dict(buffer=0, byteOffset=len(p), byteLength=len(i))], accessors=[dict(bufferView=0, componentType=5126, count=8, type="VEC3"), dict(bufferView=1, componentType=tipo, count=36, type="SCALAR")])
    j = json.dumps(g).encode(); j += b" " * (-len(j) % 4); b = struct.pack("<II", len(j), 0x4E4F534A) + j + struct.pack("<II", len(p + i), 0x004E4942) + p + i; ruta.write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + len(b)) + b); return ruta


@pytest.mark.parametrize("nombre", ["perfil", "esfera", "cilindro", "examen-canto"])
def test_piezas_del_examen(nombre): f = R / f"salida/{nombre}.glb"; igual(lee(f), espera(f))


@pytest.mark.parametrize("tipo", [5121, 5123, 5125])
def test_nodos_girados_escalados_y_con_padre(tmp_path, tipo):
    n = [dict(name="padre", translation=[1, 2, 3], rotation=[0, 0.3826834, 0, 0.9238795], children=[1, 2]), dict(name="hijo", mesh=0, scale=[2, 1, 0.5]), dict(name="hijo", mesh=0, matrix=[0, 1, 0, 0, -1, 0, 0, 0, 0, 0, 1, 0, 5, 0, 0, 1]), dict(mesh=0)]; f = glb(tmp_path / "a.glb", n, [0, 3], tipo); r = lee(f)
    igual(r, espera(f)); assert [q[0] for q in r] == ["hijo", "hijo'", "nodo3"] and r[0][5] == pytest.approx(1e9, rel=1e-5) and all(q[4] == 0 for q in r)


def test_stl_binario_y_de_texto(tmp_path):
    t = CUBO[CARAS] * [30, 20, 10]; b = tmp_path / "b.stl"; b.write_bytes(b"solid pero binario".ljust(80, b" ") + struct.pack("<I", 12) + b"".join(np.r_[[0, 0, 0], q.ravel()].astype("<f4").tobytes() + b"\0\0" for q in t))
    x = tmp_path / "t.stl"; x.write_text("solid cubo\n" + "".join("facet normal 0 0 0\n outer loop\n" + "".join("  vertex %g %g %g\n" % tuple(p) for p in q) + " endloop\nendfacet\n" for q in t) + "endsolid cubo\n")
    for f in (b, x): r = lee(f); assert len(r) == 1 and r[0][1:5] == (12, 36, 8, 0) and abs(r[0][5]) == pytest.approx(6000) and r[0][6:] == pytest.approx((0, 0, 0, 30, 20, 10))


def test_pieza_abierta_y_archivos_rotos(tmp_path):
    t = CUBO[CARAS[:-1]]; f = tmp_path / "abierta.stl"; f.write_bytes(b"\0" * 80 + struct.pack("<I", 11) + b"".join(np.r_[[0, 0, 0], q.ravel()].astype("<f4").tobytes() + b"\0\0" for q in t)); assert lee(f)[0][4] == 3
    for nombre, b in (("a.glb", b"glTF"), ("b.glb", b"nada que ver con un glb" * 4), ("c.stl", b""), ("d.stl", b"\0" * 80 + struct.pack("<I", 1000) + b"\0" * 50)): f = tmp_path / nombre; f.write_bytes(b); assert lee(f) is None
    f = glb(tmp_path / "e.glb", [dict(mesh=0)], [0]); f.write_bytes(f.read_bytes()[:-60]); assert lee(f) is None
    f = glb(tmp_path / "f.glb", [dict(mesh=0)], [0]); b = f.read_bytes(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); j["accessors"][0]["count"] = 2 ** 62; q = json.dumps(j).encode(); q += b" " * (-len(q) % 4)
    f.write_bytes(b[:8] + struct.pack("<I", len(b) - n + len(q)) + struct.pack("<I", len(q)) + b[16:20] + q + b[20 + n:]); assert lee(f) is None      # una cuenta que desborda
