# Capa límite: diseño y criterio (fijado el 27-12-2026, antes de medir)
**Problema.** Con 120 celdas por cuerda, la capa límite del 4412 mide menos de una celda en la mitad delantera y unas 3 en el borde de salida. Sin modelo de turbulencia que la engorde y la despegue, el túnel da casi el flujo ideal.
## Receta (ley 4)
1. **Turbulencia: Spalart-Allmaras** (Allmaras, Johnson y Spalart 2012, ICCFD7-1902, sin ft2), en diferencias finitas sobre las mismas celdas. Se guarda chi = ν̃/ν, que vale lo mismo en todos los niveles de malla. Aire de entrada: chi = 3, el valor
   habitual para «todo turbulento». La difusión es implícita en la diagonal, porque en una estela despegada ν̃ pasa del límite explícito. Sustituye a Smagorinsky, que frenaba también el aire sin torbellino.
2. **Pared** (Tamaki, Harada e Imamura, AIAA J. 2017): se lee el aire en un punto a 1,6 celdas de la pared, y con la ley de pared exacta del modelo sale el roce. Por debajo del punto, la velocidad es una recta y la viscosidad turbulenta,
   constante (la medida en el punto), con ese mismo esfuerzo. La pared es un rebote que desliza a la velocidad que marca la recta. En el transporte, el torbellino bajo el punto se corrige al de la ley logarítmica.
3. **Malla por bandas:** cada nivel cubre las celdas a menos de N celdas suyas de la superficie, en vez de una caja. La pone el programa solo. Permite 240 o 480 celdas por cuerda con poco coste.
4. **Plano:** los perfiles se examinan con una celda de ancho. Comprobado: 0,9561 con 8 celdas y con 1.
Después, si hace falta: transición con las ecuaciones integrales de la capa límite laminar resueltas sobre las celdas de pared (punto 4 de la ficha).
**Segunda alternativa**, si la 1 no sale: capa límite integral sobre las celdas de pared, que devuelve su grosor al túnel como un soplado (lo que hace XFOIL).
## Examen propio de la pared: placa plana
Se ajusta y se depura aquí, **no con el 4412**. Placa de 1000 mm y Re = 2 millones, con el viento alineado con la malla y girado 15 grados (placa y viento juntos), celdas de 2 y de 1 mm.
- **A.** El roce en x = 0,6 y 0,8 queda a ±10 % de Kármán-Schoenherr para el Re_θ medido ahí: Cf = 1 / (17,08 lg² + 25,11 lg + 6,012), con lg = log10(Re_θ). Es la referencia de NASA TMR para este modelo.
- **B.** El balance de cantidad de movimiento cierra: entre x = 0,4 y 0,8, lo que crece θ es la integral de Cf/2, a ±15 %.
- **C.** Girar la malla cambia el roce un 10 % como mucho.
### Lo aprendido con la placa (no repetirlo)
- **En esta red el roce es la resta de cantidades unas cien veces mayores.** Con tan poca viscosidad, el esfuerzo que guarda cada celda se anula casi entero entre un paso y el siguiente. Cualquier rebote que no sea exacto para un perfil recto
  mete un error del tamaño del roce. Por eso en la ley 3 la pieza recibe la mitad del roce que manda su propia ley de pared: medido en la placa.
- **Probado y descartado:** descontar ese esfuerzo como fuerza, reflejarlo como en un espejo o descontar su media en el tiempo y a lo largo de la pared. Bien con la pared alineada; con la inclinada, se descontrola.
- **La pared de Bouzidi se amplifica sola si la superficie cae justo a media celda** (hasta 1,05 por paso, zigzag de 2-3 celdas), porque ahí no interpola. `prototipo/estable.py` lo calcula en 5 s. La fórmula de Yu, Mei, Luo y Shyy (2003) es estable a cualquier distancia.
  Es la causa probable de las «mallas que revientan» del prototipo.
- **Sin Smagorinsky, el aire libre hace un tablero de ajedrez** delante de los morros romos. Lo quita la colisión híbrida (Jacob, Malaspinas y Sagaut 2018) con un 2 % (`hib`).
- La turbulencia en el punto de referencia se mide, no se supone la de la ley logarítmica: a 2,5 celdas ya es un 30-40 % menor.
- Al medir perfiles, saltarse las celdas del borde entre mallas (-3 y -4): no se promedian.
- El rebote es exacto para un perfil recto si solo se interpola la parte lineal de cada población y la curva (cuadrado y cubo de la velocidad) se evalúa **una celda por debajo de la pared**, siguiendo la recta.
### Resultados
27-12-2026, celdas de 2 mm, punto a 1,6 celdas, `hib` 0,02, 2,5 pasadas, en x = 0,7 (`placa.py --dx 2 --gira G --t 2.5`). **A y C aprueban; B suspende con la malla girada.** Falta la tabla del criterio tal cual: x = 0,6 y 0,8, y celdas de 1 mm con la pared actual.
| Giro | Roce frente a Kármán-Schoenherr (A, ±10 %) | Balance (B, ±15 %) | Roce que recibe la pieza / el de la ley, arriba y abajo |
|---|---|---|---|
| 0 | +0,0 % ✔ | -6 % ✔ | 1,11 y 1,11 |
| 15 | +1,0 % ✔ | **-27 %** ✘ | 1,67 y 1,44 |
| 15, conservando la masa celda a celda (`masa` 1) | +2,0 % ✔ | **-32 %** ✘ | 1,72 y 1,42 |
| 30 | +0,9 % ✔ | **-20 %** ✘ | 1,05 y 0,89 |
| 30, con `masa` 1 | +0,8 % ✔ | **-18 %** ✘ | 1,01 y 0,88 |

Antes de evaluar la curva bajo la pared, el balance a 15 grados daba -37 % con 2 mm. Con 1 mm la última medida es de una versión anterior: roce a -2 % y balance a -28 %.
**Qué queda por entender:** girada, la pieza cuenta más roce del que el aire pierde. O la suma de fuerzas por enlaces lleva un término que no es roce (con la pared que se mueve, ese método no es invariante: Wen y otros 2014), o la pared aún empuja el aire. Lo separa un test con el perfil recto exacto.
## Lo que se puede esperar del 4412
NeuralFoil, que imita a XFOIL, con el aire turbulento desde el morro (punto forzado al 1 %): 0,00, 0,44, 0,87 y 1,24 a -4, 0, 4 y 8 grados, y máximo 1,60 a 16. Con transición libre: 0,04, 0,48, 0,92, 1,30 y 1,59.
El ensayo da 0,01, 0,37, 0,74 y 1,01. La figura se ha releído entera, ejes incluidos, y la lectura es buena. **Un modelo turbulento que funcione bien se quedará, por tanto, a un +17 y un +23 % en 4 y 8 grados.** No se ajusta nada para acercarse: se publica lo que salga, al lado de los dos.
## Fallo corregido de paso
En los bordes periódicos, la pared usaba el rebote simple en vez del exacto. Corregido, el 4412 a 4 grados con 60 celdas y una posición pasa de 0,933 a 0,956. Los números publicados del prototipo llevan ese defecto.
