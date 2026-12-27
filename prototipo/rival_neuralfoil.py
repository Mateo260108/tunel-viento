"""Los mismos casos de perfil de examen.py con NeuralFoil (gratis, PyPI; imita a XFOIL). Solo sirve para perfiles. Entorno aparte: salida/tunel/venv-comparacion.
Uso: rival_neuralfoil.py   -> sustentacion y resistencia de la NACA 4412 y la 0024 a Re = 800 000, con capa limite libre y forzada a turbulenta desde el principio"""
import numpy as np, neuralfoil as nf
def naca(m, p, t, n=100):
    x = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, n)); y = 5 * t * (0.2969 * np.sqrt(x) - 0.1260 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3 - 0.1036 * x ** 4)
    c = np.where(x < p, m / max(p, 1e-9) ** 2 * (2 * p * x - x ** 2), m / (1 - p) ** 2 * (1 - 2 * p + 2 * p * x - x ** 2)) if m else 0 * x
    d = np.where(x < p, 2 * m / max(p, 1e-9) ** 2 * (p - x), 2 * m / (1 - p) ** 2 * (p - x)) if m else 0 * x; a = np.arctan(d)
    return np.vstack([np.c_[x - y * np.sin(a), c + y * np.cos(a)][::-1], np.c_[x + y * np.sin(a), c - y * np.cos(a)][1:]])
for n, k, A in (("4412", (0.04, 0.4, 0.12), (-4, 0, 4, 8)), ("0024", (0, 0.4, 0.24), (0,))):
    for nom, x in (("libre", 1.0), ("turbulenta", 0.02)):
        for g in A:
            r = nf.get_aero_from_coordinates(naca(*k), alpha=g, Re=8e5, n_crit=9, xtr_upper=x, xtr_lower=x, model_size="xxlarge"); L, D = float(np.ravel(r["CL"])[0]), float(np.ravel(r["CD"])[0]); ref = 0.105 * (g + 3.9) if n == "4412" else 0
            print(f"NACA {n} {g:+d} grados, {nom:10s}: Cl={L:+.3f} (referencia {ref:+.3f}, dif {L - ref:+.3f}" + (f", {100 * (L / ref - 1):+.1f} %" if ref > .5 else "") + f")  Cd={D:.4f}  confianza {float(np.ravel(r['analysis_confidence'])[0]):.2f}")
r = [float(np.ravel(nf.get_aero_from_coordinates(naca(0.04, 0.4, 0.12), alpha=a, Re=8e5, model_size="xxlarge")["CL"])[0]) for a in range(0, 23)]; print(f"4412: sustentacion maxima {max(r):.2f} a {int(np.argmax(r))} grados")
