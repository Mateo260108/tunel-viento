out: prototipo/cierres.py
test: tests/test_cierres.py
---
Write a Python module with NVIDIA Warp functions (decorated with @wp.func, all arguments and returns typed). The only import is: import warp as wp. Do not call wp.init. No kernels, no classes.

They march the integral equations of a thin boundary layer. The state is a wp.vec4: (theta, H, n, g). theta: momentum thickness. H: shape factor. n: amplification of the waves (transition when it reaches ncrit). g: 0 = laminar, 1 = turbulent.

1. def lam_H(lam: float) -> float
   Clamp lam to [-0.09, 0.1]. If lam >= 0: 2.61 - 3.75*lam + 5.24*lam*lam. Else: 2.088 + 0.0731 / (0.14 + lam).

2. def lam_l(lam: float) -> float
   Clamp lam to [-0.09, 0.1]. If lam >= 0: 0.22 + 1.57*lam - 1.8*lam*lam. Else: 0.22 + 1.402*lam + 0.018*lam / (0.107 + lam).

3. def tur_H1(H: float) -> float
   If H <= 1.6: 3.3 + 0.8234 * (H - 1.1)**(-1.287), with H - 1.1 at least 0.001. Else: 3.3 + 1.5501 * (H - 0.6778)**(-3.064).

4. def tur_H(H1: float) -> float
   Inverse of tur_H1 for H from 1.2 to 2.8. tur_H1 decreases with H. Do it by bisection: lo = 1.2, hi = 2.8, 30 iterations. The result is always between 1.2 and 2.8.

5. def tur_cf(H: float, re: float) -> float
   0.246 * 10**(-0.678*H) * max(re, 50)**(-0.268)

6. def crece_n(H0: float, re: float, theta: float) -> float
   Growth of n per unit length (Drela and Giles). H = clamp(H0, 2.05, 6.0). a = 1 / (H - 1).
   lg = (1.415*a - 0.489) * tanh(20*a - 12.9) + 3.295*a + 0.44
   If re < 10**lg return 0.
   l = (6.54*H - 14.07) / (H*H)
   ml = 0.058 * (H - 4)*(H - 4) * a - 0.068
   s = 2.4*H - 3.7 + 2.5*tanh(1.5*H - 4.65)
   return 0.01 * sqrt(s*s + 0.25) * 0.5 * (ml + l) / theta

7. def paso_capa(e: wp.vec4, u0: float, u1: float, L: float, nu: float, ncrit: float) -> wp.vec4
   Advances the state e a distance L along the wall. u0: speed outside the layer at the start, u1: at the end. First make both at least 1e-7.
   th = e[0], H = e[1], n = e[2].

   If e[3] < 0.5 (laminar):
     um = 0.5*(u0 + u1)
     s5 = (u0**5 + 4*um**5 + u1**5) / 6
     Work with ratios to avoid tiny numbers: t2 = th*th * (u0/u1)**6 + 0.45 * nu * L * (s5 / u1**5) / u1
     lam = t2 / nu * (u1 - u0) / L
     If lam >= -0.09 and H < 3.5 (attached):
        th = sqrt(t2); H = lam_H(lam)
        n = n + L * crece_n(H, u1*th/nu, th)
     Else (laminar separation; the layer leaves the wall):
        th does not change (but at least 1e-9)
        re = max(u1*th/nu, 1.0)
        H = min(max(H, 3.5) + 17.0 / re * L / th, 40.0)
        n = n + L * crece_n(H, re, th)
     If n >= ncrit: it becomes turbulent: return wp.vec4(th, clamp(1.4 + 0.2*(H - 2.6), 1.4, 2.2), n, 1.0)
     Else return wp.vec4(th, H, n, 0.0)

   If turbulent (Head's method): 4 equal substeps of length ds = L / 4. du = (u1 - u0) / L. In substep k (0 to 3) the speed is u = u0 + du * ds * (k + 0.5).
     H1 = tur_H1(H) before the first substep.
     In each substep:
        cf = tur_cf(H, u*th/nu)
        dth = 0.5*cf - (H + 2)*th/u*du
        entr = 0.0306 * max(H1 - 3, 0.001)**(-0.6169)
        thn = max(th + ds*dth, 1e-9)
        H1 = (th*H1*u + ds*u*entr) / (thn * u) - H1 * ds * du / u      (this is the entrainment equation for u*th*H1)
        th = thn
        H = tur_H(H1); H1 = tur_H1(H)
     Return wp.vec4(th, H, n, 1.0)

Warp rules: every variable that changes inside a loop or an if must be created before it with float(...). Use wp.pow, wp.sqrt, wp.tanh, wp.min, wp.max, wp.clamp. The exponents must be floats. wp.pow needs a positive base. All numbers in an operation must be float. Do not use the ** operator.
