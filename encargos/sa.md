out: prototipo/sa.py
test: tests/test_sa.py
---
Write a Python module with four functions for NVIDIA Warp (import warp as wp). Each one is decorated with @wp.func and has float type hints.
Use only wp.pow, wp.log, wp.atan, wp.sqrt, wp.min, wp.max and wp.abs. Do not call wp.init. No kernels. Numeric literals must be floats. A variable that changes inside a loop must be created with float(...).

These are parts of the Spalart-Allmaras turbulence model. Constants: kappa = 0.41, sigma = 2/3, cb1 = 0.1355, cb2 = 0.622, cw1 = cb1/kappa^2 + (1 + cb2)/sigma, cw2 = 0.3, cw3 = 2, cv1 = 7.1, cv2 = 0.7, cv3 = 0.9.
Write the constants as Python floats at module level.

1. def fv1(chi: float) -> float
   chi^3 / (chi^3 + cv1^3)

2. def sa_tasas(chi: float, omega: float, d: float, nu: float) -> wp.vec2
   It returns wp.vec2(production, destruction), two rates per unit of chi. omega >= 0 is the vorticity, d > 0 the wall distance.
   fv2 = 1 - chi / (1 + chi * fv1(chi))
   kd2 = (kappa * d)^2
   sbar = chi * nu * fv2 / kd2
   if sbar >= -cv2 * omega: st = omega + sbar
   else: st = omega + omega * (cv2^2 * omega + cv3 * sbar) / ((cv3 - 2 cv2) * omega - sbar)
   r = chi * nu / (st * kd2), but at most 10. If st * kd2 <= 1e-30, r = 10.
   g = r + cw2 * (r^6 - r)
   fw = g * ((1 + cw3^6) / (g^6 + cw3^6))^(1/6)
   production = cb1 * st
   destruction = cw1 * fw * nu * chi / d^2
   Both results must be finite and >= 0 for every input, also with omega = 0 and chi = 0. g^6 with r = 10 is 7e32: that fits in a 32-bit float, but g^7 does not.
   Compute st with wp.max(st, 0.0).

3. def u_mas(yp: float) -> float
   The law of the wall. If yp < 1 return yp. Else:
   u = B + c1 * log((yp + a1)^2 + b1^2) - c2 * log((yp + a2)^2 + b2^2) - c3 * atan2(b1, yp + a1) - c4 * atan2(b2, yp + a2)
   B = 5.0333908790505579, a1 = 8.148221580024245, a2 = -6.9287093849022945, b1 = 7.4600876082527945, b2 = 7.468145790401841,
   c1 = 2.5496773539754747, c2 = 1.3301651588535228, c3 = 3.599459109332379, c4 = 3.6397531868684494
   Use wp.atan2(b, a) with the arguments in that order: yp + a2 can be negative.

4. def u_tau(u: float, y: float, nu: float) -> float
   Find the friction velocity ut so that u / ut = u_mas(ut * y / nu). If u <= 1e-9 return 0.
   Work with yp = ut * y / nu and re = u * y / nu. Solve f(yp) = yp * u_mas(yp) - re = 0 with exactly 8 Newton steps.
   If re < 1 the answer is yp = sqrt(re), with no iterations.
   First guess: yp = min(sqrt(re), 0.14 * re^0.9)... but for re > 140 use yp = 0.14 * re^0.9, and else yp = sqrt(re).
   Derivative: f'(yp) = u_mas(yp) + yp / (1 + chi * fv1(chi)), with chi = kappa * yp.
   After each step apply yp = wp.max(yp, 0.1).
   Return yp * nu / y.
