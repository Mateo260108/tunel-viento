// turbia, de prototipo/lbm.py: turbulencia en las celdas de pared, la que ha decidido `reparte`. EJEMPLO: así se traduce un núcleo.
@group(0) @binding(0) var<storage, read> DIM: array<i32>;
@group(0) @binding(1) var<storage, read> PAR: array<f32>;
@group(0) @binding(2) var<storage, read> lista: array<i32>;       // 1d vec3i
@group(0) @binding(3) var<storage, read> G: array<f32>;           // 1d vec4f
@group(0) @binding(4) var<storage, read_write> chi: array<f32>;   // 3d float32, forma (DIM[13], DIM[14], DIM[15])

@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) id: vec3<u32>) {
    let b = i32(id.x);
    if (b >= DIM[0]) { return; }
    let x = lista[3 * b]; let y = lista[3 * b + 1]; let z = lista[3 * b + 2];
    chi[(x * DIM[14] + y) * DIM[15] + z] = G[4 * b + 3];
}
