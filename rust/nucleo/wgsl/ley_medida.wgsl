// usa: roce.wgsl
// ley_medida, de prototipo/ley_medida.py: esfuerzo de pared de cada celda a partir de medidas a dos distancias.
@group(0) @binding(0) var<storage, read> DIM: array<i32>;   // DIM[0] = number of threads; DIM[1..4] = launch dimensions
@group(0) @binding(1) var<storage, read> PAR: array<f32>;   // the arguments that are not arrays, in order:
//   PAR[0] = lejos
//   PAR[1] = nu
@group(0) @binding(2) var<storage, read> S: array<f32>;   // 1d of vec4f, shape (DIM[5]); element [i] starts at 4 * (i)
@group(0) @binding(3) var<storage, read> S2: array<f32>;   // 1d of vec4f, shape (DIM[9]); element [i] starts at 4 * (i)
@group(0) @binding(4) var<storage, read_write> roce: array<f32>;   // 1d of float32, shape (DIM[13]); element [i] starts at i

@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) id: vec3<u32>) {
    let t = i32(id.x);   // number of the thread: wp.tid() when the launch has 1 dimension. With 3 dimensions: x = t / (DIM[2] * DIM[3]), y = (t / DIM[3]) % DIM[2], z = t % DIM[3]
    if (t >= DIM[0]) { return; }
    let b = t;
    let lejos = PAR[0];
    let nu = PAR[1];
    let vx = S[4 * b];
    let vy = S[4 * b + 1];
    let vz = S[4 * b + 2];
    let m = sqrt(vx * vx + vy * vy + vz * vz);
    if (m <= 1e-9) {
        roce[b] = 0.0;
        return;
    }
    let G = (S2[4 * b] * vx + S2[4 * b + 1] * vy + S2[4 * b + 2] * vz) / m - m;
    let c = 0.5 * (S[4 * b + 3] + S2[4 * b + 3]);
    let tm = nu * (1.0 + c * fv1(c)) * G;
    roce[b] = sqrt(roce_medido(m, S[4 * b + 3], tm, lejos + 0.5, lejos, nu));
}