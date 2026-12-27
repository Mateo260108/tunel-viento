# Iteración 4 · Por qué el 4412 tenía el doble de resistencia: tres causas
**Hecho:**
- **4412 con la ley 4, cuatro posiciones** (240 celdas, antes de los arreglos): 0,000, 0,442, 0,872 y 1,282 a -4, 0, 4 y 8 grados; resistencia 0,017, 0,0165, 0,020 y 0,028 (`resultados/4412-ley4-240.txt`; el diagnóstico, en `4412-diagnostico.txt`). Aprueba -4; 0, 4 y 8 suspenden (+0,07, +18 % y +27 %).
- Diagnóstico nuevo, `prototipo/capa_perfil.py`: separa presión y roce, compara la capa límite punto a punto con NeuralFoil y lee la resistencia en la estela. Encontradas las tres causas (`notas/capa-limite.md`):
  1. La capa nace gorda en el morro: la pared no representa nada más fino que 1,6 celdas. **Arreglado con la capa fina** para el aire todo turbulento.
  2. `amort` frena el aire liso. Arreglado: `--amort 0 --hibf 0.3`.
  3. El torbellino de arranque y los bordes. Arreglado con el campo lejano, ya en `examen.py` para perfiles planos con bandas (`--lejano 0` lo apaga).
- **La referencia de NeuralFoil estaba mal elegida:** 0,87 y 1,24 eran con el canto de salida abierto. Con nuestra pieza, que acaba en filo, es 0,80 y 1,13 (OpenFOAM: 0,82 y 1,15). Tabla: `resultados/neuralfoil-pieza.txt`.
- **Resistencia a 4 grados, una posición: de 0,0202 a 0,0148** con todo turbulento (NeuralFoil, 0,0137); sustentación 0,877. En x/c = 0,95 el grosor es 6,27 (NeuralFoil, 6,28).
- Capa fina: `cierres.py`, `fina.py` y `reparte.py` (de Qwen4; en `fina.py` y `cascada.py` corregí unas líneas), en `lbm.py`, apagada por defecto (`--fina 1`). Todos los tests pasan; la esfera (1,116) y el 4412 con la ley 3 (0,956) salen idénticos a antes.
**Pendiente o con fallos:**
- **La transición salta demasiado pronto:** con `--ncrit 9 --chi 0.02`, resistencia 0,0136 (NeuralFoil, 0,0077) y roce ya turbulento en x/c = 0,29. Sospecha: la velocidad cambia a saltos de celda a celda, lambda baja de -0,09 y la capa se da por despegada.
- En la tabla de `capa_perfil.py`, theta por debajo de 0,65 no es fiable: supone la ley de pared hasta 1,5 celdas. Con la capa fina hay que leerla de `T.fino.E`.
- Los valores por defecto de `amort` y `hibf` siguen siendo los viejos (0,01 y 0,02): cambiarlos cuando la placa plana (A, B y C) vuelva a aprobar con los nuevos.
- Aire ideal: aún falta un 5 % de sustentación con 240 celdas (0,948 de 0,998). Mirar el borde de salida, que en las últimas celdas es más fino que una.
**Siguiente:**
1. Imprimir en `capa_perfil.py` el estado de la capa a lo largo de la pared (`T.fino.E`: theta, H, n, turbulenta) y ver dónde y por qué salta la transición. Orden: `python herramientas/turno.py sim python prototipo/capa_perfil.py curvado 4 --celdas 240 --amort 0 --hibf 0.3 --fina 1 --ncrit 9 --chi 0.02 --xtr 1.0`.
2. Arreglarla (suavizar el cambio de velocidad, medir lambda en un tramo más largo) y comparar con 0,65, 0,47 y 0,19 a 0, 4 y 8 grados.
3. Placa plana con la receta nueva; luego 4412 a todos los ángulos con cuatro posiciones, el máximo, el cilindro a Re 22 000 y la esfera, todo con lo mismo.
4. `cascada.py` (pasar el aire de una malla gruesa a una fina) es para las piezas 3D; aún no se usa.
**Preguntas para el usuario:**
- La sustentación del 4412 a 4 y 8 grados (0,74 y 1,01 del ensayo, ±5 %) parece inalcanzable para un modelo correcto, aunque por menos de lo que dije: con nuestra pieza, NeuralFoil turbulento y OpenFOAM se quedan a un +8-11 y un +12-14 %, no a +17 y +23.
  No ajusto nada para acercarme. Si prefieres otra referencia para esos dos ángulos, dilo.

# Iteración 3 · La pared inclinada ya no se traga aire: la placa plana aprueba entera
**Hecho:**
- Encontrado por qué B suspendía con la placa girada (-27 %): el deslizamiento variaba de celda a celda al compás de la escalera de la malla y la pared se tragaba aire. Arreglado con `prototipo/pared.py` (Qwen4, a la primera) y la corrección de
  masa con su impulso. **A, B y C aprueban** con 0, 15 y 30 grados y celdas de 2 mm, y con 0 y 15 y 1 mm. Tabla y explicación en `notas/capa-limite.md`.
- **Primera medida del 4412 con la ley 4:** 0,833 a 4 grados (240 celdas, una posición, 11 s). El prototipo daba 0,92; NeuralFoil todo turbulento, 0,87; el ensayo, 0,74. Resistencia 0,022, alta.
- Aclarado `test_bandas`: el acople está bien; fallaba por `amort`. Corregido el test (sin `amort`): pasa.
- Leyes 0 y 3, examinadas otra vez: esfera 1,116 y 4412 0,956, idénticas a antes. Los tests pasan.
- fieldcraft estudiado por su documentación: núcleo propio (`notas/rust.md`).
- `examen.py` acepta `--banda` y compara el 4412 con su ensayo, no con la recta de Abbott.
**Pendiente o con fallos:**
- El 4412 no estaba asentado del todo (0,827 y 0,840 en las dos mitades) y es una sola posición.
- La placa a 30 grados aún pierde 0,23 de aire.
**Siguiente:**
1. 4412 a -4, 0, 4 y 8 con cuatro posiciones: `python herramientas/turno.py sim python prototipo/examen.py 4412 -4 0 4 8 --celdas 240 --ley 4 --plano 1 --banda 20 --niveles 6 --desfases 4 --t 15 --medio 5`. También con 120 y 480 celdas, para ver si converge.
2. Resistencia alta: comprobar si es `amort` en la estela, la esquina de popa (`popa`) o la presión en el morro.
3. 12, 14, 16 y 18 grados (máximo entre 1,35 y 1,65), y el cilindro a Re 22 000 con la misma receta.
**Preguntas para el usuario:**
- He vuelto a leer la figura del ensayo del 4412 y está bien leída: 0,74 a 4 grados y 1,01 a 8. Pero NeuralFoil, incluso con todo el aire turbulento, da 0,87 y 1,24. **Un simulador que funcione bien se quedará cerca de +17 y +23 %, y el límite es ±5 %.**
  Seguiré sin ajustar nada para acercarme y publicaré los dos números. Si prefieres otra referencia para 4 y 8 grados, dilo.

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

