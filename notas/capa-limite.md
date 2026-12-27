# Capa límite: diseño y criterio (fijado el 27-12-2026, antes de medir)
**Problema.** Con 120 celdas por cuerda, la capa límite del 4412 mide menos de una celda en la mitad delantera y unas 3 en el borde de salida. Sin modelo de turbulencia que la engorde y la despegue, el túnel da casi el flujo ideal.
## Receta (ley 4)
1. **Turbulencia: Spalart-Allmaras** (Allmaras, Johnson y Spalart 2012, ICCFD7-1902, sin ft2), en diferencias finitas sobre las mismas celdas. Se guarda chi = ν̃/ν, que vale lo mismo en todos los niveles de malla. Aire de entrada: chi = 3, el valor
   habitual para «todo turbulento». La difusión es implícita en la diagonal, porque en una estela despegada ν̃ pasa del límite explícito. Sustituye a Smagorinsky, que frenaba también el aire sin torbellino.
2. **Pared:** como la ley 3 (el aire desliza y el roce entra como fuerza), pero el roce sale de la ley de pared exacta del propio modelo, y la celda de pared lleva chi = κ·u_tau·d/ν, que es su solución exacta desde la pared hasta la zona logarítmica.
3. **Malla por bandas:** cada nivel cubre las celdas a menos de N celdas suyas de la superficie, en vez de una caja. La pone el programa solo. Permite 240 o 480 celdas por cuerda con poco coste.
4. **Plano:** los perfiles se examinan con una celda de ancho. Comprobado: 0,9561 con 8 celdas y con 1.
Después, si hace falta: transición con las ecuaciones integrales de la capa límite laminar resueltas sobre las celdas de pared (punto 4 de la ficha).
**Segunda alternativa**, si la 1 no sale: capa límite integral sobre las celdas de pared, que devuelve su grosor al túnel como un soplado (lo que hace XFOIL).
## Examen propio de la pared: placa plana
Se ajusta y se depura aquí, **no con el 4412**. Placa de 1000 mm y Re = 2 millones, con el viento alineado con la malla y girado 15 grados (placa y viento juntos), celdas de 2 y de 1 mm.
- **A.** El roce en x = 0,6 y 0,8 queda a ±10 % de Kármán-Schoenherr para el Re_θ medido ahí: Cf = 1 / (17,08 lg² + 25,11 lg + 6,012), con lg = log10(Re_θ). Es la referencia de NASA TMR para este modelo.
- **B.** El balance de cantidad de movimiento cierra: entre x = 0,4 y 0,8, lo que crece θ es la integral de Cf/2, a ±15 %.
- **C.** Girar la malla cambia el roce un 10 % como mucho.
## Lo que se puede esperar del 4412
NeuralFoil, que imita a XFOIL, con el aire turbulento desde el morro (punto forzado al 1 %): 0,00, 0,44, 0,87 y 1,24 a -4, 0, 4 y 8 grados, y máximo 1,60 a 16. Con transición libre: 0,04, 0,48, 0,92, 1,30 y 1,59.
El ensayo da 0,01, 0,37, 0,74 y 1,01. La figura se ha releído entera, ejes incluidos, y la lectura es buena. **Un modelo turbulento que funcione bien se quedará, por tanto, a un +17 y un +23 % en 4 y 8 grados.** No se ajusta nada para acercarse: se publica lo que salga, al lado de los dos.
## Fallo corregido de paso
En los bordes periódicos, la pared usaba el rebote simple en vez del exacto. Corregido, el 4412 a 4 grados con 60 celdas y una posición pasa de 0,933 a 0,956. Los números publicados del prototipo llevan ese defecto.
