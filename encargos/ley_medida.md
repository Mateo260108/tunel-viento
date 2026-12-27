out: prototipo/ley_medida.py
test: tests/test_ley_medida.py
context: prototipo/sa.py
---
Write the Python file `prototipo/ley_medida.py` with NVIDIA Warp (`import warp as wp`). It is a wall law. It finds the wall stress `tw` from things measured at a reference point. Import with `from sa import fv1, u_tau` (see sa.py).

It has two `@wp.func` and one `@wp.kernel`. In Warp, declare changing variables with `float(...)`, for example `s = float(0.0)`. Use only float32. Put short docstrings in Spanish.

1) `u_bajo(tw: float, tm: float, ym: float, cr: float, yr: float, nu: float) -> float`: the velocity at distance yr from the wall if the wall stress is tw.
- The stress is a straight line: `t(y) = tw + (tm - tw) * y / ym`.
- First compute `usr = sqrt(max(abs(t(yr)), 1e-14))` and `fi = min(cr * nu / (0.41 * yr * usr), 1.5)`.
- Integrate with n = 24 points, midpoints in log(y). Let L = 9.210340372 and step = L / 24. For i in 0..23: `y = yr * exp(-L + (i + 0.5) * step)`, `t = t(y)`, `x = 0.41 * y * sqrt(abs(t)) / nu * (1 - (1 - fi) * y / yr)`, add `t / (nu * (1 + x * fv1(x))) * y * step`.
- Return the sum plus `tw / nu * yr * 1e-4`.

2) `roce_medido(ur: float, cr: float, tm: float, ym: float, yr: float, nu: float) -> float`: the wall stress.
- If ur <= 1e-9 return 0.0.
- `u0 = u_tau(ur, yr, nu)`. Bisection between a = 0 and b = 4 * u0 * u0, exactly 16 steps: q is the middle; if `u_bajo(q, tm, ym, cr, yr, nu) > ur` then b = q, else a = q. Return 0.5 * (a + b).

3) kernel `ley_medida(S: wp.array(dtype=wp.vec4), S2: wp.array(dtype=wp.vec4), lejos: float, nu: float, roce: wp.array(dtype=float))`, one thread per wall cell b:
- S[b] is (velocity x, y, z, chi) at distance `lejos` from the wall. S2[b] is the same at distance `lejos + 1`.
- m = length of the velocity of S[b]. If m <= 1e-9: roce[b] = 0.0 and return.
- G = dot(velocity of S2[b], velocity of S[b]) / m - m.
- c = mean of the two chi. tm = nu * (1 + c * fv1(c)) * G.
- roce[b] = sqrt(roce_medido(m, chi of S[b], tm, lejos + 0.5, lejos, nu)).
