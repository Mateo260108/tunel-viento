# Túnel de viento virtual
Simulador propio en la gráfica. `tunel/lbm.py`: Boltzmann en red D3Q19, colisión regularizada recursiva, remolinos de Smagorinsky, pared en su sitio exacto (Bouzidi) y ley de pared. `tunel/anidado.py`: mallas anidadas (celda a la mitad en cada nivel, dos pasos por cada uno de fuera, acopladas en los dos sentidos). La geometría sale siempre de los GLB de Sculta.
## Examen, fijado el 25-12-2026 antes de la primera ejecución
Si no aprueba, sus números del alerón no valen. Los ajustes libres (constante de Smagorinsky, ley de pared) se eligen aquí y luego **no se tocan** con el alerón.
1. **Esfera a Re = 100** (flujo laminar, sin turbulencia ni ley de pared): coeficiente de resistencia 1,09 ± 5 % (correlación de Schiller y Naumann).
2. **NACA 4412 a Re = 800 000**, el del plano principal a 180 km/h, con 60 celdas por cuerda, parecido a lo que tendrá el alerón: sustentación a -4, 0, 4 y 8 grados frente a la recta de los ensayos de Abbott y von Doenhoff, 0,105 · (ángulo + 3,9). Aprobado: error ≤ 0,08 en -4 y 0 grados, y ≤ 10 % en 4 y 8.
3. **NACA 0024 a 0 grados**, Re = 800 000: sustentación 0 ± 0,02.
4. La **resistencia** de los perfiles (0,006-0,011 en ensayos) se publica salga como salga. Con esta celda es difícil que acierte: su error se arrastra como aviso a la del alerón.
## Resultado del examen
**No aprobado del todo: falla un ángulo de cuatro.** Salida completa en `tunel/examen.txt` (`sh tunel/examen.sh`, 5 min). Ajustes elegidos: Smagorinsky 0,1 y ley de pared 3. Cada perfil es la media de cuatro posiciones respecto a la malla.
| Caso | 60 celdas | 120 celdas | Límite |
|---|---|---|---|
| Esfera | +2,2 % (24 celdas) | | 5 % ✔ |
| 4412 a -4° | +0,034 | +0,032 | 0,08 ✔ |
| 4412 a 0° | +0,078 | +0,066 | 0,08 ✔ |
| 4412 a 4° | **+13,7 %** | **+11,1 %** | 10 % ✘ |
| 4412 a 8° | **+10,9 %** | +8,4 % | 10 % ✘ con 60, ✔ con 120 |
| 0024 a 0° | 0,019 | 0,013 | 0,02 ✔ |
| Resistencia del 4412 | -0,001 a 0,008 | 0,004 a 0,012 | ensayos 0,006-0,011 |

- La columna de 120 celdas se añadió **después** de ver que la de 60 fallaba. Motivo: con mallas anidadas el plano principal tendrá unas 100 celdas, no 60. El criterio no se ha tocado.
- Qué significa: el túnel da entre un 8 y un 14 % de sustentación de más a ángulos de trabajo, siempre hacia el mismo lado. Causa: la capa límite real es más gruesa y resta curvatura, y con estas celdas no cabe. No cambia con ningún ajuste probado.
- Consecuencia: la carga del alerón se publica como **estimación por exceso**, nunca como medida validada. Vale mejor para comparar piezas entre sí. Según la posición de la malla hay además ±0,03 de sustentación (±0,04 en perfiles gruesos).
## Segundo examen, fijado el 25-12-2026 antes de ejecutarlo: efecto suelo
El alerón trabaja a 0,42 cuerdas del suelo, y ningún caso anterior lo prueba. `tunel/suelo.py`: NACA 4412 invertido, 4 grados, suelo móvil, 120 celdas por cuerda, frente al flujo ideal con el perfil reflejado (método de paneles, comprobado con un cilindro).
Aprobado: el cociente carga cerca del suelo / carga sin suelo difiere ≤ 10 % del ideal con huecos de 0,8 y 0,42 cuerdas (ideal: 1,191 y 1,476). Con 2 y 0,3 cuerdas se publica sin nota.
**Resultado: aprobado, a la segunda.** `tunel/suelo.txt` (4 huecos y el caso sin suelo, 2 min).
| Hueco (cuerdas) | Ideal | Primera vez | Con el suelo corregido | Límite |
|---|---|---|---|---|
| 2 | 1,055 | -1,6 % | -0,6 % | sin nota |
| 0,8 | 1,191 | -4,0 % | -1,3 % | 10 % ✔ |
| 0,42 | 1,476 | **-21,3 %** ✘ | -3,7 % | 10 % ✔ |
| 0,3 | 1,759 | -37,8 % | -6,5 % | sin nota |

- La primera vez suspendió por un error del método, no por los ajustes: el suelo móvil usaba el rebote simple, que con esta viscosidad oscila y frena el aire. Prueba: junto al suelo el aire iba al 7-27 % del viento, cuando el suelo va al 100 % y el aire de encima al 130 %; con suelo liso el mismo caso daba -3,5 %.
- Arreglo: el suelo usa la misma ley de pared que las piezas (desliza y el roce entra como fuerza), con las mismas constantes. El criterio no se ha tocado, y el primer examen no cambia porque no lleva suelo móvil (caso de control idéntico).
- Que el túnel quede algo por debajo del ideal es lo esperable: el aire real tiene roce.
## Alerón: condiciones, fijadas antes de medirlo
- 180 km/h, aire a 1,225 kg/m³, suelo móvil 30 mm por debajo del plano de referencia, media anchura con plano de simetría, **sin ruedas ni coche**: el morro acaba cortado en X=-455, y la fuerza del corte (`mamparo`) y del morro se da aparte.
- Mismos ajustes que en el examen. Dos finuras (3,5 y 2,5 mm; con 2 mm serían 90 minutos): la carga total vale si difieren ≤ 10 %; si no, se da como horquilla.
- Se publica la carga y la resistencia por grupos de piezas, con el sesgo medido en el examen escrito al lado.
- Pasadas: con 5 mm la carga cambia menos de un 1,5 % desde la pasada 1,5 (medido hasta la 5), así que las finuras de 3,5 y 2,5 mm corren 1,5 pasadas y miden 1.
## Repetición con la forma nueva: velocidad de red 0,07, fijado antes de medir
- Con el alerón rehecho, la malla de 3,5 mm fue bien y la de 2,5 reventó entre los pasos 472 y 482, en las ranuras (s≈341). `estabilidad.py` no lo ve: no es una celda inestable en reposo. `donde_falla.py` dice que antes de reventar el aire llega allí a 4,1 veces el viento, o sea 0,41 en la red (0,7 veces su velocidad del sonido), fuera de lo que admite el método.
- Remedio: bajar la velocidad de red `U` de 0,1 a 0,07. No es un ajuste para acertar, sino menos error de compresibilidad a cambio de un 43 % más de pasos; las constantes de turbulencia y de pared no se tocan.
- **Condición para usarla:** repetir el examen entero (`sh tunel/examen.sh 0.07`) y el del suelo con los mismos límites. Vale si no suspende nada que antes aprobara y ninguna sustentación se mueve más de 0,04, el margen de la malla. Si no, el alerón fino no se publica y se da solo la malla de 3,5 mm, sin criterio de finura.
- Dato para comparar: 3,5 mm con `U` = 0,1 y la forma de la iteración 21 (sin la repisa ni el labio Gurney de la 22): carga 1694 N y resistencia 339; plano 854, aletas 257, segundo plano 240, cascada 161, morro 170, deriva 20, guías -8.
- Las dos finuras se miden con la misma `U` y la misma forma. El límite sigue siendo un 10 % entre 3,5 y 2,5 mm. Si con 0,07 también revienta, se prueba 0,05 una sola vez.
**Resultado de la condición: NO se cumple, por muy poco.** `tunel/examen-U0.07.txt` y `tunel/suelo-U0.07.txt`.
| Caso (60 / 120 celdas) | U = 0,1 | U = 0,07 | Límite |
|---|---|---|---|
| Esfera | +2,2 % | +2,2 % | 5 % ✔ |
| 4412 a -4° | +0,034 / +0,032 | +0,038 / +0,036 | 0,08 ✔ |
| 4412 a 0° | +0,078 / +0,066 | +0,0799 / +0,070 | 0,08 ✔ |
| 4412 a 4° | +13,7 / +11,1 % | +14,1 / +12,0 % | 10 % ✘, igual que antes |
| 4412 a 8° | +10,9 / +8,4 % | +11,6 / +9,6 % | 10 % ✘ / ✔, igual que antes |
| 0024 a 0° | 0,019 / 0,013 | **0,0204** / 0,015 | 0,02 **✘ con 60, y antes aprobaba** |
| Suelo a 0,8 y 0,42 cuerdas | -1,3 y -3,7 % | -1,2 y -3,4 % | 10 % ✔ |

- Ninguna sustentación se mueve más de 0,015 (límite 0,04), pero la gota a 60 celdas pasa de aprobar a suspender. Los dos casos que caían justo en el límite se repitieron con cuatro decimales antes de decidir.
- Se aplica lo que estaba escrito: **la malla de 2,5 mm no se publica** y se da solo la de 3,5 mm con U = 0,1, sin criterio de finura. No se ha tocado el límite.
- Lo medido con U = 0,07 queda aquí como dato de trabajo, no como resultado (`tunel/resultados/u007-*.json`): 1705 N a 3,5 mm y 1819 a 2,5 (+6,7 %); el alerón solo, 1535 y 1664. A 5 mm se descontrola en el paso 320.
## Alerón: resultado (`tunel/tabla.py`), U = 0,1, forma actual
Horquilla de las dos columnas de 3,5 mm, porque ninguna de las dos paredes aprueba el cuarto examen (`notas/canto.md`).
| N a 180 km/h: carga / resistencia | 3,5 mm sin la regla de la esquina | 3,5 mm con ella | 2,5 mm con ella |
|---|---|---|---|
| Plano principal | 861 / 33 | 802 / 47 | 821 / 40 |
| Aletas | 263 / 157 | 221 / 153 | 261 / 159 |
| Segundo plano, con el tubo negro | 243 / 50 | 203 / 48 | 220 / 50 |
| Cascada | 168 / 50 | 135 / 48 | 167 / 53 |
| Deriva lateral | 27 / 14 | 23 / 14 | 39 / 10 |
| Guías y soportes | -8 / 16 | -9 / 18 | -10 / 17 |
| **Alerón solo** | **1553 / 321** | **1374 / 328** | 1498 / 330 |
| Morro y pilares | 174 / 9 | 176 / 17 | 181 / 12 |
| Corte trasero | 0 / 26 | 0 / 33 | 0 / 28 |
| **Total** | 1727 / 356 | 1550 / 378 | 1679 / 370 |

- Frente al estudio publicado (1348 y 243 N): entre +2 y +15 % de carga, y +32 a +36 % de resistencia. Sesgo del examen: 8-14 % de sustentación de más.
- Las fotos y el botón «Aire» del taller son de la primera columna (`salida/tunel/antes-esquina-3.5.npz`).
- La forma anterior a rehacer cascada, morro y escalón se midió con tres mallas (5, 3,5 y 2,5 mm): 1350, 1473 y 1559 N el alerón solo. Tabla completa: `git show 6e6c93a:notas/tunel.md`.
## Contraste publicado (orientación, no criterio: elegido después de ver 5 y 3,5 mm)
Ravelli y Savini, «Aerodynamic Simulation of a 2017 F1 Car with Open-Source CFD Code», 2018 (davidpublisher.com, en abierto), tablas 3 y 4: F1 de 2017 de PERRINN completo, a 50 m/s y 1,225 kg/m³ como aquí, delantera a 20 mm del suelo.
- Alerón delantero: carga 0,88 m² (26,3 % del coche) y resistencia 0,159 m² (13,7 %). Carrocería delantera: carga 0,10 m². En newtons a 180 km/h se multiplica por 1531.
- Otro alerón, con ruedas y coche detrás, y con el suelo más cerca: que salgan parecidos dice que el orden de magnitud es bueno, no que el número esté validado. Su propio error frente a los datos de PERRINN es del 6-7 %.
## Tercer examen, fijado el 25-12-2026 antes de ejecutarlo: cilindro
La bicicleta son tubos, no alas, y ningún caso anterior prueba un cuerpo que deja estela ancha. `tunel/cilindro.py`: cilindro liso atravesado al viento, Re = 22 000 (tubo de 30 mm a 40 km/h), con las mismas celdas por diámetro que tendrá la bicicleta: 7,5 (4 mm) y 10 (3 mm).
- **Aprobado:** resistencia a ± 15 % de 1,2, el valor de los ensayos para Re entre 10 000 y 100 000, con 10 celdas.
- Dos paredes, y solo dos: sin ley de pared (lo esperable, porque a este Re la capa pegada al tubo es laminar) y la ley 3 del alerón. Se usa la primera si aprueba; si no, la segunda si aprueba; si ninguna, la bicicleta se publica como comparación entre piezas y sin valor total.
- Se publica sin nota un cilindro de 2 mm (0,67 celdas, Re = 1500, ensayos: 1,0), que es un radio: dice cuánto error meten las piezas que la malla no ve.
**Resultado: aprobado sin ley de pared** (`tunel/cilindro.txt`, `sh tunel/cilindro.sh`, 2 min).
| Cilindro | Sin ley (la que se usa) | Ley 3, la del alerón |
|---|---|---|
| 30 mm, 10 celdas | 1,19 (-1 %) ✔ | 0,12 (-90 %) ✘ |
| 30 mm, 7,5 celdas | 1,16 (-3 %) | 0,09 |
| 2 mm, 0,67 celdas | 2,8 (ensayos 1,0) | se descontrola |

- El -1 % tiene parte de suerte: con 5, 6, 12,5, 15 y 20 celdas sale 1,36, 1,25, 1,13, 1,03 y 1,05. De 6 celdas en adelante está siempre dentro del ±15 %; el valor al que tiende queda un 13 % por debajo. Según dónde caiga la malla cambia ±0,1.
- Por debajo de 6 celdas exagera: 15 mm (5 celdas a 3 mm), 1,6 frente a 1,2; 8 mm, 1,9 frente a 1,0; 5 mm, 2,0 frente a 1,0.
- **Aviso para el alerón:** su ley de pared casi no ve desprendimientos en cuerpos gruesos. Si en la realidad alguna aleta se desprende, el túnel no se entera y da carga de más. Refuerza que la carga es una estimación por exceso.
## Cuarto examen: canto romo y labio Gurney
Los perfiles anteriores acaban en filo; las piezas del alerón, en un canto de 1 mm. Criterio, ensayo de referencia y resultado en `notas/canto.md`.
## Bicicleta: condiciones, fijadas antes de medirla
- 40 km/h, viento de frente, sin ciclista, bidones ni pedaleo; ruedas quietas; suelo que desliza sin roce. Se publica en m² (resistencia dividida por presión dinámica) y en vatios a 40 km/h.
- Dos finuras, 4 y 3 mm: el total vale si difieren ≤ 10 %; si no, se da como horquilla. Pasadas: 1,5 antes y 1 midiendo.
- Piezas que la malla no ve (decidido tras el examen del cilindro y antes de medir la bicicleta): radios, cabecillas, válvulas y fundas se quitan de la simulación y su resistencia se suma con la fórmula de los ensayos, coeficiente 1,0 por el área que da al viento (en los radios, con el factor 4/(3π) de un cilindro inclinado, promediado en la vuelta). Se publica aparte lo medido y lo sumado.
- Los tubos de 14 a 16 mm (tirantes y vainas) tienen 4 o 5 celdas: su parte saldrá alta, hasta un 35 %.
- Orientación publicada (Cyclingnews, túnel de viento, 40 km/h, sin ciclista y con bidones): Cervélo S5 de 2025, 0,0736 m² a 0 grados; Trek Émonda ALR de 2015 con frenos de llanta y cables por fuera, 0,137 m² de media entre -15 y 15 grados (este último, leído en un resumen automático). La de Sculta, de tubo redondo y frenos de disco, debería caer entre las dos. No es una validación.
## Bicicleta, gota y tornillo: resultado
| m² (resistencia / presión dinámica) | 4 mm | 3 mm | W a 40 km/h |
|---|---|---|---|
| Cuadro y horquilla | 0,0323 | 0,0309 | 26 |
| Rueda delantera | 0,0234 | 0,0223 | 19 |
| Manillar y manetas | 0,0195 | 0,0185 | 16 |
| Transmisión y frenos | 0,0106 | 0,0101 | 9 |
| Rueda trasera | 0,0081 | 0,0074 | 6 |
| Sillín y tija | 0,0053 | 0,0052 | 4 |
| Sumado a mano: radios 0,0128, cabecillas y válvulas 0,0027, fundas 0,0023 | 0,0178 | 0,0178 | 15 |
| **Total** | 0,1172 | **0,1123** | **94** |

- **Criterio cumplido:** de 4 a 3 mm cambia un -4,2 % (límite 10 %), y cae entre las dos bicicletas de referencia (0,074 y 0,137).
- La fórmula de los radios supone que les llega el viento entero: los de detrás van a rebufo, así que su parte es más bien alta.
- Gota (examen de la NACA 0024, 120 celdas): 0,0116 por cuerda, frente a 1,2 por diámetro del tubo: 25 veces menos con el mismo grosor. Con el margen de la malla, entre 17 y 36.
- Tornillo (`tunel/tornillo.py`, 0,8 mm): 579 mm² frente a 495 del cilindro liso igual de largo, +17 %. Una sola finura y sin criterio: es una curiosidad. El cilindro corto da 0,87, y los ensayos con esa esbeltez rondan 0,8 (de memoria, sin fuente).
## Piezas propias (`tunel/pieza.py`): contraste, sin criterio fijado antes
- **Tornillo**, con otro programa y otra malla: 0,0442 N frente a 0,044 de `tunel/tornillo.py`.
- **Esfera de 100 mm a 40 km/h** (Re = 74 000; 58 y 82 celdas de diámetro): coeficiente 0,49 y 0,52. Cuatro correlaciones publicadas dan 0,42 (Morrison), 0,47 (Clift y Gauvin), 0,48 (Almedeij) y 0,49 (Clift), con las fórmulas de fluids.readthedocs.io (`fluids.drag`): sobra entre un 5 y un 25 %, y al afinar no baja.
- A la esfera le salía una subida de 0,039 N, que debería ser cero: es el vaivén de la estela (±0,026). Desde entonces solo se dice que una pieza sube o baja si la fuerza supera 2,5 veces su vaivén, 1,5 veces lo que cambia entre mallas y el 3 % de la mayor.
- **Lección 10 (ala entre dos placas, 180 km/h, ley 3):** salían 15 y -4,9 N de lado en una pieza simétrica, y el freno iba de 7,9 a 3,3 N entre mallas. Era la esquina viva de atrás de las placas: causa, arreglo y pruebas en `notas/pared.md`.
## Lo aprendido (para no repetirlo)
- **El alerón se descontrolaba** por su geometría, no por el arranque. Tres arreglos en `lbm.py`, que dejan los perfiles y la esfera con los mismos números: en los rincones el aire solo desliza a lo largo de la arista común (`R`); las rendijas de menos de una celda se tapan (`rendija`), porque la malla no las puede resolver; y el viento arranca con aire espeso que se aclara (`arranca`). `tunel/donde_falla.py` dice en qué celda y pieza empieza un fallo.
- **El roce acelera el aire en los rincones** si usa toda la velocidad tangente: allí el aire rebota y cambia de sentido en cada paso, y el roce va un paso por detrás. Reventaba a 2,5 mm (a 5 y 3,5 no, por suerte de la malla). Solo debe rozar lo que puede deslizar (`R`). Celdas normales: sin cambios.
- `tunel/estabilidad.py --dx 2.5` dice en 25 s si alguna celda de pared se amplifica sola o con sus vecinas (radio espectral mayor que 1), sin simular. Pasarlo antes de lanzar una malla nueva; al cambiar la pared en `lbm.py`, cambiar también ahí `rebote` y `roce`.
- Tras cualquier cambio en la pared, repetir el examen **entero** y mirar también la resistencia: una tapa mal puesta en el borde de salida no movió la sustentación, pero multiplicó la resistencia por cinco.
- La gráfica no gana con dos simulaciones a la vez: se las turna.
- Con tan poca viscosidad, el término viscoso cambia de signo en cada paso. Si la malla gruesa lo lee siempre en la misma fase, mete una fuerza falsa: hay que promediar los dos subpasos y, cada 16, dos instantes seguidos (`promedia`). Se notaba en que el aire llegaba con un 45 % de pérdida antes de tocar el perfil.
- Con la ley de pared por deslizamiento (ley 1) la resistencia sale cinco veces mayor. La buena es la 3: pared deslizante, roce como fuerza y velocidad leída a 1,6 celdas de la pared.
- La normal de deslizamiento es la de la cara que corta **cada enlace**, no una por celda: cambió la resistencia de 0,016 a 0,007 y la sustentación de 0,62 a 0,93.
- Las celdas a menos de 0,1 de la pared se cuentan como sólidas o se descontrolan (solo con pared deslizante). Con flujo laminar, sin amortiguar la frontera (`amort=0`).
- El margen de malla fina alrededor de la pieza, al menos un tercio de la cuerda.
- Probado y descartado: viscosidad extra en las celdas de pared.
- **Una esquina viva de popa** no puede dejar que el aire deslice: le da la vuelta e inventa sustentación (`notas/pared.md`). Ojo al depurar: mirar el campo de aire celda a celda dio con ella en un minuto; el cálculo de estabilidad llevó a una pista falsa.
