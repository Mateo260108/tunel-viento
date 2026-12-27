"""Pinta sobre el GLB de Sculta el coeficiente de presion medido en el tunel (salida/tunel/<nombre>.npz). La forma no cambia: solo parte triangulos planos y les da color.
Uso: pinta.py <nombre> [--glb salida/aleron.glb] [--cortes: solo los cortes] [--visor: en vez de eso, el modelo ligero del taller, salida/<pieza>-aire.glb] [--tope lado maximo de triangulo, mm] [--a ruta]  |  pinta.py --rotula <km/h> foto.jpg ... (una sola vez por foto)  -> salida/tunel/<nombre>-presion.glb, y cortes del aire en salida/tunel/<nombre>-corte-y*.jpg"""
import sys, json, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path[:0] = ["herramientas"]
from glb import leer
LIM = (-3.0, 1.0)   # escala de color de la presion
PALETA = np.array([[8, 48, 107], [33, 113, 181], [107, 174, 214], [198, 219, 239], [245, 244, 240], [252, 146, 90], [203, 45, 30]], float); PASO = np.array([-3, -2, -1.2, -0.5, 0, 0.5, 1.0])
def color(cp): return np.stack([np.interp(cp, PASO, PALETA[:, k]) for k in range(3)], -1)
def parte(v, n, f, tope):
    """bisecciona el lado mas largo hasta que ninguno pase de tope (mm)"""
    P, N = v[f], n[f]
    while True:
        l = np.linalg.norm(P - np.roll(P, -1, 1), axis=2); k = l.argmax(1); g = l.max(1) > tope
        if not g.any(): return P, N
        A, B, k = P[g], N[g], k[g]; i = np.arange(len(k)); a, b, c = k, (k + 1) % 3, (k + 2) % 3; m, o = (A[i, a] + A[i, b]) / 2, B[i, a] + B[i, b]; o /= np.maximum(np.linalg.norm(o, axis=1), 1e-9)[:, None]
        P = np.concatenate([P[~g], np.stack([A[i, a], m, A[i, c]], 1), np.stack([m, A[i, b], A[i, c]], 1)]); N = np.concatenate([N[~g], np.stack([B[i, a], o, B[i, c]], 1), np.stack([o, B[i, b], B[i, c]], 1)])
def presion(D):   # las piezas enteras (D['entera'], la bicicleta) van giradas media vuelta en el tunel; del aleron solo hay la mitad y>0
    """funcion que da Cp en puntos de la superficie, con la media de las celdas de pared vecinas que miran al mismo lado"""
    dx, o = float(D["dx"]), D["o"]; L = np.round((D["pos"] - o) / dx).astype(int); n = L.max(0) + 3; G = np.full(n, -1, np.int32); G[tuple(L.T)] = np.arange(len(L)); cp, nc = D["cp"], D["normal"]
    d = np.array([[i, j, k] for i in range(-2, 3) for j in range(-2, 3) for k in range(-2, 3)])
    ent = 'entera' in D.files; g = np.array([-1, -1, 1]); w0 = np.radians(float(D['giro'])) if 'giro' in D.files else None; gira = lambda a: np.c_[np.cos(w0) * a[:, 0] - np.sin(w0) * a[:, 1], np.sin(w0) * a[:, 0] + np.cos(w0) * a[:, 1], a[:, 2]]
    def f(p, no):
        if w0 is not None: p, no = gira(p), gira(no)            # piezas de prototipo/pieza.py: enteras y giradas lo que se pidio
        elif ent: p, no = p * g, no * g
        else: no = np.c_[no[:, 0], no[:, 1] * np.sign(p[:, 1] + 1e-9), no[:, 2]]; p = np.c_[p[:, 0], np.abs(p[:, 1]), p[:, 2]]
        q = (p + no * 0.6 * dx - o) / dx; b = np.round(q).astype(int); s = np.zeros(len(p)); w = np.zeros(len(p))
        for e in d:
            c = np.clip(b + e, 0, n - 1); k = G[tuple(c.T)]; t = np.exp(-((c - q) ** 2).sum(1) / 0.9) * np.maximum((nc[k] * no).sum(1), 0) ** 2 * (k >= 0); s += t * cp[k]; w += t
        return np.where(w > 1e-6, s / np.maximum(w, 1e-6), 0.0)
    return f
def escribe(ruta, P, N, C):
    """GLB de una sola malla con color por vertice (P en mm con Z arriba)"""
    y = lambda a: np.c_[a[:, 0], a[:, 2], -a[:, 1]]; p = (y(P) / 1000).astype("<f4"); n = y(N).astype("<f4"); c = ((np.clip(C, 0, 255) / 255) ** 2.2).astype("<f4"); b = p.tobytes() + n.tobytes() + c.tobytes(); k = len(p) * 12
    v = [{"buffer": 0, "byteOffset": i * k, "byteLength": k, "target": 34962} for i in range(3)]; a = [{"bufferView": i, "componentType": 5126, "count": len(p), "type": "VEC3"} for i in range(3)]; a[0].update(min=p.min(0).tolist(), max=p.max(0).tolist())
    j = json.dumps({"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": "presion"}], "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "COLOR_0": 2}, "material": 0}]}], "materials": [{"pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 0.75}}], "buffers": [{"byteLength": len(b)}], "bufferViews": v, "accessors": a}).encode(); j += b" " * (-len(j) % 4)
    open(ruta, "wb").write(struct.pack("<III", 0x46546C67, 2, 28 + len(j) + len(b)) + struct.pack("<II", len(j), 0x4E4F534A) + j + struct.pack("<II", len(b), 0x004E4942) + b)
def escribe_visor(ruta, P, N, f, kmh, mas={}):
    """GLB ligero para el taller: vertices compartidos, color con un sombreado suave ya puesto (material sin luces, asi el color se lee igual desde cualquier lado) y el coeficiente de presion en cada vertice (_CP)"""
    k = np.c_[np.round(P * 100), np.round(N * 30)].astype(np.int32); _, i, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1, 3); inv = inv[(inv[:, 0] != inv[:, 1]) & (inv[:, 1] != inv[:, 2]) & (inv[:, 0] != inv[:, 2])]
    P, N = P[i], N[i]; cp = f(P, N); E = np.unique(np.sort(np.vstack([inv[:, [0, 1]], inv[:, [1, 2]], inv[:, [2, 0]]]), 1), axis=0)
    for _ in range(40):   # las rendijas que la malla tapo no tienen medida: toman la de los vertices de al lado
        a, b = np.vstack([E, E[:, ::-1]]).T; m = (cp[a] == 0) & (cp[b] != 0); a, b = a[m], b[m]
        if not len(a): break
        w = np.bincount(a, minlength=len(cp)); cp = np.where(w > 0, np.bincount(a, cp[b], len(cp)) / np.maximum(w, 1), cp)
    luz = np.array([-0.45, 0.35, 0.82]); C = color(cp) * (0.70 + 0.30 * (0.5 + 0.5 * (N @ luz)))[:, None]; y = lambda a: np.c_[a[:, 0], a[:, 2], -a[:, 1]]; p = (y(P) / 1000).astype("<f4")
    B = [p.tobytes(), np.c_[np.round((C / 255) ** 2.2 * 255), np.full(len(C), 255)].astype(np.uint8).tobytes(), cp.astype("<f4").tobytes(), inv.astype("<u4").tobytes()]; o = np.r_[0, np.cumsum([len(b) for b in B])].tolist(); q = 0.5 * 1.225 * (kmh / 3.6) ** 2
    j = json.dumps({"asset": {"version": "2.0"}, "extensionsUsed": ["KHR_materials_unlit"], "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": "aire", "extras": {"kmh": kmh, "q": round(q, 2), "pasos": PASO.tolist(), "colores": ["rgb(%d,%d,%d)" % tuple(int(x) for x in c) for c in PALETA], **mas}}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "COLOR_0": 1, "_CP": 2}, "indices": 3, "material": 0}]}], "materials": [{"pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 1}, "doubleSided": True, "extensions": {"KHR_materials_unlit": {}}}], "buffers": [{"byteLength": o[-1]}],
        "bufferViews": [{"buffer": 0, "byteOffset": o[t], "byteLength": len(B[t]), "target": 34963 if t == 3 else 34962} for t in range(4)],
        "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(p), "type": "VEC3", "min": p.min(0).tolist(), "max": p.max(0).tolist()}, {"bufferView": 1, "componentType": 5121, "normalized": True, "count": len(p), "type": "VEC4"}, {"bufferView": 2, "componentType": 5126, "count": len(p), "type": "SCALAR"}, {"bufferView": 3, "componentType": 5125, "count": inv.size, "type": "SCALAR"}]}).encode()
    j += b" " * (-len(j) % 4); b = b"".join(B); b += b"\0" * (-len(b) % 4); open(ruta, "wb").write(struct.pack("<III", 0x46546C67, 2, 28 + len(j) + len(b)) + struct.pack("<II", len(j), 0x4E4F534A) + j + struct.pack("<II", len(b), 0x004E4942) + b); return len(p), len(inv)
VEL = np.array([[84, 39, 136], [153, 112, 171], [214, 200, 222], [243, 243, 240], [166, 219, 160], [27, 120, 55]], float); PV = np.array([0, 0.4, 0.75, 1.0, 1.3, 1.9])   # rapidez respecto al viento: morado frena, verde acelera
def fuente(t): return ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", t)
def leyenda(d, x, y, w, f, a, b, marcas, tit, tinta=(40, 44, 48)):
    """barra de color horizontal con marcas (valor, texto) debajo y su titulo encima"""
    d.text((x, y), tit, tinta, fuente(19)); c = f(np.linspace(a, b, w))
    for i in range(w): d.line([(x + i, y + 28), (x + i, y + 44)], tuple(c[i].astype(int)))
    for v, s in marcas: q = x + (v - a) / (b - a) * w; d.line([(q, y + 44), (q, y + 49)], tinta); d.text((q, y + 50), s, tinta, fuente(16), anchor="la" if v == a else "ra" if v == b else "ma")
def corte(D, clave, ruta, ancho=900, titulo=None):
    """mapa del aire en un plano a lo largo del coche: a la izquierda la rapidez, a la derecha la presion; el viento entra por la izquierda y abajo esta el suelo"""
    U = float(D['U']) if 'U' in D.files else 0.1; M = D[clave][4:-4, 1 if 'entera' not in D.files or clave == 'corte_y0' else 4:-4]; v = np.linalg.norm(M[..., :3], axis=2) / U; cp = M[..., 3] / (0.5 * U * U); s = v == 0; cv = lambda q: np.stack([np.interp(q, PV, VEL[:, k]) for k in range(3)], -1); P = []
    for a in (cv(v), color(cp)): a[s] = 45; im = Image.fromarray(a.transpose(1, 0, 2)[::-1].astype(np.uint8)); P.append(im.resize((ancho, round(ancho * im.height / im.width)), Image.BICUBIC))
    h = P[0].height; I = Image.new("RGB", (2 * ancho + 60, h + 150), (252, 252, 251)); d = ImageDraw.Draw(I); d.text((20, 12), titulo or f"Corte a {clave[7:]} mm del centro del coche. El viento entra por la izquierda; el borde de abajo es el suelo.", (20, 22, 24), fuente(24))
    for q, p in enumerate(P): I.paste(p, (20 + q * (ancho + 20), 56))
    leyenda(d, 20, h + 66, 420, cv, 0, 1.9, [(0, "parado"), (1, "como el viento"), (1.9, "+90 %")], "Velocidad del aire"); leyenda(d, 40 + ancho, h + 66, 420, color, *LIM, [(-3, "succión"), (0, "ambiente"), (1, "empuje")], "Presión"); I.save(ruta, quality=90)
def rotula(ruta, kmh):
    """escribe la escala de color de la presion en la esquina de una foto ya sacada"""
    I = Image.open(ruta).convert("RGB"); d = ImageDraw.Draw(I); leyenda(d, 40, I.height - 110, 420, color, *LIM, [(-3, "succión"), (0, "ambiente"), (1, "empuje")], f"Presión del aire a {kmh} km/h", (250, 250, 248)); I.save(ruta, quality=90)
if __name__ == "__main__":
    if sys.argv[1] == "--rotula": [rotula(q, sys.argv[2]) for q in sys.argv[3:]]; sys.exit()
    nom = sys.argv[1]; D = np.load(f"salida/tunel/{nom}.npz")
    for k in D.files:
        if k.startswith(("corte_y", "corte_z")): corte(D, k, f"salida/tunel/{nom}-{k.replace('_', '-')}.jpg", titulo=None if "entera" not in D.files else "Corte por el centro de la bicicleta, vista de lado. El viento entra por la izquierda; el borde de abajo es el suelo." if k == "corte_y0" else f"Corte horizontal a {k[7:]} mm del suelo, visto desde arriba. El viento entra por la izquierda.")
    if "--cortes" in sys.argv: sys.exit()
    vis = "--visor" in sys.argv; tope = float(sys.argv[sys.argv.index("--tope") + 1]) if "--tope" in sys.argv else (40.0 if vis else 22.0) if "entera" in D.files else (18.0 if vis else 7.0)
    f = presion(D); P, N = [], []
    for n, (v, t, no) in leer(sys.argv[sys.argv.index("--glb") + 1] if "--glb" in sys.argv else f"salida/{nom.split('-')[0]}.glb", normales=True).items(): a, b = parte(v, no, t, tope); P.append(a.reshape(-1, 3)); N.append(b.reshape(-1, 3))
    P, N = np.concatenate(P), np.concatenate(N)
    R = json.load(open(sys.argv[sys.argv.index("--datos") + 1], encoding="utf8")) if "--datos" in sys.argv else {}   # frases y velocidad, de prototipo/pieza.py
    if vis: r = sys.argv[sys.argv.index("--a") + 1] if "--a" in sys.argv else f"salida/{nom.split('-')[0]}-aire.glb"; print(r, "%d vertices, %d triangulos" % escribe_visor(r, P, N, f, R.get("kmh", 40 if "entera" in D.files else 180), {"giro": 180 if "entera" in D.files else 0, **{k: R[k] for k in ("frases", "giro") if k in R}})); sys.exit()
    cp = f(P, N); escribe(f"salida/tunel/{nom}-presion.glb", P, N, color(cp)); print(f"{len(P) // 3} triangulos, Cp de {np.percentile(cp, 1):.2f} a {np.percentile(cp, 99):.2f}")
