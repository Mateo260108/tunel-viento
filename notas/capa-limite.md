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

**Con la receta nueva** (`receta.py`: capa fina, `amort` 0, `hibf` 0,3; `ncrit` 0 porque la referencia es turbulenta), celda de 2 mm: a 0 grados, -1,4 y -0,5 %, balance -4 %; a 15, -0,5 y -1,7 %, balance +4 % (+15 % con el término de presión). A, B y C siguen aprobando.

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
## Por qué el 4412 sale con el doble de resistencia (27-12-2026)
Medido con `capa_perfil.py` a 4 grados: 0,020, y no baja al afinar (120, 240 y 480 celdas: 0,0200, 0,0202 y 0,0212). NeuralFoil todo turbulento da 0,0137 con la misma forma. Son tres causas distintas, y ninguna es la ley de pared:
1. **La capa nace gorda en el morro.** La pared no puede representar una capa más fina que su punto de referencia (1,6 celdas). El grosor mínimo que sale de la ley de pared es 1,17, 0,61 y 0,32 (theta/c x1000) con 120, 240 y 480 celdas; el túnel
   mide 1,16, 0,60 y 0,36 en x/c = 0,02, donde debería haber 0,10. La subida de presión lo multiplica luego por 3. **Arreglo: capa fina** (abajo).
2. **`amort`**, la viscosidad en la frontera entre mallas: frena también el aire liso, un 0,6 % de la presión total por frontera, y cada malla nueva añade una. Sustituida por `hibf`: filtro híbrido más fuerte solo en la frontera, que apaga el ruido de
   celda a celda. En aire ideal, de 0,0051 a 0,0034-0,0039.
3. **El torbellino de arranque y los bordes.** El ala suelta al arrancar un torbellino que tarda cientos de recorridos en alejarse: a los 15-20 quita un 5 % de sustentación y mete unos 0,005 de resistencia falsa (Garrick: 1 - 2/(4 + 2t)). Y con los bordes
   a 10 cuerdas y viento uniforme, el aire llega con la presión total torcida (de 1,011 a 0,986). **Arreglo en perfiles: campo lejano** (`Tunel.torbellino`), el torbellino que corresponde a la sustentación medida, en los bordes y en el aire inicial.
   En piezas de verdad (3D) decae mucho antes: ahí basta un túnel grande, que con mallas anidadas no cuesta (`--tunel 8` con dos niveles más).
| 4412 a 4 grados, una posición | Celdas | Sustentación | Resistencia |
|---|---|---|---|
| Aire ideal (debe dar 0,998 y 0), como estaba | 240 | 0,907 | 0,0051 |
| ... sin `amort`, con `hibf` 0,3 | 240 | 0,908 | 0,0038 |
| ... y túnel de 40 cuerdas en vez de 10 | 240 | 0,913 | 0,0033 |
| ... y campo lejano (túnel de 10 cuerdas) | 120 | 0,927 | -0,0062 |
| ... lo mismo (con túnel de 20 cuerdas, igual: 0,928) | 240 | 0,948 | -0,0010 |
| Con roce, ley 4, como estaba | 240 | 0,850 | 0,0202 |
| Con roce, `hibf` 0,3 y campo lejano | 240 | 0,862 | 0,0167 |
| ... y capa fina, todo turbulento (`--fina 1 --ncrit 0`; NeuralFoil: 0,80 y 0,0137) | 240 | 0,877 | 0,0148 |
| ... y capa fina con transición (`--ncrit 9 --chi 0.02`; NeuralFoil: 0,91 y 0,0077). Salta demasiado pronto | 240 | 0,882 | 0,0136 |

**Lo que cambia hacia atrás:** todas las cifras de perfiles medidas a 15-20 recorridos, también las del prototipo, llevan ese -5 % y ese +0,005.
**Cómo medir el error propio:** `--ideal 1` (pared que desliza sin roce) tiene que dar resistencia cero y la sustentación de los paneles (0,998 a 4 grados).
- Al mirar presiones totales, usar la ley isoterma, log(1 + 3p)/3: con p tal cual parece que el aire gana un 1 % donde hay succión (`cp_de`).
- Probado y descartado: sacar la velocidad de deslizamiento de la presión de la pared con Bernoulli. En aire ideal, la resistencia pasa de 0,003 a 0,023.
### Capa fina: diseño
Donde la capa límite cabe dentro de la celda, la malla no puede llevarla. La llevan las ecuaciones integrales (las de XFOIL) sobre las celdas de pared: cada celda lee a las de aguas arriba y avanza theta, H, el crecimiento de las ondas n y si es turbulenta.
- `borde.py`: la velocidad de fuera de la capa. `cierres.py`: laminar con la ecuación de energía de XFOIL, transición con e^n (Drela y Giles, n = 9), burbuja laminar con la ley 17/Re_theta, turbulenta con Head. `fina.py`: el avance de celda en celda. `reparte.py`: cuánto desliza la pared.
- Mientras la capa es más fina que el punto de referencia, la pared desliza del todo y el roce entra como fuerza. Entre 0,8 y 1,2 veces ese punto se pasa poco a poco a la ley 4.
- Da gratis la transición (punto 4 de la ficha), y es una sola receta: un cilindro se despega en laminar, porque su capa se separa antes de que crezcan las ondas; en un ala, la burbuja pasa a turbulenta y se vuelve a pegar.
### Capa fina: por qué la transición saltaba en x/c = 0,12 en vez de 0,47 (4412 a 4 grados)
Cinco fallos encadenados. Se ven con `capa_perfil.py ... --estado 1`, que imprime la capa por tramos:
1. **Leía la velocidad de cada instante.** El aire que desliza ondulaba solo (ondas de 8 celdas que viajan, ±3 %) y la capa se daba por despegada; la transición falsa alimentaba las ondas. Con la media en el tiempo (`memo`, 40 celdas de recorrido) bajan al 0,1-0,5 %, como en aire ideal.
2. **Leía la velocidad a 1,6 celdas**, que ya puede estar dentro de la capa: 1,31 donde fuera hay 1,42. Ahora sale de la presión en la pared con Bernoulli, suavizada a lo largo de ella (`liso`, 3 celdas).
3. **Thwaites obedece al instante a la presión**, y el ruido de celda a celda despegaba la capa: el salto dependía de `liso` (0,28, 0,38 y 0,43 con 2, 3 y 4). Ahora se resuelven las dos ecuaciones de XFOIL 6.9 (cantidad de movimiento y energía, con sus cierres), donde la velocidad entra de forma lineal.
   Relajar H hacia el equilibrio de Thwaites no vale: no es lineal y convierte el ruido en despegue. Tampoco basta con los cierres de 1987: con la velocidad del propio NeuralFoil saltaban antes de tiempo.
   | Salto en x/c, dándoles la velocidad de NeuralFoil | 0° arriba | 0° abajo | 4° arriba | 8° arriba |
   |---|---|---|---|---|
   | NeuralFoil | 0,649 | 0,521 | 0,470 | 0,193 |
   | Cierres de 1987 con el grosor de Thwaites | 0,589 | 0,329 | 0,421 | 0,154 |
   | **Las dos ecuaciones de XFOIL 6.9** | 0,608 | 0,523 | 0,452 | 0,215 |
   | ... con un 0,2 % de ruido en la velocidad | 0,577 | 0,415 | 0,434 | 0,205 |
   Contra soluciones exactas: remanso, theta²k/nu 0,0857 (0,0854) y H 2,224 (2,216); placa, 0,666 (0,664) y 2,568 (2,591); cilindro ideal, despega a 105,3 grados (104,5); Howarth, a 0,99 (0,959), que es donde peor va.
4. **La pared frenaba el aire para dejar el hueco de la capa.** Eso crea en la malla un escalón de 1 o 2 celdas que perdía 2,6 veces más impulso que el roce. Ahora desliza del todo mientras la capa está pegada; si se despega (H de 4,3 a 7,8), deja el hueco.
5. **La presión se leía en cada celda de pared**, unas más cerca y otras más lejos: con la curvatura, un 0,2-0,4 % de ruido. Ahora, siempre a 1,6 celdas de la pared.
Grosor (theta) frente a NeuralFoil, a 4 grados y antes del cambio de cierres, sin ajustar nada con él (`resultados/4412-capa-fina.txt`): arriba, laminar, a ±2 % de x/c = 0,03 a 0,35; abajo, laminar, a ±5 % de 0,03 a 0,8; arriba, todo turbulento, a ±4 % de 0,05 a 0,95.
Donde peor va: abajo, todo turbulento, un 8-19 % fina hasta 0,25; tras la transición de arriba, un 5-9 % gruesa (salta en 0,39 en vez de 0,47).
- **Para saber si falla la malla o las ecuaciones:** darles la velocidad de NeuralFoil en el procesador, con ruido y sin él (tabla de arriba). Tarda segundos y evita simular a ciegas.
- `hib` 0,005 en vez de 0,02 se descontrola. No tocarlo.
- La lista de celdas de pared cambia de orden en cada ejecución (la numera la gráfica): para comparar dos, emparejar por posición.
- El balance de fuerza celda a celda no sirve para medir el roce: los escalones de la presión lo tapan. Mirar cómo crece theta.
- Varias simulaciones planas a la vez en la gráfica tardan más que en fila (3 a la vez, 130 s; en fila, 90).
### La amortiguación entre mallas no es gratis
`amort` 0,01 añade viscosidad en la frontera entre mallas. En un cilindro a Re = 40 sube la resistencia de 1,691 a 1,753; sin ella, la malla de dos niveles da lo mismo que una única del nivel de fuera (1,690), así que el acople está bien.
Una única fina da 1,659; bandas de 10 celdas y 4 niveles, 1,746; la caja, 1,738; bandas de 24, 1,700. **Pendiente: ver cuánto pesa en la estela de los perfiles.**
## Lo que se puede esperar del 4412
**Con nuestra pieza, que acaba en filo**, y el aire turbulento desde el morro: NeuralFoil da -0,02, 0,40, 0,80 y 1,13 a -4, 0, 4 y 8 grados, máximo 1,48 a 16, y resistencia 0,0123, 0,0122, 0,0137 y 0,0168. OpenFOAM (k-omega SST, 1/128) da 0,82 y 1,15 a 4 y 8.
Con transición libre, NeuralFoil: 0,05, 0,45, 0,91 y 1,22; resistencia 0,0083, 0,0067, 0,0077 y 0,0122. El ensayo da 0,01, 0,37, 0,74 y 1,01.
**Corrige lo escrito antes** (0,87 y 1,24): aquello era con el canto de salida abierto de la norma NACA (0,25 % de la cuerda), no con la pieza que medimos. Con el aire turbulento, ese canto cambia un 8 % la sustentación en NeuralFoil.
Un modelo turbulento correcto quedaría, por tanto, a un +8 y un +12 % del ensayo en 4 y 8 grados. No se ajusta nada para acercarse: se publica lo que salga, al lado de los dos.
## Fallo corregido de paso
En los bordes periódicos, la pared usaba el rebote simple en vez del exacto. Corregido, el 4412 a 4 grados con 60 celdas y una posición pasa de 0,933 a 0,956. Los números publicados del prototipo llevan ese defecto.
## Lo siguiente que falla: sobra sustentación, y crece con el ángulo
Con los cierres de 1987 y cuatro posiciones (`resultados/4412-cierres87-240.txt`): 0,034, 0,489, 0,947 y 1,349 a -4, 0, 4 y 8 grados; NeuralFoil, con la misma pieza y transición libre, 0,047, 0,452, 0,908 y 1,227. En aire ideal al túnel le **falta** un 5 %, así que el roce quita bastante menos de lo que debe.
Pista: cerca del borde de salida el grosor es correcto, pero el perfil es demasiado lleno (H de 1,5-1,6 donde NeuralFoil da 1,8-2,1): la capa turbulenta de la malla no nota la subida de presión. Mirar ahí antes que en el morro: ley de pared de equilibrio con subida de presión, tamaño de celda en el borde de salida, y Spalart-Allmaras suelto contra un caso conocido con subida de presión.
**Con los cierres de XFOIL y la ley de siempre** (`resultados/4412-receta-240.txt`, cuatro posiciones): 0,046, 0,497, 0,944 y 1,359; resistencia 0,0075, 0,0059, 0,0062 y 0,0087 (un 10-30 % por debajo de NeuralFoil); salto arriba en 0,78, 0,57, 0,40 y 0,25.
A 4 grados es casi lo mismo que su propio aire ideal (0,948): la capa apenas quita sustentación. Con paneles y el grosor de NeuralFoil, lo que quita la capa sale casi todo de x/c > 0,5, y la mitad larga del último 5 % de la cuerda (12 celdas): ahí es donde hay que acertar.
### Causa: la ley de pared supone que el esfuerzo es el mismo en la pared y en el punto de referencia
Comprobado sin túnel, contra la capa resuelta fina (`prototipo/capa_sa.py`) con la presión de NeuralFoil en el 4412. Cf/2 x1000 que da cada ley **con la velocidad exacta** en su punto (240 celdas por cuerda; entre paréntesis, 480):
| Cara de arriba, x/c | 0,4 | 0,6 | 0,8 | 0,9 |
|---|---|---|---|---|
| 4 grados, exacto | 3,14 | 2,21 | 1,16 | 0,41 |
| ... ley de siempre | 4,30 (3,77) | 2,88 (2,52) | 1,65 (1,41) | 0,91 (0,71) |
| ... **ley con lo medido** | 3,86 (3,27) | 2,50 (2,19) | 1,32 (1,19) | 0,60 (0,51) |
| 8 grados, exacto | 2,97 | 1,76 | 0,47 | 0,00 |
| ... ley de siempre | 4,16 (3,55) | 2,42 (2,07) | 0,95 (0,75) | 0,20 (0,10) |
| ... **ley con lo medido** | 3,71 (3,04) | 1,98 (1,75) | 0,61 (0,53) | 0 (0) |

- **Lo que se pensaba hacer no valía.** Sumar solo la subida de presión (`tau_pared + y dp/dx`) se pasa: el esfuerzo real sube entre un 10 y un 50 % de eso, porque el aire de cerca de la pared también se frena. Avanzando con ella, la capa salía más llena (H de 1,52 donde debe haber 1,83), no menos.
- **Ley con lo medido** (`ley_medida.py`, opción `medida` 1): el esfuerzo se mide en la malla entre 1,6 y 2,6 celdas (turbulencia por gradiente) y se une en recta con el de la pared; la turbulencia, en recta de `0,41 y raíz(tau)` a la medida en el punto. No usa gradientes de presión ni ningún número ajustado.
- Avanzando con celdas de 1/240 desde x/c = 0,5, el grosor de desplazamiento a 0,9 queda un 6 % por encima del exacto en vez de un 17 %.
- En las cuentas, la destrucción de Spalart-Allmaras se linealiza con 2D: con D a secas la iteración oscila y el roce sale un 2-5 % mal.

## El cilindro no se despega (27-12-2026)
Con la receta de las alas, a Re = 22 000 y 10 celdas de diámetro: resistencia 0,37 y 0,24 en dos posiciones, 0,31 de media (ensayo, 1,2). Sin ley de pared daba 1,19, pero esa receta no sirve para las alas.
Por qué, con cuentas: la capa se despega en laminar, como debe, con theta de unas 0,03 celdas y Re_theta de unos 66. Con H = 6 las ondas llegan a n = 9 en unas 6 celdas (0,6 diámetros), pasa a turbulenta y `paso_capa` le da H = 1,4-2,2, es decir, la pega otra vez. En la realidad, a esas alturas el aire ya está lejos de la pared.
**Arreglo que probar:** una burbuja solo se vuelve a pegar si Re_delta* en el despegue pasa de unos 400-500 (Owen y Klanfer, 1953; comprobar la fuente antes de usarlo). Aquí es de unos 260; en el 4412, Re_theta es de unos 600 y Re_delta* pasa de 2000. Es el mismo criterio para todas las piezas, sin mirar la forma.
**Hecho (el resultado, al final de esta nota):** `RE_BURBUJA` = 400 en `cierres.py`. Fuente: Owen y Klanfer (1953), burbuja corta por encima de 450 y larga por debajo de 400, según la tesis de Cranfield que lo ensayó (`aerade.cranfield.ac.uk/handle/1826.2/3691`; vista en el buscador, no leída entera).
En el cilindro a Re = 22 000 da 367 con la velocidad de Hiemenz. **Límite conocido:** a Re = 100 000 daría 783 y se pegaría, cuando el ensayo aún se despega (la caída de la resistencia es hacia 300 000); el criterio de Gaster, que mira también la presión, sería el paso siguiente.
## Ley de pared con lo medido: criterio (fijado antes de medir en el túnel)
**Referencia nueva: la capa resuelta fina** (`prototipo/capa_sa.py`): Spalart-Allmaras en 2D, celdas hasta la pared, avanzando desde un punto con la presión dada. Placa: Cf un 4-9 % por debajo de Kármán-Schoenherr.
Con la presión de NeuralFoil en el 4412 a 4 grados da su mismo grosor (0,6 a 0,95 de la cuerda: ±1 %) y su misma H (±0,1).
**Examen con subida de presión:** gota NACA 0024 a 0 grados, Re = 800 000, todo turbulento (`--ncrit 0 --chi 3`), 240 celdas, una posición. La referencia arranca en x/c = 0,1 con el theta del túnel y sigue con la velocidad que mide el túnel (`borde.py`).
En x/c = 0,4, 0,5, 0,6, 0,7, 0,8 y 0,9, mientras la referencia siga pegada:
- **D.** Cf a ±15 % o a ±0,0003, lo que sea mayor.
- **E.** Grosor de desplazamiento (theta por H) a ±10 %.
Además, la placa sigue aprobando A, B y C. El 4412 no se usa para decidir si la ley vale.
### Resultado en el túnel (27-12-2026): la ley con lo medido no basta, suspende
Gota a 0 grados, `resultados/subida.txt`. Cf x1000 y grosor de desplazamiento frente a la referencia:
| x/c | 0,4 | 0,5 | 0,6 | 0,7 | 0,8 | 0,9 | Aprueba |
|---|---|---|---|---|---|---|---|
| Cf de la referencia | 3,37 | 3,31 | 2,72 | 2,44 | 1,89 | 1,42 | |
| Cf, ley de siempre | 4,42 | 4,05 | 3,75 | 3,45 | 3,15 | 2,66 | D, 0 de 6 |
| Cf, ley con lo medido | 4,31 | 3,87 | 3,54 | 3,26 | 2,97 | 2,51 | D, 0 de 6 |
| Desplazamiento, ley de siempre | +4 % | +5 % | +3 % | 0 | -5 % | -16 % | E, 5 de 6 |
| Desplazamiento, ley con lo medido | +2 % | +3 % | 0 | -3 % | -9 % | -20 % | E, 5 de 6 |

- La placa sigue aprobando A, B y C con `--medida 1` (`resultados/placa-medida.txt`): -7,0 y -5,1 % a 0 grados, -6,3 y -7,1 % a 15; balance -7 y +3 %.
- **La gota reproduce el fallo del 4412** (H de 1,49 donde debe haber 1,75 en 0,9), así que sirve para depurarlo.
- Lectura: el roce que dice la ley baja mucho menos que en las cuentas, donde a 0,8 pasaba de +30 a +7 %. Luego la velocidad que llega al punto de referencia ya es demasiado alta: hay una segunda causa en la malla, sin identificar.
- Indicio, con cuentas a mano: con ese Cf el grosor debería crecer más de lo que crece entre 0,4 y 0,8. O el aire recibe menos roce del que dice la ley, o gana impulso por otro lado. En la placa a 15 grados pasa lo contrario: recibe 1,28 y 1,47 veces la ley.
- **Lo siguiente:** comparar los perfiles de velocidad y turbulencia con la referencia, a 0,6 y 0,8 (`subida.py --medida 1 --perfil 1`; la opción está escrita y **no se ha llegado a ejecutar**).
### Cilindro con `RE_BURBUJA` (27-12-2026): no cambia nada
Una posición: 0,370; antes, 0,373 en la misma (`resultados/cilindro-burbuja.txt`). Causa sin comprobar. Sospecha: arranca pegado al cilindro, y con la velocidad del aire ideal el Reynolds al despegarse es 483, por encima de 400. Mirarlo con la capa celda a celda antes de tocar el umbral, que sale de la fuente y no se ajusta.
