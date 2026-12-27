out: prototipo/sa_transporte.py
test: tests/test_sa_transporte.py
context: prototipo/sa.py
---
Write a Python module with one NVIDIA Warp kernel (import warp as wp; from sa import sa_tasas). Do not call wp.init. The only imports are those two.

@wp.kernel
def transporta(c: wp.array3d(dtype=float), cn: wp.array3d(dtype=float), u: wp.array3d(dtype=wp.vec3), bid: wp.array3d(dtype=wp.int32), D: wp.array3d(dtype=float), nu: float, per: int):

One explicit time step (dt = 1, cell size = 1) of the Spalart-Allmaras equation. c is the old field chi, cn is the new one, u the velocity, bid the type of each cell, D the wall distance, nu the viscosity.
Array indices are [x, y, z] with x, y, z = wp.tid() and nx, ny, nz = c.shape[0], c.shape[1], c.shape[2].

Which cells: only cells with bid == -1 or bid == -5 are computed. For every other cell: cn = c and return.
Cells with x == 0 (inlet): cn = c and return. Cells with x == nx - 1 (outlet): cn = c[x - 1, y, z] and return.

Neighbours. A neighbour is valid if it is inside the grid and its bid is not -2. In y, if per == 1, the index wraps around: (y + ny) % ny, also when ny is 1 and for a distance of 2 (use (y + 2 * ny) % ny).
Write helper functions with @wp.func for this, for example
  def vale(bid, x, y, z, per) -> int
  def lee(c, x, y, z, per) -> float     # only called when valid

For each axis a (0 = x, 1 = y, 2 = z), with e the unit step along that axis:
  c0 = c at the cell.
  cp = neighbour +1, or c0 if it is not valid. cm = neighbour -1, or c0 if it is not valid.
  Advection, second order upwind with the van Leer limiter: psi(p, q) = 2 p q / (p + q) if p * q > 0, else 0.
  If ua = u[a] >= 0:
     cmm = neighbour -2 if both -1 and -2 are valid, else cm.
     right = c0 + 0.5 * psi(c0 - cm, cp - c0)
     left  = cm + 0.5 * psi(cm - cmm, c0 - cm)
  Else:
     cpp = neighbour +2 if both +1 and +2 are valid, else cp.
     right = cp - 0.5 * psi(cpp - cp, cp - c0)
     left  = c0 - 0.5 * psi(cp - c0, c0 - cm)
  adv += ua * (right - left)
  Diffusion: ap = nu / sigma * (1 + 0.5 * (c0 + cp)), am = nu / sigma * (1 + 0.5 * (c0 + cm)), with sigma = 2/3.
  suma += ap * cp + am * cm;  coef += ap + am
  gradient component: ga = 0.5 * (cp - cm). If only one of the two neighbours is valid use the one-sided difference: ga = cp - cm.
  grad2 += ga * ga

Vorticity: omega = length of the curl of u, with the same differences: central 0.5 * (u(+1) - u(-1)) if both neighbours are valid, one-sided if only one is, zero if none.

Then, with t = sa_tasas(c0, omega, wp.max(D[x, y, z], 0.05), nu), where t[0] is production and t[1] is destruction (rates per unit of chi):
  cn = (c0 + t[0] * c0 - adv + suma + nu * 0.622 / sigma * grad2) / (1 + coef + t[1])
  and at least 0.

Warp rules: variables changed inside a loop or an if must be created with float(...) or wp.vec3(...) before it. Use wp.vec3 components with an index that can be a loop variable. Helper functions need type hints for the arrays.
