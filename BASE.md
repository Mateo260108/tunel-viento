# BASE · tunel-viento
## Decisiones vigentes
- Proyecto aparte de `blender-2-0` (Mateo, 27-12-2026). Aquel no se toca: solo se lee.
- Se atacan los cuatro primeros problemas del Pareto, el 84 % (`notas/ideal.md`), en el orden 1, 2, 3, 4.
- La receta se arregla primero en `prototipo/` (Python y Warp) y, cuando apruebe, se pasa a Rust con wgpu. Nada de traducir una receta que suspende.
- **Una sola receta para todo.** Hoy hay dos: ley de pared 3 para alas y ninguna para cuerpos gruesos. Es el síntoma del problema 1.
- Qwen4 escribe el código y Claude lo guía (la ficha, «Cómo»). Qwen4 y el simulador, siempre con `herramientas/turno.py`.
- **Referencias y límites fijados** en `banco/criterios.py`, explicados en `notas/criterios.md`. El 4412 se compara con el NACA TN 1945 a Re = 800 000 (0,01, 0,37, 0,74 y 1,01 a -4, 0, 4 y 8 grados), no con la recta de Abbott.
- **Capa límite: ley 4** (`notas/capa-limite.md`; leerla antes de tocar la pared). Se depura con la placa plana, nunca con el 4412. Con nuestra pieza, que acaba en filo, un modelo turbulento correcto da unos 0,80 y 1,13 a 4 y 8 grados: no se ajusta nada para acercarse al ensayo.
- **4412, decisión de Mateo (27-12-2026, 20:03):** «Haz un checkpoint en el límite normal o aceptable, y luego sigue probando. Si ves que la cosa no mejora de ahí, ciérralo». Cómo se aplica:
  - *Nivel normal* = lo que da un simulador turbulento correcto (NeuralFoil todo turbulento): 0,00, 0,44, 0,87 y 1,24 a -4, 0, 4 y 8 grados, a ±0,05 en los dos primeros y ±5 % en los otros. Al llegar, commit y etiqueta local `checkpoint-4412`.
  - Después, dos intentos de verdad distintos de acercarse al ensayo (0,74 y 1,01), sin ajustar nada para que salga. Si no mejora, se cierra **este punto**: se publica suspendido frente al ±5 % de la ficha, con los dos números, y se pasa al siguiente.
- Al revisar código de Qwen4, repasar también lo que los tests no miran: ya coló un signo de eje.
- La pared inclinada tragaba aire porque el deslizamiento variaba de celda a celda; se suaviza a lo largo de la pared. Si algo falla en una pared, mirar primero el balance de masa por enlaces.
- `amort` (viscosidad en la frontera entre mallas) frena el aire liso: usar `--amort 0 --hibf 0.3`.
- **Los perfiles se miden con campo lejano** (`Tunel.torbellino`): sin él, el torbellino de arranque falsea un -5 % la sustentación y +0,005 la resistencia. Todas las cifras anteriores lo llevan.
- **El error propio del túnel se mide con `--ideal 1`**: resistencia cero y la sustentación de los paneles.
- **Capa fina** (`--fina 1`): donde la capa límite cabe en la celda, la llevan las ecuaciones integrales; de ahí sale también la transición.
- Antes de encargar algo a Qwen4, comprobar los tests con una versión propia fuera del proyecto: con un test mal hecho se queda dando vueltas sin avisar.
- Reservado: NACA 0012 a Re = 6 millones y 10 grados. No se mide ni se mira hasta la prueba final.
- Licencias: de fieldcraft se puede coger código citándolo; de FluidX3D y Fluidcraft, nada.
## Plan
1. Capa límite en el prototipo: placa plana (aprobada) → 4412 con la ley 4 → examen entero → desprendimiento y cilindro con la misma receta
2. Rust y wgpu, con núcleo propio (fieldcraft no tiene mallas anidadas; por qué, en `notas/rust.md`): núcleo → mallas anidadas → pared → examen en la NVIDIA y en la Intel
3. Detalles menores que una celda: refinado automático
4. Transición
5. Prueba final con los datos reservados
## Entorno
- Python del proyecto: `.venv/Scripts/python` (numpy, warp-lang 1.20.1, NeuralFoil, pytest). Todo se lanza desde la raíz del proyecto.
- Gráficas: NVIDIA RTX A5000 portátil de 16 GB e Intel UHD integrada. **Con batería la NVIDIA va unas 4 veces más lenta:** antes de una tanda larga, mirar si está enchufado.
- **Rust 1.101 instalado** en `.rust/` (Mateo lo autorizó el 27-12). No está en el PATH: `python herramientas/rust.py test --release …` equivale a `cargo test --release …`. Variante `x86_64-pc-windows-gnu`; usa el ensamblador de `ziglang` (`.venv`) para enlazar.
- **wgpu 31 comprobado** con un cálculo pequeño en las dos gráficas, con Vulkan y con DirectX 12. En Vulkan las dos admiten números de 16 bits; en DirectX 12, no. Enlace máximo por búfer: 1 GB en la Intel y 2 GB en la NVIDIA, así que una malla grande
  va repartida en varios. Compilar wgpu de cero, 1 minuto. Encargos en Rust a Qwen4: su test es un `.py` que llama a `rust.cargo`; sin probar todavía.
- OpenFOAM v2606: `../Automovilismo/blender-2-0/openfoam`. Se lanza con `cfd/foam.py`.
## Mapa
- `herramientas/turno.py sim|qwen|estado` reparte la gráfica (tras `sim`, escribir `python`, no su ruta) · `tests.py` todos los tests a la vez · `glb.py` lee GLB (mm, Z arriba) · `corte.py` suelda y corta mallas
- `prototipo/lbm.py` simulador de malla única: `paso` (choque, pared, roce), `enlaces` (distancias a la pared), clase `Tunel` · `anidado.py` clase `Anidado`, la que se usa
- `prototipo/examen.py esfera | 4412 | 0024 | filo | romo | gurney_1 | gurney_2 [ángulos] --celdas --niveles --desfases --banda --plano` · `suelo.py` · `cilindro.py` · `canto.py` (tandas del labio)
- `prototipo/sa.py` modelo y ley de pared (`sa_tasas`, `u_mas`, `u_tau`) · `sa_transporte.py` un paso de chi · en `lbm.py`: `turbia` (chi en la pared), `curva`, `difiere` · en `anidado.py`: `hondura`, `junto` (bandas)
- `prototipo/capa_perfil.py curvado|gota ángulo` de dónde sale la resistencia de un perfil (`--guarda x.npz` guarda el campo) · `cierres.py` ecuaciones de la capa fina (`paso_capa`) · `fina.py` su avance por la pared (`avanza_capa`) · `reparte.py` cuánto desliza la pared · `cascada.py` pasar el aire de una malla a otra (`interpola`)
- `prototipo/pared.py` punto de referencia de la pared: `lee_pared` y `suaviza_pared`
- `prototipo/placa.py` examen de la pared (`--dx --gira --niveles --perfil`) · `donde.py` primera celda que se descontrola en la placa · `estable.py` si una pared se amplifica sola (5 s, procesador) · `banco/capa.py` placa y espesores
- `prototipo/desprende.py` capa límite por rebanadas con las presiones del túnel (Thwaites, Michel, Head) · `diagnostico.py`, `simetria.py`, `prueba_anidado.py` controles
- `prototipo/rival_neuralfoil.py` · `pieza.py` mide una pieza suelta (hoy hay que decirle `--ala`)
- `banco/` código nuevo del examen: `criterios.py` (casos y límites), `nota.py` (`nota`, `tabla`) · `encargos/` encargos a Qwen4 · `tests/` (en el procesador; `TUNEL_GPU=1` para la gráfica)
- `resultados/` salidas del prototipo: `examen.txt`, `canto.txt`, `cilindro.txt`, `suelo.txt`, `finura.txt` (con dos casos de 240 celdas pendientes), `openfoam-*.txt`
- `notas/ideal.md` diagnóstico y fuentes · `notas/prototipo/` notas de cuando vivía en `blender-2-0`; sus rutas `tunel/…` son ahora `prototipo/…` y `resultados/…`. Lo aprendido, al final de `tunel.md`: leerlo antes de tocar la pared
