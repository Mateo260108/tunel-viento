"""Un perfil de Sculta en OpenFOAM, en dos dimensiones y con la cuerda = 1 y el viento = 1 (criterio en notas/openfoam.md).
Uso: perfil.py <filo|romo|gurney_1|gurney_2|curvado|gota> <angulos separados por comas> [--nivel 7] [--iter 1500] [--rehacer]     (el examen entero: examen_foam.py)
     suelo:<h>  el 4412 invertido, 4 grados, a h cuerdas de un suelo que se mueve con el viento (suelo:no, lejos de todo); su angulo es 0
     --nivel: celdas de 1/2^nivel de la cuerda en la superficie (las aristas, un nivel mas finas). La malla se hace una vez por perfil y nivel; el angulo se da girando el viento.
Deja cfd/casos/<perfil>-<nivel>/ (fuera del repositorio) y escribe una linea por angulo en cfd/resultados.txt"""
import sys, os, shutil, struct, time, re
import numpy as np
sys.path[:0] = ["herramientas", "cfd"]
from glb import leer
from corte import soldar
from foam import escribe, corre, CASOS, coeficientes
def op(n, d): return type(d)(sys.argv[sys.argv.index("--" + n) + 1]) if "--" + n in sys.argv else d
def forma(k):
    """vertices con la cuerda = 1, x hacia atras, z hacia arriba, y a lo ancho"""
    if k.startswith("suelo"): v, f = forma("curvado"); g = np.radians(4); v = v * [1, 1, -1]; return np.c_[v[:, 0] * np.cos(g) - v[:, 2] * np.sin(g), v[:, 1], v[:, 0] * np.sin(g) + v[:, 2] * np.cos(g)], f[:, ::-1]
    v, f = soldar(*leer("salida/perfil.glb" if k in ("curvado", "gota") else "salida/examen-canto.glb")[k]); v = v[:, [0, 2, 1]] * [1, -1, 1] - [0, 0, dict(curvado=90, romo=40, gurney_1=80, gurney_2=120).get(k, 0)]; return v / 120, f
def stl(ruta, v, f, nom):
    t = v[f].astype("<f4"); n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-30)[:, None]
    with open(ruta, "w") as h:
        h.write(f"solid {nom}\n"); h.writelines(f"facet normal {a[0]:.6g} {a[1]:.6g} {a[2]:.6g}\nouter loop\n" + "".join(f"vertex {p[0]:.8g} {p[1]:.8g} {p[2]:.8g}\n" for p in q) + "endloop\nendfacet\n" for a, q in zip(n, t)); h.write(f"endsolid {nom}\n")
B = 0.125                                                    # celda de fondo junto al perfil: 1/8 de cuerda
def malla(d, v, f, nivel, capas=3, hueco=None, curva=0):
    """fondo graduado de 40 x 40 cuerdas y una celda de ancho, refinado con snappyHexMesh; luego se queda una sola capa (dos dimensiones)"""
    for s in ("constant/triSurface", "system", "0.orig"): os.makedirs(f"{d}/{s}", exist_ok=True)
    y0 = -0.7; stl(f"{d}/constant/triSurface/pieza.stl", v, f, "pieza"); L = nivel - 3
    X, Z = [-20, -1.5, 3, 24], [-20, -1.5, 1.5, 20]; nx, nz = [22, 36, 24], [22, 24, 22]; q = [1 / 14, 1, 16]; qz = [1 / 14, 1, 14]; bajo = -0.3
    if hueco is not None: z0 = v[:, 2].min() - hueco; Z, nz, qz, bajo = [z0, z0 + 3, z0 + 20], [24, 22], [1, 14], z0 - 1
    m = len(nz)
    V = [(x, y, z) for y in (y0, y0 + B) for z in Z for x in X]; i = lambda a, c, y: a + 4 * c + 4 * (m + 1) * y
    bl = "\n".join(f"hex ({i(a, c, 0)} {i(a + 1, c, 0)} {i(a + 1, c, 1)} {i(a, c, 1)} {i(a, c + 1, 0)} {i(a + 1, c + 1, 0)} {i(a + 1, c + 1, 1)} {i(a, c + 1, 1)}) ({nx[a]} 1 {nz[c]}) simpleGrading ({q[a]:.6g} 1 {qz[c]:.6g})" for a in range(3) for c in range(m))
    F = lambda L: " ".join("(" + " ".join(map(str, l)) + ")" for l in L)
    lejos = [(i(0, c, 0), i(0, c, 1), i(0, c + 1, 1), i(0, c + 1, 0)) for c in range(m)] + [(i(3, c, 0), i(3, c + 1, 0), i(3, c + 1, 1), i(3, c, 1)) for c in range(m)] + [(i(a, m, 0), i(a, m, 1), i(a + 1, m, 1), i(a + 1, m, 0)) for a in range(3)]; abajo = [(i(a, 0, 0), i(a + 1, 0, 0), i(a + 1, 0, 1), i(a, 0, 1)) for a in range(3)]; lejos += abajo if hueco is None else []; piso = '' if hueco is None else f'suelo {{type wall; faces ({F(abajo)});}}'
    del_, atr = [(i(a, c, 0), i(a, c + 1, 0), i(a + 1, c + 1, 0), i(a + 1, c, 0)) for a in range(3) for c in range(m)], [(i(a, c, 1), i(a + 1, c, 1), i(a + 1, c + 1, 1), i(a, c + 1, 1)) for a in range(3) for c in range(m)]
    escribe(d, "system/blockMeshDict", "scale 1;\nvertices (" + " ".join(f"({x:g} {y:g} {z:g})" for x, y, z in V) + f");\nblocks ({bl});\nedges ();\nboundary (lejos {{type patch; faces ({F(lejos)});}} {piso} delante {{type patch; faces ({F(del_)});}} detras {{type patch; faces ({F(atr)});}});")
    escribe(d, "system/surfaceFeatureExtractDict", "pieza.stl {extractionMethod extractFromSurface; extractFromSurfaceCoeffs {includedAngle 150;} writeObj no;}")
    escribe(d, "system/snappyHexMeshDict", f"""castellatedMesh true; snap true; addLayers {'true' if capas else 'false'};
geometry {{ pieza.stl {{type triSurfaceMesh; name pieza;}} cerca {{type searchableBox; min (-0.25 -9 {bajo:.5f}); max (1.6 9 0.35);}} estela {{type searchableBox; min (0.95 -9 -0.12); max (1.15 9 0.12);}} }}
castellatedMeshControls {{ maxLocalCells 20000000; maxGlobalCells 30000000; minRefinementCells 0; nCellsBetweenLevels 6; resolveFeatureAngle 30; allowFreeStandingZoneFaces true; locationInMesh (-3.013 {y0 + B / 2 + 0.0013:.5f} {Z[0] + 1.217 if hueco is not None else 0.217:.5f});
 features ({{file "pieza.eMesh"; level {L + 1};}}); refinementSurfaces {{ pieza {{level ({L} {L + curva}); patchInfo {{type wall;}}}} }} refinementRegions {{ cerca {{mode inside; levels ((1E15 {max(L - 2, 1)}));}} estela {{mode inside; levels ((1E15 {L - 1}));}} }} }}
snapControls {{ nSmoothPatch 3; tolerance 2.0; nSolveIter 100; nRelaxIter 8; nFeatureSnapIter 15; implicitFeatureSnap false; explicitFeatureSnap true; multiRegionFeatureSnap false; }}
addLayersControls {{ relativeSizes true; layers {{ pieza {{nSurfaceLayers {capas or 1};}} }} expansionRatio 1.25; finalLayerThickness 0.5; minThickness 0.05; nGrow 0; featureAngle 130; slipFeatureAngle 30; nRelaxIter 5; nSmoothSurfaceNormals 1; nSmoothNormals 3; nSmoothThickness 10; maxFaceThicknessRatio 0.5; maxThicknessToMedialRatio 0.3; minMedialAxisAngle 90; nBufferCellsNoExtrude 0; nLayerIter 50; }}
meshQualityControls {{ maxNonOrtho 65; maxBoundarySkewness 20; maxInternalSkewness 4; maxConcave 80; minVol 1e-16; minTetQuality 1e-30; minArea -1; minTwist 0.02; minDeterminant 0.001; minFaceWeight 0.05; minVolRatio 0.01; minTriangleTwist -1; nSmoothScale 4; errorReduction 0.75; relaxed {{maxNonOrtho 75;}} }}
mergeTolerance 1e-6;""")
    escribe(d, "system/extrudeMeshDict", 'constructFrom patch; sourceCase "."; sourcePatches (delante); exposedPatchName detras; flipNormals false; extrudeModel linearDirection; nLayers 1; expansionRatio 1; linearDirectionCoeffs {direction (0 -1 0); thickness 0.1;} mergeFaces false; mergeTol 0;')
    escribe(d, "system/createPatchDict", "pointSync false; patches ({name lados; patchInfo {type empty;} constructFrom patches; patches (delante detras);});")
    control(d, 1); esquemas(d)
    for x in ("blockMesh", "surfaceFeatureExtract", "snappyHexMesh -overwrite", "extrudeMesh", "createPatch -overwrite", "checkMesh"): corre(d, x)
def control(d, n, ang=0.0, cada=0):
    c, s = np.cos(np.radians(ang)), np.sin(np.radians(ang))
    escribe(d, "system/controlDict", f"""application simpleFoam; startFrom startTime; startTime 0; stopAt endTime; endTime {n}; deltaT 1; writeControl timeStep; writeInterval {cada or n}; purgeWrite 1; writeFormat binary; writePrecision 8; writeCompression off; timeFormat general; timePrecision 6; runTimeModifiable true;
functions {{ fuerzas {{type forceCoeffs; libs (forces); writeControl timeStep; writeInterval 1; patches (pieza); rho rhoInf; rhoInf 1; CofR (0.25 0 0); liftDir ({-s:.8g} 0 {c:.8g}); dragDir ({c:.8g} 0 {s:.8g}); pitchAxis (0 1 0); magUInf 1; lRef 1; Aref 0.1;}} yPlus {{type yPlus; libs (fieldFunctionObjects); writeControl writeTime;}} }}""")
def esquemas(d):
    escribe(d, "system/fvSchemes", """ddtSchemes {default steadyState;} gradSchemes {default Gauss linear; grad(U) cellLimited Gauss linear 1; grad(k) cellLimited Gauss linear 1; grad(omega) cellLimited Gauss linear 1;}
divSchemes {default none; div(phi,U) bounded Gauss linearUpwind grad(U); div(phi,k) bounded Gauss limitedLinear 1; div(phi,omega) bounded Gauss limitedLinear 1; div((nuEff*dev2(T(grad(U))))) Gauss linear; div(div(phi,U)) Gauss linear;}
laplacianSchemes {default Gauss linear limited 0.5;} interpolationSchemes {default linear;} snGradSchemes {default limited 0.5;} wallDist {method meshWave;}""")
    escribe(d, "system/fvSolution", """solvers { p {solver GAMG; smoother GaussSeidel; tolerance 1e-9; relTol 0.05;} Phi {$p; relTol 0.01;} "(U|k|omega)" {solver smoothSolver; smoother symGaussSeidel; tolerance 1e-10; relTol 0.05;} }
SIMPLE {nNonOrthogonalCorrectors 0; consistent yes;} potentialFlow {nNonOrthogonalCorrectors 10;} relaxationFactors {equations {U 0.9; k 0.7; omega 0.7;}}""")
def campos(d, ang, re, suelo=False):
    """aire limpio: turbulencia del 0,1 % y viscosidad turbulenta un quinto de la del aire; el modelo es turbulento desde el morro, como en un ensayo con cinta"""
    u = f"({np.cos(np.radians(ang)):.8g} 0 {np.sin(np.radians(ang)):.8g})"; k = 1.5 * 0.001 ** 2; w = k / (0.2 / re)
    piso = {"U": "type fixedValue; value uniform (1 0 0);", "nut": "type nutkWallFunction; value uniform 0;"}   # el suelo va a la velocidad del viento: su funcion de pared no puede depender de la velocidad relativa, que alli es cero
    F = lambda n, dim, ini, lejos, pared, cl="volScalarField": escribe(d, f"0/{n}", f"dimensions {dim}; internalField uniform {ini}; boundaryField {{ lados {{type empty;}} lejos {{{lejos}}} pieza {{{pared}}} " + (f"suelo {{{piso.get(n, pared)}}}" if suelo else "") + " }", cl)
    F("U", "[0 1 -1 0 0 0 0]", u, f"type freestreamVelocity; freestreamValue uniform {u}; value uniform {u};", "type noSlip;", "volVectorField")
    F("p", "[0 2 -2 0 0 0 0]", 0, "type freestreamPressure; freestreamValue uniform 0; value uniform 0;", "type zeroGradient;")
    F("k", "[0 2 -2 0 0 0 0]", f"{k:.6g}", f"type inletOutlet; inletValue uniform {k:.6g}; value uniform {k:.6g};", f"type kqRWallFunction; value uniform {k:.6g};")
    F("omega", "[0 0 -1 0 0 0 0]", f"{w:.6g}", f"type inletOutlet; inletValue uniform {w:.6g}; value uniform {w:.6g};", f"type omegaWallFunction; blending binomial; value uniform {w:.6g};")
    F("nut", "[0 2 -1 0 0 0 0]", f"{0.2 / re:.6g}", f"type freestream; freestreamValue uniform {0.2 / re:.6g}; value uniform {0.2 / re:.6g};", "type nutUSpaldingWallFunction; value uniform 0;")
    escribe(d, "constant/transportProperties", f"transportModel Newtonian; nu {1 / re:.8g};"); escribe(d, "constant/turbulenceProperties", "simulationType RAS; RAS {RASModel kOmegaSST; turbulence on; printCoeffs off;}")
def carpeta(k, niv): return f"{CASOS}/{k.replace(':', '-')}-{niv}"
def prepara(k, niv, rehacer=False):
    """malla de un perfil (una vez). Devuelve una linea con su tamano y si pasa la revision de OpenFOAM"""
    d = carpeta(k, niv); t0 = time.time(); h = k.split(":")[1] if ":" in k else "no"
    if rehacer or not os.path.exists(f"{d}/log.checkMesh"): shutil.rmtree(d, ignore_errors=True); v, f = forma(k); malla(d, v, f, niv, hueco=None if h == "no" else float(h))
    t = open(f"{d}/log.checkMesh").read(); q = re.findall(r"^pieza\s+\d+\s+\d+\s+\S+\s+\S+\s+(\S+)", open(f"{d}/log.snappyHexMesh").read(), re.M); return f"{k} 1/{2 ** niv}: {re.search(r'cells:\s+(\d+)', t)[1]} celdas, {'malla bien' if 'Mesh OK' in t else 'MALLA CON AVISOS'}, capas al {q[-1] if q else '?'} %, {time.time() - t0:.0f} s"
def angulo(k, niv, a, n=1500, re_=8e5):
    """un angulo. Devuelve (sustentacion, resistencia, minimo y maximo de las ultimas 200 iteraciones, linea de texto)"""
    b = carpeta(k, niv); d = f"{b}/{a:+g}"; shutil.rmtree(d, ignore_errors=True); shutil.copytree(f"{b}/system", f"{d}/system"); shutil.copytree(f"{b}/constant/polyMesh", f"{d}/constant/polyMesh"); os.makedirs(f"{d}/0"); t0 = time.time()
    control(d, n, a); esquemas(d); campos(d, a, re_, ":" in k and not k.endswith("no")); corre(d, "simpleFoam"); L, D = coeficientes(d); u = L[-200:]; m = u.mean(); firme = np.ptp(u) <= max(0.01 * abs(m), 0.005)
    return m, D[-200:].mean(), firme, f"{k} {a:+g} grados, 1/{2 ** niv}: Cl={m:+.4f} Cd={D[-200:].mean():.4f} | ultimas 200 iteraciones de {u.min():+.4f} a {u.max():+.4f}{'' if firme else ' NO SE ASIENTA'}, {len(L)} iteraciones, {time.time() - t0:.0f} s"
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8"); print(prepara(sys.argv[1], op("nivel", 7), "--rehacer" in sys.argv), flush=True)
    for a in sys.argv[2].split(","): print(angulo(sys.argv[1], op("nivel", 7), float(a), op("iter", 1500))[3], flush=True)
