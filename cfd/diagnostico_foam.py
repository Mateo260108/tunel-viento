"""Por que un caso no se asienta o se aleja: repite un perfil y un angulo cambiando una sola cosa cada vez. Uso: diagnostico_foam.py <perfil> <angulo> [variantes separadas por comas] [--iter 1000]
Variantes: base, lento (SIMPLE de siempre, muy amortiguado), primero (conveccion de primer orden), sincapas, curva (dos niveles mas donde la pared se curva), fina (toda la pared a la mitad)"""
import sys, re, shutil, os, time
import numpy as np
from concurrent.futures import ThreadPoolExecutor
sys.path[:0] = ["cfd"]
import perfil as P
from foam import CASOS, corre, coeficientes
def cambia(ruta, a, b): t = open(ruta).read(); assert re.search(a, t), (ruta, a); open(ruta, "w", newline="\n").write(re.sub(a, b, t))
def prueba(k, a, v, n):
    d = f"{CASOS}/d-{k}-{a:g}-{v}"; shutil.rmtree(d, ignore_errors=True); t0 = time.time(); f = P.forma(k)
    try:
        if v in ("base", "lento", "primero"): os.makedirs(f"{d}/constant"); shutil.copytree(f"{P.carpeta(k, 7)}/constant/polyMesh", f"{d}/constant/polyMesh")
        else: P.malla(d, *f, 8 if v == "fina" else 7, capas=0 if v == "sincapas" else 3, **({"curva": 2} if v == "curva" else {}))
        P.control(d, n, a); P.esquemas(d); P.campos(d, a, 8e5)
        if v == "lento": cambia(f"{d}/system/fvSolution", "consistent yes", "consistent no"); cambia(f"{d}/system/fvSolution", r"relaxationFactors \{equations \{[^}]*\}\}", "relaxationFactors {fields {p 0.3;} equations {U 0.6; k 0.4; omega 0.4;}}")
        if v == "primero": cambia(f"{d}/system/fvSchemes", r"div\(phi,U\) bounded Gauss linearUpwind grad\(U\)", "div(phi,U) bounded Gauss upwind")
        corre(d, "simpleFoam"); L, D = coeficientes(d); return f"{v:9s} Cl={L[-200:].mean():+.4f} (de {L[-200:].min():+.3f} a {L[-200:].max():+.3f}) Cd={D[-200:].mean():.4f}  {time.time() - t0:.0f} s"
    except SystemExit as e: return f"{v:9s} FALLA {str(e)[:200]}"
if __name__ == "__main__":
    V = sys.argv[3].split(",") if len(sys.argv) > 3 and sys.argv[3][0] != "-" else ["base", "lento", "primero", "sincapas", "curva", "fina"]
    with ThreadPoolExecutor(6) as E: [print(x, flush=True) for x in E.map(lambda v: prueba(sys.argv[1], float(sys.argv[2]), v, P.op("iter", 1000)), V)]
