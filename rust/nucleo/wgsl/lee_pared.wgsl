// lee_pared, de prototipo/pared.py: velocidad y turbulencia a `lejos` celdas de la pared, en la normal de cada celda de pared. EJEMPLO con bucles, vecinas y bordes.
@group(0) @binding(0) var<storage, read> DIM: array<i32>;
@group(0) @binding(1) var<storage, read> PAR: array<f32>;         // lejos, per
@group(0) @binding(2) var<storage, read> lista: array<i32>;       // 1d vec3i
@group(0) @binding(3) var<storage, read> N: array<f32>;           // 1d vec4f
@group(0) @binding(4) var<storage, read> u: array<f32>;           // 3d vec3f, forma (DIM[13], DIM[14], DIM[15])
@group(0) @binding(5) var<storage, read> chi: array<f32>;         // 3d
@group(0) @binding(6) var<storage, read> bid: array<i32>;         // 3d
@group(0) @binding(7) var<storage, read_write> W: array<f32>;     // 1d vec4f

@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) id: vec3<u32>) {
    let b = i32(id.x);
    if (b >= DIM[0]) { return; }
    let lejos = PAR[0]; let per = i32(PAR[1]);
    let nx = DIM[13]; let ny = DIM[14]; let nz = DIM[15];
    let pos = vec3<f32>(f32(lista[3 * b]), f32(lista[3 * b + 1]), f32(lista[3 * b + 2]));
    let n = vec3<f32>(N[4 * b], N[4 * b + 1], N[4 * b + 2]);
    let q = pos + (lejos - N[4 * b + 3]) * n;
    let c0 = floor(q);
    let f = q - c0;
    var peso = 0.0; var v = vec3<f32>(0.0); var c = 0.0;
    for (var a = 0; a < 8; a++) {
        let i = (a >> 2u) & 1; let j = (a >> 1u) & 1; let k = a & 1;
        let w = select(1.0 - f.x, f.x, i == 1) * select(1.0 - f.y, f.y, j == 1) * select(1.0 - f.z, f.z, k == 1);
        let x = clamp(i32(c0.x) + i, 0, nx - 1);
        let z = clamp(i32(c0.z) + k, 0, nz - 1);
        var y = i32(c0.y) + j;
        if (per == 1) { y = (y + 2 * ny) % ny; } else { y = clamp(y, 0, ny - 1); }
        let e = (x * ny + y) * nz + z;
        if (bid[e] == -2) { continue; }
        peso += w;
        v += w * vec3<f32>(u[3 * e], u[3 * e + 1], u[3 * e + 2]);
        c += w * chi[e];
    }
    var r = vec4<f32>(0.0);
    if (peso >= 1e-6) {
        v = v / peso;
        v = v - dot(v, n) * n;
        r = vec4<f32>(v, c / peso);
    }
    W[4 * b] = r.x; W[4 * b + 1] = r.y; W[4 * b + 2] = r.z; W[4 * b + 3] = r.w;
}
