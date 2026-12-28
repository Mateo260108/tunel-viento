"""Las piezas del encargo: de donde sale cada una y con que datos se examina. El orden es el del plan."""
import numpy as np
import dif
from dif import RAIZ, NUCLEO, captura, funcion, nucleo

T, R, U, NU, H = (0.01, 5.0, "log"), (5.0, 20000.0, "log"), (0.02, 0.2), (1e-6, 1e-3, "log"), (1.05, 6.0)
# funciones sueltas: archivo WGSL -> [(modulo, funcion, rango de cada argumento)]
FUNCIONES = {
    "sa.wgsl": [("sa", "fv1", [(1e-3, 1e3, "log")]), ("sa", "sa_tasas", [(1e-3, 1e3, "log"), (1e-6, 0.5, "log"), (0.05, 100, "log"), NU]), ("sa", "u_mas", [(1e-2, 1e5, "log")]), ("sa", "u_tau", [(1e-3, 0.3, "log"), (0.3, 5), NU])],
    "cierres.wgsl": [("cierres", "tur_H1", [H]), ("cierres", "tur_H", [(3.0, 30.0, "log")]), ("cierres", "tur_cf", [H, R]), ("cierres", "crece_n", [(2.0, 20.0), R, T]), ("cierres", "lam_roce", [(1.8, 20.0)]), ("cierres", "lam_Hs", [(1.8, 20.0)]), ("cierres", "lam_disipa", [(1.8, 20.0)]),
                     ("cierres", "lam_theta2", [(1e-4, 4.0, "log"), (2.0, 4.3), U, U, (1e-6, 1e-3, "log")]), ("cierres", "lam_avanza", [(2.0, 4.3), (1e-3, 4.0, "log"), (0.08, 0.12), (0.08, 0.12), (1e-6, 1e-4, "log")]),
                     ("cierres", "paso_capa", [T, (1.3, 12.0), (0.0, 10.0), (0.0, 1.0), (0.08, 0.12), (0.08, 0.12), (0.5, 2.0), (3e-6, 1e-4, "log"), (8.0, 9.5)])],
    "roce.wgsl": [("reparte", "roce_fino", [T, H, (0.0, 1.0), U, NU]), ("ley_medida", "u_bajo", [(1e-7, 1e-3, "log"), (1e-7, 1e-3, "log"), (2.0, 2.2), (0.01, 300, "log"), (1.5, 1.7), NU]), ("ley_medida", "roce_medido", [U, (0.01, 300, "log"), (1e-7, 1e-4, "log"), (2.0, 2.2), (1.5, 1.7), NU])]}
# nucleos: archivo WGSL -> (modulo, nucleo, listas que cambia, escenas en las que aparece)
NUCLEOS = {
    "turbia.wgsl": ("lbm", "turbia", ["chi"], ["ala"]), "lee_pared.wgsl": ("pared", "lee_pared", ["W"], ["ala", "bola"]),
    "suaviza_pared.wgsl": ("pared", "suaviza_pared", ["S", "roce"], ["ala", "bola"]), "presion_pared.wgsl": ("borde", "presion_pared", ["P"], ["ala", "bola"]), "velocidad_borde.wgsl": ("borde", "velocidad_borde", ["V"], ["ala", "bola"]),
    "avanza_capa.wgsl": ("fina", "avanza_capa", ["E2"], ["ala", "bola"]), "reparte.wgsl": ("reparte", "reparte", ["roce", "G"], ["ala", "bola"]), "ley_medida.wgsl": ("ley_medida", "ley_medida", ["roce"], ["ala_medida"]),
    "transporta.wgsl": ("sa_transporte", "transporta", ["cn"], ["ala", "bola"]), "promedia.wgsl": ("anidado", "promedia", ["g"], ["ala"]),
    "al_grueso.wgsl": ("anidado", "al_grueso", ["hc", "xc", "uc"], ["ala"]), "al_fino.wgsl": ("anidado", "al_fino", ["hf", "xf", "uf"], ["ala"]),
    "paso0.wgsl": ("lbm", "paso", ["h", "F", "M"], ["bola0"]), "paso.wgsl": ("lbm", "paso", ["h", "F", "M", "uc"], ["ala", "bola"])}
ORDEN = ["turbia.wgsl", "lee_pared.wgsl", "sa.wgsl", "suaviza_pared.wgsl", "presion_pared.wgsl", "velocidad_borde.wgsl", "cierres.wgsl", "avanza_capa.wgsl", "roce.wgsl", "reparte.wgsl", "ley_medida.wgsl", "transporta.wgsl", "promedia.wgsl", "al_grueso.wgsl", "al_fino.wgsl", "paso0.wgsl", "paso.wgsl"]
HECHAS = ("turbia.wgsl", "lee_pared.wgsl", "sa.wgsl")      # de ejemplo


def escena(cual, rng):
    """una simulacion pequena, con la pieza corrida, girada y con el aire revuelto al azar"""
    from anidado import Anidado
    from corte import soldar
    from glb import leer
    from lbm import Tunel
    from receta import RECETA
    d = rng.uniform(-0.5, 0.5, 3)
    if cual.startswith("ala"):
        v, f = soldar(*leer(str(RAIZ / "salida/perfil.glb"))[rng.choice(["curvado", "gota"])]); c = int(rng.integers(36, 56)); dx = 120 / c; v = v[:, [0, 2, 1]] * [1, -1, 1]; v = v - [0, 0, 0.5 * (v[:, 2].min() + v[:, 2].max())]; v = v + d * dx
        S = Anidado({"ala": (v, f)}, [(v[:, 0].min() - 160, v[:, 0].max() + 200, -10, 10, v[:, 2].min() - 120, v[:, 2].max() + 120)], dx, 120, 8e5, U=0.1, suelo=False, lado="periodico", ley=4, dmin=0.1, ang=float(rng.uniform(-6, 12)), plano=True, banda=8, niveles=2, esponja_mm=60.0, **RECETA, medida=int(cual == "ala_medida")); L = S.N
        if rng.random() < 0.5: S.torbellino(float(rng.uniform(0.2, 1.2)), 120.0, 0.0, 0.0)
    else:
        v, f = soldar(*leer(str(RAIZ / "salida/esfera.glb"))["esfera"]); v = np.asarray(v, float); v = v - 0.5 * (v.min(0) + v.max(0)); r = 0.5 * np.ptp(v[:, 0]); dx = 2 * r / rng.uniform(7, 10); v = v + d * dx; a = 2.2 * r; z = -1.25 * r
        S = Tunel({"bola": (v, f)}, (-a, 1.3 * a, -a, a, z, z + 2 * a), dx, 2 * r, 100 if cual == "bola0" else 2e5, U=0.08, suelo=bool(rng.random() < 0.5), lado=str(rng.choice(["simetria", "periodico"])), esponja=4, **(dict(ley=0, cs=0.0) if cual == "bola0" else dict(ley=4, **RECETA))); L = [S]
    import warp as wp
    for N in L:                                 # aire revuelto: ondas y ruido, para que ninguna direccion ni celda sea especial
        g = N.g.numpy(); x = np.stack(np.meshgrid(*map(np.arange, g.shape[1:]), indexing="ij")).astype(float); w = sum(rng.normal() * np.sin((rng.normal(size=3) * 0.5) @ x.reshape(3, -1) + rng.uniform(0, 6)) for _ in range(4)).reshape(g.shape[1:])
        q = g + 1e-3 * (w * rng.normal(size=(19, 1, 1, 1)) + 0.3 * rng.standard_normal(g.shape)) * np.abs(g).mean((1, 2, 3), keepdims=True).clip(1e-3); N.g.assign(q.astype(np.float32)); N.h.assign(q.astype(np.float32))
        if N.turb: N.chi.assign((N.chi.numpy() * np.exp(0.7 * w) + 20 * np.exp(-0.3 * N.D.numpy()) * np.exp(w)).astype(np.float32)); N.chin.assign(N.chi)
    return S


class Datos:
    """las capturas de cada escena, una vez por examen"""
    def __init__(s, semilla): s.semilla, s.d = semilla, {}
    def __getitem__(s, k):
        cual, nombre = k
        if cual not in s.d:
            for v in range(8):                  # si la simulacion se descontrola (aire revuelto y malla gruesa), otra
                rng = np.random.default_rng([s.semilla, sum(map(ord, cual)), v]); s.d[cual] = captura(lambda: escena(cual, rng), int(rng.integers(6, 14)), {q[1] for q in NUCLEOS.values() if cual in q[3]}, rng)
                if all(np.isfinite(x.numpy()).all() and np.abs(x.numpy()).max(initial=0) < 1e6 for _, _, V in s.d[cual].values() for x in V if hasattr(x, "numpy")): break
            else: raise RuntimeError(f"ninguna simulacion de la escena {cual} sale bien (semilla {s.semilla}): es un fallo del examen o del prototipo, no de la pieza")
        if nombre not in s.d[cual]: raise RuntimeError(f"la escena {cual} no usa {nombre}")
        return s.d[cual][nombre]


def examina(pieza, semilla, datos, grafica, exe):
    rng = np.random.default_rng([semilla, sum(map(ord, pieza))])
    if pieza in FUNCIONES:
        for m, n, r in FUNCIONES[pieza]: funcion(m, n, r, pieza, rng, grafica, exe)
    else:
        m, n, salen, escenas = NUCLEOS[pieza]
        for e in escenas: k, dim, vals = datos[e, n]; nucleo(k, dim, vals, salen, pieza, rng, grafica, exe)


def cabecera(pieza):
    if pieza in FUNCIONES: return "This file has only functions, no `main`. Write them with these names and arguments (all f32, wp.vec4 is vec4<f32>, wp.vec2 is vec2<f32>): " + ", ".join(f"{n} (prototipo/{m}.py)" for m, n, _ in FUNCIONES[pieza])
    m, n, salen, _ = NUCLEOS[pieza]; return f"// {n}, from prototipo/{m}.py\n" + dif.plantilla(NUCLEO(m, n), salen)
