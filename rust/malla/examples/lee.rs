//! Una línea por pieza: nombre, triángulos, vértices, vértices soldados, aristas malas, volumen en mm3 y caja (mm, Z arriba). Lo usa tests/test_malla.py.
fn main() {
    let ruta = std::env::args().nth(1).expect("falta el archivo");
    let b = std::fs::read(&ruta).expect("no se puede leer");
    let r = if ruta.ends_with(".glb") { malla::leer_glb(&b) } else { malla::leer_stl(&b, "pieza").map(|p| vec![p]) };
    match r {
        Err(e) => { println!("ERROR\t{e}"); std::process::exit(3) }
        Ok(l) => for p in l {
            let s = malla::soldar(&p, 1e-3);
            let (mut lo, mut hi) = ([f64::MAX; 3], [f64::MIN; 3]);
            for v in &p.v { for k in 0..3 { lo[k] = lo[k].min(v[k]); hi[k] = hi[k].max(v[k]); } }
            println!("{}\t{}\t{}\t{}\t{}\t{:.6}\t{:.6}\t{:.6}\t{:.6}\t{:.6}\t{:.6}\t{:.6}", p.nombre, p.f.len(), p.v.len(), s.v.len(), malla::aristas_malas(&s), malla::volumen(&s), lo[0], lo[1], lo[2], hi[0], hi[1], hi[2]);
        },
    }
}
