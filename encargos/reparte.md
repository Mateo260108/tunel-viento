out: prototipo/reparte.py
test: tests/test_reparte.py
context: prototipo/cierres.py prototipo/sa.py
---
Write a Python module with one NVIDIA Warp function and one kernel. The only imports are: import warp as wp; from cierres import lam_l, tur_cf; from sa import fv1. Do not call wp.init.

@wp.func
def roce_fino(theta: float, H: float, g: float, m: float, nu: float) -> float:
   Wall stress (divided by the density) of a thin boundary layer. m: speed outside the layer. First make theta at least 1e-6 and m at least 1e-7. re = m * theta / nu.
   If g >= 0.5 (turbulent): return 0.5 * tur_cf(H, re) * m * m
   Laminar: if H >= 3.5 return 0 (the layer has left the wall).
     lam: if H <= 2.61: lam = (3.75 - sqrt(max(3.75*3.75 - 4*5.24*(2.61 - H), 0))) / (2*5.24)
          else: lam = 0.0731 / (H - 2.088) - 0.14
     return nu * lam_l(lam) * m / theta

@wp.kernel
def reparte(S: wp.array(dtype=wp.vec4), N: wp.array(dtype=wp.vec4), E: wp.array(dtype=wp.vec4), roce: wp.array(dtype=float), nu: float, h: float, fina: int, G: wp.array(dtype=wp.vec4)):

It is launched with dim = number of wall cells. b = wp.tid(). It decides how the wall slips. h is the distance from the wall to the reference point. S[b]: velocity along the wall at that point (first three) and turbulence chi there (fourth). N[b][3]: distance d from the cell to the wall. E[b]: boundary layer state (theta, H, n, g). roce[b]: friction velocity ut from the law of the wall (input), and it is overwritten with the final one.
  m = length of the first three components of S[b]. chi = S[b][3]. ut = roce[b]. d = N[b][3].
  If m < 1e-9: G[b] = (0, 0, 0, 0), roce[b] = 0, return.
  Wall resolved by the grid, turbulent:
     nt = nu * chi * fv1(chi)
     a = min(1/h, ut*ut / ((nu + nt) * m))
     tau = ut*ut
  If fina == 0: G[b] = wp.vec4(a, nt, 0.0, 0.41 * ut * d / nu), roce[b] = ut, return.

  If fina == 1:
     theta = E[b][0], H = max(E[b][1], 1.05), g = E[b][3]
     If g < 0.5 (laminar), the resolved wall is: a = 1/h, nt = 0, tau = nu * m / h.
     ds = theta * H                                     (displacement thickness)
     de = theta * (3.15 + 1.72 / (H - 1)) + ds          (total thickness)
     x = clamp((de / h - 0.8) / 0.4, 0, 1);  w = x*x*(3 - 2*x)      (0: thinner than the cell; 1: resolved)
     af = min(2 * ds / h, 1) / h
     tf = roce_fino(theta, H, g, m, nu)
     a2 = (1 - w) * af + w * a
     tau2 = (1 - w) * tf + w * tau
     u2 = sqrt(tau2)
     dm = d if w >= 1, else min(d, max(0.25 * de, d * w))
     c = 0.41 * u2 * dm / nu if g >= 0.5, else 0
     G[b] = wp.vec4(a2, w * nt, (1 - w) * tf, c)
     roce[b] = u2

Warp rules: every variable that changes inside an if must be created before it with float(...). Use wp.sqrt, wp.min, wp.max, wp.clamp, wp.length. All numbers in an operation must be float. Do not use the ** operator.
