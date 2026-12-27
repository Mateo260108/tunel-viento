out: rust/nota/src/lib.rs
test: tests/test_nota_rust.py
context: banco/nota.py rust/nota/examples/pon_nota.rs
---
Port the Python module `banco/nota.py` to Rust: write the library file `rust/nota/src/lib.rs` (edition 2021), standard library only, no `unsafe`. The text of the table must be the same, character by character.

Public items, exactly these:

    #[derive(Clone, Debug, PartialEq)]
    pub enum Limite { Rel { valor: f64, margen: f64 }, Abs { valor: f64, margen: f64 }, Rango { min: f64, max: f64 }, Max { max: f64 } }
    #[derive(Clone, Debug, PartialEq)]
    pub struct Criterio { pub id: String, pub limite: Limite }
    #[derive(Clone, Copy, Debug, PartialEq)]
    pub enum Estado { Aprueba, Suspende, SinMedir }
    #[derive(Clone, Debug)]
    pub struct Fila { pub id: String, pub limite: Limite, pub medido: Option<f64>, pub desvio: Option<f64>, pub estado: Estado }
    pub fn nota(criterios: &[Criterio], resultados: &std::collections::HashMap<String, f64>) -> Result<Vec<Fila>, String>
    pub fn tabla(filas: &[Fila]) -> String

Rules:
1. `nota` returns Err when two criteria have the same id, a result id is not in the criteria, or a Rel criterion has valor 0. The rest is the same logic as the Python function, with the same tolerance 1e-9.
2. `estado` is written as "APRUEBA", "SUSPENDE" or "SIN MEDIR".
3. Rust has no `.4g` format. Write a private function `g4(x: f64, signo: bool) -> String` that gives the same text as Python `format(x, ".4g")` (or `format(x, "+.4g")` if signo is true):
   - 0.0 gives "0" and -0.0 gives "-0" (with signo: "+0" and "-0").
   - nan gives "nan"; infinity gives "inf" and "-inf" (with signo: "+nan", "+inf", "-inf").
   - Otherwise get the digits and the decimal exponent from `format!("{:.3e}", x.abs())`. This already rounds correctly: 9.9995 can become "1.000e1". Call the exponent e.
   - If e < -4 or e >= 4: exponent form. Remove the zeros at the end of the digits, and the point if nothing is left after it. Then add "e", the sign (+ or -) and the exponent with at least two digits: "1.234e-05", "1.5e+07".
   - If not: `format!("{:.*}", (3 - e) as usize, x.abs())`, then remove the zeros at the end after the point, and the point itself if nothing is left after it.
   - Put "-" in front if x is negative, or "+" if signo is true and x is not negative.
   Then replace "." with "," in the table.
4. The percentage of a Rel desvio is `{:.1}` of desvio * 100, with "+" in front if it is >= 0, "," instead of ".", and " %" at the end.
