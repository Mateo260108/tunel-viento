out: prototipo/capa_sa.py
test: tests/test_capa_sa.py
context: prototipo/sa.py
---
Write the Python file `prototipo/capa_sa.py` with numpy and scipy only (no warp; do not import sa.py). It solves a 2D incompressible turbulent boundary layer with the Spalart-Allmaras model. It marches along the wall, one station after another, with implicit finite volumes. Short docstrings in Spanish.

1) `caras(y1, ymax, q=1.08)`: numpy array of cell faces. Start with [0, y1]. While the last face is < ymax, append last + min((last - previous) * q, ymax / 40).

2) `tasas(c, om, d, nu)`: vector (numpy) version of `sa_tasas` in sa.py: same formulas and constants, with np.where for the two cases of `st`. Use st = maximum(st, 1e-12) and r = minimum(c * nu / (st * (0.41 * d)**2), 10). Return P = cb1 * st and D = cw1 * fw * nu * c / d**2. Avoid division by zero in the case that np.where does not use.

3) `marcha(s, ue, nu, f, u0=None, c0=None, chi=3.0, guarda=())` returns `(a, perfiles)`.
- s: positions along the wall. ue: outer velocity at each s. f: cell faces (f[0] = 0 is the wall). n = len(f) - 1 cells, centres y = (f[1:] + f[:-1]) / 2, h = diff(f), dy = diff(y), w = (f[1:-1] - y[:-1]) / dy.
- u starts as u0 (or all ue[0]), c starts as c0 (or all chi). Copy them, do not change the inputs. fv1(c) = c**3 / (c**3 + 7.1**3).
- For k = 1 .. len(s)-1: ds = s[k] - s[k-1]; px = -(ue[k]**2 - ue[k-1]**2) / 2 / ds; uo, co = copies of u, c of the last station. Then iterate at most 60 times:
  a) V = velocity across the faces, n + 1 values: V = concatenate([0], -cumsum(h * (u - uo) / ds)).
  b) nt = nu * c * fv1(c). At the inner faces: g = (nu + (1 - w) * nt[:-1] + w * nt[1:]) / dy.
  c) Tridiagonal system for the new u (lower `am`, diagonal `b`, upper `ap`, right side `r`), all arrays of n: b = u / ds; r = u / ds * uo - px. With Vi = V[1:-1]:
     up = (Vi * w - g) / h[:-1]: ap[:-1] += up; b[:-1] -= up.
     lo = (-Vi * (1 - w) - g) / h[1:]: am[1:] += lo; b[1:] -= lo.
     Wall: b[0] += nu / y[0] / h[0]. Last cell: b = 1, am = 0, r = ue[k].
     Solve: un = maximum(solution, 1e-6).
  d) Turbulence, with the old u and c: du = np.gradient(u, y), but du[0] = u[0] / y[0]. P, D = tasas(maximum(c, 1e-9), abs(du), y, nu). kf = nu / (2/3) * (1 + 0.5 * (c[1:] + c[:-1])) / dy. gc = np.gradient(c, y).
     Tridiagonal system for the new c: b = u / ds + 2 * D; r = u / ds * co + (P + D) * c + nu * 0.622 / (2/3) * gc**2.
     up = (minimum(Vi, 0) - kf) / h[:-1]: ap[:-1] += up; b[:-1] -= up.
     lo = (-maximum(Vi, 0) - kf) / h[1:]: am[1:] += lo; b[1:] -= lo.
     Wall: b[0] += nu / (2/3) / y[0] / h[0]. Last cell: b = 1, am = 0, r = chi.
     cn = maximum(solution, 0).
  e) e = max(abs(un - u)). Then u = 0.5 * (u + un) and c = 0.5 * (c + cn). Stop if e < 1e-6.
- After the iterations: tw = nu * u[0] / y[0]. With q = concatenate([0], u / ue[k]) and yy = concatenate([0], y): d1 = trapezoid of (1 - q) over yy; th = trapezoid of q * (1 - q) over yy. Add the row [s[k], ue[k], 2 * tw / ue[k]**2, th, d1 / th] to `a`.
- For every value sg in `guarda` with s[k-1] < sg <= s[k]: perfiles[sg] = dict(y=y, u=u.copy(), c=c.copy(), tw=tw, px=px, ue=ue[k]).
- Return np.array of the rows (len(s) - 1 rows, 5 columns) and perfiles.

To solve the tridiagonal systems use `from scipy.linalg.lapack import dgtsv` and `dgtsv(am[1:], b, ap[:-1], r)[3]`. No Python loops over the cells.
