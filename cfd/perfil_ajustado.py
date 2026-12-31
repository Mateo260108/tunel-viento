"""NACA 4412 en OpenFOAM con malla de Gmsh ajustada a la pared. Necesita ademas gmsh (pip install gmsh).
Primero la malla: python cfd/perfil_ajustado.py malla   Luego cada angulo: python cfd/perfil_ajustado.py <angulo> <sst|lm> [iteraciones]   (sst: todo turbulento; lm: con transicion)"""
import sys, os, shutil, time, re, pathlib; import numpy as np, gmsh
import foam   # OpenFOAM v2606: en openfoam/v2606 dentro del repositorio, o donde diga la variable OPENFOAM_V2606
foam.FOAM = os.environ.get("OPENFOAM_V2606", foam.FOAM).replace("\\", "/"); foam.BIN = foam.FOAM + "/platforms/win64MingwDPInt32Opt/bin"; from foam import escribe, corre, coeficientes
AQUI = pathlib.Path(__file__).resolve().parent; RE = 8e5
def naca(n=161, m=.04, p=.4, t=.12):
    x = .5 * (1 - np.cos(np.linspace(0, np.pi, n))); yt = 5 * t * (.2969 * np.sqrt(x) - .126 * x - .3516 * x ** 2 + .2843 * x ** 3 - .1036 * x ** 4); yc = np.where(x < p, m / p ** 2 * (2 * p * x - x ** 2), m / (1 - p) ** 2 * (1 - 2 * p + 2 * p * x - x ** 2)); d = np.arctan(np.where(x < p, 2 * m / p ** 2 * (p - x), 2 * m / (1 - p) ** 2 * (p - x)))
    return np.c_[x - yt * np.sin(d), yc + yt * np.cos(d)], np.c_[x + yt * np.sin(d), yc - yt * np.cos(d)]
def malla(d):
    a, b = naca(); gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0); g = gmsh.model.geo
    A = [g.addPoint(*p, 0) for p in a]; B = [A[0], *[g.addPoint(*p, 0) for p in b[1:-1]], A[-1]]; ca, cb = g.addSpline(A), g.addSpline(B)
    for c in (ca, cb): g.mesh.setTransfiniteCurve(c, 181, "Bump", .12)
    c0 = g.addPoint(.5, 0, 0); q = [g.addPoint(.5 + 50 * np.cos(t), 50 * np.sin(t), 0) for t in (0, np.pi / 2, np.pi, 1.5 * np.pi)]; arc = [g.addCircleArc(q[i], c0, q[(i + 1) % 4]) for i in range(4)]
    s = g.addPlaneSurface([g.addCurveLoop(arc), g.addCurveLoop([ca, -cb])]); g.synchronize(); f = gmsh.model.mesh.field
    x = f.add("BoundaryLayer"); f.setNumbers(x, "CurvesList", [ca, cb]); f.setNumbers(x, "FanPointsList", [A[-1]]); [f.setNumber(x, k, v) for k, v in dict(Size=2.2e-5, Ratio=1.17, Thickness=.03, Quads=1).items()]; f.setAsBoundaryLayer(x)
    dist = f.add("Distance"); f.setNumbers(dist, "CurvesList", [ca, cb]); f.setNumber(dist, "Sampling", 400); th = f.add("MathEval"); f.setString(th, "F", f"0.006+0.09*F{dist}"); w = f.add("Box"); [f.setNumber(w, k, v) for k, v in dict(VIn=.012, VOut=9, XMin=.9, XMax=2.2, YMin=-.12, YMax=.25, Thickness=6).items()]; mn = f.add("Min"); f.setNumbers(mn, "FieldsList", [th, w]); f.setAsBackgroundMesh(mn)
    for k in ("MeshSizeExtendFromBoundary", "MeshSizeFromPoints", "MeshSizeFromCurvature"): gmsh.option.setNumber("Mesh." + k, 0)
    e = g.extrude([(2, s)], 0, 0, .1, numElements=[1], recombine=True); g.synchronize(); lat = [t for k, t in e[2:]]; gmsh.model.addPhysicalGroup(3, [e[1][1]], name="aire"); gmsh.model.addPhysicalGroup(2, [s, e[0][1]], name="lados"); gmsh.model.addPhysicalGroup(2, lat[:4], name="lejos"); gmsh.model.addPhysicalGroup(2, lat[4:], name="pieza")
    gmsh.model.mesh.generate(3); gmsh.option.setNumber("Mesh.MshFileVersion", 2.2); gmsh.write(f"{d}/m.msh"); gmsh.finalize(); control(d, 1, 0); esquemas(d); corre(d, "gmshToFoam m.msh"); r = f"{d}/constant/polyMesh/boundary"; t = open(r).read()
    for n, k in (("lados", "empty"), ("pieza", "wall")): t = re.sub(rf"({n}\s*\{{\s*type\s+)patch;(\s*physicalType\s+)patch;", rf"\g<1>{k};\g<2>{k};", t)
    open(r, "w", newline="\n").write(t); corre(d, "renumberMesh -overwrite", True) if os.path.exists(foam.BIN + "/renumberMesh.exe") else None; corre(d, "checkMesh", True); t = open(f"{d}/log.checkMesh").read(); print("malla:", re.search(r"cells:\s+(\d+)", t)[1], "celdas;", re.findall(r"Max aspect.*|Mesh non-ortho.*|Max skew.*|Mesh OK|Failed.*", t), flush=True)
def control(d, n, g):
    c, s = np.cos(np.radians(g)), np.sin(np.radians(g)); escribe(d, "system/controlDict", f"""application simpleFoam; startFrom startTime; startTime 0; stopAt endTime; endTime {n}; deltaT 1; writeControl timeStep; writeInterval {n}; purgeWrite 1; writeFormat binary; writePrecision 8; timeFormat general; timePrecision 6; runTimeModifiable true;
functions {{ fuerzas {{type forceCoeffs; libs (forces); writeControl timeStep; writeInterval 1; patches (pieza); rho rhoInf; rhoInf 1; CofR (0.25 0 0); liftDir ({-s:.8g} {c:.8g} 0); dragDir ({c:.8g} {s:.8g} 0); pitchAxis (0 0 1); magUInf 1; lRef 1; Aref 0.1;}} yPlus {{type yPlus; libs (fieldFunctionObjects); writeControl writeTime;}} }}""")
def esquemas(d):
    q = " ".join(f"div(phi,{v}) bounded Gauss limitedLinear 1;" for v in ("k", "omega", "gammaInt", "ReThetat")); escribe(d, "system/fvSchemes", f"""ddtSchemes {{default steadyState;}} gradSchemes {{default cellLimited Gauss linear 1; grad(p) Gauss linear;}} divSchemes {{default none; div(phi,U) bounded Gauss linearUpwind grad(U); {q} div((nuEff*dev2(T(grad(U))))) Gauss linear;}}
laplacianSchemes {{default Gauss linear limited 0.5;}} interpolationSchemes {{default linear;}} snGradSchemes {{default limited 0.5;}} wallDist {{method meshWave;}}""")
    escribe(d, "system/fvSolution", """solvers { p {solver GAMG; smoother GaussSeidel; tolerance 1e-9; relTol 0.05;} "(U|k|omega|gammaInt|ReThetat)" {solver smoothSolver; smoother symGaussSeidel; tolerance 1e-10; relTol 0.05;} }
SIMPLE {nNonOrthogonalCorrectors 0; consistent yes;} relaxationFactors {equations {U 0.8; k 0.6; omega 0.6; gammaInt 0.6; ReThetat 0.6;}}""")
def campos(d, g, lm):
    nu = 1 / RE; u = f"({np.cos(np.radians(g)):.8g} {np.sin(np.radians(g)):.8g} 0)"; k = 1.5 * .001 ** 2; w = k / (10 * nu)
    def F(n, dim, ini, lejos, pared, cl="volScalarField"): escribe(d, f"0/{n}", f"dimensions {dim}; internalField uniform {ini}; boundaryField {{ lados {{type empty;}} lejos {{{lejos}}} pieza {{{pared}}} }}", cl)
    ent = lambda x: f"type inletOutlet; inletValue uniform {x:.6g}; value uniform {x:.6g};"
    F("U", "[0 1 -1 0 0 0 0]", u, f"type freestreamVelocity; freestreamValue uniform {u}; value uniform {u};", "type noSlip;", "volVectorField"); F("p", "[0 2 -2 0 0 0 0]", 0, "type freestreamPressure; freestreamValue uniform 0; value uniform 0;", "type zeroGradient;")
    F("k", "[0 2 -2 0 0 0 0]", f"{k:.6g}", ent(k), "type fixedValue; value uniform 1e-12;"); F("omega", "[0 0 -1 0 0 0 0]", f"{w:.6g}", ent(w), f"type omegaWallFunction; value uniform {w:.6g};"); F("nut", "[0 2 -1 0 0 0 0]", f"{10 * nu:.6g}", f"type calculated; value uniform {10 * nu:.6g};", "type calculated; value uniform 0;")
    if lm: F("gammaInt", "[0 0 0 0 0 0 0]", 1, ent(1), "type zeroGradient;"); F("ReThetat", "[0 0 0 0 0 0 0]", 1136.5, ent(1136.5), "type zeroGradient;")
    escribe(d, "constant/transportProperties", f"transportModel Newtonian; nu {nu:.8g};"); escribe(d, "constant/turbulenceProperties", f"simulationType RAS; RAS {{RASModel {'kOmegaSSTLM' if lm else 'kOmegaSST'}; turbulence on; printCoeffs off;}}")
def angulo(g, mod, n):
    t = time.time(); d = str(AQUI / f"casos/4412-{mod}-{g:+g}").replace("\\", "/"); shutil.rmtree(d, ignore_errors=True); os.makedirs(d + "/constant"); shutil.copytree(AQUI / "casos/malla/constant/polyMesh", d + "/constant/polyMesh"); control(d, n, g); esquemas(d); campos(d, g, mod == "lm"); corre(d, "simpleFoam")
    L, D = coeficientes(d); y = re.findall(r"y\+ : min = \S+, max = (\S+), average = (\S+)", open(d + "/log.simpleFoam").read()); print(f"{mod} {g:+g}: Cl={L[-300:].mean():+.4f} (de {L[-300:].min():+.4f} a {L[-300:].max():+.4f}) Cd={D[-300:].mean():.5f}  y+ {y[-1:]}  {len(L)} iteraciones, {time.time() - t:.0f} s", flush=True)
if __name__ == "__main__":
    if sys.argv[1] == "malla": d = str(AQUI / "casos/malla").replace("\\", "/"); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); malla(d)
    else: angulo(float(sys.argv[1]), sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 3000)
