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
