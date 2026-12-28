// usa: lbm.wgsl sa.wgsl
// al_grueso, de prototipo/anidado.py: celda gruesa = media de sus ocho finas; la deformacion, media
// tambien de los dos subpasos (gf el ultimo, ga el anterior). Con estado, norma, escribe y nu_de.
// Las funciones del prototipo leen/escriben arrays de almacenamiento; en WGSL una funcion no puede
// recibir un storage array, asi que estado recibe las 19 poblaciones ya leidas, nu_de recibe el valor
// de chi y de bid, y escribe escribe en el enlace global hc (ver notas).
@group(0) @binding(0) var<storage, read> DIM: array<i32>;   // DIM[0] = number of threads; DIM[1..4] = launch dimensions
@group(0) @binding(1) var<storage, read> PAR: array<f32>;   // the arguments that are not arrays, in order:
//   PAR[0] = pf.n[0] (integer: use i32(...))
//   PAR[1] = pf.n[1] (integer: use i32(...))
//   PAR[2] = pf.n[2] (integer: use i32(...))
//   PAR[3] = pf.U
//   PAR[4] = pf.nu
//   PAR[5] = pf.cs
//   PAR[6] = pf.suelo (integer: use i32(...))
//   PAR[7] = pf.lado (integer: use i32(...))
//   PAR[8] = pf.esponja (integer: use i32(...))
//   PAR[9] = pf.ley (integer: use i32(...))
//   PAR[10] = pf.lejos
//   PAR[11] = pf.mezcla
//   PAR[12] = pf.nupared
//   PAR[13] = pf.amort
//   PAR[14] = pf.masa
//   PAR[15] = pf.hib
//   PAR[16] = pf.hibf
//   PAR[17] = pf.ideal (integer: use i32(...))
//   PAR[18] = pf.vk
//   PAR[19] = pf.vx
//   PAR[20] = pf.vz
//   PAR[21] = pf.vr
//   PAR[22] = pf.ang
//   PAR[23] = pc.n[0] (integer: use i32(...))
//   PAR[24] = pc.n[1] (integer: use i32(...))
//   PAR[25] = pc.n[2] (integer: use i32(...))
//   PAR[26] = pc.U
//   PAR[27] = pc.nu
//   PAR[28] = pc.cs
//   PAR[29] = pc.suelo (integer: use i32(...))
//   PAR[30] = pc.lado (integer: use i32(...))
//   PAR[31] = pc.esponja (integer: use i32(...))
//   PAR[32] = pc.ley (integer: use i32(...))
//   PAR[33] = pc.lejos
//   PAR[34] = pc.mezcla
//   PAR[35] = pc.nupared
//   PAR[36] = pc.amort
//   PAR[37] = pc.masa
//   PAR[38] = pc.hib
//   PAR[39] = pc.hibf
//   PAR[40] = pc.ideal (integer: use i32(...))
//   PAR[41] = pc.vk
//   PAR[42] = pc.vx
//   PAR[43] = pc.vz
//   PAR[44] = pc.vr
//   PAR[45] = pc.ang
//   PAR[46] = c0[0] (integer: use i32(...))
//   PAR[47] = c0[1] (integer: use i32(...))
//   PAR[48] = c0[2] (integer: use i32(...))
@group(0) @binding(2) var<storage, read> gf: array<f32>;   // 4d of float32, shape (DIM[5], DIM[6], DIM[7], DIM[8]); element [i, j, k, l] starts at (((i) * DIM[6] + j) * DIM[7] + k) * DIM[8] + l
@group(0) @binding(3) var<storage, read> ga: array<f32>;   // 4d of float32, shape (DIM[9], DIM[10], DIM[11], DIM[12]); element [i, j, k, l] starts at (((i) * DIM[10] + j) * DIM[11] + k) * DIM[12] + l
@group(0) @binding(4) var<storage, read> bf: array<i32>;   // 3d of int32, shape (DIM[13], DIM[14], DIM[15]); element [i, j, k] starts at ((i) * DIM[14] + j) * DIM[15] + k
@group(0) @binding(5) var<storage, read_write> hc: array<f32>;   // 4d of float32, shape (DIM[17], DIM[18], DIM[19], DIM[20]); element [i, j, k, l] starts at (((i) * DIM[18] + j) * DIM[19] + k) * DIM[20] + l
@group(0) @binding(6) var<storage, read> L: array<i32>;   // 1d of vec3i, shape (DIM[21]); element [i] starts at 3 * (i)
@group(0) @binding(7) var<storage, read> xb: array<f32>;   // 3d of float32, shape (DIM[25], DIM[26], DIM[27]); element [i, j, k] starts at ((i) * DIM[26] + j) * DIM[27] + k
@group(0) @binding(8) var<storage, read> xa: array<f32>;   // 3d of float32, shape (DIM[29], DIM[30], DIM[31]); element [i, j, k] starts at ((i) * DIM[30] + j) * DIM[31] + k
@group(0) @binding(9) var<storage, read_write> xc: array<f32>;   // 3d of float32, shape (DIM[33], DIM[34], DIM[35]); element [i, j, k] starts at ((i) * DIM[34] + j) * DIM[35] + k
@group(0) @binding(10) var<storage, read_write> uc: array<f32>;   // 3d of vec3f, shape (DIM[37], DIM[38], DIM[39]); element [i, j, k] starts at 3 * (((i) * DIM[38] + j) * DIM[39] + k)

// resultado de estado: densidad-1, velocidad y deformacion (los tres valores que devuelve el prototipo)
struct Est {
    dr: f32,
    u: vec3<f32>,
    A: array<f32, 6>,
}

// norma de un S6 (xx yy zz xy xz yz), de prototipo/anidado.py
fn norma(A: array<f32, 6>) -> f32 {
    return sqrt(2.0 * (A[0] * A[0] + A[1] * A[1] + A[2] * A[2] + 2.0 * (A[3] * A[3] + A[4] * A[4] + A[5] * A[5])));
}

// densidad-1, velocidad y deformacion S de una celda ya colisionada. El prototipo lee g[i,x,y,z]; aqui
// llegan las 19 poblaciones ya leidas (pop), porque una funcion WGSL no puede recibir un storage array.
fn estado(pop: array<f32, 19>, nu: f32, cs: f32) -> Est {
    var dr = 0.0;
    var j = vec3<f32>(0.0, 0.0, 0.0);
    var A = array<f32, 6>(0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
    for (var i = 0; i < 19; i++) {
        let s = pop[i];
        let X = f32(cx[i]);
        let Y = f32(cy[i]);
        let Z = f32(cz[i]);
        dr += s;
        j += s * vec3<f32>(X, Y, Z);
        A[0] += s * X * X;
        A[1] += s * Y * Y;
        A[2] += s * Z * Z;
        A[3] += s * X * Y;
        A[4] += s * X * Z;
        A[5] += s * Y * Z;
    }
    let r = 1.0 + dr;
    let u = j / r;
    let seg = segundo(r, u);
    A[0] = A[0] - dr / 3.0 - seg[0];
    A[1] = A[1] - dr / 3.0 - seg[1];
    A[2] = A[2] - dr / 3.0 - seg[2];
    A[3] = A[3] - seg[3];
    A[4] = A[4] - seg[4];
    A[5] = A[5] - seg[5];
    let q = norma(A);
    let t0 = 0.5 + 3.0 * nu;
    var t = t0;
    for (var it = 0; it < 3; it++) {
        t = min(t0 + 4.5 * cs * cs * q / (r * (1.0 - t)), 0.95);
    }
    var res = Est();
    res.dr = dr;
    res.u = u;
    let fac = 1.5 / (r * (1.0 - t));
    res.A = array<f32, 6>(A[0] * fac, A[1] * fac, A[2] * fac, A[3] * fac, A[4] * fac, A[5] * fac);
    return res;
}

// viscosidad con la que ha chocado esa celda. El prototipo lee chi[x,y,z] y bid[x,y,z]; aqui llegan los
// dos valores leidos, y los campos de Par que usa (ley, nu, amort).
fn nu_de(c: f32, b: i32, ley: i32, nu: f32, amort: f32) -> f32 {
    if (ley != 4) {
        return nu;
    }
    var r = nu * (1.0 + c * fv1(c));
    if (b == -5) {
        r += amort;
    }
    return r;
}

// escribe la celda gruesa en hc (enlace global). Igual que el prototipo escribe(h, x, y, z, ...).
fn escribe(x: i32, y: i32, z: i32, dr: f32, u: vec3<f32>, S: array<f32, 6>, nu: f32, cs: f32) {
    let r = 1.0 + dr;
    let t = 0.5 + 3.0 * (nu + cs * cs * norma(S));
    let f2 = 2.0 * r * (1.0 - t) / 3.0;
    let A2 = array<f32, 6>(S[0] * f2, S[1] * f2, S[2] * f2, S[3] * f2, S[4] * f2, S[5] * f2);
    let te = tercero_eq(r, u);
    let t3 = tercero(u, A2);
    let B = array<f32, 6>(te[0] + t3[0], te[1] + t3[1], te[2] + t3[2], te[3] + t3[3], te[4] + t3[4], te[5] + t3[5]);
    let seg = segundo(r, u);
    let A3 = array<f32, 6>(seg[0] + A2[0], seg[1] + A2[1], seg[2] + A2[2], seg[3] + A2[3], seg[4] + A2[4], seg[5] + A2[5]);
    for (var i = 0; i < 19; i++) {
        hc[((i * DIM[18] + x) * DIM[19] + y) * DIM[20] + z] = hermite(i, dr, r * u, A3, B, u, u);
    }
}

@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) id: vec3<u32>) {
    let t = i32(id.x);
    if (t >= DIM[0]) { return; }
    let e0 = L[3 * t];
    let e1 = L[3 * t + 1];
    let e2 = L[3 * t + 2];
    let c00 = i32(PAR[46]);
    let c01 = i32(PAR[47]);
    let c02 = i32(PAR[48]);
    let pf_n1 = i32(PAR[1]);
    let pf_nu = PAR[4];
    let pf_cs = PAR[5];
    let pf_ley = i32(PAR[9]);
    let pf_amort = PAR[13];
    let pc_nu = PAR[27];
    let pc_ley = i32(PAR[32]);
    let pc_cs = PAR[28];

    var dr = 0.0;
    var u = vec3<f32>(0.0, 0.0, 0.0);
    var S = array<f32, 6>(0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
    var W = 0.0;
    var ch = 0.0;
    for (var i = 0; i < 2; i++) {
        for (var j = 0; j < 2; j++) {
            for (var k = 0; k < 2; k++) {
                let x = 2 * (e0 - c00) + i;
                let y = (2 * (e1 - c01) + j) % pf_n1;
                let z = 2 * (e2 - c02) + k;
                let bidx = (x * DIM[14] + y) * DIM[15] + z;
                if (bf[bidx] != -2) {
                    var popf = array<f32, 19>();
                    for (var d = 0; d < 19; d++) { popf[d] = gf[((d * DIM[6] + x) * DIM[7] + y) * DIM[8] + z]; }
                    var popa = array<f32, 19>();
                    for (var d = 0; d < 19; d++) { popa[d] = ga[((d * DIM[10] + x) * DIM[11] + y) * DIM[12] + z]; }
                    let xbi = (x * DIM[26] + y) * DIM[27] + z;
                    let xai = (x * DIM[30] + y) * DIM[31] + z;
                    let nuf = nu_de(xb[xbi], bf[bidx], pf_ley, pf_nu, pf_amort);
                    let nua = nu_de(xa[xai], bf[bidx], pf_ley, pf_nu, pf_amort);
                    let r1 = estado(popf, nuf, pf_cs);
                    let r2 = estado(popa, nua, pf_cs);
                    dr += r1.dr;
                    u += r1.u;
                    S[0] += 0.5 * (r1.A[0] + r2.A[0]);
                    S[1] += 0.5 * (r1.A[1] + r2.A[1]);
                    S[2] += 0.5 * (r1.A[2] + r2.A[2]);
                    S[3] += 0.5 * (r1.A[3] + r2.A[3]);
                    S[4] += 0.5 * (r1.A[4] + r2.A[4]);
                    S[5] += 0.5 * (r1.A[5] + r2.A[5]);
                    W += 1.0;
                    if (pf_ley == 4) { ch += xb[xbi]; }
                }
            }
        }
    }
    if (W > 0.0) {
        var nc = pc_nu;
        if (pc_ley == 4) {
            ch = ch / W;
            xc[(e0 * DIM[34] + e1) * DIM[35] + e2] = ch;
            let ui = 3 * ((e0 * DIM[38] + e1) * DIM[39] + e2);
            let uw = u / W;
            uc[ui] = uw.x;
            uc[ui + 1] = uw.y;
            uc[ui + 2] = uw.z;
            nc = pc_nu * (1.0 + ch * fv1(ch));
        }
        let Sw = array<f32, 6>(S[0] * (2.0 / W), S[1] * (2.0 / W), S[2] * (2.0 / W), S[3] * (2.0 / W), S[4] * (2.0 / W), S[5] * (2.0 / W));
        escribe(e0, e1, e2, dr / W, u / W, Sw, nc, pc_cs);
    }
}