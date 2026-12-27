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
### Resultados (27-12-2026, `placa.py`, punto a 1,6 celdas, `hib` 0,02, 2,5 pasadas): A, B y C aprueban
| Giro | Celda | Roce frente a Kármán-Schoenherr en 0,6 y 0,8 (A, ±10 %) | Balance (B, ±15 %) | Con el término de presión | Fuerza total a lo largo (x1000) |
|---|---|---|---|---|---|
| 0 | 2 mm | +0,1 y +0,6 % ✔ | -7 % ✔ | +3 % | 9,27 |
| 15 | 2 mm | -1,6 y -1,7 % ✔ | -9 % ✔ | 0 % | 10,38 |
| 30 | 2 mm | -0,4 y -1,1 % ✔ | -10 % ✔ | +1 % | 10,05 |
| 0 | 1 mm | -1,9 y -0,9 % ✔ | -5 % ✔ | +4 % | 9,41 |
| 15 | 1 mm | -4,3 y -2,7 % ✔ | -5 % ✔ | +5 % | 9,65 |

C: girar cambia el roce un 2,4 % como mucho (límite 10). El criterio B no cuenta que el aire de fuera acelera (de 1,025 a 1,034 entre 400 y 800 mm); con ese término sale la última columna del balance. El límite se aplica al criterio como se escribió.
### Por qué fallaba B con la malla girada (-27 %): la pared se tragaba aire
Balance exacto de lo que cruza cada enlace en un trozo de placa (400 a 800 mm, 2 mm, 15 grados), en unidades del roce de la ley: el aire pierde 1,44 y la pieza recibe 1,44, así que la suma de fuerzas estaba bien. Pero la pared tragaba 0,77 de masa,
que salía con la velocidad de deslizamiento (0,64 U): adelgazaba la capa límite y daba a la pieza un impulso que no es roce.
- **Causa:** el deslizamiento cambiaba un 1,6 % de celda a celda, porque el punto de referencia cae en sitios distintos entre celdas y el perfil es curvo. Esa variación va acompasada con la escalera de la malla, y lo que cruza la pared ya no suma
  cero. El cálculo a partir del deslizamiento predecía -1,06 y se midió -1,09. `masa` 1 no lo arreglaba porque comparaba con la velocidad de la celda, que lleva la misma variación.
- **Arreglo:** el punto se lee en un núcleo aparte y se suaviza a lo largo de la pared (`pared.py`, gaussiana de 1,6 celdas), y la masa sobrante se quita con el impulso que lleva (`masa` 1, ahora por defecto). La fuga baja a 0,15 y la pieza
  recibe 1,01 veces la ley. A 30 grados quedan 0,23 de fuga y 1,28.
- La fuerza **por trozos** de una pared inclinada sube y baja un 20-40 % según dónde se corte; la total, no.
- `tests/test_pared_recta.py` pone el perfil recto exacto: alineada, la pared es exacta (1 %); inclinada no traga aire, pero quedan restos en G² (hasta 0,9 veces el roce a 45 grados).
### La amortiguación entre mallas no es gratis
`amort` 0,01 añade viscosidad en la frontera entre mallas. En un cilindro a Re = 40 sube la resistencia de 1,691 a 1,753; sin ella, la malla de dos niveles da lo mismo que una única del nivel de fuera (1,690), así que el acople está bien.
Una única fina da 1,659; bandas de 10 celdas y 4 niveles, 1,746; la caja, 1,738; bandas de 24, 1,700. **Pendiente: ver cuánto pesa en la estela de los perfiles.**
## Lo que se puede esperar del 4412
NeuralFoil, que imita a XFOIL, con el aire turbulento desde el morro (punto forzado al 1 %): 0,00, 0,44, 0,87 y 1,24 a -4, 0, 4 y 8 grados, y máximo 1,60 a 16. Con transición libre: 0,04, 0,48, 0,92, 1,30 y 1,59.
El ensayo da 0,01, 0,37, 0,74 y 1,01. La figura se ha releído entera, ejes incluidos, y la lectura es buena. **Un modelo turbulento que funcione bien se quedará, por tanto, a un +17 y un +23 % en 4 y 8 grados.** No se ajusta nada para acercarse: se publica lo que salga, al lado de los dos.
## Fallo corregido de paso
En los bordes periódicos, la pared usaba el rebote simple en vez del exacto. Corregido, el 4412 a 4 grados con 60 celdas y una posición pasa de 0,933 a 0,956. Los números publicados del prototipo llevan ese defecto.
