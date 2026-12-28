out: rust/arbol/src/lib.rs
test: tests/test_arbol.py
context: rust/arbol/examples/consulta.rs
---
Write the Rust library file `rust/arbol/src/lib.rs` (edition 2021, standard library only, no `unsafe`). It answers questions about a surface made of triangles, using a bounding volume tree (BVH). All math in f64. Comments short and in Spanish.

Public items, exactly these:

    pub struct Cercano { pub d: f64, pub punto: [f64; 3], pub cara: usize }
    pub struct Golpe { pub t: f64, pub cara: usize, pub normal: [f64; 3] }
    pub struct Arbol { /* private fields */ }
    impl Arbol {
        pub fn nuevo(v: &[[f64; 3]], f: &[[u32; 3]]) -> Result<Arbol, String>
        pub fn cercano(&self, p: [f64; 3], max: f64) -> Option<Cercano>
        pub fn rayo(&self, o: [f64; 3], d: [f64; 3], max: f64) -> Option<Golpe>
        pub fn vueltas(&self, p: [f64; 3]) -> f64
    }

`nuevo`: Err (message in Spanish) if there are no triangles or an index is >= v.len(). Copy the 3 points of each triangle. Build a binary tree: each node has a box (min, max). Split the triangles of a node at the median of their centroids, along the longest axis of the box of the centroids (use select_nth_unstable_by with total_cmp on indices). A leaf has at most 4 triangles. Splitting by the median always halves the list, so it also works when all centroids are equal. Store the nodes in a Vec, and the original triangle index of each entry: `cara` in the results is the index in `f`.
For `vueltas`, store also in each node, from all its triangles: the sum of the area vectors n = 0.5 * (b - a) x (c - a); the centre q = area-weighted mean of the centroids (if the total area is 0, use the centre of the box); and the radius = largest distance from q to a vertex of its triangles.

`cercano`: the point of the surface closest to p, only if its distance is <= max; else None. Visit the tree with a stack, closest child first, and skip a node if the distance from p to its box is greater than the best distance so far (or than `max`, if that is smaller). Closest point of a triangle (a, b, c): 
- candidates are the closest points on the 3 edges (project on the segment, clamp t to 0..1; if the edge has length 0, use its first point);
- if the normal n = (b - a) x (c - a) has n·n > 0, project p on the plane; if the projection h is inside (for each edge from p0 to p1: ((p1 - p0) x (h - p0)) · n >= 0), h is also a candidate.
- keep the candidate with the smallest distance. Do not use barycentric formulas with regions: they fail in very thin triangles.

`rayo`: first hit of the ray o + t * d (d has length 1) with 0 <= t <= max. Both sides of a triangle count. Moller-Trumbore: e1 = b - a, e2 = c - a, h = d x e2, det = e1·h; skip only if det == 0.0; u = (o - a)·h / det; q = (o - a) x e1; w = d·q / det; t = e2·q / det; it hits if u >= 0, w >= 0, u + w <= 1, 0 <= t <= max. Return the smallest t. `normal` is e1 x e2 divided by its length (it does not depend on the ray). For the box test use the slab method, and take care with direction components equal to 0: if d[k] == 0 the ray misses the box when o[k] is outside [min[k], max[k]], and otherwise this axis gives no limit. Make every box a little bigger when you build it (1e-9 times the largest absolute coordinate, plus 1e-12) so that flat boxes are not missed.

`vueltas`: the generalized winding number of the surface around p (about 1 or -1 inside a closed surface, 0 outside). Start at the root. For a node with |p - q| > 6 * radius, add the far value N·(q - p) / |q - p|^3, where N is the sum of the area vectors. Otherwise go to the children. In a leaf that is not far, for each triangle with A = a - p, B = b - p, C = c - p add the solid angle 2 * atan2(A·(B x C), |A||B||C| + (A·B)|C| + (B·C)|A| + (C·A)|B|). At the end divide the total by 4 * pi.
