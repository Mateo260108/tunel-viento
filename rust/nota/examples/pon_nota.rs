//! Lee de la entrada {"criterios": [...], "resultados": {...}} (los números no finitos, como texto) y escribe la tabla. Lo usa tests/test_nota_rust.py.
use nota::{nota, tabla, Criterio, Limite};
use std::{collections::HashMap, io::Read};
fn main() {
    let mut t = String::new();
    std::io::stdin().read_to_string(&mut t).unwrap();
    let j: serde_json::Value = serde_json::from_str(&t).unwrap();
    let n = |c: &serde_json::Value, k: &str| c[k].as_f64().unwrap();
    let cs: Vec<Criterio> = j["criterios"].as_array().unwrap().iter().map(|c| Criterio {
        id: c["id"].as_str().unwrap().to_string(),
        limite: match c["tipo"].as_str().unwrap() {
            "rel" => Limite::Rel { valor: n(c, "valor"), margen: n(c, "margen") },
            "abs" => Limite::Abs { valor: n(c, "valor"), margen: n(c, "margen") },
            "rango" => Limite::Rango { min: n(c, "min"), max: n(c, "max") },
            _ => Limite::Max { max: n(c, "max") },
        },
    }).collect();
    let r: HashMap<String, f64> = j["resultados"].as_object().unwrap().iter().map(|(k, v)| (k.clone(), v.as_f64().unwrap_or_else(|| v.as_str().unwrap().parse().unwrap()))).collect();
    match nota(&cs, &r) {
        Ok(f) => println!("{}", tabla(&f)),
        Err(e) => { println!("ERROR {e}"); std::process::exit(3) }
    }
}
