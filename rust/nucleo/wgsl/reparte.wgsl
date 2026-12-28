// usa: sa.wgsl roce.wgsl
// reparte, de prototipo/reparte.py: reparte el esfuerzo de pared entre la capa limite y el modelo,
// segun fina (0 = solo SA, 1 = capa limite fina).
@group(0) @binding(0) var<storage, read> DIM: array<i32>;   // DIM[0] = number of threads; DIM[1..4] = launch dimensions
@group(0) @binding(1) var<storage, read> PAR: array<f32>;   // the arguments that are not arrays, in order:
//   PAR[0] = nu
//   PAR[1] = h
//   PAR[2] = fina (integer: use i32(...))
@group(0) @binding(2) var<storage, read> S: array<f32>;   // 1d of vec4f, shape (DIM[5]); element [i] starts at 4 * (i)
@group(0) @binding(3) var<storage, read> V: array<f32>;   // 1d of vec4f, shape (DIM[9]); element [i] starts at 4 * (i)
@group(0) @binding(4) var<storage, read> N: array<f32>;   // 1d of vec4f, shape (DIM[13]); element [i] starts at 4 * (i)
@group(0) @binding(5) var<storage, read> E: array<f32>;   // 1d of vec4f, shape (DIM[17]); element [i] starts at 4 * (i)
@group(0) @binding(6) var<storage, read_write> roce: array<f32>;   // 1d of float32, shape (DIM[21]); element [i] starts at i
@group(0) @binding(7) var<storage, read_write> G: array<f32>;   // 1d of vec4f, shape (DIM[25]); element [i] starts at 4 * (i)

@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) id: vec3<u32>) {
    let b = i32(id.x);
    if (b >= DIM[0]) { return; }
    let nu = PAR[0];
    let h = PAR[1];
    let fina = i32(PAR[2]);

    let m = length(vec3<f32>(S[4 * b], S[4 * b + 1], S[4 * b + 2]));
    let chi = S[4 * b + 3];
    let ut = roce[b];
    let d = N[4 * b + 3];

    if (m < 1e-9) {
        G[4 * b] = 0.0;
        G[4 * b + 1] = 0.0;
        G[4 * b + 2] = 0.0;
        G[4 * b + 3] = 0.0;
        roce[b] = 0.0;
        return;
    }

    var nt = nu * chi * fv1(chi);
    var a = min(1.0 / h, ut * ut / ((nu + nt) * m));
    var tau = ut * ut;

    if (fina == 0) {
        G[4 * b] = a;
        G[4 * b + 1] = nt;
        G[4 * b + 2] = 0.0;
        G[4 * b + 3] = 0.41 * ut * d / nu;
        roce[b] = ut;
        return;
    }

    if (fina == 1) {
        let theta = E[4 * b];
        let H = max(E[4 * b + 1], 1.05);
        let g = E[4 * b + 3];

        if (g < 0.5) {
            a = 1.0 / h;
            nt = 0.0;
            tau = nu * m / h;
        }

        let ds = theta * H;
        let de = theta * (3.15 + 1.72 / (H - 1.0)) + ds;
        let x = clamp((de / h - 0.8) / 0.4, 0.0, 1.0);
        let w = x * x * (3.0 - 2.0 * x);
        let af = clamp((H - 4.3) / 3.5, 0.0, 1.0) * min(2.0 * ds / h, 1.0) / h;
        let tf = roce_fino(theta, H, g, length(vec3<f32>(V[4 * b], V[4 * b + 1], V[4 * b + 2])), nu);
        let a2 = (1.0 - w) * af + w * a;
        let tau2 = (1.0 - w) * tf + w * tau;
        let u2 = sqrt(tau2);
        var dm = min(d, max(0.25 * de, d * w));
        if (w >= 1.0) {
            dm = d;
        }
        var c = 0.0;
        if (g >= 0.5) {
            c = 0.41 * u2 * dm / nu;
        }
        G[4 * b] = a2;
        G[4 * b + 1] = w * nt;
        G[4 * b + 2] = (1.0 - w) * tf;
        G[4 * b + 3] = c;
        roce[b] = u2;
    }
}