out: rust/malla/src/lib.rs
test: tests/test_malla.py
context: herramientas/glb.py rust/malla/examples/lee.rs rust/malla/Cargo.toml
---
Write the Rust library file `rust/malla/src/lib.rs` (edition 2021). It reads a 3D part from GLB or STL bytes. Only use the standard library and `serde_json`. No `unsafe`, no `unwrap()` or indexing that can panic on bad input: every problem returns `Err(String)` with a short message in Spanish.

The Python file `glb.py` is the reference: your GLB reader must give the same names, the same vertices (same order, not merged) and the same triangles as its function `leer(ruta)` with `normales=False`.

Public items, exactly these:

    #[derive(Clone, Debug, Default)]
    pub struct Pieza { pub nombre: String, pub v: Vec<[f64; 3]>, pub f: Vec<[u32; 3]> }
    pub fn leer_glb(b: &[u8]) -> Result<Vec<Pieza>, String>
    pub fn leer_stl(b: &[u8], nombre: &str) -> Result<Pieza, String>
    pub fn soldar(p: &Pieza, tol: f64) -> Pieza
    pub fn aristas_malas(p: &Pieza) -> usize
    pub fn volumen(p: &Pieza) -> f64

`leer_glb`:
- Bytes 0..4 must be `glTF`. Then u32 version, u32 total length (little endian). Then chunks: u32 length, u32 type, data. The first chunk is JSON (type 0x4E4F534A). The second is binary (type 0x004E4942). If a chunk says it is longer than the bytes that remain, return Err.
- Read accessors through bufferViews. `byteOffset` is optional in both (default 0). `byteStride` is optional in the bufferView (default: tightly packed). Check every read against the end of the binary chunk and return Err if it does not fit.
- Positions are f32 VEC3 (componentType 5126). Indices are u8 (5121), u16 (5123) or u32 (5125). If a primitive has no `indices`, use 0, 1, 2, ... An index that is >= the number of vertices of its primitive is an Err.
- Walk the nodes of the scene `scene` (default 0) depth first: the node itself, then its `children` in order. The matrix of a node is parent * local. Local is `matrix` (16 numbers, column by column) or translation * rotation * scale. Rotation is a quaternion [x, y, z, w]. If the depth is more than 100, return Err (it is a loop).
- A node with `mesh` gives one Pieza: join all its primitives, adding the vertex offset to the indices. Name: the node `name`, or `nodo{i}` where i is the node index. If the name is already used, add `'` until it is new.
- Use f64 for all the math. After the matrix, convert each vertex from metres with Y up to millimetres with Z up: [x * 1000, -z * 1000, y * 1000].

`leer_stl`:
- Binary if the file has at least 84 bytes and its size is exactly 84 + 50 * n, where n is the u32 at byte 80 (a binary file can also start with the word `solid`). Each triangle is 50 bytes: normal (3 f32, ignore it), 3 vertices (3 f32 each), 2 extra bytes.
- If it is not binary: it must be text that starts with `solid`. Read every line that starts with `vertex` followed by 3 numbers. If there are no vertices, or the count is not a multiple of 3, or a number is wrong, return Err. If it does not start with `solid`, return Err.
- Units are millimetres, Z up: do not change them. Do not merge vertices: 3 per triangle.

`soldar`: merge the vertices that have the same key (x / tol).round(), (y / tol).round(), (z / tol).round() as i64 (use a HashMap; keep the first vertex of each key and the order of first appearance). Remove the triangles that have two equal indices after merging.

`aristas_malas`: number of undirected edges (smaller index, larger index) that are used by an odd number of triangles. A closed part gives 0.

`volumen`: sum over triangles of a · (b × c) / 6, in mm3, as f64.
