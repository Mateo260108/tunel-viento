# tunel-viento

Un túnel de viento por ordenador para piezas 3D (alerones, perfiles, bicicletas…), hecho desde cero con el método de Boltzmann en la gráfica.

> **Proyecto a medias y aparcado el 31-12-2026.** Funciona, pero no acierta lo suficiente: OpenFOAM, que es libre, dio mejores resultados en la misma prueba.
> Se publica para que quien quiera pueda seguirlo. Aquí está lo que funciona, lo que falla, lo que ya se probó y por dónde continuar.

## Por qué se aparca

La prueba es un perfil de ala conocido, el NACA 4412, a Re = 800 000. Se mide la sustentación a cuatro ángulos y se compara con un ensayo real (NACA TN 1945, del organismo que luego fue la NASA).

| Ángulo | Ensayo real | Nivel aceptable* | **Este túnel** | OpenFOAM, todo turbulento | OpenFOAM, con transición |
|---|---|---|---|---|---|
| -4° | 0,01 | 0,05 | 0,046 | -0,015 | 0,027 |
| 0° | 0,37 | 0,45 | 0,497 | 0,410 | 0,467 |
| 4° | 0,74 | 0,91 | 0,944 | 0,827 | 0,868 |
| 8° | 1,01 | 1,23 | 1,359 | 1,209 | 1,277 |
| **Aprueba frente al ensayo** | | | **1 de 4** | 2 de 4 | 1 de 4 |
| **Aprueba el nivel aceptable** | | | **3 de 4** | 2 de 4 | 4 de 4 |
| Resistencia a 0°, 4° y 8° | 0,0080 · 0,0084 · 0,0132 | | 0,0059 · 0,0062 · 0,0087 (0 de 3) | 0,0120 · 0,0148 · 0,0205 (0 de 3) | 0,0062 · 0,0093 · 0,0144 (2 de 3) |
| Tiempo por ángulo | | | unos 46 s, con la gráfica entera | 5-6 min, un núcleo | 8-10 min, un núcleo |

\* Lo que da NeuralFoil, otro programa de referencia, con la misma pieza: acaba en filo y tiene transición libre.
Márgenes: ±0,05 a -4° y 0°, ±5 % a 4° y 8°, y ±15 % en la resistencia.

- **Nadie aprueba las cuatro del ensayo.** A 4° y 8° todos dan sustentación de más.
- **A favor del túnel está la velocidad**, aunque los tiempos no son del todo comparables: usa la gráfica entera, y OpenFOAM se midió con el ordenador ocupado en otra cosa.
- La comparación es de un solo perfil en 2D. No dice cuál es mejor con una pieza 3D completa.

Datos: `resultados/4412-receta-240.txt` y `resultados/openfoam-4412-ajustado.txt`. Para repetir lo de OpenFOAM: `cfd/perfil_ajustado.py`.

## Qué funciona

| Prueba | Resultado |
|---|---|
| Placa plana, recta y girada 15° | Aprueba los tres criterios (`notas/capa-limite.md`) |
| Esfera lenta (Re = 100) | Resistencia 1,116 frente a 1,092 (+2 %) |
| Efecto suelo, a 0,8 y 0,42 cuerdas del suelo | Multiplica la carga por 1,176 y 1,421; en teoría, por 1,191 y 1,476. Medido con el prototipo antiguo, no con la receta actual |
| Malla más fina cerca de la pieza | Se coloca sola, por bandas alrededor de la superficie |
| Transición de aire liso a turbulento | Con las ecuaciones de XFOIL. Sueltas, aciertan a menos de 0,05 de la cuerda; dentro del túnel, a 0° el salto sale en 0,57-0,60 y NeuralFoil lo pone en 0,65 |
| Traducción a Rust y WGSL | 18 piezas sueltas comprobadas contra el prototipo. **Falta unirlas en un programa** |

## Qué falla

1. **Sobra sustentación, y más cuanto mayor es el ángulo.** Cerca del borde de salida la presión sube, y la capa de aire no se frena lo que debe. Se encontró una causa (la ley de pared supone el mismo esfuerzo en la pared que más arriba), pero corregirla solo bajó el roce un 3-6 %. **Hay una segunda causa sin identificar.**
2. **El cilindro da 0,37 de resistencia y debería dar 1,2.** Se sospecha que el aire se despega como debe y el modelo lo vuelve a pegar, sin comprobar.
3. **Detalles de menos de una celda.** Un cilindro de 2 mm con celdas de 3 mm salía casi al triple en el prototipo antiguo.
4. **Sin medir con la receta actual:** sustentación máxima, efecto suelo y labio Gurney. Tampoco hay ruedas girando ni viento lateral.

## Por dónde seguir

1. **Buscar la segunda causa.** Esta orden compara la velocidad y la turbulencia a cada altura con una referencia fina. Está escrita, pero **nunca se ha ejecutado**:
   ```powershell
   .venv\Scripts\python herramientas\turno.py sim python prototipo\subida.py --medida 1 --perfil 1
   ```
2. Con eso arreglado, repetir `subida.py` y `placa.py --medida 1` (con `--gira 0` y `--gira 15`). Solo si aprueban las dos, poner `medida=1` en `prototipo/receta.py`.
3. En el cilindro, mirar la capa celda a celda antes de tocar ningún número.
4. Repetir el examen entero y, solo cuando apruebe, unir las piezas de Rust. Falta traducir lo que prepara la malla (`enlaces`, `tapa`, `cerca`, `pegadas`…).

La prueba final, un NACA 0012 a Re = 6 millones y 10°, está **reservada**: no se ha medido, para que sirva de examen limpio.

## Lo ya probado que no funcionó

Para no repetirlo. El detalle está en `notas/capa-limite.md` y al final de `notas/prototipo/tunel.md`.

- **Sumar solo la subida de presión a la ley de pared:** se pasa y empeora el resultado.
- **Ley de pared con el esfuerzo medido** (`--medida 1`): acierta en las cuentas y suspende en el túnel.
- **Criterio de Owen y Klanfer en el cilindro:** no cambia nada (0,373 antes, 0,370 después).
- **Ley de pared por deslizamiento (ley 1):** multiplica la resistencia por cinco.
- **Viscosidad extra en las celdas de pared:** descartada.
- **Leer la velocidad de cada instante junto a la pared:** la transición salta por el ruido de la malla. Hay que leer la presión media.
- **Rebote de Bouzidi con la superficie justo a media celda:** se amplifica solo y revienta. `prototipo/estable.py` lo detecta en segundos.
- **Medir perfiles sin campo lejano:** falsea un -5 % la sustentación y +0,005 la resistencia.
- **OpenFOAM con la primera malla que se probó** (`cfd/examen_foam.py`): suspende. Los resultados de arriba son con una malla ajustada a la pared.
- **Partir de fieldcraft:** no tenía mallas anidadas ni una ley de pared exacta validada (`notas/rust.md`).

## Instalación y uso

Hace falta **Windows y una gráfica NVIDIA**. Se desarrolló con una RTX A5000 portátil de 16 GB. Todo se lanza desde la raíz.

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python herramientas\tests.py
```

Medir el perfil 4412 con la receta actual:

```powershell
.venv\Scripts\python herramientas\turno.py sim python prototipo\examen.py 4412 -4 0 4 8 --ley 4 --plano 1 --banda 20 --niveles 6 --celdas 240 --desfases 4
```

Avisos para quien lo clone:

- **Rust:** hay rutas fijas del ordenador original en `.cargo/config.toml` y `herramientas/rust.py`. Cámbialas por las tuyas. Rust se instala en `.rust/` (`notas/rust.md`); sin él, los tests de Rust fallan.
- **OpenFOAM** (solo para comparar): va en `openfoam/v2606`. `cfd/perfil_ajustado.py` también acepta otra carpeta en la variable `OPENFOAM_V2606` y necesita `gmsh`.
- **`turno.py qwen`** usa un programa de otro proyecto (`modo-qwen`) y no hace falta para simular.
- Algunas notas citan una «ficha» y otras carpetas que no están en este repositorio.

## Dónde está cada cosa

| Carpeta o archivo | Qué hay |
|---|---|
| `prototipo/` | El simulador que funciona, en Python y Warp. `receta.py` tiene los ajustes; `lbm.py` y `anidado.py`, el cálculo |
| `rust/` | Las piezas traducidas a Rust y WGSL |
| `arbitro/` | Compara cada pieza traducida con el prototipo usando datos al azar |
| `banco/` | Casos del examen y sus límites (`criterios.py`), fijados antes de medir |
| `cfd/` | Comparación con OpenFOAM |
| `resultados/` | Salidas de las medidas |
| `notas/` | Los porqués. Empieza por `ideal.md`, `criterios.md` y `capa-limite.md` |
| `BASE.md`, `UPDATE.md`, `HISTORIAL.md` | Decisiones, último estado e historia por iteraciones |

## Una norma que conviene mantener

Los límites se escriben **antes** de medir, y no se ajusta ningún número para que una prueba salga bien. Lo que suspende se publica suspendido.

## Licencia

MIT (`LICENSE`): puedes usarlo, cambiarlo y publicarlo si mantienes el aviso de licencia.

Las fórmulas de la capa laminar de `prototipo/cierres.py` (`lam_roce`, `lam_Hs` y `lam_disipa`) usan los coeficientes de XFOIL 6.9 (Mark Drela, programa con licencia GPL). El código es propio; si vas a hacer un uso delicado, compruébalo.
