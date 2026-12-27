out: banco/capa.py
test: tests/test_capa.py
---
Write a Python module with four functions. Only numpy (import numpy as np).

1. def cf_ks(re_theta)
   Skin friction of a flat plate, for a number or an array: L = log10(re_theta); return 1 / (17.08 * L**2 + 25.11 * L + 6.012)

2. def integra(y, u) -> dict
   y: distances to the wall, increasing, first one > 0. u: velocity at those points.
   ue = max(u). r = u / ue.
   Displacement thickness: delta_ast = y[0] * (1 - r[0]) + trapezoid integral of (1 - r) over y.
   Momentum thickness: theta = y[0] * r[0] * (1 - r[0]) + trapezoid integral of r * (1 - r) over y.
   Write the trapezoid rule by hand with np.diff: np.trapz does not exist in new numpy.
   But only integrate up to the first point where r reaches its maximum (index np.argmax(r)), included.
   H = delta_ast / theta (nan if theta is 0).
   delta99: the y where r first reaches 0.99, with linear interpolation between the previous point and that one (if it is the first point, y[0]).
   Return a dict with keys ue, delta_ast, theta, H, delta99, as Python floats.

3. def placa(largo, grueso, cola=100.0, n=40) -> array of shape (m, 2)
   Outline of a flat plate, as points (x, z), counter-clockwise, closed (do not repeat the first point), symmetric about z = 0, no repeated points.
   h = grueso / 2. The nose is half an ellipse: centre at x = 3 * grueso, half-axis 3 * grueso in x and h in z. So it goes from x = 0 to x = 3 * grueso.
   The top is flat at z = h from x = 3 * grueso to x = largo - cola. Then a straight line goes down to the sharp trailing edge at (largo, 0). The bottom is the mirror image.
   Order: start at the trailing edge (largo, 0), then the top corner (largo - cola, h), then the nose ellipse from the angle pi/2 to 3*pi/2 with 2 * n + 1 points (x = 3 * grueso * (1 + cos t), z = h * sin t), then the bottom corner (largo - cola, -h).

4. def prisma(p, y0, y1) -> (v, f)
   Closed triangle mesh: the outline p (points (x, z), counter-clockwise, convex) extruded along y from y0 to y1. n = len(p).
   v: float array (2n, 3) with rows (x, y, z): first the n points at y0, then the n points at y1.
   f: int array of triangles with outward normals. No two triangles overlap, every edge is shared by exactly two triangles.
   The end caps are fans from the point 0: triangles (0, i, i + 1) for i = 1 .. n - 2.
   Careful with the orientation: the frame is (x, y, z), so a counter-clockwise outline in the (x, z) plane has the normal pointing to -y.
   So the cap at y0 uses (0, i, i + 1) and the cap at y1 uses (n, n + i + 1, n + i).
   Sides, for i in range(n) with j = (i + 1) % n: triangles (i, n + i, j) and (j, n + i, n + j). The normal of the side must point outwards: check it with the sign of the volume, sum of dot(v0, cross(v1, v2)) / 6 must be positive. If the volume of the sides with this order is negative, swap two vertices.
