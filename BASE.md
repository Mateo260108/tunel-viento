# BASE · tunel-viento
## Decisiones vigentes
- Proyecto aparte de `blender-2-0` (Mateo, 27-12-2026). Aquel no se toca: solo se lee.
- Se atacan los cuatro primeros problemas del Pareto, el 84 % (`notas/ideal.md`), en el orden 1, 2, 3, 4.
- La receta se arregla primero en `prototipo/` (Python y Warp) y, cuando apruebe, se pasa a Rust con wgpu. Nada de traducir una receta que suspende.
- **Una sola receta para todo.** Hoy hay dos: ley de pared 3 para alas y ninguna para cuerpos gruesos. Es el síntoma del problema 1.
- Qwen4 escribe el código y Claude lo guía (la ficha, «Cómo»). Qwen4 y el simulador, siempre con `herramientas/turno.py`.
- Reservado: NACA 0012 a Re = 6 millones y 10 grados. No se mide ni se mira hasta la prueba final.
- Licencias: de fieldcraft se puede coger código citándolo; de FluidX3D y Fluidcraft, nada.
## Plan
1. Capa límite en el prototipo: referencia y criterio en un commit → Spalart-Allmaras con la ley de pared → examen entero → desprendimiento y cilindro con la misma receta
2. Rust y wgpu: estudiar fieldcraft y decidir si se parte de él → núcleo → mallas anidadas → pared → examen en la NVIDIA y en la Intel
3. Detalles menores que una celda: refinado automático
4. Transición
5. Prueba final con los datos reservados
## Entorno
- Python del proyecto: `.venv/Scripts/python` (numpy, warp-lang 1.20.1, NeuralFoil, pytest). Todo se lanza desde la raíz del proyecto.
- Gráficas: NVIDIA RTX A5000 portátil de 16 GB e Intel UHD integrada. **Con batería la NVIDIA va unas 4 veces más lenta:** antes de una tanda larga, mirar si está enchufado.
- **Rust no está instalado.** Hay enlazador de Visual Studio 18, pero falta el SDK de Windows (no existe `kernel32.lib`): con la variante `x86_64-pc-windows-gnu`, que trae el suyo, no haría falta. La descarga la autoriza Mateo.
  Cuando esté, poner `target-dir` absoluto en `.cargo/config.toml`: `delegar.py` prueba en una copia y así no recompila todo.
- OpenFOAM v2606: `../blender-2-0/openfoam`. Se lanza con `cfd/foam.py`.
## Mapa
- `herramientas/turno.py sim|qwen|estado` reparte la gráfica · `glb.py` lee GLB (mm, Z arriba) · `corte.py` suelda y corta mallas
- `prototipo/lbm.py` simulador de malla única: `paso` (choque, pared, roce), `enlaces` (distancias a la pared), clase `Tunel` · `anidado.py` clase `Anidado`, la que se usa
- `prototipo/examen.py esfera | 4412 | 0024 | filo | romo | gurney_1 | gurney_2 [ángulos] --celdas --niveles --desfases` · `suelo.py` · `cilindro.py` · `canto.py` (tandas del labio)
- `prototipo/desprende.py` capa límite por rebanadas con las presiones del túnel (Thwaites, Michel, Head) · `diagnostico.py`, `simetria.py`, `prueba_anidado.py` controles
- `prototipo/rival_neuralfoil.py` · `pieza.py` mide una pieza suelta (hoy hay que decirle `--ala`)
- `banco/` código nuevo del examen · `encargos/` encargos a Qwen4 · `tests/` (en el procesador; `TUNEL_GPU=1` para la gráfica)
- `resultados/` salidas del prototipo: `examen.txt`, `canto.txt`, `cilindro.txt`, `suelo.txt`, `finura.txt` (con dos casos de 240 celdas pendientes), `openfoam-*.txt`
- `notas/ideal.md` diagnóstico y fuentes · `notas/prototipo/` notas de cuando vivía en `blender-2-0`; sus rutas `tunel/…` son ahora `prototipo/…` y `resultados/…`. Lo aprendido, al final de `tunel.md`: leerlo antes de tocar la pared
