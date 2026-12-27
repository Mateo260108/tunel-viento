# Criterios del examen, fijados el 27-12-2026 antes de medir
Los números viven en `banco/criterios.py`; `banco/nota.py` los corrige. Aquí, de dónde salen. Los límites son los de la ficha.
## El 4412 a Re = 800 000: NACA TN 1945
Loftin y Smith, 1949 (ntrs.nasa.gov/citations/19930082618), figura 12, perfil liso. Es el mismo túnel que el de Abbott y von Doenhoff (Langley, baja turbulencia, 2D, corregido de paredes), pero a Re = 0,7 y 1,0 millones.
Leído en pantalla a 400-500 % sobre su cuadrícula (casillas de 0,02 y 0,4 grados): sustentación ±0,01, resistencia ±0,0003. Entre los dos Reynolds se interpola con el logaritmo.
| Grados | Sust. a 0,7 M | Sust. a 1,0 M | **A 0,8 M** | Resist. 0,7 M | Resist. 1,0 M | **A 0,8 M** |
|---|---|---|---|---|---|---|
| -4 | 0,02 | 0,00 | **0,01** | | | |
| 0 | 0,36 | 0,39 | **0,37** | 0,0082 | 0,0077 | **0,0080** |
| 4 | 0,73 | 0,76 | **0,74** | 0,0086 | 0,0079 | **0,0084** |
| 8 | 0,99 | 1,05 | **1,01** | 0,0136 | 0,0124 | **0,0132** |
| Máximo | 1,38 a 15,2 | 1,39 a 14,0 | (la ficha: de 1,35 a 1,65, de 12 a 18) | | | |

**Por qué se cambia de referencia.** `notas/ideal.md` lo dejó escrito antes de conocer los números: si hay un ensayo a Reynolds parecido, ese es la referencia. La recta de Abbott, 0,105 · (ángulo + 3,9), es de Re = 3 a 9 millones. A 800 000 la
pendiente real es de 0,09, y la diferencia no es pequeña: Abbott da 0,83 y 1,25 a 4 y 8 grados. **El cambio nos perjudica:** a 4 grados el prototipo pasa de +13,7 a +27 % de error.
**¿Es de fiar?** Un segundo ensayo, de otro túnel, coincide en la pendiente y en el máximo: Ostowari y Naik (SERI/STR-217-2559, 1985, figura A.9), Re = 0,75 millones, 2D, pendiente 0,09 y máximo 1,35 a 17 grados. No coincide en el cero: el suyo
cae en unos -2,3 grados y el resto de ensayos y la teoría dan unos -4, así que huele a ángulo mal puesto y no se usa como referencia. El propio TN 1945 avisa de algo de dispersión por debajo de 3 millones.
**Lo que puede chocar.** NeuralFoil, que da la referencia de transición porque lo pide la ficha, saca 0,917 y 1,295 a 4 y 8 grados: un 24 y un 28 % más que el ensayo. Un simulador que copie a XFOIL suspenderá en sustentación. Se publica
siempre la comparación con los tres (`INFORMATIVO`), pero la nota sale solo del TN 1945.
## Máximo de sustentación
Ángulos 10, 12, 14, 16, 18 y 20, media de cuatro posiciones en cada uno. El máximo es el mayor de los seis, y su ángulo, el de ese caso.
## El resto
- Cilindro a Re = 22 000, 10 celdas por diámetro: 1,2 ± 15 % (`notas/prototipo/tunel.md`). Esfera a Re = 100: 1,092 (Schiller y Naumann). Gota 0024: cero por simetría.
- Efecto suelo a 0,8 y 0,42 cuerdas: el cociente medido entre el ideal, que es 1,191 y 1,476 (`prototipo/suelo.py`).
- Labio Gurney: Storms y Jang, media de los aumentos a 1, 5 y 9 grados: 0,371 con el del 1 % y 0,531 con el del 2 % (`notas/prototipo/canto.md`). Ese ensayo es a Re = 2 millones.
- Transición arriba: NeuralFoil 0.4.6 (`notas/ideal.md`), ±0,10 de la cuerda.
- Prueba final: Ladson, NACA 0012 a Re = 6 millones y 10 grados. No se mide hasta tener la receta congelada.
