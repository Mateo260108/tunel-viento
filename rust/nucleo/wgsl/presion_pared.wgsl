// presion_pared, de prototipo/borde.py: exceso de densidad a `lejos` celdas de la pared, promediado en el tiempo.
@group(0) @binding(0) var<storage, read> DIM: array<i32>;
@group(0) @binding(1) var<storage, read> PAR: array<f32>;   // PAR[0] = lejos, PAR[1] = per, PAR[2] = alfa
@group(0) @binding(2) var<storage, read> lista: array<i32>;   // 1d vec3i
@group(0) @binding(3) var<storage, read> N: array<f32>;       // 1d vec4f
@group(0) @binding(4) var<storage, read> bid: array<i32>;     // 3d
@group(0) @binding(5) var<storage, read> g: array<f32>;       // 4d, la primera dimension son las 19 direcciones
@group(0) @binding(6) var<storage, read_write> P: array<f32>; // 1d

@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) id: vec3<u32>) {
    let b = i32(id.x);
    if (b >= DIM[0]) { return; }
    let lejos = PAR[0];
    let per = i32(PAR[1]);
    let alfa = PAR[2];
    let nx = DIM[13]; let ny = DIM[14]; let nz = DIM[15];
    let d = lejos - N[4 * b + 3];
    let x = vec3<f32>(f32(lista[3 * b]) + d * N[4 * b],
                      f32(lista[3 * b + 1]) + d * N[4 * b + 1],
                      f32(lista[3 * b + 2]) + d * N[4 * b + 2]);
    let c = vec3<i32>(i32(floor(x.x)), i32(floor(x.y)), i32(floor(x.z)));
    var w = 0.0;
    var p = 0.0;
    for (var a = 0; a < 8; a++) {
        let i = a & 1;
        let j = (a >> 1u) & 1;
        let k = (a >> 2u) & 1;
        let X = clamp(c.x + i, 0, nx - 1);
        var Y = c.y + j;
        let Z = clamp(c.z + k, 0, nz - 1);
        if (per == 1) {
            Y = (Y + 4 * ny) % ny;
        } else {
            Y = clamp(Y, 0, ny - 1);
        }
        if (bid[(X * ny + Y) * nz + Z] == -2) { continue; }
        let q = abs(1.0 - f32(i) - (x.x - f32(c.x))) * abs(1.0 - f32(j) - (x.y - f32(c.y))) * abs(1.0 - f32(k) - (x.z - f32(c.z)));
        var dr = 0.0;
        for (var l = 0; l < 19; l++) {
            dr += g[((l * DIM[18] + X) * DIM[19] + Y) * DIM[20] + Z];
        }
        w += q;
        p += q * dr;
    }
    if (w > 1e-6) {
        P[b] = P[b] + alfa * (p / w - P[b]);
    }
}