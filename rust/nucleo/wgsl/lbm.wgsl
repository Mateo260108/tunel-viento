// Funciones de la red D3Q19 de prototipo/lbm.py que usa `paso`. Sin `main` ni enlaces. Otro archivo las usa con una primera linea «// usa: lbm.wgsl».
// Las 19 direcciones C y los pesos W del prototipo.
const cx = array<i32, 19>(0, 1, -1, 0, 0, 0, 0, 1, -1, 1, -1, 1, -1, 1, -1, 0, 0, 0, 0);
const cy = array<i32, 19>(0, 0, 0, 1, -1, 0, 0, 1, -1, -1, 1, 0, 0, 0, 0, 1, -1, 1, -1);
const cz = array<i32, 19>(0, 0, 0, 0, 0, 1, -1, 0, 0, 0, 0, 1, -1, -1, 1, 1, -1, -1, 1);
const w = array<f32, 19>(1.0 / 3.0, 1.0 / 18.0, 1.0 / 18.0, 1.0 / 18.0, 1.0 / 18.0, 1.0 / 18.0, 1.0 / 18.0, 1.0 / 36.0, 1.0 / 36.0, 1.0 / 36.0, 1.0 / 36.0, 1.0 / 36.0, 1.0 / 36.0, 1.0 / 36.0, 1.0 / 36.0, 1.0 / 36.0, 1.0 / 36.0, 1.0 / 36.0, 1.0 / 36.0);

// El prototipo usa S6 = vector de 6 flotantes (momentos xx yy zz xy xz yz); en WGSL no hay vec6, asi que es array<f32, 6>.
// t1 y t2 no se usan en hermite (igual que en el prototipo); se dejan para no cambiar la firma.
fn hermite(i: i32, r: f32, j: vec3<f32>, a: array<f32, 6>, b: array<f32, 6>, t1: vec3<f32>, t2: vec3<f32>) -> f32 {
    let x = f32(cx[i]);
    let y = f32(cy[i]);
    let z = f32(cz[i]);
    let c = 1.0 / 3.0;
    let h2 = (x * x - c) * a[0] + (y * y - c) * a[1] + (z * z - c) * a[2] + 2.0 * (x * y * a[3] + x * z * a[4] + y * z * a[5]);
    let hxxy = (x * x - c) * y;
    let hyzz = (z * z - c) * y;
    let hxzz = (z * z - c) * x;
    let hxyy = (y * y - c) * x;
    let hyyz = (y * y - c) * z;
    let hxxz = (x * x - c) * z;
    let h3 = 3.0 * (hxxy + hyzz) * (b[0] + b[1]) + (hxxy - hyzz) * (b[0] - b[1]) + 3.0 * (hxzz + hxyy) * (b[2] + b[3]) + (hxzz - hxyy) * (b[2] - b[3]) + 3.0 * (hyyz + hxxz) * (b[4] + b[5]) + (hyyz - hxxz) * (b[4] - b[5]);
    return w[i] * (r + 3.0 * (x * j[0] + y * j[1] + z * j[2]) + 4.5 * h2 + 4.5 * h3);
}

// a1(3) recursivo: u_a a_bc + u_b a_ca + u_c a_ab
fn tercero(u: vec3<f32>, a: array<f32, 6>) -> array<f32, 6> {
    return array<f32, 6>(
        2.0 * u.x * a[3] + u.y * a[0],
        2.0 * u.z * a[5] + u.y * a[2],
        2.0 * u.z * a[4] + u.x * a[2],
        2.0 * u.y * a[3] + u.x * a[1],
        2.0 * u.y * a[5] + u.z * a[1],
        2.0 * u.x * a[4] + u.z * a[0]
    );
}

fn segundo(r: f32, u: vec3<f32>) -> array<f32, 6> {
    return array<f32, 6>(r * u.x * u.x, r * u.y * u.y, r * u.z * u.z, r * u.x * u.y, r * u.x * u.z, r * u.y * u.z);
}

fn tercero_eq(r: f32, u: vec3<f32>) -> array<f32, 6> {
    return array<f32, 6>(r * u.x * u.x * u.y, r * u.y * u.z * u.z, r * u.x * u.z * u.z, r * u.x * u.y * u.y, r * u.y * u.y * u.z, r * u.x * u.x * u.z);
}

// equilibrio menos w_i; dr = rho - 1
fn eq(i: i32, dr: f32, u: vec3<f32>) -> f32 {
    let r = 1.0 + dr;
    return hermite(i, dr, r * u, segundo(r, u), tercero_eq(r, u), u, u);
}

// parte de una poblacion que no es lineal en la velocidad; T: esfuerzo fuera del equilibrio
fn curva(i: i32, r: f32, u: vec3<f32>, T: array<f32, 6>) -> f32 {
    let te = tercero_eq(r, u);
    let t3 = tercero(u, T);
    // en WGSL los arrays no se suman con +; se suma componente a componente
    let b = array<f32, 6>(te[0] + t3[0], te[1] + t3[1], te[2] + t3[2], te[3] + t3[3], te[4] + t3[4], te[5] + t3[5]);
    return hermite(i, 0.0, vec3<f32>(0.0, 0.0, 0.0), segundo(r, u), b, u, u);
}

// viento(p) del prototipo recibe la struct Par; aqui solo se usan U y ang, que se pasan sueltos.
fn viento(U: f32, ang: f32) -> vec3<f32> {
    return vec3<f32>(U * cos(ang), 0.0, U * sin(ang));
}

// viento lejos del ala: el uniforme mas el que mueve su sustentacion. x y z son enteros (celdas).
fn lejano(U: f32, ang: f32, vk: f32, vx: f32, vz: f32, vr: f32, x: i32, z: i32) -> vec3<f32> {
    var V = viento(U, ang);
    if (vk != 0.0) {
        let rx = f32(x) - vx;
        let rz = f32(z) - vz;
        let q = vk / (rx * rx + rz * rz + vr * vr);
        V = V + vec3<f32>(q * rz, 0.0, -q * rx);
    }
    return V;
}

fn dr_lejano(U: f32, vk: f32, V: vec3<f32>) -> f32 {
    if (vk != 0.0) {
        return 1.5 * (U * U - dot(V, V));
    }
    return 0.0;
}

// Las tablas de reflexion de direcciones del prototipo (OP, EY, EZ de lbm.py, lineas 16-18). El
// prototipo las calcula una vez de C; aqui se buscan en cx/cy/cz con la misma definicion: op[i] es la
// direccion opuesta -C[i], ey[i] refleja y (C[i]*[1,-1,1]) y ez[i] refleja z (C[i]*[1,1,-1]).
fn op_de(i: i32) -> i32 {
    for (var j = 0; j < 19; j++) { if (cx[j] == -cx[i] && cy[j] == -cy[i] && cz[j] == -cz[i]) { return j; } }
    return i;
}
fn ey_de(i: i32) -> i32 {
    for (var j = 0; j < 19; j++) { if (cx[j] == cx[i] && cy[j] == -cy[i] && cz[j] == cz[i]) { return j; } }
    return i;
}
fn ez_de(i: i32) -> i32 {
    for (var j = 0; j < 19; j++) { if (cx[j] == cx[i] && cy[j] == cy[i] && cz[j] == -cz[i]) { return j; } }
    return i;
}