# Cuarto examen: cómo acaba la pieza por detrás
**Por qué.** La regla de la esquina viva de popa (`notas/pared.md`) baja el alerón solo de 1553 a 1374 N con la misma malla de 3,5 mm, porque casi todas sus piezas acaban en canto romo. Hasta ahora solo la respalda la simetría de la lección 10: el primer examen usa perfiles acabados en filo, que no la tocan. Hace falta un caso independiente, con ensayo publicado, que diga si con la regla la sustentación es más de fiar o menos.
**Ensayo de referencia.** Storms y Jang, «Lift Enhancement of an Airfoil Using a Gurney Flap and Vortex Generators», *Journal of Aircraft* 31(3), 1994 (zenodo.org/records/1235955): NACA 4412 con labio Gurney, Reynolds 2 millones, túnel de la NASA Ames. Aumento de sustentación sobre el perfil limpio, leído en la figura 7 ampliada (±0,01) y comprobado con la figura 15:
| Labio | 1° | 5° | 9° |
|---|---|---|---|
| 1 % de la cuerda | 0,340 | 0,383 | 0,391 |
| 2 % de la cuerda | 0,482 | 0,545 | 0,565 |

Ojo: el eje de la figura 15 es el aumento **relativo**, a 9°. El ensayo no corrige el efecto de las paredes (perfil de 0,91 m en un túnel de 2,13 m), y el cálculo de los propios autores sin paredes da un 18 % menos con el labio del 1 % y un 10 % menos con el del 2 %.
## Criterio, fijado el 25-12-2026 antes de la primera ejecución
Piezas de `modelos/examen-canto.sculta` (todas de Sculta): `filo`, `romo` (el canto del 0,25 % de la fórmula original, que es el de las alas ensayadas), `gurney_1` y `gurney_2` (labio de 0,5 % de grosor). A 1, 5 y 9 grados, U = 0,1, Reynolds 800 000, cuatro posiciones de la malla, 120 celdas por cuerda (como el plano principal) y 60 (como las aletas). Cada tanda, con la regla puesta y quitada. `tunel/canto.py`.
- **A, labio:** el aumento medio de los tres ángulos se aleja del ensayo un 25 % como mucho, con cada labio.
- **B, canto romo:** en ningún ángulo cambia la sustentación más de 0,04 respecto al filo (el margen de la malla). Los ensayos del primer examen se hicieron con ese canto, así que las dos formas tienen que dar lo mismo.
## Qué se hace según salga, decidido antes
- La regla aprueba A y B con 120 y 60 celdas: se publica el alerón con ella, según `notas/pared.md`.
- La regla suspende algo que sin ella aprueba: el alerón se publica como horquilla entre las dos medidas de 3,5 mm, con la regla y sin ella, y se dice por qué. La lección 10 la conserva, porque sin ella sale un empuje imposible.
- Suspenden las dos: horquilla también, con el fallo escrito al lado.
- Aprueban las dos: se publica con la regla, y la diferencia entre las dos se da como margen.
- Las constantes de la regla (celda y media, 25 y 30 grados) **no se ajustan** con este examen.
## Resultado (25-12-2026): suspenden las dos
`tunel/canto.txt` y `tunel/canto.py tabla`.
| Prueba | Límite | 120 celdas, con regla | 120, sin regla | 60, con regla | 60, sin regla |
|---|---|---|---|---|---|
| A, labio del 1 % | ±25 % | -11 % ✔ | **-62 %** ✘ | **+44 %** ✘ | -22 % ✔ |
| A, labio del 2 % | ±25 % | -2 % ✔ | -23 % ✔ | -7 % ✔ | **-33 %** ✘ |
| B, canto romo: el peor de los tres ángulos | 0,04 | **0,085** ✘ | **0,075** ✘ | **0,085** ✘ | 0,026 ✔ |

- Con celdas pequeñas para el labio (120), la regla acierta y sin ella el túnel se queda muy corto. Con 60 celdas es al revés en el labio pequeño. Ninguna versión aprueba las dos finuras.
- **La causa de fondo no es la regla, sino la malla:** el canto mide menos de una celda. Con el labio del 1 %, la sustentación a 1 grado va de 0,75 a 1,83 según dónde caiga la malla; en el filo solo se mueve 0,03. Por eso aquí la media de cuatro posiciones tampoco es de fiar.
- **Consecuencia, la que estaba escrita:** el alerón se publica como horquilla entre las dos medidas de 3,5 mm, con la regla y sin ella: de **1374 a 1553 N** el alerón solo. La de 2,5 mm con la regla (1498 N) cae dentro. La lección 10 conserva la regla.
- No se toca ninguna constante. A raíz de esto Mateo ha pedido probar OpenFOAM: `notas/openfoam.md`.
