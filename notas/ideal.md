# Qué separa el túnel del ideal, y de quién coger cada cosa (27-12-2026)
## Pareto
Peso = lo que importa cada exigencia del ideal × lo que falta × la parte que pone cada problema. **Los pesos son una estimación, no una medida.** Moviéndolos al azar hasta un 50 % (10 000 repartos), los
tres primeros siguen siendo los tres primeros al menos en el 97 % de los casos.

| | Problema | Peso | Suma | Prueba | Arreglo previsto |
|---|---|---|---|---|---|
| 1 | **Capa límite** sin modelo | 40 % | 40 % | 4412 a 16 grados: 2,06 con 60 celdas y 2,10 con 120; el ensayo, cerca de 1,5. A 4 y 8 grados, doblar celdas solo quita 2,5 puntos de 11-14. Cilindro con la ley de pared de las alas: -90 % | Spalart-Allmaras acoplado a la ley de pared |
| 2 | **Solo Python y NVIDIA** | 20 % | 60 % | Warp compila para CUDA; en procesador es inviable | Rust y wgpu |
| 3 | **Detalles menores que una celda** | 16 % | 76 % | Labio del 1 % con 60 celdas: +44 %. Canto romo: hasta 0,085 (límite 0,04). Cilindro de 2 mm: 2,8 frente a 1,0 | Celdas finas solo donde hagan falta, puestas por el programa |
| 4 | **Transición** a turbulento | 7 % | 84 % | NeuralFoil a 4 grados: +9,3 % con transición libre y -3,9 % forzada, 13 puntos | Criterio de transición (Michel ya está en `desprende.py`; e^N, el de XFOIL) |
| 5 | Pocos ensayos | 5 % | 89 % | Casi todo es un perfil a un Reynolds, en 2D | Más casos publicados, y alguno en 3D |
| 6 | Memoria y velocidad | 4 % | 93 % | 152 bytes por celda y unos 650 millones de celdas por segundo | Guardado en el sitio y en 16 bits |
| 7 | Margen de error poco fiable | 3 % | 96 % | Hoy es solo la diferencia entre dos mallas | Calcularlo con los exámenes |
| 8 | Sin ruedas girando ni viento lateral | 2,5 % | 98 % | No existe | Paredes móviles |
| 9 | Mallas que revientan | 1,5 % | 100 % | 2,5 mm con U = 0,1 antes de la regla de la esquina | Detectarlo antes de lanzar |

## Lo mejor de cada programa
Aviso: lo mejor de cada uno no siempre se suma. Parte de la velocidad de FluidX3D viene de no tener ley de pared ni mallas anidadas.

| Programa | Qué hace mejor | Licencia | Qué se puede coger |
|---|---|---|---|
| **fieldcraft** (github.com/tangency-labs/fieldcraft, rama `develop`) | Boltzmann D3Q19 en Rust con wgpu para cualquier gráfica, Spalart-Allmaras, mallas anidadas y muchos tests | MIT o Apache-2.0 | **Código, citándolo** |
| FluidX3D | 55 bytes por celda y 4461 millones de celdas por segundo en una A5000 portátil (su tabla) | Propia: **prohíbe el uso comercial** | Solo los métodos publicados: Esoteric-Pull (doi 10.3390/computation10060092) y el guardado en 16 bits. No leer el código |
| Ponsin y Lozano, *Physics of Fluids* 38, 015169 (arxiv.org/abs/2601.18443) | Boltzmann + Spalart-Allmaras + pared que desliza en malla cartesiana refinada; NACA 0012 y 30P30N de acuerdo con RANS y ensayos | Artículo | El método. Solo se ha leído el resumen; el PDF pesa unos 34 MB. Dicen: 2D y capas cerca del equilibrio, así que **no garantiza el desprendimiento** |
| Los mismos, *Physics of Fluids* 37, 095101 (arxiv.org/abs/2506.03905) | Comparan condiciones de pared: la de rebote con deslizamiento converge bien; la regularizada es delicada | Artículo | Respalda la pared que ya usamos |
| OpenFOAM y SU2 | Sustentación pegada a 1-3 % | GPL-3 y LGPL | Contraste. OpenFOAM está en `../blender-2-0/openfoam` |
| XFOIL y NeuralFoil | Transición y capa límite en milésimas; ve el máximo del 4412 (1,49 a 16 grados) | GPL y MIT | NeuralFoil está en `.venv` |
| Fluidcraft | RANS en Rust y gráfica, muy nuevo | AGPL-3 | Nada de código |

**Lo que tenemos nosotros y no ellos:** ley de pared sobre la superficie exacta (Bouzidi) en formas curvas, con la regla de la esquina de popa y los exámenes con criterio previo. En fieldcraft es justo lo pendiente
(issue 927). Además su cálculo de remolinos con ley de pared está aparcado desde el 26-11-2026: en choques estables el roce sale entre un 51 y un 74 % bajo (`ROADMAP.md`, M12, y `docs/rfc/0003-lbm-les-roadmap.md`).
Ya tienen Spalart-Allmaras en gráfica y su ley de pared en procesador (`crates/lbm/src/sa.rs`, `sa_law.rs`, `sa_layer.rs`; mallas en `refine.rs`; gráfica en `crates/lbm-gpu/src/lbm.wgsl`).

## Sculta
- GPL-3.0; MIT y Apache-2.0 son compatibles. **No acepta código de fuera:** solo propuestas en Issues (`CONTRIBUTING.md`). Los trabajos grandes van en un módulo opcional, sin engordar el núcleo.
- Es Rust puro, sin gráfica y muy pequeño. Un túnel con wgpu tendría que ser ese módulo aparte.
- El 27-12-2026 no había nada público sobre su túnel. Mateo habla con su autor.

## Referencias ya medidas para la transición
NeuralFoil 0.4.6 (`xxxlarge`), NACA 4412, Re = 800 000, transición libre:
| Grados | Transición arriba (cuerda) | Transición abajo | Resistencia | Sustentación |
|---|---|---|---|---|
| 0 | 0,646 | 0,550 | 0,0068 | 0,481 |
| 4 | 0,471 | 1,0 | 0,0077 | 0,917 |
| 8 | 0,164 | 1,0 | 0,0130 | 1,295 |

## Punto débil de las referencias
La sustentación del 4412 se compara con la recta de Abbott y von Doenhoff, 0,105 · (ángulo + 3,9), de ensayos a Reynolds más altos que 800 000. Con un límite del 5 % eso ya pesa. Antes de ajustar nada, buscar un ensayo a
Reynolds parecido y, si lo hay, fijarlo como referencia en un commit previo. Pista de memoria, sin comprobar: Loftin y Smith, NACA TN 1945, perfiles entre 0,7 y 9 millones.
