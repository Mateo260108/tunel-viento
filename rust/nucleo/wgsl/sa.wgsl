// Funciones del modelo de Spalart-Allmaras, de prototipo/sa.py. EJEMPLO de archivo de funciones: sin `main` ni enlaces. Otro archivo las usa con una primera línea «// usa: sa.wgsl».
const kappa = 0.41;
const sigma = 2.0 / 3.0;
const cb1 = 0.1355;
const cb2 = 0.622;
const cw1 = cb1 / (kappa * kappa) + (1.0 + cb2) / sigma;
const cw2 = 0.3;
const cw3 = 2.0;
const cv1 = 7.1;
const cv2 = 0.7;
const cv3 = 0.9;

fn fv1(chi: f32) -> f32 {
    let c3 = chi * chi * chi;
    return c3 / (c3 + cv1 * cv1 * cv1);
}

fn sa_tasas(chi: f32, omega: f32, d: f32, nu: f32) -> vec2<f32> {
    let fv2 = 1.0 - chi / (1.0 + chi * fv1(chi));
    let kd2 = (kappa * d) * (kappa * d);
    let sbar = chi * nu * fv2 / kd2;
    var st = 0.0;
    if (sbar >= -cv2 * omega) { st = omega + sbar; }
    else { st = omega + omega * (cv2 * cv2 * omega + cv3 * sbar) / ((cv3 - 2.0 * cv2) * omega - sbar); }
    st = max(st, 0.0);
    let denom = st * kd2;
    var r = 10.0;
    if (denom > 1e-30) { r = min(chi * nu / denom, 10.0); }
    let r2 = r * r;
    let r6 = r2 * r2 * r2;
    let c6 = cw3 * cw3 * cw3 * cw3 * cw3 * cw3;
    let g = r + cw2 * (r6 - r);
    let g2 = g * g;
    let fw = g * pow((1.0 + c6) / (g2 * g2 * g2 + c6), 1.0 / 6.0);
    return vec2<f32>(cb1 * st, cw1 * fw * nu * chi / (d * d));
}

fn u_mas(yp: f32) -> f32 {
    if (yp < 1.0) { return yp; }
    let t1 = yp + 8.148221580024245;
    let t2 = yp + -6.9287093849022945;
    let b1 = 7.4600876082527945;
    let b2 = 7.468145790401841;
    return 5.0333908790505579 + 2.5496773539754747 * log(t1 * t1 + b1 * b1) - 1.3301651588535228 * log(t2 * t2 + b2 * b2) - 3.599459109332379 * atan2(b1, t1) - 3.6397531868684494 * atan2(b2, t2);
}

fn u_tau(u: f32, y: f32, nu: f32) -> f32 {
    if (u <= 1e-9) { return 0.0; }
    let re = u * y / nu;
    if (re < 1.0) { return sqrt(re) * nu / y; }
    var yp = sqrt(re);
    if (re > 140.0) { yp = 0.14 * pow(re, 0.9); }
    for (var i = 0; i < 8; i++) {
        let chi = kappa * yp;
        let um = u_mas(yp);
        yp = max(yp - (yp * um - re) / (um + yp / (1.0 + chi * fv1(chi))), 0.1);
    }
    return yp * nu / y;
}
