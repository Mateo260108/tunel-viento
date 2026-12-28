// usa: lbm.wgsl sa.wgsl
// paso, de prototipo/lbm.py (lineas 100-217), entero: transporte con rebote de Bouzidi, ley de pared
// (ley 1, 2, 3 y 4), roce de la cinta, colision regularizada recursiva con turbulencia de
// Spalart-Allmaras (ley 4) e hibridacion.
// El arbitro examina ley 0 y ley 4. Las leyes 1, 2 y 3 (ninguna receta las usa) estan traducidas, pero sin examinar.
@group(0) @binding(0) var<storage, read> DIM: array<i32>;   // DIM[0] = number of threads; DIM[1..4] = launch dimensions
@group(0) @binding(1) var<storage, read> PAR: array<f32>;   // the arguments that are not arrays, in order:
//   PAR[0] = p.n[0] (integer: use i32(...))
//   PAR[1] = p.n[1] (integer: use i32(...))
//   PAR[2] = p.n[2] (integer: use i32(...))
//   PAR[3] = p.U
//   PAR[4] = p.nu
//   PAR[5] = p.cs
//   PAR[6] = p.suelo (integer: use i32(...))
//   PAR[7] = p.lado (integer: use i32(...))
//   PAR[8] = p.esponja (integer: use i32(...))
//   PAR[9] = p.ley (integer: use i32(...))
//   PAR[10] = p.lejos
//   PAR[11] = p.mezcla
//   PAR[12] = p.nupared
//   PAR[13] = p.amort
//   PAR[14] = p.masa
//   PAR[15] = p.hib
//   PAR[16] = p.hibf
//   PAR[17] = p.ideal (integer: use i32(...))
//   PAR[18] = p.vk
//   PAR[19] = p.vx
//   PAR[20] = p.vz
//   PAR[21] = p.vr
//   PAR[22] = p.ang
//   PAR[23] = media (integer: use i32(...))
//   PAR[24] = fuerza (integer: use i32(...))
@group(0) @binding(2) var<storage, read> g: array<f32>;   // 4d of float32, shape (DIM[5], DIM[6], DIM[7], DIM[8]); element [i, j, k, l] starts at (((i) * DIM[6] + j) * DIM[7] + k) * DIM[8] + l
@group(0) @binding(3) var<storage, read_write> h: array<f32>;   // 4d of float32, shape (DIM[9], DIM[10], DIM[11], DIM[12]); element [i, j, k, l] starts at (((i) * DIM[10] + j) * DIM[11] + k) * DIM[12] + l
@group(0) @binding(4) var<storage, read> bid: array<i32>;   // 3d of int32, shape (DIM[13], DIM[14], DIM[15]); element [i, j, k] starts at ((i) * DIM[14] + j) * DIM[15] + k
@group(0) @binding(5) var<storage, read> Q: array<f32>;   // 2d of float32, shape (DIM[17], DIM[18]); element [i, j] starts at (i) * DIM[18] + j
@group(0) @binding(6) var<storage, read> N: array<f32>;   // 1d of vec4f, shape (DIM[21]); element [i] starts at 4 * (i)
@group(0) @binding(7) var<storage, read> NL: array<f32>;   // 2d of vec3f, shape (DIM[25], DIM[26]); element [i, j] starts at 3 * ((i) * DIM[26] + j)
@group(0) @binding(8) var<storage, read> R: array<f32>;   // 1d of mat33f, shape (DIM[29]); element [i] starts at 9 * (i)
@group(0) @binding(9) var<storage, read_write> F: array<f32>;   // 1d of vec3f, shape (DIM[33]); element [i] starts at 3 * (i)
@group(0) @binding(10) var<storage, read_write> M: array<f32>;   // 3d of vec4f, shape (DIM[37], DIM[38], DIM[39]); element [i, j, k] starts at 4 * (((i) * DIM[38] + j) * DIM[39] + k)
@group(0) @binding(11) var<storage, read> chi: array<f32>;   // 3d of float32, shape (DIM[41], DIM[42], DIM[43]); element [i, j, k] starts at ((i) * DIM[42] + j) * DIM[43] + k
@group(0) @binding(12) var<storage, read_write> uc: array<f32>;   // 3d of vec3f, shape (DIM[45], DIM[46], DIM[47]); element [i, j, k] starts at 3 * (((i) * DIM[46] + j) * DIM[47] + k)
@group(0) @binding(13) var<storage, read> roce: array<f32>;   // 1d of float32, shape (DIM[49]); element [i] starts at i
@group(0) @binding(14) var<storage, read> S: array<f32>;   // 1d of vec4f, shape (DIM[53]); element [i] starts at 4 * (i)
@group(0) @binding(15) var<storage, read> D: array<f32>;   // 3d of float32, shape (DIM[57], DIM[58], DIM[59]); element [i, j, k] starts at ((i) * DIM[58] + j) * DIM[59] + k
@group(0) @binding(16) var<storage, read> ua: array<f32>;   // 3d of vec3f, shape (DIM[61], DIM[62], DIM[63]); element [i, j, k] starts at 3 * (((i) * DIM[62] + j) * DIM[63] + k)
@group(0) @binding(17) var<storage, read> G: array<f32>;   // 1d of vec4f, shape (DIM[65]); element [i] starts at 4 * (i)

// R[b] es una wp.mat33 aplanada por el prototipo en orden fila-mayor (9 flotantes por celda); aqui el
// producto matriz por vector va a mano, porque en WGSL una matriz es una lista de columnas.
fn mat_vec_b(b: i32, u: vec3<f32>) -> vec3<f32> {
    let i = 9 * b;
    return vec3<f32>(R[i] * u.x + R[i + 1] * u.y + R[i + 2] * u.z,
                     R[i + 3] * u.x + R[i + 4] * u.y + R[i + 5] * u.z,
                     R[i + 6] * u.x + R[i + 7] * u.y + R[i + 8] * u.z);
}

// vecina del prototipo: la velocidad de una celda y si vale (1) o cae fuera o en solido (0). Lee los
// enlaces globales ua y bid dentro de la funcion (una funcion WGSL no puede recibir un storage array).
struct Vn {
    v: vec3<f32>,
    ok: i32,
}
fn vecina(x: i32, y: i32, z: i32, per: i32) -> Vn {
    let n0 = DIM[13];
    let n1 = DIM[14];
    let n2 = DIM[15];
    var y0 = y;
    if (per == 1) { y0 = (y + n1) % n1; }
    if (x < 0 || y0 < 0 || z < 0 || x >= n0 || y0 >= n1 || z >= n2) { return Vn(vec3<f32>(0.0, 0.0, 0.0), 0); }
    if (bid[(x * n1 + y0) * n2 + z] == -2) { return Vn(vec3<f32>(0.0, 0.0, 0.0), 0); }
    let ui = 3 * ((x * DIM[62] + y0) * DIM[63] + z);
    return Vn(vec3<f32>(ua[ui], ua[ui + 1], ua[ui + 2]), 1);
}

// difiere del prototipo: derivada de la velocidad en una direccion; por un lado si falta el vecino.
// Ojo: el prototipo pasa la velocidad de la celda (u0) pero no la usa; en los casos de un solo lado
// resta `u[x, y, z]`, que es la del array ua, no la que le pasan. Asi se traduce.
fn difiere(f: Vn, t: Vn, ue: vec3<f32>) -> vec3<f32> {
    if (f.ok == 1 && t.ok == 1) { return 0.5 * (f.v - t.v); }
    if (f.ok == 1) { return f.v - ue; }
    if (t.ok == 1) { return ue - t.v; }
    return vec3<f32>(0.0, 0.0, 0.0);
}

@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) id: vec3<u32>) {
    let t = i32(id.x);
    if (t >= DIM[0]) { return; }
    let x = t / (DIM[2] * DIM[3]);
    let y = (t / DIM[3]) % DIM[2];
    let z = t % DIM[3];

    let n0 = i32(PAR[0]);
    let n1 = i32(PAR[1]);
    let n2 = i32(PAR[2]);
    let U = PAR[3];
    let pnu = PAR[4];
    let cs = PAR[5];
    let suelo = i32(PAR[6]);
    let lado = i32(PAR[7]);
    let esponja = i32(PAR[8]);
    let ley = i32(PAR[9]);
    let plejos = PAR[10];
    let mezcla = PAR[11];
    let nupared = PAR[12];
    let amort = PAR[13];
    let masa = PAR[14];
    let hib = PAR[15];
    let hibf = PAR[16];
    let ideal = i32(PAR[17]);
    let vk = PAR[18];
    let vx = PAR[19];
    let vz = PAR[20];
    let vr = PAR[21];
    let ang = PAR[22];
    let media = i32(PAR[23]);
    let fuerza = i32(PAR[24]);

    let b = bid[(x * DIM[14] + y) * DIM[15] + z];
    if (b < -1 && b != -5) { return; }
    var f = array<f32, 19>();

    // entrada: velocidad fija
    if (x == 0 || (ang != 0.0 && (z == 0 || z == n2 - 1))) {
        let V = lejano(U, ang, vk, vx, vz, vr, x, z);
        let dv = dr_lejano(U, vk, V);
        for (var i = 0; i < 19; i++) {
            h[((i * DIM[10] + x) * DIM[11] + y) * DIM[12] + z] = eq(i, dv, V);
        }
        if (ley == 4) {
            let ui = 3 * ((x * DIM[46] + y) * DIM[47] + z);
            uc[ui] = V.x;
            uc[ui + 1] = V.y;
            uc[ui + 2] = V.z;
        }
        return;
    }
    // salida: presion fija y velocidad del vecino
    if (x == n0 - 1) {
        var uu = vec3<f32>(0.0, 0.0, 0.0);
        var dr = 0.0;
        for (var i = 0; i < 19; i++) {
            let s = g[((i * DIM[6] + (x - 1)) * DIM[7] + y) * DIM[8] + z];
            dr += s;
            uu += s * vec3<f32>(f32(cx[i]), f32(cy[i]), f32(cz[i]));
        }
        uu = uu / (1.0 + dr);
        let dv = dr_lejano(U, vk, lejano(U, ang, vk, vx, vz, vr, x, z));
        for (var i = 0; i < 19; i++) {
            h[((i * DIM[10] + x) * DIM[11] + y) * DIM[12] + z] = eq(i, dv, uu);
        }
        if (ley == 4) {
            let ui = 3 * ((x * DIM[46] + y) * DIM[47] + z);
            uc[ui] = uu.x;
            uc[ui + 1] = uu.y;
            uc[ui + 2] = uu.z;
        }
        return;
    }

    let pared = b >= 0;
    var chp = -1.0;
    var nw = vec3<f32>(0.0, 0.0, 0.0);
    var gp = vec3<f32>(0.0, 0.0, 0.0);
    var us = vec3<f32>(0.0, 0.0, 0.0);
    var nut = 0.0;
    var r0 = 1.0;
    var fw = vec3<f32>(0.0, 0.0, 0.0);
    var u0 = vec3<f32>(0.0, 0.0, 0.0);

    if (pared && ley == 4) {
        // Tamaki, Harada e Imamura 2017: por debajo del punto de referencia la velocidad es una recta
        let ki = 4 * b;
        let nn = vec3<f32>(N[ki], N[ki + 1], N[ki + 2]);
        var dr0 = 0.0;
        for (var i = 0; i < 19; i++) { dr0 += g[((i * DIM[6] + x) * DIM[7] + y) * DIM[8] + z]; }
        r0 = 1.0 + dr0;
        let si = 4 * b;
        u0 = vec3<f32>(S[si], S[si + 1], S[si + 2]);
        let m = length(u0);
        chp = 0.0;
        nw = nn;
        if (m > 1e-9 && ideal == 0) {
            fw = -mat_vec_b(b, u0) * (r0 * min(G[si + 2] * Q[b * DIM[18]] / m, 0.3));
            gp = u0 * G[si];
            u0 = u0 - plejos * gp;
        }
    } else if (pared && ley > 0) {
        // ley de pared: el deslizamiento da justo el esfuerzo rho u_tau^2
        var dr0 = 0.0;
        for (var i = 0; i < 19; i++) {
            let s = g[((i * DIM[6] + x) * DIM[7] + y) * DIM[8] + z];
            dr0 += s;
            u0 += s * vec3<f32>(f32(cx[i]), f32(cy[i]), f32(cz[i]));
        }
        r0 = 1.0 + dr0;
        u0 = u0 / r0;
        let ki = 4 * b;
        let nn = vec3<f32>(N[ki], N[ki + 1], N[ki + 2]);
        let d = max(N[ki + 3], 0.05);
        let ut = u0 - dot(u0, nn) * nn;
        let m = length(ut);
        if (m > 1e-7) {
            var tfr = pow(m / 8.3, 0.875) * pow(pnu / d, 0.125);
            if (tfr * d / pnu < 11.81) { tfr = sqrt(pnu * m / d); }
            if (ley >= 3) {
                // velocidad de referencia lejos de la pared, a distancia conocida
                let rx = i32(round(plejos * nn.x));
                let ry = i32(round(plejos * nn.y));
                let rz = i32(round(plejos * nn.z));
                let X = clamp(x + rx, 0, n0 - 1);
                var Y = y + ry;
                let Z = clamp(z + rz, 0, n2 - 1);
                if (lado == 1) { Y = (Y + n1) % n1; } else { Y = clamp(Y, 0, n1 - 1); }
                if (bid[(X * DIM[14] + Y) * DIM[15] + Z] != -2) {
                    var u1 = vec3<f32>(0.0, 0.0, 0.0);
                    var d1 = 0.0;
                    for (var i = 0; i < 19; i++) {
                        let s = g[((i * DIM[6] + X) * DIM[7] + Y) * DIM[8] + Z];
                        d1 += s;
                        u1 += s * vec3<f32>(f32(cx[i]), f32(cy[i]), f32(cz[i]));
                    }
                    u1 = u1 / (1.0 + d1);
                    let m1 = length(u1 - dot(u1, nn) * nn);
                    let h1 = d + f32(rx) * nn.x + f32(ry) * nn.y + f32(rz) * nn.z;
                    tfr = pow(m1 / 8.3, 0.875) * pow(pnu / h1, 0.125);
                    if (tfr * h1 / pnu < 11.81) { tfr = sqrt(pnu * m1 / h1); }
                }
                if (ley == 3) {
                    let dd = 1.0 - exp(-tfr * d / pnu / 26.0);
                    nut = mezcla * 0.41 * tfr * d * dd * dd;
                }
            }
            if (ley == 1) {
                let dd = 1.0 - exp(-tfr * d / pnu / 26.0);
                nut = 0.41 * tfr * d * dd * dd;
                us = ut * max(0.0, 1.0 - tfr * tfr * d / ((pnu + nut) * m));
            } else {
                us = ut;
                fw = -mat_vec_b(b, ut) * (r0 * min(tfr * tfr * Q[b * DIM[18]] / m, 0.3));
            }
        }
    }

    var fs = vec3<f32>(0.0, 0.0, 0.0);
    if (z == 0 && suelo == 1 && ley > 0) {
        // roce de la cinta: la misma ley de pared, con la velocidad relativa al suelo leida en la tercera celda
        var k3 = min(2, n2 - 1);
        if (bid[(x * DIM[14] + y) * DIM[15] + k3] == -2) { k3 = 0; }
        var da = 0.0;
        var va = vec3<f32>(0.0, 0.0, 0.0);
        var db = 0.0;
        var vb = vec3<f32>(0.0, 0.0, 0.0);
        for (var i = 0; i < 19; i++) {
            let c = vec3<f32>(f32(cx[i]), f32(cy[i]), 0.0);
            let s = g[((i * DIM[6] + x) * DIM[7] + y) * DIM[8] + z];
            da += s;
            va += s * c;
            let s2 = g[((i * DIM[6] + x) * DIM[7] + y) * DIM[8] + k3];
            db += s2;
            vb += s2 * c;
        }
        let cinta = vec3<f32>(U, 0.0, 0.0);
        va = va / (1.0 + da) - cinta;
        vb = vb / (1.0 + db) - cinta;
        let m0 = length(va);
        let m3 = length(vb);
        let h3 = f32(k3) + 0.5;
        if (m0 > 1e-7) {
            var tfr = pow(m3 / 8.3, 0.875) * pow(pnu / h3, 0.125);
            if (tfr * h3 / pnu < 11.81) { tfr = sqrt(pnu * m3 / h3); }
            fs = -va * ((1.0 + da) * min(tfr * tfr / m0, 0.3));
        }
    }

    var fz = vec3<f32>(0.0, 0.0, 0.0);
    var sobra = 0.0;
    var T0 = array<f32, 6>(0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
    var uo = vec3<f32>(0.0, 0.0, 0.0);
    if (pared && ley == 4) {
        // esfuerzo del aire de la celda tras el choque
        let ui = 3 * ((x * DIM[62] + y) * DIM[63] + z);
        uo = vec3<f32>(ua[ui], ua[ui + 1], ua[ui + 2]);
        let e0 = segundo(r0, uo);
        let d0 = (r0 - 1.0) / 3.0;
        T0 = array<f32, 6>(-e0[0] - d0, -e0[1] - d0, -e0[2] - d0, -e0[3], -e0[4], -e0[5]);
        for (var i = 0; i < 19; i++) {
            let X1 = f32(cx[i]);
            let Y1 = f32(cy[i]);
            let Z1 = f32(cz[i]);
            let s = g[((i * DIM[6] + x) * DIM[7] + y) * DIM[8] + z];
            T0[0] += s * (X1 * X1);
            T0[1] += s * (Y1 * Y1);
            T0[2] += s * (Z1 * Z1);
            T0[3] += s * (X1 * Y1);
            T0[4] += s * (X1 * Z1);
            T0[5] += s * (Y1 * Z1);
        }
    }

    // transporte y rebote
    for (var i = 0; i < 19; i++) {
        var X = x - cx[i];
        var Y = y - cy[i];
        var Z = z - cz[i];
        let o = op_de(i);
        var e = i;
        var q = -1.0;
        var ur = vec3<f32>(0.0, 0.0, 0.0);
        if (pared && i > 0) { q = Q[b * DIM[18] + o]; }
        if (q >= 0.0) {
            let a0 = g[((o * DIM[6] + x) * DIM[7] + y) * DIM[8] + z];
            var vv = 0.0;
            let c = vec3<f32>(f32(cx[i]), f32(cy[i]), f32(cz[i]));
            var s3 = 3.0 * w[i] * r0 * dot(c, us);
            var nl = vec3<f32>(0.0, 0.0, 0.0);
            if (ley > 1) {
                nl = vec3<f32>(NL[3 * (b * DIM[26] + o)], NL[3 * (b * DIM[26] + o) + 1], NL[3 * (b * DIM[26] + o) + 2]);
                ur = mat_vec_b(b, u0);
                s3 = 3.0 * w[i] * r0 * (dot(c, ur) - dot(ur, nl) * dot(c, nl));
            }
            if (ley == 4) {
                // Yu, Mei, Luo y Shyy 2003: interpola a cualquier distancia. Solo la parte lineal; la
                // curva se pone aparte, con la velocidad que tendria el aire una celda por debajo.
                var X2 = x + cx[i];
                var Y2 = y + cy[i];
                let Z2 = z + cz[i];
                let al = a0 - curva(o, r0, uo, T0);
                var a2 = al;
                if (lado == 1) { Y2 = (Y2 + n1) % n1; }
                if (Q[b * DIM[18] + i] < 0.0 && Y2 >= 0 && Y2 < n1 && Z2 >= 0 && Z2 < n2) {
                    let uj = 3 * ((X2 * DIM[62] + Y2) * DIM[63] + Z2);
                    let uja = vec3<f32>(ua[uj], ua[uj + 1], ua[uj + 2]);
                    a2 = g[((o * DIM[6] + X2) * DIM[7] + Y2) * DIM[8] + Z2] - curva(o, r0, uja, T0);
                }
                vv = ((1.0 - q) * a2 + q * al + q * (g[((i * DIM[6] + x) * DIM[7] + y) * DIM[8] + z] - curva(i, r0, uo, T0)) + 2.0 * s3) / (1.0 + q) + curva(i, r0, uo - dot(c, nw) * gp, T0);
                let ni = 4 * b;
                let ul = ur + N[ni + 3] * gp;
                let cn = dot(c, nw);
                sobra += vv - a0 - 2.0 * s3 - 6.0 * w[i] * r0 * (N[ni + 3] - 0.5 * cn) * dot(c, gp) - curva(i, r0, ul - cn * gp, T0) + curva(o, r0, ul, T0);
            } else if (q < 0.5) {
                var Y2 = y + cy[i];
                let X2 = x + cx[i];
                let Z2 = z + cz[i];
                if (lado == 1) { Y2 = (Y2 + n1) % n1; }
                if (Q[b * DIM[18] + i] < 0.0 && Y2 >= 0 && Y2 < n1 && Z2 >= 0 && Z2 < n2) {
                    vv = 2.0 * q * a0 + (1.0 - 2.0 * q) * g[((o * DIM[6] + X2) * DIM[7] + Y2) * DIM[8] + Z2] + 2.0 * s3;
                } else {
                    vv = a0 + 2.0 * s3;
                }
            } else {
                vv = (a0 + (2.0 * q - 1.0) * g[((i * DIM[6] + x) * DIM[7] + y) * DIM[8] + z]) / (2.0 * q) + s3 / q;
            }
            f[i] = vv;
            fz -= (a0 + vv) * c;
        } else {
            if (lado == 1) {
                Y = (Y + n1) % n1;
            } else if (Y < 0 || Y >= n1) {
                Y = y;
                e = ey_de(e);
            }
            if (Z < 0 && suelo == 1 && ley == 0) {
                f[i] = g[((o * DIM[6] + x) * DIM[7] + y) * DIM[8] + z] + 6.0 * w[i] * f32(cx[i]) * U;
            } else {
                if (Z < 0 || Z >= n2) { Z = z; e = ez_de(e); }
                f[i] = g[((e * DIM[6] + X) * DIM[7] + Y) * DIM[8] + Z];
            }
        }
    }

    if (pared && ley == 4 && masa > 0.0) {
        // el rebote interpolado no conserva la masa: la que sobra se quita con el impulso junto a la pared
        let ms = -masa * sobra;
        let ud = mat_vec_b(b, u0);
        fz -= ms * ud;
        for (var i = 0; i < 19; i++) {
            f[i] = f[i] + hermite(i, ms, ms * ud, segundo(ms, ud), tercero_eq(ms, ud), ud, ud);
        }
    }

    // colision regularizada recursiva
    var dr = 0.0;
    var j = vec3<f32>(0.0, 0.0, 0.0);
    for (var i = 0; i < 19; i++) {
        dr += f[i];
        j += f[i] * vec3<f32>(f32(cx[i]), f32(cy[i]), f32(cz[i]));
    }
    let r = 1.0 + dr;
    let u = j / r;
    let a0eq = segundo(r, u);
    var A = array<f32, 6>(-a0eq[0], -a0eq[1], -a0eq[2], -a0eq[3], -a0eq[4], -a0eq[5]);
    for (var i = 0; i < 19; i++) {
        let X1 = f32(cx[i]);
        let Y1 = f32(cy[i]);
        let Z1 = f32(cz[i]);
        let s = f[i];
        A[0] += s * (X1 * X1);
        A[1] += s * (Y1 * Y1);
        A[2] += s * (Z1 * Z1);
        A[3] += s * (X1 * Y1);
        A[4] += s * (X1 * Z1);
        A[5] += s * (Y1 * Z1);
    }
    A[0] -= dr / 3.0;
    A[1] -= dr / 3.0;
    A[2] -= dr / 3.0;

    var nu = pnu + select(0.0, amort, b == -5) + select(0.0, nupared, pared && ley > 1);
    let lejos = n0 - 1 - x;
    if (lejos < esponja) {
        let e1 = 1.0 - f32(lejos) / f32(esponja);
        nu += 0.1 * e1 * e1;
    }
    if (ley == 4) {
        var c1 = select(0.0, chp, ideal == 0);
        let gi = 4 * b;
        if (pared && ideal == 0) { nu += G[gi + 1]; }
        if (c1 < 0.0) {
            let ci = (x * DIM[42] + y) * DIM[43] + z;
            let di = (x * DIM[58] + y) * DIM[59] + z;
            c1 = chi[ci] * max(1.0, plejos / max(D[di], 0.05));
        }
        nu += pnu * c1 * fv1(c1);
        let ui = 3 * ((x * DIM[46] + y) * DIM[47] + z);
        uc[ui] = u.x;
        uc[ui + 1] = u.y;
        uc[ui + 2] = u.z;
    }
    let P = sqrt(2.0 * (A[0] * A[0] + A[1] * A[1] + A[2] * A[2] + 2.0 * (A[3] * A[3] + A[4] * A[4] + A[5] * A[5])));
    let t0 = 0.5 + 3.0 * nu;
    var tau = 0.5 * (t0 + sqrt(t0 * t0 + 18.0 * cs * cs * P / r));
    tau = max(tau, 0.5 + 3.0 * (nu + nut));
    if (ley == 4 && hib > 0.0) {
        let hb = select(hib, hibf, b == -5);
        let uia = 3 * ((x * DIM[62] + y) * DIM[63] + z);
        let ue = vec3<f32>(ua[uia], ua[uia + 1], ua[uia + 2]);
        let gx = difiere(vecina(x + 1, y, z, lado), vecina(x - 1, y, z, lado), ue);
        let gy = difiere(vecina(x, y + 1, z, lado), vecina(x, y - 1, z, lado), ue);
        let gz = difiere(vecina(x, y, z + 1, lado), vecina(x, y, z - 1, lado), ue);
        let s1 = 1.0 - hb;
        let s2 = hb * 2.0 * r * tau / 3.0;
        A[0] = s1 * A[0] - s2 * gx.x;
        A[1] = s1 * A[1] - s2 * gy.y;
        A[2] = s1 * A[2] - s2 * gz.z;
        A[3] = s1 * A[3] - s2 * (0.5 * (gx.y + gy.x));
        A[4] = s1 * A[4] - s2 * (0.5 * (gz.x + gx.z));
        A[5] = s1 * A[5] - s2 * (0.5 * (gy.z + gz.y));
    }
    let k1 = 1.0 - 1.0 / tau;
    var A2 = array<f32, 6>(k1 * A[0], k1 * A[1], k1 * A[2], k1 * A[3], k1 * A[4], k1 * A[5]);
    let te = tercero_eq(r, u);
    let t3 = tercero(u, A2);
    var B = array<f32, 6>(te[0] + t3[0], te[1] + t3[1], te[2] + t3[2], te[3] + t3[3], te[4] + t3[4], te[5] + t3[5]);
    var A3 = array<f32, 6>(a0eq[0] + A2[0], a0eq[1] + A2[1], a0eq[2] + A2[2], a0eq[3] + A2[3], a0eq[4] + A2[4], a0eq[5] + A2[5]);
    let jf = j + fw + fs;
    for (var i = 0; i < 19; i++) {
        h[((i * DIM[10] + x) * DIM[11] + y) * DIM[12] + z] = hermite(i, dr, jf, A3, B, u, u);
    }
    if (pared && fuerza == 1) {
        let ff = fz - fw;
        let fi = 3 * b;
        F[fi] = F[fi] + ff.x;
        F[fi + 1] = F[fi + 1] + ff.y;
        F[fi + 2] = F[fi + 2] + ff.z;
    }
    if (media == 1) {
        let mi = 4 * ((x * DIM[38] + y) * DIM[39] + z);
        M[mi] = M[mi] + u.x;
        M[mi + 1] = M[mi + 1] + u.y;
        M[mi + 2] = M[mi + 2] + u.z;
        M[mi + 3] = M[mi + 3] + dr / 3.0;
    }
}