out: prototipo/fina.py
test: tests/test_fina.py
context: prototipo/cierres.py
---
Write a Python module with one NVIDIA Warp kernel. The only imports are: import warp as wp; from cierres import paso_capa. Do not call wp.init.

Data. There is a list of wall cells: lista[b] is the wp.vec3i (x, y, z) of wall cell number b. bid[x, y, z] is b >= 0 for wall cell number b, and negative for the rest. N[b] is a wp.vec4: the first three components are the unit normal of the wall. Q[b, 0] is the wall area of the cell. S[b] is a wp.vec4: the first three components are the velocity along the wall. E[b] is a wp.vec4 with the state of the boundary layer: (theta, H, n, g). per == 1 means that y is periodic.

@wp.kernel
def avanza_capa(lista: wp.array(dtype=wp.vec3i), N: wp.array(dtype=wp.vec4), Q: wp.array2d(dtype=float), bid: wp.array3d(dtype=wp.int32), S: wp.array(dtype=wp.vec4), E: wp.array(dtype=wp.vec4), nu: float, per: int, salto: float, sigma: float, ncrit: float, E2: wp.array(dtype=wp.vec4)):

It is launched with dim = number of wall cells. b = wp.tid(). It computes the new state of cell b from the cells upstream of it.
  v = first three components of S[b]. m = length of v. If m < 1e-7: E2[b] = E[b] and return.
  s = v / m. n_b = first three components of N[b].
  Loop i from -3 to 3, j from -ry to ry, k from -3 to 3, where ry = 3, but ry = 0 if ny == 1.
    The neighbour cell is (x + i, y + j, z + k). Skip it if x + i or z + k is outside the grid. In y: wrap with (y + j + ny * 4) % ny if per == 1, else skip it if it is outside.
    a = bid of that cell. Skip it if a < 0.
    r = wp.vec3(float(i), float(j), float(k)). along = dot(r, s). Skip it if along > -0.3 (only cells upstream).
    va = first three components of S[a]. ma = length of va. Skip it if ma < 1e-7.
    q = r + salto * s
    weight = max(Q[a, 0], 0.05) * max(0, dot(n_a, n_b)) * max(0, dot(va, s) / ma) * exp(-dot(q, q) / (2 * sigma * sigma))
    Add to the sums: weight, weight * along, weight * ma, and weight * E[a] (a wp.vec4 sum).
  If the sum of weights is < 1e-3 (nothing upstream: the flow starts here): E2[b] = wp.vec4(sqrt(0.075 * nu * salto / m), 2.36, 0.0, 0.0) and return.
  Divide the sums by the sum of weights: L = -(average of along), u0 = average of ma, e = average state.
  If e[3] is >= 0.5 make it 1.0, else make it 0.0.
  E2[b] = paso_capa(e, u0, m, L, nu, ncrit)

Warp rules: variables changed inside a loop or an if must be created before it with float(...), int(...), wp.vec3(...) or wp.vec4(...). All three loops must have variable limits (rr = int(3); for i in range(-rr, rr + 1)): with constant limits Warp unrolls them and compiling takes minutes. Both arguments of an operation must have the same type: convert with float() or int(). To skip a neighbour, use `continue` or nested ifs. A wp.vec4 cannot be modified by index: build a new one.
