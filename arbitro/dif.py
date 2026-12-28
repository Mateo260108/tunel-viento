"""Compara una pieza traducida a WGSL con el nucleo o las funciones de Warp de las que sale, con datos al azar.

Los datos salen de una simulacion pequena del prototipo (pieza, angulo, posicion y paso al azar): `captura` guarda lo que entra en cada nucleo. La tolerancia no es un numero puesto a mano: es lo que
cambia el propio prototipo cuando sus entradas se mueven en el ultimo decimal, mas el redondeo de la grafica. Los mensajes van en ingles simple: los lee Qwen4."""
import atexit, importlib.util, os, pathlib, re, shutil, subprocess, sys
RAIZ = pathlib.Path(__file__).resolve().parents[1]
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"; os.environ.setdefault("WARP_CACHE_PATH", str(RAIZ / ".tmp/warp")); os.environ.setdefault("CARGO_TARGET_DIR", str(RAIZ / "target"))
sys.path[:0] = [str(RAIZ), str(RAIZ / "herramientas"), str(RAIZ / "prototipo")]
import numpy as np
import warp as wp
wp.config.quiet = True
WGSL, TMP = RAIZ / "rust/nucleo/wgsl", RAIZ / f".tmp/arbitro-{os.getpid()}"      # carpeta propia: puede haber dos a la vez
atexit.register(shutil.rmtree, TMP, True)
BIEN = 0.998            # parte de los valores que tiene que coincidir: en algun caso limite (un `if` justo en el borde) 32 bits deciden distinto


PERFECTA = False        # solo para probar el arbitro: en vez de la traduccion, el propio prototipo con otro redondeo, que tiene que aprobar siempre


class Mal(Exception):
    """La pieza no pasa: el mensaje dice que y donde."""


# --- de Warp a bufferes planos
def es_lista(t): return isinstance(t, wp.array) or hasattr(t, "ndim") and hasattr(t, "dtype")
def llano(a): x = a.numpy(); return x.astype(np.int32 if x.dtype.kind in "iu" else np.float32).ravel()
def ancho(a): return int(np.prod(a.numpy().shape[a.ndim:])) if a.numpy().ndim > a.ndim else 1
def forma(a): return [*a.shape, 1, 1, 1, 1][:4]


def escalares(args):
    """[(nombre, valor, entero)] de los argumentos que no son listas; las estructuras, campo a campo y en orden"""
    r = []
    for n, tipo, v in args:
        if es_lista(tipo): continue
        campos = getattr(tipo, "vars", None)
        for c, t, x in ([(f"{n}.{k}", q.type, getattr(v, k)) for k, q in campos.items()] if campos else [(n, tipo, v)]):
            ent = "int" in getattr(t, "__name__", "") or getattr(t, "__name__", "").endswith("i") or t is int
            if hasattr(x, "__len__"): r += [(f"{c}[{i}]", float(q), ent) for i, q in enumerate(x)]
            else: r.append((c, float(x), ent))
    return r


def firma(k): return [(a.label, a.type) for a in k.adj.args]


def plantilla(k, salen):
    """la cabecera WGSL exacta de la pieza: enlaces, que hay en cada numero y como se recorren las listas"""
    d = {n: t for n, t in firma(k)}; L = ["@group(0) @binding(0) var<storage, read> DIM: array<i32>;   // DIM[0] = number of threads; DIM[1..4] = launch dimensions", "@group(0) @binding(1) var<storage, read> PAR: array<f32>;   // the arguments that are not arrays, in order:"]
    e = []; i = 0
    for n, t in d.items():
        if es_lista(t): continue
        for c, q in ([(f"{n}.{x}", y.type) for x, y in t.vars.items()] if hasattr(t, "vars") else [(n, t)]):
            m = getattr(q, "_length_", 1); ent = "int" in q.__name__ or q.__name__.endswith("i"); e += [f"//   PAR[{i + j}] = {c}{f'[{j}]' if m > 1 else ''}{' (integer: use i32(...))' if ent else ''}" for j in range(m)]; i += m
    L += e or ["//   (none)"]
    for j, (n, t) in enumerate((n, t) for n, t in d.items() if es_lista(t)):
        q = t.dtype; a = int(np.prod(getattr(q, "_shape_", (1,)))) if hasattr(q, "_shape_") else 1; ent = "int" in q.__name__ or q.__name__.endswith("i"); s = [f"DIM[{5 + 4 * j + x}]" for x in range(t.ndim)]
        ind = "i"
        for x in range(1, t.ndim): ind = f"({ind}) * {s[x]} + {'ijkl'[x]}"
        L.append(f"@group(0) @binding({2 + j}) var<storage, {'read_write' if n in salen else 'read'}> {n}: array<{'i32' if ent else 'f32'}>;   // {t.ndim}d of {q.__name__}, shape ({', '.join(s)}); element [{', '.join('ijkl'[:t.ndim])}] starts at " + (f"{a} * ({ind})" if a > 1 else ind))
    return "\n".join(L) + "\n\n@compute @workgroup_size(64)\nfn main(@builtin(global_invocation_id) id: vec3<u32>) {\n    let t = i32(id.x);   // number of the thread: wp.tid() when the launch has 1 dimension. With 3 dimensions: x = t / (DIM[2] * DIM[3]), y = (t / DIM[3]) % DIM[2], z = t % DIM[3]\n    if (t >= DIM[0]) { return; }\n}\n"


# --- la grafica
def programa():
    from rust import cargo, destino
    r = cargo("build", "-q", "--release", "--offline", "-p", "corre", cwd=RAIZ, capture_output=True, text=True, encoding="utf-8")
    if r.returncode: raise SystemExit("cannot build rust/corre (it is not your file):\n" + r.stderr[-1500:])
    return destino() / "release/corre.exe"


def fuente(nombre, vistos=None):
    """el WGSL de una pieza con los que pide en su primera linea: // usa: sa.wgsl cierres.wgsl"""
    vistos = [] if vistos is None else vistos; f = WGSL / nombre
    if not f.is_file(): raise Mal(f"rust/nucleo/wgsl/{nombre} does not exist yet")
    t = f.read_text("utf-8"); m = re.match(r"\s*//\s*usa:\s*(.+)", t); r = ""
    for q in (m[1].split() if m else []):
        if q not in vistos: vistos.append(q); r += fuente(q, vistos) + "\n"
    return r + t


def lanza(texto, bufs, total, grafica, exe):
    """bufs: [(datos, sale)]. Devuelve los que salen."""
    TMP.mkdir(parents=True, exist_ok=True); (TMP / "pieza.wgsl").write_text(texto, "utf-8", newline="\n"); L = [str(TMP / "pieza.wgsl"), grafica, f"{(total + 63) // 64} 1 1"]
    for k, (x, sale) in enumerate(bufs): (TMP / f"b{k}").write_bytes(x.tobytes() or bytes(4)); L.append(f"{k} {'rw' if sale else 'r'} {TMP / f'b{k}'}")
    (TMP / "orden.txt").write_text("\n".join(L), "utf-8"); r = subprocess.run([str(exe), str(TMP / "orden.txt")], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
    if r.returncode: raise Mal((r.stdout + r.stderr)[-1800:])
    return [np.frombuffer((TMP / f"b{k}").read_bytes(), x.dtype) for k, (x, sale) in enumerate(bufs) if sale]


# --- la comparacion
def compara(nombre, ref, ruido, dado, antes, comp):
    """ref, dado, antes: (n, comp) valores. ruido: cuanto cambia la referencia con las entradas movidas en el ultimo decimal"""
    ref, ruido, dado, antes = (np.asarray(x, np.float64).reshape(-1, comp) for x in (ref, ruido, dado, antes)); f = np.isfinite(ref) & np.isfinite(ruido); a = np.where(f, np.abs(ref), 0); esc = np.array([np.sqrt((a[:, c] ** 2).sum() / max((a[:, c] > 0).sum(), 1)) for c in range(comp)])
    lim = 20 * ruido + 1e-4 * a + 1e-7 * esc + 1e-30; bien = np.abs(dado - ref) <= lim; vivo = f & ((np.abs(ref - antes) > lim) | ~(np.abs(dado - antes) <= lim)); bien |= ~f
    for w, que in ((vivo, "of the values that this kernel changes"), (f, "of all the values")):
        if w.any() and (w & ~bien).sum() > max(2, (1 - BIEN) * w.sum()):
            mal = np.argwhere(w & ~bien); e = np.where(w & ~bien, np.nan_to_num(np.abs(dado - ref) / lim, nan=np.inf), 0); m = np.unravel_index(e.argmax(), e.shape); L = [f"{nombre}: only {100 * bien[w].mean():.2f} % {que} are right (needed {100 * BIEN:.1f} %). Element, component: yours | reference | value before"]
            for i, c in [m, *mal[:: max(1, len(mal) // 5)][:5]]: L.append(f"  [{i}], {c}: {dado[i, c]:.7g} | {ref[i, c]:.7g} | {antes[i, c]:.7g}")
            raise Mal("\n".join(L))
    return bool(vivo.any())


def mueve(x, rng, e=2e-7): return x if x.dtype.kind in "iu" else (x * (1 + e * rng.choice([-1.0, 1.0], x.shape))).astype(x.dtype)


def copia(v, f=None): return wp.array(f(v.numpy()) if f else v.numpy().copy(), dtype=v.dtype, ndim=v.ndim, device="cpu") if isinstance(v, wp.array) else v


def nucleo(k, dim, vals, salen, archivo, rng, grafica, exe, ruidos=3):
    """la pieza `archivo` contra el nucleo de Warp `k`, con esas entradas"""
    F = firma(k); nom = [n for n, _ in F]; listas = [i for i, v in enumerate(vals) if isinstance(v, wp.array)]; sal = [i for i in listas if nom[i] in salen]
    def corre(V): wp.launch(k, dim=dim, inputs=V, device="cpu"); return [V[i].numpy().astype(np.float64) for i in sal]
    ref = corre([copia(v) for v in vals]); ru = [np.zeros_like(r) for r in ref]
    for _ in range(ruidos):
        for r, a, b in zip(ru, corre([copia(v, lambda x: mueve(x, rng)) for v in vals]), ref): np.maximum(r, np.nan_to_num(np.abs(a - b), nan=np.inf), out=r)
    dims = [*(dim if isinstance(dim, tuple) else (dim,)), 1, 1, 1, 1][:4]; total = int(np.prod(dims)); D = np.array([total, *dims, *[x for i in listas for x in forma(vals[i])]], np.int32); P = np.array([v for _, v, _ in escalares([(n, t, v) for (n, t), v in zip(F, vals)])] or [0.0], np.float32)
    if PERFECTA: dado = [x.ravel() for x in corre([copia(v, lambda x: mueve(x, rng, 1.2e-7)) for v in vals])]
    else: dado = lanza(fuente(archivo), [(D, False), (P, False), *[(llano(vals[i]), i in sal) for i in listas]], total, grafica, exe)
    if not any([compara(nom[i], r, u, d, vals[i].numpy().astype(np.float64), ancho(vals[i])) for i, r, u, d in zip(sal, ref, ru, dado)]): raise Mal(f"{archivo}: this case changes nothing, so it proves nothing (this is a problem of the exam, not yours)")


def funcion(modulo, nombre, rangos, archivo, rng, grafica, exe, n=4096):
    """una funcion suelta, sobre una tabla de argumentos al azar. rangos: (minimo, maximo[, "log"]) por argumento; los vec4 gastan cuatro"""
    f = getattr(__import__(modulo), nombre); E = np.empty((n, len(rangos)), np.float32)
    for j, (a, b, *lg) in enumerate(rangos): E[:, j] = np.exp(rng.uniform(np.log(a), np.log(b), n)) if lg else rng.uniform(a, b, n)
    tipos = [getattr(t, "__name__", str(t)) for t in f.input_types.values()]; j = 0; aw, ag = [], []
    for t in tipos:
        m = int(re.search(r"vec(\d)", t)[1]) if "vec" in t else 1; ix = [f"e[i, {j + q}]" for q in range(m)]; ig = [f"e[{len(rangos)} * i + {j + q}]" for q in range(m)]; j += m
        aw.append(f"wp.vec{m}({', '.join(ix)})" if m > 1 else ix[0]); ag.append(f"vec{m}<f32>({', '.join(ig)})" if m > 1 else ig[0])
    sale = SALE.get(nombre, 1); w = "\n".join([f"    s[i, {q}] = r{f'[{q}]' if sale > 1 else ''}" for q in range(sale)])
    TMP.mkdir(parents=True, exist_ok=True); py = TMP / f"tabla_{nombre}.py"; py.write_text(f"import warp as wp\nfrom {modulo} import {nombre} as f\n\n@wp.kernel\ndef tabla(e: wp.array(dtype=float, ndim=2), s: wp.array(dtype=float, ndim=2)):\n    i = wp.tid()\n    r = f({', '.join(aw)})\n{w}\n", "utf-8")      # en un archivo: Warp lee el codigo fuente
    esp = importlib.util.spec_from_file_location(py.stem, py); M = importlib.util.module_from_spec(esp); sys.modules[py.stem] = M; esp.loader.exec_module(M); k = M.tabla
    def corre(X): s = wp.zeros((n, sale), dtype=float, device="cpu"); wp.launch(k, dim=n, inputs=[wp.array(X, dtype=float, ndim=2, device="cpu"), s], device="cpu"); return s.numpy().astype(np.float64)
    ref = corre(E); ru = np.zeros_like(ref)
    for _ in range(3): np.maximum(ru, np.nan_to_num(np.abs(corre(mueve(E, rng)) - ref), nan=np.inf), out=ru)
    g = "" if PERFECTA else fuente(archivo) + f"\n@group(0) @binding(0) var<storage, read> e: array<f32>;\n@group(0) @binding(1) var<storage, read_write> s: array<f32>;\n@compute @workgroup_size(64)\nfn main(@builtin(global_invocation_id) id: vec3<u32>) {{\n    let i = id.x; if (i >= {n}u) {{ return; }}\n    let r = {nombre}({', '.join(ag)});\n" + "".join(f"    s[{sale}u * i + {q}u] = r{f'[{q}]' if sale > 1 else ''};\n" for q in range(sale)) + "}\n"
    nada = np.full((n, sale), 12345.0, np.float32)
    if PERFECTA: dado = corre(mueve(E, rng, 1.2e-7))
    else: dado, = lanza(g, [(E.ravel(), False), (nada.ravel(), True)], n, grafica, exe)
    compara(nombre, ref, ru, dado, nada, sale)


def NUCLEO(modulo, nombre): return getattr(__import__(modulo), nombre)


SALE = dict(sa_tasas=2, paso_capa=4)      # cuantos numeros devuelve cada funcion, si no es uno


# --- datos: lo que entra en cada nucleo en una simulacion pequena
AGUJEROS = ("lee_pared", "suaviza_pared", "presion_pared", "velocidad_borde", "avanza_capa", "transporta")      # nucleos que miran si la vecina es solida o cae fuera: en piezas lisas eso casi no pasa


def revuelve(k, vals, rng):
    """copia de las entradas, con todo movido un 2 % y, donde toca, casos raros: capas en cualquier estado, celdas solidas sueltas y celdas de pared en los bordes"""
    r = [copia(v, lambda x: mueve(x, rng, 0.02)) for v in vals]; q = {n: v for (n, _), v in zip(firma(k), r)}; n = k.key.split(".")[-1]
    if "E" in q: m = q["E"].shape[0]; q["E"].assign(np.c_[np.exp(rng.uniform(-4, 1, m)), rng.uniform(1.2, 7, m), rng.uniform(0, 10, m), rng.random(m) < 0.5].astype(np.float32))
    if n == "paso": r[-2:] = [1, 1]             # media y fuerza: que examine tambien lo que solo se calcula al medir
    if n == "turbia": q["G"].assign(np.exp(rng.uniform(-3, 5, q["G"].numpy().shape)).astype(np.float32))
    if n in AGUJEROS:
        b = q["bid"].numpy().copy(); w = b == -1; b[w & (rng.random(b.shape) < 0.06)] = -2; b[w & (b == -1) & (rng.random(b.shape) < 0.03)] = -5; q["bid"].assign(b)
        if "lista" in q: l = q["lista"].numpy().copy(); w = rng.random(len(l)) < 0.15; l[w] = np.stack([rng.choice([0, min(1, s - 1), s // 2, max(s - 2, 0), s - 1], w.sum()) for s in b.shape], 1) if w.any() else l[w]; q["lista"].assign(l)
    return r


def tapada(T, dim, inputs):
    """si es una orden sobre la pared de una malla gruesa que la fina tapa casi entera: ahi todo da cero y el caso no prueba nada. Las celdas tapadas las pone `revuelve`"""
    if isinstance(dim, tuple) or not hasattr(T, "_paso"): return False
    return any(N.nb == dim and any(x is N.lista or x is N.S for x in inputs) and (N.bid.numpy()[tuple(N.lista.numpy()[:N.nb].T)] >= 0).mean() < 0.5 for N in T.N)


def captura(monta, pasos, quiero, rng):
    """corre `monta()` y guarda, de cada nucleo de `quiero`, las entradas de una llamada al azar: {nombre: (nucleo, dim, valores)}"""
    vistas, r, lanzar = {}, {}, wp.launch
    def espia(kernel, dim, inputs=(), *a, **k):
        n = getattr(kernel, "key", "").split(".")[-1]
        if n in quiero and T and not tapada(T, dim, inputs):
            vistas[n] = vistas.get(n, 0) + 1
            if (vistas[n] > 2 or n == "promedia") and rng.random() < 1 / max(1, vistas[n] - 2): r[n] = (kernel, dim, revuelve(kernel, inputs, rng))      # las dos primeras no valen: aun no hay nada medido. Las demas, con la misma probabilidad
        return lanzar(kernel, dim, inputs, *a, **k)
    T = None; wp.launch = espia
    try:
        T = monta()
        if hasattr(T, "_paso"):                  # sin `avanza`: graba las ordenes y no las ejecuta en el momento, y aqui hacen falta los datos de cada paso
            for N in T.N: N.M = wp.zeros(tuple(N.n), dtype=wp.vec4)
            for _ in range(pasos): T._paso(0, True, True)
            for N in T.N: wp.launch(NUCLEO("anidado", "promedia"), dim=tuple(N.n), inputs=[N.g, N.h, N.bid])
        else: T.avanza(pasos, True, True)
    finally: wp.launch = lanzar
    return r
