out: prototipo/pared.py
test: tests/test_pared.py
context: prototipo/sa.py
---
Write a Python module with two NVIDIA Warp kernels. The only imports are: import warp as wp; from sa import u_tau. Do not call wp.init.

Data. The grid arrays are indexed [x, y, z]. There is a list of wall cells: lista[b] is the wp.vec3i (x, y, z) of wall cell number b. bid[x, y, z] is -2 for a solid cell, b >= 0 for wall cell number b, and other negative values for air. N[b] is a wp.vec4: the first three components are the unit normal of the wall (it points to the air), the fourth is the distance from the cell to the wall. Q[b, 0] is the wall area of the cell. per == 1 means that y is periodic.

Kernel 1:
@wp.kernel
def lee_pared(lista: wp.array(dtype=wp.vec3i), N: wp.array(dtype=wp.vec4), u: wp.array3d(dtype=wp.vec3), chi: wp.array3d(dtype=float), bid: wp.array3d(dtype=wp.int32), lejos: float, per: int, W: wp.array(dtype=wp.vec4)):

It is launched with dim = number of wall cells. b = wp.tid(). n is the unit normal, d the distance.
  q = (float(x), float(y), float(z)) + (lejos - d) * n        the point at distance `lejos` from the wall
  Trilinear interpolation of u and chi at q from the 8 cells around it. Lower corner: floor of each component, as int.
  For each of the 8 corners: X and Z are clamped to the grid. Y is wrapped if per == 1, with (Y + 2 * ny) % ny, else clamped. ny can be 1.
  The interpolation weight is computed BEFORE clamping or wrapping, from the fractional parts of q.
  A corner with bid == -2 is skipped. Divide the sums by the sum of the weights used. If that sum is < 1e-6, write W[b] = (0, 0, 0, 0) and return.
  Remove the normal part of the velocity: v = v - dot(v, n) * n
  W[b] = wp.vec4(v[0], v[1], v[2], chi)

Kernel 2:
@wp.kernel
def suaviza_pared(lista: wp.array(dtype=wp.vec3i), N: wp.array(dtype=wp.vec4), Q: wp.array2d(dtype=float), bid: wp.array3d(dtype=wp.int32), W: wp.array(dtype=wp.vec4), per: int, radio: int, sigma: float, lejos: float, nu: float, S: wp.array(dtype=wp.vec4), roce: wp.array(dtype=float)):

It is launched with dim = number of wall cells. It averages W over the wall cells near cell b, along the wall.
  Loop i from -radio to radio, j from -ry to ry, k from -radio to radio, where ry = radio, but ry = 0 if ny == 1.
  The neighbour cell is (x + i, y + j, z + k). Skip it if x + i or z + k is outside the grid. In y: wrap with (y + j + ny * 4) % ny if per == 1, else skip it if it is outside.
  a = bid of that cell. Skip it if a < 0.
  weight = Q[a, 0] * max(0, dot(n_a, n_b)) * exp(-(i*i + j*j + k*k) / (2 * sigma * sigma))
  For the cell itself (i = j = k = 0) add 1e-6 to the weight.
  Sum weight * W[a] and weight, then divide.
  Take the first three components as the velocity v and remove its normal part with n_b.
  S[b] = wp.vec4(v[0], v[1], v[2], averaged chi)
  roce[b] = u_tau(length of v, lejos, nu)

Warp rules: variables changed inside a loop or an if must be created before it with float(...), int(...), wp.vec3(...) or wp.vec4(...). The loop limits here are variables: use `for i in range(-radio, radio + 1)`. Use wp.exp, wp.max, wp.dot, wp.length, wp.floor, wp.clamp. In kernels, both arguments of an operation must have the same type: convert with float() or int(). To skip a neighbour, use `continue` or nested ifs.
