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
