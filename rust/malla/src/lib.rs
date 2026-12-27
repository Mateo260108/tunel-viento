use serde_json::Value;
use std::collections::HashMap;

#[derive(Clone, Debug, Default)]
pub struct Pieza {
    pub nombre: String,
    pub v: Vec<[f64; 3]>,
    pub f: Vec<[u32; 3]>,
}

fn u32_le(b: &[u8], off: usize) -> Result<u32, String> {
    let s = b.get(off..off + 4).ok_or("lectura fuera de rango")?;
    Ok(u32::from_le_bytes([s[0], s[1], s[2], s[3]]))
}

fn f32_le(b: &[u8], off: usize) -> Result<f32, String> {
    let s = b.get(off..off + 4).ok_or("lectura fuera de rango")?;
    Ok(f32::from_le_bytes([s[0], s[1], s[2], s[3]]))
}

fn item_size(ct: u64) -> Result<usize, String> {
    match ct {
        5120 | 5121 => Ok(1),
        5122 | 5123 => Ok(2),
        5125 | 5126 => Ok(4),
        _ => Err("tipo de componente desconocido".into()),
    }
}

fn num_comps(t: &str) -> Result<usize, String> {
    match t {
        "SCALAR" => Ok(1),
        "VEC2" => Ok(2),
        "VEC3" => Ok(3),
        "VEC4" => Ok(4),
        "MAT4" => Ok(16),
        _ => Err("tipo de accessor desconocido".into()),
    }
}

fn read_accessor(g: &Value, idx: u64, bin: &[u8]) -> Result<Vec<f64>, String> {
    let acc = g
        .get("accessors")
        .and_then(|a| a.get(idx as usize))
        .ok_or("accesor no encontrado")?;
    let ct = acc
        .get("componentType")
        .and_then(|v| v.as_u64())
        .ok_or("accesor sin componentType")?;
    let ctype = acc.get("type").and_then(|v| v.as_str()).unwrap_or("");
    let nc = num_comps(ctype)?;
    let isz = item_size(ct)?;
    let count = acc.get("count").and_then(|v| v.as_u64()).unwrap_or(0) as usize;
    let acc_off = acc.get("byteOffset").and_then(|v| v.as_u64()).unwrap_or(0);
    let bv_idx = acc
        .get("bufferView")
        .and_then(|v| v.as_u64())
        .ok_or("accesor sin bufferView")?;
    let bv = g
        .get("bufferViews")
        .and_then(|a| a.get(bv_idx as usize))
        .ok_or("bufferView no encontrado")?;
    let bv_off = bv.get("byteOffset").and_then(|v| v.as_u64()).unwrap_or(0);
    let stride = bv
        .get("byteStride")
        .and_then(|v| v.as_u64())
        .filter(|s| *s > 0)
        .unwrap_or((isz * nc) as u64) as usize;
    // con cuentas comprobadas: un archivo roto puede traer numeros que desbordan
    let base = bv_off.checked_add(acc_off).unwrap_or(u64::MAX) as usize;
    let fin = match count {
        0 => Some(base),
        _ => stride
            .checked_mul(count - 1)
            .and_then(|t| t.checked_add(isz * nc))
            .and_then(|t| t.checked_add(base)),
    };
    if fin.map_or(true, |e| e > bin.len()) {
        return Err("el accessor no cabe en el buffer binario".into());
    }
    let mut out = Vec::with_capacity(count * nc);
    for i in 0..count {
        let row = base + i * stride;
        for c in 0..nc {
            let off = row + c * isz;
            let s = bin.get(off..off + isz).ok_or("lectura fuera de rango")?;
            let v = match ct {
                5120 => s[0] as i8 as f64,
                5121 => s[0] as f64,
                5122 => i16::from_le_bytes([s[0], s[1]]) as f64,
                5123 => u16::from_le_bytes([s[0], s[1]]) as f64,
                5125 => u32::from_le_bytes([s[0], s[1], s[2], s[3]]) as f64,
                _ => f32::from_le_bytes([s[0], s[1], s[2], s[3]]) as f64,
            };
            out.push(v);
        }
    }
    Ok(out)
}

fn identidad() -> [[f64; 4]; 4] {
    [
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, 1.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ]
}

fn mat_mul(a: &[[f64; 4]; 4], b: &[[f64; 4]; 4]) -> [[f64; 4]; 4] {
    let mut r = [[0.0f64; 4]; 4];
    for i in 0..4 {
        for j in 0..4 {
            let mut s = 0.0;
            for k in 0..4 {
                s += a[i][k] * b[k][j];
            }
            r[i][j] = s;
        }
    }
    r
}

fn vec3(q: &Value, key: &str, dflt: [f64; 3]) -> [f64; 3] {
    match q.get(key).and_then(|v| v.as_array()) {
        Some(a) if a.len() >= 3 => [
            a[0].as_f64().unwrap_or(dflt[0]),
            a[1].as_f64().unwrap_or(dflt[1]),
            a[2].as_f64().unwrap_or(dflt[2]),
        ],
        _ => dflt,
    }
}

fn mat_local(q: &Value) -> [[f64; 4]; 4] {
    if let Some(m) = q.get("matrix").and_then(|v| v.as_array()) {
        if m.len() >= 16 {
            let mut r = [[0.0f64; 4]; 4];
            let mut ok = true;
            for c in 0..4 {
                for i in 0..4 {
                    match m[c * 4 + i].as_f64() {
                        Some(v) => r[i][c] = v,
                        None => ok = false,
                    }
                }
            }
            if ok {
                return r;
            }
        }
    }
    let rot = match q.get("rotation").and_then(|v| v.as_array()) {
        Some(a) if a.len() >= 4 => [
            a[0].as_f64().unwrap_or(0.0),
            a[1].as_f64().unwrap_or(0.0),
            a[2].as_f64().unwrap_or(0.0),
            a[3].as_f64().unwrap_or(1.0),
        ],
        _ => [0.0, 0.0, 0.0, 1.0],
    };
    let (x, y, z, w) = (rot[0], rot[1], rot[2], rot[3]);
    let s = vec3(q, "scale", [1.0, 1.0, 1.0]);
    let t = vec3(q, "translation", [0.0, 0.0, 0.0]);
    let r = [
        [
            1.0 - 2.0 * (y * y + z * z),
            2.0 * (x * y - z * w),
            2.0 * (x * z + y * w),
        ],
        [
            2.0 * (x * y + z * w),
            1.0 - 2.0 * (x * x + z * z),
            2.0 * (y * z - x * w),
        ],
        [
            2.0 * (x * z - y * w),
            2.0 * (y * z + x * w),
            1.0 - 2.0 * (x * x + y * y),
        ],
    ];
    [
        [r[0][0] * s[0], r[0][1] * s[1], r[0][2] * s[2], t[0]],
        [r[1][0] * s[0], r[1][1] * s[1], r[1][2] * s[2], t[1]],
        [r[2][0] * s[0], r[2][1] * s[1], r[2][2] * s[2], t[2]],
        [0.0, 0.0, 0.0, 1.0],
    ]
}

fn baja(
    g: &Value,
    i: usize,
    padre: &[[f64; 4]; 4],
    bin: &[u8],
    sale: &mut Vec<Pieza>,
    usados: &mut HashMap<String, ()>,
    prof: usize,
) -> Result<(), String> {
    if prof > 100 {
        return Err("demasiada profundidad de nodos".into());
    }
    let q = g
        .get("nodes")
        .and_then(|n| n.get(i))
        .ok_or("nodo no encontrado")?;
    let m = mat_mul(padre, &mat_local(q));
    if let Some(mi) = q.get("mesh").and_then(|v| v.as_u64()) {
        let mesh = g
            .get("meshes")
            .and_then(|a| a.get(mi as usize))
            .ok_or("malla no encontrada")?;
        let prims = mesh
            .get("primitives")
            .and_then(|v| v.as_array())
            .ok_or("la malla no tiene primitivas")?;
        let mut v: Vec<[f64; 3]> = Vec::new();
        let mut f: Vec<[u32; 3]> = Vec::new();
        let mut k: u32 = 0;
        for p in prims {
            let pi = p
                .get("attributes")
                .and_then(|a| a.get("POSITION"))
                .and_then(|v| v.as_u64())
                .ok_or("primitiva sin POSITION")?;
            let pv = read_accessor(g, pi, bin)?;
            if pv.len() % 3 != 0 {
                return Err("POSITION con tamaño inválido".into());
            }
            let nv = pv.len() / 3;
            let idx: Vec<u32> = match p.get("indices").and_then(|v| v.as_u64()) {
                Some(ii) => {
                    let iv = read_accessor(g, ii, bin)?;
                    if iv.len() % 3 != 0 {
                        return Err("los índices no forman triángulos".into());
                    }
                    iv.iter().map(|x| *x as u32).collect()
                }
                None => (0..nv as u32).collect(),
            };
            for j in 0..nv {
                let (x, y, z) = (pv[j * 3], pv[j * 3 + 1], pv[j * 3 + 2]);
                let vx = m[0][0] * x + m[0][1] * y + m[0][2] * z + m[0][3];
                let vy = m[1][0] * x + m[1][1] * y + m[1][2] * z + m[1][3];
                let vz = m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3];
                v.push([vx * 1000.0, -vz * 1000.0, vy * 1000.0]);
            }
            for t in idx.chunks(3) {
                if t.len() < 3 {
                    return Err("índices incompletos".into());
                }
                for &ix in t {
                    if (ix as usize) >= nv {
                        return Err("índice fuera de rango".into());
                    }
                }
                f.push([t[0] + k, t[1] + k, t[2] + k]);
            }
            k += nv as u32;
        }
        let mut nombre = match q.get("name").and_then(|v| v.as_str()) {
            Some(s) => s.to_string(),
            None => format!("nodo{}", i),
        };
        while usados.contains_key(&nombre) {
            nombre.push('\'');
        }
        usados.insert(nombre.clone(), ());
        sale.push(Pieza {
            nombre,
            v,
            f,
        });
    }
    if let Some(h) = q.get("children").and_then(|v| v.as_array()) {
        for c in h {
            let ci = c.as_u64().ok_or("hijo no es un índice")? as usize;
            baja(g, ci, &m, bin, sale, usados, prof + 1)?;
        }
    }
    Ok(())
}

pub fn leer_glb(b: &[u8]) -> Result<Vec<Pieza>, String> {
    if b.len() < 12 || &b[0..4] != b"glTF" {
        return Err("no es un GLB válido".into());
    }
    let mut pos = 12usize;
    let mut json: Option<&[u8]> = None;
    let mut bin: Option<&[u8]> = None;
    while pos + 8 <= b.len() {
        let len = u32_le(b, pos)? as usize;
        let tipo = u32_le(b, pos + 4)?;
        pos += 8;
        let fin = pos.checked_add(len).ok_or("chunk demasiado largo")?;
        if fin > b.len() {
            return Err("el chunk excede el archivo".into());
        }
        let data = &b[pos..fin];
        match tipo {
            0x4E4F534A => json = Some(data),
            0x004E4942 => bin = Some(data),
            _ => {}
        }
        pos = fin;
    }
    let jd = json.ok_or("falta el chunk JSON")?;
    let bd = bin.ok_or("falta el chunk binario")?;
    let g: Value = serde_json::from_slice(jd).map_err(|_| "JSON inválido")?;
    let si = g.get("scene").and_then(|v| v.as_u64()).unwrap_or(0) as usize;
    let scene = g
        .get("scenes")
        .and_then(|s| s.get(si))
        .ok_or("escena no encontrada")?;
    let raices = scene
        .get("nodes")
        .and_then(|v| v.as_array())
        .ok_or("la escena no tiene nodos")?;
    let mut sale: Vec<Pieza> = Vec::new();
    let mut usados: HashMap<String, ()> = HashMap::new();
    for r in raices {
        let ri = r.as_u64().ok_or("raíz no es un índice")? as usize;
        baja(&g, ri, &identidad(), bd, &mut sale, &mut usados, 0)?;
    }
    Ok(sale)
}

pub fn leer_stl(b: &[u8], nombre: &str) -> Result<Pieza, String> {
    if b.len() >= 84 {
        let n = u32_le(b, 80)? as usize;
        if b.len() == 84 + 50 * n {
            let mut v: Vec<[f64; 3]> = Vec::with_capacity(n * 3);
            let mut f: Vec<[u32; 3]> = Vec::with_capacity(n);
            for i in 0..n {
                let base = 84 + i * 50;
                let mut tri = [0.0f64; 9];
                for k in 0..9 {
                    tri[k] = f32_le(b, base + 12 + k * 4)? as f64;
                }
                let o = (v.len()) as u32;
                v.push([tri[0], tri[1], tri[2]]);
                v.push([tri[3], tri[4], tri[5]]);
                v.push([tri[6], tri[7], tri[8]]);
                f.push([o, o + 1, o + 2]);
            }
            return Ok(Pieza {
                nombre: nombre.to_string(),
                v,
                f,
            });
        }
    }
    let texto = std::str::from_utf8(b).map_err(|_| "STL de texto no es UTF-8")?;
    if !texto.trim_start().starts_with("solid") {
        return Err("el STL debe empezar con solid".into());
    }
    let mut v: Vec<[f64; 3]> = Vec::new();
    for linea in texto.lines() {
        let l = linea.trim();
        if !l.starts_with("vertex") {
            continue;
        }
        let p: Vec<&str> = l.split_whitespace().collect();
        if p.len() < 4 {
            return Err("vertex incompleto en el STL".into());
        }
        let x: f64 = p[1].parse().map_err(|_| "número inválido en el STL")?;
        let y: f64 = p[2].parse().map_err(|_| "número inválido en el STL")?;
        let z: f64 = p[3].parse().map_err(|_| "número inválido en el STL")?;
        v.push([x, y, z]);
    }
    if v.is_empty() {
        return Err("el STL no tiene vértices".into());
    }
    if v.len() % 3 != 0 {
        return Err("el número de vértices no es múltiplo de 3".into());
    }
    let f: Vec<[u32; 3]> = (0..v.len() / 3)
        .map(|i| {
            let o = (i * 3) as u32;
            [o, o + 1, o + 2]
        })
        .collect();
    Ok(Pieza {
        nombre: nombre.to_string(),
        v,
        f,
    })
}

pub fn soldar(p: &Pieza, tol: f64) -> Pieza {
    if !tol.is_finite() || tol <= 0.0 {
        return p.clone();
    }
    let mut mapa: HashMap<(i64, i64, i64), u32> = HashMap::new();
    let mut nv: Vec<[f64; 3]> = Vec::new();
    let mut remap: Vec<u32> = Vec::with_capacity(p.v.len());
    for v in &p.v {
        let k = (
            (v[0] / tol).round() as i64,
            (v[1] / tol).round() as i64,
            (v[2] / tol).round() as i64,
        );
        match mapa.get(&k) {
            Some(&i) => remap.push(i),
            None => {
                let i = nv.len() as u32;
                mapa.insert(k, i);
                nv.push(*v);
                remap.push(i);
            }
        }
    }
    let mut nf: Vec<[u32; 3]> = Vec::new();
    for t in &p.f {
        let mut ids = [0u32; 3];
        let mut mal = false;
        for j in 0..3 {
            match remap.get(t[j] as usize) {
                Some(&i) => ids[j] = i,
                None => mal = true,
            }
        }
        if !mal && ids[0] != ids[1] && ids[1] != ids[2] && ids[0] != ids[2] {
            nf.push(ids);
        }
    }
    Pieza {
        nombre: p.nombre.clone(),
        v: nv,
        f: nf,
    }
}

pub fn aristas_malas(p: &Pieza) -> usize {
    let mut e: HashMap<(u32, u32), u32> = HashMap::new();
    for t in &p.f {
        for i in 0..3 {
            let a = t[i];
            let b = t[(i + 1) % 3];
            let k = if a < b { (a, b) } else { (b, a) };
            *e.entry(k).or_insert(0) += 1;
        }
    }
    e.values().filter(|&&c| c % 2 == 1).count()
}

pub fn volumen(p: &Pieza) -> f64 {
    let mut s = 0.0f64;
    for t in &p.f {
        let a = p.v.get(t[0] as usize).copied().unwrap_or([0.0; 3]);
        let b = p.v.get(t[1] as usize).copied().unwrap_or([0.0; 3]);
        let c = p.v.get(t[2] as usize).copied().unwrap_or([0.0; 3]);
        let cx = b[1] * c[2] - b[2] * c[1];
        let cy = b[2] * c[0] - b[0] * c[2];
        let cz = b[0] * c[1] - b[1] * c[0];
        s += a[0] * cx + a[1] * cy + a[2] * cz;
    }
    s / 6.0
}
