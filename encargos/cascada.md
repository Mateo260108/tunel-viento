out: prototipo/cascada.py
test: tests/test_cascada.py
---
Write a Python module with one function. Only numpy (import numpy as np). It must be vectorized: no Python loop over points.

def interpola(capas, P, periodico=True) -> array of shape (m, k), float64
   Reads fields stored on nested grids at the points P.
   P: array (m, 3) of points (x, y, z) in mm.
   capas: list of grids, from the coarsest to the finest. Each one is a dict:
     "o": array (3,), position in mm of the centre of cell (0, 0, 0)
     "dx": cell size in mm
     "vale": bool array (nx, ny, nz), True where the cell has data
     "campo": float array (nx, ny, nz, k)

   For each grid, from the coarsest to the finest:
     q = (P - o) / dx;  i0 = floor(q) as int;  t = q - i0
     For each of the 8 corners (a, b, c), each 0 or 1:
        weight = product over the three axes of (t if the corner is 1 else 1 - t)
        cell = i0 + (a, b, c)
        In y: if periodico, wrap with % ny. If not periodico, clip to [0, ny - 1].
        In x and z: a corner outside the grid does not count (weight 0).
        A corner where vale is False does not count (weight 0). A cell with vale False can contain nan: make sure it never enters the sum (0 * nan is nan).
     W = sum of the weights that count. value = sum(weight * campo) / W.
     Where W > 0.5, this grid replaces the result of the coarser grids.
     Where W is between 1e-6 and 0.5, it only fills points that have no result yet.
   At the end, the points that still have no result take the value of the nearest valid cell of the coarsest grid: clip the rounded q of that grid to the grid, and if that cell is not valid, use the mean of all the valid cells of the coarsest grid.
   ny can be 1. The input arrays must not be modified.
