# La rama `qwen`: qué hace Qwen4 cuando no trabaja Claude (28-12-2026)
**Reparto.** `main`: la física, los ajustes, los exámenes y las decisiones (Claude). `qwen`: traducir el prototipo a WGSL y Rust, pieza a pieza (Qwen4, solo). Carpeta aparte, `Proyectos/tunel-viento-qwen`, del mismo repositorio.
**Por qué traducir y no investigar.** Al traducir hay una verdad con la que comparar: el prototipo. Con la física no la hay, y lo fácil sería ajustar números hasta aprobar, justo lo que la ficha prohíbe.
## Usarlo
- Arrancar: `.\fondo tunel-viento-qwen --hasta 21:30` desde `Claude/modo-a-fondo` (de 22:00 a 7:00, con `--sin-horario`). Parar: `.\fondo parar`. Solo cabe una idea de Qwen4 en la gráfica.
- Repasar: `python herramientas/revisa_qwen.py`; traer lo bueno, `--trae sa.wgsl`. No se fusiona la rama: se cogen piezas sueltas, después de leerlas al lado del original.
- Si `main` cambia el prototipo o el árbitro: `python herramientas/revisa_qwen.py --al-dia`. Las traducciones que dependan de ella volverán a suspender, que es lo que se quiere.
## Contra el amaño, por mecanismo y no por consejo
1. **Datos al azar en cada pase** (`arbitro/dif.py`): una simulación pequeña con pieza, ángulo, posición y paso al azar, todo movido un 2 % y con casos raros. No hay valor que aprenderse.
2. **La tolerancia no se elige:** es lo que cambia el propio prototipo al mover sus entradas en el último decimal. Una traducción perfecta aprobó 952 de 952 exámenes, y no hacer nada suspende siempre.
3. **Auditoría** (`arbitro/comprobar.py`): todo número de 4 cifras o más tiene que estar en el prototipo; nada de archivos ajenos ni de leer el entorno o el disco desde Rust.
4. **No puede escribir** en el árbitro, los tests, el prototipo, `main` ni el historial de git (comprobado en su jaula). Puede leerlos, y por eso el examen no guarda secretos.
5. **El juez final es el árbitro de `main`**, con datos nuevos, y una lectura de Claude.
6. Las normas (`TASK.md`, en su rama) le dicen qué hacer cuando no sale: apuntarlo en `notes/stuck.md` y seguir. Lo que le parezca un fallo del prototipo, a `notes/doubts.md`, sin arreglarlo.
## Lo que esto no garantiza
- Que las piezas encajen entre sí: cada una se examina suelta. Unirlas en Rust es de Claude.
- Que el prototipo esté bien: una traducción exacta copia también sus fallos.
- **Las leyes de pared 1, 2 y 3 de `paso` no se examinan:** ninguna receta las usa.

## Celdas tapadas (28-12-2026)
Con mallas anidadas, casi todas las celdas de pared de la gruesa quedan tapadas por la fina, y `suaviza_pared` dividía ahí entre cero. Warp y la gráfica no tratan igual ese resultado, y por eso la traducción fiel de Qwen4 suspendía. Ahora esas celdas dan cero. El aire y las celdas activas salen idénticos bit a bit, así que ningún resultado anterior cambia. En el examen, 27 de 32 escenas de ala (4 semillas) se descartaban por esto; ahora ninguna.

## Primera tanda (28-12-2026, de 16:47 a 20:41): las 18 piezas
En unas cuatro horas, con dos paradas por arreglos nuestros. Claude ha leído enteras las que han pasado a `main`: fieles línea a línea, sin constantes cambiadas ni casos especiales para aprobar. Pasan 5 tandas de datos nuevos en la Intel y 2 en la NVIDIA. `paso0` no se ha traído: `paso` ya cubre ese caso.
- **Encontró dos errores nuestros:** la división entre cero de `suaviza_pared` y un encargo imposible (`arbol` con 3 radios no aprueba su propio test: 0,023 de error con 0,02 permitido). Los dos los documentó con medidas en vez de esquivarlos.
- **Para la próxima:** en `op_de`, `ey_de` y `ez_de` (`lbm.wgsl`) busca la dirección con un bucle; al unir las piezas, medir si conviene una tabla.
