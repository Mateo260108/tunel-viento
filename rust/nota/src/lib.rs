use std::collections::HashMap;

#[derive(Clone, Debug, PartialEq)]
pub enum Limite {
    Rel { valor: f64, margen: f64 },
    Abs { valor: f64, margen: f64 },
    Rango { min: f64, max: f64 },
    Max { max: f64 },
}

#[derive(Clone, Debug, PartialEq)]
pub struct Criterio {
    pub id: String,
    pub limite: Limite,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Estado {
    Aprueba,
    Suspende,
    SinMedir,
}

#[derive(Clone, Debug)]
pub struct Fila {
    pub id: String,
    pub limite: Limite,
    pub medido: Option<f64>,
    pub desvio: Option<f64>,
    pub estado: Estado,
}

fn g4(x: f64, signo: bool) -> String {
    if x.is_nan() {
        return if signo { "+nan".to_string() } else { "nan".to_string() };
    }
    if x.is_infinite() {
        if x < 0.0 {
            return "-inf".to_string();
        }
        return if signo { "+inf".to_string() } else { "inf".to_string() };
    }
    if x == 0.0 {
        let neg = x.is_sign_negative();
        if neg {
            return "-0".to_string();
        }
        return if signo { "+0".to_string() } else { "0".to_string() };
    }

    let abs_str = format!("{:.3e}", x.abs());
    // Parse exponent from e.g. "1.234e+05" or "9.999e+00"
    let e_part = &abs_str[abs_str.find('e').unwrap() + 1..];
    let e: i32 = e_part.parse().unwrap();

    let mut result = String::new();

    if e < -4 || e >= 4 {
        // Exponent form
        let digits = &abs_str[..abs_str.find('e').unwrap()];
        // Remove trailing zeros and possibly the dot
        let trimmed = trim_trailing_zeros(digits);
        result.push_str(&trimmed);
        result.push('e');
        let sign = if e >= 0 { '+' } else { '-' };
        let abs_e = e.abs();
        result.push(sign);
        result.push_str(&format!("{:02}", abs_e));
    } else {
        // Fixed notation with (3 - e) decimal places
        let decimals = (3 - e) as usize;
        let formatted = format!("{:.*}", decimals, x.abs());
        let trimmed = trim_trailing_zeros(&formatted);
        result.push_str(&trimmed);
    }

    if x < 0.0 {
        result.insert(0, '-');
    } else if signo {
        result.insert(0, '+');
    }

    result
}

fn trim_trailing_zeros(s: &str) -> String {
    if s.contains('.') {
        let trimmed = s.trim_end_matches('0');
        let trimmed = trimmed.trim_end_matches('.');
        trimmed.to_string()
    } else {
        s.to_string()
    }
}

fn fmt(x: f64) -> String {
    g4(x, false).replace('.', ",")
}

pub fn nota(criterios: &[Criterio], resultados: &HashMap<String, f64>) -> Result<Vec<Fila>, String> {
    let mut ids = std::collections::HashSet::new();
    for c in criterios {
        if !ids.insert(c.id.clone()) {
            return Err(format!("Duplicate id: {}", c.id));
        }
        if let Limite::Rel { valor, .. } = &c.limite {
            if *valor == 0.0 {
                return Err(format!("Criterion {}: rel with valor 0", c.id));
            }
        }
    }
    for rid in resultados.keys() {
        if !ids.contains(rid.as_str()) {
            return Err(format!("Result id not in criteria: {}", rid));
        }
    }

    let mut out = Vec::new();
    for c in criterios {
        let medido = match resultados.get(&c.id) {
            Some(v) => *v,
            None => {
                out.push(Fila {
                    id: c.id.clone(),
                    limite: c.limite.clone(),
                    medido: None,
                    desvio: None,
                    estado: Estado::SinMedir,
                });
                continue;
            }
        };

        if medido.is_nan() || medido.is_infinite() {
            out.push(Fila {
                id: c.id.clone(),
                limite: c.limite.clone(),
                medido: Some(medido),
                desvio: None,
                estado: Estado::Suspende,
            });
            continue;
        }

        let (desvio, ok) = match &c.limite {
            Limite::Rel { valor, margen } => {
                let d = medido / valor - 1.0;
                (d, d.abs() <= margen + 1e-9)
            }
            Limite::Abs { valor, margen } => {
                let d = medido - valor;
                (d, d.abs() <= margen + 1e-9)
            }
            Limite::Rango { min, max } => {
                if medido < min - 1e-9 {
                    (medido - min, false)
                } else if medido > max + 1e-9 {
                    (medido - max, false)
                } else {
                    (0.0, true)
                }
            }
            Limite::Max { max } => {
                if medido > max + 1e-9 {
                    (medido - max, false)
                } else {
                    (0.0, true)
                }
            }
        };

        let estado = if ok { Estado::Aprueba } else { Estado::Suspende };
        out.push(Fila {
            id: c.id.clone(),
            limite: c.limite.clone(),
            medido: Some(medido),
            desvio: Some(desvio),
            estado,
        });
    }

    Ok(out)
}

pub fn tabla(filas: &[Fila]) -> String {
    let mut lines = vec![
        "| Caso | Medido | Desvío | Límite | |".to_string(),
        "|---|---|---|---|---|".to_string(),
    ];

    let mut aprueba = 0usize;
    let mut suspende = 0usize;
    let mut sin_medir = 0usize;

    for row in filas {
        match row.estado {
            Estado::Aprueba => aprueba += 1,
            Estado::Suspende => suspende += 1,
            Estado::SinMedir => sin_medir += 1,
        }

        let med_str = match row.medido {
            None => "-".to_string(),
            Some(v) => fmt(v),
        };

        let des_str = match row.desvio {
            None => "-".to_string(),
            Some(d) => match &row.limite {
                Limite::Rel { .. } => {
                    let pct = d * 100.0;
                    let sign = if pct >= 0.0 { "+" } else { "" };
                    format!(
                        "{}{}.{}",
                        sign,
                        format!("{:.1}", pct).split('.').next().unwrap(),
                        format!("{:.1}", pct).split('.').nth(1).unwrap(),
                    )
                    .replace(".", ",")
                        + " %"
                }
                _ => g4(d, true).replace('.', ","),
            },
        };

        let lim_str = match &row.limite {
            Limite::Rel { valor, margen } => {
                let v = fmt(*valor);
                let m = fmt(100.0 * margen);
                format!("{} ± {} %", v, m)
            }
            Limite::Abs { valor, margen } => {
                let v = fmt(*valor);
                let m = fmt(*margen);
                format!("{} ± {}", v, m)
            }
            Limite::Rango { min, max } => {
                let lo = fmt(*min);
                let hi = fmt(*max);
                format!("de {} a {}", lo, hi)
            }
            Limite::Max { max } => {
                let hi = fmt(*max);
                format!("hasta {}", hi)
            }
        };

        let estado_str = match row.estado {
            Estado::Aprueba => "APRUEBA",
            Estado::Suspende => "SUSPENDE",
            Estado::SinMedir => "SIN MEDIR",
        };

        lines.push(format!(
            "| {} | {} | {} | {} | {} |",
            row.id, med_str, des_str, lim_str, estado_str
        ));
    }

    let total = filas.len();
    lines.push(format!(
        "Aprueba {} de {}; suspende {}; sin medir {}.",
        aprueba, total, suspende, sin_medir
    ));

    lines.join("\n")
}
