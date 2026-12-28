// velocidad_borde, de prototipo/borde.py: la direccion de S con la velocidad que da Bernoulli
// (gas isotermo, como el de la red) con la presion suavizada a lo largo de la pared.
@group(0) @binding(0) var<storage, read> DIM: array<i32>;   // DIM[0] = number of threads; DIM[1..4] = launch dimensions
@group(0) @binding(1) var<storage, read> PAR: array<f32>;   // the arguments that are not arrays, in order:
//   PAR[0] = U
//   PAR[1] = per (integer: use i32(...))
//   PAR[2] = radio (integer: use i32(...))
//   PAR[3] = sigma
@group(0) @binding(2) var<storage, read> lista: array<i32>;   // 1d of vec3i, shape (DIM[5]); element [i] starts at 3 * (i)
@group(0) @binding(3) var<storage, read> N: array<f32>;   // 1d of vec4f, shape (DIM[9]); element [i] starts at 4 * (i)
@group(0) @binding(4) var<storage, read> Q: array<f32>;   // 2d of float32, shape (DIM[13], DIM[14]); element [i, j] starts at (i) * DIM[14] + j
@group(0) @binding(5) var<storage, read> bid: array<i32>;   // 3d of int32, shape (DIM[17], DIM[18], DIM[19]); element [i, j, k] starts at ((i) * DIM[18] + j) * DIM[19] + k
@group(0) @binding(6) var<storage, read> P: array<f32>;   // 1d of float32, shape (DIM[21]); element [i] starts at i
@group(0) @binding(7) var<storage, read> S: array<f32>;   // 1d of vec4f, shape (DIM[25]); element [i] starts at 4 * (i)
@group(0) @binding(8) var<storage, read_write> V: array<f32>;   // 1d of vec4f, shape (DIM[29]); element [i] starts at 4 * (i)

@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) id: vec3<u32>) {
    let t = i32(id.x);   // number of the thread: wp.tid() when the launch has 1 dimension. With 3 dimensions: x = t / (DIM[2] * DIM[3]), y = (t / DIM[3]) % DIM[2], z = t % DIM[3]
    if (t >= DIM[0]) { return; }
    let b = t;
    let per = i32(PAR[1]);
    let radio = i32(PAR[2]);
    let sigma = PAR[3];
    let U = PAR[0];
    let c = vec3<i32>(lista[3 * b], lista[3 * b + 1], lista[3 * b + 2]);
    let nb = vec3<f32>(N[4 * b], N[4 * b + 1], N[4 * b + 2]);
    var s = vec3<f32>(S[4 * b], S[4 * b + 1], S[4 * b + 2]);
    let m = length(s);
    if (m < 1e-7) {
        V[4 * b] = 0.0;
        V[4 * b + 1] = 0.0;
        V[4 * b + 2] = 0.0;
        V[4 * b + 3] = S[4 * b + 3];
        return;
    }
    let ny = DIM[18];
    var ry = radio;
    var w = 1e-6;
    var p = 1e-6 * P[b];
    if (ny == 1) { ry = 0; }
    for (var i = -radio; i <= radio; i++) {
        for (var j = -ry; j <= ry; j++) {
            for (var k = -radio; k <= radio; k++) {
                var x = c.x + i;
                var y = c.y + j;
                let z = c.z + k;
                if (per == 1) { y = (y + ny * 8) % ny; }
                if (x < 0 || x >= DIM[17] || y < 0 || y >= ny || z < 0 || z >= DIM[19]) { continue; }
                let a = bid[(x * ny + y) * DIM[19] + z];
                if (a < 0) { continue; }
                let q = Q[a * DIM[14]] * max(dot(vec3<f32>(N[4 * a], N[4 * a + 1], N[4 * a + 2]), nb), 0.0) * exp(-f32(i * i + j * j + k * k) / (2.0 * sigma * sigma));
                w += q;
                p += q * P[a];
            }
        }
    }
    let ue = sqrt(max(U * U - 2.0 / 3.0 * log(max(1.0 + p / w, 0.1)), 0.0));
    s = s * (ue / m);
    V[4 * b] = s.x;
    V[4 * b + 1] = s.y;
    V[4 * b + 2] = s.z;
    V[4 * b + 3] = S[4 * b + 3];
}