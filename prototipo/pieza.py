"""Mide en el tunel cualquier pieza de modelos/ (o de lecciones/): cuanto frena, cuanto sube o baja y la presion en color para el boton «Aire» del taller.
Uso: pieza.py <nombre> [--kmh 40] [--ala] [--suelo] [--giro 0] [--minutos 2] [--rapido]
  El viento entra por el lado de las x negativas. --giro: grados que se gira la pieza (vista desde arriba) antes de soplar. --suelo: la pieza va apoyada en un suelo.
  --ala: ley de pared para perfiles finos (resultados/examen.txt); sin ella, cuerpos gruesos (resultados/cilindro.txt). --minutos: lo que puede tardar la malla fina. --rapido: solo la malla gruesa.
Mide con dos mallas: lo que cambia de una a otra es el margen que se da. Guarda resultados/mias/<nombre>.json, salida/tunel/mia-<nombre>.npz y salida/<nombre>-aire.glb"""
import sys, time, json, os, re, subprocess
import numpy as np
sys.path[:0] = ["herramientas", "prototipo"]
from glb import leer
from corte import soldar
from aleron import op
NU, RHO, NIV, PAS, MED, BLO = 1.5e-5, 1.225, 4, 1.5, 1.0, 8   # aire a 15 grados; niveles de malla; pasadas antes de medir y midiendo (como el aleron); trozos de la medida

def giro(v, g): a = np.radians(g); c, s = np.cos(a), np.sin(a); return np.c_[c * v[:, 0] - s * v[:, 1], s * v[:, 0] + c * v[:, 1], v[:, 2]]
def cajas(lo, hi, dx, suelo):
    """de fuera a dentro. La fina deja alrededor 16 celdas o el 12 % de la pieza; el tunel, dos piezas y media por delante y a los lados y cuatro por detras"""
    S = (hi - lo).max(); C = []; z0 = lambda m: lo[2] - (0 if suelo else m)
    for j in range(NIV - 1): m = max(16 * dx, 0.12 * S) * 2.2 ** j; C.insert(0, (lo[0] - m, hi[0] + 1.6 * m, lo[1] - m, hi[1] + m, z0(m), hi[2] + m))
    m = max(2.5 * S, 90 * dx); return [(lo[0] - m, hi[0] + 1.6 * m, lo[1] - m, hi[1] + m, z0(m), hi[2] + m)] + C
def celdas(C, dx): return [np.prod([(c[2 * a + 1] - c[2 * a]) / (dx * 2 ** (NIV - 1 - l)) for a in range(3)]) for l, c in enumerate(C)]
def segundos(lo, hi, dx, suelo, U):
    C = cajas(lo, hi, dx, suelo); n = celdas(C, dx); pasos = (PAS + MED + 0.25) * (C[0][1] - C[0][0]) / (dx * 2 ** (NIV - 1)) / U; return pasos * sum(q * 2 ** l for l, q in enumerate(n)) / 5.5e8, max(n)
def celda(lo, hi, suelo, U, tope):
    """la celda mas fina que cabe en el tiempo y en la memoria"""
    S = (hi - lo).max(); a, b = S / 600, S / 12
    for _ in range(40): d = (a * b) ** 0.5; t, n = segundos(lo, hi, d, suelo, U); a, b = (a, d) if t < tope and n < 3e7 else (d, b)
    return b
def corre(P, lo, hi, dx, V, ala, suelo, U):
    from anidado import Anidado
    S = (hi - lo).max(); C = cajas(lo, hi, dx, suelo); X = C[0][1] - C[0][0]; T = Anidado(P, C, dx, S, V * S / 1000 / NU, U=U, cs=0.1, suelo=False, lado="simetria", ley=3 if ala else 0, dmin=0.1, esponja_mm=0.07 * X)
    vuelta = X / (dx * 2 ** (NIV - 1)) / U; T.arranca(max(200, vuelta / 4)); H = []
    for i in range(3 + BLO):
        F = T.fuerzas(int(PAS * vuelta / 3)) if i < 3 else T.fuerzas(int(MED * vuelta / BLO), media=True)
        if not np.isfinite(F).all() or np.abs(F).max() > 50 * S * S: return None, T
        H.append(F); print(f"avance {(i + 1) / (3 + BLO):.2f}", flush=True)
    return np.array(H[3:]), T                                 # mm2: fuerza dividida por la presion dinamica
def mide(P, lo, hi, L, V, ala, suelo):
    """todas las mallas con la misma velocidad de red: si una se descontrola se repiten todas mas despacio, porque con velocidades distintas no se pueden comparar"""
    for U in (0.1, 0.07):
        M = []
        for d in L:
            print(f"malla {d:.4g}", flush=True); H, T = corre(P, lo, hi, d, V, ala, suelo, U)
            if H is None: break
            M.append(H.mean(0).sum(0))
        if len(M) == len(L): return M, H, T, U
        print("el aire se ha descontrolado; otra vez, mas despacio", flush=True)
    sys.exit("No se ha podido medir: el aire se descontrola con esta forma. Suele pasar con rendijas o picos muy finos.")
def num(x, c=3):
    """con tres cifras y coma decimal"""
    if x == 0: return "0"
    d = max(0, c - 1 - int(np.floor(np.log10(abs(x))))); return f"{x:.{d}f}".replace(".", ",")
def peso(n): k = abs(n) / 9.81; return f"{num(k)} kg" if k >= 1 else f"{num(k * 1000)} g"
def grosor(v, f):
    """4 volumen / superficie: el diametro en una barra y el doble del grosor en una placa"""
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; n = np.cross(b - a, c - a); return 4 * abs(np.einsum("ij,ij->i", a, n).sum() / 6) / (np.linalg.norm(n, axis=1).sum() / 2)
def frases(R):
    """cada fuerza lleva su propio margen: que la mayor este asentada no dice nada de las demas (en la leccion 10 el freno pasaba de 7,9 a 3,3 N al afinar)"""
    F, G = np.array(R["N"]), R["gruesa_N"]; g = np.abs(F).max(); duda = np.maximum(1.5 * np.abs(F - (G or F)), 2.5 * np.array(R["vaiven_N"])); firme = [not G or abs(f - q) <= 0.1 * abs(f) for f, q in zip(F, G or F)]
    def margen(i):
        if not G: return "."
        if firme[i]: return f". Con la malla gruesa sale un {num(100 * abs(1 - G[i] / F[i]), 2)} % {'menos' if abs(G[i]) < abs(F[i]) else 'más'}: cifra asentada."
        return f", pero no te fíes: con la malla gruesa {'salían ' + num(abs(G[i])) if G[i] * F[i] > 0 else 'iba al revés'}."
    s = [f"Frena con {num(F[0])} N ({peso(F[0])})" + margen(0)]
    s.append("Ni sube ni baja de forma apreciable." if abs(F[2]) <= max(0.03 * g, duda[2]) else f"El aire la {'sube' if F[2] > 0 else 'aprieta hacia abajo'} con {num(abs(F[2]))} N ({peso(F[2])})" + margen(2))
    if abs(F[2]) > max(0.03 * g, duda[2]) and firme[0] and firme[2]: s.append(f"Por cada newton que frena, {'sube' if F[2] > 0 else 'aprieta'} {num(abs(F[2] / F[0]), 2)}.")
    if abs(F[1]) > max(0.05 * g, duda[1]): s.append(f"La empuja de lado con {num(abs(F[1]))} N" + margen(1))
    if q := R["finas"]: s.append(f"Demasiado finas para la malla, su parte es poco fiable: {', '.join(q[:3])}{f' y {len(q) - 3} más' if len(q) > 3 else ''}. Con más detalle mejora.")
    if R.get("U", 0.1) < 0.1: s.append("Con esta forma el aire se descontrolaba y ha habido que medir más despacio: toma las cifras como orientación.")
    s.append("En un ala el túnel suele dar entre un 8 y un 14 % de más, y no ve si el aire se despega." if R["ala"] else "Comprobado con dos formas conocidas: en un tubo acierta dentro del 15 %, y en una esfera da entre un 5 y un 25 % de más.")
    return s
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8")
    nom = sys.argv[1]; assert re.fullmatch(r"[a-z0-9][a-z0-9-]*", nom), "nombre no valido"
    kmh, ala, suelo, g = op("kmh", 40.0), "--ala" in sys.argv, "--suelo" in sys.argv, op("giro", 0.0); V = kmh / 3.6; Q = 0.5 * RHO * V * V
    F0 = max(os.path.getmtime(f) for f in ([f"modelos/{nom}/{x}" for x in os.listdir(f"modelos/{nom}")] if os.path.isdir(f"modelos/{nom}") else [f"modelos/{nom}.sculta" if os.path.exists(f"modelos/{nom}.sculta") else f"lecciones/{nom}.sculta"]))   # fecha del codigo que se mide: si se guarda otra vez, el taller sabe que la medida ya no vale
    r = subprocess.run(["node", "herramientas/construir.mjs", nom, "--glb", "--vistas", "iso", "--tam", "256"], capture_output=True, text=True, encoding="utf8")
    if r.returncode: sys.exit("El código guardado tiene un error. " + (r.stderr.strip().splitlines() or ["?"])[0])
    import warp as wp
    if not wp.get_cuda_device_count(): sys.exit("Hace falta una tarjeta gráfica NVIDIA.")
    P = {k: soldar(giro(v, g), f) for k, (v, f) in leer(f"salida/{nom}.glb").items()}; v = np.vstack([q[0] for q in P.values()]); lo, hi = v.min(0), v.max(0); S = (hi - lo).max()
    fina = celda(lo, hi, suelo, 0.1, 60 * op("minutos", 2.0)); L = [1.4 * fina] + ([] if "--rapido" in sys.argv else [fina]); t0 = time.time()
    print(f"{nom}: {' x '.join(num(x) for x in hi - lo)} mm, {kmh:g} km/h, celdas de {' y '.join(num(x, 2) for x in L)} mm, unos {sum(segundos(lo, hi, d, suelo, 0.1)[0] for d in L) + 15:.0f} s", flush=True)
    M, H, T, U = mide(P, lo, hi, L, V, ala, suelo); a, b = M[0] * 1e-6 * Q, M[-1] * 1e-6 * Q; i = np.abs(b).argmax(); H = H * 1e-6 * Q; e = H.sum(1).std(0, ddof=1) / BLO ** 0.5
    R = {"kmh": kmh, "ala": ala, "suelo": suelo, "giro": g, "dx": round(L[-1], 4), "U": U, "celdas_a_lo_largo": round(S / L[-1]), "N": b.round(5).tolist(), "vaiven_N": e.round(5).tolist(), "gruesa_N": a.round(5).tolist() if len(M) > 1 else None, "cambio": round(float(b[i] / a[i] - 1), 4) if len(M) > 1 else None, "finas": [k for k, q in P.items() if grosor(*q) < 6 * L[-1]], "piezas": {k: x.round(5).tolist() for k, x in zip(P, H.mean(0))}, "segundos": round(time.time() - t0)}
    R["frases"] = frases(R); [os.makedirs(d, exist_ok=True) for d in ("salida/tunel", "resultados/mias")]; json.dump(R, open(f"resultados/mias/{nom}.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    N = T.fino; C = N.campo(); I = N.lista.numpy(); np.savez_compressed(f"salida/tunel/mia-{nom}.npz", piezas=list(P), pos=(I * N.dx + N.o).astype(np.float32), normal=N.N.numpy()[:, :3].astype(np.float32), cp=(C[I[:, 0], I[:, 1], I[:, 2], 3] / (0.5 * N.U ** 2)).astype(np.float32), quien=N.quien.astype(np.int16), dx=N.dx, U=N.U, o=N.o, giro=g)
    r = subprocess.run([sys.executable, "prototipo/pinta.py", f"mia-{nom}", "--visor", "--glb", f"salida/{nom}.glb", "--tope", f"{S / 70:.4g}", "--a", f"salida/{nom}-aire.glb", "--datos", f"resultados/mias/{nom}.json"], capture_output=True, text=True, encoding="utf8"); assert r.returncode == 0, r.stderr
    os.utime(f"salida/{nom}-aire.glb", (F0, F0)); print("\n".join(R["frases"])); print(f"listo en {R['segundos']} s", flush=True)
