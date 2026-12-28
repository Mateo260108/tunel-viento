// promedia, from prototipo/anidado.py: media de dos instantes seguidos: borra la oscilacion de periodo dos, que la viscosidad del aire no frena
@group(0) @binding(0) var<storage, read> DIM: array<i32>;
@group(0) @binding(1) var<storage, read> PAR: array<f32>;
@group(0) @binding(2) var<storage, read_write> g: array<f32>;   // 4d of float32, shape (DIM[5], DIM[6], DIM[7], DIM[8]); element [i, j, k, l] starts at (((i) * DIM[6] + j) * DIM[7] + k) * DIM[8] + l
@group(0) @binding(3) var<storage, read> h: array<f32>;   // 4d of float32, shape (DIM[9], DIM[10], DIM[11], DIM[12]); element [i, j, k, l] starts at (((i) * DIM[10] + j) * DIM[11] + k) * DIM[12] + l
@group(0) @binding(4) var<storage, read> bid: array<i32>;   // 3d of int32, shape (DIM[13], DIM[14], DIM[15]); element [i, j, k] starts at ((i) * DIM[14] + j) * DIM[15] + k

@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) id: vec3<u32>) {
    let t = i32(id.x);
    if (t >= DIM[0]) { return; }
    let x = t / (DIM[2] * DIM[3]);
    let y = (t / DIM[3]) % DIM[2];
    let z = t % DIM[3];
    let b = bid[(x * DIM[14] + y) * DIM[15] + z];
    if (b >= -1 || b == -5) {
        for (var i = 0; i < 19; i++) {
            let og = ((i * DIM[6] + x) * DIM[7] + y) * DIM[8] + z;
            let oh = ((i * DIM[10] + x) * DIM[11] + y) * DIM[12] + z;
            g[og] = 0.5 * (g[og] + h[oh]);
        }
    }
}