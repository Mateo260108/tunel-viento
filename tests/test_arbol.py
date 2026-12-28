"""El arbol de triangulos en Rust contra las preguntas de Warp, que usa el prototipo, y contra cuentas exactas."""
import os, struct, subprocess
import numpy as np, pytest, warp as wp
from corte import soldar
from glb import leer
from rust import CASA, cargo
RAIZ = CASA.__class__(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def programa():
    r = cargo("build", "-q", "--release", "-p", "arbol", "--example", "consulta", capture_output=True, text=True, encoding="utf-8"); assert r.returncode == 0, r.stderr[-3000:]
    return RAIZ / "target/release/examples/consulta.exe"


def pide(programa, d, v, f, q, nw=None):
    v, f, q = np.asarray(v, "<f8"), np.asarray(f, "<u4"), np.asarray(q, "<f8"); (d / "q").write_bytes(struct.pack("<4I", len(v), len(f), len(q), len(q) if nw is None else nw) + v.tobytes() + f.tobytes() + q.tobytes())
    r = subprocess.run([str(programa), str(d / "q"), str(d / "r")], capture_output=True, text=True, timeout=50); return (np.fromfile(d / "r", "<f8").reshape(-1, 11), [float(x) for x in r.stderr.split()]) if r.returncode == 0 else (None, r)


@wp.kernel
def warp_dice(m: wp.uint64, p: wp.array(dtype=wp.vec3), t: wp.array(dtype=wp.vec3), L: wp.array(dtype=float), r: wp.array2d(dtype=float)):
    i = wp.tid(); a = wp.mesh_query_point_no_sign(m, p[i], L[i]); b = wp.mesh_query_ray(m, p[i], t[i], L[i]); r[i, 0] = -1.0; r[i, 1] = -1.0
    if a.result: r[i, 0] = wp.length(p[i] - wp.mesh_eval_position(m, a.face, a.u, a.v))
    if b.result: r[i, 1] = b.t; r[i, 2] = b.normal[0]; r[i, 3] = b.normal[1]; r[i, 4] = b.normal[2]


def preguntas(v, n, sem=0, L=30.0):
    g = np.random.default_rng([sem, int(os.environ.get("TUNEL_SEMILLA", "0"))]); lo, hi = v.min(0) - 15, v.max(0) + 15; t = g.standard_normal((n, 3)); return np.c_[g.uniform(lo, hi, (n, 3)), t / np.linalg.norm(t, axis=1)[:, None], np.full(n, L)]


def en_cara(v, f, p, c): a, b, d = (v[f[c, k]] for k in range(3)); n = np.cross(b - a, d - a); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-30)[:, None]; return np.abs(((p - a) * n).sum(1))


@pytest.mark.parametrize("archivo,pieza", [("perfil", "curvado"), ("esfera", "esfera"), ("cilindro", "cilindro")])
def test_igual_que_warp(programa, tmp_path, archivo, pieza):
    v, f = soldar(*leer(f"salida/{archivo}.glb")[pieza]); v, f = np.asarray(v, float), np.asarray(f, int); q = preguntas(v, 2000); r, _ = pide(programa, tmp_path, v, f, q)
    m = wp.Mesh(wp.array(v.astype(np.float32), dtype=wp.vec3, device="cpu"), wp.array(f.ravel().astype(np.int32), dtype=wp.int32, device="cpu")); w = wp.zeros((len(q), 5), dtype=float, device="cpu"); wp.launch(warp_dice, dim=len(q), inputs=[m.id, *(wp.array(q[:, k:k + 3].astype(np.float32), dtype=wp.vec3, device="cpu") for k in (0, 3)), wp.array(q[:, 6].astype(np.float32), dtype=float, device="cpu"), w], device="cpu"); w = w.numpy()
    assert np.mean((r[:, 0] >= 0) != (w[:, 0] >= 0)) < 0.002 and np.mean((r[:, 5] >= 0) != (w[:, 1] >= 0)) < 0.005; k = (r[:, 0] >= 0) & (w[:, 0] >= 0); e = w[k, 0] - r[k, 0]; assert k.sum() > 500 and e.min() > -1e-4 and np.mean(e > 0.02) < 0.01      # Warp, en 32 bits, da de mas en triangulos muy alargados (hasta 0,16 mm en el cilindro)
    assert np.abs(np.linalg.norm(r[k, 1:4] - q[k, :3], axis=1) - r[k, 0]).max() < 1e-9 and en_cara(v, f, r[k, 1:4], r[k, 4].astype(int)).max() < 1e-6
    k = (r[:, 5] >= 0) & (w[:, 1] >= 0); assert k.sum() > 100 and np.mean(np.abs(r[k, 5] - w[k, 1]) > 5e-3) < 0.005 and en_cara(v, f, q[k, :3] + q[k, 3:6] * r[k, 5:6], r[k, 6].astype(int)).max() < 1e-6 and np.mean((r[k, 7:10] * w[k, 2:]).sum(1) < 0.999) < 0.01


def test_dentro_y_fuera(programa, tmp_path):
    v, f = soldar(*leer("salida/esfera.glb")["esfera"]); v = np.asarray(v, float); c = 0.5 * (v.min(0) + v.max(0)); R = 0.5 * np.ptp(v[:, 0]); q = preguntas(v, 3000, 1); e = np.linalg.norm(q[:, :3] - c, axis=1); r, _ = pide(programa, tmp_path, v, f, q); k = np.abs(e - R) > 0.02 * R
    s = np.sign(np.einsum("ij,ij->i", v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum()); assert s * r[k, 10] == pytest.approx((e[k] < R).astype(float), abs=0.02)


def test_un_triangulo(programa, tmp_path):
    v = [[0, 0, 0], [4, 0, 0], [0, 4, 0]]; q = [[1, 1, 2, 0, 0, -1, 9], [-3, -4, 0, 1, 0, 0, 9], [2, -1, 0, 0, 0, 1, 9], [4, 4, 0, 0, 0, -1, 9], [1, 1, 2, 0, 0, 1, 9], [1, 1, 2, 0, 0, -1, 1.5], [1, 1, -2, 0, 0, 1, 9]]
    r, _ = pide(programa, tmp_path, v, [[0, 1, 2]], q); assert r[:, 0] == pytest.approx([2, 5, 1, np.sqrt(8), 2, -1, 2]) and r[:3, 1:4] == pytest.approx(np.array([[1, 1, 0], [0, 0, 0], [2, 0, 0]])) and r[:, 5] == pytest.approx([2, -1, -1, -1, -1, -1, 2]) and r[[0, 6], 7:10] == pytest.approx(np.array([[0, 0, 1], [0, 0, 1]]))
    a = np.array([[1.0, 1, 2 * z, 0, 0, 1, 1] for z in (1, -1)]); r, _ = pide(programa, tmp_path, v, [[0, 1, 2]], a); assert r[0, 10] == pytest.approx(-r[1, 10]) and 0.05 < abs(r[0, 10]) < 0.5


def test_raros(programa, tmp_path):
    """caras de area cero, caras repetidas y rayos a lo largo de los ejes; e indices que no existen"""
    v = [[0, 0, 0], [1, 0, 0], [0, 1, 0], [2, 0, 0]]; r, _ = pide(programa, tmp_path, v, [[0, 1, 3], [0, 0, 0]] + [[0, 1, 2]] * 40, [[0.2, 0.2, 1, 0, 0, -1, 5], [1.5, 0, 1, 0, 0, -1, 5]]); assert np.isfinite(r).all() and r[0, 0] == pytest.approx(1) and r[0, 5] == pytest.approx(1) and r[1, 0] == pytest.approx(1)
    assert pide(programa, tmp_path, v, [[0, 1, 9]], [[0, 0, 0, 0, 0, 1, 1]])[0] is None and pide(programa, tmp_path, v, np.zeros((0, 3)), [[0, 0, 0, 0, 0, 1, 1]])[0] is None


def test_deprisa(programa, tmp_path):
    """una esfera de 80 000 triangulos: 200 000 preguntas de cada clase"""
    n, m = 200, 200; a, b = np.meshgrid(np.linspace(0, np.pi, n + 1), np.linspace(0, 2 * np.pi, m, endpoint=False), indexing="ij"); v = 50 * np.c_[(np.sin(a) * np.cos(b)).ravel(), (np.sin(a) * np.sin(b)).ravel(), np.cos(a).ravel()]; i, j = [x.ravel() for x in np.meshgrid(np.arange(n), np.arange(m), indexing="ij")]; k = (j + 1) % m; f = np.r_[np.c_[i * m + j, (i + 1) * m + j, (i + 1) * m + k], np.c_[i * m + j, (i + 1) * m + k, i * m + k]]
    q = preguntas(v, 200000, 2, 5.0); q[:, :3] *= 55 / 65; r, t = pide(programa, tmp_path, v, f, q, 20000); e = np.linalg.norm(q[:, :3], axis=1); k = np.abs(e - 50) < 4.9; assert r[k, 0] == pytest.approx(np.abs(e[k] - 50), abs=0.02) and (r[np.abs(e - 50) > 5.1, 0] == -1).all(); w = np.abs(e[:20000] - 50) > 0.5; assert np.abs(r[:20000, 10][w]) == pytest.approx((e[:20000][w] < 50).astype(float), abs=0.02)
    assert t[0] < 1.0 and t[1] < 3.0 and t[2] < 3.0 and t[3] < 3.0, t
