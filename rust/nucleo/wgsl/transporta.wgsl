// usa: sa.wgsl
// transporta, de prototipo/sa_transporte.py: un paso de la ecuacion de Spalart-Allmaras.
// A menos de `lejos` celdas de la pared la velocidad es una recta (lbm.py, ley 4): su torbellino
// se corrige al de la ley logaritmica, que crece hacia la pared como 1 / distancia.
@group(0) @binding(0) var<storage, read> DIM: array<i32>;   // DIM[0] = number of threads; DIM[1..4] = launch dimensions
@group(0) @binding(1) var<storage, read> PAR: array<f32>;   // the arguments that are not arrays, in order:
//   PAR[0] = nu
//   PAR[1] = per (integer: use i32(...))
//   PAR[2] = lejos
@group(0) @binding(2) var<storage, read> c: array<f32>;   // 3d of float32, shape (DIM[5], DIM[6], DIM[7]); element [i, j, k] starts at ((i) * DIM[6] + j) * DIM[7] + k
@group(0) @binding(3) var<storage, read_write> cn: array<f32>;   // 3d of float32, shape (DIM[9], DIM[10], DIM[11]); element [i, j, k] starts at ((i) * DIM[10] + j) * DIM[11] + k
@group(0) @binding(4) var<storage, read> u: array<f32>;   // 3d of vec3f, shape (DIM[13], DIM[14], DIM[15]); element [i, j, k] starts at 3 * (((i) * DIM[14] + j) * DIM[15] + k)
@group(0) @binding(5) var<storage, read> bid: array<i32>;   // 3d of int32, shape (DIM[17], DIM[18], DIM[19]); element [i, j, k] starts at ((i) * DIM[18] + j) * DIM[19] + k
@group(0) @binding(6) var<storage, read> D: array<f32>;   // 3d of float32, shape (DIM[21], DIM[22], DIM[23]); element [i, j, k] starts at ((i) * DIM[22] + j) * DIM[23] + k

// Las funciones del prototipo reciben las listas; aqui leen los enlaces globales (una funcion no puede recibir un array de storage).

fn npos(axis: i32, x: i32, y: i32, z: i32, off: i32, ny: i32, per: i32) -> vec3<i32> {
    var ix = x;
    var iy = y;
    var iz = z;
    if (axis == 0) {
        ix = x + off;
    } else if (axis == 1) {
        if (per == 1) {
            iy = (y + off + 2 * ny) % ny;
        } else {
            iy = y + off;
        }
    } else {
        iz = z + off;
    }
    return vec3<i32>(ix, iy, iz);
}

fn vale(x: i32, y: i32, z: i32, per: i32) -> i32 {
    let ny = DIM[18];
    var yy = y;
    if (per == 1) {
        yy = (y + 2 * ny) % ny;
    }
    if (x < 0) { return 0; }
    if (x >= DIM[17]) { return 0; }
    if (yy < 0) { return 0; }
    if (yy >= ny) { return 0; }
    if (z < 0) { return 0; }
    if (z >= DIM[19]) { return 0; }
    if (bid[(x * ny + yy) * DIM[19] + z] == -2) { return 0; }
    return 1;
}

fn lee(x: i32, y: i32, z: i32, per: i32) -> f32 {
    let ny = DIM[6];
    var yy = y;
    if (per == 1) {
        yy = (y + 2 * ny) % ny;
    }
    return c[(x * ny + yy) * DIM[7] + z];
}

fn leeu(x: i32, y: i32, z: i32, per: i32) -> vec3<f32> {
    let ny = DIM[14];
    var yy = y;
    if (per == 1) {
        yy = (y + 2 * ny) % ny;
    }
    let e = 3 * ((x * ny + yy) * DIM[15] + z);
    return vec3<f32>(u[e], u[e + 1], u[e + 2]);
}

fn psi(p: f32, q: f32) -> f32 {
    if (p * q > 0.0) {
        return 2.0 * p * q / (p + q);
    }
    return 0.0;
}

@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) id: vec3<u32>) {
    let t = i32(id.x);   // number of the thread: wp.tid() when the launch has 1 dimension. With 3 dimensions: x = t / (DIM[2] * DIM[3]), y = (t / DIM[3]) % DIM[2], z = t % DIM[3]
    if (t >= DIM[0]) { return; }
    let x = t / (DIM[2] * DIM[3]);
    let y = (t / DIM[3]) % DIM[2];
    let z = t % DIM[3];
    let nu = PAR[0];
    let per = i32(PAR[1]);
    let lejos = PAR[2];

    let nx = DIM[5];
    let ny = DIM[6];

    let b = bid[(x * DIM[18] + y) * DIM[19] + z];
    let c0i = (x * DIM[6] + y) * DIM[7] + z;
    let cni = (x * DIM[10] + y) * DIM[11] + z;

    if (b != -1 && b != -5) {
        cn[cni] = c[c0i];
        return;
    }

    if (x == 0) {
        cn[cni] = c[c0i];
        return;
    }

    if (x == nx - 1) {
        cn[cni] = c[((x - 1) * DIM[6] + y) * DIM[7] + z];
        return;
    }

    let c0 = c[c0i];
    let ue = 3 * ((x * DIM[14] + y) * DIM[15] + z);
    let u0 = vec3<f32>(u[ue], u[ue + 1], u[ue + 2]);

    var adv = 0.0;
    var suma = 0.0;
    var coef = 0.0;
    var grad2 = 0.0;
    var cx = 0.0;
    var cy = 0.0;
    var cz = 0.0;

    for (var a = 0; a < 3; a++) {
        let pp = npos(a, x, y, z, 1, ny, per);
        let pm = npos(a, x, y, z, -1, ny, per);

        let vp = vale(pp.x, pp.y, pp.z, per);
        let vm = vale(pm.x, pm.y, pm.z, per);

        var cp = c0;
        if (vp == 1) {
            cp = lee(pp.x, pp.y, pp.z, per);
        }

        var cm = c0;
        if (vm == 1) {
            cm = lee(pm.x, pm.y, pm.z, per);
        }

        var ua = 0.0;
        if (a == 0) { ua = u0.x; } else if (a == 1) { ua = u0.y; } else { ua = u0.z; }

        var cmm = cm;
        var cpp = cp;
        var right = 0.0;
        var left = 0.0;

        if (ua >= 0.0) {
            if (vm == 1) {
                let pmm = npos(a, x, y, z, -2, ny, per);
                if (vale(pmm.x, pmm.y, pmm.z, per) == 1) {
                    cmm = lee(pmm.x, pmm.y, pmm.z, per);
                }
            }
            right = c0 + 0.5 * psi(c0 - cm, cp - c0);
            left = cm + 0.5 * psi(cm - cmm, c0 - cm);
        } else {
            if (vp == 1) {
                let ppp = npos(a, x, y, z, 2, ny, per);
                if (vale(ppp.x, ppp.y, ppp.z, per) == 1) {
                    cpp = lee(ppp.x, ppp.y, ppp.z, per);
                }
            }
            right = cp - 0.5 * psi(cpp - cp, cp - c0);
            left = c0 - 0.5 * psi(cp - c0, c0 - cm);
        }

        adv = adv + ua * (right - left);

        let ap = nu / sigma * (1.0 + 0.5 * (c0 + cp));
        let am = nu / sigma * (1.0 + 0.5 * (c0 + cm));
        suma = suma + ap * cp + am * cm;
        coef = coef + ap + am;

        var ga = 0.0;
        if (vp == 1 && vm == 1) {
            ga = 0.5 * (cp - cm);
        } else {
            ga = cp - cm;
        }
        grad2 = grad2 + ga * ga;

        var up = vec3<f32>(0.0, 0.0, 0.0);
        var um = vec3<f32>(0.0, 0.0, 0.0);
        if (vp == 1) {
            up = leeu(pp.x, pp.y, pp.z, per);
        }
        if (vm == 1) {
            um = leeu(pm.x, pm.y, pm.z, per);
        }

        var d = vec3<f32>(0.0, 0.0, 0.0);
        if (vp == 1 && vm == 1) {
            d = 0.5 * (up - um);
        } else if (vp == 1) {
            d = up - u0;
        } else if (vm == 1) {
            d = u0 - um;
        }

        if (a == 0) {
            cy = cy - d.z;
            cz = cz + d.y;
        } else if (a == 1) {
            cx = cx + d.z;
            cz = cz - d.x;
        } else {
            cx = cx - d.y;
            cy = cy + d.x;
        }
    }

    var omega = length(vec3<f32>(cx, cy, cz));

    let d0 = max(D[(x * DIM[22] + y) * DIM[23] + z], 0.05);
    omega = omega * max(1.0, lejos / d0);
    let tt = sa_tasas(c0, omega, d0, nu);

    var val = (c0 + tt.x * c0 - adv + suma + nu * cb2 / sigma * grad2) / (1.0 + coef + tt.y);
    val = max(val, 0.0);

    cn[cni] = val;
}