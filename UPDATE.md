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
