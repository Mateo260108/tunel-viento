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
