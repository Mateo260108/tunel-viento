// usa: cierres.wgsl
// avanza_capa, de prototipo/fina.py: avanza la capa limite a lo largo de la pared,
// promediando las celdas de la pared de enfrente con un nucleo gaussiano, y cierra con paso_capa.
@group(0) @binding(0) var<storage, read> DIM: array<i32>;   // DIM[0] = number of threads; DIM[1..4] = launch dimensions
@group(0) @binding(1) var<storage, read> PAR: array<f32>;   // the arguments that are not arrays, in order:
//   PAR[0] = nu
//   PAR[1] = per (integer: use i32(...))
//   PAR[2] = salto
//   PAR[3] = sigma
//   PAR[4] = ncrit
@group(0) @binding(2) var<storage, read> lista: array<i32>;   // 1d of vec3i, shape (DIM[5]); element [i] starts at 3 * (i)
@group(0) @binding(3) var<storage, read> N: array<f32>;   // 1d of vec4f, shape (DIM[9]); element [i] starts at 4 * (i)
@group(0) @binding(4) var<storage, read> Q: array<f32>;   // 2d of float32, shape (DIM[13], DIM[14]); element [i, j] starts at (i) * DIM[14] + j
@group(0) @binding(5) var<storage, read> bid: array<i32>;   // 3d of int32, shape (DIM[17], DIM[18], DIM[19]); element [i, j, k] starts at ((i) * DIM[18] + j) * DIM[19] + k
@group(0) @binding(6) var<storage, read> S: array<f32>;   // 1d of vec4f, shape (DIM[21]); element [i] starts at 4 * (i)
@group(0) @binding(7) var<storage, read> E: array<f32>;   // 1d of vec4f, shape (DIM[25]); element [i] starts at 4 * (i)
@group(0) @binding(8) var<storage, read_write> E2: array<f32>;   // 1d of vec4f, shape (DIM[29]); element [i] starts at 4 * (i)

@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) id: vec3<u32>) {
    let b = i32(id.x);
    if (b >= DIM[0]) { return; }
    let nu = PAR[0];
    let per = i32(PAR[1]);
    let salto = PAR[2];
    let sigma = PAR[3];
    let ncrit = PAR[4];

    let x = lista[3 * b];
    let y = lista[3 * b + 1];
    let z = lista[3 * b + 2];

    let v = vec3<f32>(S[4 * b], S[4 * b + 1], S[4 * b + 2]);
    let m = length(v);

    if (m < 1e-7) {
        E2[4 * b] = E[4 * b];
        E2[4 * b + 1] = E[4 * b + 1];
        E2[4 * b + 2] = E[4 * b + 2];
        E2[4 * b + 3] = E[4 * b + 3];
        return;
    }

    let s = v / m;
    let nb = vec3<f32>(N[4 * b], N[4 * b + 1], N[4 * b + 2]);

    let nx = DIM[17];
    let ny = DIM[18];
    let nz = DIM[19];

    let rr = 3;
    var ry = 3;
    if (ny == 1) { ry = 0; }

    var sum_w = 0.0;
    var sum_wa = 0.0;
    var sum_wm = 0.0;
    var sum_we = vec4<f32>(0.0, 0.0, 0.0, 0.0);

    for (var i = -rr; i <= rr; i++) {
        for (var j = -ry; j <= ry; j++) {
            for (var k = -rr; k <= rr; k++) {
                var xi = x + i;
                var yi = y + j;
                let zi = z + k;

                var ok = 1;

                if (xi < 0 || xi >= nx) { ok = 0; }
                if (zi < 0 || zi >= nz) { ok = 0; }

                if (per == 1) {
                    yi = (y + j + ny * 4) % ny;
                } else {
                    if (yi < 0 || yi >= ny) { ok = 0; }
                }

                if (ok == 1) {
                    let a = bid[(xi * ny + yi) * nz + zi];
                    if (a >= 0) {
                        let r = vec3<f32>(f32(i), f32(j), f32(k));
                        let along = dot(r, s);
                        if (along <= -0.3) {
                            let va = vec3<f32>(S[4 * a], S[4 * a + 1], S[4 * a + 2]);
                            let ma = length(va);
                            if (ma >= 1e-7) {
                                let na = vec3<f32>(N[4 * a], N[4 * a + 1], N[4 * a + 2]);
                                let q = r + salto * s;
                                let dot_qq = dot(q, q);

                                let weight = max(Q[a * DIM[14]], 0.05) * max(0.0, dot(na, nb)) * max(0.0, dot(va, s) / ma) * exp(-dot_qq / (2.0 * sigma * sigma));

                                sum_w = sum_w + weight;
                                sum_wa = sum_wa + weight * along;
                                sum_wm = sum_wm + weight * ma;
                                sum_we = sum_we + weight * vec4<f32>(E[4 * a], E[4 * a + 1], E[4 * a + 2], E[4 * a + 3]);
                            }
                        }
                    }
                }
            }
        }
    }

    if (sum_w < 1e-3) {
        let theta0 = sqrt(0.075 * nu * salto / m);
        E2[4 * b] = theta0;
        E2[4 * b + 1] = 2.36;
        E2[4 * b + 2] = 0.0;
        E2[4 * b + 3] = 0.0;
        return;
    }

    let L = -(sum_wa / sum_w);
    let u0 = sum_wm / sum_w;
    var e = sum_we / sum_w;

    let g = e[3];
    if (g >= 0.5) {
        e = vec4<f32>(e[0], e[1], e[2], 1.0);
    } else {
        e = vec4<f32>(e[0], e[1], e[2], 0.0);
    }

    let res = paso_capa(e, u0, m, L, nu, ncrit);
    E2[4 * b] = res[0];
    E2[4 * b + 1] = res[1];
    E2[4 * b + 2] = res[2];
    E2[4 * b + 3] = res[3];
}