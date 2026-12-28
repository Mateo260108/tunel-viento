// cierres: funciones de prototipo/cierres.py (las que llama paso_capa). Sin `main`: otro archivo las usa.
const HSEP = 4.3;
const RE_BURBUJA = 400.0;

fn tur_H1(H: f32) -> f32 {
    if (H <= 1.6) {
        let d = max(H - 1.1, 0.001);
        return 3.3 + 0.8234 * pow(d, -1.287);
    } else {
        return 3.3 + 1.5501 * pow(H - 0.6778, -3.064);
    }
}

fn tur_H(H1: f32) -> f32 {
    var lo = 1.2;
    var hi = 2.8;
    for (var i = 0; i < 30; i++) {
        let mid = (lo + hi) * 0.5;
        if (tur_H1(mid) > H1) {
            lo = mid;
        } else {
            hi = mid;
        }
    }
    return (lo + hi) * 0.5;
}

fn tur_cf(H: f32, re: f32) -> f32 {
    return 0.246 * pow(10.0, -0.678 * H) * pow(max(re, 50.0), -0.268);
}

fn crece_n(H0: f32, re: f32, theta: f32) -> f32 {
    let H = clamp(H0, 2.05, 6.0);
    let a = 1.0 / (H - 1.0);
    let lg = (1.415 * a - 0.489) * tanh(20.0 * a - 12.9) + 3.295 * a + 0.44;
    if (re < pow(10.0, lg)) {
        return 0.0;
    }
    let l = (6.54 * H - 14.07) / (H * H);
    let ml = 0.058 * (H - 4.0) * (H - 4.0) * a - 0.068;
    let s = 2.4 * H - 3.7 + 2.5 * tanh(1.5 * H - 4.65);
    return 0.01 * sqrt(s * s + 0.25) * 0.5 * (ml + l) / theta;
}

fn lam_roce(H: f32) -> f32 {
    if (H < 5.5) {
        return max(0.03635 * pow(5.5 - H, 3.0) / (H + 1.0) - 0.035, 0.0);
    }
    return 0.0;
}

fn lam_Hs(H: f32) -> f32 {
    let t = H - 4.35;
    return (0.0111 * t * t - 0.0278 * t * t * t) / (H + 1.0) + 1.528 - 0.0002 * t * t * H * H;
}

fn lam_disipa(H: f32) -> f32 {
    return 0.207 + 0.00205 * pow(max(4.0 - H, 0.0), 5.5) - 0.0016 * pow(max(H - 4.0, 0.0), 2.0);
}

fn lam_theta2(t2: f32, H: f32, u0: f32, u1: f32, k: f32) -> f32 {
    let p = 2.0 * H + 4.0;
    let a = u0 / u1;
    let m = 0.5 * (1.0 + a);
    return t2 * pow(a, p) + 2.0 * k * lam_roce(H) * (pow(a, p - 1.0) + 4.0 * pow(m, p - 1.0) + 1.0) / (6.0 * u1);
}

fn lam_avanza(H0: f32, t2: f32, u0: f32, u1: f32, k: f32) -> f32 {
    var lo = 2.0;
    var hi = HSEP;
    let h0 = lam_Hs(H0);
    let du = 2.0 * (u1 - u0) / (u1 + u0);
    for (var i = 0; i < 24; i++) {
        let H = 0.5 * (lo + hi);
        let hs = lam_Hs(H);
        let q = k / (u1 * lam_theta2(t2, H, u0, u1, k));
        if (hs - h0 - hs * (q * (lam_disipa(H) - lam_roce(H)) + (H - 1.0) * du) > 0.0) {
            lo = H;
        } else {
            hi = H;
        }
    }
    return hi;
}

fn paso_capa(e: vec4<f32>, u0: f32, u1: f32, L: f32, nu: f32, ncrit: f32) -> vec4<f32> {
    let ua = max(u0, 1e-7);
    let ub = max(u1, 1e-7);
    var th = e[0];
    var H = e[1];
    var n = e[2];

    if (e[3] < 0.5) {
        var rota = 0;
        var Hn = HSEP;
        if (H < HSEP - 0.01) {
            Hn = lam_avanza(H, th * th, ua, ub, nu * L);
        }
        if (Hn < HSEP - 0.01) {
            th = sqrt(lam_theta2(th * th, Hn, ua, ub, nu * L));
            H = Hn;
            n = n + L * crece_n(H, ub * th / nu, th);
        } else {
            th = max(th, 1e-9);
            let re = max(ub * th / nu, 1.0);
            H = min(max(H, HSEP) + 17.0 / re * L / th, 40.0);
            n = n + L * crece_n(H, re, th);
            if (HSEP * re < RE_BURBUJA) { rota = 1; }
        }
        if (n >= ncrit && rota == 0) {
            return vec4<f32>(th, clamp(1.4 + 0.2 * (H - 2.6), 1.4, 2.2), n, 1.0);
        } else {
            return vec4<f32>(th, H, n, 0.0);
        }
    } else {
        let ds = L / 4.0;
        let du = (ub - ua) / L;
        var H1 = tur_H1(H);
        for (var k = 0; k < 4; k++) {
            let u = ua + du * ds * (f32(k) + 0.5);
            let cf = tur_cf(H, u * th / nu);
            let dth = 0.5 * cf - (H + 2.0) * th / u * du;
            let entr = 0.0306 * pow(max(H1 - 3.0, 0.001), -0.6169);
            let thn = max(th + ds * dth, 1e-9);
            H1 = (th * H1 * u + ds * u * entr) / (thn * u) - H1 * ds * du / u;
            th = thn;
            H = tur_H(H1);
            H1 = tur_H1(H);
        }
        return vec4<f32>(th, H, n, 1.0);
    }
}