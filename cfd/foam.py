"""Llama a OpenFOAM v2606 (openfoam/, fuera del repositorio; como se instala, en notas/openfoam.md) y lee sus resultados."""
import os, subprocess, glob
import numpy as np
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/"); FOAM = f"{RAIZ}/openfoam/v2606"; BIN = f"{FOAM}/platforms/win64MingwDPInt32Opt/bin"; CASOS = f"{RAIZ}/cfd/casos"
def entorno(): return {**os.environ, "WM_PROJECT_DIR": FOAM, "WM_PROJECT": "OpenFOAM", "WM_PROJECT_VERSION": "v2606", "FOAM_ETC": f"{FOAM}/etc", "FOAM_LIBBIN": BIN, "FOAM_APPBIN": BIN, "FOAM_SIGFPE": "false", "PATH": BIN.replace("/", "\\") + ";" + os.environ["PATH"]}
def escribe(d, ruta, texto, clase="dictionary"):
    os.makedirs(os.path.dirname(f"{d}/{ruta}"), exist_ok=True); open(f"{d}/{ruta}", "w", newline="\n").write(f"FoamFile {{version 2.0; format ascii; class {clase}; object {os.path.basename(ruta)};}}\n{texto}\n")
def corre(d, orden, admite=False):
    """lanza un programa de OpenFOAM en la carpeta d; la salida va a log.<programa>. Un fallo para todo, con las lineas del error"""
    p, *a = orden.split(); log = f"{d}/log.{p}"
    with open(log, "w") as h:
        P = subprocess.Popen([f"{BIN}/{p}.exe", *a], cwd=d, env=entorno(), stdout=h, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        while True:
            try: r = P.wait(1); break
            except subprocess.TimeoutExpired:   # un caso descontrolado sigue calculando con nan hasta el final: se para en el acto
                with open(log, "rb") as g:
                    g.seek(max(0, os.path.getsize(log) - 3000))
                    if b"residual = nan" in g.read(): P.kill(); P.wait(); raise SystemExit(f"{p} se ha descontrolado en {d}")
    if r and not admite:
        t = open(log, errors="replace").read(); i = t.find("FOAM FATAL"); raise SystemExit(f"{p} ha fallado ({r}) en {d}\n" + (t[i:i + 900] if i >= 0 else t[-900:]))
    return r
def coeficientes(d):
    """sustentacion y resistencia en cada iteracion"""
    r = sorted(glob.glob(f"{d}/postProcessing/fuerzas/*/coefficient*.dat"))[-1]; L = open(r).read().splitlines(); cab = next(l for l in reversed(L) if l.startswith("#") and "Cd" in l).lstrip("# ").split(); T = np.array([l.split() for l in L if l and l[0] != "#"], float); return T[:, cab.index("Cl")], T[:, cab.index("Cd")]
