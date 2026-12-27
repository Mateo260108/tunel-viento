# ¿Es bueno nuestro túnel frente a los simuladores gratuitos? (pedido de Mateo, 25-12-2026)
Instrucción de Mateo: si es competitivo, el README no dice nada; si no lo es, se señala en algún apartado.
## Criterio, fijado antes de buscar y de medir
Se compara el **error frente a ensayos reales**, no la comodidad ni los dibujos. Rivales: simuladores que cualquiera puede usar gratis para sacar un número aerodinámico.
- **Generales, sirven para cualquier forma:** OpenFOAM, SU2, SimScale (cuenta gratuita), FluidX3D, XLB. Son los rivales de verdad.
- **Solo perfiles:** XFOIL, XFLR5, NeuralFoil. Se comparan aparte: no pueden con un alerón entero ni con una bicicleta.

Cuatro apartados, los que deciden si vale el número de un ala o de una bicicleta:
1. **Sustentación de un perfil con el aire pegado** (error medio a 4 y 8 grados). Nuestro: 13,7 y 10,9 % con 60 celdas; 11,1 y 8,4 % con 120.
2. **Resistencia de un perfil.** Nuestra: entre -0,001 y 0,012 cuando los ensayos dan 0,006-0,011.
3. **Cuerpo grueso con estela** (cilindro o parecido, Re de 10 000 a 100 000). Nuestro: dentro del 15 %.
4. **Desprendimiento en un ala** (ángulo o carga máxima). Nuestro: no lo ve con el ajuste que usa el alerón.

**Competitivo** = en al menos tres de los cuatro, su error no pasa de 1,5 veces el error típico (mediana) de los generales con datos publicados o medidos aquí. Un apartado sin datos de al menos dos rivales no cuenta a favor. Lo que se quede fuera se dice igual en esta nota.
Aviso: antes de buscar ya se sabe de oídas que OpenFOAM y SU2 suelen acertar la sustentación pegada en pocos puntos por ciento; el criterio se escribe sin haber mirado cifras concretas.
## Resultado: no es competitivo (cumple 1 de 4)
| Apartado | OpenFOAM | SU2 | SimScale | FluidX3D | XLB, medido aquí | Mediana × 1,5 | Nuestro | |
|---|---|---|---|---|---|---|---|---|
| Sustentación pegada | +2,6 % | +3,2 % | +1,1 % | hasta el doble | -54 a -65 % | 4,9 % | +8 a +14 % | ✘ |
| Resistencia de perfil | +5,7 % (otro caso, 2,2 %) | +5,7 % | +2,7 % | hasta el doble | más de 10 veces | 8,6 % | 17 % de media con 120 celdas, y con 60 llega a salir negativa | ✘ |
| Cuerpo grueso | -4 % y -25 % | sin dato | 1-4 % (cuerpo de Ahmed) | hasta el doble | +21 a +30 % | unos 30 % | -1 % (±15 %) | ✔ |
| Desprendimiento | lo ve; 3,5 % hasta 15 grados | lo ve | lo ve | sin dato | sin dato | 13 % en la sustentación máxima | +65 % | ✘ |

- **Lo peor, medido ahora** (`tunel/desprendimiento.txt`): la NACA 4412 real llega a su máximo, cerca de 1,5, hacia los 14-16 grados. Nuestro túnel sigue subiendo: 1,82 a 12, 2,20 a 16, 2,43 a 20 y 2,47 a 24 grados. Antes se sospechaba por el cilindro; ahora está medido en un ala.
- **Lo que sí aguanta:** es mucho mejor que los de su misma familia (red de Boltzmann en la gráfica) usados tal como vienen. FluidX3D lo dice en su propia documentación: en flujo muy turbulento las fuerzas salen hasta el doble porque le falta la ley de pared. XLB, con las mismas celdas, se queda en menos de la mitad de la sustentación. La diferencia es nuestra ley de pared y el contorno exacto.
- **Solo perfiles:** NeuralFoil (imita a XFOIL) da a 4 y 8 grados +9,3 y -2,0 %, o -3,9 y -9,6 % con la capa límite forzada a turbulenta. A 4 grados falla casi como el nuestro; a cambio tarda milésimas y ve el desprendimiento (máximo 1,49 a 16 grados).
- **Consecuencia:** el túnel vale para comparar piezas y formas entre sí y para el orden de magnitud. Para una cifra definitiva haría falta OpenFOAM o SU2, que en Windows piden bastante más montaje y horas de cálculo.
## Cómo se ha hecho y qué flojea
- Los errores de OpenFOAM, SU2 y SimScale son en una NACA 0012 a Re = 6 millones y 10 grados, frente a los ensayos de Ladson (interpolados: sustentación 1,063 y resistencia 0,0117); los nuestros, en una NACA 4412 a Re = 800 000 frente a la recta de Abbott y von Doenhoff. No es el mismo caso: es el que cada uno publica.
- Al aplicar el criterio se vio que el veredicto dependía de tener una cifra propia de SU2 y de OpenFOAM: sin ella, la mediana la ponían XLB y FluidX3D. Se buscó y se encontró antes de decidir. Contando solo los de volúmenes finitos (OpenFOAM, SU2, SimScale) también suspende.
- La resistencia del nuestro (17 %) se mide contra NeuralFoil, no contra un ensayo a ese Reynolds. La sustentación máxima de los rivales (9-13 %) es de los mismos modelos de turbulencia en otro programa, CFL3D, y en un perfil de varios elementos.
- XLB (`tunel/rival_xlb.py`, `.sh`, `.txt`): mismas celdas por cuerda, malla única, rebote simple y Smagorinsky. Control: la esfera sale a +9 %. Con 120 celdas o con otra constante da lo mismo (-56 y -63 %). Su pared mejorada no dio valores con sentido en este montaje, así que un experto podría sacarle más.
- Los datos del cilindro con OpenFOAM son flojos: un artículo sin revisar y un foro.
- Rehacer el entorno: `python -m venv salida/tunel/venv-comparacion`, y en él `pip install neuralfoil "warp-lang<1.20" jax trimesh pydantic numpy-stl matplotlib pyvista rtree` y `pip install --no-deps xlb`.
## Fuentes
- SU2 y OpenFOAM en la misma malla: cloudhpc.cloud, «SU2 vs OpenFOAM», 13-11-2026. OpenFOAM hasta 15 grados (3,5 % y 6 %): github.com/mahamudhasan09/naca0012-cfd-validation-heat-transfer. Resistencia a 0 grados, 2,2 %: arxiv.org/abs/2207.11711.
- Ensayos de Ladson: tmbwg.github.io/turbmodels/naca0012_val.html. SimScale: simscale.com/docs/validation-cases, NACA 0012 y Ahmed body.
- FluidX3D: DOCUMENTATION.md de su repositorio, apartado «Lift/Drag Forces». Sustentación máxima con SA y SST: arxiv.org/abs/2105.12521.
- Cilindro: preprints.org/manuscript/202607.1055 y cfd-online.com/Forums (hilos 80350 y 142098, leídos solo en el resumen del buscador).
