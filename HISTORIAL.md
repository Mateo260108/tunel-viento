# Iteración 2 · Spalart-Allmaras y pared nueva en el prototipo, examinados en una placa plana
**Hecho:**
- **Ley 4** en `prototipo/lbm.py`: turbulencia de Spalart-Allmaras, pared con perfil recto bajo un punto de referencia (Tamaki 2017), rebote de Yu y colisión híbrida. Diseño, criterio y lo descartado, en `notas/capa-limite.md`.
- **Malla por bandas** (`banda=N, niveles=m` en `Anidado`): las celdas finas las pone el programa por distancia a la pieza. **Modo plano** (`--plano 1`): mismo resultado que con 8 celdas de ancho; 120 celdas por cuerda, de 17 a 7 s.
- Placa plana: el roce queda a un 2 % de los ensayos, recta y girada (límite 10 %).
- Encontrado por qué reventaban las mallas: con la superficie justo a media celda, el rebote de Bouzidi se amplifica solo (`prototipo/estable.py`).
- Corregido un fallo antiguo en los bordes periódicos: el 4412 a 4 grados pasa de 0,933 a 0,956. Los perfiles publicados del prototipo lo llevan dentro.
- Qwen4: `sa.py` y `banco/capa.py`, bien; `sa_transporte.py`, 9 de 10 tests, y tenía además mal el torbellino, que mis tests no veían. Corregido, con test nuevo.
**Pendiente o con fallos:**
- **B suspende con la placa girada** (-27 % a 15 grados; límite 15).
- `test_bandas.py::test_la_banda_da_lo_mismo_que_la_caja` **falla**: 1,861 con bandas y 1,811 con caja (2,8 %, límite 2). Sin aclarar si es resolución (la caja tiene más zona media) o el acople. Repetirlo en la gráfica con bandas de 16 y 24.
- El 4412 aún no se ha medido con la ley 4. Las leyes 0 y 3 no se han vuelto a examinar tras tocar `lbm.py`.
**Siguiente** (la gráfica siempre ocupada: mientras Qwen4 escribe, diseñar; mientras se diseña, simular):
1. Encargo a Qwen4: test en el procesador de una pared inclinada con perfil recto exacto y viscosidad constante. Un paso tiene que dejarlo igual, y la fuerza en la pieza tiene que ser la viscosidad por la pendiente. Separa si falla el rebote o la cuenta de la fuerza. Archivos: `paso` en `lbm.py`, líneas de la ley 4.
2. En la gráfica, a la vez que se diseña: `python herramientas/turno.py sim python prototipo/placa.py --dx 1 --niveles 6 --gira 15 --t 2.5`, y las bandas de 16 y 24 del cilindro.
3. Con B aprobado: `examen.py` con `--ley 4 --plano 1 --cs 0` y bandas (hay que pasarle `banda` y `niveles`), 240 celdas, a -4, 0, 4 y 8 grados.
**Preguntas para el usuario:**
- He vuelto a leer la figura del ensayo del 4412 y está bien leída: 0,74 a 4 grados y 1,01 a 8. Pero NeuralFoil, incluso con todo el aire turbulento, da 0,87 y 1,24. **Un simulador que funcione bien se quedará cerca de +17 y +23 %, y el límite es ±5 %.**
  Seguiré sin ajustar nada para acercarme y publicaré los dos números. Si prefieres otra referencia para 4 y 8 grados, dilo.

# Iteración 1 · Referencias y límites fijados
**Hecho:**
- Encontrado el ensayo del 4412 a su Reynolds: NACA TN 1945 (Re = 0,7 y 1,0 millones). Leídas sustentación, máximo y resistencia. Tabla, dudas y porqués en `notas/criterios.md`.
- Los 26 casos de la ficha, con su límite, en `banco/criterios.py`; `banco/nota.py` los corrige.
- **Cambia el tamaño del problema:** contra este ensayo, el prototipo falla por +27 % a 4 grados y +37 % a 8, no por +14 y +11 %.
- Leídos para el diseño: fieldcraft (`sa.rs`, `sa_law.rs`) y Ponsin y Lozano 2025 (arXiv 2506.03905), con la pared que desliza deducida de la tensión.
**Siguiente:**
1. `notas/capa-limite.md`: el diseño de Spalart-Allmaras con esa pared. Archivos: `prototipo/lbm.py` (`paso`, `enlaces`), `prototipo/anidado.py`, `notas/prototipo/tunel.md` («Lo aprendido»).
2. Encargos a Qwen4 con sus tests en el procesador: fuentes del modelo, transporte, ley de pared, distancia a la pared.
**Preguntas para el usuario:**
- La sustentación se compara ahora con un ensayo a Re = 800 000, donde el 4412 sustenta un 11 % menos a 4 grados y un 19 % menos a 8 que en la recta de Abbott que se usaba. Es la regla que estaba escrita y se mantiene, pero hace más difícil el punto 1:
  XFOIL y NeuralFoil también suspenderían contra él. Si prefieres otra referencia, dilo.

