# Iteración 6 · La ley de pared nueva acierta en las cuentas, pero suspende en el túnel
Cerrada a petición de Mateo (27-12-2026, 21:35), a mitad del punto 1 de «Siguiente».
**Hecho:**
- **Capa límite resuelta fina** (`prototipo/capa_sa.py`): referencia propia, en segundos y sin gráfica. Con la presión de NeuralFoil en el 4412 a 4 grados da su mismo grosor (±1 % de 0,6 a 0,95 de la cuerda).
- **Examen con subida de presión** (`prototipo/subida.py`, D y E, criterio en su propio commit): la gota NACA 0024. Reproduce el fallo del 4412, así que ya se puede depurar sin tocar el 4412.
- **Ley de pared con el esfuerzo medido** (`ley_medida.py`, opción `medida` 1). En las cuentas quita la mayor parte del error; sumar solo la subida de presión, que era lo previsto, lo empeoraba. En el túnel **suspende D y E**: baja el roce solo un 3-6 %. La placa sigue aprobando. La receta sigue con la ley de siempre.
- **4412 con la receta de hoy**, cuatro posiciones: sustentación 0,046, 0,497, 0,944 y 1,359 a -4, 0, 4 y 8 grados; resistencia 0,0075, 0,0059, 0,0062 y 0,0087. Frente al ensayo solo aprueba la sustentación a -4.
- Rust: `rust/malla` y `rust/nota`, de Qwen4, con sus tests en verde; corregido un desborde con archivos rotos.
- Los tests del prototipo pasan (104).
**Pendiente o con fallos:**
- Segunda causa del exceso de roce, sin identificar: la velocidad que llega al punto de referencia ya es demasiado alta (final de `notas/capa-limite.md`).
- **Cilindro: 0,370 de 1,2.** El criterio de Owen y Klanfer (`RE_BURBUJA`) no ha cambiado nada; causa sin comprobar.
- `rust/arbol` (geometría de la malla en Rust) sin entregar: Qwen4 llevaba 8 minutos cuando se paró para cerrar. Encargo y tests listos y comprobados con una versión de fuerza bruta (menos el de velocidad). Para repetirlo, añadir `"rust/arbol"` a `members` en `Cargo.toml` y lanzar `python herramientas/turno.py qwen encargos/arbol.md`. Hasta entonces, `test_arbol.py` falla.
**Siguiente:**
1. `python herramientas/turno.py sim python prototipo/subida.py --medida 1 --perfil 1`: velocidad y turbulencia a cada altura frente a la referencia. La opción está escrita y sin estrenar: quedó en la cola y no llegó a empezar.
2. Con eso, arreglar la segunda causa y repetir `subida.py` y `placa.py --medida 1` (`--gira 0` y `15`). Solo si aprueban las dos, `medida=1` en `receta.py`.
3. Cilindro: mirar la capa celda a celda antes de tocar nada. Después, 4412 completo, máximo, esfera, gota y efecto suelo.
**Preguntas para el usuario:**
- Tu checkpoint del 4412 (`BASE.md`) usa 0,87 y 1,24 a 4 y 8 grados, que son de un perfil con el canto de salida abierto y todo turbulento. Con nuestra pieza, que acaba en filo, y la transición donde toca, un simulador correcto da 0,05, 0,45, 0,91 y 1,23.
  Mientras no digas otra cosa, pongo la etiqueta solo si cumple estos, y publico los dos.

# Iteración 5 · La transición ya no salta por el ruido de la malla
**Hecho:**
- **Encontrados y arreglados cinco fallos de la capa fina** (`notas/capa-limite.md`): leía la velocidad de cada instante, dentro de la capa y a distancias distintas; las ecuaciones obedecían al ruido; y la pared frenaba el aire de más. Ahora lee la presión media a distancia fija (`prototipo/borde.py`) y resuelve las dos ecuaciones de XFOIL 6.9 (`cierres.py`).
- **Las ecuaciones, solas, ya aciertan:** con la velocidad de NeuralFoil saltan a menos de 0,05 de la cuerda de donde salta él, en las dos caras y a 0, 4 y 8 grados (`prototipo/cierre_neuralfoil.py`, segundos).
- **Una sola receta**, en `prototipo/receta.py`: la leen `examen.py`, `placa.py`, `capa_perfil.py` y `cilindro.py` con `--ley 4`.
- Placa plana con la capa fina: A, B y C aprueban (medida antes de las ecuaciones nuevas, que no usa: es toda turbulenta). Los tests de la capa laminar usan ahora soluciones exactas; el de Howarth, con margen del 5 %, porque los cierres de XFOIL se van un 3 %.
- Dos encargos en Rust, con sus tests: `encargos/malla.md` (leer GLB y STL) y `encargos/nota_rust.md` (la nota del examen).
- **4412 a 0 grados con las ecuaciones nuevas, una posición:** salto en 0,60 (NeuralFoil, 0,65), sustentación 0,463 y resistencia 0,0070 (NeuralFoil, 0,452 y 0,0067; antes, 0,0099). Esfera: 1,116, aprueba igual que antes.
- **4412, cuatro posiciones, con los cierres anteriores** (`resultados/4412-cierres87-240.txt`): sustentación 0,034, 0,489, 0,947 y 1,349; resistencia 0,0083, 0,0099, 0,0087 y 0,0135. La sustentación solo aprueba a -4 grados; la resistencia aprueba a 4 y 8 y suspende a 0 (+24 %).
**Pendiente o con fallos:**
- **Sobra sustentación, y más cuanto más ángulo** (+10 % sobre NeuralFoil a 8 grados). Causa probable, con cuentas: la ley de pared no cuenta la subida de presión y cerca del borde de salida da de 2 a 5 veces más roce del debido (final de `notas/capa-limite.md`).
- **El cilindro suspende: 0,31 de 1,2** (`resultados/cilindro-receta.txt`). Se despega en laminar, pero el modelo lo vuelve a pegar como si fuera la burbuja de un ala. Idea: criterio de Owen y Klanfer (final de `notas/capa-limite.md`).
- Lanzado con las ecuaciones nuevas y sin leer aún: `resultados/4412-receta-240.txt` y `.tmp/qwen.txt` (los dos encargos). Si faltan o están vacíos, repetirlos.
- `test_malla.py` y `test_nota_rust.py` fallan hasta que Qwen4 entregue su código. Los demás pasan.
**Siguiente:**
1. Leer esas medidas. Órdenes: `python herramientas/turno.py sim python prototipo/examen.py 4412 -4 0 4 8 --ley 4 --plano 1 --banda 20 --niveles 6 --celdas 240 --desfases 4` (8 minutos, de fondo).
2. Ley de pared con subida de presión (`prototipo/sa.py`, `pared.py`, `reparte.py`; cálculo de partida, `ley_presion.py`). Fijar antes, en un commit, un caso con subida de presión y resultado conocido.
   Luego, el despegue sin vuelta del cilindro (`cierres.py`, `paso_capa`).
3. Placa plana, 4412 completo, máximo, cilindro, esfera, gota y efecto suelo (`suelo.py --ley 4`), todo con `receta.py`.
**Preguntas para el usuario:**
- Tu checkpoint del 4412 (`BASE.md`) usa 0,87 y 1,24 a 4 y 8 grados, que son de un perfil con el canto de salida abierto y todo turbulento. Con nuestra pieza, que acaba en filo, y la transición donde toca, un simulador correcto da 0,05, 0,45, 0,91 y 1,23.
  Mientras no digas otra cosa, pongo la etiqueta solo si cumple estos, y publico los dos.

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

