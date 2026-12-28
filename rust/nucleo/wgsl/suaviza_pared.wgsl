// usa: sa.wgsl
// suaviza_pared, de prototipo/pared.py: suaviza la velocidad y la turbulencia a lo largo de la pared con un gaussiano, y saca el roce con u_tau.
@group(0) @binding(0) var<storage, read> DIM: array<i32>;
@group(0) @binding(1) var<storage, read> PAR: array<f32>;   // PAR[0]=per, PAR[1]=radio, PAR[2]=sigma, PAR[3]=lejos, PAR[4]=nu
@group(0) @binding(2) var<storage, read> lista: array<i32>;   // 1d vec3i
@group(0) @binding(3) var<storage, read> N: array<f32>;       // 1d vec4f
@group(0) @binding(4) var<storage, read> Q: array<f32>;       // 2d
@group(0) @binding(5) var<storage, read> bid: array<i32>;     // 3d
@group(0) @binding(6) var<storage, read> W: array<f32>;       // 1d vec4f
@group(0) @binding(7) var<storage, read_write> S: array<f32>; // 1d vec4f
@group(0) @binding(8) var<storage, read_write> roce: array<f32>;

@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) id: vec3<u32>) {
    let b = i32(id.x);
    if (b >= DIM[0]) { return; }
    let per = i32(PAR[0]);
    let radio = i32(PAR[1]);
    let sigma = PAR[2];
    let lejos = PAR[3];
    let nu = PAR[4];
    let px = lista[3 * b];
    let py = lista[3 * b + 1];
    let pz = lista[3 * b + 2];
    let nb = vec3<f32>(N[4 * b], N[4 * b + 1], N[4 * b + 2]);
    let nx = DIM[17]; let ny = DIM[18]; let nz = DIM[19];
    var ry = radio;
    if (ny == 1) { ry = 0; }
    var wsum = 0.0;
    var vsum = vec3<f32>(0.0);
    var csum = 0.0;
    for (var i = -radio; i <= radio; i++) {
        for (var j = -ry; j <= ry; j++) {
            for (var k = -radio; k <= radio; k++) {
                let cx = px + i;
                let cz = pz + k;
                if (cx < 0 || cx >= nx) { continue; }
                if (cz < 0 || cz >= nz) { continue; }
                var cy = 0;
                if (per == 1) {
                    cy = (py + j + ny * 4) % ny;
                } else {
                    cy = py + j;
                    if (cy < 0 || cy >= ny) { continue; }
                }
                let a = bid[(cx * ny + cy) * nz + cz];
                if (a < 0) { continue; }
                let na = vec3<f32>(N[4 * a], N[4 * a + 1], N[4 * a + 2]);
                var nd = dot(na, nb);
                nd = max(nd, 0.0);
                let dist2 = f32(i * i + j * j + k * k);
                let gauss = exp(-dist2 / (2.0 * sigma * sigma));
                var weight = Q[a * DIM[14]] * nd * gauss;
                if (i == 0 && j == 0 && k == 0) {
                    weight += 1e-6;
                }
                let wa0 = W[4 * a];
                let wa1 = W[4 * a + 1];
                let wa2 = W[4 * a + 2];
                let wa3 = W[4 * a + 3];
                wsum += weight;
                vsum += weight * vec3<f32>(wa0, wa1, wa2);
                csum += weight * wa3;
            }
        }
    }
    if (wsum <= 0.0) {   // celda tapada por una malla mas fina: no tiene vecinas, ni ella misma
        S[4 * b] = 0.0; S[4 * b + 1] = 0.0; S[4 * b + 2] = 0.0; S[4 * b + 3] = 0.0;
        roce[b] = 0.0;
        return;
    }
    vsum = vsum / wsum;
    csum = csum / wsum;
    let vn = dot(vsum, nb);
    vsum = vsum - vn * nb;
    S[4 * b] = vsum.x; S[4 * b + 1] = vsum.y; S[4 * b + 2] = vsum.z; S[4 * b + 3] = csum;
    roce[b] = u_tau(length(vsum), lejos, nu);
}