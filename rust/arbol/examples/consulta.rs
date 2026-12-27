//! Preguntas en bloque, para tests/test_arbol.py. Entrada (little endian): u32 vértices, u32 caras, u32 preguntas, u32 máximo para `vueltas`; vértices f64x3; caras u32x3; preguntas f64x7 (punto, dirección, alcance).
//! Salida, 11 f64 por pregunta: distancia (-1 si nada), punto x3, cara; t del rayo (-1 si nada), cara, normal x3; vueltas. Por la salida de error, los segundos de cada tanda.
use arbol::Arbol;
use std::time::Instant;
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let b = std::fs::read(&a[1]).unwrap();
    let u = |i: usize| u32::from_le_bytes(b[i..i + 4].try_into().unwrap());
    let d = |i: usize| f64::from_le_bytes(b[i..i + 8].try_into().unwrap());
    let (nv, nf, np, nw) = (u(0) as usize, u(4) as usize, u(8) as usize, u(12) as usize);
    let v: Vec<[f64; 3]> = (0..nv).map(|i| [d(16 + 24 * i), d(24 + 24 * i), d(32 + 24 * i)]).collect();
    let o = 16 + 24 * nv;
    let f: Vec<[u32; 3]> = (0..nf).map(|i| [u(o + 12 * i), u(o + 4 + 12 * i), u(o + 8 + 12 * i)]).collect();
    let o = o + 12 * nf;
    let q: Vec<[f64; 7]> = (0..np).map(|i| std::array::from_fn(|k| d(o + 56 * i + 8 * k))).collect();
    let t0 = Instant::now();
    let m = match Arbol::nuevo(&v, &f) { Ok(m) => m, Err(e) => { println!("ERROR {e}"); std::process::exit(3) } };
    let t1 = Instant::now();
    let c: Vec<_> = q.iter().map(|q| m.cercano([q[0], q[1], q[2]], q[6])).collect();
    let t2 = Instant::now();
    let r: Vec<_> = q.iter().map(|q| m.rayo([q[0], q[1], q[2]], [q[3], q[4], q[5]], q[6])).collect();
    let t3 = Instant::now();
    let w: Vec<f64> = q.iter().take(nw).map(|q| m.vueltas([q[0], q[1], q[2]])).collect();
    eprintln!("{} {} {} {}", (t1 - t0).as_secs_f64(), (t2 - t1).as_secs_f64(), (t3 - t2).as_secs_f64(), t3.elapsed().as_secs_f64());
    let mut s: Vec<f64> = Vec::with_capacity(11 * np);
    for i in 0..np {
        match &c[i] { Some(c) => s.extend([c.d, c.punto[0], c.punto[1], c.punto[2], c.cara as f64]), None => s.extend([-1.0; 5]) }
        match &r[i] { Some(g) => s.extend([g.t, g.cara as f64, g.normal[0], g.normal[1], g.normal[2]]), None => s.extend([-1.0; 5]) }
        s.push(w.get(i).copied().unwrap_or(f64::NAN));
    }
    std::fs::write(&a[2], s.iter().flat_map(|x| x.to_le_bytes()).collect::<Vec<u8>>()).unwrap();
}
