# Iteración 0 · Proyecto creado
**Hecho:**
- Prototipo copiado de `blender-2-0` y comprobado aquí: esfera +2,2 %, 4412 a 4 grados +12,4 % en una posición de malla, como allí.
- `herramientas/turno.py` para que Qwen4 y el simulador se turnen (4 tests).
- Diagnóstico y fuentes en `notas/ideal.md`. Referencias de transición con NeuralFoil, ya medidas.
**Pendiente de antes:** dos casos de 240 celdas en `resultados/finura.txt`. Sirven para saber cuánto error se va afinando: unos minutos con el portátil enchufado.
**Pista sobre OpenFOAM** (`resultados/openfoam-*.txt`): con 1/128 suspende en la gota (-0,044) y en los labios. En el diagnóstico, dos niveles más de celdas donde la pared se curva (`curva`) dejan la gota en 0,0001 y asientan el 4412 a -4
grados. Falta repetir el examen entero con eso. Solo interesa como contraste: no gastar más de una iteración.
**Siguiente:**
1. Buscar un ensayo del 4412 a Reynolds cercano a 800 000 (`notas/ideal.md`, «Punto débil») y fijar en un commit las referencias y límites de los cuatro puntos de la ficha.
2. Leer cómo acoplan Spalart-Allmaras a la pared Ponsin y Lozano, y fieldcraft en `sa.rs` y `sa_law.rs`. Escribir en `notas/capa-limite.md` el diseño: qué se guarda por celda, qué hace la pared y qué cambia en `paso`.
3. Partirlo en encargos para Qwen4 con sus tests: fuente y destrucción del modelo, transporte, ley de pared, distancia a la pared. Casos de control en el procesador, con solución conocida.
**Preguntas para el usuario:** ninguna nueva. La descarga de Rust ya se le ha preguntado.
