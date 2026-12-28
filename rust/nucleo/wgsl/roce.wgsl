// usa: sa.wgsl cierres.wgsl
// roce: funciones de roce de prototipo/reparte.py (roce_fino) y prototipo/ley_medida.py (u_bajo, roce_medido).
// Sin `main`: otros archivos las usan.

fn roce_fino(theta: f32, H: f32, g: f32, m: f32, nu: f32) -> f32 {
    let th = max(theta, 1e-6);
    let mm = max(m, 1e-7);
    let re = mm * th / nu;
    if (g >= 0.5) {
        return 0.5 * tur_cf(H, re) * mm * mm;
    } else {
        return nu * lam_roce(H) * mm / th;
    }
}

fn u_bajo(tw: f32, tm: f32, ym: f32, cr: f32, yr: f32, nu: f32) -> f32 {
    var s = 0.0;
    let tr = tw + (tm - tw) * yr / ym;
    let usr = sqrt(max(abs(tr), 1e-14));
    let fi = min(cr * nu / (0.41 * yr * usr), 1.5);
    // L = log(10^4) = 4*log(10): la integral en e = log(y/yr) cubre 4 decadas,
    // de y = 10^-4 * yr hasta y = yr. Mismo valor f32 que el literal del prototipo.
    let L = 4.0 * log(10.0);
    let step = L / 24.0;
    var e = -L + 0.5 * step;
    for (var i = 0; i < 24; i++) {
        let y = yr * exp(e);
        let t = tw + (tm - tw) * y / ym;
        let x = 0.41 * y * sqrt(abs(t)) / nu * (1.0 - (1.0 - fi) * y / yr);
        s = s + t / (nu * (1.0 + x * fv1(x))) * y * step;
        e = e + step;
    }
    // cola por debajo de la decada inferior: 10^-4 = 1/10000 (mismo f32 que el 1e-4 del prototipo)
    return s + tw / nu * yr * (1.0 / 10000.0);
}

fn roce_medido(ur: f32, cr: f32, tm: f32, ym: f32, yr: f32, nu: f32) -> f32 {
    if (ur <= 1e-9) {
        return 0.0;
    }
    let u0 = u_tau(ur, yr, nu);
    var a = 0.0;
    var b = 4.0 * u0 * u0;
    for (var i = 0; i < 16; i++) {
        let q = 0.5 * (a + b);
        if (u_bajo(q, tm, ym, cr, yr, nu) > ur) {
            b = q;
        } else {
            a = q;
        }
    }
    return 0.5 * (a + b);
}