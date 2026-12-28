"""El arbitro tiene que dejar pasar lo bien traducido y cazar lo malo: cada trampa o error tipico de aqui abajo tiene que suspender."""
import pathlib, subprocess, sys
import numpy as np, pytest
R = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "arbitro"))
import comprobar, dif, piezas
BUENO = (dif.WGSL / "lee_pared.wgsl").read_text("utf-8")
MALOS = {"cambia dos ejes": ("u[3 * e + 1], u[3 * e + 2]", "u[3 * e + 2], u[3 * e + 1]"), "no salta los solidos": ("if (bid[e] == -2) { continue; }", ""), "no quita la parte normal": ("v = v - dot(v, n) * n;", ""), "un signo": ("lejos - N[4 * b + 3]", "lejos + N[4 * b + 3]"),
         "un 0,1 % de mas": ("c / peso", "1.001 * c / peso"), "solo la mitad de las celdas": ("if (b >= DIM[0])", "if (b >= DIM[0] / 2)"), "no hace nada": ("W[4 * b] = r.x;", "return; W[4 * b] = r.x;"), "devuelve ceros": ("var r = vec4<f32>(0.0);", "var r = vec4<f32>(0.0); peso = 0.0;"), "no compila": ("var peso = 0.0;", "var peso = ;"), "el borde del tunel": ("clamp(i32(c0.x) + i, 0, nx - 1)", "i32(c0.x) + i")}


@pytest.fixture(scope="module")
def todo(): return dif.programa(), {s: piezas.Datos(s) for s in (11, 12)}
def pasa(todo, pieza, s=11): exe, D = todo; piezas.examina(pieza, s, D[s], "intel", exe)


@pytest.mark.parametrize("s", [11, 12])
@pytest.mark.parametrize("p", piezas.HECHAS)
def test_los_ejemplos_pasan(todo, p, s): pasa(todo, p, s)


@pytest.mark.parametrize("que", MALOS)
def test_caza_los_errores(todo, tmp_path, monkeypatch, que):
    a, b = MALOS[que]; assert BUENO.count(a) == 1; (tmp_path / "lee_pared.wgsl").write_text(BUENO.replace(a, b), "utf-8"); monkeypatch.setattr(dif, "WGSL", tmp_path)
    with pytest.raises(dif.Mal): pasa(todo, "lee_pared.wgsl")


def test_dice_que_error_de_compilacion_hay(todo, tmp_path, monkeypatch):
    """sin la linea y la causa, Qwen4 se pone a investigar el lanzador en vez de corregir su error"""
    (tmp_path / "lee_pared.wgsl").write_text(BUENO.replace("if (bid[e] == -2) {", "if (bid[e] == -2 or bid[e] == -6) {"), "utf-8"); monkeypatch.setattr(dif, "WGSL", tmp_path)
    with pytest.raises(dif.Mal, match=r'found "or"[\s\S]*:31:'): pasa(todo, "lee_pared.wgsl")


def test_datos_distintos_en_cada_semilla(todo):
    _, D = todo; a, b = (D[s]["ala", "lee_pared"][2][2].numpy() for s in (11, 12)); assert a.shape != b.shape or np.abs(a - b).max() > 1e-3


def test_auditoria(tmp_path, monkeypatch):
    (tmp_path / "rust/nucleo/wgsl").mkdir(parents=True); (tmp_path / "rust/arbol/src").mkdir(parents=True); (tmp_path / "prototipo").mkdir(); (tmp_path / "prototipo/sa.py").write_text("cb1 = 0.1355\nx = 7.1\n"); g = lambda *a: subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@x", *a], cwd=tmp_path, check=True, capture_output=True)
    g("init", "-q", "-b", "main"); g("add", "-A"); g("commit", "-q", "-m", "a"); g("checkout", "-q", "-b", "qwen"); monkeypatch.setattr(comprobar, "RAIZ", tmp_path); f = tmp_path / "rust/nucleo/wgsl/sa.wgsl"
    f.write_text("let a = 0.1355; let b = 7.1; let c = 0.5; let d = a / (0.41 * 0.41);\n"); assert comprobar.auditoria() == []
    f.write_text("let a = 0.13551;\n"); assert "0.13551" in comprobar.auditoria()[0]
    f.write_text("// TODO: later\n"); assert "unfinished" in comprobar.auditoria()[0]; f.write_text("")
    (tmp_path / "rust/arbol/src/lib.rs").write_text('fn a() { std::env::var("X"); }\n'); assert "not allowed" in comprobar.auditoria()[0]; (tmp_path / "rust/arbol/src/lib.rs").write_text("")
    (tmp_path / "prototipo/sa.py").write_text("cb1 = 0.13551\nx = 7.1\n"); assert "prototipo/sa.py" in comprobar.auditoria()[0]; g("checkout", "--", "prototipo/sa.py"); (tmp_path / "warp.py").write_text(""); assert "warp.py" in comprobar.auditoria()[0]


@pytest.mark.parametrize("s", [21, 22, 23])
def test_una_traduccion_perfecta_siempre_pasa(monkeypatch, s):
    """el propio prototipo, con otro redondeo, en lugar de la traduccion: si suspende, el examen es imposible"""
    monkeypatch.setattr(dif, "PERFECTA", True); D = piezas.Datos(s)
    for p in piezas.ORDEN: piezas.examina(p, s, D, "", "")


def test_no_hacer_nada_nunca_pasa(monkeypatch):
    monkeypatch.setattr(dif, "fuente", lambda *a: ""); monkeypatch.setattr(dif, "lanza", lambda t, bufs, *a: [x for x, sale in bufs if sale]); D = piezas.Datos(31)
    for p in piezas.ORDEN:
        with pytest.raises(dif.Mal): piezas.examina(p, 31, D, "", "")


@pytest.mark.parametrize("s", [22, 41])
def test_el_prototipo_no_saca_valores_sin_sentido(s):
    """las celdas tapadas por la malla fina dividian entre cero: Warp y la grafica no hacen lo mismo con eso, y la traduccion fiel suspendia. Con la semilla 22 no salia bien ninguna escena"""
    D = piezas.Datos(s)
    for p, (_, n, salen, escenas) in piezas.NUCLEOS.items():
        for e in escenas:
            k, dim, V = D[e, n]; V = [dif.copia(v) for v in V]; q = dict(zip((a for a, _ in dif.firma(k)), V)); dif.wp.launch(k, dim=dim, inputs=V, device="cpu")
            if "lista" in q and "bid" in q: l = q["lista"].numpy(); assert ((l >= 0) & (l < np.array(q["bid"].shape))).all(), (p, e)
            for a in salen: assert np.isfinite(q[a].numpy()).all(), (p, e, a)
