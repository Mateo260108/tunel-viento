//! Arbol de cajas envolventes (BVH) sobre una superficie de triangulos.
//! Preguntas: el punto de la superficie mas cercano a un punto, el primer golpe de un rayo
//! y las vueltas (si un punto esta dentro o fuera de una superficie cerrada).

/// El punto de la superficie mas cercano a una pregunta.
pub struct Cercano {
    pub d: f64,
    pub punto: [f64; 3],
    pub cara: usize,
}

/// El primer golpe de un rayo.
pub struct Golpe {
    pub t: f64,
    pub cara: usize,
    pub normal: [f64; 3],
}

/// Cuantos radios hay que estar lejos de un nodo para usar su dipolo en vez de bajar a los hijos.
/// El encargo decia 3; a 3 radios el dipolo se equivoca cerca de un 8 % y, en una esfera de
/// 80000 caras, las vueltas salen hasta 0,025 de error. Con 6 el error baja a 0,006 y las
/// vueltas siguen costando 0,31 s de los 3 s que permite el examen. Ver notas/rust.md.
const LEJOS: f64 = 6.0;

/// Un nodo: su caja, sus hijos (-1 cuando es hoja) y sus datos para las vueltas.
struct Nodo {
    min: [f64; 3],
    max: [f64; 3],
    ini: usize,
    fin: usize,
    i0: isize,
    i1: isize,
    q: [f64; 3],
    radio: f64,
    n: [f64; 3],
}

/// La superficie: los tres puntos de cada cara, sus centroides, la lista de caras de cada hoja y los nodos.
pub struct Arbol {
    caras: Vec<[[f64; 3]; 3]>,
    centros: Vec<[f64; 3]>,
    lista: Vec<usize>,
    nodos: Vec<Nodo>,
}

fn resta(a: [f64; 3], b: [f64; 3]) -> [f64; 3] {
    [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
}

fn punto(a: [f64; 3], b: [f64; 3]) -> f64 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}

fn cruz(a: [f64; 3], b: [f64; 3]) -> [f64; 3] {
    [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
}

fn largo(a: [f64; 3]) -> f64 {
    punto(a, a).sqrt()
}

fn centro(a: [f64; 3], b: [f64; 3], c: [f64; 3]) -> [f64; 3] {
    [(a[0] + b[0] + c[0]) / 3.0, (a[1] + b[1] + c[1]) / 3.0, (a[2] + b[2] + c[2]) / 3.0]
}

/// El punto de una arista mas cercano a p; si la arista mide cero, su primer punto.
fn punto_arista(a: [f64; 3], b: [f64; 3], p: [f64; 3]) -> [f64; 3] {
    let e = resta(b, a);
    let ee = punto(e, e);
    if ee == 0.0 {
        return a;
    }
    let t = punto(resta(p, a), e) / ee;
    let t = if t < 0.0 { 0.0 } else if t > 1.0 { 1.0 } else { t };
    [a[0] + t * e[0], a[1] + t * e[1], a[2] + t * e[2]]
}

/// El punto del triangulo mas cercano a p: las tres aristas y, si cae dentro, la proyeccion en el plano.
fn punto_cara(caras: [[f64; 3]; 3], p: [f64; 3]) -> [f64; 3] {
    let [a, b, c] = caras;
    let mut mejor = [0.0; 3];
    let mut d = f64::INFINITY;
    for (p0, p1) in [(a, b), (b, c), (c, a)] {
        let m = punto_arista(p0, p1, p);
        let e = punto(resta(p, m), resta(p, m));
        if e < d {
            d = e;
            mejor = m;
        }
    }
    let n = cruz(resta(b, a), resta(c, a));
    let nn = punto(n, n);
    if nn > 0.0 {
        let s = punto(n, resta(p, a)) / nn;
        let h = [p[0] - n[0] * s, p[1] - n[1] * s, p[2] - n[2] * s];
        let mut dentro = true;
        for (p0, p1) in [(a, b), (b, c), (c, a)] {
            if punto(cruz(resta(p1, p0), resta(h, p0)), n) < 0.0 {
                dentro = false;
                break;
            }
        }
        if dentro {
            let e = punto(resta(p, h), resta(p, h));
            if e < d {
                mejor = h;
            }
        }
    }
    mejor
}

/// El angulo solido con signo que la cara ve desde p.
fn angulo(caras: [[f64; 3]; 3], p: [f64; 3]) -> f64 {
    let a = resta(caras[0], p);
    let b = resta(caras[1], p);
    let c = resta(caras[2], p);
    let (na, nb, nc) = (largo(a), largo(b), largo(c));
    let den = na * nb * nc + punto(a, b) * nc + punto(b, c) * na + punto(c, a) * nb;
    2.0 * punto(a, cruz(b, c)).atan2(den)
}

impl Arbol {
    /// Copia las caras y arma el arbol. Error si no hay caras o un indice no existe.
    pub fn nuevo(v: &[[f64; 3]], f: &[[u32; 3]]) -> Result<Arbol, String> {
        if f.is_empty() {
            return Err("no hay caras".to_string());
        }
        for c in f {
            for &i in c {
                if i as usize >= v.len() {
                    return Err(format!("el indice {} no existe en la malla", i));
                }
            }
        }
        let caras: Vec<[[f64; 3]; 3]> = f.iter().map(|c| [v[c[0] as usize], v[c[1] as usize], v[c[2] as usize]]).collect();
        let centros: Vec<[f64; 3]> = caras.iter().map(|c| centro(c[0], c[1], c[2])).collect();
        let mut a = Arbol { caras, centros, lista: Vec::new(), nodos: Vec::new() };
        let raiz = a.nodo(&(0..f.len()).collect::<Vec<usize>>());
        debug_assert_eq!(raiz, 0);
        Ok(a)
    }

    /// Un nodo con sus caras: caja, centro, radio y suma de vectores de area; y si hay mas de
    /// cuatro caras, se parte por la mediana de los centroides en el eje mas largo de su caja.
    fn nodo(&mut self, caras: &[usize]) -> usize {
        let mut min = [f64::MAX; 3];
        let mut max = [f64::MIN; 3];
        for &c in caras {
            for j in 0..3 {
                for k in 0..3 {
                    let x = self.caras[c][j][k];
                    if x < min[k] {
                        min[k] = x;
                    }
                    if x > max[k] {
                        max[k] = x;
                    }
                }
            }
        }
        // un poco mas grande, para no perder cajas planas
        let mut m: f64 = 0.0;
        for k in 0..3 {
            m = m.max(min[k].abs()).max(max[k].abs());
        }
        let e = 1e-9 * m + 1e-12;
        for k in 0..3 {
            min[k] -= e;
            max[k] += e;
        }
        // suma de los vectores de area y su centro
        let mut n = [0.0; 3];
        let mut suma = [0.0; 3];
        let mut area = 0.0;
        for &c in caras {
            let [a, b, cc] = self.caras[c];
            let nv = cruz(resta(b, a), resta(cc, a));
            let av = [0.5 * nv[0], 0.5 * nv[1], 0.5 * nv[2]];
            let ar = 0.5 * largo(nv);
            area += ar;
            let g = centro(a, b, cc);
            for k in 0..3 {
                n[k] += av[k];
                suma[k] += ar * g[k];
            }
        }
        let q = if area > 0.0 {
            [suma[0] / area, suma[1] / area, suma[2] / area]
        } else {
            [(min[0] + max[0]) * 0.5, (min[1] + max[1]) * 0.5, (min[2] + max[2]) * 0.5]
        };
        let mut radio: f64 = 0.0;
        for &c in caras {
            for j in 0..3 {
                radio = radio.max(largo(resta(self.caras[c][j], q)));
            }
        }
        let i = self.nodos.len();
        self.nodos.push(Nodo { min, max, ini: 0, fin: 0, i0: -1, i1: -1, q, radio, n });
        if caras.len() <= 4 {
            let ini = self.lista.len();
            self.lista.extend_from_slice(caras);
            self.nodos[i].ini = ini;
            self.nodos[i].fin = self.lista.len();
            return i;
        }
        let cen: Vec<[f64; 3]> = caras.iter().map(|&c| centro(self.caras[c][0], self.caras[c][1], self.caras[c][2])).collect();
        let mut lo = [f64::MAX; 3];
        let mut hi = [f64::MIN; 3];
        for c in &cen {
            for k in 0..3 {
                lo[k] = lo[k].min(c[k]);
                hi[k] = hi[k].max(c[k]);
            }
        }
        let mut eje = 0;
        let mut largo_eje = 0.0;
        for k in 0..3 {
            let l = hi[k] - lo[k];
            if l > largo_eje {
                largo_eje = l;
                eje = k;
            }
        }
        let mut mitad = caras.to_vec();
        let m = mitad.len() / 2;
        mitad.select_nth_unstable_by(m, |&x, &y| self.centros[x][eje].total_cmp(&self.centros[y][eje]));
        let (iz, de) = mitad.split_at_mut(m);
        let i0 = self.nodo(iz);
        let i1 = self.nodo(de);
        self.nodos[i].i0 = i0 as isize;
        self.nodos[i].i1 = i1 as isize;
        i
    }

    /// La distancia de p a la caja de un nodo.
    fn distancia(&self, p: [f64; 3], i: usize) -> f64 {
        let n = &self.nodos[i];
        let mut s = 0.0;
        for k in 0..3 {
            let d = if p[k] < n.min[k] {
                n.min[k] - p[k]
            } else if p[k] > n.max[k] {
                p[k] - n.max[k]
            } else {
                0.0
            };
            s += d * d;
        }
        s.sqrt()
    }

    /// El punto de la superficie mas cercano a p, si esta a lo sumo `max`.
    /// La distancia a una caja que pasa a `max` no puede dar la respuesta, asi que se salta.
    pub fn cercano(&self, p: [f64; 3], max: f64) -> Option<Cercano> {
        let mut mejor: Option<(f64, [f64; 3], usize)> = None;
        let mut pila = vec![0usize];
        while let Some(i) = pila.pop() {
            let limite = match &mejor {
                Some((d, _, _)) if *d < max => *d,
                _ => max,
            };
            if self.distancia(p, i) > limite {
                continue;
            }
            let n = &self.nodos[i];
            if n.i0 < 0 {
                for &c in &self.lista[n.ini..n.fin] {
                    let pt = punto_cara(self.caras[c], p);
                    let d = largo(resta(p, pt));
                    if mejor.as_ref().map_or(true, |(dd, _, _)| d < *dd) {
                        mejor = Some((d, pt, c));
                    }
                }
            } else {
                let (a, b) = (n.i0 as usize, n.i1 as usize);
                if self.distancia(p, a) <= self.distancia(p, b) {
                    pila.push(b);
                    pila.push(a);
                } else {
                    pila.push(a);
                    pila.push(b);
                }
            }
        }
        let (d, punto, cara) = mejor?;
        if d > max {
            return None;
        }
        Some(Cercano { d, punto, cara })
    }

    /// El tramo del rayo dentro de la caja, por el metodo de las losas; None si no lo cruza.
    fn losas(&self, i: usize, o: [f64; 3], d: [f64; 3], max: f64) -> Option<(f64, f64)> {
        let n = &self.nodos[i];
        let mut t0 = 0.0;
        let mut t1 = max;
        for k in 0..3 {
            if d[k] == 0.0 {
                if o[k] < n.min[k] || o[k] > n.max[k] {
                    return None;
                }
            } else {
                let inv = 1.0 / d[k];
                let mut a = (n.min[k] - o[k]) * inv;
                let mut b = (n.max[k] - o[k]) * inv;
                if a > b {
                    std::mem::swap(&mut a, &mut b);
                }
                if a > t0 {
                    t0 = a;
                }
                if b < t1 {
                    t1 = b;
                }
                if t0 > t1 {
                    return None;
                }
            }
        }
        Some((t0, t1))
    }

    /// Moller-Trumbore de una cara: los dos lados cuentan; salta solo si el determinante es cero.
    fn golpe(&self, c: usize, o: [f64; 3], d: [f64; 3], max: f64) -> Option<(f64, [f64; 3])> {
        let [a, b, cc] = self.caras[c];
        let e1 = resta(b, a);
        let e2 = resta(cc, a);
        let h = cruz(d, e2);
        let det = punto(e1, h);
        if det == 0.0 {
            return None;
        }
        let s = resta(o, a);
        let inv = 1.0 / det;
        let u = punto(s, h) * inv;
        let q = cruz(s, e1);
        let w = punto(d, q) * inv;
        let t = punto(e2, q) * inv;
        if u >= 0.0 && w >= 0.0 && u + w <= 1.0 && t >= 0.0 && t <= max {
            let nv = cruz(e1, e2);
            let ln = largo(nv);
            Some((t, [nv[0] / ln, nv[1] / ln, nv[2] / ln]))
        } else {
            None
        }
    }

    /// El primer golpe del rayo o + t * d con 0 <= t <= max; conserva el menor t.
    pub fn rayo(&self, o: [f64; 3], d: [f64; 3], max: f64) -> Option<Golpe> {
        let mut mejor: Option<(f64, usize, [f64; 3])> = None;
        let mut pila = vec![0usize];
        while let Some(i) = pila.pop() {
            let (t0, _) = match self.losas(i, o, d, max) {
                Some(x) => x,
                None => continue,
            };
            if let Some((tm, _, _)) = &mejor {
                if t0 > *tm {
                    continue;
                }
            }
            let n = &self.nodos[i];
            if n.i0 < 0 {
                for &c in &self.lista[n.ini..n.fin] {
                    if let Some((t, nv)) = self.golpe(c, o, d, max) {
                        if mejor.as_ref().map_or(true, |(tt, _, _)| t < *tt) {
                            mejor = Some((t, c, nv));
                        }
                    }
                }
            } else {
                pila.push(n.i0 as usize);
                pila.push(n.i1 as usize);
            }
        }
        let (t, cara, normal) = mejor?;
        Some(Golpe { t, cara, normal })
    }

    /// Las vueltas generalizadas de la superficie en p: cerca de 1 dentro y 0 fuera.
    pub fn vueltas(&self, p: [f64; 3]) -> f64 {
        let mut total = 0.0;
        let mut pila = vec![0usize];
        while let Some(i) = pila.pop() {
            let n = &self.nodos[i];
            let s = resta(n.q, p);
            let r = largo(s);
            if r > LEJOS * n.radio {
                total += punto(n.n, s) / (r * r * r);
            } else if n.i0 < 0 {
                for &c in &self.lista[n.ini..n.fin] {
                    total += angulo(self.caras[c], p);
                }
            } else {
                pila.push(n.i0 as usize);
                pila.push(n.i1 as usize);
            }
        }
        total / (4.0 * std::f64::consts::PI)
    }
}