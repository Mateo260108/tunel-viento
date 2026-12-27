# La esquina viva de popa: el empuje lateral falso y las mallas que reventaban
**Síntoma.** La lección 10 (ala entre dos placas) es simétrica y le salían 15 N de lado con celdas de 2,35 mm y -4,9 con 1,68. Con U = 0,1 la malla de 2,35 reventaba.
**Causa (25-12-2026).** En el canto de atrás de una de las placas (4 mm de grosor, redondeo de 1,5, menos de una celda) el aire iba a 3,3 veces el viento, con una presión de -12,8. La pared que desliza deja que el aire dé la vuelta a una esquina viva; el aire real se despega ahí. Al dar la vuelta, la placa sustenta como un ala: presión de -0,35 por fuera en una y de -0,01 en la otra. Qué placa lo hace depende de dónde cae la malla.
**Prueba.** Impidiendo que el aire deslice en esas 394 celdas, y nada más: de lado, de 18,0 a -0,6 N; freno, de 6,2 a 2,8; y con la pared de siempre ya no revienta a U = 0,1.
**Arreglo** (`enlaces` en `lbm.py`, `popa=1`; `popa=0` lo apaga). Una celda de pared deja de deslizar si a menos de celda y media, viento abajo, la pieza se acaba en una cara que mira hacia atrás (más de 30 grados) y la pared gira más de 25. No afecta a los filos (perfiles NACA), a las curvas suaves ni a la ley 0 (bicicleta, tornillo). El examen no podía verlo: sus perfiles acaban en filo.
## Pista falsa, para no repetirla
La primera explicación fue otra: que la pared deslizante se amplifica sola si es plana y paralela a la malla. El cálculo lineal lo dice (hasta 1,036 por paso) y reflejar el aire a su distancia exacta lo corrige sobre el papel, pero en la simulación el empuje siguió en 18 N, y la gota del examen pasó de 0,019 a 0,028 (límite 0,02). Retirado; el código está en el commit 5f4a637 y en su historial.
También: con U = 0,07 el fallo se disimulaba. `pieza.py` repetía solo la malla que reventaba, así que comparaba dos velocidades de red. Ahora repite las dos y lo avisa.
## Criterio
Fijado antes de medir (commit 5f4a637), cuando el candidato era el reflejo. No se ha tocado al cambiar de candidato. La malla de 2,35 mm sirvió para encontrar la regla: no es una prueba independiente. Con U = 0,1:
1. **Lección 10**, celdas de 3,36, 2,35 y 1,68 mm: no se descontrola, y el empuje lateral no llega al 3 % de la carga.
2. **Primer examen** completo (`examen.sh`): todo lo que aprobaba sigue aprobando, y ningún ángulo del 4412 se aleja del ensayo más de 0,02 respecto a lo publicado.
3. **Efecto suelo** (`suelo.py`): sigue a menos del 10 % del ideal con huecos de 0,8 y 0,42.
4. Si se adopta, se repiten y se vuelven a publicar el alerón y las piezas que usan la ley 3.
## Resultado
**Punto 1, lección 10: aprobado.**
| Celda | Posición | Freno N | De lado N | Carga N | De lado / carga |
|---|---|---|---|---|---|
| 3,36 mm | 0 | 2,91 | -0,52 | 30,9 | 1,7 % |
| 3,36 mm | +0,5 celdas | 3,06 | -0,67 | 31,2 | 2,1 % |
| 2,35 mm (con esta se encontró la regla) | 0 | 3,58 | -0,10 | 32,7 | 0,3 % |
| 1,68 mm | 0 | 3,30 | 0,61 | 30,7 | 2,0 % |

El freno, que iba de 7,9 a 3,3 N entre mallas, queda entre 2,9 y 3,6.
**Puntos 2 y 3, examen y efecto suelo: aprobados.** Todos los números salen iguales a los publicados (`tunel/examen.txt`, `tunel/suelo.txt`). No es un mérito de la regla: esos perfiles acaban en filo y no la usan. Garantiza que no estropea nada, no que acierte en cantos romos; eso solo lo respalda la simetría de la lección 10.
**Se adopta** (25-12-2026).
## Alerón con la esquina corregida: condiciones, fijadas antes de medir
Solo si los puntos 2 y 3 aprueban. U = 0,1, 1,5 pasadas antes y 1 midiendo, primero 3,5 mm y luego 2,5, que antes reventaba con esta velocidad.
- Si la de 2,5 termina y la carga total difiere un 10 % o menos de la de 3,5, se publica la de 2,5, con la diferencia escrita al lado. Si difiere más, se publica la horquilla. Si revienta, se publica solo la de 3,5, como hasta ahora.
- No se toca nada más: ni las constantes, ni la regla de la esquina, ni la forma del alerón.
### Medido el 25-12-2026
| N a 180 km/h, U = 0,1 | 3,5 mm sin la regla | 3,5 mm | 2,5 mm |
|---|---|---|---|
| Carga total | 1727 | 1550 | **1679** (+8,3 %, límite 10 %) ✔ |
| Carga del alerón solo | 1553 | 1374 | 1498 (+9,0 %) |
| Freno del alerón solo | 321 | 328 | 330 |

- La malla de 2,5 mm, que sin la regla reventaba entre los pasos 472 y 482, termina entera: 3250 pasos gruesos en 24 minutos.
- La regla quita un 10 % de carga con 3,5 mm, repartido por todos los elementos (de -7 a -19 %), porque casi todos acaban en un canto de 1 mm (`corte.py`: 0,5-1 % de su cuerda). Como actúa a celda y media del canto, pesa más cuanto más gruesa es la malla: explica buena parte de ese +8,3 %.
- Si esa carga que quita era falsa o no, lo dice el cuarto examen: `notas/canto.md`.
